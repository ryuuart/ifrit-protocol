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

A row whose component raises, or answers what nothing can show, is left out and
keeps no other from coming. What was raised is a :class:`Failure`, which
:func:`failures` answers for as long as the list is as it was then: the
component is run again once that changes, which an equal list written anew is
not, and where another held what it was to hold, in the frame in which that lets
go of it. What shows a list may refuse it too. A row that a value in it cannot be
shown of is ``out``: what it made is not mounted, and it rests, while all others
stand. A list that nothing can show goes on being shown as it was before. Either
is a failure for as long as that is so.

What is wrong with a list itself is handed to the nearest error boundary round
it, as :mod:`sigil.signals.boundary` has one, and is a failure only with none.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable
from itertools import count
from typing import Any, NamedTuple, TypeAlias

from sigil._reports import Raised, Site, begins, beside, blame, is_blamed, noted, raised_at, unraised, worded
from . import owner as owners
from .pairing import paired
from .values import Computed, Readable, Signal, Watcher, _again, _brief, _same

__all__ = ["Failure", "Known", "Made", "Row", "Rows", "are_told", "bring_up", "failures", "joined", "let_go", "newly"]

#: How often rows may bring others about in one frame.
MOST = 100

_numbers = count()

Said: TypeAlias = "tuple[int, tuple[Hashable] | None, type[Exception], str]"


class Known(NamedTuple):
    """What is known of a list, or of a condition, as it is read."""

    #: The keys listed, in order.
    keys: tuple[Any, ...]
    #: What is wrong with the list.
    wrong: Exception | None = None
    #: What was read, which a component may have looked at too.
    of: object = None
    #: Whether the keys say all there is of that, which those of a dictionary do not, nor those of a condition.
    keys_are_all: bool = True

    def is_as(self, before: Known) -> bool:
        """Whether a component that raised as the list was ``before`` would find the same now."""
        # The very same one is read again only as it was altered where it stands.
        return self is before or self.wrong is before.wrong is None and self.of is not before.of and (
            len(self.keys) == len(before.keys) and paired(before.keys, self.keys) == [*range(len(self.keys))]
            and (self.keys_are_all or _same(before.of, self.of)))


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
    #: For a row whose component is run once a number of its own, since no other is ever that row, but for the one that
    #: goes on in its place where the body of the sketch ran again.
    number: int | None = None
    #: Where a component is run once, what a place that shows it calls, by a number of its own, with what keeps it from
    #: being shown there as it is now, and with ``None`` once nothing does.
    refuse: Callable[[Hashable, Exception | None], None] | None = None
    #: For a row whose component is run once the owner of what that made.
    owner: owners.Owner | None = None

    @property
    def alike(self) -> tuple[object, ...]:
        """What it has in common with the one it stands for when both are made anew: equal for the two."""
        return self.function, self.row, self.fallback, self.number

    @property
    def called(self) -> str:
        """What the function is called or, where it is of a row, that beside others of one mistake."""
        if self.row is None:
            return self.function
        return (f"row {_brief.repr(self.row[0])}" if self._is_of_an_item
                else f"the {'fallback' if self.fallback else 'row'} of {self.function}")

    @property
    def _is_of_an_item(self) -> bool:
        return self.function == "each" and self.row is not None and not self.fallback

    def __repr__(self) -> str:
        if self.function == "error_boundary":
            return f"{'the fallback of ' if self.fallback else ''}error_boundary({called(self.component)})"
        # The key comes first, since a long text is cut short in its middle.
        function = f"{self.called} of each" if self._is_of_an_item else self.called
        return f"{function}({_brief.repr(self.given)}, {called(self.component)})"


def called(component: object) -> str:
    """What a component is called."""
    return getattr(component, "__name__", None) or _brief.repr(component)


class Failure(NamedTuple):
    """What keeps a row of a list out, or a change of it from being taken or shown."""

    #: What the component of the row raised, what is wrong with the list, or what refused to show it.
    error: Exception
    #: The author's calls it was raised in, or those that led to the list.
    site: Site
    #: The item of the row in a tuple, or none where it is of the list itself.
    row: tuple[Hashable] | None
    #: A number of the list's own.
    of: int

    @property
    def said(self) -> Said:
        """What it says of which row of which list: equal for one that is the same again."""
        return self.of, self.row, *self.what

    @property
    def what(self) -> tuple[type[Exception], str]:
        """What was raised, of whichever row: equal for the same mistake in another version of the sketch."""
        return type(self.error), worded(self.error)


class Row:
    """One row: the ``key`` it is of, the ``owner`` of what its body made, and ``child``, a computed of what that answered.

    ``component`` is the function its body is, as the author gave it, and
    ``place`` what holds the row's place in the list for a component that is
    given it, else ``None``.

    ``leaving`` says that its key is no longer listed, and ``out`` that
    something in it is refused where it is to be shown, so that it is not.
    """

    __slots__ = ("rows", "key", "owner", "component", "place", "child", "leaving", "out")

    def __init__(self, rows: Rows, key: Hashable, made: Made, component: Callable[[], object],
                 place: Signal[int] | None = None) -> None:
        self.rows, self.key, self.component, self.place, self.leaving = rows, key, made.component, place, False
        self.out = False
        self.owner = owners.Owner(called(made.component), rows.owner.time, rows.owner, self)
        self.owner.boundary = rows if rows.guards(key) else None
        said, before = "raised", None
        try:
            answered = self.owner.run(component)
            if self.owner.work.check is not None:
                try:
                    self.owner.work.check(answered)
                except Exception as error:
                    said = "answered"
                    raise blame(error, "it is written here", begins(made.component))
            if self.owner.work.begin is not None:
                before = self.owner.work.begin(self)
        except BaseException as error:
            noted(error, f"{said} by the component of {made!r}, which is given here", rows.called, made.called)
            for problem in self.owner.ended():
                error.add_note(f"ending what it had made, {type(problem).__name__}: {problem}")
            raise
        self.child: Computed[Any] = Computed(lambda: answered)
        # One that goes on in the place of a row of the run before is known where it is shown for that one.
        number = next(_numbers) if before is None else before.child._made.number
        self.child._made = made._replace(shown=set(), number=number, refuse=self.refuse, owner=self.owner)

    def refuse(self, place: Hashable, error: Exception | None) -> None:
        """Notes what keeps a place from showing it, or with ``None`` that nothing does."""
        if self.out and error is None:
            self.owner.work.has_returned = True
        self.out = error is not None
        self.rows.refuse(place, error, self)

    def is_leaving(self) -> bool:
        """Whether it is on its way out, or will be once a change of the list is taken."""
        return self.leaving or self.rows._lacks(self)

    def has_left(self) -> bool:
        """Whether it is on its way out and nothing of it is shown any more, so that it ends with this frame."""
        return self.leaving and not self.child._made.shown


class Rows:
    """The rows of one ``each`` or ``when`` in the body of ``owner``'s component.

    ``known`` answers, for what ``made`` was given, what is listed now;
    where the keys cannot be told it raises. It is run as the function of a computed is.
    ``row`` answers, for a key and its place in the list, what its row says
    of itself, the component to run for it and, where that is given its
    place, the signal that holds it. ``components`` are those there are, as the author gave
    them, and ``site`` the calls that led to the list. ``failures`` are what
    keeps rows out that are listed, and ``refused`` what each place that is to
    show the list, or a row of it, does not.
    """

    __slots__ = ("made", "owner", "components", "site", "failures", "refused", "_number", "_known", "_row", "_watcher",
                 "_listed", "_left", "_children", "_stays", "_brought", "__weakref__")

    def __init__(self, made: Made, known: Callable[[Any], Known],
                 row: Callable[[Any, int], tuple[Made, Callable[[], object], Signal[int] | None]],
                 components: tuple[Callable[..., object], ...]) -> None:
        owner = owners._owner
        assert owner is not None, "rows are made in the body of a component"
        self.made, self.owner, self.components, self.site = made, owner, components, owners.here()
        self.failures: list[Failure] = []
        self.refused: dict[Hashable, Failure] = {}
        self._number = next(_numbers)
        self._known: Computed[Known] = Computed(lambda: known(self.made.given), equals=False)
        self._row = row
        self._watcher: Watcher[Known] = Watcher(self._known, self._hear)
        # The rows there are in the order of the list, and those on their way out in the order they left.
        self._listed: list[Row] = []
        self._left: list[Row] = []
        self._children: Signal[tuple[Computed[Any], ...]] = Signal(())
        # Which rows a change that is still to be taken leaves as they are, and what was listed when that was worked out.
        self._stays: tuple[object, frozenset[Row]] = (None, frozenset())
        # What was listed as every row was last asked for, for a component that raised then not to be run for the same.
        self._brought: Known | None = None
        owner.lists.append(self)
        self._hear()

    @property
    def called(self) -> Site:
        """The calls that led to the list, those that led to the row it is in before them."""
        return *self.owner.called, *self.site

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

    def rests(self) -> bool:
        """Whether it is brought up only once the component whose body made it is back."""
        return self.owner.rests()

    def guards(self, key: Hashable) -> bool:
        """Whether what is raised in the row of a key is handed to this, by :meth:`take`."""
        return False

    def take(self, error: Exception) -> bool:
        """Takes what was raised in a row that this guards, or answers that it does not."""
        return False

    @property
    def children(self) -> Readable[tuple[Computed[Any], ...]]:
        """What each row listed now shows, in order."""
        return self._children

    def _hear(self) -> None:
        self.owner.work.told[self] = None

    def bring_up(self) -> None:
        """Has those rows rest whose key is gone, and makes one for each key that has none.

        A key that has none takes the row of an equal one that is on its way
        out, the first that left, where there is one, and has it before any
        new one is made, which so is refused what the one that is back holds.
        Once all are there, those that are at another place than they were
        are told so.

        A row whose component raises is left out, and keeps the place it
        would have. It is not run again for a list that says the same.
        Where something is wrong with the list none is made, and
        those whose key is gone rest and leave all the same, since what they
        read may be gone too. The others stay as they are.
        """
        self.owner.work.told.pop(self, None)
        brought, self._brought = self._brought, None
        try:
            known = self._watcher.read()
            if self.failures and brought is not None and known.is_as(brought):
                self._brought = known
                return
            keys, wrong = known.keys, known.wrong
            self.owner.work.awaiting.pop(self, None)
        except Exception as error:
            self.owner.work.awaiting.pop(self, None)
            self._fail([self._failure(error)])
            return
        except BaseException:
            self._hear()
            raise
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
        if wrong is not None:
            self._fail([self._failure(_again(wrong))])
            return
        for row in rows:
            if row is not None and row.leaving:
                row.leaving = False
                del leaving[row]
                self._left.remove(row)
        self._show([row for row in rows if row is not None])
        made: list[Row] = []
        failed: list[Failure] = []
        try:
            for place, key in enumerate(keys):
                if rows[place] is None:
                    try:
                        rows[place] = row = Row(self, key, *self._row(key, place))
                    except Exception as error:
                        failed.append(self._failure(error, (key,)))
                    else:
                        made.append(row)
        except BaseException as error:
            # It is only cut short, and what it was to do is still to be done.
            for row in reversed(made):
                for problem in row.owner.ended():
                    error.add_note(f"ending {row.child!r}, {type(problem).__name__}: {problem}")
            self._hear()
            raise
        self._fail(failed)
        self._show([row for row in rows if row is not None])
        for place, row in enumerate(rows):
            if row is not None and row.place is not None:
                row.place.set(place)
        self._brought = known

    def ask_again(self) -> None:
        """Has the components that raised be run again, though what is listed is as it was."""
        self._brought = None
        self._hear()

    def _blamed(self, error: Raised) -> Raised:
        """An error of what is listed, or of what decides, with the line that the list or the condition is given on."""
        what = "list" if self.made.function == "each" else "condition"
        return blame(error, f"raised by the {what} of {self.made!r}, which is given here", self.called)

    def _failure(self, error: Exception, row: tuple[Hashable] | None = None) -> Failure:
        return Failure(self._blamed(error) if row is None else error, raised_at(error) or self.called, row, self._number)

    def _fail(self, failed: list[Failure]) -> None:
        """Takes what keeps rows out now, but for what is wrong with the list itself where a boundary takes that."""
        self.failures = [each for each in failed if each.row is not None or not self.owner.handed(each.error)]
        self._note_failing()

    def refuse(self, place: Hashable, error: Exception | None, row: Row | None = None) -> None:
        """Notes what keeps a place from showing the list, or one ``row`` of it, as it is now, or with ``None`` that nothing does."""
        if error is None or row is None and self.owner.handed(error):
            self.refused.pop(place, None)
        else:
            kept = _again(error)
            if row is not None:
                said = f"raised for {row.child!r}, which is left out"
                if is_blamed(kept):
                    kept.add_note(said)
                blame(kept, f"{said} and is given here", self.called)
            # What was being shown is held by the frames of the error itself, and by those of what it comes from.
            self.refused[place] = self._failure(unraised(error, kept), None if row is None else (row.key,))
        self._note_failing()

    def _note_failing(self) -> None:
        if self.failures or self.refused:
            self.owner.work.failing[self] = None
        else:
            self.owner.work.failing.pop(self, None)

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
            self._stays = known, frozenset(self._listed[place] for place in paired([row.key for row in self._listed], known.keys)
                                           if place is not None)
        return row not in self._stays[1]

    def drop(self, row: Row) -> list[Exception]:
        """Ends a row of which nothing is shown any more, and answers what its cleanups raised."""
        self._left.remove(row)
        return row.owner.ended()

    def ended(self) -> list[Exception]:
        """Ends all the rows and follows the list no more, and answers what cleanups raised."""
        self._watcher.close()
        self.refused.clear()
        self._fail([])
        work, errors = self.owner.work, []
        work.told.pop(self, None)
        work.awaiting.pop(self, None)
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
    that row shows is worked out again. What keeps a row out is no error
    here: :func:`failures` answers it. Where ``made`` raises, that is raised
    at the end, after what has come to keep rows out since the call.
    """
    problems: list[Exception] = []
    # Not the failures themselves: an error to come holds what is held here, by its frames, for as long as it is kept.
    before = {each.said for each in _failing(work, lambda rows: rows.failures)}
    for _ in range(MOST):
        if not _told(work):
            break
        for rows in _outermost_first(work.told):
            # One before it may have ended it, have it rest or have it back.
            if rows in work.told and not rows.rests():
                rows.bring_up()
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
        # What refused to show a list raised that itself.
        now = _failing(work, lambda rows: rows.failures)
        raise joined([*(each.error for each in newly(now, before)), *problems])


def failures(work: owners.Work) -> list[Failure]:
    """What keeps rows out of the lists that are shown, or these from being shown, those of the outermost component first."""
    return _failing(work, lambda rows: [*rows.failures, *rows.refused.values()])


def _failing(work: owners.Work, of: Callable[[Rows], list[Failure]]) -> list[Failure]:
    if not work.failing:
        return []
    return [failure for rows in _outermost_first(work.failing) if not rows.owner.rests() for failure in of(rows)]


def newly(now: list[Failure], before: set[Said]) -> list[Failure]:
    """Those of ``now`` that say what was not said ``before``."""
    return [each for each in now if each.said not in before]


def joined(errors: list[Exception]) -> Exception:
    """The first of some errors as another to raise, which says the others in its notes, each with its lines."""
    return beside(_again(errors[0]), errors[1:])


def are_told(work: owners.Work) -> bool:
    """Whether a list may be another than its rows were last brought up to."""
    return bool(_told(work))


def _told(work: owners.Work) -> list[Rows]:
    """The lists that are to be brought up now, each after those it is in a row of.

    Among them is one that lacks a row since another held what that was to
    hold, once this has let go of it.
    """
    for rows, having in [*work.awaiting.items()]:
        if any((owner := each()) is None or owner.has_ended or owner.rests() for each in having):
            del work.awaiting[rows]
            rows.ask_again()
    if not work.told:
        return []
    return _outermost_first(rows for rows in work.told if not rows.rests())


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
