"""BFS over Rush Hour board states: from a starting arrangement of vehicles
(fixed orientation/length, only position varies), find every reachable
board state by sliding one vehicle at a time to any position currently
clear along its own axis -- a "macro-move," exactly one drag-and-release in
the game's own mechanic, the same way solver.py's pours-until-empty/full
are one move for Water Jug. Shared by rush_hour_generator.py (only ever
handing out boards it already proved solvable this same way) and
rush_hour_board.py (computing how far a vehicle can currently slide, to
clamp a drag -- only one vehicle ever moves at a time, so this is cheap to
recompute fresh at pickup time rather than caching it).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Vehicle:
    orientation: str  # "H" (row fixed, column varies) or "V" (column fixed, row varies)
    length: int  # 2 or 3


Position = tuple[int, int]  # (row, col) of the vehicle's top-left / left-most cell
State = tuple[Position, ...]  # one position per vehicle -- vehicle 0 is always the target


def occupied_cells(vehicle: Vehicle, pos: Position) -> list[Position]:
    row, col = pos
    if vehicle.orientation == "H":
        return [(row, col + i) for i in range(vehicle.length)]
    return [(row + i, col) for i in range(vehicle.length)]


def _occupied_set(vehicles: tuple[Vehicle, ...], state: State, exclude: int) -> set[Position]:
    cells: set[Position] = set()
    for i, (vehicle, pos) in enumerate(zip(vehicles, state)):
        if i != exclude:
            cells.update(occupied_cells(vehicle, pos))
    return cells


def movable_range(vehicles: tuple[Vehicle, ...], state: State, index: int, grid_size: int) -> tuple[int, int]:
    """The inclusive [low, high] coordinate (column for a horizontal vehicle,
    row for a vertical one) `vehicles[index]` could occupy right now, sliding
    through whatever's currently clear -- always includes its current
    coordinate, even if nothing else is reachable in either direction."""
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
    while c + vehicle.length - 1 < grid_size:
        front = (row, c + vehicle.length - 1) if vehicle.orientation == "H" else (c + vehicle.length - 1, col)
        if front in occupied:
            break
        high = c
        c += 1

    return low, high


def moves_for_vehicle(vehicles: tuple[Vehicle, ...], state: State, index: int, grid_size: int) -> list[Position]:
    vehicle = vehicles[index]
    row, col = state[index]
    low, high = movable_range(vehicles, state, index, grid_size)
    current = col if vehicle.orientation == "H" else row
    moves = []
    for coord in range(low, high + 1):
        if coord == current:
            continue
        moves.append((row, coord) if vehicle.orientation == "H" else (coord, col))
    return moves


def reachable_states(vehicles: tuple[Vehicle, ...], start: State, grid_size: int,
                       max_states: int | None = None) -> dict[State, int]:
    """Maps every reachable state to the fewest macro-moves needed to reach
    it. An open board (few vehicles relative to the grid) can have a
    reachable-state space many times larger than a cramped one regardless of
    vehicle *count* -- `max_states`, when given, stops expanding once that
    many states have been discovered and returns whatever's found so far
    rather than continuing to explore what could be tens of thousands of
    states. BFS explores in order of increasing move count, so a solution
    within a reasonable number of moves is still found well before any cap
    worth setting would trigger -- this only ever cuts off the long tail of
    "many more moves are reachable but not obviously useful ones," which is
    exactly the case a level generator wants to abandon and retry anyway."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        for i in range(len(vehicles)):
            for new_pos in moves_for_vehicle(vehicles, state, i, grid_size):
                new_state = state[:i] + (new_pos,) + state[i + 1:]
                if new_state not in dist:
                    dist[new_state] = dist[state] + 1
                    if max_states is not None and len(dist) >= max_states:
                        return dist
                    queue.append(new_state)
    return dist


def is_solved(vehicles: tuple[Vehicle, ...], state: State, grid_size: int) -> bool:
    """The target (vehicle 0, always horizontal) has reached the exit wall."""
    target = vehicles[0]
    _row, col = state[0]
    return col + target.length - 1 == grid_size - 1
