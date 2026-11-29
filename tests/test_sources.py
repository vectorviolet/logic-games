"""assets/SOURCES.yaml -- where every asset comes from -- is complete and
consistent: every file under assets/ is listed, every listed file exists,
every pack has its license text in licenses/assets/, and CREDITS.md's asset
section is exactly what scripts/gen_credits.py builds from it."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
LICENSES = ROOT / "licenses" / "assets"

_spec = importlib.util.spec_from_file_location(
    "gen_credits", ROOT / "scripts" / "gen_credits.py"
)
gen_credits = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen_credits)


@pytest.fixture(scope="module")
def sources():
    return gen_credits.load_sources()


def _asset_files():
    return {
        p.relative_to(ASSETS).as_posix()
        for p in ASSETS.rglob("*")
        if p.is_file() and p.name != "SOURCES.yaml"
    }


def test_every_asset_file_is_listed(sources):
    assert sorted(_asset_files() - set(sources["files"])) == []


def test_every_listed_file_exists(sources):
    assert sorted(set(sources["files"]) - _asset_files()) == []


def test_every_source_is_a_known_pack_own_or_flagged(sources):
    unknown = {
        e["source"]
        for e in sources["files"].values()
        if e["source"] not in ("own", "unknown")
    } - set(sources["packs"])
    assert unknown == set()


def test_unknown_files_say_what_to_do(sources):
    for rel, e in sources["files"].items():
        if e["source"] == "unknown":
            assert e.get("todo"), rel


def test_every_pack_file_names_its_original(sources):
    for rel, e in sources["files"].items():
        if e["source"] not in ("own", "unknown"):
            assert "original" in e or "composited_from" in e, rel


def test_every_pack_has_its_license_text(sources):
    for slug in sources["packs"]:
        text = LICENSES / gen_credits.license_file(sources["packs"], slug)
        assert text.is_file() and text.stat().st_size > 0, slug


def test_no_license_text_for_a_pack_that_is_not_used(sources):
    expected = {
        gen_credits.license_file(sources["packs"], slug) for slug in sources["packs"]
    }
    assert {p.name for p in LICENSES.glob("*.txt")} == expected


def test_freesound_files_carry_their_attribution(sources):
    for rel, e in sources["files"].items():
        if e["source"] == "freesound":
            for key in ("original", "freesound_id", "author", "license", "url"):
                assert e.get(key), (rel, key)
            assert e["url"].startswith("https://freesound.org/people/"), rel
            assert f"/sounds/{e['freesound_id']}/" in e["url"], rel


def test_credits_md_asset_section_is_generated_from_sources(sources):
    text = gen_credits.CREDITS.read_text(encoding="utf-8")
    assert gen_credits.updated_credits(text, gen_credits.render(sources)) == text, (
        "CREDITS.md is out of date: run scripts/gen_credits.py"
    )


def test_credits_name_each_generation_tool_and_list_folders_once():
    sources = {
        "packs": {},
        "files": {
            "images/a.png": {"source": "own", "generated_with": "Tool A"},
            "images/b.png": {"source": "own", "generated_with": "Tool A"},
            "ui/c.png": {"source": "own", "generated_with": "Tool B"},
        },
    }
    text = gen_credits.render(sources)
    assert "with Tool A; MIT, like the code: a.png, b.png (in assets/images)." in text
    assert "with Tool B; MIT, like the code: c.png (in assets/ui)." in text
    assert "Codex" not in text


def test_credits_data_is_generated_from_sources(sources):
    current = (ROOT / "src" / "credits_data.py").read_text(encoding="utf-8")
    expected = gen_credits.credits_data_module(sources)
    assert expected == current.replace(chr(13) + chr(10), chr(10)), (
        "src/credits_data.py is out of date: run scripts/gen_credits.py"
    )


def test_the_credits_page_lists_every_pack_and_every_freesound_author(sources):
    rows = "\n".join(
        row
        for _, section_rows in gen_credits.credit_sections(sources)
        for row in section_rows
    )
    for slug, pack in sources["packs"].items():
        if slug != "freesound":
            assert pack["name"] in rows, slug
    for rel, entry in sources["files"].items():
        if "freesound_id" in entry:
            assert entry["author"] in rows, rel
        if entry.get("generated_with"):
            assert entry["generated_with"] in rows, rel


def _rows(sources) -> dict[str, list[str]]:
    return dict(gen_credits.credit_sections(sources))


def test_the_credits_page_handles_unverified_and_own_files():
    sources = {
        "packs": {},
        "files": {
            "sounds/mystery.ogg": {"source": "unknown", "todo": "find the author"},
            "images/hand.png": {"source": "own"},
            "images/ai.png": {"source": "own", "generated_with": "Tool A"},
            "fonts/own.ttf": {"source": "own", "license": "CC0-1.0"},
        },
    }
    rows = _rows(sources)
    assert rows["sounds"] == ["Not yet verified: mystery.ogg"]
    assert rows["art"] == [
        "AI-generated for this game by its developer with Tool A; MIT",
        "Made for this game by its developer; MIT",
    ]
    assert rows["fonts"] == ["Made for this game by its developer; CC0-1.0"]


def test_the_credits_page_and_credits_md_word_own_files_alike():
    sources = {
        "packs": {},
        "files": {"images/ai.png": {"source": "own", "generated_with": "Tool A"}},
    }
    md = gen_credits.render(sources)
    (row,) = _rows(sources)["art"]
    assert row.split(";")[0] + "; MIT, like the code: ai.png" in md
