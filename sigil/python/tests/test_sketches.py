import ast
import importlib
import pkgutil
import re

import pytest

import sigil
from sigil import loader
from sigil.session import Session

from conftest import SKETCHES

FILES = sorted(path for path in SKETCHES.glob("*.py") if not path.name.startswith("_"))


def missing(problem: RuntimeError) -> str | None:
    """What this machine lacks that a sketch was refused for, or ``None`` where the fault is not the machine's."""
    if "page engine" in str(problem) and not sigil.has_page_engine():
        return "the page engine is not built"
    if "graphics adapter" in str(problem) and not sigil.has_device():
        return "this machine has no graphics device"
    return None


def test_the_catalogue_has_sketches():
    assert FILES, "the catalogue is empty"


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_a_sketch_draws_its_still(path):
    try:
        session = Session(loader.load(path))
        image = session.run_to(session.settings.capture_at).render()
    except RuntimeError as problem:
        reason = missing(problem)
        if reason is None:
            raise
        # Named here, since a summary of skips puts those of one reason together.
        pytest.skip(f"{path.name}: {reason}")
    width, height = session.settings.size
    assert (image.width, image.height) == (width * session.settings.pixel_ratio, height * session.settings.pixel_ratio)
    assert any(image.rgba8()), "the still is empty"


MODULES = "|".join(module.name for module in pkgutil.iter_modules(sigil.__path__) if not module.name.startswith("_"))

#: What a name of no Python call looks like, and what is said of one.
FOREIGN = [(r"\w+::\w+", "is no name of Python's"), (r"\b[a-z]+[A-Z]\w*\(", "is no function of this package")]


def printed(path):
    """Every piece of text a sketch holds that is neither a docstring nor a shader, and its line."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    documentation = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in documentation
                and not re.search(r"\bfn \w+\(", node.value)):
            yield node.lineno, node.value


#: A word that names a module of the package and is also what a sketch calls a value it is handed.
HANDED = {"frame": sigil.Frame}


def is_defined(name: str) -> bool:
    """Whether a dotted name leads to something, from a module of the package or from a value of that name."""
    module, *names = name.removeprefix("sigil.").split(".")
    starts = [importlib.import_module(f"sigil.{module}")]
    if module in HANDED and not name.startswith("sigil."):
        starts.append(HANDED[module])
    return any(leads(start, names) for start in starts)


def leads(found: object, names: list[str]) -> bool:
    """Whether each name in turn is an attribute of what the one before it led to."""
    for each in names:
        if not hasattr(found, each):
            return False
        found = getattr(found, each)
    return True


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_a_sketch_prints_only_calls_that_exist(path):
    faults = []
    for line, words in printed(path):
        faults += [f"{path.name}:{line}: {name!r} {reason}" for pattern, reason in FOREIGN
                   for name in re.findall(pattern, words)]
        faults += [f"{path.name}:{line}: {name!r} leads to nothing"
                   for name in re.findall(rf"(?<![\w.])(?:sigil\.)?(?:{MODULES})(?:\.[A-Za-z_]\w*)+", words)
                   # A file may be named as a module is.
                   if not name.endswith((".py", ".jsonl")) and not is_defined(name)]
    assert not faults, "print the call the sketch makes:\n" + "\n".join(faults)
