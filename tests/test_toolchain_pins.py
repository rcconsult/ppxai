"""Release builds use one exact uv and one exact Python everywhere.

``scripts/bootstrap.py`` declares both versions. The workflows cannot read a
Python file, so they repeat them, and these tests hold the copies equal. To
move a pin, change ``scripts/bootstrap.py`` and then each file named by a
failure here.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ("build.yml", "tests.yml")


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _declared(name: str) -> str:
    match = re.search(rf'^{name} = "(\d+\.\d+\.\d+)"$', _read("scripts/bootstrap.py"), re.M)
    assert match, f"scripts/bootstrap.py must declare {name} as an exact X.Y.Z version"
    return match.group(1)


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_every_setup_uv_step_installs_the_declared_uv(workflow):
    text = _read(f".github/workflows/{workflow}")
    steps = len(re.findall(r"uses: astral-sh/setup-uv@", text))
    versions = re.findall(r'uses: astral-sh/setup-uv@\S+\s+with:\s+version: "([^"]+)"', text)
    assert steps, f"{workflow} no longer installs uv; update this test"
    assert versions == [_declared("UV_VERSION")] * steps


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_every_job_uses_the_declared_managed_python(workflow):
    text = _read(f".github/workflows/{workflow}")
    python = _declared("BUILD_PYTHON_VERSION")
    installs = re.findall(r"uv python install (\S+)", text)
    assert installs and set(installs) == {python}
    assert re.findall(r'^  UV_PYTHON: "([^"]+)"$', text, re.M) == [python]
    assert re.search(r'^  UV_MANAGED_PYTHON: "1"$', text, re.M)


def test_older_pythons_stay_unsupported():
    minor = ".".join(_declared("BUILD_PYTHON_VERSION").split(".")[:2])
    pyproject = _read("pyproject.toml")
    assert f'requires-python = ">={minor}"' in pyproject
    assert re.findall(r'"Programming Language :: Python :: (3\.\d+)"', pyproject) == [minor]
    fallbacks = [
        str(path.relative_to(ROOT))
        for path in (ROOT / "ppxai").rglob("*.py")
        if re.search(r"^\s*import tomli\b", path.read_text(encoding="utf-8"), re.M)
    ]
    assert not fallbacks, f"tomllib is in the standard library; drop the tomli fallback in {fallbacks}"


def test_the_intel_build_takes_its_toolchain_from_bootstrap():
    text = _read("scripts/build-intel.sh")
    sync = text.index("\nuv sync --frozen --all-extras")
    for line in (
        "UV_PIN=$(sed -n 's/^UV_VERSION = ",
        "PYTHON_PIN=$(sed -n 's/^BUILD_PYTHON_VERSION = ",
        'if [ "$UV_FOUND" != "$UV_PIN" ]; then',
        "export UV_MANAGED_PYTHON=1",
        'export UV_PYTHON="$PYTHON_PIN"',
        'uv python install --no-bin "$PYTHON_PIN"',
    ):
        assert 0 <= text.find(line) < sync, f"build-intel.sh must run before uv sync: {line}"


def test_release_builds_never_compile_a_dependency():
    for rel in (".github/workflows/build.yml", "scripts/build-intel.sh"):
        syncs = re.findall(r"^\s*(?:run: )?(uv sync .*)$", _read(rel), re.M)
        assert syncs, f"{rel} no longer runs uv sync; update this test"
        assert all("--no-build" in s and "--frozen" in s for s in syncs), (rel, syncs)
