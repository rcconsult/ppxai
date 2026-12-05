"""
ppxaide - Next generation TUI for ppxai built on Textual.

This module provides a modern terminal UI with:
- Mouse support
- CSS theming
- Widget-based composition
- Proper editor workflows

Entry point: ppxaide command -> ``ppxai.tui.main:main``.

This package init imports nothing. Importing a ``ppxai.tui`` submodule (the
server uses ``ppxai.tui.terminal``) must not load the Textual app; see
``ppxai/tui/main.py``.
"""
