import pygame

import i18n
import language_toggle as language_toggle_module
from language_toggle import LanguageToggle


def test_click_inside_rect_cycles_language():
    toggle = LanguageToggle(pygame.Rect(0, 0, 100, 40))
    assert i18n.get_language() == "en"

    consumed = toggle.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), (50, 20)
    )

    assert consumed is True
    assert i18n.get_language() == "tr"


def test_toggling_plays_the_switch_sound(monkeypatch):
    played = []
    monkeypatch.setattr(
        language_toggle_module,
        "audio",
        type("Recorder", (), {"play": staticmethod(played.append)}),
    )
    toggle = LanguageToggle(pygame.Rect(0, 0, 100, 40))

    toggle.try_toggle((50, 20))

    assert played == ["switch"]


def test_click_outside_rect_does_nothing():
    toggle = LanguageToggle(pygame.Rect(0, 0, 100, 40))

    consumed = toggle.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), (500, 500)
    )

    assert consumed is False
    assert i18n.get_language() == "en"


def test_non_click_events_are_ignored():
    toggle = LanguageToggle(pygame.Rect(0, 0, 100, 40))

    consumed = toggle.handle_event(pygame.event.Event(pygame.MOUSEMOTION), (50, 20))

    assert consumed is False
    assert i18n.get_language() == "en"


def test_draw_runs_without_error_headless():
    import settings

    toggle = LanguageToggle(pygame.Rect(0, 0, 100, 40))
    font = pygame.font.SysFont("Segoe UI", 16)
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    toggle.draw(surface, font, (0, 0))  # smoke test: must not raise
