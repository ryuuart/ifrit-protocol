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


def stagger(index: float, each: float | str | Sequence[float | str] | None = None, start: float | str = 0.0, *,
            count: int | None = None, origin: Origin | float = "first", total: float | str | None = None) -> float:
    """The delay of item ``index`` when each begins ``each`` after its neighbour, the first of them at ``start``.

    ``origin`` is where the run sets out from: the ``"first"`` or the
    ``"last"`` item, the ``"center"`` and on to both ends, both ``"edges"``
    and on to the middle, or an item by its index. All but the first and
    an index need the ``count`` of the items.

    ``total`` stands in place of ``each``: the time from the first of them
    setting out to the last, however many the ``count`` says there are.

    ``each`` may be a list of when they begin, one time for each item, as
    cues are: an item takes its own, or by another ``origin`` that of its
    turn. The ``count`` is then the length of the list. A stagger inside
    each cue has the cue for its ``start``:
    ``stagger(letter, "46ms", cues[word])``.

    ``index`` is from 0 to ``count - 1``, or 0 or more where no ``count``
    is given. Any other is refused, since no item stands there and its
    turn would come before the first's.
    """
    index = _checked.number("index", index)
    if _listed(each):
        count = _cued(each, count)
    if count is not None:
        count = _checked.count("count", count, least=1)
        if not 0 <= index <= count - 1:
            raise ValueError(f"'index' is from 0 to {count - 1} where the 'count' is {count}, not {index:g}")
    elif index < 0:
        raise ValueError(f"'index' is 0 or more, not {index:g}")
    if total is not None:
        if each is not None:
            raise ValueError("a stagger takes the time between 'each' item and the next or the 'total' of them, not both")
        if count is None:
            raise TypeError("a stagger over a 'total' takes the 'count' of the items")
        farthest = max(_turn(place, count, origin) for place in _outermost(count))
        return seconds(start) + lasting("total", total) * (_turn(index, count, origin) / farthest if farthest else 0.0)
    if each is None:
        raise TypeError("a stagger takes the time between 'each' item and the next, or the 'total' of them")
    turn = _turn(index, count, origin)
    if not _listed(each):
        return seconds(start) + turn * seconds(each)
    if turn % 1 or turn >= len(each):
        raise ValueError(f"'each' holds the times of whole turns from 0 to {len(each) - 1}, and none for {turn:g}")
    return seconds(start) + lasting("each", each[int(turn)])


def beat(progress: float, index: float, count: int, *, each: float | str | Sequence[float | str] | None = None,
         duration: float | str = "450ms", origin: Origin | float = "first", total: float | str | None = None) -> float:
    """How far item ``index`` of ``count`` is through its own move, from 0 to 1, at ``progress`` of all of them.

    Each move lasts ``duration`` and begins as :func:`stagger` has it,
    ``each`` after its neighbour, which is 30ms where nothing else is said,
    or spread over a ``total``, or at the cues of a list. The whole run is
    fitted to ``progress`` from 0 to 1, so the times matter only beside
    each other.
    """
    finite(progress=progress)
    count = _checked.count("count", count, least=1)
    lasts = lasting("duration", duration)
    if each is None and total is None:
        each = "30ms"
    elif each is not None and not _listed(each):
        each = lasting("each", each)
    delay = stagger(index, each, count=count, origin=origin, total=total)
    if progress >= 1.0:
        return 1.0
    places = range(count) if _listed(each) else _outermost(count)
    whole = lasts + max(stagger(place, each, count=count, origin=origin, total=total) for place in places)
    since = progress * whole - delay
    if progress < 0.0 or since < 0.0:
        return 0.0
    return min(since / lasts, 1.0) if lasts > 0.0 else 1.0


def _listed(each: object) -> bool:
    """Whether what a stagger was given is a list of cues, not one time."""
    return each is not None and not isinstance(each, str) and hasattr(each, "__len__")


def _cued(each: Sequence[float | str], count: int | None) -> int:
    """How many items a list of cues is for, which any ``count`` given has to be."""
    if not len(each):
        raise ValueError("'each' is a list of when the items begin, and holds none")
    if count is not None and count != len(each):
        raise ValueError(f"'each' holds the times of {len(each)} items, where the 'count' is {count}")
    return len(each)


def _outermost(count: int) -> tuple[int, int, int]:
    """The items one of which is the last to set out, whatever the origin: those at the ends and in the middle."""
    return 0, (count - 1) // 2, count - 1


def _turn(index: float, count: int | None, origin: Origin | float) -> float:
    """How many items begin one after another before this one does."""
    if origin == "first":
        return index
    if not isinstance(origin, str):
        origin = _checked.number("origin", origin)
        if origin % 1 or origin < 0 or count is not None and origin > count - 1:
            items = "0 or more" if count is None else f"0 to {count - 1} where the 'count' is {count}"
            raise ValueError(f"'origin' is the index of an item, a whole number from {items}, not {origin:g}")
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
