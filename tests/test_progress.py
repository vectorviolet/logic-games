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

    is_new_best = progress.record_solve(
        "classic", "pour", level_index=0, moves=8, total_levels=7
    )

    assert is_new_best is False
    assert progress.best_moves("classic", "pour", 0) == 3


def test_a_better_solve_overwrites_the_best_and_reports_new_best(tmp_path):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=0, moves=8, total_levels=7)

    is_new_best = progress.record_solve(
        "classic", "pour", level_index=0, moves=3, total_levels=7
    )

    assert is_new_best is True
    assert progress.best_moves("classic", "pour", 0) == 3


def test_an_equal_or_first_solve_counts_as_a_new_best(tmp_path):
    progress = make_progress(tmp_path)
    assert (
        progress.record_solve("classic", "pour", level_index=0, moves=5, total_levels=7)
        is True
    )


def test_unlocking_never_exceeds_the_total_level_count(tmp_path):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=6, moves=10, total_levels=7)
    assert progress.unlocked_count("classic", "pour", total_levels=7) == 7


def test_solving_a_later_level_does_not_relock_by_re_solving_an_earlier_one(tmp_path):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=3, moves=4, total_levels=7)
    progress.record_solve("classic", "pour", level_index=0, moves=1, total_levels=7)

    assert progress.unlocked_count("classic", "pour", total_levels=7) == 5


def test_each_target_mode_and_mechanic_combination_tracks_progress_independently(
    tmp_path,
):
    progress = make_progress(tmp_path)
    progress.record_solve("classic", "pour", level_index=0, moves=3, total_levels=7)

    assert progress.unlocked_count("classic", "pour", total_levels=7) == 2
    assert progress.unlocked_count("classic", "fill_drain", total_levels=7) == 1
    assert progress.unlocked_count("exact", "pour", total_levels=7) == 1


def test_progress_persists_across_separate_progress_instances_backed_by_the_same_store(
    tmp_path,
):
    make_progress(tmp_path).record_solve(
        "exact", "fill_drain", level_index=1, moves=6, total_levels=7
    )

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
    assert progress.has_seen_tutorial("box_pusher") is False


def test_tutorial_seen_persists_across_separate_progress_instances(tmp_path):
    make_progress(tmp_path).mark_tutorial_seen("traffic_jam")
    reloaded = make_progress(tmp_path)
    assert reloaded.has_seen_tutorial("traffic_jam") is True


# -- saves written before the 0.2.0 puzzle renames ---------------------------


def _write_old_save(tmp_path, data) -> Progress:
    store = SaveStore("save", directory=str(tmp_path))
    store.save(data)
    return Progress(store)


def test_old_game_ids_load_under_the_new_ids(tmp_path):
    progress = _write_old_save(
        tmp_path,
        {
            "rush_hour:classic": {"unlocked": 4, "best_moves": {"0": 7}},
            "mastermind:classic": {"unlocked": 3, "best_moves": {"1": 5}},
            "sokoban:classic": {"unlocked": 2, "best_moves": {"0": 12}},
            "_tutorials_seen": {"rush_hour": True, "sokoban": True, "hanoi": True},
        },
    )
    assert progress.unlocked_count("traffic_jam", "classic", total_levels=10) == 4
    assert progress.best_moves("traffic_jam", "classic", 0) == 7
    assert progress.unlocked_count("code_breaker", "classic", total_levels=10) == 3
    assert progress.best_moves("code_breaker", "classic", 1) == 5
    assert progress.unlocked_count("box_pusher", "classic", total_levels=10) == 2
    assert progress.best_moves("box_pusher", "classic", 0) == 12
    assert progress.has_seen_tutorial("traffic_jam")
    assert progress.has_seen_tutorial("box_pusher")
    assert progress.has_seen_tutorial("hanoi")
    assert not progress.has_seen_tutorial("code_breaker")


def test_old_progress_is_saved_under_the_new_ids_from_then_on(tmp_path):
    progress = _write_old_save(
        tmp_path,
        {
            "rush_hour:classic": {"unlocked": 4, "best_moves": {"0": 7}},
            "_tutorials_seen": {"rush_hour": True},
        },
    )
    progress.record_solve(
        "traffic_jam", "classic", level_index=3, moves=9, total_levels=10
    )
    saved = SaveStore("save", directory=str(tmp_path)).load()
    assert "rush_hour:classic" not in saved
    assert saved["traffic_jam:classic"] == {
        "unlocked": 5,
        "best_moves": {"0": 7, "3": 9},
    }
    assert saved["_tutorials_seen"] == {"traffic_jam": True}


def test_when_old_and_new_entries_both_exist_the_better_values_are_kept(tmp_path):
    progress = _write_old_save(
        tmp_path,
        {
            "sokoban:classic": {"unlocked": 5, "best_moves": {"0": 10, "1": 20}},
            "box_pusher:classic": {
                "unlocked": 3,
                "best_moves": {"0": 14, "1": 8, "2": 6},
            },
            "_tutorials_seen": {"sokoban": True, "box_pusher": False},
        },
    )
    assert progress.unlocked_count("box_pusher", "classic", total_levels=10) == 5
    assert progress.best_moves("box_pusher", "classic", 0) == 10
    assert progress.best_moves("box_pusher", "classic", 1) == 8
    assert progress.best_moves("box_pusher", "classic", 2) == 6
    assert progress.has_seen_tutorial("box_pusher")


def test_marking_a_tutorial_seen_migrates_old_tutorial_entries(tmp_path):
    progress = _write_old_save(tmp_path, {"_tutorials_seen": {"mastermind": True}})
    progress.mark_tutorial_seen("hanoi")
    saved = SaveStore("save", directory=str(tmp_path)).load()
    assert saved["_tutorials_seen"] == {"code_breaker": True, "hanoi": True}
