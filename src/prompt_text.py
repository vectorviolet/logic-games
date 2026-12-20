"""Text with inline key and mouse icons (Kenney's Input Prompts).

A string in `i18n.py` writes an icon as a token, `[[name]]`, anywhere in the
text, so each language puts the icon where its own grammar wants it:

    "hint_reset": "[[r]] reset"        "esc_quit": "Çıkmak için [[esc]]"

`render()` draws such a string in one line with the icons at the text's height;
`wrap()` breaks it into lines that fit a width. An icon is as tall as the font's
line, so it follows the font at every size. The names are the keys of ICONS.
"""

from __future__ import annotations

import re
from functools import lru_cache

import pygame
from pygamine import resource_path

#: token name -> icon file under assets/images/prompts/
ICONS: dict[str, str] = {
    "esc": "keyboard_escape.png",
    "r": "keyboard_r.png",
    "w": "keyboard_w.png",
    "a": "keyboard_a.png",
    "s": "keyboard_s.png",
    "d": "keyboard_d.png",
    "mouse_left": "mouse_left.png",
}

TOKEN_RE = re.compile(r"\[\[(\w+)\]\]")

#: space on each side of an icon, so touching icons ("WASD" is four tokens in a
#: row) and an icon next to a letter don't run together
_ICON_PAD = 2


def tokens(text: str) -> list[str]:
    """The icon names in `text`, in order."""
    return TOKEN_RE.findall(text)


def strip(text: str) -> str:
    """`text` without its icon tokens."""
    return TOKEN_RE.sub("", text)


@lru_cache(maxsize=None)
def _icon(name: str, height: int) -> pygame.Surface:
    """The icon `height` pixels tall. Kenney's files have a transparent margin
    around the picture; it is cut off, so the picture itself is `height` tall
    (a key is as tall as the text's line) and its width follows."""
    image = pygame.image.load(
        resource_path("assets", "images", "prompts", ICONS[name])
    ).convert_alpha()
    image = image.subsurface(image.get_bounding_rect())
    width = max(1, round(image.get_width() * height / image.get_height()))
    return pygame.transform.smoothscale(image, (width, height))


def _segments(text: str) -> list[tuple[bool, str]]:
    """`text` as (is_icon, content) pieces; content is the icon name or the text."""
    pieces: list[tuple[bool, str]] = []
    position = 0
    for match in TOKEN_RE.finditer(text):
        if match.start() > position:
            pieces.append((False, text[position : match.start()]))
        pieces.append((True, match.group(1)))
        position = match.end()
    if position < len(text):
        pieces.append((False, text[position:]))
    return pieces


def measure(font: pygame.font.Font, text: str) -> int:
    """Width of `text` drawn by `render()`."""
    height = font.get_height()
    width = 0
    for is_icon, content in _segments(text):
        if is_icon:
            width += _icon(content, height).get_width() + 2 * _ICON_PAD
        else:
            width += font.size(content)[0]
    return width


def render(
    font: pygame.font.Font, text: str, color: pygame.typing.ColorLike
) -> pygame.Surface:
    """`text` as one line, its icons as tall as the font's line (the picture of
    an icon, without the margin of its file)."""
    height = font.get_height()
    surface = pygame.Surface((max(1, measure(font, text)), height), pygame.SRCALPHA)
    x = 0
    for is_icon, content in _segments(text):
        if is_icon:
            icon = _icon(content, height)
            surface.blit(icon, (x + _ICON_PAD, 0))
            x += icon.get_width() + 2 * _ICON_PAD
        elif content:
            piece = font.render(content, True, color)
            surface.blit(piece, (x, 0))
            x += piece.get_width()
    return surface


def render_fit(
    font: pygame.font.Font,
    text: str,
    color: pygame.typing.ColorLike,
    max_width: int,
) -> pygame.Surface:
    """`render()`, scaled down (keeping its proportions) when it is wider than
    `max_width`, for a single line that has no room to wrap."""
    surface = render(font, text, color)
    if surface.get_width() <= max_width:
        return surface
    height = max(1, round(surface.get_height() * max_width / surface.get_width()))
    return pygame.transform.smoothscale(surface, (max_width, height))


def wrap(font: pygame.font.Font, text: str, width: int) -> list[str]:
    """`text` broken at spaces into lines no wider than `width`. A word (icons
    included: "[[w]][[a]][[s]][[d]]" is one) that is wider than `width` stays
    whole on a line of its own."""
    lines: list[str] = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}" if line else word
        if line and measure(font, candidate) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines
