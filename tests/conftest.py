"""Shared pytest setup for the water-jug-puzzle test suite.

Run from the repo root (`uv run pytest`, matching how __main__.py assumes
cwd == repo root).
"""

import os

# Dummy SDL drivers so pygame can run headless (e.g. in CI) without opening a
# real window or probing for a sound device. Must be set before pygame is
# imported anywhere.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

pygame.init()
# Jug._render_body() uses SRCALPHA surfaces + font rendering, both of which
# need a display surface to exist first.
pygame.display.set_mode((1, 1))

import i18n
import progress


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
