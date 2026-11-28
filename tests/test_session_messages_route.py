"""`GET /sessions/current/messages`: the caller's conversation as turns.

Asked for by tai (`docs/upstream/ppxai-completion-and-terminal-notes.md`
in the tai repo, item 4): after `/sessions/restore` or `/sessions/load` a
client could only say "restored N messages". The route returns the user
and assistant turns; tool and system messages are left out, and so is an
assistant message that only made tool calls (tai folds tool steps into the
answer that follows, so it would render as nothing).
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ppxai.engine.types import ImageAttachmentRef, Message
from ppxai.server.routes import sessions as sessions_route


def _client(messages):
    convo = SimpleNamespace(session_name="s1", get_messages=lambda: list(messages))
    app = FastAPI()
    app.include_router(sessions_route.router)
    app.dependency_overrides[sessions_route.get_session] = (
        lambda: SimpleNamespace(engine=SimpleNamespace(session=convo))
    )
    return TestClient(app)


def test_returns_user_and_assistant_turns_in_order():
    r = _client([
        Message(role="system", content="you are helpful"),
        Message(role="user", content="hi"),
        Message(role="assistant", content="", tool_calls=[{"id": "1"}]),
        Message(role="tool", content="result", tool_call_id="1"),
        Message(role="assistant", content="hello"),
    ]).get("/sessions/current/messages")
    assert r.status_code == 200
    assert r.json() == {
        "name": "s1",
        "messages": [
            {"role": "user", "text": "hi"},
            {"role": "assistant", "text": "hello"},
        ],
    }


def test_an_attachment_is_named_with_its_kind():
    msg = Message(
        role="user",
        content=[
            {"type": "text", "text": "what is this?"},
            {"type": "image_url", "image_url": {"url": "data:,"}, "name": "cat.png"},
        ],
        attachments=[ImageAttachmentRef(
            block_index=1, name="cat.png", file_id="f1", media_type="image/png",
        )],
    )
    turn = _client([msg]).get("/sessions/current/messages").json()["messages"][0]
    assert turn["attachments"] == [{"name": "cat.png", "kind": "image"}]
    assert turn["text"].startswith("what is this?")


def test_an_empty_conversation_has_no_turns():
    assert _client([]).get("/sessions/current/messages").json()["messages"] == []


@pytest.mark.parametrize("role", ["system", "tool"])
def test_tool_and_system_messages_are_left_out(role):
    turns = sessions_route.transcript_turns([Message(role=role, content="x")])
    assert turns == []


def test_a_user_turn_with_empty_text_is_kept():
    """Only a tool-calls-only ASSISTANT turn is dropped; a user's turn stays."""
    assert sessions_route.transcript_turns([Message(role="user", content="")]) == [
        {"role": "user", "text": ""},
    ]
