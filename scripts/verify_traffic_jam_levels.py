#!/usr/bin/env python3
"""Verifies every level in traffic_jam_generator.CURATED_LEVELS: solvable,
not already solved at the start, no overlapping vehicles, and -- unlike
Water Jug's scripts/solve_levels.py, which only needs a single BFS since
Water Jug's win condition has no equivalent ambiguity -- the *exact*
minimum move count via the same corrected (not merely distance-to-one-
arrangement) measure traffic_jam_generator.py itself uses. Run this after
editing CURATED_LEVELS, or after re-running scripts/find_traffic_jam_boards.py,
before trusting a level's claimed difficulty.

Usage: uv run python scripts/verify_traffic_jam_levels.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from traffic_jam_generator import CURATED_LEVELS, GRID_SIZE, TARGET_EXIT_BONUS  # noqa: E402
from traffic_jam_solver import (
    is_solved,
    min_moves_to_solved,
    occupied_cells,
    reachable_states,
)  # noqa: E402

_VERIFY_SECONDS = 2.0


def main() -> int:
    ok = True
    for i, level in enumerate(CURATED_LEVELS):
        seen = set()
        overlap = False
        for vehicle, pos in zip(level.vehicles, level.start, strict=True):
            cells = occupied_cells(vehicle, pos)
            if not seen.isdisjoint(cells):
                overlap = True
            seen.update(cells)

        already_solved = is_solved(level.vehicles, level.start, GRID_SIZE)
        states = reachable_states(
            level.vehicles,
            level.start,
            GRID_SIZE,
            target_exit_bonus=TARGET_EXIT_BONUS,
            max_seconds=_VERIFY_SECONDS,
        )
        true_depths = min_moves_to_solved(
            level.vehicles,
            states,
            GRID_SIZE,
            TARGET_EXIT_BONUS,
            max_seconds=_VERIFY_SECONDS,
        )
        depth = true_depths.get(level.start)

        level_ok = (
            depth is not None and depth > 0 and not overlap and not already_solved
        )
        ok &= level_ok
        print(
            f"[{i:>2}] vehicles={len(level.vehicles):<2} true_depth={depth!s:<6} "
            f"overlap={overlap} already_solved={already_solved}  {'OK' if level_ok else 'FAILED'}"
        )

    if not ok:
        print(
            "\nSome curated levels failed verification -- fix CURATED_LEVELS before shipping them."
        )
        return 1
    print("\nAll curated levels verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
