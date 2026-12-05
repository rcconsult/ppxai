"""
Commands package - Slash command handling for ppxai.

This package provides the Command Factory pattern for registering
and dispatching slash commands. Commands self-register at import time.

Usage:
    from ppxai.commands import CommandFactory, CommandSpec

    def handle_mycommand(handler, args: str):
        # Command implementation
        pass

    CommandFactory.register(CommandSpec(
        name="mycommand",
        description="My custom command",
        handler=handle_mycommand,
        category="custom"
    ))

v1.13.10: Initial implementation (Command Factory pattern)
"""

# Only the registry is imported here. The Rich TUI's `CommandHandler` and its
# helpers live in `ppxai.commands.handler`; import them from there. This
# package is loaded by the HTTP server, and re-exporting the handler pulled the
# Rich renderer and the terminal-image code into the ppxai-server binary
# (`tests/test_server_bundle_has_no_tui.py`).
from .factory import CommandFactory, CommandSpec

__all__ = [
    "CommandFactory",
    "CommandSpec",
]
