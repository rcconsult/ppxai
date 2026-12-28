"""/preview must show the page even when the file is already open as code.

Seen live 2026-12-28 on coder: the model opened `weather.html` with
`display_file`, which shows HTML as code. `/preview weather.html` then
succeeded on the server, but the web client pushed its preview pane under
the file's own path. RightPanelFrame keeps one view per path, so it
re-focused the code view, and the browser never requested `/preview/...`.

These tests run the REAL `PpxaiApp.prototype.openHtmlPreview` /
`closeHtmlPreview` / `_saveRpfStack` from `ppxai/web/app.js` against the
REAL `RightPanelFrame`, under Node with a few DOM stubs. Skips where Node
is not on PATH.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

NODE = shutil.which("node")
WEB = Path(__file__).resolve().parents[1] / "ppxai" / "web"

pytestmark = pytest.mark.skipif(NODE is None, reason="node not on PATH")

_HARNESS = r"""
const vm = require('vm');
const fs = require('fs');
const path = require('path');
const WEB = %(web)s;

function el() {
  const e = {
    _html: '', srcSets: 0, _iframe: null,
    classList: { add() {}, remove() {}, contains() { return false; } },
    querySelector(sel) {
      if (sel.includes('iframe') && e._html.includes('<iframe')) {
        if (!e._iframe) {
          let src = (e._html.match(/<iframe src="([^"]*)"/) || [])[1] || '';
          e._iframe = { get src() { return src; }, set src(v) { e.srcSets++; src = v; } };
        }
        return e._iframe;
      }
      if (sel === '.rpf-served-preview') return { addEventListener() {} };
      return null;
    },
  };
  Object.defineProperty(e, 'innerHTML', {
    get() { return e._html; },
    set(v) { e._html = v; e._iframe = null; },
  });
  return e;
}

const stored = {};
const ctx = {
  console, URL, encodeURIComponent, setTimeout, clearTimeout,
  document: { addEventListener() {}, getElementById() { return null; }, querySelector() { return null; } },
  sessionStorage: { setItem(k, v) { stored[k] = v; }, getItem(k) { return stored[k] ?? null; } },
  confirm() { return true; },
};
ctx.window = ctx;
ctx.globalThis = ctx;
vm.createContext(ctx);
for (const f of ['components/views/base-view.js', 'components/right-panel-frame.js', 'app.js']) {
  vm.runInContext(fs.readFileSync(path.join(WEB, f), 'utf8'), ctx, { filename: f });
}
// Views _saveRpfStack type-checks against; only their names matter here.
vm.runInContext(`
  for (const n of ['SshLauncherView', 'MarkdownFileView', 'DataFileView',
                   'ImageFileView', 'PdfFileView', 'OfficeFileView']) {
    globalThis[n] = class {};
  }
`, ctx);

const out = vm.runInContext(`(async () => {
  const FILE = '/workspace/weather/weather.html';
  const container = (${el.toString()})();
  const viewport = (${el.toString()})();
  const frame = new RightPanelFrame(container, {});
  frame._viewportEl = viewport;

  const app = Object.create(PpxaiApp.prototype);
  Object.assign(app, {
    rightPanelFrame: frame,
    elements: { resizeHandle: { classList: { remove() {}, add() {} } } },
    state: { workingDir: '/workspace', rpfPersist: true },
    serverUrl: 'http://srv',
    sessionId: 'sid',
    apiClient: {
      stopPreviewServe: () => Promise.resolve(),
      stopPreviewProxy: () => Promise.resolve(),
    },
    showSystemMessage() {},
  });

  // display_file opened the HTML as code, under its absolute path.
  const code = new AttachmentView('weather.html', FILE, 'x', (c) => { c.innerHTML = '<pre>code</pre>'; });
  frame.push(code);

  const r = {};
  app.openHtmlPreview(FILE);
  r.afterPreview = {
    stack: frame.stackSize,
    activePath: frame.activeView.getPath(),
    html: viewport.innerHTML,
  };

  // Running /preview again re-focuses the same pane and refreshes it.
  const setsBefore = viewport.srcSets;
  app.openHtmlPreview(FILE);
  await Promise.resolve();
  r.again = { stack: frame.stackSize, srcSets: viewport.srcSets - setsBefore };

  // A --serve preview of the same file is a pane of its own.
  app.openHtmlPreview(FILE, 'http://127.0.0.1:8000');
  r.served = { stack: frame.stackSize, activePath: frame.activeView.getPath() };

  // Only previews are saved for restore, never as code views.
  app._saveRpfStack();
  r.saved = JSON.parse(sessionStorage.getItem('ppxai-rpf-stack-sid') || '[]');

  // Closing the preview must not close whatever else is on top.
  frame.push(code);  // the user went back to the code view
  app.closeHtmlPreview();
  await Promise.resolve();
  r.closeWithCodeOnTop = { stack: frame.stackSize, activePath: frame.activeView.getPath() };

  app.openHtmlPreview(FILE);  // the static preview is on top again
  app.closeHtmlPreview();
  await new Promise((res) => setTimeout(res, 0));
  r.closeWithPreviewOnTop = { stack: frame.stackSize, activePath: frame.activeView.getPath() };
  return r;
})()`, ctx);

out.then((r) => console.log(JSON.stringify(r)), (e) => { console.error(e && e.stack || e); process.exit(1); });
"""

FILE = "/workspace/weather/weather.html"


@pytest.fixture(scope="module")
def run() -> dict:
    proc = subprocess.run(
        [NODE, "-e", _HARNESS % {"web": json.dumps(str(WEB))}],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


class TestPreviewPaneWithTheFileOpenAsCode:

    def test_preview_gets_its_own_pane(self, run):
        after = run["afterPreview"]
        assert after["stack"] == 2, (
            "the preview re-focused the code view of the same file instead of "
            "opening a pane: its stack path must differ from the file's path"
        )
        assert after["activePath"] == "preview://static/" + FILE.lstrip("/")

    def test_the_pane_loads_the_page(self, run):
        assert '<iframe src="http://srv/preview/weather/weather.html?session=sid"' in (
            run["afterPreview"]["html"]
        )

    def test_running_preview_again_refreshes_the_same_pane(self, run):
        assert run["again"] == {"stack": 2, "srcSets": 1}

    def test_a_served_preview_is_a_separate_pane(self, run):
        assert run["served"] == {
            "stack": 3,
            "activePath": "preview://serve/" + FILE.lstrip("/"),
        }

    def test_previews_are_not_saved_as_files(self, run):
        assert run["saved"] == [{"path": FILE, "viewType": "code"}]

    def test_closing_the_preview_leaves_another_top_view_open(self, run):
        assert run["closeWithCodeOnTop"] == {"stack": 3, "activePath": FILE}

    def test_closing_the_preview_closes_it_when_it_is_on_top(self, run):
        assert run["closeWithPreviewOnTop"]["stack"] == 2
        assert run["closeWithPreviewOnTop"]["activePath"] == FILE
