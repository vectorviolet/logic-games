"""The puzzles were renamed because Rush Hour, Mastermind and Sokoban are
trademarks: none of them may appear in anything a player or a reader of the
README sees, in any language."""

from pathlib import Path

import pytest

import i18n

FORBIDDEN = ("rush hour", "mastermind", "sokoban")
ROOT = Path(__file__).resolve().parent.parent


def _contains_forbidden(text: str) -> bool:
    lowered = text.lower()
    return any(name in lowered for name in FORBIDDEN)


@pytest.mark.parametrize("language", i18n.LANGUAGES)
def test_no_player_visible_string_uses_a_trademarked_name(language):
    offenders = [
        key
        for key, text in i18n._STRINGS[language].items()
        if _contains_forbidden(text)
    ]
    assert offenders == []


def test_the_readme_does_not_use_a_trademarked_name():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    offenders = [line for line in readme.splitlines() if _contains_forbidden(line)]
    assert offenders == []
