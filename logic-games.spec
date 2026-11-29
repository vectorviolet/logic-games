# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build recipe for Logic Games.

    pyinstaller logic-games.spec --noconfirm

Produces a onedir bundle in ``dist/logic-games/`` whose launcher is
``logic-games`` (``logic-games.exe`` on Windows). onedir is preferred over
onefile for a game: startup is instant (no per-launch temp extraction) and the
assets stay browsable next to the executable.

The ``assets/`` tree is bundled as data and unpacked to the bundle root
(``sys._MEIPASS``); ``pygamine.resource_root`` + the startup ``os.chdir`` in
``__main__.py`` make every cwd-relative path resolve there, exactly as from
source. Saves are not written there: a packaged build keeps them in the user data folder
(``progress.default_store``, docs/decisions/0002).
"""

import sys
from pathlib import Path

ROOT = Path(SPECPATH)  # noqa: F821 — injected by PyInstaller

# Runtime data trees the game loads by relative path.
datas = [
    (str(ROOT / "assets"), "assets"),
    # pygamine's shared splash (standard_splash_media), resolved next to the
    # pygamine package rather than the game's assets/
    (str(ROOT / "src" / "pygamine" / "pygamine" / "branding"), "pygamine/branding"),
    # License texts of pygame-ce and the native libraries it bundles: inside
    # the bundle (on macOS, inside the .app) and, below, next to the executable.
    (str(ROOT / "src" / "pygamine" / "pygamine" / "licenses"), "licenses"),
    # Attribution and license texts travel with every build: CREDITS.md,
    # LICENSE and the asset packs' own license texts (licenses/assets/).
    (str(ROOT / "CREDITS.md"), "."),
    (str(ROOT / "LICENSE"), "."),
    (str(ROOT / "licenses"), "licenses"),
    # The one source of the game's version (pygamine's version label reads it).
    (str(ROOT / "pyproject.toml"), "."),
]

# Optional per-OS application icon. Windows: the committed packaging/icon.ico (built from
# docs/design/icon.png by scripts/make_icon.py). macOS: drop packaging/icon.icns yourself.
# Absent icons are fine: the build just uses the default.
icon = None
if sys.platform.startswith("win") and (ROOT / "packaging" / "icon.ico").exists():
    icon = str(ROOT / "packaging" / "icon.ico")
elif sys.platform == "darwin" and (ROOT / "packaging" / "icon.icns").exists():
    icon = str(ROOT / "packaging" / "icon.icns")

a = Analysis(
    ["__main__.py"],
    pathex=[str(ROOT / "src"), str(ROOT / "src" / "pygamine")],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="logic-games",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # windowed app — no console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="logic-games",
)

# Third-party license texts (pygame-ce and the libraries it bundles; see
# src/pygamine/pygamine/licenses/README.md) next to the executable, where
# players look -- the datas copy above sits inside _internal/.
import shutil  # noqa: E402
_top = Path(DISTPATH) / "logic-games"  # noqa: F821 -- injected by PyInstaller
shutil.copytree(ROOT / "src" / "pygamine" / "pygamine" / "licenses", _top / "licenses", dirs_exist_ok=True)
shutil.copytree(ROOT / "licenses", _top / "licenses", dirs_exist_ok=True)
for doc in ("CREDITS.md", "LICENSE"):
    shutil.copy2(ROOT / doc, _top / doc)

# On macOS, also wrap the onedir bundle as a .app for a native double-click.
if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Logic Games.app",
        icon=icon,
        bundle_identifier="com.vectorviolet.logicgames",
    )
