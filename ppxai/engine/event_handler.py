"""
Client-agnostic event handling: accumulate a turn's text from engine events.

``EventHandler`` processes the events ``EngineClient.chat()`` yields and hands
rendering to optional callbacks, so it carries no UI of its own. It lives in
the engine layer so code that only needs a turn's text (a command running
under the HTTP server, for instance) can use it without importing a client:
``ppxai.rich.event_handler.TUIEventHandler`` is the Rich subclass, and that
module re-exports this class.
"""

from collections.abc import AsyncIterator, Callable
from typing import Any

from ppxai.engine.sources import format_sources_markdown
from ppxai.engine.types import Event, EventType


class EventHandler:
    """
    Base event handler that all clients can use.

    Handles engine events in a client-agnostic way by delegating
    rendering to client-specific callbacks.

    Usage:
        # In TUI
        handler = EventHandler(
            on_stream_start=lambda: console.print("\\n[bold cyan]Assistant:[/bold cyan]"),
            on_stream_chunk=lambda chunk: full_response += chunk,
            on_stream_end=lambda response: render_markdown(response),
            on_tool_call=lambda tool: console.print(f"→ Calling: {tool['tool']}"),
            on_error=lambda error: console.print(f"[red]Error: {error}[/red]")
        )

        async for event in engine.chat(prompt):
            await handler.handle_event(event)
    """

    def __init__(
        self,
        on_stream_start: Callable[[], None] | None = None,
        on_stream_chunk: Callable[[str], None] | None = None,
        on_reasoning_chunk: Callable[[str], None] | None = None,
        on_stream_end: Callable[[str], None] | None = None,
        on_tool_call: Callable[[dict[str, Any]], None] | None = None,
        on_tool_result: Callable[[Any], None] | None = None,
        on_tool_error: Callable[[str], None] | None = None,
        on_error: Callable[[str], None] | None = None,
        on_consent_request: Callable[[dict[str, Any]], bool] | None = None,
    ):
        """
        Initialize event handler with callbacks.

        Args:
            on_stream_start: Called when streaming starts (no args)
            on_stream_chunk: Called for each chunk with chunk text
            on_reasoning_chunk: Called for reasoning tokens (DeepSeek R1, GPT-OSS 120B) (v1.13.9)
            on_stream_end: Called when streaming ends with full response
            on_tool_call: Called when tool is invoked with {tool, arguments}
            on_tool_result: Called when tool returns with result data
            on_tool_error: Called when tool execution fails with error message
            on_error: Called on errors with error message
            on_consent_request: Called to request file editing consent, returns bool
        """
        self.on_stream_start = on_stream_start or (lambda: None)
        self.on_stream_chunk = on_stream_chunk or (lambda x: None)
        self.on_reasoning_chunk = on_reasoning_chunk or (lambda x: None)
        self.on_stream_end = on_stream_end or (lambda x: None)
        self.on_tool_call = on_tool_call or (lambda x: None)
        self.on_tool_result = on_tool_result or (lambda x: None)
        self.on_tool_error = on_tool_error or (lambda x: None)
        self.on_error = on_error or (lambda x: None)
        self.on_consent_request = on_consent_request or (lambda x: False)

        # Internal state for accumulation
        self._full_response = ""
        self._reasoning_response = ""
        self._should_break = False

    # Strategy dispatch table: EventType → (handler_method_name, returns)
    # Handlers return True to continue, False to break the event loop.
    _EVENT_DISPATCH = {
        EventType.STREAM_START: ("_handle_stream_start", True),
        EventType.REASONING_CHUNK: ("_handle_reasoning_chunk", True),
        EventType.STREAM_CHUNK: ("_handle_stream_chunk", True),
        EventType.TOOL_CALL: ("_handle_tool_call", True),
        EventType.TOOL_RESULT: ("_handle_tool_result", True),
        EventType.TOOL_ERROR: ("_handle_tool_error", True),
        EventType.CONTEXT_INJECTED: (None, True),  # no-op, continue
        EventType.CONSENT_REQUEST: ("_handle_consent_request", True),
        EventType.STREAM_END: ("_handle_stream_end", False),
        EventType.ERROR: ("_handle_error", False),
    }

    async def handle_event(self, event: Event) -> bool:
        """Handle a single event from the engine.

        Uses strategy dispatch table for O(1) lookup instead of if/elif chain.

        Returns:
            bool: True if event loop should continue, False if should break
        """
        entry = self._EVENT_DISPATCH.get(event.type)
        if entry is None:
            return True  # Unknown event type — continue

        method_name, should_continue = entry
        if method_name is not None:
            getattr(self, method_name)(event)
        return should_continue

    def _handle_stream_start(self, event: Event) -> None:
        self._full_response = ""
        self._reasoning_response = ""
        self._should_break = False
        self.on_stream_start()

    def _handle_reasoning_chunk(self, event: Event) -> None:
        self._reasoning_response += event.data
        self.on_reasoning_chunk(event.data)

    def _handle_stream_chunk(self, event: Event) -> None:
        self._full_response += event.data
        self.on_stream_chunk(event.data)

    def _handle_tool_call(self, event: Event) -> None:
        tool_data = {
            'tool': event.data.get('tool', 'unknown') if isinstance(event.data, dict) else 'unknown',
            'arguments': event.data.get('arguments', {}) if isinstance(event.data, dict) else {}
        }
        self.on_tool_call(tool_data)

    def _handle_tool_result(self, event: Event) -> None:
        self.on_tool_result(event.data)

    def _handle_tool_error(self, event: Event) -> None:
        if isinstance(event.data, dict):
            tool_name = event.data.get('tool', 'unknown')
            error_msg = f"({tool_name}): {event.data.get('error', str(event.data))}"
        else:
            error_msg = str(event.data)
        self.on_tool_error(error_msg)

    def _handle_consent_request(self, event: Event) -> None:
        if event.data and isinstance(event.data, dict):
            self.on_consent_request(event.data)

    def _handle_stream_end(self, event: Event) -> None:
        final_response = event.data if event.data else self._full_response
        # ADR 0019: the turn's numbered sources, shown under the answer.
        # Appended to what is DISPLAYED; the engine keeps the answer text
        # and its sources apart.
        sources_md = format_sources_markdown((event.metadata or {}).get("sources"))
        if sources_md and isinstance(final_response, str) and final_response.strip():
            final_response = f"{final_response}\n\n{sources_md}"
        self.on_stream_end(final_response)

    def _handle_error(self, event: Event) -> None:
        self.on_error(str(event.data))

    async def process_events(self, event_stream: AsyncIterator[Event]) -> str:
        """
        Process all events from an async iterator.

        Convenience method that handles the entire event loop.

        Args:
            event_stream: Async iterator of Event objects

        Returns:
            str: The final accumulated response
        """
        async for event in event_stream:
            should_continue = await self.handle_event(event)
            if not should_continue:
                break

        return self._full_response

    def get_response(self) -> str:
        """
        Get the accumulated response text.

        Returns:
            str: Full response accumulated from chunks
        """
        return self._full_response

    def reset(self):
        """Reset internal state for next conversation turn."""
        self._full_response = ""
        self._should_break = False
