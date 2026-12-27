# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project aims to
follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Session logs: the desktop builds write one log file per session (with the traceback after a crash), show a message box when the game crashes and a notice on the next start. A new Settings button in the hub's bottom-left corner opens a page with Logs, which opens the logs folder; the browser build writes no files and has no such button ([#48](https://github.com/vectorviolet/logic-games/issues/48), [devlog](docs/devlog/2026-12-27-session-logs.md)).

### Changed

- Updated pygamine to 2.1.0, which adds the session logs.
- The instructions show the keys and the mouse as icons (Kenney's Input Prompts) instead of key names: the hub footer, the tutorial and each puzzle's help line, in English and Turkish.

## [0.3.0] – 2026-12-11

### Added

- A game mouse cursor (Kenney's Cursor Pack): an arrow, a pointing hand over anything you can click or pick up, and a closed hand while you drag a piece. It is the operating system's cursor, so it follows the mouse without lag at any window size.
- Debug borders: F2 outlines the game's own buttons, cards, boards and pieces, and the one under the mouse is highlighted with its name, position and size. F1 shows counts for the current screen too. Both only cost anything while they are on.

### Changed

- Traffic Jam levels past the hand-picked ones are now the same on every computer: the board for a given level number no longer depends on how fast or busy the machine is. Those later boards differ from the ones earlier versions generated; the hand-picked levels are unchanged. A best move count you saved for a Traffic Jam level 10 or higher may belong to the previous board of that level.
- Box Pusher levels are now the same on every computer: the board for a given level number no longer depends on how fast or busy the machine is. About a third of the levels from 7 up get a different board than earlier versions generated (32 of levels 0 to 99); levels 0 to 6 are unchanged. A best push count you saved for a Box Pusher level may belong to the previous board of that level.
- The browser build, store tools, devlog index and spelling list now come from pygamine (same
  browser page); a weekly check compares the itch.io page with `docs/store/store.yaml`.
- Updated the engine (pygamine 2.0.0), which fixes some window-size problems. Nothing else changes in how the game plays or looks.

### Development

- Docs: the itch.io description ends with a Support section linking to Buy Me a Coffee ([#37](https://github.com/vectorviolet/logic-games/pull/37)).

## [0.2.1] – 2026-11-30

### Fixed

- The browser build starts again: 0.2.0 stopped at "Logic Games could not start" because it
  lacked PyYAML.
- No white frame around the game in the browser when it has focus.

## [0.2.0] – 2026-11-29

### Added

- A Credits page: a "Credits" button on the hub opens a page that rolls up the sounds, art, fonts
  and software the game uses with their licenses (the same list as `CREDITS.md`, generated from
  `assets/SOURCES.yaml`). Esc or the Back button returns to the hub.
- The repo's docs to the standard: a front-page README with badges, a preview GIF and 1920x1080
  screenshots, `CONTRIBUTING.md`, `SECURITY.md`, `CLAUDE.md`, an architecture tour, and a devlog
  and decision-record index generated from the entries.
- The itch.io page's text, checklist and settings as data in `docs/store/` (`store.yaml`, with a
  generated description and checklist); the tagline, genre, tags and theme are proposals for the
  owner.
- A small version label (`v0.1.0` in a release, `v0.1.0-dev` from source) in the bottom-right
  corner of every menu screen, never in a puzzle. It is always on (the game has no settings page).
  The version comes from `pyproject.toml`, which the Windows build and the web build now bundle.
- The F11 window-mode label (also on desktop) and, in the browser, a one-time notice that
  progress is saved in this browser and private windows don't keep it, both in English and
  Turkish. In the browser, F11 now asks for real browser fullscreen.
- A browser build: `scripts/build_web.py` stages the game and runs a pinned pygbag, and the release
  attaches `logic-games-web.zip` and pushes it to the itch.io `html5` channel. Progress is kept in
  the browser's localStorage, with a notice when the browser blocks storage. The browser skips the
  startup splash, and Esc on the hub does nothing there (nothing to quit).
- A game icon: the window and taskbar icon, the executable's and installer's icon, and the browser
  tab's favicon.
- Store art: the itch.io cover and banner and the GitHub social preview, in the game's own look.
- A Windows installer (`logic-games-windows-setup.exe`, English and Turkish) on every release.
- CI stages the web bundle on every push, so a broken web build shows up before a release.
- Development tooling to the same standard as the other games: ruff (lint and Black-style
  format), mypy, codespell (American English) and pytest-xdist, with Dependabot and CodeRabbit
  configs. CI now has lint, spelling, type-check, engine-test, app-test (with a coverage badge on
  the `badges` branch), smoke-test and web-staging jobs, and also runs on the merge queue.

### Fixed

- The level title no longer has a gap where an "∞" total was missing: it reads "Level 1: 3 Disks"
  (Turkish "Bölüm 1: 3 Disks"). A test now checks that every character of both languages has a
  glyph in the bundled fonts.

### Changed

- Notices share one slot at the bottom center of the screen, newest first. The warning that the
  browser blocks site storage moved there from a box at the top of the page. It shows for 6
  seconds and comes back every 60 seconds on the menus while storage stays blocked; the text is a
  little shorter. The game now uses pygamine's `pygamine.web` helpers (pygamine bump).
- Packaged builds (the zips and the installer) keep their saves in the user data folder instead of
  inside the game folder, so an update or uninstall no longer deletes them. Saves that a 0.1.0
  packaged build wrote inside its game folder are not moved over; only runs from source keep
  using `saves/` in the repo.
- The four gameplay sounds (pour, clink, error, solved) are Ogg Vorbis instead of WAV, which the
  browser build needs; they sound the same.
- Renamed the three puzzles whose names are trademarks: Rush Hour is now Traffic Jam, Mastermind is
  now Code Breaker and Sokoban is now Box Pusher (Turkish: Trafik Sıkışıklığı, Şifre Kırıcı, Kutu
  İtici). Mechanics and levels are unchanged. A 0.1.0 save file that is still found (a run from
  source) migrates its best moves, unlocked levels and seen tutorials to the new names on load.

## [0.1.0] – 2026-10-24

Initial release. A bundle of five logic puzzles behind one hub: Water Jug Puzzle, Tower of Hanoi,
Rush Hour, Mastermind and Sokoban. They share one arcade shell: solving a level unlocks the next
with a persisted best-move count, levels keep generating, English and Türkçe switchable on any
screen, a one-time tutorial per game, sound and game-feel effects, and the shared startup splash
used by the sibling games. Ships with the bundled Selawik font (SIL OFL), CI (test suite and a
headless smoke test through the real `run()`) and cross-platform release builds.
