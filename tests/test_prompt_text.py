"""prompt_text.py: text with inline key and mouse icons."""

import pygame
import pytest

import i18n
import prompt_text
import settings


@pytest.fixture(params=[12, 16, 22, 40])
def font(request):
    return pygame.font.Font(settings.FONT_REGULAR, request.param)


def test_tokens_lists_the_icons_in_order():
    assert prompt_text.tokens("[[r]] reset  •  [[esc]] menu") == ["r", "esc"]


def test_strip_removes_the_tokens_only():
    assert prompt_text.strip("[[r]] reset") == " reset"


def test_every_icon_is_as_tall_as_the_fonts_line(font):
    for name in prompt_text.ICONS:
        icon = prompt_text._icon(name, font.get_height())
        assert icon.get_height() == font.get_height()
        assert 0 < icon.get_width() <= font.get_height()


def test_an_icon_is_as_tall_as_the_fonts_line_at_every_size(font):
    surface = prompt_text.render(font, "[[r]] reset", (255, 255, 255))
    assert surface.get_height() == font.get_height()
    assert surface.get_width() == prompt_text.measure(font, "[[r]] reset")
    icon = prompt_text._icon("r", font.get_height())
    assert surface.get_width() == icon.get_width() + 4 + font.size(" reset")[0]


def test_the_icon_is_drawn_where_its_token_stands(font):
    height = font.get_height()
    # the key cap's left edge is opaque (its letter is cut out of the middle)
    edge = 2 + round(height * 0.1)
    before = prompt_text.render(font, "[[r]] x", (255, 255, 255))
    after = prompt_text.render(font, "x [[r]]", (255, 255, 255))
    assert before.get_at((edge, height // 2)).a >= 250
    assert after.get_at((font.size("x ")[0] + edge, height // 2)).a >= 250


def test_an_icon_has_a_little_space_on_each_side(font):
    height = font.get_height()
    icon = prompt_text._icon("w", height).get_width()
    assert prompt_text.measure(font, "[[w]][[a]]") == 2 * icon + 8


def test_text_without_tokens_measures_like_the_font(font):
    assert prompt_text.measure(font, "Esc menu") == font.size("Esc menu")[0]


def test_wrap_keeps_wasd_together_and_fits_the_width():
    font = pygame.font.Font(settings.FONT_REGULAR, 22)
    text = "Use [[w]][[a]][[s]][[d]] to move -- walk into a box to push it."
    lines = prompt_text.wrap(font, text, 200)
    assert len(lines) > 1
    assert all(prompt_text.measure(font, line) <= 200 for line in lines)
    assert " ".join(lines) == text
    assert any("[[w]][[a]][[s]][[d]]" in line for line in lines)


@pytest.mark.parametrize("lang", i18n.LANGUAGES)
def test_every_string_with_icons_renders_in_every_language(lang):
    i18n.set_language(lang)
    font = pygame.font.Font(settings.FONT_REGULAR, 16)
    for key in i18n._STRINGS[lang]:
        text = i18n._STRINGS[lang][key]
        if prompt_text.tokens(text):
            # {index}/{total} placeholders are filled with sample values
            sample = text.format(index=1, total=3)
            width = prompt_text.render(font, sample, (255, 255, 255)).get_width()
            assert 0 < width <= settings.VIRTUAL_W, key


def test_render_fit_scales_a_too_wide_line_down_and_keeps_its_proportions():
    font = pygame.font.Font(settings.FONT_REGULAR, 16)
    natural = prompt_text.render(font, "[[r]] reset  •  [[esc]] menu", (255, 255, 255))
    fitted = prompt_text.render_fit(
        font, "[[r]] reset  •  [[esc]] menu", (255, 255, 255), natural.get_width() // 2
    )
    assert fitted.get_width() == natural.get_width() // 2
    assert fitted.get_height() == round(natural.get_height() / 2)


def test_render_fit_leaves_a_line_that_fits_alone():
    font = pygame.font.Font(settings.FONT_REGULAR, 16)
    natural = prompt_text.render(font, "[[r]] reset", (255, 255, 255))
    fitted = prompt_text.render_fit(font, "[[r]] reset", (255, 255, 255), 1000)
    assert fitted.get_size() == natural.get_size()


@pytest.mark.parametrize("lang", i18n.LANGUAGES)
def test_every_hud_hint_with_the_unlock_hint_fits_the_canvas(lang):
    """game_screen draws a hint, plus the unlock hint at the frontier, on one
    line; the Turkish Code Breaker one was 1310 px at 16 px on a 1280 px canvas."""
    import game_screen

    i18n.set_language(lang)
    font = pygame.font.Font(settings.FONT_REGULAR, 16)
    limit = settings.VIRTUAL_W - 2 * game_screen._HINT_MARGIN
    hints = [key for key in i18n._STRINGS[lang] if key.startswith("hint_")]
    assert hints
    for key in hints:
        text = i18n.t(key) + "  •  " + i18n.t("unlock_hint")
        surface = prompt_text.render_fit(font, text, (255, 255, 255), limit)
        assert surface.get_width() <= limit, key
