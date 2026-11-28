import pygame
import pytest
from pygamine import SaveStore

import audio
from hanoi_board import HanoiBoard
from progress import Progress


def isolated_progress(tmp_path) -> Progress:
    return Progress(SaveStore("save", directory=str(tmp_path)))


def down(board, pos):
    board.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(board, pos):
    board.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


def move(board, source_peg, target_peg):
    down(board, board._disk_center(source_peg, len(board.pegs[source_peg]) - 1))
    board.update(0.1, board._peg_hit_rect(target_peg).center)
    up(board, board._peg_hit_rect(target_peg).center)


@pytest.fixture
def sounds(monkeypatch):
    played = []
    monkeypatch.setattr(audio, "play", played.append)
    return played


def test_a_fresh_board_stacks_every_disk_on_the_first_peg_largest_first():
    board = HanoiBoard()
    assert board.pegs[1] == []
    assert board.pegs[2] == []
    assert board.pegs[0] == sorted(board.pegs[0], reverse=True)
    assert len(board.pegs[0]) == board._disk_count()


def test_level_0_starts_with_three_disks():
    board = HanoiBoard()
    assert board._disk_count() == 3


def test_disk_count_grows_by_one_per_level():
    board = HanoiBoard()
    board._unlocked_count = 1_000_000  # bypass locking to inspect later levels directly
    for level in range(5):
        board.level_index = level
        board._setup_level_content()
        assert board._disk_count() == 3 + level


def test_disk_count_is_capped_so_it_never_becomes_unplayable():
    board = HanoiBoard()
    board._unlocked_count = 1_000_000
    board.level_index = 500
    board._setup_level_content()
    assert board._disk_count() <= 8


def test_a_legal_move_onto_an_empty_peg_moves_the_top_disk(sounds):
    board = HanoiBoard()
    top_disk = board.pegs[0][-1]

    move(board, 0, 1)

    assert board.pegs[1] == [top_disk]
    assert top_disk not in board.pegs[0]
    assert board.moves == 1
    assert "click" in sounds


def test_a_legal_move_onto_a_larger_disk_is_allowed():
    board = HanoiBoard()
    move(board, 0, 1)  # smallest disk onto empty peg 1
    move(board, 0, 2)  # next-smallest onto empty peg 2
    # now move peg 1's disk (smallest) onto peg 2's disk (larger) -- legal
    top_of_2_before = board.pegs[2][-1]
    smallest = board.pegs[1][-1]

    move(board, 1, 2)

    assert board.pegs[2] == [top_of_2_before, smallest]
    assert board.pegs[1] == []


def test_dropping_a_bigger_disk_onto_a_smaller_one_is_rejected(sounds):
    board = HanoiBoard()
    move(board, 0, 1)  # peg 1 now holds the smallest disk
    before = [list(p) for p in board.pegs]

    move(board, 0, 1)  # peg 0's new top disk is bigger than peg 1's -- illegal

    assert [list(p) for p in board.pegs] == before
    assert board.moves == 1  # unchanged from the first, legal move
    assert "error" in sounds


def test_a_rejected_move_shakes_the_disk_it_tried_to_place():
    board = HanoiBoard()
    move(board, 0, 1)

    move(board, 0, 1)  # illegal, see above

    assert board._shake is not None


def test_dropping_a_disk_back_on_its_own_peg_is_a_silent_no_op(sounds):
    board = HanoiBoard()
    before = [list(p) for p in board.pegs]

    move(board, 0, 0)

    assert [list(p) for p in board.pegs] == before
    assert board.moves == 0
    assert sounds == ["clink"]  # just the pickup -- no error, no shake trigger


def test_releasing_over_open_space_cancels_without_a_sound(sounds):
    board = HanoiBoard()
    down(board, board._disk_center(0, len(board.pegs[0]) - 1))
    board.update(0.1, (0, 0))  # far from every peg
    up(board, (0, 0))

    assert board.moves == 0
    assert sounds == ["clink"]


def test_clicking_an_empty_peg_picks_up_nothing():
    board = HanoiBoard()
    down(board, board._peg_hit_rect(1).center)  # peg 1 starts empty
    assert board._drag_peg is None


def test_solving_moves_every_disk_to_the_last_peg_three_disk_optimal_solution():
    board = HanoiBoard()
    assert board._disk_count() == 3
    # the textbook 7-move optimal solution for 3 disks (source=0, aux=1, dest=2)
    for source, target in [(0, 2), (0, 1), (2, 1), (0, 2), (1, 0), (1, 2), (0, 2)]:
        move(board, source, target)

    assert board.solved is True
    assert board.moves == 7


def test_goal_text_reports_the_optimal_move_count():
    board = HanoiBoard()
    assert "7" in board._goal_text()  # 2**3 - 1


def test_winning_plays_solved_sound_and_starts_the_pop_in(sounds):
    board = HanoiBoard()
    for source, target in [(0, 2), (0, 1), (2, 1), (0, 2), (1, 0), (1, 2), (0, 2)]:
        move(board, source, target)

    assert "solved" in sounds
    assert board._win_started_ms is not None


def test_a_fresh_save_locks_everything_past_level_0(tmp_path):
    board = HanoiBoard(progress=isolated_progress(tmp_path))
    assert board._unlocked_count == 1
    next_button = next(b for b in board._buttons() if b.label_key == "next_button")
    assert next_button.disabled is True


def test_solving_unlocks_the_next_level(tmp_path):
    progress = isolated_progress(tmp_path)
    board = HanoiBoard(progress=progress)
    for source, target in [(0, 2), (0, 1), (2, 1), (0, 2), (1, 0), (1, 2), (0, 2)]:
        move(board, source, target)

    assert board._unlocked_count == 2


def test_progress_is_tracked_separately_from_water_jug_modes(tmp_path):
    progress = isolated_progress(tmp_path)
    board = HanoiBoard(progress=progress)
    assert board.MODE_KEY == "hanoi"
    assert progress.unlocked_count("classic", "pour", total_levels=1_000_000) == 1
    assert progress.unlocked_count("hanoi", "classic", total_levels=1_000_000) == 1


def test_draw_runs_without_error_headless():
    import settings

    board = HanoiBoard()
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    board.update(0.016, (0, 0))
    board.draw(surface, (0, 0))  # smoke test: must not raise


def test_draw_runs_without_error_mid_drag():
    import settings

    board = HanoiBoard()
    down(board, board._disk_center(0, len(board.pegs[0]) - 1))
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    for _ in range(5):
        board.update(0.016, (600, 300))
        board.draw(surface, (600, 300))
