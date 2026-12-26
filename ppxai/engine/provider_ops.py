"""
Provider and model operations — switching, listing, and hint transitions.

Extracted from engine/client.py (v1.17.4) to reduce EngineClient size
and co-locate all provider/model management in one focused module.
All functions take an engine reference as first parameter.

Covers:
- `set_provider(engine, provider_name)` — full provider switch including
  API key lookup, capability resolution, provider instance creation,
  default model application, tool re-registration, and hints logging
- `list_providers(engine)` — list all configured providers with status
- `get_current_provider(engine)` — current provider name or None
- `set_model(engine, model_id, strict, reset_context)` — model switch
  with strict/permissive variants and optional context reset
- `list_models(engine)` — list models for the current provider
- `get_current_model(engine)` — current model ID or None

Both switch entry points refuse to run while a response is streaming
(`ModelSwitchInFlightError`, v1.19.2) — see `_refuse_if_run_in_flight`.

The two internal helpers `_apply_model_switch` and
`_log_model_hints_transition` are also moved here as module-private
functions because they're only called from `set_model` / `set_provider`.
"""


import time

from ..common.logger import get_logger
from ..config import PPXAI_HOME, REMOVED_CHAT_PROVIDERS, get_default_provider
from ..constants import Default, install_extra_hint
from . import providers as _providers
from .model_facts import supports_vision as _supports_vision
from .providers import create_provider
from .tools.builtin import register_all_builtin_tools
from .types import Event, EventType, ModelInfo, ProviderCapabilities, ProviderInfo

logger = get_logger("engine")


class ModelSwitchInFlightError(RuntimeError):
    """A provider/model switch was refused because a response is in flight.

    v1.19.2: switching models while a tool loop was streaming stripped the
    in-flight assistant turn (`reset_for_model_switch`) from under the loop;
    the loop then appended its tool result to a history whose matching
    assistant turn was gone, and Gemini answered 400 on its turn-ordering
    rule. Measured 2026-09-13 on gemini-3.8-flash: the switch landed 1.2 s
    before the loop's next tool call.

    The owner's decision was not to race it: the switch is refused and the
    user is told to wait for the run to finish, or stop it, first. Command
    handlers turn this into an ErrorResult, the REST routes into HTTP 409,
    the Textual TUI into a warning toast. `str(exc)` is the user-facing text.
    """


RUN_IN_FLIGHT_MESSAGE = (
    "A response is still in progress. Wait for it to finish, or stop it, "
    "before switching {what}."
)


def _refuse_if_run_in_flight(engine, what: str) -> None:
    """Raise `ModelSwitchInFlightError` while `is_streaming` is set.

    `is_streaming` is set by `EngineClient.chat()` for the whole run,
    including every tool-loop iteration, and cleared in its `finally`.
    Checked with `is True` on purpose: a mocked state object must not read
    as "in flight".
    """
    if engine.state.get("is_streaming") is True:
        logger.warning(f"Refused {what} switch: a response is still streaming")
        raise ModelSwitchInFlightError(RUN_IN_FLIGHT_MESSAGE.format(what=what))


# =============================================================================
# Provider switching
# =============================================================================

#: Provider -> the optional extra its SDK comes from, for a failed load.
_PROVIDER_EXTRAS = {"gemini": "gemini", "anthropic": "anthropic"}

#: A load quicker than this is not announced: its SDK was already in memory
#: (openrouter after openai, say), and "Loaded (0.0 s)" is noise.
ANNOUNCE_LOAD_AFTER_S = 0.1


def _load_provider_module(engine, provider_name: str) -> bool:
    """Import the module serving `provider_name`, telling the user (ADR 0016 §5).

    A switch that imports a provider module queues two STATUS notices,
    "Loading …" then "Loaded … (N s)". Both are queued AFTER the import: a
    switch is a command, and its events reach every client together with
    the command's response, so a "Loading" sent first would still arrive
    with the "Loaded". A load under `ANNOUNCE_LOAD_AFTER_S` is not
    announced. The first provider of a session (start-up, `engine.provider`
    still None) loads silently: the owner chose to prewarm the default, not
    announce it. A failed import queues an ERROR naming the missing module
    and returns False, as for any other provider that cannot be used.
    """
    if _providers.is_loaded(provider_name):
        return True
    started = time.monotonic()
    try:
        _providers.load_provider_class(provider_name)
    except ImportError as exc:
        missing = exc.name or str(exc)
        message = f"Could not load the {provider_name} provider: module {missing} is missing."
        extra = _PROVIDER_EXTRAS.get(provider_name)
        if extra:
            message += f" Install the [{extra}] extra: {install_extra_hint(extra)}."
        logger.error(message)
        engine.enqueue_event(Event(
            type=EventType.ERROR,
            data=message,
            metadata={"kind": "provider_load_failed", "provider": provider_name,
                      "module": missing},
        ))
        return False
    seconds = round(time.monotonic() - started, 2)
    logger.info(f"Loaded provider {provider_name} in {seconds}s")
    if engine.provider is not None and seconds >= ANNOUNCE_LOAD_AFTER_S:
        engine.enqueue_event(Event(
            type=EventType.STATUS,
            data=f"Loading the {provider_name} provider…",
            metadata={"kind": "provider_loading", "provider": provider_name},
        ))
        engine.enqueue_event(Event(
            type=EventType.STATUS,
            data=f"Loaded the {provider_name} provider ({seconds:.1f} s).",
            metadata={"kind": "provider_loaded", "provider": provider_name,
                      "seconds": seconds},
        ))
    return True


def no_provider_message(engine) -> str:
    """Why there is no provider to chat with, and what to do about it.

    A new user meets this first: the created config lists providers, but no
    API key is set. A key for any configured provider is enough.
    """
    default = get_default_provider()
    config = engine.providers_config.get(default) or {}
    key_name = config.get("api_key_env")
    if not key_name or engine._get_api_key(default):
        return "No provider configured. Choose one with /provider, or check ppxai-config.json."
    return (
        f"No API key found, so there is no model to chat with. Add {key_name}=<your key> "
        f"for {config.get('name', default)} to {PPXAI_HOME / '.env'} and restart. "
        "A key for another configured provider works too; /provider lists them."
    )


def set_provider(engine, provider_name: str) -> bool:
    """Switch the active provider.

    Full provider switch: validates the provider exists in config,
    looks up the API key, resolves base_url and capabilities, creates
    a new provider instance (with OpenAI-compatible fallback), updates
    AppState, re-registers tools for the new provider context, and
    logs the hints transition.

    Args:
        engine: EngineClient reference (read/write).
        provider_name: Provider ID (e.g., 'gemini', 'openai')

    Returns:
        True if provider was set successfully, False if the provider
        isn't configured or has no API key.

    Raises:
        ModelSwitchInFlightError: a response is still streaming (v1.19.2).
            Raised before anything is mutated, so a refused switch leaves
            provider, model and history exactly as they were.
    """
    _refuse_if_run_in_flight(engine, "the provider")

    # ADR 0015: a removed chat provider is refused by name, with the message
    # that names the fix. False, never a raise: callers that select the
    # configured default at start-up (ppxai-sre's initialize()) must keep
    # working. Never the generic OpenAI-compatible fallback below either —
    # that would "work" against a retired endpoint and 400 on every turn.
    removed = REMOVED_CHAT_PROVIDERS.get(provider_name)
    if removed:
        logger.warning(removed)
        return False

    if provider_name not in engine.providers_config:
        return False

    api_key = engine._get_api_key(provider_name)
    if not api_key:
        return False

    if not _load_provider_module(engine, provider_name):
        return False

    base_url = engine._get_base_url(provider_name)
    provider_config = engine.providers_config[provider_name]

    # Parse capabilities from config
    caps_dict = provider_config.get("capabilities", {})
    capabilities = ProviderCapabilities.from_dict(caps_dict)

    # Create provider instance with optional provider-specific options
    provider_options = provider_config.get("options", {})
    # An unregistered name (openrouter, a vLLM box, ...) gets the
    # OpenAI-compatible class from the registry itself.
    engine.provider = create_provider(
        provider_name,
        api_key=api_key,
        base_url=base_url,
        models=provider_config.get("models", {}),
        capabilities=capabilities,
        **provider_options  # Pass provider-specific options (e.g., enable_grounding for Gemini)
    )

    engine.provider_name = provider_name
    engine.state.set("provider", provider_name)

    engine.tool_manager.set_provider(provider_name)
    engine.session.set_provider(provider_name)

    # Set default model for this provider (no context reset — provider switch
    # resets via the user's explicit set_model call, not this internal default).
    # Suppress hint logging here — the caller's set_model() will log the final model.
    default_model = provider_config.get("default_model")
    if default_model:
        engine._suppress_hint_log = True
        set_model(engine, default_model, reset_context=False)
        engine._suppress_hint_log = False

    # Re-register tools when switching providers if tools are enabled.
    # This ensures provider-aware tools (like web_search) are correctly
    # filtered for the new provider. Without this, switching from
    # perplexity to custom would keep web_search excluded even though
    # custom providers need it.
    if engine.tools_enabled:
        engine.tool_manager.clear()
        register_all_builtin_tools(engine.tool_manager, provider_name, engine=engine)
        engine.tool_manager.max_iterations = engine._agent_config.get(
            "max_tool_iterations", Default.MAX_TOOL_ITERATIONS
        )
        engine.tool_manager.max_same_tool_calls = engine._agent_config.get(
            "max_same_tool_calls", Default.MAX_SAME_TOOL_CALLS
        )
        # v1.19.3: re-apply the per-turn call budgets too — `clear()` above
        # only drops the tools, but a fresh manager would otherwise keep the
        # shipped defaults and silently ignore the operator's override after
        # a provider switch.
        engine.tool_manager.tool_call_budgets = dict(
            engine._agent_config.get("tool_call_budgets", Default.TOOL_CALL_BUDGETS)
        )

    # Log hints transition for debugging (v1.14.0)
    if engine._bootstrap_context:
        hints_info = engine.get_active_hints()
        provider_count = len(hints_info["provider_hints"])
        model_count = len(hints_info["model_hints"])
        inherited = " (inherited local)" if hints_info["inherited_local"] else ""
        patterns = hints_info["matched_patterns"]
        logger.debug(
            f"Provider switch to '{provider_name}': "
            f"{provider_count} provider hints{inherited}, "
            f"{model_count} model hints (patterns: {patterns})"
        )

    return True


def list_providers(engine) -> list[ProviderInfo]:
    """List available providers with their status.

    Returns:
        List of ProviderInfo objects
    """
    providers = []
    for provider_id, config in engine.providers_config.items():
        has_key = bool(engine._get_api_key(provider_id))
        caps_dict = config.get("capabilities", {})

        providers.append(ProviderInfo(
            id=provider_id,
            name=config.get("name", provider_id),
            base_url=config.get("base_url", ""),
            api_key_env=config.get("api_key_env", ""),
            has_api_key=has_key,
            capabilities=ProviderCapabilities.from_dict(caps_dict),
            default_model=config.get("default_model", ""),
            coding_model=config.get("coding_model")
        ))

    return providers


def get_current_provider(engine) -> str | None:
    """Get the current provider name.

    Returns:
        Provider name or None
    """
    return engine.provider_name if engine.provider else None


# =============================================================================
# Model switching
# =============================================================================


def set_model(
    engine,
    model_id: str,
    strict: bool = False,
    reset_context: bool = True,
) -> bool:
    """Set the current model.

    Args:
        engine: EngineClient reference.
        model_id: Model ID to use
        strict: If True, reject models not in provider's configured list (v1.13.10)
        reset_context: If True, strip assistant/tool messages on model switch (v1.16.0)

    Returns:
        True if model was set successfully

    Raises:
        ModelSwitchInFlightError: `reset_context=True` while a response is
            still streaming (v1.19.2). Only the context-resetting form is
            refused: it is the one every user-facing switch takes, and the
            strip is what raced the tool loop. The `reset_context=False`
            callers (session restore, the `/chat` request's own model
            field, the coding-mode toggle, provider default) run outside
            or deliberately inside a run and must keep working.
    """
    if not engine.provider:
        return False

    if reset_context:
        _refuse_if_run_in_flight(engine, "the model")

    engine.last_model_switch_reset = 0

    models = engine.provider.list_models()
    model_exists = any(m.id == model_id for m in models)

    if model_exists:
        return _apply_model_switch(engine, model_id, reset_context)

    if strict:
        # Strict mode - reject unavailable models (used for session restore)
        return False

    # Allow setting model even if not in list (for flexibility with custom endpoints)
    return _apply_model_switch(engine, model_id, reset_context)


def _apply_model_switch(engine, model_id: str, reset_context: bool) -> bool:
    """Apply a confirmed model switch: update state, optionally reset context."""
    engine.model = model_id
    engine.state.set("model", model_id)
    # v1.18.6: drives the cross-client attach-button badge and per-file
    # warning when user attaches an image to a model that can't accept
    # it. Single source of truth lives in model_facts.supports_vision();
    # this just projects it onto AppState so the SSE_SYNC_FIELDS push
    # reaches every connected web/VSCode client transparently.
    engine.state.set("model_supports_vision", _supports_vision(model_id))
    engine.session.set_model(model_id)
    if reset_context and engine.session.messages:
        removed = engine.session.reset_for_model_switch()
        engine.last_model_switch_reset = removed
        if removed:
            logger.info(
                f"Reset context for model switch to {model_id}: removed {removed} messages"
            )
    _log_model_hints_transition(engine, model_id)
    _refresh_context_percentage(engine)
    return True


def _refresh_context_percentage(engine) -> None:
    """Refresh the context-percentage badge after a provider/model switch.

    v1.19.1 Item 48: delegates to the single producer on EngineClient so
    there is one source of truth for the `context_percentage` AppState
    field. Kept as a thin shim because the provider-switch path calls it
    explicitly (a model switch changes `context_limit`, so the percentage
    must refresh even when the message list did not change).
    """
    engine._refresh_context_percentage()


def _log_model_hints_transition(engine, model_id: str) -> None:
    """Log hints transition when model changes (v1.14.0)."""
    if not engine._bootstrap_context or getattr(engine, "_suppress_hint_log", False):
        return

    hints_info = engine.get_active_hints()
    model_count = len(hints_info["model_hints"])
    patterns = hints_info["matched_patterns"]

    if patterns:
        logger.debug(
            f"Model switch to '{model_id}': "
            f"{model_count} model hints (matched: {patterns})"
        )
    # No logging when no hints matched — reduces noise in logs.
    # Available patterns can be seen via /context show command.


def list_models(engine) -> list[ModelInfo]:
    """List available models for current provider.

    Returns:
        List of ModelInfo objects
    """
    if not engine.provider:
        return []
    return engine.provider.list_models()


def get_current_model(engine) -> str | None:
    """Get the current model.

    Returns:
        Model ID or None
    """
    return engine.model if engine.model else None


__all__ = [
    "ModelSwitchInFlightError",
    "RUN_IN_FLIGHT_MESSAGE",
    "set_provider",
    "list_providers",
    "get_current_provider",
    "set_model",
    "list_models",
    "get_current_model",
]
