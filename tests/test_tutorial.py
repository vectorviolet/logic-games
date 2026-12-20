"""tutorial.py's own Tutorial class, plus the GameScreen integration that
decides *whether* to show one at all (game_screen.GameScreen._build_tutorial_if_due).

conftest.py's autouse _skip_tutorials_by_default fixture disables tutorials
for every other test in the suite (so a fresh board's very first simulated
click doesn't get eaten as "advance the tutorial" instead of the action a
test actually means to trigger) -- this file is the one place that restores
the real _build_tutorial_if_due to test the feature itself. The reference
is captured here, at import time, before any test's autouse fixture has a
chance to patch the class.
"""

import pygame
import pytest
from pygamine import SaveStore

import i18n
import prompt_text
import settings
from box_pusher_board import BoxPusherBoard
from code_breaker_board import CodeBreakerBoard
from game_screen import GameScreen
from hanoi_board import HanoiBoard
from progress import Progress
from traffic_jam_board import TrafficJamBoard
from tutorial import Tutorial, TutorialStep

_real_build_tutorial_if_due = GameScreen._build_tutorial_if_due

ALL_BOARD_CLASSES = (HanoiBoard, TrafficJamBoard, CodeBreakerBoard, BoxPusherBoard)


def isolated_progress(tmp_path) -> Progress:
    return Progress(SaveStore("save", directory=str(tmp_path)))


def down(board, pos):
    board.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


# -- Tutorial (pure, no GameScreen involved) --------------------------------


def _steps(n=2):
    return [TutorialStep((100 + i * 10, 200), f"step_{i}") for i in range(n)]


def test_a_tutorial_with_steps_starts_active():
    assert Tutorial(_steps()).active is True


def test_a_tutorial_with_no_steps_starts_inactive():
    assert Tutorial([]).active is False


def test_advancing_past_the_last_step_ends_the_tutorial():
    tutorial = Tutorial(_steps(2))
    tutorial.advance()
    assert tutorial.active is True
    tutorial.advance()
    assert tutorial.active is False


def test_skip_ends_the_tutorial_immediately_from_any_step():
    tutorial = Tutorial(_steps(5))
    tutorial.skip()
    assert tutorial.active is False


def test_a_click_advances_one_step_and_plays_a_sound(monkeypatch):
    import tutorial as tutorial_module

    played = []
    monkeypatch.setattr(tutorial_module.audio, "play", played.append)
    tutorial = Tutorial(_steps(2))

    tutorial.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))

    assert tutorial.index == 1
    assert tutorial.active is True
    assert played == ["click"]


def test_a_keypress_also_advances_one_step():
    tutorial = Tutorial(_steps(2))
    tutorial.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert tutorial.index == 1


def test_escape_skips_the_whole_tutorial_not_just_one_step():
    tutorial = Tutorial(_steps(5))
    tutorial.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert tutorial.active is False


def test_events_are_ignored_once_inactive():
    tutorial = Tutorial(_steps(1))
    tutorial.advance()
    assert tutorial.active is False
    tutorial.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))
    assert tutorial.index == 1  # unchanged -- nothing left to advance past


def test_draw_runs_without_error_headless():
    # a real i18n key (no placeholders), not "step_0" -- i18n.t() raises
    # KeyError on a bogus key, same reasoning as test_choice_screen.py's
    # own OPTIONS constant
    import settings

    tutorial = Tutorial([TutorialStep((400, 300), "hanoi_tutorial_drag")])
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    font = pygame.font.SysFont("Segoe UI", 22)
    font_small = pygame.font.SysFont("Segoe UI", 16)
    tutorial.update(0.016)
    tutorial.draw(surface, font, font_small)  # smoke test: must not raise


def test_draw_is_a_no_op_once_inactive():
    import settings

    tutorial = Tutorial([])
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    font = pygame.font.SysFont("Segoe UI", 22)
    tutorial.draw(surface, font, font)  # must not raise despite zero steps


def test_tooltip_box_stays_on_screen_for_a_point_in_the_corner():
    import settings

    tutorial = Tutorial([TutorialStep((0, 0), "hanoi_tutorial_drag")])
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    font = pygame.font.SysFont("Segoe UI", 22)
    font_small = pygame.font.SysFont("Segoe UI", 16)
    tutorial.draw(
        surface, font, font_small
    )  # must not raise for an edge-of-screen point


# -- every bundled game defines real, sane tutorial steps -------------------


@pytest.mark.parametrize("board_cls", ALL_BOARD_CLASSES)
def test_every_game_defines_at_least_one_tutorial_step(board_cls):
    board = board_cls()
    steps = board._tutorial_steps()
    assert len(steps) >= 1
    for step in steps:
        assert isinstance(step.point[0], (int, float))
        assert isinstance(step.point[1], (int, float))


def test_water_jug_gains_an_extra_step_in_fill_drain_mode():
    from classic_mode import ClassicPuzzle

    pour_only = ClassicPuzzle(allow_fill_drain=False)
    fill_drain = ClassicPuzzle(allow_fill_drain=True)
    assert len(fill_drain._tutorial_steps()) == len(pour_only._tutorial_steps()) + 1


# -- GameScreen integration (real _build_tutorial_if_due restored) ----------


def test_a_brand_new_player_sees_the_tutorial_and_it_blocks_the_first_click(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        GameScreen, "_build_tutorial_if_due", _real_build_tutorial_if_due
    )
    board = HanoiBoard(progress=isolated_progress(tmp_path))

    assert board._tutorial is not None
    assert board._tutorial.active is True

    down(
        board, board._disk_center(0, len(board.pegs[0]) - 1)
    )  # would normally pick up a disk
    assert board._drag_peg is None  # swallowed by the tutorial instead


def test_dismissing_the_tutorial_marks_it_seen_and_unblocks_input(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        GameScreen, "_build_tutorial_if_due", _real_build_tutorial_if_due
    )
    progress = isolated_progress(tmp_path)
    board = HanoiBoard(progress=progress)

    for _ in range(len(board._tutorial.steps)):
        down(board, (0, 0))
    assert board._tutorial.active is False
    assert progress.has_seen_tutorial("hanoi") is True

    down(board, board._disk_center(0, len(board.pegs[0]) - 1))
    assert board._drag_peg is not None  # a real pickup now goes through


def test_reopening_the_same_game_never_shows_the_tutorial_twice(monkeypatch, tmp_path):
    monkeypatch.setattr(
        GameScreen, "_build_tutorial_if_due", _real_build_tutorial_if_due
    )
    progress = isolated_progress(tmp_path)
    progress.mark_tutorial_seen("hanoi")

    board = HanoiBoard(progress=progress)

    assert board._tutorial is None


def test_a_player_with_existing_progress_is_grandfathered_in_without_seeing_it(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        GameScreen, "_build_tutorial_if_due", _real_build_tutorial_if_due
    )
    progress = isolated_progress(tmp_path)
    progress.record_solve(
        "hanoi", "classic", level_index=0, moves=7, total_levels=1_000_000
    )

    board = HanoiBoard(progress=progress)

    assert board._tutorial is None
    assert progress.has_seen_tutorial("hanoi") is True


@pytest.mark.parametrize("lang", i18n.LANGUAGES)
def test_every_tutorial_footer_fits_inside_the_box(lang):
    """The "Step 1/3 • click to continue • Esc skips" footer wraps like the
    text (the Turkish one is wider than the box's content area on one line)."""
    import tutorial as tutorial_module

    i18n.set_language(lang)
    font = pygame.font.Font(settings.FONT_REGULAR, 22)
    small = pygame.font.Font(settings.FONT_REGULAR, 16)
    width = tutorial_module._BOX_MAX_WIDTH - 2 * tutorial_module._BOX_PAD
    for total in (1, 3, 12):
        tutorial = Tutorial([TutorialStep((100, 200), "hanoi_tutorial_drag")] * total)
        box, lines, footer = tutorial._box_layout(font, small, tutorial.steps[0])
        assert footer
        assert all(prompt_text.measure(small, line) <= width for line in footer)
        text_h = len(lines) * font.get_linesize()
        footer_h = len(footer) * small.get_linesize()
        assert box.height >= 2 * tutorial_module._BOX_PAD + text_h + footer_h
