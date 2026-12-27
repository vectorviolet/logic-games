"""The look of a menu screen's button (CREDITS, SETTINGS, LOGS, BACK)."""

from __future__ import annotations

import pygame

import settings


def draw_menu_button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    font: pygame.font.Font,
    mouse_pos: tuple[float, float],
) -> None:
    bg = (
        settings.BUTTON_BG_HOVER if rect.collidepoint(mouse_pos) else settings.BUTTON_BG
    )
    pygame.draw.rect(surface, bg, rect, border_radius=10)
    pygame.draw.rect(surface, settings.BUTTON_BORDER, rect, 2, border_radius=10)
    text = font.render(label, True, settings.TEXT)
    surface.blit(text, text.get_rect(center=rect.center))
