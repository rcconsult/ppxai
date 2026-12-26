"""
Session management endpoints (save, load, clear, restore, merge).
"""



import re
from pathlib import (
    Path,  # noqa: F401 — patched by tests
    PureWindowsPath,
)

from fastapi import APIRouter, Body, Depends, HTTPException, Request

import ppxai.config.execution as _execution
import ppxai.server.auth as _auth

from ...engine.session import SessionManager as EngineSessionManager
from ...engine.sources import sources_from_rows
from ...engine.types import Message
from ..state import Session, get_agent_run_registry, get_session, with_drained_events
from .agent_v1 import _caller_owner

router = APIRouter()


@router.post("/sessions/merge-run-result")
async def merge_run_result(
    request: Request,
    run_id: str = Body(..., embed=True),
    s: Session = Depends(get_session),
):
    """U4 (ADR 0011): plain-merge a run's result into the active session.

    The run enters the conversation as a plain user(task) → assistant
    (result) exchange — exactly the texts the run ran on and answered
    with, no provenance tagging, no special block type (owner decision
    Q3). The PAIR shape is load-bearing: `validate_and_fix_alternation`
    drops leading assistant messages and collapses same-role neighbors,
    so a lone merged message of either role can silently vanish from the
    next provider request (caught live in the U4 trial — the model
    answered "no passphrase appeared" while the merge sat dropped). A
    user→assistant pair survives the fixer anywhere in the history.
    Driven by the Collect button / `collect` verb (execution.collect=
    "yes") or automatically by the watching client ("auto"); refused
    entirely under "no" (403 with the enable hint).

    Lives on the SESSION surface (it appends to the caller's active
    session), which is loopback-exempt UI — so an OWNED run's result is
    guarded here: a remote caller must be the run's owner (the auth layer
    already validated their bearer to get this far); loopback keeps the
    same physically-on-the-host trust basis as the UI exemption itself
    (the browser deliberately scopes its bearer to /v1/* and cannot
    present it here).
    """

    if _execution.get_execution_collect() == "no":
        raise HTTPException(
            status_code=403,
            detail=(
                "Collect is disabled (execution.collect=\"no\"). Set "
                "execution.collect to \"yes\" or \"auto\" in "
                "ppxai-config.json to enable merging run results."
            ),
        )
    meta = get_agent_run_registry().get_run(run_id)
    if meta is None:
        raise HTTPException(status_code=404, detail=f"Unknown run: {run_id}")
    run_owner = getattr(meta, "owner", None)
    if run_owner is not None and not _auth._is_loopback(request):
        if _caller_owner(request) != run_owner:
            raise HTTPException(
                status_code=403,
                detail=f"Not authorized for run {run_id}.",
            )
    result = getattr(meta, "result", None)
    if not result:
        raise HTTPException(
            status_code=409, detail=f"Run {run_id} has no result to merge."
        )
    # ADR 0018: the ONE merge guard (shared with the in-process TUI path) —
    # right conversation, and only once.
    registry = get_agent_run_registry()
    refusal = registry.claim_merge(run_id, s.engine.session.session_name)
    if refusal is not None:
        raise HTTPException(status_code=409, detail=refusal.detail())
    try:
        s.engine.session.add_message(Message(role="user", content=meta.task))
        # ADR 0019: the run's sources come along, so the merged answer's
        # [n] stays resolvable in the conversation.
        s.engine.session.add_message(Message(
            role="assistant", content=result,
            sources=sources_from_rows(getattr(meta, "sources", None)),
        ))
    except Exception:
        registry.release_merge(run_id)
        raise
    return with_drained_events(
        {"merged": True, "run_id": run_id, "chars": len(result)}, s.engine
    )


@router.get("/sessions")
async def get_sessions(s: Session = Depends(get_session)):
    """Get list of saved sessions.

    v1.13.10: Supports X-Session-Id header for session isolation.
    """

    sessions_list = s.engine.session.list_sessions()
    return {
        "sessions": [
            {
                "name": sess.name,
                "created_at": sess.created_at,
                "saved_at": sess.saved_at,
                "provider": sess.provider,
                "model": sess.model,
                "message_count": sess.message_count,
            }
            for sess in sessions_list
        ]
    }


@router.post("/sessions/save")
async def save_session(
    name: str | None = Body(None, embed=True),
    s: Session = Depends(get_session)
):
    """Save current session.

    v1.13.10: Supports X-Session-Id header for session isolation.
    v1.18.8: `name` is read from the JSON body (`{"name": "..."}`) — web and
    VSCode send it there. It was previously a query parameter, so a named save
    from those clients was silently ignored (saved under the auto-name).
    """

    try:
        saved_name = s.engine.session.save(name)
    except ValueError as e:
        # Unsafe session name (path traversal) — reject cleanly (finding #1).
        raise HTTPException(status_code=400, detail=str(e))
    return with_drained_events({"name": saved_name}, s.engine)


@router.post("/export")
async def export_answer(
    request: Request,
    s: Session = Depends(get_session)
):
    """Export last answer to markdown.

    v1.13.10: Supports X-Session-Id header for session isolation.
    """

    try:
        body = await request.json()
        filename = body.get("filename")
    except Exception:
        filename = None

    try:
        filepath = s.engine.export_answer(filename)
        return {"filepath": str(filepath)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/sessions/load/{name}")
async def load_session(
    name: str,
    s: Session = Depends(get_session)
):
    """Load a saved session.

    v1.13.10: Supports X-Session-Id header for session isolation.
    v1.15.3: Now restores provider and model from session metadata.
    """

    result = s.engine.restore_session(name)
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result.get("error", f"Session not found: {name}"))

    return with_drained_events(
        {
            "name": name,
            "loaded": True,
            "provider": result["provider"],
            "model": result["model"],
            "working_dir": result["working_dir"],
            "tools_enabled": result["tools_enabled"],
            "message_count": result["message_count"],
        },
        s.engine,
    )


@router.post("/sessions/clear")
async def clear_session(s: Session = Depends(get_session)):
    """Clear current session.

    v1.13.10: Supports X-Session-Id header for session isolation.
    """

    s.engine.session.clear()
    return with_drained_events({"cleared": True}, s.engine)


# The section ContextInjector.inject_context appends to a user message that
# had @ references: "\n\n---\n**Attached context:**\n", then per source
# "\n**`<source>`** (<size>)[ *(truncated)*]:\n```<lang>\n<content>\n```\n".
# Same header `/context clear` strips (engine/session_ops.py).
_ATTACHED_CONTEXT = re.compile(r"\n\n---\n\*\*Attached context:\*\*\n(.*)\Z", re.DOTALL)
# A source header opens the section or follows the previous block's closing
# fence, so a matching line inside a file's content is not taken for one.
_CONTEXT_SOURCE = re.compile(
    r"(?:\A|```\n)\n\*\*`([^`\n]+)`\*\* \([^)\n]*\)(?: \*\(truncated\)\*)?:\n```"
)


def _split_attached_context(text: str) -> tuple[str, list[dict]]:
    """The typed part of a user message, and the sources injected into it."""
    match = _ATTACHED_CONTEXT.search(text)
    if not match:
        return text, []
    sources = []
    for source in _CONTEXT_SOURCE.findall(match.group(1)):
        name = source if "://" in source else (PureWindowsPath(source).name or source)
        sources.append({"name": name, "kind": "text"})
    return text[:match.start()], sources


def _turn_text(m: Message) -> str:
    """A message's text, without what its attachments put there.

    No `[Image: name]` placeholder for a part listed as an attachment. A
    file sent with the message (Drop/Attach, /chat's `files`) is merged
    into the same text block, after the typed prompt, as
    `<file name="<name>" type="...">` (commands/attach.py
    build_multimodal_content); the text stops where the first such block
    for an attached name starts, and the file stays under `attachments`.
    The section for `@` references comes after the files and is kept.
    """
    if not (m.attachments and isinstance(m.content, list)):
        return m.text_content()
    text = "\n".join(
        block.get("text", "")
        for block in m.content
        if isinstance(block, dict) and block.get("type") == "text"
    )
    starts = [
        found.start()
        for a in m.attachments
        if getattr(a, "name", "")
        and (found := re.search(r'(?:\A|\n)<file name="' + re.escape(a.name) + '" type="', text))
    ]
    if not starts:
        return text
    context = _ATTACHED_CONTEXT.search(text, min(starts))
    return text[:min(starts)] + (context.group(0) if context else "")


# Prompt-based tool calling stores each tool step as a synthetic pair
# (engine/chat.py): an assistant "I'll use the X tool." with the call as
# JSON, then a user "The X tool returned: ..." or "... failed with error:".
_PROMPT_TOOL_CALL = re.compile(r"I'll use the (\S+) tool\.\n```json\n.*\n```", re.DOTALL)


def _is_prompt_tool_step(m: Message, following: Message | None) -> bool:
    """`m` and `following` are one prompt-mode tool step, not real turns."""
    if m.role != "assistant" or following is None or following.role != "user":
        return False
    call = _PROMPT_TOOL_CALL.fullmatch(m.text_content())
    if not call:
        return False
    reply = following.text_content()
    tool = call.group(1)
    return reply.startswith((f"The {tool} tool returned:\n\n", f"The {tool} tool failed with error: "))


def transcript_turns(messages: list[Message]) -> list[dict]:
    """The user and assistant turns a client shows after a restore or load.

    Tool and system messages are left out, and so is an assistant message
    that only made tool calls (empty text): a client shows tool steps
    folded into the answer that follows, so it would render as nothing.

    A user turn shows what was typed: the files and URLs that @ references
    injected for the model are listed under `attachments` (kind "text")
    instead of their contents. The @ reference itself reads as `name`,
    because the stored message is the one the model got. An attachment
    is not repeated in the text, as an `[Image: name]` placeholder or as
    the `<file>` block a sent file was inlined as.

    A prompt-mode tool step (the engine's synthetic assistant "I'll use
    the X tool." + user "The X tool returned: ...") is left out like a
    native one, so the user's prompt is followed by the final answer.
    """
    turns = []
    skip_next = False
    for i, m in enumerate(messages):
        if skip_next:
            skip_next = False
            continue
        if _is_prompt_tool_step(m, messages[i + 1] if i + 1 < len(messages) else None):
            skip_next = True
            continue
        if m.role not in ("user", "assistant"):
            continue
        text = _turn_text(m)
        if m.role == "assistant" and not text.strip():
            continue
        injected: list[dict] = []
        if m.role == "user":
            text, injected = _split_attached_context(text)
        turn: dict = {"role": m.role, "text": text}
        attachments = [
            {"name": getattr(a, "name", "") or "", "kind": a.kind}
            for a in m.attachments
        ] + injected
        if attachments:
            turn["attachments"] = attachments
        turns.append(turn)
    return turns


@router.get("/sessions/current/messages")
async def get_current_messages(s: Session = Depends(get_session)):
    """The caller's conversation as user and assistant turns.

    After `/sessions/restore` or `/sessions/load/<name>` a client can render
    the restored conversation instead of only its message count. Internal
    surface (not `/v1`); the turn shape is `{role, text, attachments?}`.
    """
    session = s.engine.session
    return {
        "name": session.session_name,
        "messages": transcript_turns(session.get_messages()),
    }


@router.get("/sessions/last")
async def get_last_session(s: Session = Depends(get_session)):
    """Get last session state from state file.

    v1.13.9: Returns info about the last session for auto-restore prompts.

    Returns:
        JSON with last session info or null if no state file exists
    """
    # Disk-scan fallback: if the state pointer is missing but the
    # sessions directory has content, recover the most recent session
    # so the UI still offers a restore prompt.
    state = EngineSessionManager.get_last_session_state_or_scan()
    if not state:
        return {"last_session": None}

    # Verify the session file still exists; clear stale pointer if not.
    # v1.17.4: Check both flat (.json) and directory (dir/session.json)
    # formats — multimodal sessions save in directory format. Skip this
    # check when the state came from a disk scan — by construction the
    # file must exist, we literally just read it.
    session_name = state.get("name")
    if (session_name and not state.get("recovered_from_disk")
            and not EngineSessionManager.session_file_exists(session_name)):
        # Stale pointer — neither flat nor directory format exists.
        EngineSessionManager.clear_state_file()
        return {"last_session": None}

    return {
        "last_session": {
            "name": state.get("name"),
            "dirty": state.get("dirty", False),
            "provider": state.get("provider"),
            "model": state.get("model"),
            "working_dir": state.get("working_dir"),
            "tools_enabled": state.get("tools_enabled", False),
            "message_count": state.get("message_count", 0),
            # Lets web/VSCode render a "State pointer missing — recover
            # most recent session?" prompt instead of the normal
            # "Restore last session?" text.
            "recovered_from_disk": state.get("recovered_from_disk", False),
        }
    }


@router.post("/sessions/restore")
async def restore_last_session(s: Session = Depends(get_session)):
    """Restore the last session automatically.

    v1.13.9: Auto-restore last session including working_dir and tools state.
    v1.15.3: Now restores provider and model from session metadata.

    Returns:
        JSON with restored session info
    """

    # Same disk-scan fallback as GET /sessions/last — lets a client
    # issue a direct restore even when the state pointer was cleared.
    state = EngineSessionManager.get_last_session_state_or_scan()
    if not state or not state.get("name"):
        raise HTTPException(status_code=404, detail="No last session found")

    session_name = state["name"]

    result = s.engine.restore_session(session_name)
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result.get("error", f"Session not found: {session_name}"))

    return with_drained_events(
        {
            "name": session_name,
            "restored": True,
            "provider": result["provider"],
            "model": result["model"],
            "working_dir": result["working_dir"],
            "tools_enabled": result["tools_enabled"],
            "message_count": result["message_count"],
        },
        s.engine,
    )
