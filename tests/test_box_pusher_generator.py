"""box_pusher_generator.py must never hand back an unsolvable or already-solved
board -- everything here is really in service of that, mirroring
tests/test_traffic_jam_generator.py's role for Traffic Jam. Generation is
slower than the other bundled games' (full push-BFS re-verification per
attempt, see the module's own docstring), so this samples a modest spread
of indices, computed once and shared, rather than every index in a range.
"""

import time

import pytest

from box_pusher_generator import _box_count, _room_size, generate_level
from box_pusher_solver import is_solved, min_pushes_to_solve

SAMPLE_INDICES = [0, 1, 2, 5, 10, 15, 25]


@pytest.fixture(scope="module")
def sample_levels():
    return {index: generate_level(index) for index in SAMPLE_INDICES}


def test_generated_boards_do_not_start_already_solved(sample_levels):
    for index, level in sample_levels.items():
        assert not is_solved(level.boxes, level.targets), index


def test_generated_boards_are_solvable(sample_levels):
    for index, level in sample_levels.items():
        result = min_pushes_to_solve(
            level.walls,
            level.targets,
            level.width,
            level.height,
            level.boxes,
            level.player,
            max_seconds=2.0,
        )
        assert result is not None and result > 0, index


def test_player_never_starts_on_a_box(sample_levels):
    for index, level in sample_levels.items():
        assert level.player not in level.boxes, index


def test_every_box_and_target_is_on_a_real_floor_cell(sample_levels):
    for index, level in sample_levels.items():
        for cell in level.boxes | level.targets | {level.player}:
            row, col = cell
            assert 0 <= row < level.height, index
            assert 0 <= col < level.width, index
            assert cell not in level.walls, index


def test_room_size_grows_with_level_index_and_is_capped():
    sizes = [_room_size(i) for i in (0, 10, 20, 40, 500)]
    widths = [w for w, _h in sizes]
    heights = [h for _w, h in sizes]
    assert widths == sorted(widths)
    assert heights == sorted(heights)
    assert sizes[-1] == sizes[3]  # already capped well before index 500


def test_box_count_grows_with_level_index_and_is_capped():
    counts = [_box_count(i) for i in (0, 5, 10, 20, 500)]
    assert counts == sorted(counts)
    assert counts[0] >= 1
    assert counts[-1] <= 5


def test_generation_is_deterministic_for_the_same_index(sample_levels):
    assert generate_level(SAMPLE_INDICES[0]) == sample_levels[SAMPLE_INDICES[0]]


def test_different_indices_produce_different_boards(sample_levels):
    a, b = sample_levels[SAMPLE_INDICES[0]], sample_levels[SAMPLE_INDICES[1]]
    assert (a.boxes, a.targets, a.player) != (b.boxes, b.targets, b.player)


def test_generation_ignores_how_slow_the_clock_runs(sample_levels, monkeypatch):
    """The result depends on the index alone, never on machine speed: with a
    clock that jumps a thousand seconds on every reading (a hopelessly slow
    machine, were generation timed), every board still matches the normal run
    (the whole clock is patched, not just the solver's)."""
    ticks = iter(range(0, 10**9, 1000))
    monkeypatch.setattr(time, "perf_counter", lambda: float(next(ticks)))
    for index in SAMPLE_INDICES:
        assert generate_level(index) == sample_levels[index], index
