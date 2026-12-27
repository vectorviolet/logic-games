<h1 align="center">
  <img src="docs/design/banner.png" alt="Logic Games: logic puzzles" width="720">
</h1>

<div align="center">

[![CI](https://github.com/vectorviolet/logic-games/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/vectorviolet/logic-games/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/vectorviolet/logic-games)](https://github.com/vectorviolet/logic-games/releases/latest)
[![License: MIT](https://img.shields.io/github/license/vectorviolet/logic-games)](LICENSE)
[![Coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/vectorviolet/logic-games/badges/coverage.json)](https://github.com/vectorviolet/logic-games/actions/workflows/ci.yml)
[![Python 3.12+ | pygame-ce](https://img.shields.io/badge/python-3.12%2B%20%7C%20pygame--ce-3776AB?logo=python&logoColor=white)](https://github.com/pygame-community/pygame-ce)

**[Play it in your browser on itch.io](https://umutcanekinci.itch.io/logic-games)**

</div>

A small pygame-ce bundle of logic puzzle games, sharing one arcade shell: pick a game from the hub,
progress unlocks level by level with a persisted best-move count, and levels never really run out.
Built with Python and [pygame-ce](https://github.com/pygame-community/pygame-ce) on the author's own
[pygamine](https://github.com/vectorviolet/pygamine) engine layer. Currently bundled:

- **[Water Jug Puzzle](#water-jug-puzzle)**: the classic water-jug measuring problem.
- **[Tower of Hanoi](#tower-of-hanoi)**: move a stack of disks, one at a time, big never on small.
- **[Traffic Jam](#traffic-jam)**: slide cars and trucks aside to drive the red car out.
- **[Code Breaker](#code-breaker)**: deduce a secret color code from black/white peg feedback.
- **[Box Pusher](#box-pusher)**: push boxes onto their targets, one careful step at a time.

![Tower of Hanoi solved in seven moves](docs/preview.gif)

## Screenshots

| The hub | Tower of Hanoi | Traffic Jam |
|---------|----------------|-------------|
| ![](docs/hub.png) | ![](docs/hanoi_drag.png) | ![](docs/traffic_jam_drag.png) |
| **Code Breaker** | **Box Pusher** | **Credits** |
| ![](docs/code_breaker_drag.png) | ![](docs/box_pusher_push.png) | ![](docs/credits.png) |

## Download

[![Available on itch.io](https://static.itch.io/images/badge.svg)](https://umutcanekinci.itch.io/logic-games)

Play it in your browser or grab a ready-to-play build for your OS from
[itch.io](https://umutcanekinci.itch.io/logic-games) or the
[latest GitHub release](https://github.com/vectorviolet/logic-games/releases/latest), no Python
required:

| OS | Run |
|----|-----|
| Windows | Run `logic-games-windows-setup.exe` (choose the language and the install folder; it adds a Start Menu shortcut and, if you tick it, a desktop one), or extract `logic-games-windows.zip` and run `logic-games.exe` |
| macOS | Extract `logic-games-macos.zip`, open `Logic Games.app` |
| Linux | Extract `logic-games-linux.zip`, run `./logic-games/logic-games` |

> macOS Gatekeeper: the app is unsigned, so the first launch is blocked. Open **System Settings >
> Privacy & Security**, click **Open Anyway** next to Logic Games, then **Open**.
>
> Windows SmartScreen: the app is unsigned, so the first launch shows **"Windows protected your PC."**
> Click **More info > Run anyway**. This is Microsoft's download-reputation check, not a virus
> warning: brand-new unsigned executables always trigger it. The installer is unsigned too and shows
> the same warning.

## Shared arcade shell

Every game in the bundle gets the same chrome for free (`src/game_screen.py`):

- **Progress** — solving a level unlocks the next; `Next` is disabled (and
  the arrow keys clamped) until you do. Each game tracks its own unlock
  progress and per-level best move count independently, persisted with
  [pygamine](https://github.com/vectorviolet/pygamine)'s `SaveStore` (see
  [Where saves live](#where-saves-live)), and there's no real ceiling to unlock into -- see each
  game's own section below for how it keeps generating levels.
- **Language** — English and Türkçe, switchable from the corner button on
  any screen, mid-level included (`src/i18n.py`).
- **Game feel** — a press-punch on every button, particle bursts on a
  successful move, a shake on a rejected one, and the "Solved!" title
  popping in with a bit of overshoot (`src/particles.py`).
- **Sound** — a click for menus/buttons, a distinct switch sound for the
  language toggle, and a jingle on solving -- see `src/audio.py`
  (sources in `CREDITS.md` and `assets/SOURCES.yaml`).
- **Settings** — on desktop, the hub's Settings button (bottom-left) opens a
  page with **Logs**, which opens the folder of the [session logs](#logs).
- **Credits** — the hub's Credits button opens a page that rolls up the
  game's assets and software with their licenses, generated from
  `assets/SOURCES.yaml` like `CREDITS.md` (`src/credits_screen.py`).
- **Tutorial** — a one-time onboarding pass the very first time a game is
  ever opened: a glowing ring highlights one point on screen at a time,
  next to a tooltip (its own half-transparent black background) explaining
  what to do there. Fully modal -- any click or key advances to the next
  step, Esc skips the rest -- and never reappears once dismissed, or for a
  player who already has progress in that game (see `src/tutorial.py` and
  `GameScreen._tutorial_steps()`).

  ![Tower of Hanoi's tutorial](docs/tutorial.png)

A new game is a `GameScreen` subclass that says what a level *is* (its own
`_setup_level_content`/`_check_solved`/`_goal_text`/...) and how to draw and
drag-and-drop it; the rest -- buttons, HUD, win overlay, progress -- comes
free. `src/board.py` (Water Jug), `src/hanoi_board.py` (Hanoi), and
`src/traffic_jam_board.py` (Traffic Jam) are the examples to follow for a new
one.

## Controls (every game)

`R` resets the level, `←`/`→` (or the Prev/Next buttons) switch levels,
`Esc` (or the Menu button) steps back a screen.

---

## Water Jug Puzzle

Jug 0 always starts full, every other jug starts empty, and you choose two
independent things before you play:

- **Target** — *Free Target* (get a number of liters into any one jug) or
  *Exact Split* (match an exact amount in every jug at once).
- **Mechanic** — *Pour Only* (water only ever moves jug-to-jug, so the total
  is fixed for the whole level) or *Faucet & Drain* (also fill a jug from an
  infinite tap or dump it out completely).

Those two choices combine freely, so there are four ways to play. Click and
drag a jug onto another jug to pour between them -- water moves until the
source is empty or the target is full. In *Faucet & Drain* mode you can also
drag a jug onto the **faucet** to fill it, or onto the **drain** to empty it
(even an empty jug can be picked up here, since carrying it to the faucet is
the point).

![Free Target, Pour Only](docs/preview.png)
![Exact Split, Pour Only](docs/exact_drag.png)
![Faucet & Drain](docs/fill_drain_drag.png)

Every bundled level was checked with a breadth-first search
(`scripts/solve_levels.py`) to make sure it's actually reachable under the
stricter *Pour Only* rule -- *Faucet & Drain* only ever adds moves, so
anything solvable there is automatically solvable there too. Run the script
after adding or editing a level in `src/levels.py`.

There's no real end to unlock into, either: once you run past the 7
hand-picked levels, `src/level_generator.py` builds new ones on demand --
random capacities, checked with the same BFS as the curated ones so a
generated level is solvable *by construction*, never just hoped to be.
Generation is deterministic in the level index, so "level 12" is always the
same puzzle, and capacities grow (up to a cap) the further you go, so it
keeps getting harder rather than looping back to easy.

![An infinitely-numbered generated level](docs/generated_level.png)
![A level locked until the previous one is solved](docs/locked_next.png)
![First clear of a level](docs/new_best.png)

## Tower of Hanoi

Three pegs, all disks stacked on the first one (largest at the bottom).
Drag the top disk of any peg onto another peg to move it -- legal as long as
the peg you drop it on is empty or its top disk is bigger. Get every disk
onto the last peg to solve it. The goal text shows the mathematically
optimal move count (`2^disks - 1`) to compare your run against.

![Tower of Hanoi](docs/hanoi_static.png)
![Dragging a disk onto a legal peg](docs/hanoi_drag.png)

Each level adds a disk, capped at 8 -- the optimal solution length doubles
with every extra disk, so growth stops well before it turns into tedium
rather than a puzzle.

## Traffic Jam

A 6x6 grid, one red car that must drive through the exit on the right, and
a handful of other cars and trucks in the way. Drag a vehicle along its own
row or column -- it slides as far as whatever's currently blocking it
allows, whether that's the wall or another vehicle, and never sideways
(a horizontal car only ever moves left/right, a vertical one only up/down).
Reaching the wall flush isn't a win on its own -- the red car needs to
actually drive at least half its own length past it, out through the exit,
matching every other vehicle staying strictly on the grid.

![Traffic Jam](docs/traffic_jam_static.png)
![Blocked by another vehicle mid-drag](docs/traffic_jam_drag.png)
![One of the harder curated boards](docs/traffic_jam_hard_level.png)

The first 10 levels are hand-picked from a one-time offline search
(`scripts/find_traffic_jam_boards.py`), spanning a verified, exactly-known
1-to-11-move difficulty curve. Past those, boards are generated on the
fly by placing vehicles around the *solved* arrangement and searching
outward for a real starting position some number of moves away
(`src/traffic_jam_solver.py`) -- solvable *by construction*, since every
move a vehicle can make is exactly as legal in reverse.

Why curate the first 10 instead of generating everything on the fly, the
way Water Jug and Hanoi both do? Because it turns out genuinely hard Traffic
Jam boards are rare in a way neither of those games' difficulty runs into:
the win condition only cares where the *target* car ends up, so a huge
number of different arrangements of the *other* vehicles all count as
"solved" too -- across a sweep of thousands of random placements, true
minimum-moves-to-win (the real distance to the *nearest* such arrangement,
not merely to one specific one -- see `traffic_jam_solver.min_moves_to_solved`'s
own docstring for why that distinction matters) essentially never exceeded
4-5 moves. Reaching the harder curated boards took a search with no
real-time budget; on-the-fly generation past level 10 keeps searching for
the best depth it can find in a fraction of a second (usually 1-4) and
keeps growing vehicle count for variety, but doesn't promise to keep
escalating the way the curated levels do.

## Code Breaker

A secret code of hidden colors (repeats allowed), regenerated fresh but
deterministically every level. Drag a color from the palette onto a slot in
the active guess row -- the moment every slot is filled it's scored and
locked in immediately, exactly like every other bundled game's "the drag
itself is the confirm" convention. Feedback pegs next to a scored row work
like the classic code-breaking board game: a black peg for each right color in the
right spot, a white peg for each right color in the wrong spot -- drawn
black-pegs-first specifically so their order never reveals *which* guess
position each one refers to.

![Code Breaker](docs/code_breaker_static.png)
![A few wrong guesses, with feedback pegs, mid-drag](docs/code_breaker_drag.png)

Unlike Water Jug and Traffic Jam, there's no dedicated solver/generator here:
those two need a BFS to *guarantee* solvability (and, for Traffic Jam, to
measure a true minimum-moves difficulty). Code Breaker needs neither -- any
random secret is solvable by exhaustive deduction, and its difficulty is
just how big the code space is (`colors ** length`), not a shortest-path
property. So the code's length (4 up to 6 pegs) and color count (6 up to 8)
both simply grow with the level index, capped well short of the classic
4-peg/6-color game turning into an unreasonably long deduction slog.

## Box Pusher

An open room, a handful of boxes, and one target cell per box. Unlike every
other bundled game, this one isn't drag-based: **WASD** moves the player one
cell (the arrow keys still switch levels, same as everywhere else in the
bundle). Walking into a box pushes it forward one cell if the cell beyond
it is clear, and does nothing (with a shake) if it isn't -- there's no
pulling, so a box shoved into a corner facing the wrong way is stuck there
for good, as in the classic puzzle. Clicking a floor cell right next to the
player is a one-step shortcut for the same move. Only *pushes* count as a
move -- walking to get into position is free, matching how push-puzzle
difficulty is normally measured.

![Box Pusher](docs/box_pusher_static.png)
![One push in](docs/box_pusher_push.png)

Unlike Traffic Jam, Box Pusher's win condition has no ambiguity to correct for:
the box set either exactly equals the target set or it doesn't, so a single
forward search's own distance to that one exact arrangement already is the
true minimum-pushes difficulty, not merely a search target (see
`box_pusher_solver.py`'s own docstring). Levels are still built the same way
as Traffic Jam's, though: place every box exactly on its target (the solved
arrangement) and search *backward* with legal pulls -- the reverse of a
push -- for a real starting position some number of pushes away, which
guarantees a generated board is solvable *by construction*. Room size and
box count both grow with the level index (capped at a 7x6 room and 5
boxes) -- measured empirically (`scripts/tune_box_pusher_difficulty.py`) to be
about as large as a forward push-search can still explore in well under a
second, since -- counterintuitively -- a *bigger* room with a *moderate*
box count can have a far larger search space than a small room packed
almost full of boxes.

## Running from source

Needs Python 3.12+ and [uv](https://docs.astral.sh/uv/), which also installs the pygamine engine from
its submodule.

```bash
git clone --recurse-submodules https://github.com/vectorviolet/logic-games.git
cd logic-games
uv sync
uv run python __main__.py
```

If you forgot `--recurse-submodules`, or the engine folder is out of step after a pull:
`git submodule update --init`.

Tests, code style, bundles, the browser build and releases are in [CONTRIBUTING.md](CONTRIBUTING.md);
how the code fits together is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Where saves live

- **From source** (`uv run python __main__.py`): `saves/save.json` in the repo folder.
- **A packaged build** (the zips and the installer): the user data folder, so an update or an
  uninstall never touches your progress: `%APPDATA%\VectorViolet\logic-games\saves` on
  Windows, `~/Library/Application Support/VectorViolet/logic-games/saves` on macOS and
  `$XDG_DATA_HOME` (default `~/.local/share`)`/VectorViolet/logic-games/saves` on Linux. Saves
  that 0.1.0 wrote inside its own game folder are not moved over.
- **The browser build**: the browser's localStorage (per browser and per site; clearing site
  data clears it).

## Logs

The game writes a log of each session: which puzzles and levels were played, and the traceback if it
crashed. If something goes wrong, send the newest file with your bug report. **Settings > Logs**
opens the folder:

| Running | Folder |
|---|---|
| Windows build | `%APPDATA%\VectorViolet\logic-games\logs` |
| macOS build | `~/Library/Application Support/VectorViolet/logic-games/logs` |
| Linux build | `$XDG_DATA_HOME` (default `~/.local/share`)`/VectorViolet/logic-games/logs` |
| From source | `logs/` in the repo folder |

The newest 10 sessions are kept, and nothing is uploaded. The browser build writes no log files.

## Links

- [Devlog](docs/devlog/README.md): every feature and design decision, with screenshots; [decision records](docs/decisions/README.md)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md) and [architecture](docs/ARCHITECTURE.md)
- [itch.io page](https://umutcanekinci.itch.io/logic-games) and [releases](https://github.com/vectorviolet/logic-games/releases)

## Credits

Sound effects from [Freesound](https://freesound.org) and Kenney's [UI Pack](https://kenney.nl/assets/ui-pack)
(CC0); the font is [Selawik](https://github.com/microsoft/Selawik) (SIL OFL 1.1); the game icon was
generated with OpenAI Codex and post-processed. See [CREDITS.md](CREDITS.md) for every asset, font
and library with its license; it also ships with the game, and the game has a Credits page on its hub.

## Asset sources

Every file under `assets/` is listed in `assets/SOURCES.yaml` with its source:

- **A pack**, given by its slug (for example `kenney-ui-pack`). The entry also gives the file's
  path inside that pack as `original`. Images built from several pack files list them under
  `composited_from` instead. Edited pack files say what changed under `modified`.
- **`own`**, for files made for this game.
- **`unknown`**, for files whose origin or license isn't confirmed yet. Each needs a `todo` that
  says what to do; the credits list them as "not yet verified".

The `packs` section names each pack, its author, URL, license and what the game uses it for.
Each pack's own license text is in `licenses/assets/<slug>.txt`, and every build ships it.

When you add, replace or remove an asset:

1. Update `assets/SOURCES.yaml`, and add `licenses/assets/<slug>.txt` for any new pack.
2. Run `uv run python scripts/gen_credits.py` to regenerate CREDITS.md's asset section. Don't
   edit that section by hand.
3. Run the tests. `tests/test_sources.py` fails if a file is missing from `SOURCES.yaml`, if a
   listed file doesn't exist, if a pack has no license text, or if CREDITS.md is out of date.

Only ship assets whose license allows bundling them in a distributed game; resolve every
`unknown` entry before the next release.

## Author

[Umutcan Ekinci](https://www.linkedin.com/in/umutcanekinci/)

Built with Claude Code as a coding assistant; game design, art direction, playtesting and review by me.

## License

The game's code and its own art (the icon, AI-generated or not) are released under the MIT License;
see [LICENSE](LICENSE). The bundled third-party assets and libraries keep their own licenses,
listed in [CREDITS.md](CREDITS.md).
