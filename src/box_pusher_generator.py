"""Box Pusher boards: an open room (a wall border only, no interior obstacles
-- random maze generation that's also guaranteed solvable is a whole
problem of its own, and room size/box count alone already give an
escalating difficulty curve without it) with a growing number of box/target
pairs as the level index grows.

Levels are built by placing boxes exactly on their targets (the *solved*
arrangement) and then random-walking pull_moves() -- the reverse of a push,
see box_pusher_solver.py's own docstring -- outward from there. Since every
pull the walk takes is exactly as legal forward as a push, reversing it
back always solves the resulting board -- solvable *by construction*, the
same guarantee Water Jug's and Traffic Jam's generators make.

Unlike Traffic Jam, there's no equivalent-arrangement ambiguity to correct
for here (see box_pusher_solver.py's module docstring): Box Pusher's win
condition is exact, so a single forward BFS's own distance already is the
true difficulty, not merely a search target -- min_pushes_to_solve() is
used directly, no traffic_jam-style min_moves_to_solved() correction needed.
The random *walk* itself is still just a heuristic, though (a walk can
wander back closer to solved than its own length suggests), which is
exactly why every attempt's result gets independently re-measured with
min_pushes_to_solve() before being trusted, mirroring traffic_jam_generator's
"only the correct measure decides, not the search heuristic that found it"
lesson.

Generation is deterministic in the level index (random.Random(index)), so
revisiting a level always regenerates the exact same board, mirroring
every other bundled generator.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from box_pusher_solver import Cell, min_pushes_to_solve, pull_moves

_MIN_WIDTH, _MIN_HEIGHT = 6, 5
#: measured empirically (see scripts/tune_box_pusher_difficulty.py) -- a forward
#: push-BFS's state count is driven by roughly C(floor_cells, box_count), not
#: box_count alone, so it's *maximized* somewhere in the middle and can
#: actually be worse for a big room with a moderate box count than for a
#: small room packed almost full of boxes. 7x6 with up to 5 boxes was the
#: largest combination found to still fully converge in well under a second
#: -- a 9x7 room with 4-5 boxes measured in the tens of thousands of states
#: and several seconds, occasionally not even completing in 2s
_MAX_WIDTH, _MAX_HEIGHT = 7, 6
_MIN_BOXES = 1
_MAX_BOXES = 5

#: a *target* push count for generation, not a minimum -- most attempts
#: don't hit this exactly (see the module docstring on why the random walk
#: is a heuristic), so the closest a search gets across _ATTEMPTS wins
_BASE_DESIRED_PUSHES = 2
_MAX_DESIRED_PUSHES = 10
_ATTEMPTS = 8
#: retries the whole box/target/player placement itself (not just the walk)
#: if every walk attempt on it dead-ended immediately -- see the "a
#: placement can..." comment in _generate_procedural()
_PLACEMENT_ATTEMPTS = 5
#: work budget for min_pushes_to_solve()'s own re-verification of one
#: attempt's result, as a number of expanded states -- the random walk that
#: produces a candidate is itself effectively instant, so nearly all the work
#: is spent confirming (not searching for) that candidate's true difficulty.
#: BFS distances are correct even when cut short (a real BFS discovers
#: states in non-decreasing distance order, so anything it's already found
#: has its true shortest distance) -- a tight budget here only risks
#: *missing* a deep solved state within reach, never reporting a wrong depth
#: for one it already found, so this can stay small without any risk of
#: corrupting a level's claimed difficulty.
#:
#: This is a count of work, not seconds, on purpose: a wall-clock budget made
#: the board for a given level index depend on how fast (or how busy) the
#: machine was, so the same index could give different boards on different
#: runs. The count was picked so that loading a level stays well under a
#: second in the browser build (the slowest target). The boards come out
#: slightly easier than with the old 0.1 s time budget (mean 4.31 real pushes
#: over levels 0-99, against 4.79); the owner chose 150 over 200, which is
#: closer to the old difficulty, to keep the worst browser load well under 1 s.
#: See docs/devlog/2026-12-10-box-pusher-work-budget.md for the measurements.
_VERIFY_NODES = 150


@dataclass(frozen=True)
class BoxPusherLevel:
    width: int
    height: int
    walls: frozenset[Cell]
    targets: frozenset[Cell]
    boxes: frozenset[Cell]
    player: Cell


def _room_size(index: int) -> tuple[int, int]:
    width = min(_MAX_WIDTH, _MIN_WIDTH + index // 5)
    height = min(_MAX_HEIGHT, _MIN_HEIGHT + index // 6)
    return width, height


def _box_count(index: int) -> int:
    return min(_MAX_BOXES, _MIN_BOXES + index // 3)


def _border_walls(width: int, height: int) -> frozenset[Cell]:
    walls = set()
    for col in range(width):
        walls.add((0, col))
        walls.add((height - 1, col))
    for row in range(height):
        walls.add((row, 0))
        walls.add((row, width - 1))
    return frozenset(walls)


def _floor_cells(width: int, height: int, walls: frozenset[Cell]) -> list[Cell]:
    return [
        (row, col)
        for row in range(height)
        for col in range(width)
        if (row, col) not in walls
    ]


def _place_solved(
    rng: random.Random, width: int, height: int, box_count: int
) -> tuple[frozenset[Cell], frozenset[Cell], Cell]:
    """Boxes start exactly on their targets -- the solved arrangement every
    generated board's difficulty is measured outward from -- with the
    player dropped on any other free floor cell."""
    walls = _border_walls(width, height)
    floor = _floor_cells(width, height, walls)
    rng.shuffle(floor)
    targets = frozenset(floor[:box_count])
    player = floor[box_count]
    return walls, targets, player


def _random_walk(
    rng: random.Random,
    walls: frozenset[Cell],
    boxes: frozenset[Cell],
    player: Cell,
    width: int,
    height: int,
    steps: int,
) -> tuple[frozenset[Cell], Cell]:
    """Takes a random legal pull at each step, up to `steps` times (fewer
    if the walk dead-ends with no legal pull left). A plain BFS would find
    the *shallowest* board at each depth, which for Box Pusher tends to be a
    trivially-undone single pull sitting right next to solved -- a random
    walk explores actually-different arrangements instead, which is what
    makes a deeper walk genuinely harder rather than merely nominally
    deeper. (Its own claimed depth still isn't trusted as the real
    difficulty -- see the module docstring.)"""
    for _ in range(steps):
        moves = pull_moves(walls, boxes, width, height, player)
        if not moves:
            break
        box_from, box_to, new_player = rng.choice(moves)
        boxes = frozenset((boxes - {box_from}) | {box_to})
        player = new_player
    return boxes, player


def _generate_procedural(index: int) -> BoxPusherLevel:
    rng = random.Random(index)
    width, height = _room_size(index)
    box_count = _box_count(index)
    desired_pushes = min(_MAX_DESIRED_PUSHES, _BASE_DESIRED_PUSHES + index)

    # a placement can (rarely, but not rarely enough to ignore -- this was
    # caught by scripts/tune_box_pusher_difficulty.py, not by inspection) drop
    # the player somewhere that isn't adjacent to any box at all, so *every*
    # walk attempt below dead-ends on its very first step and returns
    # straight back to solved -- reshuffling the placement itself and
    # retrying is what actually fixes that, not any fallback over the same
    # unlucky placement
    for _ in range(_PLACEMENT_ATTEMPTS):
        walls, targets, start_player = _place_solved(rng, width, height, box_count)

        best: tuple[frozenset[Cell], Cell, int] | None = None
        for _ in range(_ATTEMPTS):
            boxes, player = _random_walk(
                rng, walls, targets, start_player, width, height, desired_pushes
            )
            if boxes == targets:
                continue  # walked itself right back to solved -- not a real start
            true_pushes = min_pushes_to_solve(
                walls,
                targets,
                width,
                height,
                boxes,
                player,
                max_nodes=_VERIFY_NODES,
            )
            if not true_pushes:
                continue
            if best is None or abs(true_pushes - desired_pushes) < abs(
                best[2] - desired_pushes
            ):
                best = (boxes, player, true_pushes)
            if true_pushes >= desired_pushes:
                break

        if best is not None:
            boxes, player, _true_pushes = best
            return BoxPusherLevel(width, height, walls, targets, boxes, player)

    # exceedingly unlikely -- every placement attempt's every walk attempt
    # dead-ended. Nothing guarantees the *last* unlucky placement has a
    # legal pull either, so fall back to the simplest board that's always
    # solvable regardless of placement: a single box one cell off its own
    # target in an otherwise-empty open room (a lone box can always be
    # pushed to any floor cell in a room with no interior walls).
    return _trivial_level(width, height)


def _trivial_level(width: int, height: int) -> BoxPusherLevel:
    walls = _border_walls(width, height)
    target, box, player = _floor_cells(width, height, walls)[:3]
    return BoxPusherLevel(
        width, height, walls, frozenset({target}), frozenset({box}), player
    )


def generate_level(index: int) -> BoxPusherLevel:
    return _generate_procedural(index)
