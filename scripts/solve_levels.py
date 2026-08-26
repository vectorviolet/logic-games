#!/usr/bin/env python3
"""Verify every level in src/levels.py is actually reachable by pouring
jug 0's contents around (no tap, no drain) -- run this after editing
levels.py before trusting a new level is winnable.

Usage: uv run python scripts/solve_levels.py
"""

from __future__ import annotations

import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from levels import CLASSIC_LEVELS, EXACT_LEVELS  # noqa: E402


def reachable_states(capacities: tuple[int, ...]) -> dict[tuple[int, ...], int]:
    start = (capacities[0],) + (0,) * (len(capacities) - 1)
    dist = {start: 0}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        for i in range(len(capacities)):
            for j in range(len(capacities)):
                if i == j:
                    continue
                amount = min(state[i], capacities[j] - state[j])
                if amount == 0:
                    continue
                nxt = list(state)
                nxt[i] -= amount
                nxt[j] += amount
                nxt = tuple(nxt)
                if nxt not in dist:
                    dist[nxt] = dist[state] + 1
                    queue.append(nxt)
    return dist


def main() -> int:
    ok = True

    for level in CLASSIC_LEVELS:
        states = reachable_states(level.capacities)
        hits = sorted((s, d) for s, d in states.items() if level.target_liters in s)
        solved = bool(hits)
        ok &= solved
        best = min(hits, key=lambda sd: sd[1]) if hits else None
        print(f"[classic] {level.name:>12}  target={level.target_liters:<3} "
              f"{'OK' if solved else 'UNREACHABLE'}"
              + (f"  (e.g. {best[0]} in {best[1]} moves)" if best else ""))

    for level in EXACT_LEVELS:
        states = reachable_states(level.capacities)
        depth = states.get(level.targets)
        solved = depth is not None
        ok &= solved
        print(f"[exact]   {level.name:>12}  target={level.targets}  "
              f"{'OK' if solved else 'UNREACHABLE'}"
              + (f"  ({depth} moves)" if solved else ""))

    if not ok:
        print("\nSome levels are unreachable -- fix levels.py before shipping them.")
        return 1
    print("\nAll levels solvable.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
