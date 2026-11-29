# A version label in the menus
<!-- index | refs: #16, PR #20 -->

**Date:** 2026-11-29 · **Area:** Menus, web · **Issue:** [#16](https://github.com/vectorviolet/logic-games/issues/16) · **PR:** [#20](https://github.com/vectorviolet/logic-games/pull/20)

## Context

Issue #16: players and bug reporters should be able to see which version they run. pygamine 78c9e0e
(the bump in this PR) brings a `VersionLabel`, built for all the games (pygamine ADR 0007, issue
#68). It also brings the shared bottom-center notice, the F11 window-mode label and browser
fullscreen, which this game now uses instead of its own copies.

## Options

The owner's decisions (pygamine #68 and the issue) fixed the scope: menus only, never during a
puzzle; `v0.1.0` in a release and `v0.1.0-dev` from source; on by default. This game has no
settings page, so the label is always on, with no toggle.

What was left open was how it looks. The engine default (light gray, opacity 110) is unreadable
on this game's dark menu gradient:

![The engine default, enlarged 4x: 2.97:1](img/version-label/corner-engine-default-4x.png)

- **Engine default** (200, 200, 200 at opacity 110): blends to about (91, 94, 100) on the
  background, a **2.97:1** contrast, under the WCAG minimum of 4.5:1 for normal text.
- **The game's muted text color** (`settings.TEXT_MUTED`, 140, 156, 176) at full opacity, in the
  game's own font (Selawik Light, 17 px, the size of the hint text): **6.89:1** against the
  lightest pixel behind the label. It matches the hint under the cards, so it looks like part of
  the screen rather than an overlay.

![The chosen look, enlarged 4x: 6.89:1](img/version-label/corner-after-4x.png)

## Decision

The second option. The Lead chose it (the owner delegated the color choice, asking only for 4.5:1
or better). The background behind the label is only the vertical gradient (darkest, about
(9, 14, 25), at the bottom), so the measured worst case is a single value on all three menus.

`tests/test_version_label.py` renders the real menus (hub, target mode, mechanic) and checks that
contrast against the lightest pixel behind the label, so a change to the gradient or the color
that makes it unreadable fails.

The label sits in the bottom-right corner of the 1280x720 canvas. The game keeps that canvas at
any window size (`fixed_aspect`), so the corner is the same at every size. No button is in that
corner (the language button is top right, the Esc hint is bottom center); a test checks the label
doesn't touch any card, the language button or the hint. If a button ever moves there, the label
moves, not the button.

Before and after, on the hub and the mode choice:

| Before | After |
| --- | --- |
| ![Hub before](img/version-label/hub-before.png) | ![Hub after](img/version-label/hub-after.png) |
| ![Mode before](img/version-label/mode-before.png) | ![Mode after](img/version-label/mode-after.png) |

The version itself is `[project] version` in `pyproject.toml`, the only source. The Windows build
bundles the file (`logic-games.spec`) and the web stage copies it next to `main.py`
(`scripts/build_web.py`). The smoke test draws a menu with the label on and checks that the text
starts with "v". It runs from source, so it can't tell whether a build bundled the file; the
tests do that (`test_the_packaged_build_bundles_the_version_source` for the spec,
`test_stage_has_the_version_source_next_to_main_py` for the web stage), and a build that
forgets it makes `game_version()` raise on the first menu draw.

## Also in this PR

- **Notices.** The old warning for blocked browser storage was an HTML box at the top of the page.
  Under the owner's rule (notices at the bottom center, one slot, newest wins) it is now
  `app.notice` with the default 6 s hold, shortened to fit the pill's two lines. A 6 s notice
  alone would be easy to miss, so the owner decided (same rule as Highrise) that while storage is
  blocked the warning comes back at most every 60 s, on the menus only (not during a puzzle),
  until storage works again; each time it goes through the one slot, so the newest message wins.
  A language change shows a notice again in the new language only while it is still on screen
  (the warning, or the engine's private-window notice), so it never brings back a faded one or
  replaces the F11 label. With blocked storage the engine's own "progress is saved in this
  browser" notice would be false, so the game turns it off then.
- **Turkish.** The game's text is its own (`src/i18n.py`), not pygamine's localization, so the
  engine's few strings (`notice.private_window`, `window_mode.*`) are two small files in
  `assets/localization/` that the game loads, and the game's language switch is copied over to
  the engine every frame. The Turkish private-window text is the owner's.
- **Kept.** `browser_storage.storage_available()` (the game's own probe, renamed from
  `src/web.py` so it doesn't clash with `pygamine.web`). The game had no `cycle_window_mode`
  override, so nothing was dropped there.

## Rejected

- **One fading toast, shown once.** Too easy to miss for a warning that progress is lost.
- **A box held until storage works** (the old page box). It stays in the way of the game, and
  the owner's rule is one slot at the bottom center.
- **A toggle.** There is no settings page, and the owner wants it on by default.
- **The engine default look.** Under 3:1, see above.
- **Darkening a box behind the label.** Works at any background, but adds a visible plate to an
  otherwise clean corner; the plain text already passes.
- **Drawing the label inside each screen.** `Game.draw` knows which states are menus and which
  are puzzles, so the one place that decides is there.
