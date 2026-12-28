# Architecture Decision Records (ADRs)

## Index

Status is summarised; the record itself is authoritative.

| # | Decision | Status |
|---|---|---|
| [0001](0001-keys-command-cross-client.md) | `/keys` cross-client behavior | ✅ Accepted — implemented |
| [0002](0002-command-context-three-pattern-split.md) | CommandContext three-pattern split | ✅ Accepted — implemented |
| [0003](0003-agent-platform-architecture.md) | Agent platform architecture | ✅ Accepted — Stage 2 shipped v1.19.0 (T9 container tier deferred) |
| [0004](0004-llm-gateway-features.md) | LLM gateway features | ✅ Accepted — implemented; §4 revised by ADR 0009 |
| [0005](0005-inspection-triplet.md) | Inspection Triplet for runtime observability | ✅ Accepted — implemented |
| [0006](0006-content-block-schema-separation.md) | Engine-internal vs wire content schema | ✅ Accepted — implemented |
| [0007](0007-completion-first-class-service.md) | One command registry: completion, help and the roster from a single declaration | ✅ Accepted 2026-09-21 — implemented (all five steps; shipped in v1.19.3). **Revised 2026-09-20: goal restated (define once, derive everywhere); roster decision changed from AppState push to a `GET /commands` pull endpoint.** **2026-09-21: all six hand-written rosters are gone (steps 3a/3b/4), and step 4 removed the `engine → commands` import — `ppxai/engine/` imports nothing from `ppxai.commands`, fenced at zero by `TestEngineImportsNoCommands`, which replaces the retired `TestEngineCompletionStaysALeaf`. Step 5 closed the SEVENTH roster (`rich/ui.py::display_welcome`, 18 commands out of date) and added `tests/test_command_parity_fence.py` — both-directions action coverage per client, two shrinking baselines, a generic re-added-catalog detector, and side-effect kinds derived from Python.** **Same-day follow-up: the `LEGACY_INTERCEPTS` baseline shrank from five rows to one (`checkpoint`) as `/tools`, `/context`, `/ls`, `/tree` migrated to factory routing; the Textual-`"q"` baseline emptied out as `/q` became a registered `/quit` alias. `checkpoint` stayed pending a cross-client confirmation build for `/checkpoint clear` (owner decided option B 2026-09-21).** **Later the same day (commit `beffa197`): `checkpoint` migrated too and `LEGACY_INTERCEPTS`/`LEGACY_HANDLERS` are deleted, not emptied — `/checkpoint clear` asks first (`prompt_quick_pick`) in all four clients and both TUIs consume prompt side effects for the first time. The parity fence now asserts the mechanism's absence instead of tracking a shrinking baseline.** |
| [0008](0008-cross-tier-cost-and-resource-accounting.md) | Cross-tier cost + shared-resource accounting | ✅ Accepted 2026-09-06 — Option A implemented (`ppxai/usage_events.py`, taps in `engine/task_runner.py` + `engine/session.py`, rollup in `/usage`). **Debt Item 49 closed.** |
| [0009](0009-task-execution-profiles.md) | Task execution profiles + web_search enrichment | ✅ Accepted — all four steps implemented v1.19.1 |
| [0010](0010-config-shape-review.md) | Config shape: three axes | ✅ Implemented v1.19.1 — **clean break**, one deviation from the planned migration |
| [0011](0011-command-taxonomy-streamline.md) | Command taxonomy (`/auto` · `/run` · `/task`) | ✅ Accepted — implemented v1.19.1 |
| [0012](0012-wire-protocol-as-per-model-capability.md) | Per-model facts: one resolution system, wire protocol included | ✅ Implemented v1.19.1 — all four migration steps: unified `ModelFacts`/`ProviderCapabilities` split, `ProtocolHandler` + **four** wire handlers, `wire_protocol` routing, Perplexity on two wires (superseded 2026-09-27 by ADR 0015 — Perplexity was removed as a chat provider, so it no longer routes through a chat wire). **Items 61 + 62 closed.** §6 (Anthropic `messages`) **shipped in v1.19.1**, opt-in and untested against the live API (Item 71). Resolution logic moved from `config/facts_config.py` to `engine/facts_config.py` on 2026-09-20 |
| [0013](0013-ssh-remote-backend.md) | SSH remote backend: a local hub reaching remote ppxai servers | ✅ Accepted 2026-09-29 — implemented, shipped in v1.19.4 (seams S1–S7; S3 remote contract `78e34b8e`; S2 SSH transport, S4 session manager, S5 hub proxy + `/hub/*` API, S6 web client with the SSH Launcher). Phase 6 (owner trial) passed 2026-09-29. Plan: [`../plan-ssh-remote-backend.md`](../plan-ssh-remote-backend.md) |
| [0014](0014-web-search-layer-and-retrieval-grounding.md) | Web search is its own layer; grounding retrieves before the model call | ✅ Implemented 2026-09-27 — `engine/search/` layer, retrieval grounding (default order Gemini → Perplexity → DuckDuckGo, revised same day), web_search tool as an adapter, per-request `grounding` opt-out on `/v1/oneshot` (from ppxai-sre), `grounding.sources` for resolvable `[n]` citations. **Closed 2026-09-28.** Ships in v1.19.3 |
| [0015](0015-remove-perplexity-chat-provider.md) | Remove Perplexity as a chat provider | ✅ Implemented 2026-09-27 — phase 2 of the deprecation; after 0014, same release (v1.19.3, no deprecation window); explicit refusal of leftover config, session-restore notice |
| [0016](0016-load-provider-sdks-on-demand.md) | Load provider SDKs on demand, through the provider factory | ✅ Implemented 2026-10-20 (accepted 2026-10-11), target v1.19.5, all 6 steps — `import ppxai.version` 2.4 s → 0.14 s, `ppxai.server.http` 3.3 s → 1.8 s, SSH-launcher spec 66 s → 38.5 s, suite unchanged; server probes stay ~1.8 s (owner accepted) — prewarm the default provider, drop `from ppxai import EngineClient`, search backends unchanged; registry as data, one `importlib` load point, facts in SDK-free modules, OpenAI wire out of `base.py`, `ppxai/__init__.py` stops re-exporting the engine; amends the no-lazy-imports rule with one fenced exception |
| [0017](0017-parent-owned-server-mode.md) | A parent-owned server mode (`ppxai-server --owned`) | ✅ Implemented 2026-11-01 (accepted the same day), target v1.19.5 — the parent's `PPXAI_API_TOKEN` is required and forced first in the auth chain, no loopback exemption (every route but CORS preflight needs the bearer, `/health` included), binds `127.0.0.1` port 0 and prints one JSON line `{host, port, pid, version}` first on stdout, exits on stdin EOF on POSIX; for tai, which launches the server as its child |
| [0018](0018-runs-know-their-conversation.md) | Runs know their conversation; a result merges once | ✅ Implemented 2026-11-02 (accepted the same day), target v1.19.5 — `RunMeta.session_id` (the conversation name, stamped by the server from the launching client, inherited by sub-agents) and `merged_at`; one registry guard (`claim_merge`) for the HTTP route and the TUI path refuses a wrong-conversation or repeat merge with a structured 409 (`session_mismatch` / `already_merged`); `GET /v1/agent/runs` gains `?session=` and `?status=`; fenced for tai by `tests/test_run_session_contract.py`, `/v1/agent/*` otherwise stays unsealed |
| [0019](0019-one-citation-contract.md) | One citation contract for chat, `/run` and `/task` | ✅ Accepted 2026-11-21 — implementation in progress (steps 1–3 of 6 done); owner chose one engine-owned `Source` type and a per-turn `SourceLedger` that every producer numbers from (retrieval grounding, the `web_search` tool); one shape on every surface (`/v1/oneshot` `grounding.sources` unchanged, additive `RunMeta.sources` + run event, chat `STREAM_END` metadata); sources stored on the message in the transcript, not sent to the model. Numbering across the conversation is recorded, not chosen. Gemini's built-in search grounding: G2, `[n]` markers placed from `grounding_supports` (UTF-8 byte offsets, final text only; live-probed). From tai's report that a grounded `/run` drops its sources |
| [0020](0020-terminals-by-alias.md) | Terminals by alias; a command is typed, never run | ✅ Implemented 2026-11-23 (accepted the same day), target v1.19.5 — `/terminal [alias] [-- command]`; optional `name` on `open_terminal` and `run_shell` (a number from 1, or an RFC 1123 label with a letter; the client keeps the alias map, ppxai stores none); every client types a command and leaves Enter to the user (VS Code `sendText(cmd, false)`, also for the consent dialog's "Run in Terminal"; web `TerminalView.typeText`); HTTP clients get a notification instead of the TUI help. From tai's ADR 0013 |
| [0021](0021-retire-the-terminal-apps.md) | Retire the terminal apps (`ppxai`, `ppxaide`) | ✅ Accepted 2026-12-27, not implemented — both removed in v1.20.0 and frozen until then; server, web app, desktop launcher, VS Code extension, `/v1` and `EngineClient` stay; chat without a desktop is given up |
| [0022](0022-skills-follow-the-agent-skills-standard.md) | Skills follow the Agent Skills standard (one portable `SKILL.md`; claude2ppxai and ppxai2claude converters) | 📝 Proposed 2026-12-28 — owner decided Phase 0 (all six as proposed), not implemented; ppxai's run fields go in `metadata` as `ppxai-*` strings, top-level fields still read, a conflict refuses the skill, `allowed-tools` never a grant, imports start read-only, `/skill ls·check·import·export`; Accepted after the Phase 4 trial. Plan: [`../plan-skill-interop.md`](../plan-skill-interop.md) |
| [0023](0023-task-tools-pre-approve-not-restrict.md) | `/task` tools are pre-approved, not restricted (Claude's `allowed-tools` meaning) | ✅ Accepted 2026-12-28 — not implemented; owner answered O1–O5 as proposed; with no `tools` list a run may use every non-shell tool under a new `execution.task.tool_ceiling`, read-only tools never ask, other tools park in `waiting{consent}` on first use and an approval lasts the run, `disallowed_tools` always wins, sub-agents inherit the parent's lists and approvals, `execution.task.consent.unlisted_tools: ask|deny`; `tools` keeps its exclusive meaning. Amends 0022 points 2 and 4 |

Records 0001–0018 and 0020 are accepted and implemented (0013 shipped in v1.19.4; 0016, 0017, 0018 and 0020 are implemented on `feature/v1.19.5`, unreleased); 0019 is accepted, implementation in progress; 0021 is accepted, not started; 0022 is proposed, not started; 0023 is accepted, not started.
Numbering is sequential — the next record is `0024`.

## About these records

Short, dated records of architecture decisions where the chosen
option is non-obvious or where we deliberately deferred a "proper"
solution. Each record names:

- **Context** — what problem are we solving, what constraints apply
- **Decision** — what we chose
- **Why this and not the alternatives** — the trade-off we accepted
- **Future / proper solution** — what we'd do if/when constraints change
- **Triggers to revisit** — concrete signals that should prompt a re-evaluation

Format: `NNNN-short-slug.md`, lowercase, kebab-case. Numbering is
strictly sequential — never re-number, never re-use.

Records are immutable **once Accepted**. An Accepted record captures
*what we knew when we decided*; to change an Accepted **decision**, write
a new record that supersedes the old one and add a "Superseded by:"
header to the old record. Don't delete or rewrite the history of an
Accepted decision.

**Permitted exception — factual-reality corrections.** Editing an
Accepted record in place is allowed *only* when it corrects the record to
match what actually shipped, without altering the decision: ticking a
deliverables checklist after the work merged, fixing a version label that
slipped during planning (e.g. "v1.19.x" → "v1.18.6"), correcting a path
or filename to the shape that was implemented, or removing a reference to
a stopgap that was ultimately not taken. Mark such an edit with a dated
note (e.g. `Boxes ticked 2026-06-15 to reflect shipped reality`) and
leave the Status unchanged. The test: *would the original deciders
recognize this as the same decision, just described accurately?* If yes,
edit in place; if it changes the decision, supersede instead.

While a record is **Status: Proposed** (or otherwise not yet Accepted)
it is a living draft and **may be revised in place** as the design is
refined — note the revision in the `Date:` line (e.g.
`2026-05-03 (revised 2026-06-15 — MVP design resolved)`). Immutability
binds at acceptance, not at first write: a Proposed ADR hasn't decided
anything yet, so in-place iteration is how a design converges before it
is locked. (This matches established practice — e.g. ADR 0003 and ADR
0006 were both revised in place while not-yet-final.)
