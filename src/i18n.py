"""Tiny in-memory translation table.

Every user-facing string in the game is looked up here by key, translated
fresh on every draw() call -- nothing bakes a rendered string in at
construction time -- so switching the current language takes effect
immediately, mid-screen or mid-level, with no reload.

Add a language by adding a key to LANGUAGES and a matching dict below with
every key the "en" dict has (test_i18n.py's parity check enforces that both
the key set and the {placeholder} set of every template match across
languages).
"""

from __future__ import annotations

LANGUAGES: tuple[str, ...] = ("en", "tr")
LANGUAGE_NAMES: dict[str, str] = {"en": "English", "tr": "Türkçe"}

_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "Water Jug Puzzle",
        "choose_target_subtitle": "Choose a target mode",
        "choose_mechanic_subtitle": "Choose how you can move water",
        "target_classic_name": "Free Target",
        "target_classic_desc": "Get a target number of liters into any single jug.",
        "target_exact_name": "Exact Split",
        "target_exact_desc": "Match an exact amount in every jug at the same time.",
        "mechanic_pour_name": "Pour Only",
        "mechanic_pour_desc": "Only pour between jugs -- the classic pencil-and-paper puzzle.",
        "mechanic_fill_drain_name": "Faucet & Drain",
        "mechanic_fill_drain_desc": "Also fill a jug from the faucet or empty it down the drain.",
        "esc_back": "Esc to go back",
        "esc_quit": "Esc to quit",
        "menu_button": "< Menu",
        "prev_button": "< Prev",
        "reset_button": "Reset",
        "next_button": "Next >",
        "restart_button": "Restart",
        "next_level_button": "Next Level",
        "level_title": "Level {index}/{total}: {name}",
        "moves_label": "Moves: {count}",
        "hint_pour_only": "Drag a jug onto another to pour  •  R reset  •  Esc menu",
        "hint_fill_drain": "Drag a jug onto another to pour, the faucet to fill, or the drain to empty  "
                            "•  R reset  •  Esc menu",
        "solved_title": "Solved!",
        "moves_count_one": "{count} move",
        "moves_count_other": "{count} moves",
        "faucet_label": "Faucet",
        "drain_label": "Drain",
        "goal_classic": "Goal: get {target} L in any jug",
        "goal_exact": "Goal: get exactly {targets} L (in that jug order)",
        "new_best_label": "New best!",
        "best_moves_one": "Best: {count} move",
        "best_moves_other": "Best: {count} moves",
        "unlock_hint": "Solve this level to unlock the next one",
    },
    "tr": {
        "app_title": "Su Testisi Bulmacası",
        "choose_target_subtitle": "Bir hedef modu seçin",
        "choose_mechanic_subtitle": "Suyu nasıl taşıyacağınızı seçin",
        "target_classic_name": "Serbest Hedef",
        "target_classic_desc": "Herhangi bir testiye hedeflenen litre miktarını doldurun.",
        "target_exact_name": "Tam Dağılım",
        "target_exact_desc": "Aynı anda tüm testilerde istenen miktarı tam olarak elde edin.",
        "mechanic_pour_name": "Sadece Aktarma",
        "mechanic_pour_desc": "Su yalnızca testiler arasında aktarılır -- klasik kağıt kalem bulmacası.",
        "mechanic_fill_drain_name": "Musluk ve Gider",
        "mechanic_fill_drain_desc": "Ayrıca bir testiyi musluktan doldurabilir veya giderden boşaltabilirsiniz.",
        "esc_back": "Geri dönmek için Esc",
        "esc_quit": "Çıkmak için Esc",
        "menu_button": "< Menü",
        "prev_button": "< Önceki",
        "reset_button": "Sıfırla",
        "next_button": "Sonraki >",
        "restart_button": "Yeniden Başlat",
        "next_level_button": "Sonraki Bölüm",
        "level_title": "Bölüm {index}/{total}: {name}",
        "moves_label": "Hamle: {count}",
        "hint_pour_only": "Aktarmak için bir testiyi diğerine sürükleyin  •  R sıfırla  •  Esc menü",
        "hint_fill_drain": "Aktarmak için bir testiyi diğerine, doldurmak için musluğa, boşaltmak için gidere "
                            "sürükleyin  •  R sıfırla  •  Esc menü",
        "solved_title": "Çözüldü!",
        "moves_count_one": "{count} hamle",
        "moves_count_other": "{count} hamle",
        "faucet_label": "Musluk",
        "drain_label": "Gider",
        "goal_classic": "Hedef: herhangi bir testide {target} L elde edin",
        "goal_exact": "Hedef: sırasıyla tam olarak {targets} L elde edin",
        "new_best_label": "Yeni rekor!",
        "best_moves_one": "Rekor: {count} hamle",
        "best_moves_other": "Rekor: {count} hamle",
        "unlock_hint": "Sonrakini açmak için bu bölümü çözün",
    },
}

_current = "en"


def set_language(code: str) -> None:
    global _current
    if code not in _STRINGS:
        raise ValueError(f"Unknown language: {code!r}")
    _current = code


def get_language() -> str:
    return _current


def cycle_language() -> str:
    """Switch to the next language in LANGUAGES (wrapping around) and
    return its code."""
    index = LANGUAGES.index(_current)
    set_language(LANGUAGES[(index + 1) % len(LANGUAGES)])
    return _current


def t(key: str, **kwargs) -> str:
    template = _STRINGS[_current][key]
    return template.format(**kwargs) if kwargs else template


def t_count(key_base: str, count: int, **kwargs) -> str:
    suffix = "_one" if count == 1 else "_other"
    return t(f"{key_base}{suffix}", count=count, **kwargs)
