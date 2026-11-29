import pygame

import settings
from text_wrap import wrap_text


def font() -> pygame.font.Font:
    return pygame.font.Font(settings.FONT_REGULAR, 20)


def test_words_wrap_at_the_width():
    f = font()
    lines = wrap_text("one two three four five six", f.size("one two three")[0], f)
    assert lines == ["one two three", "four five six"]


def test_a_first_word_wider_than_the_width_gets_its_own_line_without_a_blank_one():
    f = font()
    lines = wrap_text("Extraordinarily_long_name short", 40, f)
    assert lines == ["Extraordinarily_long_name", "short"]


def test_a_later_word_wider_than_the_width_keeps_the_line_before_it():
    f = font()
    assert wrap_text("a Extraordinarily_long_name", 40, f) == [
        "a",
        "Extraordinarily_long_name",
    ]


def test_no_words_no_lines():
    assert wrap_text("   ", 100, font()) == []
