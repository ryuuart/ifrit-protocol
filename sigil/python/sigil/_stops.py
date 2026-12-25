"""The stops of a gradient: the colours it runs through, and where along it each stands.

A stop is a colour, or a colour and its place: a number, 0 where the
gradient starts and 1 where it ends, a percentage, a length along its line
or, round a sweep, an angle. A place that is a length is a share of the
line only once the line is laid.
"""

from __future__ import annotations

import math

from . import _angle as angles
from . import _length as lengths
from . import color as colors

__all__ = ["CURRENT", "Stops"]

#: The colour that is the ``color`` of the element a gradient fills, as CSS writes it.
CURRENT = "currentcolor"

Stops = tuple[tuple[object, float], ...]


class _Units(float):
    """A stop's place that is a length along the gradient's line, in units, and a share of it only once that is laid."""

    __slots__ = ()

    def __eq__(self, other) -> bool:
        return isinstance(other, _Units) and float(self) == float(other)

    __hash__ = float.__hash__


def _place(value, turning: bool = False) -> float:
    if isinstance(value, str):
        text = value.strip()
        if turning and angles._is_angle(text):
            return angles.read("a stop", text) / math.tau
        if not turning and text.endswith(("px", "pt")):
            return _Units(lengths.read("a stop", text, relative=False))
        if text.endswith("%"):
            try:
                share = float(text[:-1])
            except ValueError:
                pass
            else:
                return lengths.ranged("a stop", share, "a place", value) / 100.0
        raise ValueError(f"{value!r} is not where a stop stands: write a number, 0 to 1 across the gradient, or text "
                         f"such as '20%' or {"'90deg'" if turning else "'12px'"}")
    return lengths.number("a stop", value, "a place: a number, 0 to 1 across the gradient, or a percentage")


def _color(value):
    try:
        colors.rgba(value)
    except (TypeError, ValueError) as problem:
        raise TypeError(f"a stop is a colour, or (colour, place), not {value!r}: {problem}") from None
    return tuple(value) if not isinstance(value, str) else value


def _stops(given, turning: bool = False, inked: bool = False) -> Stops:
    """Stops as ``(colour, place)`` in the order given, with every place worked out unless one of them is a length.

    One that is ``inked`` is laid for an element, whose colour it may name.
    """
    read = []
    for stop in given:
        placed = isinstance(stop, (tuple, list)) and len(stop) == 2
        colour, place = (stop[0], _place(stop[1], turning)) if placed else (stop, None)
        current = inked and isinstance(colour, str) and colour.strip().lower() == CURRENT
        read.append((CURRENT if current else _color(colour), place))
    if len(read) < 2:
        raise ValueError("a gradient needs at least two stops")
    return tuple(read) if any(isinstance(place, _Units) for _, place in read) else _spaced(read)


def _inked(stops: Stops, ink) -> Stops:
    """Stops with the colour ``ink`` wherever one names it, refused where there is none or it is a paint."""
    if not any(colour == CURRENT for colour, _ in stops):
        return stops
    if ink is None:
        raise ValueError("a gradient has a stop 'currentcolor', and there is no element here whose 'color' that is: "
                         "write the colour")
    try:
        colors.rgba(ink)
    except (TypeError, ValueError):
        raise ValueError(f"a gradient has a stop 'currentcolor', and the element's 'color' is no colour but {ink!r}: "
                         f"write the colour") from None
    return tuple((ink if colour == CURRENT else colour, place) for colour, place in stops)


def _along(stops: Stops, length: float) -> Stops:
    """Stops with every place a share of a line ``length`` units long."""
    if not any(isinstance(place, _Units) for _, place in stops):
        return stops
    return _spaced([(colour, place / length if isinstance(place, _Units) else place) for colour, place in stops])


def _spaced(given) -> Stops:
    """Stops with a place each: one given none stands evenly between the ones beside it."""
    read = [list(stop) for stop in given]
    if read[0][1] is None:
        read[0][1] = 0.0
    if read[-1][1] is None:
        read[-1][1] = 1.0
    # A stop placed before the one ahead of it stands where that one does.
    furthest = -math.inf
    for stop in read:
        if stop[1] is not None:
            stop[1] = furthest = max(furthest, stop[1])
    index = 1
    while index < len(read):
        if read[index][1] is None:
            after = next(later for later in range(index, len(read)) if read[later][1] is not None)
            before, gap = read[index - 1][1], after - index + 1
            for unplaced in range(index, after):
                read[unplaced][1] = before + (read[after][1] - before) * (unplaced - index + 1) / gap
            index = after
        index += 1
    return tuple((colour, place) for colour, place in read)


def _spanned(stops: Stops, spread_method: str = "pad") -> tuple[float, float, Stops]:
    """Where a gradient laid from 0 to 1 must start and end to hold every stop, and the stops laid along that.

    Stops from 0 to 1 are answered as they are, with 0 and 1. One whose
    stops are spread otherwise than by carrying on starts and ends at the
    first and last of them.
    """
    if spread_method == "pad":
        low, high = min(0.0, stops[0][1]), max(1.0, stops[-1][1])
    else:
        low, high = stops[0][1], stops[-1][1]
    if low == 0.0 and high == 1.0 or low == high:
        return (low, high, stops)
    return (low, high, tuple((colour, (place - low) / (high - low)) for colour, place in stops))


def _from_zero(stops: Stops) -> Stops:
    """Stops with those before 0 given up for the colour they make at 0.

    The colour is mixed as a gradient mixes its stops, in sRGB with each
    colour's channels multiplied by its alpha.
    """
    if stops[0][1] >= 0.0:
        return stops
    after = next((index for index, (_, place) in enumerate(stops) if place >= 0.0), None)
    if after is None:
        return ((stops[-1][0], 0.0), (stops[-1][0], 1.0))
    (first, before), (second, beyond) = stops[after - 1], stops[after]
    share = (0.0 - before) / (beyond - before) if beyond > before else 1.0
    red, green, blue, alpha = (
        start + (end - start) * share
        for start, end in zip(_premultiplied(first), _premultiplied(second)))
    mixed = (red / alpha, green / alpha, blue / alpha, alpha) if alpha > 0.0 else (0.0, 0.0, 0.0, 0.0)
    return ((mixed, 0.0), *stops[after:])


def _once_round(stops: Stops, spread_method: str) -> tuple[float, Stops]:
    """Stops that repeat or reflect as one round from 0: how long it is, and its stops from 0 to 1."""
    first = stops[0][1]
    length = stops[-1][1] - first
    if spread_method == "reflect":
        stops += tuple((colour, 2 * stops[-1][1] - place) for colour, place in reversed(stops))
        length *= 2.0
    before = -math.ceil(first / length) * length
    copies = tuple((colour, place + before + length * turn) for turn in (0, 1) for colour, place in stops)
    # Cut where the round begins, and in a mirror where it ends.
    begun = _from_zero(copies)
    ended = _from_zero(tuple((colour, length - place) for colour, place in reversed(begun)))
    return length, tuple((colour, (length - place) / length) for colour, place in reversed(ended))


def _premultiplied(colour) -> tuple[float, float, float, float]:
    red, green, blue, alpha = colors.rgba(colour)
    return (red * alpha, green * alpha, blue * alpha, alpha)
