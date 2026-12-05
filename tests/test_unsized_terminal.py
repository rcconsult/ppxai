"""ppxaide and ppxai start on a terminal that reports 0 rows and 0 columns.

textual-image (0.8.5) probes the terminal's cell size when
``textual_image.widget`` is imported and divides by the rows/columns
TIOCGWINSZ reports. A fresh pty reports 0x0, so the import raised
``ZeroDivisionError`` and ppxaide died at startup (seen on the macOS Intel
build run under ``script`` with no size). ``ppxai.tui.cell_size`` primes the
probe's cache with textual-image's own default first.

Each case runs a subprocess whose stdin and stdout are a fresh, unsized pty.
"""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

if sys.platform == "win32":
    pytest.skip("pty is POSIX only", allow_module_level=True)

import pty  # noqa: E402  (POSIX only; skipped above on Windows)

pytest.importorskip("textual_image")


def _run_on_unsized_pty(code: str) -> subprocess.CompletedProcess:
    master, slave = pty.openpty()
    try:
        return subprocess.run(
            [sys.executable, "-c", code], stdin=slave, stdout=slave,
            stderr=subprocess.PIPE, text=True, timeout=120)
    finally:
        os.close(slave)
        os.close(master)


def test_control_textual_image_alone_still_divides_by_zero():
    """Proves the harness reproduces the bug.

    If this starts passing, textual-image handles an unsized terminal itself:
    drop ppxai/tui/cell_size.py and its call in image_handlers.py.
    """
    r = _run_on_unsized_pty("import textual_image.widget")
    assert r.returncode != 0
    assert "ZeroDivisionError" in r.stderr


@pytest.mark.parametrize("module", ["ppxai.tui.main", "ppxai.rich.main"])
def test_the_tui_entry_modules_import(module):
    r = _run_on_unsized_pty(f"import {module}")
    assert r.returncode == 0, r.stderr[-2000:]


def test_the_probe_answers_with_textual_images_default():
    r = _run_on_unsized_pty(
        "import ppxai.tui.widgets.image_handlers as h\n"
        "from textual_image._terminal import get_cell_size\n"
        "assert h._IMAGEVIEW_AVAILABLE, 'images should stay available'\n"
        "print(tuple(get_cell_size()), file=__import__('sys').stderr)\n")
    assert r.returncode == 0, r.stderr[-2000:]
    assert r.stderr.strip().splitlines()[-1] == "(10, 20)"
