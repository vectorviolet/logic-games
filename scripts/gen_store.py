"""Render the itch.io page's description and checklist from docs/store/store.yaml.

    uv run python scripts/gen_store.py gen      # rewrite the generated files
    uv run python scripts/gen_store.py check    # exit 1 if one is out of date
    uv run python scripts/gen_store.py drift    # compare the public page with the YAML

The tool is pygamine's (`pygamine.devtools.store`, ADR 0009); this file only says where
Logic Games differs from the default layout: its languages are `i18n.LANGUAGES`, not a
folder of YAML files.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import i18n  # noqa: E402
from pygamine.devtools.store import StoreConfig, main  # noqa: E402

CONFIG = StoreConfig(
    root=ROOT, languages=i18n.LANGUAGES, generator="scripts/gen_store.py gen"
)

if __name__ == "__main__":
    raise SystemExit(main(config=CONFIG))
