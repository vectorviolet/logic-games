"""Retakes every screenshot in docs/ that the README (or the Turkish demo)
shows, by booting the real game headless and driving it with real input
events to each screen.

Never touches the real saves/ folder: progress is redirected to a temporary
folder that is wiped before every screen, so each shot starts from a known
save. The window is 1280x720 (16:9), so every PNG is smooth-scaled to
1920x1080.

Usage (from the repo root):

    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy uv run python scripts/capture_screenshots.py [OUT_DIR]

OUT_DIR defaults to docs/. SCREENS maps each file name to the function that
builds the screen; tests/test_capture_screenshots.py checks it covers every
image the README references.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, "src")
sys.path.insert(0, "src/pygamine")

import pygame  # noqa: E402
from pygamine.app import logs  # noqa: E402

import audio  # noqa: E402
import i18n  # noqa: E402
import progress  # noqa: E402
import settings  # noqa: E402
from game import Game  # noqa: E402
from game_screen import GameScreen  # noqa: E402
from levels import CLASSIC_LEVELS  # noqa: E402

OUTPUT_SIZE = (1920, 1080)
#: mouse position that hovers nothing
_AWAY = (-100, -100)
_ALL_MODES = ("classic", "exact", "hanoi", "traffic_jam", "code_breaker", "box_pusher")


# -- plumbing -----------------------------------------------------------------


class Session:
    """One fresh Game() on a fresh temporary save."""

    def __init__(self, save_dir: Path) -> None:
        for child in save_dir.iterdir():
            shutil.rmtree(child) if child.is_dir() else child.unlink()
        i18n.set_language("en")
        self.progress = progress.Progress()
        self.game = Game()
        self.pos: tuple[float, float] = _AWAY

    @property
    def puzzle(self) -> GameScreen:
        assert self.game.puzzle is not None
        return self.game.puzzle

    def unlock(self, mode: str, mechanic: str, levels: int) -> None:
        """Makes exactly the first `levels` levels of a game playable."""
        assert levels >= 2
        self.progress.record_solve(mode, mechanic, levels - 2, 20, 1_000_000)

    def event(self, kind: int, pos: tuple[float, float] | None = None, **attrs) -> None:
        if pos is not None:
            self.pos = pos
        self.game.handle_event(pygame.event.Event(kind, **attrs))

    def press(self, pos: tuple[float, float]) -> None:
        self.pos = pos
        self.puzzle.handle_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos
        )

    def release(self, pos: tuple[float, float]) -> None:
        self.pos = pos
        self.puzzle.handle_event(
            pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos
        )

    def hover(self, pos: tuple[float, float], seconds: float = 0.5) -> None:
        """Moves the mouse (a held drag follows it) and lets animations settle."""
        self.pos = pos
        for _ in range(10):
            self.puzzle.update(seconds / 10, pos)

    def key(self, key: int) -> None:
        self.puzzle.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key), (0, 0))

    def shot(self) -> pygame.Surface:
        surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
        if self.game.state == Game.STATE_HUB:
            self.game.hub_screen.draw(surface, self.pos)
        elif self.game.state == Game.STATE_CREDITS:
            self.game.credits_screen.draw(surface, self.pos)
        else:
            self.puzzle.draw(surface, self.pos)
        return pygame.transform.smoothscale(surface, OUTPUT_SIZE)


def _start(session: Session, game: str, *wizard: str, tutorial: bool = False) -> None:
    """Opens `game` (through the Water Jug wizard keys, if any). The one-time
    tutorial is skipped unless `tutorial` is set."""
    if not tutorial:
        for mode in _ALL_MODES:
            session.progress.mark_tutorial_seen(mode)
    session.game._choose_game(game)
    for key in wizard:
        if session.game.state == Game.STATE_TARGET:
            session.game._choose_target(key)
        else:
            session.game._choose_mechanic(key)


# -- screens ------------------------------------------------------------------


def hub(s: Session) -> pygame.Surface:
    return s.shot()


def turkish(s: Session) -> pygame.Surface:
    i18n.set_language("tr")
    return s.shot()


def credits(s: Session) -> pygame.Surface:
    """The CREDITS page, rolled up until its middle sections fill the panel."""
    s.game._open_credits()
    s.game.credits_screen.update(8.0)
    return s.shot()


def tutorial(s: Session) -> pygame.Surface:
    _start(s, "hanoi", tutorial=True)
    s.hover(s.pos, 0.6)
    return s.shot()


def preview(s: Session) -> pygame.Surface:
    _start(s, "water_jug", "classic", "pour")
    s.hover(_AWAY)
    return s.shot()


def exact_drag(s: Session) -> pygame.Surface:
    _start(s, "water_jug", "exact", "pour")
    jugs = s.puzzle.jugs
    s.press(jugs[0].home_rect.center)
    s.hover(jugs[1].home_rect.center)
    return s.shot()


def fill_drain_drag(s: Session) -> pygame.Surface:
    _start(s, "water_jug", "classic", "fill_drain")
    s.press(s.puzzle.jugs[1].home_rect.center)
    s.hover(s.puzzle.faucet_rect.center)
    return s.shot()


def generated_level(s: Session) -> pygame.Surface:
    _start(s, "water_jug", "classic", "pour")
    s.unlock("classic", "pour", len(CLASSIC_LEVELS) + 3)
    s.puzzle._load_level(len(CLASSIC_LEVELS) + 2)
    s.hover(_AWAY)
    return s.shot()


def locked_next(s: Session) -> pygame.Surface:
    s.unlock("classic", "pour", 2)
    _start(s, "water_jug", "classic", "pour")
    s.puzzle._load_level(1)
    s.hover(_AWAY)
    return s.shot()


def _pour_plan(capacities: tuple[int, ...], target: int) -> list[tuple[int, int]]:
    """Shortest list of (source, destination) pours leaving `target` in some jug."""
    start = (capacities[0],) + (0,) * (len(capacities) - 1)
    came_from: dict[tuple[int, ...], tuple[tuple[int, ...], tuple[int, int]] | None] = {
        start: None
    }
    queue = deque([start])
    while queue:
        state = queue.popleft()
        if target in state:
            plan = []
            while came_from[state] is not None:
                state, move = came_from[state]  # type: ignore[misc]
                plan.append(move)
            return plan[::-1]
        for src in range(len(state)):
            for dst in range(len(state)):
                amount = (
                    min(state[src], capacities[dst] - state[dst]) if src != dst else 0
                )
                if amount:
                    nxt = list(state)
                    nxt[src] -= amount
                    nxt[dst] += amount
                    nxt_t = tuple(nxt)
                    if nxt_t not in came_from:
                        came_from[nxt_t] = (state, (src, dst))
                        queue.append(nxt_t)
    raise AssertionError("level has no solution")


def new_best(s: Session) -> pygame.Surface:
    _start(s, "water_jug", "classic", "pour")
    level = s.puzzle.level
    for src, dst in _pour_plan(level.capacities, level.target_liters):
        jugs = s.puzzle.jugs
        s.press(jugs[src].home_rect.center)
        s.hover(jugs[dst].home_rect.center, 0.2)
        s.release(jugs[dst].home_rect.center)
    assert s.puzzle.solved
    time.sleep(0.4)  # the "Solved!" title pops in over wall-clock time
    s.hover(_AWAY, 0.2)
    return s.shot()


def hanoi_static(s: Session) -> pygame.Surface:
    _start(s, "hanoi")
    s.hover(_AWAY)
    return s.shot()


def hanoi_drag(s: Session) -> pygame.Surface:
    _start(s, "hanoi")
    board = s.puzzle
    s.press(board._disk_center(0, len(board.pegs[0]) - 1))
    s.hover(board._peg_hit_rect(2).center)
    return s.shot()


def traffic_jam_static(s: Session) -> pygame.Surface:
    _start(s, "traffic_jam")
    s.puzzle._load_level(0)
    s.hover(_AWAY)
    return s.shot()


def traffic_jam_drag(s: Session) -> pygame.Surface:
    """The red car dragged toward the exit while another vehicle blocks it."""
    s.unlock("traffic_jam", "classic", 6)
    _start(s, "traffic_jam")
    board = s.puzzle
    board._load_level(4)
    from traffic_jam_board import _vehicle_center  # same geometry the board draws with

    s.press(tuple(_vehicle_center(board.vehicles[0], board.positions[0])))
    s.hover((settings.VIRTUAL_W - 20, s.pos[1]))
    return s.shot()


def traffic_jam_hard_level(s: Session) -> pygame.Surface:
    s.unlock("traffic_jam", "classic", 10)
    _start(s, "traffic_jam")
    s.puzzle._load_level(9)
    s.hover(_AWAY)
    return s.shot()


def code_breaker_static(s: Session) -> pygame.Surface:
    _start(s, "code_breaker")
    s.hover(_AWAY)
    return s.shot()


def _drag_color(s: Session, color: int, slot: int, release: bool = True) -> None:
    board = s.puzzle
    s.press(board._palette_rect(color).center)
    s.hover(board._slot_rect(slot).center, 0.2)
    if release:
        s.release(board._slot_rect(slot).center)


def code_breaker_drag(s: Session) -> pygame.Surface:
    _start(s, "code_breaker")
    board = s.puzzle
    for guess in ([0, 1, 2, 3], [1, 2, 3, 4], [2, 3, 4, 5]):
        assert guess != board.secret
        for slot, color in enumerate(guess):
            _drag_color(s, color, slot)
    assert len(board.history) == 3 and not board.solved
    _drag_color(s, 4, 0)
    _drag_color(s, 1, 1)
    _drag_color(s, 5, 2, release=False)  # still held over the third slot
    return s.shot()


def box_pusher_static(s: Session) -> pygame.Surface:
    _start(s, "box_pusher")
    s.hover(_AWAY)
    return s.shot()


_KEYS = {
    (-1, 0): pygame.K_w,
    (1, 0): pygame.K_s,
    (0, -1): pygame.K_a,
    (0, 1): pygame.K_d,
}


def _walk_to(s: Session, goal: tuple[int, int]) -> None:
    """Walks the player to `goal` with real key presses, never pushing a box."""
    board = s.puzzle
    queue = deque([board.player])
    came_from: dict[tuple[int, int], tuple[tuple[int, int], tuple[int, int]] | None] = {
        board.player: None
    }
    while queue:
        cell = queue.popleft()
        for delta in _KEYS:
            nxt = (cell[0] + delta[0], cell[1] + delta[1])
            if nxt in came_from or nxt in board.walls or nxt in board.boxes:
                continue
            came_from[nxt] = (cell, delta)
            queue.append(nxt)
    path = []
    cell = goal
    while came_from[cell] is not None:
        cell, delta = came_from[cell]  # type: ignore[misc]
        path.append(delta)
    for delta in reversed(path):
        s.key(_KEYS[delta])


def box_pusher_push(s: Session) -> pygame.Surface:
    _start(s, "box_pusher")
    board = s.puzzle
    box = next(iter(board.boxes))
    for delta in _KEYS:
        behind = (box[0] - delta[0], box[1] - delta[1])
        beyond = (box[0] + delta[0], box[1] + delta[1])
        free = lambda c: c not in board.walls and c not in board.boxes  # noqa: E731
        if free(behind) and free(beyond) and beyond not in board.targets:
            _walk_to(s, behind)
            s.key(_KEYS[delta])
            break
    else:
        raise AssertionError("no free push on level 0")
    assert board.boxes != frozenset({box}) and not board.solved
    s.hover(_AWAY)
    return s.shot()


#: file name -> the function that builds that screen
SCREENS: dict[str, Callable[[Session], pygame.Surface]] = {
    "hub.png": hub,
    "turkish.png": turkish,
    "credits.png": credits,
    "tutorial.png": tutorial,
    "preview.png": preview,
    "exact_drag.png": exact_drag,
    "fill_drain_drag.png": fill_drain_drag,
    "generated_level.png": generated_level,
    "locked_next.png": locked_next,
    "new_best.png": new_best,
    "hanoi_static.png": hanoi_static,
    "hanoi_drag.png": hanoi_drag,
    "traffic_jam_static.png": traffic_jam_static,
    "traffic_jam_drag.png": traffic_jam_drag,
    "traffic_jam_hard_level.png": traffic_jam_hard_level,
    "code_breaker_static.png": code_breaker_static,
    "code_breaker_drag.png": code_breaker_drag,
    "box_pusher_static.png": box_pusher_static,
    "box_pusher_push.png": box_pusher_push,
}


def main(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    pygame.init()
    pygame.display.set_mode((settings.VIRTUAL_W, settings.VIRTUAL_H))
    real_play, real_directory = audio.play, progress._DEFAULT_DIRECTORY
    real_can_open = logs.can_open_logs_folder
    audio.play = lambda *args, **kwargs: None  # type: ignore[assignment]
    # The desktop hub has SETTINGS where there is a logs folder; no log is started here.
    logs.can_open_logs_folder = lambda: True
    try:
        with tempfile.TemporaryDirectory() as tmp:
            progress._DEFAULT_DIRECTORY = tmp
            for name, build in SCREENS.items():
                image = build(Session(Path(tmp)))
                pygame.image.save(image, str(out_dir / name))
                print(f"  {name}")
    finally:
        audio.play, progress._DEFAULT_DIRECTORY = real_play, real_directory
        logs.can_open_logs_folder = real_can_open
    print(
        f"Saved {len(SCREENS)} screenshots at {OUTPUT_SIZE[0]}x{OUTPUT_SIZE[1]} to {out_dir}"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("docs"))
