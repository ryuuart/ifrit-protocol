"""Values that know who read them, so that a change reaches only those.

A :class:`Signal` holds a value that is written; a :class:`Computed` is a
value worked out from others by a function, kept until something the
function read has changed. Both are read by calling them, and reading one
inside the function of a computed is all it takes to depend on it::

    level = signal(2)
    doubled = computed(lambda: level() * 2)
    doubled()       # 4
    level.set(5)    # runs nothing
    doubled()       # 10

A write works nothing out. It marks what depends on the signal as out of
date, and a computed that is out of date is brought up to date when it is
next read, after whatever it reads, so no reader sees two values that do
not belong together.

A write of what is held already is no change. What cannot be altered, a
number, a text, ``None`` or a tuple of those, is held already where it is
equal, and anything else, a list, a dictionary, an array, an object, where it
is the very same one: two that are equal now may come to differ. Python says
which is which, since only what cannot be altered is to have a hash that goes
by what it holds. So another list is always taken, and one altered in place
and written again is no change: what is held is replaced and never altered. A
list, a dictionary or a view of its keys, values or items, a set, a deque or a
bytearray written again with another length than it had is refused, since it
was altered; where its length is as it was nothing tells that it was.

A computed goes by equality alone: what it comes to is made anew by each run,
and whoever read it is not disturbed where that is equal to what it was. Equal
is the same object, or an ``==`` that answers ``True`` itself: where it raises,
or answers something else as an array does, the value counts as changed.

Either is told otherwise with ``equals=``: ``False`` has every write and every
run be a change, also of an array altered in place, and a function of the
value before and the new one answers whether they are the same.

Both are a :class:`Readable`, which is what an annotation says of whatever
takes either: ``level: Readable[float]``. What may as well be a plain value is
``float | Readable[float]``, and :func:`access` answers the value of any of them.
Neither is true or false itself,
so ``if level:`` is refused, and ``if level():`` asks its value. Nor does either
go into a text by itself: ``f"{level}"`` is refused, and ``f"{level()}"`` has the
value it holds then.

A computed holds what it read; nothing holds those that read it. One that
its author lets go is let go here too.

A :class:`Watcher` is how anything that is no signal follows one: it is told
once that the value may have changed, and reads it when it will. The element
tree follows the live values it is given through watchers, and whatever else
keeps something worked out from a value does so the same way.

Signals are used from the one thread that runs the sketch, which is the one
that makes them, and refuse to be read or written on any other: what is being
read is kept for the whole module and guarded by no lock. What another thread
has to say is brought over by a :class:`~sigil.feed.Feed`. An interruption
on that thread may come between any two steps: what a run gave and what a
write changes are then taken whole before it goes on, and a run it cut
short is as if it had not begun.
"""

from __future__ import annotations

import sys
from collections import deque
from functools import partial
from inspect import CO_ASYNC_GENERATOR, CO_COROUTINE, signature
from numbers import Number
from reprlib import Repr
from threading import current_thread, get_ident
from types import BuiltinMethodType, FunctionType, MemberDescriptorType, MethodType
from typing import (
    TYPE_CHECKING, Any, Callable, ClassVar, Generic, Iterator, Literal, NoReturn, TypeAlias, TypeVar, final, cast, overload)
from weakref import ref

from sigil._reports import authored, begins, first_of, shown, warn
from . import owner as owners

__all__ = ["Computed", "Readable", "Signal", "Watcher", "access", "computed", "signal", "untrack"]

Value = TypeVar("Value")
#: What is read by calling, which is only ever given out: a computed of
#: whole numbers serves where a readable of numbers is asked for.
Answer = TypeVar("Answer", covariant=True)

_Source: TypeAlias = "Signal[Any] | Computed[Any]"
_Reader: TypeAlias = "Computed[Any] | Watcher[Any]"
# What is given to ``equals=`` for values of a type.
_Equals: TypeAlias = Callable[[Value, Value], bool] | Literal[False] | None

# How a computed stands. Whatever reads a stale one is stale itself, or was
# told, so a write goes no further than the stale. While one is being
# brought up to date it is running, whether its own function runs or that
# of something it reads; it is overtaken where something it read is written
# meanwhile, and is stale once it is done.
_CURRENT = 0
_STALE = 1
_RUNNING = 2
_OVERTAKEN = 3

# Noted for a read that got no value, in place of the version read. No
# source ever has it, so the reader's function runs again when next asked.
_NO_VERSION = -1

# What can be altered in place and has a length, and how another is written with one more in it. A view of a
# dictionary is altered as that is, and equals every other of the same one.
_ALTERABLE = {list: "[*items(), item]", dict: "{**items(), name: item}", set: "{*items(), item}",
              bytearray: "items() + more", deque: "deque([*items(), item])",
              **dict.fromkeys(map(type, ({}.keys(), {}.values(), {}.items())), "[*items()]")}
_ALTERED = tuple(_ALTERABLE)
# The values that are never a function's place, each with how the next one is worked out from it. What draws, eases or
# is called back may well stand where a colour's text did, and is told from one that works a value out by what it takes.
_WORKED_OUT = {str: "name() + more", Number: "count() + 1", tuple: "(*items(), item)", frozenset: "items() | {item}",
               bytes: "items() + more", **_ALTERABLE}
_PLAINLY_VALUES = tuple(_WORKED_OUT)

# What has nothing in it that could be altered, and compares to a plain boolean.
_PLAIN = frozenset({bool, int, float, str, type(None)})

_brief = Repr()
_brief.maxother = 80


def _refuse_thread(source: _Source, done: str) -> NoReturn:
    """Refuses what is done to a signal or a computed on another thread than the one that made it, which may be amid a frame."""
    said = f"{_brief.repr(source)} is {done} on the thread '{current_thread().name}'"
    if owners.at_work() is not None:
        raise RuntimeError(
            f"{said}, which runs the sketch, and was made on another, and signals are of the thread that made them alone: make "
            "it in the body, or at the top of a file, and have a Feed bring over what the other thread has to say"
        )
    raise RuntimeError(
        f"{said}, and signals are of the thread that made them alone, which is the one that runs the sketch: "
        "have a Feed bring the value over, as in Feed(source, on_message=lambda message: level.set(message.data)) in the body, where source(arrive) starts the thread, that calls arrive(value), and source answers what stops it"
    )


def _refuse() -> NoReturn:
    raise RuntimeError(
        "a value is read or written while watchers are being told of a change; "
        "what is told only marks what to read, and reads it later"
    )


def _refuse_in_a_telling() -> None:
    """Refuses, as a read does, what asks for values while watchers are being told of a write."""
    if _reads is _REFUSAL:
        _refuse()


class _Refusal(dict[_Source, int]):
    """Stands where reads are noted while watchers are told, and refuses them."""

    def __setitem__(self, source: _Source, version: int) -> None:
        _refuse()


_REFUSAL = _Refusal()


class _Unfollowed(dict[_Source, int]):
    """Stands where reads are noted while what is read is not to be followed, for whoever is at ``outer``.

    ``writes`` says that a signal may be written meanwhile, which it may
    wherever it might have been without this.
    """

    __slots__ = ("outer", "writes")

    def __init__(self, outer: dict[_Source, int] | None) -> None:
        self.outer = outer
        self.writes: bool = outer is None or isinstance(outer, _Unfollowed) and outer.writes

    def __setitem__(self, source: _Source, version: int) -> None:
        # What got no value is noted all the same, as it is for a peek.
        if version == _NO_VERSION and self.outer is not None:
            self.outer[source] = version


# What the function that is running has read so far, each with the version
# it had: None when no function runs, and the refusal while watchers are
# told. A read outside any function costs one look at this name.
_reads: dict[_Source, int] | None = None


def _is_followed() -> bool:
    """Whether what reads now is run again as what it reads is another: not where that is asked for by :func:`untrack`."""
    return _reads is not None and not isinstance(_reads, _Unfollowed)


def _warn_of_passing(said: Callable[[str], str]) -> None:
    """Warns of the line that is running, where a computed or a drawing asks there what no signal tells it of again.

    What it answers is then of the moment that ran. A step of paint, which
    notes nothing, runs in every picture, and what is asked by
    :func:`untrack` is meant to be asked for that moment. ``said`` is what to
    say, given where it is asked.
    """
    place = owners._place
    if (place is owners.COMPUTED or place is owners.DRAWING) and _is_followed():
        owners.warn_here(lambda: said(place.where))


def _asked_once(name: str, of: object, where: str) -> str:
    """What is said of something that is asked of a thing in passing, and that nothing answers as a live value."""
    return (f"'{name}' of {of!r} is asked {where}, and not again as the thing is another: ask in a function under @use_frame, "
            "and hand the answer on by a signal")


def _same(before: object, after: object) -> bool:
    """Whether a value is no change from the one before it."""
    if before is after:
        return True
    try:
        answer: Any = before == after
        if answer is True or answer is False:
            return answer
        # Array libraries compare two numbers of theirs to a boolean of
        # theirs, which has no dimensions and gives the plain one it holds.
        return getattr(answer, "shape", None) == () and answer.item() is True
    except Exception:
        return False


def _held_already(before: object, after: object) -> bool:
    """Whether a signal that holds a value is written the same: that very one, or an equal one of what cannot be altered."""
    if before is after:
        return True
    if before.__class__ in _PLAIN and after.__class__ in _PLAIN:
        return before == after
    try:
        # Refused by what can be altered, and by a tuple that holds such a thing.
        hash(before), hash(after)
    except Exception:
        return False
    return _same(before, after)


def _answers_same(equals: Callable[[Any, Any], object], before: object, after: object) -> bool:
    """Whether an author's own function says that a value is no change, which it does not where it raises.

    It only compares: what it reads is not followed, and it writes no signal.
    """
    global _reads
    outer = _reads
    try:
        _reads = _Unfollowed(outer)
        _reads.writes = False
        return bool(equals(before, after))
    except Exception as error:
        wrong = error
    finally:
        _reads = outer
    _warn_of_equals(equals, wrong)
    return False


def _warn_of_equals(equals: Callable[[Any, Any], object], error: Exception) -> None:
    """Warns that a function given for ``equals=`` raised, on the line of the author's that is to blame."""
    # What it answers may be what cannot be asked whether it is true, and it may be no function of Python's.
    site = begins(equals) or owners.nearest()
    if not first_of(site):
        return
    code = site[-1][0]
    # Not a line of what the function calls in another package.
    raised = [call for call in authored(error) if call[0].co_filename == code.co_filename]
    place = shown(*(raised or site)[-1])
    warn(f"the function of equals= raised {type(error).__name__}: {error}: what is new counts as a change until it "
         "answers whether the value before and the new one are the same", site, place=place)


def _comparing(equals: Any) -> Any:
    """What was given to ``equals=``, or a refusal of what cannot compare two values."""
    if equals is None or equals is False:
        return equals
    wrong = (f"equals= takes a function of the value before and the new one that answers whether they are the same, or "
             f"False, by which every one is a change, not {_brief.repr(equals)}")
    if not callable(equals):
        raise TypeError(wrong)
    try:
        signature(equals).bind(None, None)
    except TypeError:
        raise TypeError(wrong) from None
    except ValueError:
        # Of a function that is not Python's own what it takes is not always known.
        pass
    return equals


def _length(value: object) -> int | None:
    """How many there are in a value that can be altered in place, ``None`` for any other."""
    return len(value) if isinstance(value, _ALTERED) else None


def _mark(changed: _Source, every: bool = False) -> list[ref[_Reader]]:
    """Marks as out of date all that depends on a source, and answers the watchers to tell.

    With ``every`` it goes on through what is stale already, which makes
    good a marking that was interrupted.
    """
    watchers: list[ref[_Reader]] = []
    sources: list[_Source] = [changed]
    seen: set[_Source] = set()
    # The list grows as it is walked, which reaches the nearest first and
    # needs no deeper a stack for a longer chain.
    for source in sources:
        # A copy, since a reader may be collected, and so leave, at any moment.
        for reference in list(source._readers):
            reader = reference()
            if isinstance(reader, Watcher):
                watchers.append(reference)
            elif reader is not None:
                if reader._state == _CURRENT:
                    reader._state = _STALE
                elif reader._state == _RUNNING:
                    reader._state = _OVERTAKEN
                elif not every or reader in seen:
                    continue
                else:
                    seen.add(reader)
                sources.append(reader)
    return watchers


def _tell(watchers: list[ref[_Reader]]) -> None:
    """Tells those of the watchers that are still there and still listen, each once."""
    global _reads
    outer = _reads
    errors: list[BaseException] = []
    try:
        _reads = _REFUSAL
        for reference in watchers:
            watcher = reference()
            # One told before it may have closed this one, or let it go.
            if isinstance(watcher, Watcher) and watcher._listening:
                error = watcher._hear()
                if error is not None:
                    errors.append(error)
        _reads = outer
    except BaseException:
        _reads = outer
        raise
    if len(errors) == 1:
        raise errors[0]
    if errors:
        raise BaseExceptionGroup("several watchers raised when told of a change", errors)


def _apart(function: Callable[[], Answer]) -> Iterator[tuple[Answer | None, Exception | None]]:
    """Runs a function and yields its value and nothing, or nothing and what it raised.

    The frames of an error hold those that called them. They end at this
    one, since a generator that waits has no caller: as long as it is kept
    waiting, the error holds nothing of who asked for the value.
    """
    outcome: list[tuple[Answer | None, Exception | None]] = []
    try:
        outcome.append((function(), None))
    except (RecursionError, MemoryError):
        raise
    except Exception as error:
        outcome.append((None, error))
    # Taken out of the list, so that this frame does not hold the error.
    yield outcome.pop()


def _part(error: Exception, handled: BaseException | None) -> None:
    """Parts an error from what its reader was handling when it was raised."""
    if handled is None:
        return
    waiting: list[BaseException] = [error]
    seen = {id(handled)}
    while waiting:
        raised = waiting.pop()
        seen.add(id(raised))
        if raised.__context__ is handled:
            raised.__context__ = None
        for beneath in (raised.__cause__, raised.__context__):
            if beneath is not None and id(beneath) not in seen:
                waiting.append(beneath)


def _again(error: Exception) -> Exception:
    """A copy of a kept error to raise, so that the kept one gathers no frames of its readers.

    The constructor is not called: an author's own may take other arguments
    than the error holds. An error that cannot be made without it is
    raised itself.
    """
    kind = type(error)
    try:
        make = next(
            vars(base)["__new__"] for base in kind.__mro__
            if isinstance(vars(base).get("__new__"), BuiltinMethodType)
        )
        again = make(kind, *error.args)
        vars(again).update(vars(error))
        notes = getattr(error, "__notes__", None)
        if isinstance(notes, list):
            again.__notes__ = list(notes)
        again.__cause__ = error.__cause__
        again.__context__ = error.__context__
        for base in kind.__mro__:
            for member in vars(base).values():
                if isinstance(member, MemberDescriptorType):
                    try:
                        held = member.__get__(error, kind)
                        # One never set reads as None, and is not one set to it.
                        if held is not None:
                            member.__set__(again, held)
                    except (AttributeError, TypeError):
                        pass  # Not set, or only to be read.
        return again.with_traceback(error.__traceback__)
    except Exception:
        return error


class Readable(Generic[Answer]):
    """What is read by calling it: a :class:`Signal` or a :class:`Computed`.

    It is for annotations, and for ``isinstance``::

        def meter(name: str, level: Readable[float]) -> Element: ...

    What is annotated so takes either, and only reads it. A signal or a
    computed of a narrower type serves too, such as one of whole numbers
    there. A plain function is not one, although it is called alike:
    nothing knows when what it answers has changed.

    None is made of this class itself, and no other class extends it.
    """

    __slots__ = ()

    def __init_subclass__(cls, **options: Any) -> None:
        if cls.__module__ == __name__:
            return
        base = next(kind.__name__ for kind in cls.__mro__[1:] if issubclass(kind, Readable))
        raise TypeError(
            f"{cls.__name__} extends {base}, which is not to be extended: a class with more to it holds a "
            "signal or a computed, and gives that one where the value goes"
        )

    def __init__(self) -> None:
        raise TypeError(
            "a Readable is not made itself, and only says in an annotation that a signal or a computed is "
            "taken: write signal(value) or computed(function)"
        )

    def __call__(self) -> Answer:
        """The value, noted as read by the computed whose function is running."""
        raise NotImplementedError

    def peek(self) -> Answer:
        """The value, without the read being noted: one reading, which nothing follows."""
        raise NotImplementedError

    if not TYPE_CHECKING:
        # A type checker that knew of it would take any name for an attribute.
        def __getattr__(self, name: str) -> NoReturn:
            raise AttributeError(
                f"a {type(self).__name__.lower()} has no attribute '{name}'"
                + ("" if name[0] == "_" else ": what it holds is asked by calling it, as in "
                   f"at().{name} for one named at, and in computed(lambda: at().{name}) for that to be followed")
            )

    def __bool__(self) -> NoReturn:
        # Annotated as never answering, which has a type checker report the test too.
        raise TypeError(
            f"a {type(self).__name__.lower()} is neither true nor false itself: call it to ask its value, "
            "as in level() for one named level"
        )

    def __format__(self, form: str) -> NoReturn:
        raise TypeError(
            f"{_brief.repr(self)} is put into a text here itself, as an f-string does, and the text would never change: for "
            "one named count, text(count, \" pressed\") shows its value and follows it, count() is the value it has now, "
            "and {count!r} names the signal itself"
        )

    if not TYPE_CHECKING:
        # Hidden from a type checker, which reports each as it does of anything that is no number.
        __iadd__ = __isub__ = __imul__ = __itruediv__ = lambda self, by: self._changed_in_place(by)

        def _changed_in_place(self, by: Any) -> NoReturn:
            """Refuses ``dot.x += 1`` where x follows this, and ``level += 1`` for ``level.set(...)``."""
            write = ("write to the signal, as in level.set(level.peek() + 1) for one named level"
                     if self.__class__ is Signal else "write to what its function reads")
            raise TypeError(f"what is changed in place here is not a number but follows {_brief.repr(self)}, or is that "
                            f"itself: {write}, or assign a plain value or another computed in its place")


@final
class Signal(Readable[Value]):
    """A value that is written, and that knows who read it.

    Calling it answers the value and, inside the function of a computed,
    makes that computed depend on it. A copy of a signal is the signal
    itself, so what holds one may be copied and still follows it.

    It is not to be extended: what reads one, a computed, a watcher or an
    element, knows it by its class and takes its value with no call of a
    method. A class with more to it holds a signal.
    """

    __slots__ = ("_value", "_equals", "_length", "_version", "_readers", "_thread", "__weakref__")

    # These stand beside a computed's own, so that either is asked alike.
    _state: ClassVar[int] = _CURRENT
    _made: ClassVar[None] = None

    def __init__(self, value: Value, *, equals: _Equals[Value] = None) -> None:
        self._value = value
        self._equals = None if equals is None else _comparing(equals)
        # The length it had as it was written, which another one later says it was altered by.
        self._length = _length(value)
        # Counts the changes, so that a reader can tell whether what it
        # read is still what is here.
        self._version = 1
        # Those that read this, in the order they came. A dictionary for
        # its order; the values mean nothing.
        self._readers: dict[ref[_Reader], None] = {}
        # The one it is read and written on.
        self._thread = get_ident()

    def __call__(self) -> Value:
        """The value, noted as read by the computed whose function is running."""
        if get_ident() != self._thread:
            _refuse_thread(self, "read")
        if _reads is not None:
            _reads[self] = self._version
        elif owners._place is owners.BODY:
            owners.read_in_body(self)
        return self._value

    def peek(self) -> Value:
        """The value, without the read being noted."""
        if get_ident() != self._thread:
            _refuse_thread(self, "read")
        if _reads is _REFUSAL:
            _refuse()
        return self._value

    def set(self, value: Value) -> None:
        """Writes the value. The one it holds already is no change, and is not taken.

        That is an equal number, text, ``None`` or tuple of those, and of
        anything that can be altered, as a list, an array or an object can,
        only the very one: another is taken, one that is equal too. The
        signal's ``equals=`` has it otherwise.

        Raises :class:`ValueError` where it is the very list, dictionary, view
        of one, set, deque or bytearray held here and has another length than
        when it was written, and :class:`RuntimeError` inside the function of a computed
        and, in a sketch that is a function, inside a drawing, which only read.
        Raises :class:`TypeError` where the signal holds a number, a text or a collection and is given a function
        that takes one value or none, which is not called: the next value is worked out from the one before by
        ``count.set(count() + 1)`` or ``names.set([*names(), "Hat"])``.

        On another thread than the sketch's it raises :class:`RuntimeError`
        too, and so does reading: a :class:`~sigil.feed.Feed` brings a value over.
        """
        if get_ident() != self._thread:
            _refuse_thread(self, "set")
        if _reads is _REFUSAL:
            _refuse()
        # What a drawing reads is not always noted, as in a step of paint, and it only reads all the same.
        if owners._place is owners.DRAWING:
            raise RuntimeError(
                f"Signal({_brief.repr(self._value)}) is written inside a drawing, which only reads: write the "
                "signal where what happened is known, and have the drawing read it"
            )
        if _reads is not None and not (isinstance(_reads, _Unfollowed) and _reads.writes):
            raise RuntimeError(
                f"Signal({_brief.repr(self._value)}) is written while a computed works out "
                "its value; a computed only reads, so write the signal outside it"
            )
        if owners._place is owners.BODY:
            owners.written_in_body(self)
        if value.__class__ in _CALLED and isinstance(self._value, _PLAINLY_VALUES):
            _refuse_called(self, value)
        # Held to the end, since letting a value go may run code of its own.
        before, equals = self._value, self._equals
        same = (_held_already(before, value) if equals is None
                else equals is not False and _answers_same(equals, before, value))
        if same and self._length is not None and _length(before) != self._length:
            # Whoever read it was told nothing, so what else is written now is a change, one equal to it too.
            if value is before:
                kind, another = next((kind, another) for kind, another in _ALTERABLE.items() if isinstance(value, kind))
                raise ValueError(
                    f"Signal({_brief.repr(value)}) is handed back the {kind.__name__} it holds, which was altered in "
                    f"place since it was written, and nothing that reads the signal can tell: hand set() another, "
                    f"such as {another} where the signal is named items, or make the signal with equals=False"
                )
        elif same:
            return
        length = _length(value)
        try:
            self._version += 1
            self._value, self._length = value, length
            if self._readers:
                _tell(_mark(self))
        except BaseException:
            # Interrupted, or raised by a watcher. What is left is done, and
            # nothing is where all were told.
            self._version += 1
            self._value, self._length = value, length
            _tell(_mark(self, every=True))
            raise

    def _hold(self, value: Value) -> None:
        """Holds the very value given, one equal to what it held too or that very one altered since, and tells whoever read it."""
        self._version += 1
        self._value, self._length = value, _length(value)
        if self._readers:
            _tell(_mark(self))

    def __copy__(self) -> Signal[Value]:
        return self

    def __deepcopy__(self, copied: dict[int, Any]) -> Signal[Value]:
        return self

    def __repr__(self) -> str:
        return f"Signal({self._value!r})"


@final
class Computed(Readable[Answer]):
    """A value worked out from others by a function, and kept.

    The function takes no arguments. It runs at the first read, and again
    only at a read after something it read has changed. What it read is
    found anew at each run, so a branch not taken is not depended on. A
    run that answers a value equal to the one before disturbs nobody, or
    one that ``equals`` says is the same.

    What the function raises is kept as a value is: every reader is given
    a copy of the error, without another run, until something the function
    had read changes. It is kept with its traceback, and so with what the
    frames of the function hold. What only cut the run short says nothing
    of the value and is not kept: an interruption, and the stack or the
    memory running out. The next read runs the function again, and so it
    does for a computed that caught such an error out of one it read.

    A computed read for the first time inside the function of another is
    worked out within it, so a chain of some hundreds that no one has read
    yet is deeper than the stack: read it from its near end first. Once
    read, a chain of any length is brought up to date from its far end.

    One that reads itself, directly or through others, raises
    :class:`RuntimeError`. A copy of a computed is the computed itself. As
    a signal, it is held by a class with more to it, and not extended.
    """

    __slots__ = (
        "_function", "_equals", "_value", "_error", "_raising", "_state", "_version",
        "_sources", "_readers", "_reference", "_made", "_called", "_thread", "__weakref__",
    )

    def __init__(self, function: Callable[[], Answer], *, equals: Any = None) -> None:
        if not callable(function):
            raise TypeError(
                f"a computed takes a function of no arguments, not {_brief.repr(function)}"
            )
        if _is_waited_for(function):
            raise TypeError(
                f"a computed takes a function that answers its value, and {_brief.repr(function)} is an async def, which answers "
                "only what is to be waited for: have it run on a thread of its own, by asyncio.run in a source that is given to a "
                "Feed, and have the function given as on_message write a signal"
            )
        self._function = function
        self._equals = None if equals is None else _comparing(equals)
        # What says which of ``each`` and ``when`` made it and for which row, where one of them did.
        self._made: Any = None
        # What it is called in the place of its function, where it is handed to an author who made neither.
        self._called: str | None = None
        self._value: Any = None
        self._error: Exception | None = None
        # What ran the function when it raised, kept waiting with the error.
        self._raising: Iterator[Any] | None = None
        self._state = _STALE
        # Counts the changes of the value; 0 before the first run ends.
        self._version = 0
        self._readers: dict[ref[_Reader], None] = {}
        self._reference: ref[_Reader] = ref(self)
        # A reference takes its hash from what it leads to, and keeps it.
        # It is looked for among the readers once that is gone.
        hash(self._reference)
        self._sources: dict[_Source, int] = {}
        self._thread = get_ident()

    def __call__(self) -> Answer:
        """The function's value, noted as read by the computed whose function is running."""
        if get_ident() != self._thread:
            _refuse_thread(self, "read")
        if self._state != _CURRENT:
            self._refresh()
        if _reads is not None:
            _reads[self] = self._version
        elif owners._place is owners.BODY:
            owners.read_in_body(self)
        if self._error is not None:
            raise _again(self._error)
        return self._value

    def peek(self) -> Answer:
        """The function's value, without the read being noted."""
        if get_ident() != self._thread:
            _refuse_thread(self, "read")
        if _reads is _REFUSAL:
            _refuse()
        if self._state != _CURRENT:
            self._refresh()
        if self._error is not None:
            raise _again(self._error)
        return self._value

    def _refresh(self) -> None:
        """Brings the value up to date, running the function if something it read has changed.

        What the function raises is kept and not raised here. What cuts the
        run short is raised, and leaves this one as out of date as it was.
        """
        global _reads
        outer = _reads
        if outer is _REFUSAL:
            _refuse()
        if self._state >= _RUNNING:
            # Noted even so, and even for a peek: the error this ends in
            # must go once this one no longer leads back to its reader.
            if outer is not None:
                outer[self] = _NO_VERSION
            raise RuntimeError(f"{self!r} reads itself, directly or through others")

        handled = sys.exception()
        # Each waits for the one after it. A list in place of calls within
        # calls, so that a chain worked out before may be of any length.
        steps: list[tuple[Computed[Any], Iterator[Computed[Any] | None]]] = [
            (self, self._changes())
        ]
        # What the last step's run gave, until the step has taken it.
        settling: tuple[dict[_Source, int], bool, Any, Exception | None, Iterator[Any]] | None
        settling = None
        try:
            self._state = _RUNNING
            while steps:
                step, changes = steps[-1]
                # The step itself stands for nothing left to ask of it.
                source = next(changes, step)
                if source is None:
                    reads: dict[_Source, int] = {}
                    _reads = reads
                    raising = _apart(step._function if owners._owner is None
                                     else partial(owners.run, owners.COMPUTED, step._function))
                    value, error = next(raising)
                    changed = (
                        error is not None
                        or step._error is not None
                        or step._version == 0
                        or step._equals is False
                        or not (_same(step._value, value) if step._equals is None
                                else _answers_same(step._equals, step._value, value))
                    )
                    _reads = outer
                    if error is not None:
                        _part(error, handled)
                    settling = reads, changed, value, error, raising
                    step._settle(*settling)
                    # Let go here, where no function runs that would seem to read
                    # what letting them go reads.
                    settling = value = error = raising = None
                elif source is step:
                    step._state = _CURRENT if step._state == _RUNNING else _STALE
                else:
                    steps.append((source, source._changes()))
                    source._state = _RUNNING
                    continue
                if step._state == _STALE and step._readers:
                    # One that read this while it ran may count as current.
                    _tell(_mark(step))
                steps.pop()
        except BaseException as cut:
            _reads = outer
            if settling is not None:
                steps[-1][0]._settle(*settling)
            for step, _ in steps:
                if step._state >= _RUNNING:
                    step._state = _STALE
            if outer is not None:
                # Whoever reads this may catch the error and answer without it.
                outer[self] = _NO_VERSION
            elif isinstance(cut, RecursionError):
                cut.add_note(
                    f"Raised while {self!r} was read. A computed read for the first time by "
                    "another is worked out within it: read a long chain of them from its "
                    "near end first."
                )
            for step, _ in steps:
                if step._state == _STALE and step._readers:
                    _tell(_mark(step))
            raise

    def _run_again(self) -> None:
        """Has the function run at the next read, whatever it read, since it is another than it was."""
        self._sources[_OTHER] = _NO_VERSION
        if self._state == _CURRENT:
            self._state = _STALE
            _tell(_mark(self))

    def _changes(self) -> Iterator[Computed[Any] | None]:
        """Yields what must be brought up to date to know whether the function must run.

        Each is up to date when the next is asked for. None comes last where
        the function must run: it never has, or something it read has changed.

        What it read is asked in the order it was read, and no further
        than the first change. What comes later may be read only because
        of what came before, and so may not be wanted any more.
        """
        if self._version == 0:
            yield None
            return
        for source, version in self._sources.items():
            if (
                isinstance(source, Computed) and source._state == _STALE
                # No version is to be found the same as none.
                and version != _NO_VERSION
            ):
                yield source
            if source._version != version or source._state >= _RUNNING:
                yield None
                return

    def _settle(
        self, reads: dict[_Source, int], changed: bool,
        value: Any, error: Exception | None, raising: Iterator[Any],
    ) -> None:
        """Takes what a run read and gave, in place of what the run before did.

        Called again after it was interrupted, it does what was left.
        """
        # Held to the end, since letting them go may run code of their own,
        # which finds this one whole.
        before = self._sources
        dropped = self._value, self._error, self._raising
        reference = self._reference
        state = _CURRENT
        for source in reads:
            if source not in before:
                source._readers[reference] = None
            # Out of date already where its own run was cut short.
            if source._state == _STALE:
                state = _STALE
        for source in before:
            if source not in reads:
                source._readers.pop(reference, None)
        if changed:
            self._version += 1
            self._value = value
            self._error = error
            self._raising = None if error is None else raising
        self._sources = reads
        self._state = state if self._state == _RUNNING else _STALE
        del dropped

    def __del__(self) -> None:
        # Nothing was read where the constructor raised.
        for source in getattr(self, "_sources", ()):
            source._readers.pop(self._reference, None)

    def __copy__(self) -> Computed[Answer]:
        return self

    def __deepcopy__(self, copied: dict[int, Any]) -> Computed[Answer]:
        return self

    def __repr__(self) -> str:
        if self._made is not None:
            return repr(self._made)
        if self._called is not None:
            return f"<{self._called}>"
        name = getattr(self._function, "__name__", None) or _brief.repr(self._function)
        if self._state >= _RUNNING:
            stands = "being worked out"
        elif self._state == _STALE:
            stands = "not worked out"
        elif self._error is not None:
            stands = f"raises {self._error!r}"
        else:
            stands = repr(self._value)
        return f"Computed({name}: {stands})"


# What is handed to a signal in the place of its value by mistake: a function that was to work it out, and another that
# was to be read.
_CALLED = frozenset({FunctionType, BuiltinMethodType, MethodType, Signal, Computed})


def _is_waited_for(function: Any) -> bool:
    """Whether what a function answers is to be waited for, as that of an ``async def`` is."""
    if function.__class__ is FunctionType:
        return bool(function.__code__.co_flags & (CO_COROUTINE | CO_ASYNC_GENERATOR))
    return isinstance(function, partial) and _is_waited_for(function.func) or isinstance(
        function, MethodType) and _is_waited_for(function.__func__)


def _works_out(function: Any) -> bool:
    """Whether a function takes one value or none and no more, as one does that is to work a value out or was to be called.

    One that takes more is something else, such as a paint, which is given a width and a height.
    """
    try:
        taken = signature(function).parameters.values()
    except (TypeError, ValueError):
        return False
    return len(taken) < 2 and all(each.kind in (each.POSITIONAL_ONLY, each.POSITIONAL_OR_KEYWORD) for each in taken)


def _refuse_called(written: Signal[Any], value: Any) -> None:
    """Refuses a function that was to work the next value out, or that was to be called, which nothing would ever call."""
    kind, another = next((kind, another) for kind, another in _WORKED_OUT.items() if isinstance(written._value, kind))
    holds = {str: "text", Number: "number"}.get(kind, kind.__name__)
    if isinstance(value, Readable):
        raise TypeError(f"{_brief.repr(written)} holds a {holds} and is set to {_brief.repr(value)} itself: hand set() the "
                        "value that holds now, as in count.set(other()) for one named other")
    if _works_out(value):
        name = "count" if kind is Number else "name" if kind is str else "items"
        raise TypeError(f"{_brief.repr(written)} holds a {holds} and is set to a function, which set() does not call: hand it "
                        f"the new value, as in {name}.set({another}) for one named {name}. Where the function itself is "
                        "the value, as an easing is, hand it functools.partial(function)")


# Stands among what a computed read where its function is to run again. No version of it is ever read.
_OTHER: Signal[None] = Signal(None)


class Watcher(Generic[Answer]):
    """Follows one signal or computed for something that is neither, and is told when to read it again.

    This is the door for a plug-in: whatever keeps something worked out from
    a value follows the value through a watcher, as the element tree follows
    those in a description. A layout of elements has the watcher tell its
    ``rearrange``, and a kind of element ``placed.repaint`` or
    ``placed.remeasure``. Whatever keeps its own marks its own::

        class Printed:
            # What a value reads as, worked out again only after it changed.
            def __init__(self, source):
                self.stale = True
                self.watcher = Watcher(source, self.mark)

            def mark(self):
                self.stale = True

            def line(self):
                if self.stale:
                    self.stale = False
                    self.kept = f"{self.watcher.read():.1f}"
                return self.kept

    *Made*: ``Watcher(source, notify)`` takes the signal or the computed, and
    a function of no arguments. It is told of nothing until it has read.

    *Read*: :meth:`read` answers the source's value and listens from then on.

    *Told*: at the next write that may have changed the value, ``notify`` is
    called, once, and not again until the watcher has read again. It says
    *may*: a computed is not worked out by a write, and may turn out to be
    as it was.

    *Closed*: :meth:`close` ends it for good.

    ``notify`` is called inside the write, once everything that depends on
    the signal has been marked, so it only marks something of its own and
    runs nothing an author wrote: whoever writes a signal waits for no
    one's work and is raised no one's error. In it any read of a signal or a
    computed, a peek included, and any write raises :class:`RuntimeError`;
    closing watchers, this one or others, is allowed. What it raises comes
    out of the write, after every other watcher was told. One that is
    interrupted is called once more.

    The watcher holds its source and ``notify``, and nothing in the graph
    holds the watcher: whoever made it keeps it, and one let go is as good
    as closed. One whose ``notify`` leads back to what holds the watcher, as
    a method does, is closed when that is done with, since the two hold
    each other until the garbage collector comes by.
    """

    __slots__ = ("_source", "_notify", "_listening", "_reference", "__weakref__")

    def __init__(self, source: Readable[Answer], notify: Callable[[], object]) -> None:
        if not isinstance(source, (Signal, Computed)):
            raise TypeError(f"a watcher takes a signal or a computed, not {_brief.repr(source)}")
        if not callable(notify):
            raise TypeError(
                f"a watcher tells a function of no arguments, not {_brief.repr(notify)}"
            )
        self._reference: ref[_Reader] = ref(self)
        # Kept by the reference, as for a computed.
        hash(self._reference)
        self._listening = False
        self._notify: Callable[[], object] | None = notify
        self._source: Signal[Answer] | Computed[Answer] | None = source

    def read(self) -> Answer:
        """The source's value, listening for its next change.

        A computed that raises does so here, and is listened to all the
        same. The read is this watcher's alone: a computed whose function
        it is made in does not depend on it.

        Where the value is not one to keep, ``notify`` is called before the
        read ends: the stack or the memory ran out, or the computed caught
        such an error out of one it read. So whoever marks something in
        ``notify`` clears the mark before reading, not after, and marks it
        again where an interruption comes out of the read.
        """
        source = self._source
        if source is None:
            raise RuntimeError("a watcher is read after it was closed")
        if get_ident() != source._thread:
            _refuse_thread(source, "read")
        if _reads is _REFUSAL:
            _refuse()
        # First, since the function about to run may close this watcher, and
        # since a refresh that ends out of date tells those that listen.
        source._readers[self._reference] = None
        self._listening = True
        if isinstance(source, Computed) and source._state != _CURRENT:
            source._refresh()
        if isinstance(source, Computed) and source._error is not None:
            raise _again(source._error)
        return source._value

    def close(self) -> None:
        """Stops listening for good, and lets go of the source and of ``notify``.

        Closing a closed watcher does nothing.
        """
        self._rest()
        self._source = None
        self._notify = None

    def _hear(self) -> BaseException | None:
        """Calls ``notify`` and listens no more, and answers what ``notify`` raised."""
        notify = self._notify
        assert notify is not None, "a watcher that listens is not closed"
        raised: BaseException | None = None
        try:
            notify()
        except Exception as error:
            raised = error
        except BaseException as error:
            raised = error
            # An interruption may have come before anything was marked.
            try:
                notify()
            except BaseException:
                pass
        self._rest()
        return raised

    def _rest(self) -> None:
        """Leaves the source's readers until the next read, so that a write passes it by."""
        self._listening = False
        if self._source is not None:
            self._source._readers.pop(self._reference, None)

    def __del__(self) -> None:
        # Not there where the constructor raised.
        if getattr(self, "_source", None) is not None:
            self.close()

    def __repr__(self) -> str:
        return "Watcher(closed)" if self._source is None else f"Watcher({self._source!r})"


def signal(value: Value, *, equals: _Equals[Value] = None) -> Signal[Value]:
    """A signal holding ``value``.

    Writing what it holds already is no change: an equal number, text or
    tuple of those, and of what can be altered only the very same one.
    ``equals=False`` has every write be a change, as for an array that is
    altered in place and written again::

        samples = signal(numpy.zeros(256), equals=False)
        samples().fill(0.5)
        samples.set(samples())

    A function given to ``equals`` is asked at each write, with the value
    before and the new one, and answers whether they are the same. One that
    raises has said that they are not. The first value is compared to none.
    """
    return Signal(value, equals=equals)


def untrack(function: Callable[[], Answer]) -> Answer:
    """What ``function()`` answers, with nothing that is read meanwhile followed, however deep.

    :meth:`Signal.peek` reads one signal so. This is for a function that
    reads for itself, as one of a library's does::

        total = computed(lambda: count() * untrack(price))

    The computed here runs again for ``count`` alone, and what ``price()``
    comes to then is what its signals hold at that moment. In the body of a
    component it says that what is read is meant to be read once, and
    nothing is warned of, and so it says in the drawing of a canvas of a thing
    that is asked where it is, ``untrack(lambda: card.bounds)``. A computed that
    is shown is worked out once before the thing stands, where ``bounds`` is
    refused: there it is ``untrack(at)`` of ``at = use_bounds(card)``, which is
    zeros until then. The function runs at once and once.
    """
    global _reads
    if not callable(function):
        raise TypeError(f"untrack takes a function of no arguments, not {_brief.repr(function)}: give it without calling "
                        "it, as in untrack(price)")
    outer = _reads
    if outer is _REFUSAL:
        _refuse()
    try:
        _reads = _Unfollowed(outer)
        return function()
    finally:
        _reads = outer


def access(value: Value | Readable[Value]) -> Value:
    """The value of what may be plain or live: what a signal or a computed answers, and anything else as it is.

    It is how a component reads an argument that its caller may write either
    way, inside whatever is to follow it::

        def loud(words: str | Readable[str]):
            return text(computed(lambda: access(words).upper()))

        loud("plain")
        loud(signal("live"))

    Both show capitals, and the second goes on doing so as its signal is
    written. A live one is read as calling it reads it, so in a body it is
    read once, and warned of. A plain function is answered as it is and
    not called.
    """
    return cast(Value, value() if isinstance(value, Readable) else value)


@overload
def computed(function: Callable[[], Answer], /, *, equals: _Equals[Answer] = None) -> Computed[Answer]: ...


@overload
def computed(*, equals: _Equals[Any]) -> Callable[[Callable[[], Answer]], Computed[Answer]]: ...


def computed(function: Any = None, /, *, equals: Any = None) -> Any:
    """A computed of ``function``, which takes no arguments. Serves as a decorator.

    A run that answers a value equal to the one before disturbs nobody.
    ``equals=False`` has every run be a change, and a function given to it is
    asked, with the value before and the new one, whether they are the same::

        @computed(equals=lambda before, new: abs(before - new) < 0.5)
        def height():
            return level() * 100
    """
    if function is None and equals is not None:
        return lambda function: computed(function, equals=equals)
    if owners._place is owners.BODY:
        owners.give(function)
    return Computed(function, equals=equals)
