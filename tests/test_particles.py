import pygame

import settings
from particles import ParticleSystem


def test_burst_spawns_the_requested_number_of_particles():
    ps = ParticleSystem()
    ps.burst((0, 0), (100, 0), settings.DROPLET, count=10)
    assert len(ps) == 10


def test_fountain_spawns_the_requested_number_of_particles():
    ps = ParticleSystem()
    ps.fountain((50, 50), settings.WATER_SOLVED, count=14)
    assert len(ps) == 14


def test_update_moves_particles_and_ages_them_toward_expiry():
    ps = ParticleSystem()
    ps.burst((0, 0), (100, 0), settings.DROPLET, count=5)
    positions_before = [(p.pos.x, p.pos.y) for p in ps._particles]
    lives_before = [p.life for p in ps._particles]

    ps.update(0.05)

    positions_after = [(p.pos.x, p.pos.y) for p in ps._particles]
    lives_after = [p.life for p in ps._particles]
    assert positions_after != positions_before
    assert all(
        after < before for before, after in zip(lives_before, lives_after, strict=True)
    )


def test_particles_are_removed_once_their_life_runs_out():
    ps = ParticleSystem()
    ps.burst((0, 0), (100, 0), settings.DROPLET, count=8)

    for _ in range(30):  # each particle's life is well under a second
        ps.update(0.05)

    assert len(ps) == 0


def test_burst_toward_the_same_point_as_the_origin_does_not_crash():
    # direction normalize() on a zero-length vector would raise -- must
    # fall back to some default direction instead
    ps = ParticleSystem()
    ps.burst((50, 50), (50, 50), settings.DROPLET, count=3)
    assert len(ps) == 3


def test_draw_runs_without_error_headless():
    ps = ParticleSystem()
    ps.burst((10, 10), (90, 90), settings.DROPLET, count=6)
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    ps.draw(surface)  # smoke test: must not raise
