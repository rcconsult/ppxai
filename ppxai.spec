# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

# Third-party licence notices (scripts/third_party_licenses.py): written inside
# the binary and next to it in dist/ after the Analysis below.
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.join(SPECPATH, 'scripts'))
from third_party_licenses import bundle as _bundle_licences

a = Analysis(
    ['ppxai.py'],
    pathex=[os.getcwd()],
    binaries=[],
    datas=[
        ('ppxai/engine/app_state_schema.json', 'ppxai/engine'),
        ('.env.example', '.'),
        ('ppxai-config.example.json', '.'),
        # v1.18.5: shell wrapper prompt-block files (loaded via importlib.resources).
        ('ppxai/engine/tools/wrappers/RTK.md', 'ppxai/engine/tools/wrappers'),
    ],
    hiddenimports=[
        'openai',
        'rich',
        'rich.prompt',
        'rich.console',
        'rich.markdown',
        'rich.syntax',
        'rich.table',
        'rich.panel',
        'rich.live',
        'rich.spinner',
        'rich.progress',
        'prompt_toolkit',
        'prompt_toolkit.completion',
        'prompt_toolkit.history',
        'prompt_toolkit.shortcuts',
        'dotenv',
        # Explicitly include all ppxai modules (updated for v1.15.0)
        'ppxai',
        'ppxai.config',
        'ppxai.constants',
        'ppxai.checkpoint',
        'ppxai.usage',
        'ppxai.version',
        'ppxai.prompts',
        'ppxai.data',
        'ppxai.data.parsers',
        # Commands (v1.15.0 architecture). Every module in
        # _BUILTIN_COMMAND_MODULES (ppxai/commands/factory.py:26) must be
        # listed — `_ensure_loaded` uses dynamic `importlib.import_module`
        # which PyInstaller can't resolve at static analysis time.
        'ppxai.commands',
        'ppxai.commands.factory',
        'ppxai.commands.handler',
        'ppxai.commands.context',
        'ppxai.commands.protocol',
        'ppxai.commands.results',
        'ppxai.commands.session',
        'ppxai.commands.provider',
        'ppxai.commands.system',
        'ppxai.commands.coding',
        'ppxai.commands.utility',
        'ppxai.commands.agent',
        'ppxai.commands.tools',
        'ppxai.commands.display',
        'ppxai.commands.attach',     # added v1.18.0 fix
        'ppxai.commands.doctor',     # added v1.18.0 fix
    'ppxai.commands.task',    # T8b: /task + /run
        'ppxai.commands.client_handled',  # ADR 0007 1b: /quit + /token
        # Engine
        'ppxai.engine',
        'ppxai.engine.client',
        'ppxai.engine.types',
        'ppxai.engine.session',
        'ppxai.engine.context',
        'ppxai.engine.providers',
        'ppxai.engine.providers.base',
        'ppxai.engine.providers.openai_compat',
        'ppxai.engine.providers.openai_native',
        'ppxai.engine.providers.openai_wire',
        'ppxai.engine.providers.usage_parse',
        'ppxai.engine.providers.anthropic',
        'ppxai.engine.providers.gemini',
        'ppxai.engine.tools',
        'ppxai.engine.tools.manager',
        'ppxai.engine.tools.parser',
        'ppxai.engine.tools.builtin',
        # Rendering (v1.15.0 type-based dispatch)
        'ppxai.rendering',
        'ppxai.rendering.base',
        'ppxai.rendering.rich_renderer',
        'ppxai.rendering.textual_renderer',
        # Rich TUI
        'ppxai.rich',
        'ppxai.rich.main',
        'ppxai.rich.ui',
        'ppxai.rich.ui_components',
        'ppxai.rich.utils',
        'ppxai.rich.event_handler',
        'ppxai.rich.markdown_tables',
        'ppxai.rich.themes',
        # Common utilities
        'ppxai.common',
        'ppxai.common.async_compat',
        'ppxai.common.consent',
        'ppxai.common.file_type',
        'ppxai.common.logger',
        'ppxai.common.preview',
        'ppxai.preview_server',
    ],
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
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

a.datas += _bundle_licences(
    a, 'ppxai',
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
    name='ppxai',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='resources/ppxai-tui.ico',
)
