import importlib.util
import re
import subprocess
import sys

import pytest

from conftest import ROOT


@pytest.fixture
def build():
    """The build backend, which a checkout has and an installed package does not."""
    pytest.importorskip("maturin")
    spec = importlib.util.spec_from_file_location("sigil_build", ROOT / "packaging" / "sigil_build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_engine_is_built_with_the_python_that_runs_the_build_unless_another_is_named(build, monkeypatch):
    ran = []
    monkeypatch.setattr(build.shutil, "which", lambda name: name)
    monkeypatch.setattr(subprocess, "run", lambda command, *, env, check: ran.append((command[0], env)))
    monkeypatch.setenv("PATH", "where cargo is")
    monkeypatch.delenv("PYTHON3", raising=False)
    build.build_engine()
    monkeypatch.setenv("PYTHON3", "another")
    build.build_engine()
    assert [(program, env["PYTHON3"], env["PATH"]) for program, env in ran] == [
        ("cargo", sys.executable, "where cargo is"), ("cargo", "another", "where cargo is")]


def test_the_tree_is_set_up_by_the_same_steps_on_windows_as_elsewhere():
    elsewhere, on_windows = (re.findall(pattern, (ROOT / name).read_text(encoding="utf-8"), re.M) for name, pattern in (
        ("setup.sh", r"""^ *step ["'](.+)["']$"""), ("setup.ps1", r"""^ *Write-Step ["'](.+)["']$""")))
    assert elsewhere == on_windows and "Building the page engine" in elsewhere
