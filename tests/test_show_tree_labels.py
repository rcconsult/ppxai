"""`/show`'s tree view labels a boolean or null the way the file spells it.

Found by tai (popos-tai, in tai-gui's tree view): a JSON `true` or a TOML
`publish = false` showed as `True`/`False` and a JSON `null` as `None`,
Python's spelling rather than the file's. The web app's tree shows the same
labels.
"""

from __future__ import annotations

import pytest

from ppxai.commands.display import _dict_to_tree, _parse_structured_data
from ppxai.common.file_type import FileType


def _labels(node):
    yield node["label"]
    for child in node["children"]:
        yield from _labels(child)


@pytest.mark.parametrize(("file_type", "content", "expected"), [
    (FileType.JSON, '{"on": true, "off": false, "none": null, "n": 3, "s": "x"}',
     ["on: true", "off: false", "none: null", "n: 3", "s: x"]),
    (FileType.TOML, 'publish = false\nlocal = true\nn = 3\n',
     ["publish: false", "local: true", "n: 3"]),
    (FileType.YAML, "on_: true\noff_: false\nnone: null\n",
     ["on_: true", "off_: false", "none: null"]),
])
def test_scalars_keep_the_files_spelling(file_type, content, expected):
    parsed = _parse_structured_data(content, file_type)
    if parsed is None:
        pytest.skip(f"no parser for {file_type} in this environment")
    labels = list(_labels(_dict_to_tree(parsed, "f")))
    assert labels[1:] == expected


def test_a_list_of_booleans():
    tree = _dict_to_tree([True, None], "xs")
    assert [c["label"] for c in tree["children"]] == ["[0]: true", "[1]: null"]
