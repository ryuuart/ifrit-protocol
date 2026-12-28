"""What the package says of itself to an editor and a type checker."""

import ast
import importlib
import inspect
import json
import os
import pathlib
import pkgutil
import re
import shutil
import subprocess
import sys
import sysconfig
import typing
from dataclasses import fields

import pytest

import sigil
from sigil import _native

from test_readme import programs

PACKAGE = pathlib.Path(sigil.__file__).parent
TYPED = pathlib.Path(__file__).with_name("typed.py")

#: What a class has whether or not its author wrote it. A constructor is not
#: among them: a class of the module that has none cannot be made by calling it.
GIVEN = (set(dir(object)) | {"__module__", "__weakref__"}) - {"__new__"}


def bound(body: list[ast.stmt]) -> set[str]:
    """The names a stub's statements declare."""
    names = set()
    for statement in body:
        if isinstance(statement, (ast.FunctionDef, ast.ClassDef)):
            names.add(statement.name)
        elif isinstance(statement, ast.AnnAssign):
            names.add(statement.target.id)
    return names


def test_the_stub_of_the_native_module_names_what_the_built_module_has():
    stub = ast.parse((PACKAGE / "_native.pyi").read_text(encoding="utf-8"))
    classes = {statement.name: bound(statement.body) for statement in stub.body if isinstance(statement, ast.ClassDef)}

    # A type the stub names for its own use starts with an underscore, and
    # so do the attributes every module has.
    built = {name for name in vars(_native) if not name.startswith("_")}
    stubbed = {name for name in bound(stub.body) if not name.startswith("_")}
    missing, extra = built - stubbed, stubbed - built
    for name in built & classes.keys():
        members = set(vars(getattr(_native, name)))
        missing |= {f"{name}.{member}" for member in members - GIVEN - classes[name]}
        extra |= {f"{name}.{member}" for member in classes[name] - members}

    assert not missing and not extra, (
        "python/sigil/_native.pyi does not match the built extension (rebuild it with `maturin develop` if a crate "
        f"changed since): add to the stub {sorted(missing)}, remove from it {sorted(extra)}"
    )


def test_the_stub_of_the_native_module_says_of_each_name_what_the_built_module_does():
    stub = ast.parse((PACKAGE / "_native.pyi").read_text(encoding="utf-8"))
    otherwise = []

    def compare(statement, built, name):
        said, written = (" ".join((text or "").split()) for text in (built.__doc__, ast.get_docstring(statement)))
        if said and said != written:
            otherwise.append(name)

    for statement in stub.body:
        built = getattr(_native, getattr(statement, "name", ""), None)
        if built is None:
            continue
        compare(statement, built, statement.name)
        for member in statement.body if isinstance(statement, ast.ClassDef) else ():
            if isinstance(member, ast.FunctionDef) and not member.name.startswith("__") and hasattr(built, member.name):
                compare(member, getattr(built, member.name), f"{statement.name}.{member.name}")
    assert not otherwise, f"python/sigil/_native.pyi says something else than the built extension of {otherwise}"


def test_a_class_of_the_native_module_is_a_class_in_its_stub():
    stub = ast.parse((PACKAGE / "_native.pyi").read_text(encoding="utf-8"))
    stubbed = {statement.name for statement in stub.body if isinstance(statement, ast.ClassDef)}
    built = {name for name, value in vars(_native).items() if inspect.isclass(value)}
    assert built <= stubbed, f"declare these as classes in python/sigil/_native.pyi: {sorted(built - stubbed)}"


@pytest.fixture(scope="module")
def reported(tmp_path_factory):
    """What a type checker finds wrong with the guide's programs it is to read and with ``typed.py``, a list for each file.

    The guide's are its first sketch, that of the README and that of the page of sketches, and every program that takes a name from ``sigil.signals``.
    """
    scripts = os.pathsep.join([sysconfig.get_path("scripts"), os.environ.get("PATH", "")])
    pyright = shutil.which("pyright", path=scripts)
    if pyright is None:
        pytest.skip("pyright is not installed: install it with `pip install pyright`")
    # Read in a folder of their own, whose settings name the package these tests run.
    folder = tmp_path_factory.mktemp("typed")
    (folder / "pyrightconfig.json").write_text(json.dumps({"extraPaths": [str(PACKAGE.parent)]}), encoding="utf-8")
    shutil.copy(TYPED, folder)
    guide = [(where, source) for where, source in programs() if where.startswith("python/")]
    first = [next(each for each in guide if each[0].startswith(page)) for page in ("python/README.md:", "python/docs/sketch/sketch.md:")]
    found = {"typed.py": []}
    for where, source in [*first, *(each for each in guide if each not in first and "from sigil.signals import" in each[1])]:
        # Named for its page and its line, as "guide_scenes_120.py".
        name = f"guide_{re.sub(r'[^a-z0-9]+', '_', where.removeprefix('python/').removeprefix('docs/').replace('.md', '').lower())}.py"
        (folder / name).write_text(source, encoding="utf-8")
        found[name] = []
    ran = subprocess.run([pyright, "--pythonpath", sys.executable, "--outputjson"], cwd=folder, text=True, encoding="utf-8",
                         capture_output=True, env={**os.environ, "PYRIGHT_PYTHON_IGNORE_WARNINGS": "1"})
    try:
        answer = json.loads(ran.stdout)
    except ValueError:
        pytest.fail(f"pyright did not run: {ran.stdout}{ran.stderr}")
    assert answer["summary"]["filesAnalyzed"] == len(found) > 10
    for each in answer["generalDiagnostics"]:
        name = pathlib.Path(each["file"]).name
        found[name].append(f"{name}:{each['range']['start']['line'] + 1}: {each['message']}")
    return found


def test_the_guides_first_sketch_and_its_programs_with_signals_have_no_error_in_an_editor(reported):
    # Each is named for the page of the guide and the line its block begins on, and counts its own lines.
    problems = [problem for name, found in reported.items() if name != "typed.py" for problem in found]
    assert not problems, "\n".join(problems)


def test_each_line_of_the_typed_file_has_the_type_it_states_or_is_refused_where_it_says_so(reported):
    assert not reported["typed.py"], "\n".join(reported["typed.py"])


def test_the_decorator_of_a_sketch_names_every_setting_with_its_type_to_an_editor():
    bare, declaring = typing.get_overloads(sigil.sketch)
    assert len(inspect.signature(bare).parameters) == 1
    keywords = {name: each.annotation for name, each in inspect.signature(declaring).parameters.items()}
    assert keywords == {each.name: each.type for each in fields(sigil.Settings)}


def test_the_package_says_that_it_is_typed():
    assert (PACKAGE / "py.typed").is_file(), "a type checker reads the package's annotations only beside py.typed"


def test_every_public_module_declares_what_it_offers():
    names = ["sigil", *(module.name for module in pkgutil.walk_packages(sigil.__path__, "sigil."))]
    public = [name for name in names if not any(part.startswith("_") for part in name.split("."))]
    assert "sigil.motion.values" in public
    silent = [name for name in public if not hasattr(importlib.import_module(name), "__all__")]
    assert not silent, f"declare __all__ in {silent}, or start the module's name with an underscore"
