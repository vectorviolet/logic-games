import pygame

import choice_screen as choice_screen_module
import settings
from choice_screen import ChoiceScreen

# Real i18n keys (any two-option set works) -- ChoiceScreen resolves
# name_key/desc_key through i18n.t() at draw time, so bogus keys would
# raise KeyError as soon as a test tried to draw.
OPTIONS = (
    ("a", "target_classic_name", "target_classic_desc"),
    ("b", "target_exact_name", "target_exact_desc"),
)


def test_clicking_a_card_invokes_on_select_with_its_key():
    selected = []
    screen = ChoiceScreen(
        "app_title", "choose_target_subtitle", OPTIONS, on_select=selected.append
    )

    card = screen._cards[0]
    screen.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), card.rect.center
    )

    assert selected == [card.key]


def test_clicking_outside_any_card_does_nothing():
    selected = []
    screen = ChoiceScreen(
        "app_title", "choose_target_subtitle", OPTIONS, on_select=selected.append
    )

    screen.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), (0, 0))

    assert selected == []


def test_cards_expose_every_option_key_in_order():
    screen = ChoiceScreen(
        "app_title", "choose_target_subtitle", OPTIONS, on_select=lambda key: None
    )
    assert [card.key for card in screen._cards] == ["a", "b"]


def test_draw_runs_without_error_headless_with_and_without_back():
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))

    ChoiceScreen(
        "app_title", "choose_target_subtitle", OPTIONS, on_select=lambda key: None
    ).draw(surface, (0, 0))
    ChoiceScreen(
        "app_title",
        "choose_target_subtitle",
        OPTIONS,
        on_select=lambda key: None,
        on_back=lambda: None,
    ).draw(surface, (0, 0))


def test_clicking_the_language_toggle_switches_the_language_not_a_card():
    import i18n

    selected = []
    screen = ChoiceScreen(
        "app_title", "choose_target_subtitle", OPTIONS, on_select=selected.append
    )
    assert i18n.get_language() == "en"

    screen.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1),
        screen._language_toggle.rect.center,
    )

    assert i18n.get_language() == "tr"
    assert selected == []


def test_clicking_a_card_plays_the_click_sound(monkeypatch):
    played = []
    monkeypatch.setattr(
        choice_screen_module,
        "audio",
        type("Recorder", (), {"play": staticmethod(played.append)}),
    )
    screen = ChoiceScreen(
        "app_title", "choose_target_subtitle", OPTIONS, on_select=lambda key: None
    )

    screen.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1),
        screen._cards[0].rect.center,
    )

    assert played == ["click"]
