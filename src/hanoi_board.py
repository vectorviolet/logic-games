"""Tower of Hanoi: 3 pegs, N disks starting stacked on the first peg
(largest at the bottom, smallest on top). Move the whole stack onto the
last peg, one disk at a time, never a bigger disk onto a smaller one.

Disks aren't persistent objects the way Jug is -- a disk sitting in a peg's
stack has nothing to animate frame to frame, so it's drawn straight from
`self.pegs` (a plain list of disk sizes per peg). Only the one disk
currently being dragged (or mid-shake after a rejected drop) needs any
per-frame state, tracked directly on the board.
"""

from __future__ import annotations

import colorsys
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
from tutorial import TutorialStep

MODE_KEY = "hanoi"
_MECHANIC_KEY = "classic"

_STARTING_DISKS = 3
#: Hanoi's optimal move count is 2**n - 1 -- it explodes fast, so disk
#: count growth is capped well before it stops being fun to drag by hand
_MAX_DISKS = 8

_PEG_GAP = 300
_PEG_ROD_WIDTH = 10
_PEG_AREA_HEIGHT = 420  # vertical budget the tallest stack must fit inside
_PEG_HIT_WIDTH = 190
_DISK_MIN_WIDTH = 60
_DISK_MAX_WIDTH = 170
_DISK_MAX_HEIGHT = 34

_DRAG_EASE_SPEED = 16.0
_DRAG_LIFT = 70
_SHAKE_DURATION = 0.25


def _disk_color(rank: int, total: int) -> tuple[int, int, int]:
    """rank 1 = smallest. Spreads disks across a fixed hue band so the
    palette looks the same regardless of how many disks are in play."""
    t = 0 if total <= 1 else (rank - 1) / (total - 1)
    hue = 0.58 - 0.5 * t  # blue (small) -> warm amber (large)
    r, g, b = colorsys.hsv_to_rgb(hue % 1.0, 0.55, 0.92)
    return (round(r * 255), round(g * 255), round(b * 255))


class HanoiBoard(GameScreen):
    MODE_KEY = MODE_KEY

    def __init__(
        self,
        on_menu: Callable[[], None] | None = None,
        progress: Progress | None = None,
    ) -> None:
        self.pegs: list[list[int]] = [[], [], []]
        self.peg_x: list[int] = []
        self._drag_peg: int | None = None
        self._drag_disk: int | None = None
        self._drag_pos = pygame.Vector2(0, 0)
        self._hover_peg: int | None = None
        #: (peg, stack_index, seconds_remaining) for a disk mid-shake after
        #: a rejected drop, or None
        self._shake: tuple[int, int, float] | None = None
        super().__init__(_MECHANIC_KEY, on_menu, progress)

    # -- level lifecycle ------------------------------------------------------

    def _disk_count(self) -> int:
        return min(_MAX_DISKS, _STARTING_DISKS + self.level_index)

    def _setup_level_content(self) -> None:
        n = self._disk_count()
        self._current_level = n
        self.pegs = [list(range(n, 0, -1)), [], []]
        cx = settings.VIRTUAL_W // 2
        self.peg_x = [cx - _PEG_GAP, cx, cx + _PEG_GAP]
        self._drag_peg = None
        self._drag_disk = None
        self._hover_peg = None
        self._shake = None

    def _level_name(self) -> str:
        return i18n.t("hanoi_disk_count_name", count=self._disk_count())

    def _goal_text(self) -> str:
        n = self._disk_count()
        return i18n.t("goal_hanoi", optimal=2**n - 1)

    def _hint_text(self) -> str:  # noqa: PLR6301 -- overrides the hook
        return i18n.t("hint_hanoi")

    def _tutorial_steps(self) -> list[TutorialStep]:
        top_disk_point = self._disk_center(0, len(self.pegs[0]) - 1)
        last_peg_point = self._disk_center(len(self.peg_x) - 1, 0)
        return [
            TutorialStep(top_disk_point, "hanoi_tutorial_drag"),
            TutorialStep(last_peg_point, "hanoi_tutorial_goal"),
        ]

    def _check_solved(self) -> None:
        self.solved = len(self.pegs[-1]) == self._disk_count()

    # -- geometry ------------------------------------------------------------

    def _disk_height(self) -> float:
        return min(_DISK_MAX_HEIGHT, _PEG_AREA_HEIGHT / self._disk_count())

    def _disk_width(self, rank: int) -> float:
        n = self._disk_count()
        t = 0 if n <= 1 else (rank - 1) / (n - 1)
        return _DISK_MIN_WIDTH + (_DISK_MAX_WIDTH - _DISK_MIN_WIDTH) * t

    def _disk_center(self, peg: int, stack_index: int) -> pygame.Vector2:
        disk_h = self._disk_height()
        y = settings.BASELINE_Y - (stack_index + 0.5) * disk_h
        return pygame.Vector2(self.peg_x[peg], y)

    def _peg_hit_rect(self, peg: int) -> pygame.Rect:
        rect = pygame.Rect(0, 0, _PEG_HIT_WIDTH, _PEG_AREA_HEIGHT + 40)
        rect.midbottom = (self.peg_x[peg], settings.BASELINE_Y + 10)
        return rect

    def _peg_at(
        self, pos: tuple[float, float], exclude: int | None = None
    ) -> int | None:
        for peg in range(len(self.peg_x)):
            if peg != exclude and self._peg_hit_rect(peg).collidepoint(pos):
                return peg
        return None

    def _pickable_peg_at(self, pos: tuple[float, float]) -> int | None:
        """The peg whose top disk a press at `pos` picks up, if any."""
        peg = self._peg_at(pos)
        return peg if peg is not None and self.pegs[peg] else None

    # -- input ------------------------------------------------------------------

    def _is_dragging(self) -> bool:
        return self._drag_peg is not None

    def _playfield_is_clickable_at(self, pos: tuple[float, float]) -> bool:
        return self._pickable_peg_at(pos) is not None

    def _handle_playfield_mouse_down(self, pos: tuple[float, float]) -> None:
        peg = self._pickable_peg_at(pos)
        if peg is None:
            return
        self._drag_peg = peg
        self._drag_disk = self.pegs[peg][-1]
        self._drag_pos = self._disk_center(peg, len(self.pegs[peg]) - 1)
        audio.play("clink")

    def _handle_mouse_up(self, pos: tuple[float, float]) -> None:
        if self._drag_peg is None:
            return
        assert self._drag_disk is not None
        source, disk = self._drag_peg, self._drag_disk
        source_index = len(self.pegs[source]) - 1
        self._drag_peg = None
        self._drag_disk = None

        target = self._hover_peg
        succeeded = False
        if target is not None and target != source:
            top = self.pegs[target][-1] if self.pegs[target] else None
            if top is None or top > disk:
                origin = self._disk_center(source, source_index)
                self.pegs[source].pop()
                self.pegs[target].append(disk)
                destination = self._disk_center(target, len(self.pegs[target]) - 1)
                self.moves += 1
                succeeded = True
                self._particles.burst(origin, destination, settings.DROPLET)

        if succeeded:
            audio.play("click")
        elif target is not None:
            # dropped on a real (but illegal) peg -- as opposed to open
            # space, which is just a canceled drag and gets no sound
            audio.play("error")
            self._shake = (source, source_index, _SHAKE_DURATION)

        self._hover_peg = None
        was_solved = self.solved
        self._check_solved()
        if self.solved and not was_solved:
            self._record_win()
            audio.play("solved")

    # -- debug (F2, F1) -------------------------------------------------------

    def _debug_playfield_objects(self) -> list[DebugObject]:
        """The pegs' hit areas, then the disks as drawn (the dragged one last,
        where it follows the mouse)."""
        objects = [
            debug_object(f"peg {peg} ({len(stack)} disks)", self._peg_hit_rect(peg))
            for peg, stack in enumerate(self.pegs)
        ]
        for peg, stack in enumerate(self.pegs):
            for index, disk in enumerate(stack):
                if peg == self._drag_peg and index == len(stack) - 1:
                    continue
                rect = self._disk_rect(
                    disk,
                    self._disk_center(peg, index),
                    self._shake_offset(peg, index),
                )
                objects.append(debug_object(f"disk {disk}", rect))
        if self._drag_disk is not None:
            rect = self._disk_rect(self._drag_disk, self._drag_pos)
            objects.append(debug_object(f"disk {self._drag_disk} (dragged)", rect))
        return objects

    def _debug_playfield_lines(self) -> list[str]:
        sizes = "/".join(str(len(stack)) for stack in self.pegs)
        return [f"Disks: {self._disk_count()} (per peg: {sizes})"]

    # -- per-frame ------------------------------------------------------------

    def _update_playfield(self, dt: float, mouse_pos: tuple[float, float]) -> None:
        if self._drag_peg is not None:
            target = pygame.Vector2(mouse_pos[0], mouse_pos[1] - _DRAG_LIFT)
            self._drag_pos += (target - self._drag_pos) * min(
                1.0, _DRAG_EASE_SPEED * dt
            )
            self._hover_peg = self._peg_at(mouse_pos, exclude=self._drag_peg)
        else:
            self._hover_peg = None

        if self._shake is not None:
            peg, index, t = self._shake
            t -= dt
            self._shake = (peg, index, t) if t > 0 else None

    def _spawn_win_fountain(self) -> None:
        for peg in range(len(self.peg_x)):
            self._particles.fountain(
                self._disk_center(peg, len(self.pegs[peg])), settings.WATER_SOLVED
            )

    # -- drawing ------------------------------------------------------------

    def _draw_playfield(self, surface: pygame.Surface) -> None:
        for peg in range(len(self.peg_x)):
            self._draw_rod(surface, peg)
        n = self._disk_count()
        for peg, stack in enumerate(self.pegs):
            for index, disk in enumerate(stack):
                if peg == self._drag_peg and index == len(stack) - 1:
                    continue  # drawn separately, following the cursor
                shake_x = self._shake_offset(peg, index)
                self._draw_disk(
                    surface, disk, n, self._disk_center(peg, index), shake_x
                )
        if self._drag_disk is not None:
            self._draw_disk(
                surface, self._drag_disk, n, self._drag_pos, 0.0, lifted=True
            )

    def _shake_offset(self, peg: int, index: int) -> float:
        if self._shake is None:
            return 0.0
        shake_peg, shake_index, t = self._shake
        if (peg, index) != (shake_peg, shake_index):
            return 0.0
        return math.sin(t * 55) * 6 * (t / _SHAKE_DURATION)

    def _draw_rod(self, surface: pygame.Surface, peg: int) -> None:
        x = self.peg_x[peg]
        color = settings.JUG_SLOT
        if (
            peg == self._hover_peg
            and self._drag_disk is not None
            and peg != self._drag_peg
        ):
            top = self.pegs[peg][-1] if self.pegs[peg] else None
            legal = top is None or top > self._drag_disk
            color = (
                settings.JUG_OUTLINE_TARGET_OK
                if legal
                else settings.JUG_OUTLINE_TARGET_FULL
            )
        rod = pygame.Rect(0, 0, _PEG_ROD_WIDTH, _PEG_AREA_HEIGHT)
        rod.midbottom = (x, settings.BASELINE_Y)
        pygame.draw.rect(surface, color, rod, border_radius=_PEG_ROD_WIDTH // 2)
        base = pygame.Rect(0, 0, _DISK_MAX_WIDTH + 20, 14)
        base.midtop = (x, settings.BASELINE_Y)
        pygame.draw.rect(surface, settings.JUG_SLOT, base, border_radius=6)

    def _disk_rect(
        self, rank: int, center: pygame.Vector2, shake_x: float = 0.0
    ) -> pygame.Rect:
        """Where a disk of `rank` is drawn when its center is `center`."""
        w, h = self._disk_width(rank), self._disk_height()
        rect = pygame.Rect(0, 0, round(w), round(h - 4))
        rect.center = (round(center.x + shake_x), round(center.y))
        return rect

    def _draw_disk(
        self,
        surface: pygame.Surface,
        rank: int,
        total: int,
        center: pygame.Vector2,
        shake_x: float = 0.0,
        lifted: bool = False,
    ) -> None:
        rect = self._disk_rect(rank, center, shake_x)
        color = _disk_color(rank, total)
        border_color = settings.JUG_OUTLINE_SOURCE if lifted else settings.JUG_OUTLINE
        pygame.draw.rect(surface, color, rect, border_radius=8)
        pygame.draw.rect(surface, border_color, rect, 2, border_radius=8)
