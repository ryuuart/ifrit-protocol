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
  as well: a top that holds something nobody can look into, and a text that
  imports by a name made at run time, binds a name of its top anew with
  ``global``, or asks the disk, the clock or another program for something.
- *How long it lives*: as long as the version of the sketch it is in, and from
  that into the next one that imports it. Whoever reads the file outright, as
  a restart does, has every file run.

An answer that ``functools.cache`` keeps is stale by itself. It stays where
neither it nor what it was asked with can have been altered: a number, a
text, a picture, a tuple or a frozen object of those. A list may have been
added to by whoever was given it, and a function or a class of a file that is run
again answers otherwise under the same name, so such an answer is
worked out anew. The version before has its answers again if it is to go on.
"""

from __future__ import annotations

import gc
import importlib
import importlib.util
import os
import sys
from collections.abc import Mapping
from importlib.machinery import ModuleSpec, PathFinder, SourceFileLoader
from types import ModuleType
from typing import Any

from ._reports import ran
from ._rests import _Says, _where
from ._tops import _Cached, _Held, _lasts
from .sketch import _Read

__all__ = ["Importing", "brought_in", "going_on", "text_of"]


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
        self.read = self.get_data(self.path)
        self.text = importlib.util.decode_source(self.read)
        code = compile(self.text, self.path, "exec", dont_inherit=True)
        ran(self.text, [code])
        exec(code, vars(module))
        self.says = _Says(self.text, self.name, self.path, self._directory)
        self._held = _Held.of(module, self.says, self._directory, sys.modules)

    def held_as_before(self, module: ModuleType, modules: Mapping[str, ModuleType]) -> _Held | None:
        """What the module holds, where that is what running its file would make of it if every module it imports is, those
        being among ``modules``; or ``None``."""
        if self.says is None or self._held is None or not self.says.is_told or not self.says.finds_the_same():
            return None
        try:
            if self.get_data(self.path) != self.read or _where(self.name, self._directory) != self.path:
                return None
        except OSError:
            return None
        held = _Held.of(module, self.says, self._directory, modules)
        return held if held is not None and held.is_like(self._held) else None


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


def going_on(modules: Mapping[str, ModuleType], source: str, path: str) -> tuple[dict[str, ModuleType], list[tuple[dict, list]]]:
    """Which modules of a version of a sketch go on in the next, whose own file at ``path`` says ``source``; and their answers.

    Those are what each function that keeps its answers is to have of them,
    as the table it has them in and the pairs that stay.
    """
    directory = os.path.dirname(path)
    loaders = {name: loader for name, module in modules.items() if (loader := loader_of(module)) is not None}
    said = [loader.says for loader in loaders.values() if loader.says is not None]
    # Where all draw from one row of numbers, what each has goes by what the others took before it.
    if _Says(source, "", path, directory).seeds or any(each.seeds for each in said):
        return {}, []
    # A file that was imported only later, as a function ran, is known to nobody, and so is whether it was edited.
    held = {name: loader.held_as_before(modules[name], modules) for name, loader in loaders.items()
            if loader.says is not None and all(file is None or each in modules for each, file in loader.says.imports.items())}
    again = {name for name in modules if held.get(name) is None}
    while True:
        waiting = [*again]
        while waiting:
            edited = waiting.pop()
            further = {name for name in modules.keys() - again if loaders[name].says.rests_on(edited)}
            again |= further
            waiting += further
        going, answers = modules.keys() - again, []
        for name in sorted(going):
            for cached in held[name].caches:
                table = _table(cached)
                if table is None:
                    again.add(name)
                    break
                staying = [(asked, answer) for asked, answer in table.items() if _lasts((asked, answer), again)]
                # One that never answers anything is called for what it does.
                answers.append((table, staying if any(answer is not None for _, answer in staying) else []))
        if len(modules) - len(again) == len(going):
            return {name: module for name, module in modules.items() if name in going}, answers


def _table(cached: _Cached) -> dict | None:
    """What a function that keeps its answers has them in, or ``None`` where that cannot be told."""
    # workaround: functools has no way to ask what a function answered nor to let go of one answer alone. The dictionary
    # that functools.cache has its answers in, by what they were asked with, is one of the things that the function
    # refers to. That of a cache of a bounded size holds a chain besides, which nothing can look into.
    if cached.cache_parameters()["maxsize"] is not None:
        return {} if not cached.cache_info().currsize else None
    found = [each for each in gc.get_referents(cached) if type(each) is dict and each is not vars(cached)]
    return found[0] if len(found) == 1 and len(found[0]) == cached.cache_info().currsize else None
