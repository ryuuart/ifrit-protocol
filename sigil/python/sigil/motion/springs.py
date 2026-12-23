"""The spring: what is let go away from its rest, and is pulled there and slowed on the way."""

from __future__ import annotations

import math

from .values import finite

__all__ = ["spring"]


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
