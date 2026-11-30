# A game mouse cursor with pointer, hand and grab
<!-- index | refs: #32, PR #33 -->

**Date:** 2026-11-30 · **Area:** UI, Art · **Issue:** [#32](https://github.com/vectorviolet/logic-games/issues/32)

## Context

The game showed the operating system's plain arrow everywhere. Issue #32 asks for a cursor that
fits the game and tells the player what a click does. pygamine 0.2 now has a hardware cursor with
named states (`Mouse.set_cursors`, its ADR 0011): the operating system draws it, so it never lags
a frame behind the mouse, and pygamine scales it with the window.

## Options

Four sets from Kenney's Cursor Pack (CC0), each with a pointer, a hand for hover and a closed hand
for dragging, shown here at 2x on the game's background and on a button:

![The four candidate sets](img/custom-cursor/32-candidates.png)

- **A, Outline:** the pack's default outline style, 32x32, a clear black outline.
- **B, Basic:** the same shapes without the outline; it blurs into a light button.
- **C, Outline thin:** a slimmer arrow and hand, the closed hand is a small fist.
- **D, Outline small:** the same shapes, smaller; hard to see at 1280x720.

## Decision

**A (Outline, Default)**, picked by the owner: `pointer_c.png`, `hand_point.png` and
`hand_closed.png`, all three states. The outline keeps it readable on the dark gradient and on the
lighter buttons.

- `pointer` over anything that does nothing; the hotspot is the arrow's tip, (3, 3).
- `hand` over anything a click acts on: buttons, the language toggle, hub and mode cards, a piece
  that can be picked up (a jug with water, or any jug with a faucet and drain; the top disk's peg; a
  car or truck that can slide; a palette color or a filled slot), and, in Box Pusher, the cells the
  player can step to, or push a box into. The hotspot is the fingertip, (10, 3). A disabled button, a boxed-in car or a stuck box (a
  click only shakes it) and the tutorial overlay stay a pointer.
- `grab` while a piece is dragged, wherever the mouse is; the hotspot is the middle of the palm,
  (16, 16). Box Pusher has no drag, so it never shows it.

Each screen answers `cursor_state(mouse_pos)` from what it already knows (the same hit tests the
click handlers use), and `Game.update()` asks the active screen once per frame, the one place that
sets the state. `tests/test_cursors.py` checks every hotspot against the sprite's pixels.

![The hand over a hub card](img/custom-cursor/32-hand-hub.png)
![The hand over a disk that can be picked up](img/custom-cursor/32-hand-hanoi.png)
![The closed hand while dragging a disk](img/custom-cursor/32-grab-hanoi.png)

(The pictures draw the cursor into the frame to show it; the real one is drawn by the operating
system, so the README's screenshots and the preview GIF still show none.)

## Rejected alternatives

- Drawing the cursor in the game's own frame: it lags a frame and freezes when the game stalls.
- A fixed whole-number scale (`integer_scale`): the cursor would jump between sizes while the
  window is resized. The default follows the window; the soft edge at 1.5x is acceptable (measured
  below).
- A hand only over draggable pieces: buttons and cards are clickable too, so the hand means
  "click here" everywhere.

## Result

pygamine's default scaling, measured with `pygame.mouse.get_cursor()` in a real window: **32x32
at 1280 wide, 48x48 at 1920, 96x96 at 3840** (the same size relative to the game at every window
size). On the web pygamine's default applies (a software cursor drawn in the frame, since color
cursors are not verified there), so the owner should look at it in the browser build.
