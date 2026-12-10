"""Traffic Jam boards: a 6x6 grid, a fixed horizontal target vehicle that
must drive at least halfway through the exit on the right, and a growing
handful of other cars/trucks placed around it.

CURATED_LEVELS are hand-picked from a one-time offline search
(scripts/find_traffic_jam_boards.py) spanning depths 1 through 11 real
moves. On-the-fly generation (generate_level(), past CURATED_LEVELS) can't
reliably do the same, for a structural reason worth spelling out since it
took real trial and error to pin down: is_solved() only checks the
target's own position, so an enormous number of different arrangements of
the *other* vehicles all count as "solved" too. That makes the space of
winning configurations huge, and a huge target is fundamentally easy to
stumble into -- across a broad sweep (hundreds of random placements per
vehicle count, from 8 up to 15 vehicles, each checked with the *correct*
difficulty measure -- see min_moves_to_solved()'s own docstring for what
"correct" means here and why it isn't the same as a naive distance-to-one-
specific-solved-state), true minimum-moves-to-win essentially never
exceeded 4-5. Reaching depths like 9 or 11 (the hardest CURATED_LEVELS)
took searching 2750 placements once, offline, with no time limit --
exactly the kind of one-off investment scripts/find_traffic_jam_boards.py
exists to make, and exactly what generate_level() itself can't afford to
redo on every level load. Past CURATED_LEVELS, generation still searches
for the best depth it can find in real time (typically 1-5), and vehicle
count keeps climbing -- more of a "still varied" guarantee than a "still
escalating" one.

Generation is deterministic in the level index (random.Random(index)), so
revisiting a level always regenerates the exact same board, mirroring
level_generator.py for Water Jug. Unlike Hanoi's exact 2^n-1, there's no
"optimal moves" claim in Traffic Jam's own goal text -- true difficulty for
a generated (non-curated) board is a *search target*, not a guarantee
about the specific board handed back -- but the per-level best-move
tracking in progress.py doesn't need to know a true optimum to work, and
CURATED_LEVELS' own depths are exactly verified, not merely targeted.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from traffic_jam_solver import (
    Position,
    State,
    Vehicle,
    min_moves_to_solved,
    occupied_cells,
    reachable_states,
)

GRID_SIZE = 6
TARGET_ROW = 2
TARGET_LENGTH = 2
#: cells the target must drive past the wall to actually win -- see
#: traffic_jam_solver.is_solved(); reaching the wall flush isn't enough
TARGET_EXIT_BONUS = (TARGET_LENGTH + 1) // 2  # ceil(length / 2)
#: target's column at the true win state (flush, then TARGET_EXIT_BONUS more)
_SOLVED_COL = GRID_SIZE - TARGET_LENGTH + TARGET_EXIT_BONUS

_MIN_EXTRA_VEHICLES = 3
#: 6x6 with a 2-cell target leaves 34 cells for everything else; well short
#: of that so the board never feels like a solid traffic jam with no slack
_MAX_EXTRA_VEHICLES = 9

#: this is a *target* depth for on-the-fly generation, not a minimum --
#: _place_vehicles_solved's own random placement, plus the
#: pick-closest-to-target logic below, both keep an easier result on the
#: table for as long as one is actually found
_BASE_DESIRED_DEPTH = 2
#: measured real-time ceiling of what on-the-fly generation can produce
#: (see the module docstring) -- past this, raising the target further
#: would only waste every attempt's time budget hunting for a depth
#: nothing here produces in real time, never change the result. Genuinely
#: harder boards exist (see CURATED_LEVELS) but take an offline search to
#: find, not a per-level-load one.
_MAX_DESIRED_DEPTH = 5
#: desired_depth is rarely hit exactly (genuinely deep boards are uncommon
#: among random placements -- see the module docstring), so most
#: generate_level() calls burn every attempt's full time budget rather
#: than early-breaking. What actually finds a deep board is *sampling many
#: different placements*, not searching one placement longer -- a given
#: placement's own reachable-state space is either rich or isn't, and no
#: amount of extra search time changes which -- so this favors more,
#: shorter-budgeted attempts over fewer, longer ones.
_ATTEMPTS = 12
#: work budget for each of an attempt's two passes, as a number of expanded
#: states divided among the board's vehicles (see _node_budget()): the
#: forward reachable_states search and min_moves_to_solved's correction
#: pass over whatever that found each get their own budget. The second pass
#: needs one of its own rather than assuming it'll be cheap because the
#: first was: the forward search is itself capped, so it can leave many
#: discovered-but-unexpanded states for the second pass to finish.
#:
#: This is a count of work, not seconds, on purpose: a wall-clock budget made
#: the board for a given level index depend on how fast (or how busy) the
#: machine was, so the same index could give different boards or move counts
#: on different runs. The cost of expanding one state grows with the number
#: of vehicles, so the budget shrinks with it. The count was picked so that
#: loading a level stays under about a second in the browser build (the
#: slowest target, a few times slower than a desktop: 0.25-0.45 s measured
#: in headless Chrome for indices 10-65) while the boards keep about the
#: depth the old 0.05 s time budget found; a larger budget found deeper
#: boards but took about 2 s per level in a (loaded) browser.
_NODE_BUDGET = 1200


def _node_budget(vehicle_count: int) -> int:
    return _NODE_BUDGET // vehicle_count


@dataclass(frozen=True)
class TrafficJamLevel:
    vehicles: tuple[Vehicle, ...]
    start: State


# Hand-picked from scripts/find_traffic_jam_boards.py -- see the module
# docstring. Each level's true minimum move count was verified by that
# same script's use of min_moves_to_solved(), the correct (not merely
# distance-to-one-arrangement) difficulty measure.
CURATED_LEVELS: tuple[TrafficJamLevel, ...] = (
    # true minimum: 1 move, 4 vehicles
    TrafficJamLevel(
        (Vehicle("H", 2), Vehicle("H", 3), Vehicle("H", 2), Vehicle("H", 2)),
        ((2, 0), (5, 0), (4, 2), (5, 3)),
    ),
    # true minimum: 2 moves, 4 vehicles
    TrafficJamLevel(
        (Vehicle("H", 2), Vehicle("V", 3), Vehicle("V", 2), Vehicle("H", 3)),
        ((2, 0), (2, 2), (3, 1), (1, 2)),
    ),
    # true minimum: 3 moves, 4 vehicles
    TrafficJamLevel(
        (Vehicle("H", 2), Vehicle("V", 2), Vehicle("V", 2), Vehicle("V", 2)),
        ((2, 0), (2, 3), (1, 2), (0, 3)),
    ),
    # true minimum: 4 moves, 4 vehicles
    TrafficJamLevel(
        (Vehicle("H", 2), Vehicle("H", 2), Vehicle("V", 3), Vehicle("H", 3)),
        ((2, 0), (4, 3), (0, 4), (3, 2)),
    ),
    # true minimum: 5 moves, 4 vehicles
    TrafficJamLevel(
        (Vehicle("H", 2), Vehicle("H", 3), Vehicle("V", 3), Vehicle("V", 3)),
        ((2, 0), (5, 2), (3, 1), (0, 4)),
    ),
    # true minimum: 6 moves, 4 vehicles
    TrafficJamLevel(
        (Vehicle("H", 2), Vehicle("V", 3), Vehicle("V", 3), Vehicle("H", 2)),
        ((2, 2), (0, 4), (3, 3), (4, 4)),
    ),
    # true minimum: 7 moves, 5 vehicles
    TrafficJamLevel(
        (
            Vehicle("H", 2),
            Vehicle("V", 3),
            Vehicle("V", 3),
            Vehicle("H", 2),
            Vehicle("H", 2),
        ),
        ((2, 1), (3, 2), (0, 4), (5, 3), (4, 3)),
    ),
    # true minimum: 8 moves, 5 vehicles
    TrafficJamLevel(
        (
            Vehicle("H", 2),
            Vehicle("V", 2),
            Vehicle("H", 3),
            Vehicle("V", 3),
            Vehicle("H", 3),
        ),
        ((2, 0), (4, 0), (5, 1), (1, 3), (3, 0)),
    ),
    # true minimum: 9 moves, 8 vehicles
    TrafficJamLevel(
        (
            Vehicle("H", 2),
            Vehicle("V", 2),
            Vehicle("V", 2),
            Vehicle("H", 2),
            Vehicle("V", 3),
            Vehicle("V", 2),
            Vehicle("H", 2),
            Vehicle("V", 3),
        ),
        ((2, 1), (2, 3), (4, 3), (5, 4), (3, 2), (0, 2), (1, 3), (2, 4)),
    ),
    # true minimum: 11 moves, 8 vehicles
    TrafficJamLevel(
        (
            Vehicle("H", 2),
            Vehicle("V", 3),
            Vehicle("V", 2),
            Vehicle("H", 3),
            Vehicle("V", 2),
            Vehicle("V", 3),
            Vehicle("H", 2),
            Vehicle("H", 2),
        ),
        ((2, 1), (1, 4), (4, 1), (3, 1), (1, 0), (3, 0), (5, 2), (5, 4)),
    ),
)


def _extra_vehicle_count(index: int) -> int:
    return min(_MAX_EXTRA_VEHICLES, _MIN_EXTRA_VEHICLES + index // 2)


def _place_vehicles_solved(
    rng: random.Random, extra_count: int
) -> tuple[tuple[Vehicle, ...], State]:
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


def _generate_procedural(index: int) -> TrafficJamLevel:
    rng = random.Random(index)
    generated_index = max(0, index - len(CURATED_LEVELS))
    extra_count = _extra_vehicle_count(generated_index)
    desired_depth = min(_MAX_DESIRED_DEPTH, _BASE_DESIRED_DEPTH + generated_index)

    best: tuple[tuple[Vehicle, ...], State, int] | None = None
    for _ in range(_ATTEMPTS):
        vehicles, solved_state = _place_vehicles_solved(rng, extra_count)
        nodes = _node_budget(len(vehicles))
        states = reachable_states(
            vehicles,
            solved_state,
            GRID_SIZE,
            target_exit_bonus=TARGET_EXIT_BONUS,
            max_nodes=nodes,
        )
        # the *true* difficulty of every state discovered above -- distance
        # to the *nearest* solved arrangement, not merely to solved_state
        # (see the module docstring for why those two differ)
        true_depths = min_moves_to_solved(
            vehicles,
            states,
            GRID_SIZE,
            TARGET_EXIT_BONUS,
            max_nodes=nodes,
        )
        # exclude every state that's already solved -- distance 0 in
        # true_depths, by construction -- starting a level already "won"
        # would be a real bug
        candidates = {s: d for s, d in true_depths.items() if d > 0}
        if not candidates:
            continue
        start = min(candidates, key=lambda s: abs(candidates[s] - desired_depth))
        depth = candidates[start]
        # closest to the target depth wins across attempts too -- not
        # "whichever attempt happened to find the single deepest state,"
        # which could easily overshoot an early level's easy target the
        # moment any attempt turns up a hard board at all
        if best is None or abs(depth - desired_depth) < abs(best[2] - desired_depth):
            best = (vehicles, start, depth)
        if depth >= desired_depth:
            break

    if best is None:
        # exceedingly unlikely -- every attempt's target came out boxed in
        # place immediately. Fall back to the target alone, always free to
        # slide the full width of the board.
        return TrafficJamLevel((Vehicle("H", TARGET_LENGTH),), ((TARGET_ROW, 0),))

    vehicles, start, _depth = best
    return TrafficJamLevel(vehicles, start)


def generate_level(index: int) -> TrafficJamLevel:
    if index < len(CURATED_LEVELS):
        return CURATED_LEVELS[index]
    return _generate_procedural(index)
