#!/usr/bin/env python3
"""One-time offline search for genuinely hard Traffic Jam boards to curate
as real levels (mirrors why Water Jug ships a curated CLASSIC_LEVELS list
instead of relying on generation alone -- see traffic_jam_generator.py's
module docstring for the full story of why *on-the-fly* generation can't
reliably escalate difficulty here).

Tries a large number of random placements across a spread of vehicle
counts, scores each by its true minimum-moves-to-win (the same corrected
multi-source-BFS measure traffic_jam_generator.py itself uses), and prints
the best board found at each depth as a ready-to-paste TrafficJamLevel
literal. This is a dev tool, not part of the game -- it can afford to
spend real wall-clock time (several minutes) that generate_level() itself
never could.

Usage: uv run python scripts/find_traffic_jam_boards.py
"""

from __future__ import annotations

import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from traffic_jam_generator import GRID_SIZE, TARGET_EXIT_BONUS, _place_vehicles_solved  # noqa: E402
from traffic_jam_solver import State, Vehicle, min_moves_to_solved, reachable_states  # noqa: E402

_EXTRA_COUNTS = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
_TRIES_PER_COUNT = 250
_SEARCH_SECONDS = 0.03
_CORRECTION_SECONDS = 0.15


def main() -> int:
    best_by_depth: dict[int, tuple[tuple[Vehicle, ...], State]] = {}
    rng = random.Random(0xBEEF)
    t0 = time.perf_counter()
    tried = 0

    for extra in _EXTRA_COUNTS:
        for _ in range(_TRIES_PER_COUNT):
            tried += 1
            vehicles, solved_state = _place_vehicles_solved(rng, extra)
            states = reachable_states(
                vehicles,
                solved_state,
                GRID_SIZE,
                target_exit_bonus=TARGET_EXIT_BONUS,
                max_seconds=_SEARCH_SECONDS,
            )
            true_depths = min_moves_to_solved(
                vehicles,
                states,
                GRID_SIZE,
                TARGET_EXIT_BONUS,
                max_seconds=_CORRECTION_SECONDS,
            )
            candidates = {s: d for s, d in true_depths.items() if d > 0}
            if not candidates:
                continue
            start = max(candidates, key=lambda s: candidates[s])
            depth = candidates[start]
            if depth not in best_by_depth:
                best_by_depth[depth] = (vehicles, start)

    elapsed = time.perf_counter() - t0
    print(
        f"# Tried {tried} placements in {elapsed:.1f}s -- found depths: {sorted(best_by_depth)}\n"
    )
    print("CURATED_LEVELS: tuple[TrafficJamLevel, ...] = (")
    for depth in sorted(best_by_depth):
        vehicles, start = best_by_depth[depth]
        vehicles_src = ", ".join(
            f'Vehicle("{v.orientation}", {v.length})' for v in vehicles
        )
        start_src = ", ".join(str(pos) for pos in start)
        print(f"    # true minimum: {depth} moves, {len(vehicles)} vehicles")
        print(f"    TrafficJamLevel(({vehicles_src}), ({start_src})),")
    print(")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
