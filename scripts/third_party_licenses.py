"""Third-party licence notices for the PyInstaller binaries.

A ppxai binary is a one-file PyInstaller build. It carries the CPython
runtime, the PyInstaller bootloader, and every Python distribution the
analysis collected. Most of those licences (MIT, BSD, Apache-2.0, PSF) require
their notice to travel with the binary, so each spec calls ``bundle()`` after
its ``Analysis``. ``bundle()`` does two things:

* It works out which distributions the binary actually contains. It maps every
  collected file (module, extension, data file) back to the installed
  distribution whose RECORD lists it, so the list is exact for that binary on
  that platform: a superset would name packages that aren't there, and a
  guessed subset would miss some.
* It writes ``THIRD-PARTY-LICENSES.txt``. One copy goes inside the binary (at
  the bundle root) and one goes next to it as
  ``dist/<name>.THIRD-PARTY-LICENSES.txt``. The release workflow publishes the
  sidecars as one zip.

Libraries that belong to no distribution are handled too: those linked into the
Python runtime (OpenSSL, SQLite, ...), those a wheel contains but does not name,
and system libraries PyInstaller copies from the build host. Their texts are in
``scripts/native_licenses/``.

Rust extensions contain crates whose licence texts their wheels leave out;
``rust.json`` there holds them (``scripts/update_rust_licenses.py`` writes it).
That list comes from each package's Cargo.lock, so it may name crates that are
not compiled in on this platform; the notice says so.

The build fails if a native file cannot be accounted for: add it to the tables
below with its licence text, or keep it out of the binary.

The build also fails if the CPython licence cannot be found. A missing licence file
for a Python distribution only warns, and the notice falls back to the licence
named in that distribution's metadata.

CLI (for checking a notice without building a binary)::

    uv run python scripts/third_party_licenses.py httpx rich
"""

from __future__ import annotations

import glob
import json
import os
import platform
import re
import sys
import sysconfig
from importlib import metadata

FILE_NAME = "THIRD-PARTY-LICENSES.txt"

# Licence-ish files a wheel may ship outside a PEP 639 ``licenses/`` folder.
_LICENCE_STEMS = ("LICENSE", "LICENCE", "COPYING", "NOTICE", "AUTHORS")

_RULE = "=" * 78

# The web UI's own notice (scripts/update_web_licenses.py writes it).
WEB_NOTICE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "ppxai", "web", "lib", FILE_NAME,
)

NATIVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "native_licenses")

# Library key -> (name in the notice, licence, text files in NATIVE_DIR).
LIBRARIES = {
    "bzip2": ("bzip2", "bzip2-1.0.6", ["LICENSE.bzip2.txt"]),
    "expat": ("Expat", "MIT", ["LICENSE.expat.txt"]),
    "gcc-runtime": (
        "GCC runtime libraries (libstdc++, libgcc_s)",
        "GPL-3.0-or-later WITH GCC-exception-3.1",
        ["LICENSE.gcc-runtime-exception.txt", "LICENSE.gpl-3.0.txt"],
    ),
    "icu": ("ICU (Unicode headers)", "ICU", ["LICENSE.icu.txt"]),
    "libaom": ("libaom", "BSD-2-Clause", ["LICENSE.libaom.txt"]),
    "libedit": ("libedit", "BSD-3-Clause", ["LICENSE.libedit.txt"]),
    "libffi": ("libffi", "MIT", ["LICENSE.libffi.txt"]),
    "liblzma": ("liblzma (XZ Utils)", "0BSD", ["LICENSE.liblzma.txt"]),
    "libuuid": ("libuuid", "BSD-3-Clause", ["LICENSE.libuuid.txt"]),
    "libuv": ("libuv", "MIT", ["LICENSE.libuv.txt"]),
    "libyaml": ("libyaml", "MIT", ["LICENSE.libyaml.txt"]),
    "mpdecimal": ("mpdecimal", "BSD-2-Clause", ["LICENSE.mpdecimal.txt"]),
    "msvc-runtime": (
        "Microsoft Visual C++ and Universal C runtime",
        "Microsoft Distributable Code",
        ["LICENSE.msvc-runtime.txt"],
    ),
    "ncurses": ("ncurses", "X11", ["LICENSE.ncurses.txt"]),
    "openssl": ("OpenSSL", "Apache-2.0", ["LICENSE.openssl-3.txt"]),
    "raqm": ("Raqm", "MIT", ["LICENSE.raqm.txt"]),
    "sqlite": ("SQLite", "public domain", ["LICENSE.sqlite.txt"]),
    "zlib": ("zlib", "Zlib", ["LICENSE.zlib.txt", "LICENSE.zlib-ng.txt"]),
    "zstd": ("Zstandard", "BSD-3-Clause", ["LICENSE.zstd.txt"]),
}

# Libraries compiled into a wheel whose own licence files leave the text out.
WHEEL_LIBRARIES = {
    "cffi": [] if sys.platform == "darwin" else ["libffi"],  # macOS: the system's
    "cryptography": ["openssl"],
    # Pillow's Windows wheel leaves out libaom and Raqm; the others have
    # zlib's licence, but not zlib-ng's own notice.
    "pillow": ["libaom", "raqm"] if sys.platform == "win32" else ["zlib"],
    "pyyaml": ["libyaml"],
    "tree-sitter": ["icu"],
    "uvloop": ["libuv"],
}

# Packages no binary may contain, with the reason.
FORBIDDEN = {
    "lxml": "its wheels contain GNU libiconv (LGPL-2.1), whose relinking terms a "
    "one-file binary can't easily meet",
}

# Shared libraries that ship beside the interpreter, and the ones PyInstaller
# copies from a build host. Nothing may come from a macOS build host. Names are
# matched in lower case. Tcl/Tk's DLLs are left out on purpose (see tkinter in
# the specs).
_INTERPRETER_LIBS = (
    (r"lib(ncursesw|panelw)\.so", "ncurses"),
    (r"lib(crypto|ssl)-3(-x64)?\.dll$", "openssl"),
    (r"libffi-8\.dll$", "libffi"),
    (r"sqlite3\.dll$", "sqlite"),
)
_LINUX_HOST_LIBS = (
    (r"lib(stdc\+\+|gcc_s)\.so", "gcc-runtime"),
    (r"libz\.so", "zlib"),
)
# PyInstaller takes these from any folder on PATH (on GitHub, from a Java install).
_WINDOWS_HOST_LIBS = (
    (
        r"(vcruntime140(_1)?|msvcp140(_\w+)?|concrt140|vccorlib140|ucrtbase"
        r"|api-ms-win-(core|crt)-[\w-]+)\.dll$",
        "msvc-runtime",
    ),
)
_HOST_LIBS = {"linux": _LINUX_HOST_LIBS, "win32": _WINDOWS_HOST_LIBS}
# The interpreter itself, covered by CPython's own section.
_PYTHON_LIBRARY = re.compile(r"libpython|python3\d*\.dll$")


class UnaccountedLibraryError(RuntimeError):
    """The binary would ship native code whose licence is unknown."""


def _norm(path: str) -> str:
    return os.path.normcase(os.path.realpath(path))


def _dist_name(dist: metadata.Distribution) -> str:
    return dist.metadata["Name"] or "?"


def build_file_index() -> dict[str, metadata.Distribution]:
    """Map every installed file (normalised absolute path) to its distribution."""
    index: dict[str, metadata.Distribution] = {}
    for dist in metadata.distributions():
        for f in dist.files or ():
            index.setdefault(_norm(str(dist.locate_file(f))), dist)
    return index


def distributions_for_toc(toc_entries, index=None) -> list[metadata.Distribution]:
    """Distributions owning the source files of PyInstaller TOC entries.

    Each entry is ``(dest_name, src_path, typecode)``. Entries whose source is
    not a distribution file (stdlib modules, the interpreter DLL, ppxai's own
    tree) are skipped; CPython is covered by its own section.
    """
    index = build_file_index() if index is None else index
    found: dict[str, metadata.Distribution] = {}
    for entry in toc_entries:
        src = entry[1] if len(entry) > 1 else None
        if not src or not isinstance(src, str):
            continue
        dist = index.get(_norm(src))
        if dist is None:
            continue
        name = _dist_name(dist)
        if name.lower() == "ppxai":
            continue
        found.setdefault(name.lower(), dist)
    return [found[k] for k in sorted(found)]


def _platform_key() -> str:
    machine = {"amd64": "x86_64", "aarch64": "arm64"}.get(
        platform.machine().lower(), platform.machine().lower()
    )
    system = {"darwin": "macos", "win32": "windows"}.get(sys.platform, "linux")
    return f"{system}-{machine}"


def _standalone_build(table: dict) -> bool:
    """Whether the running Python is a python-build-standalone build.

    Windows builds don't set the config variable, but the installed folder has
    a BUILD file naming the release, which python.org's installer has not.
    """
    if sys.platform != "win32":
        return bool(sysconfig.get_config_var("PYTHON_BUILD_STANDALONE"))
    try:
        with open(os.path.join(sys.base_prefix, "BUILD"), encoding="utf-8") as fh:
            return fh.read().strip() == table["python_build_standalone"]
    except FileNotFoundError:
        return False


def interpreter_extensions() -> dict[str, list[str]]:
    """Extension module -> libraries linked into it, for the running Python.

    The table describes one exact python-build-standalone build, so any other
    interpreter is refused rather than described wrongly.
    """
    with open(os.path.join(NATIVE_DIR, "interpreter.json"), encoding="utf-8") as fh:
        table = json.load(fh)
    running = platform.python_version()
    if running != table["python"] or not _standalone_build(table):
        raise UnaccountedLibraryError(
            f"binaries must be built with uv's own Python {table['python']}; this is "
            f"{running} from {sys.base_prefix}. Run: uv sync --frozen --all-extras "
            f"--managed-python --python {table['python']} (after moving the pin, run "
            "scripts/update_native_licenses.py)"
        )
    try:
        return table["extensions"][_platform_key()]
    except KeyError:
        raise UnaccountedLibraryError(
            f"scripts/native_licenses/interpreter.json has no table for {_platform_key()}"
        ) from None


def _match(name: str, patterns) -> str | None:
    return next((lib for pattern, lib in patterns if re.match(pattern, name)), None)


def native_libraries(binaries, index, extensions) -> tuple[dict[str, set[str]], list[str]]:
    """(library key -> where it comes from, native files nothing accounts for).

    ``binaries`` are PyInstaller TOC entries; files owned by a distribution are
    covered by that distribution's licence (and WHEEL_LIBRARIES).
    """
    found: dict[str, set[str]] = {}
    unknown: list[str] = []

    def add(lib: str, where: str) -> None:
        found.setdefault(lib, set()).add(where)

    for module in sys.builtin_module_names:
        for lib in extensions.get(module, ()):
            add(lib, "Python runtime")
    base = _norm(sys.base_prefix) + os.sep
    for entry in binaries:
        dest, src = entry[0], entry[1]
        if len(entry) > 2 and entry[2] == "SYMLINK":  # its target has its own entry
            continue
        if _norm(src) in index:
            continue
        name = os.path.basename(src)
        lib = _match(name.lower(), _HOST_LIBS.get(sys.platform, ()))
        if lib is None and _norm(src).startswith(base):
            if _PYTHON_LIBRARY.match(name.lower()):
                continue
            module = name.split(".", 1)[0]
            if module in extensions:
                for lib in extensions[module]:
                    add(lib, "Python runtime")
                continue
            lib = _match(name.lower(), _INTERPRETER_LIBS)
        if lib:
            add(lib, name)
        else:
            unknown.append(f"{dest} (from {src})")
    return found, unknown


def rust_table() -> dict:
    """Rust packages, their crates and the crates' licence texts."""
    with open(os.path.join(NATIVE_DIR, "rust.json"), encoding="utf-8") as fh:
        return json.load(fh)


def rust_packages(dists, table) -> list[str]:
    """Names in ``table`` that ``dists`` contain; refuses an outdated table."""
    found = []
    for dist in dists:
        name = _dist_name(dist).lower().replace("_", "-")
        known = table["packages"].get(name)
        if known is None:
            continue
        if known["version"] != dist.version:
            raise UnaccountedLibraryError(
                f"scripts/native_licenses/rust.json describes {name} {known['version']}, "
                f"not {dist.version}. Run scripts/update_rust_licenses.py"
            )
        found.append(name)
    return sorted(found)


def unlisted_rust(binaries, index, table) -> list[str]:
    """Distributions with a compiled Rust extension that ``table`` lacks."""
    missing = set()
    for entry in binaries:
        dist = index.get(_norm(entry[1]))
        if dist is None:
            continue
        name = _dist_name(dist).lower().replace("_", "-")
        if name in table["packages"] or name in missing:
            continue
        with open(entry[1], "rb") as fh:
            if b"/rustc/" in fh.read():  # paths of Rust's own library sources
                missing.add(name)
    return sorted(missing)


def _render_rust(names: list[str], table: dict) -> list[str]:
    parts: list[str] = []
    used: set[str] = set()
    for name in names:
        package = table["packages"][name]
        parts += ["", _RULE, f"Rust crates used by {name} {package['version']}", _RULE, "",
                  "From the project's Cargo.lock, which covers every platform and its build",
                  "tools; not every crate is compiled into this binary. The source of each is",
                  "at https://crates.io/crates/<name>/<version>.", ""]
        for crate in package["crates"]:
            info = table["crates"][crate]
            parts.append(f"  - {crate}  [{info['licence']}]  texts: {', '.join(info['texts'])}")
            used.update(info["texts"])
    for key in sorted(used):
        parts += ["", _RULE, f"Rust crate licence text {key}", _RULE, "", table["texts"][key]]
    return parts


def _native_text(file_name: str) -> str:
    with open(os.path.join(NATIVE_DIR, file_name), encoding="utf-8", errors="replace") as fh:
        return fh.read().strip()


def _licence_files(dist: metadata.Distribution) -> list[tuple[str, str]]:
    """(relative path, text) of every licence-ish file the distribution ships.

    Outside the metadata folder these cover code the package vendored, so they
    are added when their text is not there already.
    """
    out: list[tuple[str, str]] = []
    vendored: list[tuple[str, str]] = []
    seen: set[str] = set()
    for f in dist.files or ():
        rel = str(f).replace("\\", "/")
        base = rel.rsplit("/", 1)[-1].upper()
        in_meta = ".dist-info/" in rel or ".egg-info/" in rel
        if not in_meta and not base.endswith(("LICENSE", "LICENCE", "COPYING", "NOTICE", ".TXT", ".MD")):
            continue
        if not (in_meta and "/licenses/" in rel) and not base.startswith(_LICENCE_STEMS):
            continue
        path = str(dist.locate_file(f))
        key = _norm(path)
        if key in seen or not os.path.isfile(path):
            continue
        seen.add(key)
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read().strip()
        (out if in_meta else vendored).append((rel.split(".dist-info/", 1)[-1], text))
    for rel, text in vendored:
        if text not in [known for _, known in out]:
            out.append((rel, text))
    return out


def _licence_field(dist: metadata.Distribution) -> str:
    """The free-text License field; some build tools write UNKNOWN for none."""
    lic = (dist.metadata.get("License") or "").strip()
    return "" if lic == "UNKNOWN" else lic


def _declared_licence(dist: metadata.Distribution) -> str:
    md = dist.metadata
    expr = md.get("License-Expression")
    if expr:
        return expr
    lic = _licence_field(dist)
    if lic and "\n" not in lic and len(lic) < 200:
        return lic
    classifiers = [
        c.split("::")[-1].strip()
        for c in md.get_all("Classifier") or []
        if c.startswith("License ::")
    ]
    if classifiers:
        return ", ".join(classifiers)
    return "see the licence text below" if lic or _licence_files(dist) else "not declared"


def cpython_licence_path() -> str:
    """The interpreter's LICENSE.txt (Windows installer, python.org, uv)."""
    base = sys.base_prefix
    patterns = [
        os.path.join(base, "LICENSE.txt"),
        os.path.join(base, "LICENSE"),
        os.path.join(base, "lib", f"python{sys.version_info[0]}.{sys.version_info[1]}*", "LICENSE.txt"),
        os.path.join(base, "Lib", "LICENSE.txt"),
    ]
    for pattern in patterns:
        hits = sorted(glob.glob(pattern))
        if hits:
            return hits[0]
    raise FileNotFoundError(
        f"CPython's LICENSE.txt not found under {base}; the binary would ship "
        "without the Python licence. Tried: " + ", ".join(patterns)
    )


def render(
    dists: list[metadata.Distribution],
    binary: str = "ppxai",
    native: dict[str, set[str]] | None = None,
    web: bool = False,
) -> str:
    """The full notice text for one binary.

    ``native`` maps library keys to where they come from; the libraries inside
    ``dists`` are added here. ``web`` says that the binary carries the web UI.
    """
    libraries = {lib: set(where) for lib, where in (native or {}).items()}
    rust = rust_table()
    rust_names = rust_packages(dists, rust)
    for dist in dists:
        for lib in WHEEL_LIBRARIES.get(_dist_name(dist).lower(), ()):
            libraries.setdefault(lib, set()).add(_dist_name(dist))
    parts = [
        f"Third-party software in {binary}",
        "",
        f"{binary} is MIT-licensed (see LICENSE in https://github.com/rcconsult/ppxai).",
        "It is a PyInstaller build and contains the software listed below, each",
        "under its own licence, reproduced here as each project distributes it.",
        "",
        "Contents:",
        f"  - Python {sys.version.split()[0]} (CPython runtime and standard library)",
        "  - PyInstaller bootloader",
    ]
    parts += [f"  - {_dist_name(d)} {d.version}  [{_declared_licence(d)}]" for d in dists]
    for lib in sorted(libraries):
        title, licence, _ = LIBRARIES[lib]
        parts.append(f"  - {title}  [{licence}]  in: {', '.join(sorted(libraries[lib]))}")

    parts += [f"  - Rust crates used by {name}" for name in rust_names]
    if web:
        parts.append("  - JavaScript and CSS libraries of the web UI")

    with open(cpython_licence_path(), encoding="utf-8", errors="replace") as fh:
        cpython = fh.read().strip()
    parts += ["", _RULE, f"Python {sys.version.split()[0]}", _RULE, "", cpython]

    try:
        pyi = metadata.distribution("pyinstaller")
    except metadata.PackageNotFoundError:
        pyi = None
    parts += ["", _RULE, "PyInstaller bootloader" + (f" ({pyi.version})" if pyi else ""), _RULE, ""]
    pyi_texts = _licence_files(pyi) if pyi else []
    if pyi_texts:
        parts += [text for _, text in pyi_texts]
    else:
        parts.append(
            "GPL-2.0-or-later with the PyInstaller bootloader exception, which allows "
            "distributing built applications under any licence. "
            "https://github.com/pyinstaller/pyinstaller/blob/develop/COPYING.txt"
        )

    for dist in dists:
        name = _dist_name(dist)
        parts += ["", _RULE, f"{name} {dist.version}", f"Licence: {_declared_licence(dist)}"]
        home = dist.metadata.get("Home-page") or next(
            (u.split(",", 1)[-1].strip() for u in dist.metadata.get_all("Project-URL") or []),
            "",
        )
        if home:
            parts.append(f"Project: {home}")
        parts += [_RULE, ""]
        texts = _licence_files(dist)
        if texts:
            for rel, text in texts:
                if len(texts) > 1:
                    parts += [f"--- {rel} ---", ""]
                parts += [text, ""]
        else:
            lic = _licence_field(dist)
            if lic and lic != _declared_licence(dist):
                parts.append(lic)
            else:
                parts.append("(The distribution ships no licence file; its declared licence is above.)")
            print(f"third_party_licenses: WARNING: {name} {dist.version} ships no licence file",
                  file=sys.stderr)
    for lib in sorted(libraries):
        title, licence, files = LIBRARIES[lib]
        parts += ["", _RULE, title, f"Licence: {licence}",
                  f"Part of: {', '.join(sorted(libraries[lib]))}", _RULE, ""]
        for file_name in files:
            parts += [_native_text(file_name), ""]
    parts += _render_rust(rust_names, rust)
    if web:
        with open(WEB_NOTICE, encoding="utf-8") as fh:
            parts += ["", _RULE, "Web UI libraries", _RULE, "", fh.read().strip()]
    return "\n".join(parts).rstrip() + "\n"


def bundle(analysis, name: str, workdir: str | None = None, distdir: str | None = None):
    """Write the notice for one binary; return the TOC entry to add to ``a.datas``.

    Call from a spec after ``Analysis``:  ``a.datas += bundle(a, 'ppxai')``.
    """
    entries = list(analysis.pure) + list(analysis.binaries) + list(analysis.datas)
    index = build_file_index()
    native, unknown = native_libraries(analysis.binaries, index, interpreter_extensions())
    if unknown:
        raise UnaccountedLibraryError(
            f"{name} would ship native files with no known licence:\n  "
            + "\n  ".join(unknown)
            + "\nAdd each to scripts/third_party_licenses.py with its licence text, "
            "or keep it out of the binary."
        )
    unlisted = unlisted_rust(analysis.binaries, index, rust_table())
    if unlisted:
        raise UnaccountedLibraryError(
            f"{name} would ship Rust extensions with no crate licences: {', '.join(unlisted)}. "
            "Add them to RUST_PACKAGES in scripts/update_rust_licenses.py and run it."
        )
    dists = distributions_for_toc(entries, index)
    for dist in dists:
        reason = FORBIDDEN.get(_dist_name(dist).lower())
        if reason:
            raise UnaccountedLibraryError(f"{name} must not contain {_dist_name(dist)}: {reason}")
    web = any("web/lib/" in entry[0].replace("\\", "/") for entry in analysis.datas)
    text = render(dists, binary=name, native=native, web=web)

    workdir = workdir or os.path.join("build", "third-party", name)
    os.makedirs(workdir, exist_ok=True)
    inner = os.path.join(workdir, FILE_NAME)
    with open(inner, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)

    distdir = distdir or "dist"
    os.makedirs(distdir, exist_ok=True)
    with open(os.path.join(distdir, f"{name}.{FILE_NAME}"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)

    return [(FILE_NAME, os.path.abspath(inner), "DATA")]


def main(argv: list[str]) -> int:
    names = argv or ["httpx"]
    dists = [metadata.distribution(n) for n in names]
    sys.stdout.write(render(dists, binary="(check)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
