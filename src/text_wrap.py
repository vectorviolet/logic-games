"""Greedy word-wrapping shared by anything that lays out translated text
inside a fixed-width box. Originally lived only in ChoiceScreen; pulled out
once tutorial.py needed the exact same logic for its own tooltip box.
"""

from __future__ import annotations

import pygame


def wrap_text(text: str, max_width: int, font: pygame.font.Font) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if font.size(trial)[0] <= max_width:
            current = trial
        else:
            if current:  # a first word wider than max_width gets a line of its own
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines
