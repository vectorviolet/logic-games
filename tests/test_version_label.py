"""The version label in the menus (issue #16): shown on every menu screen, never in a
puzzle, readable on what the menus really draw, and clear of every button."""

from pathlib import Path

import pygame
import pytest

import settings
from game import Game

MENU_STATES = (
    Game.STATE_HUB,
    Game.STATE_TARGET,
    Game.STATE_MECHANIC,
    Game.STATE_SETTINGS,
)
#: WCAG AA for normal-size text
MIN_CONTRAST = 4.5


def _luminance(color):
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in color[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _draw_menu(game, state, label_on):
    game.state = state
    game.version_label.enabled = label_on
    game.window.fill((255, 0, 255))
    game.draw()
    return game.window.copy()


def test_the_label_is_always_on_and_reads_the_version():
    game = Game()
    assert game.version_label.enabled
    assert game.version_label.text.startswith("v")
    assert game.version_label.text.endswith("-dev")  # from source


@pytest.mark.parametrize("state", MENU_STATES)
def test_every_menu_screen_draws_the_label(state):
    game = Game()
    with_label = _draw_menu(game, state, True)
    without = _draw_menu(game, state, False)
    rect = game.version_label.rect(game.window)
    assert any(
        with_label.get_at((x, y)) != without.get_at((x, y))
        for x in range(rect.left, rect.right)
        for y in range(rect.top, rect.bottom)
    ), "nothing was drawn where the label belongs"
    # and nothing outside the label's own rect changed
    for x in range(0, settings.VIRTUAL_W, 7):
        for y in range(0, settings.VIRTUAL_H, 7):
            if not rect.collidepoint(x, y):
                assert with_label.get_at((x, y)) == without.get_at((x, y))


def test_a_puzzle_never_draws_the_label():
    game = Game()
    game._choose_game("hanoi")
    assert game.state == Game.STATE_PLAY
    with_label = _draw_menu(game, Game.STATE_PLAY, True)
    without = _draw_menu(game, Game.STATE_PLAY, False)
    assert pygame.image.tobytes(with_label, "RGB") == pygame.image.tobytes(
        without, "RGB"
    )


@pytest.mark.parametrize("state", MENU_STATES)
def test_the_label_is_readable_on_the_real_menu_background(state):
    """Worst case: the lightest background pixel behind the label against the label's
    own (opaque) color."""
    game = Game()
    assert game.version_label.style.opacity == 255
    background = _draw_menu(game, state, False)
    rect = game.version_label.rect(game.window)
    lightest = max(
        (
            background.get_at((x, y))
            for x in range(rect.left, rect.right)
            for y in range(rect.top, rect.bottom)
        ),
        key=_luminance,
    )
    assert contrast(game.version_label.style.color, lightest) >= MIN_CONTRAST


@pytest.mark.parametrize("state", MENU_STATES)
def test_the_label_covers_no_button_or_text_of_a_menu(state):
    game = Game()
    game.state = state
    screen = {
        Game.STATE_HUB: game.hub_screen,
        Game.STATE_TARGET: game.target_screen,
        Game.STATE_MECHANIC: game.mechanic_screen,
        Game.STATE_SETTINGS: game.settings_screen,
    }[state]
    label = game.version_label.rect(game.window)
    assert game.window.get_rect().contains(label)
    others = [obj.rect for obj in screen.debug_objects()]  # cards and buttons
    # the Esc hint, bottom center (where choice_screen draws it)
    others.append(
        pygame.Rect(0, 0, 400, 30).move_to(
            midbottom=(settings.VIRTUAL_W // 2, settings.VIRTUAL_H - 24)
        )
    )
    assert [r for r in others if r.colliderect(label)] == []


@pytest.mark.parametrize("window_size", [(640, 360), (1920, 1080), (1000, 1000)])
def test_the_label_stays_in_the_corner_at_other_window_sizes(window_size):
    """The game draws on a fixed 1280x720 canvas (fixed_aspect) whatever the window is,
    so the label's corner is the canvas corner, clear of the language button and cards."""
    game = Game()
    game.set_resolution(window_size)
    assert game.window.get_size() == (settings.VIRTUAL_W, settings.VIRTUAL_H)
    label = game.version_label.rect(game.window)
    assert game.window.get_rect().contains(label)
    assert label.right >= settings.VIRTUAL_W - 16
    assert label.bottom >= settings.VIRTUAL_H - 16


def test_the_packaged_build_bundles_the_version_source():
    spec = (Path(__file__).resolve().parent.parent / "logic-games.spec").read_text(
        encoding="utf-8"
    )
    assert '(str(ROOT / "pyproject.toml"), ".")' in spec
