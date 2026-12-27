"""The session logs (#48): the entry points start them, the SETTINGS page opens their
folder, and puzzles, saves and the language leave a line in them. The log files and the
crash box are pygamine's (`pygamine.app.logs`), tested there."""

import logging
import os
import runpy
from pathlib import Path

import pygame
import pytest
from pygamine import game_version
from pygamine.app import logs
from pygamine.app.notice import CRASH_NOTICE_KEY, CRASH_NOTICE_NO_BUTTON_KEY
from pygamine.util.localization import localization

import i18n
import progress
import settings
from choice_screen import CREDITS_BUTTON, SETTINGS_BUTTON
from cursors import HAND
from game import Game
from hanoi_board import HanoiBoard
from settings_screen import BACK_BUTTON, LOGS_BUTTON

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def folder(monkeypatch):
    """A platform with a logs folder, with opening it replaced by a counter."""
    opened = []
    monkeypatch.setattr(logs, "can_open_logs_folder", lambda: True)
    monkeypatch.setattr(logs, "open_logs_folder", lambda: opened.append(True))
    return opened


def click(game, rect):
    game.mouse.position = rect.center
    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))


def test_settings_then_logs_opens_the_folder_and_back_returns(folder):
    game = Game()
    click(game, SETTINGS_BUTTON)
    assert game.state == Game.STATE_SETTINGS
    game.mouse.position = LOGS_BUTTON.center
    assert game._cursor_state() == HAND

    click(game, LOGS_BUTTON)
    assert folder == [True]
    assert game.state == Game.STATE_SETTINGS

    click(game, BACK_BUTTON)
    assert game.state == Game.STATE_HUB


def test_escape_on_settings_goes_back_to_the_hub(folder, monkeypatch):
    game = Game()
    quits = []
    monkeypatch.setattr(Game, "exit", lambda self: quits.append(True))
    click(game, SETTINGS_BUTTON)
    game.on_exit_request()
    assert game.state == Game.STATE_HUB
    assert quits == []


def test_without_a_logs_folder_the_hub_has_no_settings_button(monkeypatch):
    monkeypatch.setattr(logs, "can_open_logs_folder", lambda: False)
    game = Game()
    click(game, SETTINGS_BUTTON)
    assert game.state == Game.STATE_HUB
    assert game._cursor_state() != HAND
    names = [obj.name for obj in game.hub_screen.debug_objects()]
    assert "settings button" not in names


def test_the_web_hub_has_no_settings_button(browser):
    assert Game().hub_screen.on_settings is None


def test_the_settings_button_is_clear_of_the_cards_and_the_other_corners(folder):
    game = Game()
    others = [card.rect for card in game.hub_screen._cards]
    others += [CREDITS_BUTTON, game.hub_screen._language_toggle.rect]
    assert SETTINGS_BUTTON.collidelist(others) == -1
    assert pygame.Rect(0, 0, 1280, 720).contains(SETTINGS_BUTTON)


@pytest.mark.parametrize("language", i18n.LANGUAGES)
def test_the_crash_notice_names_the_buttons_that_lead_to_the_logs(language):
    Game()
    i18n.set_language(language)
    Game._sync_engine_language()
    path = f"{i18n.t('settings_button')} > {i18n.t('logs_button')}"
    assert localization.tr(CRASH_NOTICE_KEY).endswith(f": {path}")
    assert ">" not in localization.tr(CRASH_NOTICE_NO_BUTTON_KEY)


def test_puzzles_saves_and_the_language_are_logged(caplog):
    game = Game()
    with caplog.at_level(logging.INFO):
        game._choose_game("hanoi")
        puzzle = game.puzzle
        assert isinstance(puzzle, HanoiBoard)
        puzzle.moves = 7
        puzzle._record_win()
        puzzle.progress.mark_tutorial_seen("hanoi")
        game.on_exit_request()
        i18n.cycle_language()
    ours = [r.getMessage() for r in caplog.records if r.name != "pygamine.app.logs"]
    mechanic = puzzle.mechanic_key
    assert ours == [
        f"Level 1 started: hanoi/{mechanic}",
        f"Level 1 solved: hanoi/{mechanic}, 7 moves",
        f"Saving progress: hanoi:{mechanic} level 1 solved",
        "Saving progress: hanoi tutorial seen",
        f"Puzzle closed: hanoi/{mechanic}",
        "Language changed to tr",
    ]


def test_the_desktop_entry_point_starts_the_log_and_guards_the_game(monkeypatch):
    calls = []
    monkeypatch.setattr(logs, "setup", lambda *args: calls.append(("setup", args)))
    monkeypatch.setattr(
        logs, "run_guarded", lambda main: calls.append(("guarded", main.__name__))
    )
    monkeypatch.chdir(ROOT)  # the entry point changes the cwd; this restores it
    runpy.run_path(str(ROOT / "__main__.py"), run_name="__main__")
    assert calls == [
        ("setup", (settings.GAME_FOLDER, game_version())),
        ("guarded", "main"),
    ]


def test_the_web_entry_point_starts_the_log_before_the_game(monkeypatch):
    calls = []

    async def run_async(self):
        calls.append("run")

    monkeypatch.setattr(logs, "setup", lambda game, version: calls.append(game))
    monkeypatch.setattr(Game, "run_async", run_async)
    # in the bundle the script sits at the root; here it would chdir into web/
    monkeypatch.setattr(os, "chdir", lambda path: None)
    runpy.run_path(str(ROOT / "web" / "main.py"), run_name="__main__")
    assert calls == [settings.GAME_FOLDER, "run"]


def test_packaged_saves_and_logs_share_the_games_folder(monkeypatch):
    asked = []
    monkeypatch.setattr(
        progress, "packaged_data_dir", lambda game, sub: asked.append(game)
    )
    progress.default_store()
    assert asked == [settings.GAME_FOLDER]


@pytest.mark.parametrize(
    "has_button, key",
    [(True, CRASH_NOTICE_KEY), (False, CRASH_NOTICE_NO_BUTTON_KEY)],
)
def test_the_crash_notice_follows_the_language_while_it_is_showing(
    monkeypatch, has_button, key
):
    monkeypatch.setattr(logs, "previous_session_crashed", lambda: True)
    monkeypatch.setattr(logs, "can_open_logs_folder", lambda: has_button)
    game = Game()
    game.splash = None
    game._start()  # what run() does before its loop: it shows the notice
    assert game.notice.text == localization.table("en")[key]
    for language in ("tr", "en"):
        i18n.set_language(language)
        game.update()
        assert game.notice.text == localization.table(language)[key]
