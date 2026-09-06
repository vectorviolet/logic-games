from pygamine import SaveStore

from progress import Progress


def make_progress(tmp_path) -> Progress:
    return Progress(SaveStore("save", directory=str(tmp_path)))


def test_a_fresh_save_has_only_the_first_level_unlocked(tmp_path):
    progress = make_progress(tmp_path)
    assert progress.unlocked_count("classic", "pour", total_levels=7) == 1


def test_a_fresh_save_has_no_recorded_best(tmp_path):
    progress = make_progress(tmp_path)
    assert progress.best_moves("classic", "pour", 0) is None


def test_solving_a_level_unlocks_the_next_one(tmp_path):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=0, moves=5, total_levels=7)
    assert progress.unlocked_count("classic", "pour", total_levels=7) == 2


def test_solving_records_the_move_count_as_the_best(tmp_path):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=0, moves=5, total_levels=7)
    assert progress.best_moves("classic", "pour", 0) == 5


def test_a_worse_solve_does_not_overwrite_a_better_best(tmp_path):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=0, moves=3, total_levels=7)

    is_new_best = progress.record_solve("classic", "pour", level_index=0, moves=8, total_levels=7)

    assert is_new_best is False
    assert progress.best_moves("classic", "pour", 0) == 3


def test_a_better_solve_overwrites_the_best_and_reports_new_best(tmp_path):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=0, moves=8, total_levels=7)

    is_new_best = progress.record_solve("classic", "pour", level_index=0, moves=3, total_levels=7)

    assert is_new_best is True
    assert progress.best_moves("classic", "pour", 0) == 3


def test_an_equal_or_first_solve_counts_as_a_new_best(tmp_path):
    progress = make_progress(tmp_path)
    assert progress.record_solve("classic", "pour", level_index=0, moves=5, total_levels=7) is True


def test_unlocking_never_exceeds_the_total_level_count(tmp_path):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=6, moves=10, total_levels=7)
    assert progress.unlocked_count("classic", "pour", total_levels=7) == 7


def test_solving_a_later_level_does_not_relock_by_re_solving_an_earlier_one(tmp_path):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=3, moves=4, total_levels=7)
    progress.record_solve("classic", "pour", level_index=0, moves=1, total_levels=7)

    assert progress.unlocked_count("classic", "pour", total_levels=7) == 5


def test_each_target_mode_and_mechanic_combination_tracks_progress_independently(tmp_path):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=0, moves=3, total_levels=7)

    assert progress.unlocked_count("classic", "pour", total_levels=7) == 2
    assert progress.unlocked_count("classic", "fill_drain", total_levels=7) == 1
    assert progress.unlocked_count("exact", "pour", total_levels=7) == 1


def test_progress_persists_across_separate_progress_instances_backed_by_the_same_store(tmp_path):
    make_progress(tmp_path).record_solve("exact", "fill_drain", level_index=1, moves=6, total_levels=7)

    reloaded = make_progress(tmp_path)

    assert reloaded.unlocked_count("exact", "fill_drain", total_levels=7) == 3
    assert reloaded.best_moves("exact", "fill_drain", 1) == 6


def test_a_fresh_save_has_not_seen_any_tutorial(tmp_path):
    progress = make_progress(tmp_path)
    assert progress.has_seen_tutorial("hanoi") is False


def test_marking_a_tutorial_seen_persists(tmp_path):
    progress = make_progress(tmp_path)
    progress.mark_tutorial_seen("hanoi")
    assert progress.has_seen_tutorial("hanoi") is True


def test_tutorial_seen_is_tracked_independently_per_game(tmp_path):
    progress = make_progress(tmp_path)
    progress.mark_tutorial_seen("hanoi")
    assert progress.has_seen_tutorial("sokoban") is False


def test_tutorial_seen_persists_across_separate_progress_instances(tmp_path):
    make_progress(tmp_path).mark_tutorial_seen("rush_hour")
    reloaded = make_progress(tmp_path)
    assert reloaded.has_seen_tutorial("rush_hour") is True
