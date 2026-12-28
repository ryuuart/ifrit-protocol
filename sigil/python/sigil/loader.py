"""Reading a sketch out of a Python file.

Each read runs the file in a namespace of its own, so reading a file again
after an edit gives a sketch that owes nothing to the one before it; a
live host then gives the running sketch that new code, for which a sketch
keeps the text it was read from. The modules a sketch imports from beside
itself are run afresh too, but where the version that is running is given:
then those that nobody edited go on, as :mod:`sigil._beside` tells.
"""

from __future__ import annotations

import itertools
import os
import sys
import traceback
import types
from collections.abc import Iterable, Iterator
from dataclasses import replace

from sigil.signals import owner as owners
from . import _beside, _files
from . import sketch as declaring
from ._reports import ran
from .sketch import Sketch

__all__ = ["load", "empty", "files"]

_generation = itertools.count(1)
# For each sketch file, the modules its last read brought in from its own
# directory, which the next read of any drops so they are imported anew: the file of
# each by the module's name. Of a read that failed, those of the read before
# are among them, and the file it failed in, by its path, since no module came
# of that.
_brought: dict[str, dict[str, str]] = {}


def load(path: str | os.PathLike, source: str | None = None, *, after: Sketch | None = None) -> Sketch:
    """The sketch a file declares. Raises whatever running the file raises.

    With ``source``, the sketch that text would declare were it the file's:
    the file is not opened and need not exist, and what the text imports
    from beside itself is looked for in the file's directory.

    With ``after``, the version of the sketch that is running, a file beside
    it is run again only where it was edited, or what it rests on was; any
    other stays the module that it was. Where the file cannot be run, that
    version has all that it had. Without it every file is run.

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
    running = None if after is None or after.path != path else after._read
    going = {}
    if running is not None:
        # A package of it that goes on is to let go of its parts too, and another sketch may have been read since.
        running.bring_back()
        going = _going_on(running, source, path)
    # A module that any sketch brought in would answer for one of the same name beside this one. Those of a version
    # that was put back are there again, whatever was read since.
    _let_go({*known, *set().union(*_brought.values()), *(() if running is None else running.modules),
             *(name for name, module in [*sys.modules.items()] if _beside.loader_of(module) is not None)})

    module = types.ModuleType(f"sigil_sketch_{stem}_{next(_generation)}")
    module.__file__ = path
    before = set(sys.modules)
    # A class that looks itself up by module name, as a dataclass does,
    # needs the module to be findable while its body runs.
    sys.modules[module.__name__] = module
    added = directory not in sys.path
    if added:
        sys.path.insert(0, directory)
    top, outside = owners.TopOfFile(), _beside.outside()
    try:
        with owners.At(top, None), _files.Within(path), _beside.Importing(directory, going):
            exec(code, module.__dict__)
    except BaseException as problem:
        failed = {file: file for file in _files_of(problem) if file != path and os.path.isfile(file) and _inside(file, directory)}
        _brought[path] = {**known, **_from_beside(before, directory), **failed}
        if running is not None:
            running.bring_back()
        raise
    finally:
        if added and directory in sys.path:
            sys.path.remove(directory)
        del sys.modules[module.__name__]
    _brought[path] = _from_beside(before, directory)
    if going and _beside.outside() != outside:
        # What goes on was measured before the font was there that this version registers.
        running.bring_back()
        return load(path, source)
    sketch = replace(declaring._from_namespace(module.__dict__, path), _read=_read(path, source, code))
    if sketch._is_function:
        top.refuse()
    return sketch


def _going_on(running: declaring._Read, source: str, path: str) -> dict[str, types.ModuleType]:
    """The modules of the running version that the next one goes on with, ready for that to import."""
    going, answers = _beside.going_on(running, source, path)
    for table, staying in answers:
        running.answers.append((table, dict(table)))
        table.clear()
        table.update(staying)
    return going


def _let_go(names: Iterable[str]) -> None:
    """Has no import answered by the modules of some names, nor by the packages they are parts of."""
    modules = {name: module for name in names if (module := sys.modules.get(name)) is not None}
    for name, module in modules.items():
        package, _, part = name.rpartition(".")
        holder = sys.modules.get(package)
        if holder is not None and vars(holder).get(part) is module:
            delattr(holder, part)
    for name in modules:
        del sys.modules[name]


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
    texts = {path: source, **{module.__file__: _beside.text_of(module) for module in modules.values()}}
    return declaring._Read(texts, code, modules)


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
