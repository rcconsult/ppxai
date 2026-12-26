"""
Engine Client - Main facade for the ppxai engine.

This is the primary interface for all frontends (TUI, VSCode, Web).
It has no UI dependencies and communicates via events.
"""

import asyncio
import json
import threading
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

from ..checkpoint import CheckpointManager
from ..common.logger import get_logger
from ..config import (
    PROVIDERS,
    ensure_initialized,
    get_agent_config,
    get_api_key,
    get_base_url,
    get_debug_log_enabled,
    get_shell_config,
)
from ..config import (
    reload_config as _reload_config,
)
from ..constants import Default
from ..prompts import CODING_PROMPTS
from . import (
    bootstrap_ops,
    checkpoint_ops,
    consent_ops,
    multimodal_ops,
    provider_ops,
    session_ops,
)
from .app_state import AppState
from .bootstrap import BootstrapContext
from .chat import chat_simple, chat_with_tools
from .context import ContextInjector, ScopedBootstrapSource
from .file_ref import resolve_file_reference as _resolve
from .providers.base import BaseProvider
from .session import SessionManager
from .sources import SourceLedger
from .session_store import SessionFileStore
from .tools.builtin import register_all_builtin_tools
from .tools.builtin.shell import terminate_subprocess_tree
from .tools.manager import ToolManager
from .tools.parser import parse_tool_call
from .types import (
    Event,
    EventType,
    Message,
    MessageContent,
    ModelInfo,
    ProviderInfo,
    UsageStats,
    extract_attachment_refs,
)
from .providers import create_provider  # noqa: F401 — patched by tests

logger = get_logger("tui")


# Fields that change flow to SSE `state_sync` events for connected web /
# VSCode clients. Hoisted to module-level so `GET /state` can return the
# exact same shape for reconnect catch-up without re-deriving the list.
# Excludes high-frequency fields (is_streaming, cancel_requested, usage
# tokens) which clients read from STREAM_END metadata, not state_sync.
SSE_SYNC_FIELDS = frozenset({
    "provider", "model", "tools_enabled", "tools_verbose",
    "agent_mode", "auto_route", "working_dir",
    "session_name", "debug_log",
    "context_attachments",  # v1.17.4 Phase 3.3
    "agent_beat",  # P0 (v1.18.0) — per-iteration heartbeat state
    "model_supports_vision",  # v1.18.6 — drives attach-button badge + per-file warning
    "background_agents",  # v1.19.0 (Inc 9) — active /v1/agent/* runs mirror
})


class EngineClient:
    """Main engine client - the facade for all engine functionality.

    This is the primary interface for all frontends (TUI, VSCode, Web).
    All communication is via events and data structures, never direct console output.
    """

    def __init__(
        self,
        config: dict[str, Any] | None = None,
        consent_callback: Callable | None = None,
        shell_consent_callback: Callable | None = None,
        *,
        load_bootstrap_files: bool = True,
    ):
        """Initialize the engine client.

        Args:
            config: Optional configuration dictionary
            consent_callback: Optional callback for file edit consent (v1.11.0)
                             Signature: async (file_path: str) -> tuple[bool, str]
                             Returns: (approved: bool, response: str)
                             response can be: "y", "n", "always", "never"
            shell_consent_callback: Optional callback for shell command consent (v1.11.2)
                             Signature: async (command: str, working_dir: str, risk_level: str) -> tuple[bool, str]
                             Returns: (approved: bool, response: str)
                             response can be: "y", "n", "always", "never"
            load_bootstrap_files: False keeps AGENTS.md/CLAUDE.md and the other
                             bootstrap files out of this engine for its whole
                             life: at construction, in set_working_dir() and on
                             reload. For embedders whose prompts must not pick
                             up files from the host. True follows the
                             `bootstrap` block of the config.
        """
        # Load .env and the config file if no entry point has yet, so an
        # embedder's EngineClient() sees its providers instead of an empty
        # table (every set_provider() then returned False, silently).
        ensure_initialized()

        self.config = config or {}
        self.provider: BaseProvider | None = None
        self.provider_name: str = ""
        self.model: str = ""

        self.tool_manager = ToolManager()
        self.session = SessionManager()
        self.tools_enabled: bool = False

        # Per-engine system-prompt override (v1.19.x). When set, chat() uses
        # THIS instead of the provider's config system_prompt. The v1 agent
        # tier (/v1/agent/task) sets it to the bounded-agent framing + any
        # caller-supplied `system` (rendered AGENT.md), so an agent run isn't
        # steered by the interactive-chat system prompt (which, e.g. for
        # Perplexity, encourages native web search over granted tools). None =
        # fall back to config (unchanged behavior for normal chat clients).
        self.system_prompt_override: str | None = None

        # Binary file store for multimodal attachments (v1.17.4 Phase 2.1a).
        # Owned by the engine and shared with the session manager, which
        # uses it during serialize/deserialize to rewrite inline base64
        # into compact file_id references. Tools (ReadPdfTool,
        # GetPdfPageImageTool, future Excel/PPTX tools) resolve file_ids
        # through `engine.file_store.get(file_id)`. Web/VSCode clients
        # will fetch thumbnails via a server endpoint keyed on file_id.
        self.file_store = SessionFileStore()
        self.session.file_store = self.file_store

        # Canonical observable state — single source of truth shared across
        # all clients. Mutators below keep this in sync with instance fields.
        self.state = AppState()

        # Wire session → AppState sync callbacks
        self.session.on_usage_updated = self._sync_usage_to_state
        self.session.on_name_changed = lambda name: self.state.update(
            session_id=name, session_name=name
        )
        # Every time session.messages mutates (add_message, remove_last_message,
        # clear, load, strip_to_user_messages, validate_and_fix_alternation)
        # refresh the AppState fields that mirror message-list state. Each
        # client reads AppState and never scans session.messages itself.
        # Adding a new message-derived field? Add a `_refresh_<thing>()`
        # method below and call it from `_on_messages_changed`.
        self.session.on_messages_changed = self._on_messages_changed
        # Sync initial session name
        self.state.set("session_name", self.session.session_name)
        # Initial snapshot — sets AppState fields so any early subscriber
        # sees a consistent shape.
        self._on_messages_changed()

        # Context injection for automatic file content inclusion
        self.context_injector = ContextInjector()
        self.auto_inject_context: bool = True  # Enabled by default

        # Track injected contexts for /context command
        self._injected_contexts: list[dict[str, Any]] = []

        # Bootstrap context from AGENTS.md/CLAUDE.md (v1.14.0, v1.14.2 scopes)
        self._load_bootstrap_files = load_bootstrap_files
        self._bootstrap_context: BootstrapContext | None = None
        self._bootstrap_sources: list[ScopedBootstrapSource] = []

        # Interrupt handling for graceful stream cancellation
        self._interrupted: bool = False
        # ADR 0019: the numbered sources of the turn in progress. A fresh
        # ledger per chat() call (or the caller's, for a resumed /task run);
        # chat.py installs it for each tool call.
        self.turn_sources: SourceLedger = SourceLedger()
        self._turn_start: int = 0  # index of the turn's first message

        # Active asyncio subprocesses spawned by tools (v1.18.3 P3).
        # interrupt_stream() terminates these so a hung shell command
        # (e.g. `python main.py &` that deadlocks on inherited pipe FDs)
        # cannot starve POST /interrupt by holding the event loop.
        self._active_subprocesses: list["asyncio.subprocess.Process"] = []

        # File edit consent callback (Phase 1: v1.11.0)
        self.consent_callback = consent_callback

        # Shell command consent callback (v1.11.2)
        self.shell_consent_callback = shell_consent_callback

        # Agent mode for autonomous task execution (v1.11.8)
        self._agent_mode: bool = False

        # Checkpoint manager for atomic multi-file rollback (v1.12.0)
        self._checkpoint_manager: CheckpointManager | None = None
        self._last_checkpoint_id: str | None = None
        # Track files edited by agent during current task (v1.12.0)
        self._agent_edited_files: set = set()

        # Verbose mode for tool output display (matches TUI behavior)
        self._tools_verbose: bool = False

        # Track last model switch context reset (v1.16.0, A3)
        # Set by set_model() when reset_context strips messages
        self.last_model_switch_reset: int = 0

        # Authoritative token-count baseline for the context indicator
        # (v1.18.4 Item A). After every successful turn the provider
        # returns exact `prompt_tokens` and `completion_tokens` for the
        # request it just processed; together they describe the BPE
        # token count of `session.messages` immediately after the
        # assistant reply is appended. Storing the snapshot here lets
        # `get_context_info()` fall back to chars/4 only for messages
        # added since the last usage event (e.g. the user's pending
        # next message), eliminating the 20-30% under-count that
        # chars/4 produces for code-heavy contexts.
        self._last_known_message_tokens: int = 0
        self._last_known_message_count: int = 0

        # Suppress hint logging during internal set_model calls from set_provider()
        # Initialized here so the flag always exists on the instance (not just on first
        # set_provider call).  _log_model_hints_transition reads it via getattr so a
        # missing attribute would fall back to False (unsuppressed), but explicit
        # initialization makes the intent clear and avoids any early-call edge cases.
        self._suppress_hint_log: bool = False

        # Shown once as an INFO event on the next chat turn. Set by
        # restore_session() when the session was recorded on a chat provider
        # that has since been removed (ADR 0015).
        self._pending_provider_notice: str | None = None

        # Event side-channel for SSE streaming (consent requests, state sync).
        # Protected by a lock — SSE drain loop pops while listeners/callbacks append.
        self._event_queue: list[Event] = []
        self._event_queue_lock = threading.Lock()

        # Push AppState changes to SSE side-channel so connected web/VSCode
        # clients stay in sync. Whitelist lives at module level (SSE_SYNC_FIELDS)
        # so GET /state can return the exact same shape on reconnect without
        # re-deriving the set. See the constant definition above for which
        # fields are deliberately excluded.
        for _field in SSE_SYNC_FIELDS:
            self.state.on(_field, lambda v, k=_field: self.enqueue_event(
                Event(type=EventType.STATE_SYNC, data={k: v})
            ))

        # Load configuration (including shell command patterns)
        self._load_config()

        # Sync AppState.debug_log from persisted config (v1.17.4 fix).
        # initialize() already enabled the file logger if tui.debug_log is
        # true; without this line AppState stays at its default `false` and
        # the web UI's debug toggle shows OFF even though the server IS
        # writing to server-debug.log. GET /status then returns stale data
        # and the whole "debug-log persistence works across restarts"
        # contract silently breaks for the web and VSCode clients.
        try:
            self.state.set("debug_log", bool(get_debug_log_enabled()))
        except Exception:
            # Config unavailable (tests, minimal bootstrap) — leave default.
            pass

        # Initialize checkpoint manager with default working directory
        # This ensures TUI has checkpoints available without explicit set_working_dir call
        self._init_checkpoint_manager(self.context_injector.working_dir)

        # Load bootstrap context from AGENTS.md/CLAUDE.md (v1.14.0)
        self.load_bootstrap_context()

    def _load_config(self):
        """Load configuration from ppxai-config.json and .env."""
        # Store references to config functions for provider management
        self._get_api_key = get_api_key
        self._get_base_url = get_base_url

        # Use centralized config functions with defaults from config/defaults.py
        self._shell_config = get_shell_config()
        self._agent_config = get_agent_config()

    def reload_config(self):
        """Reload configuration from disk and refresh engine state.

        Reloads the ConfigStore from disk, which also updates module-level
        PROVIDERS/MODELS in-place. Then refreshes shell and agent configs.
        """
        _reload_config()  # Updates PROVIDERS/MODELS in place via initialize()
        self._shell_config = get_shell_config()
        self._agent_config = get_agent_config()

    @property
    def providers_config(self) -> dict:
        """Always returns current providers from config module.

        No caching - reads fresh PROVIDERS dict which is updated in-place
        by config.reload_config() -> initialize().
        """
        return PROVIDERS

    # === Context Injection ===

    def _init_checkpoint_manager(self, path: str):
        """Initialize checkpoint manager for a working directory (v1.12.0).

        Args:
            path: Working directory path
        """
        checkpoint_backend = self.config.get("tools", {}).get("agent", {}).get("checkpoint_backend", "auto")
        session_id = self.session.session_name or "default"
        self._checkpoint_manager = CheckpointManager(
            working_dir=path,
            session_id=session_id,
            backend=checkpoint_backend
        )

        # Restore last checkpoint ID from existing checkpoints (persistence across restarts)
        try:
            checkpoints = self._checkpoint_manager.list_checkpoints()
            if checkpoints:
                # list_checkpoints returns [(id, description, timestamp), ...] sorted by recency
                self._last_checkpoint_id = checkpoints[0][0]
        except Exception as e:
            logger.debug(f"Failed to restore checkpoint ID: {e}")
            # Checkpoint ID will be None until first checkpoint is created

    # === Thread-safe event queue ===

    def enqueue_event(self, event: Event) -> None:
        """Thread-safe append to the SSE event side-channel."""
        with self._event_queue_lock:
            self._event_queue.append(event)

    def drain_events(self) -> list[Event]:
        """Atomically drain all pending events. Returns the list (may be empty)."""
        with self._event_queue_lock:
            events = self._event_queue
            self._event_queue = []
        return events

    def _sync_usage_to_state(
        self,
        usage: 'UsageStats',
        usage_delta: Optional['UsageStats'] = None,
        context_tokens: int | None = None,
    ) -> None:
        """Callback from session.update_usage() — sync totals to AppState.

        ``usage`` is the cumulative session total (used for the usage
        badge). ``usage_delta`` is the per-turn delta added by this
        call — for a SINGLE-REQUEST turn its ``prompt_tokens`` is the
        BPE size of every message sent on the latest provider request
        (= history that was on the wire), and its ``completion_tokens``
        is just the assistant reply appended afterwards; together they
        equal the token count of ``session.messages`` *after* the turn.
        (v1.18.4 Item A: prior code used the cumulative numbers here,
        which over-claimed by a factor of N for an N-turn session.)

        That equivalence breaks for a TOOL LOOP: there, ``usage_delta``
        is the SUM across every iteration (each iteration resends the
        whole history), so its prompt_tokens over-claims by a factor of
        N for an N-iteration loop (v1.19.3: 350%/410% observed vs the
        model's actual 26%/41%). ``context_tokens`` is the fix — the
        chat-loop tool path passes the LAST request's own
        prompt+completion size there, and when it's a positive int we
        use IT as the ``session.messages`` baseline instead of
        ``usage_delta``.
        """
        if context_tokens is not None and isinstance(context_tokens, int) and context_tokens > 0:
            self._last_known_message_tokens = context_tokens
            self._last_known_message_count = len(self.session.messages)
        elif usage_delta is not None:
            delta_total = usage_delta.context_tokens  # incl. cached input
            if delta_total > 0:
                self._last_known_message_tokens = delta_total
                self._last_known_message_count = len(self.session.messages)

        # Context percentage — derived from session message history
        try:
            context_info = self.get_context_info()
            context_pct = context_info.get('usage_percent', 0.0)
        except Exception:
            context_pct = 0.0

        self.state.update(
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens,
            estimated_cost=usage.estimated_cost,
            context_percentage=context_pct,
        )

    def _on_messages_changed(self) -> None:
        """Fan-out callback wired into `session.on_messages_changed`.

        Any AppState field derived from `session.messages` must refresh
        here — that way clients read AppState and never scan the message
        list themselves. Currently:
          - `context_attachments` (multimodal attachment summary)
          - `last_message_role` (for interrupt / alternation checks)
          - `context_percentage` (context-window utilization; v1.19.1 Item 48)

        Adding a new derived field: write `_refresh_<field>` and call it
        from this method. Do NOT reach directly into `session.messages`
        from a client (Rich/Textual/Web/VSCode).
        """
        self._refresh_context_attachments()
        self._refresh_last_message_role()
        self._refresh_context_percentage()

    def _refresh_context_attachments(self) -> None:
        """Recompute the `context_attachments` AppState field from session history.

        Delegates to `multimodal_ops.refresh_context_attachments`. See
        `multimodal_ops.py` for the full role filter, dedup, and entry
        schema documentation.
        """
        multimodal_ops.refresh_context_attachments(self)

    def _refresh_last_message_role(self) -> None:
        """Mirror `session.messages[-1].role` into AppState.last_message_role.

        v1.18.0 Phase 3: Rich and Textual previously scanned
        `session.messages` directly to make decisions about interrupt
        handling and alternation (e.g. "should I drop the dangling user
        message after Ctrl-C?"). That violates the AppState contract —
        each client re-implements the check slightly differently, and
        every future message-handling change forces three code sites to
        move in lockstep.

        Now maintained centrally: the engine writes the latest role
        here on every message-list mutation; clients read
        `state.get("last_message_role")` and never touch
        `session.messages` for alternation decisions.

        Empty string when the session has no messages. AppState's
        equality-dedup means no-op mutations (same role) don't fire
        listeners.
        """
        if self.session.messages:
            role = self.session.messages[-1].role or ""
        else:
            role = ""
        self.state.set("last_message_role", role)

    def _refresh_context_percentage(self) -> None:
        """Recompute `context_percentage` AppState from session history.

        v1.19.1 Item 48: `context_percentage` is derived from
        `session.messages`, so it must refresh on every message-list
        mutation like the other derived fields — not only after a chat
        turn or a provider switch. Registering it here fixes the stale
        `Ctx:` badge after out-of-band mutations (`/clear`, `/compact`,
        session load, checkpoint rollback): `session.clear()` fires
        `_notify_messages_changed()` → this callback → the badge re-reads
        AppState and sees the reset value.

        Write sites for `context_percentage`: this method (the mutation
        fan-out + the provider-switch shim in `provider_ops`, which
        delegates here) and `update_usage()`, which sets it inline
        alongside the per-turn token/cost batch. Both compute it the same
        way (`get_context_info().usage_percent`); the fan-out is what
        makes out-of-band mutations correct, which `update_usage` (per
        chat turn only) never covered.

        Web/VSCode push (Item 48 step 3): the field is deliberately NOT
        in `SSE_SYNC_FIELDS` — this fan-out fires on every message-list
        mutation (each tool result adds a message mid-turn), so the
        whitelist subscription would spam a state_sync per message.
        Instead, when the value changes OUTSIDE a chat stream (`/clear`,
        `/compact`, session load, checkpoint rollback), enqueue ONE
        discrete state_sync — the envelope command routes drain it into
        `envelope.events` (REST piggyback) and any open SSE forwards it.
        During a stream the terminal STREAM_END metadata carries the
        fresh value instead (see `_stamp_context_percentage`).
        """
        try:
            info = self.get_context_info()
            pct = info.get("usage_percent", 0.0)
            changed = self.state.set("context_percentage", pct)
            if changed and not self.state.get("is_streaming"):
                self.enqueue_event(Event(
                    type=EventType.STATE_SYNC,
                    data={"context_percentage": pct},
                ))
        except Exception:
            # Never let a status-badge refresh break a message mutation.
            pass

    def get_context_attachments(self) -> list[dict[str, Any]]:
        """Return the current multimodal attachments in conversation context.

        Delegates to `multimodal_ops.get_context_attachments`. Reads from
        AppState (the canonical source). Clients should prefer subscribing
        to the `context_attachments` AppState field directly.
        """
        return multimodal_ops.get_context_attachments(self)

    def resolve_file_reference(
        self,
        file_id: str | None = None,
        path: str | None = None,
    ) -> tuple[Any | None, str | None]:
        """Resolve either a SessionFileStore file_id or a workspace path.

        v1.18.7. Lets office tools (pdf/pptx/excel/docx) address files in
        BOTH namespaces without per-tool plumbing. SessionFileStore stays
        the authority for chat attachments; workspace paths are resolved
        relative to the engine's working_dir and confined to it.

        See `engine.file_ref` for the resolution logic. Returns
        `(FileMetadata | FileRef, None)` on success or `(None, error)`
        on failure. Either argument may be passed but not both.
        """
        return _resolve(self, file_id=file_id, path=path)

    def remove_context_attachment(self, name: str) -> int:
        """Drop all user-turn multimodal parts matching `name` from history.

        Delegates to `multimodal_ops.remove_context_attachment`. Fires
        `on_messages_changed` internally so the `context_attachments`
        AppState field refreshes and cascades to every subscribed client.
        Pass `"all"` to remove every attachment in one call.
        """
        return multimodal_ops.remove_context_attachment(self, name)

    # ------------------------------------------------------------------
    # Vision-language sidecar (v1.17.4 Phase 2.7)
    # ------------------------------------------------------------------

    def has_vision_sidecar(self) -> bool:
        """Return True if a vision-language **sidecar** is configured and usable.

        Checks the `tools.vision_model` config section only. Does NOT
        report whether the currently active model is vision-capable
        (for that, see `model_facts.supports_vision(model)`).
        Renamed from `has_vision_model` in v1.17.4 to remove the
        model-vs-sidecar ambiguity (R4 in TODO-file-upload.md); the
        back-compat alias was removed in v1.18.0 after confirming no
        external callers (ppxai-sre was clean).
        """
        return multimodal_ops.has_vision_sidecar()

    def can_shell_process_images(self) -> bool:
        """Return True if a text-only model could still process an attached
        image via the shell tool + a system CLI reading the file from disk.

        Delegates to `multimodal_ops.session_can_shell_process_images`. Used
        by attachment flows to compute `preprocess_file(shell_image_route=)`
        — the third image-consumption path (after native vision and the VL
        sidecar) before the fail-loud rejection. v1.19.0 (debt Item 24).
        """
        return multimodal_ops.session_can_shell_process_images(self)

    def caption_image(
        self,
        name: str,
        media_type: str,
        data: bytes,
    ) -> str:
        """One-shot VL caption call for a single image.

        Delegates to `multimodal_ops.caption_image`. Used by
        `file_preprocessing.preprocess_file` when the user attaches an
        image while chatting with a text-only model. Returns "" on any
        failure so `file_preprocessing` falls through to its placeholder
        path rather than aborting the whole attachment.
        """
        return multimodal_ops.caption_image(self, name, media_type, data)

    def set_working_dir(self, path: str):
        """Set working directory for file path resolution.

        Args:
            path: Working directory path
        """
        # Check if directory actually changed to avoid duplicate events (v1.15.3)
        current_dir = self.get_working_dir()
        if current_dir and Path(current_dir).resolve() == Path(path).resolve():
            logger.debug(f"Working directory unchanged: {path}")
            return

        self.context_injector.set_working_dir(path)
        self.state.set("working_dir", path)
        self.session.set_working_dir(path)  # Also update session for persistence
        self._init_checkpoint_manager(path)

        # Emit working directory change event only if directory actually changed (v1.13.2, v1.15.3)
        # This event will be picked up by SSE stream and sent to clients
        self.enqueue_event(Event(
            type=EventType.WORKING_DIR_CHANGED,
            data={"path": path}
        ))

        # Reload bootstrap context for new working directory (v1.14.0)
        self.load_bootstrap_context()

    def get_working_dir(self) -> str | None:
        """Get current working directory.

        Returns:
            Working directory path or None if not set
        """
        return self.context_injector.working_dir

    def set_auto_inject(self, enabled: bool) -> bool:
        """Enable or disable automatic context injection.

        Args:
            enabled: Whether to enable auto-injection

        Returns:
            True (always succeeds)
        """
        self.auto_inject_context = enabled
        return True

    def get_auto_inject(self) -> bool:
        """Check if auto-injection is enabled.

        Returns:
            True if enabled
        """
        return self.auto_inject_context

    # === Bootstrap Context (v1.14.0) ===

    # === Bootstrap Context (delegated to bootstrap_ops.py) ===

    def load_bootstrap_context(self) -> bool:
        """Load bootstrap context from AGENTS.md/CLAUDE.md across all scopes."""
        return bootstrap_ops.load_bootstrap_context(self)

    def reload_bootstrap_context(self) -> bool:
        """Reload bootstrap context from disk."""
        return bootstrap_ops.load_bootstrap_context(self)

    def get_bootstrap_status(self) -> dict[str, Any]:
        """Get status of loaded bootstrap context."""
        return bootstrap_ops.get_bootstrap_status(self)

    def get_bootstrap_prompt(self) -> str:
        """Get the bootstrap prompt for the current provider/model."""
        return bootstrap_ops.get_bootstrap_prompt(self)

    def get_active_hints(self) -> dict[str, Any]:
        """Get detailed breakdown of active hints for current provider/model."""
        return bootstrap_ops.get_active_hints(self)

    # === Interrupt Handling ===

    def interrupt_stream(self) -> None:
        """Interrupt the current streaming response gracefully.

        Sets the cancel flag (checked at chat()-iteration boundaries) AND
        terminates any active subprocesses spawned by tools so a hung
        `subprocess` call cannot block POST /interrupt's effect until its
        timeout fires.

        v1.18.3 fix: use `terminate_subprocess_tree` (process-group SIGTERM
        on POSIX) so a shell wrapper's child inheriting stdout/stderr FDs
        also receives the signal and closes the pipes — otherwise
        `communicate()` waits for the child's natural exit even though
        the wrapper is dead. Caught by `test_shell_tool.py::TestInterrupt
        CancelsRunningProcess::test_interrupt_terminates_running_subprocess`
        on Linux CI; macOS happened to mask this with different orphan
        FD behavior.
        """

        self._interrupted = True
        self.state.set("cancel_requested", True)

        for proc in list(self._active_subprocesses):
            terminate_subprocess_tree(proc)

    def register_subprocess(self, proc: "asyncio.subprocess.Process") -> None:
        """Track an active subprocess for cancellation by interrupt_stream."""
        self._active_subprocesses.append(proc)

    def unregister_subprocess(self, proc: "asyncio.subprocess.Process") -> None:
        """Remove a subprocess from the active list once it has exited."""
        try:
            self._active_subprocesses.remove(proc)
        except ValueError:
            pass

    # === Provider Management ===

    def set_provider(self, provider_name: str) -> bool:
        """Switch to a different provider.

        Delegates to `provider_ops.set_provider`. See that module for the
        full switch sequence: API key lookup, capability resolution,
        provider instance creation, default model application, tool
        re-registration, and hints logging.

        Args:
            provider_name: Provider ID (e.g., 'gemini', 'openai')

        Returns:
            True if provider was set successfully
        """
        return provider_ops.set_provider(self, provider_name)

    def list_providers(self) -> list[ProviderInfo]:
        """List available providers with their status.

        Delegates to `provider_ops.list_providers`.
        """
        return provider_ops.list_providers(self)

    def get_current_provider(self) -> str | None:
        """Get the current provider name.

        Delegates to `provider_ops.get_current_provider`. Returns the
        active provider name or None if no provider is currently set.
        """
        return provider_ops.get_current_provider(self)

    # === Model Management ===

    def set_model(
        self,
        model_id: str,
        strict: bool = False,
        reset_context: bool = True,
    ) -> bool:
        """Set the current model.

        Delegates to `provider_ops.set_model`. See that module for the
        strict/permissive model lookup and the reset_context semantics.

        Args:
            model_id: Model ID to use
            strict: If True, reject models not in provider's configured list
            reset_context: If True, strip assistant/tool messages on model switch

        Returns:
            True if model was set successfully
        """
        return provider_ops.set_model(self, model_id, strict, reset_context)

    def list_models(self) -> list[ModelInfo]:
        """List available models for current provider.

        Delegates to `provider_ops.list_models`.
        """
        return provider_ops.list_models(self)

    def get_current_model(self) -> str | None:
        """Get the current model.

        Delegates to `provider_ops.get_current_model`. Returns the active
        model ID or None if no model is currently set.
        """
        return provider_ops.get_current_model(self)

    # === Tool Management ===

    def enable_tools(self) -> bool:
        """Enable tool support.

        Returns:
            True if tools were enabled
        """
        if not self.tools_enabled:
            # Register all built-in tools (including file editing tools v1.11.0)
            register_all_builtin_tools(self.tool_manager, self.provider_name, engine=self)
            # Apply configurable max_tool_iterations
            self.tool_manager.max_iterations = self._agent_config.get("max_tool_iterations", Default.MAX_TOOL_ITERATIONS)
            # Apply configurable loop detection threshold
            self.tool_manager.max_same_tool_calls = self._agent_config.get("max_same_tool_calls", Default.MAX_SAME_TOOL_CALLS)
            # v1.19.3: per-turn, per-tool call budgets (argument-independent
            # guard). Copied, never aliased — the manager mutates nothing but
            # the config dict is shared with `get_agent_config()`'s callers.
            self.tool_manager.tool_call_budgets = dict(
                self._agent_config.get("tool_call_budgets", Default.TOOL_CALL_BUDGETS)
            )
            self.tools_enabled = True
            self.state.set("tools_enabled", True)
            self.session.tools_enabled = True  # Sync for session persistence
        return True

    def disable_tools(self) -> bool:
        """Disable tool support.

        Returns:
            True if tools were disabled
        """
        self.tools_enabled = False
        self.state.set("tools_enabled", False)
        self.session.tools_enabled = False  # Sync for session persistence
        self.tool_manager.clear()
        return True

    @property
    def agent_mode(self) -> bool:
        """Whether agent mode is enabled (v1.11.8)."""
        return self._agent_mode

    def enable_agent_mode(self) -> bool:
        """Enable agent mode for autonomous task execution (v1.11.8, v1.12.0).

        Agent mode automatically enables tools if not already enabled.
        In v1.12.0+, also enables checkpointing for atomic rollback.

        Returns:
            True if agent mode was enabled
        """
        self._agent_mode = True
        self.state.set("agent_mode", True)
        if not self.tools_enabled:
            self.enable_tools()

        # Emit notification about checkpoint status (v1.12.0)
        if self._checkpoint_manager:
            backend = self._checkpoint_manager.get_backend_name()
            if backend == "git":
                notification = (
                    "🔒 Agent Mode enabled with Git checkpoints\n"
                    "   • Changes will be auto-committed before each task\n"
                    "   • Use /undo to revert the last agent task atomically"
                )
            elif backend == "file":
                # Ask the manager where it actually writes. The literal
                # "~/.ppxai/checkpoints/<session>" this used to build was
                # wrong: FileCheckpointManager writes under SESSIONS_DIR
                # (`~/.ppxai/sessions/checkpoints/<session>`, checkpoint.py:212),
                # so this told the user to look in an empty directory.
                checkpoint_path = getattr(
                    self._checkpoint_manager, "checkpoint_dir", None
                ) or f"~/.ppxai/sessions/checkpoints/{self.session.session_name}"
                notification = (
                    f"🔒 Agent Mode enabled with file snapshots\n"
                    f"   • File snapshots saved to {checkpoint_path}\n"
                    "   • Use /undo to restore from last snapshot\n"
                    "   ⚠️  Tip: Initialize git repo for atomic commits"
                )
            else:
                notification = (
                    "⚠️  Agent Mode enabled WITHOUT checkpoints\n"
                    "   • File edits cannot be undone automatically\n"
                    "   • Initialize git repo for checkpoint support"
                )

            # Queue notification event
            self.enqueue_event(Event(
                type=EventType.STATUS,
                data=notification
            ))

        return True

    def disable_agent_mode(self) -> bool:
        """Disable agent mode (v1.11.8).

        Returns:
            True if agent mode was disabled
        """
        self._agent_mode = False
        self.state.set("agent_mode", False)
        return True

    def get_agent_config(self) -> dict:
        """The interactive agent tool-loop config (`tools.agent.*`).

        BREAKING (v1.19.1, ADR 0010): the execution-tier keys
        (`task_tier_enabled`, `sandbox`, `spawn_consent`, `consent_ttl_s`,
        `result_retention_s`, `default_subagent`) are NO LONGER in this
        dict — they moved to `execution.task.*` / `execution.default_subagent`
        and are read via `config.execution`, not through this facade. This
        dict is also the `GET /agent/config` response body, so its shape is
        the wire shape.

        Returns:
            Dict with max_iterations, max_tool_iterations, max_same_tool_calls,
            tool_call_budgets, context_char_limit, min_task_words,
            auto_retry_empty, zombie_threshold
        """
        return self._agent_config

    # === Checkpoint Management (delegated to checkpoint_ops.py) ===

    def create_checkpoint(self, description: str) -> str | None:
        """Create a checkpoint before agent task execution."""
        return checkpoint_ops.create_checkpoint(self, description)

    def undo_last_checkpoint(self) -> bool:
        """Undo the last checkpoint (revert changes)."""
        return checkpoint_ops.undo_last_checkpoint(self)

    def commit_agent_changes(self, description: str) -> str | None:
        """Commit changes made during agent task."""
        return checkpoint_ops.commit_agent_changes(self, description)

    def get_checkpoint_status(self) -> dict[str, Any]:
        """Get checkpoint system status."""
        return checkpoint_ops.get_checkpoint_status(self)

    def list_checkpoints(self, limit: int = 10) -> list[dict[str, str]]:
        """List recent checkpoints."""
        return checkpoint_ops.list_checkpoints(self, limit)

    def set_checkpoint_backend(self, backend: str) -> bool:
        """Set the checkpoint backend mode."""
        return checkpoint_ops.set_checkpoint_backend(self, backend)

    def clear_file_checkpoints(self, keep_last: int = 0) -> int:
        """Clear old file-based checkpoint snapshots."""
        return checkpoint_ops.clear_file_checkpoints(self, keep_last)

    # === Consent Management (delegated to consent_ops.py) ===

    async def request_file_edit_consent(self, file_path: str) -> bool:
        """Request user consent for editing a file."""
        return await consent_ops.request_file_edit_consent(self, file_path)

    def _classify_shell_command(self, command: str) -> str:
        """Classify shell command risk level."""
        return consent_ops.classify_command(self, command)

    async def request_shell_consent(self, command: str, working_dir: str = ".") -> bool:
        """Request user consent for shell command execution."""
        return await consent_ops.request_shell_consent(self, command, working_dir)

    def list_tools(self) -> list[dict[str, Any]]:
        """List available tools for current provider.

        Returns:
            List of tool info dicts
        """
        return self.tool_manager.list_tools()

    def set_tool_config(self, setting: str, value: Any) -> bool:
        """Configure tool settings.

        Args:
            setting: Setting name (e.g., 'max_iterations', 'verbose', 'auto_retry_empty', 'max_same_tool_calls')
            value: Setting value

        Returns:
            True if setting was applied
        """
        if setting == "max_iterations":
            self.tool_manager.max_iterations = int(value)
            return True
        elif setting == "verbose":
            # Store verbose setting for tool output display
            self._tools_verbose = value in [True, "on", "true", "1", "yes"]
            self.state.set("tools_verbose", self._tools_verbose)
            return True
        elif setting == "auto_retry_empty":
            # Auto-retry on empty responses (0=disabled)
            self.tool_manager.auto_retry_empty = int(value)
            return True
        elif setting == "max_same_tool_calls":
            # Loop detection threshold (0=disabled)
            self.tool_manager.max_same_tool_calls = int(value)
            return True
        elif setting == "tool_call_budgets":
            # v1.19.3: {tool_name: max calls per turn}; 0 or absent = unlimited.
            # Merged over what is already set so a caller can raise one tool
            # without knowing the rest, mirroring get_agent_config().
            if isinstance(value, str):
                # `POST /tools/config` types its `value` as str
                # (server/models.py), so the wire form is a JSON object.
                try:
                    value = json.loads(value)
                except ValueError:
                    return False
            if not isinstance(value, dict):
                return False
            merged = dict(self.tool_manager.tool_call_budgets)
            for tool_name, budget in value.items():
                try:
                    merged[str(tool_name)] = max(0, int(budget))
                except (TypeError, ValueError):
                    return False
            self.tool_manager.tool_call_budgets = merged
            return True
        return False

    def get_tools_status(self) -> dict[str, Any]:
        """Get tools status.

        Returns:
            Dictionary with tools status
        """
        return {
            "enabled": self.tools_enabled,
            "tool_count": len(self.tool_manager.list_tools()) if self.tools_enabled else 0,
            "max_iterations": self.tool_manager.max_iterations,
            "auto_retry_empty": self.tool_manager.auto_retry_empty,
            "max_same_tool_calls": self.tool_manager.max_same_tool_calls,
            "tool_call_budgets": dict(self.tool_manager.tool_call_budgets),  # v1.19.3
            "verbose": self._tools_verbose  # Include verbose setting
        }

    # === ChatContext Interface ===

    @property
    def is_interrupted(self) -> bool:
        """Whether the current operation is interrupted (ChatContext interface)."""
        return self._interrupted

    def get_consent_events(self) -> list[Event]:
        """Get and clear queued consent events (ChatContext interface)."""
        return self.drain_events()

    def track_tool_usage(self, tool_name: str, usage: dict[str, Any]) -> None:
        """Track tool usage for cost calculation (ChatContext interface)."""
        if not hasattr(self, '_current_tool_usage'):
            self._current_tool_usage = {}
        self._current_tool_usage[tool_name] = usage

    def commit_agent_changes_if_needed(self, message: str) -> str | None:
        """Commit agent changes if in agent mode (ChatContext interface).

        Returns:
            Commit hash if changes were committed, None otherwise.
        """
        if self._agent_mode and self._checkpoint_manager and self._agent_edited_files:
            commit_hash = self.commit_agent_changes(message)
            if commit_hash:
                self._agent_edited_files.clear()
                return commit_hash
        return None

    # === Chat ===

    async def chat(
        self,
        message: MessageContent,
        stream: bool = True,
        attachment_refs: list[Any] | None = None,
        sources: SourceLedger | None = None,
        typed_text: str | None = None,
    ) -> AsyncIterator[Event]:
        """Send a chat message, yielding events.

        Accepts either a plain text string (historical format) or a list of
        OpenAI-style multimodal content parts for messages with attachments:

            [{"type": "text", "text": "describe this"},
             {"type": "image_url", "image_url": {"url": "data:image/png;base64,..."}}]

        When `message` is a string, `@file` / `@git` / `@tree` context
        injection runs on it. For list content the caller is responsible for
        attachment preprocessing (see `/attach`), and injection runs only on
        `typed_text`, never on the attached files' own text.

        Events include:
        - STREAM_START: Chat started
        - STREAM_CHUNK: Partial response (for streaming)
        - CONTEXT_INJECTED: File content was auto-injected (string only)
        - TOOL_CALL / TOOL_RESULT / STREAM_END / ERROR

        Args:
            message: User message (string or multimodal content list)
            stream: Whether to stream the response
            attachment_refs: ADR 0006 Step 3 (v1.18.6) — optional list of
                ArtifactRefs (Image/Pdf/Office/Text/future kinds) the
                producer pipeline (`build_multimodal_content` /
                server `_build_chat_payload`) computed for this message.
                When provided: used directly to populate
                Message.attachments — no derivation needed. When None
                (legacy callers, in-process .chat() with bare content):
                falls back to `extract_attachment_refs(message)` which
                synthesizes from in-block name/file_id keys (Phase 1
                transitional path, dropped in Step 7). The kwarg
                avoids the producer-pipeline tuple-return rippling
                through every chat() caller — opt-in.
            sources: ADR 0019 — the ledger this turn numbers its sources
                from. None (every interactive turn) starts a fresh one;
                the task runner passes one seeded from the run's stored
                sources, so a resumed run keeps its numbers.
            typed_text: What the user typed, when `message` is list content.
                It must be the start of the first text part, as both
                producers build it. None or no match: nothing is injected.

        Yields:
            Event objects
        """
        if not self.provider:
            yield Event(EventType.ERROR, provider_ops.no_provider_message(self))
            return

        if not self.model:
            yield Event(EventType.ERROR, "No model selected")
            return

        if self._pending_provider_notice:
            notice, self._pending_provider_notice = self._pending_provider_notice, None
            yield Event(
                EventType.INFO,
                notice,
                metadata={"notice": "provider_removed", "provider": self.provider_name},
            )

        # Reset interrupt flag at start of chat
        self._interrupted = False
        self.state.update(is_streaming=True, cancel_requested=False)

        # Auto-inject file context if enabled: into a plain-text message, or
        # into the typed text at the start of a message with attachments.
        injected_contexts = []
        parts: list[Any] | None = None
        text, attached_text = message, ""
        if not isinstance(message, str):
            parts, text = message, None
            first = parts[0] if parts else None
            if typed_text and isinstance(first, dict) and first.get("type") == "text":
                block_text = first.get("text", "")
                if block_text.startswith(typed_text):
                    text, attached_text = typed_text, block_text[len(typed_text):]

        if self.auto_inject_context and text is not None:
            # Pass existing hashes to skip duplicate content at injection time
            existing_hashes = {c.get('hash') for c in self._injected_contexts if c.get('hash')}
            text, injected_contexts = self.context_injector.inject_context(
                text, skip_hashes=existing_hashes, attached_text=attached_text
            )
            message = text if parts is None else [{**parts[0], "text": text}, *parts[1:]]

            # Emit events for each injected file and track them
            for ctx in injected_contexts:
                yield Event(EventType.CONTEXT_INJECTED, {
                    'source': ctx.source,
                    'language': ctx.language,
                    'truncated': ctx.truncated,
                    'size': ctx.size
                })
                # Track for /context command
                # Hash computed in inject_context, track here
                # Check if same source exists with different content
                existing_idx = next(
                    (i for i, c in enumerate(self._injected_contexts) if c['source'] == ctx.source),
                    None
                )
                injection_entry = {
                    'source': ctx.source,
                    'size': ctx.size,
                    'truncated': ctx.truncated,
                    'timestamp': datetime.now().isoformat(),
                    'hash': ctx.hash
                }
                if existing_idx is not None:
                    # Replace - same source, different content (e.g., @git updated)
                    self._injected_contexts[existing_idx] = injection_entry
                else:
                    self._injected_contexts.append(injection_entry)

        # Add message to history (with injected content if applicable).
        # ADR 0006 Phase 1 + Step 3: populate Message.attachments from
        # the explicit attachment_refs kwarg when provided (producer
        # pipeline path); fall back to extract_attachment_refs(message)
        # for legacy callers that pass bare content (in-process chat()
        # without going through build_multimodal_content). Step 7 drops
        # the in-block-keys-derivation fallback once producers stop
        # emitting those keys.
        effective_attachments = (
            list(attachment_refs)
            if attachment_refs is not None
            else extract_attachment_refs(message)
        )
        self.session.add_message(Message(
            role="user",
            content=message,
            attachments=effective_attachments,
        ))

        self.turn_sources = sources if sources is not None else SourceLedger()
        self._turn_start = len(self.session.messages)
        try:
            if self.tools_enabled:
                async for event in self._chat_with_tools(stream):
                    yield self._stamp_context_percentage(event)
            else:
                async for event in self._chat_simple(stream):
                    yield self._stamp_context_percentage(event)
        finally:
            self.state.update(is_streaming=False, cancel_requested=False)

    def _stamp_context_percentage(self, event: Event) -> Event:
        """Piggyback the fresh `context_percentage` onto terminal STREAM_END.

        Item 48 step 3: web/VSCode read low-frequency usage data from
        STREAM_END metadata rather than state_sync (the field is excluded
        from `SSE_SYNC_FIELDS` — see `_refresh_context_percentage`). The
        chat handlers add the assistant message BEFORE yielding STREAM_END,
        so the messages-changed fan-out has already recomputed the field by
        the time the event passes this facade — the stamped value reflects
        the completed turn. Only the terminal STREAM_END reaches this loop
        (provider-level STREAM_ENDs are consumed inside chat.py), so the
        stamp happens exactly once per turn.
        """
        if event.type == EventType.STREAM_END:
            event.metadata = {
                **(event.metadata or {}),
                "context_percentage": self.state.get("context_percentage"),
            }
            self._stamp_turn_sources(event)
        return event

    def _stamp_turn_sources(self, event: Event) -> None:
        """ADR 0019: on the terminal STREAM_END, hand the turn's sources to
        the client and keep them with the answer.

        `metadata["sources"]` carries the `[{n, url, title, backend,
        query}]` rows; the turn's final assistant message (added before
        STREAM_END, by every chat path's contract) gets them as
        `Message.sources`, so a saved, reloaded or exported conversation
        can still resolve its `[n]`. A turn that cited nothing changes
        nothing. Called from `_stamp_context_percentage`, which sees only
        the terminal STREAM_END."""
        if not len(self.turn_sources):
            return
        event.metadata = {**(event.metadata or {}), "sources": self.turn_sources.to_dicts()}
        for msg in reversed(self.session.messages[self._turn_start:]):
            if msg.role == "assistant":
                msg.sources = self.turn_sources.sources
                break

    async def _chat_simple(self, stream: bool) -> AsyncIterator[Event]:
        """Simple chat without tools.

        Delegates to chat.chat_simple() with self as ChatContext.
        """
        async for event in chat_simple(self, stream):
            yield event

    async def _chat_with_tools(self, stream: bool) -> AsyncIterator[Event]:
        """Chat with tool support.

        Delegates to chat.chat_with_tools() with self as ChatContext.

        P0 (v1.18.0): intercept agent lifecycle events to keep
        `AppState.agent_beat` current. All 4 clients subscribe to the
        field via schema sync — the renderers stay passive observers.
        AGENT_BEAT → populate with beat state; AGENT_RUN_ERROR /
        AGENT_COMPLETE → reset to empty (no active run).
        """
        async for event in chat_with_tools(self, stream):
            if event.type == EventType.AGENT_BEAT:
                if isinstance(event.data, dict):
                    self.state.set("agent_beat", event.data)
            elif event.type in (
                EventType.AGENT_RUN_ERROR,
                EventType.AGENT_RUN_COMPLETE,
                EventType.AGENT_COMPLETE,  # legacy agent-mode event; keep for defensive clearing
            ):
                self.state.set("agent_beat", {})
            yield event

    def _parse_tool_call(self, text: str) -> dict[str, Any] | None:
        """Parse a tool call from model response.

        Delegates to tools/parser.py for the actual parsing logic.

        Args:
            text: Model response text

        Returns:
            Tool call dict with 'tool' and 'arguments' keys, or None
        """
        return parse_tool_call(text, self.tool_manager.get_tool)

    def chat_sync(self, message: str, stream: bool = False) -> str:
        """Synchronous chat that returns just the content.

        Args:
            message: User message
            stream: Whether to stream (ignored, always non-streaming)

        Returns:
            Assistant response content
        """
        result = ""

        async def run():
            nonlocal result
            async for event in self.chat(message, stream=False):
                if event.type == EventType.STREAM_END:
                    result = event.data
                elif event.type == EventType.ERROR:
                    result = f"Error: {event.data}"

        asyncio.run(run())
        return result

    # === Coding Tasks ===

    async def coding_task(
        self,
        content: str,
        task_type: str,
        language: str | None = None,
        filename: str | None = None,
        stream: bool = True
    ) -> AsyncIterator[Event]:
        """Execute a coding task (explain, test, docs, debug, implement, generate).

        Args:
            content: Code or content to process
            task_type: Task type (explain, test, docs, debug, implement, generate)
            language: Programming language
            filename: Source filename
            stream: Whether to stream the response

        Yields:
            Event objects
        """
        if task_type not in CODING_PROMPTS:
            yield Event(EventType.ERROR, f"Unknown task type: {task_type}")
            return

        # Build the prompt
        system_prompt = CODING_PROMPTS[task_type]

        # Build user message based on task type
        if task_type == "explain":
            user_message = f"Explain this code:\n\n```{language or ''}\n{content}\n```"
        elif task_type == "test":
            user_message = f"Generate unit tests for this code:\n\n```{language or ''}\n{content}\n```"
        elif task_type == "docs":
            user_message = f"Generate documentation for this code:\n\n```{language or ''}\n{content}\n```"
        elif task_type == "debug":
            user_message = f"Debug this error:\n\n{content}"
        elif task_type == "implement":
            user_message = f"Implement the following in {language or 'Python'}:\n\n{content}"
        elif task_type == "generate":
            user_message = f"Generate code for the following in {language or 'Python'}:\n\n{content}"
        else:
            user_message = content

        if filename:
            user_message = f"File: {filename}\n\n{user_message}"

        # Combine with system prompt
        full_message = f"{system_prompt}\n\n{user_message}"

        # Use regular chat to process
        async for event in self.chat(full_message, stream=stream):
            yield event

    # === Session Management ===

    # === Session & Export (delegated to session_ops.py) ===

    def restore_session(self, name: str) -> dict:
        """Load session file and restore all engine state."""
        return session_ops.restore_session(self, name)

    def get_history(self) -> list[dict[str, str]]:
        """Get conversation history as dicts."""
        return session_ops.get_history(self)

    def export_conversation(self, filename: str | None = None) -> Path:
        """Export conversation to markdown."""
        return session_ops.export_conversation(self, filename)

    def export_answer(self, filename: str | None = None) -> Path:
        """Export last assistant answer to markdown."""
        return session_ops.export_answer(self, filename)

    def get_usage(self) -> dict[str, Any]:
        """Get usage statistics."""
        return session_ops.get_usage(self)

    # === Status & Context (delegated to session_ops.py) ===

    def get_status(self) -> dict[str, Any]:
        """Get current engine status."""
        return session_ops.get_status(self)

    def get_context_info(self) -> dict[str, Any]:
        """Get context usage information for /context command."""
        return session_ops.get_context_info(self)

    def clear_injected_contexts(self) -> int:
        """Clear tracked injected contexts and remove from message history."""
        return session_ops.clear_injected_contexts(self)

    # === Cleanup ===

    async def cleanup(self):
        """Clean up resources."""
        await self.tool_manager.cleanup()
