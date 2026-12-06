# Release Notes — v1.19.6

> **Scope:** a patch release so every platform's binaries are built the
> same way, plus the fixes found while checking that.
>
> - **Consistent binaries:** v1.19.5's macOS Intel binaries were built
>   without anthropic, the office-file readers, textual-image and mcp, and
>   its Intel assets were later replaced with a build of post-release code.
>   v1.19.6 builds every platform from one commit, with every extra.
> - **Licence notices:** each binary now carries the third-party licence
>   notices of what it bundles, and the release publishes them as a zip.
> - **No TUI code in the server:** ppxai-server no longer bundles the TUI
>   clients or textual-image (LGPL-3.0-or-later). The binary is only
>   about 0.2 MB smaller; the point is what it no longer contains.
> - **Two crash fixes:** `ppxai-server --owned` no longer aborts on SIGTERM
>   or Ctrl-C, and ppxaide no longer crashes on a terminal that reports no
>   size.
> - **One breaking import** for code that imported the Rich handler from
>   `ppxai.commands` or the Textual app from `ppxai.tui` (see "Upgrade").
>
> The v1 API gateway (`POST /v1/oneshot`) is unchanged on the wire.

## Branch

From master @ v1.19.5 (`e0a17b8d`). `CHANGELOG.md` `[1.19.6]` lists every
change; these notes cover what an operator or integrator needs to know.

## Why a patch release

`scripts/build-intel.sh`, which builds the macOS Intel assets on a Mac
(CI has no Intel runner), installed only the `build` and `server` extras.
PyInstaller bundles only what the build environment holds, so v1.19.5's
Intel `ppxai`, `ppxaide` and `ppxai-server` shipped without:

- `anthropic` (the opt-in Anthropic provider);
- `pypdf`, `openpyxl`, `python-pptx`, `pypdfium2` (PDF, Excel and
  PowerPoint tools, PDF previews);
- `textual-image` (images in ppxaide);
- `mcp`.

Nothing at startup showed it: `--version`, `/health` and `/doctor` all
looked normal, and the gap surfaced only on first use. This is the gap
v1.18.1 closed in CI's build jobs; the Intel script was missed then. It
now runs `uv sync --frozen --all-extras`, as CI does.

The v1.19.5 Intel assets were replaced on 2026-12-06 with a build that has
every extra, but that build came from post-release code, so v1.19.5's
Intel files no longer match its other platforms. v1.19.6 builds every
platform from the same tagged commit.

## Fixed

### `ppxai-server --owned` exits cleanly

An owned server (ADR 0017) watches its parent's stdin and stops when the
pipe closes. The watcher thread read through Python's buffered stdin,
which holds a lock while it waits. When the server stopped for any other
reason, SIGTERM or Ctrl-C, the interpreter could not take that lock at
shutdown and aborted after an otherwise clean stop:

```
Fatal Python error: _enter_buffered_busy: could not acquire lock for
<_io.BufferedReader name='<stdin>'> at interpreter shutdown
```

The exit code was 134 (SIGABRT), and macOS could write a crash report. A
parent that checks its child's exit status saw a crash. Seen on macOS and
Linux; Windows does not start the watcher. The watcher now reads the raw
file descriptor, which takes no lock.

### ppxaide starts on a terminal that reports no size

textual-image (0.8.5) measures the terminal's cell size when it loads, by
dividing the screen's pixel size by the rows and columns the terminal
reports. A terminal that reports 0 rows and 0 columns (a freshly opened
pty, `script` without a size, some ssh or container `-t` sessions) raised
`ZeroDivisionError`, and ppxaide died at startup. This hit source installs
and every binary that bundles textual-image. ppxaide now primes that
measurement and falls back to textual-image's own default cell size
(10×20 px), so images still render.

### ppxai-server bundles no TUI client code

PyInstaller follows imports written inside functions, so five import
routes put the Textual app, the Rich renderer and textual-image into
`ppxai-server`, which never runs them. All five are cut.
`tests/test_server_bundle_has_no_tui.py` walks the import graph
PyInstaller sees from `ppxai-server.spec` and `ppxai-desktop.spec` and
fails on any route back. The server still bundles `textual` itself, for
the `/keys` command's binding table.

## Third-party licence notices

Each binary bundles CPython, the PyInstaller bootloader and the Python
packages it uses. Their licences (MIT, BSD, Apache-2.0, PSF and others)
require the notice to ship with the binary, and until now none did.

- Each binary carries `THIRD-PARTY-LICENSES.txt`, listing exactly the
  packages it contains with each one's licence text.
- The release publishes `ppxai-1.19.6-third-party-licenses.zip`, one file
  per binary asset, named `<asset>.THIRD-PARTY-LICENSES.txt`.
- The Intel build uploads its own
  `ppxai-1.19.6-macos-intel-third-party-licenses.zip`.

## Upgrade

**Breaking for code that imported from the package roots** (the server
bundle fix):

| Removed | Use instead |
|---|---|
| `from ppxai.commands import CommandHandler` (and `select_model`, `send_coding_task`, `console`, the rest) | `from ppxai.commands.handler import ...` |
| `from ppxai.tui import PPXAIDEApp` | `from ppxai.tui.app import PPXAIDEApp` |
| `from ppxai.tui import main` | `from ppxai.tui.main import main` |

The plain event accumulator moved to
`ppxai.engine.event_handler.EventHandler`.

**Editable installs:** ppxaide's entry point is now `ppxai.tui.main:main`.
Run `uv sync` (or reinstall) so the `ppxaide` script points at it.

The import surface the ppxai-sre consumer uses
(`tests/test_consumer_import_surface.py`) is unchanged.

## Tests

The code in this release was verified at `7c741894` on three hosts:
macOS 8,046 passed / 7 skipped, Linux (Python 3.10) 8,044 passed /
9 skipped, Windows (Python 3.15.2) 7,906 passed / 85 skipped; 0 failed on
each. New tests: `tests/test_third_party_licenses.py`,
`tests/test_server_bundle_has_no_tui.py`, `tests/test_unsized_terminal.py`,
and a SIGTERM case in `tests/test_owned_server.py`.

## Known limitations

- textual-image's division by zero is worked around in ppxai, not fixed
  upstream. `tests/test_unsized_terminal.py` has a control test that fails
  once textual-image handles it, so the workaround can then be dropped.
