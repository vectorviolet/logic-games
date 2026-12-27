TITLE = "Logic Games"  # OS window caption -- not i18n'd, see i18n.py's "app_title" for the in-game hub heading
#: the game's folder name under the user data folder (saves and logs of a packaged build)
GAME_FOLDER = "logic-games"
VIRTUAL_W, VIRTUAL_H = 1280, 720
FPS = 60

# UI fonts, bundled in assets/fonts/ (SIL OFL, license alongside) so text
# looks the same on every OS: Selawik, Microsoft's open, metric-compatible
# stand-in for Segoe UI. Light for regular text, since pygame's
# SysFont("Segoe UI") resolved to Segoe UI Light on Windows, which these
# screens were laid out against; Bold where bold was asked for.
FONT_REGULAR = "assets/fonts/Selawik-Light.ttf"
FONT_BOLD = "assets/fonts/Selawik-Bold.ttf"

# -- layout -----------------------------------------------------------------
BASELINE_Y = int(VIRTUAL_H * 0.74)  # every jug's bottom sits on this line
MAX_JUG_HEIGHT = int(VIRTUAL_H * 0.42)
MAX_JUG_WIDTH = 190
MIN_JUG_WIDTH = 110
JUG_GAP = 90
OUTLINE_WIDTH = 5
JUG_RADIUS = 16
FAUCET_DRAIN_SIZE = 110

# how quickly a jug's on-screen water level eases toward its true amount /
# a picked-up jug eases toward the cursor -- units are "per second" for the
# exponential smoothing used in update()
FILL_EASE_SPEED = 9.0
CARRY_EASE_SPEED = 14.0
MAX_TILT_DEG = 45
TILT_PER_PIXEL = 0.14
# a picked-up jug's top edge never goes above this y, so it can't cover the HUD title
DRAG_TOP_MARGIN = 110
# 1/this = how many seconds the landing squash takes to fully decay
SQUASH_DECAY_SPEED = 4.0

# -- colors -------------------------------------------------------------------
BG_TOP = (18, 27, 45)
BG_BOTTOM = (9, 13, 24)

JUG_OUTLINE = (205, 218, 232)
JUG_OUTLINE_SOURCE = (255, 205, 90)
JUG_OUTLINE_TARGET_OK = (110, 224, 158)
JUG_OUTLINE_TARGET_FULL = (224, 96, 96)
JUG_SLOT = (60, 74, 96)

WATER = (58, 150, 222)
WATER_SURFACE = (150, 214, 250)
WATER_SOLVED = (86, 214, 150)
DROPLET = (140, 205, 245)

TEXT = (232, 238, 244)
TEXT_MUTED = (140, 156, 176)
TEXT_GOOD = (110, 224, 158)

# The menus' version label (docs/devlog/2026-11-29-version-label.md): the hint text's size and
# muted color, which is about 7:1 against the darkest-to-lightest gradient behind it.
VERSION_LABEL_SIZE = 17
VERSION_LABEL_COLOR = TEXT_MUTED

BUTTON_BG = (32, 45, 66)
BUTTON_BG_HOVER = (48, 66, 92)
BUTTON_BORDER = (80, 98, 126)

OVERLAY = (8, 12, 22, 190)
