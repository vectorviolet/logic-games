import string

import pytest

import i18n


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
