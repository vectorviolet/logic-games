"""A small corner button that cycles the current language. Every screen
(both choice screens and the puzzle board) owns one at a fixed position --
translated text is re-rendered from src/i18n.py on every frame, so clicking
this updates the whole screen immediately with no reload."""

from __future__ import annotations

import pygame

import i18n
import settings


class LanguageToggle:
    def __init__(self, rect: pygame.Rect) -> None:
        self.rect = rect

    def handle_event(self, event: pygame.event.Event, mouse_pos: tuple[float, float]) -> bool:
        """Returns True if this click was consumed (so the caller doesn't
        also treat it as a click on whatever's underneath)."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(mouse_pos):
            i18n.cycle_language()
            return True
        return False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font, mouse_pos: tuple[float, float]) -> None:
        bg = settings.BUTTON_BG_HOVER if self.rect.collidepoint(mouse_pos) else settings.BUTTON_BG
        pygame.draw.rect(surface, bg, self.rect, border_radius=10)
        pygame.draw.rect(surface, settings.BUTTON_BORDER, self.rect, 2, border_radius=10)
        label = font.render(i18n.get_language().upper(), True, settings.TEXT)
        surface.blit(label, label.get_rect(center=self.rect.center))
