"""docs/store/store.yaml is valid, the generated description and checklist are current,
and the generator catches what disagrees with the repo. The checks are pygamine's
(`StoreChecks`); the config is scripts/gen_store.py's, whose languages are src/i18n.py's."""

import i18n
from pygamine.devtools.store_testing import StoreChecks
from store_config import load_config


class TestStore(StoreChecks):
    config = load_config()

    def test_the_stores_languages_are_the_games(self, data):
        assert set(data["languages"]) == set(i18n.LANGUAGES)
        assert self.config.languages == i18n.LANGUAGES
