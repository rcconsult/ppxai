"""`@file` completion and the `@` references the chat reads back.

Asked for by tai (`docs/upstream/ppxai-completion-and-terminal-notes.md`
in the tai repo, items 1 and 2), plus two gaps the same review found:

- completion inserts the path relative to the working folder, with forward
  slashes, not just the file name (`@fonts/README.md`, never `@README.md`);
- it matches while walking and stops at `max_files` matches, so a folder of
  build output can't hide the file asked for, and it never enters an
  ignored folder (`file_tree.ignore_dirs`, the list the file tree uses);
- every reference completion writes is read back by `ContextInjector` as
  the same path: a path with a space as `@"a b/c.md"`, and a file without
  an extension (`@Makefile`) when it exists;
- an `@word` that names no file (a mention) is left as typed.
"""

from __future__ import annotations

import os

import pytest

import ppxai.engine.completion as completion
from ppxai.config import DEFAULT_FILE_TREE_IGNORE_DIRS
from ppxai.engine.completion import _complete_at_query, at_reference
from ppxai.engine.context import ContextInjector


def _files(items):
    return [i for i in items if i["kind"] == "file_ref"]


def _texts(items):
    return [i["text"] for i in _files(items)]


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "fonts").mkdir()
    (tmp_path / "fonts" / "README.md").write_text("fonts", encoding="utf-8")
    (tmp_path / "README.md").write_text("top", encoding="utf-8")
    (tmp_path / "Makefile").write_text("all:", encoding="utf-8")
    (tmp_path / "my docs").mkdir()
    (tmp_path / "my docs" / "notes file.md").write_text("notes", encoding="utf-8")
    return tmp_path


# ── what completion inserts ──────────────────────────────────────────────

def test_a_file_in_a_folder_inserts_its_relative_path(repo):
    items = _files(_complete_at_query("README", str(repo), replace_len=6))
    by_desc = {i["description"]: i for i in items}
    assert by_desc["fonts/README.md"]["text"] == "@fonts/README.md"
    assert by_desc["README.md"]["text"] == "@README.md"
    # tai shows display and description side by side: display stays the name.
    assert by_desc["fonts/README.md"]["display"] == "README.md"


def test_the_path_uses_forward_slashes_on_every_platform(repo):
    for item in _files(_complete_at_query("", str(repo), replace_len=0)):
        assert "\\" not in item["text"] and "\\" not in item["description"]


def test_a_folder_query_finds_its_files(repo):
    assert "@fonts/README.md" in _texts(_complete_at_query("fonts/", str(repo), replace_len=6))


def test_a_backslash_query_matches_like_a_slash(repo):
    assert "@fonts/README.md" in _texts(_complete_at_query("fonts\\", str(repo), replace_len=6))


def test_a_path_with_a_space_is_quoted(repo):
    texts = _texts(_complete_at_query("notes", str(repo), replace_len=5))
    assert texts == ['@"my docs/notes file.md"']


@pytest.mark.parametrize("rel, expected", [
    ("a.py", "@a.py"),
    ("src/x-y_z.rs", "@src/x-y_z.rs"),
    ("Makefile", "@Makefile"),
    ("a b/c.md", '@"a b/c.md"'),
    ("q(1).txt", '@"q(1).txt"'),
])
def test_at_reference(rel, expected):
    assert at_reference(rel) == expected


# ── the scan ─────────────────────────────────────────────────────────────

def test_build_output_does_not_hide_the_file_asked_for(tmp_path):
    """tai's repo: target/ held more than the old 200-file window."""
    big = tmp_path / "aaa-build-output"
    big.mkdir()
    for n in range(300):
        (big / f"f{n}.o").write_text("", encoding="utf-8")
    (tmp_path / "fonts").mkdir()
    (tmp_path / "fonts" / "README.md").write_text("", encoding="utf-8")
    texts = _texts(_complete_at_query("fonts/", str(tmp_path), replace_len=6))
    assert texts == ["@fonts/README.md"]


def test_stops_at_max_files_matches(tmp_path):
    for n in range(30):
        (tmp_path / f"m{n}.md").write_text("", encoding="utf-8")
    assert len(_files(_complete_at_query("m", str(tmp_path), replace_len=1, max_files=7))) == 7


def test_ignored_folders_are_never_entered(tmp_path, monkeypatch):
    (tmp_path / "target").mkdir()
    (tmp_path / "target" / "hit.md").write_text("", encoding="utf-8")
    (tmp_path / "keep").mkdir()
    (tmp_path / "keep" / "hit.md").write_text("", encoding="utf-8")
    entered = []
    real_walk = os.walk

    def spy(top, *a, **kw):
        for dirpath, dirnames, filenames in real_walk(top, *a, **kw):
            entered.append(os.path.basename(dirpath))
            yield dirpath, dirnames, filenames

    monkeypatch.setattr(completion.os, "walk", spy)
    texts = _texts(_complete_at_query("hit", str(tmp_path), replace_len=3))
    assert texts == ["@keep/hit.md"]
    assert "target" not in entered


def test_the_ignore_list_is_the_file_trees(tmp_path, monkeypatch):
    (tmp_path / "custom-skip").mkdir()
    (tmp_path / "custom-skip" / "x.md").write_text("", encoding="utf-8")
    monkeypatch.setattr(completion, "get_file_tree_ignore_dirs", lambda: {"custom-skip"})
    assert _texts(_complete_at_query("x", str(tmp_path), replace_len=1)) == []


def test_target_is_in_the_default_ignore_list():
    assert "target" in DEFAULT_FILE_TREE_IGNORE_DIRS


# ── the chat reads back what completion wrote ────────────────────────────

def test_every_completion_reads_back_as_its_file(repo):
    injector = ContextInjector(working_dir=str(repo))
    for item in _files(_complete_at_query("", str(repo), replace_len=0)):
        found = injector.detect_file_references(f"look at {item['text']} please")
        assert item["description"] in found, (item["text"], found)


def test_a_quoted_reference_is_injected_and_replaced(repo):
    injector = ContextInjector(working_dir=str(repo))
    enhanced, injected = injector.inject_context('summarise @"my docs/notes file.md"')
    assert [c.content for c in injected] == ["notes"]
    assert '@"my docs/notes file.md"' not in enhanced
    assert "`notes file.md`" in enhanced


def test_a_file_without_an_extension_is_injected(repo):
    injector = ContextInjector(working_dir=str(repo))
    _, injected = injector.inject_context("what does @Makefile build?")
    assert [c.content for c in injected] == ["all:"]


def test_a_mention_is_not_a_file(repo):
    injector = ContextInjector(working_dir=str(repo))
    assert injector.detect_file_references("ask @alice about it") == []


def test_a_mention_next_to_a_real_file_stays_as_typed(repo):
    injector = ContextInjector(working_dir=str(repo))
    enhanced, injected = injector.inject_context("@alice wrote @README.md")
    assert len(injected) == 1
    assert enhanced.startswith("@alice wrote `README.md`")


@pytest.mark.parametrize("name", ["git", "tree", "clipboard", "url"])
def test_a_context_provider_is_not_read_as_a_file(tmp_path, name):
    (tmp_path / name).write_text("not me", encoding="utf-8")
    injector = ContextInjector(working_dir=str(tmp_path))
    assert name not in injector.detect_file_references(f"@{name} please")


def test_an_email_address_is_not_a_bare_reference(tmp_path):
    (tmp_path / "example").write_text("x", encoding="utf-8")
    injector = ContextInjector(working_dir=str(tmp_path))
    assert "example" not in injector.detect_file_references("mail me at me@example")
