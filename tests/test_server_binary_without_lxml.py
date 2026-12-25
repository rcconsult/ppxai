"""Web search without ddgs, as in the server binary.

``ppxai-server.spec`` leaves ddgs out (it needs lxml, which contains LGPL
libiconv). A search DuckDuckGo refuses must not read as "no results".
"""

from __future__ import annotations

import io

from ppxai.engine.tools.builtin import web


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
