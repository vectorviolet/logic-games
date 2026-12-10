#!/usr/bin/env python3
"""Reports the actual difficulty curve box_pusher_generator.generate_level()
produces: for a spread of level indices, the real minimum push count (via
min_pushes_to_solve() -- see box_pusher_solver.py's own docstring for why,
unlike Traffic Jam, this single measure is already the true difficulty, no
correction pass needed) and how long generation took.

Rerun this after changing any of box_pusher_generator.py's tuning constants
(_BASE_DESIRED_PUSHES, _MAX_DESIRED_PUSHES, _ATTEMPTS, _VERIFY_NODES,
_MAX_BOXES) to see the real effect before trusting it.

Usage: uv run python scripts/tune_box_pusher_difficulty.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from box_pusher_generator import generate_level  # noqa: E402
from box_pusher_solver import min_pushes_to_solve  # noqa: E402

SAMPLE_INDICES = [0, 1, 2, 3, 5, 8, 12, 16, 20, 25, 30, 40, 50, 75, 100]
#: generous re-verification budget -- unlike generate_level's own per-attempt
#: search, this only runs once per sampled index, purely to report the real
#: minimum, so it can afford to look much harder than generation itself does
_VERIFY_SECONDS = 2.0


def main() -> int:
    print(
        f"{'level':>6} {'room':>7} {'boxes':>6} {'real min pushes':>16} {'gen time':>10}"
    )
    total_time = 0.0
    for index in SAMPLE_INDICES:
        t0 = time.perf_counter()
        level = generate_level(index)
        gen_time = time.perf_counter() - t0
        total_time += gen_time

        real_min = min_pushes_to_solve(
            level.walls,
            level.targets,
            level.width,
            level.height,
            level.boxes,
            level.player,
            max_seconds=_VERIFY_SECONDS,
        )
        room = f"{level.width}x{level.height}"
        print(
            f"{index:>6} {room:>7} {len(level.targets):>6} {real_min!s:>16} {gen_time:>9.3f}s"
        )

    print(
        f"\ntotal generation time for {len(SAMPLE_INDICES)} samples: {total_time:.2f}s"
    )
    print(
        "'None' means the script's _VERIFY_SECONDS ran out before finding any solved state within reach --"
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
