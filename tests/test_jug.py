import pygame

import settings
from jug import RENDER_PAD, Jug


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


def test_full_jugs_water_fill_does_not_poke_past_the_rounded_outline_corner():
    # A full jug's water rect used to be square on top while the outline
    # was rounded on all four corners, leaving a couple of water-colored
    # pixels visible outside the outline's curve at the very top corner.
    jug = make_jug(0, 12, amount=12)
    body = jug._render_body(settings.JUG_OUTLINE, target_liters=None)

    corner_pixel = body.get_at((RENDER_PAD, RENDER_PAD))

    assert corner_pixel.a == 0 or tuple(corner_pixel[:3]) != settings.WATER


def test_partially_filled_jugs_water_surface_stays_flat_not_rounded():
    # The corner fix must only kick in once the jug is (nearly) full --
    # a half-full jug's water top edge is a flat cut partway up a
    # straight wall and its own corners should stay square.
    jug = make_jug(0, 12, amount=6)
    body = jug._render_body(settings.JUG_OUTLINE, target_liters=None)

    # make_jug() builds a 100x100 rect, so half full's water rect top is at
    # y=RENDER_PAD+50. 4px below that (past the water surface highlight
    # line drawn right at the top), a (wrongly) rounded top-left corner
    # with the fill's own radius (16) would still cut away x=RENDER_PAD+8
    # at that row -- it's only filled if the top is the flat square cut
    # it should be at this fill level.
    x, y = RENDER_PAD + 8, RENDER_PAD + 50 + 4
    pixel = body.get_at((x, y))

    assert tuple(pixel[:3]) == settings.WATER


def test_full_jug_has_no_stray_water_surface_highlight_line_at_the_brim():
    # The lighter "water surface" line is meant to sit *below* the rim, on
    # a partially filled jug. Drawing it unconditionally left a flat,
    # unrounded bar sitting right on top of a full jug's own rounded edge.
    jug = make_jug(0, 12, amount=12)
    body = jug._render_body(settings.JUG_OUTLINE, target_liters=None)

    # make_jug() builds a 100x100 rect -- the body's top row is y=RENDER_PAD
    top_row_center_pixel = body.get_at((RENDER_PAD + 50, RENDER_PAD))

    assert tuple(top_row_center_pixel[:3]) != settings.WATER_SURFACE


def test_partially_filled_jug_still_shows_the_water_surface_highlight():
    jug = make_jug(0, 12, amount=6)
    body = jug._render_body(settings.JUG_OUTLINE, target_liters=None)

    # half full's water rect top is y=RENDER_PAD+50 (see the flat-top test
    # above); the highlight line is 3px thick, centered on that row
    highlight_pixel = body.get_at((RENDER_PAD + 50, RENDER_PAD + 50))

    assert tuple(highlight_pixel[:3]) == settings.WATER_SURFACE


def test_releasing_a_drag_triggers_a_landing_squash():
    jug = make_jug(0, 12, amount=12)
    jug.dragging = True
    jug.update(0.1, (0, 0))  # establishes _was_dragging = True
    assert jug._squash == 0.0

    jug.dragging = False
    jug.update(0.1, (0, 0))  # the drop transition -- squash kicks in this frame

    assert jug._squash > 0.0


def test_squash_decays_back_to_zero_over_time():
    jug = make_jug(0, 12, amount=12)
    jug._squash = 1.0

    jug.update(0.1, (0, 0))

    assert 0.0 < jug._squash < 1.0


def test_picking_a_jug_back_up_does_not_re_trigger_the_squash():
    jug = make_jug(0, 12, amount=12)
    jug.dragging = True
    jug.update(0.1, (0, 0))
    jug.dragging = False
    jug.update(0.1, (0, 0))
    jug._squash = 0.0  # pretend it already fully decayed

    jug.dragging = True  # picking it back up is not a landing
    jug.update(0.1, (0, 0))

    assert jug._squash == 0.0


def test_trigger_shake_starts_a_countdown_that_update_decays():
    jug = make_jug(0, 12, amount=12)
    jug.trigger_shake()
    assert jug._shake_t == 0.25

    jug.update(0.1, (0, 0))

    assert 0.0 < jug._shake_t < 0.25


def test_shake_never_goes_negative():
    jug = make_jug(0, 12, amount=12)
    jug.trigger_shake()

    for _ in range(10):  # well past 0.25s of updates
        jug.update(0.1, (0, 0))

    assert jug._shake_t == 0.0


def test_top_pos_is_above_the_jugs_current_center():
    jug = make_jug(0, 12, amount=12)
    top_x, top_y = jug.top_pos
    assert top_x == jug.pos.x
    assert top_y < jug.pos.y
