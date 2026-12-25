"""
Tools and usage commands - tool management and usage statistics.

Commands for enabling/disabling tools, tool configuration, and usage tracking.

v1.13.10: Migrated to Command Factory pattern
v1.15.0: Migrated to type-based renderer dispatch
"""


from ..config import get_max_injection_size, get_model_context_limit
from ..engine.tools.builtin import web_premium
from ..usage import get_provider_errors, get_usage_report
from ..usage_events import TIER_CHAT, summarize_usage
from .factory import CommandFactory, CommandSpec
from .protocol import CommandContext
from .results import (
    CommandResult,
    CompositeResult,
    ConfirmationResult,
    ErrorResult,
    KeyValueResult,
    MarkdownResult,
    NotificationResult,
    ResultStatus,
    TableResult,
)

# =============================================================================
# Type-Based Result Handlers (v1.15.0)
# =============================================================================

def handle_tools(context: CommandContext, args: str) -> CommandResult:
    """Handle /tools command for tool management.

    Subcommands:
        /tools status    - Show tools status (default)
        /tools on/enable - Enable tools
        /tools off/disable - Disable tools
        /tools list      - List available tools
        /tools config    - Configure tool settings
        /tools set       - Set tool display options
        /tools auto      - Control agent (auto) mode
        /tools help      - Tool help (`editing` guide, or one tool)

    Args:
        context: Command context providing access to engine client
        args: Subcommand and arguments

    Returns:
        Appropriate CommandResult based on subcommand
    """
    if not context.get_tools_available():
        return ErrorResult(
            status=ResultStatus.ERROR,
            message="Tool support not available",
            error_details="Missing dependencies",
            suggestions=["Check docs/TOOL_CREATION_GUIDE.md"]
        )

    parts = args.strip().split() if args else []
    subcommand = parts[0].lower() if parts else "status"
    subargs = parts[1:] if len(parts) > 1 else []

    if subcommand in ("enable", "on"):
        return _enable_tools(context)
    elif subcommand in ("disable", "off"):
        return _disable_tools(context)
    elif subcommand == "list":
        return _list_tools(context)
    elif subcommand == "status":
        return _tools_status(context)
    elif subcommand == "config":
        return _tools_config(context, subargs)
    elif subcommand == "set":
        return _tools_set(context, subargs)
    elif subcommand == "auto":
        return _tools_agent(context, subargs)
    elif subcommand == "help":
        return _tools_help(context, subargs)
    else:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message=f"Unknown subcommand: {subcommand}",
            suggestions=[
                "Available subcommands: on, off, list, status, config, set, "
                "auto, help"
            ]
        )


def _enable_tools(context: CommandContext) -> CommandResult:
    """Enable AI tools."""
    if not context.engine_client:
        return ErrorResult(status=ResultStatus.ERROR, message="Engine client not available")

    if context.engine_client.tools_enabled:
        return NotificationResult(
            status=ResultStatus.WARNING,
            message="Tools already enabled"
        )

    context.engine_client.enable_tools()

    # Get context limit info
    try:
        provider = context.get_provider()
        model = context.get_model()
        context_limit = get_model_context_limit(provider, model)
        max_injection = get_max_injection_size()

        return ConfirmationResult(
            status=ResultStatus.SUCCESS,
            message="Tools enabled! Includes file editing tools (apply_patch, replace_block, insert_text, delete_lines)",
            details={
                "tools_enabled": True,
                "context_limit": context_limit,
                "max_injection_kb": max_injection // 1000,
                "hint": "Use '/tools list' to see available tools"
            }
        )
    except ImportError:
        return ConfirmationResult(
            status=ResultStatus.SUCCESS,
            message="Tools enabled",
            details={"tools_enabled": True}
        )


def _disable_tools(context: CommandContext) -> CommandResult:
    """Disable AI tools."""
    if not context.engine_client:
        return ErrorResult(status=ResultStatus.ERROR, message="Engine client not available")

    if not context.engine_client.tools_enabled:
        return NotificationResult(
            status=ResultStatus.WARNING,
            message="Tools not enabled"
        )

    context.engine_client.disable_tools()
    return ConfirmationResult(
        status=ResultStatus.SUCCESS,
        message="Tools disabled",
        details={"tools_enabled": False}
    )


def _list_tools(context: CommandContext) -> CommandResult:
    """List available tools."""
    if not context.engine_client or not context.engine_client.tools_enabled:
        return NotificationResult(
            status=ResultStatus.WARNING,
            message="Tools not enabled. Use '/tools enable' first"
        )

    if not context.engine_client.tool_manager:
        return NotificationResult(
            status=ResultStatus.WARNING,
            message="Tool manager not available"
        )

    engine_tools = context.engine_client.tool_manager.list_tools()

    if not engine_tools:
        return NotificationResult(
            status=ResultStatus.INFO,
            message="No tools available"
        )

    return TableResult(
        status=ResultStatus.SUCCESS,
        message=f"{len(engine_tools)} tool(s) available",
        columns=["Tool", "Description"],
        rows=[
            [tool.get("name", ""), tool.get("description", "")]
            for tool in engine_tools
        ]
    )


def _tools_status(context: CommandContext) -> CommandResult:
    """Show tools status."""
    if context.engine_client and context.engine_client.tools_enabled:
        # Get tool count from engine
        tool_count = 0
        if context.engine_client.tool_manager:
            try:
                tool_count = len(context.engine_client.tool_manager.list_tools())
            except Exception:
                pass

        data = {
            "Status": f"Enabled ({tool_count} tools available)"
        }

        # Show consent mode
        try:
            consent_mode = context.engine_client.session.edit_consent_mode
            data["Consent Mode"] = consent_mode
        except Exception:
            pass

        # Show web search provider
        try:
            provider = context.get_provider()
            if web_premium.uses_search_chain(provider):
                search_provider = web_premium.get_premium_search_provider(provider)
                if search_provider:
                    data["Web Search"] = f"{search_provider.title()} (premium)"
                elif web_premium.resolve_web_search_backend(provider).candidates[:1] == ("ddgs",):
                    data["Web Search"] = "ddgs (free, several engines)"
                else:
                    data["Web Search"] = "DuckDuckGo (free)"
            else:
                data["Web Search"] = "DuckDuckGo (free)"
        except Exception:
            data["Web Search"] = "DuckDuckGo (free)"

        data["Hint"] = "Use '/tools list' to see available tools"
        return KeyValueResult(
            status=ResultStatus.SUCCESS,
            message="Tools Status",
            pairs=data
        )
    else:
        return KeyValueResult(
            status=ResultStatus.INFO,
            message="Tools Status",
            pairs={
                "Status": "Not enabled",
                "Hint": "Use '/tools enable' to activate AI tools"
            }
        )


def _tools_config(context: CommandContext, args: list[str]) -> CommandResult:
    """Configure tool settings."""
    if not context.engine_client or not context.engine_client.tools_enabled:
        return NotificationResult(
            status=ResultStatus.WARNING,
            message="Tools not enabled. Use '/tools enable' first"
        )

    if not args:
        # Show current config
        status = context.engine_client.get_tools_status()
        max_iter = status.get('max_iterations', 15)
        auto_retry = status.get('auto_retry_empty', 2)

        return KeyValueResult(
            status=ResultStatus.INFO,
            message="Tool Configuration - Use /tools config <setting> <value>",
            pairs={
                "max_iterations": str(max_iter),
                "auto_retry_empty": str(auto_retry),
                "Available": "max_iterations (1-50), auto_retry_empty (0-5)"
            }
        )

    if len(args) < 2:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message="Usage: /tools config <setting> <value>",
            suggestions=["Available settings: max_iterations, auto_retry_empty"]
        )

    setting = args[0].lower()
    value = args[1]

    if setting == "max_iterations":
        try:
            num = int(value)
            if num < 1 or num > 50:
                return ErrorResult(
                    status=ResultStatus.ERROR,
                    message="max_iterations must be between 1 and 50"
                )
            context.engine_client.set_tool_config("max_iterations", num)
            return ConfirmationResult(
                status=ResultStatus.SUCCESS,
                message=f"max_iterations set to {num}",
                details={"max_iterations": num}
            )
        except ValueError:
            return ErrorResult(status=ResultStatus.ERROR, message=f"Invalid number: {value}")
    elif setting == "auto_retry_empty":
        try:
            num = int(value)
            if num < 0 or num > 5:
                return ErrorResult(
                    status=ResultStatus.ERROR,
                    message="auto_retry_empty must be between 0 and 5"
                )
            context.engine_client.set_tool_config("auto_retry_empty", num)
            status_msg = "disabled" if num == 0 else f"{num} retries"
            return ConfirmationResult(
                status=ResultStatus.SUCCESS,
                message=f"auto_retry_empty set to {status_msg}",
                details={"auto_retry_empty": num}
            )
        except ValueError:
            return ErrorResult(status=ResultStatus.ERROR, message=f"Invalid number: {value}")
    else:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message=f"Unknown setting: {setting}",
            suggestions=["Available settings: max_iterations, auto_retry_empty"]
        )


def _tools_set(context: CommandContext, args: list[str]) -> CommandResult:
    """Set tool settings (verbose mode)."""
    if not args:
        # Show current settings
        verbose_status = "enabled" if context.get_tools_verbose() else "disabled"
        return KeyValueResult(
            status=ResultStatus.INFO,
            message="Tool Settings - Use /tools set <setting> <value>",
            pairs={
                "verbose": verbose_status,
                "Available": "verbose on/off - Show tool inputs and outputs"
            }
        )

    if len(args) < 2:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message="Usage: /tools set <setting> <value>",
            suggestions=["Available setting: verbose"]
        )

    setting = args[0].lower()
    value = args[1].lower()

    if setting == "verbose":
        if value in ["on", "true", "1", "yes"]:
            context.set_tools_verbose(True)
            return ConfirmationResult(
                status=ResultStatus.SUCCESS,
                message="Verbose tool logging enabled. Tool inputs and outputs will be displayed during execution",
                details={"verbose": True}
            )
        elif value in ["off", "false", "0", "no"]:
            context.set_tools_verbose(False)
            return ConfirmationResult(
                status=ResultStatus.SUCCESS,
                message="Verbose tool logging disabled",
                details={"verbose": False}
            )
        else:
            return ErrorResult(
                status=ResultStatus.ERROR,
                message=f"Invalid value: {value}",
                suggestions=["Use: on, off, true, false, 1, 0, yes, or no"]
            )
    else:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message=f"Unknown setting: {setting}",
            suggestions=["Available setting: verbose"]
        )


def _tools_agent(context: CommandContext, args: list[str]) -> CommandResult:
    """Control agent mode for autonomous task execution."""
    if not context.engine_client:
        return ErrorResult(status=ResultStatus.ERROR, message="Engine client not available")

    if not args:
        # Show current agent mode status
        status = "ON" if context.engine_client.agent_mode else "OFF"
        return KeyValueResult(
            status=ResultStatus.INFO,
            message="Agent Mode - Use /tools auto on|off",
            pairs={
                "Status": status,
                "Usage": "'/auto <task>' to run autonomous task"
            }
        )

    action = args[0].lower()
    if action in ["on", "enable"]:
        context.engine_client.enable_agent_mode()
        return ConfirmationResult(
            status=ResultStatus.SUCCESS,
            message="Agent mode enabled. Tools auto-enabled. Use '/auto <task>' to start autonomous execution.",
            details={"agent_mode": True}
        )
    elif action in ["off", "disable"]:
        context.engine_client.disable_agent_mode()
        return ConfirmationResult(
            status=ResultStatus.SUCCESS,
            message="Agent mode disabled",
            details={"agent_mode": False}
        )
    else:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message=f"Unknown action: {action}",
            suggestions=["Usage: /tools auto on|off"]
        )


#: The `/tools help editing` guide.
#:
#: ADR 0007 step 5 (2026-09-21). `help` has been a DECLARED subcommand on
#: the `/tools` CommandSpec since step 4 — completion has been offering it
#: in every client — but `handle_tools` answered it with "Unknown
#: subcommand", so it only ever worked in VSCode, which intercepted
#: `/tools` client-side and rendered this guide from its own copy
#: (`vscode-extension/src/handlers/commands.ts::getFileEditingHelp`, now
#: deleted). Moving the intercept to factory routing would have DELETED
#: the feature; moving the TEXT here gives it to all four clients instead
#: and makes the declared subcommand true.
#:
#: A third, longer copy (`ppxai/rich/ui.py::display_file_editing_help`)
#: had no production caller and was deleted in the same change.
_FILE_EDITING_GUIDE = """# File Editing Tools

ppxai can edit files directly during a conversation. Every edit needs
your explicit consent before anything is written.

## Quick start

1. `/tools enable` - turn the tools on
2. Ask for the change in plain language
3. Answer the consent prompt: `y`, `n`, `always` or `never`

## Consent

| Answer | Effect |
|--------|--------|
| `y` | Allow this file, this session |
| `n` | Deny this edit; the model carries on without it |
| `always` | Auto-approve every file edit this session |
| `never` | Block every file edit this session |

Consent is session-scoped: it resets when you restart.

## The editing tools

- `apply_patch` - apply a unified diff
- `replace_block` - replace an exact block of text
- `insert_text` - insert at a line number
- `delete_lines` - delete a line range

## Safety

- Every edit is consented; nothing is written silently
- Edits roll back on failure
- With agent mode on, a checkpoint is taken first - see
  `/checkpoint status` and `/undo`

## Related commands

- `/tools status` - tools + consent mode
- `/tools list` - every available tool
- `/tools help <tool>` - one tool's description
- `/tools disable` - turn the tools off
"""


def _tools_help(context: CommandContext, args: list[str]) -> CommandResult:
    """`/tools help [editing|<tool>]`.

    Three shapes, matching what the VSCode client did before its
    `/tools` intercept was migrated to factory routing:
      - bare `/tools help` -> usage
      - `/tools help editing` -> the file-editing guide
      - `/tools help <tool>` -> that tool's description
    """
    if not args:
        return KeyValueResult(
            status=ResultStatus.INFO,
            message="Tool Help",
            pairs={
                "/tools help <tool>": "Show help for one tool",
                "/tools help editing": "Show the file-editing guide",
                "Hint": "Use '/tools list' to see available tool names",
            }
        )

    topic = args[0]
    if topic.lower() == "editing":
        return MarkdownResult(
            status=ResultStatus.SUCCESS,
            message="File Editing Tools",
            content=_FILE_EDITING_GUIDE,
        )

    if not context.engine_client or not context.engine_client.tool_manager:
        return NotificationResult(
            status=ResultStatus.WARNING,
            message="Tool manager not available"
        )

    engine_tools = context.engine_client.tool_manager.list_tools()
    match = next(
        (t for t in engine_tools
         if str(t.get("name", "")).lower() == topic.lower()),
        None,
    )
    if match is None:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message=f"Tool not found: {topic}",
            suggestions=["Use '/tools list' to see available tools"]
        )

    return MarkdownResult(
        status=ResultStatus.SUCCESS,
        message=f"Tool: {match.get('name', topic)}",
        content=(
            f"**{match.get('name', topic)}**\n\n"
            f"{match.get('description', '(no description)')}"
        ),
    )



def handle_usage(context: CommandContext, args: str) -> CommandResult:
    """Handle /usage command for usage statistics.

    Subcommands:
        /usage              - Show session usage totals
        /usage 24h          - Show usage for last 24 hours
        /usage week         - Show usage for last 7 days
        /usage month        - Show usage for last 30 days
        /usage year         - Show usage for last 365 days
        /usage all          - Show all-time usage
        /usage show session - Status line shows session totals (default)
        /usage show provider - Status line shows current provider totals
        /usage show model   - Status line shows current model totals
        /usage show off     - Hide usage from status line
        /usage reset        - Reset all usage counters

    Args:
        context: Command context providing access to engine client
        args: Subcommand and arguments

    Returns:
        Appropriate CommandResult based on subcommand
    """
    args = args.strip().lower()

    if not args:
        # Default: show session totals with per-model breakdown
        return _display_usage_report(context)

    parts = args.split()
    sub_command = parts[0]

    # Time-based usage reports
    time_periods = {"24h", "week", "month", "year", "all"}
    if sub_command in time_periods:
        return _display_global_usage_report(context, sub_command)

    if sub_command == "show":
        if len(parts) < 2:
            current_mode = context.engine_client.session.usage_display_mode
            return KeyValueResult(
                status=ResultStatus.INFO,
                message="Usage Display Mode",
                pairs={
                    "Current mode": current_mode,
                    "Usage": "/usage show <session|provider|model|off>"
                }
            )

        mode = parts[1]
        valid_modes = {"session", "provider", "model", "off"}
        if mode not in valid_modes:
            return ErrorResult(
                status=ResultStatus.ERROR,
                message=f"Invalid mode: {mode}",
                suggestions=[f"Valid modes: {', '.join(valid_modes)}"]
            )

        if context.engine_client.session.set_usage_display_mode(mode):
            mode_descriptions = {
                "session": "session totals",
                "provider": f"current provider ({context.get_provider()}) totals",
                "model": f"current model ({context.get_model()}) totals",
                "off": "hidden"
            }
            return ConfirmationResult(
                status=ResultStatus.SUCCESS,
                message=f"Usage display set to: {mode_descriptions[mode]}",
                details={"display_mode": mode}
            )
        else:
            return ErrorResult(status=ResultStatus.ERROR, message="Failed to set display mode")

    elif sub_command == "reset":
        context.engine_client.session.reset_usage()
        return ConfirmationResult(
            status=ResultStatus.SUCCESS,
            message="Usage counters reset to zero",
            details={"counters_reset": True}
        )

    else:
        return ErrorResult(
            status=ResultStatus.ERROR,
            message=f"Unknown sub-command: {sub_command}",
            suggestions=["Available: 24h, week, month, year, all, show, reset"]
        )


def _build_provider_errors_table() -> TableResult | None:
    """Build a Provider Errors table from usage_stats throttle telemetry.

    Returns None when no errors recorded — caller should skip the section
    rather than render an empty table. v1.18.3 Tier 2 #5 plumbed the data
    via UsageStorage.record_provider_error from openai_compat's throttle
    classifier; this surface lets users actually see how often NIM (and
    other providers) refused calls so the contamination signal that
    Item 17 / Item 18 hinge on becomes visible without re-running benchmarks.

    Each row: provider | status | count | last seen | models (one or more,
    comma-separated). Sort by count descending so the worst offender is
    on top.
    """
    errors = get_provider_errors()
    if not errors:
        return None
    rows = []
    for key, payload in errors.items():
        provider, _, status = key.partition(":")
        count = payload.get("count", 0)
        last_seen = payload.get("last_seen", "")
        # Trim ISO timestamp to minute precision for table density
        if isinstance(last_seen, str) and "T" in last_seen:
            last_seen = last_seen[:16].replace("T", " ")
        models = payload.get("models", []) or []
        models_str = ", ".join(models) if models else ""
        rows.append([
            provider or "?",
            status or "?",
            str(count),
            str(last_seen),
            models_str,
            int(count),  # Sort key, stripped before render
        ])
    rows.sort(key=lambda r: r[-1], reverse=True)
    rows = [r[:-1] for r in rows]
    total = sum(int(r[2]) for r in rows)
    return TableResult(
        status=ResultStatus.WARNING if total else ResultStatus.INFO,
        message=f"Provider errors (throttle / quota / auth): {total} total",
        columns=["Provider", "Status", "Count", "Last Seen", "Models"],
        rows=rows,
        metadata={
            "report_type": "provider_errors",
            "total_errors": total,
            "distinct_keys": len(rows),
        },
    )


def _maybe_compose_with_errors(usage_table: TableResult) -> CommandResult:
    """If provider_errors are present, return a CompositeResult that pairs
    the usage table with a provider-errors table. Otherwise return the
    usage table unchanged.

    Keeps the empty-errors path byte-identical to pre-v1.18.3 output so
    no client renderer regresses; only when there's something to report
    does the user see the additional section.
    """
    errors_table = _build_provider_errors_table()
    if errors_table is None:
        return usage_table
    return CompositeResult(
        status=usage_table.status,
        message="",  # sub-results carry their own headers
        results=[usage_table, errors_table],
    )


def _input_cell(stats: dict) -> str:
    """The "In" column: all input, with the cached part broken out.

    `prompt_tokens` is uncached input only (see `UsageStats`), so the
    column adds the two cache classes back and says how much of it was
    cached: "52,640 (48,100 cached)". Without cache it is the bare number,
    exactly as before.
    """
    cached = (stats.get("cache_read_input_tokens", 0) or 0) + (
        stats.get("cache_creation_input_tokens", 0) or 0
    )
    total_in = stats.get("prompt_tokens", 0) + cached
    return f"{total_in:,} ({cached:,} cached)" if cached else f"{total_in:,}"


def _display_usage_report(context: CommandContext) -> CommandResult:
    """Display detailed usage report with per-model breakdown."""
    usage = context.engine_client.session.get_usage()

    # Build per-model breakdown table
    by_model = usage.get("by_model", {})
    rows = []

    if by_model:
        for key, stats in sorted(by_model.items()):
            parts = key.split("/", 1)
            provider = parts[0]
            model = parts[1] if len(parts) > 1 else key
            rows.append([
                provider,
                model,
                _input_cell(stats),
                f"{stats['completion_tokens']:,}",
                f"${stats['estimated_cost']:.4f}"
            ])

        # Add totals row
        rows.append([
            "TOTAL",
            "",
            _input_cell(usage),
            f"{usage['completion_tokens']:,}",
            f"${usage['estimated_cost']:.4f}"
        ])

    # Get tool usage if available
    tool_calls = usage.get("tool_calls", {})
    total_tool_cost = sum(tc.get("estimated_cost", 0.0) for tc in tool_calls.values())
    total_cost = usage['estimated_cost'] + total_tool_cost

    display_mode = usage.get("display_mode", "session")

    # Build message with key stats
    message_parts = [
        f"Session Usage Statistics - Total: ${total_cost:.4f}",
        f"({usage['total_tokens']:,} tokens: {_input_cell(usage)} in / {usage['completion_tokens']:,} out)",
        f"Display mode: {display_mode} - Change with /usage show <mode>"
    ]

    usage_table = TableResult(
        status=ResultStatus.SUCCESS,
        message=" | ".join(message_parts),
        columns=["Provider", "Model", "In", "Out", "Cost"],
        rows=rows,
        metadata={
            "report_type": "session",
            "title": "Session Usage Statistics",
            "total_tokens": usage['total_tokens'],
            "prompt_tokens": usage['prompt_tokens'],
            "completion_tokens": usage['completion_tokens'],
            "cache_creation_input_tokens": usage.get('cache_creation_input_tokens', 0),
            "cache_read_input_tokens": usage.get('cache_read_input_tokens', 0),
            "estimated_cost": total_cost,
            "display_mode": display_mode,
        }
    )
    return _maybe_compose_with_errors(usage_table)


def _display_global_usage_report(context: CommandContext, period: str) -> CommandResult:
    """Display usage report for a time period.

    Args:
        period: One of "24h", "week", "month", "year", "all"

    Returns:
        TableResult with usage breakdown
    """
    report = get_usage_report(period)

    # Header with period info
    period_labels = {
        "24h": "Last 24 Hours",
        "week": "Last 7 Days",
        "month": "Last 30 Days",
        "year": "Last 365 Days",
        "all": "All Time"
    }

    # By model breakdown
    by_model = report.get("by_model", {})
    rows = []

    if by_model:
        for key, stats in sorted(by_model.items()):
            parts = key.split("/", 1)
            provider = parts[0]
            model = parts[1] if len(parts) > 1 else key
            rows.append([
                provider,
                model,
                _input_cell(stats),
                f"{stats['completion_tokens']:,}",
                f"${stats['estimated_cost']:.4f}"
            ])

        # Add totals row
        rows.append([
            "TOTAL",
            "",
            _input_cell(report),
            f"{report.get('completion_tokens', 0):,}",
            f"${report.get('total_cost', 0.0):.4f}"
        ])

    # ADR 0008 / debt Item 49: fold in the tiers usage.json cannot see.
    #
    # `usage.json` is written only from interactive paths, so before this the
    # report silently omitted every /v1/oneshot and /v1/agent/task token —
    # under-reporting in the "cheaper than reality" direction exactly when
    # background runs were active.
    #
    # The two stores OVERLAP on chat: the same interactive spend is written
    # to usage.json AND mirrored into the event log. So the background tiers
    # are added and the sink's `chat` bucket is deliberately NOT — summing
    # both totals would count every interactive token twice. usage.json stays
    # the base because it holds history from before the sink existed, which
    # the log by construction does not.
    tier_summary = summarize_usage(period=period)
    background = {
        tier: stats
        for tier, stats in tier_summary.get("by_tier", {}).items()
        if tier != TIER_CHAT
    }
    background_cost = sum(s["estimated_cost"] for s in background.values())
    background_tokens = sum(
        s["prompt_tokens"] + s["completion_tokens"]
        + s.get("cache_creation_input_tokens", 0) + s.get("cache_read_input_tokens", 0)
        for s in background.values()
    )

    if background:
        for tier, stats in sorted(background.items()):
            rows.append([
                f"({tier})",
                f"{stats['events']} run(s)",
                _input_cell(stats),
                f"{stats['completion_tokens']:,}",
                f"${stats['estimated_cost']:.4f}",
            ])
        rows.append([
            "TOTAL (all tiers)",
            "",
            "",
            f"{report.get('total_tokens', 0) + background_tokens:,}",
            f"${report.get('total_cost', 0.0) + background_cost:.4f}",
        ])

    # Build message with stats
    message = f"Usage Report: {period_labels.get(period, period)}"
    if report.get("start_date"):
        message += f" ({report['start_date']} to {report['end_date']})"
    message += f" | {report.get('session_count', 0)} sessions | {report.get('total_tokens', 0):,} tokens ({_input_cell(report)}↓ / {report.get('completion_tokens', 0):,}↑) | ${report.get('total_cost', 0.0):.4f}"
    if background:
        message += (
            f" | + background {background_tokens:,} tokens / "
            f"${background_cost:.4f} across {', '.join(sorted(background))}"
        )
    if tier_summary.get("skipped_lines"):
        # Never present a partial total as a complete one.
        message += (
            f" | ⚠ {tier_summary['skipped_lines']} unreadable usage event(s) "
            "excluded"
        )

    usage_table = TableResult(
        status=ResultStatus.SUCCESS,
        message=message,
        columns=["Provider", "Model", "In", "Out", "Cost"],
        rows=rows,
        metadata={
            "report_type": "period",
            "title": f"Usage Report: {period_labels.get(period, period)}",
            "period": period_labels.get(period, period),
            "session_count": report.get("session_count", 0),
            "total_tokens": report.get("total_tokens", 0),
            "prompt_tokens": report.get("prompt_tokens", 0),
            "completion_tokens": report.get("completion_tokens", 0),
            "cache_creation_input_tokens": report.get("cache_creation_input_tokens", 0),
            "cache_read_input_tokens": report.get("cache_read_input_tokens", 0),
            "estimated_cost": report.get("total_cost", 0.0),
            "start_date": report.get("start_date"),
            "end_date": report.get("end_date"),
            # Cross-tier fields (ADR 0008). `estimated_cost` above stays the
            # interactive-only number so existing clients keep their meaning;
            # the all-tier figure is a NEW key rather than a redefinition.
            "by_tier": tier_summary.get("by_tier", {}),
            "background_cost": background_cost,
            "background_tokens": background_tokens,
            "all_tier_cost": report.get("total_cost", 0.0) + background_cost,
            "all_tier_tokens": report.get("total_tokens", 0) + background_tokens,
            "skipped_usage_events": tier_summary.get("skipped_lines", 0),
        }
    )
    return _maybe_compose_with_errors(usage_table)


# =============================================================================
# Command Registration
# =============================================================================

CommandFactory.register(CommandSpec(
    name="tools",
    description="Manage AI tools and tool settings",
    handler=handle_tools,
    category="tools",
    aliases=["t"],
    usage="/tools [on|off|list|status|config|set|help|auto]",
    # ADR 0007 step 4: completion reads these off the spec. They used to
    # be `_TOOLS_SUBCOMMANDS` in engine/completion.py — the last of the
    # hand-written rosters. Order and wording are the table's, verbatim.
    subcommands=[
        ("on",      "Enable AI tools"),
        ("off",     "Disable AI tools"),
        ("enable",  "Enable AI tools"),
        ("disable", "Disable AI tools"),
        ("list",    "List available tools"),
        ("status",  "Show tools status"),
        ("help",    "Show help for a tool"),
        ("set",     "Configure tool settings"),
        ("config",  "Show tool configuration"),
        ("auto",    "Enable/disable agent (auto) mode"),
    ],
))

CommandFactory.register(CommandSpec(
    name="usage",
    description="Show usage statistics",
    handler=handle_usage,
    category="tools",
    usage="/usage [24h|week|month|year|all|show|reset]",
    # ADR 0007 step 4 (was `_USAGE_SUBCOMMANDS`). The second level —
    # `/usage show <mode>` — stays in completion: the flat
    # `list[tuple[str, str]]` schema has no place for a nested level.
    subcommands=[
        ("show",     "Show usage statistics"),
        ("session",  "Show session usage"),
        ("provider", "Show provider usage"),
        ("off",      "Hide usage display"),
        ("reset",    "Reset usage counters"),
    ],
))
