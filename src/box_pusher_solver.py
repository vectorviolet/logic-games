"""Box Pusher's own box-pushing rules and the BFS techniques built on top of
them: reachable_states() (forward, push-based -- the true minimum-pushes
difficulty measure, used to verify a level and to score a generated one)
and pull_moves() (the reverse of a push, used only by box_pusher_generator.py
to build a guaranteed-solvable starting position by working backward from
the goal).

Both use the standard "macro-move" trick push-puzzle solvers rely on to
keep the state space small: walking between actions is free (a flood fill,
not a search dimension), so only push (or, for generation, pull) actions
count as state transitions, and two player positions in the same walkable
region are the same macro-state. Unlike Traffic Jam, Box Pusher's win condition
(the box set exactly equals the target set) has no equivalent ambiguity --
so, unlike traffic_jam_solver.min_moves_to_solved, a single forward BFS's own
distance to the first boxes == targets state it finds already is the true
minimum push count, no correction pass needed.
"""

from __future__ import annotations

import time
from collections import deque

Cell = tuple[int, int]
#: a macro-state -- boxes plus a *canonical* player position (see
#: canonical_player()), not the player's raw position, so two states that
#: only differ in exactly where the player is standing within the same
#: walkable region dedup to the same key
State = tuple[frozenset[Cell], Cell]

_DIRECTIONS: tuple[Cell, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))


def in_bounds(cell: Cell, width: int, height: int) -> bool:
    row, col = cell
    return 0 <= row < height and 0 <= col < width


def is_free(
    cell: Cell, walls: frozenset[Cell], boxes: frozenset[Cell], width: int, height: int
) -> bool:
    return in_bounds(cell, width, height) and cell not in walls and cell not in boxes


def reachable_region(
    walls: frozenset[Cell], boxes: frozenset[Cell], width: int, height: int, start: Cell
) -> frozenset[Cell]:
    """Every cell the player can walk to from `start` without crossing a
    wall or a box -- boxes block walking but only pushing moves them."""
    seen = {start}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        for dr, dc in _DIRECTIONS:
            nxt = (cell[0] + dr, cell[1] + dc)
            if nxt not in seen and is_free(nxt, walls, boxes, width, height):
                seen.add(nxt)
                queue.append(nxt)
    return frozenset(seen)


def canonical_player(region: frozenset[Cell]) -> Cell:
    """A single deterministic representative of a whole walkable region --
    two states with the same boxes and a player anywhere in the same
    region are the same macro-state, so BFS dedup keys on this instead of
    the raw player position."""
    return min(region)


def push_moves(
    walls: frozenset[Cell],
    boxes: frozenset[Cell],
    width: int,
    height: int,
    player: Cell,
) -> list[tuple[Cell, Cell, Cell]]:
    """Every legal push from the current (boxes, player) macro-state, as
    (box_from, box_to, player_destination). A push in direction (dr, dc)
    needs the player standing somewhere reachable one cell behind the box
    (box_from - dir) and the cell one past the box (box_from + dir) free --
    the player ends up standing where the box used to be."""
    region = reachable_region(walls, boxes, width, height, player)
    moves = []
    for box in boxes:
        for dr, dc in _DIRECTIONS:
            behind = (box[0] - dr, box[1] - dc)
            ahead = (box[0] + dr, box[1] + dc)
            if behind in region and is_free(ahead, walls, boxes, width, height):
                moves.append((box, ahead, box))
    return moves


def pull_moves(
    walls: frozenset[Cell],
    boxes: frozenset[Cell],
    width: int,
    height: int,
    player: Cell,
) -> list[tuple[Cell, Cell, Cell]]:
    """The reverse of push_moves(), used only for generation: for every
    reachable cell P with a box immediately behind it (at P - dir) and a
    free cell immediately ahead (at P + dir), pulling moves that box to P
    and the player to P + dir. Reversing a sequence of pulls back to a
    push sequence is exactly how box_pusher_generator.py builds a starting
    position that's solvable *by construction* -- see its own docstring."""
    region = reachable_region(walls, boxes, width, height, player)
    moves = []
    for cell in region:
        for dr, dc in _DIRECTIONS:
            behind = (cell[0] - dr, cell[1] - dc)
            ahead = (cell[0] + dr, cell[1] + dc)
            if behind in boxes and is_free(ahead, walls, boxes, width, height):
                moves.append((behind, cell, ahead))
    return moves


def is_solved(boxes: frozenset[Cell], targets: frozenset[Cell]) -> bool:
    return boxes == targets


def reachable_states(
    walls: frozenset[Cell],
    width: int,
    height: int,
    start_boxes: frozenset[Cell],
    start_player: Cell,
    max_states: int | None = None,
    max_seconds: float | None = None,
    max_nodes: int | None = None,
) -> dict[State, int]:
    """Forward BFS over push-moves from the real starting position,
    canonical-player-deduped. Distance is in *pushes* -- walking between
    pushes is free, matching how push-puzzle difficulty is normally measured
    (see the module docstring).

    Three optional limits cut the search short. `max_nodes` stops after
    expanding that many states: a count of work, so the result depends only
    on the inputs, never on machine speed -- which is what the seeded level
    generator needs. `max_seconds` stops after that much wall-clock time and
    is for offline tools and tests only, since a result cut off by the clock
    differs from machine to machine. `max_states` caps the number of
    *discovered* states."""
    deadline = time.perf_counter() + max_seconds if max_seconds is not None else None
    start_region = reachable_region(walls, start_boxes, width, height, start_player)
    start_key = (start_boxes, canonical_player(start_region))
    dist = {start_key: 0}
    queue = deque([start_key])
    expanded = 0
    while queue:
        if deadline is not None and time.perf_counter() >= deadline:
            break
        if max_nodes is not None and expanded >= max_nodes:
            break
        boxes, player = queue.popleft()
        expanded += 1
        for box_from, box_to, new_player in push_moves(
            walls, boxes, width, height, player
        ):
            new_boxes = frozenset((boxes - {box_from}) | {box_to})
            region = reachable_region(walls, new_boxes, width, height, new_player)
            key = (new_boxes, canonical_player(region))
            if key not in dist:
                dist[key] = dist[(boxes, player)] + 1
                if max_states is not None and len(dist) >= max_states:
                    return dist
                queue.append(key)
    return dist


def min_pushes_to_solve(
    walls: frozenset[Cell],
    targets: frozenset[Cell],
    width: int,
    height: int,
    start_boxes: frozenset[Cell],
    start_player: Cell,
    max_states: int | None = None,
    max_seconds: float | None = None,
    max_nodes: int | None = None,
) -> int | None:
    """True minimum push count to reach boxes == targets from the given
    start, or None if no solved state was found within the given budget
    (see reachable_states() for the three kinds of limit)."""
    states = reachable_states(
        walls,
        width,
        height,
        start_boxes,
        start_player,
        max_states=max_states,
        max_seconds=max_seconds,
        max_nodes=max_nodes,
    )
    best = None
    for (boxes, _player), dist in states.items():
        if is_solved(boxes, targets) and (best is None or dist < best):
            best = dist
    return best
