"""Shared pytest setup for the logic-games test suite.

Run from the repo root (`uv run pytest`, matching how __main__.py assumes
cwd == repo root).
"""

import os
import platform
import sys
from types import SimpleNamespace

# Dummy SDL drivers so pygame can run headless (e.g. in CI) without opening a
# real window or probing for a sound device. Must be set before pygame is
# imported anywhere.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest
from pygamine import web as pygamine_web

pygame.init()
# Jug._render_body() uses SRCALPHA surfaces + font rendering, both of which
# need a display surface to exist first.
pygame.display.set_mode((1, 1))

import game_screen
import i18n
import progress


@pytest.fixture(autouse=True)
def _skip_tutorials_by_default(monkeypatch):
    """Every bundled game's tutorial (see tutorial.py) is a one-time
    overlay shown only the first time that game is ever opened -- but
    most tests construct a fresh board and drive it via handle_event()
    exactly like a real player would, and an active tutorial would
    silently swallow the very first click/keypress as "advance the
    tutorial" instead of performing whatever action that test actually
    means to simulate. Rather than touching every test file that
    constructs a board, this disables the tutorial by default across the
    whole suite -- tests/test_tutorial.py is the one place that restores
    the real GameScreen._build_tutorial_if_due (captured there before any
    test patches it) to test the feature itself."""
    monkeypatch.setattr(
        game_screen.GameScreen, "_build_tutorial_if_due", lambda self: None
    )


@pytest.fixture(autouse=True)
def _reset_language():
    """i18n's current language is module-level global state; a test that
    switches it (or a LanguageToggle click) must not leak into the next
    test, which otherwise runs in whatever language the previous one left
    behind."""
    yield
    i18n.set_language("en")


@pytest.fixture(autouse=True)
def _isolate_save_directory(tmp_path, monkeypatch):
    """Any Progress() built with no explicit store (the default a real
    PuzzleBoard uses) writes to saves/save.json relative to cwd -- redirect
    that to a fresh per-test tmp_path so tests never read or write the
    real save file, and never leak solved/unlocked state between tests."""
    monkeypatch.setattr(progress, "_DEFAULT_DIRECTORY", str(tmp_path / "saves"))


class FakeStorage:
    """The part of the browser's localStorage the game uses."""

    def __init__(self):
        self.items: dict[str, str] = {}

    def getItem(self, key):  # noqa: N802
        return self.items.get(key)

    def setItem(self, key, value):  # noqa: N802
        self.items[key] = value

    def removeItem(self, key):  # noqa: N802
        self.items.pop(key, None)


class FakeDocument:
    """The part of the page's `document` the engine and the game use."""

    fullscreenElement = None
    hidden = False

    def hasFocus(self):  # noqa: N802, PLR6301 -- the page's method name
        return True


class FakeWindow(SimpleNamespace):
    """pygbag's `platform.window`. `eval` stands in for the engine's page
    scripts, which only create the state the engine polls."""

    def eval(self, script):
        if "pygamineFullscreen" in script and not hasattr(self, "pygamineFullscreen"):
            self.pygamineFullscreen = SimpleNamespace(failed=False, changed=False)
            self.pygamineSetFullscreen = lambda on: None
        if "pygamineFocus" in script and not hasattr(self, "pygamineFocus"):
            self.pygamineFocus = SimpleNamespace(lost=False)


@pytest.fixture
def browser(monkeypatch):
    """The page (`platform.window`), with the process pretending to run in it.
    The engine's private-window notice is shown once per page load; every test
    is a new page load."""
    window = FakeWindow(localStorage=FakeStorage(), document=FakeDocument())
    monkeypatch.setattr(platform, "window", window, raising=False)
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.setattr(pygamine_web, "private_window_notice_shown", lambda: False)
    return window
