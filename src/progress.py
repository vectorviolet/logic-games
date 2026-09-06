"""Persisted level-unlock and best-move-count tracking, one independent
progression per (target mode, mechanic) combination -- "Free Target +
Faucet & Drain" and "Free Target + Pour Only" share the same level list
but are tracked separately, since Faucet & Drain can trivially solve
levels Pour Only can't (see levels.py's docstring).

Backed by pygamine's SaveStore (JSON, atomic writes) under saves/save.json
by default. _DEFAULT_DIRECTORY is a module-level name (not a constant
baked into a default argument) specifically so tests can monkeypatch it to
a temp directory and isolate every Progress() built with no explicit store
-- see tests/conftest.py.
"""

from __future__ import annotations

from pygamine import SaveStore

_DEFAULT_DIRECTORY = "saves"
#: top-level key for tutorial-seen tracking -- distinct from every
#: `_combo_key()` result (always "mode:mechanic", always containing a
#: colon), so it can never collide with one
_TUTORIALS_KEY = "_tutorials_seen"


class Progress:
    def __init__(self, store: SaveStore | None = None) -> None:
        self._store = store if store is not None else SaveStore("save", directory=_DEFAULT_DIRECTORY)

    @staticmethod
    def _combo_key(mode_key: str, mechanic_key: str) -> str:
        return f"{mode_key}:{mechanic_key}"

    def unlocked_count(self, mode_key: str, mechanic_key: str, total_levels: int) -> int:
        """How many levels (from index 0) are currently playable. Always
        at least 1 -- the first level is never locked."""
        entry = self._store.load().get(self._combo_key(mode_key, mechanic_key), {})
        return max(1, min(int(entry.get("unlocked", 1)), total_levels))

    def best_moves(self, mode_key: str, mechanic_key: str, level_index: int) -> int | None:
        entry = self._store.load().get(self._combo_key(mode_key, mechanic_key), {})
        value = entry.get("best_moves", {}).get(str(level_index))
        return int(value) if value is not None else None

    def record_solve(self, mode_key: str, mechanic_key: str, level_index: int,
                      moves: int, total_levels: int) -> bool:
        """Unlock the next level (if any) and record `moves` as this
        level's best if it beats (or is) the first recorded attempt.
        Returns True if this call set a new best."""
        data = self._store.load()
        key = self._combo_key(mode_key, mechanic_key)
        entry = data.setdefault(key, {"unlocked": 1, "best_moves": {}})
        entry["unlocked"] = min(max(int(entry.get("unlocked", 1)), level_index + 2), total_levels)

        best_moves = entry.setdefault("best_moves", {})
        previous_best = best_moves.get(str(level_index))
        is_new_best = previous_best is None or moves < previous_best
        if is_new_best:
            best_moves[str(level_index)] = moves

        self._store.save(data)
        return is_new_best

    def has_seen_tutorial(self, mode_key: str) -> bool:
        """Tracked per game (not per mechanic) -- switching between, say,
        Water Jug's Pour Only and Faucet & Drain doesn't warrant a second
        onboarding pass once the player has already seen one for that
        game."""
        return bool(self._store.load().get(_TUTORIALS_KEY, {}).get(mode_key, False))

    def mark_tutorial_seen(self, mode_key: str) -> None:
        data = self._store.load()
        data.setdefault(_TUTORIALS_KEY, {})[mode_key] = True
        self._store.save(data)
