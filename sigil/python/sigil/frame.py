"""What a component does in every frame.

The body of a component runs once. What moves is written in a function
inside it, put under :func:`use_frame`: that is called in every frame with
the :class:`Frame`, and changes the things the body made by assigning to
them. What it changes is in that very picture. One of a row of a list goes on
for as long as the row is there, and rests while that is on its way out.

A simulation is stepped apart from the pictures: under
``@use_frame(time_step=1 / 240)`` the function is called once for every
whole step the clock has passed, so what it comes to at a time is the same
however many pictures there were on the way.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any, NamedTuple, TypeVar, overload

from sigil.signals import owner as owners
from ._checked import MOST
from ._length import number
from .clock import TOLERANCE
from .context import Context
from .size import Size

__all__ = ["Frame", "use_frame"]


class _Pointer(NamedTuple):
    """Where the pointer is in a frame, in the frame's units, whether it is over it, and whether it is held down."""

    x: float
    y: float
    inside: bool
    pressed: bool


class _Keys(NamedTuple):
    """The keys held down in a frame, by the names a host gives them, such as ``"a"``, ``"Enter"`` and ``"ArrowLeft"``."""

    held: frozenset[str]

    def pressed(self, name: str) -> bool:
        """Whether a key is held down."""
        return name in self.held


@dataclass(frozen=True, slots=True)
class Frame:
    """One turn of a sketch, as a function under :func:`use_frame` is given it."""

    #: Seconds on the sketch's clock; in a function with a ``time_step``, the time of the step.
    time: float
    #: Seconds since the frame before, 0 in the first a function is called in; in a function with a ``time_step``, always that.
    delta: float
    #: The width and the height of the sketch's frame, in its units.
    size: Size
    pointer: _Pointer
    keys: _Keys


Function = TypeVar("Function", bound=Callable[[Frame], object])

# How long before its time a step may be taken at most, in seconds: a quarter of a frame of a display that shows 60 a
# second. A display tells its frames a little early and a little late, and a step of a frame's length is still to be
# taken once in each.
_EARLY = 1 / 240


def _early(time_step: float) -> float:
    """How long before its time a step of a length may be taken, in seconds."""
    return min(TOLERANCE * time_step, _EARLY)


class _Called:
    """A function that a body gave to be called in every frame, or in every step of its own, as it was given."""

    __slots__ = ("function", "time_step", "owner", "_origin", "_taken", "_last")

    def __init__(self, function: Callable[[Frame], object], time_step: float | None, owner: owners.Owner) -> None:
        self.function, self.time_step, self.owner = function, time_step, owner
        # Steps are counted from where the component began, so that adding never drifts.
        self._origin, self._taken = owner.time.peek(), 0
        # The turn of the sketch it was last called in, by its number.
        self._last: int | None = None

    def call(self, frame: Frame) -> None:
        try:
            with owners.At(owners.FRAME, self.owner):
                self.function(frame)
        except Exception as error:
            if not self.owner.handed(error):
                raise

    def due(self, time: float, until: float) -> range:
        """The number of each whole step up to ``until`` that was not taken yet, in a frame at ``time``.

        A frame at a time before the last step sets the count back there, and
        has none.
        """
        last = self._come_to(time, until)
        return range(self._taken + 1, last + 1)

    def at(self, taken: int) -> float:
        """The time of a step by its number."""
        assert self.time_step is not None
        return self._origin + taken * self.time_step

    def rest(self, time: float, until: float) -> None:
        """Lets the steps go by that are due, which none is then called for."""
        self._taken = self._come_to(time, until)

    def go_on(self, before: _Called) -> None:
        """Goes on from where ``before`` has come to, whose place it takes: with its steps, and with a frame that is not its first."""
        if self.time_step == before.time_step:
            self._origin, self._taken = before._origin, before._taken
        if before._last is not None:
            self._last = -1

    def _come_to(self, time: float, until: float) -> int:
        """The number of the last step up to ``until``."""
        assert self.time_step is not None
        if time < self.at(self._taken) - _early(self.time_step) - 1e-9:
            self._origin, self._taken = time, 0
        last = int((until - self._origin) / self.time_step)
        if last - self._taken > MOST:
            raise ValueError(f"time_step={self.time_step} of {self.function.__name__}() comes to more than {MOST} steps "
                             "in one frame: it is in seconds, as in time_step=1 / 240")
        # The division may round to either side of a step that is at the very end.
        last += 1 if _placed(self.at(last + 1)) <= until else -1 if _placed(self.at(last)) > until else 0
        return max(last, self._taken)


def _placed(time: float) -> float:
    """The time of a step as it is put in order: of two lengths the steps that fall on one time are at one time."""
    return round(time, 9)


def run(work: owners.Work, context: Context) -> None:
    """Calls what the components of a sketch gave to be called in a frame, now that the clock stands at that frame's time.

    Those with a step of their own come first, every step of all of them in
    the order of their times, and two at one time in the order they were
    given. Then come the others, in that order. Those of a row on its way
    out are not called.

    A step may be taken a little before its time, and one moment is the end
    for the steps of every length: were a long step let come sooner than a
    short one, it would overtake those before it, more or fewer by how far
    apart the frames are.
    """
    work.turn += 1
    if not work.calls:
        return
    time = context.clock.time
    stepped = [(order, each) for order, each in enumerate(work.calls) if each.time_step is not None]
    until = time + min((_early(each.time_step) for _, each in stepped), default=0.0)
    steps = []
    for order, each in stepped:
        if each.owner.rests():
            each.rest(time, until)
        else:
            steps += [(_placed(each.at(taken)), order, taken, each) for taken in each.due(time, until)]
    steps.sort(key=lambda step: step[:2])
    now = _now(context)
    for _, _, taken, each in steps:
        # What a step before it did may have its row leave.
        if not each.owner.rests():
            # Taken before it is called, so one that raises is not taken again and again.
            each._taken = taken
            each.call(replace(now, time=each.at(taken), delta=each.time_step))
    call(work, context)


def call(work: owners.Work, context: Context) -> None:
    """Calls the functions with no step of their own that were not called in this frame yet, in the order they were given.

    One is called for the first time with no time passed. So a row that was
    made in the middle of a frame, or came back in it, has its things where
    they belong in the first picture they are in.
    """
    waiting = [each for each in work.calls
               if each.time_step is None and each._last != work.turn and not each.owner.rests()]
    if not waiting:
        return
    now = _now(context)
    first = replace(now, delta=0.0)
    for each in waiting:
        if not each.owner.rests():
            new, each._last = each._last is None, work.turn
            each.call(first if new else now)


def _now(context: Context) -> Frame:
    clock, pointer = context.clock, context.pointer
    return Frame(clock.time, max(clock.delta, 0.0), context.size,
                 _Pointer(pointer.x, pointer.y, pointer.inside, pointer.pressed), _Keys(context.keys.held))


@overload
def use_frame(function: Function, /) -> Function: ...


@overload
def use_frame(*, time_step: float) -> Callable[[Function], Function]: ...


def use_frame(function: Any = None, /, *, time_step: float | None = None) -> Any:
    """Has the function under it called in every frame, with the :class:`Frame`.

    It is written in the body of a component, over a function that moves
    what the body made. You never call that function yourself::

        @sketch
        def orbit():
            dot = box(width=20, height=20, border_radius=10, background="#efb87e")

            @use_frame
            def turn(frame):
                dot.translate_x = 100 + 80 * cos(frame.time)
                dot.translate_y = 100 + 80 * sin(frame.time)

            return box(dot)

    It is called before the first picture that what the component made is
    in, with a ``delta`` of 0, and then once in every frame, whether or not a
    picture comes of it: where nothing it wrote is another value, none is
    made. In a component given to ``each`` or ``when`` it is called until the
    item is gone or the condition is otherwise, and again if that is back
    while the row is still leaving.

    With a ``time_step``, in seconds, it is called once for every whole step
    the clock has passed since the component began, and with that for its
    ``delta``. That is for a simulation, which comes to the same at a time
    however many frames there were. All the steps of a frame, of whatever
    lengths, are taken in the order of their times and before the functions
    that have none are called; those are called in the order they were given,
    so one that asks where a thing is before the function that moves it is a
    picture behind. What only follows a thing needs none:
    :func:`~sigil.use_bounds` tells it.

    A step may be taken a little before its time, by 1/240 of a second at
    most and by no more than a quarter of the shortest length in use. So
    where a display keeps the pace of a step each frame has one, though its
    frames are not quite even.
    """
    if time_step is not None:
        if not number("time_step", time_step) > 0:
            raise ValueError(f"time_step is more than zero seconds, not {time_step!r}")
        time_step = float(time_step)
    elif function is None:
        raise TypeError("use_frame goes over a function that takes the frame: write @use_frame, or "
                        "@use_frame(time_step=1 / 240) for steps of one length")

    def declare(function: Any) -> Any:
        owner = owners.running("use_frame", "A sketch that is a class moves what it shows in update(self)")
        _check(function)
        called = _Called(function, time_step, owner)
        owner.frames.append(called)
        owner.give(function)
        owner.work.calls[called] = None
        return function

    return declare if function is None else declare(function)


def _check(function: Any) -> None:
    """Refuses what cannot be called with a frame and nothing else."""
    if not callable(function):
        raise TypeError(f"use_frame goes over a function that takes the frame, not {function!r}")
    try:
        inspect.signature(function).bind(None)
    except TypeError:
        name = getattr(function, "__name__", "it")
        raise TypeError(f"{name}() is called with the frame and nothing else: write def {name}(frame)") from None
    except ValueError:
        # Of a function that is not Python's own what it takes is not always known.
        pass
