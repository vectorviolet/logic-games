#!/usr/bin/env python3
"""Reports the actual difficulty curve traffic_jam_generator.generate_level()
produces: for a spread of level indices (every CURATED_LEVELS index, plus
a spread of procedurally-generated ones past that), the real minimum move
count -- via min_moves_to_solved(), the *correct* measure (see its own
docstring for why a naive single-source distance is not the same thing
and can badly overstate difficulty) -- and how long generation took.

Rerun this after changing any of traffic_jam_generator.py's tuning constants
(_BASE_DESIRED_DEPTH, _MAX_DESIRED_DEPTH, _ATTEMPTS, _SECONDS_PER_ATTEMPT,
_MAX_EXTRA_VEHICLES) to see the real effect on *procedurally generated*
levels before trusting it. CURATED_LEVELS' own depths are independently
re-verified by scripts/verify_traffic_jam_levels.py instead.

Usage: uv run python scripts/tune_traffic_jam_difficulty.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from traffic_jam_generator import (
    CURATED_LEVELS,
    GRID_SIZE,
    TARGET_EXIT_BONUS,
    generate_level,
)  # noqa: E402
from traffic_jam_solver import min_moves_to_solved, reachable_states  # noqa: E402

PROCEDURAL_SAMPLE_INDICES = [0, 1, 2, 5, 10, 20, 30, 50]
SAMPLE_INDICES = list(range(len(CURATED_LEVELS))) + [
    len(CURATED_LEVELS) + i for i in PROCEDURAL_SAMPLE_INDICES
]
#: generous re-verification budget -- unlike generate_level's own per-attempt
#: search, this only runs once per sampled index, purely to report the real
#: minimum, so it can afford to look much harder than generation itself does
_VERIFY_SECONDS = 1.0


def main() -> int:
    print(
        f"{'level':>6} {'curated?':>8} {'vehicles':>8} {'real min moves':>15} {'gen time':>10}"
    )
    total_time = 0.0
    for index in SAMPLE_INDICES:
        t0 = time.perf_counter()
        level = generate_level(index)
        gen_time = time.perf_counter() - t0
        total_time += gen_time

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
        real_min = true_depths.get(level.start, "unverified*")
        curated = "yes" if index < len(CURATED_LEVELS) else "no"

        print(
            f"{index:>6} {curated:>8} {len(level.vehicles):>8} {real_min!s:>15} {gen_time:>9.3f}s"
        )

    print(
        f"\ntotal generation time for {len(SAMPLE_INDICES)} samples: {total_time:.2f}s"
    )
    print(
        "* means _VERIFY_SECONDS ran out before finding any solved state within reach --"
    )
    print(
        "  would mean an unsolvable board if it ever happens for real (generate_level"
    )
    print(
        "  guarantees solvability by construction, so this should never actually print)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
