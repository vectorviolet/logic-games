# 0001. Browser build with a pinned pygbag
<!-- index | refs: #3, PR #12 -->

- **Status:** Proposed
- **Date:** 2026-11-28
- **Issues / PRs:** [#3](https://github.com/vectorviolet/logic-games/issues/3)

## Context

Logic Games had desktop builds only. The sibling games Highrise and Chokepoint already run in
the browser through [pygbag](https://github.com/pygame-web/pygbag) and are published on itch.io's
HTML5 channel; this card brings Logic Games to the same standard (pygamine `docs/STANDARDS.md`).
The recipe is a fork of Highrise's (`scripts/build_web.py`, `web/main.py`, `web/template.tmpl`,
the itch.io limit check in `release.yml`, `src/browser_storage.py`): a fix to one should be checked against
the others.

## Decision

- **Build:** `scripts/build_web.py` stages `web/main.py` as `main.py`, the game's `src/`, pygamine's
  package (without its splash clip) and `assets/`, then runs pygbag 0.9.3, pinned and run through
  `uvx`. `--stage-only` skips pygbag and needs no internet; CI runs it on every push. The loading
  and "click to play" page is our own template (`web/template.tmpl`), which shows the game title
  as text because the game has no logo art. The stage has no `yaml` package: the browser path
  never imports it (the game has its own translation table).
- **Loop:** `web/main.py` runs `Game().run_async()`. The desktop entry point `__main__.py` is
  unchanged. The game's motion already uses the elapsed frame time, so unlike Highrise it needs no
  frame-rate catch-up.
- **Splash:** skipped in the browser (`Game.__init__` leaves `splash` unset there), because its
  video frames are not staged.
- **Exit:** the game has no Exit button, only Esc on the hub. In the browser Esc on the hub does
  nothing and the hub's "Esc to quit" hint is not drawn. Highrise opens a "Thanks for playing"
  page because it has an Exit menu entry; here that would be a new screen with nothing to attach
  to, so the simplest matching behavior is a no-op. Esc on the other screens still goes back a
  step.
- **Saves:** see [0002](0002-saves-in-the-user-data-folder.md). The browser keeps progress in
  localStorage through pygamine's `SaveStore`, under its own store name so a localhost run does
  not share it with other pygamine games. Progress is written on every solve and tutorial flag,
  so a closed tab loses nothing. When the browser blocks storage (`web.storage_available()`
  probes it, since `SaveStore` then falls back to memory silently) the page shows a notice.
- **Audio:** pygbag rejects WAV in the bundle, so the four gameplay sounds were transcoded to Ogg
  Vorbis (`assets/sounds/*.ogg`) for both builds. The sources are CC0 Freesound clips, which
  allow it; `assets/SOURCES.yaml` records the transcode. One file per sound serves both builds.
- **Release:** `release.yml` gains `web` (build, check itch.io's HTML5 limits, zip), `installer`
  (see below), `publish-itch` (the desktop builds to the `windows`, `linux` and `osx` channels, as in Highrise), `publish-web` (butler push to the `html5` channel with the org `BUTLER_API_KEY`),
  `attach-web` and `attach-installer`. The publishing jobs run only on a version-tag push, and the
  attach jobs only after the desktop release succeeded, so a failed desktop build never leaves a
  half-published release. The web and installer builds are independent of each other.
- **Windows installer:** `packaging/logic-games.iss` (Inno Setup 6, English and Turkish like the
  game's language list, a test keeps them in step) packs the PyInstaller onedir output and writes
  `logic-games-windows-setup.exe`. It has no custom icon because the game has no icon art yet.
- **Deviation from STANDARDS.md:** no separate deploy workflow. The owner moved that to Someday
  (Highrise #106); pygamine #60 will update the standard.

## Consequences

The browser game plays like the desktop one (checked in Edge through Playwright: hub, a puzzle,
saves surviving a reload), but only a desktop browser has been tried; touch is untested. CI stages
the bundle on every push but does not run pygbag (it needs internet), so a pygbag-only failure
shows up when the release workflow runs.

## Later

The build script, the loading page and the browser-storage probe moved into pygamine
(`pygamine.devtools.web_build`, `pygamine.web.storage_available()`; its ADR 0008): this game keeps
only `web/main.py` and a `WebBuildConfig` in `scripts/build_web.py`, so `web/template.tmpl` and
`src/browser_storage.py` are gone. The decisions below still hold.

## Alternatives considered

- Keeping WAV on desktop and shipping Ogg only in the web stage: two files per sound to track for
  one license note.
- A "Thanks for playing" screen like Highrise's: more UI for a button the game does not have.
