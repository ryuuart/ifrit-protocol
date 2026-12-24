"""Live children: signals and computeds that stand among an element's children, and what each came to.

A signal or a computed may stand where a child does. Its value is whatever a
child may be, and the elements that makes are the element's own children, in
the place the live child has among the others. So the children of such an
element fall into stretches: a :class:`Stretch` is one live child with the
elements mounted for it, and may hold further ones, since a list a computed
answers may hold live children of its own. When the value changes only its
stretch is read and paired; its neighbours are not looked at. The lists of
:func:`~sigil.signals.each` and the conditions of :func:`~sigil.signals.when`
are such children, and so is each of their rows, which is told by its key.

What an element or a stretch holds at one level is a list of placed elements
and stretches in order, those on their way out among them. :func:`flat`
answers the placed elements of all levels, which are the element's children
as layout and painting know them.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from itertools import count

from sigil.reconcile import pair
from sigil.signals import Computed, Signal, Watcher
from .following import FOLLOWED
from .placed import Placed

__all__ = ["Stretch", "alike", "flat", "is_row", "leaving", "paired", "row_key", "stretches", "without", "woven"]

_numbers = count()


class Stretch:
    """What one live child came to: the elements and further live children mounted for it, among those of ``owner``.

    ``value`` is what the source answered when it was last read and
    ``items`` the children that opens to, each of which stands in ``held``
    in order, with whatever is leaving between them. The watcher is ``None``
    while the stretch follows nothing: before its first change is accepted,
    and once it or the element it stands in is on its way out.
    """

    __slots__ = ("owner", "number", "source", "watcher", "value", "items", "held", "_leaving")

    def __init__(self, owner: Placed):
        self.owner = owner
        # Counts up, so that of two in one element the one that holds the other has the lesser.
        self.number = next(_numbers)
        self.source: Signal | Computed | None = None
        self.watcher: Watcher | None = None
        # Its own, so that whatever is read first is another.
        self.value: object = self
        self.items: tuple = ()
        self.held: list[Placed | Stretch] = []
        # Whether no description holds it any longer and elements of it are still on their way out.
        self._leaving = False

    def show(self, source: Signal | Computed) -> None:
        """Has the stretch be of a source, which a row is told, as is the one it was of before."""
        if source is not self.source:
            self.let_go()
            self.source = source
            if is_row(source):
                source._made.shown.add(self.number)

    def let_go(self) -> None:
        """Tells a row that nothing of it is shown here any more."""
        if self.source is not None and is_row(self.source):
            self.source._made.shown.discard(self.number)


def flat(held: Sequence) -> list[Placed]:
    """The placed elements of a list of them and of stretches, however deep, in order."""
    found: list[Placed] = []
    for each in held:
        if each.__class__ is Stretch:
            found.extend(flat(each.held))
        else:
            found.append(each)
    return found


def stretches(held: Sequence) -> Iterator[Stretch]:
    """The stretches in a list, each before those in it."""
    for each in held:
        if each.__class__ is Stretch:
            yield each
            yield from stretches(each.held)


def leaving(held: Sequence, gone=(), every: bool = False) -> Iterator[Placed]:
    """The elements on their way out that a list holds at its own level.

    Those of a stretch that is leaving, or is among ``gone``, are of that
    level too, and with ``every`` those of any.
    """
    for each in held:
        if each.__class__ is Stretch:
            if every or each._leaving or each in gone:
                yield from leaving(each.held, every=True)
        elif each._leaving:
            yield each


def without(held: Sequence, gone) -> list:
    """A list with the elements of ``gone`` taken out at every level, and every leaving stretch that holds nothing more."""
    left = []
    for each in held:
        if each.__class__ is Stretch:
            each.held = without(each.held, gone)
            if each._leaving and not each.held:
                each.let_go()
                continue
        elif each in gone:
            continue
        left.append(each)
    return left


def woven(before: Sequence, described: Sequence) -> list:
    """What is described with what is leaving among it, each after the sibling it stood after ``before``."""
    places = {each: index for index, each in enumerate(described)}
    after: dict[int, list] = {}
    place = -1
    for each in before:
        if each._leaving:
            after.setdefault(place, []).append(each)
        else:
            place = places.get(each, place)
    result = after.get(-1, [])
    for index, each in enumerate(described):
        result.append(each)
        result.extend(after.get(index, ()))
    return result


def alike(before: Sequence, items: Sequence, standing: Sequence, altered: bool) -> tuple[int, int]:
    """How many items two lists have in common at their start and then at their end, each the very same object.

    ``standing`` is what each of ``before`` is mounted as. With ``altered``
    one may no longer be as its item says, and such a one is not counted,
    since it is described again by the item.
    """
    def same(at: int) -> bool:
        return before[at] is items[at] and (not altered or _as_described(standing[at], items[at]))

    most = min(len(before), len(items))
    start = end = 0
    while start < most and same(start):
        start += 1
    while end < most - start and same(-1 - end):
        end += 1
    return start, end


def _as_described(each: Placed | Stretch, item) -> bool:
    """Whether nothing was set on what a child is mounted as, nor on anything in it, since the child was described."""
    if each.__class__ is Stretch:
        return all(map(_as_described, (inside for inside in each.held if not inside._leaving), each.items))
    if each._altered:
        return False
    return item is each.element or item is each._given or (each._following is not None
                                                           and item is each._following.described)


def paired(old: Sequence, new: Sequence, mounted_as: Callable, described_as: Callable,
           returning: bool = False) -> tuple[list, list]:
    """What each of ``new`` was among ``old``, and what of ``old`` has left, as :func:`sigil.reconcile.pair` answers them.

    Elements are matched by that rule. A live child is the stretch of the
    very same signal or computed. The others are matched in order, since one
    written inline is a new object each time its element is described: an
    ``each`` with an ``each``, a ``when`` with a ``when``, a row of theirs
    with the row of the same key, and any other with any other. A stretch
    that is leaving is only ever its own source's again, but for a row,
    which is known by its key, and all that a row holds which was leaving
    and is ``returning``.
    """
    mounted = [each for each in old if each.__class__ is Stretch]
    described = [place for place, each in enumerate(new) if each.__class__ in FOLLOWED]
    if not mounted and not described:
        return pair(old, new, mounted_as, described_as)
    waiting: dict[Signal | Computed, list[Stretch]] = {}
    for stretch in reversed(mounted):
        waiting.setdefault(stretch.source, []).append(stretch)
    was: list = [None] * len(new)
    for place in described:
        if waiting.get(new[place]):
            was[place] = waiting[new[place]].pop()
    if any(was[place] is None for place in described):
        claimed = {each for each in was if each is not None}
        others: dict = {}
        for stretch in reversed(mounted):
            if stretch not in claimed and (returning or not stretch._leaving or is_row(stretch.source)):
                others.setdefault(_alike(stretch.source), []).append(stretch)
        for place in described:
            if was[place] is None and others.get(_alike(new[place])):
                was[place] = others[_alike(new[place])].pop()
    elements = [place for place, each in enumerate(new) if each.__class__ not in FOLLOWED]
    found, _ = pair([each for each in old if each.__class__ is not Stretch], [new[place] for place in elements],
                    mounted_as, described_as)
    for place, placed in zip(elements, found):
        was[place] = placed
    claimed = {each for each in was if each is not None}
    return was, [each for each in old if each not in claimed]


def is_row(source: Signal | Computed) -> bool:
    """Whether a live child is what a component of an ``each`` or a ``when`` answered."""
    return source._made is not None and source._made.row is not None


def row_key(source: Signal | Computed, items: tuple):
    """The key of the row of an ``each`` that is one element alone, by which that is known; else ``None``."""
    if len(items) == 1 and is_row(source) and items[0].__class__ not in FOLLOWED:
        return source._made.row[0]
    return None


def _alike(source: Signal | Computed):
    """What a live child has in common with those it may be matched with though it is another."""
    return None if source._made is None else source._made.alike
