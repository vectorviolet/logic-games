"""scripts/build_web.py (issue #3): what the web stage includes and leaves out.
pygbag itself is never run here (it needs internet)."""

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "build_web.py"
TEMPLATE_TEXT = (ROOT / "web" / "template.tmpl").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def build_web():
    spec = importlib.util.spec_from_file_location("build_web", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def staged(build_web, tmp_path_factory):
    """Staged once for the module; the tests only read it."""
    return build_web.stage(tmp_path_factory.mktemp("web") / "logic-games")


def _files(folder: Path) -> set[str]:
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}


def test_stage_has_the_entry_point_as_main_py(staged):
    assert (staged / "main.py").read_bytes() == (ROOT / "web" / "main.py").read_bytes()


def test_stage_has_the_game_engine_and_assets(staged):
    assert (staged / "src" / "game.py").is_file()
    assert (staged / "src" / "pygamine" / "pygamine" / "__init__.py").is_file()
    assert (staged / "assets" / "fonts" / "Selawik-Bold.ttf").is_file()
    assert (staged / "assets" / "sounds" / "click.ogg").is_file()


def test_stage_vendors_pure_python_yaml_only(staged):
    yaml_files = _files(staged / "src" / "yaml")
    assert "__init__.py" in yaml_files
    assert not any(f.endswith((".so", ".pyd")) for f in yaml_files)


def test_stage_carries_pyyamls_license(staged):
    text = (
        staged / "src" / "pygamine" / "pygamine" / "licenses" / "pyyaml.txt"
    ).read_text(encoding="utf-8")
    assert "Permission is hereby granted" in text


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


def test_stage_has_the_version_source_next_to_main_py(staged):
    assert (staged / "pyproject.toml").read_bytes() == (
        ROOT / "pyproject.toml"
    ).read_bytes()


def test_stage_leaves_out_the_desktop_window_icon(staged):
    # The favicon reaches pygbag by path (--icon), so the stage does not carry it.
    assert not (staged / "assets" / "images" / "icon").exists()


def test_stage_leaves_out_everything_the_browser_never_uses(staged):
    files = _files(staged)
    # no tests, saves or .git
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


def test_stage_has_every_module_of_src(staged):
    for item in (ROOT / "src").iterdir():
        if item.name in ("pygamine", "__pycache__") or item.suffix == ".pyc":
            continue
        assert (staged / "src" / item.name).exists(), f"src/{item.name} not staged"


def test_every_staged_sound_is_ogg(staged):
    """pygbag refuses a WAV in the bundle (see ADR 0001), so none may be staged."""
    sounds = {f for f in _files(staged) if f.startswith("assets/sounds/")}
    assert sounds
    assert all(f.endswith(".ogg") for f in sounds)


def test_stage_is_not_pyinstallers_work_path(build_web):
    assert build_web.STAGE_DIR != build_web.BUILD_DIR / "logic-games"
    assert build_web.STAGE_DIR.name == "logic-games"  # pygbag's app name


def test_stage_replaces_an_old_stage(build_web, tmp_path):
    dest = tmp_path / "logic-games"
    dest.mkdir()
    (dest / "stale.txt").write_text("old")
    build_web.stage(dest)
    assert not (dest / "stale.txt").exists()


def _fake_root(build_web, tmp_path, skip=None):
    """A minimal repo root with the web files (except `skip`, a relative path)."""
    root = tmp_path / "repo"
    for rel in (
        build_web.ENTRY_POINT_REL,
        build_web.TEMPLATE_REL,
        build_web.VERSION_SOURCE_REL,
    ):
        if rel != skip:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text("")
    return root


def test_stage_stops_with_a_clear_message_without_the_submodule(build_web, tmp_path):
    root = _fake_root(build_web, tmp_path)
    with pytest.raises(SystemExit, match="submodule"):
        build_web.stage(tmp_path / "out", root=root)


@pytest.mark.parametrize(
    "name", ["ENTRY_POINT_REL", "TEMPLATE_REL", "VERSION_SOURCE_REL"]
)
def test_stage_stops_early_when_a_web_file_is_missing(build_web, tmp_path, name):
    root = _fake_root(build_web, tmp_path, skip=getattr(build_web, name))
    with pytest.raises(SystemExit, match="Missing"):
        build_web.stage(tmp_path / "out", root=root)
    assert not (tmp_path / "out").exists()


def test_pygbag_is_pinned_and_run_with_our_template(build_web, monkeypatch, tmp_path):
    calls = []

    class Done:
        returncode = 0

    def fake_run(command, *, timeout):
        calls.append(command)
        index = tmp_path / "build" / "web" / "index.html"
        index.parent.mkdir(parents=True)
        index.write_text("<html>")
        return Done()

    monkeypatch.setattr(build_web.shutil, "which", lambda name: "uvx")
    monkeypatch.setattr(build_web.subprocess, "run", fake_run)
    build_web.run_pygbag(tmp_path)
    (command,) = calls
    assert f"pygbag=={build_web.PYGBAG_VERSION}" in command
    assert command[command.index("--can_close") + 1] == "1"
    assert command[-2:] == ["--build", str(tmp_path)]
    assert command[command.index("--template") + 1] == str(build_web.TEMPLATE)
    assert command[command.index("--icon") + 1] == str(build_web.ICON)
    assert build_web.ICON.is_file()


def test_pygbag_failure_is_retried_once_then_reported(build_web, monkeypatch, tmp_path):
    attempts = []

    class Failed:
        returncode = 1

    monkeypatch.setattr(build_web.shutil, "which", lambda name: "uvx")
    monkeypatch.setattr(
        build_web.subprocess,
        "run",
        lambda command, **kwargs: attempts.append(1) or Failed(),
    )
    with pytest.raises(SystemExit, match="internet"):
        build_web.run_pygbag(tmp_path)
    assert len(attempts) == 2


def test_pygbag_timeout_is_bounded_and_retried(build_web, monkeypatch, tmp_path):
    attempts = []

    def timeout_run(command, *, timeout):
        attempts.append(timeout)
        raise subprocess.TimeoutExpired(command, timeout)

    monkeypatch.setattr(build_web.shutil, "which", lambda name: "uvx")
    monkeypatch.setattr(build_web.subprocess, "run", timeout_run)
    with pytest.raises(SystemExit, match="failed twice"):
        build_web.run_pygbag(tmp_path)
    assert attempts == [build_web.BUILD_TIMEOUT_SECONDS] * 2


def test_build_copies_pygbags_result_to_the_out_folder(
    build_web, monkeypatch, tmp_path
):
    stage_dir = tmp_path / "stage"
    index = stage_dir / "build" / "web" / "index.html"
    index.parent.mkdir(parents=True)
    index.write_text("<html>")
    out = tmp_path / "out"
    monkeypatch.setattr(build_web, "stage", lambda: stage_dir)
    monkeypatch.setattr(build_web, "run_pygbag", lambda stage: None)
    monkeypatch.setattr(build_web, "OUT_DIR", out)
    assert build_web.build() == out
    assert (out / "index.html").is_file()


def test_template_cdn_version_matches_the_pinned_pygbag(build_web):
    versions = set(
        re.findall(r"pygame-web\.github\.io/cdn/(\d+\.\d+\.\d+)", TEMPLATE_TEXT)
    )
    assert versions == {build_web.PYGBAG_VERSION}
    assert f"Pygbag Version : {build_web.PYGBAG_VERSION}" in TEMPLATE_TEXT


def test_template_keeps_pygbags_loader_hooks():
    for hook in (
        "async def custom_site()",
        "platform.run_main(",
        "MM.UME",
        "custom_onload",
        'id="status"',
        'id="progress"',
        'id="infobox"',
        'id="canvas"',
    ):
        assert hook in TEMPLATE_TEXT, hook


def test_template_names_the_game_and_the_bundle():
    assert 'archive : "logic-games"' in TEMPLATE_TEXT
    assert "<title>Logic Games</title>" in TEMPLATE_TEXT
    assert "CLICK TO PLAY" in TEMPLATE_TEXT
    assert "highrise" not in TEMPLATE_TEXT.lower()


def test_template_removes_the_loading_page_before_the_game_starts():
    """The title must not take layout space above the canvas once the game runs."""
    start = TEMPLATE_TEXT.index("await shell.source(main")
    before_start = TEMPLATE_TEXT[:start]
    after_click = before_start[
        before_start.rindex("while not platform.window.MM.UME") :
    ]
    for element in ("logo", "transfer", "infobox"):
        assert f'platform.window.{element}.style.display = "none"' in after_click, (
            element
        )


def _luminance(color: str) -> float:
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a: str, b: str) -> float:
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize(
    ("text", "background"),
    [
        ("#ffffff", "#000000"),  # title and loading status on the page
        ("#fbbc20", "#10161e"),  # CLICK TO PLAY on its plate
        ("#a8e063", "#10161e"),  # progress bar on its track
        ("#a8e063", "#000000"),
    ],
)
def test_template_color_pairs_have_7_to_1_contrast(text, background):
    assert text in TEMPLATE_TEXT and background in TEMPLATE_TEXT
    assert _contrast(text, background) >= 7
