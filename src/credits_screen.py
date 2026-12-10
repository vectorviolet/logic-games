"""The CREDITS page: who made the game and what it is built with.

Laid out like Highrise's credits page -- a title, a panel whose sections scroll upward
(headings muted, entries below), a back button under it, content that enters from below
each time the page opens -- in this game's own look (the navy cards of the hub). The text
is `credits_data.SECTIONS`, generated from assets/SOURCES.yaml by scripts/gen_credits.py
(the same assets as CREDITS.md); the headings are `credits_section_<id>` in i18n, so the
page follows the language toggle.
"""

from __future__ import annotations

from collections.abc import Callable

import pygame
from pygamine.app.debug import DebugObject

import audio
import i18n
import settings
from cursors import HAND, POINTER
from pygamine import wrap_text
from background import build_gradient
from credits_data import SECTIONS
from debug_borders import debug_object
from language_toggle import LanguageToggle

PANEL = pygame.Rect(340, 150, 600, 360)
#: where the text scrolls: the panel without its padding
VIEW = PANEL.inflate(-48, -40)
BACK_BUTTON = pygame.Rect(0, 0, 200, 48)
BACK_BUTTON.midtop = (settings.VIRTUAL_W // 2, PANEL.bottom + 28)
#: px per second the credits roll upward on their own
AUTO_SPEED = 45
#: px a wheel notch or an arrow key press scrolls
STEP = 40
ROW_H = 28
HEADING_H = 40
SECTION_GAP = 36


class CreditsScreen:
    def __init__(self, on_back: Callable[[], None]) -> None:
        self.on_back = on_back
        self.font_title = pygame.font.Font(settings.FONT_BOLD, 56)
        self.font_heading = pygame.font.Font(settings.FONT_BOLD, 22)
        self.font_row = pygame.font.Font(settings.FONT_REGULAR, 20)
        self.font_small = pygame.font.Font(settings.FONT_REGULAR, 17)
        self.font_button = pygame.font.Font(settings.FONT_REGULAR, 22)
        self._language_toggle = LanguageToggle(
            pygame.Rect(settings.VIRTUAL_W - 28 - 90, 24, 90, 40)
        )
        self._content_language = ""
        self._content = pygame.Surface((VIEW.width, 0))
        self.scroll = 0.0
        self.open()

    def open(self) -> None:
        """Start over: the credits enter from below the panel."""
        self.scroll = float(-VIEW.height)

    # -- content -------------------------------------------------------------

    def _build_content(self) -> pygame.Surface:
        """All sections on one tall surface the panel scrolls through."""
        blocks: list[tuple[str, pygame.font.Font, tuple[int, int, int], int]] = []
        for section, rows in SECTIONS:
            blocks.append(
                (
                    i18n.t(f"credits_section_{section}"),
                    self.font_heading,
                    settings.TEXT_MUTED,
                    HEADING_H,
                )
            )
            for row in rows:
                for line in wrap_text(self.font_row, row, VIEW.width):
                    blocks.append((line, self.font_row, settings.TEXT, ROW_H))
            blocks.append(("", self.font_row, settings.TEXT, SECTION_GAP))
        height = sum(step for _, _, _, step in blocks)
        surface = pygame.Surface((VIEW.width, height), pygame.SRCALPHA)
        y = 0
        for text, font, color, step in blocks:
            if text:
                rendered = font.render(text, True, color)
                surface.blit(rendered, rendered.get_rect(midtop=(VIEW.width // 2, y)))
            y += step
        return surface

    def _content_surface(self) -> pygame.Surface:
        language = i18n.get_language()
        if language != self._content_language:
            self._content = self._build_content()
            self._content_language = language
        return self._content

    @property
    def max_scroll(self) -> float:
        """The scroll at which the last line is at the bottom of the panel."""
        return float(max(0, self._content_surface().get_height() - VIEW.height))

    def _scroll_by(self, amount: float) -> None:
        self.scroll = min(
            max(self.scroll + amount, float(-VIEW.height)), self.max_scroll
        )

    # -- input and update ----------------------------------------------------

    def handle_event(
        self, event: pygame.event.Event, mouse_pos: tuple[float, float]
    ) -> None:
        if self._language_toggle.handle_event(event, mouse_pos):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if BACK_BUTTON.collidepoint(mouse_pos):
                audio.play("click")
                self.on_back()
        elif event.type == pygame.MOUSEWHEEL:
            self._scroll_by(-event.y * STEP)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_DOWN:
                self._scroll_by(STEP)
            elif event.key == pygame.K_UP:
                self._scroll_by(-STEP)

    def cursor_state(self, mouse_pos: tuple[float, float]) -> str:
        """The mouse cursor over `mouse_pos`: a hand over the buttons."""
        if BACK_BUTTON.collidepoint(
            mouse_pos
        ) or self._language_toggle.rect.collidepoint(mouse_pos):
            return HAND
        return POINTER

    def update(self, dt: float) -> None:
        self._scroll_by(AUTO_SPEED * dt)

    # -- debug (F2, F1) ------------------------------------------------------

    def debug_objects(self) -> list[DebugObject]:
        """The panel, the scrolling text area and the buttons F2 outlines."""
        return [
            debug_object("panel", PANEL),
            debug_object("text area", VIEW),
            debug_object("back button", BACK_BUTTON),
            self._language_toggle.debug_object(),
        ]

    def debug_lines(self) -> list[str]:
        """Extra F1 lines: where the credits text is scrolled to."""
        return [f"Scroll: {round(self.scroll)} / {round(self.max_scroll)} px"]

    # -- drawing -------------------------------------------------------------

    def draw(self, surface: pygame.Surface, mouse_pos: tuple[float, float]) -> None:
        surface.blit(build_gradient(), (0, 0))
        title = self.font_title.render(i18n.t("credits_title"), True, settings.TEXT)
        surface.blit(title, title.get_rect(midtop=(settings.VIRTUAL_W // 2, 60)))

        pygame.draw.rect(surface, settings.BUTTON_BG, PANEL, border_radius=16)
        pygame.draw.rect(surface, settings.BUTTON_BORDER, PANEL, 2, border_radius=16)
        previous_clip = surface.get_clip()
        surface.set_clip(VIEW)
        surface.blit(self._content_surface(), (VIEW.x, VIEW.y - round(self.scroll)))
        surface.set_clip(previous_clip)

        self._draw_back_button(surface, mouse_pos)
        self._language_toggle.draw(surface, self.font_small, mouse_pos)

    def _draw_back_button(
        self, surface: pygame.Surface, mouse_pos: tuple[float, float]
    ) -> None:
        hovered = BACK_BUTTON.collidepoint(mouse_pos)
        bg = settings.BUTTON_BG_HOVER if hovered else settings.BUTTON_BG
        pygame.draw.rect(surface, bg, BACK_BUTTON, border_radius=10)
        pygame.draw.rect(
            surface, settings.BUTTON_BORDER, BACK_BUTTON, 2, border_radius=10
        )
        label = self.font_button.render(i18n.t("credits_back"), True, settings.TEXT)
        surface.blit(label, label.get_rect(center=BACK_BUTTON.center))
