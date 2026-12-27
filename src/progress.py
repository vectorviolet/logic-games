"""Persisted level-unlock and best-move-count tracking, one independent
progression per (target mode, mechanic) combination -- "Free Target +
Faucet & Drain" and "Free Target + Pour Only" share the same level list
but are tracked separately, since Faucet & Drain can trivially solve
levels Pour Only can't (see levels.py's docstring).

Backed by pygamine's SaveStore (JSON, atomic writes). Where it lives
depends on the build (see default_store() and docs/decisions/0002):
saves/save.json from source, the user's data folder in a packaged build,
and the browser's localStorage in the web build. _DEFAULT_DIRECTORY is a
module-level name (not a constant baked into a default argument)
specifically so tests can monkeypatch it to a temp directory and isolate
every Progress() built with no explicit store -- see tests/conftest.py.
"""

from __future__ import annotations

import logging
from typing import Any

from pygamine import web
from pygamine import SaveStore, packaged_data_dir

import settings

logger = logging.getLogger(__name__)

_DEFAULT_DIRECTORY = "saves"
#: the browser keeps every game of one origin in the same localStorage, so the
#: web store has a game-specific name (a localhost run would otherwise share
#: "save" with every other pygamine game)
_WEB_STORE_NAME = "logic-games-save"
#: top-level key for tutorial-seen tracking -- distinct from every
#: `_combo_key()` result (always "mode:mechanic", always containing a
#: colon), so it can never collide with one
_TUTORIALS_KEY = "_tutorials_seen"
#: game ids renamed in 0.2.0 (the original names are trademarks); saves written
#: by 0.1.0 still use the old ids and are migrated to the new ones on load
_RENAMED_GAME_IDS = {
    "rush_hour": "traffic_jam",
    "mastermind": "code_breaker",
    "sokoban": "box_pusher",
}


def default_store() -> SaveStore:
    """The store a Progress() built without one uses: the browser's
    localStorage on the web, `<user data folder>/saves` in a packaged build
    and the cwd-relative `saves/` when running from source."""
    if web.is_web():
        return SaveStore(_WEB_STORE_NAME)
    packaged = packaged_data_dir(settings.GAME_FOLDER, "saves")
    return SaveStore(
        "save", directory=_DEFAULT_DIRECTORY if packaged is None else packaged
    )


def _merge_entries(old: dict, new: dict) -> dict:
    """Combine two progress entries for the same level list, keeping the
    better of each value: more levels unlocked, fewer moves per level."""
    merged = {**old, **new}
    merged["unlocked"] = max(int(old.get("unlocked", 1)), int(new.get("unlocked", 1)))
    best_moves = dict(old.get("best_moves", {}))
    for level, moves in new.get("best_moves", {}).items():
        best_moves[level] = min(moves, best_moves.get(level, moves))
    merged["best_moves"] = best_moves
    return merged


def migrate_renamed_games(data: dict) -> dict:
    """Return `data` with every old game id (see _RENAMED_GAME_IDS) mapped
    to its new id: "rush_hour:classic" -> "traffic_jam:classic" and the
    tutorials-seen entries. When both an old and a new entry exist, the
    better progress of the two is kept."""
    migrated: dict[str, Any] = {}
    for key, value in data.items():
        if key == _TUTORIALS_KEY:
            continue
        game_id, separator, mechanic = key.partition(":")
        new_key = _RENAMED_GAME_IDS.get(game_id, game_id) + separator + mechanic
        if new_key in migrated:
            value = _merge_entries(migrated[new_key], value)
        migrated[new_key] = value
    if _TUTORIALS_KEY in data:
        seen: dict[str, bool] = {}
        for game_id, flag in data[_TUTORIALS_KEY].items():
            new_id = _RENAMED_GAME_IDS.get(game_id, game_id)
            seen[new_id] = bool(flag) or seen.get(new_id, False)
        migrated[_TUTORIALS_KEY] = seen
    return migrated


class Progress:
    def __init__(self, store: SaveStore | None = None) -> None:
        self._store = store if store is not None else default_store()

    def _load(self) -> dict:
        return migrate_renamed_games(self._store.load())

    @staticmethod
    def _combo_key(mode_key: str, mechanic_key: str) -> str:
        return f"{mode_key}:{mechanic_key}"

    def unlocked_count(
        self, mode_key: str, mechanic_key: str, total_levels: int
    ) -> int:
        """How many levels (from index 0) are currently playable. Always
        at least 1 -- the first level is never locked."""
        entry = self._load().get(self._combo_key(mode_key, mechanic_key), {})
        return max(1, min(int(entry.get("unlocked", 1)), total_levels))

    def best_moves(
        self, mode_key: str, mechanic_key: str, level_index: int
    ) -> int | None:
        entry = self._load().get(self._combo_key(mode_key, mechanic_key), {})
        value = entry.get("best_moves", {}).get(str(level_index))
        return int(value) if value is not None else None

    def record_solve(
        self,
        mode_key: str,
        mechanic_key: str,
        level_index: int,
        moves: int,
        total_levels: int,
    ) -> bool:
        """Unlock the next level (if any) and record `moves` as this
        level's best if it beats (or is) the first recorded attempt.
        Returns True if this call set a new best."""
        data = self._load()
        key = self._combo_key(mode_key, mechanic_key)
        entry = data.setdefault(key, {"unlocked": 1, "best_moves": {}})
        entry["unlocked"] = min(
            max(int(entry.get("unlocked", 1)), level_index + 2), total_levels
        )

        best_moves = entry.setdefault("best_moves", {})
        previous_best = best_moves.get(str(level_index))
        is_new_best = previous_best is None or moves < previous_best
        if is_new_best:
            best_moves[str(level_index)] = moves

        logger.info("Saving progress: %s level %d solved", key, level_index + 1)
        self._store.save(data)
        return is_new_best

    def has_seen_tutorial(self, mode_key: str) -> bool:
        """Tracked per game (not per mechanic) -- switching between, say,
        Water Jug's Pour Only and Faucet & Drain doesn't warrant a second
        onboarding pass once the player has already seen one for that
        game."""
        return bool(self._load().get(_TUTORIALS_KEY, {}).get(mode_key, False))

    def mark_tutorial_seen(self, mode_key: str) -> None:
        data = self._load()
        data.setdefault(_TUTORIALS_KEY, {})[mode_key] = True
        logger.info("Saving progress: %s tutorial seen", mode_key)
        self._store.save(data)
