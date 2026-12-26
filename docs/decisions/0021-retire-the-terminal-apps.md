# ADR 0021: Retire the terminal apps

- **Status:** Accepted 2026-12-27 (owner). Not implemented yet.
- **Deciders:** owner (owns both ppxai and tai)
- **Target:** v1.20.0. Both apps stay in every v1.19.x release.
- **Related:** ADR 0001 (`/keys`), ADR 0002 (three command contexts),
  ADR 0007 (command registry and client ids), ADR 0011 and
  `docs/plan-task-command-sequencing.md` T8b (`/task` inside the terminal
  apps), ADR 0015 (the last client-facing removal, done without a
  deprecation window), ADR 0020 (its point 5 describes the terminal apps).

## Context

ppxai has two chat apps that run inside a terminal: `ppxai` (Rich) and
`ppxaide` (Textual). Since then the owner has built tai. Its `tai-gui` has
terminals and a chat that talks to ppxai's engine through
`ppxai-server --owned` (ADR 0017), next to the web app, the desktop launcher
and the VS Code extension.

**What the terminal apps cost** (counted 2026-12-27 at `876daf7e`):

| Part | Lines |
|---|---|
| `ppxai/tui/` (Textual) | 10,391 |
| `ppxai/rich/` | 2,438 |
| `ppxai/rendering/` (both renderers) | 1,735 |
| `ppxai/commands/handler.py` (Rich only) | 699 |
| **Total**, of 92,407 in `ppxai/` | **15,263** |

- 52 test files refer to them.
- They are two of the four programs built for each platform.
- They run the engine in-process, while every other client uses the server. So
  commands need three context adapters, two renderers and two sets of prompts,
  and `/task` needed a port of its own (T8b).
- Debt Item 93 shows how little they are exercised: `/theme <name>` reports
  success in both and changes nothing.

**What they still do that nothing else does:** a chat in a plain terminal,
with no desktop. That covers SSH sessions, tmux and containers. `tai-gui`
needs a desktop with OpenGL 3.2.

## Decision

1. **Both terminal apps are removed in v1.20.0**, in one release: the
   programs, their code, tests, build jobs and documentation.
2. **They are frozen from now on.** In v1.19.x they get fixes only for data
   loss, security problems and crashes. New commands and features need not
   work in them. Item 93 shrinks to its VS Code part.
3. **Chat without a desktop is given up as a ppxai feature.** The replacement
   for a remote machine is a server there and a browser here: the SSH launcher
   (ADR 0013).
4. **These stay unchanged:** `ppxai-server`, `ppxai-desktop`, the web app, the
   VS Code extension, the `/v1` API and the in-process `EngineClient` that
   ppxai-sre uses.
5. **User data stays.** Sessions, checkpoints, usage and configuration keep
   their format and place. Conversations started in a terminal app open in the
   other clients.

## Consequences

**Better**

- About 15,000 lines and two programs per platform fewer to build, test,
  scan for licences and ship.
- One way to run a command: over the server. ADR 0002's three patterns become
  one.
- `textual`, `textual-image`, the `tree-sitter` packages and `prompt-toolkit`
  can go. Only the terminal apps, and two prompts in `commands/agent.py`, use them.
  `textual-image` is LGPL.

**Worse**

- Breaking for everyone who uses `ppxai` or `ppxaide`. Each had 15 to 25
  downloads per release from v1.19.4 to v1.19.6. That counts people and
  automation alike.
- No chat over plain SSH, in tmux or in a container without a browser.
- On Apple Silicon Macs tai has no build yet, so users there have the web app,
  the desktop launcher and VS Code.
- An upgrade does not delete the old programs. An old `ppxai` left in place
  would go on writing the same session files as a newer server.

## Implementation

Each step ends with the full suite passing. Steps 1 to 3 change nothing a user
sees, so they can land before the removal.

1. **Separate the shared code.** These shared modules import from the terminal
   apps today:
   - `commands/system.py`: `rich.themes`, `tui.terminal`, `tui.keys`
   - `commands/agent.py`: `rich.ui.console`, `prompt_toolkit`
   - `commands/coding.py`: `rich.ui.console`, `rich.utils.read_file_content`
   - `data/__init__.py`: `renderers_tui`

   Move what the server needs, such as `read_file_content`. Drop the rest or
   move it into the apps. The proof is a fence: nothing outside `rich/`, `tui/`,
   `rendering/` and `commands/handler.py` imports them.
2. **Sort the 52 test files.** Some test only the apps and go with them. Others
   test shared behaviour through an app, for example completion, sessions,
   context injection and the command parity fence. Rewrite those against the
   server or the engine **before** removing anything, and list each file with
   its fate in the pull request. A test that goes must not have been the only
   cover for code that stays.
3. **Check what the other clients lack.** Compare the commands and features of
   the apps with the web app, and bring any gap to the owner. Known:
   `/keys` and `/theme emoji` have no meaning elsewhere.
4. **Remove the code:** `ppxai/rich/`, `ppxai/tui/`, `ppxai/rendering/`,
   `commands/handler.py`, `data/renderers_tui.py`, `RichCommandContext`, the
   `ppxai` and `ppxaide` entries in `[project.scripts]`, `ppxai.spec`,
   `ppxaide.spec` and the dependencies above. Remove `rich` too if nothing is
   left that uses it.
5. **Narrow the client ids.** `KNOWN_CLIENTS` becomes `web` and `vscode`. tai
   identifies itself as `web`, so it is not affected. Remove `/quit` and what
   else is gated to `rich` and `textual`. Correct the AppState documents, which
   speak of four clients.
6. **Configuration.** `tui.debug_log` is also read and written by the server,
   so it keeps working under its name. The other `tui.*` keys are ignored, and
   `/doctor` says so.
7. **Build and install.** Remove the two jobs from `build.yml`, the assets from
   `scripts/release.py` and `scripts/build-intel.sh`, the command-line tools from
   the DMG, and both apps from `install.sh`, `install.ps1`, the Docker files and
   the `build-install` skill. The installers tell the user about an old `ppxai`
   or `ppxaide` they find, and ask before deleting it.
8. **Documentation.** The README's quick start begins with the web app and
   points to tai. Archive `docs/ppxaide-impl.md`. The release notes put the
   removal first, under "Breaking". Mark ADRs 0001, 0002, 0007 and 0020 as
   amended by this one.

**Done when:** a search for `ppxaide`, `ppxai.rich` and `ppxai.tui` finds only
history, all remaining programs build on every platform, tai's contract test and
ppxai-sre's suites pass against the build, and the fence from step 1 is replaced
by one that keeps the packages from coming back.

## Alternatives considered

- **Keep `ppxaide` for terminals without a desktop, remove only the Rich app.**
  It would keep that use, but also most of the cost: Textual is two thirds of
  the code, and the in-process path, its renderer and its command context stay.
- **Turn `ppxaide` into a client of `ppxai-server`.** That ends the in-process
  path, but it is a rewrite of an app the owner no longer needs.
- **Keep both, frozen, for good.** Frozen code still has to build, pass its
  tests and follow every dependency and licence change.
- **Move them to a repository of their own.** Possible later from git history
  if somebody wants to maintain them. Nobody has asked.

## Open for the owner

None of these blocks steps 1 to 3.

1. **Notice before removal.** If another v1.19.x is released, should both apps
   print one line at start that v1.20 removes them? Recommended: yes. Without
   such a release, the v1.20.0 notes are the only notice.
2. **The name `ppxai`.** After the removal no program has it. Recommended: leave
   it unused in v1.20, so that nobody starts something else by habit. Later it
   could open the web app.
3. **Apple Silicon.** Should v1.20.0 wait for a tai build there? Recommended:
   no, because the web app covers it.
