"""What the package says of itself to an editor and a type checker."""

import ast
import importlib
import inspect
import pathlib
import pkgutil

import sigil
from sigil import _native

PACKAGE = pathlib.Path(sigil.__file__).parent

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


def test_the_package_says_that_it_is_typed():
    assert (PACKAGE / "py.typed").is_file(), "a type checker reads the package's annotations only beside py.typed"


def test_every_public_module_declares_what_it_offers():
    names = ["sigil", *(module.name for module in pkgutil.walk_packages(sigil.__path__, "sigil."))]
    public = [name for name in names if not any(part.startswith("_") for part in name.split("."))]
    assert "sigil.motion.values" in public
    silent = [name for name in public if not hasattr(importlib.import_module(name), "__all__")]
    assert not silent, f"declare __all__ in {silent}, or start the module's name with an underscore"
