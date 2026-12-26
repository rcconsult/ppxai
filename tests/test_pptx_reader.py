"""`ppxai.common.pptx_reader` reads decks as python-pptx does.

python-pptx is the reference here and a test-only dependency: it needs lxml,
which contains LGPL libiconv and so stays out of the binaries.
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import pytest

from ppxai.common import pptx_reader
from ppxai.common.pptx_reader import PptxError, PptxFile
from ppxai.engine.tools.builtin.pptx_tools import extract_pptx_slide_text

pptx = pytest.importorskip("pptx")
from pptx.chart.data import CategoryChartData  # noqa: E402
from pptx.enum.chart import XL_CHART_TYPE  # noqa: E402
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE, MSO_SHAPE_TYPE  # noqa: E402
from pptx.util import Inches  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BOX = (Inches(1), Inches(1), Inches(3), Inches(1))
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360606060000000050001a5f64540"
    "0000000049454e44ae426082"
)


def _flat(shapes):
    """The shapes with each group replaced by its members, as the reader does."""
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _flat(shape.shapes)
        else:
            yield shape


def _reference(path):
    """Every slide as python-pptx sees it, in the reader's own terms."""
    def kind(shape):
        if shape.has_table:
            return "TABLE"
        if shape.has_chart:
            return "CHART"
        if hasattr(shape, "image") and shape.shape_type == 13:
            return "IMAGE"
        return "TEXT" if shape.has_text_frame else "OTHER"

    out = []
    for slide in pptx.Presentation(str(path)).slides:
        title = slide.shapes.title
        shapes = []
        for shape in _flat(slide.shapes):
            k = kind(shape)
            paragraphs = [(p.level, p.text) for p in shape.text_frame.paragraphs] if k == "TEXT" else []
            rows = [[c.text for c in r.cells] for r in shape.table.rows] if k == "TABLE" else []
            shapes.append((k, shape.name, paragraphs, rows))
        has_title = title is not None and title.has_text_frame
        out.append((title.text_frame.text.strip() if has_title else "", shapes))
    return out


def _read(path):
    with PptxFile(path) as deck:
        slides = [deck.slide(n) for n in range(1, len(deck) + 1)]
    return [(s.title, [(x.kind, x.name, x.paragraphs, x.rows) for x in s.shapes]) for s in slides]


@pytest.fixture
def deck(tmp_path):
    prs = pptx.Presentation()
    layouts = prs.slide_layouts

    first = prs.slides.add_slide(layouts[1])
    first.shapes.title.text = "Größe & <Plan>"
    body = first.placeholders[1].text_frame
    body.text = "top\vsoft break"
    for level in (1, 2):
        p = body.add_paragraph()
        p.level = level
        p.add_run().text = f"level {level} "
        p.add_run().text = "second run"
    body.add_paragraph()

    empty_title = prs.slides.add_slide(layouts[5])
    empty_title.shapes.add_textbox(*BOX).text_frame.text = "a\nb"
    group = empty_title.shapes.add_group_shape()
    group.shapes.add_textbox(*BOX).text_frame.text = "inside a group"
    empty_title.shapes.add_shape(MSO_SHAPE.OVAL, *BOX)
    empty_title.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, *BOX)

    mixed = prs.slides.add_slide(layouts[6])
    table = mixed.shapes.add_table(2, 2, *BOX).table
    table.cell(0, 0).text = "a|b"
    table.cell(0, 1).text = "two\nlines"
    table.cell(1, 0).merge(table.cell(1, 1))
    mixed.shapes.add_picture(io.BytesIO(PNG), *BOX[:2])
    data = CategoryChartData()
    data.categories = ["x"]
    data.add_series("s", (1,))
    mixed.shapes.add_chart(XL_CHART_TYPE.PIE, *BOX, data)

    placeholder_picture = prs.slides.add_slide(layouts[8])
    placeholder_picture.placeholders[1].insert_picture(io.BytesIO(PNG))
    prs.slides.add_slide(layouts[6])

    order = prs.slides._sldIdLst  # the last slide moves to the front
    order.insert(0, order[-1])
    path = tmp_path / "deck.pptx"
    prs.save(str(path))
    return path


def test_reads_what_python_pptx_reads(deck):
    ours = _read(deck)
    assert ours == _reference(deck)
    # The comparison is only worth something if the deck has all of this:
    assert [title for title, _ in ours] == ["", "Größe & <Plan>", "", "", ""]
    assert {shape[0] for _, shapes in ours for shape in shapes} == {
        "TEXT", "TABLE", "CHART", "IMAGE", "OTHER"}


def test_slide_text_keeps_its_markdown_shape(deck):
    assert extract_pptx_slide_text(deck, 2) == (
        "# deck.pptx — Slide 2 of 5\n\n## Größe & <Plan>\n\n"
        "top\vsoft break\n  - level 1 second run\n    - level 2 second run\n"
    )
    assert "| a\\|b | two\nlines |" in extract_pptx_slide_text(deck, 4)


def _rewrite(source, target, change):
    with zipfile.ZipFile(source) as old, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as new:
        for name in old.namelist():
            data = change(name, old.read(name))
            if data is not None:
                new.writestr(name, data)
    return target


@pytest.mark.parametrize("encoding", ["utf-8", "utf-16"])
def test_a_doctype_is_refused(deck, tmp_path, encoding):
    def change(name, data):
        if name != "ppt/slides/slide1.xml":
            return data
        body = re.sub(r"^<\?xml.*?\?>", "", data.decode()).strip()
        return (f'<?xml version="1.0" encoding="{encoding}"?>'
                f'<!DOCTYPE x [<!ENTITY a "aaaa">]>{body}').encode(encoding)

    bad = _rewrite(deck, tmp_path / "bad.pptx", change)
    with pytest.raises(PptxError, match="DOCTYPE"):
        _read(bad)


def test_unpacked_size_is_capped(deck, monkeypatch):
    monkeypatch.setattr(pptx_reader, "MAX_PART_BYTES", 100)
    with pytest.raises(PptxError, match="too much data"):
        PptxFile(deck)
    monkeypatch.setattr(pptx_reader, "MAX_PART_BYTES", 10**7)
    monkeypatch.setattr(pptx_reader, "MAX_TOTAL_BYTES", 10_000)
    with pytest.raises(PptxError, match="too much data"):
        _read(deck)


@pytest.mark.parametrize("part", ["_rels/.rels", "ppt/presentation.xml", "ppt/slides/slide1.xml"])
@pytest.mark.parametrize("damage", [None, b"<unclosed"])
def test_a_damaged_deck_is_a_clear_error(deck, tmp_path, part, damage):
    bad = _rewrite(deck, tmp_path / "bad.pptx", lambda n, d: damage if n == part else d)
    with pytest.raises(PptxError, match=re.escape(part)):
        _read(bad)
    assert extract_pptx_slide_text(bad, 2).startswith("Error opening 'bad.pptx': ")


def test_a_file_that_is_no_deck(tmp_path):
    path = tmp_path / "old.ppt"
    path.write_bytes(b"\xd0\xcf\x11\xe0 old binary format")
    with pytest.raises(PptxError, match="not a .pptx file"):
        PptxFile(path)


def test_ppxai_never_imports_python_pptx():
    pattern = re.compile(r"^\s*(?:from|import) (?:pptx|lxml)\b", re.M)
    offenders = [str(p.relative_to(ROOT)) for p in (ROOT / "ppxai").rglob("*.py")
                 if pattern.search(p.read_text(encoding="utf-8"))]
    assert not offenders, "use ppxai.common.pptx_reader; lxml can't ship in the binaries"
