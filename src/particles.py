"""A tiny gravity-affected droplet burst, used to make pours/fills/drains
and solving a level read as things actually *happening* rather than a
number silently changing. Deliberately simple -- no pooling, no sprite
sheets, just a handful of fading circles per event."""

from __future__ import annotations

import random
from dataclasses import dataclass

from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from pygame.typing import Point

_GRAVITY = 700.0


@dataclass
class _Particle:
    pos: pygame.Vector2
    vel: pygame.Vector2
    life: float
    max_life: float
    color: tuple[int, int, int]
    radius: float


class ParticleSystem:
    def __init__(self) -> None:
        self._particles: list[_Particle] = []

    def __len__(self) -> int:
        return len(self._particles)

    def burst(
        self,
        origin: Point,
        target: Point,
        color: tuple[int, int, int],
        count: int = 10,
        speed: float = 260.0,
    ) -> None:
        """Spray `count` droplets from `origin` roughly toward `target`."""
        direction = pygame.Vector2(target) - pygame.Vector2(origin)
        direction = (
            direction.normalize()
            if direction.length_squared() > 0
            else pygame.Vector2(0, -1)
        )
        for _ in range(count):
            vel = direction.rotate(random.uniform(-35, 35)) * random.uniform(
                speed * 0.5, speed
            )
            life = random.uniform(0.35, 0.6)
            jitter = pygame.Vector2(random.uniform(-6, 6), random.uniform(-6, 6))
            self._particles.append(
                _Particle(
                    pos=pygame.Vector2(origin) + jitter,
                    vel=vel,
                    life=life,
                    max_life=life,
                    color=color,
                    radius=random.uniform(2.5, 4.5),
                )
            )

    def fountain(
        self, origin: Point, color: tuple[int, int, int], count: int = 14
    ) -> None:
        """An upward, all-directions pop -- used for the level-solved celebration."""
        for _ in range(count):
            angle = random.uniform(0, 360)
            speed = random.uniform(120, 300)
            vel = pygame.Vector2(0, -1).rotate(angle) * speed
            life = random.uniform(0.4, 0.8)
            self._particles.append(
                _Particle(
                    pos=pygame.Vector2(origin),
                    vel=vel,
                    life=life,
                    max_life=life,
                    color=color,
                    radius=random.uniform(2.5, 5),
                )
            )

    def update(self, dt: float) -> None:
        for p in self._particles:
            p.vel.y += _GRAVITY * dt
            p.pos += p.vel * dt
            p.life -= dt
        self._particles = [p for p in self._particles if p.life > 0]

    def draw(self, surface: pygame.Surface) -> None:
        for p in self._particles:
            t = max(0.0, min(1.0, p.life / p.max_life))
            radius = max(1, round(p.radius * t + 1))
            alpha = round(255 * t)
            dot = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(dot, (*p.color, alpha), (radius, radius), radius)
            surface.blit(dot, (p.pos.x - radius, p.pos.y - radius))
