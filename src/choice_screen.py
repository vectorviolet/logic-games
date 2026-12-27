"""A generic card-picker screen. Game uses two instances of this back to
back -- one to pick the target mode, one to pick the pouring mechanic --
so the four mode combinations fall out as the cartesian product of two
independent two-card choices instead of a hardcoded list of four.

Every label is stored and looked up as an i18n key, translated fresh on
every draw() call -- see src/i18n.py -- so the language toggle in the
corner updates this screen immediately without rebuilding it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

import pygame
from pygamine.app.debug import DebugObject

import audio
import i18n
import prompt_text
import settings
from cursors import HAND, POINTER
from debug_borders import debug_object
from pygamine import web, wrap_text
from background import build_gradient
from language_toggle import LanguageToggle
from menu_button import draw_menu_button

#: _CARD_W is a cap, not a fixed size -- _build_cards() shrinks cards below
#: it once enough options are on one screen that laying them out at full
#: width would run past the screen's own edges (see its own docstring)
_CARD_W, _CARD_H, _CARD_GAP = 380, 230, 40
_SIDE_MARGIN = 40
#: the CREDITS button, in the corner opposite the language toggle
CREDITS_BUTTON = pygame.Rect(28, 24, 170, 40)
#: the SETTINGS button, in the bottom-left corner (the version label has the bottom-right)
SETTINGS_BUTTON = pygame.Rect(28, settings.VIRTUAL_H - 64, 170, 40)


@dataclass
class _Card:
    key: str
    rect: pygame.Rect
    name_key: str
    desc_key: str


class ChoiceScreen:
    def __init__(
        self,
        title_key: str,
        subtitle_key: str,
        options: Sequence[tuple[str, str, str]],
        on_select: Callable[[str], None],
        on_back: Callable[[], None] | None = None,
        on_credits: Callable[[], None] | None = None,
        on_settings: Callable[[], None] | None = None,
    ) -> None:
        self.title_key = title_key
        self.subtitle_key = subtitle_key
        self.on_select = on_select
        self.on_back = on_back
        self.on_credits = on_credits
        self.on_settings = on_settings

        self.font_title = pygame.font.Font(settings.FONT_BOLD, 56)
        self.font_sub = pygame.font.Font(settings.FONT_REGULAR, 22)
        self.font_name = pygame.font.Font(settings.FONT_BOLD, 26)
        self.font_small = pygame.font.Font(settings.FONT_REGULAR, 17)
        self._cards = self._build_cards(options)
        self._language_toggle = LanguageToggle(
            pygame.Rect(settings.VIRTUAL_W - 28 - 90, 24, 90, 40)
        )

    @staticmethod
    def _build_cards(options: Sequence[tuple[str, str, str]]) -> list[_Card]:
        """Cards are _CARD_W wide by default, but that's sized for the
        hub's original 3 games -- with enough options on one screen (the
        hub keeps growing as games are added), laying them out at full
        width would push the edge cards off-screen, so this shrinks card
        width just enough to keep every card (and _SIDE_MARGIN of
        breathing room past the outermost ones) on screen instead."""
        n = len(options)
        available = settings.VIRTUAL_W - 2 * _SIDE_MARGIN
        card_w = min(_CARD_W, (available - _CARD_GAP * (n - 1)) // n)
        total_w = card_w * n + _CARD_GAP * (n - 1)
        x = (settings.VIRTUAL_W - total_w) // 2
        y = settings.VIRTUAL_H // 2 - _CARD_H // 2
        cards = []
        for key, name_key, desc_key in options:
            cards.append(
                _Card(key, pygame.Rect(x, y, card_w, _CARD_H), name_key, desc_key)
            )
            x += card_w + _CARD_GAP
        return cards

    # -- input ------------------------------------------------------------------

    def handle_event(
        self, event: pygame.event.Event, mouse_pos: tuple[float, float]
    ) -> None:
        if self._language_toggle.handle_event(event, mouse_pos):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.on_credits is not None and CREDITS_BUTTON.collidepoint(mouse_pos):
                audio.play("click")
                self.on_credits()
                return
            if self.on_settings is not None and SETTINGS_BUTTON.collidepoint(mouse_pos):
                audio.play("click")
                self.on_settings()
                return
            for card in self._cards:
                if card.rect.collidepoint(mouse_pos):
                    audio.play("click")
                    self.on_select(card.key)
                    return

    def cursor_state(self, mouse_pos: tuple[float, float]) -> str:
        """The mouse cursor over `mouse_pos`: a hand over everything a click acts on."""
        if self._language_toggle.rect.collidepoint(mouse_pos):
            return HAND
        if self.on_credits is not None and CREDITS_BUTTON.collidepoint(mouse_pos):
            return HAND
        if self.on_settings is not None and SETTINGS_BUTTON.collidepoint(mouse_pos):
            return HAND
        if any(card.rect.collidepoint(mouse_pos) for card in self._cards):
            return HAND
        return POINTER

    # -- debug (F2, F1) -------------------------------------------------------

    def debug_objects(self) -> list[DebugObject]:
        """The cards and buttons F2 outlines: the rects the screen draws and
        clicks with."""
        objects = [debug_object(f"card {card.key}", card.rect) for card in self._cards]
        if self.on_credits is not None:
            objects.append(debug_object("credits button", CREDITS_BUTTON))
        if self.on_settings is not None:
            objects.append(debug_object("settings button", SETTINGS_BUTTON))
        objects.append(self._language_toggle.debug_object())
        return objects

    def debug_lines(self) -> list[str]:
        """Extra F1 lines: how many cards this screen shows."""
        return [f"Cards: {len(self._cards)}"]

    # -- drawing ------------------------------------------------------------

    def draw(self, surface: pygame.Surface, mouse_pos: tuple[float, float]) -> None:
        surface.blit(build_gradient(), (0, 0))

        title = self.font_title.render(i18n.t(self.title_key), True, settings.TEXT)
        surface.blit(title, title.get_rect(midtop=(settings.VIRTUAL_W // 2, 110)))
        sub = self.font_sub.render(i18n.t(self.subtitle_key), True, settings.TEXT_MUTED)
        surface.blit(sub, sub.get_rect(midtop=(settings.VIRTUAL_W // 2, 190)))

        for card in self._cards:
            self._draw_card(surface, card, mouse_pos)

        # a browser tab can't be quit from the game, so the hub has no hint there
        hint_key = "esc_back" if self.on_back else "esc_quit"
        if self.on_back or not web.is_web():
            hint = prompt_text.render(
                self.font_small, i18n.t(hint_key), settings.TEXT_MUTED
            )
            surface.blit(
                hint,
                hint.get_rect(
                    midbottom=(settings.VIRTUAL_W // 2, settings.VIRTUAL_H - 24)
                ),
            )

        self._language_toggle.draw(surface, self.font_small, mouse_pos)
        for callback, rect, key in (
            (self.on_credits, CREDITS_BUTTON, "credits_button"),
            (self.on_settings, SETTINGS_BUTTON, "settings_button"),
        ):
            if callback is not None:
                draw_menu_button(surface, rect, i18n.t(key), self.font_small, mouse_pos)

    def _draw_card(
        self, surface: pygame.Surface, card: _Card, mouse_pos: tuple[float, float]
    ) -> None:
        hovered = card.rect.collidepoint(mouse_pos)
        bg = settings.BUTTON_BG_HOVER if hovered else settings.BUTTON_BG
        border = settings.JUG_OUTLINE_TARGET_OK if hovered else settings.BUTTON_BORDER
        pygame.draw.rect(surface, bg, card.rect, border_radius=16)
        pygame.draw.rect(surface, border, card.rect, 2, border_radius=16)

        # a shrunk card (see _build_cards()) can be narrower than a game's
        # own name renders at in one line -- wrap it exactly like the
        # description, and shift the description itself down to match,
        # rather than letting the name overflow past the card's own edges
        y = card.rect.top + 28
        for line in wrap_text(
            self.font_name, i18n.t(card.name_key), card.rect.width - 24
        ):
            rendered = self.font_name.render(line, True, settings.TEXT)
            surface.blit(rendered, rendered.get_rect(midtop=(card.rect.centerx, y)))
            y += 30
        y += 22
        for line in wrap_text(
            self.font_small, i18n.t(card.desc_key), card.rect.width - 56
        ):
            rendered = self.font_small.render(line, True, settings.TEXT_MUTED)
            surface.blit(rendered, rendered.get_rect(midtop=(card.rect.centerx, y)))
            y += 24
