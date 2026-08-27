# Water Jug Puzzle

A small pygame-ce puzzle game built around the classic water-jug measuring
problem. Jug 0 always starts full, every other jug starts empty, and you
choose two independent things before you play:

- **Target** — *Free Target* (get a number of liters into any one jug) or
  *Exact Split* (match an exact amount in every jug at once).
- **Mechanic** — *Pour Only* (water only ever moves jug-to-jug, so the total
  is fixed for the whole level) or *Faucet & Drain* (also fill a jug from an
  infinite tap or dump it out completely).

Those two choices combine freely, so there are four ways to play.

![Choose a target](docs/menu_target.png)
![Choose a mechanic](docs/menu_mechanic.png)

## Controls (every mode)

- **Click and drag** a jug onto another jug to pour between them — water
  moves until the source is empty or the target is full.
- In *Faucet & Drain* mode you can also drag a jug onto the **faucet** to
  fill it, or onto the **drain** to empty it (even an empty jug can be
  picked up here, since carrying it to the faucet is the point).
- `R` resets the level, `←`/`→` (or the Prev/Next buttons) switch levels,
  `Esc` (or the Menu button) steps back a screen.

![Free Target, Pour Only](docs/preview.png)
![Exact Split, Pour Only](docs/exact_drag.png)
![Faucet & Drain](docs/fill_drain_drag.png)

## Language

English and Türkçe are both supported -- click the language button in any
screen's corner (or see `src/i18n.py`) to switch; it takes effect
immediately, mid-level included.

![Türkçe](docs/turkish.png)

Adding another language means adding one dict to `src/i18n.py` with the same
keys (and the same `{placeholders}` per key) as the existing ones --
`tests/test_i18n.py` checks both automatically.

## Levels & progress

Every bundled level was checked with a breadth-first search
(`scripts/solve_levels.py`) to make sure it's actually reachable under the
stricter *Pour Only* rule -- *Faucet & Drain* only ever adds moves, so
anything solvable there is automatically solvable there too. Run the script
after adding or editing a level in `src/levels.py`.

Levels unlock one at a time -- solving a level unlocks the next, and the
`Next` button is disabled (and the arrow keys clamped) until you do. Each of
the four target/mechanic combinations tracks its own unlock progress and
per-level best move count, persisted to `saves/save.json`
([pygamine](https://github.com/umutcanekinci/pygamine)'s `SaveStore`), so it
survives between sessions.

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
![A replay that didn't beat the record](docs/best_moves.png)

## Sound

A clink when you pick up a jug, a splash on a successful pour/fill/drain, a
dull thud when you drop one on something that can't take it (an already
full/empty jug, a locked level), and a jingle on solving a level, plus a
click on every menu/button press and a distinct switch sound for the
language toggle -- see `src/audio.py`. Sound files live in `assets/sounds/`
(sources in `ASSETS.md`).

## Game feel

Picking up a jug gives it a little clink and lift; dropping it back gives it
a brief squash, like it's actually landing. A successful pour/fill/drain
sprays a handful of droplets from source to destination; a failed drop (onto
something already full/empty) shakes the jug instead. Solving a level pops
the "Solved!" title in with a bit of overshoot and sets off a small droplet
fountain over each jug. Every button gets a quick press-punch on click --
see `src/particles.py` and the animation state in `src/jug.py`/`src/board.py`.

## Requirements

- Python >= 3.12
- [uv](https://docs.astral.sh/uv/)

## Running

```bash
git clone --recurse-submodules <this repo>
cd water-jug-puzzle
uv run python .
```

(`--recurse-submodules` pulls in [pygamine](https://github.com/umutcanekinci/pygamine),
the small pygame-ce application/ECS toolkit this project is built on. If you
already cloned without it: `git submodule update --init`.)

## Tests

```bash
uv run pytest
uv run python scripts/solve_levels.py
```
