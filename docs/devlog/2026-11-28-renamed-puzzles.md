# Renamed the trademarked puzzles
<!-- index | refs: #2, PR #10 -->

**Date:** 2026-11-28 · **Area:** Naming · **Issue:** [#2](https://github.com/vectorviolet/logic-games/issues/2) · **PR:** [#10](https://github.com/vectorviolet/logic-games/pull/10)

## Context

Three of the five puzzles carried names that are trademarks of other companies: Rush Hour
(ThinkFun), Mastermind (Hasbro) and Sokoban (Thinking Rabbit). The repo is going public with the
0.2.0 release, and a public game that sells or ships under those names invites a takedown. The
mechanics themselves are not what is protected, so the puzzles can stay as they are.

## Options

1. **Generic names.** Describe what the puzzle is (Sliding Cars, Color Code, Push Boxes).
   Safe, but bland, and hard to tell apart from the descriptions on the hub cards.
2. **Drop the three puzzles.** Safest, but it throws away three finished games with verified
   levels, generators and solvers, and leaves the bundle with only two.
3. **Short owner-picked names.** Keep the games and give each a short, memorable name that
   says what you do.

## Decision

The owner picked option 3, with these names:

| Old name | New name (English) | New name (Turkish) |
| --- | --- | --- |
| Rush Hour | Traffic Jam | Trafik Sıkışıklığı |
| Mastermind | Code Breaker | Şifre Kırıcı |
| Sokoban | Box Pusher | Kutu İtici |

Water Jug Puzzle and Tower of Hanoi keep their names (generic puzzle names), and the game title
stays "Logic Games". The Turkish names are proposals that wait for the owner's approval.

Rejected: keeping the old names with a "not affiliated with" notice. A disclaimer does not make a
trademarked name usable.

## Save migration

Players of 0.1.0 have saves keyed by the old game ids (`"rush_hour:classic"`, and
`_tutorials_seen` entries such as `"sokoban"`). Resetting them would throw away progress, so
`Progress` maps the old ids to the new ones every time it loads. If an old and a new entry both
exist, the better of each value is kept (more levels unlocked, fewer moves per level). The next
save writes only the new ids. Tests cover this with fixture saves that use the old keys.

## Result

The hub, every puzzle screen and the README use the new names, and a test fails if any
player-visible string (English or Turkish) or README line contains one of the old names. The
README screenshots were retaken with `scripts/capture_screenshots.py`.

| Before | After |
| --- | --- |
| ![The hub before the rename](img/hub-before.png) | ![The hub after the rename](img/hub-after.png) |
