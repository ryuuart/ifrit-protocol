"""What the names at the top of a file hold, as values that another time can be compared with, and what nothing can alter."""

from __future__ import annotations

import datetime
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
_HOLDING = (list, tuple, deque, set, frozenset, dict, defaultdict, OrderedDict, types.MappingProxyType)

# The flag of a class that was made as the program ran, as every one that is written in Python is.
_MADE_BY_A_STATEMENT = 1 << 9
# What stands in a note where something is met that is in it already, before which one that is.
_AGAIN = object()


class _Unknown(Exception):
    """Something cannot be looked into, so nothing can be told of whether it is as it was."""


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
