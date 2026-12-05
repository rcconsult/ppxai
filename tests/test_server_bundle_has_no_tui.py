"""ppxai-server's binary carries no TUI client code and no terminal-image code.

PyInstaller bundles every module it can reach from a spec's entry script and
``hiddenimports``, and it follows imports written INSIDE functions too. So a
command module the server loads, importing a TUI helper in one branch it never
runs on the server, still puts that helper (and everything it imports) in the
binary. Until 2026-12 five such routes put the Textual app, the Rich renderer
and ``textual_image`` into ppxai-server:

* ``ppxai/commands/__init__.py`` re-exported the Rich ``CommandHandler``;
* ``commands/coding.py`` took ``CODING_PROMPTS`` from ``commands/handler.py``;
* ``commands/agent.py`` imported ``rich.event_handler`` (which imports the
  Rich renderer, whose sixel path imports ``textual_image``);
* ``commands/system.py`` imports ``ppxai.tui.terminal``/``ppxai.tui.keys``,
  and ``ppxai/tui/__init__.py`` imported the whole Textual app;
* ``ppxai-server.spec`` listed ``ppxai.commands.handler`` as a hidden import.

``textual_image`` is LGPL-3.0-or-later, and a one-file binary makes the LGPL's
relinking terms awkward; the server never runs any of it. This walks the same
import graph PyInstaller does (module- and function-level imports, relative
ones resolved) from each spec's seeds and fails on any route into the
forbidden set, naming the importing line.
"""

from __future__ import annotations

import ast
from collections import deque
from pathlib import Path

import pytest

import ppxai.commands.agent as agent
import ppxai.rich.event_handler as rich_eh
from ppxai.engine.event_handler import EventHandler

ROOT = Path(__file__).resolve().parent.parent

#: Never reachable from the server or desktop binaries. `ppxai.tui` itself
#: and `ppxai.tui.terminal`/`ppxai.tui.keys` are allowed: the server's
#: /status, /terminal and /keys import them, and none of them loads the app.
FORBIDDEN = (
    "textual_image",
    "ppxai.tui.app",
    "ppxai.tui.main",
    "ppxai.tui.widgets",
    "ppxai.tui.renderable",
    "ppxai.rendering.rich_renderer",
    "ppxai.rendering.textual_renderer",
    "ppxai.rich.event_handler",
    "ppxai.rich.main",
    "ppxai.commands.handler",
)

SPECS = ["ppxai-server.spec", "ppxai-desktop.spec"]


def _is_forbidden(name: str) -> bool:
    return any(name == f or name.startswith(f + ".") for f in FORBIDDEN)


def _module_file(root: Path, name: str) -> Path | None:
    p = root.joinpath(*name.split("."))
    if (p / "__init__.py").exists():
        return p / "__init__.py"
    if p.with_suffix(".py").exists():
        return p.with_suffix(".py")
    return None


def _imports(root: Path, name: str, path: Path) -> list[tuple[str, int]]:
    """Every module name an import in `path` can load, with its line."""
    is_pkg = path.name == "__init__.py"
    package = name if is_pkg else name.rpartition(".")[0]
    out: list[tuple[str, int]] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            out += [(a.name, node.lineno) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")
                base = base[: len(base) - (node.level - 1)]
                mod = ".".join(base + ([node.module] if node.module else []))
            else:
                mod = node.module or ""
            out.append((mod, node.lineno))
            # `from pkg import sub` may load the submodule pkg.sub.
            out += [(f"{mod}.{a.name}", node.lineno) for a in node.names
                    if _module_file(root, f"{mod}.{a.name}")]
    return out


def _spec_seeds(spec_path: Path) -> tuple[str, list[str]]:
    tree = ast.parse(spec_path.read_text(encoding="utf-8"))
    call = next(n for n in ast.walk(tree)
                if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "Analysis")
    script = call.args[0].elts[0].value
    hidden = [e.value for kw in call.keywords if kw.arg == "hiddenimports"
              for e in kw.value.elts if isinstance(e, ast.Constant)]
    return script, hidden


def forbidden_routes(root: Path, script: str, hidden: list[str]) -> list[str]:
    """`importer:line -> forbidden module` for every edge into FORBIDDEN."""
    routes = [f"hiddenimports -> {h}" for h in hidden if _is_forbidden(h)]
    queue: deque[tuple[str, Path]] = deque([("<entry script>", root / script)])
    for h in hidden:
        f = _module_file(root, h)
        if f and not _is_forbidden(h):
            queue.append((h, f))
    seen: set[str] = set()
    while queue:
        name, path = queue.popleft()
        if name in seen:
            continue
        seen.add(name)
        for mod, line in _imports(root, name, path):
            parts = mod.split(".")
            for cand in (".".join(parts[:i]) for i in range(1, len(parts) + 1)):
                if _is_forbidden(cand):
                    routes.append(f"{path.relative_to(root).as_posix()}:{line} -> {cand}")
                    break
                if cand.startswith("ppxai") and cand not in seen:
                    f = _module_file(root, cand)
                    if f:
                        queue.append((cand, f))
    return sorted(set(routes))


@pytest.mark.parametrize("spec", SPECS)
def test_the_binary_reaches_no_tui_or_terminal_image_code(spec):
    script, hidden = _spec_seeds(ROOT / spec)
    routes = forbidden_routes(ROOT, script, hidden)
    assert not routes, (
        f"{spec} would bundle TUI client or terminal-image code (PyInstaller "
        "follows imports inside functions too). Remove the import, or move what "
        "it needs out of the TUI packages. Routes:\n  " + "\n  ".join(routes)
    )


def test_a_planted_route_is_caught(tmp_path):
    """Control: a function-level import of the TUI app, two hops from a seed."""
    (tmp_path / "ppxai" / "commands").mkdir(parents=True)
    (tmp_path / "ppxai" / "tui").mkdir()
    for pkg in ("ppxai", "ppxai/commands", "ppxai/tui"):
        (tmp_path / pkg / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "ppxai" / "tui" / "app.py").write_text("", encoding="utf-8")
    (tmp_path / "ppxai" / "commands" / "system.py").write_text(
        "def status():\n    from ..tui import app\n", encoding="utf-8")
    (tmp_path / "entry.py").write_text("import ppxai.commands.system\n", encoding="utf-8")
    routes = forbidden_routes(tmp_path, "entry.py", [])
    assert routes == ["ppxai/commands/system.py:2 -> ppxai.tui.app"]


def test_the_rich_and_textual_clients_register_the_rich_auto_handler():
    """/auto's loop must keep the Rich output in both TUIs after the decoupling."""
    assert agent._agent_event_handler_factory is rich_eh.TUIEventHandler
    app_src = (ROOT / "ppxai" / "tui" / "app.py").read_text(encoding="utf-8")
    assert "from ppxai.rich import event_handler" in app_src
    main_src = (ROOT / "ppxai" / "rich" / "main.py").read_text(encoding="utf-8")
    assert "from .event_handler import" in main_src


def test_with_no_client_registered_auto_collects_text_with_the_engine_handler(monkeypatch):
    monkeypatch.setattr(agent, "_agent_event_handler_factory", None)
    handler = agent._make_agent_event_handler(context=None)
    assert type(handler) is EventHandler
