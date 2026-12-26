"""`EngineClient(load_bootstrap_files=False)`: an embedder's prompts must not
pick up AGENTS.md files from the host. Asked for by ppxai-sre, 2026-12-26."""

from __future__ import annotations

import asyncio

import pytest

from ppxai.config.store import ConfigStore
from ppxai.engine import EngineClient, bootstrap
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


def _sent_to_model(engine) -> str:
    """Everything the provider receives for one chat turn, as text. Tools are
    on: a chat without tools never carries the bootstrap files."""
    sent = []

    class Recorder(FakeChatProvider):
        async def chat(self, messages, model, stream=False, tools=None):
            sent.extend(str(m.content) for m in messages)
            async for event in super().chat(messages, model, stream, tools):
                yield event

    engine.provider = Recorder()
    engine.provider_name, engine.model = "openai", "fake-model"
    engine.enable_tools()

    async def run():
        return [e async for e in engine.chat("hello")]

    asyncio.run(run())
    assert any("hello" in text for text in sent), "the provider was never called"
    return "\n".join(sent)


def test_by_default_the_files_reach_the_model(host):
    engine = EngineClient()
    engine.set_working_dir(str(host))
    assert engine.get_bootstrap_status()["loaded"] is True
    sent = _sent_to_model(engine)
    assert GLOBAL in sent and PROJECT in sent


def test_switched_off_nothing_reaches_the_model(host):
    engine = EngineClient(load_bootstrap_files=False)
    assert engine.get_bootstrap_status()["loaded"] is False
    engine.set_working_dir(str(host))
    assert engine.reload_bootstrap_context() is False
    assert engine.get_bootstrap_status()["loaded"] is False
    sent = _sent_to_model(engine)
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
