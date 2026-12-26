"""Every PyInstaller binary carries its third-party licence notices.

The binaries bundle CPython, the PyInstaller bootloader and every collected
Python distribution; MIT/BSD/Apache/PSF notices must travel with them.
``scripts/third_party_licenses.py`` writes the notice; these tests hold the
wiring in place (every spec calls it, CI publishes it, the release check
expects it) and check that the collector works on this interpreter, which is
how the CPython licence lookup is exercised on each CI platform's Python.
"""

from __future__ import annotations

import fnmatch
import importlib.util
import json
import os
import re
import sys
import tomllib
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


@pytest.mark.parametrize("spec_file", sorted(SPECS))
def test_no_binary_ships_tkinter(spec_file):
    # Nothing imports it, but PyInstaller finds it through Pillow and others;
    # on Linux that adds Tcl/Tk and X11, which the notice does not cover.
    text = (ROOT / spec_file).read_text(encoding="utf-8")
    excludes = re.search(r"^    excludes=\[(.*?)^    \]", text, re.S | re.M).group(1)
    assert "'tkinter'" in excludes and "'_tkinter'" in excludes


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


def _native(binaries, extensions=None):
    return tpl.native_libraries(binaries, tpl.build_file_index(), extensions or {})


def _in_python(*parts):
    return os.path.join(sys.base_prefix, "lib", *parts)


def test_a_library_from_the_build_host_is_unaccounted_for():
    src = "/usr/local/opt/libyaml/lib/libyaml-0.2.dylib"
    found, unknown = _native([("libyaml-0.2.dylib", src, "BINARY")])
    assert not found
    assert unknown == [f"libyaml-0.2.dylib (from {src})"]


def test_an_unknown_file_beside_the_interpreter_is_unaccounted_for():
    toc = [
        ("libtcl9.0.dylib", _in_python("libtcl9.0.dylib"), "BINARY"),
        ("_dbm.so", _in_python("python3", "lib-dynload", "_dbm.so"), "EXTENSION"),
        ("libpython3.dylib", _in_python("libpython3.dylib"), "BINARY"),
    ]
    _, unknown = _native(toc, {"_ssl": ["openssl"]})
    assert [u.split(" ")[0] for u in unknown] == ["libtcl9.0.dylib", "_dbm.so"]


def test_interpreter_extensions_name_the_libraries_linked_into_them():
    toc = [
        ("_sqlite3.so", _in_python("python3", "lib-dynload", "_sqlite3.cpython-x.so"), "EXTENSION"),
        ("math.so", _in_python("python3", "lib-dynload", "math.cpython-x.so"), "EXTENSION"),
        ("alias.so", "elsewhere/target.so", "SYMLINK"),
    ]
    # "sys" is built into every interpreter, so its libraries always count.
    found, unknown = _native(toc, {"_sqlite3": ["sqlite"], "math": [], "sys": ["openssl"]})
    assert found == {"sqlite": {"Python runtime"}, "openssl": {"Python runtime"}}
    assert unknown == []


def test_wheel_files_are_covered_by_their_distribution():
    owned = str(metadata.distribution("httpx").locate_file("httpx/__init__.py"))
    assert _native([("x.so", owned, "BINARY")]) == ({}, [])


def test_linux_host_libraries_are_known_on_linux_only(monkeypatch):
    toc = [
        ("libstdc++.so.6", "/usr/lib/x86_64-linux-gnu/libstdc++.so.6", "BINARY"),
        ("libz.so.1", "/usr/lib/x86_64-linux-gnu/libz.so.1", "BINARY"),
    ]
    monkeypatch.setattr(tpl.sys, "platform", "linux")
    found, unknown = _native(toc)
    assert set(found) == {"gcc-runtime", "zlib"} and not unknown
    monkeypatch.setattr(tpl.sys, "platform", "darwin")
    found, unknown = _native(toc)
    assert not found and len(unknown) == 2


def test_windows_runtime_dlls_are_named(monkeypatch):
    monkeypatch.setattr(tpl.sys, "platform", "win32")
    beside = ["python315.dll", "python3.dll", "VCRUNTIME140.dll", "VCRUNTIME140_1.dll",
              "DLLs/libcrypto-3-x64.dll", "DLLs/libssl-3-x64.dll", "DLLs/libffi-8.dll",
              "DLLs/sqlite3.dll", "DLLs/_bz2.pyd"]
    toc = [(n, os.path.join(sys.base_prefix, *n.split("/")), "BINARY") for n in beside]
    # PyInstaller may take Microsoft's runtime from the build host as well.
    toc += [(n, f"/Windows/System32/{n}", "BINARY")
            for n in ("MSVCP140.dll", "ucrtbase.dll", "api-ms-win-crt-heap-l1-1-0.dll")]
    found, unknown = _native(toc, {"_bz2": ["bzip2"]})
    assert set(found) == {"bzip2", "libffi", "msvc-runtime", "openssl", "sqlite"}
    assert unknown == []


def test_other_windows_dlls_are_unaccounted_for(monkeypatch):
    monkeypatch.setattr(tpl.sys, "platform", "win32")
    toc = [
        ("tcl90.dll", os.path.join(sys.base_prefix, "DLLs", "tcl90.dll"), "BINARY"),
        ("sqlite3.dll", "/tools/sqlite3.dll", "BINARY"),  # not Python's own copy
    ]
    found, unknown = _native(toc)
    assert not found
    assert [u.split(" ")[0] for u in unknown] == ["tcl90.dll", "sqlite3.dll"]


def test_windows_builds_are_recognised_by_their_build_file(monkeypatch, tmp_path):
    table = {"python_build_standalone": "20261215"}
    monkeypatch.setattr(tpl.sys, "platform", "win32")
    monkeypatch.setattr(tpl.sys, "base_prefix", str(tmp_path))
    assert not tpl._standalone_build(table)  # python.org's installer has no such file
    (tmp_path / "BUILD").write_text("20261101\n", encoding="utf-8")
    assert not tpl._standalone_build(table)
    (tmp_path / "BUILD").write_text("20261215\n", encoding="utf-8")
    assert tpl._standalone_build(table)


def test_a_new_library_inside_a_windows_extension_stops_the_table_update():
    spec = importlib.util.spec_from_file_location(
        "update_native_licenses", ROOT / "scripts" / "update_native_licenses.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    extensions = {name: [{}] for name in mod.WINDOWS_STATIC}
    data = {"build_info": {"extensions": extensions}}
    table = {name: [] for name in extensions}
    mod.add_windows_static(data, table)
    assert table["_bz2"] == ["bzip2"]
    extensions["_new"] = [{"license_paths": ["licenses/LICENSE.new.txt"]}]
    with pytest.raises(SystemExit, match="WINDOWS_STATIC"):
        mod.add_windows_static(data, {**table, "_new": []})


@pytest.mark.parametrize("platform", ["darwin", "win32"])
def test_an_unaccounted_library_fails_the_build(platform, monkeypatch, tmp_path):
    class Analysis:
        pure = datas = []
        binaries = [("libmystery.dylib", "/opt/x/libmystery.dylib", "BINARY")]

    monkeypatch.setattr(tpl.sys, "platform", platform)
    monkeypatch.setattr(tpl, "interpreter_extensions", lambda: {})
    with pytest.raises(tpl.UnaccountedLibraryError, match="libmystery"):
        tpl.bundle(Analysis, "t", workdir=str(tmp_path / "w"), distdir=str(tmp_path / "d"))
    assert not (tmp_path / "d").exists()


def test_another_interpreter_is_refused(monkeypatch, tmp_path):
    monkeypatch.setattr(tpl.sysconfig, "get_config_var", lambda name: None)
    monkeypatch.setattr(tpl.sys, "base_prefix", str(tmp_path))  # Windows: no BUILD file
    with pytest.raises(tpl.UnaccountedLibraryError, match="must be built with uv's own Python"):
        tpl.interpreter_extensions()


def test_the_interpreter_table_describes_the_pinned_python():
    table = json.loads((ROOT / "scripts/native_licenses/interpreter.json").read_text(encoding="utf-8"))
    bootstrap = (ROOT / "scripts" / "bootstrap.py").read_text(encoding="utf-8")
    pinned = re.search(r'^BUILD_PYTHON_VERSION = "(.+)"$', bootstrap, re.M).group(1)
    assert table["python"] == pinned, "run scripts/update_native_licenses.py after moving the pin"
    assert set(table["extensions"]) == {
        "linux-x86_64", "macos-arm64", "macos-x86_64", "windows-x86_64",
    }
    for extensions in table["extensions"].values():
        assert "openssl" in extensions["_ssl"]
        assert "_dbm" not in extensions  # Berkeley DB is copyleft; never ship it
        assert {lib for libs in extensions.values() for lib in libs} <= set(tpl.LIBRARIES)


def test_every_library_has_its_licence_text_and_no_text_is_unused():
    listed = {name for _, _, files in tpl.LIBRARIES.values() for name in files}
    on_disk = {p.name for p in Path(tpl.NATIVE_DIR).glob("LICENSE.*")}
    assert listed == on_disk
    assert all((Path(tpl.NATIVE_DIR) / name).stat().st_size > 200 for name in listed)
    assert {lib for libs in tpl.WHEEL_LIBRARIES.values() for lib in libs} <= set(tpl.LIBRARIES)


def test_the_notice_names_native_libraries_with_their_text():
    dists = [metadata.distribution("pyyaml")]
    text = tpl.render(dists, binary="t", native={"openssl": {"Python runtime"}})
    assert "  - OpenSSL  [Apache-2.0]  in: Python runtime" in text
    assert "  - libyaml  [MIT]  in: PyYAML" in text
    assert "Ingy d\u00f6t Net" in text  # libyaml's own text


def test_the_notice_carries_the_texts_pillow_leaves_out():
    text = tpl.render([metadata.distribution("pillow")], binary="t")
    # The Windows wheel has zlib-ng's own text, but not the other two.
    ours = ["libaom", "raqm"] if sys.platform == "win32" else ["zlib-ng"]
    for library in ours:
        assert tpl._native_text(f"LICENSE.{library}.txt") in text


def test_rust_crate_texts_are_complete_and_match_the_lockfile():
    table = tpl.rust_table()
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))["package"]
    locked = {p["name"]: p["version"] for p in lock}
    for name, package in table["packages"].items():
        assert package["version"] == locked[name], "run scripts/update_rust_licenses.py"
        assert package["crates"]
        assert set(package["crates"]) <= set(table["crates"])
    for crate, info in table["crates"].items():
        assert info["texts"], f"{crate} has no licence text"
        assert set(info["texts"]) <= set(table["texts"])


def test_no_rust_licence_text_is_only_a_link_to_a_file():
    # plotters is published with "../LICENSE" as the whole licence file.
    table = tpl.rust_table()
    short = {key: text for key, text in table["texts"].items() if len(text) < 100}
    assert short == {}
    for text_id in table["crates"]["plotters 0.3.7"]["texts"]:
        assert "Permission is hereby granted" in table["texts"][text_id]


@pytest.mark.parametrize("name, label", [
    ("socksio", "MIT License"),  # its License field says UNKNOWN
    ("matplotlib-inline", "see the licence text below"),  # it declares nothing
])
def test_a_licence_label_says_what_is_known(name, label):
    assert tpl._declared_licence(metadata.distribution(name)) == label


def test_the_notice_carries_the_rust_crates_of_a_package():
    text = tpl.render([metadata.distribution("rpds-py")], binary="t")
    assert "  - Rust crates used by rpds-py" in text
    crate = tpl.rust_table()["packages"]["rpds-py"]["crates"][0]
    assert f"  - {crate}  [" in text
    assert "https://crates.io/crates/" in text
    assert "Rust crates used by" not in tpl.render([metadata.distribution("httpx")], binary="t")


def test_an_outdated_rust_table_is_refused():
    table = {"packages": {"rpds-py": {"version": "0.0.1", "crates": []}}}
    with pytest.raises(tpl.UnaccountedLibraryError, match="update_rust_licenses"):
        tpl.rust_packages([metadata.distribution("rpds-py")], table)


def test_a_rust_extension_without_crate_licences_is_found():
    dist = metadata.distribution("rpds-py")
    binaries = [
        (str(f), str(dist.locate_file(f)), "EXTENSION")
        for f in dist.files if str(f).endswith((".so", ".pyd"))
    ]
    index = tpl.build_file_index()
    assert tpl.unlisted_rust(binaries, index, {"packages": {}}) == ["rpds-py"]
    assert tpl.unlisted_rust(binaries, index, tpl.rust_table()) == []


@pytest.mark.parametrize("spec_file", sorted(SPECS))
def test_no_binary_ships_lxml(spec_file):
    text = (ROOT / spec_file).read_text(encoding="utf-8")
    excludes = re.search(r"^    excludes=\[(.*?)^    \]", text, re.S | re.M).group(1)
    for package in ("lxml", "pptx"):
        assert f"'{package}'" in excludes
        assert f"'{package}'" not in text.replace(excludes, "")


def test_a_build_that_collects_lxml_fails(monkeypatch, tmp_path):
    lxml = pytest.importorskip("lxml")

    class Analysis:
        pure = [("lxml", lxml.__file__, "PYMODULE")]
        binaries = datas = []

    monkeypatch.setattr(tpl, "interpreter_extensions", lambda: {})
    with pytest.raises(tpl.UnaccountedLibraryError, match="must not contain lxml"):
        tpl.bundle(Analysis, "t", workdir=str(tmp_path / "w"), distdir=str(tmp_path / "d"))


def test_the_web_notice_names_every_library_file_and_carries_each_text():
    lib = ROOT / "ppxai" / "web" / "lib"
    text = (lib / tpl.FILE_NAME).read_text(encoding="utf-8")
    patterns = [
        pattern.strip()
        for line in re.findall(r"^In: (.+)$", text, re.MULTILINE)
        for pattern in line.split(",")
    ]
    ours = {tpl.FILE_NAME, "hcl2-browser.js"}  # our own shim
    files = {p.relative_to(lib).as_posix() for p in lib.rglob("*") if p.is_file()} - ours
    unnamed = {f for f in files if not any(fnmatch.fnmatch(f, p) for p in patterns)}
    assert not unnamed, f"add to COMPONENTS in scripts/update_web_licenses.py: {unnamed}"
    unused = {p for p in patterns if not any(fnmatch.fnmatch(f, p) for f in files)}
    assert not unused, f"no such file any more: {unused}"
    # The versions the files themselves state.
    for name, banner in (("dompurify.min.js", r"DOMPurify (\S+)"),
                         ("js-yaml.min.js", r"js-yaml (\S+)"),
                         ("marked.min.js", r"marked v(\S+)")):
        found = re.search(banner, (lib / name).read_text(encoding="utf-8")[:300])
        assert found and f"{found[0].replace(' v', ' ')}\n" in text
    for phrase in ("Mozilla Public License, version 2.0", "Marijn Haverbeke", "The Go Authors",
                   "Cure53", "Squirrel Chat", "Ivan Sagalaev", "The xterm.js authors"):
        assert phrase in text


def test_only_a_binary_with_the_web_ui_carries_the_web_notice():
    assert "SheetJS" not in tpl.render([], binary="t")
    text = tpl.render([], binary="t", web=True)
    assert "SheetJS" in text and "Mozilla Public License, version 2.0" in text


def test_the_extension_notice_names_the_highlight_js_it_ships():
    media = ROOT / "vscode-extension" / "media" / "highlight.min.js"
    version = re.search(r'"(11\.\d+\.\d+)"', media.read_text(encoding="utf-8"))[1]
    notice = (ROOT / "vscode-extension" / "THIRD_PARTY_LICENSES.md").read_text(encoding="utf-8")
    assert f"**Version:** {version}" in notice


def test_licences_of_vendored_code_and_tree_sitters_unicode_headers_are_carried():
    pytest.importorskip("anthropic")
    text = tpl.render([metadata.distribution(n) for n in ("anthropic", "tree-sitter")], binary="t")
    assert "Karen Petrosyan" in text  # anthropic/_vendor/httpx_aiohttp
    assert "  - ICU (Unicode headers)  [ICU]  in: tree-sitter" in text
    assert "Unicode, Inc. All rights reserved" in text
