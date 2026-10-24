import pygame
from pygamine import Application
from pygamine import SplashScreen, standard_splash_media

import settings
from choice_screen import ChoiceScreen
from classic_mode import ClassicPuzzle
from exact_mode import ExactPuzzle
from hanoi_board import HanoiBoard
from mastermind_board import MastermindBoard
from rush_hour_board import RushHourBoard
from sokoban_board import SokobanBoard

TARGET_MODES = {
    "classic": ClassicPuzzle,
    "exact": ExactPuzzle,
}
#: games with no target/mechanic wizard of their own -- picking one on the
#: hub goes straight to play
DIRECT_PLAY_GAMES = {
    "hanoi": HanoiBoard,
    "rush_hour": RushHourBoard,
    "mastermind": MastermindBoard,
    "sokoban": SokobanBoard,
}
TARGET_OPTIONS = (
    ("classic", "target_classic_name", "target_classic_desc"),
    ("exact", "target_exact_name", "target_exact_desc"),
)
MECHANIC_OPTIONS = (
    ("pour", "mechanic_pour_name", "mechanic_pour_desc"),
    ("fill_drain", "mechanic_fill_drain_name", "mechanic_fill_drain_desc"),
)
HUB_OPTIONS = (
    ("water_jug", "hub_water_jug_name", "hub_water_jug_desc"),
    ("hanoi", "hub_hanoi_name", "hub_hanoi_desc"),
    ("rush_hour", "hub_rush_hour_name", "hub_rush_hour_desc"),
    ("mastermind", "hub_mastermind_name", "hub_mastermind_desc"),
    ("sokoban", "hub_sokoban_name", "hub_sokoban_desc"),
)


class Game(Application):
    STATE_HUB = "hub"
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
        # The shared publisher + pygame-logo splash every game opens with;
        # Application.run() shows it before the main loop.
        self.splash = SplashScreen(standard_splash_media(), skip_completely=True)
        self.state = self.STATE_HUB
        self._target_key: str | None = None
        self.hub_screen = ChoiceScreen("app_title", "hub_subtitle", HUB_OPTIONS, self._choose_game)
        self.target_screen = ChoiceScreen("water_jug_title", "choose_target_subtitle",
                                           TARGET_OPTIONS, self._choose_target, on_back=self._back_to_hub)
        self.mechanic_screen = ChoiceScreen("water_jug_title", "choose_mechanic_subtitle",
                                             MECHANIC_OPTIONS, self._choose_mechanic, on_back=self._back_to_target)
        self.puzzle = None

    # -- game wizard --------------------------------------------------------

    def _choose_game(self, key: str) -> None:
        if key in DIRECT_PLAY_GAMES:
            self.puzzle = DIRECT_PLAY_GAMES[key](on_menu=self._return_to_hub)
            self.state = self.STATE_PLAY
        else:
            self.state = self.STATE_TARGET

    def _back_to_hub(self) -> None:
        self.state = self.STATE_HUB

    def _choose_target(self, key: str) -> None:
        self._target_key = key
        self.state = self.STATE_MECHANIC

    def _back_to_target(self) -> None:
        self.state = self.STATE_TARGET

    def _choose_mechanic(self, key: str) -> None:
        puzzle_cls = TARGET_MODES[self._target_key]
        self.puzzle = puzzle_cls(allow_fill_drain=(key == "fill_drain"), on_menu=self._return_to_hub)
        self.state = self.STATE_PLAY

    def _return_to_hub(self) -> None:
        self.state = self.STATE_HUB
        self._target_key = None
        self.puzzle = None

    # -------------------------------------------------------- Application overrides

    def on_exit_request(self) -> None:
        if self.state == self.STATE_PLAY:
            self._return_to_hub()
        elif self.state == self.STATE_MECHANIC:
            self._back_to_target()
        elif self.state == self.STATE_TARGET:
            self._back_to_hub()
        else:
            super().on_exit_request()

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.state == self.STATE_HUB:
            self.hub_screen.handle_event(event, self.mouse.position)
        elif self.state == self.STATE_TARGET:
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
        if self.state == self.STATE_HUB:
            self.hub_screen.draw(self.window, self.mouse.position)
        elif self.state == self.STATE_TARGET:
            self.target_screen.draw(self.window, self.mouse.position)
        elif self.state == self.STATE_MECHANIC:
            self.mechanic_screen.draw(self.window, self.mouse.position)
        else:
            self.puzzle.draw(self.window, self.mouse.position)
