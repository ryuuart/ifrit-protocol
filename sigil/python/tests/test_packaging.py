import importlib.util
import os
import pathlib
import re
import subprocess
import sys
import tomllib

import pytest

from sigil import _window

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


@pytest.fixture
def set_up():
    """The script that makes a checkout ready to run sketches."""
    spec = importlib.util.spec_from_file_location("set_up", ROOT / "set_up.py")
    module = importlib.util.module_from_spec(spec)
    # Its dataclasses look their own module up by name.
    sys.modules["set_up"] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        del sys.modules["set_up"]


def planned(set_up, platform, *arguments, **machine):
    """The steps on a machine that has uv and Rust and no ``.venv`` yet, where nothing else is said of it."""
    return set_up.steps(platform, set_up.read(list(arguments)), set_up.Machine(**{"cargo": "cargo", "rust": "1.0", "uv": "uv", **machine}))


def builds(steps):
    """The folder and the program of each step that builds a part of the tree, in order."""
    return [(step.folder.relative_to(ROOT).as_posix(), pathlib.PurePath(step.command[0]).stem) for step in steps
            if step.command[1] in ("build", "develop")]


EXTENSION, PAGE_ENGINE, WINDOW = (".", "maturin"), ("engines/blitz", "cargo"), ("hosts/window", "cargo")

everywhere = pytest.mark.parametrize("platform", ["darwin", "linux", "win32"])


@everywhere
@pytest.mark.parametrize("uv", ["uv", None])
def test_setting_up_makes_an_environment_and_then_builds_the_extension_the_page_engine_and_the_window(set_up, platform, uv):
    steps = planned(set_up, platform, uv=uv)
    assert builds(steps) == [EXTENSION, PAGE_ENGINE, WINDOW]
    made, filled, built = (next(place for place, step in enumerate(steps) if word in step.command) for word in ("venv", "maturin~=1.9", "develop"))
    assert made < filled < built
    assert steps[-1].command[1:] == ["-m", "sigil", "info"]


@everywhere
def test_what_is_built_apart_lands_where_the_package_looks_for_it(set_up, platform):
    engine, window = (step for step in planned(set_up, platform) if "--release" in step.command)
    assert engine.command[-2:] == window.command[-2:] == ["--target-dir", "target"]
    assert str(window.folder) == _window._SOURCE


@everywhere
def test_the_window_can_be_left_out(set_up, platform):
    assert builds(planned(set_up, platform, "--no-window")) == [EXTENSION, PAGE_ENGINE]


def test_on_windows_the_time_zones_that_python_lacks_there_are_installed(set_up):
    def installed(platform):
        return next(step.command for step in planned(set_up, platform) if "install" in step.command and "pytest" in step.command)

    assert "tzdata" in installed("win32")
    assert "tzdata" not in installed("darwin") and "tzdata" not in installed("linux")


def test_the_programs_of_the_environment_are_where_windows_keeps_them(set_up):
    def inside(steps):
        return {pathlib.Path(word).relative_to(ROOT).parts for step in steps for word in [*step.command, *step.environment.values()]
                if word.startswith(str(ROOT / ".venv") + os.sep)}

    # The Python that makes `.venv` is named: the one that runs these tests may itself be in a `.venv` of this tree.
    assert inside(planned(set_up, "win32", uv=None, python="python")) == {(".venv", "Scripts", "python.exe"), (".venv", "Scripts", "maturin.exe")}
    assert inside(planned(set_up, "linux", uv=None, python="python3")) == {(".venv", "bin", "python"), (".venv", "bin", "maturin")}


def test_the_fonts_are_installed_unless_they_are_left_out_or_the_system_is_windows(set_up):
    def installs(*arguments):
        return any("install.py" in word for step in planned(set_up, *arguments) for word in step.command)

    assert installs("darwin") and installs("linux")
    assert not installs("darwin", "--no-fonts") and not installs("win32")


def test_both_suites_run_after_the_builds_when_they_are_asked_for(set_up):
    suites = [step.command[1:] for step in planned(set_up, "linux", "--test")][-3:-1]
    assert suites == [["-m", "pytest"], ["test", "--workspace"]]
    assert not any("pytest" == step.command[-1] for step in planned(set_up, "linux"))


def test_an_environment_that_is_there_is_kept_and_a_new_one_is_made_with_the_python_that_is_named(set_up):
    assert not any("venv" in step.command for step in planned(set_up, "linux", has_environment=True))
    assert planned(set_up, "linux", python="3.13")[0].command == ["uv", "venv", "--allow-existing", "--python", "3.13", ".venv"]
    assert planned(set_up, "linux", python="python3.13", uv=None)[0].command == ["python3.13", "-m", "venv", ".venv"]


def test_a_rust_that_is_too_old_is_added_to_and_every_build_uses_the_newer_one(set_up):
    first, *others = planned(set_up, "linux", "--test", rust="1.97.1", rustup="rustup")
    assert first.command[:4] == ["rustup", "toolchain", "install", "1.97.1"]
    assert {step.environment.get("RUSTUP_TOOLCHAIN") for step in others if step.command[1] in ("build", "develop", "test")} == {"1.97.1"}


def test_setting_up_stops_at_the_first_step_that_fails_and_says_what_to_do(set_up, monkeypatch, capsys):
    steps = [set_up.Step(name, [name], f"mend the {name}") for name in ("first", "second", "third")]
    ran = []
    monkeypatch.setattr(sys, "argv", ["set_up.py"])
    monkeypatch.setattr(set_up, "look", lambda platform: None)
    monkeypatch.setattr(set_up, "steps", lambda *given: steps)
    monkeypatch.setattr(subprocess, "call", lambda command, **more: ran.append(*command) or command == ["second"])
    with pytest.raises(SystemExit) as ended:
        set_up.main()
    assert ran == ["first", "second"] and ended.value.code == "set_up.py: mend the second"
    assert "== 2 of 3: second" in capsys.readouterr().out


def test_uv_runs_the_script_with_a_python_that_the_package_takes(set_up):
    # Without these lines uv would build the package before it ran the script.
    script, project = ((ROOT / name).read_text(encoding="utf-8") for name in ("set_up.py", "pyproject.toml"))
    asked = tomllib.loads("".join(re.findall(r"^# ([^/].*\n)", script[:script.index('"""')], re.M)))
    assert asked == {"requires-python": tomllib.loads(project)["project"]["requires-python"]}
