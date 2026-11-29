"""Headless boot check -- catches asset/wiring mistakes that only surface
once Game() is actually built, plus anything on the real startup path
(splash, run(), the hand-off into the main loop) that unit tests never
reach. Run locally with:

    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy uv run python scripts/smoke_test.py

Requires cwd = repo root (matches how __main__.py and CI both invoke it).
"""

import sys

sys.path.insert(0, "src")
sys.path.insert(0, "src/pygamine")


def boot_game() -> None:
    from game import Game

    game = Game()
    game.update()
    game.draw()
    print(f"  Game() + one update/draw frame ({game.state}): OK")
    # The label reads its version (from source here, so `-dev`). That the builds bundle
    # pyproject.toml is checked by tests/test_version_label.py (the PyInstaller spec) and
    # tests/test_build_web.py (the web stage).
    assert game.version_label.enabled, "the menus' version label must be on"
    version = game.version_label.text
    assert version.startswith("v"), f"unexpected version label text {version!r}"
    print(f"  menu drawn with the version label ({version}): OK")


def run_game_briefly() -> None:
    # The path the step above never touches: the splash, any run() override
    # and the hand-off into the main loop (a crash there once shipped unseen
    # in a sibling game).
    from game import Game
    from pygamine.devtools.smoke import run_briefly

    frames = run_briefly(Game())
    print(f"  splash + {frames} main-loop frames via the real run(): OK")


def main() -> None:
    print("Booting Game()...")
    boot_game()
    print("Running the real run() -- splash and main loop -- briefly...")
    run_game_briefly()
    print("Smoke test passed.")


if __name__ == "__main__":
    main()
