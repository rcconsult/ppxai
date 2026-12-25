"""Key-free web search through the separate `ddgs` program.

`ddgs` asks several public search engines. It needs lxml, whose wheels contain
LGPL libiconv, so ppxai doesn't ship it: `uvx` (part of uv, which the user
installs) fetches and runs it as its own process.

Opt-in: used only when `tools.web_search` names "ddgs" in `order` or
`preferred`. The version, its dependencies' cut-off date and the engines are
fixed, so `BACKEND_HOSTS["ddgs"]` lists what it contacts. ppxai cannot police a
separate process, so a sandboxed run gets this backend only when its allowlist
names every one of those hosts (see `resolver`).
"""

from __future__ import annotations

import asyncio
import json
import os
import signal
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ...common.process import find_uvx
from .resolver import BACKEND_HOSTS
from .types import SearchResult

DDGS_VERSION = "9.16.1"
#: Its dependencies resolve as of this date, so every run gets the same code.
_EXCLUDE_NEWER = "2026-12-01T00:00:00Z"
#: Engines asked, matching BACKEND_HOSTS["ddgs"]. Not Brave: ddgs 9.16.1 returns
#: its internal redirect paths instead of addresses, crowding out good results.
ENGINES = ("duckduckgo", "mojeek", "startpage", "wikipedia", "yahoo")
#: Engines refuse at random; a second try often succeeds.
_ATTEMPTS = 2

#: The first use downloads ddgs (about 10 MB); later ones take 1-3 seconds.
TIMEOUT_S = 60.0
_SNIPPET_CHARS = 300

#: What the program may see of our environment: never the API keys.
_ENV_NAMES = frozenset({
    "ALL_PROXY", "APPDATA", "HOME", "HTTPS_PROXY", "HTTP_PROXY", "LANG", "LC_ALL",
    "LOCALAPPDATA", "NO_PROXY", "PATH", "PATHEXT", "PROGRAMDATA", "SSL_CERT_DIR",
    "SSL_CERT_FILE", "SYSTEMDRIVE", "SYSTEMROOT", "TEMP", "TMP", "TMPDIR",
    "USERPROFILE", "UV_CACHE_DIR", "UV_DEFAULT_INDEX", "UV_INDEX_URL",
    "UV_NATIVE_TLS", "UV_SYSTEM_CERTS", "XDG_CACHE_HOME", "XDG_DATA_HOME",
})


class ExternalSearchError(RuntimeError):
    """The ddgs program could not be run, or failed."""


class NothingFoundError(ExternalSearchError):
    """It ran but no engine gave a usable result."""


def _program() -> list[str]:
    uvx = find_uvx()
    if uvx is None:
        raise ExternalSearchError("uvx not found; install uv from https://docs.astral.sh/uv/")
    return [
        uvx, "--no-build", "--no-python-downloads", "--exclude-newer", _EXCLUDE_NEWER,
        "--from", f"ddgs=={DDGS_VERSION}",
        # Not the `ddgs` script: uv's launcher for it needs `realpath`, which
        # macOS before 13 lacks.
        "python", "-c", "from ddgs.cli import safe_entry_point; safe_entry_point()",
    ]


def _environment() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k.upper() in _ENV_NAMES}


def _kill(process: asyncio.subprocess.Process) -> None:
    """Stop uvx and the ddgs it started."""
    try:
        if sys.platform == "win32":
            process.kill()
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


async def _run(arguments: list[str], cwd: str) -> str:
    process = await asyncio.create_subprocess_exec(
        *_program(), *arguments, cwd=cwd, env=_environment(),
        stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT, start_new_session=sys.platform != "win32",
    )
    try:
        output, _ = await asyncio.wait_for(process.communicate(), TIMEOUT_S)
    except TimeoutError:
        raise ExternalSearchError(f"ddgs gave no answer in {TIMEOUT_S:.0f} seconds") from None
    finally:
        if process.returncode is None:  # timed out or cancelled
            _kill(process)
            await process.wait()
    return output.decode("utf-8", "replace").strip()


def _rows(data: Any, limit: int) -> list[tuple[str, str, str]]:
    """(title, url, snippet) of results with a real web address."""
    rows = []
    for item in data if isinstance(data, list) else ():
        if not isinstance(item, dict):
            continue
        url = str(item.get("href") or "")
        parsed = urlparse(url)
        # Some engines' redirect links come through as bare paths ("/go/...").
        if parsed.scheme in ("http", "https") and parsed.netloc:
            rows.append((
                " ".join(str(item.get("title") or url).split()), url,
                " ".join(str(item.get("body") or "").split())[:_SNIPPET_CHARS],
            ))
    return rows[:limit]


class ExternalDdgsBackend:
    """`SearchBackend` for the separately installed `ddgs` program."""

    id = "ddgs"
    hosts: tuple[str, ...] = tuple(BACKEND_HOSTS["ddgs"])

    def usable(self) -> bool:
        return find_uvx() is not None

    async def search(self, query: str, n: int = 5) -> SearchResult:
        for attempt in range(1, _ATTEMPTS + 1):
            try:
                return await self._search_once(query, max(1, min(int(n), 10)))
            except NothingFoundError:
                if attempt == _ATTEMPTS:
                    raise
        raise AssertionError("unreachable")

    async def _search_once(self, query: str, limit: int) -> SearchResult:
        with tempfile.TemporaryDirectory(prefix="ppxai-ddgs-", ignore_cleanup_errors=True) as tmp:
            target = Path(tmp) / "results.json"
            arguments = ["text", f"--query={query}", f"--max_results={limit + 3}",
                         f"--output={target}"]
            arguments += [f"--backend={engine}" for engine in ENGINES]
            output = await _run(arguments, tmp)
            try:
                data = json.loads(target.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                # ddgs exits 0 even when it fails; its last line says why.
                reason = output.splitlines()[-1][:300] if output else "no output"
                if "No results found" in reason:
                    raise NothingFoundError("ddgs found no results") from None
                raise ExternalSearchError(f"ddgs: {reason}") from None
        rows = _rows(data, limit)
        if not rows:
            raise NothingFoundError("ddgs found no results")
        return SearchResult(
            backend=self.id,
            answer="\n\n".join(f"{title}\n{snippet}" for title, _, snippet in rows),
            citations=[url for _, url, _ in rows],
            usage=None,
            titles=[title for title, _, _ in rows],
        )
