import pygame
import pytest
from pygamine import SaveStore

import audio
from progress import Progress
from box_pusher_board import BoxPusherBoard


def isolated_progress(tmp_path) -> Progress:
    return Progress(SaveStore("save", directory=str(tmp_path)))


def key_down(board, key):
    board.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key), (0, 0))


def click(board, pos):
    board.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


@pytest.fixture
def sounds(monkeypatch):
    played = []
    monkeypatch.setattr(audio, "play", played.append)
    return played


def test_a_fresh_board_starts_with_the_player_off_every_box():
    board = BoxPusherBoard()
    assert board.player not in board.boxes
    assert board.boxes != board.targets


def test_level_0_starts_with_one_box():
    board = BoxPusherBoard()
    assert len(board.targets) == 1


def test_box_count_grows_with_level_and_is_capped():
    board = BoxPusherBoard()
    board._unlocked_count = 1_000_000
    counts = []
    for level in (0, 5, 10, 20, 500):
        board.level_index = level
        board._setup_level_content()
        counts.append(len(board.targets))
    assert counts == sorted(counts)
    assert counts[-1] <= 5


def test_walking_into_an_empty_cell_moves_the_player_and_costs_no_move(sounds):
    board = BoxPusherBoard()
    pr, pc = board.player
    # find a direction that's neither a wall nor a box
    for delta in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        dest = (pr + delta[0], pc + delta[1])
        if dest not in board.walls and dest not in board.boxes:
            board._try_move(delta)
            assert board.player == dest
            assert board.moves == 0
            assert "clink" in sounds
            return
    pytest.fail("no free adjacent cell found -- room too cramped for this test")


def test_pushing_a_box_into_a_clear_cell_moves_both_and_counts_as_one_move(sounds):
    board = BoxPusherBoard()
    box = next(iter(board.boxes))
    br, bc = box
    # stand directly behind the box and push it forward
    for delta in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        behind = (br - delta[0], bc - delta[1])
        beyond = (br + delta[0], bc + delta[1])
        if (
            behind in board.walls
            or behind in board.boxes
            or beyond in board.walls
            or beyond in board.boxes
        ):
            continue
        board.player = behind
        board._try_move(delta)
        assert board.player == box
        assert beyond in board.boxes
        assert box not in board.boxes
        assert board.moves == 1
        assert "click" in sounds
        return
    pytest.fail("no legal push direction found for this board's box")


def test_pushing_a_box_against_a_wall_is_rejected(sounds):
    board = BoxPusherBoard()
    # directly place a box one cell below the top wall, regardless of
    # whatever this level's own generated layout happens to look like, so
    # the rejection case doesn't depend on the generator having put a box
    # near a wall on this particular level
    box = (1, 2)
    board.boxes = frozenset({box})
    board.targets = frozenset(
        {(1, 3)}
    )  # anything other than `box`, so it isn't pre-solved
    board.player = (2, 2)  # directly behind the box, pushing it up into the wall

    board._try_move((-1, 0))

    assert board.boxes == frozenset({box})
    assert board.moves == 0
    assert "error" in sounds
    assert board._shake_box == box


def test_wasd_moves_the_player():
    board = BoxPusherBoard()
    pr, pc = board.player
    key_map = {
        pygame.K_w: (-1, 0),
        pygame.K_s: (1, 0),
        pygame.K_a: (0, -1),
        pygame.K_d: (0, 1),
    }
    for key, delta in key_map.items():
        dest = (pr + delta[0], pc + delta[1])
        if dest not in board.walls and dest not in board.boxes:
            key_down(board, key)
            assert board.player == dest
            return
    pytest.fail("no free adjacent cell found for any WASD direction")


def test_arrow_keys_still_switch_levels_not_the_player(tmp_path):
    progress = isolated_progress(tmp_path)
    progress.record_solve("box_pusher", "classic", 0, 5, total_levels=1_000_000)
    board = BoxPusherBoard(progress=progress)

    key_down(board, pygame.K_RIGHT)

    assert board.level_index == 1
    assert board.moves == 0  # level 1 reloaded fresh -- not a player step


def test_clicking_an_adjacent_floor_cell_steps_there():
    board = BoxPusherBoard()
    pr, pc = board.player
    for delta in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        dest = (pr + delta[0], pc + delta[1])
        if dest not in board.walls and dest not in board.boxes:
            click(board, board._cell_center(dest))
            assert board.player == dest
            return
    pytest.fail("no free adjacent cell found")


def test_clicking_a_non_adjacent_cell_does_nothing():
    board = BoxPusherBoard()
    before = board.player
    click(
        board, board._cell_center((0, 0))
    )  # the corner -- a wall, and not adjacent either
    assert board.player == before


def test_a_fresh_save_locks_everything_past_level_0(tmp_path):
    board = BoxPusherBoard(progress=isolated_progress(tmp_path))
    assert board._unlocked_count == 1
    next_button = next(b for b in board._buttons() if b.label_key == "next_button")
    assert next_button.disabled is True


def test_progress_is_tracked_separately_from_other_games(tmp_path):
    progress = isolated_progress(tmp_path)
    board = BoxPusherBoard(progress=progress)
    assert board.MODE_KEY == "box_pusher"
    assert progress.unlocked_count("hanoi", "classic", total_levels=1_000_000) == 1
    assert progress.unlocked_count("box_pusher", "classic", total_levels=1_000_000) == 1


def test_solving_the_level_records_the_win(tmp_path):
    progress = isolated_progress(tmp_path)
    board = BoxPusherBoard(progress=progress)
    # level 0 has exactly one box/target -- push it there one axis at a
    # time, teleporting the player to the pushing side directly each step
    # (only push mechanics and win-detection are under test here, not
    # pathfinding, which test_clicking_an_adjacent_floor_cell_steps_there
    # already covers). Always legal in an open room with no interior
    # walls, since every cell between two interior floor cells is itself
    # interior floor.
    box = next(iter(board.boxes))
    target = next(iter(board.targets))
    for axis in (0, 1):
        while box[axis] != target[axis]:
            step = 1 if target[axis] > box[axis] else -1
            delta = (step, 0) if axis == 0 else (0, step)
            board.player = (box[0] - delta[0], box[1] - delta[1])
            board._try_move(delta)
            box = next(iter(board.boxes))

    assert board.solved is True
    assert board.moves > 0
    assert board._unlocked_count == 2


def test_draw_runs_without_error_headless():
    import settings

    board = BoxPusherBoard()
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    board.update(0.016, (0, 0))
    board.draw(surface, (0, 0))


def test_draw_runs_without_error_mid_shake():
    import settings

    board = BoxPusherBoard()
    board._shake_box = next(iter(board.boxes))
    board._shake_t = 0.2
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    for _ in range(5):
        board.update(0.016, (0, 0))
        board.draw(surface, (0, 0))
