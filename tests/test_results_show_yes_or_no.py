"""Booleans in command results read yes/no, and stay booleans on the wire."""

import asyncio
import io
from types import SimpleNamespace

import pytest
from rich.console import Console

from ppxai.commands.results import (
    ConfirmationResult,
    KeyValueResult,
    ResultStatus,
    display_value,
)
from ppxai.rendering import rich_renderer
from ppxai.rendering.textual_renderer import (
    render_confirmation as textual_confirmation,
    render_key_value as textual_key_value,
)

CONFIRMATION = ConfirmationResult(
    status=ResultStatus.SUCCESS, message="Set", details={"verbose": True, "saved": False, "n": 1}
)
PAIRS = KeyValueResult(
    status=ResultStatus.INFO, message="Now", pairs={"verbose": True, "saved": False}
)


def test_only_booleans_change():
    assert [display_value(v) for v in (True, False, 1, 0, None, "True")] == [
        "yes", "no", 1, 0, None, "True"]


def _rich(render, result, monkeypatch):
    out = io.StringIO()
    monkeypatch.setattr(rich_renderer, "console", Console(file=out, width=120))
    render(result)
    return out.getvalue()


def _textual(render, result, monkeypatch):
    shown = []
    view = SimpleNamespace(add_system_message=shown.append)
    asyncio.run(render(SimpleNamespace(_get_chat_view=lambda: view), result))
    return "\n".join(shown)


@pytest.mark.parametrize("draw, confirmation, pairs", [
    (_rich, rich_renderer.render_confirmation, rich_renderer.render_key_value),
    (_textual, textual_confirmation, textual_key_value),
], ids=["rich", "textual"])
def test_terminals_show_yes_or_no(draw, confirmation, pairs, monkeypatch):
    text = draw(confirmation, CONFIRMATION, monkeypatch)
    assert "verbose=yes, saved=no, n=1" in text
    text += draw(pairs, PAIRS, monkeypatch)
    assert "True" not in text and "False" not in text


def test_the_wire_keeps_booleans():
    assert CONFIRMATION.to_dict()["details"] == {"verbose": True, "saved": False, "n": 1}
