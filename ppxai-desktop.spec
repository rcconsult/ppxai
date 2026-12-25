# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for ppxai-desktop (Desktop launcher for web UI)

block_cipher = None

# Third-party licence notices (scripts/third_party_licenses.py): written inside
# the binary and next to it in dist/ after the Analysis below.
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.join(SPECPATH, 'scripts'))
from third_party_licenses import bundle as _bundle_licences

a = Analysis(
    ['ppxai-desktop.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('ppxai/engine/app_state_schema.json', 'ppxai/engine'),
        # Include entire web UI directory tree
        ('ppxai/web', 'ppxai/web'),
        ('ppxai-config.example.json', '.'),
        # Ship version.py as a data file so ppxai-desktop.py can load it
        # by file path (sys._MEIPASS / "ppxai" / "version.py") — bypasses
        # ppxai/__init__.py which pulls in excluded packages (pydantic,
        # openai, rich, prompt_toolkit, fastapi, uvicorn). Without this,
        # `ppxai-desktop --version` falls back to a hardcoded string and
        # drifts on every release (the v1.17.4 → v1.17.5 stale-version bug).
        ('ppxai/version.py', 'ppxai'),
    ],
    hiddenimports=['ppxai.version'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Nothing here uses tkinter; on Linux it would ship Tcl/Tk and X11
        'tkinter',
        '_tkinter',
        # lxml's wheels contain LGPL libiconv; python-pptx (tests only) needs
        # it and openpyxl uses it when present.
        'lxml',
        'pptx',
        # Exclude heavy packages not needed for desktop launcher
        'pytest',
        'pytest_asyncio',
        'ruff',
        'openai',
        'httpx',
        'rich',
        'prompt_toolkit',
        'fastapi',
        'uvicorn',
        'pydantic',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

a.datas += _bundle_licences(
    a, 'ppxai-desktop',
    workdir=_os.path.join(workpath, 'third-party'),
    distdir=DISTPATH,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='ppxai-desktop',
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
    icon='resources/ppxai.ico',
)
