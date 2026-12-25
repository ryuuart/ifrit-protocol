"""Live values: signals and computeds an element is given, and what keeps the element as they are now.

A :class:`~sigil.signals.Signal` or a :class:`~sigil.signals.Computed` stands
where a value does in a description: for a declaration or a part of one, for
the classes, for what the element shows. The element as it is described
holds the signal itself, so two that follow the same signal are equal. What
a tree mounts in its place is the element with each present value where the
signal was, and nothing but this module and what describes an element ever
meets the signal.

A :class:`Following` is what a tree keeps of one mounted element with live
values: how it was described, the values last taken, and a watcher of each
signal, which tells the tree that the element is to be stated again.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Iterator, Mapping
from dataclasses import dataclass
from functools import partial
from reprlib import Repr
from itertools import chain
from types import MappingProxyType
from typing import Any

from sigil._reports import about, restated
from sigil.signals import Computed, Signal, Watcher

__all__ = ["FOLLOWED", "Following", "LIVE", "Part", "bound", "brief", "failed", "holds", "refusal", "refused", "sources"]


@dataclass(frozen=True, slots=True)
class Part:
    """One of the declarations that ``name`` states at once, where what it states them as is live or holds what is.

    ``several`` answers, for the name and a value, the declarations they
    come to in order, and this is the one at ``index``.
    """

    several: Callable[[str, Any], dict]
    name: str
    value: object
    index: int

    def __repr__(self) -> str:
        return repr(self.value)


#: The classes of what is followed.
FOLLOWED = frozenset({Signal, Computed})
#: The classes of values that are live.
LIVE = FOLLOWED | {Part}

# The classes of values that hold nothing, and of those that hold parts in an order.
_PLAIN = frozenset({str, int, float, bool, type(None)})
_LISTS = frozenset({tuple, list})

# What a signal holds may be a long list, or a whole stylesheet.
_brief = Repr()
_brief.maxother = 160


def brief(source: Signal | Computed) -> str:
    """A signal or a computed as an error says it, which is cut short in the middle where it holds much."""
    return _brief.repr(source)


def holds(value) -> bool:
    """Whether a value is live, or is a list or a dictionary with a live value in it."""
    if value.__class__ in LIVE:
        return True
    if value.__class__ in _PLAIN:
        return False
    if isinstance(value, (tuple, list)):
        # Numbers, or points of numbers, however many, are looked through by their classes at once.
        classes = set(map(type, value))
        if classes <= _PLAIN:
            return False
        if classes <= _LISTS:
            return holds(tuple(chain.from_iterable(value)))
        return any(map(holds, value))
    return isinstance(value, Mapping) and any(map(holds, value.values()))


def sources(value) -> Iterator[Signal | Computed]:
    """The signals and computeds a value follows, each as often as it stands in it."""
    if value.__class__ is Part:
        yield from sources(value.value)
    elif value.__class__ in LIVE:
        yield value
    elif isinstance(value, (tuple, list)):
        for part in value:
            yield from sources(part)
    elif isinstance(value, Mapping):
        for part in value.values():
            yield from sources(part)


def bound(value, values: Mapping):
    """``value`` with what ``values`` has for each signal and computed in its place."""
    if not holds(value):
        return value
    if value.__class__ is Part:
        given = bound(value.value, values)
        return tuple(value.several(value.name, given).values())[value.index]
    if value.__class__ in LIVE:
        return values[value]
    if isinstance(value, Mapping):
        return MappingProxyType({name: bound(part, values) for name, part in value.items()})
    # A tuple with names is made again with them.
    return getattr(value, "_make", tuple)([bound(part, values) for part in value])


def refused(element, followed: Iterable[Signal | Computed], problem: Exception) -> Exception:
    """``problem`` as what some signals an element follows came to, naming it and what each is given for."""
    followed = [*followed]
    return about(refusal(_where(element, followed), problem), *_names(element, followed))


def refusal(where: str, problem: Exception) -> Exception:
    """``problem`` as an error that says ``where`` first: of its own class where it refuses a value."""
    for kind in (TypeError, ValueError):
        if isinstance(problem, kind):
            return restated(problem, kind(f"{where}: {problem}"))
    return failed(where, problem)


def failed(where: str, problem: Exception) -> RuntimeError:
    """An error of code that is not the package's, which is no refusal of a value whatever its class."""
    raised = RuntimeError(f"{where}: {type(problem).__name__}: {problem}")
    raised.__cause__ = problem
    return restated(problem, raised)


def _names(element, followed: Iterable[Signal | Computed]) -> list[str]:
    """What an element is given some signals for, by name."""
    names = element._followed()
    return [name for source in followed for name in names[source]]


def _where(element, followed: Iterable[Signal | Computed]) -> str:
    names = element._followed()
    return f"in {element!r}, " + "; ".join(f"{', '.join(map(repr, names[source]))} follows {brief(source)}"
                                          for source in followed)


class Following:
    """What keeps one mounted element as its live values are now.

    ``described`` is the element with its signals, and ``present`` that
    element with ``values`` in their places, which is the one mounted.
    ``watchers`` has one watcher for each signal, which calls ``hear`` with
    the signal once its value may have changed.

    One made where there was one ``before`` takes over the watcher of each
    signal both follow, and its value too, unread, unless the signal is among
    those ``heard`` of since. Those, and what it follows anew, it reads, so
    all its values are of one moment. When one is refused nothing is watched
    that was not.
    """

    __slots__ = ("described", "present", "values", "watchers")

    def __init__(self, described, before: Following | None, hear: Callable[[Signal | Computed], object],
                 heard: Collection[Signal | Computed] = ()):
        self.described = described
        self.values: dict[Signal | Computed, object] = {}
        self.watchers: dict[Signal | Computed, Watcher] = {}
        try:
            for source in described._followed():
                kept = None if before is None else before.watchers.get(source)
                self.watchers[source] = Watcher(source, partial(hear, source)) if kept is None else kept
                self.values[source] = self.read(source) if kept is None or source in heard else before.values[source]
            self.present = self.shown(self.values)
        except BaseException:
            self.close(before)
            raise

    def read(self, source: Signal | Computed) -> object:
        """The present value of a signal, or a refusal naming the element where its function raises or it is live too."""
        try:
            value = self.watchers[source].read()
        except Exception as problem:
            raise about(failed(_where(self.described, (source,)), problem), *_names(self.described, (source,)))
        if holds(value):
            raise refused(self.described, (source,), TypeError(
                "a signal holds a value and not another signal: have a computed read it"))
        return value

    def shown(self, values: Mapping):
        """The element with ``values`` in the places of its signals, or a refusal naming the element."""
        try:
            return self.described._present(values)
        except Exception as problem:
            raise refused(self.described, [source for source in values if values[source] is not self.values.get(source)]
                          or values, problem) from None

    def take(self, values: Mapping, present) -> None:
        """Takes what the element shows from now on."""
        self.values, self.present = values, present

    def redescribed(self, element):
        """What is mounted for ``element`` where it states what this one does, whatever each holds; else ``None``."""
        if not self.described._alike(element):
            return None
        self.described, self.present = element, element._present(self.values)
        return self.present

    def standing(self) -> tuple:
        """What it shows now, for :meth:`stand` to give back."""
        return (self.described, self.present, self.values)

    def stand(self, standing: tuple) -> None:
        self.described, self.present, self.values = standing

    def close(self, keeping: Following | None = None) -> None:
        """Watches no more, but for the signals that ``keeping`` watches by the same watchers."""
        for source, watcher in self.watchers.items():
            if keeping is None or keeping.watchers.get(source) is not watcher:
                watcher.close()
