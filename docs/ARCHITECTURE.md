# Architecture

A guided tour of how Logic Games is put together, for people reading or changing the code. It is
deliberately high level: the code and its docstrings have the details, and
[`docs/decisions/`](decisions/README.md) records why the bigger choices were made. For how to build
and check changes, see [CONTRIBUTING.md](../CONTRIBUTING.md). (`CLAUDE.md` is the short,
agent-facing list of rules.)

## Project layout

```
__main__.py            Entry point: puts src/ and src/pygamine/ on sys.path, runs Game
src/game.py            Game: the top-level class and the screen state machine
src/game_screen.py     GameScreen: the shared chrome of every puzzle (HUD, buttons, win overlay, progress)
src/*_board.py         One puzzle each: board.py (Water Jug), hanoi_board.py, traffic_jam_board.py, ...
src/*_generator.py     Level generators, src/*_solver.py: the searches that check them
src/choice_screen.py   The card picker used by the hub and the Water Jug wizard
src/credits_screen.py  The CREDITS page; its text is src/credits_data.py (generated)
src/settings_screen.py The SETTINGS page (Logs, Back); src/settings.py is the constants
src/menu_button.py     The look of the menus' buttons
src/debug_borders.py    F2/F1 debug view: each screen lists its named rects (`debug_objects()`), drawn with pygamine's look
src/cursors.py         The mouse cursor: the pointer, hand and grab states; each screen picks one (`cursor_state`), Game.update() sets it
src/i18n.py            Every player-visible string, English and Turkish
src/prompt_text.py     Text with inline key and mouse icons: `[[esc]]` tokens in i18n strings, drawn and wrapped
src/progress.py        Unlocked levels, best move counts, tutorials seen (a pygamine SaveStore)
src/pygamine/          Engine submodule (Application, SaveStore, VersionLabel, splash, web helpers)
assets/                Fonts, sounds, icon, engine strings (every file listed in assets/SOURCES.yaml)
scripts/               Smoke test, screenshots, level checks, credits, store and devlog generators, builds
tests/                 The app's own pytest suite
docs/                  Devlog, decision records, design art, store page text, screenshots
web/                   The browser build's entry point (the loading page is pygamine's)
packaging/             The Windows installer script and the icon
licenses/              License texts of the asset packs (the build adds pygamine's software licenses)
```

The game is built on [pygamine](https://github.com/vectorviolet/pygamine), the author's own engine
layer on top of pygame-ce, pinned as a git submodule in `src/pygamine/`. A change there affects the
other games that use it.

## Entry point and the Game class

`__main__.py` creates `Game()` and calls `run()`. `Game` (`src/game.py`) extends
`pygamine.Application`. It owns a small state machine, `STATE_HUB`, `STATE_TARGET`,
`STATE_MECHANIC`, `STATE_PLAY`, `STATE_CREDITS` and `STATE_SETTINGS`: each state is a screen object that gets the
events, the update and the draw call. The hub, the Water Jug wizard (target, then mechanic), the
credits page and the settings page are screens of their own; a puzzle is a `GameScreen` subclass created when the
player picks it. Esc steps back one screen; on the hub it quits on desktop and does nothing in the
browser.

The screens draw onto the application's fixed 1280x720 canvas (`settings.VIRTUAL_W/H`), which the
engine scales to the window and letterboxes. The menus also show pygamine's version label.

Both entry points start pygamine's session log (`pygamine.app.logs.setup()`) before the game is
imported; the desktop one also runs through `logs.run_guarded()` for the crash report. The hub
offers Settings only where there is a logs folder to open. Levels started and solved, closed puzzles,
saves and language changes are logged at INFO.

## The shared arcade shell

`GameScreen` (`src/game_screen.py`) is everything a puzzle has in common: the HUD (title, goal,
moves, hint), the Prev, Reset, Next and Menu buttons, level unlock and best-move tracking, the
particle bursts, the press-punch on buttons, the "Solved!" overlay and the one-time tutorial. A
puzzle subclass says what a level is and how to draw and drag it (`_setup_level_content`,
`_check_solved`, `_goal_text`, ...). `src/board.py` (Water Jug, with `classic_mode.py` and
`exact_mode.py` as its two target modes), `src/hanoi_board.py` and `src/traffic_jam_board.py` are the
examples to follow for a new one. Levels never run out: each puzzle has a few hand-picked levels
and a generator for the rest.

## Levels: generated, and solvable by construction

Water Jug and Traffic Jam levels are checked or built with breadth-first searches
(`solver.py`, `traffic_jam_solver.py`); Box Pusher's generator places the boxes on their targets and
searches backward with legal pulls (`box_pusher_solver.py`), so a generated board is solvable by
construction. Generation is deterministic in the level index, so "level 12" is always the same
puzzle. `scripts/solve_levels.py` and `scripts/verify_traffic_jam_levels.py` re-check the curated
levels; the README's puzzle sections describe each puzzle's difficulty curve.

## Text and localization

Every player-visible string is a key in `src/i18n.py` (`en` and `tr`), looked up with `i18n.t()` on
every draw, so the language toggle in the corner switches everything at once, mid-level included.
`tests/test_i18n.py` checks that both languages have the same keys and `{placeholders}` and that
every character has a glyph in the bundled fonts (a missing glyph draws as nothing). A string can hold
icon tokens such as `[[esc]]` or `[[mouse_left]]` (`src/prompt_text.py` draws them inline, at the font's
line height); each language places them where its grammar wants and the test checks that the tokens match. The few strings
pygamine itself shows (the F11 label, the browser notice) are in `assets/localization/`.

## Saves

`Progress` (`src/progress.py`) keeps the unlocked levels and best move counts per puzzle (per mode
and mechanic for Water Jug) and which tutorials were seen, in a pygamine `SaveStore`: `saves/` from
source, the user-data folder in a packaged build ([ADR 0002](decisions/0002-saves-in-the-user-data-folder.md))
and localStorage in the browser. Tests and scripts that build a `Game()` point the store at a
temporary folder, never at a real save.

## Credits and asset sources

Every file under `assets/` is listed in `assets/SOURCES.yaml` with its source. `scripts/gen_credits.py`
generates both `CREDITS.md`'s asset section and `src/credits_data.py`, the text of the in-game
CREDITS page, from that one file; the game never reads the YAML, so the browser build needs no YAML
library. `tests/test_sources.py` fails when anything is missing or stale.

## Builds

PyInstaller builds the desktop bundles from `logic-games.spec`; Inno Setup builds the Windows
installer from `packaging/logic-games.iss`; `scripts/build_web.py` (pygamine's shared web build,
configured for this game) stages the game and runs a
pinned pygbag for the browser build ([ADR 0001](decisions/0001-web-build.md)). A `v*` tag runs
`.github/workflows/release.yml`, which builds everything and publishes to a GitHub release and to
itch.io. CONTRIBUTING.md has the commands.

## Docs

The devlog (one entry per feature or design decision) and the decision records have tables generated
from the entry files by pygamine's `devlog_index` tool. The itch.io page's text and checklist are
generated from `docs/store/store.yaml` by `scripts/gen_store.py` (pygamine's store tool). The README's screenshots and
preview GIF come from `scripts/capture_screenshots.py` and `scripts/capture_preview_gif.py`.
