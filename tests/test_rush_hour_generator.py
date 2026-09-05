"""rush_hour_generator.py hands out boards once RushHourBoard needs a level.
The one thing that must never happen is an unsolvable or already-solved
board -- everything here is really in service of that, mirroring
tests/test_level_generator.py's role for Water Jug's generator."""

import pytest

from rush_hour_generator import GRID_SIZE, TARGET_EXIT_BONUS, TARGET_LENGTH, TARGET_ROW, generate_level
from rush_hour_solver import is_solved, occupied_cells, reachable_states

SAMPLE_INDICES = [0, 1, 2, 5, 10, 20, 40]


@pytest.fixture(scope="module")
def sample_levels():
    """generate_level(index) for each of SAMPLE_INDICES -- computed once and
    shared across every test in this file instead of each test
    independently regenerating (and, for the higher indices, independently
    re-running) the same handful of boards."""
    return {index: generate_level(index) for index in SAMPLE_INDICES}


def test_generated_boards_are_solvable(sample_levels):
    # An open board's *full* reachable-state space can run into the tens of
    # thousands (see rush_hour_generator.py's docstring) and take seconds
    # to enumerate -- a solution is reliably found well within a few
    # thousand states regardless (real depths here are small, see
    # rush_hour_generator.py's docstring), so cap it for a fast,
    # deterministic test rather than an occasionally slow one.
    for index, level in sample_levels.items():
        states = reachable_states(level.vehicles, level.start, GRID_SIZE, max_states=5000,
                                    target_exit_bonus=TARGET_EXIT_BONUS)
        assert any(is_solved(level.vehicles, s, GRID_SIZE) for s in states), index


def test_generated_boards_do_not_start_already_solved(sample_levels):
    for index, level in sample_levels.items():
        assert not is_solved(level.vehicles, level.start, GRID_SIZE), index


def test_target_vehicle_is_always_first_horizontal_and_the_right_length(sample_levels):
    for level in sample_levels.values():
        target = level.vehicles[0]
        assert target.orientation == "H"
        assert target.length == TARGET_LENGTH
        assert level.start[0][0] == TARGET_ROW


def test_no_two_vehicles_overlap_at_the_start(sample_levels):
    for index, level in sample_levels.items():
        seen = set()
        for vehicle, pos in zip(level.vehicles, level.start):
            cells = occupied_cells(vehicle, pos)
            assert seen.isdisjoint(cells), index
            seen.update(cells)


def test_every_vehicle_start_is_within_the_grid(sample_levels):
    for level in sample_levels.values():
        for vehicle, pos in zip(level.vehicles, level.start):
            for row, col in occupied_cells(vehicle, pos):
                assert 0 <= row < GRID_SIZE
                assert 0 <= col < GRID_SIZE


def test_generation_is_deterministic_for_the_same_index(sample_levels):
    assert generate_level(SAMPLE_INDICES[0]) == sample_levels[SAMPLE_INDICES[0]]


def test_vehicle_count_grows_with_level_index_and_is_capped(sample_levels):
    counts = [len(sample_levels[i].vehicles) for i in SAMPLE_INDICES]
    assert counts == sorted(counts)
    assert counts[0] >= 4  # target + at least _MIN_EXTRA_VEHICLES
    assert counts[-1] <= 10  # target + _MAX_EXTRA_VEHICLES


def test_different_indices_produce_different_boards(sample_levels):
    a, b = sample_levels[0], sample_levels[1]
    assert (a.vehicles, a.start) != (b.vehicles, b.start)
