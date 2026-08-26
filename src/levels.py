"""Level definitions for both puzzle modes.

Jug 0 always starts full, every other jug starts empty, and jugs are only
ever poured *into each other* -- there's no tap to refill from or drain to
dump into. That means the total amount of water is fixed at capacities[0]
for the whole level, which constrains what targets are even reachable:

- Every ClassicLevel.target_liters must be achievable by *some* jug, and
  every ExactLevel.targets tuple must sum to capacities[0] -- both were
  checked with a breadth-first search over all reachable states before
  being added below (see scripts/solve_levels.py).
- A 2-jug level has almost no reachable states at all under this rule (no
  tap/drain means there's nowhere for the "remainder" to go), so every
  level here uses 3 jugs.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ClassicLevel:
    """Mode 1 (Free Target): get `target_liters` into *any* jug."""
    name: str
    capacities: tuple[int, ...]
    target_liters: int


@dataclass(frozen=True)
class ExactLevel:
    """Mode 2 (Exact Split): match `targets[i]` in jug i, for every jug at once."""
    name: str
    capacities: tuple[int, ...]
    targets: tuple[int, ...]


CLASSIC_LEVELS: tuple[ClassicLevel, ...] = (
    ClassicLevel("12 - 3 - 8", (12, 3, 8), target_liters=6),
    ClassicLevel("8 - 5 - 3", (8, 5, 3), target_liters=4),
    ClassicLevel("10 - 7 - 4", (10, 7, 4), target_liters=1),
)

EXACT_LEVELS: tuple[ExactLevel, ...] = (
    ExactLevel("12 - 3 - 8", (12, 3, 8), targets=(6, 3, 3)),
    ExactLevel("8 - 5 - 3", (8, 5, 3), targets=(2, 3, 3)),
    ExactLevel("10 - 7 - 4", (10, 7, 4), targets=(2, 4, 4)),
)
