"""How strongly something that has happened is felt: an envelope that is held and let go, and a decay with no end."""

from __future__ import annotations

import math

from .easing import Easing, ease
from .values import finite, seconds
from .waves import Time

__all__ = ["decay", "envelope"]


def envelope(time: float, duration: float | str | None = None, *, attack: float | str = 0.0, decay: float | str = 0.0,
             sustain: float = 1.0, release: float | str = 0.0, easing: str | Easing = "linear") -> float:
    """The level from 0 to 1, at ``time``, of what begins at 0 and is let go at ``duration``, or never.

    It rises to 1 over ``attack``, falls to ``sustain`` over ``decay``,
    stays there until it is let go, and falls to 0 over ``release`` from
    whatever level it had reached. ``easing`` shapes each of the three.
    """
    finite(time=time, sustain=sustain)
    if time < 0.0:
        return 0.0
    curve = ease(easing)
    attack, decay = seconds(attack), seconds(decay)

    def held(since: float) -> float:
        if since < attack:
            return curve(since / attack)
        since -= attack
        if since < decay:
            return 1.0 + (sustain - 1.0) * curve(since / decay)
        return sustain

    if duration is None:
        return held(time)
    duration, release = max(0.0, seconds(duration)), seconds(release)
    if time < duration:
        return held(time)
    if time - duration >= release:
        return 0.0
    return held(duration) * (1.0 - curve((time - duration) / release))


def decay(time: Time, time_constant: float | str) -> Time:
    """What is left at ``time`` of something that is 1 at time 0 and fades without ever being quite gone; 0 before it.

    ``time_constant`` is Web Audio's: in each of them the level falls to
    about 0.37 of what it was, so after five there is next to nothing.
    """
    finite(time=time)
    length = seconds(time_constant)
    if length <= 0.0:
        raise ValueError(f"'time_constant' of a decay is more than 0, not {time_constant!r}")
    if not getattr(time, "ndim", 0):
        return math.exp(-time / length) if time >= 0.0 else 0.0
    import numpy

    return numpy.where(time < 0.0, 0.0, numpy.exp(-numpy.maximum(time, 0.0) / length))
