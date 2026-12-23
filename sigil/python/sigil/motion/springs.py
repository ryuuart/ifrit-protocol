"""The spring: what is let go away from its rest, and is pulled there and slowed on the way.

How it is pulled and slowed is said in one of two ways: by ``stiffness``
and ``damping``, or by the ``period`` one swing would take with nothing
slowing it and the ``damping_ratio``. A ratio under 1 goes past its rest
and rings, 1 comes to rest soonest without going past, and more creeps.

``spring`` is where one let go at time 0 is at a time. A ``Spring`` is one
sent somewhere else while it still moves: a value that is kept, and
stepped on.
"""

from __future__ import annotations

import math
from dataclasses import KW_ONLY, dataclass, replace
from typing import Any

from .values import finite, seconds

__all__ = ["Spring", "spring"]


def spring(time: float, start: float, end: float, stiffness: float | None = None, damping: float | None = None,
           mass: float = 1.0, velocity: float = 0.0, *, period: float | str | None = None,
           damping_ratio: float | None = None) -> float:
    """The position at ``time`` of a spring released at ``start`` toward ``end``.

    This is the closed form of a damped spring, so it is a pure function of
    time: no stepping, and the same answer whatever frames were asked for
    before. ``velocity`` is the speed it is released with, in units a
    second. With no ``stiffness`` nothing pulls it, and it goes only as
    far as its velocity carries it.

    The stiffness is 170 and the damping 26 unless they are given.
    ``period`` says the one and ``damping_ratio`` the other instead, and
    a period with nothing said of damping has a ratio of 1.
    """
    finite(time=time, velocity=velocity)
    stiffness, damping = _tuned(stiffness, damping, mass, period, damping_ratio)
    if time <= 0.0:
        return start
    return end + _flown(start - end, velocity, time, stiffness, damping, mass)[0]


@dataclass(frozen=True, slots=True)
class Spring:
    """Where a spring is and how fast it goes, for a target that moves::

        self.place = motion.Spring(0, period="800ms", damping_ratio=0.6)   # in setup
        self.place = self.place.step(target, self.context.clock.delta)     # in update

    ``value`` is a number or an array, and ``velocity`` is in units a
    second. The spring is pulled and slowed as :func:`spring` has it.
    """

    value: Any = 0.0
    velocity: Any = 0.0
    _: KW_ONLY
    stiffness: float | None = None
    damping: float | None = None
    mass: float = 1.0
    period: float | str | None = None
    damping_ratio: float | None = None

    def __post_init__(self) -> None:
        finite(value=self.value, velocity=self.velocity)
        _tuned(self.stiffness, self.damping, self.mass, self.period, self.damping_ratio)

    def step(self, target: Any, elapsed: float) -> Spring:
        """The spring ``elapsed`` seconds later, pulled toward ``target`` and keeping the velocity it had.

        One long step lands where many short ones do.
        """
        finite(target=target, elapsed=elapsed)
        if elapsed <= 0.0:
            return self
        tuning = _tuned(self.stiffness, self.damping, self.mass, self.period, self.damping_ratio)
        offset, velocity = _flown(self.value - target, self.velocity, elapsed, *tuning, self.mass)
        return replace(self, value=target + offset, velocity=velocity)


def _tuned(stiffness: float | None, damping: float | None, mass: float, period: float | str | None,
           damping_ratio: float | None) -> tuple[float, float]:
    """The stiffness and the damping of a spring, however they were said."""
    if stiffness is not None and period is not None:
        raise ValueError("a spring takes a stiffness or a period, not both")
    if damping is not None and damping_ratio is not None:
        raise ValueError("a spring takes a damping or a damping_ratio, not both")
    finite(mass=mass)
    if mass <= 0.0:
        raise ValueError(f"'mass' of a spring is more than 0, not {mass!r}")
    if period is not None:
        length = seconds(period)
        if not 0.0 < length < math.inf:
            raise ValueError(f"'period' of a spring is more than 0 and has an end, not {period!r}")
        # Squared by multiplying, which answers infinity where it is too much for a number.
        stiffness = mass * (math.tau / length) * (math.tau / length)
        if damping is None and damping_ratio is None:
            damping_ratio = 1.0
    elif stiffness is None:
        stiffness = 170.0
    finite(stiffness=stiffness)
    if stiffness < 0.0:
        raise ValueError(f"'stiffness' of a spring is 0 or more, not {stiffness!r}")
    if damping_ratio is not None:
        finite(damping_ratio=damping_ratio)
        damping = 2.0 * damping_ratio * math.sqrt(stiffness * mass)
    elif damping is None:
        damping = 26.0
    finite(damping=damping)
    if damping < 0.0:
        name = "damping" if damping_ratio is None else "damping_ratio"
        raise ValueError(f"'{name}' of a spring is 0 or more, not {damping if damping_ratio is None else damping_ratio!r}")
    # The fastest it moves, squared, which :func:`_flown` works with.
    if not math.isfinite((damping / mass) * (damping / mass) + stiffness / mass):
        raise ValueError("a spring this stiff, this damped or this light moves faster than a number can say")
    return stiffness, damping


def _flown(offset: Any, velocity: Any, time: float, stiffness: float, damping: float, mass: float) -> tuple[Any, Any]:
    """How far from its rest a spring is after ``time``, and how fast it goes, from what the two were."""
    if stiffness == 0.0:
        slowing = damping / mass
        carried = -math.expm1(-slowing * time) / slowing if slowing else time
        return offset + velocity * carried, velocity * math.exp(-slowing * time)
    natural = math.sqrt(stiffness / mass)
    ratio = damping / (2.0 * math.sqrt(stiffness * mass))
    if ratio < 1.0:
        damped = natural * math.sqrt(1.0 - ratio * ratio)
        fade, along, across = math.exp(-ratio * natural * time), math.cos(damped * time), math.sin(damped * time)
        swing = (velocity + ratio * natural * offset) / damped
        moved = fade * (offset * along + swing * across)
        return moved, fade * damped * (swing * along - offset * across) - ratio * natural * moved
    if ratio == 1.0:
        fade, slope = math.exp(-natural * time), velocity + natural * offset
        return (offset + slope * time) * fade, (velocity - natural * slope * time) * fade
    spread = natural * math.sqrt(ratio * ratio - 1.0)
    fast, slow = -ratio * natural - spread, -ratio * natural + spread
    slow_part = (velocity - fast * offset) / (slow - fast)
    fast_part = (offset - slow_part) * math.exp(fast * time)
    slow_part = slow_part * math.exp(slow * time)
    return fast_part + slow_part, fast * fast_part + slow * slow_part
