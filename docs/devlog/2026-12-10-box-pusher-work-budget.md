# Box Pusher levels from a work budget, not a time budget
<!-- index | refs: #42, PR #43 -->

**Date:** 2026-12-10 · **Area:** Level generation · **Issue:** [#42](https://github.com/vectorviolet/logic-games/issues/42)

## Context

Same bug as Traffic Jam's (#40, fixed in PR #41): `generate_level(index)` must give the same Box
Pusher board for the same level number, but each candidate board was verified with a wall-clock
budget (0.1 s, `time.perf_counter()`). A slower or busier machine, or the browser build, explored
fewer states and could accept or reject a different candidate. Measured before the fix: generating
levels 0-99 twice in a row on one desktop gave different boards for 2 of the 100 levels (8 and 9),
and the difference grows on a loaded machine. Every Box Pusher level is generated; there are no
hand-made ones, so none are protected.

## Options

- **A, keep the time budget:** the board depends on the machine. Rejected.
- **B, a work budget:** `min_pushes_to_solve()` stops after expanding a fixed number of states
  (`max_nodes`). The result depends only on the level number. Same approach as #41.
- **C, precompute the levels:** deterministic and instant, but a new data file to generate and
  keep in step, and it caps the number of levels.

## Decision

**B**, with the owner's rules from #41: saved bests are not migrated, and the budget is tuned so
the worst browser load stays under about a second. `_VERIFY_NODES = 150` replaces
`_VERIFY_SECONDS = 0.1`. `max_seconds` stays in the solver for offline scripts and tests.

The count was measured, not guessed. In headless Chrome (the web build, via
`pygamine.devtools.web_smoke`, with a temporary timing print that is not in the PR), generation
for 11 sample indices between 0 and 100 took:

| budget | mean | worst |
|---|---|---|
| 50 | 0.24 s | 0.65 s |
| 100 | 0.37 s | 0.50 s |
| 150 | 0.48 s | 0.69 s |
| 200 | 0.62 s | 0.92 s |
| 300 | 0.88 s | 1.34 s |

150 keeps the worst load clear of a second. The difficulty (real minimum pushes, levels 0-99,
`scripts/tune_box_pusher_difficulty.py`'s measure) was a mean of 4.79 with the old time budget,
and 3.65, 4.12, 4.31, 4.57, 4.94 for budgets 50, 100, 150, 200, 400. 150 is slightly easier (about
10%) than the old average; 200 is closer, but its worst browser load is close to the limit. The
owner chose 150 to keep the worst browser load well under 1 s and accepted the easier boards. Desktop generation of
levels 0-99 went from 0.70 s to 0.35 s per level on average (the machine was not quiet: other
test runs were going).

## The board change

Of levels 0-99, 32 get a different board than the old code produced (7, 8, 9, 11, 21, 29, 35, 40,
42, 44, 45, 48, 49, 53, 56, 58, 59, 61, 62, 70, 77, 78, 79, 81, 84, 87, 88, 90, 92, 94, 96, 99).
Because the old boards were not reproducible anyway, there is no single old board for a level.
Saved best push counts are keyed by level number and are not migrated, so a best for one of these
levels may belong to the previous board; the CHANGELOG says so.

## Result

The same level number gives the same board on any machine, in any load.
`test_generation_ignores_how_slow_the_clock_runs` patches `time.perf_counter` to jump 1000 s per
reading and still gets identical boards; it fails on the old code.
