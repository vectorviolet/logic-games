# Traffic Jam levels from a work budget, not a time budget
<!-- index | refs: #40, PR #41 -->

**Date:** 2026-12-10 · **Area:** Level generation · **Issue:** [#40](https://github.com/vectorviolet/logic-games/issues/40) · **PR:** [#41](https://github.com/vectorviolet/logic-games/pull/41)

## Context

`generate_level(index)` is meant to give the same Traffic Jam board for the same level number. Past
the ten hand-picked levels it searches for a good board in 12 attempts, and each attempt was cut
off by a wall-clock budget (0.05 s, via `time.perf_counter()`). A slower or busier machine explored
fewer states and could return a different board or move count. Measured before the fix: generating
levels 10-69 three times in a row on one desktop gave different boards for 24 of the 60 levels. The
determinism test failed twice under load (while several game suites ran at once, and under
`pytest -n auto`).

## Options

- **A, keep the time budget:** simplest, and the cost per level is bounded in seconds. But the board
  is a function of the machine's speed, so the same level differs between players, runs and the
  browser build, and a "best moves" record can't be compared.
- **B, a work budget:** stop each search after expanding a fixed number of states. The result
  depends only on the level number; the time it takes depends on the machine. The count has to be
  chosen so the slowest target (the browser build) stays responsive.
- **C, precompute the levels offline:** ship a table of boards like the curated levels. Fully
  deterministic and instant to load, but it is a new data file to generate, review and keep in
  step with the tuning, and it caps the number of levels at what was precomputed.

## Decision

**B** (chosen by Claude in the issue's brief; the owner then decided to measure the browser load time and tune the budget, and to keep saved bests). Both
solver passes take a `max_nodes` argument; the generator gives each pass `_NODE_BUDGET // vehicle
count` states, because the cost of expanding a state grows with the number of vehicles. The seeded
RNG per index is unchanged. `max_seconds` stays in the solver for the offline scripts, which want a
generous time limit and don't produce shipped levels. C stays possible later if load time ever
matters more than the open-ended level count.

The budget was measured, not guessed. On a desktop, the old 0.025 s pass expanded about 270-820
states on boards with 4-8 extra vehicles and as few as 150-390 with 9. In headless Chrome with the
web build, a first budget of 3000 (about the old desktop cost) took about 2.0-2.4 s per level on a
loaded machine, too slow. `_NODE_BUDGET = 1200` loads indices 10-65 in 0.25-0.45 s on a quiet
machine (up to about 0.9 s when the machine was busy), and it finds the same depths as the old time
budget (mean true depth over levels 10-69 about 1.6, against 1.4-1.9 for the old code across two
runs; 3000 found 2.35 but only at the browser cost above). Desktop generation went from about
0.54 s to about 0.24 s per level. Giving the correction pass a larger share was considered and not
needed: depths did not drop.

## The board change

Procedural levels (indices 10 and up) get different boards than
before; because the old boards were not reproducible anyway, there is no single "old" board for a
level. Saved best move counts are keyed by level number only and are not migrated (owner's decision),
so a saved best for one of these levels may belong to the previous board; the CHANGELOG says so.
Curated levels are unchanged.

## Result

The same level number gives the same board and the same move count on any machine, in any load.
`test_generation_ignores_how_slow_the_clock_runs` patches `time.perf_counter` to jump 1000 s per
reading and still gets identical boards; it fails on the old code.
