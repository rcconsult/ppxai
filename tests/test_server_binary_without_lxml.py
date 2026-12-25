"""What ppxai does without python-pptx and ddgs, as in the server binary.

``ppxai-server.spec`` leaves both out (they need lxml, which contains LGPL
libiconv). The model must not be pointed at tools that aren't there, and a
search DuckDuckGo refuses must not read as "no results".
"""

from __future__ import annotations

import io
import logging
import sys

import pytest

import ppxai.engine.file_preprocessing as fp
from ppxai.engine.session_store import SessionFileStore
from ppxai.engine.tools.builtin import pptx_tools, register_all_builtin_tools, web

PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"


@pytest.mark.parametrize("installed", [True, False])
def test_an_attached_presentation_names_only_tools_that_exist(monkeypatch, tmp_path, installed):
    monkeypatch.setattr(fp, "find_spec", lambda name: object() if installed else None)
    result = fp._preprocess_office(
        "deck.pptx", b"x", PPTX, file_store=SessionFileStore(base_dir=tmp_path))
    assert result.ok
    assert ("list_pptx_slides" in str(result.parts)) is installed
    assert ("PDF export" in str(result.parts)) is not installed


class _Manager:
    provider = None

    def __init__(self):
        self.names = []

    def register_tool(self, tool, *args, **kwargs):
        self.names.append(getattr(tool, "name", None))

    def __getattr__(self, name):
        return lambda *a, **k: None


@pytest.mark.parametrize("frozen", [True, False])
def test_a_binary_gives_no_install_advice_for_powerpoint(monkeypatch, caplog, frozen):
    monkeypatch.setattr(sys, "frozen", frozen, raising=False)
    monkeypatch.setattr(pptx_tools, "register_tools", lambda manager, engine: False)
    with caplog.at_level(logging.INFO, logger="ppxai.engine.tools.builtin"):
        register_all_builtin_tools(_Manager(), engine=object())
    warned = [r for r in caplog.records
              if r.levelno == logging.WARNING and "python-pptx missing" in r.getMessage()]
    assert bool(warned) is not frozen


def _answer(monkeypatch, html):
    monkeypatch.setattr(web.urllib.request, "urlopen",
                        lambda *a, **k: io.BytesIO(html.encode()))
    return web._web_search_html_fallback("q")


def test_a_refused_search_is_an_error_not_an_empty_result(monkeypatch):
    out = _answer(monkeypatch, '<form action="//duckduckgo.com/anomaly.js">squares</form>')
    assert out.startswith("Error: DuckDuckGo refused")


def test_an_empty_result_page_is_still_no_results(monkeypatch):
    assert "No results found" in _answer(monkeypatch, "<html></html>")


def test_results_mentioning_an_anomaly_are_results(monkeypatch):
    out = _answer(monkeypatch, '<a class="result__a" href="https://e.org/">anomaly</a>')
    assert "https://e.org/" in out
