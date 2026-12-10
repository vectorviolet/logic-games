"""F2's outlines for the screens' own buttons, cards and pieces.

pygamine outlines the objects of a `PanelManager` by itself; this game draws every
screen by hand, so each screen lists what it shows with `debug_objects()`: the rects
it already uses to draw and to hit-test (no second copy of the layout), named, in
draw order (the last one is on top). `Game.draw_debug_borders()` hands that list to
`draw_borders()`, which draws it with pygamine's own look: green outlines, and the
object under the mouse thicker and yellow, labeled with its name, position and size.

The engine calls the hook only while F2 is on, so with F2 off nothing here runs: no
list is built and nothing is drawn.
"""

from __future__ import annotations

from collections.abc import Sequence

import pygame
from pygamine import Debug
from pygamine.app.debug import DebugObject


def debug_object(name: str, rect: pygame.Rect) -> DebugObject:
    """One outlined object. The rect is copied, so a screen can pass the rect it
    draws with (a module constant, a jug's home rect) without sharing it."""
    return DebugObject(name, rect.copy())


def draw_borders(
    surface: pygame.Surface,
    objects: Sequence[DebugObject],
    mouse_pos: tuple[float, float],
) -> None:
    """Outlines `objects`; the topmost one under `mouse_pos` gets the hover label."""
    Debug.draw_borders(surface, objects, Debug.object_at(objects, mouse_pos))
