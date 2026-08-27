import pygame
import pytest

import audio
import board
import settings
from classic_mode import ClassicPuzzle


@pytest.fixture
def sounds(monkeypatch):
    """Records every audio.play() call board.py makes instead of actually
    touching the mixer, so tests can assert on which sound fired without
    caring whether SDL's dummy audio driver actually produced anything."""
    played = []
    monkeypatch.setattr(board, "audio", type("Recorder", (), {"play": staticmethod(played.append)}))
    return played


def down(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


def test_every_named_sound_file_exists_and_loads():
    for name in audio._FILES:
        audio.play(name)  # must not raise -- confirms the file is present and a valid WAV


def test_unknown_sound_name_raises():
    with pytest.raises(KeyError):
        audio.play("not-a-real-sound")


def test_picking_up_a_jug_plays_clink(sounds):
    puzzle = ClassicPuzzle()
    down(puzzle, puzzle.jugs[0].home_rect.center)
    assert sounds == ["clink"]


def test_successful_pour_plays_pour(sounds):
    puzzle = ClassicPuzzle()
    source, target = puzzle.jugs[0], puzzle.jugs[1]
    down(puzzle, source.home_rect.center)
    puzzle.update(0.1, target.home_rect.center)
    up(puzzle, target.home_rect.center)
    assert sounds == ["clink", "pour"]


def test_dropping_on_an_already_full_jug_plays_error_not_pour(sounds):
    puzzle = ClassicPuzzle()
    source = puzzle.jugs[0]
    target = puzzle.jugs[1]
    target.amount = target.capacity  # force it full so the pour is a no-op

    down(puzzle, source.home_rect.center)
    puzzle.update(0.1, target.home_rect.center)
    up(puzzle, target.home_rect.center)

    assert sounds == ["clink", "error"]


def test_releasing_over_open_space_plays_no_pour_or_error_sound(sounds):
    puzzle = ClassicPuzzle()
    down(puzzle, puzzle.jugs[0].home_rect.center)
    puzzle.update(0.1, (settings.VIRTUAL_W - 5, 5))
    up(puzzle, (settings.VIRTUAL_W - 5, 5))
    assert sounds == ["clink"]  # just the pickup, no pour/error for a plain cancelled drag


def test_filling_from_the_faucet_plays_pour(sounds):
    puzzle = ClassicPuzzle(allow_fill_drain=True)
    jug = puzzle.jugs[1]
    down(puzzle, jug.home_rect.center)
    puzzle.update(0.1, puzzle.faucet_rect.center)
    up(puzzle, puzzle.faucet_rect.center)
    assert sounds == ["clink", "pour"]


def test_draining_an_already_empty_jug_plays_error(sounds):
    puzzle = ClassicPuzzle(allow_fill_drain=True)
    jug = puzzle.jugs[1]  # starts empty
    down(puzzle, jug.home_rect.center)
    puzzle.update(0.1, puzzle.drain_rect.center)
    up(puzzle, puzzle.drain_rect.center)
    assert sounds == ["clink", "error"]


def test_solving_a_level_plays_solved_after_the_winning_pour(sounds):
    puzzle = ClassicPuzzle()
    # 12-3-8, target 6: 0->1, 1->2, 0->1 leaves (6, 3, 3)
    for i, j in ((0, 1), (1, 2), (0, 1)):
        down(puzzle, puzzle.jugs[i].home_rect.center)
        puzzle.update(0.1, puzzle.jugs[j].home_rect.center)
        up(puzzle, puzzle.jugs[j].home_rect.center)
    assert puzzle.solved is True
    assert sounds[-2:] == ["pour", "solved"]


def test_clicking_a_disabled_next_button_plays_error(sounds):
    puzzle = ClassicPuzzle()
    next_button = next(b for b in puzzle._buttons() if b.label_key == "next_button")
    assert next_button.disabled is True

    down(puzzle, next_button.rect.center)

    assert sounds == ["error"]


def test_clicking_an_enabled_button_plays_click(sounds):
    puzzle = ClassicPuzzle()
    reset_button = next(b for b in puzzle._buttons() if b.label_key == "reset_button")

    down(puzzle, reset_button.rect.center)

    assert sounds == ["click"]


def test_clicking_the_menu_button_plays_click(sounds):
    puzzle = ClassicPuzzle(on_menu=lambda: None)

    down(puzzle, puzzle._menu_button_rect().center)

    assert sounds == ["click"]


def test_clicking_the_board_language_toggle_plays_switch(monkeypatch):
    # the toggle's own sound call lives in language_toggle.py, not board.py,
    # so patch the real audio module (both modules read audio.play off of
    # it dynamically) rather than board's local recorder fixture
    played = []
    monkeypatch.setattr(audio, "play", played.append)
    puzzle = ClassicPuzzle()

    down(puzzle, puzzle._language_toggle.rect.center)

    assert played == ["switch"]
