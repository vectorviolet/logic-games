# Contributing to Logic Games

How to build, check and change the game. The [README](README.md) is the player-facing front
page, and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) explains how the code fits together.
`CLAUDE.md` is the short list of rules for coding agents.

## Setup

Python 3.12+ and [uv](https://docs.astral.sh/uv/) are needed (pygame-ce and the engine are resolved
from `pyproject.toml` and `uv.lock`). The engine is a git submodule:

```bash
git clone --recurse-submodules https://github.com/vectorviolet/logic-games.git
cd logic-games
uv sync
uv run python __main__.py
```

In a fresh worktree or after a pull that moves the engine, run `git submodule update --init`.

## Checks

Run these from the project folder before every commit; CI runs the same:

```bash
uv run --group dev pytest tests/ -q                       # the app's own tests (add -n auto to parallelize)
uv run --group dev pytest tests/ --cov --cov-report=term  # with coverage
uv run python scripts/solve_levels.py                     # re-checks the curated Water Jug levels
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy uv run python scripts/smoke_test.py  # boots the game headless
uv run --group dev ruff format --check .                  # formatting (drop --check to reformat)
uv run --group dev ruff check .                           # lint
uv run --group dev mypy                                   # types (lenient, src/ only)
uv run --group dev codespell                              # typos, American English
```

The tests and the smoke test keep their saves in temporary folders. A script of your own that
creates a `Game()` must do the same, so it never touches a real save in `saves/`.

### Code style

- **Formatting:** Black-compatible, enforced by `ruff format` (line length 88, double quotes).
- **Lint:** `ruff check`: pyflakes, a return type on every function in `src/`, no-self-use and
  complexity limits (see `[tool.ruff.lint]` in `pyproject.toml`).
- **Spelling:** American English everywhere (code, docs, comments). Real words that codespell
  flags go in `ignore-words-list` in `pyproject.toml`, with a reason.
- The `src/pygamine` submodule is excluded from all of these; it has its own setup and CI.
- The commit that first applied the formatter is in `.git-blame-ignore-revs`. To have `git blame`
  skip it: `git config blame.ignoreRevsFile .git-blame-ignore-revs`.

## Asset sources

Every file under `assets/` is listed in `assets/SOURCES.yaml`; the README's
[Asset sources](README.md#asset-sources) section has the rules and the steps. Only add assets whose
license allows bundling them in a distributed game.

## Pull requests, devlog and ADRs

1. Fork, clone with `--recurse-submodules`, and create a branch (`feat/<name>`, `fix/<name>`).
2. Run the checks above. Stage the files you changed by explicit path.
3. Open a pull request. The title is a conventional prefix and a plain description (for example
   "fix: A solved level keeps its best move count"), without an issue number; link the issue in the
   body with "Closes #N".
4. A feature or design-decision PR adds or updates an entry in [`docs/devlog/`](docs/devlog/README.md)
   (`YYYY-MM-DD-short-title.md`: context, options with screenshots, decision, rejected, result);
   an architecture choice gets an ADR in [`docs/decisions/`](docs/decisions/README.md). Add the file,
   then run `uv run python -m pygamine.devtools.devlog_index --generator "python -m pygamine.devtools.devlog_index gen" gen` to rebuild the index tables (never
   edit them by hand; `tests/test_devlog_index.py` fails when they are stale). Add a line to
   [CHANGELOG.md](CHANGELOG.md) for what players see.
5. `main` is protected: changes land through a pull request whose required checks pass.

## README media

The screenshots in `docs/` and `docs/preview.gif` come from the current game:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy uv run python scripts/capture_screenshots.py
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy uv run --with pillow python scripts/capture_preview_gif.py
```

Both run the game headless with real input events and a temporary save folder. A PR that changes how
the game looks reruns them and commits the changed pictures. The pictures stay at full 1920x1080.
`tests/test_capture_screenshots.py` checks the script covers every image the README shows.

## Cover, banner and social preview

`docs/store/cover.png`, `docs/design/banner.png` and `docs/design/social-preview.png` are drawn by one
script from the game's palette and fonts:

```bash
uv run --with pillow python scripts/make_game_art.py
```

To change the title, tagline, colors or positions, edit the script and rerun it. See
[docs/design/README.md](docs/design/README.md) for the style note and where each picture is used.

## Store page

The itch.io page's text and checklist are generated from `docs/store/store.yaml` by
`uv run python scripts/gen_store.py gen` (`check` and `drift` compare it with the repo and the live page);
see [docs/store/README.md](docs/store/README.md). The generator, the web build and the devlog index
are [pygamine's](src/pygamine/docs/decisions/0008-shared-web-build.md); the spelling word list is
pygamine's too, so `codespell` needs the submodule checked out.

## Building a standalone bundle

[PyInstaller](https://pyinstaller.org/) builds it from `logic-games.spec`, which bundles `assets/`
next to the executable (onedir):

```bash
uv sync --group build
uv run pyinstaller logic-games.spec --noconfirm
```

The result lands in `dist/logic-games/` (`dist/Logic Games.app` on macOS). With
[Inno Setup](https://jrsoftware.org/isinfo.php) 6 installed, `iscc /DAppVersion=0.2.0 packaging\logic-games.iss`
turns the Windows `dist\logic-games` into `installer-out\logic-games-windows-setup.exe`.

### Cutting a release

A release goes through a "Release x.y.z" PR (version and changelog), then the owner tags the merged
commit `vx.y.z`. The Release PR also reruns `uv run python scripts/gen_store.py gen`, because the store
checklist's release status comes from the version (`tests/test_store.py` fails otherwise). The tag
triggers [`.github/workflows/release.yml`](.github/workflows/release.yml), which builds each OS,
the browser build and the Windows installer, attaches them to a GitHub release and pushes the
desktop and browser builds to their [itch.io](https://umutcanekinci.itch.io/logic-games) channels
with [Butler](https://itch.io/docs/butler/). **Run workflow** builds without publishing.

### Browser build

```bash
uv run python scripts/build_web.py              # stage + pygbag (needs internet), result in build/web/
uv run python scripts/build_web.py --stage-only # stage only, no download
uv run python scripts/build_web.py --check-limits # check an existing build/web against itch.io's limits
uv run python -m http.server 8765 --bind 127.0.0.1 --directory build/web
```

Open `http://127.0.0.1:8765` (not `localhost`: pygbag fetches its runtime differently there) in a
visible, focused desktop browser, and not by double-clicking `index.html`. The build uses a pinned
[pygbag](https://github.com/pygame-web/pygbag) run through `uvx`; see
[ADR 0001](docs/decisions/0001-web-build.md). Progress is kept in the browser's localStorage.
Esc on the hub does nothing in the browser (there is nothing to quit). After the first release, the
owner enables **This file will be played in the browser** on the itch.io upload and sets the embed
to 960x540 with the fullscreen button; leave mobile support off.

The `web-smoke` workflow builds the bundle and starts it in headless Chrome (pygamine's reusable
workflow) on pushes to `main` and on demand; it is not a required check and doesn't run on pull
requests. Locally, after a build: `uv run --frozen python -m pygamine.devtools.web_smoke`.
