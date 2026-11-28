import pygame
import pytest
from pygamine import SaveStore

import audio
from code_breaker_board import CodeBreakerBoard, score_guess
from progress import Progress


def isolated_progress(tmp_path) -> Progress:
    return Progress(SaveStore("save", directory=str(tmp_path)))


def down(board, pos):
    board.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(board, pos):
    board.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


def drag_color_to_slot(board, color_index, slot_index):
    down(board, board._palette_rect(color_index).center)
    target = board._slot_rect(slot_index).center
    board.update(0.1, target)
    up(board, target)


def submit_guess(board, colors):
    for slot_index, color in enumerate(colors):
        drag_color_to_slot(board, color, slot_index)


@pytest.fixture
def sounds(monkeypatch):
    played = []
    monkeypatch.setattr(audio, "play", played.append)
    return played


# -- scoring -----------------------------------------------------------------


def test_all_black_when_guess_exactly_matches_secret():
    assert score_guess([0, 1, 2, 3], [0, 1, 2, 3]) == (4, 0)


def test_no_pegs_when_nothing_in_the_guess_appears_in_the_secret():
    assert score_guess([0, 0, 0, 0], [1, 1, 1, 1]) == (0, 0)


def test_repeated_colors_dont_overcount_white_pegs():
    # secret has two 0s; guess has three 0s, none in the right spot --
    # white count must be capped by how many 0s the secret actually has left
    assert score_guess([0, 0, 1, 2], [2, 0, 0, 0]) == (1, 2)


def test_mix_of_black_and_white_pegs():
    assert score_guess([1, 2, 3, 4], [1, 3, 2, 5]) == (1, 2)


# -- level lifecycle ------------------------------------------------------


def test_level_0_starts_with_4_pegs_and_6_colors():
    board = CodeBreakerBoard()
    assert board._code_length() == 4
    assert board._color_count() == 6
    assert len(board.secret) == 4
    assert all(0 <= c < 6 for c in board.secret)


def test_code_length_grows_with_level_index_and_is_capped():
    board = CodeBreakerBoard()
    board._unlocked_count = 1_000_000
    lengths = []
    for level in (0, 4, 8, 12, 500):
        board.level_index = level
        board._setup_level_content()
        lengths.append(board._code_length())
    assert lengths == sorted(lengths)
    assert lengths[-1] <= 6


def test_color_count_grows_with_level_index_and_is_capped():
    board = CodeBreakerBoard()
    board._unlocked_count = 1_000_000
    counts = []
    for level in (0, 3, 6, 9, 500):
        board.level_index = level
        board._setup_level_content()
        counts.append(board._color_count())
    assert counts == sorted(counts)
    assert counts[-1] <= 8


def test_generation_is_deterministic_for_the_same_level():
    board = CodeBreakerBoard()
    first = list(board.secret)
    board._load_level(0)
    assert board.secret == first


# -- dragging / guessing ---------------------------------------------------


def test_dragging_a_color_onto_a_slot_fills_it(sounds):
    board = CodeBreakerBoard()
    drag_color_to_slot(board, 2, 0)
    assert board.guess[0] == 2
    assert "click" in sounds


def test_picking_up_a_filled_slot_clears_it():
    board = CodeBreakerBoard()
    drag_color_to_slot(board, 2, 0)
    down(board, board._slot_rect(0).center)
    assert board.guess[0] is None
    assert board._drag_color == 2


def test_dropping_over_open_space_cancels_the_drag_silently(sounds):
    board = CodeBreakerBoard()
    down(board, board._palette_rect(0).center)
    board.update(0.1, (0, 0))
    up(board, (0, 0))
    assert board.guess == [None] * len(board.secret)
    assert sounds == ["clink"]


def test_completing_a_wrong_guess_scores_it_and_opens_a_fresh_row():
    board = CodeBreakerBoard()
    wrong = [(c + 1) % board._color_count() for c in board.secret]
    submit_guess(board, wrong)
    assert board.moves == 1
    assert len(board.history) == 1
    assert board.history[0][0] == wrong
    assert board.guess == [None] * len(board.secret)
    assert board.solved is False


def test_completing_the_exact_secret_solves_it(sounds):
    board = CodeBreakerBoard()
    submit_guess(board, board.secret)
    assert board.solved is True
    assert board.moves == 1
    assert board.history[-1][1] == len(board.secret)
    assert "solved" in sounds


def test_solving_records_the_win_and_keeps_the_winning_row_visible():
    board = CodeBreakerBoard()
    submit_guess(board, board.secret)
    assert board.guess == board.secret


# -- progress ---------------------------------------------------------------


def test_a_fresh_save_locks_everything_past_level_0(tmp_path):
    board = CodeBreakerBoard(progress=isolated_progress(tmp_path))
    assert board._unlocked_count == 1
    next_button = next(b for b in board._buttons() if b.label_key == "next_button")
    assert next_button.disabled is True


def test_solving_unlocks_the_next_level(tmp_path):
    progress = isolated_progress(tmp_path)
    board = CodeBreakerBoard(progress=progress)
    submit_guess(board, board.secret)
    assert board._unlocked_count == 2


def test_progress_is_tracked_separately_from_other_games(tmp_path):
    progress = isolated_progress(tmp_path)
    board = CodeBreakerBoard(progress=progress)
    assert board.MODE_KEY == "code_breaker"
    assert progress.unlocked_count("hanoi", "classic", total_levels=1_000_000) == 1
    assert (
        progress.unlocked_count("code_breaker", "classic", total_levels=1_000_000) == 1
    )


# -- drawing ------------------------------------------------------------


def test_draw_runs_without_error_headless():
    import settings

    board = CodeBreakerBoard()
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    board.update(0.016, (0, 0))
    board.draw(surface, (0, 0))  # smoke test: must not raise


def test_draw_runs_without_error_mid_drag():
    import settings

    board = CodeBreakerBoard()
    down(board, board._palette_rect(0).center)
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    for _ in range(5):
        board.update(0.016, (600, 300))
        board.draw(surface, (600, 300))


def test_draw_runs_without_error_with_a_full_row_of_history():
    import settings

    board = CodeBreakerBoard()
    surface = pygame.Surface((settings.VIRTUAL_W, settings.VIRTUAL_H))
    for _ in range(_VISIBLE_ROWS_PLUS_A_FEW := 12):
        wrong = [(c + 1) % board._color_count() for c in board.secret]
        submit_guess(board, wrong)
        board.update(0.016, (0, 0))
        board.draw(surface, (0, 0))
