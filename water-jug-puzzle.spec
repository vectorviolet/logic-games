# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build recipe for Logic Games (this repo: water-jug-puzzle).

    pyinstaller water-jug-puzzle.spec --noconfirm

Produces a onedir bundle in ``dist/logic-games/`` whose launcher is
``logic-games`` (``logic-games.exe`` on Windows). onedir is preferred over
onefile for a game: startup is instant (no per-launch temp extraction) and the
assets stay browsable next to the executable.

The ``assets/`` tree is bundled as data and unpacked to the bundle root
(``sys._MEIPASS``); ``pygamine.resource_root`` + the startup ``os.chdir`` in
``__main__.py`` make every cwd-relative path resolve there, exactly as from
source. Saves (``saves/``) are written relative to that same root.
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
]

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
    icon=None,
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

# On macOS, also wrap the onedir bundle as a .app for a native double-click.
if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Logic Games.app",
        icon=None,
        bundle_identifier="com.vectorviolet.logicgames",
    )
