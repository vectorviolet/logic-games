"""BFS over the classic water-jug pour-only rule: from every jug empty
except jug 0 (full), find every state reachable by pouring one jug into
another (source empties or target fills, whichever comes first -- no tap,
no drain). Shared by scripts/solve_levels.py (verifying hand-picked levels)
and level_generator.py (only ever handing out targets it already proved
reachable this same way).
"""

from __future__ import annotations

from collections import deque


def reachable_states(capacities: tuple[int, ...]) -> dict[tuple[int, ...], int]:
    """Maps every reachable state to the fewest pours needed to reach it."""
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
                moved = list(state)
                moved[i] -= amount
                moved[j] += amount
                nxt = tuple(moved)
                if nxt not in dist:
                    dist[nxt] = dist[state] + 1
                    queue.append(nxt)
    return dist
