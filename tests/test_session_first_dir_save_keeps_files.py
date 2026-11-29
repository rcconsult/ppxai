"""An attachment survives a session's first directory-format save.

Found by tai (macos-tai, tai-gui's "in context" preview): the first save
that turns a flat `<name>.json` session into a `<name>/` folder stages it
in `<name>.tmp/`, moves the files there (`move_to_session`), then renames
the folder. The store kept pointing into `<name>.tmp/`, so
`/files/serve/<id>` answered "File bytes missing", the next save dropped
the entry as vanished ("Unknown file_id"), and a file uploaded meanwhile
landed in a stray `<name>.tmp/` — while the bytes sat in `<name>/uploads/`.
"""

from __future__ import annotations

import json

from ppxai.engine.session import SessionManager
from ppxai.engine.session_store import SessionFileStore
from ppxai.engine.types import Message


def _session(tmp_path):
    sm = SessionManager(sessions_dir=tmp_path / "sessions")
    sm.sessions_dir.mkdir(parents=True, exist_ok=True)
    sm.session_name = "s"
    sm.file_store = SessionFileStore(base_dir=tmp_path / "staging")
    # A prior text-only save: the next directory-format save is a transition.
    (sm.sessions_dir / "s.json").write_text(
        json.dumps({"session_name": "s", "messages": [], "metadata": {}}), encoding="utf-8",
    )
    # A message with an attachment makes the save directory-format.
    sm.messages = [Message(role="user", content=[
        {"type": "image_url", "image_url": {"url": "data:image/png;base64,AA"}},
    ])]
    return sm


def _write(sm):
    sm._write_session_json("s", {"session_name": "s", "messages": [], "metadata": {}})


def test_the_file_is_served_after_the_first_save(tmp_path):
    sm = _session(tmp_path)
    meta = sm.file_store.save("long.pdf", b"%PDF-1.4 bytes")
    _write(sm)
    path = sm.file_store.get(meta.file_id)
    assert path is not None and path.read_bytes() == b"%PDF-1.4 bytes"
    assert path == sm.sessions_dir / "s" / "uploads" / meta.file_id / "long.pdf"
    assert not (sm.sessions_dir / "s.tmp").exists()


def test_the_file_survives_the_next_saves(tmp_path):
    sm = _session(tmp_path)
    meta = sm.file_store.save("long.pdf", b"%PDF-1.4 bytes")
    _write(sm)
    _write(sm)
    _write(sm)
    path = sm.file_store.get(meta.file_id)
    assert path is not None and path.is_file()


def test_a_file_uploaded_after_the_first_save_lands_in_the_session(tmp_path):
    sm = _session(tmp_path)
    sm.file_store.save("a.pdf", b"a")
    _write(sm)
    later = sm.file_store.save("b.pdf", b"b")
    assert later.path.parent.parent == sm.sessions_dir / "s" / "uploads"
    assert not (sm.sessions_dir / "s.tmp").exists()
    _write(sm)
    assert sm.file_store.get(later.file_id).is_file()


def test_a_path_outside_the_renamed_folder_is_left_alone(tmp_path):
    store = SessionFileStore(base_dir=tmp_path / "staging")
    meta = store.save("x.txt", b"x")
    before = meta.path
    store.session_dir_renamed(tmp_path / "old", tmp_path / "new")
    assert store.get(meta.file_id) == before
