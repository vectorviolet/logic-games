"""A small corner button that cycles the current language. Every screen
(both choice screens and the puzzle board) owns one at a fixed position --
translated text is re-rendered from src/i18n.py on every frame, so clicking
this updates the whole screen immediately with no reload."""

from __future__ import annotations

import pygame
from pygamine.app.debug import DebugObject

import audio
import i18n
import settings
from debug_borders import debug_object


class LanguageToggle:
    def __init__(self, rect: pygame.Rect) -> None:
        self.rect = rect

    def debug_object(self) -> DebugObject:
        """The toggle's outline for F2 (see debug_borders.py)."""
        return debug_object("language toggle", self.rect)

    def try_toggle(self, pos: tuple[float, float]) -> bool:
        """If `pos` is inside this toggle, cycle the language (with a UI
        sound) and return True. Otherwise do nothing and return False."""
        if not self.rect.collidepoint(pos):
            return False
        i18n.cycle_language()
        audio.play("switch")
        return True

    def handle_event(
        self, event: pygame.event.Event, mouse_pos: tuple[float, float]
    ) -> bool:
        """Returns True if this click was consumed (so the caller doesn't
        also treat it as a click on whatever's underneath)."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self.try_toggle(mouse_pos)
        return False

    def draw(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        mouse_pos: tuple[float, float],
    ) -> None:
        bg = (
            settings.BUTTON_BG_HOVER
            if self.rect.collidepoint(mouse_pos)
            else settings.BUTTON_BG
        )
        pygame.draw.rect(surface, bg, self.rect, border_radius=10)
        pygame.draw.rect(
            surface, settings.BUTTON_BORDER, self.rect, 2, border_radius=10
        )
        label = font.render(i18n.get_language().upper(), True, settings.TEXT)
        surface.blit(label, label.get_rect(center=self.rect.center))
