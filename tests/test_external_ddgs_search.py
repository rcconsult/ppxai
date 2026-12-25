"""Key-free web search: the external `ddgs` program and DuckDuckGo's own page.

The fake `ddgs` here is a real child process, so the command line, the
environment it sees, timeouts and cancellation are exercised for real.
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import sys
import time

import pytest

from ppxai.common import process
from ppxai.common.process import pid_alive
from ppxai.engine.search import external_ddgs, resolver
from ppxai.engine.search.external_ddgs import ExternalDdgsBackend, ExternalSearchError
from ppxai.engine.search.resolver import AUTO_ORDER, BACKEND_HOSTS, resolve_web_search_backend
from ppxai.engine.task_authorizer import web_search_egress_hosts
from ppxai.engine.tools.builtin import web, web_premium
from ppxai.engine.tools.network_policy import tool_targets

DDGS_HOSTS = {resolver._host_of(url) for url in BACKEND_HOSTS["ddgs"]}

FAKE = """
import json, os, sys, time
log, plan = sys.argv[1:3]
args = sys.argv[3:]
with open(log, "a") as fh:
    fh.write(json.dumps({"args": args, "env": dict(os.environ), "pid": os.getpid()}) + "\\n")
calls = sum(1 for _ in open(log))
steps = json.loads(plan)
step = steps[min(calls, len(steps)) - 1]
if step == "hang":
    time.sleep(60)
elif isinstance(step, str):
    print("progress"); print(step)
else:
    out = next(a.split("=", 1)[1] for a in args if a.startswith("--output="))
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(step, fh)
"""
GOOD = {"title": "Größe", "href": "https://e.org/a", "body": "text  with\nspaces"}


@pytest.fixture
def fake_ddgs(monkeypatch, tmp_path):
    script, log = tmp_path / "fake.py", tmp_path / "log"
    script.write_text(FAKE, encoding="utf-8")

    def use(*plan):
        monkeypatch.setattr(external_ddgs, "_program", lambda: [
            sys.executable, str(script), str(log), json.dumps(plan)])
        return lambda: [json.loads(line) for line in log.read_text().splitlines()]

    return use


def _search(query="q", n=3):
    return asyncio.run(ExternalDdgsBackend().search(query, n))


def test_results_become_numbered_sources(fake_ddgs):
    bad = [{"title": "x", "href": "/go/v1/abc", "body": ""}, {"href": "javascript:1"}, "junk"]
    calls = fake_ddgs([*bad, GOOD, {"href": "http://e.org/b"}])
    result = _search("--help")
    assert result.citations == ["https://e.org/a", "http://e.org/b"]
    assert result.titles == ["Größe", "http://e.org/b"]
    assert "Größe\ntext with spaces" in result.answer
    args = calls()[0]["args"]
    assert args[:2] == ["text", "--query=--help"]  # a query is never an option
    assert [a for a in args if a.startswith("--backend=")] == [
        f"--backend={e}" for e in external_ddgs.ENGINES]


def test_the_program_never_sees_api_keys(fake_ddgs, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "secret")
    monkeypatch.setenv("PPXAI_API_TOKEN", "secret")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy:1")
    calls = fake_ddgs([GOOD])
    _search()
    env = calls()[0]["env"]
    assert "secret" not in env.values()
    assert env["HTTPS_PROXY"] == "http://proxy:1" and "PATH" in env


def test_nothing_found_is_tried_twice(fake_ddgs):
    nothing = "DDGSException: DDGSException('No results found.')"
    calls = fake_ddgs(nothing, [GOOD])
    assert _search().citations == ["https://e.org/a"]
    assert len(calls()) == 2


def test_other_failures_are_reported_once(fake_ddgs):
    calls = fake_ddgs("error: No solution found")
    with pytest.raises(ExternalSearchError, match="No solution found"):
        _search()
    assert len(calls()) == 1


def _gone(pid):
    deadline = time.monotonic() + 10
    while pid_alive(pid) and time.monotonic() < deadline:
        time.sleep(0.05)
    return not pid_alive(pid)


def test_a_timeout_stops_the_program(fake_ddgs, monkeypatch):
    monkeypatch.setattr(external_ddgs, "TIMEOUT_S", 2.0)
    calls = fake_ddgs("hang")
    with pytest.raises(ExternalSearchError, match="no answer"):
        _search()
    assert _gone(calls()[0]["pid"])


def test_a_cancelled_search_stops_the_program(fake_ddgs, tmp_path):
    calls = fake_ddgs("hang")

    async def run():
        task = asyncio.create_task(ExternalDdgsBackend().search("q", 3))
        while not (tmp_path / "log").exists() or not (tmp_path / "log").read_text().endswith("\n"):
            await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(asyncio.wait_for(run(), 30))
    assert _gone(calls()[0]["pid"])


def test_ddgs_is_started_through_python_not_its_launcher_script(monkeypatch):
    # uv's launcher script calls `realpath`, which macOS 12 lacks on the short
    # PATH of an app started from Finder.
    monkeypatch.setattr(external_ddgs, "find_uvx", lambda: "/bin/uvx")
    command = external_ddgs._program()
    assert command[0] == "/bin/uvx" and "--no-build" in command
    assert command[-4:-1] == [f"ddgs=={external_ddgs.DDGS_VERSION}", "python", "-c"]


def test_uvx_is_found_without_path(monkeypatch, tmp_path):
    monkeypatch.setattr(process.shutil, "which", lambda name: None)
    monkeypatch.setattr(process.Path, "home", lambda: tmp_path)
    program = tmp_path / ".local" / "bin" / ("uvx.exe" if sys.platform == "win32" else "uvx")
    program.parent.mkdir(parents=True)
    program.write_text("")
    os.chmod(program, 0o755)
    assert process.find_uvx() == str(program)


# --- when it is used ---------------------------------------------------------


@pytest.fixture
def config(monkeypatch):
    cfg = {}
    monkeypatch.setattr("ppxai.config.get_tool_config",
                        lambda name: cfg if name == "web_search" else {})
    monkeypatch.setattr("ppxai.config.get_provider_config", lambda *a, **k: {})
    monkeypatch.setattr(resolver, "find_uvx", lambda: "/bin/uvx")
    for key in ("GEMINI_API_KEY", "PERPLEXITY_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    return cfg


def test_off_unless_the_config_names_it(config):
    assert "ddgs" not in AUTO_ORDER
    assert resolve_web_search_backend().candidates == ("duckduckgo",)
    assert not web_premium.uses_search_chain()
    for setting in ({"order": ["ddgs"]}, {"preferred": "ddgs"}):
        config.clear()
        config.update(setting)
        assert resolve_web_search_backend().candidates == ("ddgs", "duckduckgo")
        assert web_premium.uses_search_chain()


def test_without_uvx_it_is_skipped(config, monkeypatch):
    monkeypatch.setattr(resolver, "find_uvx", lambda: None)
    config["preferred"] = "ddgs"
    resolution = resolve_web_search_backend()
    assert resolution.candidates == ("duckduckgo",)
    assert any("uvx" in w for w in resolution.warnings)


@pytest.mark.parametrize("setting", [
    {"order": ["ddgs"]}, {"preferred": "ddgs"}, {"preferred": "ddgs", "strict": True}])
def test_a_task_gets_it_only_when_its_allowlist_names_every_host(config, setting):
    config.update(setting)
    # Never part of the hosts a run is granted by default.
    assert not (DDGS_HOSTS - {"html.duckduckgo.com"}) & set(web_search_egress_hosts())

    def resolve(hosts):
        return resolve_web_search_backend(egress_allows=lambda h: h in hosts)

    default = {"duckduckgo.com", "html.duckduckgo.com"}
    for hosts in (default, default | DDGS_HOSTS - {"pypi.org"}):
        resolution = resolve(hosts)
        assert "ddgs" not in resolution.candidates
        if setting.get("strict"):  # nothing else may be tried: denied, not replaced
            assert resolution.candidates == () == resolution.egress_hosts
            assert tool_targets("web_search", {}, egress_allows=lambda h: h in hosts) == []
        else:
            assert resolution.candidates == ("duckduckgo",)

    granted = resolve(default | DDGS_HOSTS)
    assert granted.candidates[0] == "ddgs"
    assert set(BACKEND_HOSTS["ddgs"]) <= set(granted.egress_hosts)


def test_the_tool_uses_it_and_says_so(config, fake_ddgs):
    config["order"] = ["ddgs"]
    fake_ddgs([GOOD])
    usage = []

    async def run():
        # As the chat loop does; it tracks every entry it finds there.
        usage.append(web_premium.begin_usage_capture())
        return await web_premium.web_search_premium("q")

    out = asyncio.run(run())
    assert usage == [[]]  # a free search records no cost entry
    assert out.startswith("[via ddgs]")
    assert "[1] Größe https://e.org/a" in out


# --- DuckDuckGo's own page ---------------------------------------------------


def _answer(monkeypatch, html):
    monkeypatch.setattr(web.urllib.request, "urlopen",
                        lambda *a, **k: io.BytesIO(html.encode()))
    return web._web_search_html_fallback("q")


def test_a_refused_search_is_an_error_not_an_empty_result(monkeypatch):
    out = _answer(monkeypatch, '<form action="//duckduckgo.com/anomaly.js">squares</form>')
    assert out.startswith("Error: DuckDuckGo refused")


def test_an_empty_result_page_is_still_no_results(monkeypatch):
    assert "No results found" in _answer(monkeypatch, "<html></html>")


def test_results_mentioning_an_anomaly_are_results(monkeypatch):
    out = _answer(monkeypatch, '<a class="result__a" href="https://e.org/">anomaly</a>')
    assert "https://e.org/" in out
