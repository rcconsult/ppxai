"""
Command Result Types - Type-Based Rendering Protocol

This module defines the result type hierarchy for UI-agnostic commands.
Commands return typed result objects; renderers dispatch mechanically by type.

Architecture:
- Commands return CommandResult subclasses (TextResult, TableResult, etc.)
- Each TUI framework registers renderers for each result type
- Dispatch is mechanical: renderer.render(result) → type lookup → call handler
- Zero conditional logic in rendering

v1.15.0: Type-based renderer dispatch refactoring
"""

from abc import ABC
from dataclasses import asdict, dataclass, field, is_dataclass
from enum import Enum
from typing import Any


def _jsonsafe(value: Any) -> Any:
    """Recursively coerce a value into JSON-serializable form.

    `ConfirmationResult.details` is a free-form dict that some commands
    populate with engine objects — notably `/load`, which stores raw
    `Message` dataclasses for the in-process Textual renderer to repaint
    the transcript. Those objects are fine in-process but must never reach
    the HTTP envelope (`POST /command/{name}` → `to_dict()` → JSON) as-is.

    This converts dataclasses / `to_dict()`-ables / containers into plain
    JSON types so `to_dict()` output is always `json.dumps`-able. In-process
    callers read `result.details` directly and never hit this path — only
    the wire does.
    """
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _jsonsafe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonsafe(v) for v in value]
    if isinstance(value, (bytes, bytearray)):
        return f"<{len(value)} bytes>"
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict):
        return _jsonsafe(to_dict())
    if is_dataclass(value) and not isinstance(value, type):
        return _jsonsafe(asdict(value))
    # Last resort: stringify so the wire never carries a non-serializable
    # object. The envelope-serialization test asserts to_dict() output is
    # json.dumps-able, catching any new structured type a client needs
    # *before* it silently degrades to a str() here.
    return str(value)


def display_value(value: Any) -> Any:
    """`value` as people should read it: yes/no for a bool, else unchanged.

    For rendering only. `details` keeps real booleans for the wire.
    """
    if isinstance(value, bool):
        return "yes" if value else "no"
    return value


class ResultStatus(Enum):
    """Command execution status.

    Used to color/style result rendering:
    - SUCCESS: Green, positive confirmation
    - ERROR: Red, with error details
    - WARNING: Yellow, cautionary message
    - INFO: Default, informational
    """
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


# ============================================================================
# Side-effect envelope (v1.18.1) — UI directives separate from rendered payload
# ============================================================================


class SideEffectKind:
    """Canonical names for SideEffect kinds (v1.18.1).

    Use these constants instead of bare strings when emitting:

        result.add_side_effect(SideEffectKind.OPEN_EDITOR,
                               filepath=str(path), line=42)

    Bare strings still work — kinds are an open enum on the wire —
    but the constants give you a typo-proof handle and let mypy /
    IDE rename refactors catch references. Adding a new kind: add
    the constant here AND document it in the SideEffect docstring
    below; the test_command_envelope.py sentinel asserts the two
    stay in sync.

    Removed in v1.18.1 (do not use):
      - SPAWN_TERMINAL  → use OPEN_TERMINAL
      - OPEN_PREVIEW    → use OPEN_HTML_PREVIEW
    """
    # File handling
    OPEN_EDITOR = "open_editor"        # editable; client picks editor
    OPEN_VIEWER = "open_viewer"        # read-only; client picks viewer
    SHOW_IMAGE = "show_image"          # client decodes / delegates
    SHOW_PDF = "show_pdf"              # client decodes / delegates
    REVEAL_IN_EXPLORER = "reveal_in_explorer"

    # Terminals + shells
    OPEN_TERMINAL = "open_terminal"    # cwd only
    RUN_SHELL = "run_shell"            # cwd + command pre-typed

    # Live previews
    OPEN_HTML_PREVIEW = "open_html_preview"

    # File tree / workspace
    REFRESH_FILE_TREE = "refresh_file_tree"

    # Command roster (ADR 0007 step 2)
    REFRESH_COMMAND_ROSTER = "refresh_command_roster"

    # User preferences
    SET_THEME = "set_theme"

    # Clipboard
    COPY_TO_CLIPBOARD = "copy_to_clipboard"

    # Session / engine state
    ATTACH_FILE = "attach_file"

    # Interactive prompts (engine asks the user a follow-up)
    PROMPT_QUICK_PICK = "prompt_quick_pick"
    PROMPT_TEXT = "prompt_text"

    # User-facing messages
    NOTIFY = "notify"

    # VSCode-only escape hatch (web ignores)
    VSCODE_DELEGATE = "vscode_delegate"

    @classmethod
    def all_kinds(cls) -> tuple[str, ...]:
        """Return every public kind constant (uppercase fields).

        Used by the v1.18.1 sentinel test to verify the docstring
        on `SideEffect` lists exactly the same names — no typos,
        no drift.
        """
        return tuple(
            sorted(
                getattr(cls, name)
                for name in vars(cls)
                if name.isupper() and isinstance(getattr(cls, name), str)
            )
        )


#: The kinds that REQUIRE a client round trip before the command is done.
#:
#: Every other kind is a fire-and-forget directive: a client that ignores
#: `open_editor` just doesn't open an editor, and the rendered result the
#: user asked for is already on screen. These two are different. The
#: handler returned *nothing but a question* — the work it was asked to do
#: has NOT happened yet, and it only happens when the client asks the user,
#: then re-issues the command with the answer as args (ADR 0001 / ADR
#: "Q3 (b)": stateless resume, the args carry everything).
#:
#: So a client that drops one of these leaves the command DEAD-ENDED: the
#: user sees a notification and nothing else ever happens. Because kinds
#: are an OPEN enum, that failure is completely silent at runtime — it
#: looks exactly like a command that had nothing more to say. Until
#: 2026-09-21 that was literally true of `prompt_quick_pick` in both TUIs:
#: `/show @foo` with three matches printed "3 files match 'foo'" and
#: stopped.
#:
#: `tests/test_command_parity_fence.py::TestPromptKindsAreConsumedEverywhere`
#: derives from this set and fails when ANY of the four clients (rich,
#: textual, web, vscode) stops consuming one of them. Adding a kind here
#: is therefore a commitment to implement it in all four.
CLIENT_ROUND_TRIP_KINDS: frozenset[str] = frozenset({
    SideEffectKind.PROMPT_QUICK_PICK,
    SideEffectKind.PROMPT_TEXT,
})


#: Chain bound for prompt resumes. A resumed command may legitimately
#: prompt again (`/edit` → "create it?" → a second question is allowed by
#: the protocol), but each hop is a fresh dispatch with no server memory,
#: so a handler that always prompts would loop forever in a client that
#: always answers. Clients stop after this many consecutive resumes and
#: tell the user.
MAX_PROMPT_RESUME_DEPTH = 5


def parse_quick_pick(payload: dict[str, Any]) -> tuple[str, str, list[dict[str, str]]] | None:
    """Validate a `prompt_quick_pick` payload for an in-process client.

    Pure: no I/O, no client objects. Both TUIs call it so neither
    re-derives the shape (and neither crashes on a malformed one — the
    web/VSCode handlers both bail quietly on an empty `items`, and this
    keeps the TUIs to the same contract).

    Returns `(title, command_to_resume, items)` with every item a
    `{"label": str, "value": str}` dict, or `None` when the payload
    cannot drive a resume (no command, no usable items).
    """
    command = payload.get("command_to_resume")
    if not isinstance(command, str) or not command.strip():
        return None
    raw_items = payload.get("items")
    if not isinstance(raw_items, (list, tuple)):
        return None
    items: list[dict[str, str]] = []
    for entry in raw_items:
        if not isinstance(entry, dict):
            continue
        value = entry.get("value")
        if not isinstance(value, str):
            continue
        label = entry.get("label")
        items.append({
            "label": str(label) if isinstance(label, str) and label else value,
            "value": value,
        })
    if not items:
        return None
    title = payload.get("title")
    return (
        str(title) if isinstance(title, str) and title else "Pick one",
        command.strip(),
        items,
    )


def parse_prompt_text(payload: dict[str, Any]) -> tuple[str, str, str, str] | None:
    """Validate a `prompt_text` payload for an in-process client.

    Returns `(question, command_to_resume, original_args, placeholder)`
    or `None` when the payload cannot drive a resume.
    """
    command = payload.get("command_to_resume")
    if not isinstance(command, str) or not command.strip():
        return None
    title = payload.get("title")
    question = payload.get("question")
    prompt = (
        (title if isinstance(title, str) and title else None)
        or (question if isinstance(question, str) and question else None)
        or "More detail needed"
    )
    original = payload.get("original_args")
    placeholder = payload.get("placeholder")
    return (
        str(prompt),
        command.strip(),
        str(original) if isinstance(original, str) else "",
        str(placeholder) if isinstance(placeholder, str) else "",
    )


def resume_command_line(command_to_resume: str, args: str) -> str:
    """Build the line an in-process client re-dispatches after a prompt.

    The shape the JS clients already use (`/<cmd> <value>`), so a TUI
    resume goes down EXACTLY the path a typed slash command takes — no
    second dispatch route, no second arg-parsing rule. `args` reaches the
    handler verbatim, spaces and flags included (`/edit --create a b.txt`,
    `/checkpoint clear --yes`), because handlers take the remainder of the
    line as one string.
    """
    args = (args or "").strip()
    return f"/{command_to_resume} {args}".rstrip()


def prompt_text_resume_args(original_args: str, reply: str) -> str:
    """Join a `prompt_text` reply onto the original args.

    The em-dash separator is the wire contract (`side-effects.js`,
    `sideEffectsHandler.ts`): handlers can split on it to tell the
    original brief from the elaboration.
    """
    reply = (reply or "").strip()
    original = (original_args or "").strip()
    if not reply:
        return original
    return f"{original} — {reply}" if original else reply


@dataclass
class SideEffect:
    """A UI directive emitted alongside a CommandResult.

    Side-effects are orthogonal to the rendered payload: a command
    can return a TableResult AND tell the client "also open a
    terminal at this cwd". Clients pattern-match on `kind` and
    ignore unknown kinds — adding a new kind is non-breaking.

    The contract is "name the user's intent, let the client choose
    the rendering". Web builds panels (xterm.js, CodeMirror,
    embedded iframe); VSCode delegates to native APIs
    (createTerminal, showTextDocument, executeCommand('vscode.open'))
    so users get their shell, IntelliSense, debugging integration,
    installed image/PDF extensions, etc.

    Known kinds (v1.18.1):
      - "open_editor"        payload: {filepath, line?, column?}
            User wants to edit this file. Web → CodeMirror panel.
            VSCode → showTextDocument(preview=False) in primary col.

      - "open_viewer"        payload: {filepath, line?, column?}
            User wants to view this file read-only. Web → preview
            panel. VSCode → executeCommand('vscode.open',
            preview=True, viewColumn=Beside).

      - "open_terminal"      payload: {cwd, name?}
            User wants a terminal at this cwd. `name` is the terminal's
            alias (ADR 0020: a number from 1, or a DNS label with a
            letter); with it the client opens or focuses the terminal
            with that alias, without it the focused or a new one. The
            client keeps the alias map; ppxai stores none. Web →
            xterm.js panel. VSCode → the terminal named `name`, else
            window.createTerminal({name, cwd}).show().

      - "run_shell"          payload: {command, cwd, name?}
            open_terminal, then the command TYPED, never run: the user
            presses Enter (ADR 0020, every client). `name` as above.
            Web → TerminalView.typeText(command). VSCode →
            sendText(command, false).

      - "open_html_preview"  payload: {filepath, url, served?, proxied?}
            User wants live HTML preview with reload. Web → iframe
            in side panel. VSCode → existing previewPanel.ts
            WebviewPanel.

      - "show_image"         payload: {filepath}
            User wants to view an image. Web → inline <img> viewer.
            VSCode → executeCommand('vscode.open', uri) (delegates
            to user's installed image-viewer extension).

      - "show_pdf"           payload: {filepath}
            User wants to view a PDF. Web → embedded PDF.js viewer.
            VSCode → executeCommand('vscode.open', uri) (delegates
            to user's PDF extension).

      - "reveal_in_explorer" payload: {filepath}
            User wants the file highlighted in the file tree. Web →
            scroll/expand FileTreeComponent. VSCode →
            executeCommand('revealInExplorer', uri).

      - "refresh_file_tree"  payload: {cwd}
            The working tree changed; clients refresh their views.
            Web → FileTreeComponent.refresh(). VSCode → usually no-op
            (auto-watches), or workbench.files.action.refreshFilesExplorer.

      - "refresh_command_roster" payload: {version}
            The command registry changed (today: /reload re-imported
            ~/.ppxai/commands/*.py), so a client that fetched
            `GET /commands` at startup is holding a stale roster and
            should refetch. `version` is the registry's new roster
            version, so a client can skip the refetch when it already
            holds that version. Web/VSCode → refetch the endpoint
            (wired in ADR 0007 step 3; until then they ignore the kind,
            as the open-enum contract allows). TUI → no-op, they read
            the registry in-process.

      - "set_theme"          payload: {name}
            User picked a theme. Web → swap CSS class on body.
            VSCode → no-op (the user's VSCode theme is independent
            of the webview's theme).

      - "copy_to_clipboard"  payload: {text}
            User wants text on the system clipboard. Web →
            navigator.clipboard.writeText(). VSCode →
            vscode.env.clipboard.writeText(). The capability is
            client-dependent — kind makes that explicit.

      - "attach_file"        payload: {filepath} | {file_id}
            User asked to attach a file to the current session.
            Web → existing drag-drop handler / SessionFileStore
            upload. VSCode → similar via the extension's own attach
            path. TUI → uses the path directly.

      - "prompt_quick_pick"  payload: {title, items: [{label, value}],
                                       command_to_resume}
            Engine needs the user to pick one of N options before
            the command can complete. Web → clickable list in chat.
            VSCode → window.showQuickPick(items). Rich → numbered
            list + number prompt. Textual → QuickPickDialog modal.
            **The chosen `value` IS the literal next args** — the
            client re-dispatches `/<command_to_resume> <value>`
            (`resume_command_line()` above builds that line for the
            in-process clients). No server-side continuation state
            and no template: an earlier draft of this docstring
            named `request_id` and `resolved_arg_template` fields
            that nothing has ever emitted or read.
            See ADR 0001 for the resume protocol decision.
            This kind is in CLIENT_ROUND_TRIP_KINDS: a client that
            ignores it dead-ends the command.

      - "prompt_text"        payload: {title, question, command_to_resume,
                                       original_args?, placeholder?}
            Engine needs a free-text follow-up before the command
            can complete (e.g. /auto rejected for being too vague).
            Web → input field rendered in chat. VSCode →
            window.showInputBox({prompt: question}). On submit,
            the client re-issues POST /command/<command_to_resume>
            with args = "<original_args> — <user_reply>" (em-dash
            separator so handlers can distinguish the elaboration
            from the original brief). No server-side continuation
            state per the ADR 0001 resume protocol — the args
            carry everything. Rich → Prompt.ask. Textual →
            PromptDialog modal. This kind is in
            CLIENT_ROUND_TRIP_KINDS: a client that ignores it
            dead-ends the command.

      - "notify"             payload: {level: "info"|"warn"|"error",
                                       message}
            User-visible message that doesn't fit the result payload.
            Web → toast in chat. VSCode → showInformationMessage /
            showWarningMessage / showErrorMessage by level.

      - "vscode_delegate"    payload: {command, args}
            Escape hatch: invoke an arbitrary VSCode command via
            executeCommand(command, *args). Web ignores. Use
            sparingly — most things should have a stable kind so
            web has parity.

    Removed in v1.18.1 (renamed for consistency):
      - "spawn_terminal"  → "open_terminal"
      - "open_preview"    → "open_html_preview"
      - "open_editor" with read_only flag → split into
        "open_editor" (editable) + "open_viewer" (read-only)
    """
    kind: str
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"kind": self.kind, **self.payload}


@dataclass
class CommandResult(ABC):
    """Base result type - all results inherit from this.

    Commands return specific result types (NotificationResult, TableResult, etc.).
    Renderer dispatch is type-based - no conditional logic needed.

    Attributes:
        status: Execution status (SUCCESS, ERROR, WARNING, INFO)
        message: Human-readable message describing the result
        metadata: Optional metadata for extended information
        side_effects: UI directives orthogonal to the rendered payload.
            Populated by handlers that need to open panels, spawn
            terminals, refresh widgets, etc. The HTTP route layer
            promotes this field into the v1 envelope's `side_effects`
            array; in-process callers (Rich/Textual) read it directly.
    """
    status: ResultStatus
    message: str
    metadata: dict[str, Any] = field(default_factory=dict)
    side_effects: list[SideEffect] = field(default_factory=list)

    @property
    def success(self) -> bool:
        """Check if result indicates success."""
        return self.status == ResultStatus.SUCCESS

    @property
    def failed(self) -> bool:
        """Check if result indicates failure."""
        return self.status == ResultStatus.ERROR

    def add_side_effect(self, kind: str, **payload: Any) -> None:
        """Append a UI directive to this result. Handler convenience helper."""
        self.side_effects.append(SideEffect(kind=kind, payload=payload))

    def to_dict(self) -> dict:
        """Serialize result for HTTP/JSON transport.

        Used by POST /command/{name} endpoint to return CommandResult as JSON.
        Subclasses override to add their specific fields.

        Note: `side_effects` is NOT included here — the route layer
        promotes them into the envelope so the wire shape stays clean.
        In-process TUI callers read `result.side_effects` directly.
        """
        return {
            "type": type(self).__name__,
            "status": self.status.value,
            "message": self.message,
            "metadata": self.metadata,
        }


# ============================================================================
# Display Result Types - User Communication
# ============================================================================

@dataclass
class NotificationResult(CommandResult):
    """Success/info notification result (toast-style).

    Used for: Quick success confirmations, info messages
    Replaces: 25% of generic TextResult usage

    Rendering:
    - Rich: Brief console message (green/yellow/default)
    - Textual: Chat message or brief toast notification

    Example:
        NotificationResult(
            status=ResultStatus.SUCCESS,
            message="Provider switched to openai"
        )
    """
    auto_dismiss: bool = True  # For future toast implementation

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["auto_dismiss"] = self.auto_dismiss
        return d


@dataclass
class ErrorResult(CommandResult):
    """Structured error result with suggestions.

    Used for: Command failures, validation errors, exceptions
    Replaces: 10% of generic TextResult usage

    Rendering:
    - Rich: Red error message + dim details/suggestions
    - Textual: Red chat message with expandable details

    Example:
        ErrorResult(
            status=ResultStatus.ERROR,
            message="File not found: config.json",
            error_details="FileNotFoundError: [Errno 2] No such file",
            suggestions=["Run /pwd to check current directory",
                        "Use /cd to navigate to correct location"]
        )
    """
    error_details: str | None = None
    suggestions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["error_details"] = self.error_details
        d["suggestions"] = self.suggestions
        return d


@dataclass
class ConfirmationResult(CommandResult):
    """Action completed confirmation.

    Used for: Operation confirmations with brief details
    Replaces: 8% of generic TextResult usage

    Rendering:
    - Rich: Brief confirmation message
    - Textual: Brief chat message

    Example:
        ConfirmationResult(
            status=ResultStatus.SUCCESS,
            message="History cleared (42 messages)",
            details={"messages_cleared": 42, "session": "my-session"}
        )
    """
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = super().to_dict()
        # details is free-form and may hold engine objects in-process
        # (e.g. /load stores raw Message dataclasses for the Textual
        # renderer). Sanitize to JSON-safe types for the wire — in-process
        # callers read self.details directly and never hit this.
        d["details"] = _jsonsafe(self.details)
        return d


@dataclass
class AIResponseResult(CommandResult):
    """AI-generated content result with code blocks.

    Used for: /generate, /test, /docs, /explain, /debug output
    Replaces: 6% of generic TextResult usage

    Rendering:
    - Rich: Markdown rendering with code blocks
    - Textual: Markdown in chat view

    Example:
        AIResponseResult(
            status=ResultStatus.SUCCESS,
            message="Generated test cases",
            content="Here are the test cases:\n\n```python\n...\n```",
            code_blocks=[{"language": "python", "code": "def test_foo(): ..."}]
        )
    """
    content: str = ""  # Full markdown content
    code_blocks: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["content"] = self.content
        d["code_blocks"] = self.code_blocks
        return d


# ============================================================================
# Structured Data Result Types
# ============================================================================

@dataclass
class TableResult(CommandResult):
    """Tabular data result.

    Used for: session lists, tool lists, usage stats, model lists, checkpoints

    Rendering:
    - Rich: Rich Table widget
    - Textual: DataTable in side panel

    Example:
        TableResult(
            status=ResultStatus.SUCCESS,
            message="3 sessions found",
            columns=["Name", "Created", "Provider", "Model"],
            rows=[
                ["session1", "2024-01-20", "gemini", "gemini-3.8-flash"],
                ["session2", "2024-01-21", "openai", "gpt-4"]
            ]
        )
    """
    columns: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["columns"] = self.columns
        d["rows"] = self.rows
        return d


@dataclass
class TreeResult(CommandResult):
    """Hierarchical tree structure result.

    Used for: context sources, file trees, nested config, help categories

    Rendering:
    - Rich: Rich Tree widget
    - Textual: Tree in side panel

    Example:
        TreeResult(
            status=ResultStatus.SUCCESS,
            message="Context sources loaded",
            root={
                "label": "Bootstrap Context",
                "children": [
                    {"label": "~/.ppxai/AGENTS.md [global] 1.2KB", "children": []},
                    {"label": "project/AGENTS.md [project] 3.5KB", "children": []}
                ]
            }
        )
    """
    root: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Serialize TreeResult including the `root` payload.

        v1.18.4 fix: pre-v1.18.4, this class inherited CommandResult's
        to_dict which only emitted `type/status/message/metadata` —
        silently dropping the `root` tree on the wire. HTTP clients
        (web/VSCode) saw an empty container instead of the tree.
        Same class of bug as `CompositeResult.to_dict()` fixed in
        v1.18.3 (commit 848b4d99). DirectoryTreeResult subclass
        inherits this fix automatically.
        """
        d = super().to_dict()
        d["root"] = self.root
        return d


@dataclass
class DirectoryListingResult(TableResult):
    """Directory listing result — subscribable via event bus.

    Subtype of TableResult for typed dispatch. Renderers that handle
    TableResult automatically handle this. Event bus can map this type
    to UI_DIRECTORY_LISTED for widget subscribers (e.g. file tree sidebar).

    v1.16.0: File navigation commands
    """
    pass


@dataclass
class DirectoryTreeResult(TreeResult):
    """Directory tree result — subscribable via event bus.

    Subtype of TreeResult for typed dispatch. Renderers that handle
    TreeResult automatically handle this. Event bus can map this type
    to UI_TREE_LOADED for widget subscribers (e.g. file tree sidebar).

    v1.16.0: File navigation commands
    """
    pass


@dataclass
class ListResult(CommandResult):
    """List of items with optional styling.

    Used for: provider lists, model lists, spec templates

    Rendering:
    - Rich: Bulleted list with icons
    - Textual: Formatted list in chat

    Example:
        ListResult(
            status=ResultStatus.SUCCESS,
            message="5 providers available",
            items=[
                {"text": "gemini", "icon": "🌐", "badge": "default"},
                {"text": "openai", "icon": "🤖", "badge": "premium"}
            ]
        )
    """
    items: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["items"] = self.items
        return d


@dataclass
class KeyValueResult(CommandResult):
    """Key-value pairs result.

    Used for: config display, version info, status information

    Rendering:
    - Rich: Formatted key-value pairs
    - Textual: Formatted key-value in chat

    Example:
        KeyValueResult(
            status=ResultStatus.SUCCESS,
            message="System information",
            pairs={
                "Version": "1.15.0",
                "Python": "3.11.5",
                "Platform": "macOS-arm64"
            }
        )
    """
    pairs: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["pairs"] = self.pairs
        return d


# ============================================================================
# File & Media Result Types
# ============================================================================

@dataclass
class FileViewResult(CommandResult):
    """File content with syntax highlighting.

    Used for: code display (/show), log viewing, config inspection

    Rendering:
    - Rich: Syntax highlighted code with line numbers
    - Textual: CodeEditor in side panel

    Example:
        FileViewResult(
            status=ResultStatus.SUCCESS,
            message="Opened config.json",
            filepath="/path/to/config.json",
            content='{"key": "value"}',
            language="json",
            line_highlight=5,
            read_only=True
        )
    """
    filepath: str = ""
    content: str = ""
    language: str | None = None
    line_highlight: int | None = None
    col_highlight: int | None = None
    read_only: bool = True

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["filepath"] = self.filepath
        d["content"] = self.content
        d["language"] = self.language
        d["line_highlight"] = self.line_highlight
        d["col_highlight"] = self.col_highlight
        d["read_only"] = self.read_only
        return d


@dataclass
class MarkdownResult(CommandResult):
    """Markdown content for rich rendering.

    Used for: README files, documentation, release notes, AGENTS.md

    Rendering:
    - Rich: Rich Markdown widget
    - Textual: Markdown widget in side panel with proper formatting

    Example:
        MarkdownResult(
            status=ResultStatus.SUCCESS,
            message="Displaying README.md",
            filepath="/path/to/README.md",
            content="# Title\\n\\nSome **bold** text..."
        )
    """
    filepath: str = ""
    content: str = ""

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["filepath"] = self.filepath
        d["content"] = self.content
        return d


@dataclass
class ImageResult(CommandResult):
    """Image display result for plots, charts, generated images.

    Used for: matplotlib plots, pandas visualizations, generated images from tools

    Rendering:
    - Rich: Image path + thumbnail (if terminal supports)
    - Textual: ImageViewer in side panel with zoom/pan

    Example:
        ImageResult(
            status=ResultStatus.SUCCESS,
            message="Sales Chart Generated",
            filepath="output/sales_2024.png",
            image_data=None,  # Optional: base64 for inline
            format="png",
            metadata={"width": 1920, "height": 1080, "dpi": 300}
        )
    """
    filepath: str = ""
    image_data: str | None = None  # Base64 encoded image data (optional)
    format: str = "png"  # png, jpg, svg, etc.

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["filepath"] = self.filepath
        d["image_data"] = self.image_data
        d["format"] = self.format
        return d


@dataclass
class PreviewResult(CommandResult):
    """Live HTML preview result.

    Used for: /preview command - live-reloading HTML in browser/iframe

    Rendering:
    - Rich: Start PreviewServer, open browser, show URL
    - Textual: Start PreviewServer, open browser, show notification
    - Web App: iframe in split panel (via server /preview/ endpoint)
    - VSCode: WebviewPanel with FileSystemWatcher

    Example:
        PreviewResult(
            status=ResultStatus.SUCCESS,
            message="Preview: index.html",
            filepath="/path/to/index.html",
            url="http://localhost:54321/"
        )
    """
    filepath: str = ""
    url: str = ""

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["filepath"] = self.filepath
        d["url"] = self.url
        return d


# ============================================================================
# Operations Result Types
# ============================================================================

@dataclass
class ProgressResult(CommandResult):
    """Progress indicator for long operations.

    Used for: agent task progress, file downloads, batch operations

    Rendering:
    - Rich: Progress bar or percentage
    - Textual: Status bar + chat message

    Example:
        ProgressResult(
            status=ResultStatus.INFO,
            message="Processing files",
            current=7,
            total=10,
            description="Analyzing file.py"
        )
    """
    current: int = 0
    total: int = 100
    description: str = ""

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["current"] = self.current
        d["total"] = self.total
        d["description"] = self.description
        return d


@dataclass
class DiffResult(CommandResult):
    """Structured diff data for before/after comparisons.

    Used for: /undo, /checkpoint diff, agent rollbacks

    Rendering:
    - Rich: Unified diff format with colors
    - Textual: Diff viewer in side panel (or inline)

    Example:
        DiffResult(
            status=ResultStatus.SUCCESS,
            message="Checkpoint diff",
            files=[
                {
                    "path": "config.json",
                    "old_content": "...",
                    "new_content": "...",
                    "hunks": [...]
                }
            ],
            summary="3 files changed, 42 insertions(+), 15 deletions(-)"
        )
    """
    files: list[dict[str, Any]] = field(default_factory=list)
    summary: str = ""

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["files"] = self.files
        d["summary"] = self.summary
        return d


# ============================================================================
# Interactive Result Types (Future: User Input)
# ============================================================================

@dataclass
class ConsentResult(CommandResult):
    """Request user consent/confirmation before action.

    Used for: destructive operations, file edits, agent tasks, tool execution

    Rendering:
    - Rich: Prompt in console (input)
    - Textual: Modal dialog with buttons

    Example:
        ConsentResult(
            status=ResultStatus.INFO,
            message="Execute 'rm -rf /' command?",
            question="This will delete all files. Continue?",
            options=["Allow", "Deny", "Always Allow"],
            default="Deny",
            context={"command": "rm -rf /", "risk": "high"}
        )
    """
    question: str = ""
    options: list[str] = field(default_factory=lambda: ["Allow", "Deny"])
    default: str = "Deny"
    context: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["question"] = self.question
        d["options"] = self.options
        d["default"] = self.default
        d["context"] = self.context
        return d


@dataclass
class PromptResult(CommandResult):
    """Request text input from user.

    Used for: missing arguments, interactive configuration

    Rendering:
    - Rich: Input prompt in console
    - Textual: Input modal dialog

    Example:
        PromptResult(
            status=ResultStatus.INFO,
            message="Session name required",
            prompt="Enter session name:",
            placeholder="my-session",
            default="",
            validation=r"^[a-z0-9-]+$"
        )
    """
    prompt: str = ""
    placeholder: str = ""
    default: str = ""
    validation: str | None = None  # Regex pattern

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["prompt"] = self.prompt
        d["placeholder"] = self.placeholder
        d["default"] = self.default
        d["validation"] = self.validation
        return d


# ============================================================================
# Composite Result Types - Multiple Outputs
# ============================================================================

@dataclass
class CompositeResult(CommandResult):
    """Container for multiple result types from single operation.

    Used for: tool executions that produce multiple outputs (image + table + text)

    Rendering:
    - Rich: Iterate and render each sub-result sequentially
    - Textual: ArtifactPanel with tabs for each sub-result

    Example:
        CompositeResult(
            status=ResultStatus.SUCCESS,
            message="Analysis complete",
            results=[
                ImageResult(...),  # Plot
                TableResult(...),  # Summary stats
                NotificationResult(...)  # Completion message
            ]
        )
    """
    results: list[CommandResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Serialize sub-results so HTTP clients can render the composite.

        Without this override, the base class returns only type/status/
        message/metadata — the `results` list is silently dropped and
        web/VSCode see an empty container. Each sub-result is serialized
        via its own `to_dict()` so nested types (TableResult, ImageResult,
        ...) survive the wire transit.
        """
        d = super().to_dict()
        d["results"] = [r.to_dict() for r in self.results]
        return d


@dataclass
class ToolExecutionResult(CommandResult):
    """Specialized result for tool execution with artifacts.

    Used for: agent tool execution, script running

    Rendering:
    - Rich: Execution summary + artifacts sequentially
    - Textual: Execution summary in chat + ArtifactPanel for artifacts

    Example:
        ToolExecutionResult(
            status=ResultStatus.SUCCESS,
            message="Script executed successfully",
            tool_name="python",
            duration=2.5,
            stdout="Processing data...\nGenerating chart...",
            stderr="",
            exit_code=0,
            artifacts=[
                ImageResult(...),
                TableResult(...)
            ]
        )
    """
    tool_name: str = ""
    duration: float = 0.0
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    artifacts: list[CommandResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Serialize execution payload + nested artifacts.

        Mirrors `CompositeResult.to_dict()` for the `artifacts` list:
        each artifact is serialized via its own `to_dict()` so nested
        result types (TableResult, ImageResult, ...) survive the wire.
        """
        d = super().to_dict()
        d["tool_name"] = self.tool_name
        d["duration"] = self.duration
        d["stdout"] = self.stdout
        d["stderr"] = self.stderr
        d["exit_code"] = self.exit_code
        d["artifacts"] = [a.to_dict() for a in self.artifacts]
        return d


# ============================================================================
# Fallback Result Type
# ============================================================================

@dataclass
class TextResult(CommandResult):
    """Generic text message result (fallback).

    Used for: Edge cases not covered by specific types (<1% usage)

    Rendering:
    - Rich: Basic console.print with status coloring
    - Textual: Basic chat message

    Example:
        TextResult(
            status=ResultStatus.SUCCESS,
            message="Operation completed",
            error_details="Optional error trace"
        )
    """
    error_details: str | None = None

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["error_details"] = self.error_details
        return d


# Export all result types for easy importing
__all__ = [
    # Enums
    "ResultStatus",
    # Base
    "CommandResult",
    "SideEffect",
    "SideEffectKind",
    # Display
    "NotificationResult",
    "ErrorResult",
    "ConfirmationResult",
    "AIResponseResult",
    # Structured Data
    "TableResult",
    "TreeResult",
    "ListResult",
    "KeyValueResult",
    # File & Media
    "FileViewResult",
    "MarkdownResult",
    "ImageResult",
    "PreviewResult",
    # Operations
    "ProgressResult",
    "DiffResult",
    # Interactive
    "ConsentResult",
    "PromptResult",
    # Composite
    "CompositeResult",
    "ToolExecutionResult",
    # Fallback
    "TextResult",
]
