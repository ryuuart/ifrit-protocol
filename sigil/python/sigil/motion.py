"""Motion as functions of time.

Everything here answers "what is the value at time ``t``" and nothing here
keeps a clock, so a sketch can be rendered at any time, in any order, and
give the same frame: that is what lets a still be captured, a plate be
compared and a timeline be scrubbed. Time is seconds as a float; where a
length of time is text it is CSS time text such as ``"300ms"``.
"""

from __future__ import annotations

import math
from typing import Callable, Sequence

from ._native import parse_duration

__all__ = [
    "seconds", "clamp", "lerp", "remap", "ease", "cubic_bezier", "tween", "spring",
    "keyframes", "stagger", "loop", "ping_pong", "EASINGS",
]

Easing = Callable[[float], float]


def seconds(duration: float | str) -> float:
    """A length of time in seconds, from a number of seconds or CSS time text."""
    if isinstance(duration, str):
        return parse_duration(duration)
    return float(duration)


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return low if value < low else high if value > high else value


def lerp(start, end, amount: float):
    """The value ``amount`` of the way from ``start`` to ``end``; sequences go element by element."""
    if isinstance(start, (int, float)):
        return start + (end - start) * amount
    return type(start)(lerp(a, b, amount) for a, b in zip(start, end, strict=True))


def remap(value: float, from_low: float, from_high: float, to_low: float, to_high: float) -> float:
    if from_high == from_low:
        return to_low
    return to_low + (value - from_low) * (to_high - to_low) / (from_high - from_low)


def cubic_bezier(x1: float, y1: float, x2: float, y2: float) -> Easing:
    """The CSS ``cubic-bezier()`` timing function through these control points."""

    def curve(t: float, p1: float, p2: float) -> float:
        inverse = 1.0 - t
        return 3 * inverse * inverse * t * p1 + 3 * inverse * t * t * p2 + t * t * t

    def easing(progress: float) -> float:
        progress = clamp(progress)
        low, high = 0.0, 1.0
        # The curve's x is monotonic in its parameter, so bisection finds
        # the parameter whose x is `progress`.
        for _ in range(32):
            middle = (low + high) / 2
            if curve(middle, x1, x2) < progress:
                low = middle
            else:
                high = middle
        return curve((low + high) / 2, y1, y2)

    return easing


def _out_back(progress: float) -> float:
    overshoot = 1.70158
    shifted = progress - 1.0
    return 1.0 + (overshoot + 1.0) * shifted**3 + overshoot * shifted**2


#: The easings a name selects. The CSS keywords mean what CSS means by them.
EASINGS: dict[str, Easing] = {
    "linear": lambda progress: progress,
    "ease": cubic_bezier(0.25, 0.1, 0.25, 1.0),
    "ease-in": cubic_bezier(0.42, 0.0, 1.0, 1.0),
    "ease-out": cubic_bezier(0.0, 0.0, 0.58, 1.0),
    "ease-in-out": cubic_bezier(0.42, 0.0, 0.58, 1.0),
    "quad-in": lambda progress: progress * progress,
    "quad-out": lambda progress: 1.0 - (1.0 - progress) ** 2,
    "cubic-in": lambda progress: progress**3,
    "cubic-out": lambda progress: 1.0 - (1.0 - progress) ** 3,
    "cubic-in-out": lambda progress: 4 * progress**3 if progress < 0.5 else 1 - (-2 * progress + 2) ** 3 / 2,
    "expo-out": lambda progress: 1.0 if progress >= 1.0 else 1.0 - 2.0 ** (-10.0 * progress),
    "back-out": _out_back,
}


def ease(name_or_function: str | Easing) -> Easing:
    """The easing a name selects, or the function itself."""
    if callable(name_or_function):
        return name_or_function
    try:
        return EASINGS[name_or_function]
    except KeyError:
        known = ", ".join(sorted(EASINGS))
        raise ValueError(f"'{name_or_function}' is not an easing: use one of {known}") from None


def tween(t: float, start, end, duration: float | str, delay: float | str = 0.0,
          easing: str | Easing = "ease-in-out"):
    """The value at ``t`` of a move from ``start`` to ``end``.

    The move begins at ``delay``, lasts ``duration`` and holds ``start``
    before it and ``end`` after it.
    """
    duration, delay = seconds(duration), seconds(delay)
    if duration <= 0.0:
        return end if t >= delay else start
    return lerp(start, end, ease(easing)(clamp((t - delay) / duration)))


def spring(t: float, start: float, end: float, stiffness: float = 170.0, damping: float = 26.0,
           mass: float = 1.0, velocity: float = 0.0) -> float:
    """The position at ``t`` of a spring released at ``start`` toward ``end``.

    This is the closed form of a damped spring, so it is a pure function of
    time: no stepping, and the same answer whatever frames were asked for
    before. ``velocity`` is the speed it is released with, in units a second.
    """
    if t <= 0.0:
        return start
    offset = start - end
    natural = math.sqrt(stiffness / mass)
    ratio = damping / (2.0 * math.sqrt(stiffness * mass))
    if ratio < 1.0:
        damped = natural * math.sqrt(1.0 - ratio * ratio)
        envelope = math.exp(-ratio * natural * t)
        swing = (velocity + ratio * natural * offset) / damped
        return end + envelope * (offset * math.cos(damped * t) + swing * math.sin(damped * t))
    if ratio == 1.0:
        return end + (offset + (velocity + natural * offset) * t) * math.exp(-natural * t)
    spread = natural * math.sqrt(ratio * ratio - 1.0)
    fast, slow = -ratio * natural - spread, -ratio * natural + spread
    slow_part = (velocity - fast * offset) / (slow - fast)
    return end + (offset - slow_part) * math.exp(fast * t) + slow_part * math.exp(slow * t)


def keyframes(frames: Sequence[tuple], easing: str | Easing = "linear") -> Callable[[float], object]:
    """A function of time through ``(time, value)`` pairs.

    A frame may carry a third item, the easing of the stretch that arrives
    at it. Before the first frame the value is the first frame's, after the
    last it is the last's.
    """
    if not frames:
        raise ValueError("keyframes needs at least one (time, value) pair")
    ordered = sorted(frames, key=lambda frame: seconds(frame[0]))
    times = [seconds(frame[0]) for frame in ordered]

    def value_at(t: float):
        if t <= times[0]:
            return ordered[0][1]
        for index in range(1, len(ordered)):
            if t <= times[index]:
                span = times[index] - times[index - 1]
                progress = 1.0 if span <= 0.0 else (t - times[index - 1]) / span
                arriving = ordered[index][2] if len(ordered[index]) > 2 else easing
                return lerp(ordered[index - 1][1], ordered[index][1], ease(arriving)(progress))
        return ordered[-1][1]

    return value_at


def stagger(index: int, each: float | str, start: float | str = 0.0) -> float:
    """The delay of item ``index`` when items begin ``each`` apart."""
    return seconds(start) + index * seconds(each)


def loop(t: float, period: float | str) -> float:
    """Progress from 0 to 1 through a period that repeats."""
    period = seconds(period)
    return (t % period) / period if period > 0.0 else 0.0


def ping_pong(t: float, period: float | str) -> float:
    """Progress from 0 to 1 and back to 0 through a period that repeats."""
    progress = loop(t, period)
    return 1.0 - abs(2.0 * progress - 1.0)
