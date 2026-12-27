import logging
from pathlib import Path

import pygame
from pygamine import Application, Debug, VersionLabelStyle, resource_path, web
from pygamine import SplashScreen, standard_splash_media
from pygamine.app import logs
from pygamine.app.notice import (
    CRASH_NOTICE_KEY,
    CRASH_NOTICE_NO_BUTTON_KEY,
    PRIVATE_WINDOW_KEY,
)
from pygamine.util.localization import localization

import i18n
import settings
from box_pusher_board import BoxPusherBoard
from choice_screen import ChoiceScreen
from classic_mode import ClassicPuzzle
from code_breaker_board import CodeBreakerBoard
from credits_screen import CreditsScreen
from cursors import CURSOR_STATES, POINTER
from debug_borders import draw_borders
from exact_mode import ExactPuzzle
from game_screen import GameScreen
from hanoi_board import HanoiBoard
from settings_screen import SettingsScreen
from traffic_jam_board import TrafficJamBoard

logger = logging.getLogger(__name__)

TARGET_MODES = {
    "classic": ClassicPuzzle,
    "exact": ExactPuzzle,
}
#: games with no target/mechanic wizard of their own -- picking one on the
#: hub goes straight to play
DIRECT_PLAY_GAMES = {
    "hanoi": HanoiBoard,
    "traffic_jam": TrafficJamBoard,
    "code_breaker": CodeBreakerBoard,
    "box_pusher": BoxPusherBoard,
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
    ("traffic_jam", "hub_traffic_jam_name", "hub_traffic_jam_desc"),
    ("code_breaker", "hub_code_breaker_name", "hub_code_breaker_desc"),
    ("box_pusher", "hub_box_pusher_name", "hub_box_pusher_desc"),
)

#: the window and taskbar icon (absolute: the engine resolves a relative path against the cwd)
WINDOW_ICON = resource_path("assets", "images", "icon", "icon_64.png")


#: while the browser blocks storage the warning comes back this often, on the menus
#: (owner's rule, same as highrise); it shows for the notice's default 6 s
STORAGE_NOTICE_REPEAT_MS = 60_000

#: the strings pygamine itself shows (F11 window-mode label, private-window and crash notices)
ENGINE_TEXT_FOLDER = Path("assets") / "localization"

#: the engine's notices, shown again in the new language if it changes while one is up
ENGINE_NOTICE_KEYS = (PRIVATE_WINDOW_KEY, CRASH_NOTICE_KEY, CRASH_NOTICE_NO_BUTTON_KEY)

#: The version label's look, chosen against what the menus really draw behind it (the
#: gradient in background.py, darkest at the bottom): the game's muted text color, fully
#: opaque, in its own font. tests/test_version_label.py measures the contrast.
VERSION_LABEL_STYLE = VersionLabelStyle(
    font_file=settings.FONT_REGULAR,
    font_size=settings.VERSION_LABEL_SIZE,
    color=settings.VERSION_LABEL_COLOR,
    opacity=255,
)


class Game(Application):
    _storage_blocked = False  # web only: the browser refuses localStorage
    _storage_notice_ms = 0  # when the blocked-storage warning was last shown
    _storage_notice_text = ""
    STATE_HUB = "hub"
    STATE_TARGET = "target"
    STATE_MECHANIC = "mechanic"
    STATE_PLAY = "play"
    STATE_CREDITS = "credits"
    STATE_SETTINGS = "settings"

    def __init__(self) -> None:
        # The engine tells a player their progress is saved in the browser; with blocked
        # storage that would be false, so the game's own warning replaces it.
        storage_blocked = web.is_web() and not web.storage_available()
        super().__init__(
            size=(settings.VIRTUAL_W, settings.VIRTUAL_H),
            title=settings.TITLE,
            fps=settings.FPS,
            fixed_aspect=True,
            private_window_notice=not storage_blocked,
            window_icon=WINDOW_ICON,
        )
        # the OS draws the mouse cursor (no lag, no stall); update() picks its state
        self.mouse.set_cursors(CURSOR_STATES, initial=POINTER)
        localization.load(ENGINE_TEXT_FOLDER)
        self._notice_language = i18n.get_language()
        self._sync_engine_language()
        self.version_label.style = VERSION_LABEL_STYLE
        self.version_label.enabled = True  # no toggle for it: always on
        # The shared publisher + pygame-logo splash every game opens with;
        # Application.run() shows it before the main loop. The web build skips
        # it (its video frames aren't staged, see scripts/build_web.py).
        if not web.is_web():
            self.splash = SplashScreen(standard_splash_media(), skip_completely=True)
        if storage_blocked:
            self._storage_blocked = True
            self._show_storage_notice()
        self.state = self.STATE_HUB
        self._target_key: str | None = None
        self.hub_screen = ChoiceScreen(
            "app_title",
            "hub_subtitle",
            HUB_OPTIONS,
            self._choose_game,
            on_credits=self._open_credits,
            # nothing to set where the logs folder can't be opened (the browser)
            on_settings=self._open_settings if logs.can_open_logs_folder() else None,
        )
        self.credits_screen = CreditsScreen(self._back_to_hub)
        self.settings_screen = SettingsScreen(self._back_to_hub)
        self.target_screen = ChoiceScreen(
            "water_jug_title",
            "choose_target_subtitle",
            TARGET_OPTIONS,
            self._choose_target,
            on_back=self._back_to_hub,
        )
        self.mechanic_screen = ChoiceScreen(
            "water_jug_title",
            "choose_mechanic_subtitle",
            MECHANIC_OPTIONS,
            self._choose_mechanic,
            on_back=self._back_to_target,
        )
        self.puzzle: GameScreen | None = None

    # -- game wizard --------------------------------------------------------

    def _choose_game(self, key: str) -> None:
        if key in DIRECT_PLAY_GAMES:
            self.puzzle = DIRECT_PLAY_GAMES[key](on_menu=self._close_puzzle)
            self.state = self.STATE_PLAY
        else:
            self.state = self.STATE_TARGET

    def _open_credits(self) -> None:
        self.credits_screen.open()
        self.state = self.STATE_CREDITS

    def _open_settings(self) -> None:
        self.state = self.STATE_SETTINGS

    def _back_to_hub(self) -> None:
        self.state = self.STATE_HUB

    def _choose_target(self, key: str) -> None:
        self._target_key = key
        self.state = self.STATE_MECHANIC

    def _back_to_target(self) -> None:
        self.state = self.STATE_TARGET

    def _choose_mechanic(self, key: str) -> None:
        assert self._target_key is not None
        puzzle_cls = TARGET_MODES[self._target_key]
        self.puzzle = puzzle_cls(
            allow_fill_drain=(key == "fill_drain"), on_menu=self._close_puzzle
        )
        self.state = self.STATE_PLAY

    def _close_puzzle(self) -> None:
        """The player leaves the puzzle (its Menu button or Esc) for the hub."""
        assert self.puzzle is not None
        logger.info(
            "Puzzle closed: %s/%s", self.puzzle.MODE_KEY, self.puzzle.mechanic_key
        )
        self._return_to_hub()

    def _return_to_hub(self) -> None:
        self.state = self.STATE_HUB
        self._target_key = None
        self.puzzle = None

    # -------------------------------------------------------- Application overrides

    def on_exit_request(self) -> None:
        if self.state == self.STATE_PLAY:
            self._close_puzzle()
        elif self.state == self.STATE_MECHANIC:
            self._back_to_target()
        elif self.state in (
            self.STATE_TARGET,
            self.STATE_CREDITS,
            self.STATE_SETTINGS,
        ):
            self._back_to_hub()
        elif not web.is_web():
            # Esc on the hub quits on desktop; a browser tab has nothing to quit,
            # so there it does nothing (the page's own tab or window closes it)
            super().on_exit_request()

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.state == self.STATE_HUB:
            self.hub_screen.handle_event(event, self.mouse.position)
        elif self.state == self.STATE_TARGET:
            self.target_screen.handle_event(event, self.mouse.position)
        elif self.state == self.STATE_MECHANIC:
            self.mechanic_screen.handle_event(event, self.mouse.position)
        elif self.state == self.STATE_CREDITS:
            self.credits_screen.handle_event(event, self.mouse.position)
        elif self.state == self.STATE_SETTINGS:
            self.settings_screen.handle_event(event, self.mouse.position)
        else:
            assert self.puzzle is not None
            self.puzzle.handle_event(event, self.mouse.position)

    def _show_storage_notice(self) -> None:
        self._storage_notice_ms = pygame.time.get_ticks()
        self._storage_notice_text = i18n.t("storage_unavailable")
        # not an engine key: the game's own i18n text is the notice
        self.notice.show("storage_unavailable", self._storage_notice_text)

    def _repeat_storage_notice(self) -> None:
        """While storage is blocked, on a menu, show the warning again every
        STORAGE_NOTICE_REPEAT_MS (through the one notice slot, so a newer notice may replace
        it). Storage that works again ends it."""
        if not self._storage_blocked or self.state == self.STATE_PLAY:
            return
        if pygame.time.get_ticks() - self._storage_notice_ms < STORAGE_NOTICE_REPEAT_MS:
            return
        if web.storage_available():
            self._storage_blocked = False
        else:
            self._show_storage_notice()

    def _retranslate_notice(self) -> None:
        """A notice is text fixed when shown. After a language change, show again in the
        new language the notice that is still on screen and is one of ours (the blocked-
        storage warning, or the engine's private-window or crash notice); one that has
        faded, or a different message (the F11 label), stays as it is."""
        language = i18n.get_language()
        if language == self._notice_language:
            return
        old_table = localization.table(self._notice_language)
        self._notice_language = language
        if self.notice.opacity() == 0:
            return
        if self._storage_blocked and self.notice.text == self._storage_notice_text:
            self._show_storage_notice()
        else:
            for key in ENGINE_NOTICE_KEYS:
                if self.notice.text == old_table[key]:
                    self.notice.show(key, localization.table("en")[key])
                    break

    @staticmethod
    def _sync_engine_language() -> None:
        """The engine reads its own few strings from `localization`; the game's language
        (i18n, switched by the language button) is the one source, so follow it."""
        if localization.language != i18n.get_language():
            localization.set_language(i18n.get_language())

    def _cursor_state(self) -> str:
        """The mouse cursor state for the screen showing now."""
        pos = self.mouse.position
        if self.state == self.STATE_HUB:
            return self.hub_screen.cursor_state(pos)
        if self.state == self.STATE_TARGET:
            return self.target_screen.cursor_state(pos)
        if self.state == self.STATE_MECHANIC:
            return self.mechanic_screen.cursor_state(pos)
        if self.state == self.STATE_CREDITS:
            return self.credits_screen.cursor_state(pos)
        if self.state == self.STATE_SETTINGS:
            return self.settings_screen.cursor_state(pos)
        assert self.puzzle is not None
        return self.puzzle.cursor_state(pos)

    def update(self) -> None:
        self.mouse.set_cursor_state(self._cursor_state())
        self._sync_engine_language()
        self._retranslate_notice()
        self._repeat_storage_notice()
        if self.state == self.STATE_CREDITS:
            self.credits_screen.update(self.clock.get_time() / 1000.0)
        elif self.state == self.STATE_PLAY:
            dt = self.clock.get_time() / 1000.0
            assert self.puzzle is not None
            self.puzzle.update(dt, self.mouse.position)

    # -- debug (F2 borders, F1 lines) ------------------------------------------

    def _screen(
        self,
    ) -> ChoiceScreen | CreditsScreen | SettingsScreen | GameScreen:
        """The screen showing now."""
        if self.state == self.STATE_HUB:
            return self.hub_screen
        if self.state == self.STATE_TARGET:
            return self.target_screen
        if self.state == self.STATE_MECHANIC:
            return self.mechanic_screen
        if self.state == self.STATE_CREDITS:
            return self.credits_screen
        if self.state == self.STATE_SETTINGS:
            return self.settings_screen
        assert self.puzzle is not None
        return self.puzzle

    def draw_debug_borders(self) -> None:
        """F2: outlines the screen's buttons, cards and pieces. Called by the
        engine only while F2 is on, so nothing is built or drawn otherwise."""
        draw_borders(self.window, self._screen().debug_objects(), self.mouse.position)

    def debug_lines(self) -> list[str]:
        """F1: the screen's name and what it holds. Called only while F1 is on."""
        screen = self._screen()
        objects = screen.debug_objects()
        # the engine's own "Under mouse" line only knows PanelManager objects
        hovered = Debug.object_at(objects, self.mouse.position)
        return [
            f"Screen: {self.state}",
            f"Outlined objects: {len(objects)}",
            f"Hovered: {hovered.name if hovered is not None else '-'}",
            *screen.debug_lines(),
        ]

    def draw(self) -> None:
        if self.state == self.STATE_HUB:
            self.hub_screen.draw(self.window, self.mouse.position)
        elif self.state == self.STATE_TARGET:
            self.target_screen.draw(self.window, self.mouse.position)
        elif self.state == self.STATE_MECHANIC:
            self.mechanic_screen.draw(self.window, self.mouse.position)
        elif self.state == self.STATE_CREDITS:
            self.credits_screen.draw(self.window, self.mouse.position)
        elif self.state == self.STATE_SETTINGS:
            self.settings_screen.draw(self.window, self.mouse.position)
        else:
            assert self.puzzle is not None
            self.puzzle.draw(self.window, self.mouse.position)
            return  # a puzzle is gameplay: no version label
        # a menu screen: the label goes under the notice, which the engine draws last
        self.version_label.draw(self.window)
