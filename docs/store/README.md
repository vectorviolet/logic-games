# Store page (itch.io)

The itch.io page at <https://umutcanekinci.itch.io/logic-games> is edited by hand on itch.io, which
has no API for editing a game page. What goes into it lives in data, not prose:

- [`store.yaml`](store.yaml): the one source for every edit-page field (tagline, kind, platforms,
  genre, tags, uploads, browser embed, AI disclosure, install text, media files, theme, the
  description's text).
- [`CHECKLIST.md`](CHECKLIST.md) and [`description.html`](description.html): generated from it. The
  checklist says field by field what to set on the edit page; the description is pasted in HTML mode.
  Don't edit them by hand.
- `cover.png`: the 630x500 cover, built with the banner and the social preview by
  `scripts/make_game_art.py` (see [`docs/design/README.md`](../design/README.md)).

The pattern is Highrise's (its issue #109, [ADR 0005 there](https://github.com/vectorviolet/highrise/blob/main/docs/decisions/0005-store-settings-as-data.md)):
the generator and the drift check are now pygamine's (`pygamine.devtools.store`, its ADR 0009);
`scripts/gen_store.py` only holds this game's config (its languages come from `src/i18n.py`).

## Proposals

The owner has not decided these yet; they are proposals in `store.yaml` (marked there too):
the tagline, the genre (Puzzle), the tags, the theme colors and font, and the description's text.
Everything else follows the owner's decisions for every VectorViolet game: kind HTML (the browser
build is the main upload) plus downloads, pricing "$0 or donate, suggested $2.00", the 960x540
embed, the AI disclosure, the LinkedIn author link and the macOS install text.

## Changing the page

1. Edit `store.yaml` (the facts) and run `uv run python scripts/gen_store.py gen`. The script also checks
   the YAML against the repo and fails with one message per mismatch: the version in `pyproject.toml`
   (and the latest git tag), the release workflow's butler channels and platforms, the tag count,
   and that every listed file exists. `check` fails when the committed outputs are stale;
   `tests/test_store.py` runs it in CI. The store's languages are checked against `src/i18n.py`
   (the game has no `config/lang/` folder, so the script's config names them).
2. Paste `description.html` into the description field and set the fields `CHECKLIST.md` lists.
3. `uv run python scripts/gen_store.py drift` compares the public page with the YAML. The
   `store-drift` workflow runs it weekly (pygamine's reusable workflow, pinned to a commit) and keeps
   one issue open while they differ. `tests/fixtures/itch_logic_games.html` is a saved copy of the
   live page for the drift tests; save a new one when the page's layout changes.

The release status in the checklist comes from the version in `pyproject.toml`, so a "Release
x.y.z" PR reruns the generator ("as of x.y.z"). The release workflow only uploads builds with
Butler; it never touches the page text.

When the game changes in a way players see (puzzles, controls), update `store.yaml` in the same PR,
regenerate and paste again.

## Why these values

- **Tagline:** it does not repeat the title, and it has no puzzle count, because the set of puzzles
  may change (like the banner's "LOGIC PUZZLES").
- **Genre and tags:** at most 10 tags, and itch.io says not to repeat the genre or the platforms
  (the generator checks both). Prefer itch.io's own suggestions when it offers a near match.
- **AI disclosure:** the answers match the description's line. Claude Code was a coding assistant
  (code); the icon was generated with OpenAI Codex (graphics); the store text and the Turkish strings
  were drafted with Claude (text). The cover, banner and social preview are drawn by a script from
  the game's palette and fonts, and the sounds are CC0 files, so no AI there.
- **Screenshots:** itch.io wants at least 4, 1920x1080 (`docs/*.png`, retaken by
  `scripts/capture_screenshots.py`). They show apart from the description, so the description
  embeds only the preview GIF.
- **Images:** `description.html` links the GIF from GitHub so it works when pasted as is. Better:
  upload `docs/preview.gif` through itch.io's editor and swap the image for the uploaded one, so it
  loads fast and doesn't break if the file moves in the repo.
- **Banner:** `docs/design/banner.png` (1920x600) is shown about 960 px wide, so 1920 px is 2x. It has
  no separate 960x300 preview file here.
- **GitHub social preview:** `docs/design/social-preview.png` (1280x640) is uploaded by hand in the
  repository's Settings > Social preview (GitHub has no API for it); remake it with
  `scripts/make_game_art.py` when the banner changes.
- **Browser embed:** 960 x 540 with the Fullscreen button; mobile friendly is off because the game
  is played with a mouse and a keyboard.

## Retaking media

- Screenshots: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy uv run python scripts/capture_screenshots.py`
  (headless, 1920x1080, on a throwaway save).
- The preview GIF: `uv run --with pillow python scripts/capture_preview_gif.py` (Pillow is not a
  project dependency).
- Cover, banner and social preview: `uv run --with pillow python scripts/make_game_art.py`.
