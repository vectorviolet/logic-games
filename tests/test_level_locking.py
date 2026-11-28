"""Board-level integration of progress.py: level 0 is always playable,
later levels stay locked (clamped navigation + a disabled Next button)
until the one before them is solved, and the win overlay reports a
best-move count once one exists."""

import pygame
from pygamine import SaveStore

from board import PuzzleBoard
from classic_mode import ClassicPuzzle
from levels import CLASSIC_LEVELS
from progress import Progress


def isolated_progress(tmp_path) -> Progress:
    return Progress(SaveStore("save", directory=str(tmp_path)))


def down(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


def pour(puzzle, source_index, target_index):
    source, target = puzzle.jugs[source_index], puzzle.jugs[target_index]
    down(puzzle, source.home_rect.center)
    puzzle.update(0.1, target.home_rect.center)
    up(puzzle, target.home_rect.center)


def solve_level_0(puzzle):
    # 12-3-8, target 6: 0->1, 1->2, 0->1 leaves (6, 3, 3) -- 3 moves.
    pour(puzzle, 0, 1)
    pour(puzzle, 1, 2)
    pour(puzzle, 0, 1)
    assert puzzle.solved is True


def test_a_new_puzzle_starts_with_only_level_0_unlocked(tmp_path):
    puzzle = ClassicPuzzle(progress=isolated_progress(tmp_path))
    assert puzzle._unlocked_count == 1
    assert puzzle.level_index == 0


def test_the_next_button_is_disabled_while_level_0_is_unsolved(tmp_path):
    puzzle = ClassicPuzzle(progress=isolated_progress(tmp_path))
    next_button = next(b for b in puzzle._buttons() if b.label_key == "next_button")
    assert next_button.disabled is True


def test_clicking_a_disabled_next_button_does_nothing(tmp_path):
    puzzle = ClassicPuzzle(progress=isolated_progress(tmp_path))
    next_button = next(b for b in puzzle._buttons() if b.label_key == "next_button")

    down(puzzle, next_button.rect.center)

    assert puzzle.level_index == 0


def test_solving_level_0_unlocks_and_allows_navigating_to_level_1(tmp_path):
    puzzle = ClassicPuzzle(progress=isolated_progress(tmp_path))
    solve_level_0(puzzle)

    assert puzzle._unlocked_count == 2

    down(
        puzzle,
        next(
            b for b in puzzle._overlay_buttons() if b.label_key == "next_level_button"
        ).rect.center,
    )

    assert puzzle.level_index == 1


def test_progress_survives_into_a_brand_new_puzzle_instance(tmp_path):
    shared_progress = isolated_progress(tmp_path)
    first = ClassicPuzzle(progress=shared_progress)
    solve_level_0(first)

    second = ClassicPuzzle(progress=shared_progress)

    assert second._unlocked_count == 2
    down(second, second._buttons()[2].rect.center)  # Next >
    assert second.level_index == 1


def test_first_solve_of_a_level_is_reported_as_a_new_best(tmp_path):
    puzzle = ClassicPuzzle(progress=isolated_progress(tmp_path))
    solve_level_0(puzzle)
    assert puzzle._is_new_best is True
    assert puzzle._best_moves_for_level == puzzle.moves


def test_replaying_worse_than_the_recorded_best_is_not_a_new_best(tmp_path):
    shared_progress = isolated_progress(tmp_path)
    first = ClassicPuzzle(progress=shared_progress)
    solve_level_0(first)
    best = first.moves

    replay = ClassicPuzzle(progress=shared_progress)
    # take a deliberately wasteful extra round trip before the real solve
    pour(replay, 0, 1)
    pour(replay, 1, 0)
    solve_level_0(replay)

    assert replay.moves > best
    assert replay._is_new_best is False
    assert replay._best_moves_for_level == best


def test_the_prev_button_is_disabled_on_the_first_level(tmp_path):
    puzzle = ClassicPuzzle(progress=isolated_progress(tmp_path))
    prev_button = next(b for b in puzzle._buttons() if b.label_key == "prev_button")
    assert prev_button.disabled is True


def test_clicking_a_disabled_prev_button_does_nothing(tmp_path):
    puzzle = ClassicPuzzle(progress=isolated_progress(tmp_path))
    prev_button = next(b for b in puzzle._buttons() if b.label_key == "prev_button")

    down(puzzle, prev_button.rect.center)

    assert puzzle.level_index == 0


def test_the_prev_button_is_enabled_after_moving_off_the_first_level(tmp_path):
    shared_progress = isolated_progress(tmp_path)
    puzzle = ClassicPuzzle(progress=shared_progress)
    solve_level_0(puzzle)
    down(
        puzzle,
        next(
            b for b in puzzle._overlay_buttons() if b.label_key == "next_level_button"
        ).rect.center,
    )
    assert puzzle.level_index == 1

    prev_button = next(b for b in puzzle._buttons() if b.label_key == "prev_button")

    assert prev_button.disabled is False


def test_finishing_every_curated_level_unlocks_a_generated_one_beyond_it(tmp_path):
    # levels are procedurally generated forever past LEVELS (see
    # level_generator.py) -- there's no "you've reached the end" state to
    # get stuck at; solving the last curated level unlocks the next one
    # exactly like any other.
    shared_progress = isolated_progress(tmp_path)
    curated_count = len(CLASSIC_LEVELS)
    for i in range(curated_count):  # unlock and "finish" every curated level
        shared_progress.record_solve(
            "classic",
            "pour",
            level_index=i,
            moves=1,
            total_levels=PuzzleBoard._UNBOUNDED_LEVEL_COUNT,
        )
    puzzle = ClassicPuzzle(progress=shared_progress)
    puzzle._load_level(curated_count - 1)
    assert puzzle._unlocked_count == curated_count + 1


def test_solving_the_last_curated_level_for_real_unlocks_past_it(tmp_path):
    # regression: _record_win() used to pass len(LEVELS) as progress's
    # total_levels cap instead of the unbounded constant _load_level() uses
    # -- solving the last curated level would then silently cap unlocked at
    # len(LEVELS), so the next (generated) level could never actually be
    # reached through real play, even though direct Progress calls (as in
    # the test above) looked fine.
    shared_progress = isolated_progress(tmp_path)
    curated_count = len(CLASSIC_LEVELS)
    for i in range(curated_count - 1):
        shared_progress.record_solve(
            "classic",
            "pour",
            level_index=i,
            moves=1,
            total_levels=PuzzleBoard._UNBOUNDED_LEVEL_COUNT,
        )
    puzzle = ClassicPuzzle(progress=shared_progress)
    puzzle._load_level(curated_count - 1)

    puzzle.moves = 5
    puzzle._record_win()  # the exact method play triggers on a winning move

    assert puzzle._unlocked_count == curated_count + 1

    next_button = next(b for b in puzzle._buttons() if b.label_key == "next_button")
    assert next_button.disabled is False

    down(puzzle, next_button.rect.center)

    assert puzzle.level_index == curated_count
    assert (
        puzzle.level not in CLASSIC_LEVELS
    )  # a generated level, not a repeat of a curated one
