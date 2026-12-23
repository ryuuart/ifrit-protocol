"""Signals that repeat: Web Audio's four oscillators, and progress through a period.

A wave swings between ``low`` and ``high``, -1 and 1 unless told
otherwise. Its rate is a ``frequency`` in cycles a second or the
``period`` one cycle takes, once a second when neither is said, and
``phase`` is how far into its cycle it is at time 0, in cycles.

``hold`` and ``step_index`` take their rate the same way and answer in
steps: a time that waits for the next cycle, and which cycle it is.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, TypeVar, overload

from .values import finite, seconds

if TYPE_CHECKING:
    import numpy

__all__ = ["Time", "hold", "loop", "ping_pong", "sawtooth", "sine", "square", "step_index", "triangle"]

#: A time, or an array of times, which answers with an array of values.
Time = TypeVar("Time", float, "numpy.ndarray")


def _cycle(time: Time, frequency: float | None, period: float | str | None, phase: float) -> Time:
    """Where in its cycle a wave is, from 0 to 1. One with no rate stands still at its phase."""
    if period is None:
        return (time * (1.0 if frequency is None else frequency) + phase) % 1.0
    if frequency is not None:
        raise ValueError("a wave takes a frequency or a period, not both")
    length = seconds(period)
    return ((time / length if length > 0.0 else time * 0.0) + phase) % 1.0


def _between(wave: Time, low: float, high: float) -> Time:
    return low + (high - low) * (wave + 1.0) / 2.0


def sine(time: Time, low: float = -1.0, high: float = 1.0, *, frequency: float | None = None,
         period: float | str | None = None, phase: float = 0.0) -> Time:
    """A smooth swing: at the middle and rising at the start of its cycle, ``high`` a quarter in."""
    angle = _cycle(time, frequency, period, phase) * math.tau
    if isinstance(angle, float):
        return _between(math.sin(angle), low, high)
    import numpy

    return _between(numpy.sin(angle), low, high)


def triangle(time: Time, low: float = -1.0, high: float = 1.0, *, frequency: float | None = None,
             period: float | str | None = None, phase: float = 0.0) -> Time:
    """There and back at a constant speed, in step with ``sine``."""
    cycle = _cycle(time, frequency, period, phase)
    return _between(4.0 * abs((cycle + 0.75) % 1.0 - 0.5) - 1.0, low, high)


def sawtooth(time: Time, low: float = -1.0, high: float = 1.0, *, frequency: float | None = None,
             period: float | str | None = None, phase: float = 0.0) -> Time:
    """Up at a constant speed, falling from ``high`` to ``low`` at once halfway through its cycle."""
    cycle = _cycle(time, frequency, period, phase)
    return _between(2.0 * ((cycle + 0.5) % 1.0) - 1.0, low, high)


def square(time: Time, low: float = -1.0, high: float = 1.0, *, frequency: float | None = None,
           period: float | str | None = None, phase: float = 0.0, duty: float = 0.5) -> Time:
    """``high`` for the first ``duty`` of each cycle, a part from 0 to 1, and ``low`` for the rest."""
    on = _cycle(time, frequency, period, phase) < duty
    if isinstance(on, bool):
        return high if on else low
    return low + (high - low) * on


def loop(time: float, period: float | str) -> float:
    """Progress from 0 to 1 through a period that repeats."""
    period = seconds(period)
    return (time % period) / period if period > 0.0 else 0.0


def ping_pong(time: float, period: float | str) -> float:
    """Progress from 0 to 1 and back to 0 through a period that repeats."""
    progress = loop(time, period)
    return 1.0 - abs(2.0 * progress - 1.0)


def hold(time: Time, *, frequency: float | None = None, period: float | str | None = None) -> Time:
    """The time at which the step ``time`` is in began, so what is drawn at it moves on ``frequency`` times a second."""
    length = _step_length(frequency, period)
    return _steps_taken(time, length) * length


@overload
def step_index(time: float, *, frequency: float | None = None, period: float | str | None = None) -> int: ...
@overload
def step_index(time: numpy.ndarray, *, frequency: float | None = None,
               period: float | str | None = None) -> numpy.ndarray: ...
def step_index(time: Any, *, frequency: float | None = None, period: float | str | None = None) -> Any:
    """Which step ``time`` is in, a whole number: 0 from the start, and one more ``frequency`` times a second.

    It is an index for whatever changes in steps, such as
    ``random(step_index(time, frequency=3))``.
    """
    steps = _steps_taken(time, _step_length(frequency, period))
    return steps.astype("int64") if getattr(steps, "ndim", 0) else int(steps)


def _step_length(frequency: float | None, period: float | str | None) -> float:
    if period is not None and frequency is not None:
        raise ValueError("steps take a frequency or a period, not both")
    if period is None:
        name, given = "frequency", 1.0 if frequency is None else frequency
    else:
        name, given = "period", seconds(period)
    if not 0.0 < given < math.inf:
        raise ValueError(f"'{name}' of a step is more than 0 and has an end, not {given!r}")
    return 1.0 / given if period is None else given


def _steps_taken(time: Any, length: float) -> Any:
    finite(time=time)
    # A time that is a whole number of steps but for rounding is at the
    # start of its step and not at the end of the one before.
    return (time / length + 1e-9) // 1.0
