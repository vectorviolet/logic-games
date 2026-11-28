"""A single jug: capacity, current liters, its home slot, and the visuals
needed to draw it sitting in that slot or picked up mid-drag.

Pour amounts always stay whole liters -- pour_into() takes min() of two
ints -- so `amount` is exact; `display_amount` is a separate float that
eases toward it purely for the animated fill level.
"""

from __future__ import annotations

import math

import pygame

import settings

#: margin around the jug body inside _render_body()'s working surface --
#: exposed as a constant (not a local) so tests can locate pixels relative
#: to the body without duplicating this number and drifting out of sync
RENDER_PAD = 14


class Jug:
    def __init__(self, index: int, capacity: int, home_rect: pygame.Rect) -> None:
        self.index = index
        self.capacity = capacity
        self.home_rect = home_rect
        self.amount = 0
        self.display_amount = 0.0

        self.pos = pygame.Vector2(home_rect.center)
        self.tilt = 0.0
        self.dragging = False
        self._was_dragging = False
        #: 1.0 right after landing, eases to 0 -- a brief squash-and-widen
        #: on the jug body to sell it settling back onto the table
        self._squash = 0.0
        #: seconds remaining on a "that didn't work" shake, counting down to 0
        self._shake_t = 0.0

    # -- state --------------------------------------------------------------

    def reset(self, amount: int) -> None:
        self.amount = amount
        self.display_amount = float(amount)
        self.pos = pygame.Vector2(self.home_rect.center)
        self.tilt = 0.0
        self.dragging = False
        self._was_dragging = False
        self._squash = 0.0
        self._shake_t = 0.0

    @property
    def fill_ratio(self) -> float:
        return (
            0.0
            if self.capacity == 0
            else max(0.0, min(1.0, self.display_amount / self.capacity))
        )

    @property
    def top_pos(self) -> tuple[float, float]:
        """Roughly where this jug's mouth is right now (its current, possibly
        mid-drag position) -- used as a particle burst origin/target."""
        return (self.pos.x, self.pos.y - self.home_rect.height / 2)

    def trigger_shake(self) -> None:
        self._shake_t = 0.25

    def pour_into(self, other: "Jug") -> int:
        """Classic water-jug transfer: pour until this jug is empty or
        `other` is full, whichever comes first. Returns liters moved."""
        moved = min(self.amount, other.capacity - other.amount)
        self.amount -= moved
        other.amount += moved
        return moved

    # -- per-frame animation --------------------------------------------------

    def update(self, dt: float, mouse_pos: tuple[float, float]) -> None:
        fill_t = min(1.0, settings.FILL_EASE_SPEED * dt)
        self.display_amount += (self.amount - self.display_amount) * fill_t

        if self._was_dragging and not self.dragging:
            self._squash = 1.0
        self._was_dragging = self.dragging
        self._squash = max(0.0, self._squash - dt * settings.SQUASH_DECAY_SPEED)
        self._shake_t = max(0.0, self._shake_t - dt)

        carry_t = min(1.0, settings.CARRY_EASE_SPEED * dt)
        if self.dragging:
            lifted_y = mouse_pos[1] - self.home_rect.height * 0.35
            # tilting can swing a rotated corner higher than half the jug's
            # own height above its center -- clamp against the diagonal
            # (the worst case, at 45 degrees) so the sprite can never cover
            # the HUD title no matter how it's tilted.
            diagonal = math.hypot(self.home_rect.width, self.home_rect.height)
            min_y = settings.DRAG_TOP_MARGIN + diagonal / 2
            target = pygame.Vector2(mouse_pos[0], max(lifted_y, min_y))
            tilt_target = max(
                -settings.MAX_TILT_DEG,
                min(
                    settings.MAX_TILT_DEG,
                    (mouse_pos[0] - self.home_rect.centerx) * settings.TILT_PER_PIXEL,
                ),
            )
        else:
            target = pygame.Vector2(self.home_rect.center)
            tilt_target = 0.0

        self.pos += (target - self.pos) * carry_t
        self.tilt += (tilt_target - self.tilt) * carry_t

    # -- drawing --------------------------------------------------------------

    def draw(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        outline_color,
        target_liters: int | None = None,
    ) -> None:
        if self.dragging:
            self._draw_empty_slot(surface)
        body = self._render_body(outline_color, target_liters)
        rotated = pygame.transform.rotozoom(body, -self.tilt, 1.0)
        shake_x = 0.0
        if self._shake_t > 0:
            shake_x = math.sin(self._shake_t * 55) * 7 * (self._shake_t / 0.25)
        rect = rotated.get_rect(center=(round(self.pos.x + shake_x), round(self.pos.y)))
        surface.blit(rotated, rect)

        # Drawn separately (never rotated) so the reading stays legible even
        # while the jug is tilted mid-pour.
        label = font.render(
            f"{round(self.display_amount)} / {self.capacity} L", True, settings.TEXT
        )
        if self.dragging:
            label_rect = label.get_rect(midbottom=(round(self.pos.x), rect.top - 8))
        else:
            label_rect = label.get_rect(midtop=(round(self.pos.x), rect.bottom + 10))
        surface.blit(label, label_rect)

    def _draw_empty_slot(self, surface: pygame.Surface) -> None:
        dashed = self.home_rect.inflate(-6, -6)
        step = 10
        x = dashed.left
        while x < dashed.right:
            seg = min(step * 0.6, dashed.right - x)
            pygame.draw.line(
                surface, settings.JUG_SLOT, (x, dashed.top), (x + seg, dashed.top), 2
            )
            pygame.draw.line(
                surface,
                settings.JUG_SLOT,
                (x, dashed.bottom),
                (x + seg, dashed.bottom),
                2,
            )
            x += step
        y = dashed.top
        while y < dashed.bottom:
            seg = min(step * 0.6, dashed.bottom - y)
            pygame.draw.line(
                surface, settings.JUG_SLOT, (dashed.left, y), (dashed.left, y + seg), 2
            )
            pygame.draw.line(
                surface,
                settings.JUG_SLOT,
                (dashed.right, y),
                (dashed.right, y + seg),
                2,
            )
            y += step

    def _render_body(self, outline_color, target_liters: int | None) -> pygame.Surface:
        w, h = self.home_rect.size
        pad = RENDER_PAD  # roomy enough for the squash bulge below, not just the rotation margin
        surf = pygame.Surface((w + pad * 2, h + pad * 2), pygame.SRCALPHA)

        # A brief widen-and-flatten right after landing, bottom-anchored so
        # it reads as settling onto the table rather than floating/growing.
        squash = self._squash * 0.10
        body = pygame.Rect(0, 0, round(w * (1 + squash)), round(h * (1 - squash)))
        body.midbottom = (pad + w / 2, pad + h)

        water_color = (
            settings.WATER_SOLVED if self.amount == target_liters else settings.WATER
        )
        fill_h = round(body.height * self.fill_ratio)
        if fill_h > 0:
            water_rect = pygame.Rect(
                body.left, body.bottom - fill_h, body.width, fill_h
            )
            radius = min(settings.JUG_RADIUS, water_rect.width // 2, water_rect.height)
            # Only round the top corners once the water reaches the very top --
            # otherwise its flat top edge is just the water surface partway up
            # a straight wall and should stay square. Rounding it unconditionally
            # left a couple of square pixels poking out past the outline's own
            # rounded corner whenever the jug was full.
            at_brim = fill_h >= body.height - 1
            top_radius = radius if at_brim else 0
            pygame.draw.rect(
                surf,
                water_color,
                water_rect,
                border_bottom_left_radius=radius,
                border_bottom_right_radius=radius,
                border_top_left_radius=top_radius,
                border_top_right_radius=top_radius,
            )
            # The highlight line stands in for a visible water surface below
            # the rim -- at the brim there's no gap left to show one, and
            # the flat, unrounded line just looked like a stray bar sitting
            # on top of the jug's own rounded top edge.
            if fill_h > 4 and not at_brim:
                pygame.draw.line(
                    surf,
                    settings.WATER_SURFACE,
                    (water_rect.left + 2, water_rect.top),
                    (water_rect.right - 2, water_rect.top),
                    3,
                )

        pygame.draw.rect(
            surf,
            outline_color,
            body,
            settings.OUTLINE_WIDTH,
            border_radius=settings.JUG_RADIUS,
        )
        return surf
