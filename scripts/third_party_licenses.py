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

The build fails if the CPython licence cannot be found. A missing licence file
for a Python distribution only warns, and the notice falls back to the licence
named in that distribution's metadata.

CLI (for checking a notice without building a binary)::

    uv run python scripts/third_party_licenses.py httpx rich
"""

from __future__ import annotations

import glob
import os
import sys
from importlib import metadata

FILE_NAME = "THIRD-PARTY-LICENSES.txt"

# Licence-ish files a wheel may ship outside a PEP 639 ``licenses/`` folder.
_LICENCE_STEMS = ("LICENSE", "LICENCE", "COPYING", "NOTICE", "AUTHORS")

_RULE = "=" * 78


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


def _licence_files(dist: metadata.Distribution) -> list[tuple[str, str]]:
    """(relative path, text) of every licence-ish file the distribution ships."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for f in dist.files or ():
        rel = str(f).replace("\\", "/")
        base = rel.rsplit("/", 1)[-1].upper()
        in_meta = ".dist-info/" in rel or ".egg-info/" in rel
        if not in_meta:
            continue
        if "/licenses/" not in rel and not base.startswith(_LICENCE_STEMS):
            continue
        path = str(dist.locate_file(f))
        key = _norm(path)
        if key in seen or not os.path.isfile(path):
            continue
        seen.add(key)
        with open(path, encoding="utf-8", errors="replace") as fh:
            out.append((rel.split(".dist-info/", 1)[-1], fh.read().strip()))
    return out


def _declared_licence(dist: metadata.Distribution) -> str:
    md = dist.metadata
    expr = md.get("License-Expression")
    if expr:
        return expr
    lic = (md.get("License") or "").strip()
    if lic and "\n" not in lic and len(lic) < 200:
        return lic
    classifiers = [
        c.split("::")[-1].strip()
        for c in md.get_all("Classifier") or []
        if c.startswith("License ::")
    ]
    if classifiers:
        return ", ".join(classifiers)
    return "see the licence text below" if lic else "not declared"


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


def render(dists: list[metadata.Distribution], binary: str = "ppxai") -> str:
    """The full notice text for one binary."""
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
            lic = (dist.metadata.get("License") or "").strip()
            if lic and lic != _declared_licence(dist):
                parts.append(lic)
            else:
                parts.append("(The distribution ships no licence file; its declared licence is above.)")
            print(f"third_party_licenses: WARNING: {name} {dist.version} ships no licence file",
                  file=sys.stderr)
    return "\n".join(parts).rstrip() + "\n"


def bundle(analysis, name: str, workdir: str | None = None, distdir: str | None = None):
    """Write the notice for one binary; return the TOC entry to add to ``a.datas``.

    Call from a spec after ``Analysis``:  ``a.datas += bundle(a, 'ppxai')``.
    """
    entries = list(analysis.pure) + list(analysis.binaries) + list(analysis.datas)
    text = render(distributions_for_toc(entries), binary=name)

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
