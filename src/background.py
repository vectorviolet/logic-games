"""Shared background gradient -- the menu and every puzzle mode use the same
one, so it's built once and cached rather than repainting 720 lines per mode
switch."""

from __future__ import annotations

import functools

import pygame

import settings


@functools.lru_cache(maxsize=1)
def build_gradient() -> pygame.Surface:
    surf = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    top, bottom = settings.BG_TOP, settings.BG_BOTTOM
    for y in range(settings.VIRTUAL_H):
        t = y / settings.VIRTUAL_H
        color = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        pygame.draw.line(surf, color, (0, y), (settings.VIRTUAL_W, y))
    return surf
