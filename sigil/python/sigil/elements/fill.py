"""Fills laid against the box they fill.

A colour, a :class:`sigil.Gradient` or an image fills a box in the
surface's units, measured from the box's top left corner. A fill made here
is laid against the box itself: it is worked out when the box is painted,
from the size layout gave it, the way CSS lays a gradient::

    box(fill=linear("#ff5a4e", "#5ad1ff"))                    # down the box
    box(fill=linear("135deg", ("#ff5a4e", 0.2), "#5ad1ff"))   # toward the bottom right
    box(fill=linear("to top right", "#ff5a4e", "#5ad1ff"))    # corner to corner
    box(fill=radial("#ffffff", "#101820"))                    # out from the centre to the corners
    box(fill=sweep("#ff5a4e", "#5ad1ff", "#ff5a4e"))          # round the centre

A stop is a colour, or ``(colour, place)`` with the place a number,
0 where the colours start and 1 where they end, or a percentage. Stops
given no place are spread evenly between the ones beside them, the first
at 0 and the last at 1. A place before 0 or past 1 stands where it is
written, as in CSS: the box shows the colours from 0 to 1 of a gradient
that runs on beyond them, and a radial fill shows its colours past 1
where the box reaches past its edge.

Beneath these is one seam: a fill may be any function of the box's width
and height that returns what a graphics fills with::

    box(fill=lambda width, height: Gradient.linear(0, 0, width, 0, stops))
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .. import _native
from .. import color as colors
from ..geometry import Transform
from . import length as lengths
from . import transform as transforming

__all__ = ["Laid", "Linear", "Radial", "Sweep", "laid", "linear", "radial", "sweep"]

Stops = tuple[tuple[float, object], ...]

# The sides a linear fill runs toward, as the angle its line takes: clockwise from straight up.
_SIDES = {"top": 0.0, "right": math.pi / 2, "bottom": math.pi, "left": 3 * math.pi / 2}
# The corners a linear fill runs toward. Each is worked out against the
# box, so that the colour half way along runs between the other two corners.
_CORNERS = {frozenset(("top", "right")): "top right", frozenset(("bottom", "right")): "bottom right",
            frozenset(("bottom", "left")): "bottom left", frozenset(("top", "left")): "top left"}

#: How far a radial fill reaches from its centre, by the names of CSS's ``radial-gradient``.
SIZES = ("closest-side", "farthest-side", "closest-corner", "farthest-corner")
#: The shapes a radial fill takes.
SHAPES = ("ellipse", "circle")


class Laid:
    """A fill worked out against the box it fills.

    :meth:`lay` is given the box's width and height and answers what a
    graphics fills with, and the transform that places that paint in the
    box when it needs one.
    """

    def lay(self, width: float, height: float) -> tuple[object, Transform | None]:
        raise NotImplementedError


def _place(value) -> float:
    if isinstance(value, str):
        text = value.strip()
        if text.endswith("%"):
            try:
                share = float(text[:-1])
            except ValueError:
                pass
            else:
                return lengths.ranged("a stop", share, "a place", value) / 100.0
        raise ValueError(f"'{value}' is not where a stop stands: write a number, 0 to 1 across the gradient, or text "
                         f"such as '20%'")
    return lengths.number("a stop", value, "a place: a number, 0 to 1 across the gradient, or a percentage")


def _color(value):
    try:
        colors.rgba(value)
    except (TypeError, ValueError) as problem:
        raise TypeError(f"a stop is a colour, or (colour, place), not {value!r}: {problem}") from None
    return tuple(value) if not isinstance(value, str) else value


def _stops(given) -> Stops:
    """Stops as ``(place, colour)`` with every place worked out, in the order given."""
    read: list[list] = []
    for stop in given:
        placed = isinstance(stop, (tuple, list)) and len(stop) == 2
        read.append([_place(stop[1]), _color(stop[0])] if placed else [None, _color(stop)])
    if len(read) < 2:
        raise ValueError("a gradient needs at least two stops")
    if read[0][0] is None:
        read[0][0] = 0.0
    if read[-1][0] is None:
        read[-1][0] = 1.0
    # A stop placed before the one ahead of it stands where that one does.
    furthest = -math.inf
    for stop in read:
        if stop[0] is not None:
            stop[0] = furthest = max(furthest, stop[0])
    index = 1
    while index < len(read):
        if read[index][0] is None:
            after = next(later for later in range(index, len(read)) if read[later][0] is not None)
            before, gap = read[index - 1][0], after - index + 1
            for unplaced in range(index, after):
                read[unplaced][0] = before + (read[after][0] - before) * (unplaced - index + 1) / gap
            index = after
        index += 1
    return tuple((place, colour) for place, colour in read)


def _spanned(stops: Stops) -> tuple[float, float, Stops]:
    """Where a gradient laid from 0 to 1 must start and end to hold every stop, and the stops laid along that.

    Stops from 0 to 1 are answered as they are, with 0 and 1.
    """
    low, high = min(0.0, stops[0][0]), max(1.0, stops[-1][0])
    if low == 0.0 and high == 1.0:
        return (0.0, 1.0, stops)
    return (low, high, tuple(((place - low) / (high - low), colour) for place, colour in stops))


def _from_zero(stops: Stops) -> Stops:
    """Stops with those before 0 given up for the colour they make at 0.

    The colour is mixed as a gradient mixes its stops, in sRGB with each
    colour's channels multiplied by its alpha.
    """
    if stops[0][0] >= 0.0:
        return stops
    after = next((index for index, (place, _) in enumerate(stops) if place >= 0.0), None)
    if after is None:
        return ((0.0, stops[-1][1]), (1.0, stops[-1][1]))
    (before, first), (beyond, second) = stops[after - 1], stops[after]
    share = (0.0 - before) / (beyond - before) if beyond > before else 1.0
    red, green, blue, alpha = (
        start + (end - start) * share
        for start, end in zip(_premultiplied(first), _premultiplied(second)))
    mixed = (red / alpha, green / alpha, blue / alpha, alpha) if alpha > 0.0 else (0.0, 0.0, 0.0, 0.0)
    return ((0.0, mixed), *stops[after:])


def _premultiplied(colour) -> tuple[float, float, float, float]:
    red, green, blue, alpha = colors.rgba(colour)
    return (red * alpha, green * alpha, blue * alpha, alpha)


def _toward(value) -> float | str | None:
    """A linear fill's direction when ``value`` is one: an angle, or the corner it runs toward."""
    if isinstance(value, bool):
        return None
    if not isinstance(value, str):
        return lengths.number("linear", value, "an angle") if hasattr(value, "__float__") else None
    text = value.strip()
    if text.startswith("to "):
        sides = text[3:].split()
        if len(sides) == 1 and sides[0] in _SIDES:
            return _SIDES[sides[0]]
        if len(sides) == 2 and frozenset(sides) in _CORNERS:
            return _CORNERS[frozenset(sides)]
        raise ValueError(f"'{value}' is not a direction: write 'to' and a side or a corner, such as 'to top right'")
    if text.endswith(tuple(transforming._ANGLE_UNITS)) and text[:1] in "+-.0123456789":
        return transforming.angle("linear", text)
    return None


@dataclass(frozen=True)
class Linear(Laid):
    """Colours along a line through the box's centre, reaching the corners at its two ends."""

    #: The way the line runs: an angle clockwise from straight up, or the
    #: corner it runs toward.
    toward: float | str
    stops: Stops

    def lay(self, width, height):
        angle = self.toward
        if isinstance(angle, str):
            diagonal = math.atan2(height, width)
            angle = {"top right": diagonal, "bottom right": math.pi - diagonal,
                     "bottom left": math.pi + diagonal, "top left": -diagonal}[angle]
        across, down = math.sin(angle), -math.cos(angle)
        half = (abs(width * across) + abs(height * down)) / 2
        x, y = width / 2, height / 2
        # The line runs on past its ends to the first and last stops.
        low, high, stops = _spanned(self.stops)
        start, end = half * (2 * low - 1), half * (2 * high - 1)
        return (_native.Gradient.linear(x + across * start, y + down * start, x + across * end, y + down * end,
                                        list(stops)), None)


@dataclass(frozen=True)
class Radial(Laid):
    """Colours outward from a point in the box."""

    stops: Stops
    at: tuple
    shape: str
    size: str

    def lay(self, width, height):
        x, y = transforming._along(self.at[0], width), transforming._along(self.at[1], height)
        sides = (abs(x), abs(width - x)), (abs(y), abs(height - y))
        nearest = self.size.startswith("closest")
        choose = min if nearest else max
        across, down = choose(sides[0]), choose(sides[1])
        if self.shape == "circle":
            if self.size.endswith("side"):
                across = down = choose(across, down)
            else:
                across = down = math.hypot(across, down)
        elif self.size.endswith("corner"):
            # The ellipse through the corner that keeps the shape of the one that touches the sides.
            across, down = across * math.sqrt(2.0), down * math.sqrt(2.0)
        if across <= 0.0 or down <= 0.0:
            # Nothing to spread the colours over: the box is all the last one.
            return (self.stops[-1][1], None)
        # The colours run out from the centre, where they are what they are at 0, and on past the edge to the last.
        _, high, stops = _spanned(_from_zero(self.stops))
        across, down = across * high, down * high
        circle = _native.Gradient.radial(x, y, across, list(stops))
        if across == down:
            return (circle, None)
        squeeze = Transform.translate(x, y) @ Transform.scale(1.0, down / across) @ Transform.translate(-x, -y)
        return (circle, squeeze)


@dataclass(frozen=True)
class Sweep(Laid):
    """Colours round a point in the box, clockwise from an angle that is straight up at zero."""

    stops: Stops
    start: float
    at: tuple

    def lay(self, width, height):
        x, y = transforming._along(self.at[0], width), transforming._along(self.at[1], height)
        # A gradient's own angles start pointing right and do not wrap past
        # a whole turn, so the colours are laid from there and the paint is
        # turned to where they start.
        turned = Transform.translate(x, y) @ Transform.rotate(self.start - math.pi / 2) @ Transform.translate(-x, -y)
        # The turn shows the colours from 0 to 1 of a sweep that runs on past them to the first and last stops.
        low, high, stops = _spanned(self.stops)
        return (_native.Gradient.sweep(x, y, low * math.tau, high * math.tau, list(stops)), turned)


def linear(*parts) -> Linear:
    """Colours along a line through the box, as CSS's ``linear-gradient`` lays them.

    The first part may say which way the line runs: an angle clockwise
    from straight up, in radians or as CSS's text (``"135deg"``), or
    ``"to"`` and a side or a corner (``"to right"``, ``"to top right"``).
    Unsaid, the colours run down the box. The rest are stops. The line is
    as long as it takes for the first and last colours to reach the
    corners.
    """
    toward = _toward(parts[0]) if parts else None
    if toward is None:
        return Linear(math.pi, _stops(parts))
    return Linear(toward, _stops(parts[1:]))


def radial(*stops, at="center", shape: str = "ellipse", size: str = "farthest-corner") -> Radial:
    """Colours outward from a point, as CSS's ``radial-gradient`` lays them.

    ``at`` is the point, written as ``transform_origin`` is: two parts,
    across then down. ``shape`` is ``"ellipse"``, which takes the box's
    proportions, or ``"circle"``. ``size`` says where the last colour is
    reached: the ``closest-side`` or ``farthest-side`` of the box, or its
    ``closest-corner`` or ``farthest-corner``.
    """
    if shape not in SHAPES:
        raise ValueError(f"'{shape}' is not a shape of a radial fill: use {' or '.join(SHAPES)}")
    if size not in SIZES:
        raise ValueError(f"'{size}' is not how far a radial fill reaches: use {', '.join(SIZES)}")
    return Radial(_stops(stops), _point(at), shape, size)


def sweep(*stops, start=0.0, at="center") -> Sweep:
    """Colours round a point, as CSS's ``conic-gradient`` lays them.

    ``start`` is the angle the first colour stands at, clockwise from
    straight up, written as a turn is; ``at`` is the point, written as
    ``transform_origin`` is.
    """
    return Sweep(_stops(stops), transforming.angle("start", start), _point(at))


def _point(value) -> tuple:
    # A fill is laid against the box alone, with no type to take an em or a rem from.
    return transforming.origin("at", "center center" if value == "center" else value, relative=False)


def laid(fill, width: float, height: float) -> tuple[object, Transform | None]:
    """What a box ``width`` by ``height`` is filled with, and the transform placing that paint when it has one.

    A :class:`Laid` fill is laid against the box and a function is asked
    for the box's size; anything else is a paint already.
    """
    if isinstance(fill, Laid):
        return fill.lay(width, height)
    if callable(fill):
        return (fill(width, height), None)
    return (fill, None)
