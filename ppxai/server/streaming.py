"""
SSE (Server-Sent Events) streaming generators for the ppxai HTTP server.
"""

import asyncio
import json
import traceback
from collections.abc import AsyncGenerator

import anyio
from fastapi import Request
from starlette.responses import StreamingResponse
from starlette.types import Receive, Scope, Send

from ..common.logger import get_logger
from ..engine import EngineClient, EventType

logger = get_logger("server")

# How long a stream that ended early waits for `engine.chat()` to stop.
# Bounded, so a tool that ignores cancellation cannot hold the response
# task forever.
ENGINE_STOP_TIMEOUT = 10.0


async def _stop_engine_chat(engine_iter, pending_next, session_id: str) -> None:
    """Stop `engine.chat()` when the SSE stream ends before the engine does.

    The web Stop button POSTs /interrupt and then aborts the fetch.
    Starlette notices the disconnect and cancels the response task from
    outside, so the B11 poll below never sees it. Before this, nothing
    closed the engine's generator: `chat()`'s `finally` never ran,
    `is_streaming` stayed True, and POST /models answered 409 "A response
    is still in progress" until garbage collection finalized the
    abandoned generator (seen live 2026-12-28, ~30 s after a Stop).

    Cancels the engine's in-flight step, if any, then closes the
    generator, which runs `chat()`'s `finally`. Shielded: Starlette
    cancels through an anyio cancel scope, which would otherwise cancel
    every await here too.
    """
    with anyio.move_on_after(ENGINE_STOP_TIMEOUT, shield=True) as scope:
        if pending_next is not None:
            if not pending_next.done():
                pending_next.cancel()
            await asyncio.wait({pending_next})
            if not pending_next.cancelled():
                pending_next.exception()  # mark retrieved, so asyncio logs nothing
        try:
            await engine_iter.aclose()
        except Exception as e:
            logger.warning(f"Closing the engine stream failed (session={session_id}): {e}")
    if scope.cancelled_caught:
        logger.warning(
            f"Engine did not stop within {ENGINE_STOP_TIMEOUT:g}s after the "
            f"stream ended (session={session_id})"
        )


class ClosingStreamingResponse(StreamingResponse):
    """A StreamingResponse that always closes its body generator.

    When the client goes away while a chunk is being sent, Starlette
    cancels the send and leaves the body generator suspended at its
    `yield`, so the generator's `finally` blocks run only when garbage
    collection gets to it. Closing it here runs them at once; for
    `sse_event_generator` that is what stops `engine.chat()`.
    """

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            aclose = getattr(self.body_iterator, "aclose", None)
            if aclose is not None:
                with anyio.CancelScope(shield=True):
                    await aclose()


async def sse_event_generator(prompt, engine: EngineClient, session_id: str = "default", request: Request = None, attachment_refs=None, typed_text: str | None = None) -> AsyncGenerator[str, None]:
    """Generate SSE events from engine chat.

    SSE format: data: {json}\n\n
    Each event is yielded immediately with a sleep(0) to force flush.
    Drains engine.drain_events() side-channel for consent requests, state sync,
    and status events while the main chat generator is blocked.
    v1.17.2: Thread-safe event queue via drain_events().
    v1.17.4: `prompt` accepts MessageContent (str | list[dict]) so the chat
    route can pass multimodal content lists with file attachments directly
    through to EngineClient.chat().
    v1.16.0: B11 — Detects client disconnect and cancels background engine task.
    v1.18.6 (ADR 0006 Step 3): `attachment_refs` is the list of kind-specific
    ArtifactRefs the producer pipeline (`_build_chat_payload`) computed for
    this prompt's attached files. Threaded into engine.chat() so
    Message.attachments is populated from the producer side without
    re-deriving from in-block keys via extract_attachment_refs.
    `typed_text` is what the user typed when `prompt` is a content list, so
    `@file` references in it are read (`EngineClient.chat`).
    """
    if not engine:
        logger.error("SSE event generator called but engine not initialized")
        yield f"data: {json.dumps({'type': 'error', 'data': 'Engine not initialized'})}\n\n"
        return

    # Log text content for the prompt (multimodal content is logged at
    # engine level; here we just want the text portion for the server log).
    if isinstance(prompt, str):
        logger.log_user_message(prompt)
    elif isinstance(prompt, list):
        text_parts = [b.get("text", "") for b in prompt if isinstance(b, dict) and b.get("type") == "text"]
        logger.log_user_message(" ".join(text_parts)[:200] or "[multimodal]")
    else:
        logger.log_user_message(str(prompt)[:200])

    engine_iter = None
    pending_next = None  # asyncio.Task for the next engine event
    engine_finished = False  # engine.chat() ran to its end
    try:
        # v1.16.0: Use racing iterator to poll consent queue while engine is blocked.
        # The engine generator suspends during consent (await Future), so `async for`
        # never advances and the old inline poll never ran — causing a deadlock.
        engine_iter = engine.chat(
            prompt, attachment_refs=attachment_refs, typed_text=typed_text).__aiter__()
        engine_done = False
        last_event_time = asyncio.get_event_loop().time()
        KEEPALIVE_INTERVAL = 5  # seconds — must be shorter than client heartbeat (15s) to prevent false disconnects

        while not engine_done:
            # Start fetching next engine event if not already in flight
            if pending_next is None:
                pending_next = asyncio.ensure_future(engine_iter.__anext__())

            # Poll: race between engine event and consent queue (100ms ticks)
            while not pending_next.done():
                # SSE keepalive: send comment to prevent idle connection timeout
                # Proxies (nginx) and browsers may drop silent SSE connections
                now = asyncio.get_event_loop().time()
                if now - last_event_time >= KEEPALIVE_INTERVAL:
                    yield ": keepalive\n\n"
                    await asyncio.sleep(0)
                    last_event_time = now

                # Drain side-channel event queue (thread-safe via drain_events)
                for queued_event in engine.drain_events():
                    event_data = {
                        "type": queued_event.type.value,
                        "data": queued_event.data,
                    }
                    if queued_event.metadata:
                        event_data["metadata"] = queued_event.metadata
                    logger.log_sse_event(queued_event.type.value, str(queued_event.data)[:100])
                    yield f"data: {json.dumps(event_data)}\n\n"
                    await asyncio.sleep(0)

                # B11: Check if client disconnected
                if request and await request.is_disconnected():
                    logger.info(f"Client disconnected during SSE stream (session={session_id})")
                    pending_next.cancel()
                    # Retrieve the cancelled task's exception to prevent
                    # "Task exception was never retrieved" warning from asyncio
                    try:
                        await pending_next
                    except (asyncio.CancelledError, StopAsyncIteration):
                        pass
                    engine_done = True
                    break

                # Yield control briefly then re-check.
                # v1.18.1 hotfix: was 0.1 — capped streaming throughput at
                # ~10 events/sec because the loop slept 100ms after each
                # check regardless of how fast the engine produced events.
                # Per-token providers (Perplexity sonar-pro at ~9 tok/sec)
                # ran right at the ceiling; batched providers (OpenAI,
                # Gemini emitting 3-5 tokens/chunk) clamped to 10/sec
                # too. Dropping to 10ms uncaps the forwarder — engine
                # rate becomes the real bottleneck, no observable CPU
                # cost at single-digit concurrent connections.
                await asyncio.sleep(0.01)

            if engine_done:
                break

            # Retrieve the engine event
            try:
                event = pending_next.result()
                pending_next = None
            except StopAsyncIteration:
                engine_done = engine_finished = True
                pending_next = None
                break

            # Drain side-channel queue one more time (event may have been queued just before yield)
            # Drain side-channel one more time (event may have been queued just before yield)
            for queued_event in engine.drain_events():
                event_data = {
                    "type": queued_event.type.value,
                    "data": queued_event.data,
                }
                if queued_event.metadata:
                    event_data["metadata"] = queued_event.metadata
                logger.log_sse_event(queued_event.type.value, str(queued_event.data)[:100])
                yield f"data: {json.dumps(event_data)}\n\n"
                await asyncio.sleep(0)

            # Log specific event types
            if event.type == EventType.TOOL_CALL:
                tool_data = event.data if isinstance(event.data, dict) else {}
                logger.log_tool_call(tool_data.get('tool', 'unknown'), tool_data.get('arguments', {}))
            elif event.type == EventType.STREAM_END:
                logger.log_assistant_message(str(event.data)[:200] if event.data else "")
            elif event.type == EventType.ERROR:
                logger.error(f"Engine error: {event.data}")
            elif event.type == EventType.PROVIDER_THROTTLED:
                # v1.18.3: surface provider quota / rate-limit blocks at WARN
                # so they're visible in operator logs even when client-side
                # rendering treats them as a soft failure.
                logger.warning(f"Provider throttle: {event.data}")

            # Emit regular event
            event_data = {
                "type": event.type.value,
                "data": event.data,
            }
            if event.metadata:
                event_data["metadata"] = event.metadata
            logger.log_sse_event(event.type.value, str(event.data)[:100] if event.data else "")
            yield f"data: {json.dumps(event_data)}\n\n"
            # Force event loop to flush the response immediately
            await asyncio.sleep(0)
            last_event_time = asyncio.get_event_loop().time()
    except Exception as e:
        logger.error(
            f"Exception in SSE event generator: {e}\n{traceback.format_exc()}"
        )
        error_str = str(e)
        yield f"data: {json.dumps({'type': 'error', 'data': error_str})}\n\n"

        # Session cleanup for message alternation errors
        # When we get a 400 error about message alternation, it means the session
        # has consecutive user messages. Clean up by removing the last user message.
        if "alternation" in error_str.lower() or "alternate" in error_str.lower():
            try:
                # Routes through SessionManager so the AppState change callback
                # fires (the old raw messages.pop() loop bypassed it).
                removed = engine.session.pop_orphan_trailing_users()
                logger.info(
                    f"Session cleanup: removed {removed} orphan user message(s), "
                    f"now has {len(engine.session.messages)} messages"
                )
            except Exception as cleanup_error:
                logger.error(f"Session cleanup failed: {cleanup_error}")
    finally:
        # However the stream ended (client gone, cancelled, error), the
        # engine must not be left running with `is_streaming` set.
        if engine_iter is not None and not engine_finished:
            await _stop_engine_chat(engine_iter, pending_next, session_id)

    # Auto-save usage and session to persistent storage after each chat
    # This ensures usage is never lost even if server crashes
    # v1.14.1: Also saves session with validate_and_fix_alternation()
    try:
        if engine and engine.session:
            engine.session.save_usage_to_persistent_storage()
            engine.session.save_dirty()  # v1.14.1: autosave with alternation fix
    except Exception as save_error:
        logger.warning(f"Failed to auto-save: {save_error}")

    # Send explicit [DONE] termination signal
    # This follows OpenAI's SSE convention and helps prevent ClientPayloadError
    # in aiohttp-based clients (like Open WebUI) by signaling clean stream end
    logger.log_sse_event("done", "[DONE]")
    yield "data: [DONE]\n\n"
    await asyncio.sleep(0)  # Ensure final event is flushed


async def sse_coding_task_generator(
    prompt: str,
    task_type: str,
    engine: EngineClient
) -> AsyncGenerator[str, None]:
    """Generate SSE events from engine coding task.

    v1.13.10: Takes engine as parameter for session isolation.
    v1.13.9: Added explicit [DONE] termination for robust stream completion.
    """
    if not engine:
        yield f"data: {json.dumps({'type': 'error', 'data': 'Engine not initialized'})}\n\n"
        return

    try:
        async for event in engine.coding_task(prompt, task_type):
            event_data = {
                "type": event.type.value,
                "data": event.data,
            }
            if event.metadata:
                event_data["metadata"] = event.metadata
            yield f"data: {json.dumps(event_data)}\n\n"
            # Force event loop to flush the response immediately
            await asyncio.sleep(0)
    except Exception as e:
        logger.error(
            f"Exception in SSE coding task generator: {e}\n{traceback.format_exc()}"
        )
        error_str = str(e)
        yield f"data: {json.dumps({'type': 'error', 'data': error_str})}\n\n"

        # Session cleanup for message alternation errors
        if "alternation" in error_str.lower() or "alternate" in error_str.lower():
            try:
                messages = engine.session.messages
                while len(messages) > 1 and messages[-1].role == "user" and messages[-2].role == "user":
                    removed = messages.pop()
                    logger.info(f"Session cleanup: removed orphan user message (len={len(removed.text_content())})")
            except Exception as cleanup_error:
                logger.error(f"Session cleanup failed: {cleanup_error}")

    # Auto-save usage and session to persistent storage after each coding task
    # v1.14.1: Also saves session with validate_and_fix_alternation()
    try:
        if engine and engine.session:
            engine.session.save_usage_to_persistent_storage()
            engine.session.save_dirty()  # v1.14.1: autosave with alternation fix
    except Exception as save_error:
        logger.warning(f"Failed to auto-save: {save_error}")

    # Send explicit [DONE] termination signal
    logger.log_sse_event("done", "[DONE]")
    yield "data: [DONE]\n\n"
    await asyncio.sleep(0)  # Ensure final event is flushed
