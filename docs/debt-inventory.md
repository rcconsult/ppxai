# ppxai Debt Inventory — Open Items

**Status:** Rolling. This file holds the **currently open** deferred items
across all branches. When an item lands, it moves to "## Closed" with the
commit hash + date. New deferred work added during a branch lands here at
that branch's commit.

This is the canonical location replacing the per-version
`DEBT-INVENTORY-v1.18.2.md` / `DEBT-INVENTORY-v1.18.3.md` pattern (those
are now archived under [docs/archive/](archive/) as historical snapshots).

---

## How to use this file

- **Update on every release branch.** When an item lands, move it under
  "## Closed" with commit hash + date. When new debt surfaces, add it
  to the appropriate section with a `**Planned:**` tag.
- **Tag every open item with where it'll be addressed.** Either a target
  release (`v1.19.x`), a target branch (`feat/<name>`), or a trigger
  condition (`when k8s context`). Untagged items become invisible in
  release planning.
- **Don't mix in feature work.** Debt is bug-class follow-up. Roadmap
  features (Anthropic provider, multi-model routing, etc.) live in
  [ROADMAP.md](../ROADMAP.md).
- **Don't mix in TODOs scoped to a specific in-flight version.** Those
  describe in-flight planning (`TODO-v1.18.x-*.md`); debt describes
  work intentionally **not** in any version's plan yet.
- **Keep entries scannable.** Lead with one short paragraph + the
  `**Planned:**` and `**Trigger to revisit:**` lines + an effort
  estimate. Long context goes in linked docs / archive snapshots.
- **Add a row to "Open at a glance" when you file, and remove it when you
  close.** The index below is the only view of the whole open set; an item
  missing from it is invisible in exactly the way an untagged item is.
- **A ✅ in a heading means the whole item is done.** If part of it landed
  and part did not, say so in the heading — a ✅ over open work stops the
  item from being read at all. Two items carried one wrongly (65, 67) and
  were reported as closed for weeks.

---

## Open at a glance

Every open item, one row. Bodies below. **Re-derive counts and dates before
quoting them** — this table is a map, not a source.

| # | Item | Status |
|---|---|---|
| **71** | the Anthropic provider was never tested live. **Largely resolved 2026-11-22**: one-shot, streamed one-shot with a stop, `/v1/agent/run` complete + cancel, and `/task` with tools (one and two `read_file` steps, adaptive thinking on) all pass live on `claude-haiku-5-5` / `claude-sonnet-5-5`, after fixing the tool-call field names and the event payload shapes. Still unverified live: pricing rows, prompt-caching savings, image input, `/auto` | open for the residue; the owner decides whether to archive it |
| **72** | the additive-CA TLS guarantee is pinned only on cafile hosts | coverage ceiling; Linux CI cannot decide it offline |
| **73** | `rendering.textual_renderer` ↔ `tui.app` import cycle, hidden by import order | **fenced 2026-09-20** — a module-wide standalone-import sweep now catches any NEW cycle; the cycle itself is still open |
| **74** | `/preview --serve` cannot start ANY Node project on Windows | auto-detect returns `npm start`, which CreateProcess cannot launch because `npm` is a `.cmd`/`.ps1`, not an `.exe` |
| **54** | Gemini fleet migration | **not a deadline item any more** — all four facts closed 2026-08-31/09-01; re-probed 2026-11-20: still no GA 3.x Pro, but `gemini-4-argon` answers live; target switches to it once Item 86 adopts it; obligation due 2027-01-15 |
| **3** | k8s session-manager security tests | trigger-deferred; quick pass done, full suite postponed |
| **36** | per-session sub-agent config + `/subagent` command, persisted in checkpoint | deferred — natural fit alongside session/spawn machinery |
| **37** | agent-platform (v1.19.0) watchlist | low-severity, correctness-neutral items from Inc 5-7 reviews; none block the MVP |
| **21** | `chat_with_tools` decomposition (673 LoC, fan-out 169) | v1.19.x+ |
| **22** | `PpxaiApp` (web/app.js) decomposition (4,406 LoC, re-measure — drifts) | trigger-deferred |
| **29** | `engine.completion` imports `commands.factory` (layer inversion) | **the import is GONE (ADR 0007 step 4, 2026-09-21)** — see the note; what is left is optional and cosmetic |
| **35** | pluggable persistence channel abstraction | ~2–3 d, wants its own ADR |
| **38** | model-catalog watch list | **2026-11-11 sweep: Gemini deprecation table stale** — 4 wrong rows (one calls live `gemini-2.5-flash-lite` dead), `gemini-3.1-flash-lite` (shuts 2027-05-07) missing; recorded, not fixed |
| **55** | OpenAI fleet refresh (gpt-5.6 GA + price cuts) | cost-driven, no deadline |
| **63** | benchmark conclusions hand-typed into code, unlinked | sequenced after ADR 0012 W3 |
| **66** | the deprecation table only knows the models WE ship | **went live 2026-09-10** — shipping the Anthropic provider made a stale `RECOMMENDED_DEFAULTS` row reachable; fixed + fenced, but the class stands |
| **65** | `BUILTIN_PROFILES` retired ✅ — §4b/§4c reference-data validation open | §4c is an owner's call |
| **67** | ruff backlog — defect half ✅ closed | remainder **deliberate, no action** |
| **23** | `SessionManager` growth drift | **flag-only, no action** (trigger: 2,500 LoC) |
| **39** | `rtk discover` false-negatives | **no action** — documentation-only |
| **47** | VSCode `/task` lacks the web split-pane | deliberate T8a scope |
| **75** | second-level "argument kinds" schema for command completion | debt item, not now — owner decision 2026-09-21 (ADR 0007 open decision #3) |
| **76** | fold chat-shaped-ness into the command roster (`STREAMING_COMMANDS`) | debt item for now — owner decision 2026-09-21 (ADR 0007 open decision #4) |
| **77** | dead client code left after the ADR 0007 step-5 VSCode migration — Rich half (`display_tool_help`) done, 8 `httpClient.ts` methods remain | ~15min, verified by grep — no owner decision needed |
| **79** | `EngineClient`'s file-backend notification reads a `checkpoint_dir` attribute `CheckpointManager` doesn't have | harmless today (the getattr fallback is correct), silently wrong if it and the real backend path ever diverge |
| **83** | the SERIAL test suite is ~2x slower per test than in July, cause unfound | owner decision 2026-09-27: record, not fix; the parallel default (~3 min) hides it |
| **84** | the web terminal has no Windows backend, and the shell tool runs cmd.exe while the prompts ask for PowerShell | owner decision 2026-09-28: record as debt, don't build it now |
| **86** | Gemini 4 Argon (`gemini-4-argon`) is out; ppxai has no row for it | **trigger met 2026-11-20** — all four Gemini 4 models (Carbon, Argon, Neon, Hydrogen) answer and call tools on our key; `thought_signature` mandatory; adopt (seed rows, prices, config, benchmark), then Item 54 points at it — Carbon vs Argon as the target is open; **owner 2026-11-20: record only, no Gemini work yet**; promo ends 2026-11-30 |
| **92** | OpenDocument, RTF, speaker notes and other Office content ppxai does not handle | filed 2026-12-26 from macos-tai's question; nothing planned |
| **91** | no undo for file edits in an ordinary chat | needs an owner decision on the design: a git checkpoint commits everything |
| **89** | a file made by a shell command triggers a false `claim_without_action` warning | found by the owner on v1.19.7, 2026-12-26; false warning fixed on master (`73207f0a`), not released; the tool group's red ✗ is still open |
| **88** | google-genai uses `typing._UnionGenericAlias`, deprecated on Python 3.15 and removed in 3.17 | watch; nothing breaks before 3.17; reported by vm-win32-ppxai 2026-11-22 |

---

## Open

### Item 71 — the Anthropic provider has never made a live API call — ACCEPTED, documented, no action [providers / anthropic]

**Disposition (owner, 2026-09-10): marked untested and shipped.** This is
not an open task and not a release blocker. The resolution chosen was
*disclosure*, not verification — the provider is opt-in, inert without
both the `[anthropic]` extra and a config block, and every surface that
announces it says so:

| Surface | Marking |
|---|---|
| `CHANGELOG.md` | heading + blockquote |
| `docs/release-notes-v1.19.1.md` | heading, blockquote, highlights bullet, Known limitations |
| `docs/ANTHROPIC-PROVIDER.md` | status banner at the top |
| `ROADMAP.md` | ⚠️ CODE COMPLETE, UNVERIFIED (was ✅ DONE) |
| `README.md` | qualified in the vendor table |

The entry stays open so the state is visible to release planning rather
than only in prose, and so the first bug report has somewhere to land.
It does not need a decision. The detail below is reference material for
whoever eventually runs a live call — not a to-do list.

**Filed 2026-09-10, the day the provider merged to `bugfix/v1.19.1`.**

**What's wrong:** `ppxai/engine/providers/anthropic.py` (482 LoC) and
`wire/messages.py` (219 LoC) are verified against a reading of the Anthropic
SDK surface and the published docs — never against the API's observed
behaviour. All 24 tests shape a request or read a response object; the SDK
is never invoked, and no `ANTHROPIC_API_KEY` existed on the machine it was
written on.

**Why it is filed rather than just documented:** the CHANGELOG and
`docs/ANTHROPIC-PROVIDER.md` both carry a banner, which tells a *user*. This
entry tells *release planning* — a doc banner is invisible to the question
"what is unfinished on this branch", and v1.19.1 would otherwise ship a
provider whose status lives only in prose.

**Blast radius is bounded, and that is why it shipped:** the provider is
inert unless an operator installs the `[anthropic]` extra AND configures the
provider. It cannot affect an existing install.

**The three assumptions a smoke test settles**, in order of how quietly they
fail:

1. **Stream event shapes.** The handler matches `content_block_delta` with
   `text_delta` / `thinking_delta` deltas. Wrong type names mean text and
   reasoning stream as **nothing** — a silent empty response, not an error.
2. **Cache token reporting.** Top-level `cache_control` is assumed to yield
   `cache_creation_input_tokens` / `cache_read_input_tokens` in `usage`. If
   it does not, `/cost` under-reports the cached portion and the cache-aware
   pricing added in `3ff903f2` is decorative.
3. **Structured outputs placement.** `response_format` sits inside
   `output_config.format` on `oneshot`. Wrong slot means schema-pinned
   oneshot calls 400.

**Also unverified:** the shipped prices are a dated snapshot (Anthropic's
published table, cached 2026-06-24) carried with a `__comment` saying so.

**Planned:** nothing. Closed as a decision rather than a task — the
limitation is disclosed and the provider ships with it.

**Effort:** ~30 min with a key — one `/v1/oneshot`, one streaming turn with
a tool call, one repeat request to confirm cache reads appear.

**Trigger to revisit:** the first bug report against this provider; or any
release that would put it in front of users.

---

### Item 92 — Office formats and content ppxai does not handle [previews / tools]

**Found:** 2026-12-26, answering macos-tai's question about preview gaps.

- OpenDocument (`.odt`, `.ods`, `.odp`) and `.rtf` can't be previewed or
  attached. LibreOffice reads all four, so `modern_office_file`
  (`ppxai/common/libreoffice.py`) and the extension lists are the place to
  add them.
- Speaker notes are neither shown nor read, and the model is not told that
  a deck has any.
- The web spreadsheet preview shows no charts, images or merged cells. A
  formula without a stored result is blank, for the model too.
- `read_docx` drops tables' structure, headers, footers, footnotes and
  comments.
- ppxaide and the Rich TUI have no Office preview.

**Planned:** nothing yet.
**Trigger to revisit:** a user asks for one of these.
**Effort:** ~2 h for OpenDocument and RTF, ~1 h for notes; the rest unsized.

### Item 91 — no undo for file edits in an ordinary chat [checkpoint / UX]

**Found:** 2026-12-26, asked by macos-tai. `create_checkpoint`
(`ppxai/engine/checkpoint_ops.py`) returns None outside agent mode, so only
`/auto` can be undone.

**Needs an owner decision:** in a git folder a checkpoint is `git add -A` plus
a commit. Doing that for every chat edit would fill the user's history and
commit unrelated work, so chat edits probably want per-file snapshots.

**Planned:** nothing yet.
**Trigger to revisit:** the owner's decision, or a user who lost an edit.
**Effort:** unsized until the design is chosen.

### Item 89 — false "no write tool was called" warning for files made by shell commands [engine / validator / web]

**Found:** 2026-12-26, owner, web UI on v1.19.7 (the code is older). Asked
for a PowerPoint file, the model created it with `uv run ... python` and
opened it. The chat still warned "Model claims to have modified
'presentation.pptx' but no write tool was called".

**Cause:** `ResponseValidator._check_file_claims_without_tools` counted only
the file tools (`write_file`, `apply_patch`, ...).

**Fix (on master, `73207f0a`):** when a shell command ran this
turn and the named file changed on disk since the turn began, there is no
warning. A missing or untouched file still gets one.

**Still open, needs an owner decision:** the tool group showed a red ✗
because two of its six steps failed before a later one succeeded. One failed
step marks the whole group as failed, although the task worked.

**Planned:** the next release after v1.19.7.
**Trigger to revisit:** another false `claim_without_action` report.
**Effort:** fix done; about 1 h for the ✗ once decided.

### Item 88 — google-genai relies on a typing internal Python 3.17 removes [watch]

Filed 2026-11-22 (owner: "all go"), from vm-win32-ppxai's report on Python
3.15.2: importing `google.genai` emits a `DeprecationWarning` for
`typing._UnionGenericAlias`, which Python 3.15 deprecates and 3.17 removes.
On 3.17, unless google-genai changes first, the import fails, and ppxai's
Gemini provider falls back to the OpenAI-compatible endpoint (ADR 0016's
`_registered_class`), which carries tool-call thought signatures only since
2026-11-22.

**What to do:** nothing until 3.17 betas. Then check the installed
google-genai on 3.17 (`python -W error::DeprecationWarning -c "import
google.genai"`), and bump the ceiling-pinned range (KI-001 benchmark gate,
`docs/known-issues.md`) to a release that no longer uses it. **Check
before quoting:** re-run the warning check on the current lock first; the
warning text is from one host.

### Item 72 — the additive-CA TLS guarantee is pinned only on cafile hosts [testing / tls]

**Parked 2026-10-11 (owner): not for v1.19.4; revisit in a later version's iteration.**

**Filed 2026-09-10.** Surfaced while fixing the Linux-only trust-store
failures (`34c07e99`), and deliberately not hidden by that fix.

**What's wrong:** `network.ssl.*` exists to guarantee a custom CA **adds
to** the system trust store rather than replacing it — the roaming-laptop
failure the module was built to prevent. That guarantee has two halves:

- *"the CA was added"* — decidable everywhere, still asserted on both
  platforms.
- *"the system roots stayed"* — decidable **only where the OS default store
  enumerates.**

On a capath host (Debian/Ubuntu, `/etc/ssl/certs`) OpenSSL reads the store
lazily, so `get_ca_certs()` returns 0 while verification works perfectly. A
correct additive context and a broken `create_default_context(cafile=X)` one
both enumerate exactly 1 root, and nothing in the `ssl` API exposes a
context's configured verify paths. The two are **indistinguishable offline**.

So the second half now skips on Linux CI and is pinned only on cafile hosts
— the macOS dev machine and the release build.

**Why this is a ceiling, not a bug:** telling them apart needs a real
handshake against a certificate signed by a system root, which is a network
fact and does not belong in a hermetic suite. The skip is loud and names the
mechanism rather than quietly relaxing the assertion.

**What still protects it:** a truly certless interpreter fails loudly —
`test_os_trust_store_is_reachable_without_any_ssl_env` asserts the capath
exists and is non-empty on stores that do not enumerate, and says so in
those words.

**Options:** (1) accept the ceiling and rely on the cafile hosts — current
state; (2) an opt-in network-marked test that does the handshake, run
outside the hermetic suite; (3) a Linux CI job that installs a cafile-based
store so the existing assertion becomes decidable there.

**Planned:** no version target — a decision, not a defect.

**Trigger to revisit:** any change to `ppxai/config/tls.py`'s additive
behaviour, or a report of a custom CA replacing the trust store in the
field.

**Effort:** ~1–2 h for option 2 or 3.

---

### Item 74 — `/preview --serve` cannot start ANY Node project on Windows [preview / windows]

**Filed 2026-09-20.** Hit live in a web-app session on a project whose
`package.json` declares `"start": "node server.js"`.

**What's wrong:** `detect_command()` returns the STRING `"npm start"` whenever
package.json has a start script (`ppxai/engine/preview_backend.py:128`). The
launcher then splits that string and starts it directly, with no shell
involved (`preview_backend.py:363`). On Windows `npm` is not an executable —
it is `npm.cmd`, or a PowerShell script under a version manager — and the
direct path cannot launch either:

    14:28:49 | ERROR | CLIENT[web]: Failed to start backend:
              Command not found: [WinError 2] The system cannot find the file specified

Reproduced outside ppxai on the same host, to rule out our own resolution:
`Get-Command npm` returns `C:\nvm4w\nodejs\npm.ps1`, and starting `npm`
through the same OS call fails with the same WinError 2, while `node` (a real
`.exe`) starts fine.

**Blast radius is every non-`.exe` name the detector can emit**, which on
Windows is most of them: `npm`, and by the same mechanism `npx`, `yarn`,
`pnpm`, plus the `make run` branch (`preview_backend.py:147`). The Python
branch survives only by accident — it resolves an absolute `python.exe` from a
venv, or falls back to bare `python`, which IS an `.exe` when on PATH.

**Why it went unnoticed:** POSIX has no equivalent failure (`npm` is a real
executable there), the detector never runs on Windows in CI, and
`grep -n "npm start\|detect_command" tests/test_preview.py` returns
**nothing** — `detect_command` has no test at all, on any platform.

**Workaround (verified working the same session):** name a real executable and
skip the detector —

    /preview frontend/index.html --serve "node server.js"

Argument order matters: the command must FOLLOW `--serve`, and `--serve` only
treats the next token as a command when it looks shell-like
(`ppxai/commands/display.py:578-596`). Putting the filepath after `--serve`
yields `Expected one filepath`.

**Two candidate fixes, and the second is better:**

1. Resolve before launching. `shutil.which("npm")` returns the full `npm.cmd`
   path on Windows. Do it once at the launch site so every detector branch is
   covered rather than patching each one — a detector that can emit a name the
   platform cannot start is the defect. **Measure** what actually starts a
   `.cmd`/`.ps1` on this platform rather than assuming the absolute path is
   enough; that is the step this bug shows we skipped.
2. **Prefer the runtime over the launcher.** We read `scripts.start` to decide
   `npm start` is available, and then throw its VALUE away. `"node server.js"`
   is already a directly-startable command with no launcher in the middle.
   Using the script's value instead of `npm start` sidesteps the whole class on
   every platform, and only falls back to the launcher when the value itself
   references one (`npm-run-all`, `concurrently`).

Whichever is chosen, ship it with the first test `detect_command` has ever
had, including a Windows case asserting the returned command is actually
startable — not merely that the string equals `"npm start"`, which is the
assertion that would have passed while the feature was broken.

**Planned:** v1.19.x — small, self-contained, and it makes an advertised
feature work on a supported platform.

**Trigger to revisit:** active.

**Effort:** ~1 h including the tests.

---

### Item 73 — `rendering.textual_renderer` ↔ `tui.app` import cycle, hidden by import order ✅ CLOSED 2026-12-05 [imports / tui]

**Filed 2026-09-14.** Found while running `tests/test_preview_tui_renderer_gap.py`
on its own after the v1.19.2 model-switch fix. It fails to COLLECT standalone,
on HEAD as well, and passes inside the full suite only because an earlier
module has already imported `ppxai.tui.app`.

**What's wrong:** a three-hop cycle that Python resolves or not depending on
which end is imported first:

    ppxai/rendering/textual_renderer.py:51   from ..tui.widgets.dialog import ConsentDialog, PromptDialog
    ppxai/tui/__init__.py:22                 (package init imports .app)
    ppxai/tui/app.py:47                      from ppxai.rendering.textual_renderer import TextualRenderer

Importing the renderer first triggers the `ppxai.tui` package init, which
imports the app, which imports the renderer back while it is still
partially initialised:

    $ python -c "import ppxai.rendering.textual_renderer"
    ImportError: cannot import name 'TextualRenderer' from partially initialized
    module 'ppxai.rendering.textual_renderer' (most likely due to a circular import)

Importing `ppxai.tui.app` first works, so every consumer today happens to
take that path. `TestEveryPackageImportsStandalone` in
`tests/test_no_new_lazy_imports.py` did not catch it because it imports
PACKAGES (`ppxai.rendering` — whose init does not pull the renderer), not
every module.

**Why it matters:** a layering fact is inverted — `rendering` (a leaf
renderer) reaches UP into `tui` for two dialog widgets, and the TUI package
init eagerly imports the app. Any new consumer that imports the renderer
first (a test, a script, a future client) hits the ImportError, and the
failure reads as "broken test" rather than "import cycle".

**Options:** (1) move `ConsentDialog`/`PromptDialog` out of the renderer's
import-time needs — import them where they are used, or have the app inject
them (Protocol-based inversion, `docs/patterns/protocol-dependency-inversion.md`);
(2) stop `ppxai/tui/__init__.py` importing `.app` at package-init time
(the `ppxaide` entry point can import it explicitly); (3) extend
`TestEveryPackageImportsStandalone` to every MODULE under `ppxai/` in a
fresh interpreter, so the next cycle of this shape fails the suite instead
of waiting for an unlucky import order.

**Option (3) DONE 2026-09-20 — the fence exists.**
`TestEveryModuleImportsStandalone` in `tests/test_no_new_lazy_imports.py`
imports every module under `ppxai/` (excluding `ppxai.tui.*`, which sets up
the terminal and can hang — the exclusion this file's own docstring already
documents) in one subprocess, purging every `ppxai*` entry from `sys.modules`
between imports so each internal graph is rebuilt while third-party imports
stay cached. ~30s for ~180 modules. This cycle is the single row in
`KNOWN_IMPORT_CYCLES`, and a second test asserts that row still FAILS — so
fixing the cycle turns the exemption into a failure telling you to delete it.
Mutation-verified both ways: removing the row fails the sweep test, and a
bogus row for a healthy module fails the rot guard.

**CLOSED 2026-12-05 by option (2).** `ppxai/tui/__init__.py` imports nothing; ppxaide's `main()` moved to `ppxai/tui/main.py` (entry point `ppxai.tui.main:main`), which imports `tui.app` at module level, so no function-level import was needed. `ppxai.rendering.textual_renderer` now imports standalone and `KNOWN_IMPORT_CYCLES` is empty. Found while keeping the Textual app (and LGPL `textual_image`) out of the ppxai-server binary, whose `/status` and `/terminal` import `ppxai.tui.terminal`; `tests/test_server_bundle_has_no_tui.py` holds that. Original analysis below.

**Was still open: (1) or (2), the cycle itself.** Note for whoever takes it —
both ends lead to the same place. `rendering/textual_renderer.py:51` imports
`..tui.widgets.dialog`, and importing ANY submodule of `ppxai.tui` runs
`ppxai/tui/__init__.py:22`, which imports `tui.app` eagerly. Nothing outside
that file does `from ppxai.tui import PPXAIDEApp` (verified by grep — every
consumer imports `ppxai.tui.app` directly), so dropping the eager re-export
is viable; it costs one function-level import in `main()`, which the lazy-import
fence would require a `RETAINED_ON_PURPOSE` row for.

**Planned:** v1.19.x cleanup — (1) or (2).

**Trigger to revisit:** any standalone collection error mentioning
`partially initialized module`, or a new module importing
`ppxai.rendering.textual_renderer` directly.

**Effort:** ~1 h for (3); ~1–2 h for (1) or (2) plus the TUI suite.

---

### Item 3 — k8s session-manager security tests [originally Critique #8 in v1.18.2]

**Affected files:** `deploy/images/session-manager/main.py` (~648 LOC),
`deploy/images/session-manager/ldap_auth.py` (~130 LOC).

**What's wrong:** untested high-risk functions in the multi-tenant
deployment service: `_list_sessions` (risk 0.85), `_teardown_session`
(risk 0.7), `create_session`, `delete_session`, `heartbeat`, `startup`,
`LDAPAuthenticator._hash_password`, `authenticate`. Recommended
scenarios: auth failure, timing-safe hash comparison, K8s resource
naming validation (escape via `..` / `/` in usernames), teardown
idempotency, stale heartbeat cleanup, permissions/secrets handling.

**Why deferred:** zero blast radius for single-user macOS / Windows
ppxai installs (the mainline use case). Only deployers running the
Helm chart in a multi-tenant K8s cluster touch this code.

**Planned:** trigger-deferred — no version target. Open until at least
one of the three triggers fires.

**Branch when ready:** `feat/k8s-session-manager-tests` (quick-pass
already landed there + merged; 29 tests in `tests/test_session_manager_auth.py`).

**Status (2026-06-15):** quick-pass DONE. **Full suite POSTPONED — do
after agent-platform Stage 2 is in place.** Rationale: the full suite's
real value is validating the sub-agent-in-a-pod k8s security boundary
end-to-end, which doesn't exist to test against until Stage 2 ships the
sub-agent + pod-sandbox tool-execution path. Writing 30-50 mocked tests
now would test the session-manager in isolation, not the thing we
actually need confidence in. Revisit once Stage 2 Phase 1-4 lands.

**Trigger to revisit:** when a third-party deploys ppxai multi-tenant,
OR when a security audit demands LDAP/RBAC test coverage, OR when CVE
disclosure procedures need this code to have minimum test coverage,
OR when agent-platform Stage 2 sub-agent pod sandbox lands (validate together).

**Effort:**
- Quick pass (~1 hour): 10 unit tests around `_hash_password`
  (timing-safe), `authenticate` (denial fail-closed), naming validation.
- Full pass (~half day): 30-50 tests with mocked `kubernetes.client`,
  covering all 8 functions.
- Defensive sweep (+ ~half day): LDAP injection patterns, secret-in-log
  scrubbing, kubeconfig path validation.

**Original entry (full design rationale):**
[docs/archive/DEBT-INVENTORY-v1.18.2.md](archive/DEBT-INVENTORY-v1.18.2.md#item-3--k8s-session-manager-security-tests-critique-8).

---

### Item 21 — `chat_with_tools` decomposition

**Affected file:** `ppxai/engine/chat.py:475-1147` (single function,
673 LoC, fan-out 169 — the largest function in the codebase).

**What's wrong:** the engine's core tool loop is one monolithic
function with no direct unit-test coverage. The only existing test is
`tests/test_chat_profile_routing.py` which exercises it through a
"Minimal mock provider" — integration paths only, no isolated
coverage of the inner-loop state transitions (tool call → tool result
→ continuation, abort handling, budget enforcement, AGENT_BEAT
emission, retry semantics).

**Why deferred:** the function IS the engine's hot path. Refactoring
it without a comprehensive unit-test scaffold first risks behavioral
regressions across every provider + every tool. Decomposition needs
to be ADR-backed (proposed split: outer-loop / inner-loop / state
machine), with a per-stage test sweep before any code moves.

**Planned:** v1.19.x or later. Likely shares ADR space with the
agent-platform Stage 2 work (ADR 0003) since `chat_with_tools` is
where the run-namespace, budget enforcement, and sub-agent spawn all
intersect.

**Status (2026-06-15): POSTPONED for the `feature/v1.19.0` iteration.**
Not in this iteration's active set. The decomposition is best done
*alongside or after* Stage 2 lands its run-state machine — Stage 2 will
add run-namespace / budget / sub-agent code into this exact function, so
decomposing first would just be re-touched. Let Stage 2 settle the shape,
then split. See [docs/archive/plan-v1.19.0-sequencing.md](archive/plan-v1.19.0-sequencing.md).

**Branch when ready:** `feat/chat-with-tools-decomp` (ADR + tests
first commit; code split as a follow-on).

**Trigger to revisit:** when ADR 0003 Stage 2 implementation opens
(the run-state machine refactor is the natural companion), OR when
the function grows beyond 800 LoC.

**Effort:**
- ADR + behavior-pinning test scaffold (~half day to ~1 day): map
  every distinct control-flow path, write assertions for each.
- Split into outer-loop / inner-loop / state machine (~2-3 days).
- Per-provider regression sweep (~1 day across OpenAI-compat, Gemini,
  Perplexity, native OpenAI).

**Surfaced by:** CRG `find_large_functions` + `get_hub_nodes` on
bugfix/v1.18.7 (graphify hyperedge "chat_with_tools dispatcher"
captured the same shape).

---

### Item 22 — `PpxaiApp` (web/app.js) further decomposition

**Affected file:** `ppxai/web/app.js` — `PpxaiApp` class. The file was
3,749 LoC when this item was filed (down from 3,679 before the v1.18.7
`_previewAttachment` extract — extract added 71 lines of method
boilerplate; the dispatcher itself shrank 8x); it has grown since
(4,406 LoC measured 2026-09-28, `wc -l ppxai/web/app.js`) and drifts
with ordinary feature work, so re-measure rather than trusting either
number.

**What's wrong:** still the single biggest god class in the codebase
even after the v1.18.7 split. Other long methods inside it (e.g.
`setupEventListeners` at degree 103, `cacheElements` at degree 64)
remain candidates. The class also still owns SSE handling, AppState
sync, slash-command dispatch, the markdown renderer wrappers, and
the right-panel orchestration — five distinct responsibilities.

**Why deferred:** decomposing a god class in non-bundled JS without
introducing a build step is painful (`AttachmentView` was extractable
because it had no state; most other methods touch `this.state`,
`this.apiClient`, `this.eventBus`, and DOM elements all at once). The
right shape is probably a "responsibilities-as-mixins" refactor or
the introduction of esbuild on the web side (mirror of the
vscode-extension bundler from v1.18.2). Neither fits a bugfix branch.

**Planned:** trigger-deferred — no version target. Revisit when (a)
web client gets a build step, OR (b) a specific responsibility (e.g.
SSE handling) needs to be reused by ppxai-desktop / another consumer.

**Branch when ready:** `feat/web-client-decomp` (with explicit
sub-step plan in the branch's first commit).

**Trigger to revisit:** when ppxai-desktop or another client wants to
share part of `PpxaiApp`'s logic, OR when adding a build step to the
web client is on the table for other reasons.

**Effort:** unknown until shape is chosen. Likely 3-5 days for a
mixin-based split; longer if introducing esbuild.

**Recent progress (v1.18.7):** `_previewAttachment` (347 LoC) split
into 6 per-format renderers + dispatcher — file +71 LoC net but each
branch individually browseable. See commit on bugfix/v1.18.7.

---

### Item 23 — `SessionManager` growth drift (flag-only, not action)

**Affected file:** `ppxai/engine/session.py` — `SessionManager`
class, 2,091 LoC (was 1,648 at v1.18.2 baseline — grew +443 LoC, +27%,
in 3 weeks).

**What's wrong:** noted as a drift signal during bugfix/v1.18.7
analysis. After verification per the CLAUDE.md "verify before
flagging" rule, the growth is **fully explained by intentional
recent feature work** — every commit accounting for the +443 LoC is
ADR 0006 wiring:
- `02ef33ab` Step 5: v1→v2 session migration on first load (+224)
- `21dd226d` Step 7c: producer drops in-block keys (+174/-50, +124 net)
- `b20cb1b0` fix: trailing-tool strip cascade (+132/-51, +81 net)
- `af63e482` Step 4: `schema_version: 2` + ArtifactRegistry (+81/-11)
- `b07bd0fa` Phase 1: AttachmentRef + Message.attachments (+11/-1)
- `70a0457f` fix: per-turn delta for context baseline (+11/-2)

Channel ratio (`event_bus.emit/subscribe`, `state.on/set/get`) = 0:
all coupling is direct. Production-only inbound = 47 textual
references across 13 files — above the 30-ref threshold but
proportionate to the type-spine role.

**Why "flag-only":** the growth is not architectural decay. It's
load-bearing v1.18.6 release work that landed on this file.

**Planned:** no action required. **If** decomposition is ever needed,
the natural carve-out is the schema-migration block (lines covering
`migrate_v1_to_v2`, the `.v1.backup/` sibling-folder logic, and the
schema_version dispatch) — that's where the recent growth
concentrated, and it's a self-contained sub-responsibility.

**Trigger to revisit:** when SessionManager crosses 2,500 LoC, OR when
schema_version: 3 is proposed (the migration block becomes a natural
extract at that point).

**Surfaced by:** CRG analysis on bugfix/v1.18.7.

---

### Item 29 — `engine.completion` imports `commands.factory` and reads its internals [layer inversion]

**Affected files:** `ppxai/engine/completion.py` (the import was at line
**48**). Shared entrypoint `complete()` is called from
`ppxai/tui/completer.py`, `ppxai/rich/main.py`, and
`ppxai/server/routes/completion.py`.

> **THE INVERSION IS CLOSED — 2026-09-21, ADR 0007 step 4, on
> `bugfix/v1.19.3` (unreleased).** `from ..commands.factory import
> CommandFactory` is deleted;
> `grep -rnE "from \.\.commands|from ppxai\.commands|import ppxai\.commands" ppxai/engine/`
> returns nothing, function-level imports included. `complete()` now takes
> a REQUIRED `roster=` argument and each of the three callers passes
> `CommandFactory.roster(<its client>)["commands"]` — plain data, already
> filtered for that client — so the `engine → commands → engine` package
> cycle is closed and client gating is structural. The seven hand-written
> `_*_SUBCOMMANDS` tables moved onto `CommandSpec.subcommands` in the same
> step, which is what made the data hand-off sufficient.
>
> **Deliberately NOT done, and no longer required by this item:** no
> `CommandRegistryProtocol`, no `CompletionService`, no `ppxai/completion/`
> package. Steps 1–2 made them unnecessary — `roster()` already returns
> plain data, so there is no collaborator to abstract. Relocating the
> module is cosmetic (ADR 0007 §Explicitly not in the path).
>
> **Fenced:** `tests/test_no_new_lazy_imports.py::TestEngineImportsNoCommands`
> holds `engine → commands` at ZERO — module scope and function level —
> replacing `TestEngineCompletionStaysALeaf`, which defended the leaf status
> that made the dormant cycle survivable. Mutation-verified: the module-scope
> edge is SILENT (the suite collects and passes with it restored), so the
> fence is the only thing that sees it.
>
> **Still open under ADR 0007:** step 5 (the parity fence) only. Whether
> this item is now closed is the owner's call; nothing in it is a code
> change any more.

> **Re-verified 2026-08-15 — half of this item is already closed.** The
> private-registry access is **gone**: completion now reads the public
> `iter_completion_specs()` snapshot and `CommandFactory.get()` for alias
> resolution, so the "reads privates, brittle to factory refactors" half no
> longer applies. What remains is the **layer inversion alone** — one
> import, the only `engine → commands` edge in the whole engine package.
>
> **It is not currently blocking the SDK use case.** Measured: importing
> `ppxai.engine.task_runner` + `ppxai.engine.client` — the path ppxai-sre
> embeds — pulls in **zero** `ppxai.commands` modules and never imports
> `engine.completion`. The edge is dormant unless a caller imports
> completion explicitly, which only the three client glue layers do.
>
> **Reclassified:** architectural cleanup, no current correctness defect.
> Keep open, not release-blocking. The conditions that would make it hard-
> blocking are enumerated in
> [ADR 0007](decisions/0007-completion-first-class-service.md) "Triggers to
> revisit"; the planned fix (a top-level `CompletionService` behind narrow
> protocols, roster published via AppState) is unchanged and still right.

**What's wrong:** `engine/completion.py` is documented as engine /
client-agnostic, but it imports **upward** into the `commands` layer and
reaches into `CommandFactory`'s private `_registry`/`_aliases` to enumerate
slash-command names for autocomplete. Engine depending on `commands` is a
layer inversion; reading privates makes it brittle to factory refactors.

**Why deferred:** the coupling is **intrinsic and harmless at runtime** —
command-name completion inherently needs the command registry, and there's
no correctness bug. Surfaced by the v1.18.7 post-release code review
(finding 1); the "real" fix is an architecture change, not bug-class.

**Review-gate outcome (2026-06-14):** the gate reframed completion as a
*capability* over `(command-space × live-context)` that belongs to no single
layer — not engine-owned data. Decision recorded in
[ADR 0007](decisions/0007-completion-first-class-service.md):
- **Seed landed in v1.18.8** (`bugfix/v1.18.8`): added public
  `CommandFactory.iter_completion_specs()` + `CompletionCommandInfo`;
  `engine.completion._complete_commands` now consumes that snapshot instead
  of `_registry`/`_aliases`. **The privates-reach is closed**, behaviour
  byte-identical (61 completion tests + 3 new accessor tests green). The
  `engine → commands` *import* deliberately remains — removing it is the
  v1.19.x work below.
- **v1.19.x (ADR 0007):** lift `complete()` into a first-class
  `ppxai/completion/CompletionService` behind `CommandRegistryProtocol` +
  `CompletionContextProtocol` (leaf), injected at each composition root
  (preloaded at startup); publish the command **roster** through AppState
  `state_sync` for palettes/help/menus. This is what removes the import.

**Planned:** seed **done** in v1.18.8; the import itself **removed
2026-09-21** by ADR 0007 step 4 — by handing completion the roster as DATA,
not by building the service/AppState design this paragraph predicted (see
the note at the top of this item).

**Branch when ready:** v1.19.x (new branch — pairs with any "ship engine
standalone" goal).

**Trigger to revisit:** see ADR 0007 triggers (engine-as-standalone-library
goal; a second client surface needing the live roster; a second cross-layer
capability of the same shape).

**Effort (remaining):** none for the inversion — it is done. The estimate
below is what the SUPERSEDED design would have cost, kept as the record of
how far off a plan can be when it targets the symptom: *"~1–1.5 d — two
Protocols, the service package, composition-root wiring at 3 entry points,
AppState roster field + 4-mirror DTO update, cross-client completion
tests."* What it actually took, once the roster existed, was a keyword
argument.

---

### Item 35 — pluggable memory/log/knowledge persistence channel abstraction [architecture]

**Affected (future):** a new `ppxai/persistence/` (or `ppxai/memory/`)
package; first consumers would be ADR 0003's `AgentRunRegistry`
(`events.jsonl` / `state.json` / `transcript.md`), `engine/session.py` +
`session_store.py`, and the checkpoint machinery — each currently rolls
its own filesystem persistence.

**What's needed:** a ppxai service/component that abstracts **recording
of memory / logs / session knowledge behind a pluggable *channel*
interface**, so the backing technology is swappable without touching
callers. Backends to support over time: append-only **JSONL** (today's
default), **markdown** (human-readable transcript), **SQLite** (indexed
queries), **mem0** and **vector stores** (semantic recall / curated
long-term memory), and others. The same abstraction is the substrate
for two capabilities ppxai doesn't have yet: (1) **resume context** —
reconstructing an agent or session's working state from its recorded
channel, and (2) **knowledge curation** — summarizing / compacting /
promoting durable facts out of raw event logs (the mem0-style layer).

**Why this generalizes existing seams:** ADR 0003 Question B already asks
"filesystem vs SQLite for the registry" and answers "put the read/write
API behind a single class so the migration is mechanical." This item is
that idea promoted to a **first-class protocol** shared across agent
runs, sessions, and checkpoints, with the backend chosen by config — not
a per-subsystem decision. Fits the project's leaf-`Protocol`
dependency-inversion pattern (define `MemoryChannelProtocol` /
`PersistenceChannelProtocol` in a leaf module; concrete backends as
plug-in implementations, mirroring `rendering/base.py::Renderer` and the
`ArtifactRegistry`/`ArtifactProjector` framework from ADR 0006).

**Why deferred:** this is foundational infra that should crystallize
**after** the `AgentRunRegistry` exists (so the registry is its first
concrete consumer and the protocol is shaped by a real second caller),
not before — abstracting on one consumer is premature. mem0/vector
backends also add dependency + operational surface (embeddings, store
lifecycle) that wants its own design pass.

**Planned:** v1.19.x+ — likely its own ADR (e.g. ADR 0008 "pluggable
persistence/memory channels"); sequence it alongside or just after
ADR 0003 Stage 2 so agent-runs and sessions become the two consumers
that validate the protocol shape.

**Branch when ready:** new branch (pairs with ADR 0003 Stage 2 work).

**Trigger to revisit:** a second persistence consumer wants a swappable
backend (agent-runs **and** sessions both asking), OR resume-context /
knowledge-curation becomes a feature ask, OR a mem0 / vector-recall
requirement lands from a consumer (e.g. ppxai-sre long-lived agents
needing cross-run memory).

**Effort:** ~2–3 d for the protocol + JSONL/markdown/SQLite backends
behind it (the file backends already exist as code to wrap); mem0 /
vector backends are separate, larger, dependency-bearing add-ons.

**Surfaced by:** agent-platform MVP design discussion 2026-06-15 (while
resolving ADR 0003 — the registry's hardcoded filesystem layout made the
missing abstraction visible).

---

### Item 38 — model-catalog watch list (verified live 2026-08-31; Gemini deprecation table stale as of 2026-11-11)

**Sweep 2026-11-11 — THE GEMINI DEPRECATION TABLE IS STALE (open, owner
decision: record, don't fix yet).** Compared `GEMINI_DEPRECATIONS`
(`engine/model_deprecations.py`, header still "verified 2026-04-12") with
Google's deprecations page, now at <https://aistudio.google.com/docs/deprecations>
(the `ai.google.dev/gemini-api/docs/deprecations` URL in the module docstring
301-redirects there). Read through WebFetch's summarizer — **spot-check the
2.5 rows before editing**: their dates moved LATER, which is unusual.

| model | our row | Google's page 2026-11-11 | effect |
|---|---|---|---|
| `gemini-2.5-flash-lite` | shutdown 2026-10-16 | **no shutdown announced** | `/doctor` calls a live model dead |
| `gemini-2.5-pro` | 2026-10-16 → `gemini-3.1-pro-preview` | **2026-12-01**, auto-routed after → `gemini-3.8-flash` | wrong date + replacement |
| `gemini-2.5-flash` | 2026-10-16 → `gemini-3.6-flash` | **2026-12-01**, auto-routed after → `gemini-3.5-flash-lite` | wrong date + replacement |
| `gemini-2.5-flash-image` | 2026-10-02 → `gemini-3.1-flash-image` | **2027-03-15** → `gemini-3.1-flash-lite-image` | wrong date + replacement |
| `gemini-3.5-flash`, `gemini-3.7-flash` | 2026-10-11 / 2026-10-17 | "N/A — no longer in AI Studio; API requests route automatically" → 3.6-flash / 3.8-flash | fine, reason text should say auto-routed, not dead |

**Missing rows:** `gemini-3.1-flash-lite` → **2027-05-07**, replacement
`gemini-3.5-flash-lite` (shipped 6× across the repo and HOME configs);
dead snapshots a hand-written config may still name — `gemini-2.0-flash-001`,
`gemini-2.0-flash-lite-001`, `gemini-2.0-flash-lite-preview(-02-05)`,
`gemini-2.5-pro-preview-03-25/-05-06/-06-05`, `gemini-2.5-flash-preview-05-20/-09-2025`,
`gemini-2.5-flash-lite-preview-09-2025`.

**Related:** the repo `ppxai-config.json` still ships `gemini-3.5-flash`
(auto-routed, still answers); the HOME config has
`gemini-3.1-pro-preview-customtools`, which the page does not list;
`gemini-4-carbon` released 2026-11-10 (next to Argon, Item 86).

**To fix:** correct the four rows, add the missing ones, re-date the header and
source URL, bump `test_gemini_deprecation_count` (pins 10). ~30 min.

**Sweep 2026-08-31 — FOUR CONFIGURED NVIDIA MODELS WERE DEAD.** The first
sweep in this item's history to find real breakage, and it had been shipping
for weeks: two of the four reached end of life **before** the previous sweep
(2026-07-11) and were missed by it.

| model | EOL (from the 410 body) | resolution |
|---|---|---|
| `qwen/qwen3.5-122b-a10b` | 2026-07-20 | no successor — whole qwen family gone from NIM |
| `qwen/qwen3-next-80b-a3b-instruct` | 2026-07-27 | same |
| `deepseek-ai/deepseek-v4-pro` | 2026-08-07 | **renamed** → `...-pro-0813` |
| `deepseek-ai/deepseek-v4-flash` | 2026-08-07 | **renamed** → `...-flash-0731` |

`qwen/qwen3.5-122b-a10b` was the shipped NVIDIA **default and coding model**,
so every fresh install pointed at a 410. Defaults moved to
`moonshotai/kimi-k3` (verified live by CALLING it: 200).

⚠️ **Corrected 2026-08-31, same day.** The first fix set the default to
`moonshotai/kimi-k2.6` and called it "verified live" on the strength of its
presence in `/models`. Calling it returns **HTTP 404 `"Not found for account"`**
— NVIDIA lists the id but the account is not entitled to it. That is the very
error this Item documents, committed in the fix for this Item (`81a21b80`),
hours after writing the lesson. A listing is not a liveness check even when the
id you are looking for IS in it. `kimi-k3` answers 200 and is now the default.

**Why the previous sweep missed it, and what changed in the method.** That
sweep read each provider's `/models` listing — and a retired NIM model simply
*vanishes* from the listing, so an id nobody thought to look for is
indistinguishable from an id that is fine. Absence is invisible when you are
reading a list of what is present. **Calling the endpoint** returns
`HTTP 410 Gone` with an explicit end-of-life timestamp in the body. The
listing tells you what exists; only a call tells you your own ids are dead.
Future sweeps must check configured ids against the API, not scan the
catalog for familiar names. **Promoted to
[`docs/lessons/absence-is-invisible-in-listings.md`](lessons/absence-is-invisible-in-listings.md)**
— it is cross-host, grep-verifiable, and not specific to NIM.

**A compounding defect the same sweep exposed:** four *existing* deprecation
rows named `deepseek-ai/deepseek-v4-pro` or `qwen/qwen3-next-80b-a3b-instruct`
as their `replacement` — so `/doctor` was migrating users from one dead model
to another. Repointed at verified-live successors. A deprecation table needs
its replacements re-verified whenever its provider is swept; a replacement is
a claim about a model being alive, and claims decay.

Also verified live 2026-08-31: OpenAI 7/7 configured models live (124 in the
catalog); Gemini 7/7 live, and **`gemini-3.6-flash` is present** (the Item 54
/ B2 target); Perplexity still has no `/models` (404) and its chat wire still
serves all three shipped Sonar models.

#### Item 38 — previous sweep (verified live 2026-07-11)

Full live sweep 2026-07-11 (method: `set -a; . ~/.ppxai/.env; set +a` + curl
each provider's `/models` with bearer; Perplexity has no `/models` — verified
via docs + changelog). **Result: every configured model on all four providers
is still live — no dead models, no config change required now.** OpenAI 7/7
(incl. `gpt-5.3-codex`, still the newest codex line), Gemini 5/5 (incl. both
`gemma-4-*`), NVIDIA 9/9 (unusually, zero NIM retirements this round),
Perplexity 4/4 Sonar models unchanged. `model_deprecations.py` verification
date bumped to 2026-07-11; no new table entries needed.

**Watch items (act on trigger, not now):**

1. **OpenAI gpt-5.6 "Sol / Terra / Luna"** — ⚠️ **TRIGGER FIRED 2026-08-01:
   GA, plus 2026-07-30 price cuts (Luna −80% to $0.20/$1.20, Terra −20% to
   $2/$12 — the $2.50/$15 / $1/$6 figures below-generation are stale).
   Superseded by Item 55**, which carries the verified pricing/benchmark/
   hazard detail and the fix order.

2. **Perplexity Agent API** — **resolved by ADR 0015 (2026-09-27): the
   Perplexity chat provider was removed**, so the migration and "new
   models vs. second provider" question below are moot; see the "Probe
   deleted" note near the end of this watch item. Left below as history.
   🔴 **ESCALATED 2026-08-30: the Sonar
   chat-completions endpoint has a RETIREMENT DATE — 2026-09-27** (forum
   announcement "Sonar is moving to the Agent API",
   community.perplexity.ai/t/5802, + changelog; endpoint now labelled
   *legacy* with a migration guide). It is the only wire
   `PerplexityProvider` — and `web_premium.py`'s separate web_search
   client — speak. Migration is planned as
   [plan-adr-0012-implementation.md](archive/plan-adr-0012-implementation.md)
   W0–W3, target complete **2026-09-20** (forum precedent: Gemini
   endpoints have died early). Prior state (TRIGGER FIRED 2026-08-13):
   docs stabilized, "Sonar Chat Completions is now Agent API" (changelog,
   July 2026; GA February 2026); chat completions still works — the
   Item 43 live runs all went through it.

   **Verified roster** (`docs.perplexity.ai/docs/agent-api/models.md`,
   fetched 2026-08-13) — far wider than the 2026-07 changelog sample:
   - Anthropic: `claude-opus-5`, `claude-opus-4-8`, `claude-opus-4-7`,
     `claude-opus-4-6`, `claude-opus-4-5`, `claude-sonnet-5`,
     `claude-fable-5`, `claude-sonnet-4-6`, `claude-sonnet-4-5`,
     `claude-haiku-4-5`
   - OpenAI: `gpt-5.6-{sol,terra,luna}`, `gpt-5.5`, `gpt-5.4`,
     `gpt-5.4-mini`, `gpt-5.4-nano`, `gpt-5.2`, `gpt-5.1`, `gpt-5`,
     `gpt-5-mini`
   - Google: `gemini-3.1-pro-preview`, `gemini-3.1-flash-lite`,
     `gemini-3.5-flash`, `gemini-3.5-flash-lite`, `gemini-3.6-flash`,
     `gemini-3-flash-preview`
   - xAI: `grok-4.6`, `grok-4.5`, `grok-4.3`, `grok-4.20-reasoning`,
     `grok-4.20-non-reasoning`, `grok-4.20-multi-agent`
   - Other: `perplexity/deepseek-v4-flash-0731`, `perplexity/glm-5.2`,
     `perplexity/kimi-k3`, `perplexity/kimi-k2.7-code`,
     `perplexity/nemotron-3.5-lightning-30b-a3b`,
     `perplexity/nemotron-3-ultra-550b-a55b`, `perplexity/sonar`

   **Wire shape — CORRECTED 2026-08-15, measured live.** The paragraph
   here previously read *"NOT OpenAI-compatible for tools … would need a
   translation layer"*. That was derived from the docs and is **wrong**.
   The Agent API **is the OpenAI Responses API**: `POST /v1/agent` and
   `POST /v1/responses` are both live, accept the new model IDs, and return
   the Responses envelope. It does return `function_call` items rather than
   `tool_calls` — but that *is* the Responses shape, and ppxai already
   implements it at `openai_native.py:610` (`_chat_responses_api`), which
   already handles `function_call`. The stock OpenAI SDK
   (`OpenAI(base_url=...).responses.create`) drives it unchanged.

   So this is a **routing** problem, not a protocol problem — per-model
   `api_path`, which is exactly what `ToolCallingProfile` already carries.
   Tracked as I4b in [plan-per-model-capabilities.md](archive/plan-per-model-capabilities.md).
   Note `anthropic/*` **requires `max_output_tokens`** (400 without) — more
   table data, not a code branch.

   Built-in tools: `web_search`, `sandbox` (code execution), `fetch_url`,
   `finance_search`, `people_search`, plus MCP server support.

   **Bearing on Item 43:** the Sonar chat-completions endpoint *does* now
   emit native `tool_calls` for `sonar-pro` / `sonar-reasoning-pro`
   (verified live), so fixing Item 43 does **not** require adopting the
   Agent API. These are independent decisions.

   **Still open:** (a) reaching the Agent-API fleet — no translation layer
   needed (see the correction above), only `api_path` routing; the open
   question is whether these are new models on the existing `perplexity`
   provider or a second provider entry, deliberately reserved for the owner
   at I4b — (b) Search API as a `web_search` backend, or (c) out of scope.
   `anthropic/*` here intersects the
   roadmap's native Anthropic-provider item — going direct is likely
   preferable to proxying through Perplexity. Pricing unverified.

3. **`gemini-3.1-pro-preview` succession** — still live, no announced
   shutdown, but it is the only *preview*-class model left in our catalog and
   Google retires previews on ~2–3-month cycles once a successor lands
   (precedents: `gemini-3-pro-preview` → shutdown 2026-03-09,
   `gemini-3.1-flash-lite-preview` → shutdown 2026-05-25, both bit us before).
   **Trigger:** a GA `gemini-3.1-pro`/`gemini-3.5-pro` appears → migrate + add
   the preview to the deprecations table. New Gemini families seen 2026-07-11
   worth a look at next refresh: `gemini-omni-flash-preview`,
   `deep-research-*`, `antigravity-preview-05-2026`.

4. **NVIDIA next-refresh candidates** — ⚠️ **the candidate list itself was
   stale**. Probed per-id 2026-08-31: `z-ai/glm-5.2` **410**,
   `mistralai/mistral-small-4-119b-2603` **410**,
   `mistralai/mistral-medium-3.5-128b` **410** — three of five candidates were
   already dead while sitting on a "consider these next" list.
   `minimaxai/minimax-m3` answers **200**; `google/gemma-4-31b-it` **times out**
   rather than answering, which is not a liveness verdict either way and needs
   a re-probe. Live and confirmed: `moonshotai/kimi-k3` (now the configured
   default; `kimi-k2.6` is listed but 404s "not found for account"),
   `deepseek-ai/deepseek-v4-pro-0813`, `deepseek-ai/deepseek-v4-flash-0731`.

   NVIDIA publishes no deprecation calendar, and a catalog diff cannot see
   either retirement or entitlement — **only a per-id call is the check**.
   Note also that a `000` (timeout) is not a 410: the deepseek pair answered
   200 early in the same sweep and timed out later under load.

**Trigger:** gpt-5.6 GA announcement, Perplexity Agent API docs stabilizing,
or the next release prep — whichever comes first. **Two of the three have
now fired** (watch item 1 → Item 55, 2026-08-01; watch item 2 → 2026-08-13);
only the release-prep sweep remains outstanding.

**Perplexity capability correction (2026-08-13).** The 2026-07-11 sweep
recorded "Perplexity 4/4 Sonar models unchanged", which is true of the
*model list* but missed a **capability** change: `sonar-pro` and
`sonar-reasoning-pro` gained native tool calling. A `/models`-style
existence sweep cannot see this. **Method note for the next refresh:**
probe capabilities, not just liveness — send a one-message request with a
`tools=[...]` array per model and record whether it 400s, returns prose,
or returns `tool_calls`. That single probe is what overturned Item 43.

**That method is now a script (2026-08-24, plan I4):**
`scripts/probe-perplexity-capabilities.py` runs the probe against the
shipped roster and exits non-zero on drift, so the next refresh does not
have to re-derive the method. Run it as part of the sweep:

    python3 scripts/probe-perplexity-capabilities.py --check-models-endpoint

Result 2026-08-24 — **no drift**: `sonar` REJECTS, `sonar-pro` NATIVE
(emitted a real tool call), `sonar-reasoning-pro` NATIVE; all three match
the shipped table. `/models` still 404, so enumeration remains impossible
and this probe stays the only check that can see a capability change.
`sonar-deep-research` (dropped from the roster at I3) still returns its
distinct parameter-SHAPE 400, unchanged.

**Probe deleted 2026-09-27 (ADR 0015).** Perplexity is no longer a chat
provider, so its chat tool-calling capabilities no longer route anything
and `scripts/probe-perplexity-capabilities.py` went with the provider.
The Perplexity watch in this item now covers only the search backend's
model (`tools.web_search.perplexity_model`, default `perplexity/sonar`).

---

### Item 39 — `rtk discover` false-negatives under hook rewriting; `rtk gain` is ground truth [tooling]

**What's wrong:** the 2026-07-11 `rtk discover` run reported "2.2% rtk
adoption, 489 commands / ~118K tokens of missed savings" — a false alarm.
`discover` scans Claude Code transcripts, which record the **model-emitted**
command; the global `rtk hook claude` PreToolUse[Bash] hook rewrites eligible
commands via `updatedInput` *after* the transcript records them, so every
hook-rewritten execution is miscounted as "missed". Verified live 2026-07-11:
a plain `grep -c` incremented `rtk gain`'s executed-command counter
(2517→2518) while `rtk gain` itself does not self-count; `gain` shows 1.1M
tokens actually saved (50.1% of 2.2M input) — an order of magnitude above
discover's claimed 118K "missed". Cross-check: discover claims 238 missed
`grep -n`; gain shows 266 executed `rtk grep`.

**What's real in the discover output:** the "TOP UNHANDLED" list ($UV run
35×, jq 26×, stat 7×, git rev-parse 5×) — rtk has no handlers for these.
Upstream feature-request material (github.com/rtk-ai/rtk/issues), not ppxai
debt. The residual genuine miss rate inside the "missed savings" table is
unknown but small (some entries may predate the 2026-05-10 hook install or
be compound/piped forms the hook skips).

**Why recorded here:** `rtk discover` is in the standing toolkit
(`~/.claude/RTK.md` → "Analyze Claude Code history for missed
opportunities"); without this note, the next discover run re-triggers a
false "the hook is broken" investigation.

**Planned:** no action. Use `rtk gain` / `rtk gain --history` as the
adoption ground truth; ignore discover's "missed savings" percentages on
hook-enabled hosts.

**Trigger to revisit:** an rtk release notes fix for discover counting
hook-rewritten commands, OR `rtk gain` totals plateau across sessions
(would indicate the hook actually stopped rewriting).

**Effort:** none (documentation-only entry).

---

### Item 47 — VSCode `/task` lacks the web split-pane; run/sub-agent dynamics collapse into flat chat lines [agent platform / clients / vscode / UX]

**Planned:** `v1.19.x` (UX parity follow-up to T8a). Observed live 2026-07-13:
in the VSCode client a `/task` run is far less legible than in the web app —
the user misses the "major part of the dynamics" (per-tool progress, meta,
sub-agent activity).

**What web has that VSCode doesn't (source-verified).** The web client renders
a run into a **stateful `RightPanelFrame` split-pane** —
`ppxai/web/components/views/task-run-view.js` (`TaskRunView`, 378 LoC) atop
`agent-run-view.js` + `shared/task-controller.js`. Per its own header it shows,
**live**: a meta bar (provider/model, tool-grant chips, egress chips, budget),
a **scoped events log** (`tool_call` / `tool_denied` / `network_*` /
`spawn_*`), a Cancel button, and an inline consent card — all held on the
instance and rebuilt on re-mount.

**What VSCode does instead (by deliberate T8a design).**
`vscode-extension/src/taskController.ts` header line ~21: *"No right-panel pane
stack: runs render into the chat transcript (ui.system lines + ui.result)."*
Its watcher (`runWatch`, ~L598) **does tail the same SSE stream**
(`agentRunEvents`) — so it is not blind to events — but renders each as **one
throwaway line** `this.ui.system("  " + eventText(ev))` (L602), interleaved
with the user's commands and any concurrent run's events. Consequences:
no persistent per-run surface, no live meta bar, no scoped events log,
result body competes with chat, and **sub-agent dynamics collapse** — a
parent→child spawn (e.g. `run_f07d4f8c3209` → `run_055a6b79d51e`) shows as two
`subagent_spawned`/`subagent_finished` lines with no tree and no way to watch
the child's own tool activity.

**Feasibility (not a rewrite).** The extension already has the needed
infrastructure: `previewPanel.ts` uses `vscode.window.createWebviewPanel(…,
vscode.ViewColumn.Beside)` — the idiomatic VSCode analog of the web split-pane.
A "Task Run" Beside-panel webview reusing the events `runWatch` already tails,
mirroring `TaskRunView`'s meta+events+result regions (and rendering the
sub-agent tree), is a bounded feature. The consent QuickPick idiom stays.

**Design decision (owner steer, 2026-07-13): reuse VSCode-native surfaces to
the maximum; a "reveal/preview to the side" mechanism is acceptable; a bespoke
webview is the last resort.** Prefer delegating to a built-in or already-present
extension preview over hand-building/maintaining a webview UI.

**Precedent already in the codebase — the exact ladder to follow.**
`previewPanel.ts` already implements a "native-first, webview-fallback" chain
for HTML preview:
  1. `vscode.commands.executeCommand('livePreview.start.preview.atFile', Uri.file(path))`
     — delegate to MS **Live Preview** (its own side preview). (~L104)
  2. `extension.liveServer.goOnline` — delegate to **Live Server** if present. (~L125)
  3. `openWebviewFallback` → `createWebviewPanel(…, ViewColumn.Beside)` — our
     own webview only when neither delegate exists. (~L148)
The Task-Run pane should mirror this preference order.

**MIME / preview-plugin-selection caveat (the open question, now scoped).**
Auto-selecting a preview plugin by MIME type is **not a clean hook here**: those
`livePreview`/`liveServer` delegations trigger off a **real file** (`Uri.file(path)`),
and VSCode picks the renderer by file/language *association*, not by an
in-memory MIME type. A `/task` run's live SSE event stream is not a file, so
there is no MIME to hand a preview plugin. To reuse a native side-preview you
would have to **materialize** the run as a file — write a live-updating
HTML/markdown artifact to a temp path (reusing the `previewPanel.ts` file
watcher, which already re-renders on saved-file change) and point Live Preview
at it. That's the reuse-max path; whether the refresh cadence/flicker is
acceptable for a fast event stream is unverified and is the thing to prototype
first.

**Fix direction (not yet built), in reuse-preference order:**
  1. **Reuse-max:** materialize the run as a live-updated HTML/MD file under a
     temp dir and drive it through the existing `previewPanel.ts`
     Live-Preview→Live-Server→webview ladder. Native rendering, minimal new UI
     code; risk = refresh cadence for streaming events (prototype to confirm).
  2. **Fallback:** a dedicated Task-Run `createWebviewPanel(ViewColumn.Beside)`
     fed directly by the SSE tail `runWatch` already consumes — full control
     over the meta bar / events log / sub-agent tree, but bespoke UI to
     maintain.
Keep the chat-line rendering as the no-panel fallback either way. Verb/status
parity sentinel (`tests/test_vscode_task_controller.py`) is unaffected — this
is presentation, not protocol.

### Item 54 — Gemini fleet migration ✅ on the deadline path — open only on a TRIGGER (a GA Pro successor) [providers / gemini / SDK]

**Planned:** `v1.19.x` — deadline-driven, the only fleet item with a date on
it. Filed 2026-08-01 from the provider-fleet web sweep (official
[deprecations page](https://ai.google.dev/gemini-api/docs/deprecations)).

**MOSTLY CLOSED 2026-08-31 (Phase B).** All four numbered facts addressed:

1. **Deprecation rows corrected.** The three 2.5 rows carried dates that had
   already PASSED (2026-06-17 / 2026-07-22) while the models were verifiably
   live — a `/doctor` table telling users a model died two months ago when it
   had not. Now `2026-10-16`, the real earliest-sunset. `gemini-2.5-flash`'s
   replacement moved from `gemini-3-flash-preview` to **`gemini-3.6-flash`**:
   GA beats preview for a hint users follow, and 3.6-flash was smoke-tested
   live on the real path (generateContent + google_search, grounding chunks
   returned) before the swap.
2. **The code default is fixed.** `tools.web_search.gemini_model` no longer
   defaults to `gemini-2.5-flash`. A default in CODE outlives every user's
   config, so the web_search fallback backend would have died on sunset for
   everyone who never set the key. Fenced by
   `TestCodeDefaultsAreNotDeprecatedModels`, which asserts against the
   deprecation TABLE rather than a literal — so it fails for the next such
   default too, not just this one.
3. **SDK bumped** `2.11.0` → `2.20.0`, its own commit, gated on the
   `thought_signature` tests (see 4). Changelog 2.12→2.20 reviewed rather
   than bumped blind: no breaking changes; the only deprecation warnings
   cover Imagen and Live-API surfaces, which ppxai does not import (grepped).
   Pin widened to Google's recommended `<3.0.0`.
4. **The `thought_signature` chain rules are no longer untested** — 16 tests
   in `test_gemini_thought_signature.py`, including one that validates the
   part against the REAL SDK type, all passing at 2.20.0.

**Also done:** `install.sh`, `scripts/install.ps1` migrated off the 2.5 line
(they defaulted to `gemini-2.5-flash` / `gemini-2.5-pro`) to
`gemini-3.5-flash` / `gemini-3.1-pro-preview`, with prices taken from the
example config rather than invented. The example config itself needed no
change — it had already moved to 3.x.

**2026-09-01 — two more rows moved off PREVIEW replacements**, found by
sorting the table by date and flagging every `-preview` target rather than
re-reading the prose. Phase B established the rule (GA beats preview for a
hint users follow) and applied it to `gemini-2.5-flash` only; two rows still
broke it:

| row | was | now | why |
|---|---|---|---|
| `gemini-2.5-flash-image` | `gemini-3.1-flash-image-preview` | **`gemini-3.1-flash-image`** | the GA id exists and is live, and this is the NEAREST Gemini deadline (2026-10-02) |
| `gemini-2.0-flash` | `gemini-3-flash-preview` | **`gemini-3.6-flash`** | the same swap the 2.5-flash row already documented |

All ids verified live 2026-09-01 against the real API (`generateContent`,
owner's key): `gemini-3.6-flash`, `gemini-3-flash-preview`,
`gemini-3.5-flash`, `gemini-3.1-flash-image` and
`gemini-3.1-flash-image-preview` all answer; `gemini-3.1-pro`,
`gemini-3.6-pro`, `gemini-3.5-pro` and `gemini-3.6-flash-image` are all
NOT FOUND.

**What remains:** nothing on the deadline path. Two rows still point at
`gemini-3.1-pro-preview`, and that is correct — **there is still no GA
successor in the Pro tier**, re-confirmed live rather than inherited from
the August note. `gemini-3.1-flash-lite` carries its own 2027-05-07 sunset.
Revisit when Google ships a GA Pro.
Re-probed 2026-10-11 (`scripts/probe-gemini-pro-tier.py`, 62 models): still
no GA 3.x Pro, only the two `gemini-3.1-pro-preview` ids.
**Re-probed 2026-11-20** (66 models, the 2026-11-14 dated obligation): still
no GA 3.x Pro, same two previews (`3.1-pro-preview-01-2026`). New since
10-11: **Gemini 4 is listed** — `gemini-4-argon`, `gemini-4-carbon`,
`gemini-4-hydrogen`, `gemini-4-neon`, all with `generateContent`, all with
`version` `3.0` (a placeholder, not a pinned version).
`scripts/probe-gemini-pro-tier.py` only looks at 3.x, so it does not report
them. `gemini-4-argon` answered a live `generateContent` on the owner's key
(HTTP 200, 3.1 s, 41 tokens). **Owner decision 2026-11-20:** keep
`gemini-3.1-pro-preview` as the target for now; adopt Argon through Item 86
first (seed row, prices, benchmark), then switch the two rows to it and
delete the dated obligation. The same day the owner deferred all Gemini
work (record only; see Item 86). Next check: the obligation, now due
2027-01-15.

**Facts (verified on ai.google.dev 2026-08-01):**
1. **2.5-line shutdown, earliest 2026-10-16:** `gemini-2.5-flash` →
   `gemini-3.6-flash` ($1.50/$7.50, **GA**); `gemini-2.5-pro` →
   `gemini-3.1-pro-preview` ($2/$12 ≤200K, $4/$18 above — replacement still
   **preview**, see Item 38 watch 3); `gemini-2.5-flash-lite` →
   `gemini-3.1-flash-lite` (itself already sunset-dated 2027-05-07 →
   `gemini-3.5-flash-lite` $0.30/$2.50). Dates are "earliest possible" with
   ≥6-months notice promised after Gemini 3 GA, BUT a forum report of
   2.5-flash going unavailable *early* for some users argues against waiting.
2. **Not just user config — code defaults:** `tools.web_search.gemini_model`
   defaults to `"gemini-2.5-flash"` (`web_premium.py:206`) → the web_search
   fallback-chain backend itself dies on sunset. `model_deprecations.py`
   needs the four 2.5→3.x rows (that table is the `/doctor` shipping vehicle).
3. **SDK:** pinned `google-genai==2.11.0`; latest 2.16.0 (2026-07-30;
   2.12–2.16 all landed 07-16→07-30). Changelog delta NOT reviewed — do not
   bump blind. Google says pin `<3.0.0` (breaking major announced).
4. **Gemini 3 makes `thought_signature` MANDATORY on function-call turns**
   (400 on missing), with rules our Items-45/50/51 round-trip has not been
   tested against: every call in a *sequential* chain needs its own
   signature; in a *parallel* batch only the FIRST part does. Extend
   `test_gemini_thought_signature.py` with both cases before pointing the
   native loop (Item 41 work) at any 3.x model.
5. `gemini-3.1-pro-preview-customtools` (benched 81.5% per AGENTS hints) is a
   separate model id biasing toward registered tools over shell — relevant to
   Item 43's class of problem; pricing parity with the base preview is
   aggregator-claimed, not officially confirmed.

**Fix order:** (a) `/doctor` deprecation rows + `web_premium.py` default bump
→ ships independently, small; (b) SDK changelog review → bump + full Gemini
suite; (c) signature chain tests; (d) bench `gemini-3.6-flash` vs 2.5-flash
(+ 3.1-pro-preview vs 2.5-pro) per AGENTS.md before config/model_hints move.
**Trigger to act NOW is (a);** (b)–(d) before the October window closes.
Effort: (a) ~1h; (b)+(c) ~half day; (d) benchmark session.

### Item 55 — OpenAI fleet refresh: gpt-5.6 Sol/Terra/Luna GA + price cuts obsolete configured 5.5/5.5-pro; chat-completions tool+reasoning hazard unverified [providers / openai]

**Planned:** benchmark session (cost-driven, no deadline — no confirmed
sunset for `gpt-5.5`/`gpt-5.5-pro`/`gpt-5.4-mini`; legacy dated `gpt-5-*`
snapshots shut down 2026-12-11, none configured). Filed 2026-08-01 from the
provider-fleet web sweep (developers.openai.com model pages fetched directly).
Supersedes Item 38 watch 1 (trigger FIRED).

**C1 DONE 2026-08-31 — the hazard is REAL and WORSE than reported, and it is
now measured rather than "unverified".** Artifact:
[`benchmarks/tuning/openai-5.6-tools-hazard.json`](../benchmarks/tuning/openai-5.6-tools-hazard.json),
reproducible with `scripts/probe-openai-56-tools.py --remedies`.

The community report said `gpt-5.6-sol` rejects function tools *combined
with* `reasoning_effort`. **Both halves are wrong in the direction that
matters:**

- **Not sol-only** — `terra` and `luna` behave identically.
- **Not the combination** — sending `tools` **alone** already 400s, with no
  `reasoning_effort` in the request at all. The line evidently defaults to a
  non-`none` effort, so a caller never has to ask for reasoning to hit it.

| case | sol | terra | luna |
|---|---|---|---|
| baseline | 200 | 200 | 200 |
| **tools only** | **400** | **400** | **400** |
| reasoning_effort only | 200 | 200 | 200 |
| tools + effort | 400 | 400 | 400 |

```
400 invalid_request_error, param=reasoning_effort
"Function tools with reasoning_effort are not supported for gpt-5.6-sol in
 /v1/chat/completions. To use function tools, use /v1/responses or set
 reasoning_effort to 'none'."
```

**Why this matters for ppxai specifically:** the OpenAI provider is
chat-completions-shaped, so *any* tool-carrying request to a 5.6 model would
400 out of the box. Nothing is broken today — no 5.6 model is configured —
which is exactly why the measurement belongs here before the swap decision,
not after it.

**Both remedies verified to produce a REAL tool call** (not merely a 200):

| remedy | result | cost |
|---|---|---|
| `reasoning_effort="none"` | `tool_calls=1` | disables reasoning on models sold FOR reasoning |
| **`/v1/responses`** | `function_call=1` | **none measured** |

**Recommendation for the swap decision:** give each configured 5.6 model
`wire_protocol="responses"`. It is the remedy OpenAI's own error lists first,
it costs nothing measured, and it needs **no code** — `openai_native` already
routes per model on `wire_protocol` and already speaks that wire (ADR 0012
W2). This is the case that ADR was built to absorb as table data.
`reasoning_effort="none"` stays the fallback and would be a stated row
decision, never a default.

**Proven end to end through ppxai's own engine, not just the raw API:** with
`wire_protocol="responses"` + `tool_mode="native"` supplied as config,
`openai_native.chat()` returns `tool_calls=1` for both sol and terra. No code
change — the routing ADR 0012 W2 built already handles it.

**C2 BLOCKED ON THREE HARNESS DEFECTS (found 2026-08-31 while sizing it;
fixed in the same pass).** The benchmark could not have answered the question
it was asked:

1. **Infrastructure failures scored as quality.** 34 historical runs sit at
   exactly `0`, `8.1` or `10.9` — three discrete floors, not a distribution —
   and identical models spread up to **89 points** across repeats
   (`gpt-5.5`'s own four runs: 85.6–92.1). A single Terra-vs-5.5 delta would
   have been noise reported as signal. Fixed: `is_infrastructure_failure`
   classifies API refusals, a contaminated run prints a loud banner, and
   `metadata.is_clean_run` / `infrastructure_failures` are persisted so a
   LATER comparison can exclude them — the case that actually went wrong,
   since printing helps only whoever watches the run.
2. **The `auto` tool-calling branch had been dead since ADR 0012 W1** — OUR
   regression. It called `get_capabilities_for_model()` and read
   `capabilities.native_tool_calling`, both deleted by W1; `hasattr` was
   False and `getattr(..., False)` swallowed the rest, so `auto` silently
   resolved `prompt_based` for **every model** for the whole arc. Nothing
   caught it because `benchmarks/` is excluded from graphify *and* from the
   test suite.
3. **Recorded metadata lied about how a score was obtained.**
   `tool_calling_method` returned the requested flag, never the outcome.
   Measured: a run recorded `method=native` while the provider used
   prompt-based, because the runner calls `provider.chat()` directly and the
   provider gates its tools array on `ModelFacts.tool_mode`, which the CLI
   flag never reaches. Two runs labelled `native` may have exercised
   different code paths — which makes every historical comparison
   unfalsifiable, and is the worst of the three. Now records
   `prompt_based(requested:native)` when they disagree, and
   `native(unverified)` when the provider cannot be asked.

**Fenced by `tests/test_benchmark_harness_integrity.py`** (28 offline tests,
no live calls) — the first thing that has ever guarded this harness. Each
defect class is mutation-tested: reverting them fails 2, 4 and 9 tests
respectively.

**C2 method, decided with the owner:** repeat runs, contaminated runs
excluded **by the persisted flag rather than by eyeball**, no single-run
deltas, and the comparison must exercise the **shipped shape**
(`wire_protocol="responses"`) rather than the default — otherwise it measures
a path the swap would never use.

**C2 MEASURED 2026-08-31 — the answer is PARITY, not superiority.** Artifact:
[`benchmarks/tuning/openai-5.6-terra-vs-5.5.json`](../benchmarks/tuning/openai-5.6-terra-vs-5.5.json).
3 runs each, full 36-test suite, all six `is_clean_run=True`, both sides
recording `method=native` (read from the persisted metadata, not assumed).

| model | runs | median | spread |
|---|---|---|---|
| `gpt-5.6-terra` | 96.0 / 91.5 / 88.1 | **91.5** | 7.9 |
| `gpt-5.5` | 90.6 / 88.3 / 87.1 | **88.3** | 3.5 |

Terra's median is **+3.2** — but its own run-to-run spread is **7.9, larger
than the difference**, the ranges overlap (88.1–96.0 vs 87.1–90.6), and an
exact permutation test on the 3v3 split gives **p = 0.15**. The delta is not
distinguishable from noise at n=3.

**That is still the decision-relevant result**, because Terra costs **40% of
gpt-5.5** ($2/$12 vs $5/$30). The swap case does not rest on Terra being
better; it rests on Terra not being worse while costing 60% less. Reporting
"+3.2, Terra wins" would have been the tempting read and would not have
survived one more run.

**Not benchmarked, deliberately:** `sol` (premium tier — its comparison is
against `gpt-5.5-pro`, which needs its own baseline) and `luna`.

**Luna's long-context caveat, documented as C2 asked:** it carries **2.6× the
context** of the 5.5 line but scores **MRCR 41.3%** against ~90% for
long-context recall (verified 2026-08-01). It cannot reliably recall what
fits inside its own window — that context should not be bought expecting
recall. This suite does not exercise long context, so the caveat stands on
the published figure rather than a local measurement.

**No deprecation rows are warranted:** `/models` reports
`shutdown_date=None` for both `gpt-5.5` and `gpt-5.5-pro` (verified
2026-08-31). This swap is cost-driven, not deadline-driven.

**⏳ The swap decision itself is the OWNER'S** and is deliberately not made
here — no config, install script, pricing table or default was changed by
Phase C. If the 5.6 line is configured, each model needs
`wire_protocol="responses"` as table data, or tools 400 (C1).

**Facts (verified 2026-08-01, post the 2026-07-30 price cuts — Luna −80%,
Terra −20%; Item 38's Terra $2.50/$15 figure is stale):**
| Model | $/M in/out | Context | Cutoff | vs configured |
|---|---|---|---|---|
| `gpt-5.6-sol` | $5/$30 | 1.05M/128K | 2026-02-16 | = `gpt-5.5` price, beats it (SWE-Pro 64.6 vs 59.4); makes `gpt-5.5-pro` ($30/$180) look like poor value outside its Responses-only/multi-minute niche |
| `gpt-5.6-terra` | $2/$12 | 1.05M/128K | 2026-02-16 | beats `gpt-5.5` at 40% of its price — clearest swap |
| `gpt-5.6-luna` | $0.20/$1.20 | 1.05M/128K | 2026-02-16 | vs champion `gpt-5.4-mini` $0.75/$4.50 400K: 73% cheaper, 2.6× context, **BUT MRCR long-context recall 41.3%** (Sol/Terra ~90) — cheap context it can't reliably recall over |

**Hazards to clear before any switch:**
1. **Community-reported (NOT officially confirmed):** `gpt-5.6-sol` rejects
   function tools combined with `reasoning_effort` on `/v1/chat/completions`
   — and ppxai is chat-completions-shaped for ALL providers. Probe
   empirically; mitigation fits existing per-model `tool_calling` /
   `extra_body` config; worst case pin `reasoning_effort: none` for sol.
2. New reasoning surface (7-level `effort`, `mode: standard|pro`,
   `context: all_turns`) is Responses-API-centric — catalog note only, no
   client work identified.
3. Bare `gpt-5.6` id aliases to sol — don't configure the alias.
4. Cache-write billing reportedly 1.25× input for 5.6+ (secondary source,
   unconfirmed — official pricing page 403s scrapers).

**Fix order:** (a) sol tool+reasoning probe (one live curl session); (b)
benchmark Luna vs `gpt-5.4-mini` + Terra vs `gpt-5.5` per AGENTS.md
(model_hints locked to bench — standing rule); (c) config + our own
deprecation-table rows for 5.5/5.5-pro if bench confirms. Effort: (a) ~30min;
(b) benchmark session; (c) ~1h.

---

### Item 65 — `BUILTIN_PROFILES` retired ✅ — §4b/§4c reference-data validation STILL OPEN [providers / config]

**Filed 2026-08-31.** ADR 0012 refactor (b), second half. Not deadline-bound,
but time-sensitive in a different way: an adapter with no scheduled removal
becomes permanent, which is the whole concern that prompted the refactor.

`ModelFacts` is the record every consumer reads. `BUILTIN_PROFILES` (65 rows
of `ModelProfile` / `ToolCallingProfile`) survives as its **seed**, flattened
once at import via `facts_from_profile`. Two vocabularies for one set of
facts is the two-systems problem ADR 0012 exists to remove — the same shape
as the `capabilities` / `tool_calling` split W1 collapsed, just one level
down.

**What already landed (d1fe2912):** `supports_vision()` reads `ModelFacts`,
so no behaviour-bearing reader consults the profile table; the dead
`BaseProvider.get_model_profile()` accessor is deleted.

**What remains:** re-author the 65 rows as native `ModelFacts` literals, then
retire `ModelProfile`, `ToolCallingProfile`, `facts_from_profile`,
`_seed_row`, `_wire_for` and `_API_PATH_TO_WIRE`.

**Deliberately deferred rather than rushed:** that is a data migration, and
mixing its diff with a behaviour change is what makes such a diff
unreviewable — the same reason this was kept out of W4, where it would have
blinded the byte-identical converter check.

**The fence is already in place**, which is what makes the migration
checkable whenever it is scheduled:
`tests/test_model_facts_are_the_source.py` asserts every profile row
flattens to its facts row, field for field, with the mapping written out
rather than inferred, plus a row-count canary that trips the moment the
re-authoring starts.


---

**✅ IMPLEMENTED 2026-08-31**, in two commits as planned, plus two fixes.

| | commit | what |
|---|---|---|
| step 1 | `ba8b89ac` | 65 rows re-authored as `ModelFacts` literals; nothing deleted |
| step 2 | `ed3c069a` | profile vocabulary deleted; `model_profiles.py` gone (net −1,035 lines) |
| fix | `eb57147c` | stale comments repointed; test file renamed to `test_shipped_model_facts.py` |
| fix | `0463760c` | benchmark harness import repaired (see below) |

Rows were **generated from the seed output, not retyped** — the entire risk
of a 65-row × 12-field migration is transcription error, and removing the
human from that loop removes the risk class rather than testing for it. Every
row states every field: the old "a code row may rely on dataclass defaults"
argument holds while rows are generated and fails the moment someone edits
one, and `ToolCallingProfile.mode` defaulted to `native` where
`ModelFacts.tool_mode` defaults to `prompt_based` (Q0a), with 52 of 65 rows
relying on the old default.

**⚠️ The fence this entry promised did not exist.** The paragraph above says
`test_every_profile_row_flattens_to_its_facts_row` makes the migration
checkable. It does not: that test compares `facts_from_profile(profile)`
against the *profile*, so it fences the flattener and never reads
`SHIPPED_MODEL_FACTS`. Measured during step 1 — mutating `tool_mode` in a
literal row left all 135 tests green, and `grep -c SHIPPED_MODEL_FACTS
tests/` returned **0** across the whole suite. The shipped table every
provider resolves had no test in front of it at all.

The real fence was built as part of step 1 and rewritten in step 2 (row
count, a parser-sees-every-row check so a drifted regex cannot make the
source checks vacuous, every row states every field, the 15 non-default
wires pinned, per-row validity, and `import model_profiles` must raise).
Mutation-verified by test *name*, each mutation confirmed applied first.

**The regression worth remembering.** Step 2 broke
`benchmarks/llm-eval/test_cases.py`, which imported `get_profile`. It did not
go red — `pytest.importorskip` made the 28-test harness-integrity suite go
**silent**, and the only trace was the suite's skip count moving 32 → 33.
Two causes, both structural: the reference survey scoped `ppxai/` and
`tests/` while `.graphifyignore` excludes `benchmarks/`, so neither the graph
nor the grep saw the call site; and the first fix commit was pushed without
the file ever being staged, so origin stayed broken while the local tree was
correct. **A survey is only as wide as its roots, and the proof of a fix is
a number derived from origin — not from the tree you fixed.**

**Still open under this item:**

- **§4b reference-data validation** — the 15 `wire_protocol` rows, the 23
  `supports_vision: False` rows and the 14 `restricted_params` rows checked
  against published model cards. Now a real judgement call rather than
  bookkeeping: the table is *authored* rather than derived, and a wrong
  `supports_vision: False` degrades output silently (the VL sidecar captions
  an image the model could have read) instead of erroring.
- **§4c per-row provenance** — whether each row should record where its value
  came from. Overlaps [[Item 63]]; **owner's call**, deliberately not settled
  in code.

Plan: `docs/archive/handoff-item-65.md` (committed in `ba8b89ac`). Two of its claims
were wrong and are corrected there and here: §5's safety argument (above),
and §3's assumption that `api_path="auto"` had rows behind it — zero
profiles used it.
---

### Item 67 — ruff lint backlog + CI ratchet: defect half ✅ CLOSED, remainder deliberate (no action) [tooling / hygiene]

**Filed 2026-08-31.** Surfaced repeatedly during the Item 64/65/66 work,
where every commit had to answer "is this lint mine or pre-existing?" — a
question that only exists because nothing enforces an answer.

**✅ The defect half is CLOSED. What remains is genuine hygiene.**

- **The 10 `F821` undefined names** (`7458a0a0`). Three of the four sites
  were genuinely reachable, including two inside `except` handlers. Fenced
  by `tests/test_undefined_names_are_bound.py`, 8 of whose tests fail
  against the pre-fix source.
- **The 2 `F822` undefined exports** (`2338cd6e`). `server/session_manager.py`
  promised `get_session_manager` and `get_idle_timeout` in `__all__`; both
  are real functions living in *other* modules, left behind by the v1.19.1
  move. Fenced as a repo-wide AST sweep (39 modules, 322 exported names)
  rather than a check of that one file, because the failure mode is a name
  stranded by a move and moves happen anywhere.
- **`invalid-syntax` 4 → 0** (`3a1c4d9c`). All four were one file, and none
  of it was source: `benchmarks/llm-eval/src/` holds model OUTPUT captured
  by the tool-calling eval — `test_cases.py` prompts a model to write to a
  fictional `/src/` path and the file-write tool saves whatever comes back,
  so `functions.py` contains `def function_{i}():` with the literal
  placeholder and `calc.py` has a `subtract` method with no body. Committed
  as source by a bulk "adding files to clean state" while the sibling
  `debug/` output was correctly gitignored. Excluded, not repaired.

**✅ ruff now runs in CI as a RATCHET** (`3a1c4d9c`). Not a gate: failing on
all ~3.9k findings would fail every build forever and be switched off within
a week. The step gates only rules at **zero** — `F821,F822,F823,F632`, every
one a name that resolves to nothing at runtime. Verified in both directions:
the exact command exits 0 on the tree, and a probe file with an undefined
name in an `except` handler makes it exit 1.

**Widening the ratchet is how the rest gets paid down.** As a class reaches
zero, add it to the `--select` list in `.github/workflows/build.yml`. That
avoids the flag day that a full-count gate would need, and it means no fixed
class can silently regress while the backlog is worked.

**Derive the counts; do not read them from here.** This entry stored a total
three times and it was stale three times — after the F821 fixes, after the
fixable-vs-total confusion, and again the moment code changed. A number that
needs correcting on every commit is asking to be computed:

```bash
ruff check .                 # total, and the safely-fixable subset
ruff check . --unsafe-fixes  # what a machine COULD rewrite
ruff check . --statistics    # per-rule (the trustworthy per-rule source)
```

As of 2026-08-31 that was ~3.9k total with ~3.4k safely fixable, but the
shape matters more than the digits and the shape is stable:

**The tail `--fix` leaves alone splits in two, and the split is the point:**

- **Fixable only via `--unsafe-fixes`** — ruff *can* rewrite them and declines
  to, because the rewrite may change behaviour. Almost all of these are
  `F841`: deleting an assignment is unsafe when its right-hand side has side
  effects, so the machine correctly refuses to guess. These want a human read
  precisely *because* a rewrite exists and might be wrong.
- **No fix at all**, safe or unsafe. `F821` was here — there is no mechanical
  answer to "what did the author mean by `logger`", which is exactly why
  those ten were defects rather than debt.

| rule | what it means | how to treat it |
|---|---|---|
| ~~`F821`~~ | undefined name | ✅ fixed in `7458a0a0`, now gated in CI |
| ~~`F822`~~ | undefined export in `__all__` | ✅ fixed in `2338cd6e`, now gated in CI |
| `F841` | assigned, never read — often a check whose result was dropped | read, then one `--unsafe-fixes` run |
| `F811` | redefined while unused — one definition silently shadowing another | read individually |
| `UP006`/`UP045`/`I001`/`UP035`/`F401` | typing modernisation + import hygiene | `--fix`, one commit |

`F811` deserves the same suspicion as `F841` even though it is auto-fixable:
in a test file, a shadowed definition is a test that no longer runs under a
name someone believes is covered — the species behind Item 66,
`test_the_parser_sees_every_row`, and the harness regression in Item 65.

⚠️ **Two counting traps, both met while writing this entry.** `ruff check .
--select <RULE>` reports a *different* count than a full run, because
selecting a rule changes which files are examined (per-file ignores stop
applying) — use `--statistics` for per-rule figures. And a rule's total is
not its unfixable count: `F841` is ~112 overall of which only 3 are *safely*
fixable, so quoting either number without saying which denominator it uses
misleads.

**Why this was not fixed while passing through.** Every commit in this arc
that touched a linted file measured its count at the parent, found it
identical, and said so in the message rather than reformatting. That was
deliberate: a whole-file typing modernisation inside a data migration or a
docs commit makes the real diff unreviewable, and the reviewer cannot tell
the mechanical change from the meaningful one. The disposition is recorded,
but a commit message is not a place anyone will find it again — hence this
item.

**✅ IMPLEMENTED 2026-09-01.** `3,889 -> 349`, in the order this entry
proposed: defects first, mechanical bulk last, ratchet throughout.

| rule | | commit |
|---|---|---|
| `F821` undefined name | 10 -> 0 | `7458a0a0` |
| `F822` undefined export | 2 -> 0 | `2338cd6e` |
| `invalid-syntax` | 4 -> 0 | `3a1c4d9c` |
| `E402` import not at top | 38 -> 0 | `fcaca6df` |
| `F811` redefined-while-unused | 115 -> 0 | `d13bb805` |
| `F841` unused variable (production) | 13 -> 0 | `c3083a7f` |
| `UP006`/`UP045`/`I001`/`F401`/`UP035`/`F541` | 3,555 fixed | `4f13cc12` |

**The CI ratchet is the part that lasts.** `.github/workflows/build.yml`
gates the rules standing at zero — `F821,F822,F823,F632,F811,E402` — and
widens as classes reach zero. It has already earned it: the mechanical bulk
regressed `F811` 0 -> 18 and `E402` 0 -> 4, both invisible to a green suite
(5,684 passed either way) and both caught only because the ratchet was
widened to cover them.

**"Mechanical" was the wrong word**, and the reason is now a shared lesson —
[docs/lessons/ruff-safe-fixes-are-not-semantically-safe.md](lessons/ruff-safe-fixes-are-not-semantically-safe.md).
A rule ruff classifies **safe** (`UP045`) rewrote `Optional[callable]` to
`callable | None`, which raises `TypeError` at import: `import ppxai` would
not have started. An **unsafe** one (`F841`) produces code worse than the
finding. Both were caught by reading the diff, not by the tool.

**Left deliberately open, with reasons:**

Counts below are measured, not estimated — **re-derive before quoting**
(`ruff check <dir> --select <RULE> --statistics`). The first version of this
closure understated `F401`/`UP035` by half and lumped benchmarks in with
tests, which is how a "remaining" figure becomes untrustworthy.

- **91 `F841` in `tests/`** (plus 9 in `benchmarks/`+`scripts/`). In a test,
  `result = thing()` with `result` unread is often "call it and assert it
  does not raise" — the call IS the assertion. Deleting the binding is
  harmless; deleting the line is not, and ruff chooses per instance. Low
  value against a real risk of silently weakening tests. Its own item if
  anyone wants it.
- **26 `F401` + 11 `UP035`** ruff will not auto-remove. All 26 now sit in an
  `__init__.py` or carry a `# noqa` naming the re-export — the "unused"
  import IS the interface.
- **A handful of `E402`** marked `# noqa` with the reason — imports that must
  follow `register_provider`, `sys.path.insert`, or `importorskip`.

Each is a rule violation encoding a real constraint. Stated, not silenced by
moving code that must not move — the same disposition as the 25
patch-semantics rows in the lazy-import fence.

### Item 66 — the deprecation table only knows the models WE ship [providers / doctor]

**2026-09-10 — this stopped being theoretical, and the way it surfaced is
the point.** `RECOMMENDED_DEFAULTS["anthropic"]` named `claude-sonnet-4-6`:
a previous-generation id this repo neither ships nor prices. It had been
wrong for months at zero cost, because no Anthropic provider existed to
reach it. Shipping the provider (`2306a7f7`) made it live — `/doctor` would
have steered an operator onto a model with **no pricing row**, and an
unpriced model does not error: `calculate_cost` returns 0.0, so `/cost`
reports $0.00 for every request.

Fixed to `claude-opus-5`, and fenced:
`tests/test_recommended_defaults_have_facts.py` now asserts every
recommendation is **shipped** and **priced** by its provider's config, not
merely resolvable. The pre-existing reachability fence stayed green
throughout — the provider was registered and the id matched a `claude-*`
facts glob, so every check it made passed. A recommendation can be
resolvable and still be advice nobody should take.

**The class is not closed by that fix.** The table still only knows the
models ppxai ships, so a model an operator configures that we have never
heard of gets no deprecation advice at all.


**Filed 2026-08-31.** Found by sweeping the **operator's** configured ids
instead of the example config's — a distinct defect from Item 38, which swept
what ppxai ships.

Ten NVIDIA models were configured on the operator's machine. **All ten are
dead**: nine HTTP 410 with dated end-of-life bodies, plus
`moonshotai/kimi-k2.6` returning HTTP 404 `"not found for account"`. Five of
the ten had **no deprecation row at all**, so `/doctor` said nothing about
them:

| id | EOL (from its own 410) | previously in table? |
|---|---|---|
| `qwen/qwen3-coder-480b-a35b-instruct` | 2026-06-11 | ❌ |
| `qwen/qwen3.5-397b-a17b` | 2026-07-27 | ❌ |
| `meta/llama-4-maverick-17b-128e-instruct` | 2026-07-27 | ❌ |
| `mistralai/mistral-large-3-675b-instruct-2512` | 2026-07-23 | ❌ |
| `nvidia/llama-3.3-nemotron-super-49b-v1.5` | 2026-08-26 | ❌ |

Rows for all five are now shipped. The nemotron date is the instructive one:
**2026-08-26, five days before the sweep.** No catalog diff run weekly would
have been late enough to matter, and NIM publishes no deprecation calendar.

**The structural point.** `MODEL_DEPRECATIONS` is populated from the ids in
`ppxai-config.example.json` — so `/doctor`'s coverage is bounded by what *we*
ship, while its job is warning about what the *user* runs. A user on a model
we never shipped gets silence, which is indistinguishable from approval. The
five rows above patch this instance; the general fix is for `/doctor` to treat
"configured id absent from the provider's catalog" as a finding in its own
right, rather than relying on a hand-maintained table to have anticipated it.

**✅ IMPLEMENTED 2026-08-31 — and the design decision turned out to be
already made.** The item listed three options (opt-in `--probe` flag, shipped
catalog snapshot, or manual sweep) as though this needed new plumbing. It did
not: **`/doctor probe` already exists** and already fetches each provider's
`/models`, using the result only for context-limit drift. The finding this
item asks for is computable from a listing the command has in hand, so it
costs **no extra request** and leaves `/doctor` offline-safe by default —
which was the whole worry.

`detect_uncatalogued_models()` (`ppxai/commands/doctor.py`) reports every
configured id absent from its provider's catalog, skipping any id that
already carries a deprecation row — the table has said something more precise
(a *dated* shutdown) and repeating it vaguely would bury it.

**What it deliberately does NOT claim.** Absence is a weaker signal than a
410, so a finding reads "not listed, check it", never "dead", and names both
shapes the user might find on calling: a 410 with an end-of-life date
(retirement) versus a 404 "not found for account" (entitlement). An
unreachable provider and an empty catalog report **nothing** — "we could not
see the catalog" must never render as "your models are gone". And it cannot
be inverted into a liveness check, because presence proves even less:
`kimi-k2.6` was listed and still 404'd on every call.

Fenced by `tests/test_doctor_uncatalogued.py` (17 tests). Three mutations
verified: dropping the empty-catalog guard, dropping the deprecation-table
deferral, and rewording the report to assert death each fail.

One caveat worth stating: this closes the *structural* gap, not every case.
An id absent from the catalog is caught; an id that is listed but not
entitled to this account is not, and cannot be without calling it. That
residue is what the periodic per-id sweep is for.

Related: [[Item 38]] (the shipped-config half) and
`docs/lessons/absence-is-invisible-in-listings.md`.

### Item 63 — benchmark conclusions are hand-typed into code, unlinked and unchecked [benchmarks / providers]

**Filed 2026-08-30** from ADR 0012 Q0h. Design decided there; this is the
tracking entry. Not on the 2026-09-27 deadline path — sequenced after W3.

`BenchmarkResult` (`benchmarks/llm-eval/results.py`) captures
`overall_score`, `category_scores`, `test_results` — the **measurements**.
It has no field for what they *mean*, so behavioural conclusions reach the
code by a human retyping them:

    #   o4-mini: 10.9% native → 62.5% prompt-based (native returns empty responses)
    #   gpt-4.1-mini: 60.9% native → 71.9% prompt-based (hybrid tool_json_in_content)
    PROMPT_BASED_MODEL_PREFIXES = ("o4-mini", "gpt-4.1-mini")

(`openai_native.py:53-55`.) A measured conclusion as a comment above a
hardcoded tuple: nothing links it to the run, nothing rechecks it, nothing
fails when it rots. **Same shape as Item 61**, which is the defect ADR 0012
exists to remove — a fact declared in one place and verified by nobody.

**Fix (Q0h):** benchmark runs append
`benchmarks/tuning/<provider>_<model>.json` carrying `recommended_facts`
(in `ModelFacts` shape) + `rationale` keyed by field, referenced by run id.
Separate from `BenchmarkResult` on purpose: a score is a measurement, a
recommendation is an interpretation, and they have different lifetimes — a
re-run replaces the former while the latter may be reviewed or superseded.
One format then serves a maintainer promoting it into the shipped table, an
operator dropping it into config, and `/doctor` scaffolding from it.

**Depends on:** ADR 0012 W1 (defines `ModelFacts`). **Blocks:** nothing.

---

---

## Recently moved out of debt scope

These items left the debt inventory because they're not bug-fix-class
follow-up — they're feature work belonging on the roadmap, or they
shipped already.

- **Item 14 — Anthropic provider** → moved to roadmap 2026-05-05.
  See [ROADMAP.md §"v1.19.x - Anthropic Provider (Phase 1 shipped, v1.19.1)"](../ROADMAP.md#v119x---anthropic-provider-phase-1-shipped-v1191).
  Original v1.18.2 entry preserved at
  [docs/archive/DEBT-INVENTORY-v1.18.2.md](archive/DEBT-INVENTORY-v1.18.2.md#item-14--add-anthropic-provider-with-explicit-tos-aware-auth-fallback)
  for full design rationale (TOS warning text, OAuth fallback caveats).

---

## Open (continued)

Items 36, 37, 75-77, 79 and 83-85 below are still open — they were filed
after Item 14's "moved out of scope" note above and landed under this
heading by mistake. They belong under "## Open" and have rows in "Open
at a glance"; this sub-heading marks that they are not "recently moved
out of debt scope" items.

### Item 36 — per-session sub-agent config + `/subagent` command, persisted in checkpoint [agent platform]

**Context:** v1.19.0 Inc 2 fixed sub-agent provider/model resolution to
be **per-run injected intent** (ADR 0003 §9), NOT inherited from the
interactive chat session. Resolution today: request value →
`execution.default_subagent` (global JSON config; moved from
`tools.agent.default_subagent` in v1.19.1, ADR 0010) → 400. The
interactive session's *active chat provider* is deliberately not consulted
(that was the bug: `/agentrun` resolved a stale global default and ignored
the run's intended model).

**What's missing (the middle layer):** a **per-session sub-agent default**
between the request and the global JSON config. User decision 2026-06-15:

- A `/subagent` slash command to configure, per session, the default
  provider/model (and later budget/tool-grant) for sub-agents spawned
  from that session — e.g. "in this session, sub-agents default to a
  cheap fast model."
- **Persist it in the session checkpoint/status file** so a session
  restart revives the per-session sub-agent config (and it can be
  re-adjusted live).

**Target resolution chain once this lands:**
`request value → per-session sub-agent config → execution.default_subagent (global) → 400`.

**Why deferred (not Inc 2):** touches the session checkpoint format + a new
slash command surface across clients — too big for the Inc 2 provider-fix.
Natural fit alongside the session/spawn machinery (≈ Inc 6-7, when
checkpoint state and `spawn_subagent` land). The Inc 2 fix already
established the correct *contract* (per-run intent, never chat-session
inheritance); this adds the convenience layer.

**Branch when ready:** part of `feat/agent-platform-stage-2` (Inc 6/7) or
its own `feat/subagent-session-config`.

---

### Item 37 — agent-platform (v1.19.0) watchlist [agent platform]

Low-severity, correctness-neutral items from the Inc 5–7 codex/copilot
reviews. None block the MVP; grouped here so they're discoverable when the
relevant follow-on work is scheduled.

**a. sub-agent wait: disk-poll fallback.** `SpawnSubagentTool._await_child`
awaits the child's background `asyncio.Task` directly via
`registry.get_run_task(run_id)` (no 20×/sec `meta.json` polling on the happy
path; on wait-cap timeout it CANCELS the child, not orphan; cap = child
`time_s` budget else `_DEFAULT_CHILD_WAIT_S=300`). A **bounded disk-poll
fallback** remains for the no-task-handle case (child already finished, or a
test seam bypassing `run_in_background`). Unify once every spawn path
guarantees a task handle.

**b. N=1 concurrency only.** Parent awaits one child to terminal before its
tool call returns (ADR 0003 `max_concurrent_subagents=1`). N>1 fan-out + the
backpressure cap is deliberately out of MVP scope.

**c. `tool_targets()` fixed backend list (copilot 2026-06-16) — MITIGATED.**
The egress target enumeration for `web_search`/`get_weather` in
`engine/tools/network_policy.py::_NETWORK_TOOLS` is a hard-coded list of every
backend host a tool could reach (the AC-2 superset-rule fix). **Maintenance
hazard:** if a new `web_search` backend is added and `_NETWORK_TOOLS` is NOT
updated, a run could reach an un-allowlisted host with no
`network_policy_denied` event — a silent AC-2 regression. **Mitigation
landed:** `tests/test_network_policy.py::TestBackendCoverage` (commit
`a8e7247d`, Item 37 g/c/f wave) source-scans the web tool modules for URL
literals and fails on any host missing from `_NETWORK_TOOLS`, plus pins the
known backends against deletion. Extended 2026-07-12: the scan now also
covers `web.py` (free-tier search/weather) and catches f-string scheme
placeholders (`f"{scheme}://wttr.in/…"`) that a bare `https?://` regex
misses. Residual (acceptable): a backend whose host arrives purely from
config/data (no source literal) would still evade the scan — deriving the
set from a single source remains the structural fix if one is ever added.

**d. `_ppxai_overflowed` private queue flag (copilot 2026-06-16).** The Inc 3
SSE slow-consumer self-heal sets a private attribute on the asyncio.Queue to
signal "resync from disk." Works, but it's a brittle convention (relies on an
ad-hoc attribute). Acceptable for MVP; consider a typed wrapper if the event
fan-out grows.

**e. Cancel latency: cooperative polling vs blocking calls (secondary review
2026-06-16).** `RunControl.check()` is evaluated only at `chat_with_tools`
tool-loop boundaries, so a `POST /runs/<id>/cancel` issued while the engine is
inside a long blocking call does NOT halt the run until that call returns. Two
such calls: `provider.oneshot` / the LLM HTTP request (bounded by the provider
timeout), and `SpawnSubagentTool._await_child` (up to the child `time_s` budget
else `_DEFAULT_CHILD_WAIT_S=300`). **Verified:** cancel is *safe* (stops at a
clean checkpoint, never mid-tool-call → no truncated `events.jsonl`/artifacts)
but *not immediate*. `cancelling → cancelled` can lag by the in-flight call's
duration. Acceptable for MVP; a future increment could race `check()` against
the blocking await (e.g. `asyncio.wait` with a cancel event) for snappier
cancellation. Document the latency in the API guide; no code change for MVP.
**RESOLVED 2026-11-22** (owner: "user asking stop we stop"): a cancel now
stops a model call or search at once (option B, `RunControl.interruptible`)
and a running tool, sub-agent waits included (`RunControl.stop_tool`: the
tool is cancelled, gets `TOOL_STOP_GRACE_S` = 5 s to clean up, then the run
ends `cancelled`, resumable). The "never mid-tool-call" guarantee is given
up on purpose: a tool cut off mid-way can leave a partial artifact in the
workdir. See section C of
docs/analysis-chat-streaming-and-interrupts.md.

**f. Egress is application-layer; no DNS-rebinding / private-IP defense
(secondary review 2026-06-16).** `NetworkPolicy.check()`
(`engine/tools/network_policy.py:222`) matches `urlparse(url).hostname` against
the allowlist *strings* — an application-layer check performed before
`urllib`/`httpx` opens the TCP connection. **Gaps verified in code:** (1) an
allowlisted host whose DNS an attacker controls can rebind to `127.0.0.1`/a
link-local address between the check and the connect → SSRF against localhost
services (classic TOCTOU/DNS-rebinding); (2) no rejection of allowlist entries
that *themselves* resolve to private/loopback/link-local IPs; (3) `scheme ""`
is accepted (line 228) alongside `https`. For the MVP — read-only tools, no
shell, trusted operator-authored allowlists — string-matching is standard and
sufficient. **For an untrusted-code production tier**, egress needs
network-layer enforcement (egress proxy, `iptables`/NetworkPolicy, or a custom
resolver that rejects private/loopback IPs and pins the resolved address
through to connect). This aligns with — and should land alongside — the
deferred **tier-d OS-isolation** work (ADR 0003 §3), which the shell-tool
rejection already defers to. Until then, treat `allow_outbound` as "trusted
operator input," not "safe against a hostile agent."

**g. `_strip_section` couples the AC-1 prompt filter to markdown formatting
(secondary review 2026-06-16).** `agent_scoped_tools.py:42` strips off-grant
shell guidance by locating the section end via `prompt.find("\n## ", ...)` and
matching the literal header `"## Shell wrapper context"` (line 220). **Verified
brittleness:** if the base prompt renderer later changes that section's
heading level (`### `), wraps it in XML/`<details>`, or renames it, the strip
silently no-ops and shell instructions leak into the prompt of a run with NO
shell grant. **Severity: token-waste, not a security breach** — the
`ScopedToolManager.execute_tool` chokepoint still hard-denies the shell call
(AC-1 holds); the LLM just wastes tokens attempting it. **Better design:** the
prompt generator should build the shell block conditionally from a
`has_shell_grant` flag passed down, rather than always-concatenating and
parsing it back out by substring slicing. Worth a covering test now (assert no
shell guidance survives `_strip_section` for a no-shell grant) even before the
modular-prompt refactor.

**Status (updated 2026-06-16, commits `a8e7247d` g/c/f + the e follow-up):**

- **(c) DONE** — `tests/test_network_policy.py::TestBackendCoverage` asserts
  every https host literal in `web_premium.py` is covered by `_NETWORK_TOOLS`,
  plus a pin on the five known backends. Drift now fails CI.
- **(g) DONE** — the shell-wrapper block is gated at the source via
  `ToolManager.get_tools_prompt(include_wrapper_context=)`;
  `_strip_section` deleted. No more markdown-format coupling.
- **(f) PARTIAL** — `NetworkPolicy.check` now denies an allowlisted host that
  resolves to a loopback/private/link-local/reserved IP, and rejects
  bare/empty scheme. **Still deferred:** DNS-rebinding (TOCTOU between check
  and connect) needs network-layer enforcement (pinned-IP connect / egress
  proxy) and lands with **tier-d OS-isolation**. Must NOT ship to an
  untrusted-code tier on the app-layer check alone.
- **(e) PARTIAL** — two layers now stop an awaited child when its parent is
  cancelled: (1) `AgentRunRegistry.cancel_run` CASCADES — it cancels any
  in-flight run whose `parent_run_id == run_id` (recursion-safe, cycle-guarded)
  so a parent cancel never orphans a sub-agent regardless of who's polling;
  (2) `_await_child` polls the parent's cancel flag on a ~100ms tick for prompt
  latency (was: up to the 300s wait cap). **Still deferred:** a cancel issued
  *during the provider HTTP call* (`engine.chat` → `provider.oneshot`) still
  waits for that call to return — racing `control` against the provider await
  is a deep change to the core chat path with real regression risk, out of
  MVP scope.
- **(h) DONE — audit fidelity for multi-backend tools (secondary review
  2026-06-16).** `NetworkPolicy.authorize` previously reported only
  `targets[0]` in the `network_policy_allowed` event, so a `web_search` that
  actually hit Perplexity would log DuckDuckGo. `ToolDecision` now carries
  `approved_targets` (the full superset of allowlisted hosts), surfaced in the
  audit payload (`approved_targets`). `target_host`/`target_path` keep the
  first target for back-compat; the new key is additive. Tests:
  `test_approved_targets_lists_all_backends_not_just_first` /
  `_empty_on_deny`.
- **(i) MOSTLY DONE — agent-tier system-prompt framing (root-cause fix for
  the Perplexity substitution; review 2026-06-16).** Original framing was
  "weak tool-caller → just warn the operator." Re-examination found the real
  cause: `/v1/agent/task` sent the provider's CHAT `system_prompt` (which for
  Perplexity actively encourages native web search) with NO agent framing,
  AND `chat.py` appended a "you have native search, you do NOT need a tool"
  block. So the substitution was a PROMPT problem, not a model ceiling.
  **Fixed:** (1) per-engine `system_prompt_override` (honored by both
  prompt-based + native assembly paths in `chat.py`); (2) `/v1/agent/task`
  sets it to `compose_agent_system_prompt(req.system)` =
  `DEFAULT_AGENT_SYSTEM_PROMPT` ("use ONLY granted tools, no native
  fallback") + the caller's `system` (e.g. ppxai-sre's rendered AGENT.md);
  (3) the native-search-encouragement block is SUPPRESSED when an agent
  override is active. Ownership boundary preserved: the SOUL.md/AGENT.md
  persona artifact stays in the CONSUMER (ppxai-sre); ppxai provides the
  seam (`system` field, already on the request model) + a sane default.
  Tests: `test_agent_system_prompt.py`. **VERIFIED LIVE (2026-06-16):** the
  `benchmarks/agent-behavior/` cross-provider run confirms all four
  providers (perplexity/sonar-pro, gemini-3.1-pro-preview, gpt-5.4-mini,
  nvidia/qwen3.5) use the granted tool with correct results under the
  framing — Perplexity included, no native-search substitution. So 37i is
  **DONE**. **Still optional (low value now):** a `weak_tool_calling`
  warning event when a `/task` targets `native_tool_calling:false` — the
  framing fix addresses the actual behavior, so this is just SRE audit
  nicety; leave unbuilt unless asked.

- **(j) DONE — non-streaming provider call blocked the event loop
  (surfaced by the agent-behavior benchmark, 2026-06-16).** Every
  provider's `chat` non-streaming branch (+ openai responses API) called
  the SYNCHRONOUS SDK inside `async def` with no offload; `/v1/agent/task`
  uses `stream=False`, so one agent run starved the whole asyncio loop
  (server unresponsive to all other requests until the LLM call returned).
  This is the concurrency half of the branch-start "threading/subprocess
  for sub-agents" question. **Fixed:** wrapped the non-streaming calls in
  `asyncio.to_thread` (openai_compat / openai_native completions+responses
  / gemini / perplexity); LLM calls are I/O-bound so the GIL is released
  during the socket wait → real interleaving. PROVEN: independent request
  returns in 0.46s while an agent run is in flight (was: timeout).
  **Deferred (separate axis):** the streaming `/chat` path still starves
  the loop in small bursts (sync chunk iterator); offloading a generator
  is bigger — track if interactive concurrency becomes a problem.
  Subprocess/OS-isolation (tier-d) remains the CPU/security-isolation
  answer, NOT needed for I/O concurrency.
- **(k) DONE — opt-in native web search for the tool-free oneshot tiers
  (Option A, 2026-06-17).** `/v1/oneshot` + `/v1/agent/run` answer from model
  weights only, which made search-native providers (Perplexity, Gemini) near
  useless on those tiers. Resolution: a single config flag
  `tools.web_search.oneshot_grounding` (default **off**) that, when on, switches
  *search-capable* providers into the PROVIDER'S OWN web search at construction
  (Gemini `enable_grounding=True`; Perplexity sonar* searches intrinsically).
  **Option A, not B:** retrieval stays inside the provider API call — no
  `web_search`/`fetch_url` tool is exposed to the model, so the egress perimeter
  is unchanged and `NetworkPolicy` (the `/task`-only egress firewall) is NOT
  involved. Capability-gated: no-op for OpenAI/NVIDIA (`web_search:false`), so
  the flag can never reach for a tool a provider lacks. Wired once in
  `routes/oneshot.py::_build_provider` (the shared construction site —
  `agent_v1._v1_provider_or_400` delegates here, so both oneshot tiers pick it
  up). Tests: `test_oneshot_grounding.py` (flag plumbing, capability gate,
  build-wiring, + a **perimeter-lock AST test** that fails if a web-tool symbol
  is ever referenced in oneshot CODE — guards against drift to Option B). Docs:
  `docs/api-gateway.md` Notes, `docs/archive/plan-oneshot-grounding.md`. **Deferred
  (out of scope, low value):** Perplexity model-substitution when a non-sonar
  model is requested under the flag — risks downgrading a deliberately chosen
  reasoning model, so left to the caller to pass a sonar model.
- **(l) DONE — `/v1/agent/run` loopback carve-out (refines §H, 2026-06-17).**
  §H (commit aa989cef) protected the WHOLE `/v1/agent` prefix on loopback,
  which broke the web `/agentrun` command: its only agent verb POSTs the
  tool-free `/v1/agent/run` and the browser carries no bearer → 401 under a
  file token store. Fix: two scoped, fail-closed loopback exemptions UNDER the
  protected prefix — (1) exact path `/v1/agent/run` (tool-free oneshot tier,
  same class as the already-exempt `/v1/oneshot`); (2) `GET /v1/agent/runs/<id>`
  + `/events` ONLY when the run is UNOWNED (`owner=None` — the kind a token-less
  local client creates), via `_is_loopback_unowned_run_read`. OWNED runs (every
  `/task` run, every bearer-created run), list, cancel, and unknown-run reads
  stay 401 even on loopback; remote never exempt. Closes the confidentiality
  gap a naive "exempt all of /v1/agent on loopback" would open (other owners'
  transcripts + tool output). Tests: 14 in `test_tokens_v1_route.py`. Verified
  live on the rebuilt server (web launch→tail→read token-less OK; protected
  surface 401).
- **(m) DONE — web `/agentrun` fire-and-forget (2026-06-17).** `/agentrun`
  AWAITED its own SSE tail inline, blocking the chat prompt until the run
  finished — defeating the background run registry the whole platform is built
  on. `_dispatchAgentRun` now launches, frees the prompt, and tails+posts the
  result detached (`_watchAgentRunDetached`, not awaited); the result appends
  out-of-band and the Inc-9 background_agents badge shows it running meanwhile.
  Web-client-only. **Deployment lesson (cost a debugging round):** web JS is
  bundled into the `ppxai-desktop` binary and the launcher RESTORES it to
  `~/.ppxai/web/` on every start, so a web-asset change needs a `ppxai-desktop`
  REBUILD — copying into `~/.ppxai/web/` is reverted on next launch. Tests:
  `test_web_command_dispatcher_v18_1.py::TestAgentRunFireAndForget` + size fence
  300→340 (documented). Verified live: `ls`/`/pwd` ran while a run was active;
  `✅ completed` posted out-of-band. **Deferred (design iteration, not started):**
  the full interactive sub-agent UX (tool-capable `/task` launch surface,
  monitor/cancel controls, reattach) across web + VSCode — `/agentrun` only
  covers the tool-free tier today.
- **(n) DONE — Gemini review fixes (2026-06-17).** Four issues, each verified
  against the code before fixing (one proposed fix was empirically worse and
  replaced). **#4 (regression from §J):** the loopback auth exemptions returned
  early without resolving a PRESENT bearer, stamping authenticated local runs
  `owner=None` — fixed by gating the exemptions on `has_bearer` (present-but-
  invalid → 401, never silently exempted). **#1:** the SSRF-guard sync DNS ran
  inline on the event loop per network tool call; the obvious offload was
  measured ~4× slower (2.4s vs ms) and broke the egress test, so replaced with a
  30s TTL memo (`_resolve_cache`) — repeated checks do zero DNS. **#2:**
  `active_summary()` scanned `list_runs()` (disk) on every lifecycle event;
  replaced with an in-memory `_active` index maintained at each transition
  (O(active), no disk). **#3:** `_await_child` summed `waited += tick` (drifts
  under load); switched to `time.monotonic()`. Tests: +3 in test_tokens_v1_route
  (`TestLoopbackHonorsProvidedBearer`), +4 in test_network_policy (cache), +2 in
  test_background_agents_mirror (no-disk / cancelling). Call-graph §L. **Lesson:**
  the theoretically-correct async-DNS fix was empirically slower in this env —
  verified-then-replaced rather than shipped on plausibility.
- **(o) DONE — second review round (2026-06-17).** Two more, both verified
  against the committed tree first. **Cancel-cascade disk reads:**
  `_cancel_run_cascade` did `store.load_meta(child_id)` per in-flight control to
  read `parent_run_id` (O(C·D) disk on the loop during cancel); now carried in
  the in-memory `_active` index and read from memory (zero disk).
  `active_summary()` still projects badge fields only. **Fixed-name temp files
  (defense-in-depth, NOT a live bug):** `persist_meta` + token-store `_save`
  wrote to hardcoded `*.tmp` names; harmless in our single-process async model
  (per-run slot dirs make meta tmps distinct; no await between write+replace),
  but a multi-worker `uvicorn --workers N` deployment WOULD race — switched both
  to `tempfile.mkstemp` + temp-cleanup-on-failure. Tests: +1 cascade-no-disk,
  +2 persist tmp. Call-graph §L. **Severity honesty:** the temp-file race was
  filed/fixed as future-proofing with the model caveat stated, not dressed up as
  a current corruption bug.
- **(p) — external review round (Gemini/antigravity + Codex, 2026-07-02/03).**
  Two independent reviews of the branch (during the `/task` T1–T2 work).
  **Fixed + tested:** (1) loopback `X-Forwarded-For` spoofing — `_is_loopback`
  now rejects any request carrying a forwarding header, AND uvicorn defaults
  `forwarded_allow_ips=""` (trust no proxy) via `_forwarded_allow_ips()`,
  overridable with `PPXAI_FORWARDED_ALLOW_IPS`; (2) filesystem-seal deny globs
  now match a bare name anywhere (`.env`/`secrets`, not only `**/.env`);
  (3) **HIGH — filesystem-seal bypass via arg aliases** — `ScopedToolManager`
  now normalizes aliases (`file`→`filepath`, `path`→`directory`) BEFORE the
  egress/filesystem checks, so `read_file(file=…)`/`search_files(path=…)` can't
  slip the jail via the base manager's *post*-check normalization; (4) **HIGH —
  spawn wildcard egress subset** — `_check_egress_subset` probes TWO unguessable
  labels, so a child `*.suffix` glob is approved only if the parent holds a
  covering glob, not one exact subdomain. Commits `ccf9c1fc` (1,2), `5b987fd0`
  (3,4). **Still open (deferred):**
    - **Sync DNS in the SSRF guard blocks the loop on a COLD lookup** (Gemini).
      Distinct from (f)'s rebinding gap: `_host_resolves_to_blocked_ip` calls
      `socket.getaddrinfo` synchronously — TTL-cached (one block per host per
      window) and only on the opt-in tool-capable tier, but a slow/timing-out
      DNS stalls the loop. The async fix needs the whole `execute_tool`
      chokepoint to go async (event-emit callback must stay on the loop thread).
      **Planned:** with tier-d / an egress-proxy rework.
    - **O(N) token verification** (Gemini). `secrets/file.py` hashes every stored
      token per auth (no public id prefix). SHA-256 is µs-fast and the file
      store holds small operator token sets → low DoS risk, but poor scaling.
      **Planned:** `token_id.material` bearer format → O(1) lookup + one compare.
      Land with Inc 8b RBAC.
    - **No role-subset check on mint** (Gemini). `tokens_v1.mint_token` lets a
      scoped caller request arbitrary `roles`. Inert today — roles are NOT authz
      gates (owner is; the F6 owner-scoping was chosen precisely to avoid a
      mint-your-own-role escalation) — but a seam once RBAC lands. **Planned:**
      require `roles ⊆ caller.roles` with Inc 8b RBAC.
    - **`get_weather` http fallback un-allowlistable** (Codex). Its plain-http
      target is always denied under the https-only policy — already documented
      at `network_policy.py:143-144`; drop the http target (or the tool) when
      convenient. Relates to (c).
    - **Filesystem-jail alias completeness — ✅ DONE** (commit `15534784`). The
      alias fix already caught every alias the tool CONSUMES; this closes the
      remaining completeness gap where a cross-group name the tool does NOT accept
      (e.g. `read_file(path=…)`) reached the base past the jail before erroring
      (not a leak — the tool failed on the missing required arg — but a gap).
      `_PATH_TOOLS` now carries `path_required`; `FilesystemPolicy.authorize`
      fails CLOSED for a required-path tool (and any write) whose canonical kwarg
      is absent after normalization. `list_directory`/`search_files` keep the
      workdir "." default. Tests: `test_filesystem_policy.py` (required-missing
      denied, optional-missing allowed, unrecognized-alias denied at jail).
  **Confirmed duplicates (still-known, not re-filed):** Gemini's "50ms disk-poll
  fallback" = (a); "100ms cancel poll" ≈ (e). **Meta:** the alias-normalization
  ordering bug is a general class — any kwarg-inspecting policy must run AFTER
  normalization; the fix hoists it before all checks. Lesson
  `docs/lessons/loopback-ui-auth-exemption.md` corrected (the earlier "gate
  ignores forwarded headers" note was imprecise — uvicorn DOES rewrite
  `client.host`).
- **(a)/(b)** unchanged — promote with the N>1 sub-agent work.
- **(d)** unchanged — only matters if the SSE layer is reworked.

**ppxai-sre integration gaps (filed 2026-06-24 from the code-verified
reconciliation — see [docs/research/2026-06-24-ppxai-sre-integration-reconciliation.md](research/2026-06-24-ppxai-sre-integration-reconciliation.md)
and [docs/research/2026-06-24-ppxai-sdk-mutation-tools-for-sre-agents.md](research/2026-06-24-ppxai-sdk-mutation-tools-for-sre-agents.md);
contract of record is `ppxai-sre/docs/PPXAI-INTEGRATION-V1.19.md`). The written
contract C1–C4 + A3 is effectively MET on `feature/v1.19.0`; these are the
genuine open set. (Lettered q–t; upstream owns p = external review round.)**

- **(q) OPEN — C5 agent-served services routing (entirely unbuilt).** No
  `services` field on `POST /v1/agent/run`, no reverse-proxy route
  `…/services/<name>/...` → bound port, no `EventType.AGENT_SERVICE_DOWN`, no
  inbound network policy (`allow_inbound`), no restart_policy/drain/terminate
  API, no `X-Forwarded-Prefix` semantics (C5.0–C5.5 all absent — verified). **Not
  a regression:** C5 post-dates the `42ed8f00` written agreement and was never
  folded upstream; outlook-monitor ships the documented workaround (FastAPI
  binds ports directly). **Entangled with (b)/(a) and the `agent_n` decision:**
  C5's bound-service inspection path is `runs/<run_id>/agent-<n>/services/<name>/`,
  which needs a REAL multi-slot `agent_n` (today always 0 — sub-agents are
  sibling top-level runs linked by `parent_run_id`, never `agent-1/`). The proper
  `/task` design IS the C5 + `agent_n`-nesting design — they cannot be decided
  separately. **Planned:** v1.19.x `/task` design iteration (debt 37m follow-on)
  or v1.20.x. **Trigger to revisit:** when `/task` proper design opens, or when a
  long-lived ppxai-sre service agent (incident-responder / cost-optimizer /
  cert-monitor / log-analyst) needs bound-port routing.

- **(r) RETIRED (2026-07-07, landed across T5–T7) — `state.json` now persisted
  (Inspection Triplet complete on the flat `agent-0/` slot).**
  `AgentRunStore.persist_state/load_state` + the `FilesystemAgentRunStore`
  implementation landed with T5; producers: T5 `waiting` park (+ resume
  `last_response`), T6 `completed_pending_ack` hold + `finalized`
  (`result_ready_at`/`result_chars`, `via`/`acked_at`), T7 resumable-stop
  checkpoint, restart-sweep (`via:"restart_sweep"`), and resume
  (`resumed_from`). Consumer: T7 `POST /runs/{id}/resume` + the
  `resume_refusal` decision matrix. Original context: the run slot wrote `meta.json` + `events.jsonl`
  but NOT `state.json` (`agent_runs.py` comments said "Inc 2-3"); a consumer
  expecting the full ADR-0005 Triplet (e.g. ppxai-sre `heartbeat.py` reconstructing
  `AgentBeatState`) found no file. **No longer a standalone item** — folded into the
  `/task` lifecycle plan ([plan-task-command-sequencing.md](plan-task-command-sequencing.md));
  each piece lands with the increment that uses it (vertical-slice contract).
  Stays flat `agent-0/`; the multi-slot/service-state Triplet is still (q)/`agent_n`
  nesting.

- **(s) OPEN — A3 `run_id`/`parent_run_id` form-vs-substance.** The info A3 needs
  is fully available — `run_id` is the event partition key + `GET /v1/agent/runs/<id>`,
  `parent_run_id` is on `RunMetaResponse` — but NOT literally inside the
  `AGENT_RUN_START.data` dict as the doc's "additive fields on the event" wording
  implies. **Resolution is a coin-flip:** either fold the two fields into the
  event payload for literal compliance, or amend the integration doc to state the
  structural form. **Severity: cosmetic/contract-wording**; no consumer is blocked
  (read from the meta projection). **Planned:** resolve during the
  `MIGRATION-V1.19.md` rewrite. **Trigger to revisit:** migration-doc pass.

- **(t) OPEN — embeddable sandboxed-run SDK API (`build_task_runner` welded to the
  HTTP route).** For the SDK model (ppxai-sre embeds ppxai; its long-running
  agents spawn ppxai sub-agent runs as the safe execution unit for AGENT.md-steered
  MUTATION tools), the run-assembly — `ScopedToolManager` + `NetworkPolicy` +
  budget/cancel + spawn + AGENT.md framing onto an `EngineClient` — currently lives
  at `server/routes/agent_v1.py::build_task_runner`, importing route/FastAPI state.
  A library consumer must import a server-route module or re-implement the security
  wiring. **Ask:** lift it into the engine as a FastAPI-free `build_sandboxed_run(...)`
  API; the HTTP route becomes a thin caller. **Structural precondition** for
  ppxai-sre mutation tools. Pairs with promoting integration asks **A2**
  (deterministic pre-mutation policy hook — the real write-tool unblocker) and
  **A1** (policy-decision audit events) from v1.20.x. See
  [docs/research/2026-06-24-ppxai-sdk-mutation-tools-for-sre-agents.md](research/2026-06-24-ppxai-sdk-mutation-tools-for-sre-agents.md).
  **NOTE — partially overtaken by upstream `/task` T1–T2 (2026-07-02/03):** the
  filesystem-seal (`tools.agent.sandbox` at the time, `filesystem_policy.py`) +
  alias-normalization hardening landed after this was filed; re-verify (t)
  against the current tree before acting — the sandbox surface has moved
  again since (now `execution.task.sandbox`, v1.19.1 ADR 0010). **Planned:**
  v1.19.x `/task` design iteration or v1.20.x.

- **(u) FIXED (2026-07-06) — CORS wildcard + no Host-header validation on the HTTP
  server [SECURITY].** **STATUS:** shipped + tested (16 tests in
  `tests/test_host_cors_security.py`; auth/tokens suites still green). Implemented
  in `server/http.py`: (1) CORS default is now a **loopback-origin regex**
  (`^https?://(127\.0\.0\.1|localhost)(:\d+)?$`) instead of `["*"]`, overridable via
  `PPXAI_ALLOWED_ORIGINS`; (2) a **Host-validation middleware** (outermost) rejects a
  non-loopback `Host` with 400 `invalid_host`, exempting `/health`+`/healthz` (kubelet
  probes send Host=<pod IP>) and OPTIONS (let CORS decide). **Bind-conditional +
  non-breaking:** `_BIND_HOST` set by `run_server`/`run_desktop`; loopback bind →
  strict loopback allowlist (desktop default, no env); wide bind + `PPXAI_TRUSTED_HOSTS`
  → loopback + those hosts (gateway/coder); wide bind + no env → permissive + one-time
  warn (so a server-image-only upgrade never 400s an existing gateway). k8s wiring:
  `deploy/images/session-manager/main.py` threads `PPXAI_TRUSTED_HOSTS`/
  `PPXAI_ALLOWED_ORIGINS` from `INGRESS_HOST` into each per-user pod;
  `deploy/examples/microk8s/session-manager-deployment.yaml` documents it. **Verified
  via TestClient (full ASGI stack)**; live-socket subprocess suite (`test_server_smoke_e2e`)
  is environmentally skipped on this Windows host (pre-existing, CI-Linux/macOS only) —
  NOT run here. **Original analysis retained below.**

  Full analysis:
  [docs/research/2026-07-05-http-server-attack-surface-and-transport-options.md](research/2026-07-05-http-server-attack-surface-and-transport-options.md)
  §"Point 1". **The bug (verified `6add04f6`):** `server/http.py:194-201` sets
  `CORSMiddleware(allow_origins=["*"], allow_credentials=True, allow_methods=["*"],
  allow_headers=["*"])`. Starlette's CORS, given `*` + credentials, **reflects the
  request Origin** back with `Allow-Credentials:true` (it can't legally send literal
  `*` with credentials) — so it behaves as "trust EVERY specific origin, with
  credentials." Combined with **default-OFF auth** (`auth.py:4-8`,
  `PPXAI_API_TOKEN` unset ⇒ unauthenticated) this means **any website the user
  visits can script credentialed requests to `127.0.0.1:54320`** — spend the user's
  provider $, read `/sessions`, drive `/v1/agent/task` if the tier is on, hit
  `/v1/tokens`. Zero user interaction. Also **no `Host`-header validation**, so
  **DNS-rebinding** (rebind `evil.com`→`127.0.0.1`) bypasses CORS entirely (browser
  sees same-origin; TCP lands on ppxai).

  **The fix (two parts, ~15 LoC, no architecture change):**
  1. Replace wildcard CORS with an explicit loopback-origin allowlist. Because the
     port may become random (see A.2 in the research doc) prefer
     `allow_origin_regex=r"^http://(127\.0\.0\.1|localhost):\d+$"` so any loopback
     port passes, no external host does. **Also add the VSCode webview origin** if
     the extension's browser context (not the extension host) makes the call —
     verify which; extension-host `httpx`/`fetch` is not subject to CORS.
  2. Add `TrustedHostMiddleware(allowed_hosts=[loopback names])` as the OUTERMOST
     middleware (add it LAST — Starlette runs last-added first) so a rebinding
     request with `Host: evil.com` is 400'd before any route. Order target:
     `TrustedHost → CORS → auth → activity → routes`.

  **⚠️ DO NOT ship a hardcoded loopback-only `allowed_hosts` — it breaks the k8s
  coder/gateway deployment.** VERIFIED: `deploy/images/session-manager/main.py:428`
  spawns per-user server pods with `python -m ppxai.server.http --host 0.0.0.0
  --port 54320` (bound WIDE, not loopback), fronted by ingress-nginx with a signed
  **cookie** session (`coder_session`, LDAP `auth_request` — NOT the
  `PPXAI_API_TOKEN` bearer; `COOKIE_NAME`/`AUTH_MODE` in the same file). A
  loopback-only Host check would 400 every ingress-forwarded request (Host =
  `ppxai.local`). **So Host-validation + CORS-origin allowlist MUST be conditional
  on bind address / an explicit `PPXAI_TRUSTED_HOSTS` + `PPXAI_ALLOWED_ORIGINS`
  env override**: loopback-only when bound to `127.0.0.1` (desktop default);
  operator-supplied host(s) when bound `0.0.0.0` (gateway/coder). This is the exact
  "local transport locked to loopback; gateway transport is the explicit
  authenticated exception" thesis of the research doc — the fix ENCODES it.

  **Trap for the resume:** CORS/Host changes break clients SILENTLY. Before
  shipping, exercise EACH client against the patched server — (a) web app loads +
  SSE streams, (b) `X-Session-Id` round-trips, (c) VSCode extension works, (d) a
  cross-origin `fetch` from a foreign origin is now BLOCKED (positive test), (e)
  a `helm`-deployed coder pod behind ingress still serves (Host=ingress host
  passes). TUIs are `httpx`/`urllib`, NOT browsers — unaffected by CORS, but still
  hit by TrustedHost, so include them in the loopback allowlist. **Planned:**
  actionable now, independent of the transport-model decision (Options A–D in the
  research doc). **Trigger:** do the CORS+Host fix immediately; the random-port /
  loopback-token / UDS follow-ons (A.2–A.4) can wait.

- **(v) NETWORK-LAYER FIXED (2026-07-06) — cross-tenant pod reachability: per-user
  coder pods are `0.0.0.0`-bound + app-layer-unauthenticated, with NO ingress
  NetworkPolicy [SECURITY, multi-tenant isolation; HIGHER severity than (u);
  distinct layer].** **(u) does NOT resolve this** — (u) is browser-layer
  (CORS/Host) defense-in-depth; this is network/app-layer tenant isolation. Filed
  separately on purpose.

  **STATUS 2026-07-06:** the **network-layer fix (ingress NetworkPolicy) is shipped
  + live-verified.** The per-user egress policy gained `policyTypes:[Ingress]` with
  inbound restricted to exactly (1) the ingress-controller namespace
  (`namespaceSelector`) and (2) the node/kubelet-probe source CIDR (`ipBlock` — the
  probe comes from the NODE, not a pod; omitting it silently breaks readiness).
  Live-verified END TO END: the cross-tenant exploit that returned HTTP 200 on
  `/status,/sessions,/state,/v1/agent/runs` now **times out** from a neighbour pod;
  a real pod still reaches `Ready` (probe path intact, 0 restarts); ingress-nginx →
  pod still HTTP 200 (north-south intact). Live site config
  `deploy/examples/microk8s/networkpolicy.yaml` + a generic opt-in
  `networkPolicy.ingressIsolation` in the Helm chart (`ingressNamespace` +
  `probeSourceCIDRs`; `fail`s if enabled with empty CIDRs). **STILL DEFERRED
  (defense-in-depth):** the app-layer per-session `PPXAI_API_TOKEN` between ingress
  and pod (fix option 2) — the NetworkPolicy is the correct primary layer and
  closes the exploit; the bearer is belt-and-suspenders for a CNI-less deployment
  or a same-namespace-but-authorized caller. Track with Item 3.

  **VERIFIED (`6add04f6`):**
  - Per-user server pods bind `--host 0.0.0.0 --port 54320`
    (`deploy/images/session-manager/main.py:428`).
  - App-layer auth is OFF on those pods; the ONLY gate is the north-south ingress
    path (ingress-nginx `auth_request` → LDAP → signed `coder_session` cookie).
  - `deploy/helm/ppxai/templates/networkpolicy.yaml` declares `policyTypes:
    [Egress]` ONLY (H2 egress hardening — stops a COMPROMISED pod calling out) and
    is **`networkPolicy.enabled: false` by default** (`values.yaml:92`) + needs a
    policy-enforcing CNI (Calico/Cilium). **There is NO ingress NetworkPolicy
    anywhere in the chart.**

  **The gap:** nothing at the network layer restricts WHO may open a TCP connection
  to `:54320` on a per-user pod. So any pod in the namespace (a neighbor user's
  pod, a benchmark job, a compromised sidecar) — or anyone with `kubectl
  port-forward` — can hit `http://<other-user-pod-ip>:54320` directly and drive
  that user's engine, **bypassing the ingress, LDAP, and the cookie entirely.**
  Cross-tenant, unauthenticated, east-west. The ingress-cookie model protects
  north-south only.

  **Why (u) doesn't cover it:** CORS is browser-enforced — a non-browser client
  (`curl`/`httpx`) ignores it. Host validation only helps if the attacker doesn't
  spoof `Host`, which is trivial on a raw request. So a deliberate in-cluster
  attacker sending `Host: <ingress-host>` + the right path still reaches an
  unauthenticated engine after (u) lands.

  **Fix (any of, best = both):**
  1. **Ingress NetworkPolicy (the missing half of H2).** Add `policyTypes:
     [Ingress]` on the per-user pods: `ingress.from` = only the ingress-nginx
     pod/namespace (+ probe source). Correct layer for tenant isolation; pods
     physically can't reach each other. Same CNI dependency + default-off caveat as
     the egress sibling.
  2. **App-layer bearer between ingress and pod.** Session-manager mints a
     per-user/per-session `PPXAI_API_TOKEN`, ingress-nginx injects it; a direct
     pod-to-pod call then 401s. CNI-independent; closes the gap even with no
     NetworkPolicy. Cost: token mint + inject plumbing in the session-manager.
  3. **Both** — proper multi-tenant posture (network isolation + defense-in-depth).

  **Ties to Item 3** (k8s session-manager security tests, still open) — same
  subsystem; "cross-tenant pod reachability" belongs in that hardening scope + its
  test suite. **Planned:** with Item 3 / a coder-deployment hardening pass.
  **Trigger:** before any real multi-tenant coder deployment; higher priority than
  (u) if coder is shipping to more than one user.

- **(w) CLOSED (2026-07-11) — external review round (Antigravity, of T3–T8a).**
  8 findings on the agent architecture; each verified against the code before
  acting (verify-don't-assume). **Fixed + tested (landed with this entry):**
  (1) CORS: a literal `*` in `PPXAI_ALLOWED_ORIGINS` is dropped with a warning
  instead of reaching Starlette next to `allow_credentials=True`
  (`http.py::_cors_kwargs`; wildcard-with-credentials would reflect ANY origin);
  (2) VSCode `/task` black-box UX: `httpClient.agentRunEvents()` now tails
  `GET /runs/{id}/events?live=1` (same wire parsing as web `_tailEvents`) and
  `taskController.runWatch` is tail→poll (web `_runWatch` parity) — action
  events render as one-line transcript entries, heartbeat/lifecycle filtered;
  (3) unbounded watcher fetches: all 7 agent REST calls carry
  `AbortSignal.timeout(15s)` so a hung connection counts as a poll failure and
  the `pollMaxFailures` tripwire actually fires (the long-lived events stream
  is exempt by design); (4) consent-park latency: an `agent_waiting` stream
  event raises the QuickPick immediately (shared, token-deduped
  `maybeAskConsent` across tail + poll paths) instead of waiting out a poll
  backoff of up to 30s against `consent_ttl`. Sentinels extended:
  `/events?live=1` endpoint parity, `agentRunEvents` in the backend-interface
  check, new `TERMINAL_EVENTS` set-parity test. **Reviewed + REJECTED (the
  reviewer's updated pass re-asserts these without new evidence — recorded here
  so future rounds don't re-litigate):**
    - *"Brittle IPv6 Host parsing / `[evil.com]` bypass or ValueError"* — false.
      `http.py` guards `.index("]")` with `and "]" in host` (no ValueError
      path), `[evil.com]` extracts `evil.com` which still hits the allowlist
      (rejected), and every malformed shape (unclosed bracket, multi-colon)
      falls through to the allowlist check — all paths fail closed. `urlsplit`
      would be cosmetic (and raises on invalid ports, needing its own guard).
    - *"sweep_orphans() in get_agent_run_registry() risks concurrent races"* —
      false in this process model. Every caller is an `async def`
      route/middleware (verified: all 9 agent_v1 routes, `/state`, auth
      helper); the getter has no `await` between check and set, so it cannot
      interleave on the event loop. Separate uvicorn workers each sweeping once
      is the CORRECT T7 semantic (fresh process = orphaned futures). A lifespan
      hook would lose the laziness (touch `~/.ppxai/runs/` even with the agent
      tier off). Invariant now pinned in a comment at the getter — add a lock
      IF a sync-def/threadpool caller ever appears.
    - *"`task = req.task or spec.task` is dead code"* — deliberate; the inline
      comment at the site already documents it as forward-compat for relaxing
      `AgentTaskRequest.task` to optional.
    - *"naive quote-strip in respondCmd"* — byte-identical to the web client's
      strip (verb-for-verb parity is the T8a contract); an escaped quote in a
      consent free-text answer rides harmlessly as literal text.

**Branch when ready:** (f)-rebinding + (e)-provider-call + (p)-sync-DNS land with
tier-d OS-isolation; (p)-token-O(N)/role-mint with Inc 8b RBAC; (a)/(b)/(q) with
N>1 sub-agents + the `agent_n`-nesting / `/task` design; **(r) RETIRED
(landed across `/task` T5–T7, 2026-07-07)**; (s) with the
v1.19.x→migration-doc rewrite; **(t) RETIRED** (2026-08-08, `eeb82076`) — T8b was the forcing function
and it resolved in favour of embedding: `build_task_runner` was extracted to
`ppxai/engine/task_runner.py`, so the TUIs drive the registry in-process and
no client grew an HTTP transport. The SDK-embedding question (t) tracked is
answered by that extraction; **(u) DONE** (CORS+Host fix, bind-conditional, shipped `b1e5b3a4`); **(v) ingress
NetworkPolicy + optional app-layer bearer for cross-tenant coder isolation, with
Item 3**; (d) with an SSE rework; (i) with a per-model capability-hint pass (cheap,
anytime).

---

### Item 75 — second-level "argument kinds" schema for command completion [commands / completion]

**Filed 2026-09-21.** Owner decision at ADR 0007 step 5 close-out — debt
item, not now (`docs/plan-adr-0007-completion-service.md` §"Open owner
decisions", item 3).

**What's wrong:** `CommandSpec.subcommands: list[tuple[str, str]]`
(`ppxai/commands/factory.py:189`, restated at `:277`) can express only ONE
argument position. Five static tables stay hardcoded in
`ppxai/engine/completion.py` because a real SECOND argument position has
nowhere to live in the spec without publishing its values as first-level
subcommands in `GET /commands` and `/help`, which they are not:

| Table | Line | Feeds |
|---|---|---|
| `_USAGE_DISPLAY_MODES` | `completion.py:94` | `/usage show <mode>` |
| `_CHECKPOINT_BACKENDS` | `completion.py:101` | `/checkpoint backend <backend>` |
| `_THEME_NAMES` | `completion.py:108` | `/theme <name>` |
| `_EMOJI_OPTIONS` | `completion.py:124` | `/theme emoji <on\|off>` |
| `_TASK_RESPOND_ANSWERS` | `completion.py:144` | `/task respond <id> <answer>` |

`_THEME_NAMES` is a separate sub-problem layered on top of the same
symptom: it restates a RUNTIME registry (`CUSTOM_THEMES` /
`DEFAULT_THEME` / `CYCLE_THEMES` in `ppxai/tui/themes/themes.py`), not a
second argument position — `_complete_theme` merges it into the FIRST
argument alongside the declared `list`/`emoji` subcommands
(`completion.py:597-608`). Pointing the engine at the real theme registry
to de-duplicate it would be a NEW `engine -> tui` import, which
`tests/test_no_new_lazy_imports.py` fences at zero
(`ppxai/engine/` imports nothing from `ppxai.commands`, and by the same
principle nothing from `ppxai.tui`) — so fixing the duplication and fixing
the schema gap are two different changes, not one.

**Blast radius:** none today — the five tables work, are exercised by
`ppxai/engine/completion.py`'s own tests, and only drift if a command's
second-level values change without the table being updated by hand (which
is the actual cost: five places someone has to remember, not five bugs).
`GET /commands` and `/help` do not currently advertise second-level
values for any command, declared or not, so there is no missing-feature
symptom visible to a user — only the duplication cost to a maintainer.

**Trigger to revisit:** a sixth command needing a second argument
position, or `/help <cmd>` growing subcommand-argument display (tracked as
its own open owner decision, plan doc item 2) — either would be a natural
place to design the schema extension once, instead of bolting on a sixth
static table.

**Effort:** ~1–2 d for the schema extension (a typed second-level shape on
`CommandSpec`, threaded through `GET /commands`, `/help`, and the five
completion call sites) + a separate, smaller pass to point `_THEME_NAMES`
at the real registry once the `engine -> tui` inversion question is
answered on its own terms.

---

### Item 76 — fold chat-shaped-ness into the command roster [commands / web]

**Filed 2026-09-21.** Owner decision at ADR 0007 step 5 close-out — debt
item for now (`docs/plan-adr-0007-completion-service.md` §"Open owner
decisions", item 4).

**What's wrong:** web's `STREAMING_COMMANDS`
(`ppxai/web/shared/command-dispatcher.js:51-54`) is a literal set of 8
command names (`/generate`, `/explain`, `/test`, `/docs`, `/debug`,
`/implement`, `/convert`, `/spec`) whose response IS the chat stream
rather than a `POST /command/<name>` result — it is the ONE literal the
parity fence's generic catalog detector deliberately exempts
(`tests/test_command_parity_fence.py:177-196`, `STREAMING_COMMANDS`
listed by name in the exemption table with its own explanatory comment).
Every other hand-written command roster in the client layer was deleted by
ADR 0007 steps 1–5; this is the one restatement of command DATA (which
commands are chat-shaped) that survived, because `CommandSpec` has no
field for it.

**Fix shape:** a `chat_shaped: bool` (or similarly named) field on
`CommandSpec`, published through `GET /commands`, would let
`command-dispatcher.js` derive the set from the fetched roster instead of
hardcoding it — deleting `STREAMING_COMMANDS` and its fence exemption
the same way steps 3a/3b deleted `commands.js`/`commands.ts`. This is a
schema change to a published payload (`GET /commands`), not a refactor —
every consumer of that endpoint (web, and anything else that fetches the
roster) starts seeing a new field, which is why it wants an owner
decision rather than being folded into step 5 silently.

**Blast radius:** low and contained — one file, one 8-name set, one fence
exemption row. Nothing currently reads `STREAMING_COMMANDS` from outside
`command-dispatcher.js`. The risk is entirely in the schema addition
being done sloppily (e.g. a field that doesn't generalize to VSCode's
own streaming-shaped commands, `coding.stream` in the client_action
table), not in the deletion itself.

**Trigger to revisit:** the next time `GET /commands`'s schema changes for
an unrelated reason (natural place to add a field in the same breaking
change), or if a second client grows its own hardcoded chat-shaped set —
two independent restatements of the same fact would be the point where
"debt item for now" should become "do it now".

**Effort:** ~2–4 h — add the field to `CommandSpec` and the roster
serializer, mark the 8 commands, update `command-dispatcher.js` to read it
off the fetched roster, delete `STREAMING_COMMANDS` and its fence
exemption row, confirm the parity fence still passes with one fewer
exemption.

---

### Item 77 — dead client code left after the ADR 0007 step-5 VSCode migration [commands / vscode / rich]

**Filed 2026-09-21.** Found while auditing the step-5 follow-ups above.

**What's wrong, verified by grep:**
- `vscode-extension/src/httpClient.ts` methods `listFiles`, `getFileTree`,
  `reloadBootstrapContext`, `getBootstrapStatus` have zero callers.
  `grep -rn "\.<method>(" vscode-extension/src ppxai tests` and a second
  pass, `grep -rn "<method>" vscode-extension --include="*.ts" --include="*.js" | grep -v node_modules | grep -v httpClient.ts`,
  both return nothing outside their own definitions in `httpClient.ts`.
  These four were the HTTP-client half of the `/ls`/`/tree`/`/context
  reload`/`/context show` VSCode intercepts that step 5 replaced with
  factory routing (`POST /command/<name>`) — the intercepts calling them
  were deleted, the client methods were not.
- `ppxai/rich/ui.py::display_tool_help` had no production caller.
  **Done, 2026-09-27 (commit `1a54fe87`):** the function and its
  `tests/test_ui.py::TestToolHelp` class were deleted along with several
  other dead-code finds from the same graphify pass; `tests/test_ui.py`
  no longer exists and `grep -rn display_tool_help ppxai tests` matches
  nothing.

**Update (2026-09-21, commit `beffa197`).** Four more `httpClient.ts`
methods went dead the same way, this time from the `/checkpoint`
migration (open owner decision 7): `getCheckpointStatus`,
`listCheckpoints`, `setCheckpointBackend`, `clearFileCheckpoints`.
Verified: `grep -rn "\.<method>(" vscode-extension/src ppxai tests`
for each of the four returns nothing outside their own `def` in
`httpClient.ts`. These were the HTTP-client half of the old
`/checkpoint` modal/list/backend-switch flow that the deleted
`LEGACY_INTERCEPTS` mechanism drove; the intercepts calling them
(`handlers/commands.ts`) are gone, the client methods were not.
`undoCheckpoint` is NOT dead — it still has real callers
(`chatPanel.ts:2106`, `chatPanel.ts:2184`, `ppxai/web/app.js:651`,
`ppxai/web/app.js:1981`) and stays out of this item.

**Blast radius:** none — dead code, not reachable from any command path.

**Trigger to revisit:** next pass through either file; cheap to delete
whenever someone is already editing nearby (same shape as the
`display_file_editing_help` deletion in the step-5 follow-ups above,
which removed a sibling dead function the same day this was found).

**Effort:** ~15min — eight method deletions in `httpClient.ts` (four
original plus the four `/checkpoint` wrappers above, plus their TS type
declarations if any). The `ui.py` half is done — see the update above.

---

### Item 79 — `EngineClient`'s Agent Mode notification reads a `checkpoint_dir` attribute `CheckpointManager` doesn't have [checkpoint / dead code]

**Filed 2026-09-21.** Found while auditing debt Item 78 (test-suite
hermeticity, closed — see "Closed (recent)" below).

**What's wrong, verified by reading the code:** `EngineClient`'s Agent
Mode notification (`ppxai/engine/client.py`, inside the
`backend == "file"` branch, ~line 807) does:

```python
checkpoint_path = getattr(
    self._checkpoint_manager, "checkpoint_dir", None
) or f"~/.ppxai/sessions/checkpoints/{self.session.session_name}"
```

`self._checkpoint_manager` is a `CheckpointManager`
(`ppxai/checkpoint.py:376`), and `CheckpointManager.__init__` sets
`self.working_dir`, `self.session_id`, `self.backend_mode`, and
`self.backend` — no `checkpoint_dir`. `checkpoint_dir` exists only on
`FileCheckpointBackend`, one layer down, at
`self._checkpoint_manager.backend.checkpoint_dir`. So the `getattr`
always returns `None`, the `or` always falls through to the literal,
and the literal branch is the ONLY branch that has ever run — a
comment right above it already explains a previous, similar bug this
literal replaced (it used to hardcode the wrong parent directory,
`~/.ppxai/checkpoints/<session>` instead of
`~/.ppxai/sessions/checkpoints/<session>`), which is presumably how a
`getattr` that never resolves went unnoticed: the fallback was tested
against the OLD wrong path being fixed, not against whether the
`getattr` itself ever fires.

**Blast radius:** none today — the literal fallback happens to be
correct, since it duplicates `FileCheckpointBackend.checkpoint_dir`'s
own construction (`Path(SESSIONS_DIR) / "checkpoints" / session_id`).
It becomes a real bug the moment the two expressions diverge (e.g. a
future per-backend override, a session-id transform), because nothing
would fail — the message shown to the user would just quietly start
naming the wrong directory again, the exact failure class this code's
own comment was written to prevent.

**Fix:** read the attribute off `self._checkpoint_manager.backend`
instead of `self._checkpoint_manager` itself — e.g.
`getattr(getattr(self._checkpoint_manager, "backend", None), "checkpoint_dir", None)`
— or, more simply, drop the `getattr` entirely and read the string
`self._checkpoint_manager.backend.checkpoint_dir` behind an
`isinstance(self._checkpoint_manager.backend, FileCheckpointBackend)`
guard, matching the `backend == "file"` check the branch is already
inside.

**Trigger to revisit:** cheap, no urgency — next pass through
`client.py`'s agent-mode notification code, or whenever this file is
already open for something else.

**Effort:** ~10min — one attribute path fix plus a regression test
asserting the notification string names the backend's REAL
`checkpoint_dir`, not just a plausible-looking literal.

---

### Item 83 — the serial test suite got ~2x slower per test since July, and the cause is not found [tests / performance]

**Filed 2026-09-27** (owner decision: record as debt, don't chase it now).

**Measured:** Windows serial, 2026-07 (v1.19.1 session): ~5,078 tests in
~10.5 min, ~0.12s per test. 2026-09-27 before the fixes: ~6,900 tests in
45 min, ~0.39s per test. The owner remembers ~9 min for a serial run.

**Explained and fixed on 2026-09-27** (`42bbabea`, `66fdbe29`, `10cff048`):
google-genai 2.20 building its own certifi SSL contexts (~0.75s CPU each
under Windows' OpenSSL 3.0); `mimetypes.init()` at import, re-reading the
Windows registry 183 times per import sweep; the import sweep run twice.
Serial dropped from 45 to 32 min. The default is now parallel
(`-n auto --dist loadfile`, ~170s on Windows, ~100s on macOS).

**Still unexplained:** summed test time is still ~1,240s (~0.18s per
test), 42% of it fixture SETUP. The same tests do not cost that on macOS,
and not on Windows in July.

**How to find it:**
1. Worktree at `v1.19.2` (2026-09-14) or a July tag, the CURRENT venv
   (separates code from dependency drift), `pytest -n 0` on the ~240 test
   files common to both. Compare the per-file "Slowest files" blocks of the
   timing report.
2. Bisect the commits between the fast and slow points on the worst files'
   setup time.
3. Suspects, unverified: the Item 78 HOME redirect (copies the repo config
   and web assets once per session; is anything per-test?),
   `with TestClient(app)` startup per test (a full server lifespan each
   time), and google-genai's other client paths.

**Why not now:** parallel runs make the absolute cost small, and the
timing report added 2026-09-27 now names setup-heavy tests, so a
regression of this kind shows up in the report instead of hiding.

**Root-caused 2026-10-11 (macOS, 4 physical / 8 logical cores):** no
single code regression. Two causes:

1. **Oversubscription.** `-n auto` starts 8 workers on 4 physical cores,
   and many tests spawn interpreters or servers at once. Summed test time
   on the same 7,342 tests: 1,126 s and 771 s at `-n 8` (two back-to-back
   runs, wall 182 s and 131 s), 629–635 s at `-n 6` (wall 135 s), 525 s at
   `-n 4` (wall 157 s: long subprocess files form a tail that
   `--dist loadfile` can't split). That is the "2x per test" signature,
   and host load explains most of the 123–182 s wall spread between runs.
2. **Heavier interpreter start-up, multiplied.** `import ppxai.server.http`
   costs ~2.8 s CPU at HEAD against ~2.1 s at `v1.19.0`; 1.78 s of it is
   `ppxai.engine.providers`, which imports every provider SDK eagerly
   (`ppxai.engine.providers.anthropic` alone 0.79 s, for an opt-in provider).
   Interpreter-spawning test sites grew from 3 (`v1.19.0`) to 31, so each
   pays the heavier start, mostly as SETUP time.

**Owner, 2026-10-11:** cap at 6 on the macOS dev host only, through
`PYTEST_XDIST_AUTO_NUM_WORKERS=6` in that host's shell environment
(pytest-xdist reads it for `-n auto`); `addopts` is unchanged.

**Options (owner):** cap the default worker count (e.g. `-n 6`; machine
specific); share or cache the fresh-interpreter probes; stop importing
provider SDKs that no configured provider uses, which the no-lazy-imports
rule currently forbids; or accept the cost. Not done: a commit bisect, and
a re-measure of the Windows serial baseline.

**Re-measured 2026-10-20 after ADR 0016** (provider SDKs load on demand;
macOS dev host, `-n auto` capped at 6): `import ppxai.server.http` 3.34 s →
1.82 s wall (2.87 s → 1.61 s importtime), and every `ppxai-server` spawn
pays the difference. The suite's wall time did not move measurably: v1.19.4
7,450 tests in 159 s against 1.19.5's 7,539 in 170 s, back to back (earlier
pairs 139/147 s and 147/153 s), ~21 ms vs ~23 ms per test, inside the host
load spread. So the start-up cost was real but not what dominates the wall
time; oversubscription (cause 1) is untouched by it. Full table: ADR 0016
"Measured".

### Item 84 — the web terminal has no Windows backend, and the shell tool runs cmd.exe while the prompts ask for PowerShell [server / tools / Windows]

**Parked 2026-10-11 (owner): not for v1.19.4; revisit in a later version's iteration.**

**Filed 2026-09-28** (owner decision: record as debt, don't build it now).

**a. `/terminal` (`/ws/terminal`) cannot open a shell on Windows.**
`ppxai/server/routes/terminal.py` spawns the shell with `pty.fork()` and
drives it with `fcntl` (non-blocking reads) and `termios` (`TIOCSWINSZ`
resize). All three are Unix-only, so on Windows `_PTY_AVAILABLE` stays
False and the endpoint sends "Terminal requires a Unix host (PTY not
available on Windows)." and closes. This check runs BEFORE
`tools.shell.shell_bin` is read, so configuring Git Bash or `pwsh` changes
nothing. The v1.17.1 plan deferred it ("Windows: needs `pywinpty` — defer
to later", `docs/archive/TODO-v1.17.1.md`); it was never picked up.
Verified live 2026-09-28 against the installed 1.19.4 `ppxai-server` and
`ppxai-desktop`.

**b. The shell tool runs cmd.exe on Windows, but the prompts ask for
PowerShell.** `ppxai/engine/tools/builtin/shell.py` ignores `shell_bin`
on Windows (`shell_bin = ... if not is_windows else None`) and runs
through `asyncio.create_subprocess_shell`, i.e. `%COMSPEC%` = `cmd.exe`.
The tool description says "cmd/PowerShell", and the owner's provider
system prompts say "On Windows: Use PowerShell syntax", so PowerShell-only
syntax fails unless the model itself wraps the command in
`powershell -Command`.

**Fix sketch:**
1. A Windows terminal backend behind the same `/ws/terminal` message
   protocol (`input` / `resize` / `output` / `exit`), so the web UI and the
   websocket guard (`_WebSocketGuard`, v1.19.4) are unchanged: ConPTY via
   `pywinpty` (a Windows-only dependency), resize via `setwinsize`, reads
   on a thread (ConPTY pipes have no `fcntl` non-blocking mode). Shell
   default `pwsh` → `powershell` → `cmd`, overridable by `shell_bin`
   (e.g. `C:\Program Files\Git\bin\bash.exe`).
2. Add `pywinpty` (`winpty`) to `ppxai-server.spec`'s hidden imports and
   check the installed `ppxai-server.exe` opens a shell. A dropped hidden
   import passes every source-tree test (the `dotenv` precedent).
3. Make the shell tool honour `shell_bin` on Windows (with the right
   `-Command` / `-c` flag per shell), OR make the prompts and the tool
   description say cmd.exe. Either way, what the prompt asks for must be
   what runs.

**Why not now:** Windows users have the chat shell tool; the interactive
terminal has been Unix-only since v1.17.1 and nobody has asked for it
until now.

### Item 86 — Gemini 4 Argon (`gemini-4-argon`) is out; ppxai has no row for it [providers / gemini / reference]

**Filed 2026-10-13 for reference** (owner). No seed row, no example-config
entry, no HOME-config entry (grepped `ppxai/`, `ppxai-config.example.json`).

**Pricing** (official [pricing page](https://ai.google.dev/gemini-api/docs/pricing),
read 2026-10-13), USD per 1M tokens, paid tier only (no Free tier, not on
the AI Pro plan):

| tier | through 2026-11-30 (promo) | from 2026-12-01 |
|---|---|---|
| Standard input | $2.00 | $4.00 |
| Standard output (incl. thinking) | $10.00 | $20.00 |
| Cached input | $0.10 | $0.20 |
| Batch / Flex input / output | $1.00 / $5.00 | $2.00 / $10.00 |
| Priority input / output | $3.60 / $18.00 | $7.20 / $36.00 |

Flat rate (no prompt-length tiers). Implicit caching only — explicit caching
is not supported. Context: up to 1M input+output tokens (press, not checked
against the model card). For comparison, the default `gemini-3.8-flash` is
$0.75 / $3.75 until 2026-12-31, then $1.50 / $7.50.

**Unverified:** API access on the owner's key. Press reported a 404 from the
API on 2026-10-01 and an initially restricted launch; the 2026-10-11
`scripts/probe-gemini-pro-tier.py` run did not list it.

**Relation to Item 54:** Item 54 waits on a GA successor in the Pro tier for
the two `gemini-3.1-pro-preview` deprecation targets. If Argon is GA and
answers on the real path, it may be that successor — decide at the
2026-11-14 re-probe.

**If adopted:** a seed row (restricted sampling params like the 3.6+ rows,
`thought_signature` handling as for Gemini 3), prices with BOTH the promo and
the 2026-12-01 step recorded (a promo price in a facts block goes stale
silently), an example-config entry, and a benchmark run per AGENTS.md before
any hint or default moves.

**Trigger MET 2026-11-20:** the Item 54 re-probe found `gemini-4-argon` in
ListModels (66 models; also `gemini-4-carbon`, `-hydrogen`, `-neon`), and a
live `generateContent` succeeded on the owner's key: HTTP 200 in 3.1 s,
`modelVersion` `gemini-4-argon`, reply `ok`, 36 prompt + 5 output tokens,
`serviceTier` standard. ListModels gives `inputTokenLimit` 1,048,576 (the
1M press figure holds for input), `outputTokenLimit` 32,768, `thinking`
true, `version` `3.0` (placeholder). Owner decision: adopt it here first,
then Item 54 switches its two deprecation rows to it. Was: a live
`generateContent` succeeds on `gemini-4-argon`, or the Item 54 re-probe on
2026-11-14. Effort: probe ~15 min; seed + config +
benchmark ~half day.

**Gemini 4 fleet check, 2026-11-20** (the same session, all four models, raw
REST on the owner's key):

| id | plain reply | tool call → round 2 | thinking tokens on "ok" | ListModels in / out | price, USD / 1M in / out / cached |
|---|---|---|---|---|---|
| `gemini-4-carbon` | 200, 5.3 s | ✅ (first call 33.5 s) | 66 | 1,048,576 / 32,768 | $2 / $10 / $0.10 to 2026-11-30, then $4 / $20 / $0.20 |
| `gemini-4-argon` | 200, 5.0 s | ✅ | none reported | 1,048,576 / 32,768 | same as Carbon |
| `gemini-4-neon` | 200, 2.4 s | ✅ | 32 | 1,048,576 / 65,536 | $3 / $15 / $0.15, no promo |
| `gemini-4-hydrogen` | 200, 3.0 s | ✅ | 52 | 1,048,576 / 65,536 | $1.50 / $7.50 / $0.075, **free tier** |

- **`thought_signature` is mandatory on all four**, as on Gemini 3: round 2
  with the `functionCall` part's signature dropped is HTTP 400 "Function call
  is missing a thought_signature in functionCall parts". Kept, all four
  answer correctly.
- **New: every `functionCall` carries an `id`** (`call_<digits>`).
  `providers/gemini.py:837` says Gemini "only populates FunctionCall.id in
  some API configurations"; whether ppxai echoes it back on the
  `functionResponse` is unchecked (the raw probe sent no id back and Gemini
  accepted it).
- **Positioning** (AI Studio models page, read 2026-11-20; read through a
  summariser, so re-check before quoting): Carbon "our strongest reasoning
  model"; Neon "frontier-level intelligence"; Argon "our efficient Gemini 4
  frontier reasoning model … lower token use per turn than Carbon";
  Hydrogen speed and efficiency for everyday coding and agentic work. **None
  is labelled Pro/Flash/Flash-Lite, nor Preview or GA.** The page gives up
  to 64K output for all four, while ListModels says 32,768 for Carbon and
  Argon.
- **This reopens the Item 54 choice:** if "the Pro successor" means the
  strongest reasoner, that is Carbon, not Argon. The owner picked Argon
  before these facts were known; the decision stands until the owner
  revisits it.
- **Owner decision 2026-11-20: record only, no Gemini work yet.** No seed
  rows, no config entries, no benchmark, no deprecation-table change (that
  includes Item 38's stale rows). The promo price step on 2026-12-01 is
  noted, not acted on.
- **Also seen on the models page, unverified:** Google now routes the 2.5
  shutdown traffic (`gemini-2.5-pro` → `gemini-3.8-flash`, `gemini-2.5-flash`
  → `gemini-3.5-flash-lite`), and the 2.5 Flash-Lite note says new projects
  should use "Gemini 4 Hydrogen or 3.5 Flash-Lite". Both disagree with rows
  in `GEMINI_DEPRECATIONS`, which is the Item 38 2026-11-11 staleness finding.
- **Rest of the fleet (51 `gemini-*` ids listed):** besides Gemini 4,
  chat-capable ids ppxai has no row for: `gemini-3.5-flash-lite`, the
  `gemini-omni-*-flash` family, and the `gemini-flash-latest` /
  `gemini-flash-lite-latest` / `gemini-pro-latest` aliases. All seven
  deprecated ids that are still listed still answer ListModels: the 2.5
  line, `gemini-3.1-flash-lite-preview`, `gemini-3.5-flash`,
  `gemini-3.7-flash`.

## Closed (recent)

One-liners only. Most have full bodies + evidence trails archived in
[docs/archive/DEBT-INVENTORY-CLOSED.md](archive/DEBT-INVENTORY-CLOSED.md);
older per-version detail in the v1.18.2/v1.18.3 snapshots. **Exception:**
Items 56-60 were never archived — their bodies were deleted on close and
the one-liner below is all that remains of each.

- **Item 90** — an office preview blocked the whole server — closed 2026-12-26 on `fix/office-previews` (`497a0467`): conversions run in a thread, one at a time, in a private LibreOffice profile.
- **Item 46** — `/task` tools consent-free AND path-unconfined by default — closed 2026-10-11, both halves (owner decisions). Posture (`1bcd6180`): `execution.task.sandbox.enforcement` defaults to `"in_process"` and the seal confines a run TO its requested workdir (else the session folder, else a per-run scratch folder); `BUILTIN_DENY` (credentials) applies sealed or not, `read_paths.deny` applies with the seal off, `workdir_ignored` is always False. Upgrade regression (`d0b5b26e`): `config.initialize()` raises `RetiredSecurityKeyError` while `tools.agent.sandbox` is present, and every entry point exits with the message. Fenced by `tests/test_retired_security_key_refusal.py`, `tests/test_task_session_workdir.py`, `tests/test_filesystem_policy.py::TestBuiltinDenyAndSealOff`. Full body archived in [docs/archive/DEBT-INVENTORY-CLOSED.md](archive/DEBT-INVENTORY-CLOSED.md).
- **Item 87** — OpenAI's 2026-12-11 shutdown email — closed 2026-11-11. OpenAI's corrected notice (2026-11-11) names gpt-5, gpt-5-mini, gpt-5-nano, gpt-5-pro, o3, o3-pro, matching the deprecations page; the first email's gpt-5.5 / gpt-5.5-pro / gpt-5.4-mini / gpt-5.4-nano were its error (gpt-5.4-nano stays 2027-04-01). The six bare aliases now have rows in `engine/model_deprecations.py`. Full body archived in [docs/archive/DEBT-INVENTORY-CLOSED.md](archive/DEBT-INVENTORY-CLOSED.md).
- **Item 85** — ~296 relative links inside `docs/archive/` didn't resolve — fixed 2026-10-11 (`60e60dda`): 357 links repaired, and `TestDocLinksResolve` now covers `docs/archive/` with a 5-entry `ARCHIVE_LINK_EXEMPT` set. Full body archived in [docs/archive/DEBT-INVENTORY-CLOSED.md](archive/DEBT-INVENTORY-CLOSED.md).
- **Item 80** — a non-repeating multi-tool cycle trips neither guard — closed 2026-09-26 by making its outcome better and its shape visible, not by detecting it (owner chose options B+C+logging). The iteration cap used to end every such turn on a canned "limit reached" line. Now one tools-withdrawn answer pass runs after the last tool iteration (`ToolGuardReason.ITERATION_CAP`, additive; `max_iterations_reached` still set), a single converge notice goes out at ~70% of the cap, and the cap, the notice, both guards and the zombie breaker log `ToolManager.describe_call_pattern()` (shape, repeating cycle, per-tool distinct-args counts, tail). A detector that refuses the alternating shape is still declined, because exploration looks the same. The logged pattern is the evidence for designing one if an incident recurs. Fenced by `tests/test_tool_loop_guard.py::TestIterationCap` / `TestCallPattern` and the reason-vocabulary fence. Full body archived in [docs/archive/DEBT-INVENTORY-CLOSED.md](archive/DEBT-INVENTORY-CLOSED.md).
- **Item 81** — test-order provider-class leak — closed 2026-09-26. `test_custom_endpoint_integration.py::custom_engine` purged `ppxai.engine.providers*` from `sys.modules` without restoring them, even on its skip path, so later modules compared classes from two imports. The purge was obsolete, because `tls_verify()` resolves at client build, so it is deleted. Fenced by `tests/test_no_sys_modules_purge.py` (AST check against computed-name `sys.modules` deletes in-process, mutation-verified). Full body archived in [docs/archive/DEBT-INVENTORY-CLOSED.md](archive/DEBT-INVENTORY-CLOSED.md).
- **Item 82** — a `/task` run's `events.jsonl` now records a degraded turn — closed 2026-09-23, `59702221`. Narrow option, owner's call: persist only events carrying a `ToolGuardReason`, plus the terminal pair. `turn_degraded` (one per tool-guard degradation) and `turn_end` (one per turn, `degraded`/`degradation_reasons` copied verbatim from the engine, never defaulted) are new record types, additive; existing records and the run's own `agent_run_complete`/`agent_run_error` are unchanged. **Correction to how the item was filed:** the "four types persisted" list was built from the loop's branch CONDITIONS (`if event.type == …`) without reading the branch BODIES, and carried unchecked through two sessions. Four branches exist; only the `TOOL_CALL` body called `emit_event`. To audit what a loop persists, read what each branch DOES, not which branches exist. Fenced by 13 tests (`tests/test_task_run_degradation_audit.py`). The no-terminal hole it also recorded — three `chat_with_tools` exits that emit no terminal event, plus paths where `ERROR` arrives before `AGENT_RUN_ERROR` so the runner raises before reading it — was not closed by `59702221`; the owner chose to fix it rather than file it, and it was fixed the same day on this branch ("fix(engine): every tool-loop exit ends with a run terminal"): all three exits now emit `AGENT_RUN_ERROR`, and the runner holds an `ERROR`'s raise until the terminal has been persisted as `turn_end`. Full body archived in [docs/archive/DEBT-INVENTORY-CLOSED.md](archive/DEBT-INVENTORY-CLOSED.md).
- **Item 78** — the test suite leaked into the real `~/.ppxai` — closed 2026-09-21, and it was much bigger than filed: not just empty checkpoint directories (the filed leak), but also real session files, interleaved debug logs, `.preview-cache` PNGs, a staged upload, `usage.json`/`usage-events.jsonl` (the `/cost` sink) appended to, and the TUI's `session-state.json` restore pointer rewritten by a spawned `ppxai-server` subprocess that a pre-existing in-process guard could not reach. One clean-tree marker-file run measured **214 → 0** entries touched in the developer's real `~/.ppxai`. Fixed on both ends: `tests/conftest.py` redirects `HOME` to a throwaway directory before the first `ppxai` import (the one point at which that works), and `FileCheckpointBackend` no longer creates its directory at construction — only on the first real snapshot, which also means a session that never checkpoints leaves nothing behind in production, not just in tests. Fenced by `tests/test_home_hermeticity.py` and `tests/test_checkpoint.py::TestTheDirectoryIsCreatedLazily`. Existing empty directories on developer hosts were **not** deleted — cleanup command recorded in the archived body, owner's call. Full body archived in [docs/archive/DEBT-INVENTORY-CLOSED.md](archive/DEBT-INVENTORY-CLOSED.md).
- **Item 34** — office-preview deps; the `python-docx` half was **obsolete**, not deferred — closed 2026-09-20 (`99ca13f7`). The Word text fallback never used python-docx: `docx_tools.py` extracts with stdlib `zipfile` + `xml.etree` and `files.py:868` calls it for the `.docx` path; `grep -rn "import docx"` over `ppxai/` and `tests/` returns nothing, so the dependency would have grown every binary by a package nothing imports. The other two thirds (release-CI `--all-extras`) were verified fixed on 2026-06-14. Full body archived in [docs/archive/DEBT-INVENTORY-CLOSED.md](archive/DEBT-INVENTORY-CLOSED.md).
- **Item 69** — a test's verdict depended on a config file OUTSIDE the repo — closed 2026-09-06. The READ half of the same resolution rule as Item 70: nothing pinned `find_config_file()`, so any test reaching provider config read whichever file the cwd offered, and a stale personal config had already MASKED a real regression (2026-09-01, `sonar-pro` retired in `e6c366b9`). Pinned `PPXAI_CONFIG_FILE` to the shipped config in `pytest_configure` (before `initialize()`, which reads config during collection) and redirected `loader.USER_CONFIG_FILE` out of the real home, closing the cleared-environment fallthrough. `tests/test_config_source_is_pinned.py` proves it: deleting both halves fails 4 of its 6 tests. **Sharpened 2026-09-14 — the RUNTIME half is still open, and it makes `/doctor` lie.** Item 69 pinned the config source for TESTS; nothing pinned it for the tool whose whole job is auditing the operator's config. `find_config_file()` prefers `./ppxai-config.json`, so `/doctor` run from the ppxai repo root audits ppxai's OWN project config and reports a clean bill of health on a file it never opened. Measured 2026-09-14, same tree, same code, opposite verdict — the only variable is cwd: `cwd=<repo root>` → `find_config_file()` = `ppxai-config.json`, `incomplete_blocks_in_config()` = `{}` (0 partial records); `cwd=/tmp` + `PPXAI_CONFIG_FILE=~/.ppxai/ppxai-config.json` → `/Users/…/.ppxai/ppxai-config.json`, **1 partial record, 11 unstated fields named**. So the ADR 0012 Q0d enforcement path returns a FALSE NEGATIVE for anyone running `/doctor` from a checkout — the failure mode Item 69 closed for tests, reproduced in the enforcement tool itself. Found by the ppxai-sre session cross-checking a HOME-config edit; the `0` was only trustworthy because the identical command had returned `1` on the same file minutes earlier (an empty result is not a measurement). Not reopened and not scheduled: recorded here so the next person to touch `/doctor`'s file resolution knows the test-side pin did not cover them.
- **Item 33** — command-layer `console.print` sweep — closed 2026-09-09. The audit is the result: of 111 sites, **39 were dead code** (`_show_active_hints` / `_show_bootstrap_hierarchy`, orphaned by `f7ebd004` in v1.15.0 when `/context` moved to typed results — removed), 65 are TUI-only by construction, and the rest restate what the result already carries. **One** carried information a non-Rich caller could not learn — the no-checkpoint warning, a safety property — now in `message` + `metadata`. The audit also found a REAL BUG the sweep framing would have missed: `POST /command/auto` answered **500**, not bad output, because `handle_agent` called a bare `asyncio.run()` from inside the server's running event loop. Guarded with the `is_event_loop_running()` + threadpool pattern already in `commands/coding.py`.
- **Item 64** — re-probe Perplexity's pro line on the Responses wire — closed 2026-09-10 at the owner's direction, 17 days before the 2026-09-27 cutover. **FOUR probes** (08-31, 09-01, 09-06, 09-10) all returned byte-identical `400 validation failed: model "..." is not supported` for all three ids, so the shipped `PERPLEXITY_DEPRECATIONS` rows are correct as written and no code changed. The dated obligation in `tests/test_dated_obligations.py` is deleted, which is the part worth knowing: **the last 17 days before the cutover are now unobserved by design.** See the archived body for what that costs.
- **Item 49** — `/cost` under-reported true provider spend across tiers — closed 2026-09-06, **ADR 0008 Accepted, Option A implemented**. `usage.json`'s sole writer was reachable only from interactive paths, so every `/v1/oneshot` and `/v1/agent/task` token the provider billed for was absent from the local number users budget with. New append-only sink `ppxai/usage_events.py`; one tap at the run-registry boundary covers both background tiers (they share `build_task_runner` since the FU unification, and tier reads `RunMeta.kind`), one at the interactive path. `/cost` adds the log's background tiers to `usage.json` and excludes its `chat` bucket — chat is written to both, so summing totals would double-count it. Gap #2 (KV-cache) stays acknowledge-only as proposed.
- **Item 70** — a test run rewrote the repo's own tracked `ppxai-config.json` — filed and closed 2026-09-05. `set_tui_config` persisted through `find_config_file()`, which prefers a project-local config, so `/debug-log` (POSTed by the route smoke test, with pytest's cwd at the repo root) rewrote the checked-in file on every run. Split the resolution: `find_writable_config_file()` never returns a discovered project config. Found by a writer-agnostic hash hook after two instrumented tripwires produced false negatives — the method note is in the archived body.
- **Item 43** — Perplexity `/task` never called granted tools; the premise was overturned twice — closed 2026-08-24, ADR 0012 plan I3 (`0490ce87`). The cause was ours: a hardcoded `native_tool_calling=False` that was true when written and false by 2026-08-13, plus a `model_profiles` row pinning `prompt_based` that would have made the capability table decorative on its own.
- **Item 68** — eager package imports forcing lazy imports — filed and closed 2026-09-01. 31 fence rows → 28, 4 `cycle`-tagged → 1; the survivor (`config.tls → config.store`) is measured irreducible. The filing diagnosis was wrong in every section and the corrections are recorded with it.
- **Item 24** — non-vision image attach fail-loud + shell-CLI route — closed 2026-06-23, `feature/v1.19.0`
- **Item 40** — web + VSCode bearer-token support for `/task` — closed 2026-07-11 (web live-trialed 2026-07-12)
- **Item 41** — Gemini native tool-loop `tool_call_id` threading — closed 2026-07-12
- **Item 42** — orphan `assistant.tool_calls` ate user prompts — closed 2026-07-13, `46599e8f`
- **Item 44** — empty-content assistant persisted → Perplexity 400 — closed 2026-07-13
- **Item 45** — Gemini 3.x `thought_signature` round-trip — closed 2026-07-22, `edb74500`
- **Item 50** — `/task` grant naming a nonexistent tool — closed 2026-07-22, `edb74500`
- **Item 60** — refusal messages and API field docs named pre-ADR-0010 config keys — closed 2026-08-10; filed and fixed the same day. Scoped as 3 error strings, was **12** across 8 files: two were `AgentTaskRequest` field descriptions (so the stale path was in the published OpenAPI schema) and four were web/VSCode help text. The `spec` field description already said `execution.task.enabled` one line below `tools.agent.sandbox.specs_dir` — a half-migrated docstring is how a stale hint survives review.
- **Item 51** — Gemini `oneshot()` returned reasoning as answer — closed 2026-07-22, `edb74500`
- **Item 48** — `/clear` left the status-bar `Ctx:` percentage stale — closed 2026-08-03 (step 1 `e7b8f273` engine+Rich, step 2 `112bc0a9` Textual, step 3 Web+VSCode)
- **Item 52** — local `/task` egress gate denied `get_weather` wholesale (scheme-poison superset gap) — closed 2026-08-02, ADR 0009 step ②
- **Item 53** — task execution profiles: config-driven named grants + web_search enrichment — closed 2026-08-03, ADR 0009 (all four steps)
- **Item 56** — shell-wrapper (rtk) availability cache went permanently stale if the binary wasn't on PATH at first check — closed 2026-08-11. Fix (a): `WrapperBase.is_available()` no longer caches a NEGATIVE result — only a positive hit is memoized, so a late-arriving binary is picked up on the next call (`base.py`). Repro tests reframed to the fixed behavior (`test_wrapper_framework.py`, +1 test).
- **Item 57** — `/task` with no grant surfaced a raw HTTP 422 read as an outage — closed 2026-08-11. Web + VSCode clients (`task-controller.js`, `taskController.ts`) short-circuit an empty grant client-side with actionable guidance; server 422 message names the `--tools`/`--spec`/`--skill`/`--profile` flags.
- **Item 58** — user-configurable default `/task` grant (`execution.task.default_grant`) — closed 2026-08-11. New precedence layer below request/spec/skill/profile, above the built-in empty default; gated by operator `execution.task.allow_user_default` (default true, fail-closed when off); resolved grant faces every unchanged clamp (shell-reject, egress-ceiling, kill-switches). `config/execution.py` accessors, `task_authorizer.merge_task_fields` insertion, 422-defer in `agent_v1.py`, schema in `ppxai-config.example.json`, 11 clamp/no-escalation tests in `test_execution_profiles.py`.
- **Item 59** — coder `/task web_search` egress-denied: soft `preferred` let the chain fall to DuckDuckGo while the task egress allowed only perplexity — code closed 2026-08-11. `resolve_web_search_backend()` takes the run's egress predicate and narrows candidates + egress together; `authorize()` threads it in, `web_premium` reads it off a per-call `ContextVar` set by `ScopedToolManager` — selection and egress can't diverge under a narrowed task allowlist (`search_backends.py`, `network_policy.py`, `web_premium.py`, `agent_scoped_tools.py`; +3 tests). ⏳ **Coder ConfigMap** `strict:true`/`default_grant` still to apply on the live cluster (deployment step, not repo). **Seam strengthened 2026-08-31 (ADR 0012 W3 part 2):** the chain became configurable (`tools.web_search.order`), and the non-strict egress set is now **derived from the resolved order** rather than the static `ALL_HOSTS` list — so a configured order cannot enumerate a host the chain will never try, nor omit one it will. Same set as before for the default order (asserted), but no longer two independent sources. This does not reopen or re-close 59; it removes the way a *new* config key could have re-created its divergence.
- **Item 61** — `api_path` declared, config-overridable, `/provider`-displayed and **never routed on** — closed 2026-08-31, ADR 0012 W2 (`1bf93de7`). Routing reads `get_facts_for_model(model).wire_protocol` through ONE reader consumed by all four dispatch sites; the prefix tuple is seed data. Three measured drifts resolved per row on evidence (the two pro models in the router's favour — commit `5e1ace2f` added them after a live *"not a chat model"* 404; `gpt-5.3-codex` in the profile's favour), plus a **fourth found while fencing** (`gpt-5.5-pro`, reached by neither mechanism — probed 2026-08-31, same 404). Fences: declared-vs-routed across every built-in profile, and an operator override proven to change the **outgoing request** in both directions, asserted at the client spy rather than the resolver.
- **Item 62** — ADR 0006's wire validator covered ONE of three protocols; `_convert_messages` was one protocol's emitter in the shared base — closed 2026-08-31, ADR 0012 W2+W4 (`1bf93de7`, `476fce89`). **(a)** `assert_wire_blocks_clean` now runs inside each handler's converter, 3 of 3 wires; the fence parametrises over the handler **registry** (so a fourth wire inherits the requirement) and greps each handler's source, because 62 (a) was precisely a validator that existed and was not called. **(b)** `GeminiProvider._convert_messages` **deleted** with its three helpers — it returned `tuple` against a base annotated `List[Dict[str, Any]]`, a Liskov violation invisible to the type checker because the base's annotation was one wire's shape imposed on all. Each wire declares its own return type; `BaseProvider._convert_messages` survives as a delegation, not an emitter. Extracted converter diffed byte-for-byte across all four role paths before removal.
- Pre-v1.19 closes (v1.18.8 files-parity wave, LibreOffice discovery, session
  save/load security findings, and earlier): see the archive file.
## Related documents

- [ROADMAP.md](../ROADMAP.md) — feature work + future direction (multi-model
  routing, Anthropic provider, prompt analyzer, etc.)
- [CHANGELOG.md](../CHANGELOG.md) — what shipped per release
- [docs/archive/](archive/) — frozen historical snapshots, including the
  per-version debt inventories
- `docs/TODO-*.md` — in-flight planning for the current branch (kept
  separate from debt — those are not "deferred", they're "planned now")
