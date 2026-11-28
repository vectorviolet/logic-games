import pygame

import i18n
import settings
from classic_mode import ClassicPuzzle
from levels import CLASSIC_LEVELS


def down(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


def key(puzzle, k):
    puzzle.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k), (0, 0))


def test_level_starts_with_only_the_first_jug_full():
    puzzle = ClassicPuzzle()
    assert puzzle.jugs[0].amount == puzzle.jugs[0].capacity
    assert all(jug.amount == 0 for jug in puzzle.jugs[1:])
    assert puzzle.moves == 0
    assert not puzzle.solved


def test_dragging_a_jug_onto_another_pours_between_them():
    puzzle = ClassicPuzzle()
    source, target = puzzle.jugs[0], puzzle.jugs[1]
    expected = min(source.amount, target.capacity - target.amount)

    down(puzzle, source.home_rect.center)
    assert puzzle.dragging_index == source.index
    assert source.dragging is True

    puzzle.update(0.1, target.home_rect.center)
    assert puzzle.hover_index == target.index

    up(puzzle, target.home_rect.center)

    assert source.amount == source.capacity - expected
    assert target.amount == expected
    assert puzzle.moves == 1
    assert puzzle.dragging_index is None
    assert source.dragging is False


def test_dropping_a_jug_back_onto_itself_is_not_a_valid_pour():
    puzzle = ClassicPuzzle()
    source = puzzle.jugs[0]

    down(puzzle, source.home_rect.center)
    puzzle.update(0.1, source.home_rect.center)
    up(puzzle, source.home_rect.center)

    assert puzzle.moves == 0
    assert source.amount == source.capacity


def test_dropping_outside_any_jug_cancels_the_pour():
    puzzle = ClassicPuzzle()
    source = puzzle.jugs[0]
    original = source.amount

    down(puzzle, source.home_rect.center)
    puzzle.update(0.1, (settings.VIRTUAL_W - 5, 5))  # far from any jug
    up(puzzle, (settings.VIRTUAL_W - 5, 5))

    assert puzzle.moves == 0
    assert source.amount == original
    assert puzzle.dragging_index is None


def test_reset_key_restores_the_starting_state():
    puzzle = ClassicPuzzle()
    down(puzzle, puzzle.jugs[0].home_rect.center)
    puzzle.update(0.1, puzzle.jugs[1].home_rect.center)
    up(puzzle, puzzle.jugs[1].home_rect.center)
    assert puzzle.moves == 1

    key(puzzle, pygame.K_r)

    assert puzzle.moves == 0
    assert puzzle.jugs[0].amount == puzzle.jugs[0].capacity
    assert all(jug.amount == 0 for jug in puzzle.jugs[1:])


def test_navigation_is_clamped_to_the_unlocked_levels():
    # a fresh save starts with only level 0 unlocked (see test_level_locking.py
    # for progress/unlocking itself), so neither arrow key can move off it
    puzzle = ClassicPuzzle()
    for _ in range(len(CLASSIC_LEVELS)):
        key(puzzle, pygame.K_RIGHT)
    assert puzzle.level_index == 0

    key(puzzle, pygame.K_LEFT)
    assert puzzle.level_index == 0


def test_check_solved_matches_any_jug_at_the_target():
    puzzle = ClassicPuzzle()
    puzzle.jugs[1].amount = puzzle.level.target_liters

    puzzle._check_solved()

    assert puzzle.solved is True


def test_draw_runs_without_error_headless():
    puzzle = ClassicPuzzle()
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    puzzle.update(0.016, (0, 0))
    puzzle.draw(surface, (0, 0))  # smoke test: must not raise


def test_goal_text_follows_the_current_language():
    puzzle = ClassicPuzzle()
    assert puzzle._goal_text() == f"Goal: get {puzzle.level.target_liters} L in any jug"

    i18n.set_language("tr")

    assert (
        puzzle._goal_text()
        == f"Hedef: herhangi bir testide {puzzle.level.target_liters} L elde edin"
    )


def test_draw_runs_without_error_in_turkish():
    i18n.set_language("tr")
    puzzle = ClassicPuzzle()
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    puzzle.update(0.016, (0, 0))
    puzzle.draw(surface, (0, 0))  # smoke test: must not raise


def test_clicking_the_board_language_toggle_switches_language_not_a_jug():
    puzzle = ClassicPuzzle()
    assert i18n.get_language() == "en"

    down(puzzle, puzzle._language_toggle.rect.center)

    assert i18n.get_language() == "tr"
    assert puzzle.dragging_index is None
