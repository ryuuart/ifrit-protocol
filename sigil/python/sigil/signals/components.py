"""Lists and conditions: a computed of what a component answers for each item, and of what one answers while something holds.

A component is a function from data to a part of a sketch. :func:`each` runs
one for every item of a list and :func:`when` runs one while a condition
holds, and both answer a :class:`~sigil.signals.Computed`, which stands
wherever a computed does::

    tracks = signal(["Drums", "Bass"])
    box(
        each(tracks, lambda name: text(name)),
        when(computed(lambda: not tracks()), lambda: text("No tracks")),
    )

What a component answers is a computed of its own, a *row*, so that what
the component read has only that row worked out again. Each says of itself,
by :class:`Made`, what it was made by and for which key, which is how
whatever shows it knows a row again that was made anew. Nothing here
knows what the components answer.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Hashable, Iterable, Iterator
from functools import partial
from typing import Any, NamedTuple, TypeVar

from .values import Computed, Readable, _brief, _same

__all__ = ["each", "when"]

Item = TypeVar("Item")


class Made(NamedTuple):
    """What a computed says of itself that one of the functions here made."""

    #: The name of the function.
    function: str
    #: What it was given to go through or to ask, and its component.
    given: object
    component: Callable[..., object]
    #: For a row its key alone, in a tuple; for the list or the condition itself ``None``.
    row: tuple[Hashable] | None = None

    @property
    def alike(self) -> tuple[str, tuple[Hashable] | None]:
        """What it has in common with the one it stands for when both are made anew: equal for the two."""
        return self.function, self.row

    def __repr__(self) -> str:
        # The key comes first, since a long text is cut short in its middle.
        row = "" if self.row is None else f"row {_brief.repr(self.row[0])} of " if self.function == "each" else "the row of "
        name = getattr(self.component, "__name__", None) or _brief.repr(self.component)
        return f"{row}{self.function}({_brief.repr(self.given)}, {name})"


def _computed(function: Callable[[], Any], made: Made) -> Computed[Any]:
    answered = Computed(function)
    answered._made = made
    return answered


def each(
    items: Readable[Collection[Item]] | Collection[Item],
    component: Callable[[Item], object],
    key: Callable[[Item], Hashable] | None = None,
) -> Computed[list[Computed[Any]]]:
    """``component(item)`` for every item of a collection, as a computed of a list of rows.

    ``items`` is a signal or a computed that holds a collection, whose
    changes are followed, or the collection itself: a list, a tuple, a
    range, the keys, values or items of a dictionary. An iterator is
    refused, since it can be read only once, and a set, which has no order.

    An item is known by itself, or by ``key(item)``, so no two may have one
    key. ``component`` is handed the item and runs once for each key: again
    only where the item no longer equals the one before, or where something
    the component read has changed. An item that is added runs it once, one
    that goes or moves not at all.

    Values that change and may be equal are listed by position, each read
    in a computed: ``each(range(8), lambda index: bar(computed(lambda:
    levels()[index])))``.

    Everything is made anew where this is called again, so where a list is
    described again in every frame, ``[component(item) for item in items]``
    does the same with less.
    """
    if not isinstance(items, Readable):
        _check_items(items)
    _check_component("each", component, "one item")
    if key is not None and not callable(key):
        raise TypeError(f"the key of each is a function that answers what an item is known by, not {_brief.repr(key)}")
    # What the last run came to: for each key the item and its row. Taken in one step, once all of the next is known.
    rows: dict[Hashable, tuple[Item, Computed[Any]]] = {}

    def listed() -> list[Computed[Any]]:
        nonlocal rows
        found = items
        if isinstance(found, Readable):
            found = found()
            _check_items(found)
        present: dict[Hashable, tuple[Item, Computed[Any]]] = {}
        for item in found:
            known = item if key is None else key(item)
            try:
                hash(known)
            except TypeError:
                of = "" if key is None else f", the key of {_brief.repr(item)},"
                raise TypeError(
                    f"{_brief.repr(known)}{of} cannot be hashed, so no row is known by it: give each a function "
                    "that answers what an item is known by, such as key=lambda item: item[\"name\"]"
                ) from None
            if known in present:
                raise ValueError(
                    f"two rows have the key {_brief.repr(known)}: a key names one row. Give each a key= that tells "
                    "the items apart, or write a list of values that change by position, each(range(count), component)"
                )
            row = rows.get(known)
            if row is None or not _same(row[0], item):
                row = item, _computed(partial(component, item), Made("each", items, component, (known,)))
            present[known] = row
        rows = present
        return [row for _, row in present.values()]

    return _computed(listed, Made("each", items, component))


def when(condition: Readable[object], component: Callable[[], object]) -> Computed[Computed[Any] | None]:
    """What ``component()`` answers while a condition holds, and nothing while it does not, as a computed.

    ``condition`` is a signal or a computed. Only whether its value is true
    is asked, so one that goes on being true as it changes runs nothing. The
    component runs each time the condition comes to hold, and again where
    something it read has changed.

    For one of two, or a component the value chooses, write a computed:
    ``computed(lambda: day() if is_day() else night())``.
    """
    if not isinstance(condition, Readable):
        if callable(condition):
            raise TypeError(f"when follows a signal or a computed, not {_brief.repr(condition)}: to have what it "
                            "answers followed wrap it, computed(...)")
        raise TypeError(f"when follows a signal or a computed, not {_brief.repr(condition)}: of a plain value, "
                        "which does not change, write component() if value else None")
    _check_component("when", component, "nothing")
    holds = Computed(lambda: bool(condition()))
    row: Computed[Any] | None = None

    def shown() -> Computed[Any] | None:
        nonlocal row
        if not holds():
            row = None
        elif row is None:
            row = _computed(component, Made("when", condition, component, (None,)))
        return row

    return _computed(shown, Made("when", condition, component))


def _check_items(items: object) -> None:
    """Refuses what is no collection that can be gone through again and again in one order."""
    if isinstance(items, (set, frozenset)):
        wrong = "a set has no order: give a list, such as sorted(...)"
    elif isinstance(items, Iterator):
        wrong = "it can be gone through only once: give a list, such as [*items]"
    elif isinstance(items, Iterable):
        return
    elif callable(items):
        wrong = "to have what it answers followed wrap it, computed(...)"
    else:
        wrong = "give a list, or a signal or a computed that holds one"
    raise TypeError(f"each takes a collection of items, not {_brief.repr(items)}: {wrong}")


def _check_component(function: str, component: object, given: str) -> None:
    if not callable(component):
        raise TypeError(f"{function} takes a component, a function that is given {given} and answers what to show, "
                        f"not {_brief.repr(component)}: give the function itself, without calling it")
