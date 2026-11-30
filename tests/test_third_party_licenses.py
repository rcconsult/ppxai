"""Every PyInstaller binary carries its third-party licence notices.

The binaries bundle CPython, the PyInstaller bootloader and every collected
Python distribution; MIT/BSD/Apache/PSF notices must travel with them.
``scripts/third_party_licenses.py`` writes the notice; these tests hold the
wiring in place (every spec calls it, CI publishes it, the release check
expects it) and check that the collector works on this interpreter, which is
how the CPython licence lookup is exercised on each CI platform's Python.
"""

from __future__ import annotations

import importlib.util
import os
import re
from importlib import metadata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "third_party_licenses.py"
SPECS = {
    "ppxai.spec": "ppxai",
    "ppxaide.spec": "ppxaide",
    "ppxai-server.spec": "ppxai-server",
    "ppxai-desktop.spec": "ppxai-desktop",
}


def _load():
    spec = importlib.util.spec_from_file_location("third_party_licenses", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tpl = _load()


@pytest.mark.parametrize("spec_file,binary", sorted(SPECS.items()))
def test_every_spec_bundles_the_notice_for_its_own_binary(spec_file, binary):
    text = (ROOT / spec_file).read_text(encoding="utf-8")
    assert "from third_party_licenses import bundle as _bundle_licences" in text
    exe_name = re.search(r"\nexe = EXE\(.*?\n\s+name='([^']+)'", text, re.S).group(1)
    assert exe_name == binary
    call = re.search(r"a\.datas \+= _bundle_licences\(\s*a, '([^']+)'", text)
    assert call, f"{spec_file} does not add the licence notice to a.datas"
    assert call.group(1) == binary
    # The notice must be added before PYZ/EXE consume a.datas.
    assert call.start() < text.index("pyz = PYZ(")


def test_the_collector_maps_files_to_their_distribution_and_skips_the_stdlib():
    httpx_init = metadata.distribution("httpx").locate_file("httpx/__init__.py")
    toc = [
        ("httpx", str(httpx_init), "PYMODULE"),
        ("json", os.__file__, "PYMODULE"),  # stdlib: covered by the CPython section
        ("ppxai", str(ROOT / "ppxai" / "__init__.py"), "PYMODULE"),  # our own code
        ("bogus", None, "DATA"),
    ]
    names = [d.metadata["Name"].lower() for d in tpl.distributions_for_toc(toc)]
    assert names == ["httpx"]


def test_the_notice_carries_cpython_and_the_distribution_licence_texts():
    text = tpl.render([metadata.distribution("httpx")], binary="ppxai-test")
    assert "PYTHON SOFTWARE FOUNDATION LICENSE" in text.upper()
    assert "PyInstaller bootloader" in text
    assert "httpx " in text
    # httpx's own licence text, not only its name.
    assert "Redistribution and use in source and binary forms" in text


def test_ci_publishes_every_notice_and_the_release_check_expects_the_zip():
    wf = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    assert wf.count("name: ${{ matrix.asset_name }}.licenses") == 4
    assert "${{ steps.licenses.outputs.path }}" in wf
    release = (ROOT / "scripts" / "release.py").read_text(encoding="utf-8")
    assert 'f"ppxai-{version}-third-party-licenses.zip"' in release
