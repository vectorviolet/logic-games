import string

import pytest

import credits_data
import i18n
import prompt_text
import settings
from pygamine.util.localization import missing_glyphs


def _placeholders(template: str) -> set[str]:
    return {field for _, field, _, _ in string.Formatter().parse(template) if field}


def test_every_language_defines_exactly_the_same_keys():
    key_sets = {lang: set(i18n._STRINGS[lang].keys()) for lang in i18n.LANGUAGES}
    english = key_sets["en"]
    for lang, keys in key_sets.items():
        assert keys == english, (
            f"{lang} is missing {english - keys} and has extra {keys - english}"
        )


def test_every_translation_of_a_key_uses_the_same_format_placeholders():
    for key in i18n._STRINGS["en"]:
        placeholder_sets = {
            lang: _placeholders(i18n._STRINGS[lang][key]) for lang in i18n.LANGUAGES
        }
        english = placeholder_sets["en"]
        for lang, placeholders in placeholder_sets.items():
            assert placeholders == english, (
                f"{lang}.{key} placeholders {placeholders} != en's {english}"
            )


def test_every_translation_of_a_key_has_the_same_icon_tokens():
    """Each language places the icons where its grammar wants them, but every
    language of a string shows the same icons."""
    for key in i18n._STRINGS["en"]:
        token_lists = {
            lang: sorted(prompt_text.tokens(i18n._STRINGS[lang][key]))
            for lang in i18n.LANGUAGES
        }
        english = token_lists["en"]
        for lang, found in token_lists.items():
            assert found == english, f"{lang}.{key} icons {found} != en's {english}"


def test_every_icon_token_names_an_icon():
    for lang in i18n.LANGUAGES:
        for key, text in i18n._STRINGS[lang].items():
            for name in prompt_text.tokens(text):
                assert name in prompt_text.ICONS, f"{lang}.{key}: [[{name}]]"


def test_get_language_defaults_to_english():
    assert i18n.get_language() == "en"


def test_set_language_switches_what_t_returns():
    assert i18n.t("solved_title") == "Solved!"
    i18n.set_language("tr")
    assert i18n.t("solved_title") == "Çözüldü!"


def test_set_language_rejects_unknown_codes():
    with pytest.raises(ValueError):
        i18n.set_language("xx")


def test_cycle_language_wraps_around():
    assert i18n.get_language() == "en"
    assert i18n.cycle_language() == "tr"
    assert i18n.cycle_language() == "en"


def test_t_formats_keyword_arguments():
    assert i18n.t("moves_label", count=3) == "Moves: 3"


def test_t_count_picks_singular_and_plural_in_english():
    assert i18n.t_count("moves_count", 1) == "1 move"
    assert i18n.t_count("moves_count", 2) == "2 moves"
    assert i18n.t_count("moves_count", 0) == "0 moves"


FONTS = [settings.FONT_REGULAR, settings.FONT_BOLD]


def _literal_text(template: str) -> str:
    """A template's text without its {placeholders} ("{{" stays a "{")."""
    return "".join(
        literal
        for literal, _, _, _ in string.Formatter().parse(prompt_text.strip(template))
    )


@pytest.mark.parametrize("font", FONTS)
@pytest.mark.parametrize("lang", i18n.LANGUAGES)
def test_every_character_of_every_string_has_a_glyph_in_the_bundled_fonts(lang, font):
    """A character the font lacks draws as nothing (the "∞" of the level title
    did): every string of every language must be drawable in every font."""
    strings = [i18n.LANGUAGE_NAMES[lang], *i18n._STRINGS[lang].values()]
    text = "".join(_literal_text(s) for s in strings)
    assert missing_glyphs(font, text) == []


def test_the_glyph_check_catches_a_character_the_font_lacks():
    assert missing_glyphs(settings.FONT_REGULAR, "ok ∞") == ["∞"]


def test_the_level_title_shows_no_total():
    assert i18n.t("level_title", index=1, name="3 Disks") == "Level 1: 3 Disks"
    i18n.set_language("tr")
    assert i18n.t("level_title", index=1, name="3 Disks") == "Bölüm 1: 3 Disks"


@pytest.mark.parametrize("font", FONTS)
def test_every_character_of_the_credits_page_has_a_glyph_in_the_bundled_fonts(font):
    """The credits rows (names of authors and packs, from SOURCES.yaml) are drawn
    in the same fonts: a character they lack would draw as nothing."""
    text = "".join(row for _, rows in credits_data.SECTIONS for row in rows)
    assert missing_glyphs(font, text) == []
