"""The SETTINGS page: LOGS, which opens the folder of the session logs, and BACK.

The hub offers it only where there is such a folder to open (not in the browser), see
`pygamine.app.logs.can_open_logs_folder()`. Not to be confused with settings.py, the
constants.
"""

from __future__ import annotations

from collections.abc import Callable

import pygame
from pygamine.app import logs
from pygamine.app.debug import DebugObject

import audio
import i18n
import settings
from background import build_gradient
from cursors import HAND, POINTER
from debug_borders import debug_object
from language_toggle import LanguageToggle
from menu_button import draw_menu_button

LOGS_BUTTON = pygame.Rect(0, 0, 260, 56)
LOGS_BUTTON.midtop = (settings.VIRTUAL_W // 2, 300)
BACK_BUTTON = pygame.Rect(0, 0, 200, 48)
BACK_BUTTON.midtop = (settings.VIRTUAL_W // 2, LOGS_BUTTON.bottom + 40)


class SettingsScreen:
    def __init__(self, on_back: Callable[[], None]) -> None:
        self.on_back = on_back
        self.font_title = pygame.font.Font(settings.FONT_BOLD, 56)
        self.font_small = pygame.font.Font(settings.FONT_REGULAR, 17)
        self.font_button = pygame.font.Font(settings.FONT_REGULAR, 22)
        self._language_toggle = LanguageToggle(
            pygame.Rect(settings.VIRTUAL_W - 28 - 90, 24, 90, 40)
        )

    # -- input ---------------------------------------------------------------

    def handle_event(
        self, event: pygame.event.Event, mouse_pos: tuple[float, float]
    ) -> None:
        if self._language_toggle.handle_event(event, mouse_pos):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if LOGS_BUTTON.collidepoint(mouse_pos):
                audio.play("click")
                logs.open_logs_folder()
            elif BACK_BUTTON.collidepoint(mouse_pos):
                audio.play("click")
                self.on_back()

    def cursor_state(self, mouse_pos: tuple[float, float]) -> str:
        """The mouse cursor over `mouse_pos`: a hand over the buttons."""
        rects = (LOGS_BUTTON, BACK_BUTTON, self._language_toggle.rect)
        if any(rect.collidepoint(mouse_pos) for rect in rects):
            return HAND
        return POINTER

    # -- debug (F2, F1) ------------------------------------------------------

    def debug_objects(self) -> list[DebugObject]:
        """The buttons F2 outlines."""
        return [
            debug_object("logs button", LOGS_BUTTON),
            debug_object("back button", BACK_BUTTON),
            self._language_toggle.debug_object(),
        ]

    def debug_lines(self) -> list[str]:  # noqa: PLR6301 -- the screens' shared method
        """No extra F1 lines: the page holds only its two buttons."""
        return []

    # -- drawing -------------------------------------------------------------

    def draw(self, surface: pygame.Surface, mouse_pos: tuple[float, float]) -> None:
        surface.blit(build_gradient(), (0, 0))
        title = self.font_title.render(i18n.t("settings_title"), True, settings.TEXT)
        surface.blit(title, title.get_rect(midtop=(settings.VIRTUAL_W // 2, 110)))
        for rect, key in ((LOGS_BUTTON, "logs_button"), (BACK_BUTTON, "back_button")):
            draw_menu_button(surface, rect, i18n.t(key), self.font_button, mouse_pos)
        self._language_toggle.draw(surface, self.font_small, mouse_pos)
