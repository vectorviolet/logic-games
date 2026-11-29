"""The CREDITS page: opened from the hub, closed with its button or Esc, its text is
what scripts/gen_credits.py builds from assets/SOURCES.yaml, and it scrolls."""

import pygame
import pytest

import choice_screen
import credits_screen
import i18n
import settings
from credits_data import SECTIONS
from credits_screen import BACK_BUTTON, VIEW, CreditsScreen
from game import Game


def click(screen, pos):
    screen.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def draw(screen) -> pygame.Surface:
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    screen.draw(surface, (0, 0))
    return surface


@pytest.fixture
def screen():
    closed = []
    result = CreditsScreen(lambda: closed.append(True))
    result.closed = closed
    return result


def test_the_credits_enter_from_below_and_roll_up_on_their_own(screen):
    assert screen.scroll == -VIEW.height
    screen.update(1.0)
    assert screen.scroll == -VIEW.height + credits_screen.AUTO_SPEED


def test_the_credits_stop_when_the_last_line_reaches_the_bottom(screen):
    screen.update(10_000)
    assert screen.scroll == screen.max_scroll
    assert screen.max_scroll > 0


def test_open_starts_over(screen):
    screen.update(10_000)
    screen.open()
    assert screen.scroll == -VIEW.height


def test_the_wheel_and_arrow_keys_scroll_within_the_limits(screen):
    screen.scroll = 0.0
    screen.handle_event(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1), (0, 0))
    assert screen.scroll == credits_screen.STEP
    screen.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP), (0, 0))
    assert screen.scroll == 0.0
    for _ in range(100):
        screen.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP), (0, 0))
    assert screen.scroll == -VIEW.height
    for _ in range(1000):
        screen.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN), (0, 0)
        )
    assert screen.scroll == screen.max_scroll


def test_the_back_button_goes_back(screen):
    click(screen, (0, 0))
    assert screen.closed == []
    click(screen, BACK_BUTTON.center)
    assert screen.closed == [True]


@pytest.mark.parametrize("language", i18n.LANGUAGES)
def test_every_section_has_a_heading_in_every_language(language):
    i18n.set_language(language)
    for section, _ in SECTIONS:
        assert i18n.t(f"credits_section_{section}") != f"credits_section_{section}"


def test_the_page_shows_the_rows_and_follows_the_language(screen):
    screen.scroll = 0.0
    english = draw(screen)
    i18n.set_language("tr")
    assert screen._content_surface().get_height() > 0
    turkish = draw(screen)
    assert pygame.image.tobytes(english, "RGB") != pygame.image.tobytes(turkish, "RGB")


def test_the_hub_opens_the_credits_and_back_returns(monkeypatch):
    game = Game()
    click(game.hub_screen, choice_screen.CREDITS_BUTTON.center)
    assert game.state == Game.STATE_CREDITS
    assert game.credits_screen.scroll == -VIEW.height
    game.on_exit_request()
    assert game.state == Game.STATE_HUB


def test_the_credits_screen_draws_through_the_game():
    game = Game()
    game._open_credits()
    game.update()
    game.draw()
