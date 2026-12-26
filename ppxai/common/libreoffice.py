"""Locate the LibreOffice executable across platforms.

The office-preview pipeline (PPTX→PNG, DOCX→PDF) shells out to LibreOffice
headless. Historically the code looked for the command name ``libreoffice``
only — which works on Linux (the distro package puts ``libreoffice`` on
PATH) but **fails on macOS**, where LibreOffice ships its binary as
``soffice`` inside ``/Applications/LibreOffice.app`` and never adds anything
to PATH. The result: a plain ``brew install --cask libreoffice`` left office
raster preview silently dead, and users had to hand-create a symlink.

This module resolves the executable the way a user expects a simple system
install to "just work":

1. ``PPXAI_LIBREOFFICE`` env override (explicit path — wins over everything).
2. ``libreoffice`` then ``soffice`` on PATH (Linux package / user symlink).
3. Well-known absolute install locations per OS (macOS .app bundle,
   Windows Program Files, common Linux opt paths).

Resolution is intentionally **not cached** — a LibreOffice install made
while the server is running is picked up on the next request, no restart.

Leaf module: stdlib only, no ppxai imports.
"""

import atexit
import functools
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

# Executable names to probe on PATH, in preference order. Linux ships
# `libreoffice` (and usually a `soffice` alias); a user symlink may use
# either name.
_PATH_NAMES = ("libreoffice", "soffice")

# Env var for an explicit override (unusual install dirs, portable builds).
_ENV_OVERRIDE = "PPXAI_LIBREOFFICE"


def _well_known_paths() -> list[Path]:
    """Absolute locations LibreOffice installs to but doesn't put on PATH."""
    paths: list[Path] = []
    if sys.platform == "darwin":
        paths += [
            Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"),
            Path.home() / "Applications/LibreOffice.app/Contents/MacOS/soffice",
        ]
    elif os.name == "nt":
        for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432"):
            base = os.environ.get(env)
            if base:
                paths.append(Path(base) / "LibreOffice" / "program" / "soffice.exe")
    else:  # Linux / other Unix — PATH usually covers it; cover opt installs.
        paths += [
            Path("/usr/bin/soffice"),
            Path("/usr/local/bin/soffice"),
            Path("/opt/libreoffice/program/soffice"),
            Path("/snap/bin/libreoffice"),
        ]
    return paths


def find_libreoffice() -> str | None:
    """Return the absolute path to a runnable LibreOffice executable, or None.

    Order: ``PPXAI_LIBREOFFICE`` env override → ``libreoffice``/``soffice`` on
    PATH → well-known per-OS install locations. Returns a string suitable for
    use as ``argv[0]`` in ``subprocess``.
    """
    override = os.environ.get(_ENV_OVERRIDE)
    if override:
        p = Path(override).expanduser()
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
        # An explicit override that doesn't resolve is a user error worth
        # not silently masking — fall through to auto-detection anyway so a
        # stale env var doesn't break a working install.

    for name in _PATH_NAMES:
        found = shutil.which(name)
        if found:
            return found

    for p in _well_known_paths():
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)

    return None


def libreoffice_available() -> bool:
    """True iff a LibreOffice executable can be located (see find_libreoffice)."""
    return find_libreoffice() is not None


def libreoffice_can_read(directory: "os.PathLike | str") -> bool:
    """True iff the resolved LibreOffice can actually read+convert a file under
    *directory*.

    ``libreoffice_available()`` only proves the binary exists — it does NOT
    prove the binary can reach the files it will be asked to convert. The
    Ubuntu **snap** package (``/snap/bin/libreoffice``) runs under strict
    confinement that forbids reading paths outside ``$HOME`` and a short
    allowlist, so a conversion of a file under ``/tmp`` fails with *"source
    file could not be loaded"* and **exit code 0** (no output, no error signal)
    — indistinguishable from a corrupt deck to a caller. An apt-installed
    ``/usr/bin/libreoffice`` (what the coder image ships) has no such limit.

    This probe does a real, tiny ``--convert-to txt`` of a throwaway file
    created inside *directory* and returns whether output appeared — the only
    reliable way to detect confinement, since the exit code lies. Returns False
    on any error (no binary, timeout, spawn failure). Intended as a test-skip
    guard so a confined dev box doesn't report a false code regression; the
    render tool itself already fails loud with a caller-readable message.
    """
    soffice = find_libreoffice()
    if soffice is None:
        return False
    d = Path(directory)
    try:
        with tempfile.TemporaryDirectory(dir=d) as work:
            work_path = Path(work)
            src = work_path / "probe.txt"
            src.write_text("probe", encoding="utf-8")
            outdir = work_path / "out"
            outdir.mkdir()
            run_conversion(soffice, src, "pdf", outdir, timeout=60)
            return any(outdir.iterdir())
    except (OSError, subprocess.SubprocessError):
        return False


# One conversion at a time in this process: two soffice runs sharing a profile
# lose one of the outputs, with exit code 0. Callers hold it around their cache
# check too, so nobody reads a half-written cache. (pypdfium2, which draws the
# slides, is not thread-safe either.)
CONVERSION_LOCK = threading.RLock()

_CONVERSION_TIMEOUT_SECONDS = 120

# LibreOffice asks the system's printers for page metrics even when it only
# converts a file. With an unreachable network printer that took 40-90 s per
# document and could open the driver's dialog (measured on Windows, 2026-12-26;
# 1-2 s without). We never print.
_NO_PRINTERS = {"SAL_DISABLE_PRINTERLIST": "1", "SAL_DISABLE_DEFAULTPRINTER": "1"}


@functools.cache
def _profile_uri() -> str:
    """This process's own LibreOffice profile, removed at exit.

    With the user's profile, a conversion fails silently while LibreOffice is
    open on the desktop or another ppxai process is converting.
    """
    profile = tempfile.mkdtemp(prefix="ppxai-libreoffice-")
    atexit.register(shutil.rmtree, profile, ignore_errors=True)
    return Path(profile).as_uri()


def run_conversion(
    soffice: str, source: Path, to: str, outdir: "Path | str",
    timeout: float = _CONVERSION_TIMEOUT_SECONDS,
) -> Path | None:
    """Convert ``source`` to the ``--convert-to`` format ``to`` in ``outdir``.

    Returns the file LibreOffice wrote, or None: its exit code is 0 even when
    it could not read the source. Blocks for seconds, so async callers use a
    thread.
    """
    with CONVERSION_LOCK:
        subprocess.run(
            [
                soffice, f"-env:UserInstallation={_profile_uri()}",
                "--headless", "--norestore",
                "--convert-to", to, "--outdir", str(outdir), str(source),
            ],
            capture_output=True,
            timeout=timeout,
            env={**os.environ, **_NO_PRINTERS},
        )
        return next(Path(outdir).glob(f"*.{to.partition(':')[0]}"), None)


def office_cache_dir(path: Path) -> Path:
    """Where conversions of the file at ``path`` are cached: one folder per
    file, under ``~/.ppxai/.preview-cache/``."""
    digest = hashlib.sha256(str(Path(path).resolve()).encode("utf-8")).hexdigest()[:16]
    return Path.home() / ".ppxai" / ".preview-cache" / digest


#: Old binary formats and what LibreOffice turns them into for reading.
_LEGACY_FORMATS = {
    ".doc": "docx:MS Word 2007 XML",
    ".xls": "xlsx:Calc MS Excel 2007 XML",
    ".ppt": "pptx:Impress MS PowerPoint 2007 XML",
}


def modern_office_file(path: Path, name: str) -> Path:
    """A file the .docx/.xlsx/.pptx readers can open: ``path`` itself, or a
    cached conversion of it when ``name`` is an old .doc/.xls/.ppt.

    Raises RuntimeError, worded for the model, when an old file can't be
    converted. Blocks like `run_conversion`.
    """
    old = Path(name).suffix.lower()
    to = _LEGACY_FORMATS.get(old)
    if to is None:
        return path
    new = f".{to.partition(':')[0]}"
    advice = f"Ask the user to save it as {new}."
    soffice = find_libreoffice()
    if soffice is None:
        raise RuntimeError(
            f"{name!r} is in the old {old} format, which can only be read with "
            f"LibreOffice, and that is not installed. {advice}"
        )
    cached = office_cache_dir(path) / f"converted{new}"
    with CONVERSION_LOCK:
        if cached.exists() and cached.stat().st_mtime >= path.stat().st_mtime:
            return cached
        cached.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                converted = run_conversion(soffice, path, to, tmpdir)
            except (OSError, subprocess.SubprocessError) as exc:
                raise RuntimeError(
                    f"LibreOffice could not convert {name!r}: {exc}. {advice}"
                ) from exc
            if converted is None:
                raise RuntimeError(
                    f"LibreOffice could not convert {name!r}; it may be damaged "
                    f"or password-protected. {advice}"
                )
            shutil.copyfile(converted, cached)
    return cached
