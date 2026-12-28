"""What a sketch holds as its file is saved, to be put back where the new version fails.

A new version works on the very lists, signals and things of the one before
it, or on objects that were handed on to it, and on what the files beside the
sketch hold that nobody edited. One that fails, as a file of it runs, in its body or in
its first frame, may have altered them by then, and the version before is to go
on as if it had never been: :class:`Kept` notes all that the code of the
sketch can reach, and puts it back.

That is what the names at the top of its files hold, but for those they import
from other packages, and what the functions
that its bodies gave to be called later do: signals, things, lists,
dictionaries, sets, deques, arrays, and the attributes of the objects and
classes of the sketch's own, however deep. An object of another package, a
path that was drawn on, and
one that is gone through once, such as a generator, is as it was left; so is one of
the sketch's own that raises as it is looked into. A sketch that is a class gave
nothing to be called later, and what its own object holds is as it was left too.
"""

from __future__ import annotations

import gc
import types
from collections import OrderedDict, deque
from collections.abc import Callable, Iterable
from enum import Enum
from functools import partial
from operator import is_
from random import Random
from typing import Any

from sigil.elements.thing import Thing
from sigil.signals import Computed, Signal
from sigil.signals.owner import Owner
from ._handing import _attributes, _content

__all__ = ["Kept"]


class Kept:
    """What a running sketch holds now."""

    def __init__(self, outermost: Owner | None, files: Iterable[tuple[dict[str, Any], set[str]]]) -> None:
        """``files`` are the namespace of each file of the sketch, with the names in it that are of other packages."""
        files = [*files]
        self._globals = {id(namespace) for namespace, _ in files}
        self._modules = {namespace.get("__name__") for namespace, _ in files}
        # What puts back each thing that holds others, and then what tells those who read it.
        self._back: list[Callable[[], object]] = []
        self._tell: list[Callable[[], object]] = []
        self._waiting: list[Any] = []
        for namespace, brought_in in files:
            self._back.append(partial(_fill, namespace, [*namespace.items()]))
            self._waiting += [value for name, value in namespace.items() if name not in brought_in]
        if outermost is not None:
            self._own(outermost)
        # Held, so that no other object is taken for one of them.
        self._seen: dict[int, Any] = {}
        while self._waiting:
            each = self._waiting.pop()
            if id(each) not in self._seen:
                self._seen[id(each)] = each
                try:
                    self._keep(each)
                except Exception:
                    # What an author's class says of itself may raise anything.
                    pass

    def put_back(self) -> None:
        """Has everything hold what it held."""
        for each in (*self._back, *self._tell):
            each()

    def _own(self, outermost: Owner) -> None:
        """Keeps what the bodies of a sketch gave, and how far each function that is called in every frame has come."""
        owners = [outermost]
        # The list grows as it is walked.
        for owner in owners:
            self._waiting += [function for function, _ in owner.given]
            for called in owner.frames:
                self._back += [partial(setattr, called, name, getattr(called, name)) for name in ("_origin", "_taken", "_last")]
            for rows in owner.lists:
                self._waiting += [rows.made.given, *rows.components]
                owners += rows.owners()

    def _keep(self, each: Any) -> None:
        kind = type(each)
        if isinstance(each, Signal):
            self._waiting.append(each._value)
            self._tell.append(partial(_tell_again, each, each._value, each._version))
        elif isinstance(each, Computed):
            self._waiting.append(each._function)
            self._tell.append(partial(_work_out_again, each, each._version))
        elif isinstance(each, Thing):
            # A scene holds its things as an element holds its children.
            self._waiting += (*each._element.children, *getattr(each._element.content, "children", ()))
            self._tell.append(partial(_state_again, each, each._element, dict(each._written)))
        elif hasattr(kind, "_noted"):
            put_back, inside = each._noted()
            self._waiting += inside
            self._tell.append(put_back)
        elif isinstance(each, types.FunctionType):
            self._keep_function(each)
        elif isinstance(each, partial):
            self._waiting += each.func, *each.args, *each.keywords.values()
        elif isinstance(each, types.MethodType):
            self._waiting += each.__func__, each.__self__
        elif isinstance(each, (types.MappingProxyType, tuple, frozenset)):
            self._waiting += gc.get_referents(each)
        elif isinstance(each, (list, bytearray, dict, set, deque)):
            self._keep_items(each)
        elif isinstance(each, Random):
            self._back.append(partial(each.setstate, each.getstate()))
        elif isinstance(each, type):
            if kind is not types.GenericAlias and each.__module__ in self._modules:
                if issubclass(each, Enum):
                    self._waiting += each.__members__.values()
                else:
                    self._keep_class(each)
        elif kind.__module__.partition(".")[0] in ("numpy", "array") and hasattr(each, "__setitem__"):
            self._keep_array(each)
        if kind.__module__ in self._modules or kind is types.SimpleNamespace:
            self._keep_attributes(each)

    def _keep_function(self, function: types.FunctionType) -> None:
        self._waiting += *(function.__defaults__ or ()), *(function.__kwdefaults__ or {}).values()
        for cell in function.__closure__ or ():
            held = _content(cell)
            self._waiting.append(held)
            # What a function of another package holds is its own affair.
            if id(function.__globals__) in self._globals:
                self._back.append(partial(_refer, cell, held))
        if id(function.__globals__) in self._globals and vars(function):
            self._waiting.append(vars(function))

    def _keep_items(self, each: Any) -> None:
        kind = _made_of(each)
        held = [*kind.items(each)] if issubclass(kind, dict) else [*kind.__iter__(each)]
        self._back.append(partial(_fill, each, held))
        self._waiting += [part for pair in held for part in pair] if isinstance(each, dict) else held

    def _keep_array(self, each: Any) -> None:
        if getattr(getattr(each, "flags", None), "writeable", True):
            held = each[:] if not hasattr(each, "copy") else each.copy()
            self._back.append(partial(each.__setitem__, ... if hasattr(each, "ndim") else slice(None), held))

    def _keep_attributes(self, each: Any) -> None:
        held = dict(_attributes(each))
        self._waiting += held.values()

        def put_back() -> None:
            for name, value in list(_attributes(each)):
                if name not in held:
                    object.__delattr__(each, name)
            present = dict(_attributes(each))
            for name, value in held.items():
                if name not in present or present[name] is not value:
                    object.__setattr__(each, name, value)

        self._back.append(put_back)

    def _keep_class(self, kind: type) -> None:
        def stated() -> dict[str, Any]:
            return {name: value for name, value in vars(kind).items()
                    if name[:2] != "__" and not isinstance(value, (types.MemberDescriptorType, types.GetSetDescriptorType))}

        held = stated()
        self._waiting += [value for value in held.values() if not isinstance(value, types.FunctionType)]

        def put_back() -> None:
            present = stated()
            for name in present.keys() - held.keys():
                delattr(kind, name)
            for name, value in held.items():
                if name not in present or present[name] is not value:
                    setattr(kind, name, value)

        self._back.append(put_back)


def _made_of(each: Any) -> type:
    return next(kind for kind in (OrderedDict, dict, list, set, deque, bytearray) if isinstance(each, kind))


def _fill(each: Any, held: list[Any]) -> None:
    """Has a list or the like hold some items again, or a dictionary pairs, by what its kind does and not a class of the sketch's."""
    kind = _made_of(each)
    if kind is set or kind is bytearray:
        kind.clear(each)
        (kind.update if kind is set else kind.extend)(each, held)
        return
    present = [part for pair in kind.items(each) for part in pair] if isinstance(each, dict) else [*kind.__iter__(each)]
    before = [part for pair in held for part in pair] if isinstance(each, dict) else held
    if len(present) == len(before) and all(map(is_, present, before)):
        return
    kind.clear(each)
    if isinstance(each, dict):
        for name, value in held:
            kind.__setitem__(each, name, value)
    else:
        kind.extend(each, held)


def _refer(cell: types.CellType, held: Any) -> None:
    """Has a variable of a function be what it was."""
    if _content(cell) is held:
        return
    # What reads as nothing had no value yet.
    if held is _EMPTY:
        del cell.cell_contents
    else:
        cell.cell_contents = held


def _tell_again(signal: Signal, value: Any, version: int) -> None:
    # What was altered in place was put back in place, and whoever read it since has the other.
    if signal._version != version or signal._length is not None:
        signal._hold(value)


def _work_out_again(computed: Computed, version: int) -> None:
    if computed._version != version:
        computed._run_again()


def _state_again(thing: Thing, element: Any, written: dict[str, Any]) -> None:
    present = thing._written
    if thing._element is element and present.keys() == written.keys() and all(present[name] is written[name] for name in written):
        return
    thing._element, thing._written = element, dict(written)
    if thing._placed is not None:
        thing._placed._tree._write(thing)


_EMPTY = _content(types.CellType())
