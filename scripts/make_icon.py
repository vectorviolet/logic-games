"""Build the icon files from the master docs/design/icon.png (1024 px).

    uv run --with pillow python scripts/make_icon.py

Writes packaging/icon.ico (16-256 px, the exe and installer icon: a build input, not bundled
as an asset) and assets/images/icon/icon_64.png (the window icon and the web favicon).
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MASTER = ROOT / "docs" / "design" / "icon.png"
ICO = ROOT / "packaging" / "icon.ico"
WINDOW_ICON = ROOT / "assets" / "images" / "icon" / "icon_64.png"
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)


def main() -> None:
    master = Image.open(MASTER).convert("RGBA")
    assert master.width == master.height, master.size
    ICO.parent.mkdir(parents=True, exist_ok=True)
    WINDOW_ICON.parent.mkdir(parents=True, exist_ok=True)
    # Pillow resizes the master itself for every size in the list.
    master.save(ICO, sizes=[(s, s) for s in ICO_SIZES])
    master.resize((64, 64), Image.LANCZOS).save(WINDOW_ICON, optimize=True)
    print(f"Wrote {ICO} and {WINDOW_ICON}")


if __name__ == "__main__":
    main()
