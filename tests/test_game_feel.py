"""Integration of the juice added to board.py: particle bursts on
pour/fill/drain/solve, a jug shake on a failed drop, and a button
press-punch -- see jug.py/particles.py for the underlying mechanics."""

import pygame

import settings
from classic_mode import ClassicPuzzle


def down(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


def test_a_successful_pour_spawns_a_particle_burst():
    puzzle = ClassicPuzzle()
    source, target = puzzle.jugs[0], puzzle.jugs[1]

    down(puzzle, source.home_rect.center)
    puzzle.update(0.1, target.home_rect.center)
    up(puzzle, target.home_rect.center)

    assert len(puzzle._particles) > 0


def test_a_failed_drop_shakes_the_source_jug_and_spawns_no_particles():
    puzzle = ClassicPuzzle()
    source, target = puzzle.jugs[0], puzzle.jugs[1]
    target.amount = target.capacity  # force the pour to be a no-op

    down(puzzle, source.home_rect.center)
    puzzle.update(0.1, target.home_rect.center)
    up(puzzle, target.home_rect.center)

    assert source._shake_t > 0.0
    assert len(puzzle._particles) == 0


def test_releasing_over_open_space_shakes_nothing():
    puzzle = ClassicPuzzle()
    source = puzzle.jugs[0]

    down(puzzle, source.home_rect.center)
    puzzle.update(0.1, (settings.VIRTUAL_W - 5, 5))
    up(puzzle, (settings.VIRTUAL_W - 5, 5))

    assert source._shake_t == 0.0  # a plain cancelled drag isn't an "error"


def test_filling_from_the_faucet_spawns_particles():
    puzzle = ClassicPuzzle(allow_fill_drain=True)
    jug = puzzle.jugs[1]

    down(puzzle, jug.home_rect.center)
    puzzle.update(0.1, puzzle.faucet_rect.center)
    up(puzzle, puzzle.faucet_rect.center)

    assert len(puzzle._particles) > 0


def test_solving_a_level_starts_the_win_pop_and_spawns_a_fountain_per_jug():
    puzzle = ClassicPuzzle()
    assert puzzle._win_started_ms is None
    # 12-3-8, target 6: 0->1, 1->2, 0->1 leaves (6, 3, 3)
    for i, j in ((0, 1), (1, 2), (0, 1)):
        down(puzzle, puzzle.jugs[i].home_rect.center)
        puzzle.update(0.1, puzzle.jugs[j].home_rect.center)
        up(puzzle, puzzle.jugs[j].home_rect.center)

    assert puzzle.solved is True
    assert puzzle._win_started_ms is not None
    assert len(puzzle._particles) >= len(puzzle.jugs)


def test_loading_a_level_clears_any_leftover_particles_and_win_pop_state():
    puzzle = ClassicPuzzle()
    puzzle._particles.burst((0, 0), (10, 10), (255, 255, 255))
    puzzle._win_started_ms = 12345
    assert len(puzzle._particles) > 0

    puzzle._load_level(puzzle.level_index)

    assert len(puzzle._particles) == 0
    assert puzzle._win_started_ms is None


def test_clicking_a_button_starts_its_press_punch_animation():
    puzzle = ClassicPuzzle()
    reset_button = next(b for b in puzzle._buttons() if b.label_key == "reset_button")
    assert puzzle._press_key is None

    down(puzzle, reset_button.rect.center)

    assert puzzle._press_key == "reset_button"
    assert puzzle._press_started_ms is not None


def test_clicking_the_menu_button_starts_its_own_press_punch_animation():
    puzzle = ClassicPuzzle(on_menu=lambda: None)

    down(puzzle, puzzle._menu_button_rect().center)

    assert puzzle._press_key == "menu_button"


def test_clicking_a_disabled_button_does_not_start_a_press_punch():
    puzzle = ClassicPuzzle()
    next_button = next(b for b in puzzle._buttons() if b.label_key == "next_button")
    assert next_button.disabled is True

    down(puzzle, next_button.rect.center)

    assert puzzle._press_key is None
