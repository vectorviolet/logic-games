"""traffic_jam_generator.py hands out CURATED_LEVELS first (hand-picked,
independently re-verified below), then falls back to on-the-fly
generation past that. The one thing that must never happen for either is
an unsolvable or already-solved board -- everything here is really in
service of that, mirroring tests/test_level_generator.py's role for Water
Jug's generator."""

import time

import pytest

from traffic_jam_generator import (
    CURATED_LEVELS,
    GRID_SIZE,
    TARGET_EXIT_BONUS,
    TARGET_LENGTH,
    TARGET_ROW,
    generate_level,
)
from traffic_jam_solver import (
    is_solved,
    min_moves_to_solved,
    occupied_cells,
    reachable_states,
)

# a spread of procedurally-generated indices, past every curated level
PROCEDURAL_INDICES = [
    len(CURATED_LEVELS) + offset for offset in (0, 1, 2, 5, 10, 20, 40)
]
ALL_SAMPLE_INDICES = list(range(len(CURATED_LEVELS))) + PROCEDURAL_INDICES


@pytest.fixture(scope="module")
def sample_levels():
    """generate_level(index) for every index in ALL_SAMPLE_INDICES --
    computed once and shared across every test in this file instead of
    each test independently regenerating (and, for the higher procedural
    indices, independently re-running) the same handful of boards."""
    return {index: generate_level(index) for index in ALL_SAMPLE_INDICES}


def test_curated_levels_are_returned_for_their_own_indices(sample_levels):
    for index, level in enumerate(CURATED_LEVELS):
        assert sample_levels[index] == level


def test_curated_levels_have_a_strictly_increasing_true_difficulty():
    depths = []
    for level in CURATED_LEVELS:
        states = reachable_states(
            level.vehicles,
            level.start,
            GRID_SIZE,
            target_exit_bonus=TARGET_EXIT_BONUS,
            max_seconds=2.0,
        )
        true_depths = min_moves_to_solved(
            level.vehicles, states, GRID_SIZE, TARGET_EXIT_BONUS, max_seconds=2.0
        )
        depths.append(true_depths[level.start])
    assert depths == sorted(depths)
    assert len(set(depths)) == len(
        depths
    )  # every curated level is a distinct difficulty


def test_generated_boards_are_solvable(sample_levels):
    # An open board's *full* reachable-state space can run into the tens of
    # thousands (see traffic_jam_generator.py's docstring) and take seconds
    # to enumerate -- a solution is reliably found well within a few
    # thousand states regardless (real depths here are small, see
    # traffic_jam_generator.py's docstring), so cap it for a fast,
    # deterministic test rather than an occasionally slow one.
    for index, level in sample_levels.items():
        states = reachable_states(
            level.vehicles,
            level.start,
            GRID_SIZE,
            max_states=5000,
            target_exit_bonus=TARGET_EXIT_BONUS,
        )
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
        for vehicle, pos in zip(level.vehicles, level.start, strict=True):
            cells = occupied_cells(vehicle, pos)
            assert seen.isdisjoint(cells), index
            seen.update(cells)


def test_every_vehicle_start_is_within_the_grid(sample_levels):
    for level in sample_levels.values():
        for vehicle, pos in zip(level.vehicles, level.start, strict=True):
            for row, col in occupied_cells(vehicle, pos):
                assert 0 <= row < GRID_SIZE
                assert 0 <= col < GRID_SIZE


def test_generation_is_deterministic_for_the_same_index(sample_levels):
    assert generate_level(PROCEDURAL_INDICES[0]) == sample_levels[PROCEDURAL_INDICES[0]]


def test_generation_ignores_how_slow_the_clock_runs(sample_levels, monkeypatch):
    """The result depends on the index alone, never on machine speed: with a
    clock that jumps a thousand seconds on every reading (a hopelessly slow
    machine, were generation timed), every procedural board and its move count
    still match the normal run (the whole clock is patched, not just the solver's)."""
    ticks = iter(range(0, 10**9, 1000))
    # patch the clock itself, so a read anywhere during generation sees it
    monkeypatch.setattr(time, "perf_counter", lambda: float(next(ticks)))
    for index in PROCEDURAL_INDICES:
        assert generate_level(index) == sample_levels[index], index


def test_procedural_vehicle_count_grows_with_level_index_and_is_capped(sample_levels):
    counts = [len(sample_levels[i].vehicles) for i in PROCEDURAL_INDICES]
    assert counts == sorted(counts)
    assert counts[0] >= 4  # target + at least _MIN_EXTRA_VEHICLES
    assert counts[-1] <= 10  # target + _MAX_EXTRA_VEHICLES


def test_different_indices_produce_different_boards(sample_levels):
    a, b = sample_levels[PROCEDURAL_INDICES[0]], sample_levels[PROCEDURAL_INDICES[1]]
    assert (a.vehicles, a.start) != (b.vehicles, b.start)
