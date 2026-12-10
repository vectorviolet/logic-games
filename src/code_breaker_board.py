"""Code Breaker: a hidden secret of `length` pegs, each one of `colors`
possible colors (repeats allowed), regenerated fresh -- but deterministically,
seeded by level_index like every other bundled game's generation -- every
level. Drag a color from the palette onto a slot in the active guess row;
the moment every slot in that row is filled it's scored immediately and
locked in, matching every other bundled game's "the drag itself is the
confirm, no separate submit step" convention (Water Jug's pour, Hanoi's
disk drop, Traffic Jam's vehicle slide all work the same way).

Unlike Water Jug/Traffic Jam, there's no separate generator/solver module
here: those two need a BFS to *guarantee* a level is solvable and (for Traffic
Jam) to measure a true minimum-moves difficulty. Code Breaker has neither
concern -- any random secret is solvable by definition (the player can
always find it by exhaustive deduction), and its difficulty is just how
big the code space is (colors ** length), not a shortest-path property --
so growing `length`/`colors` with the level index (both capped) is difficulty
enough on its own, and the existing per-level best-move (fewest guesses)
tracking in progress.py needs nothing extra to be meaningful here.

Only the active (bottommost unscored) row ever accepts input -- past
guesses are locked history. Feedback pegs are always drawn black-pegs-first
then white-pegs-then-empty, exactly like the classic code-breaking board game,
specifically so their on-screen order never leaks *which* guess position
each one refers to.
"""

from __future__ import annotations

import colorsys
import random
from collections import Counter
from collections.abc import Sequence
from typing import TYPE_CHECKING, Callable

import pygame
from pygamine.app.debug import DebugObject

import audio
import i18n
import settings
from debug_borders import debug_object
from game_screen import GameScreen
from progress import Progress
from tutorial import TutorialStep

if TYPE_CHECKING:
    from pygame.typing import Point

MODE_KEY = "code_breaker"
_MECHANIC_KEY = "classic"

_STARTING_LENGTH = 4
_MAX_LENGTH = 6
_STARTING_COLORS = 6
_MAX_COLORS = 8

_ROWS_TOP = 130
_ROW_HEIGHT = 46
#: only the most recent _VISIBLE_ROWS rows (history + the active one) are
#: drawn/interactive-adjacent -- a human solving by hand rarely needs more
#: than a handful of guesses in view at once, and this keeps the board a
#: fixed size regardless of how long a level takes
_VISIBLE_ROWS = 8

_SLOT_SIZE = 40
_SLOT_GAP = 12
_FEEDBACK_DOT = 12
_FEEDBACK_GAP = 6
_FEEDBACK_GAP_FROM_SLOTS = 26

_PALETTE_SIZE = 46
_PALETTE_GAP = 20
_PALETTE_Y = settings.VIRTUAL_H - 150

_DRAG_EASE_SPEED = 18.0
_DRAG_LIFT = 40

_FEEDBACK_BLACK = (24, 26, 32)
_FEEDBACK_WHITE = (236, 238, 244)


def score_guess(secret: list[int], guess: list[int]) -> tuple[int, int]:
    """Classic code-breaking feedback: (black, white) pegs for `guess` against
    `secret`. Black = right color in the right slot. White = right color,
    wrong slot -- repeated colors need care here (a color's white count
    can't exceed how many of it are actually left over on each side once
    every exact match is set aside), which is exactly what running a
    Counter over just the *non-black* leftovers on each side gets right."""
    black = sum(s == g for s, g in zip(secret, guess, strict=True))
    secret_left = Counter(s for s, g in zip(secret, guess, strict=True) if s != g)
    guess_left = Counter(g for s, g in zip(secret, guess, strict=True) if s != g)
    white = sum(min(secret_left[c], count) for c, count in guess_left.items())
    return black, white


def _peg_color(index: int, total: int) -> tuple[int, int, int]:
    """Evenly spaced around the *full* hue wheel. Unlike Hanoi/Traffic Jam's
    gradient (rank/position there implies an order worth showing), Code Breaker's
    colors are categorical with no inherent ordering -- spacing by
    index/total (not index/(total-1)) keeps every color, including the
    first and last, maximally distinct from its neighbors instead of
    nearly identical."""
    hue = index / max(1, total)
    r, g, b = colorsys.hsv_to_rgb(hue, 0.65, 0.92)
    return (round(r * 255), round(g * 255), round(b * 255))


def _slot_positions(length: int) -> tuple[list[int], list[int]]:
    slots_w = length * _SLOT_SIZE + (length - 1) * _SLOT_GAP
    feedback_w = length * _FEEDBACK_DOT + (length - 1) * _FEEDBACK_GAP
    total_w = slots_w + _FEEDBACK_GAP_FROM_SLOTS + feedback_w
    left = settings.VIRTUAL_W // 2 - total_w // 2
    slot_x = [
        left + _SLOT_SIZE // 2 + i * (_SLOT_SIZE + _SLOT_GAP) for i in range(length)
    ]
    feedback_left = left + slots_w + _FEEDBACK_GAP_FROM_SLOTS
    feedback_x = [
        feedback_left + _FEEDBACK_DOT // 2 + i * (_FEEDBACK_DOT + _FEEDBACK_GAP)
        for i in range(length)
    ]
    return slot_x, feedback_x


def _palette_positions(colors: int) -> list[int]:
    total_w = colors * _PALETTE_SIZE + (colors - 1) * _PALETTE_GAP
    left = settings.VIRTUAL_W // 2 - total_w // 2
    return [
        left + _PALETTE_SIZE // 2 + i * (_PALETTE_SIZE + _PALETTE_GAP)
        for i in range(colors)
    ]


def _draw_peg(
    surface: pygame.Surface,
    center: Point,
    radius: int,
    fill: tuple[int, int, int],
    border: tuple[int, int, int],
    border_width: int = 2,
) -> None:
    pygame.draw.circle(surface, fill, center, radius)
    pygame.draw.circle(surface, border, center, radius, border_width)


class CodeBreakerBoard(GameScreen):
    MODE_KEY = MODE_KEY

    def __init__(
        self,
        on_menu: Callable[[], None] | None = None,
        progress: Progress | None = None,
    ) -> None:
        self.secret: list[int] = []
        self.guess: list[int | None] = []
        #: completed rows, oldest first: (colors_guessed, black_pegs, white_pegs)
        self.history: list[tuple[list[int], int, int]] = []
        self._slot_x: list[int] = []
        self._feedback_x: list[int] = []
        self._palette_x: list[int] = []
        self._colors_count = 0
        #: ("slot", index) or ("palette", index) -- only used to know
        #: whether a canceled drag needs to leave a slot cleared (it
        #: already is, cleared at pickup time) versus a palette drag,
        #: which never removes anything since the palette isn't consumed
        self._drag_source: tuple[str, int] | None = None
        self._drag_color: int | None = None
        self._drag_pos = pygame.Vector2(0, 0)
        self._hover_slot: int | None = None
        self._last_row_y = 0
        super().__init__(_MECHANIC_KEY, on_menu, progress)

    # -- level lifecycle ------------------------------------------------------

    def _code_length(self) -> int:
        return min(_MAX_LENGTH, _STARTING_LENGTH + self.level_index // 4)

    def _color_count(self) -> int:
        return min(_MAX_COLORS, _STARTING_COLORS + self.level_index // 3)

    def _setup_level_content(self) -> None:
        length = self._code_length()
        colors = self._color_count()
        rng = random.Random(self.level_index)
        self.secret = [rng.randrange(colors) for _ in range(length)]
        self._current_level = (length, colors)
        self.guess = [None] * length
        self.history = []
        self._colors_count = colors
        self._slot_x, self._feedback_x = _slot_positions(length)
        self._palette_x = _palette_positions(colors)
        self._drag_source = None
        self._drag_color = None
        self._hover_slot = None
        self._last_row_y = self._row_y(0)

    def _level_name(self) -> str:
        return i18n.t(
            "code_breaker_level_name",
            length=self._code_length(),
            colors=self._color_count(),
        )

    def _goal_text(self) -> str:
        return i18n.t(
            "goal_code_breaker", length=self._code_length(), colors=self._color_count()
        )

    def _hint_text(self) -> str:  # noqa: PLR6301 -- overrides the hook
        return i18n.t("hint_code_breaker")

    def _tutorial_steps(self) -> list[TutorialStep]:
        palette_point = (self._palette_x[0], _PALETTE_Y)
        active_row_y = self._row_y(self._active_row_index())
        feedback_point = (self._feedback_x[0], active_row_y)
        return [
            TutorialStep(palette_point, "code_breaker_tutorial_drag"),
            TutorialStep(feedback_point, "code_breaker_tutorial_feedback"),
        ]

    def _check_solved(self) -> None:
        self.solved = bool(self.history) and self.history[-1][1] == len(self.secret)

    # -- geometry / hit-testing ------------------------------------------------

    @staticmethod
    def _row_y(row_index: int) -> int:
        return _ROWS_TOP + row_index * _ROW_HEIGHT

    def _shown_history(self) -> list[tuple[list[int], int, int]]:
        limit = _VISIBLE_ROWS - 1
        return self.history[-limit:] if limit > 0 else []

    def _active_row_index(self) -> int:
        return len(self._shown_history())

    def _row_slot_rect(self, col: int, row_index: int) -> pygame.Rect:
        """The slot in column `col` of row `row_index`, as drawn."""
        rect = pygame.Rect(0, 0, _SLOT_SIZE, _SLOT_SIZE)
        rect.center = (self._slot_x[col], self._row_y(row_index))
        return rect

    def _slot_rect(self, col: int) -> pygame.Rect:
        """A slot of the active row, the only row a press or drop hits."""
        return self._row_slot_rect(col, self._active_row_index())

    def _slot_at(self, pos: tuple[float, float]) -> int | None:
        for col in range(len(self._slot_x)):
            if self._slot_rect(col).collidepoint(pos):
                return col
        return None

    def _palette_rect(self, index: int) -> pygame.Rect:
        rect = pygame.Rect(0, 0, _PALETTE_SIZE, _PALETTE_SIZE)
        rect.center = (self._palette_x[index], _PALETTE_Y)
        return rect

    def _palette_at(self, pos: tuple[float, float]) -> int | None:
        for index in range(len(self._palette_x)):
            if self._palette_rect(index).collidepoint(pos):
                return index
        return None

    # -- input ------------------------------------------------------------------

    def _is_dragging(self) -> bool:
        return self._drag_color is not None

    def _playfield_is_clickable_at(self, pos: tuple[float, float]) -> bool:
        """A palette color, or a slot that already holds one."""
        slot = self._slot_at(pos)
        if slot is not None and self.guess[slot] is not None:
            return True
        return self._palette_at(pos) is not None

    def _handle_playfield_mouse_down(self, pos: tuple[float, float]) -> None:
        slot = self._slot_at(pos)
        if slot is not None and self.guess[slot] is not None:
            self._drag_source = ("slot", slot)
            self._drag_color = self.guess[slot]
            self.guess[slot] = None
            self._drag_pos = pygame.Vector2(*self._slot_rect(slot).center)
            audio.play("clink")
            return
        palette_index = self._palette_at(pos)
        if palette_index is not None:
            self._drag_source = ("palette", palette_index)
            self._drag_color = palette_index
            self._drag_pos = pygame.Vector2(*self._palette_rect(palette_index).center)
            audio.play("clink")

    def _handle_mouse_up(self, pos: tuple[float, float]) -> None:
        if self._drag_color is None:
            return
        color = self._drag_color
        self._drag_color = None
        self._drag_source = None

        slot = self._slot_at(pos)
        if slot is None:
            return  # canceled -- a slot pickup already cleared itself above
        self.guess[slot] = color
        audio.play("click")
        if all(value is not None for value in self.guess):
            self._submit_guess()

    def _submit_guess(self) -> None:
        row_y = self._row_y(self._active_row_index())
        guess = [color for color in self.guess if color is not None]
        assert len(guess) == len(self.guess)  # only called with every slot filled
        black, white = score_guess(self.secret, guess)
        self.history.append((guess, black, white))
        self._last_row_y = row_y
        self.moves += 1
        was_solved = self.solved
        self._check_solved()
        if self.solved and not was_solved:
            self._record_win()
            audio.play("solved")
        if not self.solved:
            self.guess = [None] * len(self.secret)

    # -- per-frame ------------------------------------------------------------

    def _update_playfield(self, dt: float, mouse_pos: tuple[float, float]) -> None:
        if self._drag_color is not None:
            target = pygame.Vector2(mouse_pos[0], mouse_pos[1] - _DRAG_LIFT)
            self._drag_pos += (target - self._drag_pos) * min(
                1.0, _DRAG_EASE_SPEED * dt
            )
            self._hover_slot = self._slot_at(mouse_pos)
        else:
            self._hover_slot = None

    def _spawn_win_fountain(self) -> None:
        for x in self._slot_x:
            self._particles.fountain(
                pygame.Vector2(x, self._last_row_y), settings.WATER_SOLVED
            )

    # -- drawing ------------------------------------------------------------

    # -- debug (F2, F1) -------------------------------------------------------

    def _debug_playfield_objects(self) -> list[DebugObject]:
        """The scored rows' slots, the active row's slots (what a drop hits)
        and the palette pegs, as drawn."""
        objects = []
        for row_index in range(self._active_row_index()):
            for col in range(len(self._slot_x)):
                rect = self._row_slot_rect(col, row_index)
                objects.append(debug_object(f"row {row_index} slot {col}", rect))
        for col in range(len(self._slot_x)):
            objects.append(debug_object(f"guess slot {col}", self._slot_rect(col)))
        for index in range(len(self._palette_x)):
            objects.append(debug_object(f"palette {index}", self._palette_rect(index)))
        return objects

    def _debug_playfield_lines(self) -> list[str]:
        filled = sum(color is not None for color in self.guess)
        return [
            f"Code: {len(self.secret)} slots, {self._colors_count} colors",
            f"Guesses made: {len(self.history)}, slots filled: {filled}",
        ]

    # -- drawing ------------------------------------------------------------

    def _draw_playfield(self, surface: pygame.Surface) -> None:
        self._draw_palette(surface)
        shown = self._shown_history()
        for row_index, (colors, black, white) in enumerate(shown):
            self._draw_row(
                surface, self._row_y(row_index), colors, feedback=(black, white)
            )
        self._draw_row(surface, self._row_y(len(shown)), self.guess, feedback=None)
        if self._drag_color is not None:
            color = _peg_color(self._drag_color, self._colors_count)
            _draw_peg(
                surface,
                self._drag_pos,
                _SLOT_SIZE // 2,
                color,
                settings.JUG_OUTLINE_SOURCE,
            )

    def _draw_row(
        self,
        surface: pygame.Surface,
        y: int,
        colors: Sequence[int | None],
        feedback: tuple[int, int] | None,
    ) -> None:
        """`feedback` is None for the active row (nothing scored yet, and
        the only row hover-highlighting applies to) or the (black, white)
        peg counts for an already-scored, locked history row."""
        for col, value in enumerate(colors):
            center = (self._slot_x[col], y)
            border = settings.JUG_OUTLINE
            if (
                feedback is None
                and col == self._hover_slot
                and self._drag_color is not None
            ):
                border = settings.JUG_OUTLINE_TARGET_OK
            fill = (
                settings.JUG_SLOT
                if value is None
                else _peg_color(value, self._colors_count)
            )
            _draw_peg(surface, center, _SLOT_SIZE // 2, fill, border)
        if feedback is not None:
            self._draw_feedback(surface, y, *feedback)

    def _draw_feedback(
        self, surface: pygame.Surface, y: int, black: int, white: int
    ) -> None:
        white_end = black + white
        for i, x in enumerate(self._feedback_x):
            if i < black:
                color = _FEEDBACK_BLACK
            elif i < white_end:
                color = _FEEDBACK_WHITE
            else:
                color = settings.JUG_SLOT
            pygame.draw.circle(surface, color, (x, y), _FEEDBACK_DOT // 2)
            pygame.draw.circle(
                surface, settings.JUG_OUTLINE, (x, y), _FEEDBACK_DOT // 2, 1
            )

    def _draw_palette(self, surface: pygame.Surface) -> None:
        for i, x in enumerate(self._palette_x):
            _draw_peg(
                surface,
                (x, _PALETTE_Y),
                _PALETTE_SIZE // 2,
                _peg_color(i, self._colors_count),
                settings.JUG_OUTLINE,
            )
