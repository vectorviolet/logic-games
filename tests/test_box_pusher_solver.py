"""box_pusher_solver.py's own rules, tested against small hand-built grids
independent of box_pusher_generator.py -- mirrors tests/test_traffic_jam_solver.py's
role for Traffic Jam.

Every grid here is a 5-wide, 3-tall room with only an outer wall border, so
the only floor cells are the single-row corridor (1, 1), (1, 2), (1, 3).
"""

from box_pusher_solver import (
    canonical_player,
    is_solved,
    min_pushes_to_solve,
    pull_moves,
    push_moves,
    reachable_region,
    reachable_states,
)

_WIDTH, _HEIGHT = 5, 3
_WALLS = frozenset(
    {
        (row, col)
        for row in range(_HEIGHT)
        for col in range(_WIDTH)
        if row in (0, 2) or col in (0, 4)
    }
)


def test_reachable_region_is_blocked_by_walls():
    region = reachable_region(_WALLS, frozenset(), _WIDTH, _HEIGHT, (1, 1))
    assert region == frozenset({(1, 1), (1, 2), (1, 3)})


def test_reachable_region_is_blocked_by_boxes_too():
    region = reachable_region(_WALLS, frozenset({(1, 2)}), _WIDTH, _HEIGHT, (1, 1))
    assert region == frozenset({(1, 1)})  # can't walk through the box to reach (1, 3)


def test_canonical_player_is_deterministic():
    region = frozenset({(1, 2), (1, 1), (1, 3)})
    assert canonical_player(region) == (1, 1)  # min() of the region


def test_push_moves_finds_the_one_legal_push_in_a_corridor():
    moves = push_moves(_WALLS, frozenset({(1, 2)}), _WIDTH, _HEIGHT, (1, 1))
    assert moves == [((1, 2), (1, 3), (1, 2))]


def test_push_moves_excludes_a_push_with_nothing_free_beyond():
    # box already against the far wall -- (1, 4) is a wall, so pushing right is illegal
    moves = push_moves(_WALLS, frozenset({(1, 3)}), _WIDTH, _HEIGHT, (1, 2))
    assert moves == []


def test_pull_moves_is_the_exact_reverse_of_a_push():
    # apply the one legal push from test_push_moves_finds_the_one_legal_push...
    box_from, box_to, player_dest = push_moves(
        _WALLS, frozenset({(1, 2)}), _WIDTH, _HEIGHT, (1, 1)
    )[0]
    boxes_after_push = frozenset({box_to})
    player_after_push = player_dest

    # pulling leftward from the post-push state should recover the pre-push state exactly
    moves = pull_moves(_WALLS, boxes_after_push, _WIDTH, _HEIGHT, player_after_push)
    assert len(moves) == 1
    pulled_box_from, pulled_box_to, new_player = moves[0]
    assert pulled_box_from == box_to
    assert pulled_box_to == (1, 2)
    assert new_player == (1, 1)


def test_is_solved_requires_the_exact_box_set():
    assert is_solved(frozenset({(1, 2)}), frozenset({(1, 2)})) is True
    assert is_solved(frozenset({(1, 3)}), frozenset({(1, 2)})) is False


def test_reachable_states_counts_only_the_push_not_the_walk_to_reach_it():
    states = reachable_states(_WALLS, _WIDTH, _HEIGHT, frozenset({(1, 2)}), (1, 1))
    solved_key = next(key for key in states if key[0] == frozenset({(1, 3)}))
    assert states[solved_key] == 1


def test_min_pushes_to_solve_finds_the_true_minimum():
    result = min_pushes_to_solve(
        _WALLS, frozenset({(1, 3)}), _WIDTH, _HEIGHT, frozenset({(1, 2)}), (1, 1)
    )
    assert result == 1


def test_min_pushes_to_solve_returns_none_when_the_target_is_unreachable():
    # box already on a target that isn't the required one, no path forward
    result = min_pushes_to_solve(
        _WALLS, frozenset({(1, 1)}), _WIDTH, _HEIGHT, frozenset({(1, 3)}), (1, 2)
    )
    assert result is None


def test_reachable_states_respects_a_max_nodes_cap():
    args = (_WALLS, _WIDTH, _HEIGHT, frozenset({(1, 2)}), (1, 1))
    assert len(reachable_states(*args)) == 2
    # expanding only the start discovers the state one push away
    assert len(reachable_states(*args, max_nodes=1)) == 2
    # expanding nothing leaves just the start
    assert len(reachable_states(*args, max_nodes=0)) == 1


def test_min_pushes_to_solve_gives_up_within_a_max_nodes_budget():
    args = (_WALLS, frozenset({(1, 3)}), _WIDTH, _HEIGHT, frozenset({(1, 2)}), (1, 1))
    assert min_pushes_to_solve(*args, max_nodes=1) == 1
    assert min_pushes_to_solve(*args, max_nodes=0) is None
