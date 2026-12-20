# Key and mouse icons in the instructions
<!-- index | refs: #23, PR #46 -->

**Date:** 2026-12-20 · **Area:** UI, Localization · **Issue:** [#23](https://github.com/vectorviolet/logic-games/issues/23) · **PR:** [#46](https://github.com/vectorviolet/logic-games/pull/46)

## Context

The hub footer, the tutorial and each puzzle's help line named keys in plain text ("R reset", "Esc menu",
"WASD to move"). Issue #23 asked for Kenney's Input Prompts (CC0) icons instead, so the controls read at a
glance, in English and Turkish.

## Options

Which of the pack's styles (keyboard and mouse only), shown on Box Pusher's help line:

| A, filled keys (chosen) | B, outline keys |
|---|---|
| ![Filled keys](img/input-prompt-icons/style-filled.png) | ![Outline keys](img/input-prompt-icons/style-outline.png) |

How the icon sits in a translatable string:

- **A, a token in the string:** `"[[r]] reset"`, `"Çıkmak için [[esc]]"`. A translator moves the icon to
  where the language wants it. `src/prompt_text.py` draws the line and wraps it.
- **B, the icon placed by code next to a text key:** the position would be the same in every language, which
  does not work for Turkish ("Çıkmak için Esc" puts the key last, English "Esc to quit" first).

## Decision

**A**, with the filled keys. The filled style has the most contrast on the game's dark panels and stays
readable at the 16 px help-line size; the outline keys look thin there. Tokens are `[[esc]]`, `[[r]]`,
`[[w]]`, `[[a]]`, `[[s]]`, `[[d]]` and `[[mouse_left]]` (the last one for dragging and clicking). A test
checks that every language of a string has the same tokens and that every token names an icon.

Each icon is cut to its picture (the files have a transparent margin) and scaled to the font's line height,
so it follows the text at every font size; the surrounding text and its wrapping are unchanged otherwise.
The style choice is up to the owner's play-test confirmation.

## Result

| Before | After |
|---|---|
| ![Box Pusher help line before](img/input-prompt-icons/hint-box-pusher-before.png) | ![Box Pusher help line after](img/input-prompt-icons/hint-box-pusher-after.png) |
| ![Tutorial before](img/input-prompt-icons/tutorial-before.png) | ![Tutorial after](img/input-prompt-icons/tutorial-after.png) |
| ![Turkish hub footer before](img/input-prompt-icons/hub-turkish-before.png) | ![Turkish hub footer after](img/input-prompt-icons/hub-turkish-after.png) |

Seven icons (CC0) are bundled under `assets/images/prompts/`; the pack is in the credits.
