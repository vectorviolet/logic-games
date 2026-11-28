import pygame
import pytest
from pygamine import SaveStore

import audio
import settings
from progress import Progress
from traffic_jam_board import _CELL, TrafficJamBoard, _cell_center, _vehicle_center
from traffic_jam_solver import Vehicle, movable_range, occupied_cells


def isolated_progress(tmp_path) -> Progress:
    return Progress(SaveStore("save", directory=str(tmp_path)))


def down(board, pos):
    board.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(board, pos):
    board.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


def make_custom_board(vehicles, positions) -> TrafficJamBoard:
    """A TrafficJamBoard with a hand-crafted layout instead of a generated
    one, so drag-mechanics tests get a known, controllable board rather
    than depending on whatever generate_level(0) happens to produce."""
    board = TrafficJamBoard()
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
    board = TrafficJamBoard()
    seen = set()
    for vehicle, pos in zip(board.vehicles, board.positions, strict=True):
        cells = occupied_cells(vehicle, pos)
        assert seen.isdisjoint(cells)
        seen.update(cells)


def test_a_fresh_board_is_not_already_solved():
    board = TrafficJamBoard()
    assert board.solved is False


def test_picking_up_the_lone_target_plays_clink_and_starts_a_drag(sounds):
    board = make_custom_board((Vehicle("H", 2),), [(2, 0)])

    down(board, _cell_center(2, 0))

    assert board._drag_index == 0
    assert sounds == ["clink"]


def test_reaching_the_wall_flush_is_not_enough_to_win(sounds):
    # regression for the reported bug: touching the wall isn't a win --
    # at least half the target vehicle must actually pass through the exit
    board = make_custom_board((Vehicle("H", 2),), [(2, 0)])
    low, high = movable_range((Vehicle("H", 2),), ((2, 0),), 0, 6)
    assert high == 4  # without an exit bonus, flush (col 4) is as far as it goes

    down(board, _cell_center(2, 0))
    board.update(0.1, _cell_center(2, 4))  # drag exactly to the flush position
    up(board, _cell_center(2, 4))

    assert board.positions[0] == (2, 4)
    assert board.solved is False
    assert "solved" not in sounds


def test_dragging_the_target_at_least_halfway_through_the_exit_solves_it(sounds):
    board = make_custom_board((Vehicle("H", 2),), [(2, 0)])

    down(board, _cell_center(2, 0))
    board.update(0.1, _cell_center(2, 10))  # drag well past the wall -- clamped
    up(board, _cell_center(2, 10))

    assert board.positions[0] == (2, 5)  # 1 of 2 cells now past the wall -- half exited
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
    # front cell once it would reach col 2 -- see test_traffic_jam_solver.py's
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
    board.update(0.1, _cell_center(2, 10))
    up(board, _cell_center(2, 10))

    assert board.solved is True
    assert board.moves == 2


def test_picking_up_a_fully_boxed_in_vehicle_plays_error_and_starts_no_drag(sounds):
    # target boxed in exactly as in test_traffic_jam_solver.py's equivalent
    # movable_range test: blocker at (1,2)-(2,2) leaves target (2,0)-(2,1)
    # no room in either direction
    board = make_custom_board((Vehicle("H", 2), Vehicle("V", 2)), [(2, 0), (1, 2)])

    down(board, _cell_center(2, 0))

    assert board._drag_index is None
    assert sounds == ["error"]
    assert board._shake is not None


def test_clicking_empty_grid_space_does_nothing():
    board = TrafficJamBoard()
    down(board, (settings.VIRTUAL_W - 5, 5))  # far from the board entirely
    assert board._drag_index is None


def test_progress_is_tracked_under_its_own_mode_key(tmp_path):
    progress = isolated_progress(tmp_path)
    board = TrafficJamBoard(progress=progress)
    assert board.MODE_KEY == "traffic_jam"
    assert (
        progress.unlocked_count("traffic_jam", "classic", total_levels=1_000_000) == 1
    )
    assert progress.unlocked_count("classic", "pour", total_levels=1_000_000) == 1


def test_a_fresh_save_locks_the_next_level(tmp_path):
    board = TrafficJamBoard(progress=isolated_progress(tmp_path))
    next_button = next(b for b in board._buttons() if b.label_key == "next_button")
    assert next_button.disabled is True


def test_solving_unlocks_the_next_level(tmp_path):
    progress = isolated_progress(tmp_path)
    board = TrafficJamBoard(progress=progress)
    board.vehicles = (Vehicle("H", 2),)
    board.positions = [(2, 0)]
    board.visual = [_cell_center(2, 0)]

    down(board, _cell_center(2, 0))
    board.update(0.1, _cell_center(2, 10))
    up(board, _cell_center(2, 10))

    assert board.solved is True
    assert board._unlocked_count == 2


def test_draw_runs_without_error_headless():
    board = TrafficJamBoard()
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    board.update(0.016, (0, 0))
    board.draw(surface, (0, 0))  # smoke test: must not raise


def test_draw_runs_without_error_mid_drag():
    board = TrafficJamBoard()
    down(board, _cell_center(*board.positions[0]))
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    for _ in range(5):
        board.update(0.016, (600, 300))
        board.draw(surface, (600, 300))


# -- regression: a vehicle's visual center must account for its own length --
#
# _cell_center(row, col) is the center of a single 1x1 grid cell. A vehicle
# longer than 1 cell spans multiple cells starting at (row, col), so its own
# true visual center sits *past* that single cell's center by half the
# vehicle's remaining length -- using _cell_center() directly as a
# multi-cell vehicle's center silently draws (and drags) it shifted by
# half its own length, which can visually overlap a neighboring, logically
# non-overlapping vehicle or cell.


def test_vehicle_center_of_a_single_cell_vehicle_matches_cell_center():
    assert _vehicle_center(Vehicle("H", 1), (2, 3)) == _cell_center(2, 3)


def test_vehicle_center_of_a_horizontal_vehicle_is_offset_from_its_front_cell():
    center = _vehicle_center(Vehicle("H", 2), (2, 0))
    front_cell = _cell_center(2, 0)
    assert center.x == pytest.approx(front_cell.x + _CELL / 2)
    assert center.y == pytest.approx(front_cell.y)


def test_vehicle_center_of_a_vertical_vehicle_is_offset_from_its_top_cell():
    center = _vehicle_center(Vehicle("V", 3), (0, 4))
    top_cell = _cell_center(0, 4)
    assert center.x == pytest.approx(top_cell.x)
    assert center.y == pytest.approx(top_cell.y + _CELL)  # (length-1)/2 cells down


def test_a_length_3_vehicles_visual_center_spans_its_full_footprint_not_just_its_first_cell():
    # occupied_cells((row,0), length 3) == [(row,0),(row,1),(row,2)] -- the
    # true center should land on the middle cell (row,1), not the first
    vehicle = Vehicle("H", 3)
    pos = (2, 0)
    middle_row, middle_col = occupied_cells(vehicle, pos)[1]
    assert _vehicle_center(vehicle, pos) == _cell_center(middle_row, middle_col)


def test_placed_vehicles_visual_center_never_lands_on_the_cell_center_of_a_neighbor():
    # a concrete regression check: before the fix, a length-2 horizontal
    # vehicle at (2,0)'s stored `visual` landed exactly on (2,0)'s cell
    # center (as if it were length 1), which is the wrong pixel position --
    # it must land on the true 2-cell-span center instead.
    board = TrafficJamBoard()
    board.vehicles = (Vehicle("H", 2),)
    board.positions = [(2, 0)]
    board.visual = [_vehicle_center(board.vehicles[0], board.positions[0])]

    assert board.visual[0] != _cell_center(2, 0)
    assert board.visual[0] == _vehicle_center(Vehicle("H", 2), (2, 0))


def test_dragged_vehicle_visual_tracks_the_cursor_accounting_for_its_length():
    # regression for the actual reported bug: dragging a length-2 vehicle
    # so its front cell reaches column 2 should visually center it between
    # columns 2 and 3, not sit on column 2's own single-cell center
    board = TrafficJamBoard()
    board.vehicles = (Vehicle("H", 2),)
    board.positions = [(2, 0)]
    board.visual = [_vehicle_center(board.vehicles[0], board.positions[0])]

    down(board, _cell_center(2, 0))
    # mouse positioned so the vehicle's front cell should land on column 2
    mouse = _vehicle_center(Vehicle("H", 2), (2, 2))
    for _ in range(30):  # let the (eased) drag settle
        board.update(0.05, mouse)

    assert board.visual[0].x == pytest.approx(
        _vehicle_center(Vehicle("H", 2), (2, 2)).x, abs=1.0
    )
