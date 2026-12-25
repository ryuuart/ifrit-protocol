"""What a component does once a value is another, and once it stands: opening something by its address, sending, measuring.

An :class:`Effect` has a source, a signal or a computed that it is given by
name, and a function that acts on what that comes to. A change of the source
only marks it. It acts at one moment of a frame, once everything stands and is
laid out as the picture of that frame will show it, and before anything is
drawn: :func:`act` is called there, and again after what the effects wrote
was brought up, until none is left to act.

An effect belongs to the component whose body gave it. It rests with that
while its row is on its way out, and ends with it, by the cleanup that its
function answered last.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from functools import partial
from itertools import count
from typing import Any, TypeAlias, TypeVar, overload

from sigil._called import NEVER_RUNS, check_ran, only_begins, takes
from sigil._reports import Site, beside, blame, noted, shown
from . import owner as owners
from .values import Computed, Readable, Signal, Watcher, _answers_same, _brief, _held_already, _same

__all__ = ["act", "effect", "on_mount"]

Value = TypeVar("Value")
#: What an effect calls: it takes the new value and the one before, the new one alone, or nothing.
Acts: TypeAlias = Callable[[Value, Value | None], object] | Callable[[Value], object] | Callable[[], object]
Function = TypeVar("Function", bound=Callable[..., object])
Mounted = TypeVar("Mounted", bound=Callable[[], object])

#: How often effects may bring one another about in one frame.
MOST = 100
# How many are named where they go on for ever.
_NAMED = 6

_numbers = count()


class Effect:
    """One effect: its ``source``, the ``function`` that acts, whose ``owner`` it is and the calls that led to it.

    One of ``on_mount`` has no source, acts once and is ``called`` so.
    """

    __slots__ = ("source", "function", "owner", "site", "called", "number", "_takes", "_defer", "_watcher", "_version", "_before",
                 "_began", "_cleanup")

    def __init__(self, source: Readable[Any] | None, function: Callable[..., object], owner: owners.Owner, takes: int,
                 defer: bool = False) -> None:
        self.source, self.function, self.owner, self.site = source, function, owner, owners.nearest()
        self.called = "on_mount" if source is None else "effect"
        self.number = next(_numbers)
        self._takes, self._defer = takes, defer
        self._watcher: Watcher[Any] = Watcher(Signal(None) if source is None else source, self._hear)
        # Which change of the source it acted on last, counted as that does, and the value it had.
        self._version = 0
        self._before: Any = None
        self._began = False
        self._cleanup: Callable[[], object] | None = None
        owner.give(function)
        owner.cleanups.append(self.end)
        owner.work.has_effects = True
        self._hear()

    def _hear(self) -> None:
        self.owner.work.acting[self] = None

    def act(self, problems: list[Exception]) -> bool:
        """Acts if its source is another than it was, ending first what it began before.

        It answers whether anything may be another by that. What was raised is
        added to ``problems``, but for what an error boundary takes.
        """
        self.owner.work.acting.pop(self, None)
        try:
            value = self._watcher.read()
        except Exception as error:
            blame(error, f"raised by what {self!r} follows, which is given here", self.site)
            if self.owner.handed(error):
                return True
            problems.append(error)
            return False
        if not self._is_another(value):
            return False
        before, self._before, began, self._began = self._before, value, self._began, True
        if not began and self._defer:
            return False
        raised = self._cleaned()
        try:
            with owners.At(owners.EFFECT, self.owner):
                answered = self.function(*(value, before)[:self._takes])
            check_ran(answered, f"the function of {self!r}")
            if callable(answered):
                self._cleanup = answered
            elif hasattr(answered, "close"):
                raise TypeError(f"the function of {self!r} answers {_brief.repr(answered)}, which nothing would close: answer the "
                                "function that does, as in return file.close")
        except Exception as error:
            raised.append(error)
        for problem in raised:
            noted(problem, f"raised by {self!r}, which is given here", self.site, repr(self))
        problems += [problem for problem in raised if not self.owner.handed(problem)]
        return True

    def _is_another(self, value: Any) -> bool:
        """Whether the source was written since, and not back to what it was."""
        source = self._watcher._source
        assert source is not None, "an effect that ended is not asked to act"
        before, self._version = self._version, source._version
        return not self._began or before != self._version and not _is_as(source, self._before, value)

    def _cleaned(self) -> list[Exception]:
        """Ends what it began last, and answers what that raised."""
        cleanup, self._cleanup = self._cleanup, None
        if cleanup is not None:
            try:
                with owners.At(owners.CLEANUP, self.owner):
                    cleanup()
            except Exception as error:
                return [error]
        return []

    def end(self) -> None:
        """Acts no more, and ends what it began."""
        self.owner.work.acting.pop(self, None)
        self._watcher.close()
        self._before = None
        for problem in self._cleaned():
            raise problem

    @property
    def named(self) -> str:
        """What its function is called, that of one with some of what it takes filled in by ``partial`` too."""
        function = self.function
        while isinstance(function, partial):
            function = function.func
        return getattr(function, "__name__", None) or _brief.repr(function)

    def __repr__(self) -> str:
        return f"{self.called}({self.named})" if self.source is None else f"{self.called}({_brief.repr(self.source)}, {self.named})"


def _is_as(source: Signal[Any] | Computed[Any], before: Any, value: Any) -> bool:
    """Whether a value that was written since is no change from the one ``before``, as its source tells two apart."""
    if source._equals is None:
        return (_same if isinstance(source, Computed) else _held_already)(before, value)
    return source._equals is not False and _answers_same(source._equals, before, value)


def act(work: owners.Work, stand: Callable[[], object], brought: Callable[[], object]) -> None:
    """Has every effect of a sketch act whose source is another, again until none is.

    ``stand`` has everything stand as the picture will show it, and is
    called before each round; ``brought`` brings rows about by what one wrote.
    An effect that raises keeps none of the others of its round from acting.
    What was raised is raised once all of them have.
    """
    late: dict[Effect, None] = {}
    for turn in range(MOST):
        # Where a thing is seen may be what an effect follows.
        if work.acting or work.observed or work.has_boundaries or work.failing or work.has_returned:
            stand()
        acted, problems = [], []
        for each in _due(work):
            # One before it may have ended it, or have its row leave.
            if each in work.acting and not each.owner.rests() and each.act(problems):
                acted.append(each)
        if problems:
            raise beside(problems[0], problems[1:])
        if not acted:
            return
        if turn >= MOST // 2:
            late.update(dict.fromkeys(acted))
        brought()
    if _due(work):
        _warn(work, sorted(late, key=lambda each: each.number))


def _due(work: owners.Work) -> list[Effect]:
    """Those that may have to act now, in the order they were given."""
    return sorted((each for each in work.acting if not each.owner.rests()), key=lambda each: each.number)


def _warn(work: owners.Work, going: list[Effect]) -> None:
    """Warns of the effects that go on having one another act, each by the line that gave it, and those of many rows by one of them."""
    by_line: dict[tuple[str, str, str, int | None], Effect] = {}
    for each in going:
        at = shown(*each.site[-1])
        by_line.setdefault((each.called, each.named, at.filename, at.lineno), each)
    file = next(iter(by_line))[2]
    said = [f"{each!r} on line {line}" + ("" if name == file else f" of {os.path.basename(name)}")
            for (_, _, name, line), each in by_line.items()]
    they = "was" if len(said) == 1 else "were"
    if len(said) > _NAMED:
        said[_NAMED:] = [f"{len(said) - _NAMED} more"]
    owners.warn_once(work, lambda: (
        f"{' and '.join(said)} acted again and again, and {they} left at that after {MOST} rounds of one frame, to go on in the "
        "next: what one writes has one act whose source comes from it, or whose row is made for it. Have it write nothing "
        "that its own source comes from, or the list that its row is of"), going[0].site, "given here")


@overload
def effect(source: Readable[Value], function: Acts[Value], /, *, defer: bool = False) -> Acts[Value]: ...


@overload
def effect(source: Readable[Value], /, *, defer: bool = False) -> Callable[[Function], Function]: ...


def effect(source: Any, function: Any = None, /, *, defer: bool = False) -> Any:
    """Has a function called with the value of ``source`` once in every frame in which that is another.

    ``source`` is a signal or a computed. It is written in the body of a
    component, over the function that acts or with it::

        @effect(address)
        def listen(now, before):
            line = open_line(now)
            return line.close

        effect(computed(lambda: level() > 0.8), lambda is_loud: print("loud" if is_loud else "calm"), defer=True)

    The function is given the new value and the one before, which is
    ``None`` the first time, or the new one alone, or nothing, as it asks. A
    parameter with a default is not given, so ``lambda now, name=name: ...``
    in a loop keeps its name, and ``before=None`` stays ``None``. It
    acts first before the first picture, and with ``defer=True`` not until
    the source is another than it was then. After that it acts once in a
    frame in which the source changed, however often it was written, and not
    where the value is what it acted on last. A source that is a computed is
    another only where what that comes to is.

    Where it answers a function, of no arguments, that is called before it
    acts again, and as the component ends. It is to end what this one began.

    It is called once lists and conditions, live values and the layout stand
    as this frame shows them, and before anything is drawn. So a thing that
    is asked where it is says where this picture has it, and what the
    function writes and assigns is in this picture: what follows that is
    brought up, and the effects whose sources are others then act too. What
    it reads is not followed, but for the source. It makes nothing.

    While the row it is of is on its way out it does not act. Those that go
    on bringing one another about are left at that after 100 rounds, are
    warned of once and go on in the next frame.
    """
    if not isinstance(source, Readable):
        raise TypeError(f"effect() follows a signal or a computed, not {_brief.repr(source)}: {_followed_instead(source, function)}")

    def declare(function: Any) -> Any:
        owner = owners.running("effect()", "A sketch that is a class compares the value with that of before in update(self)")
        taken = _checked(function, "effect()", "the new value and the one before", 2)
        Effect(source, function, owner, taken, defer)
        return function

    return declare if function is None else declare(function)


def _followed_instead(source: Any, function: Any) -> str:
    """What to write where what an effect was given to follow is nothing that can be."""
    if isinstance(source, (tuple, list)) and source and all(isinstance(each, Readable) for each in source):
        return "to follow several take one computed of them, as in effect(computed(lambda: (address(), port())), act)"
    if callable(source):
        wrapped = "to have what a function answers followed wrap it, as in effect(computed(lambda: level() > 0.8), act)"
        return wrapped if function is not None else (
            "what it reads is not followed by itself, so the signal comes first, as in @effect(level) over the function that acts "
            f"or effect(level, act); {wrapped}")
    return "write effect(level, act) for a signal named level, and on_mount(act) for what is to be done once"


def on_mount(function: Mounted) -> Mounted:
    """Has ``function`` called once, before the first picture and when all the component made stands as that will show it.

    It is written in the body of a component. The body itself runs before
    anything stands, so what is to measure a thing once is given here::

        @on_mount
        def fit():
            panel.width = max(each.bounds.width for each in lines) + 40

    What it assigns and writes is in the first picture, and takes no
    transition. For a row of a list or of a condition it is called before the first
    picture the row is in, and not again where the row comes back while it
    is on its way out.

    It may answer a function of no arguments, which is called as the
    component ends. What needs nothing that stands is done in the body, with
    :func:`~sigil.on_cleanup`.
    """
    owner = owners.running("on_mount()", "A sketch that is a class asks self.context.tree in update(self)")
    _checked(function, "on_mount()", "nothing", 0)
    Effect(None, function, owner, 0)
    return function


def _checked(function: Any, called: str, given: str, most: int) -> int:
    """Refuses what cannot be called with what there is to give, and answers how much of that it takes."""
    if not callable(function) or isinstance(function, Readable):
        raise TypeError(f"{called} takes a function that is given {given}, not {_brief.repr(function)}: give it without "
                        "calling it")
    if only_begins(function):
        raise TypeError(f"{called} is given {function!r}, {NEVER_RUNS}")
    taken = takes(function, most)
    if taken is None:
        raise TypeError(f"{getattr(function, '__name__', 'it')}() is given {given} by {called}, and asks for more: give what is "
                        f"missing where it is written, as in {'lambda now: act(now, name)' if most else 'lambda: act(name)'}")
    return taken
