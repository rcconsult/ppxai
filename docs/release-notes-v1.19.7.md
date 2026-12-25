# Release Notes — v1.19.7

> **Scope:** a maintenance release for licensing. Use it instead of
> v1.19.6 if you redistribute ppxai's binaries.
>
> - **No lxml or libiconv:** no binary contains lxml any more, whose
>   wheels carry GNU libiconv (LGPL-2.1).
> - **Fuller licence notices:** they now also cover the native libraries
>   and Rust crates inside each binary. The Windows notices still have a
>   gap (see "Known limitations").
> - **One toolchain:** every platform builds with the same exact Python
>   and uv, from ready-made packages only.
> - **Breaking:** searching without an API key now needs the separate
>   `ddgs` program, and installing from source needs Python 3.15 or newer
>   (see "Upgrade").
>
> The v1 API gateway (`POST /v1/oneshot`) is unchanged on the wire.

## Branch

From master @ v1.19.6 (`37ac59c8`). `CHANGELOG.md` `[1.19.7]` lists every
change; these notes cover what an operator or integrator needs to know.

## Why a licensing release

v1.19.6 was the first version to ship licence notices, but they listed
Python packages only. Checking what the binaries really contain showed:

- libraries linked into the bundled Python (OpenSSL, SQLite, libffi and
  others) and inside some packages were not named;
- the texts for the Rust crates inside five packages were missing;
- lxml, needed by python-pptx and `ddgs`, brought in GNU libiconv, whose
  LGPL relinking terms are awkward for a one-file binary;
- the macOS Intel binaries also carried libraries from Homebrew,
  including gettext's `libintl` (LGPL).

## What changed in the binaries

- lxml, python-pptx and `ddgs` are gone from all of them, and a build that
  collects lxml fails.
- On Linux and macOS a build also fails on a native library it cannot
  account for. On every platform it fails when the Rust licence texts are
  older than the lockfile.
- All platforms build with uv 0.14.0 and its standalone Python 3.15.3, and
  install only ready-made wheels, so nothing from the build host is linked
  in.

## PowerPoint

Reading PowerPoint files works as before. The two tools and the text
preview use ppxai's own reader (`ppxai/common/pptx_reader.py`), which
needs no extra package.

## Coder and Helm

- A Coder session that is in use no longer expires at `TTL_MINUTES`.
  `MAX_SESSION_HOURS` (default 12) now limits every session.
- Session pods can read keys from other Secrets (`session.secretEnv`).
- `ingress.enabled: false` turns off both Ingress types for clusters that
  use a Gateway API controller.

## Upgrade

### Searching without an API key

With a Gemini or Perplexity key nothing changes. Without one, only
DuckDuckGo's own page is left, and it often refuses automated searches;
the tool now says so instead of reporting "No results found". To use
`ddgs`:

1. Install [uv](https://docs.astral.sh/uv/).
2. Add this to `ppxai-config.json`:

   ```json
   "tools": {"web_search": {"order": ["ddgs"]}}
   ```

ppxai then runs a fixed `ddgs` version as a separate program and passes no
API key to it. Some searches find nothing, so a keyed backend is the
better choice if you have one. A `/task` run needs every host `ddgs`
contacts in its network allowlist. See
[docs/provider-setup.md](provider-setup.md).

### Installing from source

- Python 3.15 or newer is required. The released binaries carry their own
  Python and need nothing installed.
- The `[search]` extra still exists but is empty.
- `[data]` no longer installs python-pptx, and nothing installs lxml.
  Code that relied on ppxai for either must ask for it itself.

### Coder

Everyone logs in once more after the upgrade, because the login cookie
changed. If you use an nginx auth proxy other than ingress-nginx, it must
pass on the `Set-Cookie` header that `/authz` returns.

## Known limitations

- **Windows notices are incomplete.** They do not yet name the runtime
  DLLs in the Windows binaries: the libraries that come with Python, and
  Microsoft's C runtime.
