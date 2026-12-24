"""What a component does in every frame.

The body of a component runs once. What moves is written in a function
inside it, put under :func:`use_frame`: that is called in every frame with
the :class:`Frame`, and changes the things the body made by assigning to
them. What it changes is in that very picture.

A simulation is stepped apart from the pictures: under
``@use_frame(time_step=1 / 240)`` the function is called once for every
whole step the clock has passed, so what it comes to at a time is the same
however many pictures there were on the way.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Iterator
from dataclasses import dataclass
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
    #: Seconds since the frame before, 0 in the first; in a function with a ``time_step``, always that.
    delta: float
    #: The width and the height of the sketch's frame, in its units.
    size: Size
    pointer: _Pointer
    keys: _Keys


Function = TypeVar("Function", bound=Callable[[Frame], object])


class _Called:
    """A function that a body gave to be called in every frame, or in every step of its own, as it was given."""

    __slots__ = ("function", "time_step", "_origin", "_taken")

    def __init__(self, function: Callable[[Frame], object], time_step: float | None, began: float) -> None:
        self.function, self.time_step = function, time_step
        # Steps are counted from where the component began, so that adding never drifts.
        self._origin, self._taken = began, 0

    def due(self, time: float) -> Iterator[tuple[float, int]]:
        """The time of each whole step passed by ``time`` that was not taken yet, and its number.

        A time before the last step sets the count back there, and has none.
        """
        step = self.time_step
        assert step is not None
        passed = (time - self._origin) / step - self._taken
        if passed < -TOLERANCE:
            self._origin, self._taken = time, 0
            return
        if passed > MOST:
            raise ValueError(f"time_step={step} of {self.function.__name__}() comes to more than {MOST} steps in one "
                             "frame: it is in seconds, as in time_step=1 / 240")
        for taken in range(self._taken + 1, self._taken + 1 + int(passed + TOLERANCE)):
            yield self._origin + taken * step, taken


def run(owner: owners.Owner, context: Context, first: bool) -> None:
    """Calls what a component gave to be called in a frame, now that the clock stands at that frame's time.

    Those with a step of their own come first, every step of all of them in
    the order of their times, and two at one time in the order they were
    given. Then come the others, in that order. ``first`` says that the
    component was just made.
    """
    called: list[_Called] = owner.frames
    if not called:
        return
    clock, pointer = context.clock, context.pointer
    size, keys = context.size, _Keys(context.keys.held)
    at = _Pointer(pointer.x, pointer.y, pointer.inside, pointer.pressed)
    steps = [(round(time, 9), order, time, taken, each) for order, each in enumerate(called) if each.time_step is not None
             for time, taken in each.due(clock.time)]
    steps.sort(key=lambda step: step[:2])
    with owners.At(owners.FRAME, owner):
        for _, _, time, taken, each in steps:
            # Taken before it is called, so one that raises is not taken again and again.
            each._taken = taken
            each.function(Frame(time, each.time_step, size, at, keys))
        now = Frame(clock.time, 0.0 if first else max(clock.delta, 0.0), size, at, keys)
        for each in called:
            if each.time_step is None:
                each.function(now)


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

    It is called before the first picture, with a ``delta`` of 0, and then
    once in every frame, whether or not a picture comes of it: where
    nothing it wrote is another value, none is made.

    With a ``time_step``, in seconds, it is called once for every whole step
    the clock has passed since the component began, and with that for its
    ``delta``. That is for a simulation, which comes to the same at a time
    however many frames there were. All the steps of a frame, of whatever
    lengths, are taken in the order of their times and before the functions
    that have none are called; those are called in the order they were given.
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
        if owners._place is owners.ROW:
            raise RuntimeError(f"use_frame is called {owners.ROW.where}, which runs again where something it read has "
                               "changed and is not ended by itself: call it in the body of the sketch")
        _check(function)
        owner.frames.append(_Called(function, time_step, owner.time.peek()))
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
