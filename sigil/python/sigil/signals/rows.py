"""The rows of a list and of a condition whose components are run once: when each is made, rests and ends.

In the body of a component :func:`~sigil.signals.each` and
:func:`~sigil.signals.when` make a :class:`Rows`. It follows what is listed,
as keys, and has one :class:`Row` for each: what the component answered, and
the owner of all its body made. A row whose key is no longer listed is on its
way out and rests. It ends once nothing that shows it does so any more, and
is the row it was where its key is listed again before then. Equal keys are
rows of their own: :mod:`sigil.signals.pairing` says which is which as the
list changes.

A change of the list only marks it. Components run in :func:`bring_up`, which
is called at one moment of a frame, outside every computed and while no tree
is at work, so that a body may write signals and make whatever it likes. What
a body writes may bring others about, so it goes round until none is to be
made.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable, Sequence
from functools import partial
from itertools import count
from typing import Any, NamedTuple, TypeAlias

from . import owner as owners
from .pairing import paired
from .values import Computed, Readable, Signal, Watcher, _again, _brief

__all__ = ["Made", "Row", "Rows", "bring_up", "let_go"]

#: How often rows may bring others about in one frame.
MOST = 100

_numbers = count()

# The keys of a list, and what is wrong with it.
Known: TypeAlias = "tuple[Sequence[Any], Exception | None]"


class Made(NamedTuple):
    """What a computed says of itself that ``each`` or ``when`` made, or that is one of their rows."""

    #: The name of the function.
    function: str
    #: What it was given to go through or to ask, and its component.
    given: object
    component: Callable[..., object]
    #: For a row its key alone, in a tuple; for the list or the condition itself ``None``.
    row: tuple[Hashable] | None = None
    #: What each place says that shows the row, from when it shows it until all it shows of it has gone.
    shown: set[Hashable] | None = None
    #: Whether it is what stands there while a condition does not hold, or a list is empty.
    fallback: bool = False
    #: For a row whose component is run once a number of its own, since no other is ever that row.
    number: int | None = None

    @property
    def alike(self) -> tuple[object, ...]:
        """What it has in common with the one it stands for when both are made anew: equal for the two."""
        return self.function, self.row, self.fallback, self.number

    def __repr__(self) -> str:
        # The key comes first, since a long text is cut short in its middle.
        row = ("" if self.row is None else "the fallback of " if self.fallback
               else f"row {_brief.repr(self.row[0])} of " if self.function == "each" else "the row of ")
        return f"{row}{self.function}({_brief.repr(self.given)}, {called(self.component)})"


def called(component: object) -> str:
    """What a component is called."""
    return getattr(component, "__name__", None) or _brief.repr(component)


class Row:
    """One row: the ``key`` it is of, the ``owner`` of what its body made, and ``child``, a computed of what that answered.

    ``component`` is the function its body is, as the author gave it, and
    ``place`` what holds the row's place in the list for a component that is
    given it, else ``None``.

    ``leaving`` says that its key is no longer listed.
    """

    __slots__ = ("rows", "key", "owner", "component", "place", "child", "leaving")

    def __init__(self, rows: Rows, key: Hashable, made: Made, component: Callable[[], object],
                 place: Signal[int] | None = None) -> None:
        self.rows, self.key, self.component, self.place, self.leaving = rows, key, made.component, place, False
        self.owner = owners.Owner(called(made.component), rows.owner.time, rows.owner, self)
        try:
            answered = self.owner.run(component)
            if self.owner.work.begin is not None:
                self.owner.work.begin(self)
        except BaseException as error:
            error.add_note(f"raised by the component of {made!r}")
            for problem in self.owner.ended():
                error.add_note(f"ending what it had made, {type(problem).__name__}: {problem}")
            raise
        self.child: Computed[Any] = Computed(lambda: answered)
        self.child._made = made._replace(shown=set(), number=next(_numbers))

    def is_leaving(self) -> bool:
        """Whether it is on its way out, or will be once a change of the list is taken."""
        return self.leaving or self.rows._lacks(self)

    def has_left(self) -> bool:
        """Whether it is on its way out and nothing of it is shown any more, so that it ends with this frame."""
        return self.leaving and not self.child._made.shown


class Rows:
    """The rows of one ``each`` or ``when`` in the body of ``owner``'s component.

    ``known`` answers, for what ``made`` was given, the keys listed now, in
    order, and what is wrong with the list, or ``None``; where the keys
    cannot be told it raises. It is run as the function of a computed is.
    ``row`` answers, for a key and its place in the list, what its row says
    of itself, the component to run for it and, where that is given its
    place, the signal that holds it. ``components`` are those there are, as the author gave
    them, and ``site`` the calls that led to the list.
    """

    __slots__ = ("made", "owner", "components", "site", "_known", "_row", "_watcher", "_listed", "_left", "_children", "_stays", "__weakref__")

    def __init__(self, made: Made, known: Callable[[Any], Known],
                 row: Callable[[Any, int], tuple[Made, Callable[[], object], Signal[int] | None]],
                 components: tuple[Callable[..., object], ...]) -> None:
        owner = owners._owner
        assert owner is not None, "rows are made in the body of a component"
        self.made, self.owner, self.components, self.site = made, owner, components, owners.here()
        self._known: Computed[Known] = Computed(lambda: known(self.made.given))
        self._row = row
        self._watcher: Watcher[Known] = Watcher(self._known, self._hear)
        # The rows there are in the order of the list, and those on their way out in the order they left.
        self._listed: list[Row] = []
        self._left: list[Row] = []
        self._children: Signal[tuple[Computed[Any], ...]] = Signal(())
        # Which rows a change that is still to be taken leaves as they are, and what was listed when that was worked out.
        self._stays: tuple[object, frozenset[Row]] = (None, frozenset())
        owner.lists.append(self)
        self._hear()

    def go_through(self, given: object) -> None:
        """Has another collection, or another signal or computed, listed in the place of what was given."""
        self.made = self.made._replace(given=given)
        self._known._run_again()

    def listed(self) -> list[Row]:
        """The rows there are but for those on their way out."""
        return [*self._listed]

    def owners(self) -> list[owners.Owner]:
        """The owner of each row there is, those on their way out among them."""
        return [row.owner for row in (*self._listed, *self._left)]

    @property
    def children(self) -> Readable[tuple[Computed[Any], ...]]:
        """What each row listed now shows, in order."""
        return self._children

    def _hear(self) -> None:
        self.owner.work.told[self] = None

    def bring_up(self) -> None:
        """Has those rows rest whose key is gone, and makes one for each key that has none.

        A key that has none takes the row of an equal one that is on its way
        out, the first that left, where there is one. Once all are there,
        those that are at another place than they were are told so.

        Where something is wrong with the list, or a component raises, that is
        raised, and those whose key is gone rest and leave all the same,
        since what they read may be gone too. The others stay as they are.
        """
        self.owner.work.told.pop(self, None)
        keys, wrong = self._watcher.read()
        returning: dict[Hashable, list[Row]] = {}
        for row in reversed(self._left):
            returning.setdefault(row.key, []).append(row)
        rows = [self._listed[place] if place is not None else returning[key].pop() if returning.get(key) else None
                for key, place in zip(keys, paired([row.key for row in self._listed], keys))]
        staying = set(rows)
        leaving = self.owner.work.leaving
        for row in self._listed:
            if row not in staying:
                row.leaving = True
                leaving[row] = None
                self._left.append(row)
        self._show([row for row in self._listed if not row.leaving])
        made: list[Row] = []
        try:
            if wrong is not None:
                raise _again(wrong)
            for place, key in enumerate(keys):
                if rows[place] is None:
                    rows[place] = row = Row(self, key, *self._row(key, place))
                    made.append(row)
        except BaseException as error:
            for row in reversed(made):
                for problem in row.owner.ended():
                    error.add_note(f"ending {row.child!r}, {type(problem).__name__}: {problem}")
            raise
        listed = [row for row in rows if row is not None]
        for row in listed:
            if row.leaving:
                row.leaving = False
                del leaving[row]
                self._left.remove(row)
        self._show(listed)
        for place, row in enumerate(listed):
            if row.place is not None:
                row.place.set(place)

    def _show(self, listed: list[Row]) -> None:
        """Has these rows be those there are, in this order."""
        self._listed = listed
        self._stays = None, frozenset()
        self._children.set(tuple(row.child for row in listed))

    def pass_over(self) -> None:
        """Leaves the rows as they are until the list is another once more."""
        self.owner.work.told.pop(self, None)
        try:
            self._watcher.read()
        except Exception:
            # It is raised to whoever asks once the list has changed.
            pass

    def _lacks(self, row: Row) -> bool:
        """Whether a change of the list that is still to be taken leaves out a row; not where its keys cannot be told."""
        if self not in self.owner.work.told:
            return False
        try:
            known = self._known.peek()
        except Exception:
            return False
        if self._stays[0] is not known:
            self._stays = known, frozenset(self._listed[place] for place in paired([row.key for row in self._listed], known[0])
                                           if place is not None)
        return row not in self._stays[1]

    def drop(self, row: Row) -> list[Exception]:
        """Ends a row of which nothing is shown any more, and answers what its cleanups raised."""
        self._left.remove(row)
        return row.owner.ended()

    def ended(self) -> list[Exception]:
        """Ends all the rows and follows the list no more, and answers what cleanups raised."""
        self._watcher.close()
        work, errors = self.owner.work, []
        work.told.pop(self, None)
        while self._left or self._listed:
            row = (self._listed or self._left).pop()
            work.leaving.pop(row, None)
            errors += row.owner.ended()
        return errors


def bring_up(work: owners.Work, made: Callable[[], object] | None = None) -> None:
    """Brings the rows of every list that may have changed up to it, those of the outermost component first.

    ``made`` is called after each round, and once more round it goes while
    a list has changed since. A list on its way out waits until it is back, and
    is brought up in the round the row it is in comes back in, before anything
    that row shows is worked out again. One
    that is refused, or whose component raises, keeps the rows it had that
    are still listed, and does not keep the others from theirs: what it raised is
    raised at the end, before what ``made`` did, and it is read again once it
    has changed.
    """
    problems: list[Exception] = []
    for _ in range(MOST):
        if not _told(work):
            break
        for rows in _outermost_first(work.told):
            # One before it may have ended it, have it rest or have it back.
            if rows in work.told and not rows.owner.rests():
                try:
                    rows.bring_up()
                except Exception as error:
                    problems.append(error)
        if made is not None:
            try:
                made()
            except Exception as error:
                problems.append(error)
    else:
        going = _told(work)
        if going:
            for rows in going:
                rows.pass_over()
            problems.append(RuntimeError(
                f"rows go on making rows: after {MOST} rounds of one frame {called(going[0].made.component)}(), the "
                f"component of {going[0].made!r}, is still to be run for others. A component that holds a list of itself, "
                "or adds to the list it is a row of, comes to an end only where some item makes no further one"))
    if problems:
        for problem in problems[1:]:
            problems[0].add_note(f"and {type(problem).__name__}: {problem}")
        raise problems[0]


def _told(work: owners.Work) -> list[Rows]:
    """The lists that are to be brought up now, each after those it is in a row of."""
    if not work.told:
        return []
    return _outermost_first(rows for rows in work.told if not rows.owner.rests())


def _outermost_first(some: Iterable[Rows]) -> list[Rows]:
    return sorted(some, key=lambda rows: rows.owner.depth)


def let_go(work: owners.Work) -> None:
    """Ends each row on its way out of which nothing is shown any more."""
    if not work.leaving:
        return
    errors: list[Exception] = []
    for row in list(work.leaving):
        # It may have ended with one it was in.
        if row in work.leaving and row.has_left():
            del work.leaving[row]
            errors += row.rows.drop(row)
    owners.raise_all(errors, "several cleanups raised as rows ended")
