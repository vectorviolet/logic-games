"""Procedural levels for once the curated lists in levels.py run out.

Every generated level is picked from a BFS over its own capacities (via
solver.reachable_states), the exact same check scripts/solve_levels.py runs
against the hand-picked ones -- so a generated level is solvable *by
construction*, never just hoped to be. Generation is deterministic in the
level index (and which mode it's for), so revisiting "level 12" -- via
Prev/Next, a reload, or a fresh process reading the same save file -- always
regenerates the exact same puzzle rather than a new random one.
"""

from __future__ import annotations

import random

from levels import ClassicLevel, ExactLevel
from solver import reachable_states

_MIN_BASE_CAPACITY = 12
_GROWTH_PER_LEVEL = 3
_MAX_BASE_CAPACITY = 60
#: how many pours the target should ideally take, before scaling with how
#: far past the curated levels we are -- picks up roughly where the hardest
#: hand-picked level (13-9-5, an 11-move classic target) leaves off
_BASE_DESIRED_DEPTH = 11
_CAPACITY_ATTEMPTS = 25
_MIN_INTERESTING_STATES = 6


def _capacities_for(base: int, rng: random.Random) -> tuple[int, int, int]:
    for _ in range(_CAPACITY_ATTEMPTS):
        low, high = 2, max(3, base - 1)
        cap1 = rng.randint(low, high)
        cap2 = rng.randint(low, high)
        if len({base, cap1, cap2}) == 3:
            return (base, cap1, cap2)
    # exceedingly unlikely with base >= 12, but stay deterministic and valid
    return (base, max(2, base - 1), max(2, base // 2))


def _generate(
    index: int, curated_count: int, seed_offset: int
) -> tuple[tuple[int, int, int], dict[tuple[int, ...], int]]:
    generated_index = max(0, index - curated_count)
    base = min(
        _MAX_BASE_CAPACITY, _MIN_BASE_CAPACITY + _GROWTH_PER_LEVEL * generated_index
    )
    desired_depth = _BASE_DESIRED_DEPTH + generated_index
    rng = random.Random(index * 2 + seed_offset)

    best: tuple[tuple[int, int, int], dict[tuple[int, ...], int]] | None = None
    best_depth = -1
    last: tuple[tuple[int, int, int], dict[tuple[int, ...], int]] | None = None
    for _ in range(_CAPACITY_ATTEMPTS):
        capacities = _capacities_for(base, rng)
        states = reachable_states(capacities)
        last = (capacities, states)
        if len(states) < _MIN_INTERESTING_STATES:
            continue
        max_depth = max(states.values())
        if max_depth > best_depth:
            best, best_depth = (capacities, states), max_depth
        if max_depth >= desired_depth:
            return capacities, states
    # every attempt undershot _MIN_INTERESTING_STATES (should be exceedingly
    # rare for base >= 12) -- fall back to the best/last one found rather
    # than ever handing back an empty states dict
    assert last is not None  # _CAPACITY_ATTEMPTS is at least 1
    return best if best is not None else last


def _name_for(capacities: tuple[int, ...]) -> str:
    return " - ".join(str(c) for c in capacities)


def _pick_closest_depth[K](candidates: dict[K, int], desired_depth: int) -> K:
    """Prefers the candidate whose depth is closest to `desired_depth`,
    breaking ties toward the harder (deeper) one."""
    return max(
        candidates,
        key=lambda key: (-abs(candidates[key] - desired_depth), candidates[key]),
    )


def _min_depth_by_amount(states: dict[tuple[int, ...], int]) -> dict[int, int]:
    """For every nonzero amount appearing in any reachable state, the
    fewest pours needed to first make *some* jug hold it. A Free Target
    level is "solved" the instant *any* jug first holds the target (see
    ClassicPuzzle._check_solved()), so this -- the shortest path to any
    state containing the amount, not the longest -- is the real difficulty
    of picking it as a target. scripts/solve_levels.py already measures
    the curated levels' own difficulty the same way (its own
    `best = min(hits, ...)`), so this matches that, not merely mirrors it."""
    depth_by_amount: dict[int, int] = {}
    for state, depth in states.items():
        for amount in state:
            if amount == 0:
                continue
            current = depth_by_amount.get(amount)
            if current is None or depth < current:
                depth_by_amount[amount] = depth
    return depth_by_amount


def generate_classic_level(index: int, curated_count: int) -> ClassicLevel:
    capacities, states = _generate(index, curated_count, seed_offset=0)
    desired_depth = _BASE_DESIRED_DEPTH + max(0, index - curated_count)

    target = _pick_closest_depth(_min_depth_by_amount(states), desired_depth)
    return ClassicLevel(_name_for(capacities), capacities, target_liters=target)


def generate_exact_level(index: int, curated_count: int) -> ExactLevel:
    capacities, states = _generate(index, curated_count, seed_offset=1)
    desired_depth = _BASE_DESIRED_DEPTH + max(0, index - curated_count)

    # states always has at least the (trivial, depth-0) start state; exclude
    # it so an exact target is never just "don't touch anything"
    non_trivial = {state: depth for state, depth in states.items() if depth > 0}
    target = _pick_closest_depth(non_trivial, desired_depth)
    return ExactLevel(_name_for(capacities), capacities, targets=target)
