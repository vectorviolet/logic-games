"""The Windows installer script and the release workflow (issue #3)."""

import re
from pathlib import Path

import i18n

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = (ROOT / "packaging" / "logic-games.iss").read_text(encoding="utf-8")
RELEASE = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
CI = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
PUBLISH_JOBS = (
    "release",
    "publish-itch",
    "publish-web",
    "attach-web",
    "attach-installer",
)

# Inno Setup's bundled message files, by the language code the game uses.
INNO_LANGUAGES = {"en": "compiler:Default.isl", "tr": "compiler:Languages\\Turkish.isl"}


def _job(name: str) -> str:
    """The text of one top-level job of release.yml."""
    match = re.search(
        rf"^  {re.escape(name)}:\r?\n(.*?)(?=^  [\w-]+:\r?\n|\Z)", RELEASE, re.M | re.S
    )
    assert match, name
    return match[1]


def test_installer_languages_are_the_games_languages():
    listed = dict(re.findall(r'^Name: "(\w+)"; MessagesFile: "([^"]+)"', SCRIPT, re.M))
    assert listed == {code: INNO_LANGUAGES[code] for code in i18n.LANGUAGES}


def test_installer_packs_the_pyinstaller_output_and_names_the_setup_file():
    assert 'Source: "..\\dist\\logic-games\\*"' in SCRIPT
    assert '#define MyExeName "logic-games.exe"' in SCRIPT
    assert "OutputBaseFilename=logic-games-windows-setup" in SCRIPT
    assert "installer-out/logic-games-windows-setup.exe" in _job("installer")


def test_the_release_attaches_the_installer_and_the_web_zip():
    assert "artifacts/logic-games-windows-setup.exe" in _job("attach-installer")
    assert "artifacts/logic-games-web.zip" in _job("attach-web")
    publish = _job("publish-web")
    assert "CHANNEL: html5" in publish
    assert "BUTLER_CREDENTIALS: ${{ secrets.BUTLER_API_KEY }}" in publish


def test_only_a_version_tag_push_publishes():
    for name in PUBLISH_JOBS:
        condition = re.search(r"^    if: (.*)$", _job(name), re.M)
        assert condition, name
        assert "github.event_name == 'push'" in condition[1], name
        assert "startsWith(github.ref, 'refs/tags/v')" in condition[1], name


def test_ci_stages_the_web_bundle_without_pygbag():
    assert "scripts/build_web.py --stage-only" in CI


def test_ci_workflow_declares_read_only_permissions():
    assert re.search(r"^permissions:\r?\n  contents: read\r?$", CI, re.M)


def test_installer_and_exe_use_the_game_icon():
    assert "SetupIconFile=icon.ico" in SCRIPT
    assert (ROOT / "packaging" / "icon.ico").is_file()
    spec = (ROOT / "logic-games.spec").read_text(encoding="utf-8")
    assert 'ROOT / "packaging" / "icon.ico"' in spec
    assert spec.count("icon=icon,") == 2
