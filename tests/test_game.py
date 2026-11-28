import pygame
import pytest

from box_pusher_board import BoxPusherBoard
from classic_mode import ClassicPuzzle
from code_breaker_board import CodeBreakerBoard
from exact_mode import ExactPuzzle
from game import Game
from hanoi_board import HanoiBoard


@pytest.fixture
def game():
    return Game()


def click(screen, card_key, mouse_setter):
    card = next(c for c in screen._cards if c.key == card_key)
    mouse_setter(card.rect.center)
    screen.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), card.rect.center
    )


def test_starts_on_the_hub(game):
    assert game.state == Game.STATE_HUB
    assert game.puzzle is None


def test_choosing_water_jug_advances_to_the_target_menu(game):
    game._choose_game("water_jug")
    assert game.state == Game.STATE_TARGET
    assert game.puzzle is None


def test_choosing_hanoi_goes_straight_to_play(game):
    game._choose_game("hanoi")
    assert game.state == Game.STATE_PLAY
    assert isinstance(game.puzzle, HanoiBoard)


def test_choosing_code_breaker_goes_straight_to_play(game):
    game._choose_game("code_breaker")
    assert game.state == Game.STATE_PLAY
    assert isinstance(game.puzzle, CodeBreakerBoard)


def test_choosing_box_pusher_goes_straight_to_play(game):
    game._choose_game("box_pusher")
    assert game.state == Game.STATE_PLAY
    assert isinstance(game.puzzle, BoxPusherBoard)


def test_choosing_a_target_advances_to_the_mechanic_menu(game):
    game._choose_game("water_jug")
    game._choose_target("classic")
    assert game.state == Game.STATE_MECHANIC
    assert game.puzzle is None


@pytest.mark.parametrize(
    "target_key, puzzle_cls", [("classic", ClassicPuzzle), ("exact", ExactPuzzle)]
)
@pytest.mark.parametrize(
    "mechanic_key, expected_fill_drain", [("pour", False), ("fill_drain", True)]
)
def test_every_combination_of_target_and_mechanic_builds_the_right_puzzle(
    game, target_key, puzzle_cls, mechanic_key, expected_fill_drain
):
    game._choose_game("water_jug")
    game._choose_target(target_key)
    game._choose_mechanic(mechanic_key)

    assert game.state == Game.STATE_PLAY
    assert isinstance(game.puzzle, puzzle_cls)
    assert game.puzzle.allow_fill_drain is expected_fill_drain


def test_escape_while_playing_water_jug_returns_to_the_hub(game):
    game._choose_game("water_jug")
    game._choose_target("classic")
    game._choose_mechanic("pour")

    game.on_exit_request()

    assert game.state == Game.STATE_HUB
    assert game.puzzle is None


def test_escape_while_playing_hanoi_returns_to_the_hub(game):
    game._choose_game("hanoi")

    game.on_exit_request()

    assert game.state == Game.STATE_HUB
    assert game.puzzle is None


def test_escape_while_playing_code_breaker_returns_to_the_hub(game):
    game._choose_game("code_breaker")

    game.on_exit_request()

    assert game.state == Game.STATE_HUB
    assert game.puzzle is None


def test_escape_while_playing_box_pusher_returns_to_the_hub(game):
    game._choose_game("box_pusher")

    game.on_exit_request()

    assert game.state == Game.STATE_HUB
    assert game.puzzle is None


def test_escape_on_the_mechanic_menu_goes_back_to_target_menu_not_hub(game):
    game._choose_game("water_jug")
    game._choose_target("classic")

    game.on_exit_request()

    assert game.state == Game.STATE_TARGET


def test_escape_on_the_target_menu_goes_back_to_the_hub_not_quit(game):
    game._choose_game("water_jug")

    game.on_exit_request()

    assert game.state == Game.STATE_HUB


def test_puzzle_board_menu_button_returns_all_the_way_to_the_hub(game):
    game._choose_game("water_jug")
    game._choose_target("exact")
    game._choose_mechanic("fill_drain")
    game.mouse.position = game.puzzle._menu_button_rect().center

    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))

    assert game.state == Game.STATE_HUB
    assert game.puzzle is None


def test_hanoi_menu_button_also_returns_to_the_hub(game):
    game._choose_game("hanoi")
    game.mouse.position = game.puzzle._menu_button_rect().center

    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))

    assert game.state == Game.STATE_HUB
    assert game.puzzle is None


def test_code_breaker_menu_button_also_returns_to_the_hub(game):
    game._choose_game("code_breaker")
    game.mouse.position = game.puzzle._menu_button_rect().center

    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))

    assert game.state == Game.STATE_HUB
    assert game.puzzle is None


def test_box_pusher_menu_button_also_returns_to_the_hub(game):
    game._choose_game("box_pusher")
    game.mouse.position = game.puzzle._menu_button_rect().center

    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))

    assert game.state == Game.STATE_HUB
    assert game.puzzle is None


def test_clicking_through_the_whole_water_jug_wizard_via_handle_event(game):
    game.mouse.position = game.hub_screen._cards[0].rect.center  # water_jug
    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))
    assert game.state == Game.STATE_TARGET

    game.mouse.position = game.target_screen._cards[1].rect.center  # exact
    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))
    assert game.state == Game.STATE_MECHANIC

    game.mouse.position = game.mechanic_screen._cards[1].rect.center  # fill_drain
    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))

    assert game.state == Game.STATE_PLAY
    assert isinstance(game.puzzle, ExactPuzzle)
    assert game.puzzle.allow_fill_drain is True


def test_clicking_hanoi_on_the_hub_via_handle_event(game):
    game.mouse.position = game.hub_screen._cards[1].rect.center  # hanoi

    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))

    assert game.state == Game.STATE_PLAY
    assert isinstance(game.puzzle, HanoiBoard)


def test_clicking_code_breaker_on_the_hub_via_handle_event(game):
    game.mouse.position = game.hub_screen._cards[3].rect.center  # code_breaker

    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))

    assert game.state == Game.STATE_PLAY
    assert isinstance(game.puzzle, CodeBreakerBoard)


def test_clicking_box_pusher_on_the_hub_via_handle_event(game):
    game.mouse.position = game.hub_screen._cards[4].rect.center  # box_pusher

    game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))

    assert game.state == Game.STATE_PLAY
    assert isinstance(game.puzzle, BoxPusherBoard)


def test_update_and_draw_run_without_error_in_every_state(game):
    game.draw()
    game.update()

    game._choose_game("water_jug")
    game.draw()
    game.update()

    game._choose_target("classic")
    game.draw()
    game.update()

    game._choose_mechanic("pour")
    game.update()
    game.draw()


def test_update_and_draw_run_without_error_while_playing_hanoi(game):
    game._choose_game("hanoi")
    game.update()
    game.draw()


def test_update_and_draw_run_without_error_while_playing_code_breaker(game):
    game._choose_game("code_breaker")
    game.update()
    game.draw()


def test_update_and_draw_run_without_error_while_playing_box_pusher(game):
    game._choose_game("box_pusher")
    game.update()
    game.draw()
