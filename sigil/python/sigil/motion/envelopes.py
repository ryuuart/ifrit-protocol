"""The envelope: how strongly something that begins, is held and is let go is felt."""

from __future__ import annotations

from .easing import Easing, ease
from .values import finite, seconds

__all__ = ["envelope"]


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
