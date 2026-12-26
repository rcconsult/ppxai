# Debt Inventory — Closed-Item Archive (rolling)

Full bodies of closed debt items, moved here from
[docs/debt-inventory.md](../debt-inventory.md) to keep the rolling inventory
scannable. **Item numbers are never reused or renumbered** — the sequence is
global across the inventory and this archive. Per-version snapshots
(v1.18.2/v1.18.3 pattern) remain in their own files; this file is the rolling
archive for the branch-by-branch closes since then.

---

## Closed on `feature/v1.19.0` / `bugfix/v1.19.1` (archived 2026-08-01)

### Item 24 — Non-vision image attach silently degraded to a hallucination-feeding placeholder  ✅ RESOLVED (v1.19.0)

> **Resolution (2026-06-23, `feature/v1.19.0`):** both halves landed.
>
> **(1) Detection — already fixed earlier this cycle.**
> `model_profiles.py` now carries `supports_vision=True` globs for
> `Qwen/Qwen3.[56]-27B-FP8*` (and `Qwen3.6-35B-A3B-FP8*`); this session
> also pinned the `-agent` suffix variant the internal vLLM cluster serves
> (`Qwen/Qwen3.6-27B-FP8-agent`) in `test_model_profiles.py`. The
> originally-reported diagram now routes as a real `image_url` block.
>
> **(2) Fail-loud + tool route — this session.** The secondary "fallback
> wired but doesn't run" class is closed by removing the silent
> placeholder entirely. `_preprocess_image` (`file_preprocessing.py`) now
> routes an image by a 4-way gate:
>   1. native vision (`supports_vision`) → `image_url` block;
>   2. VL sidecar caption (`vl_captioner`) → text caption;
>   3. **NEW** shell-CLI route — when the session has the shell tool
>      enabled (`EngineClient.can_shell_process_images()` →
>      `multimodal_ops.session_can_shell_process_images`), surface the
>      persisted on-disk path so the model can OCR/convert via a system
>      utility (ImageMagick/tesseract). No upfront utility probe — if none
>      is installed the model's shell call fails with a real, reportable
>      error (user decision: "permit + surface the path");
>   4. **else → `ok=False` fail-loud** with an actionable error (switch to
>      a vision model / restart with a reachable sidecar / enable the shell
>      tool). The bytes are still persisted and the `file_id` is surfaced on
>      the failure result so a retry can reach the same asset.
>
> Consumers: the server chat route (`server/routes/chat.py`) blocks the
> send on `ok=False` and emits a structured `vision_unsupported`
> (severity **error**) warning; on indirect success it emits
> `vision_via_tool` (shell route) or `vision_via_caption` (sidecar),
> distinguished by the route marker in `PreprocessResult.warnings` so the
> user notice matches the route actually taken. `commands/attach.py`
> (Rich/Textual `/attach`) surfaces the failure inline as
> `[Attachment error: …]` and never emits an `image_url`. Stale
> "sent as a text placeholder" copy removed from `web/app.js` (attach-time
> notice) and the VSCode `stream.ts` comment. All four call sites
> (`chat.py`, `attach.py`, `tui/app.py`, `rich/main.py`) compute and thread
> `shell_image_route`.
>
> **Tests:** `test_file_preprocessing.py` (`TestImageTextOnlyFailLoud`,
> `TestImageShellRoute`, captioner-empty → fail-loud / shell-route),
> `test_vision_sidecar.py` (`TestCanShellProcessImages`,
> fail-loud + shell-route when sidecar unavailable),
> `test_attach_vision_warning.py` (severity escalated warning→error).
> 319 passing across the vision/attach/multimodal suites; VSCode `tsc`
> clean.
>
> **Not addressed (intentional):** the dead `tools.vision_model.auto_caption`
> config flag (read but never consulted) — superseded by the explicit
> `vl_captioner`-wired-when-`has_vision_sidecar()` path; filed separately if
> it ever needs removal. The original root-cause diagnosis (why the sidecar
> didn't fire on coder.internal) is moot now that there is no silent
> placeholder to fall into.

---

---

### Item 24 (historical) — VL sidecar `auto_caption` fallback silently no-ops on non-vision models

**Affected files:** `ppxai/engine/multimodal_ops.py` (`auto_caption_image` and the
`get_vision_model_config()` consumers around L575–640), `ppxai/engine/file_preprocessing.py`
(L235–290, the `supports_vision(model)` routing branch), the chat-attachment path that
delivers the "It was sent as a text placeholder" warning to the web UI.

**What's wrong:** when the active model is text-only AND `tools.vision_model.auto_caption: true`
is configured with an enabled, reachable VL sidecar (the documented "Qwen3-VL caption
gateway" pattern used by the coder cluster — `Qwen/Qwen3-VL-8B-Instruct` at
`vllm-qwen3-vl-8b-fp8-lmcache-mig.vllm.svc`), the image-attach pipeline is
**expected** to call the sidecar, get a caption back, and inline it into the user
message so the text-only model receives describable content. Dogfooded on
coder.internal 2026-06-08 with the Qwen/Qwen3.5-27B-FP8 vllm-qwen35 provider: an
attached `.drawio.png` network diagram surfaced the `vision_unsupported` warning
("sent as a text placeholder") and the model then **hallucinated a fully
fabricated description of "empty 35mm film reels"** — the worst of both worlds.
Detection was correct (`supports_vision('Qwen/Qwen3.5-27B-FP8') = False`,
conservative default — no Qwen3.5-base profile entry); the auto-caption fallback
just never fired. Why is unconfirmed — candidates: sidecar unreachable from this
namespace, 30s timeout silently swallowed, the drag-drop UI path taking a
branch that bypasses `multimodal_ops.auto_caption_image`, or `enabled: true`
but the actual call erroring with no surfaced message.

**Why deferred:** detection logic is correct and the warning fires; the user
sees "sent as a text placeholder", so the failure isn't silent at the UI layer.
The downstream model hallucination is a model-quality issue, not a ppxai bug.
Workaround: switch to a true VL provider (gemini-2.5-flash, gpt-5.5, dgx-cluster
once the model swap lands), or check the VL sidecar health from the pod and
attach again. The class of bug — "fallback that's wired but doesn't run" —
deserves a sentinel; not a release blocker.

**Planned:** `bugfix/v1.18.8` or whichever v1.18.x branch follows. Trigger an
investigation pass that probes the actual auto_caption code path end-to-end on
the coder cluster (image attach → does the sidecar receive the POST?), surfaces
the failure mode in the user warning (currently "sent as a text placeholder" is
indistinguishable from "tried sidecar and it failed"), and adds an integration
test that mocks a text-only active model + a reachable VL sidecar and asserts
the caption is inlined into the message rather than the placeholder.

**Branch when ready:** `bugfix/v1.18.8` (open-items follow-up) or
`fix/vl-sidecar-fallback` (focused).

**Trigger to revisit:** any second report of "I attached an image and the
model made up a description" on the coder cluster, OR before the dgx-cluster
model swap to confirm we're not stacking another fallback gap, OR if anyone
adds a new modality (audio/video) — same pattern likely lurks for those too.

**Effort:**
- Diagnose root cause (~1 hour): tail pod debug log on next image attach;
  grep for `vision_model` / `caption` / `Qwen3-VL`; in-pod `curl` to the
  sidecar to confirm reachability; check `multimodal_ops.auto_caption_image`
  for swallowed exceptions.
- Fix + surface (~half day): if cause is timeout or unreachability, distinguish
  the warning text ("VL sidecar timed out (30s) — re-attach to retry" vs
  "sent as text placeholder, active model is not vision-capable"); if cause
  is a code-path bypass, route the drag-drop path through the same handler
  as `/attach`.
- Integration test (~1 hour): mock active=text-only model + mock vision_model
  endpoint; assert caption inlined into user message.

**Surfaced by:** coder.internal dogfooding 2026-06-08, drawio.png attach to
the vllm-qwen35 provider.

> **Update 2026-06-08 (same day):** the user pushed back that they're sure
> they tested these 27B models and they support VL. Cross-repo search found
> two artifacts that prove the user was right and reframe this item:
>
> 1. `/path/to/trad-ai-chat/scripts/test-vl-capabilities.sh`
>    (commit `916772c`, 2026-04-23) — 9-test VL probe (Test 0 image accept,
>    Test 1 OCR, Test 2 tables, Test 3 charts). Baseline run against
>    an in-cluster vLLM deployment (`https://your-vllm-host/v1`) model
>    `Qwen/Qwen3.5-27B-FP8` scored **8/9 PASS**. The one fail (Test 2b) was
>    arithmetic-over-OCR'd-data
>    reasoning — NOT vision.
> 2. `/path/to/trad-ai-chat/doc/research/qwen35-vs-qwen36-27b-comparison.md`
>    (2026-04-30) — confirms Qwen3.6-27B-FP8 has an **explicit vision
>    encoder** added in the architecture ("Text + image + video"); Qwen3.5
>    is labeled "Text-only" on the HF card but empirically handles
>    `image_url` content through vLLM. Comparison doc recommends the
>    `test-vl-capabilities.sh` script as Gate A for the Qwen3-VL
>    decommission (CR-v4.0.0 Part 2 Phase 6).
>
> **Reframed root cause:** ppxai's `model_profiles.py` has no entry for
> `Qwen/Qwen3.5-27B-FP8` or `Qwen/Qwen3.6-27B-FP8` (`supports_vision()`
> falls through to default `False`). The HF card "Text-only" label on 3.5
> is wrong for the model's behavior through vLLM, and 3.6's vision encoder
> is real. **The detection is wrong; the model would have shown the diagram
> correctly if ppxai had sent the `image_url` block.**
>
> **Revised fix path (priority bump — Item 24 jumps above 21–23):**
>
> 1. Add `model_profiles.py` entries with `supports_vision=True` for both
>    `Qwen/Qwen3.5-27B-FP8` and `Qwen/Qwen3.6-27B-FP8` (or a glob
>    `Qwen/Qwen3.[56]-27B-FP8`). Sentinel test in
>    `test_model_profiles.py`. **5-minute change.**
> 2. Re-run `test-vl-capabilities.sh` against the coder cluster's actual
>    endpoints to confirm both models still pass 8/9+; capture the run as a
>    memory snapshot. **30 min.**
> 3. The original sidecar-fallback diagnose (the "fallback wired but
>    doesn't run" class) is now SECONDARY but still real — it would fire
>    for genuinely text-only providers (e.g. `openai/gpt-5-nano`). Keep
>    the half-day estimate for that part as a separate concern.
>
> See [[reference-qwen-27b-vl-empirical]] (memory) +
> `docs/lessons/qwen-27b-vl-empirically-supported.md` (in-repo lesson, this
> commit) for the cross-host evidence trail so the next session doesn't
> have to re-derive.

---

---

### Item 40 — web + VSCode clients cannot present a bearer token; `/task` unusable on auth-enforcing hosts [agent platform / clients] — ✅ FIXED (2026-07-11; web live-trialed 2026-07-12 under an enforcing file store: bearer-less `/task ls` → 401, `/token mint` → stored, `/task ls`/`show` work incl. status-aware run-id completion. VSCode "Set API Token" path unit-covered, not yet live-trialed)

**Build (landed):** both clients grew a /v1-scoped bearer seam — scoped to
`/v1/*` ONLY because `server/auth.py` validates any presented bearer even on
loopback-exempt UI routes (a stale token attached everywhere would 401 the
whole client, not just the agent API).

- **web:** `ApiClient.setApiToken()` + `headersFor(endpoint)` (get/post +
  the `_tailEvents` live stream); token persisted in
  `localStorage['ppxai-api-token']`, restored on app init. New client-side
  **`/token status|set|mint|clear`** command (command-dispatcher):
  `set` takes the value via `window.prompt()` — NEVER inline, every
  dispatched command line is echoed into the server debug log; `mint`
  self-provisions via the loopback bootstrap (`POST /v1/tokens`, sent
  bare — a stale stored bearer would be validated and rejected even on
  the exempt mint). `/token` registered in both web catalogs + the
  engine completion builtins (`_TOKEN_SUBCOMMANDS`).
- **VSCode:** `HttpClient.setApiToken()` + `v1Headers()` used by all 8
  agent-slice call sites (task/runs/run/events/cancel/respond/ack/resume);
  token in `SecretStorage` (`ppxai.apiToken`) — never settings.json (sync +
  dotfile leak) — via the new `ppxai.setApiToken` command (masked input;
  empty submit clears).
- **Follow-up (2026-07-12, from the VSCode trial leg):** the palette-only
  VSCode flow was undiscoverable — server-driven autocomplete offered
  `/token` (engine builtin), dispatch answered "Unknown command", and the
  `/task` 401 never named the fix. Landed: (1) the same in-chat
  **`/token status|set|mint|clear`** family in VSCode (`chatPanel.ts`,
  same SecretStorage key as the palette entry; bare `set` opens the
  palette's masked input; `mint` self-provisions via
  `HttpClient.mintApiToken('vscode-local')`, sent bare like web);
  (2) per-client completion gating — `complete(..., client=)` +
  `_CLIENT_GATES` in `engine/completion.py` hide client-side commands
  (`/task`, `/token`, `/agentrun`, `/agentruns`) from clients that don't
  implement them (TUIs now see none of them; fail-open for legacy
  callers); (3) a 401 from any `/task`/`/agentrun` verb now appends
  "run `/token mint` … or `/token set`" in BOTH clients
  (`taskController.errText` / `agent-run-controller._errText`).
  Fences: `TestTokenCommandParity` + `TestClientGating`.
- **Tests:** `tests/test_api_client_auth_behavior.py` (Node harness — bearer
  on /v1 GET+POST, absent on UI routes, headersFor seam, clear);
  `tests/test_vscode_task_controller.py::TestBearerParity` (6 sentinels —
  both seams exist, every VSCode agent call site uses `v1Headers`, secret
  sources are the safe ones). Server side unchanged — already covered by
  `test_auth_middleware.py` + `test_tokens_v1_route.py`.

**Trial recipe:** restore the file token store
(`cp ~/.ppxai/ppxai-config.json.backup.tasktrials ~/.ppxai/ppxai-config.json`),
restart the server, web UI: `/task ls` → expect 401 error; `/token mint` →
minted+stored; `/task ls` again → works; `/task run …` full T5 flow under
auth. VSCode: `/task ls` → expect 401 **with the `/token` hint** →
`/token mint` → `/task ls` works (or: palette "ppxai: Set API Token" /
`/token set` to paste one — both write the same SecretStorage key).

**Original entry (for context):** neither shipped client can authenticate to the v1 agent
API. `ppxai/web/` has zero `Authorization` handling and so does
`vscode-extension/src/` (verified by grep 2026-07-11). Meanwhile
`/v1/agent/*` stays bearer-protected **even from loopback** (Inc 8b:
`_LOOPBACK_PROTECTED_PREFIXES` in `server/auth.py`; only the tool-free
`/v1/agent/run` + unowned-run reads are carved out), and auth is enforced
whenever a mint-capable store is configured (`server.secrets.providers`
containing `file` — presence ⇒ enforce, even with zero tokens). Net effect:
on any host with a file token store, the ENTIRE `/task` family 401s from
both shipped UIs. Caught live in the 2026-07-11 T5 trial on this host
(file store left over from the Inc 8 `/v1/tokens` trial); worked around by
temporarily removing the file provider from the user config.

**Why it wasn't caught earlier:** every T1–T8a live trial ran on auth-off
hosts (no mint-capable store configured), which is the fresh-install
default — the trial recipes never mention tokens because they never needed
one.

**What's needed:** per-client token plumbing, not a server change:
- **web:** a settings affordance to store a token (localStorage) +
  `Authorization: Bearer` injection in `apiClient` and the SSE/event-tail
  fetches; the loopback-exempt `POST /v1/tokens` bootstrap mint (Inc 8a)
  already gives a local browser a way to acquire one.
- **VSCode:** `ppxai.apiToken` via `SecretStorage` (not settings.json) +
  the same header in `httpClient.ts` (incl. `agentRunEvents`).
- Parity sentinels: extend `tests/test_vscode_task_controller.py` so the
  header wiring can't drift between the two clients.

**Release consideration:** v1.19.0 ships `/task` in web + VSCode as a
headline feature — "unusable the moment an operator configures the token
store" is a real deployment cliff. Either land this before tagging or
document the auth-off requirement loudly in the release notes.

**Effort:** ~half a day both clients + sentinels.

---

---

### Item 41 — Gemini provider tool-loop fidelity: no `tool_call_id` threading; `_filter_empty_parts` is dead code [providers / gemini] — ✅ RESOLVED (2026-07-12, same-day)

Found while diagnosing the deny-path empty-result bug (T5/T7 trials; the
symptom fixes landed with §M — see
[agent-platform-call-graphs.md](../agent-platform-call-graphs.md)). Two
structural gaps, both verified by source read + grep, both fixed same day:

1. **`_convert_messages` (gemini.py) never threaded `Message.tool_calls` /
   `tool_call_id`** (unlike `openai_native.py`), and `_parse_function_call`
   never emitted a `tool_call_id` — so `engine/chat.py`'s native
   tool-result pairing branch was **dead for Gemini**: every tool
   round-trip flattened through the synthetic assistant/user text path,
   an off-label transcript shape that plausibly drove the model quirks
   observed live (the `default_api:` prefix echo, atypical continuations
   after a denial). **Fixed:** `_parse_function_call` threads the SDK's
   `FunctionCall.id`, synthesizing `gemini-fc-<uuid12>` when absent (the
   engine's pairing branch requires an id per call; the id never goes
   back on the Gemini wire), both TOOL_CALL emission sites carry it, and
   `_convert_messages` maps the engine's native transcript shape onto
   Gemini's wire format — assistant `tool_calls` → model `function_call`
   parts, tool-role messages → user `function_response` parts paired by
   function NAME via an id→name map built from the preceding model turn
   (Gemini pairs responses by name, not id). Unpaired tool results
   degrade to plain user text turns.
2. **`_filter_empty_parts` had zero call sites** (the v1.15.3 call sites
   were lost in a later refactor). **Deleted** — the response parse loops
   already skip empty text parts inherently, and SDK 2.11.0 passed the
   KI-001 gate with no filter in the path. A sentinel test pins the
   deletion.

**Verification (2026-07-12):** `tests/test_gemini_native_tool_loop.py`
(18 tests: id threading, TOOL_CALL event shape in both response modes,
native transcript conversion incl. parallel calls / unpaired results /
malformed args, deletion sentinel); full suite 4560 passed / 0 failed;
benchmark gate 3× gemini-2.5-flash on SDK 2.11.0: overall
80.7 / 72.6 / 73.8%, code editing 100/100/100 — at or above the
pre-change 2.11.0 baseline (74.4/70.2/74.4), so the native transcript
shape is benchmark-neutral-to-positive. **Live-trial follow-up:** watch
whether the `default_api:` prefix echo and post-denial continuation
quirks disappear in the next `/task` Gemini trials.

---

---

### Item 42 — orphan `assistant.tool_calls` ate user prompts + reached strict providers [session / chat] — ✅ FIXED (2026-07-13, `bugfix/v1.19.1` `46599e8f`)

Surfaced by a live VSCode tools-enabled trial (2026-07-12; logs
`~/.ppxai/logs/chat-debug.log` 21:58–22:01 + `session-debug.log`). Two
defects, both reproduced deterministically before fixing:

1. **Data loss.** `SessionManager.validate_and_fix_alternation` stripping a
   tail orphan `assistant.tool_calls` (its `tool` replies missing — a
   cancelled/interrupted tool) exposed a trailing user, which the
   trailing-user drop then deleted as an "unsent draft" — the recurring
   `DROPPED UNSENT USER PROMPT … 'What is the capital of France?'` (len=30)
   log line was eating **real** prompts (the model had begun answering via
   the removed `tool_calls`). **Fixed:** `orphan_exposed_trailing_user`
   guard keeps it; a genuine mid-turn draft is still dropped.
2. **Orphan on the wire mid-turn.** The pre-flight runs once before the
   `chat_with_tools` loop; iterations 2+ (and the empty-after-tools retry)
   sent `get_messages()` raw, so a mid-turn orphan reached a strict provider
   and 400'd (`"… tool_call_ids did not have response"`, observed live on
   OpenAI `gpt-5.4-mini`). **Fixed:** orphan-strip extracted to module-level
   pure `strip_orphan_tool_calls()`; applied to the **outbound** copy before
   each in-loop send (session state untouched).

**Verification:** `tests/test_orphan_toolcalls_regression.py` (5). Regression
sweep clean (307 across R15/agent-runs/session-schema/gemini-native-tool-loop;
180 across session/streaming/tool/multimodal). Lesson:
`docs/lessons/perplexity-alternation-retired-orphan-toolcalls-is-real.md`.

---

### Item 44 — interactive empty-response retry persists an empty-content assistant → Perplexity 400 [chat / providers] — ✅ FIXED (2026-07-13, `bugfix/v1.19.1`)

`chat_simple` and `chat_with_tools` add a synthetic `Message("user", "Please
proceed…")` on an empty response and retry. When retries exhausted, the loops
fell through to `add_message(Message("assistant", full_response))` with
`full_response == ""`, persisting an **empty-content** assistant AND leaving
the synthetic nudge in history. On the next turn the empty assistant was
resent; current Perplexity Sonar rejects it with
`{'message':'Message content was empty','type':'invalid_message'}` (verified
live 2026-07-13). Distinct from Item 42's orphan case. Root cause: nudge
retries were treated as valid conversation turns instead of transient repair.

**Fixed structurally (Option D — producer root-fix + outbound guard, mirroring
Item 42's two-role pattern):**

1. **Producer.** `finalize_empty_response()` (module-level in `engine/chat.py`)
   rolls back the transient `EMPTY_RESPONSE_NUDGE` user turn (via
   `remove_last_message`, guarded on exact text) and coalesces empty content to
   the `EMPTY_RESPONSE_SENTINEL` (`"[No response generated]"`). Applied on every
   empty-exhaustion path in both loops, unifying them with the already-correct
   `chat_with_tools` iteration>1 path (which rolled back its own prompt +
   coalesced to `"[Tool execution completed…]"`). The nudge text is now a single
   `EMPTY_RESPONSE_NUDGE` constant, not open-coded in three places.
2. **Repair-on-load.** Pure `strip_empty_assistant()` in `engine/session.py`
   (drops assistant turns with no `tool_calls` and no text; preserves native
   tool-calling turns), wired into `validate_and_fix_alternation` right after
   the orphan pass — heals sessions saved by ppxai ≤ 1.19.0 that already carry
   an empty turn. The Bug-A `orphan_exposed_trailing_user` guard was widened to
   also cover an empty-strip that exposes a genuinely-answered trailing user.
3. **Outbound guard.** New composed `sanitize_outbound()` chains
   `strip_orphan_tool_calls` + `strip_empty_assistant` into one call, replacing
   the two raw orphan-strip sites in the tool loop — so both malformations are
   cleaned from the wire copy at a single entry point (session state untouched).

**Verification:** `tests/test_orphan_toolcalls_regression.py` (+8 → 13 total):
pure strips + composition, self-heal on load, empty-strip-exposed trailing-user
preservation, producer nudge-rollback + sentinel + narrow-guard. Session
persistence/restore/migration sweep clean (121 pass / 6 Windows-symlink skips);
chat-loop suites clean (74).

---

---

### Item 45 — Gemini 3.x native tool round-trip 400s: `thought_signature` never preserved/replayed [providers / gemini / agent platform] — ✅ FIXED (2026-07-22, `bugfix/v1.19.1` `edb74500`)

**Fixed:** the signature is threaded along the full path it must survive —
response part → `_parse_function_call(fc, part)` → `TOOL_CALL` event →
session `tool_calls` entry (`chat.py`) → outbound `functionCall` part
(`_convert_messages`). `_thought_signature_of()` reads the PART (documented
location), probes the FunctionCall defensively, and base64-encodes bytes so
the value survives the JSON round-trip through the session store. Gemini 2.5
never sends the field → key absent → that path byte-identical to before.
Tests: `tests/test_gemini_thought_signature.py` (11).
**Third reproduction before the fix (2026-07-22, desktop web):** same 400 on
`web_search` rather than `read_file`, confirming the bug was **tool-agnostic**
— it broke *every* native tool round-trip on 3.x.

**Planned:** `v1.19.x` — **higher priority than Item 43: this breaks the
*working* native-tool path.** Surfaced in the 2026-07-13 web-app trial. A
`/task` "summarize docs/README.md" (`--tools read_file`) on
`gemini-3.1-pro-preview` correctly enters native mode and emits a **real**
`read_file` call (`events.jsonl` `tool_call read_file`; validator
`Recorded tool call: read_file success=True`), then the follow-up turn 400s:

```
Gemini error (ClientError): 400 INVALID_ARGUMENT — Function call is missing a
thought_signature in functionCall parts. … function call `default_api:read_file`,
position 2. https://ai.google.dev/gemini-api/docs/thought-signatures
```

Reproduced twice: `run_b06fa96cf44f`, `run_1650174cfe2d`. **Root cause
(source-verified):** `thought_signature` / `thoughtSignature` appears
**nowhere** in the codebase (`grep -ri thought_signature ppxai/` → empty).
Gemini 3.x requires each returned `functionCall` part to carry an opaque
`thought_signature` that the client must **echo back** on the tool-response
turn; our Gemini provider drops it. Blocks **all** native-tool `/task` runs
on Gemini 3.x models.

**Relationship to Item 41 (RESOLVED 2026-07-12).** Item 41 fixed
`tool_call_id` threading + native transcript conversion for the SDK's
`FunctionCall.id`. It did **not** touch `thought_signature` (a distinct
Gemini-3.x field) — that path was never exercised on a 3.x model in the
Item 41 trials, so this is new, not a regression of that fix.

**Fix direction (not yet built):** in the Gemini provider, capture
`part.thought_signature` from each returned `function_call` part into the
engine's tool-call record, and re-attach it on the corresponding
`function_response` part in `_convert_messages`. Mirrors the id→name pairing
Item 41 added, but for the signature blob. `tests/test_gemini_native_tool_loop.py`
is the natural home for the sentinel.

---

### Item 50 — `/task` accepted a grant naming a nonexistent tool [agent platform / validation] — ✅ FIXED (2026-07-22, `bugfix/v1.19.1` `edb74500`)

Observed live 2026-07-22 (desktop web): `/task run … --tools "weather,
web_search"` was **accepted and started** although the tool is `get_weather`.
The `ScopedToolManager` is only built inside the runner, so an unknown name
sailed through run creation, the model was silently offered fewer tools than
the caller believed it granted, and the run burned an LLM call before failing
for a reason invisible to the caller.

**Fixed** with `ScopedToolManager.unresolved_grant()` /
`unresolved_grant_message()` — that object already holds **both** halves of
the question (the grant, and the base manager with every tool registered for
the run), so no parallel registry is introduced. The message suggests the
near-miss (`'weather' (did you mean 'get_weather'?)`) via difflib plus a
substring fallback difflib's ratio misses on short needles.

**Placement is load-bearing, not incidental.** editor/shell/container/display
tools register **only when an engine is present**, so a registry rebuilt
without one reports a misleading subset — a first attempt at route-level
validation saw **9 of 44** tools and **falsely rejected `apply_patch`**. The
check also degrades to a no-op when the base manager cannot enumerate tools
(minimal/duck-typed managers in tests and embedders): grant *hygiene* must
never be the reason a run fails to start; AC-1 *enforcement* is untouched.
Tests: `tests/test_scoped_grant_validation.py` (9).

---

### Item 51 — Gemini `oneshot()` returned the model's reasoning as the answer [providers / gemini] — ✅ FIXED (2026-07-22, `bugfix/v1.19.1` `edb74500`)

Observed live 2026-07-22: an `/agentrun` weather query on
`gemini-3.1-pro-preview` returned *"**My Thought Process: Weather Inquiry for
Castelfranco Veneto** — Okay, the user wants weather information… I'll need to
clean up that typo…"* as the **result**.

Root cause: `chat()` has always split thinking parts out (`part.thought` →
`REASONING_CHUNK`, kept out of `full_response`), but `oneshot()` concatenated
**every** text part with no `thought` check — and `/agentrun` drives `oneshot`.
**Fixed** by applying the same thought/answer rule in `oneshot()`, exposing the
monologue additively as `result["reasoning"]` (callers reading only `content`
are unaffected), and falling back to the reasoning text only when the model
produced nothing else — so a thought-only response never looks like an empty
completion. Tests: `tests/test_gemini_thought_signature.py::TestOneshotThoughtSplit` (4).

### Item 48 — `/clear` leaves the status-bar `Ctx:` percentage stale (AppState `context_percentage` never refreshed) [tui / rich / appstate] — ✅ FIXED all clients (step 1 `e7b8f273` engine+Rich; step 2 `112bc0a9` Textual; step 3 2026-08-03 Web+VSCode)

**Status:** FIXED across all four clients. **Step 1** (engine + Rich):
`context_percentage` registered in the `_on_messages_changed` fan-out
(`EngineClient._refresh_context_percentage`), so `/clear`/`/compact`/
load/rollback auto-refresh; Rich re-renders each REPL loop. **Step 2**
(Textual): ppxaide's `StatusBar` gains a live `Ctx` badge — `on_mount`
subscribes `_on_context_percentage_changed` to the AppState field,
rendering `NN%` with Rich-parity thresholds (`~` yellow ≥80, `!` red
≥100), hidden at 0%; badge id `ctx` (`context` was taken by the
bootstrap-scopes badge; the widget's pre-existing `context_tokens`
reactives were dead plumbing). **Step 3** (Web + VSCode, the owner-locked
push design): the field stays OUT of `SSE_SYNC_FIELDS` (the fan-out fires
per message — whitelisting would spam a state_sync per tool result).
Instead, two push channels: (a) the engine facade stamps the fresh value
onto terminal STREAM_END metadata (`_stamp_context_percentage` — the
assistant message is committed before the event passes the facade, so
the fan-out already refreshed it; VSCode `stream.ts` forwards it onto the
existing `state:sync` bus, badge renders with NO `GET /context`); (b) when
the value changes OUTSIDE a stream, `_refresh_context_percentage` enqueues
ONE discrete `state_sync` — the envelope command routes drain it into
`envelope.events` (`with_drained_events`), so a typed `/clear`/`/compact`/
load resets the badge in both clients (web `handleStateSync` branch →
`updateContextInfo`; VSCode `postContextBadge` extracted from
`updateContextBadge`). The web Clear button and VSCode clear message
bypass the envelope — both got a direct refresh at the call site (the
same convention `clearConversation` already used for attachment state).
Live-trialed: wire probe shows `stream_end.metadata.context_percentage`
alongside preserved `usage`; Playwright typed-`/clear` leg saw the
discrete push arrive (`{context_percentage: 0}` in envelope events) and
the badge reset `(53/400K)` → `(0/400K)` without reload. `↓/↑` token
counter stays session-lifetime (no change, by decision). Tests:
`tests/test_context_percentage_state.py` (27) + state-sync/streaming
battery 128 + `tsc --noEmit` clean.

**Planned:** `v1.19.x` (small fix). Observed live 2026-07-15 (Rich TUI,
Qwen3.6 agent): after `/clear` wiped 26 messages, the `/context` command
correctly reported `~0 / 131,072 (0.0%)`, but the **status-bar `Ctx:` badge
stayed frozen at `45%`** (its pre-clear value). The two context indicators
read different sources; the status bar never re-anchored on `/clear`.

**Root cause (source-verified).** The Rich status bar renders
`context_percent = state.get("context_percentage")` fresh each frame
(`rich/main.py:105` → `ui_components.py:706`), so it faithfully shows whatever
AppState holds. But `handle_clear` (`commands/session.py:211`) calls
`session.clear()` and returns **without refreshing `context_percentage`** —
unlike the provider-switch path, which explicitly calls
`_refresh_context_percentage(engine)` (`provider_ops.py:233`, which does
`engine.state.set("context_percentage", get_context_info()[...])`).
`session.clear()` empties the messages but leaves the stale AppState number,
so the badge lags until the next event that recomputes it. Same class as the
known "state_sync only drained during /chat — out-of-band engine state
changes need direct AppState refresh" hazard; `/clear` is out-of-band.

**Fix direction (not yet built):** have `handle_clear` recompute + push
`context_percentage` after `session.clear()` (call the same refresh helper the
provider-switch path uses, or emit the `state_sync` that carries it). Audit
sibling out-of-band mutators (`/compact`, session load/restore, checkpoint
rollback) for the same stale-badge gap. The `↓/↑` cumulative token counter
also does not reset on `/clear` — that is arguably *correct* (session-lifetime
I/O, not per-conversation), so leave it unless product says otherwise; flag it
in the same fix so the decision is explicit.

**Also observed same session (NOT a status-bar bug — model behavior).**
Qwen3.6-27B **confabulated evidence** answering "can you use rtk?": it claimed
a specific rtk-format output string (`* bugfix/v1.19.1…nothing to commit`) that
**never appeared** in the transcript, and mislabeled the real assistant text as
"rtk's compact format." The *conclusion* was correct — the engine shell-wrapper
DID wrap the command (`engine-debug.log`: `Wrapper rtk: 'git status' -> 'rtk
git status'`, cross-platform v1.18.5 framework, not the bash hook) — but the
supporting quote was fabricated. Same "right-ish answer, invented evidence"
class as Item 43's confabulation mode; tracked there, noted here for the trail.

### Item 52 — the LOCAL in-process sealed `/task` egress gate denies a fallback-chain tool wholesale (does NOT affect the k8s/coder tier); `get_weather` unallowlistable locally [agent platform / egress / tools] — ✅ FIXED (2026-08-02, ADR 0009 step ②)

**FIXED 2026-08-02** by ADR 0009 step ② exactly as planned — no
weather-specific patch:
- `_with_tool_egress_defaults` (agent_v1) generalizes the old
  web_search-only `task_default_allow` to per-tool **`tools.<tool>.egress`**
  baselines, unioned across a run's granted tools (legacy key dual-read);
  shared by `/v1/agent/task` AND the oneshot facade.
- `get_weather` is **https-only** (handler + `_NETWORK_TOOLS`): the
  `http://wttr.in` scheme poison that made the tool un-allowlistable under
  the all-or-nothing rule is removed; reliability fallback is Open-Meteo in
  the tool chain, not a scheme downgrade.
- Config templates (repo + this host's user config) ship
  `tools.get_weather.egress` + `tools.web_search.egress` defaults.
- **Live-verified:** local `/task` run granting `get_weather` with NO
  `--allow` → allowlist auto-populated from config →
  `network_policy_allowed` (wttr.in) → real Geneva weather answer
  (`run_2bd9c64b939c`). 309 tests green.

**Original resolution path (for the record):** NOT spot-fixed. `get_weather`'s
config-parity was **subsumed by ADR 0009** (task execution profiles,
**Accepted 2026-08-01**), which generalizes the `web_search`-only
`task_default_allow` mechanism to per-tool egress baselines
(`tools.<tool>.egress`, ADR 0010 final name) read by the engine — one
config-driven change working across local `/task`, coder, and future tiers.
See **Item 53** /
[decisions/0009-task-execution-profiles.md](../decisions/0009-task-execution-profiles.md).

**Scope (important — corrected 2026-07-23):** this is a defect of the
**app-layer `ScopedToolManager` superset gate** used by the LOCAL in-process
sealed `/task` tier ONLY. The **k8s coder deployment is NOT affected** and the
Open-Meteo/weather fix that shipped there (`fd2d28eb` + the
`deploy/examples/microk8s/networkpolicy.yaml` weather egress block, port 443 to
wttr.in + both Open-Meteo IPs) **works correctly** — because egress there is
enforced by **Calico/pod NetworkPolicy at connection time** (https succeeds, the
tool's https-first chain flows), and the coder path runs the interactive
server/chat tools, not the sealed `ScopedToolManager` superset (no
`sandbox`/`enforcement` config exists anywhere under `deploy/`). Two enforcement
layers, only the app-layer one has this bug.

**This is a REGRESSIVE / INCOMPLETE follow-through of the config-driven egress
design, not "two layers working as intended" (corrected 2026-07-23 on user
feedback).** The intended pattern — established by `27ea00d9` "operator config
for task-tier web_search" — is **operator config knobs, read by the engine,
honored by the `/task` tier across the board.** `web_search` got the full
treatment: `preferred` (narrows the superset), `enabled` (kill-switch), and
**`task_default_allow`** — a config-driven baseline allowlist merged into EVERY
`/task` run's egress by `_with_task_default_allow` (`agent_v1.py:758-768`,
applied at :907). `get_weather` was **left behind on a hardcoded literal**
(`_NETWORK_TOOLS`, `network_policy.py:206-209`) with **no** equivalent config
read — no `tools.get_weather.task_default_allow`, no weather-host config. So the
coder JSON-schema expansion fixed `web_search` everywhere but **does not cover
weather**, and the local `/task` weather egress reads no JSON at all
(`tool_targets` sources only the literal; `get_tool_config` is read only for
`web_search`). The http gap was even **already flagged in-code** —
`network_policy.py:145`: *"get_weather is effectively un-allowlistable until the
http fallback is…"* — and left as a comment instead of the global fix.
Consequences: (a) the `http://wttr.in` poison entry is a **code** fix, not
config; (b) weather egress and the k8s `networkpolicy.yaml` CIDRs are unlinked
hand-maintained truths that can silently **drift**.

**Corrected fix framing:** the right fix is to bring `get_weather` up to the
SAME config-driven, global mechanism `web_search` already has — a weather
`task_default_allow` (or fold the always-reachable key-free hosts into the
tier's baseline) read by the engine — so a single engine change works across
local `/task`, coder, and any future tier, matching the design intent. Plus the
contained `http://wttr.in` scheme-poison removal.

**Planned:** `v1.19.x`. Observed live 2026-07-23 on the **local desktop** `/task`
tier (two runs, `gemini-3.1-pro-preview`, grant `get_weather,web_search`, runs
`run_107ef9b2bc82` / `run_f398e0b86fb7`): both **completed gracefully**
(confirming Item 45 — no `thought_signature` 400), but **neither could answer**,
and the tool's documented fallbacks never fired. Three symptoms, one root
cause + one poison entry.

**Root cause — AC-2 all-or-nothing superset vs. internal fallback chains.**
`ScopedToolManager._check_network` authorizes a tool by the **superset rule**
(`network_policy.py:29,123`: allowed ⟺ **every** candidate URL passes) and, on
denial, returns the model-readable string **before the tool runs**
(`agent_scoped_tools.py:~160`). So `get_weather`'s in-tool three-tier chain
(wttr.in → Open-Meteo → premium, `web_premium.get_weather_premium`) and
`web_search`'s premium/Gemini-grounding branch live **downstream of the block**
and never execute. This is why the same tools work in interactive chat (no
ScopedToolManager, no superset gate) but fail sealed. Explains all three live
observations: no wttr→Open-Meteo fallback, no Open-Meteo despite it being in
the superset, and no Gemini grounded search.

**Poison entry — `get_weather` is unallowlistable.** Its superset
(`tool_targets`) includes **`http://wttr.in/`** (the handler's real
https-then-http fallback loop, `web.py:23`), which the https-only policy
**always** denies. Under all-or-nothing, that one always-denied URL blocks the
whole tool for **any** allowlist. Verified: `--allow
wttr.in,api.open-meteo.com,geocoding-api.open-meteo.com` → still
`denied: scheme 'http' not allowed (https only)`. There is **no** operator
allowlist that makes weather work on `/task` today.

**Fix direction (two parts):**
1. **Bug — drop always-denied schemes from the gating superset.** A candidate
   URL the policy categorically rejects (http under https-only) should not gate
   the tool; the handler's http fallback simply won't fire sealed (https works,
   or the chain advances to Open-Meteo). Then `--allow wttr.in` (or the
   Open-Meteo hosts) actually permits the tool.
2. **Design tension (owner call) — fallback tools vs. confused-deputy rule.**
   All-or-nothing is correct for `web_search` (don't let it exfil via an
   unpredicted backend), but wrong for a pure graceful-fallback tool whose
   "branches" are equivalent public weather APIs. Options: (a) auto-include the
   key-free public weather hosts (Open-Meteo — no exfil surface, always
   reachable) in `get_weather`'s baseline allow so a granted weather tool works
   out of the box; or (b) an "any-of" egress mode for declared fallback tools,
   distinct from the "all-of" rule. Touches the AC-2 model — decide before
   coding part 2.

**Not a regression, and NOT the k8s fix being broken.** Item 45 is confirmed
FIXED by these very runs (both reached `completed_pending_ack`). The
Linux/k8s weather work is fine (see Scope above). This is a pre-existing gap in
the **local app-layer** superset gate that the now-working Gemini path merely
made visible — the two layers gate differently: Calico authorizes the *actual
runtime connection* (https ok), the local superset authorizes the *declared
target set* up front (and that set carries the always-denied `http://wttr.in`).

### Item 53 — task execution profiles: config-driven named grants + web_search as first-class enrichment [agent platform / config / egress] → ADR 0009 ✅ ACCEPTED — ✅ FIXED (all four steps implemented 2026-08-02/03)

**Status:** CLOSED. All four build-order steps shipped and live-verified —
① oneshot search loop as the F1–F5 facade (`ad8edd8b` lineage), ② per-tool
`tools.<tool>.egress` (retired Item 52), ③ `execution.profiles` +
`enrichment` + `execution.egress_ceiling` (`ad8edd8b`), ④ shared backend
resolver `engine/tools/search_backends.py` with the Q5 scoped tuple
(`82dc7d34`). See ADR 0009's status line for the per-step detail. Remaining
related work is tracked separately: ADR 0010's config-shape migration
(dual-read helper + direct-read sweep + `/doctor` mapping) and Item 49 /
ADR 0008 cost accounting.

**Planned:** `v1.19.x` — **ADR 0009 Accepted 2026-08-01** (all six sign-off
questions settled; ADR 0010 config-shape review Accepted same day — new keys
land at `execution.*` / `tools.<tool>.egress` from the start). Agreed build
order: ① oneshot model-triggered search loop, ② per-tool egress (retires Item
52), ③ `execution.profiles` + `enrichment` in `AgentSpec` (`_SPEC_FIELDS`
blocker), ④ shared backend resolver. Filed 2026-07-23 from the Item 52
root-cause discussion; design details below reflect the original filing — the
ADR supersedes where they differ (notably: oneshot enrichment is
model-triggered via the task-tier loop, NOT a server-side preflight).

**Three gaps the design addresses:**
1. **Config-driven egress is one-tool-wide.** `27ea00d9` gave `web_search`
   `preferred`/`enabled`/`task_default_allow` (a config baseline egress merged
   into every run by `_with_task_default_allow`, `agent_v1.py:758-768`). No
   other tool got it — `get_weather` is stranded on a hardcoded literal (Item
   52). Generalize `task_default_allow` to **per-tool**.
2. **No reusable named grant.** `AgentSpec` (`agent_spec.py`) is a real task-
   profile primitive but is a per-run `--spec` FILE. There is no
   `tools.agent.profiles.{name}` in `ppxai-config.json` a run selects by name;
   operators hand-wire the same `{tools, network}` every task.
3. **`web_search` is context enrichment, not just a tool.** A local/self-hosted
   LLM is **closed-book** on `/task` / `/v1/oneshot` unless `web_search` is
   granted AND its egress allowed — no grounding, no current facts. Hosted
   providers (Perplexity/Gemini) have native search; local vLLM has none. Make
   "enable enrichment" a first-class, **opt-in** profile property
   (`enrichment: true`) rather than a tool operators must remember to grant.

**Fix direction:** named `profiles` in config reusing `spec_from_mapping`
(request > spec > profile > default precedence); per-tool
`task_default_allow`; `enrichment: true` auto-grants `web_search` + its egress
baseline per-profile (opt-in, so a locked-down tenant profile stays no-egress —
preserves AC-2 confused-deputy protection). **Subsumes Item 52.** All six
sign-off questions (precedence, enrichment scope, egress ceiling, oneshot
applicability, preferred-pin-vs-ordering, oneshot query origin) settled
2026-08-01 — see the ADR's §"Sign-off".

---

## Former "Closed (recent)" section (verbatim, archived 2026-08-01)


For full closed-item rationale with commit references, see the per-version
archived snapshots:

- **Item 24 — non-vision image attach fail-loud + shell-CLI route (closed 2026-06-23, `feature/v1.19.0`):**
  removed the silent "text placeholder" that fed model hallucination on
  text-only models. Detection fixed earlier this cycle (`Qwen3.[56]-27B-FP8*`
  vision globs + `-agent` variant pinned); this session added the shell-CLI
  consumption route (`can_shell_process_images()` → on-disk path surfaced for
  OCR/convert) and made the no-path case fail loud (`ok=False`, send blocked,
  actionable error). Structured warnings disambiguate route taken
  (`vision_via_tool` / `vision_via_caption` / `vision_unsupported`@error).
  319 vision/attach/multimodal tests green; VSCode `tsc` clean. Full
  resolution detail still inline under the RESOLVED Item 24 entry above
  (kept with its evidence trail until the next archive sweep).

- **Post-files-parity v1.18.8 review fixes (closed 2026-06-14):** beyond the
  `/files/*` items (25–28, 30–32), two parallel reviews + live desktop testing
  surfaced and closed: **cross-platform LibreOffice discovery** (`9d1c7550` —
  macOS `soffice`/`.app` was undetected, raster preview dead by default; +
  formatted install card) and its CI-safe test fix (`4b60970f`); **three
  session save/load security findings** (`de3b56d7` — path traversal in
  names, stale attachment file_ids on load, corrupt-load file-store
  corruption); and the **session auto-restore-mode** bug (`1fe60ea5` — web
  client ignored `auto_restore` and used a fragile `confirm()`, so restore
  landed on fresh defaults; `/status` now exposes the mode). All with
  regression tests. See [CHANGELOG.md](../../CHANGELOG.md) `[1.18.8]`.

- **Item 28 — OfficeFileView blob-revoke race + attachment text_fallback (closed 2026-06-14):**
  `ef17f748` on `bugfix/v1.18.8`. The attachment renderers (`app.js`) gained an
  `unmounted` flag so the async `.then()` no longer creates a leaked blob URL
  into a detached container; the text-fallback sites now assert a string
  `content` (surface `missing "content" key` instead of `'(empty)'`). Also
  followed through on item 26: the attachment path now branches on
  `libreoffice_available`/content-type and degrades to extracted text (via a
  new shared `OfficeFileView.renderTextFallbackInto()`), so chat-bubble
  attachments degrade like the file tree instead of rendering JSON as a slide
  image / PDF. Web-only; `node --check` clean, DOM = manual-smoke. v1.18.8
  Phase F (3/3). **Follow-up (`84ee33c2`, post-review):** (a) closed a residual
  `renderSlideNavInto` leak — it created the object URL *after* `await
  fetchSlideBlob`, so an unmount mid-fetch leaked the post-await URL; added a
  `disposed` flag (fixes attachment **and** file-tree PPT previews). (b) Fixed
  the **VSCode** twin of the web JSON-as-binary bug: `chatPanel.ts` wrote every
  ok `/files/preview` response to `.png`/`.pdf`, so the item-26 200 JSON
  text_fallback became a garbage image/PDF — now branches on
  `libreoffice_available`/`type` + content-type and falls back to the raw file.

- **Item 26 — `/files/preview` route unification (closed 2026-06-14):**
  `579a2fe8` on `bugfix/v1.18.8`. Both preview routes (path-based in
  `files.py`, id-based in `file_serve.py`) now delegate to one shared
  `render_office_preview()` helper → ONE JSON shape (`type`, `kind`,
  `libreoffice_available`, `total`, `name` always present) and ONE
  failure mode (LibreOffice missing → **200 text_fallback**, never the
  id-route's old 503; legacy `.ppt`/`.doc` → typed message, not a 500).
  id route derives the office ext from `meta.name`/`media_type` (content-
  addressed `meta.path` may lack one). Guard: `TestUnifiedPreviewContract`
  in `test_files_preview_download.py` (runs without office libs via mocked
  probe); 70 passed / 5 office-lib-skipped across preview suites. Unblocks
  future VSCode office-preview delegation. v1.18.8 Phase F (2/3).

- **Item 25 — `/files/read` type-contract consumers (closed 2026-06-14):**
  `2a22807c` on `bugfix/v1.18.8`. Kept the typed server contract (option b);
  fixed every consumer to branch on `type`: `CodeEditorView` refuses any
  non-`text` type (no more base64-as-text / corrupt-on-save), RPF
  save/restore gained the `office` viewType (round-trips `OfficeFileView`),
  the `typeof OfficeFileView !== 'undefined'` deploy-skew guard was dropped
  (errors visibly now), and VSCode `httpClient.readFile` got the real
  `ReadFileResponse` union + branch-on-`type` warning (contract-only, zero
  callers). Guard: `TestReadOfficeTypeContract` in `test_files_route.py`
  (csv/xlsx→office_spreadsheet base64; txt→text+lines; pptx/docx→400 hint).
  Web DOM = manual-smoke (no JS harness); `tsc`/`node --check` clean.
  v1.18.8 Phase F (1/3).

- **Item 30 — coding auto-route notice lost cross-client (closed 2026-06-14):**
  `0f21cee1` on `bugfix/v1.18.8`. `_execute_ai_task` no longer `console.print`s
  the "Auto-routed to <model>" notice (invisible to web/VSCode server-side);
  it rides in `AIResponseResult.content` (the field those clients render —
  they fall back to `message` only when content is empty). Code-block
  extraction runs on the raw output first. Other `console.print` sites in
  the function are live-TUI UX or already in the result. Guard:
  `tests/test_coding_autoroute.py`. The broad agent/utility/handler sweep is
  tracked separately as **open Item 33** (v1.19.x). v1.18.8 Phase E.

- **Item 31 — direct `session.messages` mutation bypasses AppState (closed 2026-06-14):**
  `44bb5dea` on `bugfix/v1.18.8`. Added `SessionManager.pop_orphan_trailing_users()`
  (replaces the `streaming.py` orphan-cleanup loop — now fires the
  `on_messages_changed` callback; the loop fired none before) and a
  `preserve_trailing_user()` context manager (wraps the `chat.py` preflight
  detach/restore — transient no-op, the inner `validate_and_fix_alternation`
  notifies). chat.py post-tool prompt removal routed through the existing
  `remove_last_message()` (also fixes a latent multimodal-cache miss).
  Behaviour preserved (`chat.py:273` already netted to a no-op). Guard:
  `TestMessageMutationHelpers` in `test_session_persistence.py`. v1.18.8 Phase C.

- **Item 32 — command envelope can carry non-JSON objects (closed 2026-06-14):**
  `439a0325` on `bugfix/v1.18.8`. `ConfirmationResult.to_dict()` now runs
  `details` through a recursive `_jsonsafe()` (dataclass→`to_dict()`/`asdict`,
  bytes→marker, unknown→`str`), so the HTTP envelope is always
  `json.dumps`-able. The raw-`Message` `/load` key is preserved for the
  in-process Textual renderer (which never calls `to_dict()`) — audit
  correction: it was **not** consumer-free as first flagged. Guards:
  `test_command_envelope_serialization.py` + parametrized
  `test_to_dict_is_json_serializable` over every `CommandResult` subclass.
  v1.18.8 Phase B.

- **Item 27 — `/files/image/` home-confinement (closed 2026-06-14):**
  `7fb83d8b` on `bugfix/v1.18.8`. `serve_image` swapped
  `str(path).startswith(str(home_dir))` → `_within_tree(path, home_dir)` —
  the third confinement site, which the v1.18.7 fix `09eae96e` had missed
  (it migrated `read_file`/`write_file` only). `TestServeImageConfinement`
  added (sibling-prefix path → 403 via `/files/image/`, verified to fail
  404 against the old check; in-tree image → 200). v1.18.8 Phase A — see
  [archive/plan-v1.18.8-files-parity.md](plan-v1.18.8-files-parity.md).

- **Item 20 — v1.19.x alignment paperwork (closed 2026-05-24):** merged to
  master as `56bc2d38` (Stage-2 fold rebased from `42ed8f00`) + `7a2ea268`
  (C5 §13 + `AGENT_SERVICE_DOWN`) + `45e352fe` (ROADMAP "Pending alignment
  paperwork" subsection removal). Folds all consumer caveats C1–C5 and asks
  A1–A3 into ADR 0003 §6–§13 with Phase 1/5/7 ROADMAP commitments inline.
  `feat/agent-platform-stage-2` (Phase 1 implementation branch) is now
  unblocked.

- **v1.18.3 branch (closed 2026-05-02):** Items 12 (Node.js 20 → v5),
  13 (release.py step 14 silent-failure), 15 (`deploy/shared/AGENTS.md`
  stale copy), 16 (throttle counters in `/usage`), 17 (qwen3-coder-480b
  excluded after rerun confirmed contamination), 18 (NIM probe rerun),
  19 (Qwen3.5 `enable_thinking` config example), plus Tier 1 #1-3 and
  Tier 2 #4-5 from the v1.18.3 NIM engine work. See
  [docs/archive/DEBT-INVENTORY-v1.18.3.md](DEBT-INVENTORY-v1.18.3.md).

- **v1.18.2 branch (closed 2026-04-29):** Items 1 (god-node refactoring
  narrowed to session_restore_ops), 2 (resolveWebviewView contract
  refactor), 4 (focused-subtree graphify runs), 5 (esbuild VSIX bundle),
  6 (Windows `code` CLI shim), 7-9 (Tier 1 observability), 10
  (EngineClientProtocol), 11 (agent.py logger AttributeError). See
  [docs/archive/DEBT-INVENTORY-v1.18.2.md](DEBT-INVENTORY-v1.18.2.md).

---

---

## ADR 0012 wave (closed 2026-08-31, `bugfix/v1.19.1`)

Items 61 and 62, in full. Both were filed **while designing** ADR 0012 and
closed by implementing it — 61 in W2 (`1bf93de7`), 62 across W2 and W4
(`1bf93de7`, `476fce89`). Kept whole here because the measurements in them
(the drift table, the validator's single call site, the Liskov violation)
are the evidence the ADR's decisions rest on, and a one-line summary in the
rolling inventory cannot carry that.

### Item 61 — `api_path` is declared, config-overridable, displayed — and never routed on [providers / config]

**Filed 2026-08-30** while designing
[ADR 0012](../decisions/0012-wire-protocol-as-per-model-capability.md).
Independent of that ADR: this is a live defect today.

`ToolCallingProfile.api_path` (`model_profiles.py:43`) is set on built-in
profiles, merged through the full precedence ladder (`chat.py:206`), exposed
to operator override (`config/providers.py:385`) and displayed by `/provider`
(`commands/provider.py:349`). **Nothing reads it to route a request.** Actual
routing is `_is_responses_api_model()`, a hardcoded prefix tuple
(`openai_native.py:45`).

Measured (project venv, 2026-08-30) — the two sources disagree on three
models, **in both directions**:

| model | `profile.api_path` | actual router |
|---|---|---|
| `gpt-5.3-codex` | `responses` | `chat` |
| `gpt-5.2-pro` | `chat` | `responses` |
| `gpt-5-pro` | `chat` | `responses` |

`gpt-5.3-codex` is declared Responses-only and sent to Chat Completions:
`"gpt-5.3-codex"` does not *start with* any tuple entry (`"codex"` is a
prefix, not a substring). A sweep of all 65 built-in globs finds two drifting
globs; `gpt-5.2-pro` drifts as a model but owns no glob.

**Two harms.** (1) The profile table is decorative for routing, which is how
it drifted unnoticed. (2) **An operator's `api_path` override is silently
inert** — it validates, merges and displays as though applied. Same shape as
Item 43 and the same failure ADR 0010's config-shape file scan exists to
catch: every upper layer resolves a confident answer, the wire never sees it.

**Fix:** ADR 0012 steps 1–2 (make `api_path` load-bearing; the prefix tuple
becomes table seed data). Those two steps stand alone and are worth doing even
if the rest of that ADR is not taken. Minimum fence: a test asserting
declared-vs-routed agreement for **every** built-in profile, plus one proving
an operator override changes the outgoing request.

**Not yet established:** whether either drift is user-visible today (does
`gpt-5.2-pro` actually work over `/chat/completions`, or is the router right
and the profile wrong?). Each row is a decision to make deliberately, not a
value to copy from one side to the other.

**W1 progress (2026-08-30) — STILL OPEN.** ADR 0012's W1 replaced
`api_path` with `ModelFacts.wire_protocol`, so the field is now resolved
through one path and displayed by `/provider` from that same resolution
(the display previously re-implemented the merge, which is how it came to
show a value nothing routed on). **Routing still does not read it** —
`openai_native` keeps its three `_is_responses_api_model()` branches. The
item closes in **W2**, which moves those branches onto the resolved fact.
One design correction landed on the way: an unlisted model on a provider
that cannot speak `chat_completions` needed a provider-owned floor
(`BaseProvider.unmeasured_facts`), or W2 would route unlisted Gemini models
to a handler that does not exist.

**CLOSED in W2 (2026-08-30).** Routing now reads
`get_facts_for_model(model).wire_protocol` through a single reader
(`OpenAINativeProvider._wire_for`), consumed by all four dispatch sites
(`chat`, `chat_sync_simple`, `oneshot`, and the 404 auto-fallback).
`_is_responses_api_model()` survives only as seed data and for the
fallback's log line; nothing routes on the prefix tuple.

Both fences are in `tests/test_wire_responses_extraction.py`:
declared-vs-routed agreement across every built-in profile, and an operator
override proven to change the **outgoing request** in both directions
(forced onto Responses, and a Responses model forced onto Chat Completions)
— asserted at the client spy, not at the resolver, because resolving
correctly is exactly what the old field also did.

**The "not yet established" question above is now answered, per row:**

| model | resolution | evidence |
|---|---|---|
| `gpt-5.2-pro` | `responses` — the ROUTER was right | commit `5e1ace2f` *"Route gpt-5.2-pro to Responses API + add 404 auto-fallback"* added it after OpenAI returned **"not a chat model"**. The declared `chat` was never exercised, because nothing routed on `api_path`. |
| `gpt-5-pro` | `responses` — same | same commit, same measured 404 |
| `gpt-5.3-codex` | `responses` — the PROFILE was right | codex models 404 on Chat Completions; registered by `c4b6f431` without the routing tuple being updated |

**A fourth drift, unfiled until now:** `gpt-5.5-pro` was sent to Responses by
**neither** mechanism — no prefix entry, and its profile declares `chat`. It
was registered by the same `c4b6f431` as `gpt-5.3-codex`. Its row was filed
by **analogy** with its siblings and then **probed live 2026-08-31**:
`/v1/chat/completions` answers `404 "This is not a chat model and thus not
supported in the v1/chat/completions endpoint"` — the same error, verbatim,
that its siblings gave. The analogy is now a measurement, and every row in
the resolved table rests on an observed response.

---

### Item 62 — ADR 0006's wire validator covers only ONE of three protocols; `_convert_messages` is one protocol's emitter in the shared base [providers / multimodal]

**Filed 2026-08-30** while designing
[ADR 0012](../decisions/0012-wire-protocol-as-per-model-capability.md).
Independent of that ADR; two coupled defects, both live.

**(a) The ADR 0006 validator has exactly one call site.**
`assert_wire_blocks_clean` is called only at `base.py:384`, inside
`BaseProvider._convert_messages` — the **chat-completions** emitter.
(Verified: one call site in `ppxai/`; the only other grep hit is a comment
in `file_preprocessing.py:299`.) `flatten_uploaded_file_blocks` *is* called
by all three wire paths, but the validator is not — so
`_convert_messages_for_responses` (`openai_native.py:863`) and
`GeminiProvider._convert_messages` (`gemini.py:655`) reach the wire
**unchecked**. ADR 0006's "spec-clean by construction" guarantee is in
practice **chat-completions-only**, which is not what that ADR claims.

**(b) The base emitter asserts one protocol's shape.**
`BaseProvider._convert_messages` (`base.py:346`) returns
`{role, content, tool_calls, tool_call_id}` — the chat-completions wire
shape, not a neutral utility. `GeminiProvider` **overrides it with an
incompatible return type** (`tuple` vs `List[Dict[str, Any]]`) because it
must. A Liskov violation in shipped code, caused by the base class
asserting a shape only one of its subclasses' protocols uses.

**Not yet established:** whether (a) has produced a user-visible escape.
The validator is `__debug__`-gated and was WARN-MODE by design during ADR
0006's rollout, so the honest claim is "two paths are unguarded", not "bad
blocks are reaching the wire". Worth a targeted check on the Responses
path, which carries images.

**Fix:** ADR 0012 step 4 moves `convert_messages` into the protocol handlers
and the validator travels with it, covering all protocols. If ADR 0012 is
not taken, (a) is independently fixable by calling the validator in the
other two converters — cheap, and worth doing regardless.

**W1 progress (2026-08-30) — STILL OPEN, untouched.** W1 unified the
per-model *fact* system; it did not move any message conversion, so both
(a) and (b) are exactly as filed. The item closes in **W4**, after W2
establishes the `wire/` handler package the converters move into. W1 does
supply the prerequisite: `wire_protocol` is now resolved per model, so a
handler can be selected at all.

**W2 progress (2026-08-30) — (a) HALF FIXED, (b) STILL OPEN.** The `wire/`
package now exists and the Responses converter lives in it, so
`assert_wire_blocks_clean` gained its **second** call site:
`ResponsesHandler.convert_messages` calls it right after
`flatten_uploaded_file_blocks`, at both flatten points (tool results and
user/assistant turns), matching `base.py`'s position exactly. Coverage is
**2 of 3 wires**; `generate_content` remains unchecked until W4 moves
Gemini's converter.

Fenced by `TestValidatorCoversThisWire` in
`tests/test_wire_responses_extraction.py` — parametrised over all three
roles, and verified to actually trip (a polluted `image_url` block raises).
Worth recording how that check nearly passed vacuously: the first fixture
put the offending key *nested inside* `image_url`, where the validator does
not look (it checks each block's **top-level** keys against
`_WIRE_ALLOWED_BLOCK_KEYS`), so it reported "not caught" against correctly
wired code. The wiring was right and the probe was wrong.

(b) is untouched: `BaseProvider._convert_messages` is still the
chat-completions emitter in the shared base, and `GeminiProvider` still
overrides it with an incompatible return type. Both resolve in W4.

**CLOSED in W4 (2026-08-31).** Both halves.

**(a)** `assert_wire_blocks_clean` now has **three** call sites, one inside
each handler's converter — `chat_completions`, `responses`,
`generate_content`. Coverage is 3 of 3 wires. The fence
(`tests/test_wire_handlers_complete.py`) parametrises over the handler
**registry** rather than a hand-written list, so a fourth wire that forgets
the validator fails on the day it is written; it also greps each handler's
source, because Item 62 (a) was exactly a validator that existed and was not
called. Mutation-tested: removing the call fails 2 tests.

**(b)** `GeminiProvider._convert_messages` is **deleted**, not narrowed —
along with `_content_to_gemini_parts`, `_decode_thought_signature` and
`_parse_tool_call_arguments`, which moved with it. Each wire owns its
converter and declares its own return type (`List[Dict]`,
`(instructions, input_items)`, `(contents, system_instruction)`), which is
why `ProtocolHandler.convert_messages` is typed `-> Any`: the Liskov
violation came from one wire's shape being imposed on all of them by the
base's annotation. `BaseProvider._convert_messages` survives as a
**delegation** to the chat-completions handler — most providers speak that
wire and call it directly — but the body is no longer one protocol's emitter
installed as everyone's default.

Verified byte-identical across all four role paths (system, user, assistant
with tool_calls, tool result) before the override was removed, and the
name-pairing hazard that makes this wire unshareable is pinned by its own
tests.

---

---

## Closed on `bugfix/v1.19.1` (archived 2026-09-05)

### Item 43 — Perplexity `/task` never calls granted tools → ✅ **FIXED 2026-08-24** (plan I3) [providers / perplexity / agent platform]

> **CLOSED.** The cause was ours, not the model's. Fixed in three parts,
> because two of them were separately load-bearing:
>
> 1. **Per-model capability table** — `PERPLEXITY_NATIVE_TOOL_MODELS` in
>    `providers/perplexity.py`. `sonar-pro` and `sonar-reasoning-pro`
>    resolve `native_tool_calling=True`; everything else stays False, so an
>    unmeasured model degrades rather than 400ing.
> 2. **Model profiles** — `sonar-pro*` and `sonar-reasoning-pro*` were
>    pinned `mode="prompt_based"` in `model_profiles.py`. `chat.py:693`
>    checks the mode FIRST and short-circuits without consulting provider
>    capabilities, so **the table alone would have been decorative** —
>    measured: `profile.mode=prompt_based, caps.native=True → use_native=
>    False`. Both are now `"auto"`, which defers to the table. Same
>    "override exists but nothing reads it" shape as plan finding F1.
> 3. **Admission guard** — `_reject_tool_incapable_model` in
>    `task_authorizer.py`. `sonar` and `sonar-deep-research` answer a tools
>    array with HTTP 400 rather than degrading, and the engine's fallback
>    for a non-capable model is the prompt-based path that produced this
>    item's confabulations. A tool-carrying run on such a model is now
>    refused before it is minted, naming the capable models. Fails OPEN on
>    any unresolved lookup — it converts a KNOWN-bad combination into a
>    clear error, it is not a security boundary.
>
> `sonar-deep-research` **dropped from the shipped catalog** (owner
> decision) — example config, `install.sh`, `scripts/install.ps1`,
> `vscode-extension/src/config.ts`, and their pricing tables. Note its 400
> is not a schema quirk: the example config's own comment records that it
> "uses Jobs API with reasoning_effort … not chat completions", so it was
> never reachable on the endpoint we call. Its `model_profiles.py` entry
> stays as a behavioural fallback for anyone who configures it by hand.
>
> Tests: `tests/test_perplexity_model_capabilities.py` (31), including an
> end-to-end mode-resolution check that replicates `chat.py`'s logic so the
> profile/table coupling cannot silently break again. Five mutations killed.
>
> Framework context: `docs/plan-per-model-capabilities.md` (I1 send-path
> wiring, I2 config layers, I3 this). Remaining: I4 roster probe, I4b the
> new Agent-API fleet, I5 other providers.

---

**Historical (superseded) — the diagnosis arc, kept for the evidence.**

### Item 43 — original entry [providers / perplexity / agent platform] — ⚠️ **PREMISE OVERTURNED 2026-08-13**

> **2026-08-13 — the diagnosis below is superseded; the fix is now a
> one-line capability correction, not a routing gate.**
>
> Perplexity **added native tool calling**. Verified live against
> `api.perplexity.ai` through our own provider client:
>
> | Model | Native `tool_calls` |
> |---|---|
> | `sonar` | ❌ HTTP 400 `Tool calling is not supported for this model` |
> | **`sonar-pro`** | ✅ **emits `tool_calls`** |
> | **`sonar-reasoning-pro`** | ✅ **emits `tool_calls`** |
> | `sonar-deep-research` | ❌ HTTP 400 `Tool parameters must be a JSON object` |
>
> Full round-trip confirmed on `sonar-pro`: emits
> `read_file{"path": ...}` → accepts the `tool` result message → answers
> from it (unguessable canary content returned verbatim, so a real loop,
> not inference).
>
> **So the failures below were caused by our own config.**
> `ppxai/engine/providers/perplexity.py:63` hardcodes
> `native_tool_calling=False` on `default_capabilities` with the comment
> "Sonar models don't support native API tool_calls" — true when written,
> false now. That flag forces `profile.mode=prompt_based` and every
> symptom below follows from the prompt-based fallback, not from the API.
>
> A same-day direct-provider re-run (5 trials × `sonar`, `sonar-pro`,
> `sonar-reasoning-pro`) scored **0/15 tool calls** — but that measured
> the *prompt-based path*, i.e. the consequence of the flag. The earlier
> "1 success in 6" was the agent loop's text-extraction fallback getting
> lucky, not the model emitting a call.
>
> **Revised fix.** Make the capability **per-model**, not per-provider —
> `openai_native.py:368` already implements exactly this via
> `get_capabilities_for_model`, so it is the established shape:
> `sonar-pro` / `sonar-reasoning-pro` → `True`; `sonar` /
> `sonar-deep-research` → `False` **and** reject tool-capable `/task`
> up front, since the API 400s rather than degrading.
> Options (a)/(b)/(c) below are moot — (a) and (b) would now *block or
> reroute working functionality*, and (c) was already low-confidence.
>
> **Open sub-question.** `sonar-deep-research`'s 400 is a *schema-shape*
> complaint ("Tool parameters must be a JSON object"), not a flat refusal,
> so it may be usable with a stricter schema. Not chased.
>
> **API-surface note.** Perplexity announced *"Sonar Chat Completions is
> now Agent API"* (July 2026). Chat completions still works — all the
> above ran through it — but the Agent API is the forward surface and uses
> `function_call` / `function_call_output` rather than OpenAI-style
> `tool_calls`. Official `perplexityai` SDK is at **0.43.3**; ppxai does
> not use it (we go through the OpenAI SDK), so no SDK bump is implied.
> The Agent API also fronts third-party models — see Item 38.

**Historical diagnosis (2026-07-13, 8-run web-app trial) — kept for the
symptom record; the root cause attribution is wrong, see above.**

**Planned:** `v1.19.x`. Originally filed 2026-07-12 from one run
(`run_07c2f15936d3`, "summarize docs/README.md", perplexity/sonar-pro) that
cited `https://www.paxerp.com/...` instead of the local file. A **2026-07-13
web-app trial (8 runs across 3 providers, same task)** confirmed and
widened the root cause — the wire evidence lives in `~/.ppxai/runs/<id>/agent-0/`
(`meta.json` = finalized `result`, `events.jsonl` = tool-call trace) and
`~/.ppxai/logs/{chat,engine,validator}-debug.log`.

**Root cause (wire-verified).** Perplexity config has
`capabilities.native_tool_calling: false`, so every `/task` sonar-pro run
resolves to `profile.mode=prompt_based, use_native=False` (chat-debug.log).
sonar-pro **does not honor the injected prompt-based tool contract** —
across **6 perplexity runs, zero produced a real `read_file` call**
(no `tool_call` event in `events.jsonl`, no `Recorded tool call` in
validator-debug.log, ~2–4s wall). The failure is **nondeterministic** —
same task, three different wrong outcomes:
- **Refusal** — "I do not have direct filesystem access… I cannot
  summarize its contents" (the exact output `manager.py:457` instructs
  against). Runs `run_315575932bc0`, `run_63374fabab34`.
- **Confabulation** — "A child agent has been spawned, it read
  docs/README.md…" then a *hallucinated* summary (release notes / roadmap /
  debt-inventory — none of which are in the real file, a docs index).
  Run `run_7984ebf09bba`.
- **External mis-grounding (the original Item 43 symptom)** — a native
  web search substitutes for the file, summarizing the unrelated
  `github.com/steipete/summarize` repo (Chrome extension, cache/daemon)
  and **citing that external URL**. Reproduced twice: `run_5ecb1da71dfb`,
  `run_7c0fd9a357dd`.

**Provider-isolation control (same task, native-tool providers).** The bug
is specific to Perplexity's prompt-based path, not the `/task` platform:
- `nvidia/deepseek-ai/deepseek-v4-pro` → `profile.mode=native`, real
  `tool_call read_file` (`Recorded tool call: read_file success=True`),
  **faithful** summary of the actual file. Direct (`run_76f07756de42`) AND
  full subagent chain (parent `run_f07d4f8c3209` → child `run_055a6b79d51e`)
  both correct.
- `gemini-3.1-pro-preview` → native, real tool call — but 400s (see Item 45).

**The existing guard is insufficient.** `chat.py:455–467` already suppresses
the "Native Web Search Capability" prompt block when a `/task`
`system_prompt_override` is active (and it *is* active — `agent_v1.py:915`
sets `compose_agent_system_prompt`). sonar-pro web-searches anyway.

**Fix direction (not yet built).** This is a model-capability limitation of
sonar-pro under prompt-based tools, not a ppxai logic bug. Options: (a) gate
at run creation — warn/reject a tool-capable `/task` targeting a
`native_tool_calling:false` provider; (b) auto-route tool-capable `/task` to
a native-tool provider (deepseek/nvidia proven; Gemini once Item 45 lands);
(c) stronger system-prompt guard (low confidence — `manager.py:457` already
emphatically forbids the observed refusal and was ignored). Related to
Item 37's `oneshot_grounding` Option-A work.

**Caveat.** "No tool call" is inferred from validator/event **absence** +
duration (consistent across all 6 perplexity runs), not a captured HTTP
response body. The native-provider tool executions ARE directly evidenced
(both a `tool_call` event and a `Recorded tool call … success=True` line).

### Item 68 ✅ — eager package imports forcing lazy imports [architecture]

**Filed and closed 2026-09-01**, from the lazy-import cleanup.

|  | fence rows | tagged `cycle` |
|---|---|---|
| filed | 31 | 4 |
| **closed** | **28** | **1** |

The surviving row is `config.tls → config.store` — B's `loader/tls/store`
ring, measured irreducible (hoisting it re-closes the ring; moving the cut
costs a row instead of saving one). Everything else is
`patch-semantics` (25), `fallback-probe` (1) and `empty-block` (1), each with
a reason a test re-derives from source.

**The filing diagnosis was wrong in every section, and the corrections are
the value here.** It was filed as "three eager package imports"; only one of
the four turned out to be that. A1 was a single misplaced function out of
twelve, B had no engine involvement at all, and C was one call site with a
live user-facing bug behind it. Each subsection below records what was tried,
what was measured, and what the attempt disproved.

**A. A `config` ↔ `engine` mutual dependency — 3 rows.** ⚠️ **This entry's
first diagnosis was wrong and the attempt is recorded below**, because the
correction is the useful part.

*First diagnosis (incomplete):* `engine/__init__.py` eagerly imports
`EngineClient`, so reaching anything under `engine.` runs
`engine/__init__ → EngineClient → CheckpointManager → config.SESSIONS_DIR`
back into a half-initialised `config`.

*Attempted 2026-09-01, then reverted.* Deferring `EngineClient` behind a
PEP 562 `__getattr__` in BOTH `engine/__init__.py` and `ppxai/__init__.py`
(line 41 is the real driver — `import ppxai` alone loaded **50** engine
modules) cut a bare `import ppxai.engine.types` from **72 ppxai modules to
24**, with `from ppxai import EngineClient` still working. It unblocked
**zero** baseline rows.

*The actual blocker*, found by hoisting anyway and reading the new error:

    config/__init__ → execution → facts_resolver → providers → base
                                                        → config.get_extra_body

and independently on another row, `engine.tools.wrappers →
config.get_tool_description_overrides`. `config` needs provider facts;
providers need config. `EngineClient` was never the constraint — it was one
symptom of it, and the failure merely moved from `SESSIONS_DIR` to
`get_extra_body`.

*Why the revert, beyond "it did not help":* **two of the four PyInstaller
specs would silently lose the module.**

| spec | lists `ppxai.engine.client`? |
|---|---|
| `ppxai.spec` | ✅ line 67 |
| `ppxai-server.spec` | ✅ line 73 |
| `ppxaide.spec` | ❌ |
| `ppxai-desktop.spec` | ❌ |

The two that do not list it rely on PyInstaller following the eager import to
find it — and `ppxaide` **does** use it (`ppxai/tui/app.py:45`,
`from ppxai.engine import EngineClient`). No spec has a `collect_submodules`
catch-all; `ppxai-desktop.spec` names exactly one hidden import
(`ppxai.version`). Behind `__getattr__` the analyser cannot see the import,
so those two builds ship without the module — the silent-module-drop this
project has already shipped once, and what `ppxai/__init__.py`'s docstring
means by "no lazy loading is needed". A 48-module import saving is not worth
two builds breaking where no test can see it.

(⚠️ A first version of this entry claimed *no* spec listed it. Two do. The
conclusion survives, but the corrected count is what makes the argument
checkable — it names which builds break and the line that proves it.)

**A1 ✅ IMPLEMENTED 2026-09-01 — and "config needs provider facts" was the
wrong framing.** It is not a package-level dependency. Measured:
`config/execution.py` has **twelve** functions; eleven read config keys and
**one** — `get_effective_oneshot_path` — resolved provider facts. That single
function was the entire `config → providers` edge, and no config module
called it: both callers (`commands/doctor.py`, `server/routes/oneshot.py`)
sit above the engine layer.

Moved to `engine/facts_resolver.py`, the composition module from step 3 that
already imports both sides. `engine → config.execution` was already a live
module-scope direction (`engine/task_authorizer.py:56`), so the destination
was proven before the move.

*Result:* fence **31 → 29**, zero rows added; `config → engine` edges 4 → 2,
and both survivors are data-only (`model_facts`, `types`) already importing
at module scope. Six patch sites across `test_doctor.py` and
`test_oneshot_grounding.py` were retargeted to wherever each name is now
bound — the same seam correction as §B.

**A2 ✅ IMPLEMENTED 2026-09-01 — and the `EngineClient` deferral was not the
answer.** Three options were measured:

| option | result |
|---|---|
| point `checkpoint` at `config.loader` instead of the package | ❌ `import ppxai` still fails; the error just moves `SESSIONS_DIR` → `PROVIDERS` — the next consumer of the half-built package |
| **stop `common/__init__` eagerly importing `consent`** | ✅ **chosen** — two lines |
| defer `EngineClient` behind `__getattr__` | ❌ unblocks zero rows, and hides `ppxai.engine.client` from PyInstaller (see A's attempt above) |

The chosen fix is **dead surface removal, not a deferral**:
`common/__init__.py` re-exported `ConsentManager`, which made importing
*anything* from `ppxai.common` load `consent` → `engine.tools.wrappers` →
back into a half-built `config`. **Nothing used the package attribute** —
every consumer (`commands/handler.py`, `engine/consent_ops.py`,
`tui/app.py`, `tests/test_common_consent.py`) imports from
`ppxai.common.consent` directly. Deleting the import and its `__all__` entry
let `consent → engine.tools.wrappers` hoist.

*Result:* fence **29 → 28**, zero rows added, ruff unchanged at 352.

Option 1 is worth recording as the shape it is: a **symptom queue**. Fixing
the named consumer moves the error to the next one, exactly as the original
A diagnosis moved `SESSIONS_DIR` → `get_extra_body`. A package
half-initialised has no single victim.

**B. `config`'s loader/tls/store ring — 1 row.** `loader → tls → store →
loader`, entirely inside `config`. `tls.py:55` is `from .store import
get_config`; `store.py:18` is `from .loader import load_config`.

**✅ IMPLEMENTED 2026-09-01.** The ring is cut at its narrowest edge —
`tls → store` is one call site already inside a `try/except` — which lets the
baselined `loader → tls` row hoist to module scope. B is genuinely distinct
from A: no engine involvement at all, so the prior that "B is A from inside
config" was wrong, and testing it rather than inheriting it is what showed
that.

*Four tests were fixed rather than the change abandoned* (owner's call: "if
tests break we fix the tests"). `tests/test_tls_config.py` patched
`monkeypatch.setattr(tlsmod, "get_config", ...)`, which needs `get_config`
to be a module ATTRIBUTE of `tls`; a lazy import removes it. Retargeted to
`storemod` — the source module the call-time import now resolves through,
which is the more honest seam anyway: it patches where the name LIVES rather
than where it happened to be re-bound.

*What it costs, stated plainly:* the fence stays at 31. `loader → tls`
leaves, `tls → store` arrives. The gain is not the count — it is that the
remaining lazy import is a single guarded call site with a stated reason,
rather than a module-scope edge closing a three-module ring.

*The trade is not avoidable, and both alternatives were measured.* A ring of
three needs one edge cut; the only question is which:

| cut at | result |
|---|---|
| `tls → store` (chosen) | **31** — trades `loader → tls` for `tls → store` |
| `tls → store` AND hoist it too | ImportError — closes the ring again |
| `store → loader` instead | **32** — adds a row, removes none (two call sites, not one) |

A prediction that the fence would drop to 30 was tested and is wrong in both
directions: hoisting both edges re-closes the ring, and moving the cut costs
a row rather than saving one.

**Fully breaking the ring** would mean giving `tls` its config values without
importing `store` at all — a signature change (pass the block in), not an
import move. Not attempted.

**C. `rendering/__init__ → base → commands/__init__ → handler →
rich_renderer → base`. ✅ IMPLEMENTED 2026-09-01.**

`import ppxai.rendering` had failed standalone for some time — the only one
of the three with a live symptom. Nothing caught it because the app never
imports `rendering` first; any new script or tool that did, broke.

*Cut at the narrowest edge*, same method as B: `handler.py:568` had ONE call
site for `RichRenderer` (`handler.py:592`), so that import moved into
`handle_command()`. Every package now imports standalone, and **zero tests
needed fixing** — 1,145 passed unchanged.

*Two cheaper cuts were tried first and both failed*, which is why the fix is
where it is:

| attempt | result |
|---|---|
| `base.py` imports `commands.results` directly | still cycles — `import ppxai.commands.results` runs `commands/__init__` first |
| hoist `handler → rich_renderer` (the mutation) | `ImportError: cannot import name 'Renderer'` — this IS the ring |

*The public surface survives*, which is what separates C from A:
`commands/__init__` re-exports 14 names from `handler` and all 14 still
resolve as package attributes. A's `__getattr__` could not make that
guarantee for PyInstaller.

*Now fenced.* `TestEveryPackageImportsStandalone` imports each top-level
package in a FRESH subprocess — within one process an earlier import primes
`sys.modules` and hides the cycle entirely. Mutation-verified: hoisting the
import back fails exactly the `ppxai.rendering` case and nothing else.

⚠️ `handler.py` now has TWO lazy imports of `rich_renderer` for two different
reasons — `:568` cuts this ring, `:625` is the sole statement of a `try:`
(optional inline image preview). The fence tags them together; the comment
names both.

**Why this is filed rather than fixed.** Each is a deliberate architectural
decision with a public surface behind it — not import hygiene. Fixing one by
relocating a dependency would make a number smaller and the architecture
worse, which is the trade the cleanup declined every time it came up. Sizing
them is the owner's call; they may also be worth doing never.

**Three tags expired during this work**, which is the reason the fence
records *why* a row is kept rather than just keeping it: two
`markdown_links` rows tagged `cycle` were leftovers from before that helper
was extracted to `common/` precisely to escape the cycle, and the
`iterm2` row was a fallback probe. Every retained row now has a reason a
test can re-derive from source.

---

### Item 70 — a test run REWRITES the repo's own tracked `ppxai-config.json` [testing]  ✅ FIXED

> **✅ FIXED 2026-09-05, same day it was filed.** The owner's call settled the
> design question the item left open: *"it's a config to be read not modded."*
> A project-local `ppxai-config.json` is now READ-ONLY.
>
> `loader.find_writable_config_file()` is the write path, and it drops
> `./ppxai-config.json` from the search order:
>
> | | resolution |
> |---|---|
> | read | `PPXAI_CONFIG_FILE` → `./ppxai-config.json` → user |
> | **write** | `PPXAI_CONFIG_FILE` → **user** |
>
> `PPXAI_CONFIG_FILE` stays writable because pointing it at a file is an
> explicit act. `set_tui_config` — the only whole-config writer — uses it,
> and warns when the write target and the active read source diverge, because
> reads take the FIRST config found and do not merge: a setting persisted
> under a project config applies to the running session and is shadowed on
> the next start. Making *that* case persist means layering user preferences
> over a project config at read time, which is a feature, not a bug fix, and
> is deliberately not in this change.
>
> Proof the symptom is gone: a full suite run leaves
> `git status ppxai-config.json` clean, where it previously reported `M`
> every time. Fenced by `tests/test_config_write_target.py` (7 tests),
> mutation-verified — reverting `set_tui_config` to `find_config_file()`
> fails 4 of them.


**Filed 2026-09-05.** Measured, twice, on two independent full-suite runs:
`git status` was clean before `uv run pytest tests/ -q --ignore=tests/e2e`
and showed `M ppxai-config.json` after. Reverted both times.

**The diff is an encoding round-trip, not a value change.** Every
`\uXXXX` escape in the tracked file comes back as raw UTF-8 —
`\u2014` → `—`, `\u23f0` → `⏰` — with the JSON semantically identical.
That signature names the writer: a `json.dump(..., ensure_ascii=False)` over
the whole file.

**Root cause is [[Item 69]]'s rule, pointed the other way.**
`config/features.py:51` `set_tui_config()` resolves its target with
`find_config_file()`, which prefers `./ppxai-config.json` over
`~/.ppxai/ppxai-config.json`. Under pytest the cwd is the repo root, so the
"user's config" it rewrites at `features.py:71-73` is the **repo's tracked
example-adjacent config**. `grep -rn ensure_ascii ppxai/` shows this is the
only whole-config writer, and `server/secrets/file.py` writes a different
file.

**Why it is worth an item and not a shrug.** The rewrite is currently
harmless — same values, different escaping. Three ways that stops being
true:

- A dirty tree after every suite run trains everyone to ignore
  `M ppxai-config.json`, and `git add -A` then commits it. It has not
  happened yet only because it is caught by eye.
- The same call path writes **values**, not just encoding. A test that sets a
  different `tui.*` key mutates the tracked config for real, and the next
  reader inherits it.
- It makes the suite non-hermetic in the direction Item 69 warns about, with
  the repo's own file as the shared mutable state.

**Isolated 2026-09-05. The whole chain, measured end to end:**

```
tests/test_server_smoke_e2e.py::TestServerSmoke
    ::test_post_endpoint_does_not_crash[/debug-log-body8]
  POST /debug-log {"enabled": false}
  -> server/routes/config.py:252  set_debug_log()
  -> server/routes/config.py:269  set_tui_config("debug_log", enabled)
  -> config/features.py:52        find_config_file() -> ./ppxai-config.json
  -> config/features.py:76        json.dump(..., ensure_ascii=False)
```

The smoke suite POSTs a body to every route to prove none of them 500. One
of those routes **persists a setting**, and under pytest the cwd is the repo
root, so "persist" means the repo's own tracked file. Reproduces in 7
seconds:

```bash
uv run pytest "tests/test_server_smoke_e2e.py::TestServerSmoke::test_post_endpoint_does_not_crash" -q
git status --short ppxai-config.json    # M ppxai-config.json
```

**How it was found matters more than what was found.** Two instrumented
tripwires ran the full suite and reported nothing, and both silences were
false:

- A guard `str(config_path).endswith("git/utils/ppxai/ppxai-config.json")`
  could never match, because `find_config_file()` returns the **relative**
  `Path("./ppxai-config.json")`.
- A `builtins.open` wrapper never sees `Path.write_text()` / `Path.open()`:
  `pathlib` reaches `io.open` through its own reference, so patching
  `builtins.open` misses it. (`io.open is builtins.open` is True, which is
  exactly why the patch looks like it should work.)

What worked was refusing to instrument the suspect at all: a
`pytest_runtest_teardown` hook that SHA-256s the file after every test and
prints the first `nodeid` whose digest moves. **Writer-agnostic beats
writer-specific** — it cannot be defeated by guessing the wrong API, the
wrong path form, or the wrong module. Reach for it first the next time a
file changes and nobody admits to writing it.

**Planned:** `v1.19.x`, alongside [[Item 69]] — they share a fix. Options:
point `set_tui_config` at `USER_CONFIG_FILE` unless `PPXAI_CONFIG_FILE` is
set explicitly; or give the suite a session-scoped fixture that pins
`PPXAI_CONFIG_FILE` to `tmp_path`, which closes both directions at once.

**Effort:** ~1 h to isolate + fix, plus whatever Item 69's audit costs.

---

---

### Item 69 — a test's verdict depends on a config file OUTSIDE the repo [testing]

**✅ CLOSED 2026-09-06 — options 1 + 3 implemented, as recommended.**

- **Pin (option 1).** `tests/conftest.py::pytest_configure` sets
  `PPXAI_CONFIG_FILE` to the repo's own `ppxai-config.json` before
  `initialize()` runs. It has to be there rather than in a fixture: config is
  read during collection, before any fixture executes. An explicit
  `PPXAI_CONFIG_FILE` from the developer or CI still wins.
- **Fallback closed (option 3).** A session-scoped autouse fixture redirects
  `loader.USER_CONFIG_FILE` to a path that does not exist. The env pin alone
  was not enough: `patch.dict(os.environ, {}, clear=True)` is common in this
  suite, and combined with a cwd holding no project config it fell straight
  through to the developer's file again. `find_config_file()` reads that
  constant as a module global at CALL time, so patching it on the defining
  module reaches every caller — including modules holding their own
  `from .loader import ...` binding. Patching `HOME` would not work; the
  constant is `PPXAI_HOME / "ppxai-config.json"` evaluated at import.
  Writers are covered by the same redirect, since `find_writable_config_file`
  reads it too.
- **Proven, not assumed.** `tests/test_config_source_is_pinned.py` (6 tests)
  asserts the pin is installed, that resolution lands on the shipped config,
  that a cleared environment cannot reach the real `~/.ppxai` file in either
  direction, and that the shipped config carries no retired Perplexity ids —
  the concrete 2026-09-01 case. Verified by DELETING both halves of the pin:
  4 of the 6 fail, including the cleared-environment one, which is direct
  evidence the read-half defect was live rather than theoretical. A pin
  without that test would be unverified state that a refactor could drop
  silently — the same shape as a tripwire that passes while the bug is live.

**Suite after: 5,747 passed, 1 skipped.** No existing test changed verdict,
which is the expected result rather than a disappointing one: runs from the
repo root already resolved `./ppxai-config.json` first, so this host was
never the exposed case. What the pin removes is the exposure of every OTHER
cwd, machine, and worktree — the configuration that actually produced the
09-01 divergence.

**Residual, deliberately not fixed here.** Option 2 (tests that care about
config supply their own) still applies per test, and the second-order finding
stands: a fence can lose its teeth to config *content* even when the source
is pinned, because the four gateway models this repo ships all resolve
`auto`. Pinning makes that failure identical on every machine instead of
machine-specific, which is the difference between a bug you can find and one
you cannot — but it does not make the fence stronger.


**The write half is CLOSED — [[Item 70]], fixed 2026-09-05.** Same root
cause, opposite direction: `find_config_file()` prefers
`./ppxai-config.json`, so a suite run from the repo root both *read* a
config outside its control and *wrote* the repo's own tracked one. Writes
now resolve through `find_writable_config_file()`, which never returns a
discovered project config. **This item is the read half and stays open:**
a test's verdict still depends on whichever config the cwd happens to
offer, and no split fixes that — only pinning the suite's config source
does.

**Affected:** `ppxai/config/loader.py:208-232` (`find_config_file`), every
test that reaches provider config through the real loader — measured today in
`tests/test_perplexity_model_capabilities.py`, but the mechanism is general.

**What's wrong:** `find_config_file()` resolves, in order,
`PPXAI_CONFIG_FILE` -> `./ppxai-config.json` (CWD-relative) ->
`~/.ppxai/ppxai-config.json`. Nothing in `tests/conftest.py` pins it. So a
test that reads provider config gets **whichever config the developer
happens to have**, and its verdict varies by machine, by CWD, and by the
state of a file that is not under version control.

**How it surfaced (2026-09-01), and note the direction:**
`test_the_message_names_the_capable_models` failed in an isolated worktree
and passed in the main checkout, same commit, same code. The cause was not
the worktree — it was that the developer's `~/.ppxai/ppxai-config.json`
still carried `sonar-pro` / `sonar-reasoning-pro`, retired from both shipped
configs in `e6c366b9`:

```
PPXAI_CONFIG_FILE=<repo>/ppxai-config.json    -> 1 failed
PPXAI_CONFIG_FILE=~/.ppxai/ppxai-config.json  -> 1 passed
```

**The stale personal config MASKED a real regression rather than causing a
false one.** That is the dangerous direction: a machine-specific green is
indistinguishable from a correct green, and CI or a fresh checkout finds it
later — or a user does. Two sessions ran the same commit and got opposite
results, which is what made it visible at all.

**Second-order finding, same day:** even with the config pinned, a fence can
lose its teeth to config *content*. Deleting the `!= "prompt_based"` filter
in `_tool_capable_models_hint` is invisible against the four gateway models
this repo ships (all resolve `auto`) and caught immediately against a config
carrying `sonar`. Fixed for that one test by having it supply its own config
(`test_the_hint_filters_prompt_based_models`), which is the pattern the rest
should follow.

**Options:**
1. An autouse fixture pinning `PPXAI_CONFIG_FILE` to the repo config, so
   every test sees what we SHIP. Cheapest; makes the suite deterministic but
   still couples verdicts to a real file.
2. Tests that care about config supply their own (monkeypatch `load_config`),
   as the new fence does. Correct but must be applied per test.
3. A conftest guard that FAILS if `~/.ppxai/ppxai-config.json` would be
   reached during a test run — turns a silent machine dependency into a loud
   one. Complements 1 or 2 rather than replacing them.

Recommend 1 + 3: pin it, and make the fallback an error rather than a quiet
substitution.

**Audit done (2026-09-01).** 16 test files reach `load_config` /
`find_config_file`; **7 isolate nothing** — no `monkeypatch` of
`load_config`, no `PPXAI_CONFIG_FILE`:

```
tests/test_capability_resolution.py     tests/test_facts_doctor.py
tests/test_commands.py                  tests/test_server_routes.py
tests/test_doctor.py                    tests/test_server_state.py
tests/test_engine_client_protocol.py
```

Each is a candidate for a machine-dependent verdict. Being on this list is
not proof of a live defect — several may never assert on config CONTENT —
but each needs reading, and `test_doctor.py` is notable because it is where
the config fences added on 2026-09-01 live.

**Trigger to revisit:** before any CI change that runs the suite in a fresh
container, and before the next release — a machine-dependent green is worth
least exactly when it is trusted most.

**Effort:** ~1-2 h for options 1 + 3 plus the audit; unknown for the per-test
conversions if the audit finds many.

---

### Item 49 — cross-tier cost + shared-resource accounting: `/cost` under-reports true provider spend; KV-cache contention unmodeled [engine / gateway / agent platform / cost] → ADR 0008

**✅ CLOSED 2026-09-06 — ADR 0008 Accepted, Option A implemented.**

Gap #1 is fixed. `ppxai/usage_events.py` is an append-only event log every
token-spending path reports to, keyed by `(provider, model, tier, owner,
run_id)`. Two taps feed it: the F4 usage block in
`ppxai/engine/task_runner.py` (which covers `/v1/oneshot` AND
`/v1/agent/task` in one call, since the FU unification routed both through
`build_task_runner` — the tier tag reads `RunMeta.kind`), and
`save_usage_to_persistent_storage` for the interactive tier. `/cost` folds
the background tiers into its report.

**The arithmetic trap, worth remembering:** chat spend now lands in BOTH
`usage.json` and the event log, so `/cost` adds the log's *background*
buckets and deliberately excludes its `chat` bucket. Summing both totals
would count every interactive token twice. `usage.json` stays the base
because it holds pre-sink history the log cannot.

**Storage decision (ADR question 4):** JSONL append log, not SQLite, not
locked `usage.json`. One `os.write()` per event to an `O_APPEND` descriptor
makes concurrent cross-process writes interleave whole lines — the property
a shared mutable counter lacks, and the reason this could not be fixed by
just calling the existing writer from the other tiers. 4096-byte line
ceiling enforced; unparseable rows are skipped AND counted, so a partial
total is never shown as complete.

**Contract limit, stated rather than buried:** the sink is best-effort
telemetry, not an audit trail. `record_usage` swallows every failure,
because failing a chat turn or killing a running agent over a bookkeeping
write trades a real operation for an accounting one. Anyone needing
guaranteed capture must change that contract first.

**Gap #2 (KV-cache contention) remains open by decision, not oversight** —
acknowledge-only, as the ADR proposed. No metric, no per-request accounting;
the optional vLLM `/metrics` operator read is still available as a later
addition and nothing in Option A depends on it.

Tests: `tests/test_usage_events.py`, 16 — including a 16-thread concurrent
write proving no line is corrupted, and two that assert the taps exist,
because a sink nothing calls is the same bug with more code.


**Planned:** `v1.19.x`+ (**needs an architecture decision, not a patch** —
design in [decisions/0008-cross-tier-cost-and-resource-accounting.md](../decisions/0008-cross-tier-cost-and-resource-accounting.md),
Status: Proposed). Surfaced 2026-07-15 while reviewing Item 48's engine
isolation.

**Gap #1 (verified) — local cost view under-reports true spend.**
`save_usage_to_persistent_storage` (sole writer of `usage.json`, backing
`/cost`) is called **only from interactive paths** (`commands/handler.py:441`,
`rich/main.py:623`, `tui/stream_handler.py:310`, `server/session_manager.py`,
`server/streaming.py`). **Neither `oneshot.py` nor `agent_v1.py` calls it.**
So for a user running chat + `/v1/oneshot` + `/v1/agent/task` on the **same
provider account**: the provider bills for all three, but `/cost`/`usage.json`
reflect **only the interactive session**. Oneshot usage is returned then
dropped (stateless, no `EngineClient` by ADR 0004); task usage lives in the
run's own per-run engine (ADR 0003 D1 isolation) and never aggregates.
`/cost` silently under-reports whenever background runs are active. (Distinct
from Item 48's `Ctx:` badge, which is *correctly* per-engine display-scoping —
this is about the shared **money**.)

**Gap #2 (verified absent) — no model of shared KV-cache contention.** On a
self-hosted vLLM/NIM endpoint the KV cache is a finite GPU resource shared
across all concurrent requests (client-side `EngineClient` isolation has no
effect — the cache is server-side). The three tiers send different system
prompts → no prefix-cache reuse, only contention → preemption/recompute raises
cost + latency for all three incl. interactive chat. ppxai models none of it
(no cache-occupancy metric anywhere — correct, since hosted cache is invisible,
but the cost model should at least acknowledge it for self-hosted users).

**What exists:** per-run task token budget caps an *individual* run
(`agent_v1.py` ~L1045, `control.tokens_used = session.live_run_tokens`) — NOT
account-wide, NOT fed into `usage.json`.

**Fix direction:** owner-signoff on ADR 0008. Recommended = Option A (a
usage-recording sink keyed by `(provider, model, tier, owner)`; `/cost` becomes
a tier/provider-filterable query over an append log — one truth without
un-isolating the tiers; composes with Item 35). Naive "one global counter" is
wrong: different providers = different pricing, cross-process concurrency, and
legitimately separate per-tenant vs. operator views. KV-cache = acknowledge in
docs (+ optional vLLM `/metrics` operator read), don't try to account
per-request. **Until decided, disclose:** `/cost` = interactive session only.

---

### Item 33 — command-layer `console.print` sweep (agent/utility/handler) [envelope-pattern hygiene]

**✅ CLOSED 2026-09-09 — audited all 111 sites; the sweep was mostly a
non-issue and hid a real bug.**

The item said "verify before fixing" and that was right. Breakdown:

| Cluster | Sites | Verdict |
|---|---|---|
| `utility.py::_show_active_hints` | 20 | **DEAD** — removed |
| `utility.py::_show_bootstrap_hierarchy` | 19 | **DEAD** — removed |
| `agent.py::_handle_agent_interrupt` | 30 | TUI-only — blocks on `pt_prompt`, cannot run under `ServerCommandContext` |
| `agent.py::handle_agent` | 7 | 1 fixed, rest redundant or Rich-only chrome |
| `agent.py::run_agent_loop` | 6 | redundant — banners are prefixed into `content`; completion/max-iteration notices ARE the returned `message` + status |
| `handler.py` (6 functions) | 29 | TUI-only — the module registers ZERO commands and is reached only from `rich/main.py:488` |

**39 sites were dead code.** Orphaned by `f7ebd004` (v1.15.0), which moved
`/context hints` and `/context show` onto typed results. They sat in the tree
for four minor versions being counted as outstanding debt — a third of this
item's size was work that had already been done and never re-measured.

**One print carried real information:** "running without checkpoints (no git
repo) — changes cannot be undone with `/undo`". That is a safety property of
the run, it lived only on stdout, and a web/VSCode caller had no way to learn
it. Now in the result's `message` and `metadata`.

**The bug the framing would have missed.**
`server/routes/commands.py::execute_command` is an `async def` route that
looks up ANY registered command and calls `spec.handler(...)` directly —
nothing gates dispatch. `handle_agent` ran its loop with a bare
`asyncio.run()`, which raises `RuntimeError: asyncio.run() cannot be called
from a running event loop`. So `POST /command/auto` answered **500** for web
and VSCode. Item 33's trigger was "a web/VSCode user reports missing output";
the actual state was a crash. Fixed with the `is_event_loop_running()` +
`ThreadPoolExecutor` guard already present in `commands/coding.py:109-118` —
copied deliberately rather than invented, since the Textual TUI hits the same
shape.

Tests: `tests/test_auto_command_cross_client.py` (6). One pins the mechanism
by forcing `is_event_loop_running()` False and asserting the original
`RuntimeError`, so a refactor that drops the guard fails there rather than in
production.

**Not done, by design:** the remaining 71 `console.print` sites stay. They
are interactive TUI flows or restatements of the returned result, and
converting them would be UI-purity refactor rather than bug-class work —
which is exactly what the item said when it deferred them.


**Affected files:** `commands/agent.py` (~43 `console.print`),
`commands/utility.py` (~39), `commands/handler.py` (~29).

**What's wrong:** these handlers write user-facing text directly to the Rich
console instead of returning typed results / side-effects, so anything they
print is invisible to web/VSCode (server-side stdout). The cross-client
gap on the coding commands was the acute case — fixed as Item 30 (closed).

**Why deferred (verify-before-fixing):** the bulk of these are genuinely
**interactive TUI-only flows** (`input()`-driven rollback / confirm prompts
in `/agent`, `/undo`) that cannot run under `ServerCommandContext` anyway, so
they are *not* a cross-client bug. The remainder must be audited
case-by-case: only the ones on a cross-client command path (reachable via
`POST /command/{name}` and emitting information not already in the returned
result) need routing through `content`/`message`/side-effects. Bulk
conversion is UI-purity refactor, not bug-class.

**Planned:** v1.19.x — audit each site; fix only the cross-client-reachable
ones; leave interactive TUI prompts as-is. Pairs naturally with ADR 0002
(CommandContext) work if the contexts gain a "can prompt interactively" flag.

**Branch when ready:** v1.19.x.

**Trigger to revisit:** a web/VSCode user reports missing output from a
non-coding command, or the v1.19.x command-context work opens the file set.

**Effort:** ~0.5 d audit + targeted fixes (most sites confirmed TUI-only).

---

---

### Item 64 — ⏰ re-probe Perplexity's pro line on the Responses wire BEFORE 2026-09-27 [providers / deadline]

**✅ CLOSED 2026-09-10 — owner's direction, after a fourth probe.**

    perplexity/sonar-pro            ABSENT  (table says REJECTS)  ok
    perplexity/sonar-reasoning-pro  ABSENT  (table says REJECTS)  ok
    sonar-pro                       ABSENT  (table says NATIVE)   probe artifact

Four probes across ten days — 2026-08-31, 09-01, 09-06, 09-10 — returned
byte-identical `400 validation failed: model "..." is not supported` on the
Responses wire. Perplexity never moved the pro line. **No code changed at
any point:** the shipped `PERPLEXITY_DEPRECATIONS` rows migrating every
`sonar-pro` / `sonar-reasoning-pro` operator to `perplexity/sonar` were
correct when written and are correct at close.

The `sonar-pro` DRIFT row is the same probe artifact documented under probe
2 — a chat-completions model asked about the Responses wire — not a defect.

**What closing costs, recorded because the argument was made and overruled.**
The obligation's whole purpose was to catch a change in the window *before*
the 09-27 cutover, and this closes 17 days early with those days
unobserved. On 2026-09-06 I argued against closing on an early probe for
exactly that reason and the owner extended the same reasoning on 09-10 to
close it. That is a legitimate call on a favourable risk shape, not a
disagreement worth relitigating:

- **If Perplexity ships the pro line on Responses before 09-27 and nobody
  notices**, ppxai advises a downgrade that is no longer necessary. Users
  follow migration advice, so they land on the lighter `perplexity/sonar`
  when they could have kept a pro model. **Suboptimal advice, not an
  outage** — nothing breaks, nothing errors, no data is lost.
- **The deprecation rows still do their job at the cutover** regardless of
  this item: an operator on a dying id is still told to move.
- Four consecutive identical measurements over ten days is a strong prior
  that a provider mid-retirement is not about to reverse course.

**If it matters later**, the probe is two minutes and unchanged:

```bash
uv run python scripts/probe-perplexity-capabilities.py --api-path responses \
    --model perplexity/sonar-pro --model perplexity/sonar-reasoning-pro \
    --model sonar-pro
```

`tests/test_dated_obligations.py` keeps its Item 54 entry (Gemini,
2026-10-10), so the file is still a live fence rather than an empty one.


**`/doctor` cannot discharge this item, and it is worth saying why.** `/doctor`
compares an operator's configured ids against the SHIPPED deprecation table
(`audit_config_models` / `classify_model`) and separately asks each provider's
`/models` what it advertises. Both directions assume the table is true. THIS
item is the other direction: it asks whether the table itself still matches
reality, which only a live call on the target wire can answer. The endpoint
listing is not enough — `sonar-pro` is *listed* and still 400s on
`/v1/responses`, the same "listed is not the same as usable" trap recorded
against the NVIDIA deepseek ids in [[Item 38]]. So: `/doctor` validates configs
against the table; this item validates the table against the provider. A green
`/doctor` says nothing about whether probe 3 is still owed.

**Status 2026-09-05 — 22 days out, and a live config was found pointing at
the dying id.** Probes 1 and 2 stand: the pro line still 400s on Responses,
so the shipped `replacement` rows are still correct. What changed is the
evidence that this matters beyond the table — an operator config audited
today had `providers.perplexity.default_model` **and** `coding_model` set to
`sonar-pro`, i.e. an id with no successor on the surviving wire, and
ppxai-sre reported the same id reached through its own
`get_provider_config()["default_model"]` fallback. Run the probe once more
before the date; if it still 400s, nothing to change, and the deprecation
rows do their job at the cutover.

**Filed 2026-08-31.** Deadline-carrying, and the shortest item here that can
still break users.

**Probe 1 of 2 — 2026-08-31: STILL 400.** `perplexity/sonar-pro`,
`perplexity/sonar-reasoning-pro` and bare `sonar-pro` all answer
`400 validation failed: model "..." is not supported` on the Responses wire.
The shipped deprecation rows are correct as written; no change needed.

**✅ PROBE 2 — 2026-09-01: STILL 400. Run early, at the owner's direction.**
All three ids answer `400 validation failed: model "..." is not supported`
on the Responses wire, unchanged from probe 1:

    perplexity/sonar-pro            ABSENT  (table says REJECTS)  ok
    perplexity/sonar-reasoning-pro  ABSENT  (table says REJECTS)  ok
    sonar-pro                       ABSENT  (table says NATIVE)   see below

**So the shipped rows are correct and final.** Perplexity has not moved the
pro line to Responses, `perplexity/sonar` remains the only survivor, and
every `sonar-pro` / `sonar-reasoning-pro` operator is correctly told to
migrate to it — a downgrade, but the only one available.

The `sonar-pro` DRIFT line is a **probe artifact, not a defect**: it has no
`AGENT_FLEET_FACTS` row, so it falls to the global `sonar-pro*` row which
says `wire_protocol: chat_completions` — correct, and exactly why forcing
`--api-path responses` on it reports ABSENT. Bare `sonar-pro` works on
chat-completions and dies with that endpoint on 2026-09-27. Asking a
chat-completions model about the Responses wire is a question with no
bearing on the table.

**✅ PROBE 3 — 2026-09-06: STILL 400.** Run at the owner's direction, 20
days before the obligation's date. All three ids answer
`400 validation failed: model "..." is not supported` on the Responses wire,
byte-identical to probes 1 and 2:

    perplexity/sonar-pro            ABSENT  (table says REJECTS)  ok
    perplexity/sonar-reasoning-pro  ABSENT  (table says REJECTS)  ok
    sonar-pro                       ABSENT  (table says NATIVE)   DRIFT

The `sonar-pro` DRIFT row is the same probe artifact documented under probe
2 — a chat-completions model asked about the Responses wire — not a table
defect. **No code change: the shipped `replacement` rows remain correct.**

**The 2026-09-26 obligation STAYS.** Three probes agree, so the temptation is
to delete the entry and close this item now. That would be wrong, and the
reason is worth stating because it will come up again: probe 3 ran on
**09-06**, and the obligation exists to catch a change **before the 09-27
cutover**. Deleting it now converts a check dated one day before the cutover
into one taken 21 days before it, and hands back the whole window in which
Perplexity could still ship the pro line on Responses. The cost of keeping
it is ~2 minutes on 09-26; the cost of dropping it is shipping a migration
hint that steers every pro operator onto a lighter model they did not need,
which the user WILL follow. Asymmetric, so keep the alarm.

**This item closes on 2026-09-26**, when the last probe runs, or when the
endpoint dies — whichever the owner reaches first.

**✅ 2026-08-31 — the date now ENFORCES ITSELF.** The obligation was recorded
in three places (a code comment, an untracked notes file, this entry) and
none of them fires: all three are read by someone who has already decided to
look. `tests/test_dated_obligations.py` now fails the suite on 2026-09-20 and
prints the probe command plus both branches of what to do with the result.
Verified by moving the date into the past — the failure text carries the full
instruction. That converts "someone must remember" into "the suite will not
go green until this is done", which is the only form of a dated commitment
that survives a busy month.

`PERPLEXITY_DEPRECATIONS` tells every `sonar-pro` / `sonar-reasoning-pro`
operator to migrate to **`perplexity/sonar`** — the *lighter* model — because
that is the only Sonar id measured live on the Responses wire on 2026-08-31.
Both pro ids answered `400 validation failed: model "..." is not supported`
there, in bare and namespaced form (probe + a plain SDK call, no framing).

That hint is correct only while it stays true. If Perplexity ships the pro
line on Responses before the cutover, ppxai will be actively advising a
downgrade nobody needs — a wrong migration hint the user *will* follow.

**Action, ~2 minutes:**

```bash
uv run python scripts/probe-perplexity-capabilities.py --api-path responses   --model "perplexity/sonar-pro" --model "perplexity/sonar-reasoning-pro"   --model "sonar-pro"
```

If any answers, update `replacement` in
[`ppxai/engine/model_deprecations.py`](../../ppxai/engine/model_deprecations.py)
and re-add the entries to `ppxai-config.example.json` (with a pricing row and
the migration fence's `RETIRED` set trimmed to match).

**Why this is an inventory item and not just a code comment.** It was one: a
`Re-probe before the date` line in `model_deprecations.py` and a line in an
untracked audit-notes file. Neither is a commitment anyone will find — the
comment is only read by someone already editing that table, which is the
person who least needs telling. A dated obligation belongs where dated
obligations are tracked.

---

### Item 34 ✅ CLOSED — office-preview deps; the `python-docx` half was obsolete [packaging]

**Heading corrected 2026-09-06.** It described the whole original
problem long after two thirds of it was fixed, and the index row
inherited that — the same heading-vs-body drift that made Items 65, 67
and 54 read as more open than they were. Re-verified today: all five
`build.yml` PyInstaller jobs AND `tests.yml:61` run
`uv sync --frozen --all-extras`. What is actually open is the last
paragraph: `python-docx`.

**Affected:** `.claude/skills/build-install/SKILL.md`, the release CI build
step, `pyproject.toml [data]` extra (`pypdfium2`, `openpyxl`, `python-pptx`;
NB **no `python-docx`** → Word *text* fallback can't extract).

**What's wrong:** the office-preview pipeline needs `pypdfium2` (PDF→PNG) and
`python-pptx`, which live in the `[data]` optional extra. The `/build-install`
skill builds with `uv run --no-sync pyinstaller`, so if the venv lacks
`[data]` the binaries ship **without** office support — LibreOffice is detected
but `render_pptx_slides` returns `[]` ("No slides rendered"). Found live on a
2026-06-14 local build. Also: `python-docx` is absent from `[data]`, and the
frozen binary can't use a `pip install 'ppxai[data]'` hint.

**Release CI verified SAFE (2026-06-14) — NOT a release blocker.**
`.github/workflows/build.yml` runs `uv sync --frozen --all-extras` before
**every** PyInstaller job (ppxai / ppxai-server / ppxaide / ppxai-desktop,
lines 95/155/209/264); the server-job comment documents exactly this trap
("Without `--all-extras`, PyInstaller silently drops … pypdfium2 … python-pptx
… missing PDF rasterization"). So **released binaries bundle the office deps**.
The gap is local-only: the `/build-install` SKILL uses `--no-sync`. (Local
v1.18.8 build re-run WITH `[data]` synced renders previews correctly — verified
HTTP 200 image/png.)

**Release-script test step fixed (2026-06-14):** `scripts/release.py::run_tests`
ran `uv run pytest` (no `--all-extras`), which synced to default deps and
stripped the `[data]` extras → office/upload suites skipped → ~150-short count
written into the README `tests-NNNN` badge (it had regressed to 3844). Now
`uv run --all-extras pytest` so the count matches the all-extras suite (3989).

**Build-install skill fixed (2026-06-14):** `.claude/skills/build-install/SKILL.md`
Step 1 now runs `uv sync --all-extras` before PyInstaller (the per-build
`--no-sync` reuses that env), with a precondition note and a Step-8
office-preview acceptance check (curl `/files/preview` → expect `image/png`).

**CLOSED 2026-09-20 — the remaining half was already solved, differently.**
The open paragraph asked for `python-docx` in `[data]` "so the Word *text*
fallback can extract without LibreOffice". That fallback does not use
`python-docx` and never did: `ppxai/engine/tools/builtin/docx_tools.py`
extracts with stdlib `zipfile` + `xml.etree` — its module docstring says so
in those words — and `server/routes/files.py:868` calls that same
`_extract_docx_text` for the `.docx` text fallback. Verified today: `grep -rn
"import docx"` over `ppxai/` and `tests/` returns **nothing**, and the only
two mentions of the name in the tree are that docstring and a comment about
legacy `.doc`/`.ppt`. Adding the dependency would grow every binary by a
package nothing imports.

Word *raster* preview goes through LibreOffice (`convert_docx_to_pdf`), which
is a host program, not a wheel — so no extra is involved there either.

**Trigger to revisit:** only if a Word feature is added that genuinely needs
`python-docx` (styles, tables-with-formatting, authoring) — text extraction
and raster preview both already work without it.

---

## Closed on `bugfix/v1.19.3` (archived 2026-09-21)

### Item 78 — the test suite leaked empty checkpoint directories into the real `~/.ppxai` → ✅ **CLOSED 2026-09-21**, scope much larger than filed [testing / hermeticity]

**Filed 2026-09-21** as "the test suite leaks empty checkpoint
directories into the real `~/.ppxai`", found while auditing the
`/checkpoint clear` confirmation work. **Closed the same day**, after
the audit that went into fixing it found the filed scope was one of
**eight** things the suite was doing to the developer's real home
directory, not the only one.

#### What was wrong, measured over one clean-tree suite run

A marker-file measurement (files/dirs present in the real `~/.ppxai`
before the run, diffed against after, on a tree with no uncommitted
changes so the count describes code a commit actually contains — see
`docs/lessons/module-level-home-paths-leak-into-user-state.md` for why
that distinction matters) found **214 entries** created or modified in
one full run:

1. **111 empty `sessions/checkpoints/session_<timestamp>/` directories**
   — the filed leak. A cumulative count taken earlier the same day (not
   a single-run delta, the whole accumulated history on this host) had
   put the total at **14,782 entries, 14,780 of them empty** — this
   item's original filing used that cumulative number; the 111-per-run
   figure is what actually landed on the day of the fix.
2. **8 real `sessions/*.json` files**, including a smoke-probe session.
3. **34 `logs/*-debug.log` files** — test output interleaved into the
   developer's own real debug logs.
4. **29 entries under `runs/`**, including 7 agent-run directories with
   real contents.
5. **5 `.preview-cache` PNGs** — real rendered image content, not
   placeholders.
6. **1 staged upload.**
7. **`usage/usage.json` and `usage/usage-events.jsonl` appended to** —
   the `/cost` sink (ADR 0008 / Item 49) was receiving rows from test
   runs, quietly inflating whatever number a developer trusted for
   their own spend.
8. **`session-state.json` (the TUI session-restore pointer) rewritten**
   — the fourth recorded instance of the class in
   `docs/lessons/module-level-home-paths-leak-into-user-state.md`, and
   the most surprising one: an autouse fixture
   (`_isolate_session_state_pointer`, in place since 2026-08-09)
   already existed specifically to stop this file from being
   rewritten. It kept happening anyway, because that fixture patches an
   attribute inside the **pytest process**, and the actual writer this
   time was a **spawned `ppxai-server` subprocess**
   (`tests/test_server_smoke_e2e.py`) with its own real, unpatched
   `HOME`. An in-process attribute patch cannot reach a child
   interpreter — a corollary the lesson file now records.

#### Mechanism (read and verified, not inferred)

- `ppxai/checkpoint.py`, `FileCheckpointBackend.__init__`, used to
  `mkdir(parents=True, exist_ok=True)` its `checkpoint_dir` at
  **construction**. A `FileCheckpointBackend` is built for every
  session whose working directory has no `.git`
  (`CheckpointManager._initialize_backend`) — ordinary session
  creation, not a checkpoint operation — so every such session left an
  empty directory behind forever, whether or not it ever checkpointed.
- `SESSIONS_DIR` (`ppxai/config/loader.py`) and its sibling
  home-derived constants (`SESSION_STATE_FILE`, `_PREVIEW_CACHE_ROOT`,
  `HINT_TEMPLATES_FILE`, `_DEFAULT_STAGING_DIR`, `PREVIEW_LOGS_DIR`, the
  logger's `~/.ppxai/logs`) are resolved from `Path.home()` at **import
  time**, and several call-time `Path.home()` sites exist too
  (`SessionManager.__init__`'s defaults, `usage.py`, `usage_events.py`,
  `server/routes/static.py`, `engine/bootstrap.py`). Two existing
  autouse fixtures redirected two of these by name
  (`USER_CONFIG_FILE`, `SESSION_STATE_FILE`); nothing redirected the
  rest, and a by-name constant list can never see a call-time
  `Path.home()` site or a spawned subprocess's own environment.

#### Fix — both halves, not one

**Fix 1 (suite-side, the actual root fix).** `tests/conftest.py`'s
`pytest_configure` now points `HOME` (and `USERPROFILE` for Windows) at
a fresh `mkdtemp` throwaway directory, asserted to run **before** any
`ppxai` module has been imported — the one moment at which redirecting
`HOME` actually works, since every module-level `Path.home()` constant
resolves into the throwaway home from then on, and a spawned
subprocess inherits the redirected environment too (closing the
`session-state.json` gap the in-process guard could not). Belt-and-
braces: a mechanical sweep (`rebind_home_derived_paths()`) corrects
anything that could not have been caught by the ordering guard, and a
fence in `tests/test_home_hermeticity.py` asserts it has **nothing** to
rebind (an empty exemption list, not a growing allowlist). The real
`.env` is deliberately **not** copied into the throwaway home — it is
already loaded into `os.environ` before the redirect runs, and an
on-disk copy would be a second, plaintext copy of the developer's
provider keys sitting in a temp directory that can survive a crash or
`PPXAI_TEST_KEEP_HOME=1`. `<throwaway>/.ppxai/web` is a **symlink** to
the real installed web UI (read-only use, so the one deliberate thread
back to the real home — without it, three `tests/test_schema_endpoint.py`
tests would silently turn into skips). `PPXAI_TEST_KEEP_HOME=1` keeps
the throwaway home after the run for inspection.

**Fix 2 (production, user-visible in a small way).**
`FileCheckpointBackend` no longer `mkdir`s at construction — the
directory now appears on the first real snapshot, via
`create_checkpoint()`'s own `mkdir`. `list_checkpoints()` and
`cleanup_old_checkpoints()` both tolerate the directory's absence,
treating "no directory" the same as "empty directory". A real session
that never checkpoints anything no longer leaves an empty
`~/.ppxai/sessions/checkpoints/<session>/` behind — in production, not
just under test. Test: `tests/test_checkpoint.py::TestTheDirectoryIsCreatedLazily`.

Both fixes were built and are complements, not alternatives: Fix 1
stops the SUITE from touching the real home at all; Fix 2 stops the
underlying PRODUCTION behaviour from leaking a directory even for a
real user who never checkpoints. The filed item's own "Fix options"
list (autouse conftest redirect / lazy mkdir / guard test) proposed
these as three alternatives to choose between; the closure took two of
the three as complements rather than picking one.

#### Verification

`tests/test_home_hermeticity.py`: an ordering guard (no `ppxai` module
imported before the redirect), a positive control (nothing had to be
rebound after the fact), a structural sweep over every known
home-derived module attribute with an **empty** exemption list (a row
here is a hard claim the path is read-only in every reachable code
path — the same kind of claim that looked true for the checkpoint
directory until someone read the constructor) plus a stale-row check,
a by-name importer check (`ppxai.checkpoint.SESSIONS_DIR` specifically,
since it is bound on the importing module, not just the defining one),
and a behavioural test that drives a real `TestClient` session and
asserts its checkpoint backend is aimed at the throwaway home by NAME-
SET DIFFERENCE (not a count, which a coincidental match could satisfy).
**Mutation-verified**: reverting the `HOME` redirect fails the
structural test (naming `ppxai.checkpoint.SESSIONS_DIR` and its
siblings) and the behavioural test (naming the real directory the
backend was aimed at).

Measured after the fix, same marker-file method, one full clean-tree
run: **0** entries touched in the real `~/.ppxai`.

#### Residue cleanup — owner-run, 2026-09-22

**Done on the owner's host, at the owner's instruction.** `~/.ppxai` is
the owner's live data directory, so deleting from it was never a side
effect of this item's test-hermeticity work; it happened a day later,
asked for explicitly. On that host the directory went from **15,020
entries to 1** (a `.DS_Store`): 15,017 empty `session_*` directories in
the first pass, then `test-session` and `test-session-cleanup-test` —
11 MB across ~2,900 files, and provably test residue rather than user
data, since `tests/test_checkpoint.py` uses those exact ids and one held
snapshots stamped `cp-20260101-120004`. `~/.ppxai/sessions/*.json`
(1,005 real session files), `.env`, `ppxai-config.json` and the
installed `web/` were untouched and verified afterwards. Separately, 33
of 34 `~/.ppxai/web.backup.*` directories (263 MB, back to May) were
removed, keeping the newest as the rollback for the current install.
`~/.ppxai` went from 446 MB to 172 MB.

**On any other host these are still not done.** Commands, recorded here
for whoever decides to run them:

```bash
# Dry run — count what WOULD be removed
find ~/.ppxai/sessions/checkpoints -maxdepth 1 -type d -name 'session_*' -empty -print | wc -l

# Actually remove them
find ~/.ppxai/sessions/checkpoints -maxdepth 1 -type d -name 'session_*' -empty -delete
```

The `-empty` predicate cannot touch a non-empty entry, so it leaves
`test-session` and `test-session-cleanup-test` behind; those need the
explicit `rm -rf` above only once their contents have been eyeballed and
confirmed as test residue. The `~/.ppxai/web.backup.*` directories (one
per `/build-install` run) are unrelated install-tool output and are
untouched by anything in this item; they accumulate without bound, one
per install, which is worth knowing before a disk fills up.

**Verified macOS only.** The `USERPROFILE`/`HOMEDRIVE`/`HOMEPATH`
handling in `_redirect_home_to_tmp()` is unverified on Windows and
Linux.

#### A latent bug spotted along the way, filed separately

While reading `ppxai/checkpoint.py` and `ppxai/engine/client.py` for
this item, `EngineClient`'s Agent Mode notification was found reading
`getattr(self._checkpoint_manager, "checkpoint_dir", None)` — but
`CheckpointManager` has no `checkpoint_dir` attribute (only its
`.backend` does), so the `getattr` always returns `None` and the
literal fallback path is always shown. Harmless today (the literal is
correct), silently wrong if it and the real path ever diverge. Filed
as **Item 79** rather than folded into this item's fix, since it is
unrelated to test hermeticity.

---

## Closed on `bugfix/v1.19.3` (archived 2026-09-23)

### Item 82 — a `/task` run's `events.jsonl` never records a degraded turn → ✅ **CLOSED 2026-09-23** (narrow option) [engine / agent-platform]

**Filed 2026-09-23.** Found while adding the `ToolGuardReason`
degradation marker (`f7724d52`); pre-existing, not caused by it.

**What's wrong.** `ppxai/engine/task_runner.py`'s engine-event loop
persists exactly four event types to the run registry, and therefore to
`events.jsonl` — verified at `f7724d52`:

| Line | Persisted |
|---|---|
| `task_runner.py:397` | `EventType.TOOL_CALL` |
| `task_runner.py:430` | `EventType.ERROR` **and** `EventType.PROVIDER_THROTTLED` |
| `task_runner.py:442` | `EventType.STREAM_END`, only when `event.data is not None` |

`EventType.INFO` and the `AGENT_RUN_COMPLETE` / `AGENT_RUN_ERROR` pair
are not among them. So the whole tool-guard degradation surface added in
`f7724d52` — the three `metadata["reason"]` events AND the turn-level
`degraded` / `degradation_reasons` rollup — reaches an in-process
embedder and an SSE consumer, but **never appears in a `/task` run's
audit file**. An auditor reading `events.jsonl` sees a turn that looks
complete.

That four-type list is the correction worth recording: `f7724d52`'s own
commit message says three, having missed `PROVIDER_THROTTLED` sharing a
branch with `ERROR`. The ppxai-sre consumer session caught it while
verifying the marker, and the list is exactly what someone will later
check an audit consumer against.

**Second, smaller hole, same area.** One interrupt path in
`chat_with_tools` returns without emitting either terminal event, so the
"exactly one `AGENT_RUN_COMPLETE`/`AGENT_RUN_ERROR` on every exit"
contract stated in `docs/architecture.md` §"Agent Heartbeat Primitives"
is not quite true. Consequence for any consumer of the new marker:
`degraded` is authoritative only when a terminal event actually
arrived — its ABSENCE means unknown, not clean. The consumer session has
adopted that reading on their side.

**Blast radius.** No data loss and no wrong answers; an audit trail that
under-reports. It matters only to whoever reads `events.jsonl` to decide
whether a run was complete — today that is the `/task` family and any
external consumer of `/v1/agent/*`. ppxai-sre has said they will read
degradation from the live stream instead until this is decided.

**Why it is not simply fixed.** Widening the event-type filter is one
line, but deciding what belongs in an audit log is not: `INFO` carries
every informational message the engine emits, so forwarding it wholesale
would change the file's volume and character. The narrow option is to
persist only events carrying a `ToolGuardReason` plus the terminal pair.
That is a design decision for the owner, not a cleanup.

**Trigger to revisit.** A consumer asks why a `/task` run's audit file
disagrees with what they saw live; or the terminal pair is needed in
`events.jsonl` for anything else.

**Effort.** ~1h for the narrow option plus a fence that the persisted
event-type set matches what the audit contract promises; longer if the
answer is "restructure what events.jsonl carries".

#### Resolution (2026-09-23, `59702221`)

Narrow option, owner's call: persist only events carrying a degradation
reason, plus the terminal pair. Nothing wider — `EventType.INFO` is not
forwarded wholesale.

**Correction to how the item was filed.** It said `task_runner.py`
"persists exactly four event types" — wrong verb. The "four types
persisted" list was built from the loop's branch CONDITIONS
(`if event.type == …`) without reading the branch BODIES, and carried
unchecked through two sessions. Four branches exist; only the
`TOOL_CALL` body calls `emit_event`. `ERROR`/`PROVIDER_THROTTLED` raise
`RuntimeError` (`task_runner.py:532` as of `59702221`) after which the
registry writes its own `agent_run_error`; `STREAM_END` only appends to
`final_text` (`:550`). Every other `emit_event` call in that file is a
registry-authored record (`run_usage`, lifecycle markers), not a
passthrough of an engine event. To audit what a loop persists, read
what each branch DOES, not which branches exist.

**Now persisted, both new record types additive:**

- **`turn_degraded`** (level `warning`, category `tool`) — one per
  event whose `metadata["reason"]` converts to a valid `ToolGuardReason`
  (keyed on the ENUM, not `EventType.INFO` and not a string literal, so
  a stray informational message is never persisted and a future event
  type carrying a reason is covered automatically). Checked BEFORE the
  type dispatch, so it lands even when the carrying event takes the
  raising `ERROR` branch. `data` is the event's own `metadata`, with
  every string value clamped to 200 chars — the same clamp `TOOL_CALL`
  already applies to tool arguments — plus the resolved `reason` value
  appended.
- **`turn_end`** (category `lifecycle`; level `warning` if
  errored/degraded/`max_iterations_reached`, else `info`) — one per
  engine `AGENT_RUN_COMPLETE`/`AGENT_RUN_ERROR`, a separate per-turn
  record rather than folded into the run's own terminal: both JS tails
  (web `AgentRunController._TERMINAL_EVENTS`, VSCode `TERMINAL_EVENTS`)
  stop watching on the exact strings `agent_run_complete`/
  `agent_run_error`, `resume_run` can put several turns in one run's
  file, and a turn and its run can disagree (a zombie exit is an engine
  error while the run still completes). `data` is the engine's own
  terminal `event.data`, clamped, plus one added field —
  `engine_event` (`event.type.value`). `degraded`/`degradation_reasons`
  appear ONLY if the engine itself sent them on that terminal; they are
  never defaulted here (a mutation that wrote a default `false` is
  caught by the fence tests).

**Reading `events.jsonl` per turn, nothing synthesized:** DEGRADED is
any `turn_degraded` record, or a `turn_end` whose `degraded` is `true`;
CLEAN is a `turn_end` whose `degraded` is `false` with no
`turn_degraded`; UNKNOWN is no `turn_end` at all. Files written before
`59702221` read as UNKNOWN — correct, since they predate both record
types.

**Fenced** by `tests/test_task_run_degradation_audit.py` — 13 tests
collected (11 `def test_` functions; `test_every_member_is_recognised`
is parametrized over the 3 `ToolGuardReason` members) — all through the
real registry, runner and filesystem store, reading the `events.jsonl`
file itself. A fence ties the persisted reasons, the rolled-up reasons
and the enum together in both directions.

**The no-terminal hole this item also recorded is NOT closed by this
commit.** Three `chat_with_tools` exits (the tool-interrupt `return`,
plus two provider-error fallbacks) emit no terminal event at all, and
on the paths that do yield one, the engine yields `ERROR` immediately
before `AGENT_RUN_ERROR` — the runner raises on the `ERROR` and never
reads the `AGENT_RUN_ERROR` that follows. The owner chose to fix it
rather than file it.

**Fixed the same day** in the follow-up commit "fix(engine): every
tool-loop exit ends with a run terminal". Each of the three exits now
yields `AGENT_RUN_ERROR` (reason `provider_error` /
`provider_throttled` / `interrupted`, with the degradation rollup).
The runner no longer raises on `ERROR`: it remembers the message, keeps
consuming only `AGENT_RUN_ERROR`/`AGENT_RUN_COMPLETE`/`INFO`/
`STREAM_END` so the terminal lands as `turn_end`, stops at the first
other event (no tool runs after an `ERROR`), and raises the identical
message after the loop, including when the stream ends with no
terminal at all. An AST fence in
`tests/test_agent_run_terminal_contract.py` holds every `return` in
`chat_with_tools` to a preceding run terminal. After the fix, a turn
with no `turn_end` means the engine or runner raised an exception; no
designed exit leaves one out. The same commit added `filesystem` to
`agent_runs.CATEGORIES` (`path_denied` used it undeclared) and taught
the web and VSCode task views to render `turn_degraded`/`turn_end`.

---

## Closed on `bugfix/v1.19.3` (archived 2026-09-26)

### Item 81 — test-ordering pollution: a provider registration leaks across test modules → ✅ **CLOSED 2026-09-26** [tests / providers]

**Filed 2026-09-23.** Found while verifying the v1.19.3 tool-loop guard
work; unrelated to that change — reproduced against the same commit
(`2514ba55`) with no code edits, so it predates this branch's tool-loop
work.

**What's wrong, reproduced directly:**

```
uv run pytest tests/test_custom_endpoint_integration.py tests/test_oneshot_grounding.py -q
```

fails one test:

```
FAILED tests/test_oneshot_grounding.py::TestTypeBasedProviders::test_an_unregistered_provider_resolves_to_openai_compat
AssertionError: assert <class 'ppxai.engine.providers.openai_compat.OpenAICompatibleProvider'> is <class 'ppxai.engine.providers.openai_compat.OpenAICompatibleProvider'>
```

Both sides of the `is` comparison print the identical class path, which
means two distinct class OBJECTS with the same qualified name are being
compared — the shape of a module re-import or a registry re-populated
with a second copy of the class, not a logic bug in
`provider_class_for`. Run alone, the same test passes:

```
uv run pytest tests/test_oneshot_grounding.py::TestTypeBasedProviders::test_an_unregistered_provider_resolves_to_openai_compat -q
# 1 passed
```

**Blast radius:** test-suite reliability only — this is an ordering
artifact of running `tests/test_custom_endpoint_integration.py` before
`tests/test_oneshot_grounding.py` in the same process (bisected to this
specific pairing per the session that first noticed it; not
independently re-bisected here beyond confirming the two-file
reproduction and the alone-pass). No production code path is affected;
`provider_class_for` behaves correctly in a fresh process.

**Fix:** not diagnosed here — needs tracing which fixture or
module-level state in `test_custom_endpoint_integration.py` registers
or monkeypatches a provider class without tearing it down (a
`get_provider_class` / `provider_class_for` registry entry surviving
across test modules is the leading suspect, given the symptom).

**Trigger to revisit:** next time someone touches provider registration
plumbing (`ppxai/engine/providers/__init__.py`,
`ppxai/engine/facts_resolver.py`) or adds a new cross-file provider
test, since the leak widens the more tests can trip it.

**Effort:** ~30min–1h to trace the leaking fixture; the fix itself is
likely a teardown/reset one-liner once found.

**Resolution (2026-09-26).** Traced in one read: the `custom_engine`
fixture in `tests/test_custom_endpoint_integration.py` deleted every
`ppxai.engine.providers*` entry from `sys.modules` and never restored
them. It ran even when the test then skipped (no custom endpoint
configured), because the purge came before the skip checks. Every
module imported afterwards got fresh copies of the provider classes,
while `ppxai.engine.facts_resolver`, already imported, still held the
originals. That is why `is` failed with identical printed paths. The
purge was obsolete anyway: its comment said `BaseProvider` read
`SSL_VERIFY` at import, but TLS policy is now resolved per client build
through `tls_verify()` (`ppxai/config/tls.py`), so no re-import is
needed. The purge is deleted, and nothing replaces it. Fenced by
`tests/test_no_sys_modules_purge.py`, an AST check that fails any
in-process `del sys.modules[<non-literal>]` or `sys.modules.pop(<non-literal>)`
under `tests/`. It was mutation-verified: restoring the old fixture
fails the fence and names line 86. Named-leaf deletions such as
`ppxai._build_info` and purges inside subprocess script strings are
still allowed.

### Item 80 — a non-repeating multi-tool cycle trips neither tool-loop guard → ✅ **CLOSED 2026-09-26** (outcome + visibility, not detection) [engine / tool-loop]

**Filed 2026-09-23.** Found while verifying the v1.19.3 tool-loop guard
rework (`2514ba55`).

**What's wrong, verified by reading the code:** the rework gave
`ToolManager` two guards — `is_tool_loop_detected`
(`ppxai/engine/tools/manager.py:591`), which counts a tool called with
byte-identical arguments N times anywhere in the turn, and
`is_tool_budget_exceeded` (`manager.py:645`), an argument-independent
per-turn call cap configured only for `web_search` and `fetch_url`
(`Default.TOOL_CALL_BUDGETS`, `ppxai/constants.py:242-245`). A model
that alternates between two (or more) tools — `read_file`,
`list_directory`, `read_file`, `list_directory`, …, each call with
**different** arguments — satisfies neither guard's trigger condition:
guard A never sees the same `(tool, args)` pair twice, and guard B has
no budget configured for either tool (deliberately — see
`manager.py:56-63`, files/directories/shell legitimately repeat many
times in a turn). This is a known, accepted gap, not an oversight: it
is documented in the fixture
`tests/fixtures/tool_loops/call-graph-cycle-alternating-distinct-args.json`,
whose own `description` field states the gap and that fuzzy/semantic
argument matching was explicitly rejected as the fix — it "needs a
tuned per-tool similarity threshold and blocks deliberately different
queries as readily as one rephrased one" (no single threshold
distinguishes "same hunt, reworded" from "genuinely the next
question").

**Blast radius:** a model stuck in this exact cycle shape is bounded
only by the tool-loop's iteration cap (`max_iterations`, raised per
model by `max_tool_iterations` via `facts.max_tool_iterations` near the
top of `chat_with_tools`, `ppxai/engine/chat.py`) and the zombie circuit
breaker
(`tools.agent.zombie_threshold`) — both of which exist for a different
purpose (bounding total turn length / consecutive failures) and neither
of which is tuned to this loop shape specifically. Unlike guard B's
budget trip, there is no escalation path here: nothing forces a
synthesis pass, so a model in this cycle burns iterations until one of
those two unrelated limits trips.

**Fix:** none proposed — the fuzzy-matching alternative was considered
and declined for cause (see above). A future option, not evaluated
here, is a call-graph-shape detector (e.g. flag an A→B→A→B alternation
regardless of arguments) rather than an argument-matching one; this
would need its own false-positive analysis against legitimate
alternating patterns (e.g. read-then-list-then-read-next-file) before
it could ship.

**Trigger to revisit:** a live incident matching this shape (two or
more tools alternating with non-repeating arguments, burning
iterations) — same evidentiary bar the 2026-09-22 `web_search` incident
set for guard B.

**Effort:** unscoped — the fix needs a designed detector, not a small
patch; filing this item is the "accepted, not hidden" record the
2514ba55 commit message promised.

**Resolution (2026-09-26).** The owner chose options B and C from the
plan, plus logging of the pattern that causes the loop. **B:** after
the last tool iteration, `chat_with_tools` runs ONE extra pass with
tools withdrawn (`loop_limit = max_iterations + 1`). It reuses the
`force_synthesis` path that guard B's withdrawal already had, and emits
`ToolGuardReason.ITERATION_CAP` with `max_iterations` and
`call_pattern`. The answer leaves through the normal completion exit,
which still sets `max_iterations_reached: true`, so
`task_runner.turn_end_level` grades it `warning` as before. A turn
already withdrawn by guard B is not relabelled. **C:** one converge
notice at `ceil(0.7 × cap)` for caps of 5 or more: a user message plus
an INFO with `metadata.notice = "iteration_warning"`. It carries no
`reason`, because it refuses nothing and must not mark the turn
degraded. **Logging:** `ToolManager.describe_call_pattern()` classifies
the turn as `repeated_args` / `cycle` / `streak` / `mixed` / `empty`,
finds the tool-name period (1–4) repeating at the end of the
sequence, and counts calls, distinct arguments and failures per tool.
`format_call_pattern()` renders it as one log line. It is logged at
the cap, the notice, both guard trips and the zombie breaker (visible
with `/debug-log on`), and it rides in the cap and notice metadata.
Refusing the shape is still declined. A cycle needs 3 full repeats to
be named, so A,B,A,B,A (the notice point in the fixture) reads as
`mixed`. The fall-through exit after the loop is now reached only when
`max_iterations <= 0`; its test was split to keep that exit covered.

---

## Closed on `feature/v1.19.4` (archived 2026-10-11)

### Item 46 — `/task` `read_file` (and non-`spawn_subagent` tools) are consent-free AND path-unconfined by default [agent platform / security posture]

**2026-10-11 — the POSTURE half is DECIDED and BUILT (owner: confine to
the project).** `enforcement` defaults to `"in_process"`; the seal confines a
run TO its requested workdir (the session's folder when none is given),
falling back to a per-run scratch folder; `BUILTIN_DENY` (credentials)
applies to reads and writes sealed or not (`read_paths.builtin_deny: false`
opts out), and `read_paths.deny` now applies with the seal off. Runs with no
file tool get no policy. **Item 46 is closed** once this ships; move it to
the closed archive at the next sweep.

**2026-10-11 — the UPGRADE-REGRESSION half is CLOSED (owner: refuse to
start).** `config.initialize()` raises `RetiredSecurityKeyError` while the
config still has `tools.agent.sandbox`; every entry point exits with the
message, and `EngineClient()` raises it to embedders
(`ppxai/config/execution.py::RETIRED_SECURITY_KEYS`,
`tests/test_retired_security_key_refusal.py`).

**2026-09-10 — the UPGRADE-REGRESSION half is mitigated; the posture
decision is untouched.** Releasing v1.19.1 turns this from a standing
posture question into an active regression for one specific operator: ADR
0010 moved `tools.agent.sandbox` with no dual-read, so someone who had
configured `enforcement: "in_process"` — a working jail — gets it silently
ignored on upgrade and reverted to `"off"`, which makes the whole
`read_paths.deny` list inert (the seal is gated on
`enforcement == "in_process"` as a unit, `task_runner.py:334`). The operator
careful enough to build a jail is the one the upgrade removes it from.

`/doctor` now reports that row with **what reverting costs** — naming
`~/.ppxai/.env` explicitly — sorts security losses above behaviour changes,
and the release notes carry it as its own upgrade step rather than one line
in a six-key table. Fenced by `tests/test_doctor_stale_key_cost.py`,
including a test pinning that `sandbox` is the only security-class move, so
a second one cannot ride in as an ordinary row.

**This does not answer the item.** The default posture — tool-capable runs
being consent-free and path-unconfined when the tier is enabled — is still
an owner decision, and the three fix directions below still stand. What
changed is that an operator who already made the opposite decision no longer
loses it silently.

**2026-09-05 — this stopped being hypothetical.** An operator config audited
today still had the six ADR 0010 keys at `tools.agent.*`, where they are
silently ignored, so `task_tier_enabled: true` was reading as **disabled** —
the tool-capable tier was unreachable and the posture question was moot in
practice. After migrating those keys the tier is live with
`sandbox.enforcement: "off"`, which is exactly the shape this item
describes: tools that are consent-free and path-unconfined, on a host whose
`~/.ppxai/.env` is readable. The decision is now load-bearing rather than
theoretical. See [[Item 70]] for how the same config-resolution rule bites
from the other side.

**Planned:** `v1.19.x` (posture decision, not a spec violation). Surfaced by
the 2026-07-13 trial observation that the nvidia/deepseek direct run read the
file with **no consent prompt**. Confirmed by source + live config:

- The `/task` interactive consent gate is wired **only** for `spawn_subagent`
  (`agent_v1.py:923–952`, `consent_policy = spawn_consent or "deny"`,
  deny-by-default → parks `waiting{consent}` + card). Proven live: subagent
  run `run_f07d4f8c3209` fired `agent_waiting kind=consent` → `agent_resumed
  approved:true`.
- **`read_file` and every non-spawn tool have no consent tier** — they are
  gated *solely* by the `--tools` allowlist. Granting the tool IS the consent.
- The **T2 filesystem seal** (path jail) is the intended confinement, but it
  is **off by default** (`execution.task.sandbox` — moved from
  `tools.agent.sandbox` in v1.19.1, ADR 0010 — engages only when
  `enforcement == "in_process"`; live config has `sandbox: null`). With it
  off, a `/task … --tools read_file` can silently read **any file the process
  can reach** (e.g. `~/.ppxai/.env`), unconfined and unprompted.

**Why it matters (defense-in-depth).** Combined with Item 43's mis-grounding
class, a `/task` run can silently read arbitrary local files and fold them
into a result with no prompt and no jail. Not a spec violation — the
confinement mechanism exists and ships intentionally-off — but the default
posture is worth an explicit decision.

**Fix direction (posture, not yet decided):** either default the T2 seal on
for tool-capable runs, add a read-consent tier for filesystem tools outside
the workdir, or document the posture prominently so operators opt into the
seal. Owner decision required before code.

### Item 85 — ~296 relative links inside `docs/archive/` don't resolve [docs] — ✅ FIXED 2026-10-11

**Fixed 2026-10-11.** The real count was 357 (same rules as `TestDocLinksResolve`). About 320 now point at moved targets, 29 with deleted targets became plain text, 2 ambiguous ones were resolved from their neighbours (`deploy/docker/Dockerfile`, `deploy/k8s/standalone/ingress.yaml`). `TestDocLinksResolve` now covers `docs/archive/`, with five non-links (examples, code) listed in `ARCHIVE_LINK_EXEMPT`. Move to the closed archive at the next sweep.

**Filed 2026-09-28** (owner decision: record as debt, fix later).

The 2026-09-28 docs audit (wsl2-builder, 144 findings) and win32-ppxai's
repo-wide scan of every git-tracked `*.md` counted 296 unresolved relative
links, about 95% of them inside `docs/archive/` across ~60 files. They were
correct when written: the documents moved into subdirectories of the
archive, or their targets were deleted or renamed. Typical cases are old
release notes pointing at `../CHANGELOG.md` or `docs/...` with the depth
they had before archiving, and links to source files that no longer exist.
The live docs were fixed in `27456f1a`/`6ece7e30`; what remains in live
files is false positives (link syntax inside inline code, template
placeholders in `.claude/commands/docs-consolidate.md`).

**Fix sketch:** a script that, per archived file, re-resolves each link
against the file's current location, rewrites the ones whose target still
exists (at any depth), and turns the rest into plain text marked
"(removed)". Then a `tests/test_docs_consistency.py` check that fails on a
NEW unresolved link in `docs/archive/` (a baseline count, shrink-only),
so the number cannot grow again.

**Why not now:** the archive is historical by design; nobody navigates it
link by link, and no live document depends on it.

### Item 87 — OpenAI says six models shut off 2026-12-11; the deprecations page confirms only two [providers / openai / deprecations] — ✅ CLOSED 2026-11-11

**Filed 2026-11-11** (owner: "record open item"). Source: an OpenAI reminder
email to the owner naming **gpt-5.5, gpt-5.4-mini, gpt-5.4-nano, gpt-5.5-pro,
o3, o3-pro**, access shut off **2026-12-11**. It names no replacements (its
"replacement models here" link was not in the pasted text).

**Checked against [OpenAI's deprecations page](https://developers.openai.com/api/docs/deprecations)
on 2026-11-11:**

| model | email | deprecations page | `engine/model_deprecations.py` today |
|---|---|---|---|
| `o3`, `o3-pro` | 2026-12-11 | 2026-12-11 (announced 2026-06-11) → `gpt-5.6-sol` (o3-pro: `reasoning.mode: pro`) | only the snapshots `o3-2025-04-16` / `o3-pro-2025-06-10`; the bare aliases have no row, so `/doctor` misses them |
| `gpt-5.4-nano` | 2026-12-11 | **2027-04-01** → `gpt-6-luna` | 2027-04-01 |
| `gpt-5.5`, `gpt-5.5-pro`, `gpt-5.4-mini` | 2026-12-11 | **not listed** | no row |

The same 2026-06-11 notice also lists bare `gpt-5`, `gpt-5-mini`, `gpt-5-nano`,
`gpt-5-pro`; the table has only their snapshots.

**Where the four unconfirmed models are used:** the owner's HOME config
(`providers.openai` `default_model` + `coding_model` and
`execution.default_subagent.model` are `gpt-5.4-mini`; `gpt-5.5`/`gpt-5.5-pro`
listed); the repo `ppxai-config.json` and `ppxai-config.example.json`
(gpt-5.5, gpt-5.5-pro, gpt-5.4-mini, gpt-5.4-nano); AGENTS.md hint blocks
`gpt-5.5*`, `gpt-5.4-mini*`, `gpt-5.4-nano*`, `o3*`; and the "vision-capable
model (e.g. gpt-5.5 …)" example in `server/routes/chat.py` (×3),
`commands/attach.py`, `engine/file_preprocessing.py`, `web/app.js`.

**Proposed, awaiting the owner:**
1. Page-confirmed now: add bare `o3`, `o3-pro`, `gpt-5`, `gpt-5-mini`,
   `gpt-5-nano`, `gpt-5-pro` rows (2026-12-11, the page's replacements).
2. On the email's word: rows for gpt-5.5 / gpt-5.5-pro (→ `gpt-6-sol`) and
   gpt-5.4-mini (→ `gpt-6-luna`), gpt-5.4-nano moved to 2026-12-11; mark the
   shipped configs `__comment_RETIRES`; swap the vision-error example.
   Replacements are a guess following the 2026-10-01 pattern unless the
   email's link says otherwise.
3. HOME config: `gpt-5.4-mini` → `gpt-6-luna` (backup first).

**Trigger to revisit:** owner decision, the deprecations page listing the four,
or **2026-12-11** at the latest (after that a HOME default of `gpt-5.4-mini`
fails every OpenAI call and every default sub-agent). Effort: 1 ~20 min;
2 + 3 ~1 h.


**Closed 2026-11-11:** OpenAI sent a correction the same day: the body of the first email listed the wrong models; the subject was right. The six models are gpt-5, gpt-5-mini, gpt-5-nano, gpt-5-pro, o3, o3-pro, exactly the deprecations page's 2026-12-11 entry. Step 1 above was done (6 bare alias rows); steps 2 and 3 are moot.

---

## Closed on `fix/office-previews` (archived 2026-12-26)

### Item 90 — rendering an office preview blocks the whole server [server / performance]  ✅ RESOLVED

> **Resolution (2026-12-26):** both preview routes render in a thread.
> Conversions run one at a time in a private LibreOffice profile
> (`run_conversion` in `ppxai/common/libreoffice.py`), because two at once
> lost one output with exit code 0. On a live server `/health` answered in
> 2–6 ms during a 3.3 s render. A text file named `.pptx` or `.docx` is
> refused with 400. Tests: `tests/test_office_previews.py`.

**Found:** 2026-12-26 by the tai session, on v1.19.7; the render code is the
same in v1.19.6. `preview_file_by_path` (`ppxai/server/routes/files.py`) is
`async def` but runs LibreOffice synchronously, so every other request
waits. In its test a chat sent during a render started 10.8 s later.

**Likely fix:** run the render in a thread, and check that two renders at
once do not disturb each other.

**Also seen:** a text file renamed to `.pptx` is previewed as a page of its
text instead of being refused, because LibreOffice opens it. Minor.

**Planned:** a release after v1.19.7.
**Trigger to revisit:** a report of the server hanging during a preview.
**Effort:** ~1–2 h with tests.

## Closed on `fix/small-fixes-after-1.19.8` (archived 2026-12-27)

### Item 77 — dead client code left after the ADR 0007 step-5 VSCode migration [commands / vscode / rich]  ✅ RESOLVED

**Closed 2026-12-27:** the eight methods are deleted from `httpClient.ts`.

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
