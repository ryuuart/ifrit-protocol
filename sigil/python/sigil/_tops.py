"""What the names at the top of a file hold, as values that another time can be compared with, and what nothing can alter."""

from __future__ import annotations

import datetime
import gc
import hashlib
import re
import sys
import types
import typing
import weakref
from array import array
from collections import OrderedDict, defaultdict, deque, namedtuple
from collections.abc import Iterable, Mapping
from decimal import Decimal
from enum import Enum
from fractions import Fraction
from functools import cached_property, lru_cache, partial
from pathlib import PurePath
from random import Random
from types import ModuleType
from typing import Any

from sigil.elements.stylesheet import Stylesheet
from ._handing import _attributes, _content
from ._native import Gradient, Image, Path, Pattern, Picture
from ._rests import _Says, _where

__all__ = ["_Cached", "_Held", "_lasts"]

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
# Those that hold others, each before what it is made of, by which it is gone through whatever a class made of it says.
_HOLDING = (defaultdict, OrderedDict, dict, list, tuple, deque, set, frozenset)
# Where a class made of what cannot be altered comes from that can be altered no more than that.
_FIXED_IN = frozenset({"datetime", "pathlib", "zoneinfo", "sigil"})
# What Python itself puts at the top of a file.
_GIVEN = frozenset({*dir(ModuleType("module")), "__file__", "__cached__", "__path__", "__builtins__", "__annotations__", "__annotate__",
                    "__annotations_cache__", "__conditional_annotations__", "__warningregistry__"})
# What a class says that is asked before what an object holds.
_ASKED_FIRST = frozenset({"__getattribute__", "__class__"})

# The flag of a class that was made as the program ran, as every one that is written in Python is.
_MADE_BY_A_STATEMENT = 1 << 9
# What one attribute takes of an object.
_A_REFERENCE = tuple.__itemsize__
# What stands in a note where something is met that is in it already, before which one that is.
_AGAIN = object()


class _Unknown(Exception):
    """Something cannot be looked into, so nothing can be told of whether it is as it was."""


def _is_of_sketch(kind: type) -> bool:
    return kind.__module__.startswith("sigil_sketch_")


def _is_known(kind: type) -> bool:
    """Whether a class is what its module has under its name, and not one that a function made."""
    found: Any = sys.modules.get(kind.__module__)
    for part in kind.__qualname__.split("."):
        found = getattr(found, part, None)
    return found is kind


def _is_fixed(kind: type) -> bool:
    """Whether nothing can alter an object of a class, by the class alone. One made by an author may hold more than what it is made of."""
    return kind in _FIXED or issubclass(kind, _FIXED) and kind.__module__.partition(".")[0] in _FIXED_IN


def _lasts(value: Any, again: set[str]) -> bool:
    """Whether nothing can have altered a value, nor what is in it, and nothing of it is of a file that is run ``again``."""
    try:
        return _is_lasting(value, again)
    except Exception:
        # What an author's class says of itself may raise anything.
        return False


def _is_lasting(value: Any, again: set[str]) -> bool:
    waiting, seen = [value], {}
    while waiting:
        each = waiting.pop()
        kind = type(each)
        # An object that is nothing but itself stands between what a function is given in order and by name.
        if kind in _PLAIN or kind is object or id(each) in seen:
            continue
        seen[id(each)] = each
        is_class = issubclass(kind, type)
        named = each if is_class else kind
        if named.__module__ in again or _is_of_sketch(named):
            return False
        if is_class and not _is_known(each):
            return False
        if is_class or issubclass(kind, Enum) or _is_fixed(kind) or _is_number(each):
            continue
        if kind.__module__ == "numpy" and kind.__name__ == "ndarray":
            if each.flags.writeable or each.dtype.hasobject:
                return False
            waiting += [] if each.base is None else [each.base]
        elif issubclass(kind, (tuple, frozenset)):
            waiting += (*_items(each), *(held for _, held in _attributes(each)))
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
            elif name not in _GIVEN and not (issubclass(type(value), ModuleType) and value.__name__ == f"{module.__name__}.{name}"):
                waiting += (value, name)
        while waiting:
            waiting += [*self._note(waiting.pop())][::-1]
        del self._seen, self._brought_in

    @classmethod
    def of(cls, module: ModuleType, says: _Says, directory: str, modules: Mapping[str, ModuleType]) -> _Held | None:
        """What a module holds, or ``None`` where something in it cannot be looked into."""
        try:
            return cls(module, says, directory, modules)
        except Exception:
            # What an author's class says of itself may raise anything, and that is no fault of the file.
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
            self._noted += (kind, tuple(each), [*map(type, each)])
            return ()
        if _is_fixed(kind) or issubclass(kind, _SAID) or _is_number(each) or kind.__module__ in ("typing", "_typing"):
            self._noted.append(each)
            return ()
        if kind in _HOLDING or kind in self._open:
            self._noted.append(self._titled(kind))
            return self._note_parts(each)
        if issubclass(kind, ModuleType):
            self._noted.append(each.__name__)
            return ()
        if issubclass(kind, type):
            return self._note_class(each)
        self._noted.append(self._titled(kind))
        if kind is types.MappingProxyType:
            return gc.get_referents(each)
        if kind is types.FunctionType:
            self._noted.append(each.__code__)
            return (*(each.__defaults__ or ()), *(each.__kwdefaults__ or {}).items(), *map(_content, each.__closure__ or ()),
                    *vars(each).items())
        if kind is _Cached:
            self.caches.append(each)
            return each.__wrapped__,
        if issubclass(kind, partial):
            return each.func, *each.args, *each.keywords.items(), *vars(each).items()
        if kind is types.MethodType:
            return each.__func__, each.__self__
        if kind is types.BuiltinFunctionType:
            self._noted.append(each.__name__)
            return each.__self__,
        if issubclass(kind, property):
            return each.fget, each.fset, each.fdel
        if issubclass(kind, (classmethod, staticmethod)):
            return each.__func__,
        if issubclass(kind, cached_property):
            return each.func,
        if issubclass(kind, Enum):
            return each._name_, each._value_
        if issubclass(kind, Path):
            copy = Path()
            copy.extend(each)
            self._noted.append(copy)
            return ()
        if issubclass(kind, Picture):
            self._noted.append(each.copy())
            return ()
        if kind is bytearray or kind is array or kind.__module__ == "numpy" and kind.__name__ == "ndarray":
            return self._note_numbers(each)
        if issubclass(kind, Stylesheet):
            # What it finds its rules by is worked out where it is first asked for them.
            return each.rules,
        if kind is Random:
            self._noted.append(each.getstate())
            return ()
        return self._note_parts(each)

    def _note_parts(self, each: Any) -> Iterable[Any]:
        kind = type(each)
        if kind not in self._open:
            self._open[kind] = all(home in (*_HOLDING, object, types.SimpleNamespace) or (self._is_beside(home) or _is_of_a_file(home))
                                   and _hides_nothing(home) for home in kind.__mro__)
        if not self._open[kind]:
            raise _Unknown
        parts: list[Any] = []
        if issubclass(kind, _HOLDING):
            parts += _items(each)
            self._noted.append(len(parts))
            if issubclass(kind, deque):
                self._noted.append(deque.maxlen.__get__(each))
            elif issubclass(kind, defaultdict):
                parts.append(defaultdict.default_factory.__get__(each))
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
        """A class of a file beside the sketch, or one that a function made, has what it says of itself; of any other it is known which it is."""
        self._noted.append(self._titled(kind))
        if not self._is_beside(kind) and _is_known(kind):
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


def _items(each: Any) -> list[Any]:
    """What a list or the like holds, or a dictionary the pairs of, one after another, without asking a class made of it."""
    kind = next(kind for kind in _HOLDING if issubclass(type(each), kind))
    return [part for pair in kind.items(each) for part in pair] if issubclass(kind, dict) else [*kind.__iter__(each)]


def _is_of_a_file(kind: type) -> bool:
    return bool(kind.__flags__ & _MADE_BY_A_STATEMENT) and (
        getattr(sys.modules.get(kind.__module__), "__file__", None) or "").endswith(".py")


def _hides_nothing(kind: type) -> bool:
    """Whether all that an object of a class has by that class are attributes, and asking for them calls nothing of an author's.

    A class written in another language may say that it is of a file, and has
    room in its objects then for more than it has names for.
    """
    said = vars(kind)
    room = kind.__basicsize__ - kind.__base__.__basicsize__
    names = sum(isinstance(value, types.MemberDescriptorType) for value in said.values()) + ("__dict__" in said) + ("__weakref__" in said)
    return (room <= names * _A_REFERENCE and _ASKED_FIRST.isdisjoint(said)
            and isinstance(said.get("__dict__"), (types.NoneType, types.GetSetDescriptorType)))


def _are_alike(one: Any, other: Any) -> bool:
    if one is other:
        return True
    try:
        return type(one) is type(other) and bool(one == other)
    except Exception:
        return False
