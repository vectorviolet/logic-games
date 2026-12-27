"""Shared chrome for every bundled game's play screen: level unlock/progress
tracking, the Prev/Reset/Next/Menu button row, the language toggle, particle
bursts, press-punch feedback, and the win overlay with its pop-in title and
best-move tracking.

A game (PuzzleBoard for Water Jug, HanoiBoard for Tower of Hanoi, ...)
subclasses GameScreen and only has to say what its level *is* and how to
play/draw it -- see the "overridden by each game" section below. Everything
here is deliberately agnostic to what a "level" contains: it's cached as
self._current_level (any type) and only ever handed back out through the
`level` property or the abstract hooks that format/use it.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable

import pygame
from pygamine.app.debug import DebugObject

import audio
import i18n
import prompt_text
import settings
from background import build_gradient
from cursors import GRAB, HAND, POINTER
from debug_borders import debug_object
from language_toggle import LanguageToggle
from particles import ParticleSystem
from progress import Progress
from tutorial import Tutorial, TutorialStep

logger = logging.getLogger(__name__)

#: space kept free on each side of the HUD hint line
_HINT_MARGIN = 20

# ease-out-back: overshoots past 1.0 before settling there -- used for the
# "Solved!" title's pop-in
_BACK_C1 = 1.70158
_BACK_C3 = _BACK_C1 + 1


def _ease_out_back(t: float) -> float:
    return 1 + _BACK_C3 * (t - 1) ** 3 + _BACK_C1 * (t - 1) ** 2


def _press_scale(
    started_ms: int | None, duration_ms: int = 140, dip: float = 0.88
) -> float:
    """1.0 normally; dips to `dip` the instant a button is pressed and
    springs back to 1.0 over `duration_ms` -- there's no separate "release"
    trigger since these buttons act on mouse-down, not a held press."""
    if started_ms is None:
        return 1.0
    elapsed = pygame.time.get_ticks() - started_ms
    if elapsed >= duration_ms:
        return 1.0
    t = elapsed / duration_ms
    eased = t * t * (3 - 2 * t)  # smoothstep
    return dip + (1.0 - dip) * eased


@dataclass
class _Button:
    rect: pygame.Rect
    label_key: str
    action: Callable[[], None]
    disabled: bool = False


class GameScreen:
    #: set by subclasses -- keys this game's saved progress separately from
    #: every other bundled game (and, for Water Jug, from its other target
    #: mode -- see progress.py)
    MODE_KEY: str = ""
    #: stands in for "no real ceiling" wherever Progress's API wants a
    #: concrete total_levels -- every bundled game's levels are unbounded
    #: (Water Jug generates past its curated list, Hanoi just adds a disk)
    _UNBOUNDED_LEVEL_COUNT = 1_000_000

    def __init__(
        self,
        mechanic_key: str,
        on_menu: Callable[[], None] | None = None,
        progress: Progress | None = None,
    ) -> None:
        self.mechanic_key = mechanic_key
        self.on_menu = on_menu
        self.progress = progress if progress is not None else Progress()

        self.font = pygame.font.Font(settings.FONT_REGULAR, 22)
        self.font_big = pygame.font.Font(settings.FONT_BOLD, 42)
        self.font_small = pygame.font.Font(settings.FONT_REGULAR, 16)

        self.level_index = 0
        self.moves = 0
        self.solved = False
        #: how many levels (from index 0) are currently unlocked; refreshed
        #: by _load_level() and again by _record_win() the moment a level
        #: is solved, since that's what unlocks the next one
        self._unlocked_count = 1
        self._is_new_best = False
        self._best_moves_for_level: int | None = None
        self._win_started_ms: int | None = None
        self._press_key: str | None = None
        self._press_started_ms: int | None = None
        self._particles: ParticleSystem = (
            ParticleSystem()
        )  # replaced fresh by _load_level()
        self._current_level: Any = None  # set for real by _setup_level_content()
        self._language_toggle = LanguageToggle(
            pygame.Rect(settings.VIRTUAL_W - 28 - 90, 66, 90, 36)
        )
        self._load_level(0)
        self._tutorial = self._build_tutorial_if_due()

    def _build_tutorial_if_due(self) -> Tutorial | None:
        """A one-time onboarding pass, shown only the very first time this
        game is opened with nothing yet unlocked past level 0 -- an
        existing player who already has progress here is grandfathered in
        silently (marked seen without ever showing it) instead of an
        onboarding overlay suddenly appearing on a game they already know
        how to play."""
        if self.progress.has_seen_tutorial(self.MODE_KEY):
            return None
        if self._unlocked_count > 1:
            self.progress.mark_tutorial_seen(self.MODE_KEY)
            return None
        steps = self._tutorial_steps()
        if not steps:
            self.progress.mark_tutorial_seen(self.MODE_KEY)
            return None
        return Tutorial(steps)

    @property
    def level(self) -> Any:
        # cached at level-load time, not recomputed here -- a generated
        # level can be expensive (e.g. Water Jug's BFS solver), and `level`
        # is read every frame (goal text, HUD title), not just on load
        return self._current_level

    # -- overridden by each game ---------------------------------------------

    def _setup_level_content(self) -> None:
        """Build whatever self.level_index needs: jugs, pegs and disks,
        whatever this game's playfield is. Must set self._current_level."""
        raise NotImplementedError

    def _check_solved(self) -> None:
        raise NotImplementedError

    def _goal_text(self) -> str:
        raise NotImplementedError

    def _level_name(self) -> str:
        """Short label for the HUD title, e.g. "12 - 3 - 8" or "5 disks"."""
        raise NotImplementedError

    def _hint_text(self) -> str:
        """Base play-instructions hint; _draw_hud() appends the "solve to
        unlock" hint on top of this itself, once relevant."""
        raise NotImplementedError

    def _tutorial_steps(self) -> list[TutorialStep]:  # noqa: PLR6301 -- overrides the hook
        """Optional one-time onboarding steps for this game -- see
        tutorial.py. Called once, right after level 0 has finished
        setting up (self.jugs/self.pegs/self.vehicles/... already exist),
        so a step's point can be a real screen position rather than a
        guess at where one will later end up. Empty by default; a game
        that doesn't override this just never shows a tutorial."""
        return []

    def _handle_playfield_mouse_down(self, pos: tuple[float, float]) -> None:
        raise NotImplementedError

    def _handle_mouse_up(self, pos: tuple[float, float]) -> None:
        raise NotImplementedError

    def _update_playfield(self, dt: float, mouse_pos: tuple[float, float]) -> None:
        raise NotImplementedError

    def _is_dragging(self) -> bool:
        """True while the player holds a piece (the cursor is a closed hand)."""
        raise NotImplementedError

    def _playfield_is_clickable_at(self, pos: tuple[float, float]) -> bool:
        """True when a click at `pos` on the playfield would act: pick a piece
        up, or step the player (the cursor is a pointing hand)."""
        raise NotImplementedError

    def _draw_playfield(self, surface: pygame.Surface) -> None:
        raise NotImplementedError

    def _spawn_win_fountain(self) -> None:
        raise NotImplementedError

    def _debug_playfield_objects(self) -> list[DebugObject]:
        """What F2 outlines on this game's playfield (pieces, cells, drop
        targets), named and in draw order, from the rects the game draws and
        hit-tests with."""
        raise NotImplementedError

    def _debug_playfield_lines(self) -> list[str]:
        """This game's own F1 lines (what the board holds)."""
        raise NotImplementedError

    # -- level lifecycle ------------------------------------------------------

    def _load_level(self, index: int) -> None:
        self._unlocked_count = self.progress.unlocked_count(
            self.MODE_KEY, self.mechanic_key, self._UNBOUNDED_LEVEL_COUNT
        )
        # clamped (not wrapped) against what's unlocked -- Prev stops at 0,
        # Next stops at the last unlocked level, so no input path (keyboard
        # included) can ever land on a locked one
        self.level_index = max(0, min(index, self._unlocked_count - 1))
        self.moves = 0
        self.solved = False
        self._is_new_best = False
        self._best_moves_for_level = self.progress.best_moves(
            self.MODE_KEY, self.mechanic_key, self.level_index
        )
        self._win_started_ms = None
        self._particles = ParticleSystem()
        self._setup_level_content()
        logger.info(
            "Level %d started: %s/%s",
            self.level_index + 1,
            self.MODE_KEY,
            self.mechanic_key,
        )

    def _record_win(self) -> None:
        total = self._UNBOUNDED_LEVEL_COUNT
        logger.info(
            "Level %d solved: %s/%s, %d moves",
            self.level_index + 1,
            self.MODE_KEY,
            self.mechanic_key,
            self.moves,
        )
        self._is_new_best = self.progress.record_solve(
            self.MODE_KEY, self.mechanic_key, self.level_index, self.moves, total
        )
        self._unlocked_count = self.progress.unlocked_count(
            self.MODE_KEY, self.mechanic_key, total
        )
        self._best_moves_for_level = self.progress.best_moves(
            self.MODE_KEY, self.mechanic_key, self.level_index
        )
        self._win_started_ms = pygame.time.get_ticks()
        self._spawn_win_fountain()

    # -- input ------------------------------------------------------------------

    def handle_event(
        self, event: pygame.event.Event, mouse_pos: tuple[float, float]
    ) -> None:
        if self._tutorial is not None and self._tutorial.active:
            self._tutorial.handle_event(event)
            if not self._tutorial.active:
                self.progress.mark_tutorial_seen(self.MODE_KEY)
            return
        if event.type == pygame.KEYDOWN:
            self._handle_key(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_mouse_down(mouse_pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._handle_mouse_up(mouse_pos)

    def _handle_key(self, key: int) -> None:
        if key == pygame.K_r:
            self._load_level(self.level_index)
        elif key in (pygame.K_RIGHT, pygame.K_n):
            self._load_level(self.level_index + 1)
        elif key in (pygame.K_LEFT, pygame.K_p):
            self._load_level(self.level_index - 1)

    def _handle_mouse_down(self, pos: tuple[float, float]) -> None:
        if self._language_toggle.try_toggle(pos):
            return
        if self.on_menu is not None and self._menu_button_rect().collidepoint(pos):
            self._press("menu_button")
            self.on_menu()
            return

        buttons = self._overlay_buttons() if self.solved else self._buttons()
        for button in buttons:
            if button.rect.collidepoint(pos):
                if button.disabled:
                    audio.play("error")
                else:
                    self._press(button.label_key)
                    button.action()
                return
        if self.solved:
            return
        self._handle_playfield_mouse_down(pos)

    def _press(self, key: str) -> None:
        audio.play("click")
        self._press_key = key
        self._press_started_ms = pygame.time.get_ticks()

    # -- mouse cursor ---------------------------------------------------------

    def cursor_state(self, mouse_pos: tuple[float, float]) -> str:
        """Which cursor state (see cursors.py) the mouse shows at `mouse_pos`:
        grab while dragging, hand over what a click acts on, else pointer. Under
        the tutorial every click only advances it, so the pointer stays."""
        if self._tutorial is not None and self._tutorial.active:
            return POINTER
        if self._is_dragging():
            return GRAB
        if self._language_toggle.rect.collidepoint(mouse_pos):
            return HAND
        if self.on_menu is not None and self._menu_button_rect().collidepoint(
            mouse_pos
        ):
            return HAND
        buttons = self._overlay_buttons() if self.solved else self._buttons()
        for button in buttons:
            if button.rect.collidepoint(mouse_pos):
                return POINTER if button.disabled else HAND
        if not self.solved and self._playfield_is_clickable_at(mouse_pos):
            return HAND
        return POINTER

    # -- debug (F2, F1) -------------------------------------------------------

    def debug_objects(self) -> list[DebugObject]:
        """Everything F2 outlines, bottom to top: the playfield, then the
        buttons showing now (the win overlay's while solved, as in
        _handle_mouse_down()), the Menu button and the language toggle. While
        the tutorial is active every click only advances it, so only its text
        box is outlined."""
        if self._tutorial is not None and self._tutorial.active:
            # every click only advances the tutorial: the box is all there is
            box = self._tutorial.box_rect(self.font, self.font_small)
            return [debug_object("tutorial box", box)]
        objects = [] if self.solved else self._debug_playfield_objects()
        buttons = self._overlay_buttons() if self.solved else self._buttons()
        for button in buttons:
            name = f"button {button.label_key}"
            if button.disabled:
                name += " (disabled)"
            objects.append(debug_object(name, button.rect))
        if self.on_menu is not None:
            objects.append(debug_object("menu button", self._menu_button_rect()))
        objects.append(self._language_toggle.debug_object())
        return objects

    def debug_lines(self) -> list[str]:
        """Extra F1 lines: the level, moves and particles, then the game's own."""
        return [
            f"Puzzle: {self.MODE_KEY} / {self.mechanic_key}",
            f"Level: {self.level_index + 1} (unlocked {self._unlocked_count})",
            f"Moves: {self.moves}, solved: {self.solved}",
            f"Particles: {len(self._particles)}",
            *self._debug_playfield_lines(),
        ]

    # -- per-frame ------------------------------------------------------------

    def update(self, dt: float, mouse_pos: tuple[float, float]) -> None:
        if self._tutorial is not None and self._tutorial.active:
            self._tutorial.update(dt)
            return
        self._update_playfield(dt, mouse_pos)
        self._particles.update(dt)

    # -- drawing ------------------------------------------------------------

    def draw(self, surface: pygame.Surface, mouse_pos: tuple[float, float]) -> None:
        surface.blit(build_gradient(), (0, 0))
        pygame.draw.line(
            surface,
            settings.JUG_SLOT,
            (0, settings.BASELINE_Y + 2),
            (settings.VIRTUAL_W, settings.BASELINE_Y + 2),
            2,
        )
        self._draw_hud(surface)
        self._draw_playfield(surface)

        if self.solved:
            self._draw_win_overlay(surface, mouse_pos)
        else:
            for button in self._buttons():
                self._draw_button(surface, button, mouse_pos)
        if self.on_menu is not None:
            self._draw_menu_button(surface, mouse_pos)
        self._language_toggle.draw(surface, self.font_small, mouse_pos)
        # last, so a successful move's droplets fly over everything and the
        # win fountain pops brightly over the dimmed overlay veil rather
        # than getting dimmed along with it
        self._particles.draw(surface)
        if self._tutorial is not None and self._tutorial.active:
            self._tutorial.draw(surface, self.font, self.font_small)

    def _draw_hud(self, surface: pygame.Surface) -> None:
        # No total: every bundled game's levels are unbounded (an "∞" total
        # also has no glyph in the bundled font, see test_i18n.py)
        title_text = i18n.t(
            "level_title",
            index=self.level_index + 1,
            name=self._level_name(),
        )
        title = self.font_big.render(title_text, True, settings.TEXT)
        surface.blit(title, title.get_rect(midtop=(settings.VIRTUAL_W // 2, 28)))

        goal = self.font.render(self._goal_text(), True, settings.TEXT_MUTED)
        surface.blit(goal, goal.get_rect(midtop=(settings.VIRTUAL_W // 2, 78)))

        moves = self.font.render(
            i18n.t("moves_label", count=self.moves), True, settings.TEXT
        )
        surface.blit(moves, moves.get_rect(topright=(settings.VIRTUAL_W - 28, 28)))

        hint_text = self._hint_text()
        if self._next_is_locked():
            hint_text += "  •  " + i18n.t("unlock_hint")
        hint = prompt_text.render_fit(
            self.font_small,
            hint_text,
            settings.TEXT_MUTED,
            settings.VIRTUAL_W - 2 * _HINT_MARGIN,
        )
        surface.blit(
            hint,
            hint.get_rect(midbottom=(settings.VIRTUAL_W // 2, settings.VIRTUAL_H - 16)),
        )

    # -- buttons ------------------------------------------------------------

    def _next_is_locked(self) -> bool:
        """True once the player is at the frontier of what they've
        unlocked. With levels generated on demand there's no real "end" --
        the next level always exists, it just might not be unlocked yet --
        so this doubles as both "is the Next button disabled" and "show
        the unlock hint"."""
        return self.level_index >= self._unlocked_count - 1

    def _prev_is_disabled(self) -> bool:
        return self.level_index == 0

    def _buttons(self) -> list[_Button]:
        w, h = 130, 44
        y = settings.VIRTUAL_H - 78
        cx = settings.VIRTUAL_W // 2
        return [
            _Button(
                pygame.Rect(cx - 195, y, w, h),
                "prev_button",
                lambda: self._load_level(self.level_index - 1),
                disabled=self._prev_is_disabled(),
            ),
            _Button(
                pygame.Rect(cx - 65, y, w, h),
                "reset_button",
                lambda: self._load_level(self.level_index),
            ),
            _Button(
                pygame.Rect(cx + 65, y, w, h),
                "next_button",
                lambda: self._load_level(self.level_index + 1),
                disabled=self._next_is_locked(),
            ),
        ]

    def _overlay_buttons(self) -> list[_Button]:
        w, h = 180, 52
        cx, cy = settings.VIRTUAL_W // 2, settings.VIRTUAL_H // 2
        y = cy + 70
        return [
            _Button(
                pygame.Rect(cx - w - 12, y, w, h),
                "restart_button",
                lambda: self._load_level(self.level_index),
            ),
            _Button(
                pygame.Rect(cx + 12, y, w, h),
                "next_level_button",
                lambda: self._load_level(self.level_index + 1),
            ),
        ]

    @staticmethod
    def _menu_button_rect() -> pygame.Rect:
        return pygame.Rect(28, 24, 112, 40)

    def _draw_menu_button(
        self, surface: pygame.Surface, mouse_pos: tuple[float, float]
    ) -> None:
        self._draw_button(
            surface,
            _Button(self._menu_button_rect(), "menu_button", lambda: None),
            mouse_pos,
        )

    def _draw_button(
        self, surface: pygame.Surface, button: _Button, mouse_pos: tuple[float, float]
    ) -> None:
        if button.disabled:
            bg = settings.BUTTON_BG
            text_color = settings.TEXT_MUTED
        else:
            bg = (
                settings.BUTTON_BG_HOVER
                if button.rect.collidepoint(mouse_pos)
                else settings.BUTTON_BG
            )
            text_color = settings.TEXT

        # only the chrome (background/border) scales with the press-punch --
        # the label stays put at full size so the text never blurs/resamples
        scale = (
            1.0
            if button.label_key != self._press_key
            else _press_scale(self._press_started_ms)
        )
        chrome_rect = button.rect
        if scale != 1.0:
            chrome_rect = pygame.Rect(
                0,
                0,
                round(button.rect.width * scale),
                round(button.rect.height * scale),
            )
            chrome_rect.center = button.rect.center

        pygame.draw.rect(surface, bg, chrome_rect, border_radius=10)
        pygame.draw.rect(
            surface,
            settings.JUG_SLOT if button.disabled else settings.BUTTON_BORDER,
            chrome_rect,
            2,
            border_radius=10,
        )
        label = self.font.render(i18n.t(button.label_key), True, text_color)
        surface.blit(label, label.get_rect(center=button.rect.center))

    def _draw_win_overlay(
        self, surface: pygame.Surface, mouse_pos: tuple[float, float]
    ) -> None:
        veil = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H), pygame.SRCALPHA)
        veil.fill(settings.OVERLAY)
        surface.blit(veil, (0, 0))

        cx, cy = settings.VIRTUAL_W // 2, settings.VIRTUAL_H // 2
        title = self.font_big.render(i18n.t("solved_title"), True, settings.TEXT_GOOD)
        title = self._pop_in(title)
        surface.blit(title, title.get_rect(center=(cx, cy - 40)))
        sub = self.font.render(
            i18n.t_count("moves_count", self.moves), True, settings.TEXT
        )
        surface.blit(sub, sub.get_rect(center=(cx, cy)))

        if self._is_new_best:
            best_text, best_color = i18n.t("new_best_label"), settings.TEXT_GOOD
        else:
            best_text = i18n.t_count(
                "best_moves", self._best_moves_for_level or self.moves
            )
            best_color = settings.TEXT_MUTED
        best = self.font_small.render(best_text, True, best_color)
        surface.blit(best, best.get_rect(center=(cx, cy + 30)))

        for button in self._overlay_buttons():
            self._draw_button(surface, button, mouse_pos)

    def _pop_in(self, image: pygame.Surface, duration_ms: int = 260) -> pygame.Surface:
        """Scales `image` up from nothing with a slight overshoot, driven by
        how long ago _record_win() ran -- returns it unscaled once done."""
        if self._win_started_ms is None:
            return image
        elapsed = pygame.time.get_ticks() - self._win_started_ms
        if elapsed >= duration_ms:
            return image
        scale = max(0.05, _ease_out_back(elapsed / duration_ms))
        return pygame.transform.rotozoom(image, 0, scale)
