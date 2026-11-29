# Design masters

Master art that the game does not load at runtime, from
[issue #15](https://github.com/vectorviolet/logic-games/issues/15). The decisions and the
alternatives are in [the devlog entry](../devlog/2026-11-29-game-art.md).

- `icon.png`: the 1024 px game icon (Tower of Hanoi disks). `scripts/make_icon.py` builds
  `packaging/icon.ico` (16-256 px; a build input read by `logic-games.spec` and the installer
  script, not bundled as an asset) and `assets/images/icon/icon_64.png` (the window icon and the
  web favicon) from it.
- `banner.png`: the 1920x600 itch.io banner.
- `social-preview.png`: the 1280x640 GitHub social preview, uploaded by hand in the repository's
  settings.
- `../store/cover.png`: the 630x500 itch.io cover.
- The banner, the social preview and the cover are built by `scripts/make_game_art.py`
  (`uv run --with pillow python scripts/make_game_art.py`): the grid of four puzzles, the title
  and the tagline in one shared definition, so change them there and rerun.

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
- **Title and tagline:** "Logic Games" and "LOGIC PUZZLES". The tagline has no puzzle count, because
  the set of puzzles may change.
- **Originality:** no trademarked puzzle names or brands, and nothing that imitates another
  game's look. The pieces are generic shapes (bars, disks, circles, crates).

## Sizes (from the issue)

| File | Size | Used for |
| --- | --- | --- |
| `icon.png` (+ `packaging/icon.ico`, a 64 px window icon) | 1024 square | exe, installer, window, favicon |
| `docs/store/cover.png` | 630x500 | itch.io cover |
| `banner.png` | 1920x600 | itch.io banner (like highrise) |
| `social-preview.png` | 1280x640 | GitHub social preview |

## Provenance

The icon is the only AI-generated graphic: the owner generated it with OpenAI Codex (image
generation) from a text prompt and approved shipping it. Like the code, it is MIT-licensed (see `assets/SOURCES.yaml`). The cover,
banner and social preview are drawn by `scripts/make_game_art.py` from the game's own palette and
fonts, with no AI art in them.
