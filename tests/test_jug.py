import pygame

from jug import Jug


def make_jug(index, capacity, amount=0):
    jug = Jug(index, capacity, pygame.Rect(0, 0, 100, 100))
    jug.reset(amount)
    return jug


def test_full_jug_pours_into_empty_smaller_jug_until_it_fills():
    twelve = make_jug(0, 12, amount=12)
    three = make_jug(1, 3, amount=0)

    moved = twelve.pour_into(three)

    assert moved == 3
    assert three.amount == 3
    assert twelve.amount == 9


def test_pour_empties_source_when_target_has_more_room_than_source_has_water():
    eight = make_jug(0, 8, amount=5)
    twelve = make_jug(1, 12, amount=0)

    moved = eight.pour_into(twelve)

    assert moved == 5
    assert eight.amount == 0
    assert twelve.amount == 5


def test_pour_into_full_jug_moves_nothing():
    source = make_jug(0, 5, amount=3)
    full_target = make_jug(1, 3, amount=3)

    moved = source.pour_into(full_target)

    assert moved == 0
    assert source.amount == 3
    assert full_target.amount == 3


def test_pour_never_overfills_target_or_underflows_source():
    source = make_jug(0, 8, amount=8)
    target = make_jug(1, 3, amount=2)

    moved = source.pour_into(target)

    assert moved == 1
    assert target.amount == target.capacity
    assert source.amount == 7


def test_fill_ratio_tracks_display_amount_not_true_amount_during_animation():
    jug = make_jug(0, 10, amount=10)
    jug.display_amount = 5.0

    assert jug.fill_ratio == 0.5


def test_reset_returns_pos_and_tilt_to_home():
    jug = Jug(0, 12, pygame.Rect(40, 60, 100, 200))
    jug.pos = pygame.Vector2(999, 999)
    jug.tilt = 45.0
    jug.dragging = True

    jug.reset(12)

    assert jug.amount == 12
    assert jug.display_amount == 12.0
    assert jug.pos == pygame.Vector2(jug.home_rect.center)
    assert jug.tilt == 0.0
    assert jug.dragging is False
