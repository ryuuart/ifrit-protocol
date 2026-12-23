"""Signals that repeat: Web Audio's four oscillators, and progress through a period.

A wave swings between ``low`` and ``high``, -1 and 1 unless told
otherwise. Its rate is a ``frequency`` in cycles a second or the
``period`` one cycle takes, once a second when neither is said, and
``phase`` is how far into its cycle it is at time 0, in cycles.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, TypeVar

from .values import seconds

if TYPE_CHECKING:
    import numpy

__all__ = ["Time", "loop", "ping_pong", "sawtooth", "sine", "square", "triangle"]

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
