# Plan — Claude ⇄ ppxai skill interop (claude2ppxai, ppxai2claude)

**Date:** 2026-12-28
**Status:** Phase 0 ✅ done 2026-12-28: the owner took all six proposals,
recorded in [ADR 0022](decisions/0022-skills-follow-the-agent-skills-standard.md)
(Proposed until the Phase 4 trial). Phases 1–4 not started; nothing built.
**Revised 2026-12-28:** `allowed-tools` now means what it means in Claude,
per [ADR 0023](decisions/0023-task-tools-pre-approve-not-restrict.md), and
Q4 changed with it. Phase 1 needs ADR 0023's chokepoint change first.
**Background:** [research/2026-12-28-claude-skills-vs-ppxai-skills.md](research/2026-12-28-claude-skills-vs-ppxai-skills.md)
(side-by-side of the two formats). Builds on `/task` T3 (spec files) and T4
(skills) in [plan-task-command-sequencing.md](plan-task-command-sequencing.md).

Each phase is a gate: it lands with its tests, the owner tries it, and the
next phase starts on instruction.

---

## Goal

One skill folder that works unchanged in ppxai `/task`, Claude Code,
claude.ai and the Claude API, plus two converters that bring existing skills
into that form and say plainly what did not carry over:

- **claude2ppxai**: a Claude skill becomes a ppxai skill (adds a reviewed
  tool grant, egress list and budget).
- **ppxai2claude**: a ppxai skill becomes a Claude skill (adds the `name`
  and `description` Claude needs, and links its files so Claude reads them).

## Not in this plan

- **Running scripts.** Converters keep `scripts/` and report it. Running it
  in `/task` needs the container tier (T9).
- **The model choosing skills in ppxai chat** (Claude's discovery by
  description). Without it, an imported Claude skill still has to be started
  by name. That is its own plan.
- **Installing into `skills_dir`.** That folder belongs to the operator;
  converters write only under the working directory.
- **Fetching skills from the internet** or from a marketplace.

---

## Facts the design rests on (checked 2026-12-28)

**Claude side** ([Agent Skills overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview),
[Claude Code skills](https://code.claude.com/docs/en/skills),
[Agent Skills specification](https://agentskills.io/specification)):

- The open standard allows six front-matter keys: `name`, `description`,
  `license`, `compatibility`, `metadata`, `allowed-tools`. Outside Claude
  Code (claude.ai upload, Skills API) **any other key is a hard error**
  ("Unexpected key(s) in SKILL.md frontmatter"). Claude Code ignores unknown
  keys and adds its own (`when_to_use`, `disable-model-invocation`,
  `user-invocable`, `model`, `effort`, `context`, `agent`, `hooks`, `paths`,
  `disallowed-tools`, `arguments`, `argument-hint`, `shell`, `background`).
- `name`: 1–64 characters, `a-z`, `0-9` and hyphens, no hyphen at either
  end, no `--`, **must match the folder name**, and must not contain the
  reserved words `anthropic` or `claude`.
- `description`: 1–1,024 characters, saying what the skill does and when to
  use it. `compatibility`: 1–500 characters, for environment needs.
- `metadata`: **a map from string keys to string values**. Nested maps and
  lists are not allowed.
- `allowed-tools`: a space-separated string, marked experimental. It
  **pre-approves** tools ("unlisted tools still need permission"); it does
  not restrict the skill to them.
- Folder layout: `SKILL.md`, optional `scripts/`, `references/`, `assets/`.
  Keep `SKILL.md` under 500 lines and its body under about 5,000 tokens.
  Claude reads other files only when `SKILL.md` links to them.
- Runtime: the Claude API has no network and no package installs; Claude
  Code has full network; claude.ai depends on the admin's settings.

**ppxai side** (master `afd777a2`):

- `SKILL.md` is a T3 spec: `_SPEC_FIELDS` in `ppxai/engine/agent_spec.py`
  (`task`, `system`, `tools`, `provider`, `model`, `budget`, `network`,
  `read_paths`, `enrichment`). Unknown keys are ignored. The body becomes
  the run's system prompt.
- The whole skill folder is added to the run's read scope
  (`ppxai/engine/agent_skill.py`), so `references/` and `assets/` are
  readable with `read_file`.
- A non-empty `scripts/` is refused unless `allow_skill_scripts` is on, and
  that setting only acknowledges that scripts stay inert
  (`load_skills()` in `ppxai/engine/task_authorizer.py`). A shell tool can
  never be in a `/task` grant.
- The grant is exclusive and enforced; egress is denied by default, and each
  `network` entry is a bare host or `{host, paths}` (host may be
  `*.suffix`), all under the deployment's egress ceiling.
- Skill names: any name that is safe as a path (`reject_unsafe_name`),
  resolved under `execution.task.sandbox.skills_dir`. Claude's name rules
  are stricter, so they constrain only the ppxai2claude direction.

---

## Design: one portable SKILL.md

The front matter holds only the six standard keys, so the file loads
everywhere Claude does. ppxai's run fields go in `metadata` under `ppxai-`
keys, as strings. The body stays the body: Claude's instructions and ppxai's
system prompt are the same text.

```markdown
---
name: fill-word-template
description: Fill a Word template from a JSON record. Use when the user asks to produce a letter or form from a .dotx template.
compatibility: Needs Python 3 with python-docx.
metadata:
  ppxai-format: "1"
  ppxai-tools: read_file list_directory search_files write_file
  ppxai-network: pypi.org files.pythonhosted.org
  ppxai-budget: iterations=20 time_s=600
---

# Fill a Word template
...
```

| ppxai field | `metadata` key | String form |
|---|---|---|
| `tools` | `ppxai-tools` | tool names, space-separated |
| `network` | `ppxai-network` | one entry per line: `host` or `host /path /path`; a single line may list bare hosts space-separated |
| `budget` | `ppxai-budget` | `iterations=N time_s=N tokens=N`, any subset |
| `provider`, `model` | `ppxai-provider`, `ppxai-model` | as is |
| `enrichment` | `ppxai-enrichment` | `true` or `false` |
| `read_paths` | `ppxai-read-allow`, `ppxai-read-deny` | one path per line |
| `task` | `ppxai-task` | as is (the run's default task) |
| `system` | (the body) | unchanged |
| (version) | `ppxai-format` | `"1"` |

**Why `metadata` and not the alternatives.** Top-level ppxai keys are a hard
error on claude.ai and the API. A sidecar file (say `ppxai.yaml`) works, but
two files drift apart and one gets lost when a skill is zipped by hand.
`metadata` keeps one file valid in all four places; its string-only rule is
why every value above has a string form.

**ppxai keeps reading today's top-level fields.** T3 spec files that are not
skills use them, and existing skills keep working.

### How ppxai reads a portable skill (Phase 1)

- `name` and `description` become `AgentSpec` fields (shown by `/skill ls`
  and in run metadata). A `name` that differs from the folder name is a
  warning, not an error, so existing skills still load.
- `metadata` keys starting with `ppxai-` fill the spec fields; other
  `metadata` keys are kept but ignored.
- **A field set both at top level and in `metadata` with different values
  refuses the skill** (400 naming the field). The same value in both is
  fine.
- `allowed-tools` and `disallowed-tools` are read as in Claude (ADR 0023):
  tools that run without asking, and tools that are never available. Names
  may be ppxai's or Claude Code's (the table below). `Bash` entries are
  dropped with a warning, and unknown names are warned about.
- `when_to_use` and other Claude Code-only keys are ignored with a warning.
- A body over about 5,000 tokens (estimated) gets a warning: ppxai sends the
  whole body as the system prompt of every run, where Claude loads it only
  when the skill triggers.

---

## Converter: claude2ppxai

**Input:** a Claude skill folder, in the portable or the Claude Code
dialect.

1. **Check the input.** Front matter parses; `name` and `description` meet
   the standard; `SKILL.md` is at most 256 KiB (`MAX_SPEC_BYTES`); the
   folder is under a size cap; no symlink, absolute path or `..` leads out
   of it. A failure stops the conversion with the reason.
2. **Keep everything Claude needs as is:** body, files, the six standard
   keys.
3. **Propose the ppxai fields.** Nothing is widened without an explicit
   flag:
   - Tools: `allowed-tools` is kept as it is, since ppxai reads it the
     same way (ADR 0023). No `ppxai-tools` is written, so tools outside the
     list ask before first use. `--restrict` writes `ppxai-tools` from the
     mapped `allowed-tools` for an exclusive list. A `Bash` entry is
     reported as blocked, since a shell is never available.
   - `ppxai-network`: hosts found in the body, references and scripts are
     listed in the report as suggestions, and written only with
     `--accept-network`.
   - `ppxai-budget`: not written unless `--budget` is given, so the server
     default applies.
   - Claude Code's `model` is dropped (a Claude model id means nothing to a
     ppxai provider) and reported.
4. **Claude Code-only keys** (`when_to_use`, `hooks`, `paths`, …) would make
   the file a hard error on claude.ai. By default they move into `metadata`
   as `claude-code-<key>` strings (maps such as `hooks` as JSON), so
   ppxai2claude can restore them. `--keep-claude-code-keys` leaves them at
   top level, and the file then works only in Claude Code and ppxai.
5. **Scripts** are copied and reported: "`/task` will refuse this skill
   unless `allow_skill_scripts` is on, and even then the scripts never run."
6. **Report** (printed and written as `<out>/<name>.conversion.json`, outside
   the skill folder so it never lands in a run's read scope): what was
   mapped, defaulted, dropped and blocked, and what needs review; hosts and
   shell commands found in the body or scripts; the body's estimated token
   count.

**Output:** a new folder under `--out` (default
`./converted-skills/<name>/`). It is still a valid Claude skill.

## Converter: ppxai2claude

**Input:** a ppxai skill folder with top-level fields, or a bare T3 spec
`.md` file.

1. **Name.** The folder name is made valid for Claude: lowercased, other
   characters turned into hyphens, `--` collapsed, at most 64 characters,
   no reserved word. The output folder takes that name; a change is
   reported.
2. **Description.** Taken from `description` if present. Otherwise a draft
   is made from the first paragraph of the body or of `task`, cut to 1,024
   characters, and flagged **needs review**: a ppxai skill never had to say
   when to use it. `--description` overrides it.
3. **ppxai fields** move into `metadata` (`ppxai-*`) without loss.
4. **Body.** Kept, plus up to three sections Claude needs:
   - `## Reference files`: links to each file in `references/` and
     `assets/` that the body doesn't already link, since Claude reads only
     linked files.
   - `## Scripts`: the files in `scripts/`, noting that ppxai never ran them
     and they are untested under Claude.
   - `## Limits`: the tools, hosts and budget as plain instructions
     (`--no-limits-section` leaves it out). Claude does not enforce them, so
     prose is the only way to carry them. The report says enforcement was
     lost.
5. **`allowed-tools`** carries ppxai's allowed list, in Claude Code names
   where one exists, since both now mean pre-approval (ADR 0023). An
   exclusive `tools` list has no Claude equivalent: it goes into `metadata`
   as `ppxai-tools` and into the `## Limits` prose. `--target claude-code`
   restores any `claude-code-*` keys from `metadata`.
6. **`compatibility`** says which network hosts the skill needs, if any
   (maximum 500 characters). The report notes that on the Claude API a
   skill has no network.
7. **Check the output** against the standard with the converter's own
   checker. `skills-ref validate` is run as well if it happens to be
   installed, but it is not a dependency.

## Tool names

| Claude Code | ppxai | Note |
|---|---|---|
| `Read` | `read_file` | |
| `Grep` | `search_files` | |
| `Glob` | `list_directory` | approximate: no glob patterns |
| `Edit` | `apply_patch`, `replace_block` | |
| `Write` | `write_file` | |
| `WebFetch` | `fetch_url` | |
| `WebSearch` | `web_search` | |
| `Bash`, `Bash(…)` | `execute_shell_command` | never grantable in `/task`: blocked, reported |
| `Skill`, `AskUserQuestion`, `Agent`, `NotebookEdit`, `PowerShell`, MCP tools | none | dropped, reported |
| none | `insert_text`, `delete_lines`, `get_weather`, `get_datetime`, `calculator`, `read_preview_log`, office tools | described in the `## Limits` prose only |

The Claude Code docs give no complete tool list, so this table is a starting
point. Phase 2 pins it in a test, and an unknown name is always reported,
never guessed.

## Round-trip guarantees (tested in Phase 2)

- **ppxai → Claude → ppxai** gives the same `AgentSpec` (all nine fields).
- **Claude → ppxai → Claude** gives the same body and files byte for byte,
  and the same front matter as a parsed mapping (key order may change).
  With `--target claude-code`, Claude Code-only keys come back too.
- **A portable skill is a fixed point:** converting it either way changes
  nothing; only the report is produced.

## Where the code lives

- **Library:** `ppxai/engine/skill_interop.py`. Pure functions: parse, check,
  convert and emit, returning the files and a report. No network, no
  execution, no imports from `ppxai.commands` (the existing engine fence).
- **Phase 1 reader change:** `ppxai/engine/agent_spec.py` (new fields,
  `metadata` parsing, the conflict rule). `agent_skill.py` needs no change.
- **Surface (Q3):** proposed is a `/skill` command with `ls` (skills in
  `skills_dir`, with name and description), `check <path>` (is it portable,
  and what would each side make of it), `import <path>` (claude2ppxai) and
  `export <name|path>` (ppxai2claude). It is declared once in `CommandSpec`
  (ADR 0007), so web and VSCode get it from the roster; the terminal apps
  are being retired (ADR 0021). It reads and writes only under the working
  directory.

## Security

- **An imported skill is untrusted content.** The converter reads text and
  copies files; it runs nothing, never adds a shell, never pre-approves a
  tool the source didn't, and adds hosts only with an explicit flag. Its
  output is a proposal for an operator to review and install.
- **Paths:** symlinks, absolute paths and `..` are refused, sizes are capped,
  and a zip-slip check comes with zip input if that is ever added.
- **`skills_dir` stays operator-owned.** A skill can't exceed the operator's
  ceiling, but it sets a run's defaults, so installing one is a deliberate
  act, not a side effect of `/skill import`.
- **Prompt injection:** the description and body pass through unchanged and
  are never interpreted. The report lists the URLs and shell commands found
  in them for a human to read.

---

## Phase 0 — Decisions (no code)

| # | Question | Decided 2026-12-28 (owner, as proposed) |
|---|---|---|
| Q1 | Where ppxai fields travel in a portable skill | ✅ `metadata` `ppxai-*` strings (above), not top-level keys or a sidecar |
| Q2 | A field in both places with different values | ✅ Refuse the skill and name the field |
| Q3 | Surface | ✅ `/skill ls·check·import·export` in all clients; no separate script |
| Q4 | Default grant for an imported skill | ✅ Read-only: `read_file list_directory search_files`. **Revised 2026-12-28 (ADR 0023):** the skill keeps its `allowed-tools`; other tools ask; `--restrict` makes the list exclusive |
| Q5 | Claude Code-only keys on import | ✅ Move into `metadata` as `claude-code-*`, restorable on export |
| Q6 | Record | ✅ [ADR 0022](decisions/0022-skills-follow-the-agent-skills-standard.md) "Skills follow the Agent Skills standard", Proposed until Phase 4 |

**Exit:** ADR 0022 written with the answers, still Proposed. **Phase 0 is
complete.**

## Phase 1 — ppxai reads the portable form (size S)

- `agent_spec.py`: `name` and `description` fields; `ppxai-*` metadata
  parsing; the conflict rule; warnings for a name/folder mismatch, ignored
  Claude Code keys and a large body.
- **Tests:**
  - A portable skill and its top-level twin load into the same `AgentSpec`.
  - A conflict is refused.
  - A Claude skill with no `ppxai-*` keys runs: its `allowed-tools` (in
    Claude Code names) pre-approve the mapped ppxai tools, and other tools
    ask (ADR 0023).
  - `Bash` in `allowed-tools` never makes a shell available.
  - The six standard keys never reach the spec as run fields.
  - Each rule is mutation-checked.
- **Docs:** the skills section of the `/task` docs; a CHANGELOG entry.

**Exit:** the owner runs a portable skill through `/task` on a test
deployment.

## Phase 2 — Converter library, both directions (size M)

- `skill_interop.py`: checker, both converters, the report type, the
  tool-name table.
- **Tests:**
  - Hand-written fixtures: a Claude skill in each dialect, a ppxai skill with
    top-level fields, a portable skill, one with `scripts/` and one with
    `references/` and `assets/`.
  - The three round-trip guarantees.
  - Refusals: bad names, a description too long, unknown keys, a symlink
    out, an oversize file.
  - The tool table pinned.
  - Nothing in the library opens a socket or a subprocess.
- No user surface yet.

**Exit:** the round-trip tests pass, and the owner reads three sample
reports.

## Phase 3 — `/skill` command (size S–M)

- A `CommandSpec` with the four verbs; the web and VSCode results come from
  the roster; the parity fence holds.
- **Tests:** each verb through the `/command` envelope; output stays inside
  the working directory; `ls` with no `skills_dir` says how to enable it.
- CHANGELOG entry.

**Exit:** the owner imports and exports a skill from the web app.

## Phase 4 — Owner trial

- Import a sample of real Claude skills (for example from a
  citizen-development kit) and run one through `/task`.
- Export a ppxai skill and load it in Claude Code and on claude.ai. The
  claude.ai upload is the strict check, because unknown keys fail there.
- Results recorded here.

**Exit:** owner sign-off; ADR 0022 Accepted.

---

## Follow-ups (separate plans)

- **The model chooses skills in chat:** list each skill's name and
  description in the system prompt, and let the model read the body on
  demand. This is what would make imported Claude skills behave in ppxai as
  they do in Claude.
- **Scripts:** the container tier (T9), or a decision to let chat run a
  skill's scripts under the existing shell consent.
- **Zip input** (the form claude.ai downloads use), with a zip-slip check.
