"""AGENTS.md reaches the model in every chat, tools on or off, unless the engine
was built with `load_bootstrap_files=False`: an embedder's prompts must not pick
up files from the host (asked for by ppxai-sre, 2026-12-26)."""

from __future__ import annotations

import asyncio

import pytest

from ppxai.config.store import ConfigStore
from ppxai.engine import EngineClient, bootstrap
from ppxai.engine.types import Event, EventType
from tests.fake_provider import FakeChatProvider

GLOBAL, PROJECT = "GLOBAL-RULES", "PROJECT-RULES"


@pytest.fixture
def host(tmp_path, monkeypatch):
    """A global config folder and a working folder, each with an AGENTS.md."""
    for name, text in (("global", GLOBAL), ("work", PROJECT)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "AGENTS.md").write_text(text, encoding="utf-8")
    monkeypatch.setattr(bootstrap, "get_global_config_dir", lambda: tmp_path / "global")
    monkeypatch.chdir(tmp_path / "global")
    return tmp_path / "work"


TOOLS = pytest.mark.parametrize("tools", [True, False], ids=["tools-on", "tools-off"])


def _requests(engine, tools: bool, tool_steps: int = 0) -> list[str]:
    """What the provider receives in one chat turn, one text per request. The
    first `tool_steps` requests are answered with a tool call."""
    sent = []

    class Recorder(FakeChatProvider):
        async def chat(self, messages, model, stream=False, tools=None):
            sent.append("\n".join(str(m.content) for m in messages))
            if len(sent) <= tool_steps:
                yield Event(EventType.TOOL_CALL, {
                    "tool": "no_such_tool", "arguments": {}, "tool_call_id": "c1",
                })
                yield Event(EventType.STREAM_END, "")
                return
            async for event in super().chat(messages, model, stream, tools):
                yield event

    engine.provider = Recorder()
    engine.provider_name, engine.model = "openai", "fake-model"
    if tools:
        engine.enable_tools()
        if tool_steps:
            engine.tool_manager.max_iterations = tool_steps

    async def run():
        return [e async for e in engine.chat("hello")]

    asyncio.run(run())
    assert len(sent) == tool_steps + 1 and all("hello" in text for text in sent)
    return sent


@TOOLS
def test_by_default_the_files_reach_the_model(host, tools):
    engine = EngineClient()
    engine.set_working_dir(str(host))
    assert engine.get_bootstrap_status()["loaded"] is True
    [sent] = _requests(engine, tools)
    assert sent.count(GLOBAL) == 1 and sent.count(PROJECT) == 1
    # Sent with the request, never stored in the conversation.
    assert [m.role for m in engine.session.messages] == ["user", "assistant"]


def test_the_files_reach_the_answer_pass_after_the_last_tool_step(host):
    engine = EngineClient()
    engine.set_working_dir(str(host))
    first, answer_pass = _requests(engine, tools=True, tool_steps=1)
    for sent in (first, answer_pass):
        assert sent.count(GLOBAL) == 1 and sent.count(PROJECT) == 1


@TOOLS
def test_switched_off_nothing_reaches_the_model(host, tools):
    engine = EngineClient(load_bootstrap_files=False)
    assert engine.get_bootstrap_status()["loaded"] is False
    engine.set_working_dir(str(host))
    assert engine.reload_bootstrap_context() is False
    assert engine.get_bootstrap_status()["loaded"] is False
    [sent] = _requests(engine, tools)
    assert GLOBAL not in sent and PROJECT not in sent


def test_the_switch_holds_for_one_engine_only(host):
    off = EngineClient(load_bootstrap_files=False)
    on = EngineClient()
    assert (off.get_bootstrap_status()["loaded"], on.get_bootstrap_status()["loaded"]) == (False, True)


@pytest.mark.parametrize("block", [{"enabled": False}, {"files": []}])
def test_the_config_setting_wins_over_the_default(host, monkeypatch, block):
    EngineClient()  # the config is loaded before it is changed
    monkeypatch.setitem(ConfigStore.get_instance().config, "bootstrap", block)
    engine = EngineClient()
    engine.set_working_dir(str(host))
    assert engine.get_bootstrap_status()["loaded"] is False
