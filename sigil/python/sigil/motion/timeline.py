"""Moves along a timeline: from one value to another, on a spring, through keyframes, one after the next."""

from __future__ import annotations

import math
from typing import Any, Callable, Sequence

from .easing import Easing, ease
from .values import clamp, finite, lerp, seconds

__all__ = ["keyframes", "spring", "stagger", "tween"]


def tween(time: float, start: Any, end: Any, duration: float | str, delay: float | str = 0.0,
          easing: str | Easing = "ease-in-out") -> Any:
    """The value at ``time`` of a move from ``start`` to ``end``.

    The move begins at ``delay``, lasts ``duration`` and holds ``start``
    before it and ``end`` after it.
    """
    finite(time=time)
    duration, delay = seconds(duration), seconds(delay)
    if duration <= 0.0:
        return end if time >= delay else start
    return lerp(start, end, ease(easing)(clamp((time - delay) / duration)))


def spring(time: float, start: float, end: float, stiffness: float = 170.0, damping: float = 26.0,
           mass: float = 1.0, velocity: float = 0.0) -> float:
    """The position at ``time`` of a spring released at ``start`` toward ``end``.

    This is the closed form of a damped spring, so it is a pure function of
    time: no stepping, and the same answer whatever frames were asked for
    before. ``velocity`` is the speed it is released with, in units a
    second. With no ``stiffness`` nothing pulls it, and it goes only as
    far as its velocity carries it.
    """
    finite(time=time, stiffness=stiffness, damping=damping, mass=mass, velocity=velocity)
    if stiffness < 0.0 or mass <= 0.0:
        name, value = ("mass", mass) if mass <= 0.0 else ("stiffness", stiffness)
        raise ValueError(f"'{name}' of a spring is more than 0, not {value!r}")
    if time <= 0.0:
        return start
    if stiffness == 0.0:
        slowing = damping / mass
        return start + velocity * (-math.expm1(-slowing * time) / slowing if slowing else time)
    offset = start - end
    natural = math.sqrt(stiffness / mass)
    ratio = damping / (2.0 * math.sqrt(stiffness * mass))
    if ratio < 1.0:
        damped = natural * math.sqrt(1.0 - ratio * ratio)
        envelope = math.exp(-ratio * natural * time)
        swing = (velocity + ratio * natural * offset) / damped
        return end + envelope * (offset * math.cos(damped * time) + swing * math.sin(damped * time))
    if ratio == 1.0:
        return end + (offset + (velocity + natural * offset) * time) * math.exp(-natural * time)
    spread = natural * math.sqrt(ratio * ratio - 1.0)
    fast, slow = -ratio * natural - spread, -ratio * natural + spread
    slow_part = (velocity - fast * offset) / (slow - fast)
    return end + (offset - slow_part) * math.exp(fast * time) + slow_part * math.exp(slow * time)


def keyframes(frames: Sequence[tuple], easing: str | Easing = "linear") -> Callable[[float], Any]:
    """A function of time through ``(time, value)`` pairs.

    A frame may carry a third item, the easing of the stretch that arrives
    at it. Before the first frame the value is the first frame's, after the
    last it is the last's.
    """
    if not frames:
        raise ValueError("keyframes needs at least one (time, value) pair")
    ordered = sorted(frames, key=lambda frame: seconds(frame[0]))
    times = [seconds(frame[0]) for frame in ordered]

    def value_at(time: float) -> Any:
        if time <= times[0]:
            return ordered[0][1]
        for index in range(1, len(ordered)):
            if time <= times[index]:
                span = times[index] - times[index - 1]
                progress = 1.0 if span <= 0.0 else (time - times[index - 1]) / span
                arriving = ordered[index][2] if len(ordered[index]) > 2 else easing
                return lerp(ordered[index - 1][1], ordered[index][1], ease(arriving)(progress))
        return ordered[-1][1]

    return value_at


def stagger(index: int, each: float | str, start: float | str = 0.0) -> float:
    """The delay of item ``index`` when items begin ``each`` apart."""
    return seconds(start) + index * seconds(each)
