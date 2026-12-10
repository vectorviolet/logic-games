"""Water Jug: jug layout, drag-to-pour input, and faucet/drain visuals.
A target mode (ClassicPuzzle/ExactPuzzle) subclasses this and only has to
say what a jug's target is and when the level counts as solved -- the
mechanics (drag a jug with water onto another, it pours until one side
gives out) are identical across modes. Everything not specific to jugs
(buttons, HUD, win overlay, progress/unlock, particles, ...) lives in
GameScreen, the base every bundled game shares.
"""

from __future__ import annotations

import math
from typing import Any, Callable

import pygame
from pygamine.app.debug import DebugObject

import audio
import i18n
import settings
from debug_borders import debug_object
from game_screen import GameScreen
from jug import Jug
from progress import Progress
from tutorial import TutorialStep


class PuzzleBoard(GameScreen):
    #: set by subclasses to their tuple of hand-picked Level/ExactLevel
    #: entries -- once level_index runs past this, _generate_level() takes
    #: over, so there's no real ceiling on how far a player can unlock
    LEVELS: tuple = ()

    def __init__(
        self,
        allow_fill_drain: bool = False,
        on_menu: Callable[[], None] | None = None,
        progress: Progress | None = None,
    ) -> None:
        self.allow_fill_drain = allow_fill_drain
        self.jugs: list[Jug] = []
        self.dragging_index: int | None = None
        self.hover_index: int | None = None
        #: "faucet" | "drain" | None -- which flank icon the dragged jug is over
        self.hover_special: str | None = None
        self.faucet_rect: pygame.Rect | None = None
        self.drain_rect: pygame.Rect | None = None
        mechanic_key = "fill_drain" if allow_fill_drain else "pour"
        super().__init__(mechanic_key, on_menu, progress)

    # -- overridden by each target mode ---------------------------------------

    def _check_solved(self) -> None:
        raise NotImplementedError

    def _target_for(self, jug: Jug) -> int | None:
        """The exact liter amount that should make `jug` flash as solved,
        or None if this mode doesn't highlight individual jugs that way."""
        raise NotImplementedError

    def _goal_text(self) -> str:
        raise NotImplementedError

    def _generate_level(self, index: int) -> Any:
        """Procedurally build the level at `index`, once it's past LEVELS."""
        raise NotImplementedError

    # -- level lifecycle ------------------------------------------------------

    def _level_at(self, index: int) -> Any:
        if index < len(self.LEVELS):
            return self.LEVELS[index]
        return self._generate_level(index)

    def _level_name(self) -> str:
        return self.level.name

    def _hint_text(self) -> str:
        key = "hint_fill_drain" if self.allow_fill_drain else "hint_pour_only"
        return i18n.t(key)

    def _tutorial_steps(self) -> list[TutorialStep]:
        steps = [
            TutorialStep(self.jugs[0].pos, "water_jug_tutorial_pour"),
            TutorialStep((settings.VIRTUAL_W // 2, 78), "water_jug_tutorial_goal"),
        ]
        if self.allow_fill_drain:
            assert self.faucet_rect is not None
            steps.append(
                TutorialStep(self.faucet_rect.center, "water_jug_tutorial_fill_drain")
            )
        return steps

    def _setup_level_content(self) -> None:
        level = self._current_level = self._level_at(self.level_index)
        jug_rects = self._layout(level.capacities)
        self.jugs = [
            Jug(i, cap, rect)
            for i, (cap, rect) in enumerate(
                zip(level.capacities, jug_rects, strict=True)
            )
        ]
        for jug in self.jugs:
            jug.reset(jug.capacity if jug.index == 0 else 0)
        self.dragging_index = None
        self.hover_index = None
        self.hover_special = None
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
            widths.append(
                round(
                    settings.MIN_JUG_WIDTH
                    + (settings.MAX_JUG_WIDTH - settings.MIN_JUG_WIDTH) * ratio
                )
            )
            heights.append(round(min_h + (settings.MAX_JUG_HEIGHT - min_h) * ratio))

        total_w = sum(widths) + settings.JUG_GAP * (len(capacities) - 1)
        x = (settings.VIRTUAL_W - total_w) // 2
        rects = []
        for w, h in zip(widths, heights, strict=True):
            rects.append(pygame.Rect(x, settings.BASELINE_Y - h, w, h))
            x += w + settings.JUG_GAP
        return rects

    @staticmethod
    def _flank_rects(jug_rects: list[pygame.Rect]) -> tuple[pygame.Rect, pygame.Rect]:
        size = settings.FAUCET_DRAIN_SIZE
        top = settings.BASELINE_Y - size
        faucet = pygame.Rect(
            jug_rects[0].left - settings.JUG_GAP - size, top, size, size
        )
        drain = pygame.Rect(jug_rects[-1].right + settings.JUG_GAP, top, size, size)
        return faucet, drain

    # -- input ------------------------------------------------------------------

    def _handle_playfield_mouse_down(self, pos: tuple[float, float]) -> None:
        jug = self._pickable_jug_at(pos)
        if jug is not None:
            self.dragging_index = jug.index
            jug.dragging = True
            audio.play("clink")

    def _pickable_jug_at(self, pos: tuple[float, float]) -> Jug | None:
        for jug in self.jugs:
            # in pour-only mode an empty jug has nothing to give, so there's
            # no point letting it be picked up; fill/drain mode allows it
            # since carrying an empty jug to the faucet is the whole point
            if jug.home_rect.collidepoint(pos) and (
                jug.amount > 0 or self.allow_fill_drain
            ):
                return jug
        return None

    def _is_dragging(self) -> bool:
        return self.dragging_index is not None

    def _playfield_is_clickable_at(self, pos: tuple[float, float]) -> bool:
        return self._pickable_jug_at(pos) is not None

    def _handle_mouse_up(self, _pos: tuple[float, float]) -> None:
        if self.dragging_index is None:
            return
        source = self.jugs[self.dragging_index]
        source.dragging = False
        self.dragging_index = None

        target = (
            self._jug_at(self.hover_index) if self.hover_index is not None else None
        )
        attempted = target is not None or self.hover_special is not None
        succeeded = False

        if target is not None:
            moved = source.pour_into(target)
            if moved > 0:
                self.moves += 1
                succeeded = True
                self._particles.burst(source.top_pos, target.top_pos, settings.DROPLET)
        elif self.hover_special == "faucet" and source.amount < source.capacity:
            assert self.faucet_rect is not None
            source.amount = source.capacity
            self.moves += 1
            succeeded = True
            self._particles.burst(
                self.faucet_rect.center, source.top_pos, settings.DROPLET
            )
        elif self.hover_special == "drain" and source.amount > 0:
            assert self.drain_rect is not None
            source.amount = 0
            self.moves += 1
            succeeded = True
            self._particles.burst(
                source.top_pos, self.drain_rect.center, settings.DROPLET
            )

        if succeeded:
            audio.play("pour")
        elif attempted:
            # they dropped it on something real (a jug, the faucet, the
            # drain) and it still did nothing -- e.g. that jug's already
            # full/empty -- as opposed to just releasing over open space,
            # which is a normal canceled drag and gets no sound at all
            audio.play("error")
            source.trigger_shake()

        was_solved = self.solved
        self._check_solved()
        if self.solved and not was_solved:
            self._record_win()
            audio.play("solved")
        self.hover_index = None
        self.hover_special = None

    def _spawn_win_fountain(self) -> None:
        for jug in self.jugs:
            self._particles.fountain(jug.top_pos, settings.WATER_SOLVED)

    def _jug_at(self, index: int | None) -> Jug | None:
        return self.jugs[index] if index is not None else None

    def _jug_hit(
        self, pos: tuple[float, float], exclude: int | None = None
    ) -> Jug | None:
        for jug in self.jugs:
            if jug.index != exclude and jug.home_rect.collidepoint(pos):
                return jug
        return None

    # -- debug (F2, F1) -------------------------------------------------------

    def _debug_playfield_objects(self) -> list[DebugObject]:
        """The jugs' home rects (what a pick-up and a drop hit-test against),
        with fill/drain the faucet and drain, and the dragged jug where it is
        drawn."""
        objects = [
            debug_object(
                f"jug {jug.index} ({jug.amount}/{jug.capacity} L)", jug.home_rect
            )
            for jug in self.jugs
        ]
        if self.faucet_rect is not None and self.drain_rect is not None:
            objects.append(debug_object("faucet", self.faucet_rect))
            objects.append(debug_object("drain", self.drain_rect))
        if self.dragging_index is not None:
            # drawn last, on top, around the mouse (its tilt is not outlined)
            jug = self.jugs[self.dragging_index]
            rect = pygame.Rect((0, 0), jug.home_rect.size)
            rect.center = (round(jug.pos.x), round(jug.pos.y))
            objects.append(debug_object(f"jug {jug.index} (dragged)", rect))
        return objects

    def _debug_playfield_lines(self) -> list[str]:
        held = sum(jug.amount for jug in self.jugs)
        return [f"Jugs: {len(self.jugs)}, liters held: {held}"]

    # -- per-frame ------------------------------------------------------------

    def _update_playfield(self, dt: float, mouse_pos: tuple[float, float]) -> None:
        if self.dragging_index is not None:
            hovered = self._jug_hit(mouse_pos, exclude=self.dragging_index)
            self.hover_index = hovered.index if hovered else None
            self.hover_special = None
            if self.hover_index is None and self.allow_fill_drain:
                assert self.faucet_rect is not None
                assert self.drain_rect is not None
                if self.faucet_rect.collidepoint(mouse_pos):
                    self.hover_special = "faucet"
                elif self.drain_rect.collidepoint(mouse_pos):
                    self.hover_special = "drain"
        for jug in self.jugs:
            jug.update(dt, mouse_pos)

    # -- drawing ------------------------------------------------------------

    def _draw_playfield(self, surface: pygame.Surface) -> None:
        if self.allow_fill_drain:
            self._draw_faucet(surface)
            self._draw_drain(surface)

        order = sorted(self.jugs, key=lambda j: j.index == self.dragging_index)
        for jug in order:
            jug.draw(
                surface, self.font, self._outline_color(jug), self._target_for(jug)
            )

    def _outline_color(self, jug: Jug) -> tuple[int, int, int]:
        if jug.index == self.dragging_index:
            return settings.JUG_OUTLINE_SOURCE
        if jug.index == self.hover_index:
            return (
                settings.JUG_OUTLINE_TARGET_OK
                if jug.amount < jug.capacity
                else settings.JUG_OUTLINE_TARGET_FULL
            )
        return settings.JUG_OUTLINE

    def _flank_color(self, kind: str) -> tuple[int, int, int]:
        if self.hover_special != kind or self.dragging_index is None:
            return settings.JUG_OUTLINE
        source = self.jugs[self.dragging_index]
        usable = (
            source.amount < source.capacity if kind == "faucet" else source.amount > 0
        )
        return (
            settings.JUG_OUTLINE_TARGET_OK
            if usable
            else settings.JUG_OUTLINE_TARGET_FULL
        )

    def _draw_faucet(self, surface: pygame.Surface) -> None:
        rect = self.faucet_rect
        assert rect is not None
        pygame.draw.rect(
            surface,
            self._flank_color("faucet"),
            rect,
            settings.OUTLINE_WIDTH,
            border_radius=settings.JUG_RADIUS,
        )
        cx, cy = rect.center
        drop_w = rect.width * 0.26
        top = (cx, cy - rect.height * 0.22)
        pygame.draw.polygon(
            surface,
            settings.DROPLET,
            [
                (cx - drop_w / 2, cy),
                (cx + drop_w / 2, cy),
                top,
            ],
        )
        pygame.draw.circle(
            surface,
            settings.DROPLET,
            (cx, round(cy + rect.height * 0.16)),
            round(drop_w * 0.55),
        )
        label = self.font_small.render(
            i18n.t("faucet_label"), True, settings.TEXT_MUTED
        )
        surface.blit(label, label.get_rect(midtop=(rect.centerx, rect.bottom + 10)))

    def _draw_drain(self, surface: pygame.Surface) -> None:
        rect = self.drain_rect
        assert rect is not None
        pygame.draw.rect(
            surface,
            self._flank_color("drain"),
            rect,
            settings.OUTLINE_WIDTH,
            border_radius=settings.JUG_RADIUS,
        )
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
