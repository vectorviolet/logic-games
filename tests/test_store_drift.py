"""pygamine's store drift tool reads the facts of the public itch.io page (a saved copy
in tests/fixtures) and reports per field where docs/store/store.yaml differs. The checks
are pygamine's (`StoreDriftChecks`); this file adds what the saved page says."""

from pathlib import Path

import pytest
from pygamine.devtools import store_drift
from pygamine.devtools.store_testing import DESCRIPTION, StoreDriftChecks
from store_config import ROOT, load_config

FIXTURE: Path = ROOT / "tests" / "fixtures" / "itch_logic_games.html"


class TestStoreDrift(StoreDriftChecks):
    config = load_config()
    fixture = FIXTURE

    @pytest.fixture
    def page(self, data):
        text = self.fixture.read_text(encoding="utf-8")
        return store_drift.parse_page(text, data["ai_disclosure"]["uses_ai"])

    @staticmethod
    def test_the_saved_page_is_this_game(page):
        assert page["title"] == "Logic Games"
        assert "HTML5" in page["platforms"]

    @staticmethod
    def test_the_saved_page_matches_store_yaml(data, version, page):
        want = store_drift.expected(data, version)
        assert store_drift.compare(want, page, DESCRIPTION) == []
