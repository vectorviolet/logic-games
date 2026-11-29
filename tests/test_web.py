"""The browser build (issue #3, ADR 0001): where saves live, what the hub does on Esc,
and the notices (the engine's bottom-center slot). A fake `platform.window` stands in for the page
(the `browser` fixture in conftest.py)."""

import asyncio

import pygame
import pytest
from pygamine import SaveStore, web
from pygamine.app.mode_label import ModeLabel
from pygamine.app.notice import Notice, PillStyle, wrap_text
from pygamine.util.localization import localization

import browser_storage
import i18n
import progress
from game import Game


def _block_storage(window):
    def refuse(key, value):
        raise OSError("blocked")

    window.localStorage.setItem = refuse


def test_is_web_follows_the_platform(browser, monkeypatch):
    assert web.is_web()
    monkeypatch.setattr("sys.platform", "win32")
    assert not web.is_web()


def test_progress_is_kept_in_local_storage_on_the_web(browser, tmp_path):
    store = progress.Progress()
    store.record_solve("classic", "pour", 0, 4, 10)
    assert store.unlocked_count("classic", "pour", 10) == 2
    assert list(browser.localStorage.items) == ["pygamine:saves/logic-games-save.json"]
    assert not (tmp_path / "saves").exists()
    # a second Progress (the next screen) sees the same save
    assert progress.Progress().best_moves("classic", "pour", 0) == 4


def test_progress_defaults_to_the_cwd_saves_folder_from_source(tmp_path):
    progress.Progress().record_solve("classic", "pour", 0, 4, 10)
    assert (tmp_path / "saves" / "save.json").is_file()


def test_progress_defaults_to_the_user_data_folder_when_packaged(tmp_path, monkeypatch):
    user_saves = tmp_path / "user" / "saves"
    asked = []

    def packaged(game, sub):
        asked.append((game, sub))
        return user_saves

    monkeypatch.setattr(progress, "packaged_data_dir", packaged)
    progress.Progress().record_solve("classic", "pour", 0, 4, 10)
    assert asked == [("logic-games", "saves")]
    assert (user_saves / "save.json").is_file()
    assert not (tmp_path / "saves").exists()


def test_an_explicit_store_is_used_as_given(tmp_path):
    store = SaveStore("save", directory=tmp_path / "mine")
    progress.Progress(store).record_solve("classic", "pour", 0, 4, 10)
    assert (tmp_path / "mine" / "save.json").is_file()
    assert not (tmp_path / "saves").exists()


class _Stop(Exception):
    pass


def _run_first_frame(game, monkeypatch):
    """Runs the real web loop (`run_async`) up to the first `update()`, which is
    after the engine has shown its first-frame notice."""

    def stop(self):
        raise _Stop

    with monkeypatch.context() as patch:  # only this patch is undone afterwards
        patch.setattr(Game, "update", stop)
        with pytest.raises(_Stop):
            asyncio.run(game.run_async())


def _engine_text(key):
    return localization.tr(key)


def test_the_web_game_skips_the_splash_and_says_private_windows_dont_keep_progress(
    browser, monkeypatch
):
    game = Game()
    assert game.splash is None
    _run_first_frame(game, monkeypatch)
    assert game.notice.text == (
        "Progress is saved in this browser. Private windows don't keep it."
    )


def test_the_private_window_notice_is_turkish_too(browser, monkeypatch):
    i18n.set_language("tr")
    game = Game()
    _run_first_frame(game, monkeypatch)
    assert game.notice.text == (
        "İlerleme bu tarayıcıya kaydedilir. Gizli pencereler bunu saklamaz."
    )


def test_the_desktop_game_has_the_splash():
    assert Game().splash is not None


def test_every_engine_text_follows_the_game_language():
    game = Game()
    for key in (*Notice.TEXT_KEYS, *ModeLabel.TEXT_KEYS):
        english = _engine_text(key)
        i18n.set_language("tr")
        game.update()
        assert _engine_text(key) != english
        i18n.set_language("en")
        game.update()
        assert _engine_text(key) == english


def test_the_window_mode_label_is_turkish():
    game = Game()
    i18n.set_language("tr")
    game.update()
    assert dict(zip(ModeLabel.TEXT_KEYS, map(_engine_text, ModeLabel.TEXT_KEYS))) == {
        "window_mode.fullscreen": "Tam ekran",
        "window_mode.windowed": "Pencereli",
        "window_mode.borderless": "Çerçevesiz",
    }


def test_blocked_storage_shows_the_game_notice_not_the_private_window_one(
    browser, monkeypatch
):
    _block_storage(browser)
    assert not browser_storage.storage_available()
    game = Game()
    assert game.notice.text == i18n.t("storage_unavailable")
    _run_first_frame(game, monkeypatch)  # the engine's own first-frame notice is off
    assert game.notice.text == i18n.t("storage_unavailable")
    assert game.notice_slot.owner is game.notice


@pytest.fixture
def clock(monkeypatch):
    """pygame's millisecond clock, set by the test."""
    now = {"ms": 1000}
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: now["ms"])
    return now


def test_the_storage_notice_follows_the_language_while_it_is_showing(browser, clock):
    _block_storage(browser)
    game = Game()
    english = game.notice.text
    clock["ms"] += 1000
    i18n.set_language("tr")
    game.update()
    assert game.notice.text == i18n.t("storage_unavailable") != english
    assert game.notice.opacity() == 255


def test_a_language_change_does_not_bring_back_a_faded_storage_notice(browser, clock):
    _block_storage(browser)
    game = Game()
    clock["ms"] += 7000  # held 6 s, faded 0.5 s
    assert game.notice.opacity() == 0
    i18n.set_language("tr")
    game.update()
    assert game.notice.opacity() == 0


def test_a_language_change_does_not_replace_another_notice(browser, clock):
    _block_storage(browser)
    game = Game()
    clock["ms"] += 1000
    game.mode_label.show("fullscreen")
    shown = game.notice_slot.text
    i18n.set_language("tr")
    game.update()
    assert game.notice_slot.text == shown
    assert game.notice_slot.owner is game.mode_label


def test_the_private_window_notice_follows_the_language_while_it_is_showing(
    browser, clock, monkeypatch
):
    game = Game()
    _run_first_frame(game, monkeypatch)
    english = game.notice.text
    clock["ms"] += 1000
    i18n.set_language("tr")
    game.update()
    assert game.notice.text == _engine_text("notice.private_window") != english
    assert game.notice.opacity() == 255


def test_a_faded_private_window_notice_is_not_shown_again_on_a_language_change(
    browser, clock, monkeypatch
):
    game = Game()
    _run_first_frame(game, monkeypatch)
    clock["ms"] += 7000
    i18n.set_language("tr")
    game.update()
    assert game.notice.opacity() == 0


def test_the_storage_warning_comes_back_every_60_seconds_on_a_menu(browser, clock):
    _block_storage(browser)
    game = Game()
    clock["ms"] += 59_999
    game.update()
    assert game.notice.opacity() == 0  # not within 60 s
    clock["ms"] += 1
    game.update()
    assert game.notice.opacity() == 255  # again, with the default 6 s hold
    clock["ms"] += 6_500
    assert game.notice.opacity() == 0
    clock["ms"] += 53_499
    game.update()
    assert game.notice.opacity() == 0
    clock["ms"] += 1
    game.update()
    assert game.notice.opacity() == 255


def test_the_storage_warning_waits_while_a_puzzle_is_open(browser, clock):
    _block_storage(browser)
    game = Game()
    game._choose_game("hanoi")
    clock["ms"] += 61_000
    game.update()
    assert game.notice.opacity() == 0
    game._return_to_hub()
    game.update()
    assert game.notice.opacity() == 255


def test_the_storage_warning_stops_once_storage_works(browser, clock):
    _block_storage(browser)
    game = Game()
    del (
        browser.localStorage.setItem
    )  # the instance's refusing override: storage works again
    clock["ms"] += 61_000
    game.update()
    assert game.notice.opacity() == 0
    clock["ms"] += 61_000
    game.update()
    assert game.notice.opacity() == 0


def test_the_storage_notice_fits_the_notice_pill_in_both_languages():
    """The pill wraps to two lines and cuts the rest off with an ellipsis."""
    style = PillStyle()
    font = pygame.font.Font(None, style.font_size)
    width = style.max_width - 2 * style.padding[0]
    for language in i18n.LANGUAGES:
        i18n.set_language(language)
        text = i18n.t("storage_unavailable")
        lines = wrap_text(font, text, width, style.max_lines)
        assert " ".join(lines) == text, language


def test_escape_on_the_hub_quits_on_desktop(monkeypatch):
    game = Game()
    quits = []
    monkeypatch.setattr(Game, "exit", lambda self: quits.append(1))
    game.on_exit_request()
    assert quits == [1]


def test_escape_on_the_hub_does_nothing_on_the_web(browser, monkeypatch):
    game = Game()
    quits = []
    monkeypatch.setattr(Game, "exit", lambda self: quits.append(1))
    game.on_exit_request()
    assert quits == []
    assert game.state == Game.STATE_HUB


def test_escape_still_goes_back_a_step_on_the_web(browser):
    game = Game()
    game._choose_game("water_jug")
    game.on_exit_request()
    assert game.state == Game.STATE_HUB


def _drawn_texts(screen):
    """Every text the screen renders with its small font in one draw()."""
    drawn = []
    real = screen.font_small

    class Spy:
        def render(self, text, *args, **kwargs):  # noqa: PLR6301 -- a stand-in for Font
            drawn.append(text)
            return real.render(text, *args, **kwargs)

        def __getattr__(self, name):
            return getattr(real, name)

    screen.font_small = Spy()
    screen.draw(pygame.Surface((1280, 720)), (0, 0))
    return drawn


def test_the_hub_shows_the_quit_hint_on_desktop_only(browser, monkeypatch):
    hub = Game().hub_screen
    assert i18n.t("esc_quit") not in _drawn_texts(hub)
    monkeypatch.setattr("sys.platform", "win32")
    assert i18n.t("esc_quit") in _drawn_texts(hub)


def test_a_screen_with_a_back_target_shows_the_back_hint_on_the_web_too(browser):
    assert i18n.t("esc_back") in _drawn_texts(Game().target_screen)
