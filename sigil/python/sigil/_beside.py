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

import ast
import datetime
import gc
import hashlib
import importlib
import importlib.util
import os
import re
import sys
import types
import typing
import weakref
from array import array
from collections import OrderedDict, defaultdict, deque, namedtuple
from collections.abc import Iterable, Iterator, Mapping
from decimal import Decimal
from enum import Enum
from fractions import Fraction
from functools import cached_property, lru_cache, partial
from importlib.machinery import ModuleSpec, PathFinder, SourceFileLoader
from pathlib import PurePath
from random import Random
from types import ModuleType
from typing import Any

from sigil.elements.stylesheet import Stylesheet
from ._handing import _attributes, _content
from ._native import Gradient, Image, Path, Pattern, Picture
from ._reports import ran

__all__ = ["Importing", "going_on", "text_of"]

#: What functools.cache and functools.lru_cache make of a function.
_Cached = type(lru_cache(len))
_PLAIN = frozenset({int, float, complex, str, bytes, bool, type(None)})
# What nothing can alter, and is not gone into.
_FIXED = (int, float, complex, str, bytes, type(None), type(Ellipsis), type(NotImplemented), range, slice, re.Pattern,
          datetime.date, datetime.time, datetime.timedelta, datetime.tzinfo, Decimal, Fraction, PurePath, Image, Gradient, Pattern)
# What says something of a class or a type, and holds nothing that could be another.
_SAID = (types.CodeType, types.GenericAlias, types.UnionType, types.MemberDescriptorType, types.GetSetDescriptorType,
         types.WrapperDescriptorType, types.MethodDescriptorType, types.ClassMethodDescriptorType, weakref.ref,
         type(namedtuple("One", "field").field))
_HOLDING = (list, tuple, deque, set, frozenset, dict, defaultdict, OrderedDict, types.MappingProxyType)

# What a text names that asks something of the disk, the clock or another program, and what finds a module by a name made
# at run time.
_ASKING = frozenset({"open", "load", "loadtxt", "genfromtxt", "fromfile", "memmap", "now", "today", "utcnow", "urandom", "environ",
                     "import_module"})
_ASKING_BY_ITSELF = frozenset({"open", "__file__", "__import__", "exec", "eval"})
_ASKED = frozenset({"os", "io", "pathlib", "glob", "shutil", "tempfile", "fileinput", "linecache", "importlib", "pkgutil", "runpy",
                    "subprocess", "multiprocessing", "threading", "socket", "http", "urllib", "sqlite3", "time"})
# How a text that names a file is told from any other, before the disk is asked.
_NAMES_A_FILE = re.compile(r"[^\n]{0,200}\.\w{1,8}")

# The flag of a class that was made as the program ran, as every one that is written in Python is.
_MADE_BY_A_STATEMENT = 1 << 9
# What stands in a note where something is met that is in it already, before which one that is.
_AGAIN = object()


class _Unknown(Exception):
    """Something cannot be looked into, so nothing can be told of whether it is as it was."""


def _where(name: str, directory: str) -> str | None:
    """The file that a module of a name is in where that is beside the sketch, whose directory is given."""
    base = os.path.join(directory, *name.split("."))
    return next((file for file in (os.path.join(base, "__init__.py"), base + ".py") if os.path.isfile(file)), None)


def _packages(name: str) -> list[str]:
    """The packages that a module is in, by its name."""
    parts = name.split(".")
    return [".".join(parts[:count]) for count in range(1, len(parts))]


class _Says:
    """What the text of a file says of what it rests on."""

    def __init__(self, text: str, name: str, file: str, directory: str) -> None:
        self._name, self._directory = name, directory
        self._package = name if os.path.basename(file) == "__init__.py" else name.rpartition(".")[0]
        #: Every module it may import, by its name, with the file beside the sketch that is, or ``None`` where it is none.
        self.imports: dict[str, str | None] = {}
        #: Those it may hold as a module, through which it reaches every module in them.
        self.entirely: set[str] = set()
        #: The names that it has from packages which are not beside the sketch, and gives nothing else.
        self.brought_in: set[str] = set()
        #: The names that it has from modules beside the sketch, and gives nothing else, each with the module and the name there.
        self.shared: dict[str, tuple[str, str]] = {}
        #: Whether it can be told from the text what the file rests on.
        self.is_told = True
        #: Whether it has the numbers by chance that all share begin at a place.
        self.seeds = False
        bound: set[str] = set()
        read: set[str] = set()
        for node in ast.walk(ast.parse(text, file)):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    first = alias.name.partition(".")[0]
                    self._import(alias.name, alias.asname or first)
                    self.entirely.add(first)
            elif isinstance(node, ast.ImportFrom):
                self._import_from(node)
            elif isinstance(node, ast.Name):
                (read if isinstance(node.ctx, ast.Load) else bound).add(node.id)
            elif isinstance(node, ast.Attribute):
                self.is_told = self.is_told and node.attr not in _ASKING
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                bound.add(node.name)
            elif isinstance(node, ast.Global):
                self.is_told = False
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and _NAMES_A_FILE.fullmatch(node.value):
                self.is_told = self.is_told and not any(os.path.isfile(os.path.join(folder, node.value))
                                                        for folder in (directory, os.path.dirname(file)))
            if isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", None)) == "seed":
                self.seeds = True
        self.is_told = self.is_told and not read & _ASKING_BY_ITSELF - bound
        self.brought_in -= bound
        self.shared = {name: there for name, there in self.shared.items() if name not in bound}

    def _import(self, module: str, name: str | None) -> bool:
        """Notes that a module may be imported, with the packages it is in, for a name; says whether it is beside the sketch."""
        # A file rests on nothing of a package by being in it.
        for each in (*(set(_packages(module)) - {self._name, self._package, *_packages(self._package)}), module):
            self.imports[each] = _where(each, self._directory)
        is_beside = any(self.imports.get(each) for each in (*_packages(module), module))
        if module.partition(".")[0] in _ASKED and not is_beside:
            self.is_told = False
        if name is not None and not is_beside:
            self.brought_in.add(name)
        return is_beside

    def _import_from(self, node: ast.ImportFrom) -> None:
        try:
            module = importlib.util.resolve_name("." * node.level + (node.module or ""), self._package) if node.level else node.module
        except ImportError:
            # Running it says what is wrong with it.
            return
        is_beside = self._import(module, None)
        for alias in node.names:
            if alias.name == "*":
                self.is_told = self.is_told and not is_beside
                continue
            part = f"{module}.{alias.name}"
            self.imports[part] = _where(part, self._directory)
            if self.imports[part]:
                self.entirely.add(part)
            elif is_beside:
                self.shared[alias.asname or alias.name] = module, alias.name
            else:
                self.brought_in.add(alias.asname or alias.name)
                self.is_told = self.is_told and alias.name not in _ASKING

    def rests_on(self, module: str) -> bool:
        """Whether the file imports a module, or holds a package that it is in."""
        return module in self.imports or any(module.startswith(each + ".") for each in self.entirely)

    def finds_the_same(self) -> bool:
        """Whether each import would find the file that it found."""
        return all(_where(name, self._directory) == file for name, file in self.imports.items())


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


def _is_of_sketch(kind: type) -> bool:
    return kind.__module__.startswith("sigil_sketch_")


def _lasts(value: Any, again: set[str]) -> bool:
    """Whether nothing can have altered a value, nor what is in it, and nothing of it is of a file that is run ``again``."""
    waiting, seen = [value], {}
    while waiting:
        each = waiting.pop()
        kind = type(each)
        # An object that is nothing but itself stands between what a function is given in order and by name.
        if kind in _PLAIN or kind is object or id(each) in seen:
            continue
        seen[id(each)] = each
        named = each if isinstance(each, type) else kind
        if named.__module__ in again or _is_of_sketch(named):
            return False
        if isinstance(each, (type, Enum, *_FIXED)) or _is_number(each):
            continue
        if kind.__module__ == "numpy" and kind.__name__ == "ndarray":
            if each.flags.writeable or each.dtype.hasobject:
                return False
            waiting += [] if each.base is None else [each.base]
        elif isinstance(each, (tuple, frozenset)):
            waiting += (*each, *(held for _, held in _attributes(each)))
        elif getattr(getattr(kind, "__dataclass_params__", None), "frozen", False):
            waiting += [held for _, held in _attributes(each)]
        else:
            return False
    return True


def _is_number(value: Any) -> bool:
    """Whether a value is a number of numpy's, the kind of one, or a function of numpy's over arrays."""
    kind = type(value)
    return kind.__module__.partition(".")[0] == "numpy" and (
        kind.__name__ == "ufunc" or "dtype" in kind.__name__.lower() or hasattr(value, "dtype") and not hasattr(value, "__setitem__"))


class _Held:
    """What the names at the top of a file hold, however deep, as a row of values that is like another where all of it is.

    It goes by what is there and not by which object that is, since a save
    may give a name the equal one that the version before had. Of what the
    file has from another beside the sketch it is known only that it has it still,
    since that one's own row has the rest.
    """

    def __init__(self, module: ModuleType, says: _Says, directory: str, modules: Mapping[str, ModuleType]) -> None:
        self._directory = directory
        self._noted: list[Any] = []
        self.caches: list[_Cached] = []
        # Whether each class that was met is of a file beside the sketch, and whether nothing of an object of it is hidden.
        self._beside: dict[type, bool] = {}
        self._open: dict[type, bool] = {}
        # Each thing that was met, by its identity, with where it stands among them; it is held, so that it stays known.
        self._seen: dict[int, tuple[int, Any]] = {}
        namespace = vars(module)
        self._brought_in = {id(namespace[name]) for name in says.brought_in if name in namespace}
        waiting: list[Any] = []
        for name, value in namespace.items():
            if name in says.shared:
                home, there = says.shared[name]
                self._noted.append(home in modules and vars(modules[home]).get(there, _AGAIN) is value)
            # Which parts of a package have been imported is no doing of its own.
            elif not _is_dunder(name) and not (isinstance(value, ModuleType) and value.__name__ == f"{module.__name__}.{name}"):
                waiting += (value, name)
        while waiting:
            waiting += [*self._note(waiting.pop())][::-1]
        del self._seen, self._brought_in

    @classmethod
    def of(cls, module: ModuleType, says: _Says, directory: str, modules: Mapping[str, ModuleType]) -> _Held | None:
        """What a module holds, or ``None`` where something in it cannot be looked into."""
        try:
            return cls(module, says, directory, modules)
        except _Unknown:
            return None

    def is_like(self, other: _Held) -> bool:
        return len(self._noted) == len(other._noted) and all(map(_are_alike, self._noted, other._noted))

    def _note(self, each: Any) -> Iterable[Any]:
        """Notes one thing, and answers what is in it."""
        kind = type(each)
        if kind in _PLAIN:
            self._noted.append(each)
            return ()
        if id(each) in self._seen:
            self._noted += (_AGAIN, self._seen[id(each)][0])
            return ()
        self._seen[id(each)] = len(self._seen), each
        if id(each) in self._brought_in:
            self._noted.append(each)
            return ()
        if (kind is tuple or kind is list) and _PLAIN.issuperset(map(type, each)):
            self._noted += (each,) if kind is tuple else (kind, tuple(each), [*map(type, each)])
            return ()
        if isinstance(each, (*_FIXED, *_SAID)) or _is_number(each) or kind.__module__ in ("typing", "_typing"):
            self._noted.append(each)
            return ()
        if kind in _HOLDING or kind in self._open:
            self._noted.append(self._titled(kind))
            return self._note_parts(each)
        if isinstance(each, ModuleType):
            self._noted.append(each.__name__)
            return ()
        if isinstance(each, type):
            return self._note_class(each)
        self._noted.append(self._titled(kind))
        if isinstance(each, types.FunctionType):
            self._noted.append(each.__code__)
            return (*(each.__defaults__ or ()), *(each.__kwdefaults__ or {}).items(), *map(_content, each.__closure__ or ()),
                    *vars(each).items())
        if isinstance(each, _Cached):
            self.caches.append(each)
            return each.__wrapped__,
        if isinstance(each, partial):
            return each.func, *each.args, *each.keywords.items()
        if isinstance(each, types.MethodType):
            return each.__func__, each.__self__
        if isinstance(each, types.BuiltinFunctionType):
            self._noted.append(each.__name__)
            return each.__self__,
        if isinstance(each, property):
            return each.fget, each.fset, each.fdel
        if isinstance(each, (classmethod, staticmethod)):
            return each.__func__,
        if isinstance(each, cached_property):
            return each.func,
        if isinstance(each, Enum):
            return each._name_, each._value_
        if isinstance(each, Path):
            copy = Path()
            copy.extend(each)
            self._noted.append(copy)
            return ()
        if isinstance(each, Picture):
            self._noted.append(each.copy())
            return ()
        if isinstance(each, (bytearray, array)) or kind.__module__ == "numpy" and kind.__name__ == "ndarray":
            return self._note_numbers(each)
        if isinstance(each, Stylesheet):
            # What it finds its rules by is worked out where it is first asked for them.
            return each.rules,
        if kind is Random:
            self._noted.append(each.getstate())
            return ()
        return self._note_parts(each)

    def _note_parts(self, each: Any) -> Iterable[Any]:
        kind = type(each)
        if kind not in self._open:
            self._open[kind] = all(home in (*_HOLDING, object, types.SimpleNamespace) or self._is_beside(home) or _is_written_in_python(home)
                                   for home in kind.__mro__)
        if not self._open[kind]:
            raise _Unknown
        parts: list[Any] = []
        if isinstance(each, _HOLDING):
            self._noted.append(len(each))
            parts += [part for pair in each.items() for part in pair] if isinstance(each, (dict, types.MappingProxyType)) else each
        if kind not in _HOLDING:
            # An object of a class that was run again has them in another order.
            held = sorted(_attributes(each), key=lambda pair: pair[0])
            self._noted.append(len(held))
            parts += [part for pair in held for part in pair]
        return parts

    def _note_numbers(self, each: Any) -> Iterable[Any]:
        if getattr(getattr(each, "dtype", None), "hasobject", False):
            raise _Unknown
        said = str(getattr(each, "dtype", getattr(each, "typecode", ""))), getattr(each, "shape", len(each))
        self._noted += (said, hashlib.sha256(bytes(each) if isinstance(each, bytearray) else each.tobytes()).digest())
        return ()

    def _note_class(self, kind: type) -> Iterable[Any]:
        """A class of a file beside the sketch has what it says of itself; of any other it is known which it is."""
        self._noted.append(self._titled(kind))
        if not self._is_beside(kind):
            return ()
        self._noted.append(tuple([each.__qualname__ for each in kind.__mro__]))
        if issubclass(kind, Enum):
            return [part for name, member in kind.__members__.items() for part in (name, member._value_)]
        # One that was given new code has it in another order. What Python and the module abc keep in a class is their own affair.
        return [part for name, value in sorted(vars(kind).items()) for part in (name, value)
                if name != "_abc_impl" and (isinstance(value, types.FunctionType) and "annotate" not in name or not _is_dunder(name))]

    def _titled(self, kind: type) -> type | str:
        """A class, by its name where it is one of a sketch's: that of the version before goes on in the place of the new one."""
        return f"{kind.__module__}.{kind.__qualname__}" if self._is_beside(kind) else kind

    def _is_beside(self, kind: type) -> bool:
        if kind not in self._beside:
            self._beside[kind] = _is_of_sketch(kind) or _where(kind.__module__, self._directory) is not None
        return self._beside[kind]


def _is_dunder(name: str) -> bool:
    return name[:2] == "__" == name[-2:]


def _is_written_in_python(kind: type) -> bool:
    """Whether all that an object of a class has by that class are attributes, which one written in another language may hide."""
    # Some that are not say that they are of a module which is.
    return bool(kind.__flags__ & _MADE_BY_A_STATEMENT) and (
        getattr(sys.modules.get(kind.__module__), "__file__", None) or "").endswith(".py")


def _are_alike(one: Any, other: Any) -> bool:
    if one is other:
        return True
    try:
        return type(one) is type(other) and bool(one == other)
    except Exception:
        return False
