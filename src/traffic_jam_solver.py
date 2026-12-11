"""BFS over Traffic Jam board states: from a starting arrangement of vehicles
(fixed orientation/length, only position varies), find every reachable
board state by sliding one vehicle at a time to any position currently
clear along its own axis -- a "macro-move," exactly one drag-and-release in
the game's own mechanic, the same way solver.py's pours-until-empty/full
are one move for Water Jug. Shared by traffic_jam_generator.py (only ever
handing out boards it already proved solvable this same way) and
traffic_jam_board.py (computing how far a vehicle can currently slide, to
clamp a drag -- only one vehicle ever moves at a time, so this is cheap to
recompute fresh at pickup time rather than caching it).
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Vehicle:
    orientation: str  # "H" (row fixed, column varies) or "V" (column fixed, row varies)
    length: int  # 2 or 3


Position = tuple[int, int]  # (row, col) of the vehicle's top-left / left-most cell
State = tuple[
    Position, ...
]  # one position per vehicle -- vehicle 0 is always the target


def occupied_cells(vehicle: Vehicle, pos: Position) -> list[Position]:
    row, col = pos
    if vehicle.orientation == "H":
        return [(row, col + i) for i in range(vehicle.length)]
    return [(row + i, col) for i in range(vehicle.length)]


def _occupied_set(
    vehicles: tuple[Vehicle, ...], state: State, exclude: int
) -> set[Position]:
    cells: set[Position] = set()
    for i, (vehicle, pos) in enumerate(zip(vehicles, state, strict=True)):
        if i != exclude:
            cells.update(occupied_cells(vehicle, pos))
    return cells


def movable_range(
    vehicles: tuple[Vehicle, ...],
    state: State,
    index: int,
    grid_size: int,
    exit_bonus: int = 0,
) -> tuple[int, int]:
    """The inclusive [low, high] coordinate (column for a horizontal vehicle,
    row for a vertical one) `vehicles[index]` could occupy right now, sliding
    through whatever's currently clear -- always includes its current
    coordinate, even if nothing else is reachable in either direction.

    `exit_bonus` lets this vehicle slide up to that many cells past the
    grid's far edge (right for horizontal, down for vertical) -- used for
    Traffic Jam's target vehicle, which is allowed to partially drive off the
    board through the exit. Every other vehicle passes exit_bonus=0 and
    stays strictly bounded by the grid; no extra collision handling is
    needed for cells past the edge since `occupied` (built from real,
    in-grid positions) never contains one anyway."""
    vehicle = vehicles[index]
    row, col = state[index]
    occupied = _occupied_set(vehicles, state, index)
    current = col if vehicle.orientation == "H" else row

    low = current
    c = current - 1
    while c >= 0:
        cell = (row, c) if vehicle.orientation == "H" else (c, col)
        if cell in occupied:
            break
        low = c
        c -= 1

    high = current
    c = current + 1
    while c + vehicle.length - 1 < grid_size + exit_bonus:
        front = (
            (row, c + vehicle.length - 1)
            if vehicle.orientation == "H"
            else (c + vehicle.length - 1, col)
        )
        if front in occupied:
            break
        high = c
        c += 1

    return low, high


def moves_for_vehicle(
    vehicles: tuple[Vehicle, ...],
    state: State,
    index: int,
    grid_size: int,
    exit_bonus: int = 0,
) -> list[Position]:
    vehicle = vehicles[index]
    row, col = state[index]
    low, high = movable_range(vehicles, state, index, grid_size, exit_bonus)
    current = col if vehicle.orientation == "H" else row
    moves = []
    for coord in range(low, high + 1):
        if coord == current:
            continue
        moves.append((row, coord) if vehicle.orientation == "H" else (coord, col))
    return moves


def reachable_states(
    vehicles: tuple[Vehicle, ...],
    start: State,
    grid_size: int,
    max_states: int | None = None,
    target_exit_bonus: int = 0,
    max_seconds: float | None = None,
    max_nodes: int | None = None,
) -> dict[State, int]:
    """Maps every reachable state to the fewest macro-moves needed to reach
    it. An open board (few vehicles relative to the grid) can have a
    reachable-state space many times larger than a cramped one regardless of
    vehicle *count*, and -- unlike Water Jug, where the whole point is
    exhaustively cataloguing every reachable amount -- a Traffic Jam level
    generator specifically wants the *deepest* states a board offers, which
    tend to only turn up after exploring deep into a large space. A flat
    `max_states` cap cuts every board off at the same point regardless of
    how large its own space actually is, throwing away exactly the states
    that would make a board worth using; `max_nodes`, when given, instead
    stops after expanding that many states, so a small board still explores
    to completion quickly while a large one spends the same amount of work
    going as deep as it can. Because it counts work rather than time, the
    result depends only on the inputs -- never on how fast or how busy the
    machine is -- which is what a seeded level generator needs.
    `max_seconds` does the same with wall-clock time (checked once per
    dequeued state, not per move, to keep the clock's overhead negligible);
    it is for offline tools only, since a result cut off by the clock
    differs from machine to machine. `max_states` is a hard cap on the
    number of *discovered* states (traffic_jam_board.py's own drag-clamping
    call never sets any of the three, since a single vehicle's reachable
    stops within one row/column is tiny)."""
    deadline = time.perf_counter() + max_seconds if max_seconds is not None else None
    dist = {start: 0}
    queue = deque([start])
    expanded = 0
    while queue:
        if deadline is not None and time.perf_counter() >= deadline:
            break
        if max_nodes is not None and expanded >= max_nodes:
            break
        state = queue.popleft()
        expanded += 1
        for i in range(len(vehicles)):
            bonus = target_exit_bonus if i == 0 else 0
            for new_pos in moves_for_vehicle(vehicles, state, i, grid_size, bonus):
                new_state = state[:i] + (new_pos,) + state[i + 1 :]
                if new_state not in dist:
                    dist[new_state] = dist[state] + 1
                    if max_states is not None and len(dist) >= max_states:
                        return dist
                    queue.append(new_state)
    return dist


def is_solved(vehicles: tuple[Vehicle, ...], state: State, grid_size: int) -> bool:
    """At least half the target (vehicle 0, always horizontal) has driven
    past the exit wall -- reaching the wall flush isn't enough on its own."""
    target = vehicles[0]
    _row, col = state[0]
    exited_cells = col + target.length - grid_size
    return exited_cells >= (target.length + 1) // 2  # ceil(length / 2)


def min_moves_to_solved(
    vehicles: tuple[Vehicle, ...],
    states: dict[State, int],
    grid_size: int,
    target_exit_bonus: int = 0,
    max_seconds: float | None = None,
    max_nodes: int | None = None,
) -> dict[State, int]:
    """For every state in `states` (typically reachable_states()'s own
    output -- only the keys matter, its distances are ignored here), the
    true fewest moves to reach *some* solved state, restricted to moving
    between states already in `states`.

    This is not the same thing as `states`' own per-state distances when
    `states` was rooted at one specific solved arrangement: is_solved()
    only checks the target's own position, never the other vehicles', so
    many different arrangements of the *other* vehicles can all count as
    "solved" too. A state can be far (by move count) from the one solved
    arrangement a search happened to start from while sitting right next
    to a *different* solved arrangement -- reachable_states()'s distances
    would wrongly report the former as the difficulty, when the real
    minimum a player would find is the latter, much shorter, path. Fixing
    that takes a multi-source BFS seeded from every solved state actually
    present in `states`, expanding backward from all of them at once,
    exactly as this does -- a single-source search from one arbitrary
    solved state can't distinguish "far from this specific arrangement"
    from "genuinely hard to solve," and traffic_jam_generator.py's difficulty
    search needs the latter.

    `max_nodes`, when given, stops after expanding that many states (a
    count of work, so the result never depends on machine speed);
    `max_seconds` stops once that much wall-clock time has passed (checked
    once per dequeued state, offline tools only). Every state in `states`
    is guaranteed reachable already (that's what produced it), so a state
    left unexpanded here just keeps whatever distance a partial search
    leaves it with (never too low, possibly too high) rather than this
    call running unbounded."""
    deadline = time.perf_counter() + max_seconds if max_seconds is not None else None
    dist: dict[State, int] = {}
    queue: deque[State] = deque()
    for state in states:
        if is_solved(vehicles, state, grid_size):
            dist[state] = 0
            queue.append(state)

    expanded = 0
    while queue:
        if deadline is not None and time.perf_counter() >= deadline:
            break
        if max_nodes is not None and expanded >= max_nodes:
            break
        state = queue.popleft()
        expanded += 1
        for i in range(len(vehicles)):
            bonus = target_exit_bonus if i == 0 else 0
            for new_pos in moves_for_vehicle(vehicles, state, i, grid_size, bonus):
                new_state = state[:i] + (new_pos,) + state[i + 1 :]
                if new_state in states and new_state not in dist:
                    dist[new_state] = dist[state] + 1
                    queue.append(new_state)
    return dist
