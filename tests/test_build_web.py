"""scripts/build_web.py (issue #3): this game's web build config and what its stage
holds. The build itself (staging rules, PyYAML, the loading page, pygbag, itch.io's
limits) is pygamine's and tested there; pygbag is never run here (it needs internet)."""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "build_web.py"


@pytest.fixture(scope="module")
def build_web():
    spec = importlib.util.spec_from_file_location("build_web", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def staged(build_web, tmp_path_factory):
    """Staged once for the module; the tests only read it."""
    from pygamine.devtools.web_build import stage

    return stage(
        build_web.CONFIG, ROOT, tmp_path_factory.mktemp("web") / build_web.CONFIG.name
    )


def _files(folder: Path) -> set[str]:
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}


def _luminance(color: str) -> float:
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a: str, b: str) -> float:
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_config_names_the_game(build_web):
    assert build_web.CONFIG.name == "logic-games"
    assert build_web.CONFIG.display_name == "Logic Games"
    assert (ROOT / build_web.CONFIG.icon).is_file()


def test_loader_color_pairs_have_7_to_1_contrast(build_web):
    look = build_web.CONFIG.look
    for text, background in (
        (look.text, look.page),  # title and loading status on the page
        (look.prompt, look.plate),  # CLICK TO PLAY on its plate
        (look.bar, look.plate),  # progress bar on its track
        (look.bar, look.page),
    ):
        assert _contrast(text, background) >= 7, (text, background)


def test_stage_has_the_game_engine_and_assets(staged):
    assert (staged / "src" / "game.py").is_file()
    assert (staged / "src" / "pygamine" / "pygamine" / "__init__.py").is_file()
    assert (staged / "assets" / "fonts" / "Selawik-Bold.ttf").is_file()
    assert (staged / "assets" / "sounds" / "click.ogg").is_file()


def test_stage_has_every_module_of_src(staged):
    for item in (ROOT / "src").iterdir():
        if item.name in ("pygamine", "__pycache__") or item.suffix == ".pyc":
            continue
        assert (staged / "src" / item.name).exists(), f"src/{item.name} not staged"


def test_stage_leaves_out_the_desktop_window_icon(staged):
    # The favicon reaches pygbag by path (--icon), so the stage does not carry it.
    assert not (staged / "assets" / "images" / "icon").exists()


def test_stage_holds_only_what_the_browser_needs(staged):
    files = _files(staged)
    assert {f.split("/")[0] for f in files} == {
        "main.py",
        "pyproject.toml",
        "src",
        "assets",
    }
    assert not any("/tests/" in f for f in files)
    assert not any("__pycache__" in f or f.endswith(".pyc") for f in files)
    assert not any("branding/vectorviolet/splash" in f for f in files)
    # Only the engine's package is staged, not its repo (docs, tests, lock file).
    assert {f.split("/")[2] for f in files if f.startswith("src/pygamine/")} == {
        "pygamine"
    }


def test_every_staged_sound_is_ogg(staged):
    """pygbag refuses a WAV in the bundle (see ADR 0001), so none may be staged."""
    sounds = {f for f in _files(staged) if f.startswith("assets/sounds/")}
    assert sounds
    assert all(f.endswith(".ogg") for f in sounds)


def test_staged_game_boots_on_the_vendored_yaml(staged, tmp_path):
    """The browser has only the stage's PyYAML copy: boot the game headless from the
    stage with its `src` first on the path, and check `yaml` came from there."""
    script = "\n".join(
        [
            "import sys",
            "sys.path[:0] = ['src', 'src/pygamine']",
            "import yaml",
            "from pathlib import Path",
            "assert Path(yaml.__file__).parent == Path('src/yaml').resolve(), yaml.__file__",
            "import progress",
            f"progress._DEFAULT_DIRECTORY = {str(tmp_path / 'saves')!r}",
            "from game import Game",
            "game = Game(); game.update(); game.draw()",
        ]
    )
    env = {
        **os.environ,
        "SDL_VIDEODRIVER": "dummy",
        "SDL_AUDIODRIVER": "dummy",
        "PYTHONDONTWRITEBYTECODE": "1",  # the stage must stay free of .pyc files
    }
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=staged,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
