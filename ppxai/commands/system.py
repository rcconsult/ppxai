"""
System commands - help, status, theme, and configuration.

Commands for displaying help, status, themes, and system configuration.

v1.13.10: Migrated to Command Factory pattern
v1.14.0: Added bootstrap context status to /status command
v1.15.0: Migrated to type-based renderer dispatch
"""

import re
from pathlib import Path

from ..config import get_provider_config, get_tui_config, set_tui_config
from ..rich.themes import THEMES, get_theme
from ..version import __version__
from .context import RichCommandContext, ServerCommandContext
from .factory import (
    KNOWN_CLIENTS,
    SERVER_CLIENTS,
    CommandFactory,
    CommandSpec,
    client_sees,
)
from .protocol import CommandContext
from .results import (
    CommandResult,
    ConfirmationResult,
    ErrorResult,
    KeyValueResult,
    ListResult,
    MarkdownResult,
    NotificationResult,
    ResultStatus,
    SideEffectKind,
    TextResult,
)

# =============================================================================
# Type-Based Result Handlers (v1.15.0)
# =============================================================================

def _help_client(context: CommandContext) -> str | frozenset[str] | None:
    """Best-effort client id (or candidate set) for filtering `/help`.

    ADR 0007 step 1b: `/help` must not advertise a command the reader's
    client cannot run (`/token` in Rich/Textual; `/quit` in web/VSCode).
    Nothing carries a client id today — `CommandContext` has no such
    member and `CommandRequest` has no such field — so the context
    adapter is the only signal:

    - `ServerCommandContext` serves BOTH web and VSCode over one HTTP
      surface. Since ADR 0007 step 2 a request MAY name itself
      (`CommandRequest.client`, validated against `KNOWN_CLIENTS` by the
      route), and a named client is used exactly. When it is absent —
      every client shipped before step 3 — this falls back to
      `SERVER_CLIENTS`, the candidate set `{"web", "vscode"}`, rather
      than `None`. `client_sees` then shows a command visible to EITHER
      candidate. That fallback used to be `None` (fail open, list
      everything), which was correct only while every gated command was
      gated to exactly `{web, vscode}`; the `/quit` gating
      (Rich/Textual-only) broke that assumption and leaked `/quit` into
      web/VSCode help. The fallback's known cost — a command gated to
      only ONE of web/vscode is over-listed for the other — is what the
      explicit id closes; it remains for callers that send none.
    - `RichCommandContext` is Rich; any other in-process context is the
      Textual app, which passes itself as the context.
    """
    if isinstance(context, ServerCommandContext):
        # Defensive: the route 400s an unknown id before we get here, but
        # ServerCommandContext is constructible directly (tests, future
        # embedders), so an unrecognized id falls back rather than
        # silently gating everything away.
        if context.client in KNOWN_CLIENTS:
            return context.client
        return SERVER_CLIENTS
    if isinstance(context, RichCommandContext):
        return "rich"
    return "textual"


def handle_help(context: CommandContext, args: str) -> CommandResult:
    """Handle /help command - display help information.

    Supports:
        /help           - Show all commands grouped by category
        /help <command> - Show detailed help for a specific command

    The factory's command registry is the single source of truth for
    every client. The output format branches on context:

    - In-process TUI (Rich/Textual) → TextResult with Rich console
      markup (`[bold]`, `[cyan]`).
    - HTTP clients (web, VSCode) → MarkdownResult with GitHub-
      flavored markdown so the webview / chat panel renders properly.

    The previous web-side hand-built help (SharedCommands.generateHelpText
    in ppxai/web/shared/commands.js) drifted from the Python factory
    over time. v1.18.1 routes /help through CommandFactory for both
    paths so there's only one place to maintain the catalog.

    Args:
        context: Command context — TUI vs HTTP determines rendering
        args: Optional command name for detailed help

    Returns:
        TextResult (TUI) or MarkdownResult (HTTP)
    """
    # Lazy import — context.py imports system.py transitively at
    # module load.

    is_http = isinstance(context, ServerCommandContext)
    client = _help_client(context)
    args = args.strip().lower() if args else ""

    # /help <command> - detailed help for specific command
    if args:
        cmd_name = args.lstrip("/")
        detailed_help = CommandFactory.get_command_help(
            cmd_name, markdown=is_http, client=client)

        if detailed_help:
            if is_http:
                return MarkdownResult(
                    status=ResultStatus.INFO,
                    message=f"Help: /{cmd_name}",
                    content=detailed_help,
                )
            return TextResult(
                status=ResultStatus.INFO,
                message=detailed_help,
            )

        # Command not found - show error with suggestions
        # Same gate as the listing above: never suggest a command this
        # client cannot run (ADR 0007 step 1b).
        available = [name for name in CommandFactory.list_all()
                     if client_sees(CommandFactory.get(name).clients, client)]
        suggestions = [c for c in available if cmd_name in c or c in cmd_name][:3]
        suggestion_text = ""
        if suggestions:
            suggestion_text = f"\n\nDid you mean: {', '.join(f'/{s}' for s in suggestions)}"
        return ErrorResult(
            status=ResultStatus.ERROR,
            message=f"Unknown command: /{cmd_name}",
            suggestions=[f"Use /help to see all available commands{suggestion_text}"]
        )

    # /help - show all commands
    if is_http:
        header = f"## ppxai v{__version__} — AI Chat Assistant\n\n"
        help_text = header + CommandFactory.generate_help(
            client=client, markdown=True)
        return MarkdownResult(
            status=ResultStatus.INFO,
            message="Available commands",
            content=help_text,
        )

    header = f"[bold]ppxai v{__version__} - AI Chat Assistant[/bold]\n\n"
    help_text = header + CommandFactory.generate_help(client=client)
    return TextResult(
        status=ResultStatus.INFO,
        message=help_text,
    )


# What the web UI's `set_theme` side effect accepts (web/shared/side-effects.js).
WEB_THEMES = ("dark", "light", "system")


def handle_theme(context: CommandContext, args: str) -> CommandResult:
    """Handle /theme command - switch TUI themes and emoji mode.

    Args:
        context: Command context providing access to engine client
        args: "list" to list, theme name to switch, "emoji on/off" for emoji mode

    Returns:
        ListResult when listing, ConfirmationResult when switching, KeyValueResult for emoji status

    The web UI has its own three themes; the names in THEMES are the
    terminal's. A server caller that names no client may use either.
    """
    args = args.strip().lower() if args else ""
    # Only the server's context has `client`; None there means "not named".
    client = getattr(context, "client", "terminal")

    # Note: For now, theme switching affects the old handler's state
    # In a full migration, this would be managed by the TUI framework adapter
    # This is marked as a limitation since we can't access handler from context

    # Handle emoji subcommand
    if args.startswith("emoji"):
        emoji_args = args[5:].strip()  # Get text after "emoji"

        if not emoji_args:
            # Show current emoji mode - Note: can't access from context in current architecture
            return KeyValueResult(
                status=ResultStatus.INFO,
                message="Emoji mode status",
                pairs={
                    "Note": "Use /theme emoji on|off to change",
                    "Current": "Check with old handler (not accessible from context)"
                }
            )

        if emoji_args == "on":
            return ConfirmationResult(
                status=ResultStatus.SUCCESS,
                message="Emoji mode: ON. Original emojis will be shown (may cause panel misalignment in some terminals)",
                details={"emoji_mode": True}
            )
        elif emoji_args == "off":
            return ConfirmationResult(
                status=ResultStatus.SUCCESS,
                message="Emoji mode: OFF. Emojis converted to text symbols for reliable panel alignment",
                details={"emoji_mode": False}
            )
        else:
            return ErrorResult(
                status=ResultStatus.ERROR,
                message=f"Invalid option: {emoji_args}",
                suggestions=["Use: /theme emoji on|off"]
            )

    if not args or args == "list":
        # Show available themes
        items = []
        for theme_name in WEB_THEMES if client == "web" else THEMES:
            items.append({
                "text": theme_name,
                "current": False  # Can't determine current theme from context
            })

        return ListResult(
            status=ResultStatus.SUCCESS,
            message="Available themes",
            items=items
        )

    if client == "web" and args not in WEB_THEMES:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message=f"Unknown theme '{args}'. Available: {', '.join(WEB_THEMES)}",
            suggestions=["Use /theme list to see available themes"]
        )
    if client in ("web", None) and args in WEB_THEMES:
        result = ConfirmationResult(
            status=ResultStatus.SUCCESS,
            message=f"Theme switched to: {args}",
            details={"theme": args}
        )
        result.add_side_effect(SideEffectKind.SET_THEME, name=args)
        return result

    # Try to switch to the specified theme
    try:
        new_theme = get_theme(args)
        result = ConfirmationResult(
            status=ResultStatus.SUCCESS,
            message=f"Theme switched to: {new_theme.name}",
            details={"theme": args}
        )
        result.add_side_effect(SideEffectKind.SET_THEME, name=args)
        return result
    except ValueError as e:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message=str(e),
            suggestions=["Use /theme list to see available themes"]
        )


def handle_status(context: CommandContext, args: str) -> CommandResult:
    """Handle /status command - show comprehensive status information.

    Args:
        context: Command context providing access to engine client
        args: "version", "cwd", or "datetime" to toggle display settings

    Returns:
        ConfirmationResult for settings changes, KeyValueResult for status display
    """
    parts = args.strip().split() if args else []

    # Handle toggle subcommands
    if parts:
        subcommand = parts[0].lower()
        if subcommand in ("version", "cwd", "datetime"):
            # Toggle the setting
            tui_config = get_tui_config()
            key = f"show_{subcommand}"
            current_value = tui_config.get(key, subcommand != "datetime")
            new_value = not current_value

            if set_tui_config(key, new_value):
                status_text = "enabled" if new_value else "disabled"
                return ConfirmationResult(
                    status=ResultStatus.SUCCESS,
                    message=f"{key}: {status_text}. Setting saved to config file.",
                    details={key: new_value}
                )
            else:
                return ErrorResult(
                    status=ResultStatus.ERROR,
                    message="Failed to save setting",
                    error_details=f'Try manually editing ppxai-config.json: "tui": {{ "{key}": {str(new_value).lower()} }}'
                )

    # Show comprehensive status
    pairs = {}

    # Version
    pairs["Version"] = f"v{__version__}"

    # Provider and model
    provider_config = get_provider_config(context.get_provider())
    pairs["Provider"] = provider_config.get('name', context.get_provider())
    pairs["Model"] = context.get_model()

    # Working directory
    if context.engine_client:
        cwd = context.engine_client.get_working_dir() or "not set"
        pairs["Working Dir"] = cwd

    # Tools status
    tools_status = "enabled" if (context.engine_client and context.engine_client.tools_enabled) else "disabled"
    pairs["Tools"] = tools_status

    # Agent mode
    agent_status = "active" if (context.engine_client and context.engine_client.agent_mode) else "inactive"
    pairs["Agent Mode"] = agent_status

    # Bootstrap context
    if context.engine_client:
        bootstrap_status = context.engine_client.get_bootstrap_status()
        if bootstrap_status.get("loaded"):
            sources = bootstrap_status.get("sources", [])
            if sources and isinstance(sources[0], dict):
                source_name = Path(sources[0]["path"]).name if sources else "unknown"
            else:
                source_name = Path(sources[0]).name if sources else "unknown"
            char_count = bootstrap_status.get("char_count", 0)

            # Show active hints
            active_hints = context.engine_client.get_active_hints()
            active_provider = len(active_hints.get("provider_hints", []))
            active_model = len(active_hints.get("model_hints", []))
            total_active = active_provider + active_model

            if total_active > 0:
                hint_parts = []
                if active_provider:
                    inherited = "+" if active_hints.get("inherited_local") else ""
                    hint_parts.append(f"{active_provider}{inherited} provider")
                if active_model:
                    hint_parts.append(f"{active_model} model")
                hint_info = f" ({', '.join(hint_parts)} hints active)"
            else:
                defined_providers = len(bootstrap_status.get("provider_hints", []))
                defined_models = len(bootstrap_status.get("model_hints", []))
                if defined_providers or defined_models:
                    hint_info = f" ({defined_providers} provider, {defined_models} model patterns defined)"
                else:
                    hint_info = ""

            pairs["Bootstrap"] = f"{source_name} ({char_count:,} chars){hint_info}"
        else:
            pairs["Bootstrap"] = "none"

    # Session info
    if context.engine_client and context.engine_client.session:
        session = context.engine_client.session
        msg_count = len(session.get_messages())
        pairs["Messages"] = str(msg_count)

        # Usage stats
        total_usage = session.get_usage()
        if total_usage:
            cached = (
                total_usage.get('cache_read_input_tokens', 0)
                + total_usage.get('cache_creation_input_tokens', 0)
            )
            input_tokens = total_usage.get('prompt_tokens', 0) + cached
            tokens = f"{input_tokens}↓ / {total_usage.get('completion_tokens', 0)}↑"
            if cached:
                tokens += f" ({cached} cached input; {total_usage.get('cache_read_input_tokens', 0)} read, {total_usage.get('cache_creation_input_tokens', 0)} written)"
            pairs["Tokens"] = tokens
            cost = total_usage.get('estimated_cost', 0.0)
            if cost > 0:
                pairs["Cost"] = f"${cost:.4f}"

    # Status bar display settings
    tui_config = get_tui_config()
    pairs["show_version"] = "true" if tui_config.get('show_version', True) else "false"
    pairs["show_cwd"] = "true" if tui_config.get('show_cwd', True) else "false"
    pairs["show_datetime"] = "true" if tui_config.get('show_datetime', False) else "false"

    # Terminal capabilities (optional - may not be available in all environments)
    try:
        from ..tui.terminal import (
            get_capabilities,
            get_image_protocol_name,
            get_user_protocol_override,
            get_user_terminal_override,
        )
        caps = get_capabilities()

        # Show terminal with override indicator
        terminal_override = get_user_terminal_override()
        if terminal_override:
            pairs["Terminal"] = f"{caps.name} (override)"
        else:
            pairs["Terminal"] = caps.name

        pairs["True Color"] = "yes" if caps.true_color else "no"

        # Show image protocol with override indicator
        protocol_override = get_user_protocol_override()
        protocol_name = get_image_protocol_name()
        if protocol_override is not None:
            pairs["Images"] = f"{protocol_name} (override)"
        else:
            pairs["Images"] = protocol_name

        pairs["Hyperlinks"] = "yes" if caps.osc_hyperlinks else "no"
    except ImportError:
        # Terminal detection not available (e.g., in server mode)
        pass

    return KeyValueResult(
        status=ResultStatus.SUCCESS,
        message="ppxai Status",
        pairs=pairs
    )


# Rich spec templates — single source for all clients (v1.18.1).
# Previously these lived only in the VSCode extension's
# chatPanel.ts:handleSpecCommand and the server returned a stub
# template. v1.18.1 unifies: TUI/web/VSCode all reach the same
# templates via the factory's /spec handler.

_SPEC_GUIDELINES = """\
# Specification Guidelines for Best Outcomes

Writing clear, detailed specifications helps generate better code implementations. Follow this structure:

## 1. Overview
- **What**: Brief description of what you're building
- **Why**: Purpose and problem it solves
- **Language/Framework**: Specify the technology stack

## 2. Requirements
### Functional Requirements
- List specific features and behaviors
- Define input/output expectations
- Specify data structures and formats

### Non-Functional Requirements
- Performance expectations
- Security considerations
- Scalability needs
- Error handling requirements

## 3. Technical Details
- API signatures or interfaces
- Data models/schemas
- External dependencies
- Configuration needs

## 4. Constraints & Assumptions
- Platform limitations
- Library/version constraints
- Assumptions about the environment

## 5. Examples
- Sample inputs and expected outputs
- Usage scenarios
- Edge cases to consider

---

## Quick Templates

Use `/spec <type>` to see templates for specific implementation types:
- `/spec api` - REST API endpoint
- `/spec cli` - Command-line tool
- `/spec lib` - Library/module
- `/spec algo` - Algorithm implementation
- `/spec ui` - UI component
"""


_SPEC_TEMPLATES: dict[str, str] = {
    "api": """\
**REST API Endpoint Specification Template:**

**Endpoint**: [HTTP_METHOD] /api/v1/resource
**Purpose**: [What this endpoint does]

**Authentication**: [Required/Optional, type]

**Request:**
- Headers: [Content-Type, Authorization, etc.]
- Body Schema:
  ```json
  {
    "field1": "type (description)",
    "field2": "type (description)"
  }
  ```

**Response:**
- Success (200):
  ```json
  {
    "data": {},
    "message": "Success"
  }
  ```
- Error (4xx/5xx):
  ```json
  {
    "error": "Error message"
  }
  ```

**Validation Rules**: [List validation requirements]
**Business Logic**: [Describe the processing steps]
**Error Handling**: [How to handle specific errors]

**Example Request:**
```bash
curl -X POST /api/v1/resource \\
  -H "Content-Type: application/json" \\
  -d '{"field1": "value"}'
```
""",
    "cli": """\
**CLI Tool Specification Template:**

**Command**: program-name [command] [options] [arguments]
**Purpose**: [What this tool does]

**Commands:**
- `command1` - [Description]
- `command2` - [Description]

**Options:**
- `-f, --flag`: [Description, default value]
- `-o, --option <value>`: [Description]

**Arguments:**
- `arg1`: [Description, required/optional]

**Input/Output:**
- Input: [stdin, files, arguments]
- Output: [stdout, files, exit codes]

**Error Handling:**
- Exit code 0: Success
- Exit code 1: [Error type]
- Exit code 2: [Error type]

**Examples:**
```bash
program-name command1 --flag value arg1
program-name command2 -o option < input.txt > output.txt
```

**Dependencies**: [Required libraries, system tools]
**Configuration**: [Config files, environment variables]
""",
    "lib": """\
**Library/Module Specification Template:**

**Module Name**: module_name
**Purpose**: [What this library provides]
**Language**: [Python, JavaScript, Go, etc.]

**Public API:**

1. **Function/Class**: `name(param1, param2)`
   - Purpose: [What it does]
   - Parameters:
     - `param1` (type): [Description]
     - `param2` (type): [Description]
   - Returns: [Type and description]
   - Raises: [Exceptions/errors]
   - Example:
     ```python
     result = name(value1, value2)
     ```

2. **Function/Class**: [Repeat for each public interface]

**Internal Architecture:**
- [Key components and their relationships]

**Dependencies**: [External libraries needed]
**Thread Safety**: [If applicable]
**Performance Characteristics**: [Time/space complexity]

**Usage Example:**
```python
from module_name import ClassName

obj = ClassName(config)
result = obj.method(args)
```
""",
    "algo": """\
**Algorithm Specification Template:**

**Algorithm Name**: [Name or description]
**Purpose**: [Problem it solves]
**Language**: [Preferred language]

**Input:**
- Type: [Array, tree, graph, etc.]
- Constraints: [Size limits, value ranges]
- Format: [Specific structure]

**Output:**
- Type: [What the algorithm returns]
- Format: [Structure of the result]

**Requirements:**
- Time Complexity: [Target: O(n log n), etc.]
- Space Complexity: [Target: O(1), O(n), etc.]
- Special Constraints: [In-place, iterative vs recursive]

**Algorithm Approach:**
[High-level description of the approach]
- Step 1: [Description]
- Step 2: [Description]
- Step 3: [Description]

**Edge Cases to Handle:**
- Empty input
- Single element
- Duplicate values
- [Other specific cases]

**Test Cases:**
```
Input: [1, 2, 3]
Output: [expected]

Input: []
Output: [expected]

Input: [edge case]
Output: [expected]
```
""",
    "ui": """\
**UI Component Specification Template:**

**Component Name**: ComponentName
**Purpose**: [What this component displays/does]
**Framework**: [React, Vue, Angular, etc.]

**Props/Inputs:**
- `prop1` (type, required/optional): [Description, default]
- `prop2` (type, required/optional): [Description, default]

**State Management:**
- [Internal state needed]
- [External state/store]

**Events/Callbacks:**
- `onEvent1`: [When triggered, parameters]
- `onEvent2`: [When triggered, parameters]

**Visual Design:**
- Layout: [Describe structure]
- Styling: [CSS approach, theme]
- Responsive: [Mobile/desktop behavior]

**Behavior:**
- User Interactions: [Click, hover, etc.]
- Loading States: [How to show loading]
- Error States: [How to display errors]

**Accessibility:**
- ARIA labels
- Keyboard navigation
- Screen reader support

**Example Usage:**
```jsx
<ComponentName
  prop1="value"
  prop2={data}
  onEvent1={handler}
/>
```
""",
}


def handle_spec(context: CommandContext, args: str) -> CommandResult:
    """Handle /spec command - display specification templates.

    Args:
        context: Command context providing access to engine client
        args: Spec type (api, cli, lib, algo, ui) or empty for list

    Returns:
        MarkdownResult with spec template content
    """
    spec_type = args.strip().lower() if args else None

    if not spec_type:
        # Show the full guidelines + a list of available templates.
        # Previously the TUI got a 5-line stub; v1.18.1 brings the
        # rich VSCode-side guidelines to all clients.
        spec_text = _SPEC_GUIDELINES
    elif spec_type in _SPEC_TEMPLATES:
        spec_text = _SPEC_TEMPLATES[spec_type]
    else:
        # Unknown type — list the valid options.
        valid = ", ".join(sorted(_SPEC_TEMPLATES.keys()))
        spec_text = (
            f"**Unknown specification type:** `{spec_type}`\n\n"
            f"Available types: {valid}\n\n"
            f"Use `/spec` (no argument) for the full guidelines."
        )

    return MarkdownResult(
        status=ResultStatus.INFO,
        message=f"Specification Template{f': {spec_type}' if spec_type else 's'}",
        content=spec_text
    )


def handle_keys(context: CommandContext, args: str) -> CommandResult:
    """Handle /keys command - show keyboard shortcuts.

    Per ADR 0001 (Option B): TUI clients (Rich/Textual) get the rich
    binding table from `ppxai.tui.keys`. HTTP clients (web, VSCode)
    get a small MarkdownResult of cross-client universal bindings
    plus a `vscode_delegate` side-effect that opens VSCode's native
    keybinding editor for users to inspect the full list.

    Per-client structured registries (Option A) are deferred — see
    docs/TODO-v1.18.2-keys-binding-registries.md.

    Args:
        context: Command context — TUI vs HTTP determines rendering
        args: Optional subcommand ("conflicts" to show binding conflicts,
              TUI only)

    Returns:
        TextResult (TUI) or MarkdownResult + vscode_delegate (HTTP)
    """
    # Lazy import to avoid pulling in `ppxai.commands.context` at module
    # load time — context.py imports results.py which imports system.py.

    is_http = isinstance(context, ServerCommandContext)

    if not is_http:
        # In-process TUI path: use the existing rich binding table.
        try:
            from ..tui.keys import get_conflicts_table, get_keys_table
            if args and args.strip().lower() == "conflicts":
                return TextResult(
                    status=ResultStatus.INFO,
                    message=get_conflicts_table()
                )
            return TextResult(
                status=ResultStatus.INFO,
                message=get_keys_table()
            )
        except ImportError:
            # Fall through to the HTTP-style universal table.
            pass

    universal_md = (
        "## Keyboard Shortcuts (universal)\n\n"
        "| Key | Action |\n"
        "|---|---|\n"
        "| `Enter` | Submit message (web/VSCode) |\n"
        "| `Shift+Enter` | New line in input |\n"
        "| `↑` / `↓` | Command history |\n"
        "| `Esc` | Interrupt streaming |\n"
        "| `Ctrl+Enter` (or `Ctrl+J`) | Submit (Textual TUI) |\n"
        "\n"
        "### Client-specific shortcuts\n\n"
        "- **VSCode:** opens the global keybinding editor — search "
        "`ppxai` to filter to extension bindings.\n"
        "- **Web:** see https://ppxai.dev/docs/keys/web for the full list.\n"
        "- **Textual TUI:** run `/keys` inside the TUI for the live registry "
        "(needs `ppxai.tui` installed)."
    )
    result = MarkdownResult(
        status=ResultStatus.INFO,
        message="Keyboard Shortcuts",
        content=universal_md,
    )
    # Side-effect: open VSCode's keybinding editor. Web ignores the kind
    # (open enum). TUI doesn't reach this branch.
    result.add_side_effect(
        SideEffectKind.VSCODE_DELEGATE,
        command="workbench.action.openGlobalKeybindings",
    )
    return result


TERMINAL_NAME_RE = re.compile(
    r"^(?:[1-9][0-9]*|(?=[a-z0-9-]*[a-z])[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)$"
)
"""A terminal alias (ADR 0020): a terminal number from 1, or a Kubernetes
DNS label (RFC 1123: 1-63 characters of `a-z`, `0-9` and `-`, starting and
ending with a letter or digit) that contains a letter."""

TERMINAL_NAME_RULE = (
    "a terminal number from 1, or 1-63 lowercase letters, digits and '-' "
    "that starts and ends with a letter or digit and contains a letter"
)


def is_valid_terminal_name(name: str) -> bool:
    """True if `name` is a terminal alias the clients accept (ADR 0020)."""
    return bool(TERMINAL_NAME_RE.match(name))


def parse_terminal_args(args: str) -> tuple[str | None, str | None]:
    """Split `/terminal` arguments into `(name, command)`.

    `""` → `(None, None)`; `"build"` → `("build", None)`;
    `"build -- make test"` → `("build", "make test")`;
    `"-- make test"` → `(None, "make test")`. Everything after the first
    `--` is the command, kept verbatim (never shell-split), so quotes and
    pipes reach the shell as typed.

    Raises ValueError, with a message for the user, on a bad alias, an
    empty command after `--`, or text after the alias without `--`.
    """
    text = (args or "").strip()
    if not text:
        return None, None
    if text == "--" or text.startswith(("-- ", "--\t")):
        name, rest = None, text
    else:
        parts = text.split(None, 1)
        name = parts[0]
        rest = parts[1] if len(parts) > 1 else ""
        if not is_valid_terminal_name(name):
            raise ValueError(
                f"'{name}' is not a terminal alias: use {TERMINAL_NAME_RULE}"
            )
        if not rest:
            return name, None
        if not (rest == "--" or rest.startswith(("-- ", "--\t"))):
            raise ValueError(
                f"put '--' before the command: /terminal {name} -- {rest}"
            )
    command = rest[2:].strip()
    if not command:
        raise ValueError("no command after '--'")
    return name, command


def handle_terminal(context: CommandContext, args: str) -> CommandResult:
    """Handle /terminal [alias] [-- command] (ADR 0020).

    - `/terminal` opens a terminal at the working directory
      (`open_terminal {cwd}`).
    - `/terminal <alias>` opens or focuses the terminal with that alias
      (`open_terminal {cwd, name}`).
    - `/terminal [<alias>] -- <command>` types the command into that
      terminal, or the focused one without an alias, and leaves Enter to
      the user (`run_shell {command, cwd, name?}`).

    ppxai stores nothing about a client's terminals: the client keeps
    the alias map. Over HTTP (web, VS Code, tai) the answer is a short
    notification. The Rich and Textual TUIs have no terminals to
    address, so there `/terminal` shows the image-protocol help and an
    alias or command is an error.
    """
    try:
        name, command = parse_terminal_args(args)
    except ValueError as exc:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message=f"/terminal: {exc}",
            suggestions=["Usage: /terminal [alias] [-- command]"],
        )

    cwd = ""
    if context.engine_client:
        cwd = context.engine_client.get_working_dir() or ""

    if not isinstance(context, ServerCommandContext):
        if name is not None or command is not None:
            return ErrorResult(
                status=ResultStatus.ERROR,
                message="/terminal: this client has no terminals to open or type into",
                suggestions=[
                    "Use the web UI, VS Code or tai for terminal aliases",
                    "Run /terminal alone for terminal configuration help",
                ],
            )
        try:
            from ..tui.terminal import get_terminal_help
        except ImportError:
            return NotificationResult(
                status=ResultStatus.INFO,
                message="Terminal help is not available in this install",
            )
        result: CommandResult = MarkdownResult(
            status=ResultStatus.INFO,
            message="Terminal Configuration",
            content=get_terminal_help(),
        )
        result.add_side_effect(SideEffectKind.OPEN_TERMINAL, cwd=cwd)
        return result

    target = f"terminal {name}" if name else "terminal"
    named = {"name": name} if name else {}
    if command is None:
        result = NotificationResult(
            status=ResultStatus.SUCCESS, message=f"Opening {target}",
        )
        result.add_side_effect(SideEffectKind.OPEN_TERMINAL, cwd=cwd, **named)
    else:
        result = NotificationResult(
            status=ResultStatus.SUCCESS,
            message=f"Sent to {target}",
        )
        result.add_side_effect(
            SideEffectKind.RUN_SHELL, command=command, cwd=cwd, **named,
        )
    return result


# =============================================================================
# Command Registration
# =============================================================================

CommandFactory.register(CommandSpec(
    name="help",
    description="Show help and available commands",
    handler=handle_help,
    category="system",
    aliases=["h", "?"],
    usage="/help",
    # ADR 0007 step 2.5: VSCode's /help wraps this handler's output with
    # its own keyboard-shortcut augmentation (`showHelp`) — TUI/web have
    # no such shortcuts, so only vscode carries the action. Web's /help
    # intercept is a shim step 3 deletes, not a real client action.
    client_action="help.augment",
    client_action_clients=frozenset({"vscode"}),
))

CommandFactory.register(CommandSpec(
    name="theme",
    description="Switch TUI theme or emoji mode",
    handler=handle_theme,
    category="system",
    usage="/theme [list|<name>|emoji on|off]",
    # ADR 0007 step 4 (was `_THEME_SUBCOMMANDS`). Only the VERBS live
    # here. Theme NAMES are a runtime registry (ppxai/tui/themes/) and
    # keep their own completion path, as do the `emoji on|off` values.
    subcommands=[
        ("list",  "Show available themes"),
        ("emoji", "Toggle emoji mode (on|off)"),
    ],
))

CommandFactory.register(CommandSpec(
    name="status",
    description="Show status information",
    handler=handle_status,
    category="system",
    usage="/status [version|cwd|datetime]",
    # ADR 0007 step 4 (was `_STATUS_SUBCOMMANDS`).
    subcommands=[
        ("version",  "Toggle version display"),
        ("cwd",      "Toggle working directory display"),
        ("datetime", "Toggle date/time display"),
    ],
))

CommandFactory.register(CommandSpec(
    name="spec",
    description="Show specification templates",
    handler=handle_spec,
    category="system",
    usage="/spec [api|cli|lib|algo|ui]"
))

CommandFactory.register(CommandSpec(
    name="terminal",
    description="Open a terminal at the current working directory",
    handler=handle_terminal,
    category="system",
    usage="/terminal [alias] [-- command]",
    aliases=["term", "sh"],
))

CommandFactory.register(CommandSpec(
    name="keys",
    description="Show keyboard shortcuts",
    handler=handle_keys,
    category="system",
    usage="/keys [conflicts]"
))
