from rush_hour_solver import Vehicle, is_solved, movable_range, moves_for_vehicle, occupied_cells, reachable_states

GRID = 6


def test_occupied_cells_for_a_horizontal_vehicle_extends_rightward():
    vehicle = Vehicle("H", 2)
    assert occupied_cells(vehicle, (2, 3)) == [(2, 3), (2, 4)]


def test_occupied_cells_for_a_vertical_vehicle_extends_downward():
    vehicle = Vehicle("V", 3)
    assert occupied_cells(vehicle, (1, 4)) == [(1, 4), (2, 4), (3, 4)]


def test_movable_range_on_an_empty_row_spans_the_whole_grid():
    vehicles = (Vehicle("H", 2),)
    state = ((2, 2),)
    assert movable_range(vehicles, state, 0, GRID) == (0, GRID - 2)


def test_movable_range_is_blocked_by_another_vehicle():
    # target at (2,0)-(2,1); a vertical blocker occupies (1,3)-(2,3) --
    # target can slide right only as far as col 1 (front cell (2,2) is
    # clear, but col 2 would put its front at (2,3), which is occupied)
    vehicles = (Vehicle("H", 2), Vehicle("V", 2))
    state = ((2, 0), (1, 3))
    assert movable_range(vehicles, state, 0, GRID) == (0, 1)


def test_movable_range_reports_no_room_when_fully_boxed_in():
    # blocker occupies (1,2)-(2,2), reaching row 2 -- target already at
    # col 0 can't step left, and its front cell one step right, (2,2), is
    # occupied, so it can't step right either
    vehicles = (Vehicle("H", 2), Vehicle("V", 2))
    state = ((2, 0), (1, 2))
    assert movable_range(vehicles, state, 0, GRID) == (0, 0)


def test_moves_for_vehicle_excludes_the_current_position():
    vehicles = (Vehicle("H", 2),)
    state = ((2, 2),)
    moves = moves_for_vehicle(vehicles, state, 0, GRID)
    assert (2, 2) not in moves
    assert (2, 0) in moves and (2, GRID - 2) in moves


def test_reachable_states_includes_the_start_at_depth_zero():
    vehicles = (Vehicle("H", 2),)
    start = ((2, 0),)
    states = reachable_states(vehicles, start, GRID)
    assert states[start] == 0


def test_reachable_states_finds_the_shortest_path_around_a_blocker():
    # target (2,0)-(2,1) is blocked from reaching the wall by a vertical
    # blocker sitting in its row at (2,3)-(3,3) -- moving that blocker up
    # to (0,3)-(1,3) clears row 2 entirely, so the target can then slide
    # straight to the wall: 2 moves total.
    vehicles = (Vehicle("H", 2), Vehicle("V", 2))
    start = ((2, 0), (2, 3))
    states = reachable_states(vehicles, start, GRID)
    solved = [s for s in states if is_solved(vehicles, s, GRID)]
    assert solved
    depth = min(states[s] for s in solved)
    assert depth == 2


def test_is_solved_true_when_target_is_flush_with_the_right_wall():
    vehicles = (Vehicle("H", 2),)
    assert is_solved(vehicles, ((2, GRID - 2),), GRID) is True


def test_is_solved_false_otherwise():
    vehicles = (Vehicle("H", 2),)
    assert is_solved(vehicles, ((2, 0),), GRID) is False


def test_reachable_states_respects_a_max_states_cap():
    vehicles = (Vehicle("H", 2),)
    start = ((2, 0),)
    states = reachable_states(vehicles, start, GRID, max_states=2)
    assert len(states) <= 2
