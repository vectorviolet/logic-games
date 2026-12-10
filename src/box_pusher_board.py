"""Box Pusher: push boxes onto target cells in an open room (see
box_pusher_generator.py's own docstring for why there are no interior walls),
one step at a time. Unlike every other bundled game, movement here is
step-based, not drag-based -- WASD (not the arrow keys, which every other
game already uses to switch levels, still does here too) moves the player
one cell; walking into a box pushes it forward one cell if the cell beyond
it is clear, and is silently rejected (with a shake) if it isn't. Clicking
a floor cell orthogonally adjacent to the player is a shortcut for the same
single-step move in that direction -- there's no click-to-path multi-step
walk, since a path that crosses a box could ambiguously also want to push
it, and resolving that ambiguity isn't worth it for what's meant to be a
quick one-step shortcut, not the primary way to play.

Only pushes count as a "move" here (see box_pusher_generator.py's own
docstring on why difficulty is measured in pushes, not steps) -- walking
into an empty cell is free, exactly like walking between pushes is free in
the underlying solver's own macro-move BFS.
"""

from __future__ import annotations

import math
from typing import Callable

import pygame
from pygamine.app.debug import DebugObject

import audio
import i18n
import settings
from debug_borders import debug_object
from game_screen import GameScreen
from progress import Progress
from box_pusher_generator import generate_level
from box_pusher_solver import Cell, is_solved
from tutorial import TutorialStep

MODE_KEY = "box_pusher"
_MECHANIC_KEY = "classic"

_CELL = 64
_BOARD_TOP = 140
_SHAKE_DURATION = 0.25

_KEY_DIRECTIONS: dict[int, Cell] = {
    pygame.K_w: (-1, 0),
    pygame.K_s: (1, 0),
    pygame.K_a: (0, -1),
    pygame.K_d: (0, 1),
}

_WALL_COLOR = (46, 54, 72)
_FLOOR_COLOR = (26, 33, 48)
_TARGET_COLOR = (110, 224, 158)
_BOX_COLOR = (196, 148, 92)
_BOX_ON_TARGET_COLOR = (110, 224, 158)
_PLAYER_COLOR = (94, 170, 224)


class BoxPusherBoard(GameScreen):
    MODE_KEY = MODE_KEY

    def __init__(
        self,
        on_menu: Callable[[], None] | None = None,
        progress: Progress | None = None,
    ) -> None:
        self.width = 0
        self.height = 0
        self.walls: frozenset[Cell] = frozenset()
        self.targets: frozenset[Cell] = frozenset()
        self.boxes: frozenset[Cell] = frozenset()
        self.player: Cell = (0, 0)
        #: the box a rejected push shook against, or None
        self._shake_box: Cell | None = None
        self._shake_t = 0.0
        super().__init__(_MECHANIC_KEY, on_menu, progress)

    # -- level lifecycle ------------------------------------------------------

    def _setup_level_content(self) -> None:
        level = generate_level(self.level_index)
        self._current_level = level
        self.width = level.width
        self.height = level.height
        self.walls = level.walls
        self.targets = level.targets
        self.boxes = level.boxes
        self.player = level.player
        self._shake_box = None
        self._shake_t = 0.0

    def _level_name(self) -> str:
        return i18n.t("box_pusher_box_count_name", count=len(self.targets))

    def _goal_text(self) -> str:  # noqa: PLR6301 -- overrides the hook
        return i18n.t("goal_box_pusher")

    def _hint_text(self) -> str:  # noqa: PLR6301 -- overrides the hook
        return i18n.t("hint_box_pusher")

    def _tutorial_steps(self) -> list[TutorialStep]:
        target_point = self._cell_center(next(iter(self.targets)))
        return [
            TutorialStep(self._cell_center(self.player), "box_pusher_tutorial_move"),
            TutorialStep(target_point, "box_pusher_tutorial_goal"),
        ]

    def _check_solved(self) -> None:
        self.solved = is_solved(self.boxes, self.targets)

    # -- geometry / hit-testing ------------------------------------------------

    def _board_left(self) -> int:
        return (settings.VIRTUAL_W - self.width * _CELL) // 2

    def _cell_rect(self, cell: Cell) -> pygame.Rect:
        row, col = cell
        left = self._board_left()
        return pygame.Rect(left + col * _CELL, _BOARD_TOP + row * _CELL, _CELL, _CELL)

    def _cell_center(self, cell: Cell) -> tuple[int, int]:
        return self._cell_rect(cell).center

    def _cell_at(self, pos: tuple[float, float]) -> Cell | None:
        left = self._board_left()
        col = (pos[0] - left) // _CELL
        row = (pos[1] - _BOARD_TOP) // _CELL
        if 0 <= row < self.height and 0 <= col < self.width:
            return (int(row), int(col))
        return None

    # -- movement ------------------------------------------------------------

    def _push_is_blocked(self, beyond: Cell) -> bool:
        """A box can't move into a wall or another box."""
        return beyond in self.walls or beyond in self.boxes

    def _try_move(self, delta: Cell) -> None:
        dr, dc = delta
        pr, pc = self.player
        dest = (pr + dr, pc + dc)
        if dest in self.walls:
            return
        if dest in self.boxes:
            beyond = (dest[0] + dr, dest[1] + dc)
            if self._push_is_blocked(beyond):
                audio.play("error")
                self._shake_box = dest
                self._shake_t = _SHAKE_DURATION
                return
            origin_px = self._cell_center(dest)
            self.boxes = frozenset((self.boxes - {dest}) | {beyond})
            self.player = dest
            self.moves += 1
            self._particles.burst(
                pygame.Vector2(*origin_px),
                pygame.Vector2(*self._cell_center(beyond)),
                settings.DROPLET,
            )
            audio.play("click")
        else:
            self.player = dest
            audio.play("clink")

        was_solved = self.solved
        self._check_solved()
        if self.solved and not was_solved:
            self._record_win()
            audio.play("solved")

    # -- input ------------------------------------------------------------------

    def _handle_key(self, key: int) -> None:
        super()._handle_key(key)
        if self.solved:
            return
        delta = _KEY_DIRECTIONS.get(key)
        if delta is not None:
            self._try_move(delta)

    def _step_toward(self, pos: tuple[float, float]) -> Cell | None:
        """The move (row, column delta) a click at `pos` makes: the player's
        neighbor cell it lands on, or None for any other spot."""
        cell = self._cell_at(pos)
        if cell is None:
            return None
        pr, pc = self.player
        delta = (cell[0] - pr, cell[1] - pc)
        return delta if delta in ((-1, 0), (1, 0), (0, -1), (0, 1)) else None

    def _handle_playfield_mouse_down(self, pos: tuple[float, float]) -> None:
        delta = self._step_toward(pos)
        if delta is not None:
            self._try_move(delta)

    def _is_dragging(self) -> bool:  # noqa: PLR6301 -- overrides the hook
        return False  # every move resolves on mouse-down: there is no drag

    def _playfield_is_clickable_at(self, pos: tuple[float, float]) -> bool:
        """The neighbor cells a click really moves into: not a wall, and not a
        box that can't be pushed (that click only shakes it, like _try_move)."""
        delta = self._step_toward(pos)
        if delta is None:
            return False
        dest = (self.player[0] + delta[0], self.player[1] + delta[1])
        if dest in self.walls:
            return False
        if dest in self.boxes:
            return not self._push_is_blocked((dest[0] + delta[0], dest[1] + delta[1]))
        return True

    def _handle_mouse_up(self, _pos: tuple[float, float]) -> None:
        pass  # every move already resolves on mouse-down -- there's no drag

    # -- per-frame ------------------------------------------------------------

    def _update_playfield(self, dt: float, _mouse_pos: tuple[float, float]) -> None:
        if self._shake_box is not None:
            self._shake_t -= dt
            if self._shake_t <= 0:
                self._shake_box = None

    def _spawn_win_fountain(self) -> None:
        for cell in self.targets:
            self._particles.fountain(
                pygame.Vector2(*self._cell_center(cell)), settings.WATER_SOLVED
            )

    # -- debug (F2, F1) -------------------------------------------------------

    def _debug_playfield_objects(self) -> list[DebugObject]:
        """Every cell (named by what it is), then the boxes and the player."""
        objects = []
        for row in range(self.height):
            for col in range(self.width):
                cell = (row, col)
                if cell in self.walls:
                    kind = "wall"
                elif cell in self.targets:
                    kind = "target"
                else:
                    kind = "floor"
                objects.append(
                    debug_object(f"{kind} {row},{col}", self._cell_rect(cell))
                )
        for row, col in sorted(self.boxes):
            objects.append(debug_object(f"box {row},{col}", self._box_rect((row, col))))
        objects.append(debug_object("player", self._player_rect()))
        return objects

    def _debug_playfield_lines(self) -> list[str]:
        done = len(self.boxes & self.targets)
        return [
            f"Board: {self.width}x{self.height}, {len(self.walls)} walls",
            f"Boxes: {len(self.boxes)}, on targets: {done}/{len(self.targets)}",
        ]

    # -- drawing ------------------------------------------------------------

    def _draw_playfield(self, surface: pygame.Surface) -> None:
        for row in range(self.height):
            for col in range(self.width):
                cell = (row, col)
                rect = self._cell_rect(cell)
                if cell in self.walls:
                    pygame.draw.rect(surface, _WALL_COLOR, rect)
                else:
                    pygame.draw.rect(surface, _FLOOR_COLOR, rect)
                    if cell in self.targets:
                        pygame.draw.circle(
                            surface, _TARGET_COLOR, rect.center, _CELL // 6, 3
                        )
                pygame.draw.rect(surface, settings.JUG_SLOT, rect, 1)

        for box in self.boxes:
            self._draw_box(surface, box)
        self._draw_player(surface)

    def _shake_offset(self) -> float:
        if self._shake_box is None:
            return 0.0
        return math.sin(self._shake_t * 55) * 6 * (self._shake_t / _SHAKE_DURATION)

    def _box_rect(self, box: Cell) -> pygame.Rect:
        """Where a box is drawn (shaken sideways after a rejected push)."""
        rect = self._cell_rect(box).inflate(-14, -14)
        if box == self._shake_box:
            rect.centerx += round(self._shake_offset())
        return rect

    def _player_rect(self) -> pygame.Rect:
        """The square around the player's circle."""
        rect = pygame.Rect(0, 0, 2 * (_CELL // 3), 2 * (_CELL // 3))
        rect.center = self._cell_center(self.player)
        return rect

    def _draw_box(self, surface: pygame.Surface, box: Cell) -> None:
        rect = self._box_rect(box)
        color = _BOX_ON_TARGET_COLOR if box in self.targets else _BOX_COLOR
        pygame.draw.rect(surface, color, rect, border_radius=8)
        pygame.draw.rect(surface, settings.JUG_OUTLINE, rect, 2, border_radius=8)

    def _draw_player(self, surface: pygame.Surface) -> None:
        center = self._cell_center(self.player)
        pygame.draw.circle(surface, _PLAYER_COLOR, center, _CELL // 3)
        pygame.draw.circle(surface, settings.JUG_OUTLINE, center, _CELL // 3, 2)
