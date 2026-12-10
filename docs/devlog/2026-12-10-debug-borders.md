# Debug borders (F2) for the game's own buttons and pieces
<!-- index | refs: #35, PR #39 -->

**Date:** 2026-12-10 · **Area:** Debugging · **Issue:** [#35](https://github.com/vectorviolet/logic-games/issues/35) · **PR:** [#39](https://github.com/vectorviolet/logic-games/pull/39)

## Context

pygamine 2.0.0 added F2 borders: it outlines the objects of a `PanelManager` and labels the one
under the mouse (its ADR 0014). This game has no `PanelManager`; every screen draws its buttons,
cards and pieces by hand, so F2 showed nothing here. The engine offers a hook,
`Application.draw_debug_borders()`, and `Application.debug_lines()` for extra lines in the F1
panel. The owner decided on 2026-12-07 that every game outlines its own objects the same way.

## Options

- **A, each screen lists its rects:** every screen gets a `debug_objects()` that returns named rects
  in draw order, built from the same rects it draws and hit-tests with. One small module
  (`src/debug_borders.py`) draws the list with pygamine's `Debug.draw_borders()`, so the look is
  the engine's: green outlines, the object under the mouse thicker and yellow with its name,
  position and size.
- **B, a separate layout table for the debug view:** a second copy of the positions, in one place.
  It would drift from the real layout the first time a screen changes.
- **C, a `PanelManager` for the whole UI:** the engine would then do all of it, but it means
  rewriting how every screen draws and clicks, far more than this issue asks.

## Decision

**A**, because it uses the rects the game already has, so what F2 shows is what a click hits. Where
a rect was computed inline in a draw method (a Hanoi disk, a Traffic Jam vehicle, the Box Pusher
box and the Traffic Jam board, cells and exit), the computation moved into a small method that the
drawing, the hit test and F2 all call. Nothing in how the game looks or plays changes.

- Outlined: buttons (a disabled one says so in its name), the Menu button, the language toggle,
  hub and wizard cards, the credits panel; Water Jug jugs, faucet and drain; Hanoi pegs and disks;
  Traffic Jam board, cells, exit and vehicles; Code Breaker slots and palette; Box Pusher cells,
  boxes and the player. While the "Solved!" overlay is up only its buttons are outlined, as only
  they take clicks; the same goes for the first-level tutorial, where every click only advances it, so
  only its text box is outlined. A dragged jug, disk or vehicle is outlined where it is drawn, last,
  so the hover label names the piece on top.
- F1 gets the screen name, how many objects F2 outlines, a "Hovered:" line with the object F2
  highlights (the engine's own "Under mouse" line only knows `PanelManager` objects, so it stays "-"
  here) and per-screen counts (cards, jugs and
  liters, disks per peg, boxed-in vehicles, guesses made, boxes on targets, credits scroll).
- No cost while off: the engine calls both hooks only while F2 or F1 is on, and the game keeps no
  list between frames, so with both off nothing runs, nothing is allocated and nothing is drawn.
  `tests/test_debug_borders.py` checks that through the real frame loop.

<table>
<tr>
<td><img src="img/debug-borders/35-hub-f2.png" width="400"><br>The hub with F2: cards and buttons; the card under the mouse is yellow with its name, position and size.</td>
<td><img src="img/debug-borders/35-traffic-jam-f2.png" width="400"><br>Traffic Jam with F2: the board, its 36 cells, the exit and each vehicle.</td>
</tr>
</table>

## Rejected alternatives

- Outlining only what the engine's own panel objects would cover (nothing here): that is the
  issue.
- Outlining Code Breaker's small feedback dots and the particles: too small to read and not
  clickable; the F1 panel shows the particle count instead.

## Result

F1 and F2 work alone and together on every screen:

<img src="img/debug-borders/35-hanoi-f1-f2.png" width="640">

## Revisit if

- A screen moves to a `PanelManager`: the engine then outlines it by itself and its `debug_objects()`
  can go.
