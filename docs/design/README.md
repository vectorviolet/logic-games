# Design masters (draft: candidates, not picked yet)

Master art that the game does not load at runtime. This is the phase-1 style note for
[issue #15](https://github.com/vectorviolet/logic-games/issues/15); the candidates live in
`candidates/` and are compared in [the devlog entry](../devlog/2026-11-29-game-art.md).
After the owner's pick, the winners are renamed to `icon.png`, `banner.png` and
`social-preview.png` here and `docs/store/cover.png`.

## Style note

Taken from the game itself (`src/settings.py`, `assets/fonts/`, the hub and puzzle screens):

- **Mood:** calm, quiet and focused. A dark navy night-desk look where the colored pieces are the
  only bright things, like pieces on a dark board. Flat shapes, rounded corners, thin light rims,
  soft shadows. No gloss, no gradients on the pieces.
- **Background:** the game's vertical gradient, `#121B2D` (top) to `#090D18` (bottom). Cards and
  buttons use `#202D42` with a `#50627E` border.
- **Text:** `#E8EEF4`; muted text `#8C9CB0`.
- **Piece colors** (the Traffic Jam cars, Code Breaker pegs, Hanoi disks and Box Pusher crates):
  coral `#E06E60`, cyan `#6CD5D9`, yellow `#D9C16C`, pink `#D96CBA`, orange `#ECA064`, purple
  `#966EE6`; water blue `#3A96DE`; success and exit green `#6EE09E`.
- **Fonts:** Selawik Bold for the title and headings, Selawik Light for the tagline and small
  text (both OFL, in `assets/fonts/`). The tagline is upper case with wide letter spacing.
- **Title and tagline:** "Logic Games" and "FIVE LOGIC PUZZLES" (Water Jug, Tower of Hanoi,
  Traffic Jam, Code Breaker, Box Pusher).
- **Originality:** no trademarked puzzle names or brands, and nothing that imitates another
  game's look. The pieces are generic shapes (bars, disks, circles, crates).

## Sizes (from the issue)

| File | Size | Used for |
| --- | --- | --- |
| `icon.png` (+ `packaging/icon.ico`, a 64 px window icon) | 1024 square | exe, installer, window, favicon |
| `docs/store/cover.png` | 630x500 | itch.io cover |
| `banner.png` | 1920x600 | itch.io banner (like highrise) |
| `social-preview.png` | 1280x640 | GitHub social preview |

## Candidates

`scripts/make_game_art.py` builds the code-built icon, the floating pieces and every cover,
banner and social-preview candidate from the game's own screenshots in `docs/`. The two Codex
icons (A and B) were generated with OpenAI Codex's image generation and then squared and rounded
by the script; if picked, they are AI-generated and not CC0 (see the issue's phase 2 for the
`assets/SOURCES.yaml` entry).
