"""Game mode 2: Exact Split.

Same start (jug 0 full, the rest empty) and the same drag-to-pour mechanic
as Free Target, but the goal is stricter: every jug must simultaneously hold
its own exact target amount -- e.g. from 12-0-0, reach exactly 6-3-3.
"""

from __future__ import annotations

import i18n
from board import PuzzleBoard
from jug import Jug
from level_generator import generate_exact_level
from levels import EXACT_LEVELS, ExactLevel


class ExactPuzzle(PuzzleBoard):
    LEVELS = EXACT_LEVELS
    MODE_KEY = "exact"

    def _generate_level(self, index: int) -> ExactLevel:
        return generate_exact_level(index, len(self.LEVELS))

    def _check_solved(self) -> None:
        self.solved = all(
            jug.amount == self.level.targets[jug.index] for jug in self.jugs
        )

    def _target_for(self, jug: Jug) -> int | None:
        return self.level.targets[jug.index]

    def _goal_text(self) -> str:
        parts = " - ".join(str(t) for t in self.level.targets)
        return i18n.t("goal_exact", targets=parts)
