# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_submodules


hiddenimports = (
    collect_submodules("pycaw")
    + collect_submodules(
        "comtypes",
        filter=lambda name: not name.startswith("comtypes.test"),
    )
    + [
        "psutil",
        "pywintypes",
        "pythoncom",
        "win32api",
        "win32con",
        "win32gui",
        "win32process",
    ]
)

datas = [
    ("app/assets/icon.ico", "app/assets"),
    ("app/assets/icon.png", "app/assets"),
    ("app/assets/logo.png", "app/assets"),
]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="KnobMixer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="app/assets/icon.ico",
)
