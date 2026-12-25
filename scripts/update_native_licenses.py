"""Refresh scripts/native_licenses/ from python-build-standalone's metadata.

uv's Python is a python-build-standalone build. Its "full" archives say which
libraries are linked into each extension module (python/PYTHON.json) and carry
their licence texts (python/licenses/); the archive uv installs has neither.
Run this whenever BUILD_PYTHON_VERSION in scripts/bootstrap.py changes:

1. From https://github.com/astral-sh/python-build-standalone/releases, unpack
   the ``pgo+lto-full`` archive of each platform in PLATFORMS into
   ``<dir>/<target triple>/``.
2. ``uv run python scripts/update_native_licenses.py <dir> <release tag>``

Texts from other projects (GCC, libyaml, libuv, BoringSSL, LGPL) are kept as
they are.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent / "native_licenses"

PLATFORMS = {
    "aarch64-apple-darwin": "macos-arm64",
    "x86_64-apple-darwin": "macos-x86_64",
    "x86_64-unknown-linux-gnu": "linux-x86_64",
}

# Link name in PYTHON.json -> library key in third_party_licenses.LIBRARIES.
LINKS = {
    "bz2": "bzip2",
    "crypto": "openssl",
    "edit": "libedit",
    "expat": "expat",
    "ffi": "libffi",
    "lzma": "liblzma",
    "mpdec": "mpdecimal",
    "ncursesw": "ncurses",
    "panelw": "ncurses",
    "sqlite3": "sqlite",
    "ssl": "openssl",
    "uuid": "libuuid",
    "z": "zlib",
    "zstd": "zstd",
}

# Left out on purpose, so that a binary that collects one fails to build:
# _dbm links Berkeley DB (Sleepycat, copyleft) on Linux; _tkinter pulls in
# Tcl/Tk and X11. ppxai uses neither.
LEFT_OUT = {"_dbm", "_tkinter"}

TEXTS = (
    "bzip2", "expat", "libedit", "libffi", "liblzma", "libuuid", "mpdecimal",
    "ncurses", "openssl-3", "sqlite", "zlib", "zlib-ng", "zstd",
)


def extension_libraries(python_json: dict) -> dict[str, list[str]]:
    """Extension module -> libraries the archive links into it (not the OS's)."""
    out: dict[str, list[str]] = {}
    for name, variants in python_json["build_info"]["extensions"].items():
        if name in LEFT_OUT:
            continue
        libs = set()
        for variant in variants:
            for link in variant.get("links", []):
                if link.get("path_static") or link.get("path_dynamic"):
                    if link["name"] not in LINKS:
                        raise SystemExit(f"{name} links {link['name']}: add it to LINKS")
                    libs.add(LINKS[link["name"]])
        out[name] = sorted(libs)
    return dict(sorted(out.items()))


def main(argv: list[str]) -> int:
    root, tag = Path(argv[0]), argv[1]
    table: dict = {"python": "", "python_build_standalone": tag, "extensions": {}}
    for triple, platform in PLATFORMS.items():
        data = json.loads((root / triple / "python" / "PYTHON.json").read_text(encoding="utf-8"))
        table["python"] = data["python_version"]
        table["extensions"][platform] = extension_libraries(data)
    for text in TEXTS:
        name = f"LICENSE.{text}.txt"
        shutil.copyfile(root / next(iter(PLATFORMS)) / "python" / "licenses" / name, HERE / name)
    (HERE / "interpreter.json").write_text(
        json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
