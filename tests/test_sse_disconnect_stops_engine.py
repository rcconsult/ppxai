"""A client that leaves mid-chat must not leave the engine streaming.

Seen live 2026-12-28 on coder: the user pressed Stop during a long shell
command. The web client POSTs /interrupt and then aborts the fetch.
Starlette cancelled the response task from outside, the SSE generator's
own disconnect poll (B11) never ran, and nothing closed `engine.chat()`.
Its `finally` never ran, `is_streaming` stayed True, and three model
switches answered 409 "A response is still in progress" until garbage
collection finalized the abandoned generator.

These tests drive the real chat route over raw ASGI the way uvicorn does
(ASGI spec 2.3, so Starlette listens for `http.disconnect` and cancels the
response through an anyio cancel scope). The cancel can land in two
places, and each needs its own half of the fix:

* inside the SSE generator, while it waits for the engine
  (`sse_event_generator`'s `finally` stops the engine);
* in `send()`, with the generator parked at a `yield`
  (`ClosingStreamingResponse` closes the generator, and
  `locked_generator`'s `aclosing` passes the close on).
"""

from __future__ import annotations

import asyncio
import json

import pytest

pytest.importorskip("fastapi")

from fastapi import FastAPI

from ppxai.engine.client import EngineClient
from ppxai.engine.model_facts import ModelFacts
from ppxai.engine.provider_ops import ModelSwitchInFlightError, _refuse_if_run_in_flight
from ppxai.engine.types import Event, EventType, ProviderCapabilities
from ppxai.server.routes.chat import router as chat_router
from ppxai.server.state import Session, get_session

# Generous: the fixed path finishes in milliseconds. Only a regression
# that wedges the response task gets near it.
ROUTE_TIMEOUT = 10.0


class _Provider:
    """Streams one chunk, then either never finishes or keeps going."""

    def __init__(self, *, hang_after_first: bool):
        self.hang_after_first = hang_after_first
        self.capabilities = ProviderCapabilities()
        self.hanging = asyncio.Event()  # set while the provider call is stuck
        self.closed = asyncio.Event()

    def get_capabilities(self):
        return self.capabilities

    def get_facts_for_model(self, _model):
        return ModelFacts(tool_mode="native")

    async def chat(self, messages, model, stream=False, tools=None):
        try:
            yield Event(EventType.STREAM_CHUNK, "partial")
            if self.hang_after_first:
                self.hanging.set()
                await asyncio.Event().wait()  # a command that never exits
            yield Event(EventType.STREAM_CHUNK, " more")
            yield Event(EventType.STREAM_END, "partial more")
        finally:
            self.closed.set()


def _engine(provider: _Provider) -> EngineClient:
    engine = EngineClient()
    engine.tools_enabled = False
    engine.auto_inject_context = False
    engine.provider = provider
    engine.provider_name = "mock"
    engine.model = "mock-model"
    return engine


def _app(engine: EngineClient) -> FastAPI:
    app = FastAPI()
    app.include_router(chat_router)
    session = Session(id="sse-disconnect", engine=engine, lock=asyncio.Lock())
    app.dependency_overrides[get_session] = lambda: session
    return app


def _scope() -> dict:
    return {
        "type": "http",
        # uvicorn's h11 and httptools protocols both announce 2.3.
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/chat",
        "raw_path": b"/chat",
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", b"testserver"), (b"content-type", b"application/json")],
        "client": ("127.0.0.1", 50000),
        "server": ("testserver", 80),
    }


class _Client:
    """ASGI receive/send for a client that hangs up mid-stream.

    It hangs up when `hang_up` is set: by default on the first chunk.
    `block_send=True` also wedges that send, so the cancel lands in
    `send()` instead of inside the SSE generator.
    """

    def __init__(self, *, block_send: bool, hang_up: asyncio.Event | None = None):
        self.block_send = block_send
        self._hang_up_on_first_chunk = hang_up is None
        self.hang_up = asyncio.Event() if hang_up is None else hang_up
        self._body_sent = False
        self._disconnect_sent = False
        self.frames: list[bytes] = []

    async def receive(self) -> dict:
        if not self._body_sent:
            self._body_sent = True
            return {
                "type": "http.request",
                "body": json.dumps({"message": "hello"}).encode(),
                "more_body": False,
            }
        await self.hang_up.wait()
        if self._disconnect_sent:
            await asyncio.Event().wait()  # one disconnect, then nothing
        self._disconnect_sent = True
        return {"type": "http.disconnect"}

    async def send(self, message: dict) -> None:
        if message["type"] != "http.response.body":
            return
        body = message.get("body", b"")
        self.frames.append(body)
        if b'"partial"' in body:
            if self._hang_up_on_first_chunk:
                self.hang_up.set()
            if self.block_send:
                await asyncio.Event().wait()  # cancelled by Starlette


async def _chat_and_hang_up(engine: EngineClient, client: _Client) -> None:
    await asyncio.wait_for(
        _app(engine)(_scope(), client.receive, client.send), ROUTE_TIMEOUT
    )


def _assert_engine_stopped(engine: EngineClient) -> None:
    assert engine.state.get("is_streaming") is False, (
        "engine.chat() is still streaming after the client left: its finally "
        "never ran, so POST /models would answer 409"
    )
    _refuse_if_run_in_flight(engine, "model")  # raises ModelSwitchInFlightError if not


class TestClientDisconnectStopsEngine:

    @pytest.mark.asyncio
    async def test_disconnect_while_engine_is_busy(self):
        """Cancel lands inside the SSE generator while the engine works."""
        provider = _Provider(hang_after_first=True)
        engine = _engine(provider)
        client = _Client(block_send=False, hang_up=provider.hanging)

        await _chat_and_hang_up(engine, client)

        assert provider.hanging.is_set(), "the provider call never started"
        _assert_engine_stopped(engine)
        # The stuck call itself was cancelled, not left running.
        assert provider.closed.is_set(), "the in-flight provider call was never stopped"

    @pytest.mark.asyncio
    async def test_disconnect_while_a_chunk_is_being_sent(self):
        """Cancel lands in send(), with the generators parked at a yield."""
        provider = _Provider(hang_after_first=False)
        engine = _engine(provider)
        client = _Client(block_send=True)

        await _chat_and_hang_up(engine, client)

        assert client.hang_up.is_set(), "the stream never reached the first chunk"
        _assert_engine_stopped(engine)

    @pytest.mark.asyncio
    async def test_a_model_switch_is_still_refused_mid_stream(self):
        """Control: the guard itself still holds while a reply is streaming."""
        provider = _Provider(hang_after_first=True)
        engine = _engine(provider)
        events = engine.chat("hello").__aiter__()
        try:
            first = await events.__anext__()
            while first.type != EventType.STREAM_CHUNK:
                first = await events.__anext__()
            with pytest.raises(ModelSwitchInFlightError):
                _refuse_if_run_in_flight(engine, "model")
        finally:
            await events.aclose()
        assert engine.state.get("is_streaming") is False
