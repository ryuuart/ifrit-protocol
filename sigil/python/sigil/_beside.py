"""The files beside a sketch: which of their modules go on over a save, and which are run again.

A save of one file leaves the others as they are, so the module of a file
that nobody edited goes on, with its constants and with what
``functools.cache`` keeps in it. What is kept so is the module itself.

- *What identifies it*: the name it is imported by, and the text it was run from.
- *What makes it stale*: another text in its file; a file that it imports,
  directly or through others, being run again; an import of its that would
  find another file now, or that was not made as the files were read; and
  anything at its top that is no longer what it was as that had run, such as a
  table that the body of the sketch fills. What cannot be told of is stale
  as well: a top that holds something nobody can look into, a text that
  imports by a name made at run time, binds a name of its top anew with
  ``global``, or asks the disk, the clock or another program for something,
  and a top that an edited file, by its text, will alter something of. A font
  registered since makes each stale, and so do another picture, solid or video in a
  file that this package read, and an edit of a file that has
  a setting of another package be otherwise. Where a file goes by what all the others
  did, as chance from a common seed and the subclasses of a class do, none goes on.
- *How long it lives*: as long as the version of the sketch it is in, and from
  that into the next one that imports it. Whoever reads the file outright, as
  a restart does, has every file run.

An answer that ``functools.cache`` keeps is stale by itself. It stays where
neither it nor what it was asked with can have been altered: a number, a
text, a picture, a tuple or a frozen object of those. A list may have been
added to by whoever was given it, and a function or a class of a file that is run
again answers otherwise under the same name, so such an answer is
worked out anew. So is each of a file that has to do with something which a function
alters, since that may have been otherwise for a time. The version before has its answers again if it is to go on.
"""

from __future__ import annotations

import gc
import importlib
import importlib.util
import os
import sys
from collections.abc import Iterator, Mapping
from importlib.machinery import ModuleSpec, PathFinder, SourceFileLoader
from types import ModuleType
from typing import Any

from . import _files
from ._reports import ran
from ._rests import _Says, _where
from ._tops import _Cached, _Held, _lasts
from .sketch import _Read
from .text import _revision

__all__ = ["Importing", "brought_in", "going_on", "loader_of", "outside", "text_of"]


class _Beside(SourceFileLoader):
    """Runs a file beside a sketch and notes what that left at its top, or has the module that it was go on.

    What is run is the text of the file as it is now, and not what Python
    keeps of it compiled, which goes by the second a file was written in.
    """

    def __init__(self, name: str, file: str, directory: str, goes_on: ModuleType | None) -> None:
        super().__init__(name, file)
        self._directory, self._goes_on = directory, goes_on
        before = None if goes_on is None else loader_of(goes_on)
        self.read: bytes = b"" if before is None else before.read
        self.text: str = "" if before is None else before.text
        self.says: _Says | None = None if before is None else before.says
        self._held: _Held | None = None if before is None else before._held
        self._outside: tuple[int, int] = (0, 0) if before is None else before._outside

    def create_module(self, spec: ModuleSpec) -> ModuleType | None:
        return self._goes_on

    def exec_module(self, module: ModuleType) -> None:
        if self._goes_on is not None:
            present = dict(vars(module))
            # What it imported is imported by it still, each of which goes on too.
            for name, file in self.says.imports.items():
                if file is not None:
                    importlib.import_module(name)
            # A package may give a name of its own to what stands in the place of a part of it.
            vars(module).update(present)
            return
        self.read, self._outside = self.get_data(self.path), outside()
        self.text = importlib.util.decode_source(self.read)
        code = compile(self.text, self.path, "exec", dont_inherit=True)
        ran(self.text, [code])
        exec(code, vars(module))
        self.says = _Says(self.text, self.name, self.path, self._directory)
        self._held = _Held.of(module, self.says, self._directory, sys.modules)

    def edited(self) -> str | None:
        """The text its file has now, where that is another than was run; one that cannot be read has none."""
        try:
            read = self.get_data(self.path)
            return None if read == self.read else importlib.util.decode_source(read)
        except (OSError, SyntaxError, UnicodeError):
            return ""

    def held_as_before(self, module: ModuleType, modules: Mapping[str, ModuleType]) -> _Held | None:
        """What the module holds, where that is what running its file would make of it if every module it imports is, those
        being among ``modules``; or ``None``."""
        if self.says is None or self._held is None or not self.says.is_told or not self.says.finds_the_same():
            return None
        if self._outside != outside() or _where(self.name, self._directory) != self.path:
            return None
        held = _Held.of(module, self.says, self._directory, modules)
        return held if held is not None and held.is_like(self._held) else None


def outside() -> tuple[int, int]:
    """What says that a text may be measured otherwise now, as another font has it, or a picture be another in its file."""
    return _revision(), _files.revision(look=False)


def loader_of(module: ModuleType) -> _Beside | None:
    """What ran a module, where that is one of the files beside a sketch."""
    loader = getattr(getattr(module, "__spec__", None), "loader", None)
    return loader if isinstance(loader, _Beside) else None


def text_of(module: ModuleType) -> str:
    """The text that a module of a file beside a sketch was run from."""
    loader = loader_of(module)
    if loader is not None:
        return loader.text
    with open(module.__file__, "rb") as file:
        return importlib.util.decode_source(file.read())


class Importing:
    """While it is open, what is imported from the directory of a sketch is run by :class:`_Beside`, but for the modules that go on."""

    def __init__(self, directory: str, modules: Mapping[str, ModuleType]) -> None:
        self._directory, self._modules = directory, modules

    def __enter__(self) -> None:
        sys.meta_path.insert(0, self)

    def __exit__(self, *raised: object) -> None:
        sys.meta_path.remove(self)

    def find_spec(self, name: str, path: Any = None, target: ModuleType | None = None) -> ModuleSpec | None:
        file = _where(name, self._directory)
        found = None if file is None else PathFinder.find_spec(name, path, target)
        # What another folder that Python looks in has under the name comes first where that does.
        if found is None or type(found.loader) is not SourceFileLoader or found.origin != file:
            return None
        return importlib.util.spec_from_file_location(name, file, loader=_Beside(name, file, self._directory, self._modules.get(name)))


def brought_in(read: _Read, path: str) -> dict[str, set[str]]:
    """The names at the top of each file of a version of a sketch that it has from packages which are not beside the sketch."""
    directory = os.path.dirname(path)
    names = {path: "", **{module.__file__: name for name, module in read.modules.items()}}
    return {file: _Says(text, names[file], file, directory).brought_in for file, text in read.texts.items()}


def going_on(running: _Read, source: str, path: str) -> tuple[dict[str, ModuleType], list[tuple[dict, list]]]:
    """Which modules of a version of a sketch go on in the next, whose own file at ``path`` says ``source``; and their answers.

    Those are what each function that keeps its answers is to have of them,
    as the table it has them in and the pairs that stay.
    """
    directory, modules = os.path.dirname(path), running.modules
    loaders = {name: loader for name, module in modules.items() if (loader := loader_of(module)) is not None}
    says = {name: loader.says for name, loader in loaders.items() if loader.says is not None}
    before = {"": _Says(running.texts[path], "", path, directory), **says}
    texts = {name: text for name in says if (text := loaders[name].edited()) is not None}
    saved = {} if source == running.texts[path] else {"": _Says(source, "", path, directory)}
    for name, text in texts.items():
        try:
            saved[name] = _Says(text, name, loaders[name].path, directory)
        except (SyntaxError, ValueError):
            # Nothing of it is run, and importing it says what is wrong with it.
            saved[name] = _Says("", name, loaders[name].path, directory)
    if any(each.gathers for each in (*before.values(), *saved.values())) or any(saved[name].sets or before[name].sets for name in saved):
        return {}, []
    _files.revision()
    # A file that was imported only later, as a function ran, is known to nobody, and so is whether it was edited.
    held = {name: loaders[name].held_as_before(modules[name], modules) for name in says.keys() - texts.keys()
            if all(file is None or each in modules for each, file in says[name].imports.items())}
    again = {name for name in modules if held.get(name) is None} | _altered(saved, says)
    otherwise = _resting_on(_altered(before, says), says)
    while True:
        again = _resting_on(again, says)
        going, answers = modules.keys() - again, []
        for name in sorted(going):
            for cached in held[name].caches:
                table = _table(cached)
                if table is None:
                    again.add(name)
                    break
                staying = [] if name in otherwise else [pair for pair in table.items() if _lasts(pair, again)]
                # One that never answers anything is called for what it does.
                answers.append((table, staying if any(answer is not None for _, answer in staying) else []))
        if going.isdisjoint(again):
            return {name: module for name, module in modules.items() if name in going}, answers


def _resting_on(names: set[str], says: Mapping[str, _Says]) -> set[str]:
    """Some modules, with every one that imports one of them, directly or through others."""
    found, waiting = {*names}, [*names]
    while waiting:
        name = waiting.pop()
        further = {each for each in says.keys() - found if says[each].rests_on(name)}
        found |= further
        waiting += further
    return found


def _altered(altering: Mapping[str, _Says], says: Mapping[str, _Says]) -> set[str]:
    """The modules that some files alter something of, by their texts."""
    return {module for each in altering.values() for there in each.alters for module in _homes(*there, says)}


def _homes(module: str, name: str | None, says: Mapping[str, _Says]) -> Iterator[str]:
    """The modules that have what is under a name in one, as each has it from the next, up to the one that made it."""
    passed: set[tuple[str, str | None]] = set()
    while module in says and (module, name) not in passed:
        yield module
        passed.add((module, name))
        module, name = says[module].shared.get(name, (module, name))


def _table(cached: _Cached) -> dict | None:
    """What a function that keeps its answers has them in, or ``None`` where that cannot be told."""
    # workaround: functools has no way to ask what a function answered nor to let go of one answer alone. The dictionary
    # that functools.cache has its answers in, by what they were asked with, is one of the things that the function
    # refers to. That of a cache of a bounded size holds a chain besides, which nothing can look into.
    if cached.cache_parameters()["maxsize"] is not None:
        return {} if not cached.cache_info().currsize else None
    found = [each for each in gc.get_referents(cached) if type(each) is dict and each is not vars(cached)]
    return found[0] if len(found) == 1 and len(found[0]) == cached.cache_info().currsize else None
