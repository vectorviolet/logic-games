"""The mouse cursor: its three states and hotspots (checked against the sprite
pixels), registration at startup, and which state each screen picks."""

import pygame
import pytest
from pygamine.app.mouse import Mouse

import audio
from box_pusher_board import BoxPusherBoard
from choice_screen import CREDITS_BUTTON
from classic_mode import ClassicPuzzle
from code_breaker_board import CodeBreakerBoard
from credits_screen import BACK_BUTTON
from cursors import CURSOR_STATES, GRAB, HAND, POINTER
from game import Game
from hanoi_board import HanoiBoard
from traffic_jam_board import TrafficJamBoard, _cell_center
from traffic_jam_solver import Vehicle
from tutorial import Tutorial, TutorialStep


@pytest.fixture(autouse=True)
def _silent(monkeypatch):
    monkeypatch.setattr(audio, "play", lambda *_args, **_kwargs: None)


def sprite(name: str) -> pygame.Surface:
    return pygame.image.load(CURSOR_STATES[name][0])


def opaque(image: pygame.Surface) -> list[tuple[int, int]]:
    width, height = image.get_size()
    return [
        (x, y)
        for y in range(height)
        for x in range(width)
        if image.get_at((x, y)).a > 128
    ]


def down(screen, pos):
    screen.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(screen, pos):
    screen.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


# -- the states and their hotspots ----------------------------------------------


def test_the_three_states_are_defined_and_their_images_load():
    assert set(CURSOR_STATES) == {POINTER, HAND, GRAB}
    for name in CURSOR_STATES:
        assert sprite(name).get_size() == (32, 32)


@pytest.mark.parametrize("name", [POINTER, HAND, GRAB])
def test_every_hotspot_is_on_an_opaque_pixel(name):
    assert CURSOR_STATES[name][1] in opaque(sprite(name))


def test_the_pointer_hotspot_is_the_arrows_tip():
    # the tip is the opaque pixel closest to the top-left corner
    best = min(x + y for x, y in opaque(sprite(POINTER)))
    assert sum(CURSOR_STATES[POINTER][1]) == best


def test_the_hand_hotspot_is_the_fingertip():
    points = opaque(sprite(HAND))
    top = min(y for _, y in points)
    finger = [x for x, y in points if y == top]
    hot_x, hot_y = CURSOR_STATES[HAND][1]
    assert min(finger) <= hot_x <= max(finger)
    assert hot_y - top <= 1


def test_the_grab_hotspot_is_the_palm_center():
    points = opaque(sprite(GRAB))
    xs = [x for x, _ in points]
    ys = [y for _, y in points]
    hot_x, hot_y = CURSOR_STATES[GRAB][1]
    assert abs(hot_x - (min(xs) + max(xs)) / 2) <= 1
    assert abs(hot_y - (min(ys) + max(ys)) / 2) <= 1


# -- registration -----------------------------------------------------------------


def test_game_registers_the_states_once_at_startup_with_pygamines_defaults(
    monkeypatch,
):
    calls = []
    original = Mouse.set_cursors

    def spy(self, states, **options):
        calls.append((states, options))
        original(self, states, **options)

    monkeypatch.setattr(Mouse, "set_cursors", spy)
    game = Game()
    assert calls == [(CURSOR_STATES, {"initial": POINTER})]
    assert game.mouse.cursor_state == POINTER


# -- which state a screen picks --------------------------------------------------------


def test_the_game_sets_the_state_the_active_screen_picks_every_frame():
    game = Game()
    game.mouse.position = game.hub_screen._cards[0].rect.center
    game.update()
    assert game.mouse.cursor_state == HAND
    game.mouse.position = (5, 700)
    game.update()
    assert game.mouse.cursor_state == POINTER


def test_the_game_picks_the_state_on_the_credits_page_and_while_dragging():
    game = Game()
    game._open_credits()
    game.mouse.position = BACK_BUTTON.center
    game.update()
    assert game.mouse.cursor_state == HAND
    game._choose_game("hanoi")
    board = game.puzzle
    disk = board._disk_center(0, len(board.pegs[0]) - 1)
    game.mouse.position = disk
    down(board, disk)
    game.update()
    assert game.mouse.cursor_state == GRAB


def test_menu_screens_show_a_hand_over_buttons_and_cards_only():
    game = Game()
    hub = game.hub_screen
    assert hub.cursor_state(hub._cards[1].rect.center) == HAND
    assert hub.cursor_state(CREDITS_BUTTON.center) == HAND
    assert hub.cursor_state(hub._language_toggle.rect.center) == HAND
    assert hub.cursor_state((640, 40)) == POINTER
    credits_page = game.credits_screen
    assert credits_page.cursor_state(BACK_BUTTON.center) == HAND
    assert credits_page.cursor_state((640, 100)) == POINTER


def test_hanoi_hand_over_a_peg_with_disks_grab_while_dragging():
    board = HanoiBoard()
    disk = board._disk_center(0, len(board.pegs[0]) - 1)
    empty_peg = board._peg_hit_rect(1).center
    assert board.cursor_state(disk) == HAND
    assert board.cursor_state(empty_peg) == POINTER
    assert board.cursor_state((10, 700)) == POINTER
    down(board, disk)
    assert board.cursor_state(disk) == GRAB
    assert board.cursor_state((10, 700)) == GRAB  # wherever the mouse is
    board.update(0.1, empty_peg)
    up(board, empty_peg)
    assert board.cursor_state(empty_peg) == HAND  # the disk moved onto it


def test_water_jug_hand_over_a_jug_grab_while_dragging_and_hand_on_buttons():
    board = ClassicPuzzle(on_menu=lambda: None)
    full = board.jugs[0]
    empty = board.jugs[1]
    assert board.cursor_state(full.home_rect.center) == HAND
    assert board.cursor_state(empty.home_rect.center) == POINTER  # nothing to pour
    assert board.cursor_state(board._menu_button_rect().center) == HAND
    prev = next(b for b in board._buttons() if b.label_key == "prev_button")
    assert prev.disabled
    assert board.cursor_state(prev.rect.center) == POINTER
    reset = next(b for b in board._buttons() if b.label_key == "reset_button")
    assert board.cursor_state(reset.rect.center) == HAND
    down(board, full.home_rect.center)
    assert board.cursor_state(reset.rect.center) == GRAB  # grab wins over a button
    up(board, (5, 700))
    assert board.cursor_state((5, 700)) == POINTER


def test_the_solved_overlay_buttons_are_hands_and_the_playfield_is_not():
    board = ClassicPuzzle()
    jug = board.jugs[0].home_rect.center
    board.solved = True
    assert board.cursor_state(board._overlay_buttons()[0].rect.center) == HAND
    assert board.cursor_state(jug) == POINTER


def test_a_tutorial_keeps_the_pointer_everywhere():
    board = HanoiBoard()
    board._tutorial = Tutorial([TutorialStep((100, 100), "hanoi_tutorial_drag")])
    assert board.cursor_state(board._disk_center(0, 0)) == POINTER
    assert board.cursor_state(board._menu_button_rect().center) == POINTER


def test_traffic_jam_hand_over_a_vehicle_that_can_slide_grab_while_dragging():
    board = TrafficJamBoard()
    board.vehicles = [Vehicle("H", 2), Vehicle("V", 2)]
    board.positions = [(2, 0), (4, 5)]
    board.visual = [_cell_center(*pos) for pos in board.positions]
    pos = tuple(_cell_center(4, 5))
    assert board.cursor_state(pos) == HAND
    down(board, pos)
    assert board.cursor_state((10, 700)) == GRAB


def test_traffic_jam_a_boxed_in_vehicle_only_shakes_so_it_stays_a_pointer():
    # the same layout as the board test where the target has no room either way
    board = TrafficJamBoard()
    board.vehicles = [Vehicle("H", 2), Vehicle("V", 2)]
    board.positions = [(2, 0), (1, 2)]
    board.visual = [_cell_center(*pos) for pos in board.positions]
    assert board._vehicle_range(0)[0] == board._vehicle_range(0)[1]
    assert board.cursor_state(tuple(_cell_center(2, 0))) == POINTER
    assert board.cursor_state(tuple(_cell_center(1, 2))) == HAND  # this one slides


def test_code_breaker_hand_on_a_palette_color_and_grab_while_dragging():
    board = CodeBreakerBoard()
    palette = board._palette_rect(0).center
    slot = board._slot_rect(0).center
    assert board.cursor_state(palette) == HAND
    assert board.cursor_state(slot) == POINTER  # an empty slot
    down(board, palette)
    assert board.cursor_state(slot) == GRAB
    board.update(0.1, slot)
    up(board, slot)
    assert board.cursor_state(slot) == HAND  # the slot now holds a color


def test_box_pusher_hand_on_the_cells_the_player_can_step_to():
    board = BoxPusherBoard()
    pr, pc = board.player
    states = []
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        cell = (pr + dr, pc + dc)
        expected = POINTER if cell in board.walls else HAND
        assert board.cursor_state(board._cell_rect(cell).center) == expected
        states.append(expected)
    assert HAND in states
    assert board.cursor_state(board._cell_rect((pr + 2, pc + 2)).center) == POINTER
    assert board.cursor_state(board._cell_rect(board.player).center) == POINTER


def test_box_pusher_a_box_that_cannot_be_pushed_stays_a_pointer():
    board = BoxPusherBoard()
    pr, pc = board.player
    board.walls = frozenset()
    box, beyond = (pr, pc + 1), (pr, pc + 2)
    board.boxes = frozenset({box})
    center = board._cell_rect(box).center
    assert board.cursor_state(center) == HAND  # free cell behind it: a push
    board.walls = frozenset({beyond})
    assert board.cursor_state(center) == POINTER  # wall behind it
    board.walls = frozenset()
    board.boxes = frozenset({box, beyond})
    assert board.cursor_state(center) == POINTER  # another box behind it
