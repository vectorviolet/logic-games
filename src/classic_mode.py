"""Game mode 1: Free Target.

Jug 0 always starts full, every other jug starts empty. Press-and-drag a jug
with water in it onto another jug to pour -- water moves until the source is
empty or the target is full, exactly like the pencil-and-paper puzzle. Get
the level's target number of liters into any single jug to solve it.
"""

from __future__ import annotations

import i18n
from board import PuzzleBoard
from jug import Jug
from level_generator import generate_classic_level
from levels import CLASSIC_LEVELS, ClassicLevel


class ClassicPuzzle(PuzzleBoard):
    LEVELS = CLASSIC_LEVELS
    MODE_KEY = "classic"

    def _generate_level(self, index: int) -> ClassicLevel:
        return generate_classic_level(index, len(self.LEVELS))

    def _check_solved(self) -> None:
        self.solved = any(jug.amount == self.level.target_liters for jug in self.jugs)

    def _target_for(self, jug: Jug) -> int | None:
        return self.level.target_liters

    def _goal_text(self) -> str:
        return i18n.t("goal_classic", target=self.level.target_liters)
