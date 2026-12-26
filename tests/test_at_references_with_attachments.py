"""`@` references in a message that also has attachments, and the first
message of a user who has no API key. Both reported by tai, 2026-12-26."""

from __future__ import annotations

import asyncio
import base64
from types import SimpleNamespace

import pytest

from ppxai.commands.attach import PendingFile, build_multimodal_content
from ppxai.config import PPXAI_HOME
from ppxai.engine import EngineClient
from ppxai.engine.context import ContextInjector
from ppxai.engine.types import EventType
from ppxai.server.routes.chat import _build_chat_payload
from ppxai.server.routes.sessions import _split_attached_context, _turn_text

ATTACHED = "attached body, see @other.md\n"


@pytest.fixture
def engine(tmp_path, monkeypatch):
    (tmp_path / "notes.md").write_text("NOTES BODY", encoding="utf-8")
    (tmp_path / "other.md").write_text("OTHER BODY", encoding="utf-8")
    client = EngineClient()
    client.provider = SimpleNamespace(name="fake")
    client.model = "fake-model"
    client.auto_inject_context = True
    client.context_injector = ContextInjector(str(tmp_path))

    async def no_model_call(stream):
        return
        yield

    monkeypatch.setattr(client, "_chat_simple", no_model_call)
    monkeypatch.setattr(client, "_chat_with_tools", no_model_call)
    return client


def _payload(kind, engine, text):
    if kind == "server":
        file = SimpleNamespace(
            name="a.txt", media_type="text/plain",
            data=base64.b64encode(ATTACHED.encode()).decode(),
        )
        payload, _, refs = _build_chat_payload(text, [file], engine)
        return payload, refs
    pending = [PendingFile(
        name="a.txt", path="a.txt", media_type="text/plain",
        size=len(ATTACHED), kind="text", data=ATTACHED.encode(),
    )]
    return build_multimodal_content(text, pending, model="fake-model")


def _send(engine, payload, **kwargs):
    async def run():
        return [e async for e in engine.chat(payload, **kwargs)]

    return asyncio.run(run())


@pytest.mark.parametrize("kind", ["server", "terminal"])
def test_a_typed_reference_is_read_and_one_in_the_attached_file_is_not(engine, kind):
    typed = "compare with @notes.md"
    payload, refs = _payload(kind, engine, typed)
    events = _send(engine, payload, attachment_refs=refs, typed_text=typed)
    injected = [e.data["source"] for e in events if e.type == EventType.CONTEXT_INJECTED]
    assert len(injected) == 1 and injected[0].endswith("notes.md")
    message = engine.session.messages[-1]
    text = message.content[0]["text"]
    assert "NOTES BODY" in text and "OTHER BODY" not in text
    assert "attached body, see @other.md" in text

    # The history shows what was typed; both files are listed beside it.
    shown, sources = _split_attached_context(_turn_text(message))
    assert shown == "compare with `notes.md`"
    assert [s["name"] for s in sources] == ["notes.md"]

    # /context clear removes the reference's text and keeps the attachment.
    assert engine.clear_injected_contexts() == 1
    text = message.content[0]["text"]
    assert "NOTES BODY" not in text and "attached body" in text


def test_without_the_typed_text_an_attachment_message_is_left_alone(engine):
    payload, refs = _payload("server", engine, "compare with @notes.md")
    _send(engine, payload, attachment_refs=refs)
    assert engine.session.messages[-1].content == payload


def test_a_chat_without_any_api_key_names_the_key_and_the_file(monkeypatch):
    client = EngineClient()
    client.provider = None
    monkeypatch.setattr(client, "_get_api_key", lambda provider=None: "")
    [event] = _send(client, "hi")
    assert event.type == EventType.ERROR
    assert "_API_KEY=" in event.data and str(PPXAI_HOME / ".env") in event.data
