# ppxai Documentation

## Quick Start

**New to ppxai?** Start here:
1. [Bootstrap Context Guide](bootstrap-context-guide.md) - Project-specific instructions via AGENTS.md
2. [File Editing Guide](file-editing-guide.md) - AI-powered file editing with consent
3. [Shell Consent Guide](shell-consent-guide.md) - Secure shell command execution

## Documentation Index

### User Guides

| Document | Description |
|----------|-------------|
| [Bootstrap Context Guide](bootstrap-context-guide.md) | Project-specific instructions via AGENTS.md (v1.14.0+, hierarchical scopes v1.14.2+) |
| [File Editing Guide](file-editing-guide.md) | AI-powered file editing with user consent |
| [Shell Consent Guide](shell-consent-guide.md) | Shell command security with consent system |
| [Shell Wrappers (rtk)](shell-wrappers.md) | Token-saving wrappers for the AI's shell tool (rtk etc.). **Wraps the agent's `execute_shell_command` only — NOT the interactive terminal.** |
| [Context Injection Guide](context-injection.md) | `@file`, `@git`, `@tree`, `@clipboard`, `@url` context providers |
| [Provider Setup Guide](provider-setup.md) | Configure AI providers (OpenAI, Gemini, OpenRouter, local; Perplexity as a search backend) |
| [Autorouter Config](autorouter-config.md) | Automatic model routing for coding tasks |
| [Custom Tool Development](custom-tool-development-guide.md) | Create your own tools for ppxai |
| [Task Agent Guide](task-agent-guide.md) | Background `/task` agent platform: grants, specs, skills, lifecycle (v1.19.0) |
| [Session Agent Guide](session-agent-guide.md) | In-session `/auto` iterative tool execution |
| [Checkpoint Guide](checkpoint-guide.md) | Undo and rollback agent operations |
| [Ollama Limitations](ollama-limitations.md) | Local model constraints and workarounds |
| [Tool Calling](tool-calling.md) | Native vs prompt-based tool calling (v1.15.3+) |
| [Installation Guide](installation.md) | Install ppxai on any platform |
| [Debug Logging](debug-logging.md) | `/debug-log` command, persistence, early-startup diagnostics |

### Technical Reference

| Document | Description |
|----------|-------------|
| [Architecture](architecture.md) | Module hierarchy, import patterns, transactional state |
| [Architecture Decisions](decisions/) | ADRs 0001–0019; see [decisions/README.md](decisions/README.md) |
| [Agent Platform Call Graphs](agent-platform-call-graphs.md) | Per-increment endpoint call graphs for `/v1/agent/*` (ADR 0003 Stage 2) — debugging/refactoring reference |
| [Analysis: streaming and interrupts in `/chat`](analysis-chat-streaming-and-interrupts.md) | Why nothing streams with tools on, and why an early interrupt doesn't stop a run (lock, disconnect, shared flag); options, not decided (2026-11-22, asked by tai) |
| [Remote SSH Hub Call Graphs](remote-ssh-call-graphs.md) | What each path of the opt-in SSH remote hub and SSH Launcher calls, browser to remote shell (ADR 0013, v1.19.4); plan in [plan-ssh-remote-backend.md](plan-ssh-remote-backend.md) |
| [DGX Spark Setup](dgx-spark-setup.md) | vLLM + Ollama on NVIDIA DGX Spark |
| [vLLM Tool Calling](vllm-tool-calling-guide.md) | Hermes vs Harmony, native vs prompt-based |
| [Prompt-Based Tool Calling](prompt-based-tool-calling.md) | Developer guide for non-native tool calling |
| [Release Notes v1.19.4](release-notes-v1.19.4.md) | **Latest release** (2026-10-12) — security patch (`/ws/terminal` gets the same Host, Origin and auth checks as HTTP; `/task` runs confined to their working folder); ADR 0013 opt-in SSH remote hub and SSH Launcher; model-fact and example-config fixes. |
| [Release Notes v1.19.3](release-notes-v1.19.3.md) | (2026-09-28) — ADR 0007 one command registry; **Perplexity removed as a chat provider** (ADR 0015; kept as a web-search/grounding backend, ADR 0014), **Gemini the default provider and `gemini-3.8-flash` its default model**; Sonar Responses-wire fixes; turn-level tool strip in web/VSCode transcripts. |
| [Release Notes v1.19.2](release-notes-v1.19.2.md) | (2026-09-14) — Gemini fleet refresh; Responses-wire tool loops fixed; mid-stream model/provider switch refused (409); Windows `/preview` and usage-log fixes; 15 `parallel_tool_calls` rows corrected. |
| [Release Notes v1.19.1](release-notes-v1.19.1.md) | (2026-09-10) — tool-loop transcript integrity; **ADR 0011** command taxonomy (`/auto` · `/run` · `/task`, breaking renames, no aliases); **ADR 0010** config-shape clean break (`tools.agent.*` → `execution.*`); **ADR 0012** per-model facts; opt-in Anthropic provider (untested against the live API). |
| [Release Notes v1.19.0](release-notes-v1.19.0.md) | (2026-07-12) — agent platform (ADR 0003 Stage 2) durable `/v1/agent/*` run registry with tool-capable sandboxed tier, `/task` command family T1–T8a. |
| [Release Notes v1.18.8](release-notes-v1.18.8.md) | (2026-06-14) |
| [Release Notes v1.18.7](release-notes-v1.18.7.md) | (2026-06-13) — C1 cross-user pod-takeover auth fix + H2 hardening, workspace file upload, office-doc preview, model-catalog refresh. Earlier v1.18.x notes are archived under [archive/release-notes/](archive/release-notes/). |
| [Stabilization v1.18.0](archive/STABILIZATION-v1.18.0.md) | **Landed** — five-phase cleanup pass: `GET /state` reconnect endpoint, AppState `last_message_role`, `format_tokens`/`format_usage_badge` cross-language helpers, `AutosaveFailureGuard`, public-API promotion of 8 helpers, removed `has_vision_model` alias |
| [Release Notes v1.17.7](archive/release-notes/RELEASE-NOTES-v1.17.7.md) | `ppxai-desktop --version` stale-fallback fix |
| [Release Notes v1.17.6](archive/release-notes/RELEASE-NOTES-v1.17.6.md) | R5 first-class `uploaded_file` content type, R19 multimodal rendering gap |
| [Release Notes v1.17.5](archive/release-notes/RELEASE-NOTES-v1.17.5.md) | R8–R18 bugfix batch (alternation, CSV streaming, Gemini null-parts, /attach UX) |
| [Release Notes v1.17.4](archive/release-notes/RELEASE-NOTES-v1.17.4.md) | File upload Phases 0–7, CompletionProvider, schema DTO, EngineClient decomposition |
| [Release Notes v1.17.3](archive/release-notes/RELEASE-NOTES-v1.17.3.md) | CodeMirror modular split, verbose tools toggle, benchmark infra |
| [Release Notes v1.17.2](archive/release-notes/RELEASE-NOTES-v1.17.2.md) | SSE state_sync, thread-safe AppState, iTerm2 images, preview venv detect |
| [Release Notes v1.17.1](archive/release-notes/RELEASE-NOTES-v1.17.1.md) | AppState wiring, EngineClient decomposition, web terminal, preview serve |
| [Release Notes v1.17.0](archive/release-notes/RELEASE-NOTES-v1.17.0.md) | Server/config modularization, K8s POC, key bindings registry, Textual 8.1.1, protocol-based imports |
| [Release Notes v1.16.2](archive/release-notes/RELEASE-NOTES-v1.16.2.md) | RightPanelFrame, file tree sidebar, inline images, web refactor, shell config |
| [Release Notes v1.16.1](archive/release-notes/RELEASE-NOTES-v1.16.1.md) | FileTree widget, CommandFactory server pattern, unified session restore |
| [Release Notes v1.15.6](archive/release-notes/RELEASE-NOTES-v1.15.6.md) | Native OpenAI provider, model profiles, benchmark analysis |
| [Release Notes v1.15.5](archive/release-notes/RELEASE-NOTES-v1.15.5.md) | Multi-line input, Escape key fix, build fix |
| [Release Notes v1.15.4](archive/release-notes/RELEASE-NOTES-v1.15.4.md) | Live preview, SSL fixes, debug logging |
| [Release Plan v1.15.x](archive/RELEASE-PLAN-v1.15.x.md) | Development plan for v1.15.x series (archived) |

### Archived Documentation

Legacy and completed documentation is preserved in `archive/` for historical reference:
- `archive/release-notes/` - Release notes for v1.11.x through v1.18.6
- `archive/benchmarks/` - Model evaluation reports (Gemini, Perplexity, GPT-OSS tuning)
- `archive/design/` - Completed design documents (image handler, side panel, distributed arch)
- `archive/v1.15.1-completed/` - v1.15.1 planning and implementation docs
- `archive/v1.15.2-completed/` - v1.15.2 planning and implementation docs
- `archive/v1.15.3/` - v1.15.3 planning docs
- `archive/v1.15.4/` - v1.15.4 planning docs (preview, SSL bugfix)
- `archive/external-refs/` - External reference material saved for offline use
- `archive/screenshots/` - Screenshots referenced by archived docs
- Top-level files directly under `archive/` (TODO-\*, plan-\*, handoff-\*, DEBT-INVENTORY-\*, etc.) - completed per-feature TODOs, superseded plans, handoffs, and per-version debt snapshots

## Maintenance commands

Two commands exist for keeping an install healthy and are easy to miss
because no guide is dedicated to them.

### `/doctor` — configuration advisor

Reports the resolved state of things that are otherwise invisible:

- **Deprecated / dead / unknown models** in your configured catalog, with
  replacements and shutdown dates.
- **Config shape (ADR 0010)** — scans your config **file** and prints the
  old→new mapping for any key still on a retired path. This section has to
  read the file directly: since v1.19.1 the tier keys moved to
  `execution.*` with **no dual-read**, so nothing in the code looks at the
  old locations any more and a stale key is invisible to the accessors by
  construction. If you moved from ≤1.19.0, run this once.
- **TLS policy** — the resolved `network.ssl.*` / `SSL_*` outcome and the
  reason for it, including a warning when verification is disabled.
- **Web-search backend tuple** per scope, flagging a concrete `preferred`
  with no `strict`, and dead per-provider `strict` keys.

### `/reload` — pick up custom command edits

Re-imports `~/.ppxai/commands/*.py` without restarting. It unregisters only
specs whose `category` is exactly `"custom"`, so a user command filed under
any other category (including the `"general"` default) survives as a stale
duplicate — see
[custom-command-development-guide.md](custom-command-development-guide.md).

## Tool System Overview

ppxai includes built-in tools for AI-powered development:

### Built-in Tools

| Tool | Description |
|------|-------------|
| `list_directory` | List files in directories |
| `read_file` | Read file contents |
| `execute_shell_command` | Run shell commands (with consent) |
| `apply_patch` | Apply unified diff patches |
| `replace_block` | Find and replace text blocks |
| `insert_text` | Insert text at line numbers |
| `delete_lines` | Delete line ranges |
| `web_search` | Search the web — walks the backend chain from `tools.web_search.order` (Gemini → Perplexity → DuckDuckGo when it is unset), resolved at call time. For key-free search, see [provider-setup.md](provider-setup.md#searching-without-an-api-key) |
| `fetch_url` | Fetch URL contents |
| `get_datetime` | Get current date/time |
| `get_weather` | Get weather information (**HTTPS-only** since v1.19.1) |
| `calculator` | Perform calculations |
| `display_file` | AI proactively shows files after generating them |
| `search_files` | Search for files by pattern |
| `get_working_directory` | Get current working directory |
| `set_working_directory` | Change the working directory for subsequent tool calls |

**Office / document tools** (require the `[data]` extra):

| Tool | Description |
|------|-------------|
| `read_docx` | Read a Word document |
| `read_pdf`, `get_pdf_page_image` | Read PDF text; rasterize a page |
| `list_excel_sheets`, `read_excel_sheet` | Enumerate and read Excel sheets |
| `list_pptx_slides`, `read_pptx_slide_text`, `summarize_pptx_visual`, `render_pptx_slide` | PowerPoint text, visual summary, slide render |
| `read_csv`, `list_csv_columns` | Read CSV data and columns |

**Container / Kubernetes tools** (consent-gated where destructive):

| Tool | Description |
|------|-------------|
| `container_list`, `container_logs`, `container_inspect` | Inspect Docker/Podman containers |
| `container_exec` | Run a command in a container (consent) |
| `image_list` | List local images |
| `pod_list`, `pod_logs`, `pod_describe` | Inspect Kubernetes pods |
| `deployment_list`, `service_list`, `namespace_list` | Inspect cluster objects |
| `kubectl_apply` | Apply Kubernetes manifests (consent) |
| `pod_exec` | Run a command in a pod (consent) |

### Enabling Tools

```bash
# In TUI
/tools enable

# Check status
/tools status

# List available tools
/tools list

# Get help for a specific tool
/tools help calculator
```

### Autocomplete

All four clients (Rich TUI, Textual TUI, Web, VSCode) share the same
autocomplete via `ppxai/engine/completion.py`. Rich + Textual call it
in-process; Web + VSCode call it via `POST /complete`. The command data
it works on is passed IN by the caller
(`CommandFactory.roster(<client>)["commands"]`, ADR 0007 step 4), so a
subcommand is declared once on its `CommandSpec` and every client
derives it.

| Input | Tab Shows |
|-------|-----------|
| `/tools <tab>` | enable, disable, list, status, help |
| `/tools help <tab>` | All available tool names (live from `tool_manager.list_tools()`) |
| `/tools help calc<tab>` | Completes to `calculator` |
| `/usage show <tab>` | session, provider, model, off |
| `/checkpoint backend <tab>` | git, file, auto, none |
| `/theme <tab>` | All themes + `list`, `emoji` subcommands |
| `/model <tab>` | Models for the active provider (dynamic) |
| `/provider <tab>` | All configured provider IDs |
| `/attach <tab>` | Path completion with file/dir discrimination |
| `@<tab>` | `@git`, `@tree`, `@clipboard`, `@url` + fuzzy file search |

Every item returned by the engine has a stable JSON schema:
`{text, display, description, kind, replace_start}`. Client-side
completers are pure glue — they don't own any subcommand tables.

### Creating Custom Tools

Tools are implemented in `ppxai/engine/tools/builtin/`:

```python
from ppxai.engine.tools.base import BaseTool

class MyTool(BaseTool):
    name = "my_tool"
    description = "Description for the AI"
    parameters = {
        "type": "object",
        "properties": {
            "arg1": {"type": "string", "description": "First argument"}
        },
        "required": ["arg1"]
    }

    async def execute(self, arg1: str) -> str:
        return f"Result: {arg1}"
```

Register in `ppxai/engine/tools/builtin/__init__.py`:

```python
from .my_tool import MyTool

def register_all_builtin_tools(manager, provider=None, engine=None):
    # ... existing registrations ...
    manager.register_tool(MyTool())
```

## Using EngineClient

The `EngineClient` is the primary interface for programmatic access:

```python
from ppxai.engine import EngineClient

# Create engine
engine = EngineClient()

# Configure
engine.set_provider("gemini")
engine.set_model("gemini-3.8-flash")

# Enable tools
engine.enable_tools()

# Chat (sync)
response = engine.chat_sync("What time is it?")

# Chat (async with events)
async for event in engine.chat("Explore this project"):
    if event.type == EventType.STREAM_CHUNK:
        print(event.data, end="")
    elif event.type == EventType.TOOL_CALL:
        print(f"Calling: {event.data['tool']}")
```

## Directory Structure

```
ppxai/
├── ppxai/                                # Main package
│   ├── rich/main.py                      # CLI entry point (ppxai = ppxai.rich.main:main)
│   ├── commands/                         # Slash command handlers (17-file package)
│   └── engine/                           # Core engine
│       ├── client.py                     # EngineClient (primary interface)
│       ├── providers/                    # Provider implementations
│       └── tools/                        # Tool system
│           ├── manager.py                # ToolManager
│           └── builtin/                  # Built-in tools
├── tests/
│   ├── test_engine_tool_parsing.py       # Tool parsing tests
│   ├── test_file_editing_tools.py        # File editing tests
│   └── ...                               # Additional tests
└── docs/
    ├── README.md                          # This file
    ├── file-editing-guide.md             # File editing guide
    └── archive/                           # Archived documentation
```

## FAQ

**Q: What is EngineClient?**
A: The unified client interface for all AI interactions. It replaces the legacy AIClient.

**Q: How do I add a new AI provider?**
A: See [Provider Setup Guide](provider-setup.md) for configuration examples.

**Q: How do tools work?**
A: Tools are registered with `ToolManager` and available to the AI when enabled. The AI can call tools by outputting JSON with the tool name and arguments.

**Q: Is consent required for file editing?**
A: Yes! All file edits require user consent. See [File Editing Guide](file-editing-guide.md).

**Q: How do I use context injection?**
A: Type `@filename`, `@git`, or `@tree` in your messages. See [Context Injection Guide](context-injection.md).

## Support

- **GitHub Issues**: [github.com/rcconsult/ppxai/issues](https://github.com/rcconsult/ppxai/issues)
- **Documentation**: This folder
- **Examples**: [Custom Tool Development Guide](custom-tool-development-guide.md)

---

**Current version**: see [latest release](https://github.com/rcconsult/ppxai/releases/latest) (`pyproject.toml` is the single source of truth).
