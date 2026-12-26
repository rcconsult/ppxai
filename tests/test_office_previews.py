"""Office previews and readers: old formats, hidden and formatted cells, big
decks, grouped shapes, and a server that stays responsive while rendering."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import threading
import time
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from ppxai.common import libreoffice
from ppxai.engine.tools.builtin import docx_tools, excel_tools, pptx_tools

pytest.importorskip("fastapi")
from fastapi import HTTPException  # noqa: E402

from ppxai.server.routes import file_serve, files  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
OLE = b"\xd0\xcf\x11\xe0 old binary format"

READERS = [
    ("old.doc", docx_tools.ReadDocxTool, {}),
    ("old.xls", excel_tools.ListExcelSheetsTool, {}),
    ("old.xls", excel_tools.ReadExcelSheetTool, {"sheet": "Data"}),
    ("old.ppt", pptx_tools.ListPptxSlidesTool, {}),
    ("old.ppt", pptx_tools.ReadPptxSlideTextTool, {"slide": 1}),
]


def _run(tool, folder, name, **kwargs):
    engine = SimpleNamespace(file_store=None, get_working_dir=lambda: str(folder))
    return asyncio.run(tool(engine).execute(path=name, **kwargs))


def _samples(folder):
    """A .docx, .xlsx and .pptx that each contain the word 'marker'."""
    with zipfile.ZipFile(folder / "m.docx", "w") as docx:
        docx.writestr("word/document.xml", (
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>marker</w:t></w:r></w:p></w:body></w:document>"))
    book = pytest.importorskip("openpyxl").Workbook()
    book.active.title = "Data"
    book.active.append(["marker"])
    book.save(folder / "m.xlsx")
    deck = pytest.importorskip("pptx").Presentation()
    deck.slides.add_slide(deck.slide_layouts[5]).shapes.title.text = "marker"
    deck.save(str(folder / "m.pptx"))


@pytest.fixture
def fake_soffice(tmp_path, monkeypatch):
    """A LibreOffice whose conversions yield the sample of the right format."""
    samples = tmp_path / "samples"
    samples.mkdir()
    _samples(samples)
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        ext = cmd[cmd.index("--convert-to") + 1].partition(":")[0]
        out = Path(cmd[cmd.index("--outdir") + 1])
        shutil.copyfile(samples / f"m.{ext}", out / f"{Path(cmd[-1]).stem}.{ext}")

    monkeypatch.setattr(libreoffice, "find_libreoffice", lambda: "/stub/soffice")
    monkeypatch.setattr(subprocess, "run", run)
    return calls


@pytest.mark.parametrize("name,tool,args", READERS)
def test_old_formats_are_read_through_libreoffice(tmp_path, fake_soffice, name, tool, args):
    (tmp_path / name).write_bytes(OLE)
    first = _run(tool, tmp_path, name, **args)
    assert "marker" in first and name in first and "converted" not in first
    assert _run(tool, tmp_path, name, **args) == first
    assert len(fake_soffice) == 1, "the second read must use the cached conversion"
    later = time.time() + 60
    os.utime(tmp_path / name, (later, later))
    _run(tool, tmp_path, name, **args)
    assert len(fake_soffice) == 2, "a changed file must be converted again"


@pytest.mark.parametrize("name,tool,args", READERS)
def test_old_formats_without_libreoffice_say_what_to_do(tmp_path, name, tool, args):
    (tmp_path / name).write_bytes(OLE)
    out = _run(tool, tmp_path, name, **args)
    assert out.startswith("Error: ") and "LibreOffice" in out
    assert f"save it as {name[3:]}x" in out


def test_a_failed_conversion_is_an_error(tmp_path, monkeypatch):
    (tmp_path / "old.doc").write_bytes(OLE)
    monkeypatch.setattr(libreoffice, "find_libreoffice", lambda: "/stub/soffice")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: None)
    assert "could not convert 'old.doc'" in _run(docx_tools.ReadDocxTool, tmp_path, "old.doc")


def test_conversions_run_one_at_a_time_in_our_own_profile(tmp_path, monkeypatch):
    running, overlaps, profiles = [], [], set()

    def run(cmd, **kwargs):
        overlaps.append(len(running))
        profiles.update(a for a in cmd if a.startswith("-env:UserInstallation=file:"))
        running.append(1)
        time.sleep(0.05)
        running.pop()

    monkeypatch.setattr(subprocess, "run", run)
    threads = [threading.Thread(target=libreoffice.run_conversion,
                                args=("soffice", tmp_path / "x.doc", "pdf", tmp_path))
               for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert overlaps == [0, 0, 0, 0]
    assert len(profiles) == 1


def test_conversions_do_not_contact_printers(tmp_path, monkeypatch):
    monkeypatch.setenv("PPXAI_TEST_MARKER", "kept")
    seen = {}
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kwargs: seen.update(kwargs["env"]))
    libreoffice.run_conversion("soffice", tmp_path / "x.doc", "pdf", tmp_path)
    assert seen["SAL_DISABLE_PRINTERLIST"] == seen["SAL_DISABLE_DEFAULTPRINTER"] == "1"
    assert seen["PPXAI_TEST_MARKER"] == "kept"  # added to our environment, not instead of it


def test_slides_are_ordered_by_number(tmp_path):
    for n in (1, 2, 10, 11, 99, 100, 101):
        (tmp_path / f"slide-{n:02d}.png").write_bytes(b"x")
    names = [p.stem for p in pptx_tools.render_pptx_slides(tmp_path / "gone.pptx", tmp_path)]
    assert names == [f"slide-{n:02d}" for n in (1, 2, 10, 11, 99, 100, 101)]


def test_two_decks_in_one_folder_do_not_share_rendered_slides(tmp_path, monkeypatch):
    seen = []

    def render(path, cache_dir):
        seen.append(cache_dir)
        return []

    monkeypatch.setattr(pptx_tools, "_libreoffice_available", lambda: True)
    monkeypatch.setattr(pptx_tools, "render_pptx_slides", render)
    for name in ("a.pptx", "b.pptx"):
        (tmp_path / name).write_bytes(b"PK")
        _run(pptx_tools.RenderPptxSlideTool, tmp_path, name)
    assert len(set(seen)) == 2
    assert not any(tmp_path in d.parents for d in seen), "never cache in the user's folder"


def test_text_in_groups_is_read(tmp_path):
    pptx = pytest.importorskip("pptx")
    box = (0, 0, 10**6, 10**6)
    prs = pptx.Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    slide.shapes.title.text = "Title"
    outer = slide.shapes.add_group_shape()
    outer.shapes.add_textbox(*box).text_frame.text = "outer text"
    outer.shapes.add_group_shape().shapes.add_textbox(*box).text_frame.text = "inner text"
    slide.shapes.add_textbox(*box).text_frame.text = "after"
    prs.save(str(tmp_path / "g.pptx"))
    text = pptx_tools.extract_pptx_slide_text(tmp_path / "g.pptx", 1)
    assert [line for line in text.splitlines()[2:] if line] == [
        "## Title", "outer text", "inner text", "after"]


def _preview(path, tmp_path, **kwargs):
    return files.render_office_preview(path, path.name, path.suffix, tmp_path / "cache", **kwargs)


@pytest.mark.parametrize("total", [True, False])
def test_word_preview_falls_back_to_text_when_no_pdf_appears(tmp_path, monkeypatch, total):
    _samples(tmp_path)

    def fail(*args):
        raise RuntimeError("LibreOffice produced no PDF output")

    monkeypatch.setattr(pptx_tools, "_libreoffice_available", lambda: True)
    monkeypatch.setattr(files, "convert_docx_to_pdf", fail)
    body = json.loads(_preview(tmp_path / "m.docx", tmp_path, total=total).body)
    assert (body["type"], body["content"]) == ("text_fallback", "marker")


@pytest.mark.parametrize("name", ["x.doc", "x.ppt"])
def test_the_old_format_notice_does_not_promise_the_model_can_read_it(tmp_path, name):
    (tmp_path / name).write_bytes(OLE)
    content = json.loads(_preview(tmp_path / name, tmp_path).body)["content"]
    assert "can't read" in content and "can still" not in content


@pytest.mark.parametrize("name", ["x.docx", "x.pptx"])
def test_text_with_an_office_name_is_refused(tmp_path, name):
    (tmp_path / name).write_text("just text")
    with pytest.raises(HTTPException) as err:
        _preview(tmp_path / name, tmp_path)
    assert err.value.status_code == 400


def test_a_protected_deck_is_explained(tmp_path):
    (tmp_path / "x.pptx").write_bytes(OLE)
    body = json.loads(_preview(tmp_path / "x.pptx", tmp_path, total=True).body)
    assert body["type"] == "text_fallback" and "password-protected" in body["content"]


@pytest.mark.parametrize("route", ["path", "file_id"])
def test_a_preview_does_not_block_other_requests(tmp_path, monkeypatch, route):
    deck = tmp_path / "d.pptx"
    deck.write_bytes(b"PK")
    release = threading.Event()

    def slow(*args, **kwargs):
        assert release.wait(10), "the event loop was blocked"
        return "rendered"

    monkeypatch.setattr(files, "render_office_preview", slow)
    monkeypatch.setattr(file_serve, "render_office_preview", slow)
    meta = SimpleNamespace(path=deck, name="d.pptx", media_type="")
    session = SimpleNamespace(engine=SimpleNamespace(
        file_store=SimpleNamespace(get_metadata=lambda _: meta),
        get_working_dir=lambda: str(tmp_path)))

    async def main():
        call = (files.preview_file_by_path(str(deck), 1, False, None, session)
                if route == "path" else file_serve.preview_file("id", 1, False, session))
        task = asyncio.create_task(call)
        await asyncio.sleep(0.05)
        release.set()  # only reached if the loop still runs
        return await task

    assert asyncio.run(main()) == "rendered"


VIEW = r"""
const fs = require('fs'), vm = require('vm'), web = process.argv[1];
const el = () => ({ children: [], className: '', innerHTML: '', textContent: '',
  appendChild(c) { this.children.push(c); }, addEventListener() {}, querySelectorAll: () => [],
  querySelector: () => null });
const ctx = { console, atob, TextDecoder, Uint8Array, Map, setTimeout, document: { createElement: el },
  BaseView: class {}, tables: [] };
ctx.window = ctx; vm.createContext(ctx);
ctx.XLSX = require(web + '/lib/xlsx.full.min.js');
const load = (f) => vm.runInContext(fs.readFileSync(web + f, 'utf8'), ctx);
load('/components/table-viewer.js'); load('/components/views/office-file-view.js');
vm.runInContext(`DataTableViewer.prototype.render = function () { tables.push(this); };
  this.show = (b64, csv) => { const c = document.createElement(), i = document.createElement();
    OfficeFileView.renderSheetJsInto(c, i, b64, csv, '1');
    const t = tables.at(-1), err = c.innerHTML; const rows = t && t.data.rows.map(r => [...r]);
    const sorted = t && t.data.headers.map((_, n) => { t.sortColumn = null; t.sortBy(n);
      return t.filteredRows.map(r => r[n]); });
    return { err, info: i.textContent, tabs: c.children[0].children.map(x => x.textContent), rows, sorted }; }`, ctx);
const b64 = fs.readFileSync(process.argv[2]).toString('base64');
console.log(JSON.stringify(ctx.show(b64, process.argv[2].endsWith('.csv'))));
"""


def _show_in_web(path):
    out = subprocess.run([NODE, "-e", VIEW, str(ROOT / "ppxai/web"), str(path)],
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@pytest.mark.skipif(NODE is None, reason="node not installed")
def test_web_shows_cells_as_excel_does_and_hides_hidden_sheets(tmp_path):
    from datetime import date
    book = pytest.importorskip("openpyxl").Workbook()
    sheet = book.active
    sheet.append(["when", "share", "sum"])
    for row in ((date(2026, 2, 1), 0.25, 1200), (date(2026, 1, 31), 0, 900)):
        sheet.append(row)
    for cells in sheet["B2:B3"]:
        cells[0].number_format = "0%"
    for cells in sheet["C2:C3"]:
        cells[0].number_format = "#,##0"
    book.create_sheet("Secret").sheet_state = "hidden"
    book.save(tmp_path / "s.xlsx")
    shown = _show_in_web(tmp_path / "s.xlsx")
    assert shown["rows"] == [["2026-02-01", "25%", "1,200"], ["2026-01-31", "0%", "900"]]
    assert shown["sorted"] == [["2026-01-31", "2026-02-01"], ["0%", "25%"], ["900", "1,200"]]
    assert shown["tabs"] == ["Sheet"] and shown["info"] == "1 sheet (+1 hidden) • 1 KB"


@pytest.mark.skipif(NODE is None, reason="node not installed")
def test_web_shows_csv_as_written(tmp_path):
    (tmp_path / "c.csv").write_text("d,id,n\n2026-02-01,00123,é\n2026-01-31,2,b\n", encoding="utf-8")
    shown = _show_in_web(tmp_path / "c.csv")
    assert shown["rows"] == [["2026-02-01", "00123", "é"], ["2026-01-31", "2", "b"]]
    assert shown["sorted"][0] == ["2026-01-31", "2026-02-01"]


@pytest.mark.libreoffice
@pytest.mark.parametrize("new,name,tool,args", [
    ("m.xlsx", "m.xls", excel_tools.ReadExcelSheetTool, {"sheet": "Data"}),
    ("m.pptx", "m.ppt", pptx_tools.ReadPptxSlideTextTool, {"slide": 1}),
])
def test_real_libreoffice_round_trip(tmp_path, new, name, tool, args):
    _samples(tmp_path)
    soffice = libreoffice.find_libreoffice()
    if soffice is None or not libreoffice.libreoffice_can_read(tmp_path):
        pytest.skip("no LibreOffice that can read the test folder")
    assert libreoffice.run_conversion(soffice, tmp_path / new, name[2:], tmp_path)
    assert "marker" in _run(tool, tmp_path, name, **args)
