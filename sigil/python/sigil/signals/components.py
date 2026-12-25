"""Lists and conditions: what a component answers for each item, and what one answers while something holds.

A component is a function from data to a part of a sketch. :func:`each` runs
one for every item of a list and :func:`when` runs one while a condition
holds, and both answer a :class:`~sigil.signals.Computed`, which stands
wherever a computed does::

    tracks = signal(["Drums", "Bass"])
    box(
        each(tracks, lambda name: text(name)),
        when(computed(lambda: not tracks()), lambda: text("No tracks")),
    )

In the body of a component, as in a sketch that is a function, a component
given to either is one too: its body runs once and makes things, which are
there as long as the row is. :mod:`sigil.signals.rows` keeps those.

In a sketch that is a class, and in a tree of one's own, what a component
answers is a computed of its own, so that what the component read has only
that row worked out again.

A row of either sort says of itself, by :class:`~sigil.signals.rows.Made`,
what it was made by and for which key, which is how whatever shows it knows
it. Nothing here knows what the components answer.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable, Iterator, Reversible
from functools import partial
from typing import Any, TypeVar
from weakref import WeakKeyDictionary

from . import owner as owners
from .rows import Made, Rows
from .values import Computed, Readable, _brief

__all__ = ["each", "when"]

Item = TypeVar("Item")


def _computed(function: Callable[[], Any], made: Made) -> Computed[Any]:
    answered = Computed(function)
    answered._made = made
    return answered


def each(
    # What has an order: of the collections a set alone cannot be gone through backwards.
    items: Readable[Reversible[Item]] | Reversible[Item],
    component: Callable[[Item], object],
) -> Computed[list[Computed[Any]]]:
    """``component(item)`` for every item of a collection, as a computed of a list of rows.

    ``items`` is a signal or a computed that holds a collection, whose
    changes are followed, or the collection itself: a list, a tuple, a
    range, the keys, values or items of a dictionary. A dictionary gives its
    keys. An iterator is refused, since it can be read only once, and a set,
    which has no order, and a text, which is one item and not its letters.

    An item is known by itself, so no two may be equal, and what cannot be
    hashed is refused. Where what a row shows is replaced while the row is to
    stay, the items are what names each, and the row looks up the rest::

        def flight(number):
            return text(computed(lambda: flights()[number]["city"]))

        each(flights, flight)

    In a body the component is handed the item and runs once, when that
    first appears in the list: not where the list is put in another order,
    and not for a change of what the component read. What it makes, the
    functions it gives to ``use_frame`` and to ``on_cleanup`` among it,
    belongs to the row. An item that is gone has its row rest while that
    leaves, and end once it has left; one that comes back before then has
    the row it had.

    Outside of a body, as in a sketch that is a class, a row runs its
    component again where something that read has changed. Everything is
    made anew where this is called again, so where a list is described again
    in every frame, ``[component(item) for item in items]`` does the same
    with less.

    Values that change and may be equal are listed by position, each read
    in a computed: ``each(range(8), lambda index: bar(computed(lambda:
    levels()[index])))``.
    """
    place = owners._place
    if place is not None:
        place.making("each")
    if not isinstance(items, Readable):
        _check_items(items)
    _check_component("each", component, "one item")
    made = Made("each", items, component)
    if place is owners.BODY:
        rows = Rows(made, partial(_known, items),
                    lambda item: (made._replace(row=(item,)), partial(component, item)), (component,))
        return _computed(lambda: [*rows.children()], made)
    # The rows of the last run by their items. Taken in one step, once all of the next is known.
    present: dict[Any, Computed[Any]] = {}
    # The rows of runs before that are still shown: a list without them was refused, or they are on their way out. What
    # is shown says when it no longer is; that a row is still there says nothing, since an error holds the frames it
    # came through, and those the rows.
    before: WeakKeyDictionary[Computed[Any], None] = WeakKeyDictionary()

    def listed() -> list[Computed[Any]]:
        nonlocal present
        returning: dict[Any, Computed[Any]] = {}
        for row in list(before):
            if row._made.shown:
                returning.setdefault(row._made.row[0], row)
            else:
                del before[row]
        found: dict[Any, Computed[Any]] = {}
        for item in _listed(items):
            row = present.get(item, returning.get(item))
            found[item] = row if row is not None else _computed(partial(component, item),
                                                                made._replace(row=(item,), shown=set()))
        # An interruption in between leaves a row among both, and those of the last run are asked first.
        for item, row in present.items():
            if found.get(item) is not row and row._made.shown:
                before[row] = None
        present = found
        for row in found.values() if before else ():
            before.pop(row, None)
        return [*found.values()]

    return _computed(listed, made)


def when(condition: Readable[object], component: Callable[[], object],
         fallback: Callable[[], object] | None = None) -> Computed[Computed[Any] | None]:
    """What ``component()`` answers while a condition holds, and otherwise what ``fallback()`` does or nothing, as a computed.

    ``condition`` is a signal or a computed. Only whether its value is true
    is asked, so one that goes on being true as it changes runs nothing. The
    component runs each time the condition comes to hold, and the
    fallback each time it ceases to, and at the start where it does not hold::

        when(is_open, panel, fallback=lambda: text("Closed"))

    In a body each runs once then, and what it makes is there until the
    condition is otherwise and all it showed has left; where the condition
    is back before that, what was there is, and nothing is run. Outside of
    a body one runs again too where something it read has changed.

    For a component that a value chooses, list the one value:
    ``each(computed(lambda: [page()]), show)``.
    """
    place = owners._place
    if place is not None:
        place.making("when")
    if not isinstance(condition, Readable):
        if callable(condition):
            raise TypeError(f"when follows a signal or a computed, not {_brief.repr(condition)}: to have what it "
                            "answers followed wrap it, computed(...)")
        raise TypeError(f"when follows a signal or a computed, not {_brief.repr(condition)}: of a plain value, "
                        "which does not change, write component() if value else None")
    _check_component("when", component, "nothing")
    if fallback is not None:
        _check_component("when", fallback, "nothing", " for its fallback=")
    made = Made("when", condition, component)

    # What is there while it holds and while it does not, each with what the row says of itself.
    sides = {True: (made._replace(row=(None,)), component)}
    if fallback is not None:
        sides[False] = Made("when", condition, fallback, (None,), fallback=True), fallback
    known = Computed(lambda: tuple(side for side in sides if side is bool(condition())))
    if place is owners.BODY:
        rows = Rows(made, lambda: (known(), None), sides.__getitem__, tuple(function for _, function in sides.values()))
        return _computed(lambda: next(iter(rows.children()), None), made)
    present: tuple[bool, Computed[Any]] | None = None

    def shown() -> Computed[Any] | None:
        nonlocal present
        for side in known():
            if present is None or present[0] is not side:
                said, function = sides[side]
                present = side, _computed(function, said._replace(shown=set()))
            return present[1]
        present = None
        return None

    return _computed(shown, made)


def _listed(items: object) -> tuple[Any, ...]:
    """The items of a collection, or of what a signal or a computed holds, each of which can name a row."""
    known, wrong = _known(items)
    if wrong is not None:
        raise wrong
    return known


def _known(items: object) -> tuple[tuple[Any, ...], Exception | None]:
    """The items of a collection, or of what a signal or a computed holds, that can name a row, and what is wrong with the others."""
    if isinstance(items, Readable):
        items = items()
        _check_items(items)
    present: dict[Any, None] = {}
    wrong: Exception | None = None
    for item in items:  # type: ignore[attr-defined]
        try:
            twice = item in present
        except TypeError:
            wrong = wrong or TypeError(
                f"{_brief.repr(item)} cannot be hashed, so no row is known by it: list what names each, such as the keys "
                "of a dictionary, and have the component look up the rest, as in "
                "text(computed(lambda: cards()[name][\"title\"]))"
            )
            continue
        if twice:
            wrong = wrong or ValueError(
                f"two items are equal, {_brief.repr(item)}, and an item is what its row is known by: list what tells them "
                "apart, or list values that change by position, each(range(count), component)"
            )
        present[item] = None
    return tuple(present), wrong


def _check_items(items: object) -> None:
    """Refuses what is no collection that can be gone through again and again in one order."""
    if isinstance(items, (set, frozenset)):
        wrong = "a set has no order: give a list, such as sorted(...)"
    elif isinstance(items, str):
        wrong = f"it is one text: give a list, [{_brief.repr(items)}], or [*text] for a row of each letter"
    elif isinstance(items, bytes):
        wrong = "give a list, such as [*items]"
    elif isinstance(items, Iterator):
        wrong = "it can be gone through only once: give a list, such as [*items]"
    elif isinstance(items, Iterable):
        return
    elif callable(items):
        wrong = "to have what it answers followed wrap it, computed(...)"
    else:
        wrong = "give a list, or a signal or a computed that holds one"
    raise TypeError(f"each takes a collection of items, not {_brief.repr(items)}: {wrong}")


def _check_component(function: str, component: object, given: str, where: str = "") -> None:
    if not callable(component):
        raise TypeError(f"{function} takes a component{where}, a function that is given {given} and answers what to show, "
                        f"not {_brief.repr(component)}: give the function itself, without calling it")
    if isinstance(component, Readable) and owners._place is owners.BODY:
        raise TypeError(f"{function} takes a component{where}, whose body runs once, and {_brief.repr(component)} is "
                        "none: write a function that answers what follows it, such as lambda: text(name)")
