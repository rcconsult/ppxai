# ADR 0023: `/task` tools are pre-approved, not restricted

- **Status:** Accepted 2026-12-28 (owner). Not implemented. Proposed and
  accepted the same day, after the owner answered O1–O5, all as proposed
  (see "Decided by the owner").
- **Deciders:** owner
- **Target:** not set.
- **Amends:** ADR 0022 (Proposed): its points 2 and 4 about `allowed-tools`
  and an imported skill's tools are revised to match this record.
- **Related:** ADR 0003 (agent platform: AC-1 grant chokepoint, AC-2 no
  shell), ADR 0009 (task profiles), ADR 0010 (`execution.task.*`), ADR 0011
  (`/task`), `docs/plan-task-command-sequencing.md` T5 (`waiting{consent}`
  and `POST …/respond`), [`../plan-skill-interop.md`](../plan-skill-interop.md).

## Context

**Today a `/task` run's tool list is a restriction.**

- A run may use only the tools it was granted. The model is shown only those
  tools (`ScopedToolManager.list_tools()` and `get_tools_openai_format()` in
  `ppxai/engine/agent_scoped_tools.py`), and any other call is refused at
  the chokepoint (`execute_tool`).
- **The grant can't be empty.** A bare `/task "…"` is refused with 422
  unless a spec, skill, profile or an operator-enabled
  `execution.task.default_grant` supplies tools
  (`AgentTaskRequest` in `ppxai/server/routes/agent_v1.py`).
- **A sub-agent's tools must be listed too.** `spawn_subagent` requires a
  non-empty `tools` list that is a subset of the parent's
  (`ppxai/engine/tools/agent_spawn.py`). Spawning asks for consent unless
  `execution.task.consent.spawn_consent` is `auto`.
- A shell is never in a `/task` grant (AC-2), and egress is denied unless
  allowed (per-run `network`, capped by `execution.egress_ceiling`). There
  is no operator list of which tools a `/task` run may use; any registered
  non-shell tool can be granted.

The owner finds listing tools for every run and every sub-agent
impractical, and wants ppxai to read `allowed-tools` the way Claude does.

**Claude Code's model** (checked 2026-12-28 on code.claude.com,
"Permissions" and "Subagents"):

- Read-only tools need no approval: "Read-only | File reads, Grep | No,
  within the working directory and additional directories". File edits and
  Bash need approval.
- Rules are "evaluated in order: deny, then ask, then allow. The first match
  in that order determines the outcome". So a deny rule always wins.
- A file-edit approval lasts "Until session end". A Bash approval can be
  saved "Permanently per repository and command".
- A subagent's `tools` field "Inherits every tool available to subagents if
  omitted". `disallowedTools` is a list of "Tools to deny, removed from
  inherited or specified list". Subagents inherit the parent conversation's
  permission rules.
- A skill's `allowed-tools` pre-approves the listed tools; unlisted tools
  still work after the user approves them.

## Decision

1. **Three lists per run.**

   | List | Meaning | Request field | `/task` flag | `SKILL.md` |
   |---|---|---|---|---|
   | allowed | run **without asking** | `allowed_tools` | `--allow a,b` | `allowed-tools` (space-separated) |
   | disallowed | **never available** | `disallowed_tools` | `--disallow a,b` | `disallowed-tools` |
   | tools (today's grant) | **only these**, no asking | `tools` | `--tools a,b` | `tools` or `metadata` `ppxai-tools` (ADR 0022) |

   Profiles (`execution.profiles`) and `execution.task.default_grant` can
   carry all three.

2. **What a run may use.**
   - **With `tools`:** exactly those tools, none of them asks. This is
     today's behaviour, unchanged. Every existing spec, skill, profile,
     default grant and API caller keeps working as it does now.
   - **Without `tools`:** every tool in the new operator ceiling
     `execution.task.tool_ceiling`, minus the disallowed list. The ceiling
     defaults to every registered non-shell tool, and can only narrow.
   - In both cases: a shell is never available (AC-2), the disallowed list
     wins over every other list (Claude's deny-first order), and egress rules
     are unchanged.
   - **A bare `/task "…"` is no longer refused.** It gets the ceiling, with
     the read-only tools (point 3) running freely and the rest asking.
   - The model is shown every tool the run may use, not only the allowed
     ones. The chokepoint stays the one place that enforces both refusing and
     asking.

3. **Read-only tools never ask:** `read_file`, `list_directory`,
   `search_files` (within the run's read scope), `get_datetime` and
   `calculator`. They read nothing outside the run's scope and reach no
   network. Tools that reach the network (`fetch_url`, `web_search`,
   `get_weather`) are not in this set. The set is pinned in a test.

4. **Asking.**
   - The first call to a tool that may be used but is neither allowed nor
     read-only parks the run in `waiting{consent}`. This is the T5 mechanism
     spawns use today (`AgentRunRegistry.park_run`, `POST …/respond` with
     `approved`, `/task respond`).
   - The consent card names the tool and summarises the call's arguments.
   - **An approval lasts for the rest of the run, for that tool,** as a
     Claude Code file-edit approval lasts until the session ends. Approvals
     are never saved across runs; a profile is the way to keep them.
   - A denial gives the model a "not approved" tool result, and the run goes
     on. An unanswered park is a denial when `consent_ttl_s` expires
     (default 300 s).

5. **Sub-agents inherit.**
   - `spawn_subagent`'s `tools` becomes optional. Left out, the child gets
     the parent's usable tools, its allowed and disallowed lists, and its
     approvals so far. Given, it narrows the child, still within the parent.
   - The child can never pre-approve a tool the parent has neither allowed
     nor had approved.
   - These stay unchanged: a depth of one, one child at a time, child egress
     within the parent's.
   - A child's ask parks the child run, answered on the child's run id
     (`/task ls` shows it waiting). The parent stays blocked until the child
     finishes.
   - Spawning asks unless `spawn_subagent` is in the allowed list or
     `spawn_consent` is `auto`.

6. **Runs with nobody to answer.** A new setting,
   `execution.task.consent.unlisted_tools`:
   - `ask` (the default): park as in point 4. An unanswered park becomes a
     denial at the timeout.
   - `deny`: answer "not approved" at once, with no park.

   An API caller that sends `tools` never reaches this.

7. **Skills.**
   - ppxai reads `allowed-tools` and `disallowed-tools` from `SKILL.md`, in
     ppxai names or Claude Code names through ADR 0022's mapping table
     (`Read` → `read_file`, and so on).
   - `Bash` and `Bash(…)` entries are dropped with a warning, since a shell
     is never available. Unknown names are warned about, never guessed.
   - So **a Claude skill runs in ppxai without conversion,** with the same
     pre-approvals it has in Claude. Its scripts still never run (T9).
   - `ppxai-tools` stays the way to make a skill exclusive.

## Consequences

- **The pain goes away.** A bare `/task`, a Claude skill and a sub-agent all
  work without a tool list, and asking replaces the up-front list as the
  guard.
- **Security:**
  - The same chokepoint enforces everything, and a shell is never
    available.
  - Egress, read scope and the workdir are unchanged.
  - What changes is that a tool outside any list can now be used, **after a
    human approves it**, or never if `unlisted_tools` is `deny`. The
    operator's ceiling and the disallowed list bound what can be asked for
    at all.
- **More tools are shown to the model.** That makes the prompt larger,
  especially with prompt-based tool calling, and a small model may reach
  for the wrong tool more often. A run can still pass `tools` to keep the
  list short.
- **Interactive runs will park more often.** The web app and VS Code already
  render `waiting{consent}` cards (T5). The card needs the tool name and an
  argument summary, which spawn cards don't have today.
- **An unattended run without `tools` stalls for up to `consent_ttl_s` per
  new tool,** unless the operator sets `unlisted_tools: deny` or the run
  pre-approves what it needs.
- **`/v1/agent/task` changes behaviour for a request with no tools:** 422
  today, a run tomorrow. `/v1/agent/*` is not a sealed surface (only
  `/v1/oneshot` is), and the run-session fields fenced for tai are
  untouched.
- The Rich TUI still can't launch `/task` (`_NEEDS_LOOP`); the terminal apps
  are removed in v1.20.0 (ADR 0021) and gain nothing here.

## Implementation (proposed order)

1. **Model and config:**
   - Add `allowed_tools` and `disallowed_tools` to `AgentSpec`, the request,
     profiles and `default_grant`.
   - Add `execution.task.tool_ceiling` and
     `execution.task.consent.unlisted_tools`.
   - Drop the 422 for a request with no tools.
2. **The chokepoint:** `ScopedToolManager` gets a usable set (shown to the
   model) and an allowed set (no asking). A call outside the usable set is
   refused as today; a call that is usable but not yet approved parks
   through `park_run`.
   - **Tests:** refusal, asking, approval for the rest of the run, denial,
     timeout, the read-only set, disallowed winning over allowed, shell
     never available. Each is mutation-checked.
3. **Sub-agents:** optional `tools`, inheritance of lists and approvals, the
   child's park.
4. **Consent cards:** tool name and argument summary in the web app and
   VS Code.
5. **Skills:** read `allowed-tools` and `disallowed-tools` with the name
   mapping (this becomes Phase 1 of the skill-interop plan).
6. **Docs and CHANGELOG.**

## Alternatives considered

- **Only let sub-agents inherit,** keeping tool lists exclusive. That fixes
  the sub-agent half and nothing else: a bare `/task` stays refused, and
  `allowed-tools` keeps meaning the opposite in ppxai.
- **Ask on every call** instead of once per run. Safer in theory, but a run
  that edits ten files would park ten times; Claude Code also remembers a
  file-edit approval for the session.
- **Save approvals across runs,** as Claude Code can for Bash commands. It
  would spread one approval to runs the human never saw. Profiles are the
  deliberate, reviewable way to keep a set of tools.
- **Treat `allowed-tools` as the whole tool list** (the exclusive meaning).
  That is ADR 0022's first draft. It is predictable, but it is what the
  owner finds impractical, and a Claude skill would behave differently in
  ppxai.
- **Copy Claude Code's permission rules wholesale** (argument patterns such
  as `Bash(git push *)`, ask rules, permission modes). There is no shell to
  pattern-match, and three lists cover the tools ppxai has. Revisit if
  argument-level rules are ever needed.

## Decided by the owner (2026-12-28)

| # | Question | Answer (all as proposed) |
|---|---|---|
| O1 | Which tools never ask | ✅ `read_file`, `list_directory`, `search_files`, `get_datetime`, `calculator` |
| O2 | How long an approval lasts | ✅ The rest of the run, for that tool |
| O3 | Where a sub-agent's ask is answered | ✅ On the child's own run id; the parent waits |
| O4 | `/task` flag names | ✅ `--allow` and `--disallow`, next to `--tools` |
| O5 | Default `execution.task.tool_ceiling` | ✅ Every registered non-shell tool |

## Triggers to revisit

- Unattended runs often stall on asks; consider `deny` as the default.
- Models choose wrong tools noticeably more often once all usable tools are
  shown.
- Argument-level rules are needed, for example a `write_file` limited to
  one folder.
- T9 lands and a shell becomes possible in a container.
- Claude changes what `allowed-tools` means, or it leaves experimental
  status.
