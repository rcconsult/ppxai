"""Web app: a restored conversation is shown, out-of-stream events are
handled, chat code blocks are highlighted, the server badge's tooltip is true.

Found by tai's parity survey of ppxai/web (425e24f4):

1. After a startup restore or `/load` the chat stayed empty: nothing called
   `GET /sessions/current/messages`. Now a `sessionName` change (pushed by
   the restore's state_sync) renders that conversation's turns.
2. `processSseEvent` was called (command-dispatcher `_drainEvents`, the
   cwd-anchor 409) but never defined, so every event a command reply
   carried other than state_sync was dropped.
3. The badge said "Click to stop server" / "Click to retry", with no click.
4. Code blocks in answers were plain; only the file views used hljs.

The methods are taken from app.js's source and run under Node with stub
collaborators, so the test drives the code that ships.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[1] / "ppxai" / "web"
APP_JS = WEB / "app.js"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")


def _method(src: str, name: str) -> str:
    """A PpxaiApp method's source, from its signature to its closing brace."""
    m = re.search(rf"\n    (async )?{name}\([^)]*\) \{{\n.*?\n    \}}\n", src, re.DOTALL)
    assert m, f"PpxaiApp.{name} not found in app.js"
    return m.group(0).strip()


def _run(script: str) -> dict:
    out = subprocess.run(
        ["node", "-e", script], capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def _harness(body: str) -> dict:
    src = APP_JS.read_text(encoding="utf-8")
    set_match = re.search(r"PpxaiApp\.OUT_OF_STREAM_EVENTS = new Set\(\[.*?\]\);", src, re.DOTALL)
    assert set_match, "PpxaiApp.OUT_OF_STREAM_EVENTS not found"
    methods = "\n".join(_method(src, n) for n in ("processSseEvent", "showConversation"))
    return _run(f"""
class PpxaiApp {{
    constructor() {{
        this.log = [];
        this.state = {{ isStreaming: false }};
        this._scrollSpacer = {{ style: {{}} }};
        const container = {{ _html: 'old', prepend: () => {{}} }};
        Object.defineProperty(container, 'innerHTML', {{
            get() {{ return this._html; }}, set(v) {{ this._html = v; }} }});
        this.elements = {{ messagesContainer: container }};
    }}
    handleStreamEvent(ev, el, full) {{ this.log.push(['stream', ev.type, el, full]); return full; }}
    addMessage(role, text) {{ this.log.push(['msg', role, text]); }}
    showSystemMessage(text) {{ this.log.push(['sys', text]); }}
    {methods}
}}
{set_match.group(0)}
(async () => {{
{body}
}})().catch((e) => {{ console.error(e); process.exit(1); }});
""")


# ── 2: processSseEvent ────────────────────────────────────────────────────

def test_an_event_outside_a_stream_goes_through_the_stream_cases():
    r = _harness("""
    const app = new PpxaiApp();
    for (const type of ['status', 'error', 'warning', 'working_dir_changed', 'state_sync'])
        app.processSseEvent({ type, data: 'x' });
    console.log(JSON.stringify(app.log));
    """)
    assert [e[1] for e in r] == ["status", "error", "warning", "working_dir_changed", "state_sync"]
    assert all(e[0] == "stream" and e[2] is None for e in r)


def test_a_stream_only_event_is_skipped():
    r = _harness("""
    const app = new PpxaiApp();
    for (const type of ['stream_chunk', 'tool_call', 'display_file', 'nonsense'])
        app.processSseEvent({ type, data: 'x' });
    app.processSseEvent(null);
    console.log(JSON.stringify(app.log));
    """)
    assert r == []


# ── 1: showConversation ───────────────────────────────────────────────────

_TURNS = {
    "name": "s1",
    "messages": [
        {"role": "user", "text": "`nest.txt` what?", "attachments": [{"name": "nest.txt", "kind": "text"}]},
        {"role": "assistant", "text": "kiwi"},
    ],
}


def test_the_restored_turns_replace_the_chat():
    r = _harness(f"""
    const app = new PpxaiApp();
    app.apiClient = {{ getCurrentMessages: async () => ({json.dumps(_TURNS)}) }};
    await app.showConversation();
    console.log(JSON.stringify({{ log: app.log, html: app.elements.messagesContainer.innerHTML }}));
    """)
    assert r["html"] == ""
    assert r["log"] == [
        ["msg", "user", "`nest.txt` what?\n\n\U0001F4CE `nest.txt`"],
        ["msg", "assistant", "kiwi"],
        ["sys", "Conversation s1: 2 messages"],
    ]


def test_an_empty_conversation_leaves_the_chat_alone():
    r = _harness("""
    const app = new PpxaiApp();
    app.apiClient = { getCurrentMessages: async () => ({ name: 's2', messages: [] }) };
    await app.showConversation();
    console.log(JSON.stringify({ log: app.log, html: app.elements.messagesContainer.innerHTML }));
    """)
    assert r == {"log": [], "html": "old"}


def test_a_chat_that_started_meanwhile_is_not_wiped():
    r = _harness(f"""
    const app = new PpxaiApp();
    app.apiClient = {{ getCurrentMessages: async () => {{
        app.state.isStreaming = true; return {json.dumps(_TURNS)}; }} }};
    await app.showConversation();
    console.log(JSON.stringify({{ log: app.log, html: app.elements.messagesContainer.innerHTML }}));
    """)
    assert r == {"log": [], "html": "old"}


def test_only_the_latest_of_two_overlapping_renders_applies():
    r = _harness(f"""
    const app = new PpxaiApp();
    let release;
    const slow = new Promise((res) => {{ release = res; }});
    let calls = 0;
    app.apiClient = {{ getCurrentMessages: async () => {{
        calls++;
        if (calls === 1) {{ await slow; return {{ name: 'old', messages: [{{ role: 'user', text: 'stale' }}] }}; }}
        return {json.dumps(_TURNS)};
    }} }};
    const first = app.showConversation();
    await app.showConversation();
    release();
    await first;
    console.log(JSON.stringify(app.log.filter((e) => e[0] === 'sys')));
    """)
    assert r == [["sys", "Conversation s1: 2 messages"]]


def test_a_session_change_shows_the_conversation_and_restore_drains_its_events():
    src = APP_JS.read_text(encoding="utf-8")
    assert re.search(r"this\.state\.on\('sessionName',[^\n]*this\.showConversation\(\)", src)
    restore = _method(src, "restoreLastSession")
    assert "_drainEvents(data.events)" in restore
    api = (WEB / "shared" / "api-client.js").read_text(encoding="utf-8")
    assert "'/sessions/current/messages'" in api


# ── 3: the badge ──────────────────────────────────────────────────────────

def test_the_badge_tooltip_promises_no_click():
    body = _method(APP_JS.read_text(encoding="utf-8"), "updateServerStatus")
    titles = re.findall(r"badge\.title = '([^']*)'", body)
    assert titles, "no badge titles found"
    assert not any("click" in t.lower() for t in titles), titles


# ── 4: code blocks are highlighted ────────────────────────────────────────

def test_a_code_block_with_a_known_language_is_highlighted():
    src = APP_JS.read_text(encoding="utf-8")
    setup = _method(src, "setupMarkdown")
    libs = json.dumps([str(WEB / "lib" / "marked.min.js"), str(WEB / "lib" / "highlight.min.js")])
    # Outside the f-string: a backslash in an f-string expression needs 3.12+.
    setup_js = setup.replace("`", "\\`").replace("${", "\\${")
    r = _run(f"""
const fs = require('fs'), vm = require('vm');
const ctx = {{ window: {{}}, console }};
ctx.globalThis = ctx;
vm.createContext(ctx);
for (const f of {libs}) vm.runInContext(fs.readFileSync(f, 'utf8'), ctx);
vm.runInContext(`
    function escapeHtml(s) {{ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }}
    var marked = (typeof marked !== 'undefined') ? marked : window.marked;
    class App {{ {setup_js} }}
    new App().setupMarkdown();
    globalThis.out = JSON.stringify({{
        py: marked.parse('~~~python\\\\ndef f(): return 1\\\\n~~~'),
        none: marked.parse('~~~\\\\nplain <b>\\\\n~~~'),
        unknown: marked.parse('~~~nosuchlang\\\\nx\\\\n~~~'),
    }});
`, ctx);
console.log(ctx.out);
""")
    assert 'class="hljs language-python"' in r["py"]
    assert "hljs-keyword" in r["py"]
    assert "hljs" not in r["none"] and "&lt;b&gt;" in r["none"]
    assert "hljs" not in r["unknown"]
