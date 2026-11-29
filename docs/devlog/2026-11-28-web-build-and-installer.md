# Browser build, Windows installer and saves folder
<!-- index | refs: #3, PR #12 -->

**Date:** 2026-11-28 · **Area:** Web, release · **Issue:** [#3](https://github.com/vectorviolet/logic-games/issues/3) · **PR:** [#12](https://github.com/vectorviolet/logic-games/pull/12)

## Context

Logic Games shipped only as desktop zips, and kept its progress next to the game files. The
release standard shared by the other pygamine games asks for a browser build (itch.io HTML5), a
Windows installer and saves in the user's data folder. This is the quick 0.2.0 release, so the
work follows Highrise's recipe and adds no features.

## Options

For the browser's Exit behavior, the one place with a real choice:

1. **A "Thanks for playing" page** like Highrise. Highrise has an Exit button, so the page has
   something to hang off; here Esc on the hub is the only way out, and a new screen (with
   translations and a link) is more than 0.2.0 needs.
2. **Do nothing on Esc at the hub in the browser.** A tab has nothing to quit. The hub's
   "Esc to quit" hint is dropped there so nothing promises what does not happen.
3. **Stop the loop.** The page would go blank with no way back except a reload.

Screenshots: the loading page and the hub in the browser, and the same hub on desktop (the only
visible difference is the missing "Esc to quit" line at the bottom).

| Loading page | Hub in the browser | Hub on desktop |
| --- | --- | --- |
| ![Click to play](img/web-build/click-to-play.png) | ![Hub in the browser](img/web-build/hub-in-browser.png) | ![Hub on desktop](img/web-build/hub-on-desktop.png) |

## Decision

Option 2, the simplest that matches Highrise's intent (never leave the player on a dead page).
The loading page shows the game title as text, because the game has no logo art yet.

pygbag refused the bundle on the first real build ("Audio file clink.wav ... has a common
unsupported format"), so the four WAV gameplay sounds became Ogg Vorbis for both builds (the
sources are CC0). That was the only change the build forced on the game itself.

## Rejected alternatives

- Shipping WAV on desktop and Ogg on the web: two files per sound for no gain.
- Vendoring PyYAML like Highrise does: the game does not use it, and a headless boot with `yaml`
  blocked showed the browser path never imports it.

## Result

`scripts/build_web.py` builds a 3.3 MB bundle with the pinned pygbag. It was played in Edge
through Playwright: the click-to-play page, the hub, Esc doing nothing, a puzzle opening, and the
progress still in localStorage after a reload. Not tried: a phone or a touch screen, and sound by
ear. The installer script is covered by a test for its language list and file names; Inno Setup
itself only runs in the release workflow. ADRs: [0001](../decisions/0001-web-build.md) and
[0002](../decisions/0002-saves-in-the-user-data-folder.md).
