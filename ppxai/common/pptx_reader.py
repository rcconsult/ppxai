"""Read the text of a .pptx with the standard library only.

A .pptx is a zip of XML parts. python-pptx reads it through lxml, whose wheels
contain LGPL libiconv, so the binaries can't ship it. This covers what the
PowerPoint tools and the preview need: slide order, titles, paragraphs, tables,
and the names of charts and pictures. tests/test_pptx_reader.py compares it
with python-pptx.

Decks are untrusted input: unpacked sizes are capped and XML with a DOCTYPE
(entity-expansion attacks) is refused.
"""

from __future__ import annotations

import posixpath
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

TEXT, TABLE, CHART, IMAGE, OTHER = "TEXT", "TABLE", "CHART", "IMAGE", "OTHER"

MAX_PART_BYTES = 32 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024

_SHAPE_TAGS = frozenset({"sp", "grpSp", "graphicFrame", "cxnSp", "pic", "contentPart"})


class PptxError(ValueError):
    """The file is not a readable .pptx."""


@dataclass
class Shape:
    kind: str
    name: str = ""
    is_title: bool = False
    #: (outline level, text) per paragraph; a soft line break is "\v".
    paragraphs: list[tuple[int, str]] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)


@dataclass
class Slide:
    shapes: list[Shape]

    @property
    def title(self) -> str:
        for shape in self.shapes:
            if shape.is_title:
                return "\n".join(text for _, text in shape.paragraphs).strip()
        return ""


class _LocalNames(ET.TreeBuilder):
    """Builds elements named without their namespace; refuses a DOCTYPE."""

    def start(self, tag, attrs):
        return super().start(tag.rpartition("}")[2], attrs)

    def end(self, tag):
        return super().end(tag.rpartition("}")[2])

    def doctype(self, name, pubid, system):
        raise PptxError("the file contains a DOCTYPE, which PowerPoint never writes")


class PptxFile:
    """An open deck: ``len(deck)`` slides, read one at a time with ``slide(n)``."""

    def __init__(self, path: Path | str) -> None:
        try:
            self._zip = zipfile.ZipFile(path)
        except zipfile.BadZipFile:
            raise PptxError(
                "not a .pptx file (old .ppt and password-protected files can't be read)"
            ) from None
        self._unpacked = 0
        try:
            self._slides = self._slide_parts()
        except BaseException:
            self._zip.close()
            raise

    def __enter__(self) -> PptxFile:
        return self

    def __exit__(self, *exc) -> None:
        self._zip.close()

    def __len__(self) -> int:
        return len(self._slides)

    def slide(self, number: int) -> Slide:
        """The 1-based ``number``th slide in presentation order."""
        tree = self._xml(self._slides[number - 1]).find("cSld/spTree")
        shapes = []
        titled = False
        for element, grouped in _elements(tree):
            shape = _shape(element)
            # The title is the first placeholder with index 0 (the default).
            if not titled and not grouped and _placeholder_index(element) == 0:
                shape.is_title = titled = True
            shapes.append(shape)
        return Slide(shapes)

    def _xml(self, part: str) -> ET.Element:
        try:
            with self._zip.open(part) as fh:
                data = fh.read(MAX_PART_BYTES + 1)
        except KeyError:
            raise PptxError(f"{part} is missing from the file") from None
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError) as exc:
            raise PptxError(f"cannot unpack {part}: {exc}") from None
        self._unpacked += len(data)
        if len(data) > MAX_PART_BYTES or self._unpacked > MAX_TOTAL_BYTES:
            raise PptxError("the file unpacks to too much data")
        parser = ET.XMLParser(target=_LocalNames())
        try:
            parser.feed(data)
            return parser.close()
        except ET.ParseError as exc:
            raise PptxError(f"{part} is not valid XML: {exc}") from None

    def _relationships(self, part: str) -> dict[str, tuple[str, str]]:
        """Relationship id -> (last segment of its type, target part)."""
        folder, name = posixpath.split(part)
        rels = self._xml(posixpath.join(folder, "_rels", f"{name}.rels"))
        return {
            r.get("Id", ""): (
                r.get("Type", "").rpartition("/")[2],
                posixpath.normpath(posixpath.join("/", folder, r.get("Target", ""))).lstrip("/"),
            )
            for r in rels
            if r.get("TargetMode") != "External"
        }

    def _slide_parts(self) -> list[str]:
        main = next(
            (target for kind, target in self._relationships("").values()
             if kind == "officeDocument"), None)
        if main is None:
            raise PptxError("the file names no presentation")
        root = self._xml(main)
        if root.tag != "presentation":
            raise PptxError("the file is not a PowerPoint presentation")
        relationships = self._relationships(main)
        parts = []
        for entry in root.iterfind("sldIdLst/sldId"):
            rel_id = next((v for k, v in entry.attrib.items() if k.endswith("}id")), "")
            if rel_id not in relationships:
                raise PptxError(f"slide {len(parts) + 1} points at nothing")
            parts.append(relationships[rel_id][1])
        return parts


def _elements(tree: ET.Element | None) -> Iterator[tuple[ET.Element, bool]]:
    """The slide's shapes in order, each group replaced by its members.
    The flag says whether the shape sits in a group."""
    # A stack, not recursion: the nesting depth comes from the file.
    stack = [(e, False) for e in reversed(tree if tree is not None else ())]
    while stack:
        element, grouped = stack.pop()
        if element.tag == "grpSp":
            stack.extend((e, True) for e in reversed(element))
        elif element.tag in _SHAPE_TAGS:
            yield element, grouped


def _placeholder_index(element: ET.Element) -> int | None:
    ph = element.find("*/nvPr/ph")
    if ph is None:
        return None
    idx = ph.get("idx", "0")
    return int(idx) if idx.isdigit() else None


def _paragraphs(body: ET.Element | None) -> list[tuple[int, str]]:
    out = []
    for p in body.iterfind("p") if body is not None else ():
        text = "".join(
            "\v" if child.tag == "br" else child.findtext("t") or ""
            for child in p if child.tag in ("r", "br", "fld")
        )
        properties = p.find("pPr")
        level = "0" if properties is None else properties.get("lvl", "0")
        out.append((int(level) if level.isdigit() else 0, text))
    return out


def _shape(element: ET.Element) -> Shape:
    properties = element.find("*/cNvPr")
    name = "" if properties is None else properties.get("name", "")
    if element.tag == "sp":
        return Shape(TEXT, name, paragraphs=_paragraphs(element.find("txBody")))
    if element.tag == "graphicFrame":
        table = element.find("graphic/graphicData/tbl")
        if table is not None:
            return Shape(TABLE, name, rows=[
                ["\n".join(text for _, text in _paragraphs(cell.find("txBody")))
                 for cell in row.iterfind("tc")]
                for row in table.iterfind("tr")
            ])
        if element.find("graphic/graphicData/chart") is not None:
            return Shape(CHART, name)
    # A picture in a placeholder and a video's poster frame are not listed.
    if (element.tag == "pic" and element.find("*/nvPr/ph") is None
            and element.find("nvPicPr/nvPr/videoFile") is None):
        return Shape(IMAGE, name)
    return Shape(OTHER, name)
