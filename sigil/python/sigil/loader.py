"""Reading a sketch out of a Python file.

Each read runs the file in a namespace of its own, so reading a file again
after an edit gives a sketch that owes nothing to the one before it; a
live host then gives the running sketch that new code, for which one that is
a function keeps the text it was read from. The modules a
sketch imports from beside itself are read afresh too.
"""

from __future__ import annotations

import itertools
import os
import sys
import tokenize
import traceback
import types
from collections.abc import Iterator
from dataclasses import replace

from sigil.signals import owner as owners
from . import _files
from . import sketch as declaring
from ._reports import ran
from .sketch import Sketch

__all__ = ["load", "empty", "files"]

_generation = itertools.count(1)
# For each sketch file, the modules its last read brought in from its own
# directory, which the next read drops so they are imported anew: the file of
# each by the module's name. Of a read that failed, those of the read before
# are among them, and the file it failed in, by its path, since no module came
# of that.
_brought: dict[str, dict[str, str]] = {}


def load(path: str | os.PathLike, source: str | None = None) -> Sketch:
    """The sketch a file declares. Raises whatever running the file raises.

    With ``source``, the sketch that text would declare were it the file's:
    the file is not opened and need not exist, and what the text imports
    from beside itself is looked for in the file's directory.

    Where the sketch is a function, a thing made as the file runs is
    refused: it is made in the body, or it would belong to nothing.
    """
    path = os.path.abspath(os.fspath(path))
    if source is None:
        with open(path, encoding="utf-8") as file:
            source = file.read()
    code = compile(source, path, "exec")
    ran(source, [code])
    directory = os.path.dirname(path)
    stem = os.path.splitext(os.path.basename(path))[0]
    known = _brought.get(path, {})
    for name in known:
        sys.modules.pop(name, None)
    # A module another sketch brought in from its own directory would answer
    # for a module of the same name beside this one, so it is dropped too.
    for name in set().union(*_brought.values()):
        if not _inside(getattr(sys.modules.get(name), "__file__", None), directory):
            sys.modules.pop(name, None)

    module = types.ModuleType(f"sigil_sketch_{stem}_{next(_generation)}")
    module.__file__ = path
    before = set(sys.modules)
    # A class that looks itself up by module name, as a dataclass does,
    # needs the module to be findable while its body runs.
    sys.modules[module.__name__] = module
    added = directory not in sys.path
    if added:
        sys.path.insert(0, directory)
    top = owners.TopOfFile()
    try:
        with owners.At(top, None), _files.Within(path):
            exec(code, module.__dict__)
    except BaseException as problem:
        failed = {file: file for file in _files_of(problem) if file != path and os.path.isfile(file) and _inside(file, directory)}
        _brought[path] = {**known, **_from_beside(before, directory), **failed}
        raise
    finally:
        if added and directory in sys.path:
            sys.path.remove(directory)
        del sys.modules[module.__name__]
    _brought[path] = _from_beside(before, directory)
    read = _read(path, source, code)
    for beside in read.modules.values():
        ran(read.texts[beside.__file__], _codes(beside))
    sketch = declaring._from_namespace(module.__dict__, path)
    if sketch._is_function:
        top.refuse()
        sketch = replace(sketch, _read=read)
    return sketch


def _from_beside(before: set[str], directory: str) -> dict[str, str]:
    """The file of each module that was imported since there were those ``before``, by its name, where it is in a directory."""
    found = {name: getattr(sys.modules[name], "__file__", None) for name in set(sys.modules) - before}
    return {name: file for name, file in found.items() if _inside(file, directory)}


def _files_of(problem: BaseException | None) -> Iterator[str]:
    """The files that were being run as something was raised, and the one that could not be compiled where that was it."""
    while problem is not None:
        if isinstance(problem, SyntaxError) and problem.filename:
            yield problem.filename
        for frame, _ in traceback.walk_tb(problem.__traceback__):
            yield frame.f_code.co_filename
        problem = problem.__cause__ or problem.__context__


def _read(path: str, source: str, code: types.CodeType) -> declaring._Read:
    """What a file was read from, now that it was run and what it imports from beside itself is there."""
    modules = {name: sys.modules[name] for name in _brought[path] if (sys.modules[name].__file__ or "").endswith(".py")}
    texts = {path: source}
    for module in modules.values():
        with tokenize.open(module.__file__) as file:
            texts[module.__file__] = file.read()
    return declaring._Read(texts, code, modules)


def _codes(module: types.ModuleType) -> list[types.CodeType]:
    """The codes of the functions a module has by a name of its own, and those of the methods of its classes."""
    values = [value for value in vars(module).values() if getattr(value, "__module__", None) == module.__name__]
    values += [method for kind in values if isinstance(kind, type) for method in vars(kind).values()]
    return [value.__code__ for value in values if isinstance(value, types.FunctionType)]


def empty(**settings) -> Sketch:
    """A sketch whose class has no methods yet, in a namespace where a prompt can declare another."""
    namespace: dict = {"__name__": "sigil_sketch_prompt"}
    blank = type("Blank", (), {"__module__": namespace["__name__"], "__doc__": "A sketch that shows nothing."})
    namespace["Blank"] = declaring.sketch(**{"name": "sketch", **settings})(blank)
    return declaring._from_namespace(namespace)


def files(sketch: Sketch) -> set[str]:
    """The files whose change means the sketch should be read again."""
    if sketch.path is None:
        return set()
    return {sketch.path, *_brought.get(sketch.path, {}).values()}


def _inside(file: str | None, directory: str) -> bool:
    if not file:
        return False
    try:
        return os.path.commonpath([os.path.abspath(file), directory]) == directory
    except ValueError:
        return False
