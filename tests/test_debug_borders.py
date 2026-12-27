"""F2's outlines and F1's lines for the game's hand-drawn screens (see
src/debug_borders.py): every screen lists the rects it already draws and clicks
with, the engine draws them only while F2 is on, and F1 and F2 work alone and
together on every screen."""

import pygame
import pytest
from pygamine import Debug

import credits_screen as credits_screen_module
import settings
import tutorial as tutorial_module
from debug_borders import debug_object, draw_borders
from game import Game
from tutorial import Tutorial

GREEN = Debug.GIZMO_COLOR
YELLOW = Debug.HOVER_COLOR


@pytest.fixture
def game(monkeypatch):
    game = Game()
    # the engine reads the real mouse every frame; the tests place it themselves
    monkeypatch.setattr(game.mouse, "update", lambda: None)
    return game


def names(screen):
    return [obj.name for obj in screen.debug_objects()]


def rect_of(screen, name):
    return next(obj.rect for obj in screen.debug_objects() if obj.name == name)


def canvas():
    return pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))


def press_key(key):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))


def run_frame(game):
    """One real main-loop frame (the one the engine runs in `run()`)."""
    game._frame()


def all_screens(game):
    """Every screen of the game, as (label, a function that shows it)."""

    def target():
        game._return_to_hub()
        game._choose_game("water_jug")

    def mechanic():
        target()
        game._choose_target("classic")

    def menu_page(open_page):
        def show():
            game._return_to_hub()
            open_page()

        return show

    def water_jug(fill_drain):
        def show():
            mechanic()
            game._choose_mechanic("fill_drain" if fill_drain else "pour")

        return show

    def direct(key):
        def show():
            game._return_to_hub()
            game._choose_game(key)

        return show

    def solved():
        direct("hanoi")()
        game.puzzle.solved = True

    return [
        ("hub", game._return_to_hub),
        ("target", target),
        ("mechanic", mechanic),
        ("credits", menu_page(game._open_credits)),
        ("settings", menu_page(game._open_settings)),
        ("water jug pour", water_jug(False)),
        ("water jug fill/drain", water_jug(True)),
        ("hanoi", direct("hanoi")),
        ("traffic jam", direct("traffic_jam")),
        ("code breaker", direct("code_breaker")),
        ("box pusher", direct("box_pusher")),
        ("solved overlay", solved),
    ]


# -- what each screen outlines ----------------------------------------------------


def test_choice_screen_outlines_its_own_rects(game):
    hub = game.hub_screen
    objects = {obj.name: obj.rect for obj in hub.debug_objects()}
    for card in hub._cards:
        assert objects[f"card {card.key}"] == card.rect
    assert objects["credits button"] == pygame.Rect(28, 24, 170, 40)
    assert objects["language toggle"] == hub._language_toggle.rect
    # the wizard's screens have no credits button
    assert "credits button" not in names(game.target_screen)


def test_credits_screen_outlines_panel_and_buttons(game):
    credits_screen = game.credits_screen
    assert names(credits_screen) == [
        "panel",
        "text area",
        "back button",
        "language toggle",
    ]
    assert rect_of(credits_screen, "back button") == credits_screen_module.BACK_BUTTON
    assert rect_of(credits_screen, "panel") == credits_screen_module.PANEL


def test_puzzle_buttons_are_the_rects_a_click_uses(game):
    game._choose_game("hanoi")
    puzzle = game.puzzle
    outlined = {
        obj.name.removesuffix(" (disabled)"): obj.rect for obj in puzzle.debug_objects()
    }
    for button in puzzle._buttons():
        assert outlined[f"button {button.label_key}"] == button.rect
    assert rect_of(puzzle, "menu button") == puzzle._menu_button_rect()
    puzzle.solved = True
    shown = names(puzzle)
    assert "button restart_button" in shown
    assert "button prev_button" not in shown  # the overlay replaces the row
    assert not any(name.startswith("peg") for name in shown)  # under the veil


def test_disabled_button_is_named_as_such(game):
    game._choose_game("hanoi")
    # level 1: Prev is disabled
    assert "button prev_button (disabled)" in names(game.puzzle)


def test_water_jug_outlines_jugs_and_faucet(game):
    game._choose_game("water_jug")
    game._choose_target("classic")
    game._choose_mechanic("fill_drain")
    puzzle = game.puzzle
    for jug in puzzle.jugs:
        assert rect_of(puzzle, f"jug {jug.index} ({jug.amount}/{jug.capacity} L)") == (
            jug.home_rect
        )
    assert rect_of(puzzle, "faucet") == puzzle.faucet_rect
    assert rect_of(puzzle, "drain") == puzzle.drain_rect
    game._choose_mechanic("pour")
    assert "faucet" not in names(game.puzzle)


def test_hanoi_disks_are_drawn_where_the_outline_is(game):
    game._choose_game("hanoi")
    puzzle = game.puzzle
    surface = canvas()
    puzzle.draw(surface, (-100, -100))
    top_disk = rect_of(puzzle, "disk 1")
    # the disk's border is drawn in JUG_OUTLINE on exactly this rect's edge
    assert surface.get_at((top_disk.centerx, top_disk.top)) == pygame.Color(
        *settings.JUG_OUTLINE
    )
    assert surface.get_at((top_disk.centerx, top_disk.top - 3)) != pygame.Color(
        *settings.JUG_OUTLINE
    )
    assert sum(1 for name in names(puzzle) if name.startswith("peg")) == 3
    assert sum(1 for name in names(puzzle) if name.startswith("disk")) == 3


def test_hanoi_dragged_disk_follows_its_own_position(game):
    game._choose_game("hanoi")
    puzzle = game.puzzle
    puzzle._handle_playfield_mouse_down(puzzle._disk_center(0, 2))
    puzzle._drag_pos = pygame.Vector2(600, 300)
    assert rect_of(puzzle, "disk 1 (dragged)").center == (600, 300)
    assert sum(1 for name in names(puzzle) if name.startswith("disk")) == 3


def test_traffic_jam_outlines_board_cells_and_vehicles(game):
    game._choose_game("traffic_jam")
    puzzle = game.puzzle
    shown = names(puzzle)
    assert shown.count("board") == 1
    assert sum(name.startswith("cell ") for name in shown) == 36
    assert "exit" in shown
    assert "target vehicle" in shown
    assert sum("vehicle" in name for name in shown) == len(puzzle.vehicles)
    # a press on the target vehicle's outline picks it (same geometry as the click)
    target = rect_of(puzzle, "target vehicle")
    assert puzzle._vehicle_at(target.center) == 0


def test_code_breaker_outlines_slots_and_palette(game):
    game._choose_game("code_breaker")
    puzzle = game.puzzle
    shown = names(puzzle)
    length = len(puzzle.secret)
    assert sum(name.startswith("guess slot") for name in shown) == length
    assert sum(name.startswith("palette") for name in shown) == puzzle._colors_count
    assert rect_of(puzzle, "guess slot 0") == puzzle._slot_rect(0)
    assert rect_of(puzzle, "palette 0") == puzzle._palette_rect(0)
    puzzle.history.append(([0] * length, 0, 0))
    puzzle.history.append(([0] * length, 0, 0))
    shown = names(puzzle)
    assert sum(name.startswith("row ") for name in shown) == 2 * length
    assert rect_of(puzzle, "guess slot 0").top > rect_of(puzzle, "row 1 slot 0").top


def test_box_pusher_outlines_cells_boxes_and_player(game):
    game._choose_game("box_pusher")
    puzzle = game.puzzle
    shown = names(puzzle)
    cells = sum(name.split(" ")[0] in ("wall", "floor", "target") for name in shown)
    assert cells == puzzle.width * puzzle.height
    assert sum(name.startswith("box ") for name in shown) == len(puzzle.boxes)
    row, col = next(iter(puzzle.boxes))
    assert puzzle._cell_rect((row, col)).contains(rect_of(puzzle, f"box {row},{col}"))
    assert rect_of(puzzle, "player").center == puzzle._cell_center(puzzle.player)


def test_every_outline_has_a_unique_name_per_screen(game):
    for label, show in all_screens(game):
        show()
        shown = names(game._screen())
        assert len(shown) == len(set(shown)), label


# -- drawing ---------------------------------------------------------------------


def test_hovered_object_is_thick_yellow_and_the_rest_green():
    surface = canvas()
    surface.fill((0, 0, 0))
    objects = [
        debug_object("a", pygame.Rect(100, 100, 80, 60)),
        debug_object("b", pygame.Rect(300, 300, 80, 60)),
    ]
    draw_borders(surface, objects, (120, 120))
    assert surface.get_at((140, 100)) == pygame.Color(*YELLOW)
    assert surface.get_at((140, 101)) == pygame.Color(*YELLOW)  # width 2
    assert surface.get_at((340, 300)) == pygame.Color(*GREEN)
    assert surface.get_at((340, 301)) == pygame.Color(0, 0, 0)  # width 1


def test_nothing_hovered_draws_no_yellow():
    surface = canvas()
    surface.fill((0, 0, 0))
    draw_borders(surface, [debug_object("a", pygame.Rect(10, 10, 50, 50))], (900, 600))
    assert surface.get_at((30, 10)) == pygame.Color(*GREEN)
    assert not any(
        surface.get_at((x, 10)) == pygame.Color(*YELLOW) for x in range(10, 60)
    )


def test_debug_object_copies_the_rect():
    rect = pygame.Rect(1, 2, 3, 4)
    obj = debug_object("a", rect)
    rect.x = 50
    assert obj.rect == pygame.Rect(1, 2, 3, 4)


# -- F1 and F2 through the real frame loop -------------------------------------------


def test_nothing_is_built_or_drawn_while_both_are_off(game, monkeypatch):
    calls = []
    for screen in (game.hub_screen, game.credits_screen):
        monkeypatch.setattr(
            type(screen), "debug_objects", lambda self: calls.append("objects")
        )
        monkeypatch.setattr(
            type(screen), "debug_lines", lambda self: calls.append("lines")
        )
    monkeypatch.setattr(Debug, "draw_borders", lambda *a: calls.append("borders"))
    monkeypatch.setattr(Debug, "draw_rect", lambda *a, **k: calls.append("rect"))
    for _ in range(3):
        run_frame(game)
    assert calls == []
    assert game._debug_panel is None  # the panel object is not even created


def test_f2_draws_borders_and_f2_again_stops_them(game):
    game.mouse.position = (-100, -100)
    run_frame(game)
    assert game.window.get_at(game.hub_screen._cards[0].rect.topleft) != pygame.Color(
        *GREEN
    )
    card = game.hub_screen._cards[0].rect
    press_key(pygame.K_F2)
    run_frame(game)
    assert game._show_debug_borders
    assert game.window.get_at((card.centerx, card.top)) == pygame.Color(*GREEN)
    press_key(pygame.K_F2)
    run_frame(game)
    assert game.window.get_at((card.centerx, card.top)) != pygame.Color(*GREEN)


def test_hover_highlights_the_card_under_the_mouse(game):
    card = game.hub_screen._cards[1].rect
    game.mouse.position = card.center
    press_key(pygame.K_F2)
    run_frame(game)
    assert game.window.get_at((card.centerx, card.top)) == pygame.Color(*YELLOW)
    other = game.hub_screen._cards[0].rect
    assert game.window.get_at((other.centerx, other.top)) == pygame.Color(*GREEN)


@pytest.mark.parametrize(
    "keys", [(pygame.K_F1,), (pygame.K_F2,), (pygame.K_F1, pygame.K_F2)]
)
def test_f1_and_f2_alone_and_together_on_every_screen(game, keys):
    game.mouse.position = (640, 360)
    for key in keys:
        press_key(key)
    for label, show in all_screens(game):
        show()
        for _ in range(2):
            run_frame(game)
        if pygame.K_F1 in keys:
            assert game._debug_panel is not None, f"no F1 panel on {label}"
            assert game.debug_lines()[0] == f"Screen: {game.state}", label
        else:
            assert game._debug_panel is None, label
        if pygame.K_F2 in keys:
            green = pygame.mask.from_threshold(game.window, GREEN, (1, 1, 1, 255))
            assert green.count() > 0, f"no F2 outline on {label}"


def test_f1_lines_name_the_screen_and_what_it_holds(game):
    game.mouse.position = (-100, -100)
    lines = game.debug_lines()
    assert lines[0] == "Screen: hub"
    assert "Outlined objects: 7" in lines  # 5 cards, credits button, toggle
    assert "Cards: 5" in lines
    game._choose_game("box_pusher")
    lines = game.debug_lines()
    assert lines[0] == "Screen: play"
    assert any(line.startswith("Boxes: ") for line in lines)
    assert "Level: 1 (unlocked 1)" in lines


def test_every_screen_gives_f1_lines(game):
    for label, show in all_screens(game):
        show()
        lines = game.debug_lines()
        assert lines and all(isinstance(line, str) for line in lines), label


def test_f1_names_the_hovered_object_like_f2(game):
    card = game.hub_screen._cards[2]
    game.mouse.position = card.rect.center
    assert "Hovered: card traffic_jam" in game.debug_lines()
    game.mouse.position = (-100, -100)
    assert "Hovered: -" in game.debug_lines()
    game._choose_game("hanoi")
    game.mouse.position = game.puzzle._menu_button_rect().center
    assert "Hovered: menu button" in game.debug_lines()


def test_dragged_water_jug_is_outlined_where_it_is_drawn(game):
    game._choose_game("water_jug")
    game._choose_target("classic")
    game._choose_mechanic("pour")
    puzzle = game.puzzle
    jug = puzzle.jugs[0]
    assert not any("dragged" in name for name in names(puzzle))
    puzzle._handle_playfield_mouse_down(jug.home_rect.center)
    jug.pos = pygame.Vector2(700, 300)
    shown = puzzle._debug_playfield_objects()
    assert shown[-1].name == "jug 0 (dragged)"  # on top, so hover picks it
    assert shown[-1].rect.center == (700, 300)
    assert shown[-1].rect.size == jug.home_rect.size
    # the home slot (the drop target) stays outlined too
    assert any(obj.rect == jug.home_rect for obj in shown[:-1])


def test_dragged_traffic_jam_vehicle_is_the_last_vehicle_listed(game):
    game._choose_game("traffic_jam")
    puzzle = game.puzzle
    puzzle._drag_index = 1
    listed = [obj.name for obj in puzzle._debug_playfield_objects()]
    assert listed[-1] == "vehicle 1"
    assert listed.count("vehicle 1") == 1
    assert "target vehicle" in listed[:-1]


def test_active_tutorial_outlines_only_its_box(game):
    game._choose_game("hanoi")
    puzzle = game.puzzle
    puzzle._tutorial = Tutorial(puzzle._tutorial_steps())
    shown = puzzle.debug_objects()
    assert [obj.name for obj in shown] == ["tutorial box"]
    assert shown[0].rect == puzzle._tutorial.box_rect(puzzle.font, puzzle.font_small)
    # the box is where the tutorial draws its border
    surface = canvas()
    puzzle.draw(surface, (-100, -100))
    box = shown[0].rect
    ring = pygame.Color(*tutorial_module._RING_COLOR)
    assert surface.get_at((box.centerx, box.top)) == ring
    puzzle._tutorial.skip()
    assert "tutorial box" not in names(puzzle)
    assert "menu button" in names(puzzle)
