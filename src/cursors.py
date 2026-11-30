"""The game's mouse cursor: three named states from Kenney's Cursor Pack
(Outline, Default), drawn by the operating system through pygamine's hardware
cursor API (`Mouse.set_cursors`).

- `POINTER`: the default arrow, over anything that does nothing.
- `HAND`: a pointing hand over anything a click acts on (buttons, cards, a piece
  that can be picked up, a cell the player steps into).
- `GRAB`: a closed hand while a piece is being dragged.

Each screen answers `cursor_state(mouse_pos)`; `Game.update()` is the one place
that asks the active screen once per frame and passes it to `Mouse`.
"""

from __future__ import annotations

from pygamine import resource_path

POINTER = "pointer"
HAND = "hand"
GRAB = "grab"

#: state name -> (image, hotspot). The hotspot is the click point in the 32x32
#: image: the arrow's tip, the pointing finger's tip, the middle of the palm.
#: tests/test_cursors.py checks each against the sprite's pixels.
CURSOR_STATES = {
    POINTER: (resource_path("assets", "images", "cursors", "pointer.png"), (3, 3)),
    HAND: (resource_path("assets", "images", "cursors", "hand.png"), (10, 3)),
    GRAB: (resource_path("assets", "images", "cursors", "grab.png"), (16, 16)),
}
