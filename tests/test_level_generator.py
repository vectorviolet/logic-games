"""level_generator.py hands out levels once ClassicPuzzle/ExactPuzzle run
past their curated LEVELS. The one thing that must never happen is an
unsolvable generated level -- everything here is really in service of that,
mirroring the same BFS check scripts/solve_levels.py runs on the curated
list."""

from level_generator import (
    _min_depth_by_amount,
    generate_classic_level,
    generate_exact_level,
)
from levels import CLASSIC_LEVELS
from solver import reachable_states

CURATED = len(CLASSIC_LEVELS)
# a decent spread past the curated list, including right at the boundary
SAMPLE_INDICES = [
    CURATED,
    CURATED + 1,
    CURATED + 2,
    CURATED + 5,
    CURATED + 20,
    CURATED + 50,
]


def test_generated_classic_levels_are_solvable():
    for index in SAMPLE_INDICES:
        level = generate_classic_level(index, CURATED)
        states = reachable_states(level.capacities)
        reachable_amounts = {amount for state in states for amount in state}
        assert level.target_liters in reachable_amounts, (index, level)


def test_generated_exact_levels_are_solvable():
    for index in SAMPLE_INDICES:
        level = generate_exact_level(index, CURATED)
        states = reachable_states(level.capacities)
        assert level.targets in states, (index, level)


def test_generated_classic_targets_are_never_zero():
    # 0 is trivially already true for two of the three jugs at the start --
    # picking it as a target would make the level "solved" instantly
    for index in SAMPLE_INDICES:
        level = generate_classic_level(index, CURATED)
        assert level.target_liters != 0


def test_generated_exact_targets_are_never_the_untouched_starting_state():
    for index in SAMPLE_INDICES:
        level = generate_exact_level(index, CURATED)
        start = (level.capacities[0], 0, 0)
        assert level.targets != start


def test_generated_capacities_are_three_distinct_positive_values():
    for index in SAMPLE_INDICES:
        level = generate_classic_level(index, CURATED)
        assert len(level.capacities) == 3
        assert len(set(level.capacities)) == 3
        assert all(c > 0 for c in level.capacities)


def test_generated_level_name_matches_its_capacities():
    level = generate_classic_level(CURATED, CURATED)
    assert level.name == " - ".join(str(c) for c in level.capacities)


def test_generation_is_deterministic_for_the_same_index():
    a = generate_classic_level(CURATED + 3, CURATED)
    b = generate_classic_level(CURATED + 3, CURATED)
    assert a == b


def test_classic_and_exact_do_not_always_generate_the_same_capacities():
    # not a hard requirement, just confirms the two modes' seed offsets
    # actually differentiate them rather than accidentally aliasing
    differed = any(
        generate_classic_level(i, CURATED).capacities
        != generate_exact_level(i, CURATED).capacities
        for i in SAMPLE_INDICES
    )
    assert differed


def test_min_depth_by_amount_picks_the_shortest_path_to_each_amount():
    # amount 5 appears at depth 1 in one state and depth 4 in another --
    # the real difficulty of targeting 5 is the *shorter* of the two,
    # since ClassicPuzzle wins the instant any jug first holds it, not
    # whichever state happens to contain it deepest
    states = {(0, 0, 0): 0, (5, 0, 0): 1, (2, 5, 0): 4}
    assert _min_depth_by_amount(states)[5] == 1


def test_base_capacity_does_not_shrink_as_the_index_grows():
    # difficulty should trend up, not down, the further past the curated
    # levels you go -- capacities are the simplest proxy for that trend
    firsts = [
        generate_classic_level(i, CURATED).capacities[0]
        for i in range(CURATED, CURATED + 10)
    ]
    assert firsts == sorted(firsts)
