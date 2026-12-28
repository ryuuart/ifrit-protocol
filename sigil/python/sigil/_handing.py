"""The values a sketch's new version takes over from the one that runs, where its body runs again.

The body makes everything anew, and then each variable takes up the value it
had, unless the statements that begin it were edited. A variable is one that
a function which runs later holds, by its name, as a default argument or bound
with ``partial``; what a list or a condition goes through; or a name at the top
of a file. Nothing else of a body is there any more once that has run.

- What is a plain value, a number or a list of them or an object that holds
  nothing of the run, is taken as it is: the variable holds the very same one.
- A signal is not, since the things of the new run follow the new one: that
  is written the value the old one had. A list, a dictionary, a tuple or an
  object of the sketch's own classes that holds signals or functions is gone
  through in the same way, item by item and attribute by attribute.
- What was one object is one after, wherever it is held. So where the old one
  cannot be taken, as where a method of the new one is what is called in every
  frame, whatever held the old one holds the new, which has all that the old
  one did.
- What belongs to the run before is left behind, with whatever holds it: a
  thing, a maker, and what is open until it is closed. Such a variable
  has what the new run gave it.

A feed is one of these last, and what it listens to goes on all the same: the
line itself is handed to the feed that the new body opens in the place of the
one before, for the same address or by the same source. :meth:`Handing.feed_before` says
which that is, and it takes the line over once the new version has drawn.

Nothing of the version before is changed, but that the two then hold some of
the same values.
"""

from __future__ import annotations

import copy
import gc
import threading
import types
import weakref
from collections import deque
from collections.abc import Callable, Hashable, Iterable, Iterator
from functools import partial
from typing import Any, TypeVar

from sigil.elements.clean import same
from sigil.elements.element import Element
from sigil.signals import Computed, Signal
from sigil.signals.owner import Given, Owner, Site
from sigil.signals.rows import Failure, Row, Rows, failures
from ._edits import Call, Edits, Led, Scope
from .compositor import is_maker

__all__ = ["Handing", "code_of"]

# What a value holds: signals, what is another in the new version, as a function of the sketch and what one works out are
# and whatever else something was found to stand for, and what belongs to the run.
_SIGNALS, _OTHERS, _RUN = 1, 2, 4

# What holds nothing that matters here, and is met most.
_PLAIN = (int, float, complex, str, bytes, bool, type(None), type(Ellipsis), range, slice, types.ModuleType,
          types.BuiltinFunctionType, weakref.ref)
_GOING = (types.GeneratorType, types.CoroutineType, types.AsyncGeneratorType, types.FrameType)
_SHARED = (type(threading.Lock()), type(threading.RLock()), threading.Condition, threading.Semaphore)
# The views of a dictionary, each with what makes one.
_VIEWS = {type(view({})): view for view in (dict.keys, dict.values, dict.items)}
_NOTHING = object()

T = TypeVar("T")


class _Left(Exception):
    """A value is left behind."""


def code_of(function: Any) -> types.CodeType | None:
    """The code of what an author gave to be called: a function, a method, either with arguments bound, or an object."""
    while isinstance(function, partial):
        function = function.func
    function = getattr(function, "__func__", function)
    if not isinstance(function, types.FunctionType):
        function = getattr(type(function), "__call__", None)
    return function.__code__ if isinstance(function, types.FunctionType) else None


def _held(owner: Owner, feeds: Iterable[Any]) -> list[Given]:
    """The functions a body gave to be called later, which are what holds its variables, the components of its lists and
    the sources of those of the ``feeds`` that are its own."""
    return [*owner.given, *(Given(component, rows.site) for rows in owner.lists for component in rows.components),
            *(Given(each.address, each.calls) for each in feeds if each.owner is owner and callable(each.address))]


class Handing:
    """Hands the values of one version to the next, whose files differ by ``edits``.

    ``before`` and ``after`` are the namespaces of the sketch's file and of
    those beside it, by the path of each, and ``owner`` that of the old
    body. The classes the two share are to be given their new code first.
    :meth:`body` is called once the new body has run, and :meth:`row` with
    each row as it is made; neither where it ``hands_values`` not, and says
    only which feeds are to go on, by :meth:`feed_before`, which is asked while
    the bodies run.
    """

    def __init__(self, edits: Edits, before: dict[str, dict], after: dict[str, dict], owner: Owner, hands_values: bool = True) -> None:
        self._edits, self._before, self._after, self._body_before = edits, before, after, owner
        # The feeds of the version before, and what kept rows out of it, before the next begins in its place.
        self._opened, self._failed = [*owner.work.feeds], [each.what for each in failures(owner.work)]
        self.hands_values = hands_values
        # The names of the modules the sketch's own classes are of.
        self._modules = {namespace.get("__name__") for namespace in (*before.values(), *after.values())}
        self._globals = {id(namespace) for namespace in before.values()}
        self._classes = {value for namespace in after.values() for value in namespace.values() if isinstance(value, type)}
        #: Whether any variable took up a value that is another than the new version began it with.
        self.handed = False
        # What stands for each object of the version before, by its identity, with that object, so that it stays known.
        self._stands: dict[int, tuple[object, object]] = {}
        # What is to be written once all that a variable holds is known to be handed on, and what was noted since then.
        self._writes: list[Callable[[], object]] = []
        self._noted: list[int] = []
        # What holds a variable of the new version and was dealt with, a cell or a function with the name or the place there.
        self._dealt: dict[tuple[int, int | str | None], object] = {}
        self._owners: dict[Owner, Owner] = {}
        # The calls each site was, by the codes and the offsets that make it.
        self._sites: dict[tuple, tuple[Call | None, ...]] = {}
        # The list each list of the new version was.
        self._lists: dict[Rows, Rows] = {}
        # The rows of each list of the version before by what each item is in the new one, those of equal items last first.
        self._rows: dict[Rows, dict[Hashable, list[Row]]] = {}
        # The row each row of the new version was, once that was asked, and the feeds whose line another is to have.
        self._rows_before: dict[Row, Row | None] = {}
        # What holds nothing of the sketch's files, by its identity, with itself.
        self._plain: dict[int, object] = {}
        self._feeds: set[object] = set()

    # -- whose values ------------------------------------------------------------

    def body(self, after: Owner, component: Any) -> None:
        """Hands on what the later functions of a sketch's body hold, and what stands at the top of its files."""
        self._note(self._body_before.time, after.time)
        self._owner(self._body_before, after, component)
        for file, namespace in self._after.items():
            if file in self._before:
                top = self._edits.tops(file)[1]
                old = self._before[file]
                self._hand([(partial(namespace.__setitem__, name), old[name], namespace[name],
                             self._edits.begins_anew(top, name))
                            for name in list(top.begun) if name in old and name in namespace
                            and not isinstance(namespace[name], types.ModuleType)])
        self._begin_sources(after)

    def row(self, row: Row) -> Row | None:
        """Hands on what the later functions of a row hold, where the version before had a row of its key, and answers that."""
        before = self._row_before(row)
        if before is not None:
            self._owner(before.owner, row.owner, row.component)
        self._begin_sources(row.owner)
        return before

    def _begin_sources(self, owner: Owner) -> None:
        """Has the feeds of a body listen that were given a source, now that this holds what it is to."""
        for each in [*owner.work.feeds]:
            if each.owner is owner and callable(each.address):
                each.begin_source(self.feed_before(each))

    def _row_before(self, row: Row) -> Row | None:
        """The row of the version before that a row is, or ``None``.

        Rows of equal keys take up those of before in the order of the list,
        which is the order they are made in.
        """
        if row not in self._rows_before:
            self._rows_before[row] = before = self._take_row(row)
            if before is not None and not self._are_one(before.component, row.component):
                self._rows_before[row] = None
        return self._rows_before[row]

    def _take_row(self, row: Row) -> Row | None:
        rows = self._lists.get(row.rows)
        if rows is None:
            return None
        known = self._rows.get(rows)
        if known is None:
            known = self._rows[rows] = {}
            for each in reversed(rows.listed()):
                known.setdefault(self._now(each.key), []).append(each)
        return known[row.key].pop() if known.get(row.key) else None

    def feed_before(self, opened: Any) -> Any:
        """The feed of the version before that one a body opens now goes on in the place of, or ``None``.

        For an address it is the one that was opened at the same place in the
        body for the same address, else one that the same component opened for
        that elsewhere, else the only one there is of it. For a source it is
        the one at the same place, where the source is as it was and holds the
        very things that the new one does; it is asked for once those are
        handed on.
        """
        owner, row = self._body_before, opened.owner.row
        if row is not None:
            before = self._row_before(row)
            owner = None if before is None else before.owner
        calls = self._calls(opened.calls, False)
        waiting = [each for each in self._opened if each not in self._feeds]
        # Where no values are handed on, no list of rows is known for the one it was, so any component will do.
        own = [each for each in waiting if each.owner is owner or not self.hands_values]
        there = [each for each in own if self._calls(each.calls, True) == calls]
        if isinstance(opened.address, str):
            own, there, waiting = ([each for each in some if each.address == opened.address] for some in (own, there, waiting))
            found = [*there, *own, *(waiting if len(waiting) == 1 else ())]
        else:
            found = [each for each in there if self._is_as_it_was(each.address, opened)]
        if not found:
            return None
        self._feeds.add(found[0])
        return found[0].feed

    def _is_as_it_was(self, source: Any, opened: Any) -> bool:
        """Whether the source a feed is opened by now is the one it was, with nothing of it edited nor of what it reads."""
        call = self._edits.call(*opened.calls[-1]) if opened.calls else None
        return (callable(source) and call is not None and not self._edits.is_given_anew(call, self._led(opened.calls))
                and self._does_the_same(source, opened.address, set()))

    def _does_the_same(self, then: Any, now: Any, seen: set[int]) -> bool:
        """Whether a value of the version before is as good as the one that stands in its place, so that what holds it may go on.

        It is where they are the same object, or equal ones that nothing
        alters, or functions whose text is the same and that hold and read
        what is as good.
        """
        if then is now or id(now) in seen:
            return True
        if type(then) is not type(now):
            return False
        seen.add(id(now))
        if isinstance(then, types.ModuleType):
            return then.__name__ == now.__name__
        if isinstance(then, tuple):
            parts = [*zip(then, now)] if len(then) == len(now) else None
        elif isinstance(then, partial):
            parts = [(then.func, now.func), (then.args, now.args), *((then.keywords.get(name), each) for name, each in now.keywords.items())]
        elif isinstance(then, types.MethodType):
            if self._edits.asks_an_edited_method([now.__name__]):
                return False
            parts = [(then.__self__, now.__self__), (then.__func__, now.__func__)]
        elif isinstance(then, types.FunctionType):
            parts = [(_defaults(then).get(name), each) for name, each in _defaults(now).items()]
            parts += [(_content(before), _content(after)) for before, after in zip(then.__closure__ or (), now.__closure__ or ())]
            parts += [(then.__globals__[name], now.__globals__[name]) for name in _names(now.__code__)
                      if name in then.__globals__ and name in now.__globals__]
            if not self._are_one(then, now) or self._edits.asks_an_edited_method(_names(now.__code__)):
                return False
        elif isinstance(then, type):
            return then.__qualname__ == now.__qualname__
        else:
            return isinstance(then, _PLAIN) and then == now
        return parts is not None and all(self._does_the_same(*each, seen) for each in parts)

    def may_be_another(self, value: object) -> bool:
        """Whether a value that stands in the new version as in the one before may be drawn, measured or placed by otherwise.

        It is where it holds a function of the sketch's files or an object
        of a class of theirs, whose code may be another, or may read what is.
        What was looked into and holds none is known by its identity, for as long as this is.
        """
        waiting, seen = [value], {}
        while waiting:
            each = waiting.pop()
            if isinstance(each, _PLAIN) or id(each) in self._plain or id(each) in seen:
                continue
            seen[id(each)] = each
            kind = type(each)
            if isinstance(each, types.FunctionType):
                if each.__globals__.get("__name__") in self._modules:
                    return True
                waiting += [_content(cell) for cell in each.__closure__ or ()]
            elif isinstance(each, types.MethodType):
                waiting += each.__func__, each.__self__
            elif (each if isinstance(each, type) else kind).__module__ in self._modules:
                return True
            elif not (isinstance(each, (type, Element, Owner, Signal, Computed)) or is_maker(each) or kind.__module__ == "numpy"):
                waiting += [part for part in gc.get_referents(each) if part is not kind]
        self._plain.update(seen)
        return False

    def went_without(self, failure: Failure) -> bool:
        """Whether the version before was without a row too, since something raised the same."""
        return failure.what in self._failed

    def _now(self, key: Hashable) -> Hashable:
        """What stands in the new version for the item a row was of."""
        if isinstance(key, tuple):
            parts = [self._now(each) for each in key]
            return type(key)(*parts) if hasattr(key, "_fields") else tuple(parts)
        known = self._stands.get(id(key))
        return key if known is None else known[1]

    def _owner(self, before: Owner, after: Owner, component: Any) -> None:
        self._owners[after] = before
        code = code_of(component)
        body = None if code is None else self._edits.after(code)
        variables: list[tuple] = []
        anchors: list[tuple[object, object, bool | None]] = []
        # A variable of the body itself is known by its name, whichever functions hold it.
        old = {name: cell for function, _ in _held(before, self._opened) for scope, name, cell in self._cells(function, self._edits.before)
               if body is not None and scope is body.other}
        for function, _ in _held(after, after.work.feeds):
            for scope, name, cell in self._cells(function, self._edits.after):
                if scope is body and name in old:
                    self._variable(variables, scope, name, old[name], cell, {body: None})
        lists = [[(rows, Given(rows.made.component, rows.site)) for rows in owner.lists] for owner in (before, after)]
        for then, now in self._pairs(*lists):
            self._lists[now] = then
            call, before_it = (self._edits.call(*rows.site[-1], old) if rows.site else None for rows, old in ((now, False), (then, True)))
            # Two may be paired by their components alone, where the call that makes this one is what another list was made by.
            anew = (self._edits.is_listed_anew(call, self._led(now.site))
                    or call is not None and call.other is not None and call.other is not before_it)
            self._once(variables, now, None, now.go_through, then.made.given, now.made.given, anew)
        # The object that a source is a method of is a variable that the feed holds, for the source to go on by it.
        sources = {id(each.address): each for each in after.work.feeds
                   if each.owner is after and isinstance(each.address, types.MethodType)}
        pairs = []
        for then, now in self._pairs(*([(each, each) for each in _held(owner, feeds)]
                                       for owner, feeds in ((before, self._opened), (after, after.work.feeds)))):
            pairs.append((then.function, now.function))
            self._functions(then.function, now, variables, anchors, sources.get(id(now.function)))
        self._hand(variables, anchors)
        frames = {id(called.function): called for called in before.frames}
        for then, now in pairs:
            called = frames.get(id(then))
            for each in after.frames if called is not None else ():
                if each.function is now:
                    each.go_on(called)

    # -- functions and what they hold ----------------------------------------------

    def _pairs(self, before: list[tuple[T, Given]], after: list[tuple[T, Given]]) -> Iterator[tuple[T, T]]:
        """What two bodies gave that is one, each with the function it was given with.

        Two are where the functions are and the calls that led to them, so
        what one component made is not taken for what another call of it did.
        Those that one call led to, as in a loop, are taken in their order.
        """
        # The call that gives the function itself may be another where the function is edited in it.
        for last in (None, -1):
            waiting: dict[tuple, deque[T]] = {}
            for each, (function, site) in before:
                waiting.setdefault((code_of(function), self._calls(site[:last], True)), deque()).append(each)
            left = []
            for each, given in after:
                code = code_of(given.function)
                scope = None if code is None else self._edits.after(code)
                known = None
                if scope is not None and scope.other is not None:
                    known = waiting.get((scope.other.code, self._calls(given.site[:last], False)))
                if known:
                    one = known.popleft()
                    yield one, each
                else:
                    left.append((each, given))
            remaining = {id(each) for some in waiting.values() for each in some}
            before, after = [each for each in before if id(each[0]) in remaining], left

    def _calls(self, site: Site, before: bool) -> tuple[Call | None, ...]:
        """The calls that led to a function, each as that of the version before."""
        known = before, *[(id(code), offset) for code, offset in site]
        calls = self._sites.get(known)
        if calls is None:
            found = [self._edits.call(code, offset, before) for code, offset in site]
            # One that was in no version before is itself, which is none of that.
            calls = tuple([call if before or call is None else call.other or call for call in found])
            self._sites[known] = calls
        return calls

    def _led(self, site: Site) -> Led:
        """The calls that led to a function of the new version, by the functions they called."""
        led: dict[Scope, Call | None] = {}
        called = None
        for code, offset in site:
            scope = self._edits.after(code)
            if scope is not None:
                led[scope] = called
            called = self._edits.call(code, offset)
        return led

    def _are_one(self, before: Any, after: Any) -> bool:
        then, now = code_of(before), code_of(after)
        scope = None if now is None else self._edits.after(now)
        return scope is not None and scope.other is not None and then is not None and scope.other.code == then

    def _cells(self, function: Any, written: Callable[[types.CodeType], Scope | None]) -> Iterator[tuple[Scope, str, Any]]:
        """The variables a function holds, and the functions it holds do: where each is bound, its name and its cell."""
        waiting, seen = [function], set()
        while waiting:
            function = waiting.pop()
            while isinstance(function, partial):
                function = function.func
            function = getattr(function, "__func__", function)
            if not isinstance(function, types.FunctionType) or id(function) in seen:
                continue
            seen.add(id(function))
            scope = written(function.__code__)
            if scope is None:
                continue
            for name, cell in zip(function.__code__.co_freevars, function.__closure__ or ()):
                content = _content(cell)
                bound = None if scope.outer is None else scope.outer.binding(name)
                if bound is not None and content is not _NOTHING:
                    yield bound, name, cell
                waiting.append(content)

    def _variable(self, variables: list[tuple], scope: Scope, name: str, old: Any, new: Any, led: Led) -> None:
        """Notes the cell of a variable of the new version, with what it held in the one before."""
        then, now = _content(old), _content(new)
        if then is _NOTHING or now is _NOTHING:
            return
        # A parameter that something else than the sketch gives, as each gives the item of a row, has what it was given.
        anew = (name in scope.parameters and not self._edits.is_known(scope, name, led)
                or self._edits.begins_anew(scope, name, led))
        self._once(variables, new, None, partial(setattr, new, "cell_contents"), then, now, anew)

    def _once(self, variables: list[tuple], holder: object, which: int | str | None, *variable: Any) -> None:
        """Notes a variable once: what writes it, what it held, what it holds now and whether it begins anew."""
        if (id(holder), which) not in self._dealt:
            self._dealt[id(holder), which] = holder
            variables.append(variable)

    def _functions(self, before: Any, given: Given, variables: list[tuple], anchors: list, source_of: Any = None) -> None:
        """Pairs what two functions hold that are one: their variables, what is bound to them, and the object a method is of.

        That is taken as it is for the source of a feed, ``source_of``, and is filled for any other.
        """
        led = self._led(given.site)
        call = self._edits.call(*given.site[-1]) if given.site else None
        waiting, seen = [(before, given.function)], set()
        while waiting:
            then, now = waiting.pop()
            if id(now) in seen or not self._are_one(then, now):
                continue
            seen.add(id(now))
            if isinstance(then, partial) and isinstance(now, partial):
                scope = self._edits.after(code_of(now.func))
                for which in (*range(min(len(then.args), len(now.args))), *(then.keywords.keys() & now.keywords.keys())):
                    old, new = ((each.args if isinstance(which, int) else each.keywords)[which] for each in (then, now))
                    anew = call is not None and self._edits.is_bound_anew(call, scope, len(now.args), which, led)
                    self._once(variables, now, which, partial(_bind, now, which), old, new, anew)
                    waiting.append((old, new))
                waiting.append((then.func, now.func))
            elif isinstance(then, types.MethodType) and isinstance(now, types.MethodType):
                asked = None if call is None else self._edits.is_asked_anew(call, now.__name__, led)
                if source_of is not None and now is given.function:
                    self._once(variables, source_of, None, source_of.have_source_of, then.__self__, now.__self__,
                               self._is_made_otherwise(type(now.__self__)) if asked is None else asked)
                else:
                    anchors.append((then.__self__, now.__self__, asked))
                waiting.append((then.__func__, now.__func__))
            elif isinstance(then, types.FunctionType) and isinstance(now, types.FunctionType):
                scope = self._edits.after(now.__code__)
                before, after = _defaults(then), _defaults(now)
                for name in before.keys() & after.keys():
                    self._once(variables, now, name, partial(_set_default, now, name), before[name], after[name],
                               self._edits.begins_anew(scope, name, {**led, scope: None}))
                    waiting.append((before[name], after[name]))
                cells = dict(zip(then.__code__.co_freevars, then.__closure__ or ()))
                for name, cell in zip(now.__code__.co_freevars, now.__closure__ or ()):
                    if name in cells and name != "__class__":
                        waiting.append((_content(cells[name]), _content(cell)))
                        bound = scope.outer.binding(name)
                        if bound is not None and bound.other is not None:
                            self._variable(variables, bound, name, cells[name], cell, led)
            elif type(then) is type(now) and self._is_own(type(now)):
                anchors.append((then, now, None))

    # -- values ----------------------------------------------------------------------

    def _hand(self, variables: list[tuple], anchors: Iterable[tuple[object, object, bool | None]] = ()) -> None:
        """Hands on variables, each what writes it, what it held, what it holds now and whether it begins anew.

        ``anchors`` are the objects that a method was given of, each what it
        was, what it is and whether it begins anew, where that is known.
        """
        for _, old, new, anew in variables:
            if anew and type(old) is type(new) and not isinstance(old, _PLAIN):
                # What holds the old one as well is to hold the new.
                self._note(old, new)
        # What a method is of is not another, so that takes over what the old one held; and it is that wherever else the
        # old one is held, in another of these too, so all are known before any is filled.
        fill = []
        for old, new, anew in anchors:
            if id(old) not in self._stands and old is not new and not isinstance(old, _PLAIN):
                self._note(old, new)
                if type(old) is type(new) and not (self._is_made_otherwise(type(new)) if anew is None else anew):
                    fill.append((old, new))
        for old, new in fill:
            self._handed(self._filled, old, new)
        # Signals first, since those are known by themselves wherever else one is held.
        for write, old, new, anew in sorted(variables, key=lambda each: not isinstance(each[1], Signal)):
            if not anew:
                value = self._handed(self._value, old, new)
                if value is not new and value is not _NOTHING:
                    self.handed = self.handed or not same(value, new)
                    write(value)
        self._noted.clear()

    def _handed(self, find: Callable[[Any, Any], Any], old: Any, new: Any) -> Any:
        """What a variable is to hold, once all it takes to has been written, or that it is left with what it has."""
        self._writes, self._noted = [], []
        try:
            value = find(old, new)
        except _Left:
            for each in self._noted:
                del self._stands[each]
            return _NOTHING
        for write in self._writes:
            write()
        self.handed = self.handed or bool(self._writes)
        return value

    def _note(self, old: object, new: object) -> None:
        if id(old) not in self._stands:
            self._noted.append(id(old))
        self._stands[id(old)] = old, new

    def _filled(self, old: Any, new: Any) -> Any:
        if self._holds(old) & _RUN:
            raise _Left
        self._taken_over(old, new)
        return new

    def _value(self, old: Any, new: Any) -> Any:
        """What stands in the new version for a value of the one before, where ``new`` is what it has in its place."""
        if old is new or isinstance(old, _PLAIN):
            return old
        known = self._stands.get(id(old))
        if known is not None:
            return known[1]
        if isinstance(old, Signal) and isinstance(new, Signal):
            self._note(old, new)
            try:
                value = self._value(old._value, new._value)
                # One that is only equal is another object than whatever else holds the old one has.
                if not same(value, new._value) or not isinstance(value, _PLAIN):
                    self._writes.append(partial(new._hold, value))
            except _Left:
                pass
            return new
        holds = self._holds(old)
        if holds & _RUN:
            raise _Left
        if not holds:
            self._note(old, old)
            return old
        alike = new is not _NOTHING and type(old) is type(new)
        if isinstance(old, tuple):
            items = self._items(old, new if alike else ())
            return type(old)(*items) if hasattr(old, "_fields") else type(old)(items)
        if type(old) in _VIEWS:
            # What it is a view of is all it refers to.
            seen, there = gc.get_referents(old)[0], gc.get_referents(new)[0] if alike else _NOTHING
            held = self._value(seen, there)
            return new if held is there else _VIEWS[type(old)](held)
        if alike and self._taken_over(old, new):
            return new
        if new is not _NOTHING and self._stays(old, new):
            self._note(old, new)
            return new
        if holds == _SIGNALS and not alike:
            # It came to be as the sketch ran, so no thing of the new run follows what stands for it there.
            self._note(old, old)
            return old
        if not alike and (isinstance(old, (list, deque, dict, set)) or self._is_own(type(old))):
            # It came to be so as well, and holds what is another now.
            made = copy.copy(old)
            if self._taken_over(old, made, new=False):
                return made
        raise _Left

    def _items(self, old: Any, new: Any) -> list:
        there = [*new, *[_NOTHING] * (len(old) - len(new))]
        return [self._value(item, other) for item, other in zip(old, there)]

    def _taken_over(self, old: Any, into: Any, new: bool = True) -> bool:
        """Has a list, a dictionary or an object of the sketch's own take over what another held; says whether it is one.

        That is one of the new version, whose parts stand where the old ones
        did, or with ``new`` false a copy, whose parts say nothing.
        """
        if isinstance(old, (list, deque)):
            self._note(old, into)
            items = self._items(old, into if new else ())
            self._writes.append(lambda: (into.clear(), into.extend(items)))
        elif isinstance(old, dict):
            self._note(old, into)
            there = into if new else {}
            held = [(self._value(name, _NOTHING), value) for name, value in old.items()]
            held = {name: self._value(value, there.get(name, _NOTHING)) for name, value in held}
            self._writes.append(lambda: (into.clear(), into.update(held)))
        elif isinstance(old, set) and all(id(each) in self._stands or not self._holds(each) for each in old):
            # Nothing says which member of one is which of the other, and none needs to be told of one that is known.
            self._note(old, into)
            members = [self._value(each, _NOTHING) for each in old]
            self._writes.append(lambda: (into.clear(), into.update(members)))
        elif self._is_own(type(into)):
            self._note(old, into)
            present = dict(_attributes(into)) if new else {}
            for name, value in _attributes(old):
                self._writes.append(partial(object.__setattr__, into, name, self._value(value, present.get(name, _NOTHING))))
        else:
            return False
        return True

    def _stays(self, old: Any, new: Any) -> bool:
        """Whether a function, or what one works out, is the very same one in the new version, where nothing is handed on."""
        if isinstance(old, Computed) and isinstance(new, Computed):
            old, new = old._function, new._function
        return self._are_one(old, new)

    def _is_own(self, kind: type) -> bool:
        """Whether a class is one of the sketch's files."""
        return kind in self._classes and kind.__module__ in self._modules

    def _is_made_otherwise(self, kind: type) -> bool:
        """Whether the calls that make objects of a class are others than they were."""
        for file, namespace in self._after.items():
            top = self._edits.tops(file)[1]
            if namespace.get(kind.__name__) is kind and kind.__name__ in top.begun:
                made = next((scope for scope in top.inner if scope.name == kind.__name__), None)
                return made is None or self._edits.begins_anew(top, kind.__name__) or self._edits.is_called_otherwise(made)
        return True

    def _holds(self, value: Any) -> int:
        """What there is in a value, however deep, that matters to whether it is handed on."""
        found, waiting, seen = 0, [value], set()
        while waiting:
            each = waiting.pop()
            if isinstance(each, _PLAIN) or id(each) in seen or type(each).__module__.partition(".")[0] == "numpy":
                continue
            seen.add(id(each))
            known = self._stands.get(id(each))
            if known is not None and known[1] is not each and each is not value:
                found |= _OTHERS
            elif isinstance(each, Signal):
                found |= _SIGNALS
                waiting.append(each._value)
            elif isinstance(each, Computed):
                found |= _OTHERS
            elif isinstance(each, types.FunctionType):
                if id(each.__globals__) in self._globals:
                    found |= _OTHERS
                else:
                    waiting += [_content(cell) for cell in each.__closure__ or ()]
            elif isinstance(each, types.MethodType):
                waiting += each.__func__, each.__self__
            elif isinstance(each, type):
                # A class that the new version has no more of the same is the code of the one before.
                if each.__module__ in self._modules and each not in self._classes:
                    found |= _OTHERS
            elif isinstance(each, (Element, Owner, *_GOING)) or self._is_of_the_run(each):
                return _RUN
            else:
                if type(each).__module__ in self._modules and type(each) not in self._classes:
                    found |= _OTHERS
                waiting += [part for part in gc.get_referents(each) if part is not type(each)]
        return found

    def _is_of_the_run(self, value: Any) -> bool:
        """Whether a value draws, or is open until it is closed. An object of the sketch's own is what it holds."""
        kind = type(value)
        if kind.__module__ in self._modules:
            return False
        # What threads wait for each other by is open for as long as anything holds it, and so is a queue, which is made of those.
        if isinstance(value, _SHARED):
            return False
        # What says how it is noted down is a thing of a scene, which stands in the version whose body made it.
        return is_maker(value) or hasattr(kind, "_noted") or hasattr(kind, "__exit__") or callable(getattr(kind, "close", None))


def _content(cell: Any) -> Any:
    try:
        return cell.cell_contents
    except ValueError:
        return _NOTHING


def _names(code: types.CodeType) -> set[str]:
    """The names that a function and those written in it read, or may, at the top of its file."""
    return {*code.co_names, *(name for each in code.co_consts if isinstance(each, types.CodeType) for name in _names(each))}


def _bind(function: partial, which: int | str, value: Any) -> None:
    """Puts another argument in the place of one that is bound to a function."""
    args, keywords = list(function.args), dict(function.keywords)
    (args if isinstance(which, int) else keywords)[which] = value
    function.__setstate__((function.func, tuple(args), keywords, vars(function)))


def _defaults(function: types.FunctionType) -> dict[str, Any]:
    """The default of each parameter that has one."""
    named, given = function.__code__.co_varnames[:function.__code__.co_argcount], function.__defaults__ or ()
    return {**dict(zip(named[len(named) - len(given):], given)), **(function.__kwdefaults__ or {})}


def _set_default(function: types.FunctionType, name: str, value: Any) -> None:
    if name in (function.__kwdefaults__ or ()):
        function.__kwdefaults__[name] = value
    else:
        given = _defaults(function) | {name: value}
        named = function.__code__.co_varnames[:function.__code__.co_argcount]
        function.__defaults__ = tuple([given[each] for each in named if each in given])


def _attributes(value: Any) -> Iterator[tuple[str, Any]]:
    """What an object holds by name, in its dictionary and in the slots of its classes."""
    yield from getattr(value, "__dict__", {}).items()
    for kind in type(value).__mro__:
        for name, member in vars(kind).items():
            if isinstance(member, types.MemberDescriptorType):
                try:
                    yield name, member.__get__(value, type(value))
                except AttributeError:
                    pass
