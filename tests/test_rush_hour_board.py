import pygame
import pytest
from pygamine import SaveStore

import audio
import settings
from progress import Progress
from rush_hour_board import RushHourBoard, _cell_center
from rush_hour_solver import Vehicle


def isolated_progress(tmp_path) -> Progress:
    return Progress(SaveStore("save", directory=str(tmp_path)))


def down(board, pos):
    board.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(board, pos):
    board.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


def make_custom_board(vehicles, positions) -> RushHourBoard:
    """A RushHourBoard with a hand-crafted layout instead of a generated
    one, so drag-mechanics tests get a known, controllable board rather
    than depending on whatever generate_level(0) happens to produce."""
    board = RushHourBoard()
    board.vehicles = vehicles
    board.positions = list(positions)
    board.visual = [_cell_center(*pos) for pos in positions]
    board._drag_index = None
    board._shake = None
    board.moves = 0
    board.solved = False
    return board


@pytest.fixture
def sounds(monkeypatch):
    played = []
    monkeypatch.setattr(audio, "play", played.append)
    return played


def test_a_fresh_board_has_no_overlapping_vehicles():
    board = RushHourBoard()
    seen = set()
    from rush_hour_solver import occupied_cells
    for vehicle, pos in zip(board.vehicles, board.positions):
        cells = occupied_cells(vehicle, pos)
        assert seen.isdisjoint(cells)
        seen.update(cells)


def test_a_fresh_board_is_not_already_solved():
    board = RushHourBoard()
    assert board.solved is False


def test_picking_up_the_lone_target_plays_clink_and_starts_a_drag(sounds):
    board = make_custom_board((Vehicle("H", 2),), [(2, 0)])

    down(board, _cell_center(2, 0))

    assert board._drag_index == 0
    assert sounds == ["clink"]


def test_dragging_the_target_all_the_way_to_the_wall_solves_it(sounds):
    board = make_custom_board((Vehicle("H", 2),), [(2, 0)])

    down(board, _cell_center(2, 0))
    board.update(0.1, _cell_center(2, 5))  # drag past the wall -- clamped
    up(board, _cell_center(2, 5))

    assert board.positions[0] == (2, 4)  # flush against the wall (grid 6, length 2)
    assert board.solved is True
    assert board.moves == 1
    assert "solved" in sounds


def test_a_move_that_does_not_change_position_is_not_counted(sounds):
    board = make_custom_board((Vehicle("H", 2),), [(2, 0)])

    down(board, _cell_center(2, 0))
    up(board, _cell_center(2, 0))  # released right where it was picked up

    assert board.moves == 0
    assert board.positions[0] == (2, 0)
    assert sounds == ["clink"]  # no "click" -- nothing actually moved


def test_a_vehicle_cannot_slide_through_a_blocker(sounds):
    # target (2,0)-(2,1); blocker vertical at (1,3)-(2,3) blocks the target's
    # front cell once it would reach col 2 -- see test_rush_hour_solver.py's
    # equivalent movable_range test for the exact geometry
    board = make_custom_board((Vehicle("H", 2), Vehicle("V", 2)), [(2, 0), (1, 3)])

    down(board, _cell_center(2, 0))
    board.update(0.1, _cell_center(2, 5))  # try to drag all the way to the wall
    up(board, _cell_center(2, 5))

    assert board.positions[0] == (2, 1)  # stopped one cell short of the blocker
    assert board.solved is False


def test_moving_the_blocker_out_of_the_way_then_solves_it(sounds):
    board = make_custom_board((Vehicle("H", 2), Vehicle("V", 2)), [(2, 0), (2, 3)])

    down(board, _cell_center(2, 3))  # pick up the blocker
    board.update(0.1, _cell_center(0, 3))
    up(board, _cell_center(0, 3))
    assert board.positions[1] == (0, 3)
    assert board.solved is False

    down(board, _cell_center(2, 0))  # now the target's path is clear
    board.update(0.1, _cell_center(2, 5))
    up(board, _cell_center(2, 5))

    assert board.solved is True
    assert board.moves == 2


def test_picking_up_a_fully_boxed_in_vehicle_plays_error_and_starts_no_drag(sounds):
    # target boxed in exactly as in test_rush_hour_solver.py's equivalent
    # movable_range test: blocker at (1,2)-(2,2) leaves target (2,0)-(2,1)
    # no room in either direction
    board = make_custom_board((Vehicle("H", 2), Vehicle("V", 2)), [(2, 0), (1, 2)])

    down(board, _cell_center(2, 0))

    assert board._drag_index is None
    assert sounds == ["error"]
    assert board._shake is not None


def test_clicking_empty_grid_space_does_nothing():
    board = RushHourBoard()
    down(board, (settings.VIRTUAL_W - 5, 5))  # far from the board entirely
    assert board._drag_index is None


def test_progress_is_tracked_under_its_own_mode_key(tmp_path):
    progress = isolated_progress(tmp_path)
    board = RushHourBoard(progress=progress)
    assert board.MODE_KEY == "rush_hour"
    assert progress.unlocked_count("rush_hour", "classic", total_levels=1_000_000) == 1
    assert progress.unlocked_count("classic", "pour", total_levels=1_000_000) == 1


def test_a_fresh_save_locks_the_next_level(tmp_path):
    board = RushHourBoard(progress=isolated_progress(tmp_path))
    next_button = next(b for b in board._buttons() if b.label_key == "next_button")
    assert next_button.disabled is True


def test_solving_unlocks_the_next_level(tmp_path):
    progress = isolated_progress(tmp_path)
    board = RushHourBoard(progress=progress)
    board.vehicles = (Vehicle("H", 2),)
    board.positions = [(2, 0)]
    board.visual = [_cell_center(2, 0)]

    down(board, _cell_center(2, 0))
    board.update(0.1, _cell_center(2, 5))
    up(board, _cell_center(2, 5))

    assert board.solved is True
    assert board._unlocked_count == 2


def test_draw_runs_without_error_headless():
    board = RushHourBoard()
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    board.update(0.016, (0, 0))
    board.draw(surface, (0, 0))  # smoke test: must not raise


def test_draw_runs_without_error_mid_drag():
    board = RushHourBoard()
    down(board, _cell_center(*board.positions[0]))
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    for _ in range(5):
        board.update(0.016, (600, 300))
        board.draw(surface, (600, 300))
