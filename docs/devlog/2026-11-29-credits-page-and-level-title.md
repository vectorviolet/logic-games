# A CREDITS page and the level title without a total
<!-- index | refs: #5, #11 -->

**Date:** 2026-11-29 · **Area:** UI, Localization · **Issues:** [#5](https://github.com/vectorviolet/logic-games/issues/5), [#11](https://github.com/vectorviolet/logic-games/issues/11)

## Context

Two small UI changes in one PR, both found while bringing the game to the release standard
(pygamine `docs/STANDARDS.md`).

**The level title.** Every puzzle's HUD read "Level 1/ : 3 Disks". The code passed `"∞"` as the
total, but the bundled Selawik font has no ∞ glyph, so pygame drew nothing. The old screenshots
were taken before the font was bundled and still showed it.

**The credits page.** The standard asks for an in-game CREDITS page that lists the same assets as
`CREDITS.md`. Highrise and Chokepoint have one; Logic Games had nothing.

## Options: the level title

- **A: drop the total** and show "Level 1: 3 Disks" (English and Turkish). Levels never run out, so
  "/∞" adds little. Chosen by the owner.
- **B: keep "∞"** and draw it with a fallback font that has the glyph, or a small drawn icon.
  Not chosen.
- **C: write it out**, "Level 1 (endless)". Not chosen.

| Before | After (A) |
|---|---|
| ![](img/credits-and-level-title/level-title-before.png) | ![](img/credits-and-level-title/level-title-after.png) |

`tests/test_i18n.py` now checks that every character of every string, in both languages, has a
glyph in both bundled fonts (like Chokepoint's `test_localization.py`), so a missing glyph fails
in CI instead of drawing as nothing.

## Decision: the credits page

- **Look:** Highrise's layout ideas (a title, a panel whose sections roll upward with muted
  headings and plain entries, a back button under it, content that enters from below each time the
  page opens), drawn in this game's own look: the navy cards and buttons of the hub.
- **Controls:** the text rolls up on its own and stops at the end. The mouse wheel and the Up and
  Down keys scroll it by hand. Esc and the Back button return to the hub.
- **Entry point:** a "Credits" button in the hub's top-left corner, opposite the language toggle.
  The hub has no menu buttons, so this placement is a proposal for the owner.
- **Text:** `src/credits_data.py`, generated from `assets/SOURCES.yaml` by `scripts/gen_credits.py`
  together with `CREDITS.md` (one source of truth). The game never reads the YAML, so the browser
  build needs no YAML library. The headings are language keys, so the page follows the language
  toggle; the entries are names and licenses and stay as written.
- **Sections:** Developer, Sounds, Art, Fonts, Built with. `tests/test_sources.py` fails when a
  pack, a Freesound author or an AI generation tool in `SOURCES.yaml` is missing from the page or
  when the generated file is stale.

![The hub with the Credits button](img/credits-and-level-title/hub-with-credits.png)
![The credits page, rolled up](img/credits-and-level-title/credits-page.png)

## Result

The HUD title no longer has a gap, the glyph test guards both languages, and the credits page
shows the same assets as `CREDITS.md`. New Turkish strings: "Emeği Geçenler" (the button and the
page title), "Geri", "Geliştirici", "Sesler", "Görseller", "Yazı Tipleri" and "Yapım Araçları".
The level title became "Bölüm {index}: {name}".
