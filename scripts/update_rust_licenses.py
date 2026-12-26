"""Refresh scripts/native_licenses/rust.json: licence texts of Rust crates.

Five of our dependencies are Rust extensions. Their wheels contain dozens of
crates each but none of the crates' licence texts. This reads each package's
own Cargo.lock from the source archive uv.lock names, downloads every crate it
lists from crates.io and stores the licence texts once each.

Cargo.lock covers all platforms and build tools, so the list is a superset of
what one wheel contains. Run it whenever uv.lock moves one of RUST_PACKAGES
(the build fails until you do)::

    uv run python scripts/update_rust_licenses.py
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import tarfile
import tomllib
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "scripts" / "native_licenses"

RUST_PACKAGES = ("cryptography", "jiter", "pydantic-core", "rpds-py", "watchfiles")

_LICENCE_FILE = re.compile(r"(?i)(licen[cs]e|copying|notice|copyright|unlicense)[^/]*$")
_APACHE = "LICENSE.openssl-3.txt"  # the plain Apache-2.0 text

# Published with a link to the repository's licence instead of its text. The
# three plotters crates share one repository and one MIT licence.
_LINK = re.compile(r"[./\\\w-]+")
_PLOTTERS = (
    "https://raw.githubusercontent.com/plotters-rs/plotters/v0.3.7/LICENSE",
    "cab8ff38785be68c4c914b6a01f871711b7c983e98c8f5c5f7057e31c46fe05c",
)
_LINKED_TEXTS = {
    "plotters 0.3.7": _PLOTTERS,
    "plotters-backend 0.3.7": _PLOTTERS,
    "plotters-svg 0.3.7": _PLOTTERS,
}


def _fetch(url: str, sha256: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "licence-collector"})
    data = urllib.request.urlopen(request, timeout=60).read()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SystemExit(f"checksum mismatch: {url}")
    return data


def _cargo_lock(package: dict) -> list[dict]:
    sdist = package["sdist"]
    data = _fetch(sdist["url"], sdist["hash"].removeprefix("sha256:"))
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        locks = [m for m in archive.getmembers() if m.name.endswith("/Cargo.lock")]
        lock = min(locks, key=lambda m: m.name.count("/"))
        return tomllib.loads(archive.extractfile(lock).read().decode())["package"]


def _crate(key: tuple[str, str, str]) -> tuple[str, list[str]]:
    """(declared licence, licence texts) of one crates.io crate."""
    name, version, checksum = key
    data = _fetch(f"https://static.crates.io/crates/{name}/{name}-{version}.crate", checksum)
    licence, texts = "see its text", []
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for member in sorted(archive.getmembers(), key=lambda m: m.name):
            rel = member.name.split("/", 1)[-1]
            if rel == "Cargo.toml":
                manifest = tomllib.loads(archive.extractfile(member).read().decode())
                licence = manifest["package"].get("license", licence)
            elif member.isfile() and "/" not in rel and _LICENCE_FILE.match(rel):
                text = archive.extractfile(member).read().decode("utf-8", "replace").strip()
                if _LINK.fullmatch(text):
                    label = f"{name} {version}"
                    if label not in _LINKED_TEXTS:
                        raise SystemExit(f"{label}: {rel} only says {text!r}; add its text to _LINKED_TEXTS")
                    text = _fetch(*_LINKED_TEXTS[label]).decode("utf-8").strip()
                texts.append(text.replace("\r\n", "\n"))
    return licence, texts


def main() -> int:
    locked = {
        p["name"]: p
        for p in tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))["package"]
    }
    packages, wanted = {}, {}
    for name in RUST_PACKAGES:
        crates = [c for c in _cargo_lock(locked[name]) if "source" in c]
        foreign = [c["name"] for c in crates if "crates.io" not in c["source"]]
        if foreign:
            raise SystemExit(f"{name} uses crates from outside crates.io: {foreign}")
        packages[name] = {
            "version": locked[name]["version"],
            "crates": sorted(f"{c['name']} {c['version']}" for c in crates),
        }
        for c in crates:
            wanted[f"{c['name']} {c['version']}"] = (c["name"], c["version"], c["checksum"])

    with ThreadPoolExecutor(8) as pool:
        found = dict(zip(wanted, pool.map(_crate, wanted.values())))
    apache = (HERE / _APACHE).read_text(encoding="utf-8").strip()
    texts, crates = {}, {}
    for label in sorted(found):
        licence, own = found[label]
        if not own:
            # Published without a licence file; we hold the Apache-2.0 text.
            if "Apache-2.0" in licence:
                own = [apache]
            else:
                raise SystemExit(f"{label} ({licence}) has no licence text")
        ids = []
        for text in own:
            # The same text differs only in line wrapping between many crates.
            key = hashlib.sha256(" ".join(text.split()).encode()).hexdigest()[:12]
            texts.setdefault(key, text)
            ids.append(key)
        crates[label] = {"licence": licence, "texts": sorted(set(ids))}
    (HERE / "rust.json").write_text(
        json.dumps({"packages": packages, "crates": crates, "texts": texts},
                   indent=1, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"{len(crates)} crates, {len(texts)} texts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
