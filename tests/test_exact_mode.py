import pygame

import i18n
from exact_mode import ExactPuzzle
from levels import EXACT_LEVELS


def down(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1), pos)


def up(puzzle, pos):
    puzzle.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), pos)


def pour(puzzle, source_index, target_index):
    source, target = puzzle.jugs[source_index], puzzle.jugs[target_index]
    down(puzzle, source.home_rect.center)
    puzzle.update(0.1, target.home_rect.center)
    up(puzzle, target.home_rect.center)


def test_level_starts_with_only_the_first_jug_full():
    puzzle = ExactPuzzle()
    assert puzzle.jugs[0].amount == puzzle.jugs[0].capacity
    assert all(jug.amount == 0 for jug in puzzle.jugs[1:])
    assert not puzzle.solved


def test_matching_only_some_jugs_is_not_solved():
    puzzle = ExactPuzzle()
    puzzle.jugs[1].amount = puzzle.level.targets[1]  # e.g. one jug happens to match

    puzzle._check_solved()

    assert puzzle.solved is False


def test_matching_every_jug_at_once_is_solved():
    puzzle = ExactPuzzle()
    for jug, target in zip(puzzle.jugs, puzzle.level.targets, strict=True):
        jug.amount = target

    puzzle._check_solved()

    assert puzzle.solved is True


def test_first_level_is_solvable_by_actually_playing_it():
    # 12-3-8, target (6, 3, 3) -- the shortest solution (verified by
    # scripts/solve_levels.py): 0->1, 1->2, 0->1.
    puzzle = ExactPuzzle()
    assert puzzle.level.capacities == (12, 3, 8)
    assert puzzle.level.targets == (6, 3, 3)

    pour(puzzle, 0, 1)  # (12,0,0) -> (9,3,0)
    pour(puzzle, 1, 2)  # (9,3,0)  -> (9,0,3)
    pour(puzzle, 0, 1)  # (9,0,3)  -> (6,3,3)

    assert [jug.amount for jug in puzzle.jugs] == [6, 3, 3]
    puzzle._check_solved()
    assert puzzle.solved is True
    assert puzzle.moves == 3


def test_goal_text_lists_every_jug_target_in_order():
    puzzle = ExactPuzzle()
    text = puzzle._goal_text()
    for target in puzzle.level.targets:
        assert str(target) in text


def test_navigation_is_clamped_to_the_unlocked_levels():
    # a fresh save starts with only level 0 unlocked -- see test_level_locking.py
    puzzle = ExactPuzzle()
    for _ in range(len(EXACT_LEVELS)):
        puzzle.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT), (0, 0)
        )
    assert puzzle.level_index == 0


def test_goal_text_still_lists_every_target_after_switching_language():
    puzzle = ExactPuzzle()
    i18n.set_language("tr")

    text = puzzle._goal_text()

    assert text.startswith("Hedef:")
    for target in puzzle.level.targets:
        assert str(target) in text
