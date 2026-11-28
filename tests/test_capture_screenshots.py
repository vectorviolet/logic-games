"""scripts/capture_screenshots.py retakes the README's screenshots; these
tests keep its screen list in step with what the README references."""

import importlib.util
import re
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent.parent


def _load_script():
    spec = importlib.util.spec_from_file_location(
        "capture_screenshots", ROOT / "scripts" / "capture_screenshots.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_capture_script_covers_every_image_the_readme_references():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    referenced = set(re.findall(r"\(docs/([\w.-]+\.png)\)", readme))
    assert referenced  # the pattern still matches how the README embeds images
    assert referenced <= set(_load_script().SCREENS)


def test_the_capture_script_writes_every_screen_at_1080p(tmp_path):
    script = _load_script()
    out_dir = tmp_path / "shots"
    script.main(out_dir)
    assert sorted(path.name for path in out_dir.iterdir()) == sorted(script.SCREENS)
    for path in out_dir.iterdir():
        assert pygame.image.load(str(path)).get_size() == (1920, 1080), path.name
