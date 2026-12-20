"""A one-time onboarding overlay shared by every bundled game: a short
sequence of steps, each highlighting one point on screen with a nearby
tooltip explaining what to do there. Fully modal while active -- any click
or key press advances to the next step, Esc skips the rest outright -- so
a game's own board never has to know whether the tutorial is currently
intercepting input; GameScreen handles that once, the same way, for every
game (see its own _tutorial_steps() hook and __init__).

Deliberately lightweight: no full-screen dimming veil, no cutout masking
around the highlighted point -- just a glowing ring at that point (drawn
on top of the normal, undimmed board) and a floating tooltip box with its
own half-transparent black background next to it. The board underneath
stays fully visible and readable throughout.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Sequence

import pygame

if TYPE_CHECKING:
    from pygame.typing import Point

import audio
import i18n
import prompt_text
import settings

_RING_RADIUS = 34
_RING_PULSE = 6
_RING_PULSE_SPEED = 3.2
_RING_COLOR = settings.TEXT_GOOD

_BOX_BG = (10, 14, 26, 225)
_BOX_PAD = 16
_BOX_MAX_WIDTH = 320
_BOX_GAP = 26  # gap between the highlighted point and the tooltip box
_SCREEN_MARGIN = 8  # tooltip never gets closer to a screen edge than this


@dataclass(frozen=True)
class TutorialStep:
    #: a real, current screen position (e.g. a specific jug's center) --
    #: computed once, after the board's first level has finished setting
    #: up, not a guess at where something will later end up
    point: Point
    text_key: str


class Tutorial:
    def __init__(self, steps: Sequence[TutorialStep]) -> None:
        self.steps = list(steps)
        self.index = 0
        self._t = 0.0  # seconds elapsed, drives the highlight ring's pulse

    @property
    def active(self) -> bool:
        return self.index < len(self.steps)

    def advance(self) -> None:
        self.index += 1

    def skip(self) -> None:
        self.index = len(self.steps)

    # -- input ------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> None:
        if not self.active:
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.skip()
            return
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
            audio.play("click")
            self.advance()

    # -- per-frame ------------------------------------------------------------

    def update(self, dt: float) -> None:
        self._t += dt

    # -- drawing ------------------------------------------------------------

    def draw(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        font_small: pygame.font.Font,
    ) -> None:
        if not self.active:
            return
        step = self.steps[self.index]
        self._draw_ring(surface, step.point)
        self._draw_box(surface, font, font_small, step)

    def box_rect(
        self, font: pygame.font.Font, font_small: pygame.font.Font
    ) -> pygame.Rect:
        """Where the current step's text box is drawn (for F2's outline)."""
        assert self.active
        return self._box_layout(font, font_small, self.steps[self.index])[0]

    def _draw_ring(self, surface: pygame.Surface, point: Point) -> None:
        radius = round(
            _RING_RADIUS + math.sin(self._t * _RING_PULSE_SPEED) * _RING_PULSE
        )
        pygame.draw.circle(surface, _RING_COLOR, point, radius, 3)
        pygame.draw.circle(surface, _RING_COLOR, point, 5)

    def _box_layout(
        self,
        font: pygame.font.Font,
        font_small: pygame.font.Font,
        step: TutorialStep,
    ) -> tuple[pygame.Rect, list[str], list[str]]:
        """The box rect, its wrapped text lines and its wrapped footer lines."""
        lines = prompt_text.wrap(
            font, i18n.t(step.text_key), _BOX_MAX_WIDTH - _BOX_PAD * 2
        )
        footer = prompt_text.wrap(
            font_small,
            i18n.t(
                "tutorial_step_progress", index=self.index + 1, total=len(self.steps)
            ),
            _BOX_MAX_WIDTH - _BOX_PAD * 2,
        )
        line_h = font.get_linesize()
        content_h = len(lines) * line_h + 10 + len(footer) * font_small.get_linesize()
        box = pygame.Rect(0, 0, _BOX_MAX_WIDTH, content_h + _BOX_PAD * 2)

        px, py = step.point[0], step.point[1]
        if px < settings.VIRTUAL_W / 2:
            box.left = round(px + _BOX_GAP)
        else:
            box.right = round(px - _BOX_GAP)
        box.centery = round(py)
        box.clamp_ip(
            pygame.Rect(
                _SCREEN_MARGIN,
                _SCREEN_MARGIN,
                settings.VIRTUAL_W - _SCREEN_MARGIN * 2,
                settings.VIRTUAL_H - _SCREEN_MARGIN * 2,
            )
        )
        return box, lines, footer

    def _draw_box(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        font_small: pygame.font.Font,
        step: TutorialStep,
    ) -> None:
        box, lines, footer = self._box_layout(font, font_small, step)
        line_h = font.get_linesize()

        panel = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.rect(panel, _BOX_BG, panel.get_rect(), border_radius=12)
        surface.blit(panel, box.topleft)
        pygame.draw.rect(surface, _RING_COLOR, box, 2, border_radius=12)

        y = box.top + _BOX_PAD
        for line in lines:
            rendered = prompt_text.render(font, line, settings.TEXT)
            surface.blit(rendered, (box.left + _BOX_PAD, y))
            y += line_h
        y += 10
        for line in footer:
            rendered = prompt_text.render(font_small, line, settings.TEXT_MUTED)
            surface.blit(rendered, (box.left + _BOX_PAD, y))
            y += font_small.get_linesize()
