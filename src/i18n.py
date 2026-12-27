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

import logging

logger = logging.getLogger(__name__)

LANGUAGES: tuple[str, ...] = ("en", "tr")
LANGUAGE_NAMES: dict[str, str] = {"en": "English", "tr": "Türkçe"}

_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "Logic Games",
        "hub_subtitle": "Choose a game",
        "hub_water_jug_name": "Water Jug Puzzle",
        "hub_water_jug_desc": "Pour, fill, and drain jugs of different sizes to hit a target amount.",
        "hub_hanoi_name": "Tower of Hanoi",
        "hub_hanoi_desc": "Move a stack of disks to the last peg, one at a time, never big onto small.",
        "water_jug_title": "Water Jug Puzzle",
        "hanoi_disk_count_name": "{count} Disks",
        "goal_hanoi": "Goal: move every disk to the last peg  •  optimal: {optimal} moves",
        "hint_hanoi": "[[mouse_left]] Drag a disk onto another peg -- never a bigger disk onto a smaller one  •  [[r]] reset  •  [[esc]] menu",
        "hub_traffic_jam_name": "Traffic Jam",
        "hub_traffic_jam_desc": "Slide cars and trucks out of the way to drive the red car through the exit.",
        "traffic_jam_vehicle_count_name": "{count} Vehicles",
        "goal_traffic_jam": "Goal: drive the red car through the exit on the right",
        "hint_traffic_jam": "[[mouse_left]] Drag a vehicle along its row or column to slide it  •  [[r]] reset  •  [[esc]] menu",
        "hub_code_breaker_name": "Code Breaker",
        "hub_code_breaker_desc": "Guess the secret color code from black-and-white peg feedback.",
        "code_breaker_level_name": "{length}-Peg, {colors}-Color",
        "goal_code_breaker": "Goal: crack the secret {length}-peg, {colors}-color code",
        "hint_code_breaker": "[[mouse_left]] Drag a color onto a slot to guess -- black peg = right color & spot, "
        "white peg = right color, wrong spot  •  [[r]] reset  •  [[esc]] menu",
        "hub_box_pusher_name": "Box Pusher",
        "hub_box_pusher_desc": "Push boxes onto their targets, one careful step at a time.",
        "box_pusher_box_count_name": "{count} Boxes",
        "goal_box_pusher": "Goal: push every box onto its target",
        "hint_box_pusher": "[[w]][[a]][[s]][[d]] to move, walk into a box to push it  •  [[mouse_left]] click an adjacent cell to step  "
        "•  [[r]] reset  •  [[esc]] menu",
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
        "esc_back": "[[esc]] to go back",
        "esc_quit": "[[esc]] to quit",
        "storage_unavailable": "Your browser blocks site storage, so progress is lost when you close or reload this page.",
        "menu_button": "< Menu",
        "credits_button": "Credits",
        "credits_title": "Credits",
        "back_button": "Back",
        "settings_button": "Settings",
        "settings_title": "Settings",
        "logs_button": "Logs",
        "credits_section_game": "Developer",
        "credits_section_sounds": "Sounds",
        "credits_section_art": "Art",
        "credits_section_fonts": "Fonts",
        "credits_section_engine": "Built with",
        "prev_button": "< Prev",
        "reset_button": "Reset",
        "next_button": "Next >",
        "restart_button": "Restart",
        "next_level_button": "Next Level",
        "level_title": "Level {index}: {name}",
        "moves_label": "Moves: {count}",
        "hint_pour_only": "[[mouse_left]] Drag a jug onto another to pour  •  [[r]] reset  •  [[esc]] menu",
        "hint_fill_drain": "[[mouse_left]] Drag a jug onto another to pour, the faucet to fill, or the drain to empty  "
        "•  [[r]] reset  •  [[esc]] menu",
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
        "tutorial_step_progress": "Step {index}/{total}  •  [[mouse_left]] click to continue  •  [[esc]] skips",
        "water_jug_tutorial_pour": "[[mouse_left]] Drag a jug with water onto another jug to pour between them.",
        "water_jug_tutorial_goal": "Reach the goal shown here to solve the level.",
        "water_jug_tutorial_fill_drain": "You can also [[mouse_left]] drag a jug onto the faucet to fill it, or the drain to "
        "empty it.",
        "hanoi_tutorial_drag": "[[mouse_left]] Drag the top disk of a peg onto another peg.",
        "hanoi_tutorial_goal": "Move every disk here, one at a time -- never a bigger disk onto a smaller one.",
        "traffic_jam_tutorial_drag": "[[mouse_left]] Drag the red car left or right along its row.",
        "traffic_jam_tutorial_exit": "Drive it all the way through the exit on the right to win.",
        "code_breaker_tutorial_drag": "[[mouse_left]] Drag a color onto a slot to place your guess.",
        "code_breaker_tutorial_feedback": "Once a guess is complete: black peg = right color & spot, "
        "white peg = right color, wrong spot.",
        "box_pusher_tutorial_move": "Use [[w]][[a]][[s]][[d]] to move -- walk into a box to push it.",
        "box_pusher_tutorial_goal": "Push every box onto a target cell like this one to win.",
    },
    "tr": {
        "app_title": "Mantık Oyunları",
        "hub_subtitle": "Bir oyun seçin",
        "hub_water_jug_name": "Su Testisi Bulmacası",
        "hub_water_jug_desc": "Hedeflenen miktara ulaşmak için farklı boyutlardaki testileri doldurun ve boşaltın.",
        "hub_hanoi_name": "Hanoi Kuleleri",
        "hub_hanoi_desc": "Bir disk yığınını, büyüğünü küçüğün üstüne koymadan, tek tek son çubuğa taşıyın.",
        "water_jug_title": "Su Testisi Bulmacası",
        "hanoi_disk_count_name": "{count} Disk",
        "goal_hanoi": "Hedef: tüm diskleri son çubuğa taşıyın  •  en iyi: {optimal} hamle",
        "hint_hanoi": "[[mouse_left]] Bir diski başka bir çubuğa sürükleyin -- büyük diski asla küçüğün üstüne koymayın  "
        "•  [[r]] sıfırla  •  [[esc]] menü",
        "hub_traffic_jam_name": "Trafik Sıkışıklığı",
        "hub_traffic_jam_desc": "Kırmızı arabayı çıkışa sürmek için diğer araçları yoldan çekin.",
        "traffic_jam_vehicle_count_name": "{count} Araç",
        "goal_traffic_jam": "Hedef: kırmızı arabayı sağdaki çıkışa sürün",
        "hint_traffic_jam": "[[mouse_left]] Bir aracı satırı veya sütunu boyunca sürükleyin  •  [[r]] sıfırla  •  [[esc]] menü",
        "hub_code_breaker_name": "Şifre Kırıcı",
        "hub_code_breaker_desc": "Siyah-beyaz boncuk geri bildirimlerinden gizli renk kodunu bulun.",
        "code_breaker_level_name": "{length} Hane, {colors} Renk",
        "goal_code_breaker": "Hedef: gizli {length} haneli, {colors} renkli kodu bulun",
        "hint_code_breaker": "[[mouse_left]] Bir rengi bir yuvaya sürükleyerek tahmin edin -- siyah boncuk = doğru renk ve konum, "
        "beyaz boncuk = doğru renk, yanlış konum  •  [[r]] sıfırla  •  [[esc]] menü",
        "hub_box_pusher_name": "Kutu İtici",
        "hub_box_pusher_desc": "Kutuları tek tek dikkatlice hedeflerine itin.",
        "box_pusher_box_count_name": "{count} Kutu",
        "goal_box_pusher": "Hedef: her kutuyu kendi hedefine itin",
        "hint_box_pusher": "Hareket için [[w]][[a]][[s]][[d]], bir kutuya doğru yürüyerek onu itin  •  bitişik bir hücreye "
        "[[mouse_left]] tıklayarak adım atın  •  [[r]] sıfırla  •  [[esc]] menü",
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
        "esc_back": "Geri dönmek için [[esc]]",
        "esc_quit": "Çıkmak için [[esc]]",
        "storage_unavailable": "Tarayıcınız site depolamasını engelliyor; sayfayı kapatınca veya yenileyince ilerlemeniz kaybolur.",
        "menu_button": "< Menü",
        "credits_button": "Emeği Geçenler",
        "credits_title": "Emeği Geçenler",
        "back_button": "Geri",
        "settings_button": "Ayarlar",
        "settings_title": "Ayarlar",
        "logs_button": "Günlükler",
        "credits_section_game": "Geliştirici",
        "credits_section_sounds": "Sesler",
        "credits_section_art": "Görseller",
        "credits_section_fonts": "Yazı Tipleri",
        "credits_section_engine": "Yapım Araçları",
        "prev_button": "< Önceki",
        "reset_button": "Sıfırla",
        "next_button": "Sonraki >",
        "restart_button": "Yeniden Başlat",
        "next_level_button": "Sonraki Bölüm",
        "level_title": "Bölüm {index}: {name}",
        "moves_label": "Hamle: {count}",
        "hint_pour_only": "[[mouse_left]] Aktarmak için bir testiyi diğerine sürükleyin  •  [[r]] sıfırla  •  [[esc]] menü",
        "hint_fill_drain": "[[mouse_left]] Aktarmak için bir testiyi diğerine, doldurmak için musluğa, boşaltmak için gidere "
        "sürükleyin  •  [[r]] sıfırla  •  [[esc]] menü",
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
        "tutorial_step_progress": "Adım {index}/{total}  •  [[mouse_left]] devam etmek için tıklayın  •  [[esc]] atlar",
        "water_jug_tutorial_pour": "[[mouse_left]] Su dolu bir testiyi başka bir testinin üzerine sürükleyerek aktarın.",
        "water_jug_tutorial_goal": "Bölümü çözmek için burada gösterilen hedefe ulaşın.",
        "water_jug_tutorial_fill_drain": "Ayrıca bir testiyi doldurmak için musluğa, boşaltmak için gidere de "
        "[[mouse_left]] sürükleyebilirsiniz.",
        "hanoi_tutorial_drag": "[[mouse_left]] Bir çubuğun en üstteki diskini başka bir çubuğun üzerine sürükleyin.",
        "hanoi_tutorial_goal": "Tüm diskleri buraya, tek tek taşıyın -- büyük diski asla küçüğün üstüne koymayın.",
        "traffic_jam_tutorial_drag": "[[mouse_left]] Kırmızı arabayı satırı boyunca sola veya sağa sürükleyin.",
        "traffic_jam_tutorial_exit": "Kazanmak için onu sağdaki çıkıştan tamamen dışarı sürün.",
        "code_breaker_tutorial_drag": "[[mouse_left]] Tahmininizi oluşturmak için bir rengi bir yuvaya sürükleyin.",
        "code_breaker_tutorial_feedback": "Bir tahmin tamamlandığında: siyah boncuk = doğru renk ve konum, "
        "beyaz boncuk = doğru renk, yanlış konum.",
        "box_pusher_tutorial_move": "Hareket için [[w]][[a]][[s]][[d]] kullanın -- bir kutuya doğru yürüyerek onu itin.",
        "box_pusher_tutorial_goal": "Kazanmak için her kutuyu bunun gibi bir hedef hücreye itin.",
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
    logger.info("Language changed to %s", _current)
    return _current


def t(key: str, **kwargs) -> str:
    template = _STRINGS[_current][key]
    return template.format(**kwargs) if kwargs else template


def t_count(key_base: str, count: int, **kwargs) -> str:
    suffix = "_one" if count == 1 else "_other"
    return t(f"{key_base}{suffix}", count=count, **kwargs)
