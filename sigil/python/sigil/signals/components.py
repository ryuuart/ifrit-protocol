"""Lists and conditions: what a component answers for each item, and what one answers while something holds.

A component is a function from data to a part of a sketch. :func:`each` runs
one for every item of a list and :func:`when` runs one while a condition
holds, and both answer a :class:`~sigil.signals.Computed`, which stands
wherever a computed does::

    tracks = signal(["Drums", "Bass"])
    box(
        each(tracks, lambda name: text(name), fallback=lambda: text("No tracks")),
        when(is_recording, lambda: text("Recording")),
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
from inspect import Parameter, signature
from typing import Any, TypeVar
from weakref import WeakKeyDictionary

from . import owner as owners
from .pairing import paired
from .rows import Known, Made, Rows
from .values import Computed, Readable, Signal, _brief

__all__ = ["each", "when"]

Item = TypeVar("Item")

# What the row of a fallback is known by, where a list that has one is empty.
_EMPTY = object()


def _computed(function: Callable[[], Any], made: Made) -> Computed[Any]:
    answered = Computed(function)
    answered._made = made
    return answered


def _place_of(place: Callable[[], int]) -> Computed[int]:
    """The place of a row as its component is given it, which is read as it is and cannot be written."""
    given = Computed(place)
    # Not of which row, nor where that is, so that a mistake made with it says the same of each.
    given._called = "the place of a row"
    return given


def each(
    items: Readable[Reversible[Item] | None] | Reversible[Item] | None,
    component: Callable[[Item], object] | Callable[[Item, Readable[int]], object],
    fallback: Callable[[], object] | None = None,
) -> Computed[list[Computed[Any]]]:
    """``component(item)`` for every item of a collection, as a computed of a list of rows, or what ``fallback()`` answers where there is none.

    ``items`` is a signal or a computed that holds a collection, whose
    changes are followed, or the collection itself: a list, a tuple, a
    range, the keys, values or items of a dictionary. A dictionary gives its
    keys, and ``None`` is a list with nothing in it, so that a signal may
    hold it until a feed has answered. An iterator is refused, since it can
    be read only once, and a set, which has no order, and a text, which is
    one item and not its letters.

    ``fallback`` is a component that is given nothing, and is there while the
    list is empty::

        each(tracks, track, fallback=lambda: text("No tracks"))

    It runs each time the list comes to be empty, and at the start where it
    is, and goes as the first row comes, as a row does whose item is gone.

    A component that has to be given two arguments is given the item's place
    in the list as the second, from 0, as a live value. A row that moves
    is told of its new place and is not made anew, and one on its way out
    keeps the one it had::

        def track(name, place):
            return text(computed(lambda: f"{place() + 1}. {name}"))

    An argument with a default is not counted, so ``def track(name,
    height=20)`` is given the name alone. Neither is ``*args``: a decorator
    that hands those on to the component is written with
    ``functools.wraps``, for what that takes to be known.

    An item is known by itself, and what cannot be hashed is refused. Two
    that are equal are two rows, ``each([*"hello"], letter)`` five of them:
    as the list changes, the items it goes on beginning and ending with keep
    their rows, and equal ones between those are paired in the order they
    occur. Where what a row shows is replaced while the row is to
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
    the row it had. A component that raises has its row left out, which is
    told with its line, and the other rows come and go all the same.

    Outside of a body, as in a sketch that is a class, a row runs its
    component again where something that read has changed. Everything is
    made anew where this is called again, so where a list is described again
    in every frame, ``[component(item) for item in items]`` does the same
    with less.

    Values that change where they stand are listed by position, each read
    in a computed: ``each(range(8), lambda index: bar(computed(lambda:
    levels()[index])))``.
    """
    place = owners._place
    if place is not None:
        place.making("each")
    if not isinstance(items, Readable):
        _check_items(items)
    _check_component("each", component, "one item")
    if fallback is not None:
        _check_component("each", fallback, "nothing", " for its fallback=")
    is_placed = _asks_for_two(component)
    made = Made("each", items, component)

    def known(given: object) -> Known:
        listed = _known(given)
        return listed._replace(keys=(_EMPTY,)) if fallback is not None and not listed.keys and listed.wrong is None else listed

    def row(item: Any, place: Readable[int] | None) -> tuple[Made, Callable[[], object]]:
        if item is _EMPTY:
            assert fallback is not None, "a list with no fallback has the items that are in it and no other"
            return Made("each", items, fallback, (None,), fallback=True), fallback
        return made._replace(row=(item,)), partial(component, item) if place is None else partial(component, item, place)

    def brought(item: Any, place: int) -> tuple[Made, Callable[[], object], Signal[int] | None]:
        held = Signal(place) if is_placed and item is not _EMPTY else None
        return *row(item, None if held is None else _place_of(held)), held

    if place is owners.BODY:
        rows = Rows(made, known, brought, (component,) if fallback is None else (component, fallback))
        return _computed(lambda: [*rows.children()], made._replace(refuse=rows.refuse))
    # The items of the last run and their rows. Taken in one step, once all of the next is known.
    present: tuple[tuple[Any, ...], list[Computed[Any]]] = (), []
    # The rows of runs before that are still shown: a list without them was refused, or they are on their way out. What
    # is shown says when it no longer is; that a row is still there says nothing, since an error holds the frames it
    # came through, and those the rows.
    before: WeakKeyDictionary[Computed[Any], None] = WeakKeyDictionary()

    def listed() -> list[Computed[Any]]:
        nonlocal present
        # An interruption in between leaves a row among both, and there it is one of the last run.
        had = {*present[1]} if before else ()
        returning: dict[Any, list[Computed[Any]]] = {}
        for shows in reversed([*before]):
            if not shows._made.shown:
                del before[shows]
            elif shows not in had:
                returning.setdefault(_EMPTY if shows._made.fallback else shows._made.row[0], []).append(shows)
        keys, wrong, *_ = known(items)
        if wrong is not None:
            raise wrong
        found: list[Computed[Any]] = []
        for item, place in zip(keys, paired(present[0], keys)):
            if place is not None:
                found.append(present[1][place])
            elif returning.get(item):
                found.append(returning[item].pop())
            else:
                standing = _Standing(places) if is_placed and item is not _EMPTY else None
                said, function = row(item, None if standing is None else _place_of(standing))
                shows = _computed(function, said._replace(shown=set()))
                if standing is not None:
                    standing.row = shows
                found.append(shows)
        staying = set(found)
        for shows in present[1]:
            if shows not in staying and shows._made.shown:
                before[shows] = None
        present = keys, found
        for shows in found if before else ():
            before.pop(shows, None)
        return [*found]

    rows_now = _computed(listed, made)
    if is_placed:
        places = Computed(lambda: {shows: place for place, shows in enumerate(rows_now())})
    return rows_now


class _Standing:
    """Answers the place of one ``row`` of a list that no body holds, and while it is not in the list the last it had."""

    __slots__ = ("_places", "_last", "row")

    def __init__(self, places: Computed[dict[Computed[Any], int]]) -> None:
        self._places = places
        self._last = 0
        self.row: Computed[Any] | None = None

    def __call__(self) -> int:
        assert self.row is not None, "a row is known before its component runs"
        try:
            self._last = self._places().get(self.row, self._last)
        except Exception:
            # The list is refused, which is raised to whoever shows it, and its rows stand as they were.
            pass
        return self._last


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
        rows = Rows(made, lambda _: Known(known(), None, condition(), False), lambda side, _: (*sides[side], None),
                    tuple(function for _, function in sides.values()))
        return _computed(lambda: next(iter(rows.children()), None), made._replace(refuse=rows.refuse))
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


def _known(items: object) -> Known:
    """The items of a collection, or of what a signal or a computed holds, that can name a row, and what is wrong with the others."""
    if isinstance(items, Readable):
        items = items()
        _check_items(items)
    if items is None:
        return Known(())
    known: list[Any] = []
    wrong: Exception | None = None
    for item in items:  # type: ignore[attr-defined]
        try:
            hash(item)
        except TypeError:
            wrong = wrong or TypeError(
                f"{_brief.repr(item)} cannot be hashed, so no row is known by it: list what names each, such as the keys "
                "of a dictionary, and have the component look up the rest, as in "
                "text(computed(lambda: cards()[name][\"title\"]))"
            )
        else:
            known.append(item)
    # What has keys has values too, as a dictionary does.
    return Known(tuple(known), wrong, items, not hasattr(items, "keys"))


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
    elif items is None or isinstance(items, Iterable):
        return
    elif callable(items):
        wrong = "to have what it answers followed wrap it, computed(...)"
    else:
        wrong = "give a list, or a signal or a computed that holds one"
    raise TypeError(f"each takes a collection of items, not {_brief.repr(items)}: {wrong}")


def _asks_for_two(component: Callable[..., object]) -> bool:
    """Whether a component has to be given two arguments by position; not where nothing is known of what it takes."""
    try:
        parameters = signature(component).parameters.values()
    except (TypeError, ValueError):
        return False
    return sum(each.default is Parameter.empty and each.kind in (Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD)
               for each in parameters) > 1


def _check_component(function: str, component: object, given: str, where: str = "") -> None:
    if not callable(component):
        raise TypeError(f"{function} takes a component{where}, a function that is given {given} and answers what to show, "
                        f"not {_brief.repr(component)}: give the function itself, without calling it")
    if isinstance(component, Readable) and owners._place is owners.BODY:
        raise TypeError(f"{function} takes a component{where}, whose body runs once, and {_brief.repr(component)} is "
                        "none: write a function that answers what follows it, such as lambda: text(name)")
