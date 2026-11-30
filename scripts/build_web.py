"""Build the browser version of the game with pygbag (issue #3, ADR 0001).

    uv run python scripts/build_web.py                 # stage, build, write build/web/
    uv run python scripts/build_web.py --stage-only    # offline after uv sync; skips pygbag
    uv run python scripts/build_web.py --check-limits  # check build/web against itch.io

The build itself (staging, PyYAML, the loading page, pygbag, the itch.io limits) is
pygamine's `pygamine.devtools.web_build`; this file only says what is Logic Games'.
"""

from pathlib import Path

from pygamine.devtools.web_build import TitleText, WebBuildConfig, main

ROOT = Path(__file__).resolve().parent.parent

CONFIG = WebBuildConfig(
    name="logic-games",
    display_name="Logic Games",
    logo=TitleText("Logic Games"),
    icon=Path("assets/images/icon/icon_64.png"),
    # The window icon is desktop only; the favicon reaches pygbag by path (`icon`).
    excluded_assets=("images/icon",),
)

if __name__ == "__main__":
    raise SystemExit(main(CONFIG, ROOT))
