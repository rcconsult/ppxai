# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ppxai is a terminal-based UI application for interacting with multiple AI providers (OpenRouter — the default, with `openai/gpt-5.6-luna` — Gemini, OpenAI, Anthropic opt-in, local models; Perplexity is a web-search backend only, ADR 0015). Interactive chat with model selection, conversation history, streaming, and AI-powered tools.

**Current version:** see [pyproject.toml](pyproject.toml) (single source of truth) or [the latest release](https://github.com/rcconsult/ppxai/releases/latest).

**Release state:** **v1.19.7 is released** (2026-12-26), preceded by v1.19.6 (2026-12-06), v1.19.5 (2026-11-30), v1.19.4 (2026-10-12), v1.19.3 (2026-09-28), v1.19.2 (2026-09-14), v1.19.1 (2026-09-10) and v1.19.0 (2026-07-12, agent platform Stage 2 as a PREVIEW surface). The `POST /v1/oneshot` gateway shape (bearer auth) — the planned path for ppxai-sre's outlook-monitor classifier (not built yet; ppxai-sre integrates in-process today, via `EngineClient` and the import surface pinned by `tests/test_consumer_import_surface.py`) — stays **byte-identical** across all of these. v1.19.7 is a licensing maintenance release ([docs/release-notes-v1.19.7.md](docs/release-notes-v1.19.7.md)): no binary contains lxml/libiconv, python-pptx or ddgs (a build that collects lxml fails; `ppxai/common/pptx_reader.py` reads PowerPoint, `engine/search/external_ddgs.py` runs ddgs through `uvx` when the config names it), the notices cover native libraries and Rust crates, builds use one pinned uv and Python (`scripts/bootstrap.py`), and source installs need Python 3.15. v1.19.6 is a packaging patch ([docs/release-notes-v1.19.6.md](docs/release-notes-v1.19.6.md)): every binary carries its third-party licence notices (`scripts/third_party_licenses.py`, called from all four specs; the release publishes `ppxai-<ver>-third-party-licenses.zip` and `scripts/release.py` requires it), `ppxai-server` bundles no TUI client code or `textual-image` (fenced by `tests/test_server_bundle_has_no_tui.py`; BREAKING — `from ppxai.commands import CommandHandler` and `from ppxai.tui import PPXAIDEApp`/`main` are gone, use `ppxai.commands.handler`, `ppxai.tui.app`, `ppxai.tui.main`; ppxaide's entry point is `ppxai.tui.main:main`), `scripts/build-intel.sh` syncs `--all-extras` like CI (v1.19.5's original Intel binaries lacked anthropic, the office readers, textual-image and mcp), `--owned` no longer aborts on SIGTERM on POSIX, and ppxaide starts on a 0×0 terminal (`ppxai/tui/cell_size.py`). v1.19.5 shipped ADR 0016 (provider SDKs load on demand; BREAKING — `from ppxai import EngineClient` is gone, use `from ppxai.engine import EngineClient`; `import ppxai` loads no engine), ADR 0017 (`ppxai-server --owned`: the parent's `PPXAI_API_TOKEN` is required, every route needs the bearer, port 0 reported as a first-line JSON, for tai), ADR 0018 (`RunMeta.session_id`, merge-once `merged_at`, `?session=`/`?status=` on `GET /v1/agent/runs`, 409 `session_mismatch`/`already_merged`; fenced for tai by `tests/test_run_session_contract.py`), Python 3.15 support, and OpenRouter as the default provider — see [docs/release-notes-v1.19.5.md](docs/release-notes-v1.19.5.md). v1.19.4's headline changes: the websocket security patch (`/ws/terminal` gets the same Host, Origin and auth checks as HTTP), `/task` runs confined to their working folder, ADR 0013's opt-in SSH remote hub and SSH Launcher, and a round of model-fact fixes — see [docs/release-notes-v1.19.4.md](docs/release-notes-v1.19.4.md). v1.19.3 brought ADR 0007's one command registry, **Perplexity removed as a chat provider** (ADR 0015; kept as a web search backend), and **Gemini the default provider with `gemini-3.8-flash`** ([docs/release-notes-v1.19.3.md](docs/release-notes-v1.19.3.md)). The v1.19.1 notes carry the ADR 0009/0010/0011/0012 migration detail and the opt-in Anthropic provider.

**In-flight work:** `fix/office-previews` (debt Item 90 and other Office preview and reader fixes) as of 2026-12-26; master is v1.19.7 plus the false-file-claim fix (Item 89). ADR 0016's provider registry is a declared table loaded on first use (`ppxai/engine/providers/__init__.py`: `_PROVIDER_MODULES`, `load_provider_class`; `register_provider` is gone; [docs/decisions/0016-load-provider-sdks-on-demand.md](docs/decisions/0016-load-provider-sdks-on-demand.md)). [CHANGELOG.md](CHANGELOG.md) `[Unreleased]` is the list of what is next; don't restate it here, it rots. **Releasing from the macOS Intel host:** Claude's shell can't reach the keychain there, so `scripts/release.py`'s `git push` fails over HTTPS. For v1.19.7 the script ran through all 14 steps with git sent over SSH, for that command only: `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url.git@github.com:.insteadOf GIT_CONFIG_VALUE_0=https://github.com/`.

⚠️ **The command surface was renamed with NO aliases** (ADR 0011). If you see `/agent`, `/agentrun`, `/agentruns`, `/tools agent`, or `/task run` in older docs or comments, they are **gone**:

| Removed | Now |
|---|---|
| `/agent <task>`, `/agent on\|off` | **`/auto`** — the in-session autonomous loop (`ppxai/commands/agent.py`, `name="auto"`) |
| `/tools agent` | **`/tools auto`** (`ppxai/commands/tools.py`) |
| `/agentrun`, `/agentruns` | **`/run`** — async one-off, `kind=oneshot` on the run registry |
| `/task run "<desc>"` | **`/task "<desc>"`** — direct launch |
| `task show` / `task ack` | **`task get`** / **`task collect`** (old names still accepted as aliases) |

"agent" now names only the `/v1/agent/*` platform. Verbs: `/task ls·get·watch·respond·collect·resume·cancel·help`, `/run ls·get·watch·collect·cancel·help` (no `respond`/`resume` — oneshot runs can't park). **All four client families have `/run` and `/task`** since T8b (2026-08-08): they register client-agnostically in `ppxai/commands/factory.py` (`"task"` in `_BUILTIN_COMMAND_MODULES`) — both JS clients reach them through the fetched roster (`GET /commands`, ADR 0007 step 3a for web + step 3b for VSCode; the hand-written `ppxai/web/shared/commands.js` AND `vscode-extension/src/shared/commands.ts` are both deleted, and step 5's parity fence keeps them deleted). **One nuance:** `launch` and `resume` need a live asyncio loop (`_NEEDS_LOOP` in `ppxai/commands/task.py:52`), so the **Rich TUI rejects those two verbs** with an actionable error — every read verb (`ls`, `get`, `watch`, `collect`, …) works everywhere. Textual, web and VSCode have full parity.

**`execution.*` is the third top-level config axis** (ADR 0010/0011), read via `ppxai/config/execution.py`: `execution.run.{grounding,web_search}` (oneshot enrichment, both default off; `grounding` is `off|retrieve|native` since ADR 0014, and `true` means `retrieve`), `execution.task.*` (the tool-capable tier — `enabled`, `sandbox`, `consent.*`, `budgets.*`), `execution.profiles` (named reusable task grants), `execution.egress_ceiling` (deployment-wide egress cap), `execution.collect` (`auto|yes|no`, default `yes`). **Dual-read is the exception, not the rule:** only `execution.run.grounding` falls back to a legacy key (`tools.web_search.oneshot_grounding`, in `get_execution_run_config()` / `get_execution_run_grounding_raw()`). ADR 0010's `execution.task.*` move was a **clean break** — the old `tools.agent.*` tier keys are silently ignored, which is why `/doctor` grew a config-shape file scan. `execution.oneshot.*` was renamed to `execution.run.*` before implementation — **no code reads `execution.oneshot`**.

**Agent platform (ADR 0003 Stage 2)** shipped in v1.19.0: `/v1/agent/*` run registry, tool-capable sandboxed tier, Increments 1–9 + hardening §A–§K, and the `/task` family T1–T7 (web) + T8a (VSCode). **T8b (TUI port) shipped in v1.19.1** (unparked 2026-08-08): the transport question resolved in favour of embedding the registry+runner **in-process** — `ppxai/engine/task_runner.py` builds the runner and the TUIs never grow an HTTP client. See [docs/plan-task-command-sequencing.md](docs/plan-task-command-sequencing.md) §T8b. T9 (container tier-d) stays deferred.

Design docs: [docs/agent-task-command-design.html](docs/agent-task-command-design.html) and [docs/agent-task-lifecycle.html](docs/agent-task-lifecycle.html) (run-state machine). Plans: [docs/archive/plan-run-taxonomy-sequencing.md](docs/archive/plan-run-taxonomy-sequencing.md) (ADR 0011 phases F/U — all complete), [docs/plan-task-command-sequencing.md](docs/plan-task-command-sequencing.md) (T1–T9), [docs/archive/plan-v1.19.0-sequencing.md](docs/archive/plan-v1.19.0-sequencing.md). Call graphs: [docs/agent-platform-call-graphs.md](docs/agent-platform-call-graphs.md). Open deferred work lives in the rolling [docs/debt-inventory.md](docs/debt-inventory.md); closed items are archived to [docs/archive/DEBT-INVENTORY-CLOSED.md](docs/archive/DEBT-INVENTORY-CLOSED.md).

For per-version release notes, see [CHANGELOG.md](CHANGELOG.md) and `docs/release-notes-v*.md`. For architecture decisions, see `docs/decisions/`.

## Major Architectural Patterns

Each has a dedicated doc — read it before changing code in that area.

- **AppState** (v1.17.x) — observable state across all 4 clients (Python, JS, TS); SSE `state_sync` push; engine-owned invalidation. → [docs/patterns/appstate.md](docs/patterns/appstate.md)
- **Engine ops decomposition** (v1.17.x) — `EngineClient` is a ~1,345 LoC facade over 6 ops modules in `engine/*_ops.py` (`bootstrap`, `checkpoint`, `consent`, `multimodal`, `provider`, `session`; ~1,970 LoC between them; counted 2026-10-23). Same pattern in `tui/session_restore_ops.py`.
- **Server modularization** (v1.17.x) — `http.py` ~1,280 lines + 22 route modules under `server/routes/` (counted 2026-10-23). DI via `Depends(get_session)`.
- **Command Dispatch via Envelope** (v1.18.1) — every slash command flows through `POST /command/<name>` returning `{ok, result, side_effects, events, version}`. → [docs/patterns/command-envelope.md](docs/patterns/command-envelope.md)
- **State-Sync Determinism** (v1.18.1) — `/state` snapshot + visibility/focus re-anchor + REST event piggyback + `cwd_anchor` 409. → [docs/patterns/state-sync-determinism.md](docs/patterns/state-sync-determinism.md)
- **Agent Heartbeat Primitives** (v1.18.0) — `EventType.AGENT_BEAT` / `AGENT_RUN_*` / `AGENT_ZOMBIE`; zombie circuit-breaker via `tools.agent.zombie_threshold`. → [docs/architecture.md] §"Agent Heartbeat Primitives".
- **Transactional State Management** (v1.15.0) — checkpoint/commit/rollback for atomic multi-step operations. → [docs/patterns/transactional-state.md](docs/patterns/transactional-state.md)
- **Protocol-based dependency inversion** (v1.17.0) — define `Protocol` in leaf modules to break circular imports. No `TYPE_CHECKING`. → [docs/patterns/protocol-dependency-inversion.md](docs/patterns/protocol-dependency-inversion.md)
- **EngineClientProtocol** (v1.18.2) — commands type against the protocol, not the concrete `EngineClient`. See [ppxai/engine/types.py].
- **CommandContext three-pattern split** (v1.18.2) — Rich uses Pattern A proxy, Textual passes `self`, Server uses Pattern B explicit. **Don't unify on speculation.** See [docs/decisions/0002-command-context-three-pattern-split.md].
- **One command registry — declare once, derive everywhere** (ADR 0007, all five steps landed 2026-09-21, shipped in v1.19.3) — `CommandSpec` is the ONLY place a command is declared. **Every hand-written roster is gone** — seven live ones plus a caller-less eighth: `web/shared/commands.js`, `app.js`'s inline catalog, `vscode-extension/src/shared/commands.ts`, `_BUILTIN_SPECIAL_COMMANDS` + `_CLIENT_GATES`, the seven `_*_SUBCOMMANDS` tables, `rich/ui.py::display_welcome`'s ~30-command list (the seventh, found in step 4, **18 commands out of date**), and the dead `ui_components.py::render_welcome`. Both JS clients fetch `GET /commands?client=<id>` and route on the entry's `dispatch` field, failing CLOSED with no roster; the TUIs call `CommandFactory.roster()` in-process; Rich's welcome screen and both TUI `/quit` intercepts derive from the registry too (`CommandFactory.names_for_client_action("app.quit")`). **Adding a command means editing ONE `CommandSpec` — never a client-side list.** **Step-5 follow-ups (2026-09-21):** `/q` is now a registered `/quit` alias (Rich + Textual); `/help <cmd>` lists a command's `subcommands`; all five of the former VSCode `LEGACY_INTERCEPTS` (`tools`, `context`, `ls`, `tree`, `checkpoint`) are migrated to factory routing and the legacy mechanism itself — `LEGACY_INTERCEPTS`, `LEGACY_HANDLERS`, the router's `legacy` branch, `handlers/commands.ts`, `handlers/types.ts` — is **deleted** (commit `beffa197`); `/checkpoint clear` now asks first in all four clients (`prompt_quick_pick`, Cancel row first, `--yes`/`--no` for scripted use) and both TUIs consume prompt side effects for the first time — see the guard-test table below and `docs/plan-adr-0007-completion-service.md` §"Step 5 follow-ups" / open owner decision 7. → [docs/decisions/0007-completion-first-class-service.md](docs/decisions/0007-completion-first-class-service.md), [docs/plan-adr-0007-completion-service.md](docs/plan-adr-0007-completion-service.md)

**Structural guard tests — keep these green, and read the failure message; each says what to DO:**

| Test | Rule it holds |
|---|---|
| `tests/test_command_parity_fence.py` (ADR 0007 step 5) | Every `client_action` Python declares for a client is implemented by it AND vice versa (no orphans); no per-name intercept in either JS client. **No shrinking baselines remain** (both retired 2026-09-21, commit `beffa197`): `LEGACY_INTERCEPTS`/`LEGACY_HANDLERS`/the router's legacy branch/`handlers/commands.ts`/`handlers/types.ts` are deleted from VSCode (`FORMER_LEGACY_INTERCEPTS` in the fence is a record of the five names, not a baseline — the tests now assert ABSENCE, e.g. `test_the_legacy_mechanism_stays_deleted`, `test_the_router_has_no_legacy_branch`, `test_a_reintroduced_legacy_branch_is_caught`) and Textual's `"q"` legacy-extra is gone (`q` is a registered `/quit` alias; `test_the_textual_quit_legacy_extra_is_gone` pins it staying gone). `/checkpoint clear` now asks first in all four clients via `prompt_quick_pick` (Cancel row first, `--yes`/`--no`), and `CLIENT_ROUND_TRIP_KINDS` (`prompt_quick_pick`, `prompt_text`) is a new fenced contract — `TestPromptKindsAreConsumedEverywhere` fails if any of rich/textual/web/vscode stops consuming either kind, and each TUI's dispatch path is driven for real rather than its consumer being called directly; **no new literal command catalog anywhere** (a literal naming ≥ 6 registered commands); `SideEffectKind` coverage in both directions, derived from Python |
| `tests/test_consumer_import_surface.py` (ADR 0007 step 5) | Importing the out-of-repo consumer's surface (ppxai-sre's 8 runtime + 4 seam-test-only `ppxai.engine`/`ppxai.config` imports — a hand-pinned, DATED snapshot) loads **zero** `ppxai.commands` modules — measured in a subprocess, with a planted-violation control and a crashed-probe guard so a broken probe cannot read as clean |
| `tests/test_no_new_lazy_imports.py` | No new function-level internal import; no `if TYPE_CHECKING:`; `ppxai/engine/` imports nothing from `ppxai.commands`; `config/` imports nothing from `engine/`; `remote/` imports neither; `common/` imports no higher layer (since 2026-09-28: `common/consent.py` used to import `engine/`, now the engine registers its stripper). Since 2026-09-21 also fences `tests/` itself: a per-file shrinking baseline (`BASELINE_TESTS_DIR`, 129 files / 1,199 function-level `ppxai` imports on 2026-10-23) that fails on growth AND on shrink-without-lowering-the-row |
| `tests/test_provider_registry.py` (ADR 0016 step 3) | `importlib.import_module` is called only at the declared provider load point (`providers._import`) — the one named exception to the no-lazy-imports rule, with a planted-violation control; every table module is in each engine PyInstaller spec's hiddenimports (`ppxai`, `ppxai-server`, `ppxaide`) — a missing one breaks a binary at provider-switch time, not build time; every entry resolves to the same class a direct import yields; importing the engine loads no provider SDK but OpenAI's |
| `tests/test_cheap_import_paths.py` (ADR 0016 step 5) | `import ppxai` / `import ppxai.version` load no engine and no SDK; `EngineClient` is not re-exported from `ppxai`; `ppxai-server`'s probes load neither the Anthropic nor the Google SDK (OpenAI still loads via `engine/search/perplexity.py`, owner decision) |
| `tests/test_no_attribution_trailers.py` (2026-09-21) | No commit after the pinned baseline sha may carry a Co-Authored-By-Claude / `Claude-Session:` / "Generated with [Claude Code]" trailer; `ALLOWED_BY_OWNER` is an owner-only override list. Paired with an opt-in `scripts/git-hooks/commit-msg` pre-commit hook (`git config core.hooksPath scripts/git-hooks`) with its own one-commit override (`PPXAI_ALLOW_ATTRIBUTION=1`) |
| `tests/test_command_alias_collisions.py` | A colliding alias in the shipped roster fails the suite (registration only WARNS, so the declarations are read, not `_aliases`) |
| `tests/test_client_handled_commands_contract.py` | The fail-closed gate precedes every dispatch path; a client-handled command is never POSTed |
| `tests/test_docs_consistency.py`, `tests/test_version_consistency.py` | `docs/lessons/` ↔ README index; version/badge parity |
| `tests/test_app_state_generated_types.py` (2026-09-21) | The VSCode `AppStateFields` TYPE layer is GENERATED, never hand-written: `src/appState.generated.ts` regenerated in memory from `engine/app_state_schema.json` must be byte-identical to the tracked file; every schema field appears in the type and vice versa; the `TYPE_REFINEMENTS` map may only narrow a container (`array`/`object`) field the schema actually declares |
| `tests/test_vscode_schema_guard_behavior.py` (2026-09-21) | The real compiled `schemaGuard.ts` + `appState.ts` run under plain Node: an identical schema is silent; extra server fields are adopted, never warned; a compiled-against field missing/retyped fires exactly one visible warning; a 404/fetch failure never blocks; adoption does not survive a reconnect |
| `tests/test_home_hermeticity.py` (2026-09-21, debt Item 78) | The suite cannot reach the developer's real `~/.ppxai`: no loaded `ppxai` module points into it (empty exemption list, stale-row check), `HOME` was redirected before the FIRST `ppxai` import (ordering guard), nothing had to be rebound after the fact (positive control), and a real `TestClient` session's checkpoint backend aims at the throwaway home (behavioural, name-set difference not counts). Mutation-verified: reverting the redirect fails two of these by name |
| `tests/test_app_state_schema_version.py` (2026-09-21) | `ppxai/engine/app_state_schema.json`'s `"version"` is enforced against the append-only `app_state_schema_history.json`: versions strictly increase, the live schema matches the last row, a past row's pinned fingerprint can't be silently edited, and the bump size (MAJOR/MINOR) must be at least what the field-shape change between two rows demands |
| `tests/test_web_schema_drift_behavior.py`, `tests/test_web_schema_drift_reanchor.py`, `tests/test_schema_diff_cross_language_parity.py` (2026-09-21) | Web's `_checkSchemaDrift()` fetches `GET /schema/app-state` on a reconnect boundary (heartbeat recovery, tab-visible) and never on first load or a plain provider/model switch; `compareAppStateSchemas` (JS) and `schemaGuard.ts`'s `compareSchemas` (TS) are held to identical verdicts + field lists over 10 shared fixtures so the two re-implementations can't drift from each other |

**Capability surface:**
- AppState schema DTO (`engine/app_state_schema.json`) — single source of truth for 4 clients. **Not hand-written mirrors** — `web/shared/app-state.js` and `vscode-extension/src/appState.ts` are the store CLASS; they derive field names/defaults from the schema itself. Web gets `window.APP_STATE_SCHEMA` injected at serve time by `ppxai/server/routes/static.py`; VSCode bundles a build-time copy via `vscode-extension/scripts/sync-schema.js`, pinned byte-identical by `tests/test_app_state.py::TestSchemaDTO::test_vscode_bundled_copy_matches_canonical`. **VSCode's TypeScript TYPE layer is also generated** (2026-09-21, `1953c29c`): `sync-schema.js` now also emits `vscode-extension/src/appState.generated.ts` — the hand-written `AppStateFields` interface it replaced had silently drifted 2 fields behind the schema; never hand-edit the generated file, pinned by `tests/test_app_state_generated_types.py`. And on every (re)connect, VSCode's `vscode-extension/src/schemaGuard.ts` fetches the LIVE server's `GET /schema/app-state` and compares fields against the bundled copy — silent if identical, adopts+logs on extra server fields, one visible warning on a missing/retyped compiled-against field, logs and continues on 404 (never fails closed — state exists before any server does), pinned by `tests/test_vscode_schema_guard_behavior.py`. **Web re-verifies too, since 2026-09-21** (closed `docs/plan-adr-0007-completion-service.md` item 9): `PpxaiApp._checkSchemaDrift()` (`ppxai/web/app.js`) fetches `GET /schema/app-state` on a RECONNECT boundary only — heartbeat recovery and `visibilitychange`→visible, never on first page load (same-process injected schema) or on a plain provider/model switch (`_reanchorFromServer()`'s new `checkSchema` param defaults false there) — and classifies via `ppxai/web/shared/app-state-schema-diff.js::compareSchemas`, a pure JS re-implementation of `schemaGuard.ts`'s classifier held to identical verdicts by `tests/test_schema_diff_cross_language_parity.py` over 10 shared fixtures. Identical is silent; extra-only adopts (`AppState.adoptSchema`, which fully re-derives the field map — web has no compile-time types to lose, unlike VSCode's conservative add-only `adoptFields`) + one `console.info`; incompatible adopts + one chat notice; unverified (fetch fails) is one `console.warn`, nothing blocked. **Schema `"version"` is maintained from `"1.1"` on** (owner decision 2026-09-21) — MAJOR for a field removed/renamed/retyped, MINOR for a field added or its `default` changed, enforced against the append-only `ppxai/engine/app_state_schema_history.json` by `tests/test_app_state_schema_version.py`; `"1.0"` was never bumped across five earlier field-adding commits, so treat it as an unmeasured historical marker. Both run-time guards still decide compatibility on FIELDS, never on `version` — it is reported as context only.
- CompletionProvider engine layer (`engine/completion.py`) — single source of truth for autocomplete BEHAVIOUR; clients are thin glue. Command DATA is not its own: since ADR 0007 step 4 `complete()` takes a required `roster=` (`CommandFactory.roster(<client>)["commands"]`, passed by each caller, already client-filtered), subcommands are read off `CommandSpec.subcommands`, and **`ppxai/engine/` imports nothing from `ppxai.commands`** — fenced at zero by `tests/test_no_new_lazy_imports.py::TestEngineImportsNoCommands`. Command metadata is NEVER restated client-side — `tests/test_command_parity_fence.py` fails any literal naming 6+ registered commands, in JS, TS or Python.
- File upload + multimodal — `/attach` command, `SessionFileStore`, file preprocessing, image validation, VL sidecar, PDF/Excel/PPTX/DOCX tools.
- `/doctor` config advisor — deprecation table, dead/deprecated/new/recommended model scanning.
- VSCode extension bundled via esbuild (v1.18.2) — a ~140 KB VSIX (was 1.1 MB before bundling; ~800 files then, ~16 now); CI has 500 KB size-budget gate.
- **v1 API gateway** (v1.18.3) — `POST /v1/oneshot` is the first stable, semver-versioned external surface; its request/response shape is **byte-identical since v1.18.4**. Internal endpoints (`/chat`, `/command/*`, etc.) and the whole in-development `/v1/agent/*` surface keep evolving. Enrichment is opt-in via `execution.run.grounding` (`off|retrieve|native`, `true` = `retrieve`: search-first through `engine/search/`; `native` = provider-native search) and `execution.run.web_search` (model-triggered `web_search` tool loop), both default off; `tools.web_search.oneshot_grounding` is the superseded key, still dual-read. On v1.19.1 every oneshot — plain or enriched — executes as a `kind=oneshot` registry run; the direct provider path is deleted, but the wire contract is unchanged. See [docs/api-gateway.md](docs/api-gateway.md).

## Test-count expectations

Tests: **8,053 collected on macOS** (2026-12-06, master @ `7c741894`, the code tagged v1.19.6) — **macOS Intel 8,046 passed / 7 skipped / 0 failed in ~130s** (run-to-run spread is host load; debt Item 83 has the measurements. A host can cap `-n auto` with `PYTEST_XDIST_AUTO_NUM_WORKERS`; the macOS dev host uses 6); **Linux (Python 3.10) 8,044 passed / 9 skipped / 0 failed**; the last Windows full-run figure on record is **7,906 passed / 85 skipped / 0 failed** (same commit, Python 3.15.2, `--basetemp` set; every skip a platform gate; Windows collects ~60 fewer (62 on 2026-12-06) mainly because `tests/test_remote_hub.py`'s `KINDS` fixture params drop the `uds` variant on win32 — never collected, not skipped). Both with `uv sync --all-extras` and the default parallel run. The suite runs in parallel by default (`addopts`: `-n auto --dist loadfile`; `-n 0` for a serial run or a debugger) — serial it was ~10 min on macOS and 45 min on Windows. Its end-of-run report counts setup + call + teardown, lists the slowest tests and files, and names tests at least 2x slower than the previous run. Two conftest guards shape the count: **no test reaches the network** (a non-loopback resolve/connect fails the test at teardown, naming the host; opt in with `@pytest.mark.network` or `PPXAI_TESTS_ALLOW_NETWORK=1`; tests that need a reply use the `fake_providers` fixture), and **LibreOffice is hidden** unless a test is marked `@pytest.mark.libreoffice` and `PPXAI_TESTS_ALLOW_LIBREOFFICE=1` is set (3 skips by default). The count is environment-dependent: a base venv without the `[data]`/multipart extras skips the office + upload suites, so the README badge routinely trails it. Windows' extra skips are platform gates — `test_terminal_pty.py` (PTY is Unix-only), symlink cases in `test_filesystem_policy.py`/`test_tool_security.py` (needs Developer Mode), and POSIX signal semantics in `test_shell_tool.py`.

The Playwright specs under `tests/e2e/` are **not** in that count. Most drive a static `file://` harness; `live-app.spec.ts` drives the real web UI against a real `ppxai-server` and is opt-in via `npm run test:live`.

## Test-scope rule for docs-only changes

Owner rule (2026-08-30):

- **Docs-only change** (`docs/**`, `README.md`, `CHANGELOG.md`, `*.md`
  prose): **no test run required** — UNLESS the change touches something
  tooling consumes. Known doc surfaces that ARE consumed and DO need their
  tests: `README.md` version badge / tests-NNNN counter
  (`tests/test_version_consistency.py`), AGENTS.md **or CLAUDE.md**
  structured sections — `DEFAULT_BOOTSTRAP_FILES` is `["AGENTS.md",
  "CLAUDE.md", "INSTRUCTIONS.md"]`, so THIS repo (which has AGENTS.md at
  the root) loads AGENTS.md, while a checkout or user project without one
  loads CLAUDE.md as bootstrap context; after editing whichever file is
  first on that list here, run `BootstrapContext.from_file` on it;
  **`docs/lessons/` — `tests/test_docs_consistency.py` asserts every lesson
  is indexed in the README, that the README names none that are gone, and
  that filenames are kebab-case, so ADDING or RENAMING a lesson needs that
  file run** (editing one's prose does not) — and any doc a script under
  `scripts/` reads (none today;
  the catch-all stays for tomorrow). When in doubt, grep the filename in
  `ppxai/`, `tests/` and `scripts/` first — 10 seconds decides it.
- **Docstring/comment-only code change**: run **syntax + linter only**
  (`python -m py_compile <files>` + `ruff check <files>`); no test run —
  though ruff may still legitimately fail on line length/format. Anything
  that changes executable statements is not docstring-only.

## Installation Locations (CRITICAL)

**IMPORTANT: Follow these exact paths. NEVER use `AppData\Local\ppxai` on Windows.**

| Item | Linux | macOS | Windows |
|------|-------|-------|---------|
| **Binaries** | `~/.local/bin/` | `~/.local/bin/` | `~/.ppxai/bin/` |
| **App bundle** | – | `/Applications/ppxai.app` | – |
| **Config** | `~/.ppxai/ppxai-config.json` | `~/.ppxai/ppxai-config.json` | `~/.ppxai/ppxai-config.json` |
| **API keys** | `~/.ppxai/.env` | `~/.ppxai/.env` | `~/.ppxai/.env` |
| **Data** | `~/.ppxai/` | `~/.ppxai/` | `~/.ppxai/` |
| **Web UI** | `~/.ppxai/web/` | `~/.ppxai/web/` | `~/.ppxai/web/` |

**When deploying:** Windows uses `~/.ppxai/bin/` for binaries; Linux/macOS uses `~/.local/bin/`. The `AppData\Local\ppxai` path exists only as a **search path** for finding binaries, never as an install target.

`~/.ppxai/` subdirs: `bin/` (Windows only), `web/` (with `lib/` and `shared/`), `sessions/` (file checkpoints live at `sessions/checkpoints/<session_id>/`, **not** at the top level), `exports/`, `logs/`, `usage/`.

## Architecture

Layout is discoverable with `ls`: `ppxai/{engine,server,tui,commands,config}` + `vscode-extension/` (see the Key Design Decisions layering below).

**Configuration files:**

| File | Purpose | Git |
|------|---------|-----|
| `.env` | API keys (secrets) | ❌ Never commit |
| `ppxai-config.json` | Provider definitions | ✅ Can commit |

## Development Setup

For uv resolution, Quick Start, Windows Store Python recovery, corporate proxy/TLS, and PyInstaller details, see [docs/dev-setup.md](docs/dev-setup.md).

Quick reminder:
```bash
command -v uv >/dev/null 2>&1 || python scripts/bootstrap.py --all
export UV=$(command -v uv 2>/dev/null || echo ".uv/uv")
$UV sync --all-extras
$UV run ppxai           # Rich TUI
$UV run pytest tests/ -v
```

**File encoding:** UTF-8 **without** BOM. Avoid PowerShell `Out-File` (it adds BOM by default).

## Common Commands

```bash
export UV=$(command -v uv 2>/dev/null || echo ".uv/uv")

# Run
$UV run ppxai                    # Rich TUI
$UV run ppxaide                  # Textual TUI
$UV run ppxai-server             # HTTP server for VSCode
$UV run ppxai-desktop            # Desktop web app

# Test
$UV run pytest tests/ -v

# Build binaries (macOS/Linux)
$UV run pyinstaller ppxai.spec --noconfirm
$UV run pyinstaller ppxaide.spec --noconfirm
$UV run pyinstaller ppxai-server.spec --noconfirm
$UV run pyinstaller ppxai-desktop.spec --noconfirm

# Build VSCode extension
cd vscode-extension && npm run compile && npx vsce package --allow-missing-repository

# Create macOS DMG
bash scripts/create-macos-app.sh
```

If pytest collection fails with `No module named 'blinker'`, exclude TUI tests via the helper in [docs/dev-setup.md](docs/dev-setup.md).

## Release Process

**CRITICAL: Always use the `/release` skill.**

```bash
/release v1.x.x
```

**NEVER manually:** update version files, create git tags, run `gh release create`, or upload assets.

### Files updated by release script

Slimmed in 2026-05. Most files now read from `ppxai.__version__` at runtime, link to `releases/latest`, or use a `<version>` placeholder. `tests/test_version_consistency.py` enforces parity.

| File | Pattern |
|------|---------|
| `pyproject.toml` | `version = "X.Y.Z"` (canonical Python SoT) |
| `ppxai/version.py` | `__version__ = "X.Y.Z"` (runtime SoT) |
| `vscode-extension/package.json` | `"version": "X.Y.Z"` (npm SoT) |
| `vscode-extension/package-lock.json` | typed JSON edit |
| `README.md` | shields.io badge + tests-NNNN |
| `docs/index.md` | shields.io badge |

### Pre-release checklist

1. CHANGELOG entry: `## [X.Y.Z] - YYYY-MM-DD`
2. Release notes: `docs/release-notes-vX.Y.Z.md`
3. Merge feature branch to master
4. `python scripts/validate-release.py vX.Y.Z`

### Release assets (built by CI)

`ppxai-{version}.vsix`, `ppxai-{platform}` (TUI), `ppxai-server-{platform}`, `ppxai-desktop-{platform}`, `ppxai-{version}-macos-arm64.dmg`. Platforms: linux-amd64, macos-arm64, macos-intel, windows.exe.

## GitHub CLI Authentication

Unset both token variables and let `gh` use its own login:

```bash
env -u GH_TOKEN -u GITHUB_TOKEN gh run list --branch <branch> --limit 5
```

PowerShell has no `env -u`:

```powershell
Remove-Item Env:GH_TOKEN, Env:GITHUB_TOKEN -ErrorAction SilentlyContinue; gh run list --limit 5
```

Don't pass `GH_TOKEN=$(cat .github/gh-tokenv.env)`: the file holds a
`GH_TOKEN="…"` line, not a bare token, so `gh` gets that whole line and
answers 401. The file is gitignored; `scripts/release.py` and the build
scripts read it themselves (`source`).

## Key Design Decisions

1. **Layered architecture** — Engine (no UI) → Server (HTTP/SSE) → Clients (TUI, VSCode, Web)
2. **Provider abstraction** — All providers implement `BaseProvider`
3. **Event-based communication** — Engine emits events; clients render them
4. **OpenAI-compatible wire by default** — every provider but two speaks the OpenAI format through the OpenAI SDK; Gemini uses `google-genai` and the opt-in Anthropic provider its own SDK. Each provider module (and SDK) is imported on first use (ADR 0016)
5. **Hybrid config** — Secrets (`.env`) separate from settings (`ppxai-config.json`)
6. **Default chat provider is OpenRouter with `openai/gpt-5.6-luna`** (since 2026-11-21, owner decision; Gemini with `gemini-3.8-flash` from 2026-09-27; `FALLBACK_PROVIDER` in `config/providers.py`). **Perplexity is not a chat provider** (ADR 0015): a `providers.perplexity` block is filtered out in `config/providers.py::_get_providers()`, `set_provider("perplexity")` returns False (never raises, never the generic fallback), `/doctor` reports the leftover. It stays a web_search and grounding backend under `engine/search/` (ADR 0014; default order gemini → perplexity → duckduckgo). The old "built-in providers" rule was already stale (`BUILTIN_PROVIDERS` removed in v1.13.10).
7. **Transactional state management** — checkpoint/commit/rollback for atomic multi-step operations

## ppxaide / Terminal Images

For Textual TUI internals (theme synchronization, key bindings, kitty keyboard protocol, syntax highlighting requirements) and terminal image rendering details, see [docs/ppxaide-impl.md](docs/ppxaide-impl.md).

DO NOT BREAK: key registry in `ppxai/tui/keys.py`, theme sync chain (`watch_theme()` → `get_syntax_theme_for_app_theme()` → `CodeEditor.syntax_theme`), tree-sitter dependencies in `pyproject.toml`, language detection via `EXTENSION_TO_LANGUAGE`.

## vLLM Tool Calling

For Hermes vs Harmony parsers, GPT-OSS quirks, Qwen3/2.5 setup, and the "I'll use X tool" JSON-text issue, see [docs/vllm-notes.md](docs/vllm-notes.md), [docs/vllm-tool-calling-guide.md](docs/vllm-tool-calling-guide.md), [docs/prompt-based-tool-calling.md](docs/prompt-based-tool-calling.md).

## Known Issues

- Gemini may use shell commands for web data instead of native search when tools enabled (accepted behavior).

## Shell wrapper framework (v1.18.5)

Generic JSON-driven framework for transparent CLI wrappers (rtk, time, nice, perf profilers, etc.) on the shell tool. Two integration layers — engine-side rewrite + system-prompt hint — both gated on the wrapper's binary being on PATH. Adding a wrapper is a config-only operation when it fits the `probe` or `always` decision strategy. Code lives at `ppxai/engine/tools/wrappers/`; rtk ships as the canonical first wrapper in `DEFAULT_SHELL_WRAPPERS`. See [docs/shell-wrappers.md](docs/shell-wrappers.md) for the user-facing reference.

## Debug Logging

Default: **off** for fresh installs. Toggle with `/debug-log on|off` (Rich + Textual) or `POST /config/debug-log` (web/VSCode). Persisted to `ppxai-config.json → tui.debug_log` and restored inside `config.initialize()`, so logging is active **before** any client code runs — critical for diagnosing early-startup regressions like silent session-recovery failures.

See [docs/debug-logging.md](docs/debug-logging.md). (Per-host session-recovery-ordering notes live in agent memory, not the repo.)

## Verify, Don't Assume

**Before dismissing an anomaly (warning, error, unexpected output) as "pre-existing", "unrelated", "normal", or "expected to fail", run the actual check that proves it.** Confident-sounding assumptions on this project have repeatedly cost corrective iterations.

Concrete examples:
- v1.18.1 needed 4 retag cycles partly because Linux-vs-Windows test divergence was assumed-equivalent (HOME-includes-tmp_path fallback was Windows-only).
- v1.18.1 streaming felt sluggish — a 100ms tick from 6 weeks earlier *assumed* fine because unchanged.
- PyInstaller binaries shipped without `dotenv` because the build venv was *assumed* to have every `hiddenimport` installed.
- `monkeypatch HOME` was *assumed* to redirect a path that was actually module-load-resolved.
- The 2026-08-09 autouse `_isolate_session_state_pointer` guard (`tests/conftest.py`) was *assumed* to cover the whole suite against writing the real `~/.ppxai/session-state.json` — it covers only the pytest process itself. A spawned `ppxai-server` subprocess (`tests/test_server_smoke_e2e.py`) has its own real `HOME` and kept rewriting the real pointer regardless; an in-process attribute patch cannot reach a child interpreter. Fixed 2026-09-21 by moving `HOME` itself before the first `ppxai` import (debt Item 78, `tests/test_home_hermeticity.py`).

30-second verifications to run before dismissing:
- "Does this fail on master too?" → `git stash`, rerun, restore.
- "Is this output from my edit or pre-existing?" → check timestamps, `git blame`, run against a baseline.
- "Does the file parse?" → run the parser on JUST the section edited.
- "Is the binary actually working?" → `<binary> --version` after every PyInstaller rebuild.

If verification is genuinely impractical, say "I'm assuming X because Y, but haven't confirmed" — make the uncertainty explicit. Trust-but-verify especially applies to: PyInstaller builds, cross-platform test failures, encoding/CRLF behavior, Windows-specific path code, YAML parsing, and anything to do with releases.

**Verify both directions, not just "is there a problem".** When a signal flags X as broken AND when someone pushes back saying the signal is wrong, both readings need the same Tier-2-style verification (production-code-only inbound counts, channel-ratio inspection, source-code grep). Heuristic for graphify-flagged "god classes":

```bash
# Production-code-only inbound count
grep -rc "ClassName" ppxai/ --include="*.py" | grep -v ":0$"

# Channel ratio in the suspect file
grep -cE 'event_bus\.(emit|subscribe)|state\.(on|set|get)' file.py
```

If textual references are <30 across production code AND bus/state/protocol channels carry communication, the class is NOT a god class regardless of whole-repo graphify edge count.

## Shared lessons

`docs/lessons/` holds cross-host, grep-verifiable engineering hazards
and architectural facts that any agent (AI or human) should know
before re-deriving them. Per-host AI memory
(`~/.claude/projects/<repo>/memory/`) does NOT sync; lessons that
belong to the codebase belong in the repo.

**Read [docs/lessons/README.md](docs/lessons/README.md) first** for
the format + promotion criteria. Examples: "MCP is not integrated
despite filename evidence", "ADR 0006 wire validator catches in-block
key regressions".

**When you discover a cross-host engineering hazard during a session**
— meaning the lesson is true on any machine running this repo, a
reader can `grep`/open-a-file to confirm it, AND it changes what a
reader DOES (a different check or default, not "be aware of X") —
propose adding a `docs/lessons/<topic>.md` file in your turn summary. Don't auto-commit;
the user decides whether the lesson is worth the repo's permanent
attention. Per-host preferences and ephemeral session state stay in
per-host memory only.

## Commit Guidelines

- Do NOT include Claude credits or co-authored-by lines.
- **Never commit sensitive information:** tokens, API keys, passwords, hostnames, usernames, file paths with usernames, environment-specific details.
- In PRs and docs, use generic placeholders (e.g. `your-token`, `/path/to/project`).
- Enforced by `tests/test_no_attribution_trailers.py` (release-gate check) plus an opt-in pre-commit hook (`git config core.hooksPath scripts/git-hooks`) — see the guard-test table above.

## graphify

Knowledge graph at `graphify-out/`.

Rules:
- Before answering architecture/codebase questions, read `graphify-out/GRAPH_REPORT.md` for god nodes and community structure.
- If `graphify-out/wiki/index.md` exists, navigate it instead of reading raw files.
- For cross-module "how does X relate to Y" questions, prefer `graphify query "<question>"`, `graphify path "<A>" "<B>"`, or `graphify explain "<concept>"` over grep — they traverse EXTRACTED + INFERRED edges.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).

**Whole-repo god-node ranking is biased by test coverage.** `.graphifyignore` excludes `tests/`, `benchmarks/`, `scripts/`, `examples/`, `docs/archive/` (added 2026-04-29). Without exclusions, `tests/test_tui.py` (4,788 LoC) drove 71-79% of the "god class" edges on `PPXAIDEApp`/`MessageBox`/`ChatView`; the 2026-04-29 measurement was 11.6k → 4.5k nodes (-61%) and it is the *ratio*, not the absolute, that is the durable fact.

**Current graph (re-run 2026-09-20, `bugfix/v1.19.3`): 9,148 nodes, 35,926 edges, 754 communities**, from 279 extracted files (223 under `ppxai/` plus the VSCode/web JS+TS; the 250 files under `tests/` are excluded and the exclusions verified working). The node count roughly doubled since April — that is real growth from v1.18.2 to v1.19.3 (agent platform, `/task` family, four wire handlers, the Anthropic provider), not a broken ignore file. Re-derive these numbers rather than quoting them; `graphify update .` refreshes in ~1 min, AST-only, no API cost.

Current top hubs: `EventType` (898 edges), `Event` (827), `Message` (747), `UsageStats` (622), `SessionManager` (489), `BaseProvider` (486), `CommandResult` (472), `ProviderCapabilities` (465), `SessionFileStore` (419), `CodeEditor` (377). These are architectural hubs, not smells — apply the production-code-only inbound heuristic above before concluding otherwise. Note `BaseTool` and `ToolManagerProtocol` have dropped out of the top 10 since the April list, and ADR 0012's `ProviderCapabilities` has entered it.

**Subtree-build pattern for subsystem analysis.** When the whole-repo graph is too coarse, build a per-subtree graph with a host-local helper (`subtree_build.py <input_path> <output_dir>`; not in the repo: it runs graphify's AST extraction on one subtree). Used in v1.18.2 (`engine`, `server`, `commands`, `vscode`, `tui`) to surface subsystem-internal structure the whole-repo graph hides.

**Don't read whole-repo "god class" rank as architectural smell without verifying.** Apply the production-code-only inbound count heuristic above before concluding. The same trap caught `EngineClient`, `ChatViewProvider`, and `PPXAIDEApp` on `bugfix/v1.18.2`.
