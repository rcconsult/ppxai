"""Refresh ppxai/web/lib/THIRD-PARTY-LICENSES.txt: the web UI's libraries.

The minified files in ``ppxai/web/lib/`` mostly carry no licence text. This
file ships beside them (web UI zip, ``~/.ppxai/web``, desktop binary), and
``third_party_licenses.py`` also adds it to a binary's notice.

After adding, replacing or removing a library there, update COMPONENTS and run::

    uv run python scripts/update_web_licenses.py

The CodeMirror bundles don't record their package versions, so those texts are
the packages' current ones.
"""

from __future__ import annotations

import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent / "ppxai" / "web" / "lib"
NOTICE = LIB / "THIRD-PARTY-LICENSES.txt"
_RULE = "=" * 78

_CODEMIRROR = [
    *(f"@codemirror/{n}" for n in (
        "autocomplete", "commands", "language", "lint", "search", "state", "view",
        "legacy-modes", "lang-cpp", "lang-css", "lang-go", "lang-html", "lang-java",
        "lang-javascript", "lang-json", "lang-markdown", "lang-php", "lang-python",
        "lang-rust", "lang-sql", "lang-xml", "lang-yaml")),
    *(f"@lezer/{n}" for n in (
        "common", "highlight", "lr", "cpp", "css", "go", "html", "java", "javascript",
        "json", "markdown", "php", "python", "rust", "xml", "yaml")),
    "@marijn/find-cluster-break", "crelt", "style-mod", "w3c-keyname",
]


def _npm(spec: str, name: str = "LICENSE") -> str:
    return f"https://unpkg.com/{spec}/{name}"


def _github(repo: str, ref: str, name: str = "LICENSE") -> str:
    return f"https://raw.githubusercontent.com/{repo}/{ref}/{name}"


# (name, licence, files in ppxai/web/lib, source, licence text URLs)
COMPONENTS = [
    ("CodeMirror 6 and Lezer: " + ", ".join(_CODEMIRROR), "MIT", ["codemirror/*.js"],
     "https://codemirror.net", [_npm(p) for p in _CODEMIRROR]),
    ("DOMPurify 3.4.10", "MPL-2.0 OR Apache-2.0", ["dompurify.min.js"],
     "https://github.com/cure53/DOMPurify/tree/3.4.10",
     [_npm("dompurify@3.4.10", "src/license_header"), _npm("dompurify@3.4.10")]),
    ("highlight.js 11.11.1 and its GitHub Dark theme", "BSD-3-Clause",
     ["highlight.min.js", "highlight-github-dark.css"],
     "https://github.com/highlightjs/highlight.js/tree/11.11.1", [_npm("highlight.js@11.11.1")]),
    ("js-yaml 4.1.0", "MIT", ["js-yaml.min.js"],
     "https://github.com/nodeca/js-yaml/tree/4.1.0", [_npm("js-yaml@4.1.0")]),
    ("marked 11.1.1", "MIT", ["marked.min.js"],
     "https://github.com/markedjs/marked/tree/v11.1.1", [_npm("marked@11.1.1", "LICENSE.md")]),
    ("SheetJS Community Edition 0.20.3", "Apache-2.0", ["xlsx.full.min.js"],
     "https://cdn.sheetjs.com/xlsx-0.20.3/", ["https://cdn.sheetjs.com/xlsx-0.20.3/package/LICENSE"]),
    ("smol-toml", "BSD-3-Clause", ["smol-toml.min.js"],
     "https://github.com/squirrelchat/smol-toml", [_npm("smol-toml")]),
    ("xterm.js 5.5.0 and its fit addon 0.10.0", "MIT", ["xterm/*"],
     "https://github.com/xtermjs/xterm.js/tree/5.5.0",
     [_npm("@xterm/xterm@5.5.0"), _npm("@xterm/addon-fit@0.10.0")]),
    ("hcl2-parser 1.0.3", "MIT", ["hcl2-parser.min.js"],
     "https://github.com/benc-uk/hcl2-parser", [_npm("hcl2-parser@1.0.3")]),
    # hcl2-parser.min.js is Go code compiled with GopherJS. Its modules, at the
    # versions in the package's go.sum:
    ("HashiCorp HCL v2.10.0", "MPL-2.0", ["hcl2-parser.min.js"],
     "https://github.com/hashicorp/hcl/tree/v2.10.0 (complete source code, unmodified)",
     [_github("hashicorp/hcl", "v2.10.0")]),
    ("hcl2json v0.3.3", "Apache-2.0", ["hcl2-parser.min.js"],
     "https://github.com/tmccombs/hcl2json/tree/v0.3.3", [_github("tmccombs/hcl2json", "v0.3.3")]),
    ("go-cty v1.8", "MIT", ["hcl2-parser.min.js"],
     "https://github.com/zclconf/go-cty/tree/v1.8.1", [_github("zclconf/go-cty", "v1.8.1")]),
    ("levenshtein v1.2", "Apache-2.0", ["hcl2-parser.min.js"],
     "https://github.com/agext/levenshtein/tree/v1.2.3",
     [_github("agext/levenshtein", "v1.2.3"), _github("agext/levenshtein", "v1.2.3", "NOTICE")]),
    ("go-textseg v13.0.0", "MIT AND Apache-2.0 AND Unicode", ["hcl2-parser.min.js"],
     "https://github.com/apparentlymart/go-textseg/tree/v13.0.0",
     [_github("apparentlymart/go-textseg", "v13.0.0")]),
    ("go-wordwrap v1.0.1", "MIT", ["hcl2-parser.min.js"],
     "https://github.com/mitchellh/go-wordwrap/tree/v1.0.1",
     [_github("mitchellh/go-wordwrap", "v1.0.1", "LICENSE.md")]),
    ("GopherJS", "BSD-2-Clause", ["hcl2-parser.min.js"],
     "https://github.com/gopherjs/gopherjs/tree/fb464eba2686",
     [_github("gopherjs/gopherjs", "fb464eba2686")]),
    ("Go standard library 1.12.16 and golang.org/x/text v0.3.5", "BSD-3-Clause",
     ["hcl2-parser.min.js"], "https://github.com/golang/go/tree/go1.12.16",
     [_github("golang/go", "go1.12.16"), _github("golang/go", "go1.12.16", "PATENTS")]),
]


def _fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "licence-collector"})
    text = urllib.request.urlopen(request, timeout=60).read().decode("utf-8")
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).strip("\n")


def main() -> int:
    urls = sorted({url for component in COMPONENTS for url in component[4]})
    with ThreadPoolExecutor(8) as pool:
        texts = dict(zip(urls, pool.map(_fetch, urls)))
    parts = [
        "Third-party JavaScript and CSS in the ppxai web UI", "",
        "The files in this folder contain the software below, each under its own licence.",
        "Written by scripts/update_web_licenses.py.", "",
    ]
    parts += [f"  - {name.split(':')[0]}  [{licence}]" for name, licence, *_ in COMPONENTS]
    for name, licence, files, source, sources in COMPONENTS:
        parts += ["", _RULE, name, f"Licence: {licence}", f"In: {', '.join(files)}",
                  f"Source: {source}", _RULE]
        for text in dict.fromkeys(texts[url] for url in sources):  # no repeats
            parts += ["", text]
    NOTICE.write_text("\n".join(parts) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
