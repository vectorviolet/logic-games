"""Procedural Rush Hour boards: a 6x6 grid, a fixed horizontal target
vehicle that must drive at least halfway through the exit on the right, and
a growing handful of other cars/trucks placed around it.

Built by placing vehicles around the *solved* arrangement (target already
partway through the exit -- see TARGET_EXIT_BONUS) and running one BFS from there
(rush_hour_solver.reachable_states) -- since every move in that solver is
reversible (sliding a vehicle clear one way is exactly as legal sliding it
back), the distance BFS reports from solved to any other state doubles as
the exact number of moves needed to solve a board that *starts* there. That
sidesteps two dead ends from earlier attempts: independently-random vehicle
placement solves in 1-3 moves almost every time (blockers rarely land in a
genuinely entangled arrangement), and even a plain "scramble via N reverse
moves from solved" doesn't fix that -- the *scramble length* is only an
upper bound on difficulty (a shortcut back to solved usually exists), and
in practice the true shortest solution from a scrambled board was just as
often 0-1 moves as a fully independent random placement's was. Searching by
real BFS distance instead of hoping a construction method produces one is
the only version of this that reliably reaches non-trivial depths.

Generation is deterministic in the level index (random.Random(index)), so
revisiting a level always regenerates the exact same board, mirroring
level_generator.py for Water Jug. Unlike Hanoi's exact 2^n-1, there's no
"optimal moves" claim in Rush Hour's own goal text -- the depth this module
searches for is a *target*, not a promise about the specific board handed
back (an open board can cap out well short of it) -- but the per-level
best-move tracking in progress.py doesn't need to know a true optimum to
work.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from rush_hour_solver import Position, State, Vehicle, is_solved, occupied_cells, reachable_states

GRID_SIZE = 6
TARGET_ROW = 2
TARGET_LENGTH = 2
#: cells the target must drive past the wall to actually win -- see
#: rush_hour_solver.is_solved(); reaching the wall flush isn't enough
TARGET_EXIT_BONUS = (TARGET_LENGTH + 1) // 2  # ceil(length / 2)
#: target's column at the true win state (flush, then TARGET_EXIT_BONUS more)
_SOLVED_COL = GRID_SIZE - TARGET_LENGTH + TARGET_EXIT_BONUS

_MIN_EXTRA_VEHICLES = 3
#: 6x6 with a 2-cell target leaves 34 cells for everything else; well short
#: of that so the board never feels like a solid traffic jam with no slack
_MAX_EXTRA_VEHICLES = 9

_BASE_DESIRED_DEPTH = 4
_MAX_DESIRED_DEPTH = 15
#: desired_depth is rarely actually reached (see the module docstring --
#: genuinely deep boards are uncommon among random placements), so most
#: generate_level() calls burn every attempt rather than early-breaking;
#: kept low so a slow level load is never more than a couple hundred ms
_ATTEMPTS = 3
#: hard cap per attempt's BFS -- an open board (few vehicles relative to the
#: grid) can reach tens of thousands of states regardless of vehicle count;
#: bailing out early treats that attempt as "found whatever it found," never
#: as a multi-second search
_MAX_STATES_PER_ATTEMPT = 1200


@dataclass(frozen=True)
class RushHourLevel:
    vehicles: tuple[Vehicle, ...]
    start: State


def _extra_vehicle_count(index: int) -> int:
    return min(_MAX_EXTRA_VEHICLES, _MIN_EXTRA_VEHICLES + index // 2)


def _place_vehicles_solved(rng: random.Random, extra_count: int) -> tuple[tuple[Vehicle, ...], State]:
    """Target already at the true win state (partway through the exit),
    other vehicles dropped randomly into whatever's left -- the fixed
    point every candidate starting board's distance is measured from. The
    target's own footprint here includes cells past the real grid (see
    TARGET_EXIT_BONUS); harmless for placing the other vehicles, since
    they're always placed within the real grid and can never collide with
    an out-of-bounds cell anyway."""
    vehicles: list[Vehicle] = [Vehicle("H", TARGET_LENGTH)]
    positions: list[Position] = [(TARGET_ROW, _SOLVED_COL)]
    occupied = set(occupied_cells(vehicles[0], positions[0]))

    placed = 0
    tries = 0
    while placed < extra_count and tries < extra_count * 15:
        tries += 1
        orientation = rng.choice(("H", "V"))
        length = rng.choice((2, 2, 3))  # cars a bit more common than trucks
        if orientation == "H":
            row = rng.randint(0, GRID_SIZE - 1)
            col = rng.randint(0, GRID_SIZE - length)
        else:
            row = rng.randint(0, GRID_SIZE - length)
            col = rng.randint(0, GRID_SIZE - 1)
        vehicle = Vehicle(orientation, length)
        cells = occupied_cells(vehicle, (row, col))
        if any(cell in occupied for cell in cells):
            continue
        vehicles.append(vehicle)
        positions.append((row, col))
        occupied.update(cells)
        placed += 1

    return tuple(vehicles), tuple(positions)


def generate_level(index: int) -> RushHourLevel:
    rng = random.Random(index)
    extra_count = _extra_vehicle_count(index)
    desired_depth = min(_MAX_DESIRED_DEPTH, _BASE_DESIRED_DEPTH + index)

    best: tuple[tuple[Vehicle, ...], State, int] | None = None
    for _ in range(_ATTEMPTS):
        vehicles, solved_state = _place_vehicles_solved(rng, extra_count)
        states = reachable_states(vehicles, solved_state, GRID_SIZE, max_states=_MAX_STATES_PER_ATTEMPT,
                                    target_exit_bonus=TARGET_EXIT_BONUS)
        # exclude every state where the target's already at the exit --
        # not just solved_state itself, since other vehicles' positions
        # don't factor into is_solved(), other explored states can satisfy
        # it too, and starting a level already "won" would be a real bug
        candidates = {s: d for s, d in states.items() if not is_solved(vehicles, s, GRID_SIZE)}
        if not candidates:
            continue
        start = min(candidates, key=lambda s: abs(candidates[s] - desired_depth))
        depth = candidates[start]
        if best is None or depth > best[2]:
            best = (vehicles, start, depth)
        if depth >= desired_depth:
            break

    if best is None:
        # exceedingly unlikely -- every attempt's target came out boxed in
        # place immediately. Fall back to the target alone, always free to
        # slide the full width of the board.
        return RushHourLevel((Vehicle("H", TARGET_LENGTH),), ((TARGET_ROW, 0),))

    vehicles, start, _depth = best
    return RushHourLevel(vehicles, start)
