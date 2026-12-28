# Claude Agent Skills vs ppxai `/task` skills — reference notes

**Date:** 2026-12-28
**Status:** Reference (session research; nothing built, no ADR)
**Related:** [../plan-skill-interop.md](../plan-skill-interop.md) (the plan for one portable format and the two converters),
[../plan-task-command-sequencing.md](../plan-task-command-sequencing.md) (§T4 skills, §T9 container tier),
[../agent-task-command-design.html](../agent-task-command-design.html)

Both formats are a folder with a `SKILL.md` in it, and that is most of what
they share. Prompted by the question of whether a citizen-development kit of
Claude skills (skills that run Python scripts, build packages, run tests and
fill Word templates) could run on a ppxai deployment.

**In one line:** in Claude a skill is a capability the model discovers and
uses when it is relevant; in ppxai a skill is a saved configuration for one
`/task` run that a person or API caller starts by name.

## Source basis

- Anthropic: [Agent Skills overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
  (front-matter rules, the three loading levels, runtime limits per surface),
  read 2026-12-28.
- ppxai, read at master `e4ded32d`:
  - `ppxai/engine/agent_skill.py`: `SKILL_MANIFEST`, `REFERENCES_DIR`,
    `SCRIPTS_DIR`, `load_skill()`.
  - `ppxai/engine/agent_spec.py`: `_SPEC_FIELDS`, the front-matter parser.
  - `ppxai/server/routes/agent_v1.py`: the `skills` request field, the
    union of grants and read roots, and the shell-tool rejection.
  - `ppxai/config/execution.py`: `execution.task.sandbox.skills_dir` and
    `allow_skill_scripts`.

## Side by side

| | Claude skill | ppxai skill |
|---|---|---|
| **What it is** | Instructions and resources that Claude uses when relevant | A `/task` spec file (T3) with a folder around it (T4) |
| **Who picks it** | The model, by matching the request against each skill's `description`. Claude Code can also run one by name (`/skill-name`) | A person or API caller, by name: `/task "…" --skill <name>`, or `skills: [...]` on `POST /v1/agent/task`. The model never picks one, and ordinary chat does not use skills at all |
| **Front matter** | Required: `name` (up to 64 characters of lowercase letters, digits and hyphens; no reserved words) and `description` (up to 1,024 characters, saying what the skill does and when to use it) | No `name` or `description`: the folder name is the name. Fields: `task`, `system`, `tools`, `provider`, `model`, `budget`, `network`, `read_paths`, `enrichment`. Unknown keys are ignored, so a Claude skill's `name` and `description` are dropped without a word |
| **Body** | Loaded into context only when the skill triggers | Becomes the run's whole system prompt when the run starts (unless the front matter sets `system:`) |
| **Other files** | Any files (extra guides, templates, data). Claude reads them only when it needs them, so unused files cost no tokens | The skill folder, `references/` included, is added to what the run may read. The agent opens files with `read_file`; nothing else becomes readable |
| **Scripts** | Central: Claude runs them with bash, and only their output enters context | `scripts/` never runs. A skill with a non-empty `scripts/` is refused unless `allow_skill_scripts` is on, and even then a `/task` grant can't hold a shell tool until the container tier (T9) exists |
| **Tools** | Whatever the environment provides (bash, file access, code execution) | The skill declares the tool grant, and the grant is enforced: the model sees only those tools. Several skills union their grants, under the operator's ceiling |
| **Network** | Per surface: none on the API, full in Claude Code, set by the admin on claude.ai | Denied by default. The skill lists allowed hosts in `network`, within the deployment's egress ceiling |
| **Model** | The conversation's Claude model | Can pin `provider` and `model` for the run |
| **Limits** | None in the format | `budget`: iterations, time and tokens per run |
| **Where they live** | `~/.claude/skills/` or `.claude/skills/` (Claude Code), a zip upload (claude.ai), the Skills API (`/v1/skills`) | One folder the operator configures (`execution.task.sandbox.skills_dir`), referred to by name only, never by path |
| **How many** | Many can be installed; each costs about 100 tokens until it triggers | Listed per run (`--skill a --skill b`); their grants and readable folders combine |

## Why they differ

Who is trusted. Claude's design trusts the model to find a skill and to run
its code in a computer it already has. ppxai's design treats a skill as
something an operator approves: the tools, network access and limits are
fixed before the run starts, and code does not run until there is a real
container to isolate it (the in-process tier's boundary is the tool
chokepoint, which a shell would escape).

## What this means for running Claude skills on ppxai

A Claude skill does not work as a ppxai skill without changes:

1. **Nothing discovers it.** ppxai ignores `name` and `description`, and
   skills are never offered to the model in chat.
2. **No progressive disclosure.** A run gets the whole body as its system
   prompt at the start, not only what it needs.
3. **Scripts block it.** A skill that runs Python is refused outright.

What works today without code changes is a workaround, not skill support:
in ordinary chat with tools on, point the agent at the `SKILL.md` and let it
run the scripts through the shell tool, with the user approving each
command. Untested for a full kit.

## What would close the gap (options only, nothing decided)

- **Read Claude front matter.** Accept `name` and `description` in
  `SKILL.md` (ignored today) and keep ppxai's own fields alongside them.
- **Model-chosen skills in chat.** List each skill's name and description in
  the system prompt and let the model read a skill's body on demand: Claude's
  level 1 and 2. That is a chat-tier feature, separate from `/task`.
- **Scripts.** Running them needs the container tier (T9), or a deliberate
  decision to allow them in chat under the existing shell consent.
- **A converter.** A tool that turns a Claude skill into a ppxai spec
  (tool grant, egress list, budget) and reports what it could not map.
