"""Traffic Jam: a 6x6 grid, one horizontal target vehicle that must drive at
least halfway through the exit on the right (see
traffic_jam_generator.TARGET_EXIT_BONUS -- reaching the wall flush isn't
enough), and a handful of other cars/trucks blocking its way. Drag a
vehicle along its own row (horizontal) or column (vertical) -- it slides as
far as whatever's currently in its path allows and no further, so unlike
Water Jug/Hanoi there's no separate "illegal move" case to reject at drop
time: the drag itself is continuously clamped to
traffic_jam_solver.movable_range(), recomputed fresh at pickup time since
only one vehicle ever moves at once (nothing else's position needs to be
tracked mid-drag). Only the target vehicle is ever allowed to slide past
the grid's own edge (its exit privilege) -- every other vehicle stays
strictly bounded by the real grid.

The one interaction that *is* rejected outright is picking up a vehicle
that's already completely boxed in (nowhere to go in either direction) --
there's nothing a drag could do with it, so that's flagged immediately at
pickup instead of silently doing nothing once the player tries.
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
from traffic_jam_generator import (
    GRID_SIZE,
    TARGET_EXIT_BONUS,
    TARGET_ROW,
    generate_level,
)
from traffic_jam_solver import Vehicle, is_solved, movable_range, occupied_cells
from tutorial import TutorialStep

MODE_KEY = "traffic_jam"
_MECHANIC_KEY = "classic"

_CELL = 74
_BOARD_TOP = 140
_GAP = 4  # visual breathing room between a vehicle's edge and its cell
_TARGET_COLOR = (224, 110, 96)
_PICKUP_SHAKE_DURATION = 0.25
_SNAP_EASE_SPEED = 18.0


def _board_left() -> int:
    return (settings.VIRTUAL_W - GRID_SIZE * _CELL) // 2


def _board_rect() -> pygame.Rect:
    """The whole grid, as drawn."""
    return pygame.Rect(_board_left(), _BOARD_TOP, GRID_SIZE * _CELL, GRID_SIZE * _CELL)


def _cell_rect(row: int, col: int) -> pygame.Rect:
    """One grid cell: what a press hit-tests against and the grid lines frame."""
    return pygame.Rect(
        _board_left() + col * _CELL, _BOARD_TOP + row * _CELL, _CELL, _CELL
    )


def _exit_rect() -> pygame.Rect:
    """The green marker in the wall where the target vehicle leaves."""
    return pygame.Rect(
        _board_left() + GRID_SIZE * _CELL - 2,
        _BOARD_TOP + TARGET_ROW * _CELL,
        16,
        _CELL,
    )


def _cell_center(row: int, col: int) -> pygame.Vector2:
    """The pixel center of one single grid cell -- only correct as a
    vehicle's own visual center when its length is 1. Every vehicle spans
    `length` cells starting at (row, col), so its own true center is offset
    by half its length beyond that -- see _vehicle_center()."""
    left = _board_left()
    return pygame.Vector2(left + (col + 0.5) * _CELL, _BOARD_TOP + (row + 0.5) * _CELL)


def _vehicle_center(vehicle, pos: tuple[int, int]) -> pygame.Vector2:
    """The pixel center of `vehicle`'s full footprint at `pos` (its
    front-left/top-left cell) -- accounts for `vehicle.length`, unlike
    _cell_center(). Using _cell_center() here instead would place every
    vehicle longer than 1 cell half its own length off from where it's
    actually drawn, which visually overlaps neighboring cells/vehicles even
    though the underlying logical positions never actually collide."""
    left = _board_left()
    row, col = pos
    if vehicle.orientation == "H":
        return pygame.Vector2(
            left + (col + vehicle.length / 2) * _CELL, _BOARD_TOP + (row + 0.5) * _CELL
        )
    return pygame.Vector2(
        left + (col + 0.5) * _CELL, _BOARD_TOP + (row + vehicle.length / 2) * _CELL
    )


def _vehicle_color(index: int, total: int) -> tuple[int, int, int]:
    if index == 0:
        return _TARGET_COLOR
    t = 0.0 if total <= 2 else (index - 1) / (total - 2)
    hue = (0.13 + 0.75 * t) % 1.0  # skip the target's own red band
    r, g, b = colorsys.hsv_to_rgb(hue, 0.5, 0.85)
    return (round(r * 255), round(g * 255), round(b * 255))


class TrafficJamBoard(GameScreen):
    MODE_KEY = MODE_KEY

    def __init__(
        self,
        on_menu: Callable[[], None] | None = None,
        progress: Progress | None = None,
    ) -> None:
        self.vehicles: tuple[Vehicle, ...] = ()
        self.positions: list[tuple[int, int]] = []
        self.visual: list[pygame.Vector2] = []
        self._drag_index: int | None = None
        self._drag_origin: tuple[int, int] | None = None
        self._drag_range: tuple[int, int] = (0, 0)
        self._drag_coord: float = 0.0
        #: (vehicle_index, seconds_remaining) for a boxed-in vehicle picked
        #: up with nowhere to go, or None
        self._shake: tuple[int, float] | None = None
        super().__init__(_MECHANIC_KEY, on_menu, progress)

    # -- level lifecycle ------------------------------------------------------

    def _setup_level_content(self) -> None:
        level = generate_level(self.level_index)
        self._current_level = level
        self.vehicles = level.vehicles
        self.positions = list(level.start)
        self.visual = [
            _vehicle_center(v, pos)
            for v, pos in zip(self.vehicles, self.positions, strict=True)
        ]
        self._drag_index = None
        self._shake = None

    def _level_name(self) -> str:
        return i18n.t("traffic_jam_vehicle_count_name", count=len(self.vehicles))

    def _goal_text(self) -> str:  # noqa: PLR6301 -- overrides the hook
        return i18n.t("goal_traffic_jam")

    def _hint_text(self) -> str:  # noqa: PLR6301 -- overrides the hook
        return i18n.t("hint_traffic_jam")

    def _tutorial_steps(self) -> list[TutorialStep]:
        target_point = _vehicle_center(self.vehicles[0], self.positions[0])
        exit_point = (
            _board_left() + GRID_SIZE * _CELL - 8,
            _BOARD_TOP + (TARGET_ROW + 0.5) * _CELL,
        )
        return [
            TutorialStep(target_point, "traffic_jam_tutorial_drag"),
            TutorialStep(exit_point, "traffic_jam_tutorial_exit"),
        ]

    def _check_solved(self) -> None:
        self.solved = is_solved(self.vehicles, tuple(self.positions), GRID_SIZE)

    # -- geometry / hit-testing ------------------------------------------------

    def _vehicle_at(self, pos: tuple[float, float]) -> int | None:
        for i, (vehicle, vp) in enumerate(
            zip(self.vehicles, self.positions, strict=True)
        ):
            for cell_row, cell_col in occupied_cells(vehicle, vp):
                if _cell_rect(cell_row, cell_col).collidepoint(pos):
                    return i
        return None

    def _vehicle_range(self, index: int) -> tuple[int, int]:
        """How far vehicle `index` can slide: (lowest, highest) row or column."""
        exit_bonus = TARGET_EXIT_BONUS if index == 0 else 0
        return movable_range(
            self.vehicles, tuple(self.positions), index, GRID_SIZE, exit_bonus
        )

    # -- input ------------------------------------------------------------------

    def _is_dragging(self) -> bool:
        return self._drag_index is not None

    def _playfield_is_clickable_at(self, pos: tuple[float, float]) -> bool:
        """A vehicle that can slide; a blocked one only shakes when pressed."""
        index = self._vehicle_at(pos)
        if index is None:
            return False
        low, high = self._vehicle_range(index)
        return low != high

    def _handle_playfield_mouse_down(self, pos: tuple[float, float]) -> None:
        index = self._vehicle_at(pos)
        if index is None:
            return
        low, high = self._vehicle_range(index)
        if low == high:
            audio.play("error")
            self._shake = (index, _PICKUP_SHAKE_DURATION)
            return
        row, col = self.positions[index]
        current = col if self.vehicles[index].orientation == "H" else row
        self._drag_index = index
        self._drag_origin = self.positions[index]
        self._drag_range = (low, high)
        self._drag_coord = float(current)
        audio.play("clink")

    def _handle_mouse_up(self, _pos: tuple[float, float]) -> None:
        if self._drag_index is None:
            return
        assert self._drag_origin is not None
        index = self._drag_index
        self._drag_index = None
        vehicle = self.vehicles[index]
        row, col = self._drag_origin
        low, high = self._drag_range
        new_coord = max(low, min(high, round(self._drag_coord)))
        original_coord = col if vehicle.orientation == "H" else row
        new_pos = (row, new_coord) if vehicle.orientation == "H" else (new_coord, col)

        if new_coord != original_coord:
            origin_px = _vehicle_center(vehicle, self._drag_origin)
            self.positions[index] = new_pos
            self.moves += 1
            self._particles.burst(
                origin_px, _vehicle_center(vehicle, new_pos), settings.DROPLET
            )
            audio.play("click")

        was_solved = self.solved
        self._check_solved()
        if self.solved and not was_solved:
            self._record_win()
            audio.play("solved")

    # -- per-frame ------------------------------------------------------------

    def _update_playfield(self, dt: float, mouse_pos: tuple[float, float]) -> None:
        if self._drag_index is not None:
            index = self._drag_index
            vehicle = self.vehicles[index]
            assert self._drag_origin is not None
            row, col = self._drag_origin
            low, high = self._drag_range
            left = _board_left()
            # inverse of _vehicle_center()'s own offset -- without
            # subtracting half the vehicle's length here, a vehicle longer
            # than 1 cell would visually lag half its own length behind
            # wherever the cursor actually is
            if vehicle.orientation == "H":
                raw = (mouse_pos[0] - left) / _CELL - vehicle.length / 2
            else:
                raw = (mouse_pos[1] - _BOARD_TOP) / _CELL - vehicle.length / 2
            self._drag_coord = max(low, min(high, raw))
            coord = self._drag_coord
            if vehicle.orientation == "H":
                fixed_y = _BOARD_TOP + (row + 0.5) * _CELL
                self.visual[index] = pygame.Vector2(
                    left + (coord + vehicle.length / 2) * _CELL, fixed_y
                )
            else:
                fixed_x = left + (col + 0.5) * _CELL
                self.visual[index] = pygame.Vector2(
                    fixed_x, _BOARD_TOP + (coord + vehicle.length / 2) * _CELL
                )

        ease_t = min(1.0, _SNAP_EASE_SPEED * dt)
        for i, pos in enumerate(self.positions):
            if i == self._drag_index:
                continue
            target = _vehicle_center(self.vehicles[i], pos)
            self.visual[i] += (target - self.visual[i]) * ease_t

        if self._shake is not None:
            index, t = self._shake
            t -= dt
            self._shake = (index, t) if t > 0 else None

    def _spawn_win_fountain(self) -> None:
        for vehicle, pos in zip(self.vehicles, self.positions, strict=True):
            self._particles.fountain(
                _vehicle_center(vehicle, pos), settings.WATER_SOLVED
            )

    # -- debug (F2, F1) -------------------------------------------------------

    def _debug_playfield_objects(self) -> list[DebugObject]:
        """The grid, its cells and the exit, then the vehicles as drawn (the dragged
        one last)."""
        objects = [debug_object("board", _board_rect())]
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                objects.append(debug_object(f"cell {row},{col}", _cell_rect(row, col)))
        objects.append(debug_object("exit", _exit_rect()))
        # the dragged vehicle is drawn last, on top, so it is listed last too
        order = [i for i in range(len(self.vehicles)) if i != self._drag_index]
        if self._drag_index is not None:
            order.append(self._drag_index)
        for i in order:
            name = "target vehicle" if i == 0 else f"vehicle {i}"
            rect = self._vehicle_rect(i, self.vehicles[i], self.visual[i])
            objects.append(debug_object(name, rect))
        return objects

    def _debug_playfield_lines(self) -> list[str]:
        blocked = 0
        for i in range(len(self.vehicles)):
            low, high = self._vehicle_range(i)
            blocked += low == high
        return [f"Vehicles: {len(self.vehicles)} ({blocked} boxed in)"]

    # -- drawing ------------------------------------------------------------

    def _draw_playfield(self, surface: pygame.Surface) -> None:
        self._draw_board(surface)
        total = len(self.vehicles)
        for i, vehicle in enumerate(self.vehicles):
            if i == self._drag_index:
                continue
            self._draw_vehicle(surface, i, vehicle, self.visual[i], total)
        if self._drag_index is not None:
            self._draw_vehicle(
                surface,
                self._drag_index,
                self.vehicles[self._drag_index],
                self.visual[self._drag_index],
                total,
                lifted=True,
            )

    @staticmethod
    def _draw_board(surface: pygame.Surface) -> None:
        left = _board_left()
        board_rect = _board_rect()
        pygame.draw.rect(surface, settings.BG_BOTTOM, board_rect, border_radius=6)
        for i in range(GRID_SIZE + 1):
            x = left + i * _CELL
            pygame.draw.line(
                surface,
                settings.JUG_SLOT,
                (x, _BOARD_TOP),
                (x, _BOARD_TOP + GRID_SIZE * _CELL),
            )
            y = _BOARD_TOP + i * _CELL
            pygame.draw.line(
                surface, settings.JUG_SLOT, (left, y), (left + GRID_SIZE * _CELL, y)
            )
        pygame.draw.rect(surface, settings.JUG_OUTLINE, board_rect, 3, border_radius=6)

        pygame.draw.rect(
            surface, settings.JUG_OUTLINE_TARGET_OK, _exit_rect(), border_radius=4
        )

    def _shake_offset(self, index: int) -> float:
        if self._shake is None or self._shake[0] != index:
            return 0.0
        t = self._shake[1]
        return math.sin(t * 55) * 6 * (t / _PICKUP_SHAKE_DURATION)

    def _vehicle_rect(
        self, index: int, vehicle: Vehicle, center: pygame.Vector2
    ) -> pygame.Rect:
        """Where vehicle `index` is drawn when its center is `center` (the
        shake of a boxed-in pick-up included)."""
        if vehicle.orientation == "H":
            w, h = vehicle.length * _CELL - _GAP * 2, _CELL - _GAP * 2
        else:
            w, h = _CELL - _GAP * 2, vehicle.length * _CELL - _GAP * 2
        rect = pygame.Rect(0, 0, w, h)
        rect.center = (round(center.x + self._shake_offset(index)), round(center.y))
        return rect

    def _draw_vehicle(
        self,
        surface: pygame.Surface,
        index: int,
        vehicle: Vehicle,
        center: pygame.Vector2,
        total: int,
        lifted: bool = False,
    ) -> None:
        rect = self._vehicle_rect(index, vehicle, center)

        color = _vehicle_color(index, total)
        border = settings.JUG_OUTLINE_SOURCE if lifted else settings.JUG_OUTLINE
        pygame.draw.rect(surface, color, rect, border_radius=10)
        pygame.draw.rect(surface, border, rect, 2, border_radius=10)
