# ADR 0022: Skills follow the Agent Skills standard

- **Status:** Proposed 2026-12-28. The owner decided all six Phase 0
  questions the same day, each as proposed in the plan. Accepted after the
  Phase 4 owner trial. **Revised 2026-12-28:** points 2 and 4 follow
  [ADR 0023](0023-task-tools-pre-approve-not-restrict.md), so ppxai reads
  `allowed-tools` as Claude does (pre-approval) instead of ignoring it, and
  an imported skill is no longer limited to read-only tools.
- **Deciders:** owner
- **Target:** not set. Phases 1–3 only add things, so they can ship in any
  release.
- **Plan:** [`../plan-skill-interop.md`](../plan-skill-interop.md)
- **Background:** [`../research/2026-12-28-claude-skills-vs-ppxai-skills.md`](../research/2026-12-28-claude-skills-vs-ppxai-skills.md)
- **Related:** ADR 0023 (`/task` tools are pre-approved, not restricted),
  ADR 0003 (agent platform; T9 container tier deferred),
  ADR 0007 (commands are declared once in `CommandSpec`), ADR 0011 (the
  `/task` family), ADR 0021 (the terminal apps are retired in v1.20.0),
  `docs/plan-task-command-sequencing.md` T3 (spec files) and T4 (skills).

## Context

ppxai's `/task` skills (T4) and Claude's Agent Skills are both a folder
with a `SKILL.md`, and share little else.

- **A ppxai skill** is a T3 spec file: front-matter fields `task`, `system`,
  `tools`, `provider`, `model`, `budget`, `network`, `read_paths` and
  `enrichment` (`_SPEC_FIELDS` in `ppxai/engine/agent_spec.py`). The body
  becomes the run's system prompt. A person or API caller starts it by
  name. The tool grant is enforced, egress is denied by default, and
  `scripts/` never runs.
- **A Claude skill** has `name` and `description` and is found by the model
  from its description. Its body and files load only when needed, and its
  scripts run with bash.

Facts checked 2026-12-28 against Anthropic's Agent Skills overview, the
Claude Code skills page and the Agent Skills specification at agentskills.io:

- The open standard allows six front-matter keys: `name`, `description`,
  `license`, `compatibility`, `metadata`, `allowed-tools`. On claude.ai and
  the Claude API **any other key is a hard error**. Claude Code ignores
  unknown keys and adds keys of its own.
- `metadata` is **a map from string keys to string values**.
- `name` must match the folder name: 1–64 characters, `a-z`, `0-9` and
  hyphens, and no reserved word (`anthropic`, `claude`).
- `allowed-tools` is experimental, and it **pre-approves** tools rather than
  restricting the skill to them.

A ppxai skill today is therefore refused by claude.ai and the API, because
its keys are unknown there. A Claude skill loaded by ppxai keeps its body,
but loses its `name` and `description` and gets no tool grant. Users want
to move skills both ways, for example a citizen-development kit written for
Claude, or a ppxai skill shared with Claude users.

## Decision

1. **One portable format.** A ppxai skill's front matter uses only the six
   standard keys. ppxai's run fields go in `metadata` under keys starting
   with `ppxai-`, as strings:

   | ppxai field | `metadata` key | String form |
   |---|---|---|
   | `tools` | `ppxai-tools` | tool names, space-separated |
   | `network` | `ppxai-network` | one entry per line: `host` or `host /path /path`; a single line may list bare hosts space-separated |
   | `budget` | `ppxai-budget` | `iterations=N time_s=N tokens=N`, any subset |
   | `provider`, `model` | `ppxai-provider`, `ppxai-model` | as is |
   | `enrichment` | `ppxai-enrichment` | `true` or `false` |
   | `read_paths` | `ppxai-read-allow`, `ppxai-read-deny` | one path per line |
   | `task` | `ppxai-task` | as is |
   | `system` | (the body) | unchanged |
   | (version) | `ppxai-format` | `"1"` |

   The same file then loads in ppxai `/task`, Claude Code, claude.ai and the
   Claude API.

2. **How ppxai reads it.**
   - `name` and `description` become spec fields.
   - `ppxai-*` metadata fills the run fields, and other metadata is ignored.
   - **Today's top-level fields keep working.** A field set both at top
     level and in `metadata` with different values **refuses the skill**
     (400 naming the field); the same value in both is fine.
   - `allowed-tools` and `disallowed-tools` mean what they mean in Claude:
     tools that run without asking, and tools that are never available
     (ADR 0023). They may name ppxai tools or Claude Code tools (mapped,
     `Read` → `read_file` and so on). `ppxai-tools` stays the exclusive
     list.
   - Warnings, not errors:
     - a `name` that differs from the folder name;
     - ignored Claude Code-only keys;
     - a body over about 5,000 tokens, because ppxai sends the whole body
       with every run.

3. **Two converters, in one pure library:** `ppxai/engine/skill_interop.py`,
   with no network, no subprocess and no imports from `ppxai.commands`.
   - **claude2ppxai** keeps everything Claude needs and adds the `ppxai-*`
     fields.
   - **ppxai2claude** makes the name valid for Claude and drafts a
     `description` flagged for review. It moves the run fields into
     `metadata`, links `references/` and `assets/` from the body, and states
     the tools, hosts and budget as plain instructions, since Claude does
     not enforce them.
   - Both report what was mapped, defaulted, dropped or blocked.
   - Round trips lose nothing, and a portable skill converts to itself.
   - The surface is a **`/skill` command** with `ls`, `check`, `import` and
     `export`, declared once in `CommandSpec`. There is no separate script.

4. **Importing never widens anything on its own.**
   - An imported skill keeps its `allowed-tools`, so it pre-approves in
     ppxai exactly what it pre-approves in Claude, and any other tool asks
     before its first use (ADR 0023). No exclusive `ppxai-tools` list is
     written unless `--restrict` is given.
   - A shell is never granted; `Bash` entries are reported as blocked.
   - Hosts found in a skill are suggestions, written only with
     `--accept-network`.
   - Converters write only under the working directory. Installing into
     `execution.task.sandbox.skills_dir` stays an operator's act.

5. **Claude Code-only keys** (`when_to_use`, `hooks`, `paths`, `model` and
   the rest) move on import into `metadata` as `claude-code-<key>` strings,
   with maps as JSON. That keeps the file valid on claude.ai. Export with
   `--target claude-code` restores them. `--keep-claude-code-keys` leaves
   them at top level for a file meant only for Claude Code and ppxai.

6. **This record** holds the decisions. It is Accepted after the owner's
   trial (plan Phase 4).

## Consequences

- One skill folder works in four places, and moving it either way is
  lossless.
- No new trust is added:
  - The grant, egress list and budget are still enforced by `/task` under
    the operator's ceiling.
  - An imported skill pre-approves only what its `allowed-tools` lists;
    anything else waits for a human (ADR 0023).
  - `skills_dir` stays the operator's.
- **Costs:**
  - Lists and budgets are encoded as strings, because `metadata` takes
    nothing else. The parser has to handle that encoding exactly, and a
    mistake in it is a silent mistake in a grant. It is tested in both
    directions and refused when malformed.
  - There are two ways to write a field (top level and `metadata`); the
    conflict rule keeps them from disagreeing.
  - The tool-name mapping between Claude Code and ppxai is approximate in
    places: `Glob` becomes `list_directory`. An unknown name is reported,
    never guessed.
- **What this does not change:**
  - An imported Claude skill is still started by name. ppxai's chat does not
    choose skills from their descriptions; that is a separate plan.
  - Its scripts still never run in `/task`; they wait for T9.
  - ppxai still sends the whole body with every run, where Claude loads it
    only when needed.

## Implementation

See the [plan](../plan-skill-interop.md):

- **Phase 0:** decisions. ✅ Done 2026-12-28 (this record).
- **Phase 1:** ppxai reads the portable form (`agent_spec.py`).
- **Phase 2:** the converter library, with round-trip tests.
- **Phase 3:** the `/skill` command.
- **Phase 4:** the owner's trial: a real Claude skill through `/task`, and an
  exported ppxai skill on claude.ai, where unknown keys fail.

## Alternatives considered

- **ppxai keys at top level next to Claude's**, one dual file. It works in
  Claude Code and ppxai, but claude.ai and the API reject it.
- **A sidecar file** (`ppxai.yaml`) for ppxai's fields. It is valid
  everywhere, but two files drift, and the sidecar is lost when someone
  zips only `SKILL.md`.
- **A nested `ppxai:` map in `metadata`.** It is the cleanest shape, but the
  standard allows string values only.
- **Using `allowed-tools` as the ppxai grant.** It reads the field backwards:
  Claude pre-approves the listed tools and still allows others with
  permission, while a ppxai `tools` list allows only the listed ones.
  ADR 0023 instead gives ppxai Claude's meaning.
- **Import only.** It is simpler, but it leaves ppxai skills unusable by
  Claude users.
- **Copying Claude's model-chosen skills into chat now.** That is a larger
  change to the chat tier, and it doesn't need this format decision to wait.
  It is a follow-up plan.

## Future / proper solution

- **Choosing skills in chat:** each skill's `name` and `description` go in
  the system prompt, and the model reads the body when it needs it. That is
  what would make imported Claude skills behave in ppxai as they do in
  Claude.
- **Running scripts** in the container tier (T9).
- **If the standard gains a vendor-extension mechanism** or nested
  `metadata`, move ppxai's fields there and keep reading the string form.

## Triggers to revisit

- The Agent Skills specification changes `metadata` (nested values) or adds
  extension keys.
- claude.ai or the Claude API stops rejecting unknown front-matter keys.
- `allowed-tools` leaves experimental status, or gains restricting meaning.
- T9 lands, so scripts could run.
- ppxai's chat starts choosing skills by description.
- Users report string-encoding mistakes in `ppxai-*` values.
