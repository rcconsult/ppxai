"""`GET /sessions/current/messages`: the caller's conversation as turns.

Asked for by tai (`docs/upstream/ppxai-completion-and-terminal-notes.md`
in the tai repo, item 4): after `/sessions/restore` or `/sessions/load` a
client could only say "restored N messages". The route returns the user
and assistant turns; tool and system messages are left out, and so is an
assistant message that only made tool calls (tai folds tool steps into the
answer that follows, so it would render as nothing).
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ppxai.commands.attach import PendingFile, build_multimodal_content
from ppxai.engine.context import ContextInjector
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


def test_an_image_attachment_is_not_repeated_in_the_text():
    """popos-tai's finding B: `[Image: name]` in text AND in attachments."""
    msg = Message(
        role="user",
        content=[
            {"type": "text", "text": "what colour?"},
            {"type": "image_url", "image_url": {"url": "data:,"}, "name": "redsq.png"},
        ],
        attachments=[ImageAttachmentRef(
            block_index=1, name="redsq.png", file_id="f1", media_type="image/png",
        )],
    )
    assert "[Image:" in msg.text_content()  # the placeholder the route drops
    turn = sessions_route.transcript_turns([msg])[0]
    assert turn["text"] == "what colour?"
    assert turn["attachments"] == [{"name": "redsq.png", "kind": "image"}]


def _injected(tmp_path, typed):
    """The user message exactly as ContextInjector stores it."""
    (tmp_path / "dir" / "sub").mkdir(parents=True)
    (tmp_path / "dir" / "sub" / "nest.txt").write_text("code word: kiwi\n```\nfence\n```\n")
    (tmp_path / "b.py").write_text("print(1)\n")
    enhanced, injected = ContextInjector(working_dir=str(tmp_path)).inject_context(typed)
    assert injected and "**Attached context:**" in enhanced
    return enhanced


def test_injected_file_contents_are_listed_not_shown(tmp_path):
    """popos-tai's finding A: the turn showed the whole injected file."""
    stored = _injected(tmp_path, "@dir/sub/nest.txt What is the code word?")
    turn = sessions_route.transcript_turns([Message(role="user", content=stored)])[0]
    assert turn["text"] == "`nest.txt` What is the code word?"
    assert turn["attachments"] == [{"name": "nest.txt", "kind": "text"}]


def test_several_injected_files_are_each_listed(tmp_path):
    """A file whose content has its own ``` fences doesn't hide the next one."""
    stored = _injected(tmp_path, "compare @dir/sub/nest.txt and @b.py")
    turn = sessions_route.transcript_turns([Message(role="user", content=stored)])[0]
    assert turn["text"] == "compare `nest.txt` and `b.py`"
    # In the order ContextInjector injected them, which isn't the typed order.
    assert sorted(a["name"] for a in turn["attachments"]) == ["b.py", "nest.txt"]
    assert {a["kind"] for a in turn["attachments"]} == {"text"}


def test_an_assistant_turn_keeps_a_section_that_looks_injected():
    text = "Like this:\n\n---\n**Attached context:**\n\n**`x`** (1 B):\n```\nx\n```\n"
    turn = sessions_route.transcript_turns([Message(role="assistant", content=text)])[0]
    assert turn == {"role": "assistant", "text": text}


@pytest.mark.parametrize(("source", "name"), [
    ("C:\\work\\dir\\nest.txt", "nest.txt"),
    ("/home/u/dir/nest.txt", "nest.txt"),
    ("https://example.com/a/page", "https://example.com/a/page"),
])
def test_an_injected_source_is_named_on_any_host(source, name):
    """A session saved on Windows and restored on Linux, or the other way."""
    stored = f"hi\n\n---\n**Attached context:**\n\n**`{source}`** (2 B):\n```text\nok\n```\n"
    turn = sessions_route.transcript_turns([Message(role="user", content=stored)])[0]
    assert turn == {"role": "user", "text": "hi", "attachments": [{"name": name, "kind": "text"}]}


def _sent_with_files(text, files):
    """The user message as the file-attach pipeline stores it."""
    pending = [
        PendingFile(name=n, path=n, media_type="text/plain", size=len(d), kind="text", data=d)
        for n, d in files
    ]
    parts, refs = build_multimodal_content(text, pending)
    return Message(role="user", content=parts, attachments=refs)


def test_a_file_sent_with_the_message_is_listed_not_shown():
    """popos-tai: a Drop/Attach text file came back as its whole <file> block."""
    msg = _sent_with_files("count the words", [("lines.txt", b"one two three\n")])
    assert '<file name="lines.txt"' in msg.text_content()  # what is stored
    turn = sessions_route.transcript_turns([msg])[0]
    assert turn == {
        "role": "user", "text": "count the words",
        "attachments": [{"name": "lines.txt", "kind": "text"}],
    }


def test_several_sent_files_and_no_typed_text():
    msg = _sent_with_files("", [("a.txt", b"<file name=\"x\">\n"), ("b.md", b"# b\n")])
    turn = sessions_route.transcript_turns([msg])[0]
    assert turn["text"] == ""
    assert [a["name"] for a in turn["attachments"]] == ["a.txt", "b.md"]


def _prompt_tool_step(tool, reply):
    """The synthetic pair engine/chat.py stores for a prompt-mode tool call."""
    call = {"tool": tool, "arguments": {"filepath": "ws-note.txt"}}
    return [
        Message(role="assistant", content=f"I'll use the {tool} tool.\n```json\n{json.dumps(call, indent=2)}\n```"),
        Message(role="user", content=reply),
    ]


@pytest.mark.parametrize("reply", [
    "The display_file tool returned:\n\nOpening /w/ws-note.txt in viewer\n\nNow respond to the user based on this result.",
    "The display_file tool failed with error: no such file\n\nPlease provide an answer without using that tool, or try a different approach.",
])
def test_a_prompt_mode_tool_step_is_left_out(reply):
    """popos-tai: the engine's synthetic tool pair came back as two turns."""
    turns = sessions_route.transcript_turns([
        Message(role="user", content="show ws-note.txt"),
        *_prompt_tool_step("display_file", reply),
        Message(role="assistant", content="done"),
    ])
    assert turns == [
        {"role": "user", "text": "show ws-note.txt"},
        {"role": "assistant", "text": "done"},
    ]


def test_a_lookalike_without_its_reply_is_kept():
    """Only the exact pair is a tool step; a lone lookalike stays a turn."""
    step = _prompt_tool_step("display_file", "The other_tool tool returned:\n\nx")
    assert len(sessions_route.transcript_turns(step)) == 2
    assert len(sessions_route.transcript_turns(step[:1])) == 1


def test_the_engine_still_writes_the_pair_the_route_recognises():
    """If chat.py changes the synthetic wording, this route must follow."""
    src = (Path(__file__).resolve().parents[1] / "ppxai" / "engine" / "chat.py").read_text(encoding="utf-8")
    assert 'f"I\'ll use the {tool_name} tool.\\n```json\\n{json.dumps(tc, indent=2)}\\n```"' in src
    assert 'f"The {tool_name} tool returned:\\n\\n{result}' in src
    assert 'f"The {tool_name} tool failed with error: {result}' in src


def test_a_user_turn_with_empty_text_is_kept():
    """Only a tool-calls-only ASSISTANT turn is dropped; a user's turn stays."""
    assert sessions_route.transcript_turns([Message(role="user", content="")]) == [
        {"role": "user", "text": ""},
    ]
