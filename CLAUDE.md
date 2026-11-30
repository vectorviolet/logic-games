# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Setup, the checks CI runs (pytest, ruff, codespell, mypy, smoke test), the browser build and the
release steps are in [CONTRIBUTING.md](CONTRIBUTING.md); the architecture overview is in
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). Only what the code can't tell is below.

## Git

- Stage and commit by explicit path (`git add path/to/file`), never `git add -A` or `git add .`.
- Never push to `main`; changes land through a pull request. PR titles are a conventional prefix
  and a plain description, never an issue number ("fix: ..."); the issue goes in the body as
  "Closes #N".
- `src/pygamine/` is a git submodule shared with other games: changes there affect all of them.
  Use pygamine's public API; don't import its private (`_name`) modules.

## Saves isolation

**Always run simulations, scripts and tests against a temporary folder, never the real `saves/`.**
A `Game()` reads and writes the player's save (`progress.py`, a pygamine `SaveStore`).

- Tests get a temporary folder from `tests/conftest.py`; don't bypass it.
- A script that builds a `Game()` (screenshots, recorders, balance runs) must point
  `progress._DEFAULT_DIRECTORY` at a temporary folder first, as `scripts/capture_screenshots.py`
  does, or run with a temporary folder as the cwd.

## Language and fonts

Every player-visible string is a key in `src/i18n.py`, in English and Turkish. A character the bundled
Selawik fonts lack draws as nothing (the old "∞" in the level title did), so use only characters
`tests/test_i18n.py` accepts; it fails otherwise. List every new or changed Turkish string in the PR
description for the owner. American English everywhere (code, docs, comments, strings).

## Assets, credits and licenses

Every file under `assets/` must be listed in `assets/SOURCES.yaml` with its source (a pack, `own`, or
`unknown` plus a `todo`) and its original file name, and each pack needs its license text in
`licenses/assets/`. `scripts/gen_credits.py` generates CREDITS.md's asset section and
`src/credits_data.py` (the in-game CREDITS page) from `SOURCES.yaml`; run it, don't edit those by
hand. `tests/test_sources.py` enforces all of this. Never add an asset whose origin and license you
can't state, and only ones under CC0, CC BY or OFL; anything else is the owner's decision.

## Devlog, ADRs and the changelog

Every feature or design-decision PR adds or updates an entry in `docs/devlog/`
(`YYYY-MM-DD-short-title.md`: context, options with screenshots side by side, decision and why,
rejected alternatives, result); architecture choices get an ADR in `docs/decisions/`
(`NNNN-short-title.md`). Each entry carries an `<!-- index | refs: #N, PR #M -->` comment right under
its heading (see the READMEs' templates). The index tables are generated: add your entry file, run
`uv run python -m pygamine.devtools.devlog_index --generator "python -m pygamine.devtools.devlog_index gen" gen` (pygamine's tool; the same line with `check` is what the test runs) and never edit the tables by hand. Add a line to
`CHANGELOG.md` for what players see. Devlog images are at most 1280 px wide; the README's and the
store's screenshots and GIF stay 1920x1080.

## Store page and README media

The itch.io page's settings are `docs/store/store.yaml`; `docs/store/description.html` and
`CHECKLIST.md` are generated from it by `uv run python scripts/gen_store.py gen` (pygamine's store tool
with this game's languages; never edit them by hand; `tests/test_store.py` fails when they're stale or the YAML disagrees with the repo). A change
players see updates the YAML in the same PR; the owner pastes. The README's screenshots and
`docs/preview.gif` come from `scripts/capture_screenshots.py` and `scripts/capture_preview_gif.py`;
a PR that changes how the game looks reruns them and commits the changed pictures.

## Code

Fix Optional types where they are declared and use `assert x is not None` where None is impossible,
not a silent `if x is None: return`. A state change that can fail halfway validates first and commits
after. A `# type: ignore[code]` names its error code and says why. The reformat commit is in
`.git-blame-ignore-revs`.
