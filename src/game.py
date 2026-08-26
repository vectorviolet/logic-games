import pygame
from pygamine import Application

import settings
from choice_screen import ChoiceScreen
from classic_mode import ClassicPuzzle
from exact_mode import ExactPuzzle

TARGET_MODES = {
    "classic": ClassicPuzzle,
    "exact": ExactPuzzle,
}
TARGET_OPTIONS = (
    ("classic", "target_classic_name", "target_classic_desc"),
    ("exact", "target_exact_name", "target_exact_desc"),
)
MECHANIC_OPTIONS = (
    ("pour", "mechanic_pour_name", "mechanic_pour_desc"),
    ("fill_drain", "mechanic_fill_drain_name", "mechanic_fill_drain_desc"),
)


class Game(Application):
    STATE_TARGET = "target"
    STATE_MECHANIC = "mechanic"
    STATE_PLAY = "play"

    def __init__(self) -> None:
        super().__init__(
            size=(settings.VIRTUAL_W, settings.VIRTUAL_H),
            title=settings.TITLE,
            fps=settings.FPS,
            fixed_aspect=True,
        )
        self.state = self.STATE_TARGET
        self._target_key: str | None = None
        self.target_screen = ChoiceScreen("app_title", "choose_target_subtitle",
                                           TARGET_OPTIONS, self._choose_target)
        self.mechanic_screen = ChoiceScreen("app_title", "choose_mechanic_subtitle",
                                             MECHANIC_OPTIONS, self._choose_mechanic,
                                             on_back=self._back_to_target)
        self.puzzle = None

    # -- mode wizard ------------------------------------------------------------

    def _choose_target(self, key: str) -> None:
        self._target_key = key
        self.state = self.STATE_MECHANIC

    def _back_to_target(self) -> None:
        self.state = self.STATE_TARGET

    def _choose_mechanic(self, key: str) -> None:
        puzzle_cls = TARGET_MODES[self._target_key]
        self.puzzle = puzzle_cls(allow_fill_drain=(key == "fill_drain"), on_menu=self._return_to_menu)
        self.state = self.STATE_PLAY

    def _return_to_menu(self) -> None:
        self.state = self.STATE_TARGET
        self._target_key = None
        self.puzzle = None

    # -------------------------------------------------------- Application overrides

    def on_exit_request(self) -> None:
        if self.state == self.STATE_PLAY:
            self._return_to_menu()
        elif self.state == self.STATE_MECHANIC:
            self._back_to_target()
        else:
            super().on_exit_request()

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.state == self.STATE_TARGET:
            self.target_screen.handle_event(event, self.mouse.position)
        elif self.state == self.STATE_MECHANIC:
            self.mechanic_screen.handle_event(event, self.mouse.position)
        else:
            self.puzzle.handle_event(event, self.mouse.position)

    def update(self) -> None:
        if self.state == self.STATE_PLAY:
            dt = self.clock.get_time() / 1000.0
            self.puzzle.update(dt, self.mouse.position)

    def draw(self) -> None:
        if self.state == self.STATE_TARGET:
            self.target_screen.draw(self.window, self.mouse.position)
        elif self.state == self.STATE_MECHANIC:
            self.mechanic_screen.draw(self.window, self.mouse.position)
        else:
            self.puzzle.draw(self.window, self.mouse.position)
