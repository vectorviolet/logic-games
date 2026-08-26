import pygame

from classic_mode import ClassicPuzzle


def down(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


def test_pour_only_mode_has_no_faucet_or_drain():
    puzzle = ClassicPuzzle(allow_fill_drain=False)
    assert puzzle.faucet_rect is None
    assert puzzle.drain_rect is None


def test_fill_drain_mode_places_a_faucet_and_a_drain():
    puzzle = ClassicPuzzle(allow_fill_drain=True)
    assert puzzle.faucet_rect is not None
    assert puzzle.drain_rect is not None
    assert puzzle.faucet_rect.right <= puzzle.jugs[0].home_rect.left
    assert puzzle.drain_rect.left >= puzzle.jugs[-1].home_rect.right


def test_pour_only_mode_forbids_picking_up_an_empty_jug():
    puzzle = ClassicPuzzle(allow_fill_drain=False)
    empty_jug = puzzle.jugs[1]
    assert empty_jug.amount == 0

    down(puzzle, empty_jug.home_rect.center)

    assert puzzle.dragging_index is None


def test_fill_drain_mode_allows_picking_up_an_empty_jug():
    puzzle = ClassicPuzzle(allow_fill_drain=True)
    empty_jug = puzzle.jugs[1]
    assert empty_jug.amount == 0

    down(puzzle, empty_jug.home_rect.center)

    assert puzzle.dragging_index == empty_jug.index


def test_dragging_an_empty_jug_to_the_faucet_fills_it():
    puzzle = ClassicPuzzle(allow_fill_drain=True)
    jug = puzzle.jugs[1]

    down(puzzle, jug.home_rect.center)
    puzzle.update(0.1, puzzle.faucet_rect.center)
    assert puzzle.hover_special == "faucet"
    up(puzzle, puzzle.faucet_rect.center)

    assert jug.amount == jug.capacity
    assert puzzle.moves == 1


def test_dragging_a_full_jug_to_the_drain_empties_it():
    puzzle = ClassicPuzzle(allow_fill_drain=True)
    jug = puzzle.jugs[0]
    assert jug.amount == jug.capacity

    down(puzzle, jug.home_rect.center)
    puzzle.update(0.1, puzzle.drain_rect.center)
    assert puzzle.hover_special == "drain"
    up(puzzle, puzzle.drain_rect.center)

    assert jug.amount == 0
    assert puzzle.moves == 1


def test_dragging_an_already_full_jug_to_the_faucet_is_not_a_move():
    puzzle = ClassicPuzzle(allow_fill_drain=True)
    jug = puzzle.jugs[0]
    assert jug.amount == jug.capacity

    down(puzzle, jug.home_rect.center)
    puzzle.update(0.1, puzzle.faucet_rect.center)
    up(puzzle, puzzle.faucet_rect.center)

    assert puzzle.moves == 0


def test_dragging_an_already_empty_jug_to_the_drain_is_not_a_move():
    puzzle = ClassicPuzzle(allow_fill_drain=True)
    jug = puzzle.jugs[1]
    assert jug.amount == 0

    down(puzzle, jug.home_rect.center)
    puzzle.update(0.1, puzzle.drain_rect.center)
    up(puzzle, puzzle.drain_rect.center)

    assert puzzle.moves == 0
