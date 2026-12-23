"""Moves along a timeline: from one value to another, through keyframes, one after the next."""

from __future__ import annotations

from typing import Any, Callable, Literal, Sequence

from sigil import _checked
from .easing import Easing, ease
from .values import clamp, finite, lasting, lerp, seconds

__all__ = ["Origin", "beat", "keyframes", "stagger", "tween"]

#: Where a run of items sets out from.
Origin = Literal["first", "last", "center", "edges"]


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


def stagger(index: float, each: float | str, start: float | str = 0.0, *, count: int | None = None,
            origin: Origin | float = "first") -> float:
    """The delay of item ``index`` when each begins ``each`` after its neighbour, the first of them at ``start``.

    ``origin`` is where the run sets out from: the ``"first"`` or the
    ``"last"`` item, the ``"center"`` and on to both ends, both ``"edges"``
    and on to the middle, or an item by its index. All but the first and
    an index need the ``count`` of the items.

    ``index`` is from 0 to ``count - 1``, or 0 or more where no ``count``
    is given. Any other is refused, since no item stands there and its
    turn would come before the first's.
    """
    index = _checked.number("index", index)
    if count is not None:
        count = _checked.count("count", count, least=1)
        if not 0 <= index <= count - 1:
            raise ValueError(f"'index' is from 0 to {count - 1} where the 'count' is {count}, not {index:g}")
    elif index < 0:
        raise ValueError(f"'index' is 0 or more, not {index:g}")
    return seconds(start) + _turn(index, count, origin) * seconds(each)


def beat(progress: float, index: float, count: int, *, each: float | str = "30ms", duration: float | str = "450ms",
         origin: Origin | float = "first") -> float:
    """How far item ``index`` of ``count`` is through its own move, from 0 to 1, at ``progress`` of all of them.

    Each move lasts ``duration`` and begins as :func:`stagger` has it, and
    the whole run is fitted to ``progress`` from 0 to 1, so the two times
    matter only beside each other.
    """
    finite(progress=progress)
    count = _checked.count("count", count, least=1)
    each, lasts = lasting("each", each), lasting("duration", duration)
    delay = stagger(index, each, count=count, origin=origin)
    if progress >= 1.0:
        return 1.0
    whole = lasts + max(stagger(place, each, count=count, origin=origin) for place in (0, (count - 1) // 2, count - 1))
    since = progress * whole - delay
    if progress < 0.0 or since < 0.0:
        return 0.0
    return min(since / lasts, 1.0) if lasts > 0.0 else 1.0


def _turn(index: float, count: int | None, origin: Origin | float) -> float:
    """How many items begin one after another before this one does."""
    if origin == "first":
        return index
    if not isinstance(origin, str):
        finite(origin=origin)
        return abs(index - origin)
    if origin not in ("last", "center", "edges"):
        raise ValueError(f"'origin' is first, last, center, edges or the index of an item, not {origin!r}")
    if count is None:
        raise TypeError(f"a stagger from {origin!r} takes the 'count' of the items")
    last = count - 1
    if origin == "last":
        return last - index
    if origin == "edges":
        return min(index, last - index)
    # An even count has two items in the middle, and both begin at once.
    return abs(index - last / 2.0) - last % 2 / 2.0
