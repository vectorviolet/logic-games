"""Shared board for every puzzle mode: jug layout, drag-to-pour input, and
HUD/button chrome. A mode subclasses this and only has to say what a jug's
target is and when the level counts as solved -- the mechanics (drag a jug
with water onto another, it pours until one side gives out) are identical
across modes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import pygame

import audio
import i18n
import settings
from background import build_gradient
from jug import Jug
from language_toggle import LanguageToggle
from progress import Progress


@dataclass
class _Button:
    rect: pygame.Rect
    label_key: str
    action: Callable[[], None]
    disabled: bool = False


class PuzzleBoard:
    #: set by subclasses to their tuple of Level/ExactLevel entries
    LEVELS: tuple = ()
    #: set by subclasses -- keys this mode's saved progress separately
    #: from the other target mode (see progress.py)
    MODE_KEY: str = ""

    def __init__(self, allow_fill_drain: bool = False, on_menu: Callable[[], None] | None = None,
                 progress: Progress | None = None) -> None:
        self.allow_fill_drain = allow_fill_drain
        self.mechanic_key = "fill_drain" if allow_fill_drain else "pour"
        self.on_menu = on_menu
        self.progress = progress if progress is not None else Progress()

        self.font = pygame.font.SysFont("Segoe UI", 22)
        self.font_big = pygame.font.SysFont("Segoe UI", 42, bold=True)
        self.font_small = pygame.font.SysFont("Segoe UI", 16)

        self.level_index = 0
        self.jugs: list[Jug] = []
        self.moves = 0
        self.solved = False
        self.dragging_index: int | None = None
        self.hover_index: int | None = None
        #: "faucet" | "drain" | None -- which flank icon the dragged jug is over
        self.hover_special: str | None = None
        self.faucet_rect: pygame.Rect | None = None
        self.drain_rect: pygame.Rect | None = None
        #: how many levels (from index 0) are currently unlocked; refreshed
        #: by _load_level() and again by _record_win() the moment a level
        #: is solved, since that's what unlocks the next one
        self._unlocked_count = 1
        self._is_new_best = False
        self._best_moves_for_level: int | None = None
        self._language_toggle = LanguageToggle(pygame.Rect(settings.VIRTUAL_W - 28 - 90, 66, 90, 36))
        self._load_level(0)

    @property
    def level(self):
        return self.LEVELS[self.level_index]

    # -- overridden by each mode ---------------------------------------------

    def _check_solved(self) -> None:
        raise NotImplementedError

    def _target_for(self, jug: Jug) -> int | None:
        """The exact liter amount that should make `jug` flash as solved,
        or None if this mode doesn't highlight individual jugs that way."""
        raise NotImplementedError

    def _goal_text(self) -> str:
        raise NotImplementedError

    # -- level lifecycle ------------------------------------------------------

    def _load_level(self, index: int) -> None:
        self._unlocked_count = self.progress.unlocked_count(self.MODE_KEY, self.mechanic_key, len(self.LEVELS))
        # clamped (not wrapped) against what's unlocked -- Prev stops at 0,
        # Next stops at the last unlocked level, so no input path (keyboard
        # included) can ever land on a locked one
        self.level_index = max(0, min(index, self._unlocked_count - 1))
        level = self.LEVELS[self.level_index]
        jug_rects = self._layout(level.capacities)
        self.jugs = [Jug(i, cap, rect) for i, (cap, rect) in enumerate(zip(level.capacities, jug_rects))]
        for jug in self.jugs:
            jug.reset(jug.capacity if jug.index == 0 else 0)
        self.moves = 0
        self.solved = False
        self.dragging_index = None
        self.hover_index = None
        self.hover_special = None
        self._is_new_best = False
        self._best_moves_for_level = self.progress.best_moves(self.MODE_KEY, self.mechanic_key, self.level_index)
        if self.allow_fill_drain:
            self.faucet_rect, self.drain_rect = self._flank_rects(jug_rects)
        else:
            self.faucet_rect = self.drain_rect = None

    @staticmethod
    def _layout(capacities: tuple[int, ...]) -> list[pygame.Rect]:
        max_cap = max(capacities)
        min_h = int(settings.VIRTUAL_H * 0.18)
        widths, heights = [], []
        for cap in capacities:
            ratio = cap / max_cap
            widths.append(round(settings.MIN_JUG_WIDTH + (settings.MAX_JUG_WIDTH - settings.MIN_JUG_WIDTH) * ratio))
            heights.append(round(min_h + (settings.MAX_JUG_HEIGHT - min_h) * ratio))

        total_w = sum(widths) + settings.JUG_GAP * (len(capacities) - 1)
        x = (settings.VIRTUAL_W - total_w) // 2
        rects = []
        for w, h in zip(widths, heights):
            rects.append(pygame.Rect(x, settings.BASELINE_Y - h, w, h))
            x += w + settings.JUG_GAP
        return rects

    @staticmethod
    def _flank_rects(jug_rects: list[pygame.Rect]) -> tuple[pygame.Rect, pygame.Rect]:
        size = settings.FAUCET_DRAIN_SIZE
        top = settings.BASELINE_Y - size
        faucet = pygame.Rect(jug_rects[0].left - settings.JUG_GAP - size, top, size, size)
        drain = pygame.Rect(jug_rects[-1].right + settings.JUG_GAP, top, size, size)
        return faucet, drain

    # -- input ------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event, mouse_pos: tuple[float, float]) -> None:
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
            audio.play("click")
            self.on_menu()
            return

        buttons = self._overlay_buttons() if self.solved else self._buttons()
        for button in buttons:
            if button.rect.collidepoint(pos):
                if button.disabled:
                    audio.play("error")
                else:
                    audio.play("click")
                    button.action()
                return
        if self.solved:
            return
        for jug in self.jugs:
            # in pour-only mode an empty jug has nothing to give, so there's
            # no point letting it be picked up; fill/drain mode allows it
            # since carrying an empty jug to the faucet is the whole point
            if jug.home_rect.collidepoint(pos) and (jug.amount > 0 or self.allow_fill_drain):
                self.dragging_index = jug.index
                jug.dragging = True
                audio.play("clink")
                return

    def _handle_mouse_up(self, _pos: tuple[float, float]) -> None:
        if self.dragging_index is None:
            return
        source = self.jugs[self.dragging_index]
        source.dragging = False
        self.dragging_index = None

        target = self._jug_at(self.hover_index) if self.hover_index is not None else None
        attempted = target is not None or self.hover_special is not None
        succeeded = False

        if target is not None:
            moved = source.pour_into(target)
            if moved > 0:
                self.moves += 1
                succeeded = True
        elif self.hover_special == "faucet" and source.amount < source.capacity:
            source.amount = source.capacity
            self.moves += 1
            succeeded = True
        elif self.hover_special == "drain" and source.amount > 0:
            source.amount = 0
            self.moves += 1
            succeeded = True

        if succeeded:
            audio.play("pour")
        elif attempted:
            # they dropped it on something real (a jug, the faucet, the
            # drain) and it still did nothing -- e.g. that jug's already
            # full/empty -- as opposed to just releasing over open space,
            # which is a normal cancelled drag and gets no sound at all
            audio.play("error")

        was_solved = self.solved
        self._check_solved()
        if self.solved and not was_solved:
            self._record_win()
            audio.play("solved")
        self.hover_index = None
        self.hover_special = None

    def _record_win(self) -> None:
        total = len(self.LEVELS)
        self._is_new_best = self.progress.record_solve(self.MODE_KEY, self.mechanic_key,
                                                         self.level_index, self.moves, total)
        self._unlocked_count = self.progress.unlocked_count(self.MODE_KEY, self.mechanic_key, total)
        self._best_moves_for_level = self.progress.best_moves(self.MODE_KEY, self.mechanic_key, self.level_index)

    def _jug_at(self, index: int | None) -> Jug | None:
        return self.jugs[index] if index is not None else None

    def _jug_hit(self, pos: tuple[float, float], exclude: int | None = None) -> Jug | None:
        for jug in self.jugs:
            if jug.index != exclude and jug.home_rect.collidepoint(pos):
                return jug
        return None

    # -- per-frame ------------------------------------------------------------

    def update(self, dt: float, mouse_pos: tuple[float, float]) -> None:
        if self.dragging_index is not None:
            hovered = self._jug_hit(mouse_pos, exclude=self.dragging_index)
            self.hover_index = hovered.index if hovered else None
            self.hover_special = None
            if self.hover_index is None and self.allow_fill_drain:
                if self.faucet_rect.collidepoint(mouse_pos):
                    self.hover_special = "faucet"
                elif self.drain_rect.collidepoint(mouse_pos):
                    self.hover_special = "drain"
        for jug in self.jugs:
            jug.update(dt, mouse_pos)

    # -- drawing ------------------------------------------------------------

    def draw(self, surface: pygame.Surface, mouse_pos: tuple[float, float]) -> None:
        surface.blit(build_gradient(), (0, 0))
        pygame.draw.line(surface, settings.JUG_SLOT, (0, settings.BASELINE_Y + 2),
                          (settings.VIRTUAL_W, settings.BASELINE_Y + 2), 2)
        self._draw_hud(surface)

        if self.allow_fill_drain:
            self._draw_faucet(surface)
            self._draw_drain(surface)

        order = sorted(self.jugs, key=lambda j: j.index == self.dragging_index)
        for jug in order:
            jug.draw(surface, self.font, self._outline_color(jug), self._target_for(jug))

        if self.solved:
            self._draw_win_overlay(surface, mouse_pos)
        else:
            for button in self._buttons():
                self._draw_button(surface, button, mouse_pos)
        if self.on_menu is not None:
            self._draw_menu_button(surface, mouse_pos)
        self._language_toggle.draw(surface, self.font_small, mouse_pos)

    def _outline_color(self, jug: Jug) -> tuple[int, int, int]:
        if jug.index == self.dragging_index:
            return settings.JUG_OUTLINE_SOURCE
        if jug.index == self.hover_index:
            return settings.JUG_OUTLINE_TARGET_OK if jug.amount < jug.capacity else settings.JUG_OUTLINE_TARGET_FULL
        return settings.JUG_OUTLINE

    def _flank_color(self, kind: str) -> tuple[int, int, int]:
        if self.hover_special != kind or self.dragging_index is None:
            return settings.JUG_OUTLINE
        source = self.jugs[self.dragging_index]
        usable = source.amount < source.capacity if kind == "faucet" else source.amount > 0
        return settings.JUG_OUTLINE_TARGET_OK if usable else settings.JUG_OUTLINE_TARGET_FULL

    def _draw_faucet(self, surface: pygame.Surface) -> None:
        rect = self.faucet_rect
        pygame.draw.rect(surface, self._flank_color("faucet"), rect, settings.OUTLINE_WIDTH,
                          border_radius=settings.JUG_RADIUS)
        cx, cy = rect.center
        drop_w = rect.width * 0.26
        top = (cx, cy - rect.height * 0.22)
        pygame.draw.polygon(surface, settings.DROPLET, [
            (cx - drop_w / 2, cy), (cx + drop_w / 2, cy), top,
        ])
        pygame.draw.circle(surface, settings.DROPLET, (cx, round(cy + rect.height * 0.16)), round(drop_w * 0.55))
        label = self.font_small.render(i18n.t("faucet_label"), True, settings.TEXT_MUTED)
        surface.blit(label, label.get_rect(midtop=(rect.centerx, rect.bottom + 10)))

    def _draw_drain(self, surface: pygame.Surface) -> None:
        rect = self.drain_rect
        pygame.draw.rect(surface, self._flank_color("drain"), rect, settings.OUTLINE_WIDTH,
                          border_radius=settings.JUG_RADIUS)
        cx, cy = rect.center
        radius = rect.width * 0.26
        pygame.draw.circle(surface, settings.BG_BOTTOM, (cx, cy), round(radius))
        pygame.draw.circle(surface, settings.JUG_SLOT, (cx, cy), round(radius), 2)
        hole = pygame.Rect(0, 0, radius * 2, radius * 2)
        hole.center = (cx, cy)
        for start_deg in (10, 130, 250):
            start = math.radians(start_deg)
            pygame.draw.arc(surface, settings.JUG_SLOT, hole, start, start + 1.3, 2)
        label = self.font_small.render(i18n.t("drain_label"), True, settings.TEXT_MUTED)
        surface.blit(label, label.get_rect(midtop=(rect.centerx, rect.bottom + 10)))

    def _draw_hud(self, surface: pygame.Surface) -> None:
        title_text = i18n.t("level_title", index=self.level_index + 1, total=len(self.LEVELS), name=self.level.name)
        title = self.font_big.render(title_text, True, settings.TEXT)
        surface.blit(title, title.get_rect(midtop=(settings.VIRTUAL_W // 2, 28)))

        goal = self.font.render(self._goal_text(), True, settings.TEXT_MUTED)
        surface.blit(goal, goal.get_rect(midtop=(settings.VIRTUAL_W // 2, 78)))

        moves = self.font.render(i18n.t("moves_label", count=self.moves), True, settings.TEXT)
        surface.blit(moves, moves.get_rect(topright=(settings.VIRTUAL_W - 28, 28)))

        hint_key = "hint_fill_drain" if self.allow_fill_drain else "hint_pour_only"
        hint_text = i18n.t(hint_key)
        if self._next_is_locked():
            hint_text += "  •  " + i18n.t("unlock_hint")
        hint = self.font_small.render(hint_text, True, settings.TEXT_MUTED)
        surface.blit(hint, hint.get_rect(midbottom=(settings.VIRTUAL_W // 2, settings.VIRTUAL_H - 16)))

    # -- buttons ------------------------------------------------------------

    def _next_is_locked(self) -> bool:
        return self.level_index == self._unlocked_count - 1 and self._unlocked_count < len(self.LEVELS)

    def _buttons(self) -> list[_Button]:
        w, h = 130, 44
        y = settings.VIRTUAL_H - 78
        cx = settings.VIRTUAL_W // 2
        return [
            _Button(pygame.Rect(cx - 195, y, w, h), "prev_button", lambda: self._load_level(self.level_index - 1)),
            _Button(pygame.Rect(cx - 65, y, w, h), "reset_button", lambda: self._load_level(self.level_index)),
            _Button(pygame.Rect(cx + 65, y, w, h), "next_button", lambda: self._load_level(self.level_index + 1),
                    disabled=self._next_is_locked()),
        ]

    def _overlay_buttons(self) -> list[_Button]:
        w, h = 180, 52
        cx, cy = settings.VIRTUAL_W // 2, settings.VIRTUAL_H // 2
        y = cy + 70
        return [
            _Button(pygame.Rect(cx - w - 12, y, w, h), "restart_button",
                    lambda: self._load_level(self.level_index)),
            _Button(pygame.Rect(cx + 12, y, w, h), "next_level_button",
                    lambda: self._load_level(self.level_index + 1)),
        ]

    @staticmethod
    def _menu_button_rect() -> pygame.Rect:
        return pygame.Rect(28, 24, 112, 40)

    def _draw_menu_button(self, surface: pygame.Surface, mouse_pos: tuple[float, float]) -> None:
        self._draw_button(surface, _Button(self._menu_button_rect(), "menu_button", lambda: None), mouse_pos)

    def _draw_button(self, surface: pygame.Surface, button: _Button, mouse_pos: tuple[float, float]) -> None:
        if button.disabled:
            bg = settings.BUTTON_BG
            text_color = settings.TEXT_MUTED
        else:
            bg = settings.BUTTON_BG_HOVER if button.rect.collidepoint(mouse_pos) else settings.BUTTON_BG
            text_color = settings.TEXT
        pygame.draw.rect(surface, bg, button.rect, border_radius=10)
        pygame.draw.rect(surface, settings.JUG_SLOT if button.disabled else settings.BUTTON_BORDER,
                          button.rect, 2, border_radius=10)
        label = self.font.render(i18n.t(button.label_key), True, text_color)
        surface.blit(label, label.get_rect(center=button.rect.center))

    def _draw_win_overlay(self, surface: pygame.Surface, mouse_pos: tuple[float, float]) -> None:
        veil = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H), pygame.SRCALPHA)
        veil.fill(settings.OVERLAY)
        surface.blit(veil, (0, 0))

        cx, cy = settings.VIRTUAL_W // 2, settings.VIRTUAL_H // 2
        title = self.font_big.render(i18n.t("solved_title"), True, settings.TEXT_GOOD)
        surface.blit(title, title.get_rect(center=(cx, cy - 40)))
        sub = self.font.render(i18n.t_count("moves_count", self.moves), True, settings.TEXT)
        surface.blit(sub, sub.get_rect(center=(cx, cy)))

        if self._is_new_best:
            best_text, best_color = i18n.t("new_best_label"), settings.TEXT_GOOD
        else:
            best_text = i18n.t_count("best_moves", self._best_moves_for_level or self.moves)
            best_color = settings.TEXT_MUTED
        best = self.font_small.render(best_text, True, best_color)
        surface.blit(best, best.get_rect(center=(cx, cy + 30)))

        for button in self._overlay_buttons():
            self._draw_button(surface, button, mouse_pos)
