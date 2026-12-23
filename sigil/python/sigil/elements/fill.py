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
where the box reaches past its edge. A place may be a length too, such as
``"12px"``, that far along the line, or for :func:`sweep` an angle.

``spread_method`` says what lies before the first stop and past the last,
in SVG's words: ``"pad"`` carries their colours on, ``"repeat"`` begins
the stops again, as CSS's repeating gradients do, and ``"reflect"`` runs
them back and forth::

    box(fill=linear("45deg", "#ff5a4e", ("#ff5a4e", "8px"), ("#101820", "8px"), ("#101820", "16px"),
                    spread_method="repeat"))

:func:`css` reads the same fills from CSS's own text, such as
``"repeating-linear-gradient(45deg, red 0 8px, navy 8px 16px)"``, and a
fill is given that text as it is.

Beneath these is one seam: a fill may be any function of the box's width
and height that returns what a graphics fills with::

    box(fill=lambda width, height: Gradient.linear(0, 0, width, 0, stops))
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import lru_cache

from sigil import _native
from sigil import color as colors
from sigil import _length as lengths
from sigil.geometry import Transform
from . import transform as transforming
from .angle import UNITS as ANGLES

__all__ = ["Laid", "Linear", "Radial", "Sweep", "css", "laid", "linear", "radial", "sweep"]

Stops = tuple[tuple[float, object], ...]


class _Units(float):
    """A stop's place that is a length along the gradient's line, in units, and a share of it only once that is laid."""

    __slots__ = ()

    def __eq__(self, other) -> bool:
        return isinstance(other, _Units) and float(self) == float(other)

    __hash__ = float.__hash__


#: What lies past a gradient's first and last stops.
SPREADS = ("pad", "repeat", "reflect")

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


def _place(value, turning: bool = False) -> float:
    if isinstance(value, str):
        text = value.strip()
        if turning and _is_angle(text):
            return transforming.angle("a stop", text) / math.tau
        if not turning and text.endswith(("px", "pt")):
            return _Units(lengths.read("a stop", text, relative=False))
        if text.endswith("%"):
            try:
                share = float(text[:-1])
            except ValueError:
                pass
            else:
                return lengths.ranged("a stop", share, "a place", value) / 100.0
        raise ValueError(f"'{value}' is not where a stop stands: write a number, 0 to 1 across the gradient, or text "
                         f"such as '20%' or {"'90deg'" if turning else "'12px'"}")
    return lengths.number("a stop", value, "a place: a number, 0 to 1 across the gradient, or a percentage")


def _color(value):
    try:
        colors.rgba(value)
    except (TypeError, ValueError) as problem:
        raise TypeError(f"a stop is a colour, or (colour, place), not {value!r}: {problem}") from None
    return tuple(value) if not isinstance(value, str) else value


def _stops(given, turning: bool = False) -> Stops:
    """Stops as ``(place, colour)`` in the order given, with every place worked out unless one of them is a length."""
    read = []
    for stop in given:
        placed = isinstance(stop, (tuple, list)) and len(stop) == 2
        read.append((_place(stop[1], turning), _color(stop[0])) if placed else (None, _color(stop)))
    if len(read) < 2:
        raise ValueError("a gradient needs at least two stops")
    return tuple(read) if any(isinstance(place, _Units) for place, _ in read) else _spaced(read)


def _along(stops: Stops, length: float) -> Stops:
    """Stops with every place a share of a line ``length`` units long."""
    if not any(isinstance(place, _Units) for place, _ in stops):
        return stops
    return _spaced([(place / length if isinstance(place, _Units) else place, colour) for place, colour in stops])


def _spaced(given) -> Stops:
    """Stops with a place each: one given none stands evenly between the ones beside it."""
    read = [list(stop) for stop in given]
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


def _spanned(stops: Stops, spread_method: str = "pad") -> tuple[float, float, Stops]:
    """Where a gradient laid from 0 to 1 must start and end to hold every stop, and the stops laid along that.

    Stops from 0 to 1 are answered as they are, with 0 and 1. One whose
    stops are spread otherwise than by carrying on starts and ends at the
    first and last of them.
    """
    if spread_method == "pad":
        low, high = min(0.0, stops[0][0]), max(1.0, stops[-1][0])
    else:
        low, high = stops[0][0], stops[-1][0]
    if low == 0.0 and high == 1.0 or low == high:
        return (low, high, stops)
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


def _once_round(stops: Stops, spread_method: str) -> tuple[float, Stops]:
    """Stops that repeat or reflect as one round from 0: how long it is, and its stops from 0 to 1."""
    first = stops[0][0]
    length = stops[-1][0] - first
    if spread_method == "reflect":
        stops += tuple((2 * stops[-1][0] - place, colour) for place, colour in reversed(stops))
        length *= 2.0
    before = -math.ceil(first / length) * length
    copies = tuple((place + before + length * turn, colour) for turn in (0, 1) for place, colour in stops)
    # Cut where the round begins, and in a mirror where it ends.
    begun = _from_zero(copies)
    ended = _from_zero(tuple((length - place, colour) for place, colour in reversed(begun)))
    return length, tuple(((length - place) / length, colour) for place, colour in reversed(ended))


def _premultiplied(colour) -> tuple[float, float, float, float]:
    red, green, blue, alpha = colors.rgba(colour)
    return (red * alpha, green * alpha, blue * alpha, alpha)


def _is_angle(text: str) -> bool:
    return text.endswith(tuple(ANGLES)) and text[:1] in "+-.0123456789"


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
    if _is_angle(text):
        return transforming.angle("linear", text)
    return None


@dataclass(frozen=True)
class Linear(Laid):
    """Colours along a line through the box's centre, reaching the corners at its two ends."""

    #: The way the line runs: an angle clockwise from straight up, or the
    #: corner it runs toward.
    toward: float | str
    stops: Stops
    spread_method: str = "pad"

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
        low, high, stops = _spanned(_along(self.stops, 2 * half), self.spread_method)
        if low == high:
            return (stops[-1][1], None)
        start, end = half * (2 * low - 1), half * (2 * high - 1)
        return (_native.Gradient.linear(x + across * start, y + down * start, x + across * end, y + down * end,
                                        list(stops), spread_method=self.spread_method), None)


@dataclass(frozen=True)
class Radial(Laid):
    """Colours outward from a point in the box."""

    stops: Stops
    at: tuple
    shape: str
    size: str
    spread_method: str = "pad"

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
        stops, spread_method = _along(self.stops, across), self.spread_method
        if spread_method == "pad":
            # The colours run out from the centre, where they are what they are at 0, and on past the edge to the last.
            _, high, stops = _spanned(_from_zero(stops))
        elif stops[-1][0] == stops[0][0]:
            return (stops[-1][1], None)
        else:
            (high, stops), spread_method = _once_round(stops, spread_method), "repeat"
        across, down = across * high, down * high
        circle = _native.Gradient.radial(x, y, across, list(stops), spread_method=spread_method)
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
    spread_method: str = "pad"

    def lay(self, width, height):
        x, y = transforming._along(self.at[0], width), transforming._along(self.at[1], height)
        # A gradient's own angles start pointing right and do not wrap past
        # a whole turn, so the colours are laid from there and the paint is
        # turned to where they start.
        turned = Transform.translate(x, y) @ Transform.rotate(self.start - math.pi / 2) @ Transform.translate(-x, -y)
        # The turn shows the colours from 0 to 1 of a sweep that runs on past them to the first and last stops.
        low, high, stops = _spanned(self.stops, self.spread_method)
        if low == high:
            return (stops[-1][1], None)
        return (_native.Gradient.sweep(x, y, low * math.tau, high * math.tau, list(stops),
                                       spread_method=self.spread_method), turned)


def linear(*parts, spread_method: str = "pad") -> Linear:
    """Colours along a line through the box, as CSS's ``linear-gradient`` lays them.

    The first part may say which way the line runs: an angle clockwise
    from straight up, in radians or as CSS's text (``"135deg"``), or
    ``"to"`` and a side or a corner (``"to right"``, ``"to top right"``).
    Unsaid, the colours run down the box. The rest are stops. The line is
    as long as it takes for the first and last colours to reach the
    corners. ``spread_method`` is what lies past the first and last stops:
    ``"pad"``, ``"repeat"`` or ``"reflect"``.
    """
    spread_method = _spread(spread_method)
    toward = _toward(parts[0]) if parts else None
    if toward is None:
        return Linear(math.pi, _stops(parts), spread_method)
    return Linear(toward, _stops(parts[1:]), spread_method)


def _spread(value: str) -> str:
    if value not in SPREADS:
        raise ValueError(f"'{value}' is not a spread_method: use {', '.join(SPREADS)}")
    return value


def radial(*stops, at="center", shape: str = "ellipse", size: str = "farthest-corner",
           spread_method: str = "pad") -> Radial:
    """Colours outward from a point, as CSS's ``radial-gradient`` lays them.

    ``at`` is the point, written as ``transform_origin`` is: two parts,
    across then down. ``shape`` is ``"ellipse"``, which takes the box's
    proportions, or ``"circle"``. ``size`` says where the last colour is
    reached: the ``closest-side`` or ``farthest-side`` of the box, or its
    ``closest-corner`` or ``farthest-corner``. ``spread_method`` is as
    :func:`linear` takes it.
    """
    if shape not in SHAPES:
        raise ValueError(f"'{shape}' is not a shape of a radial fill: use {' or '.join(SHAPES)}")
    if size not in SIZES:
        raise ValueError(f"'{size}' is not how far a radial fill reaches: use {', '.join(SIZES)}")
    return Radial(_stops(stops), _point(at), shape, size, _spread(spread_method))


def sweep(*stops, start=0.0, at="center", spread_method: str = "pad") -> Sweep:
    """Colours round a point, as CSS's ``conic-gradient`` lays them.

    ``start`` is the angle the first colour stands at, clockwise from
    straight up, written as a turn is; ``at`` is the point, written as
    ``transform_origin`` is. A stop's place may be an angle from there,
    such as ``"90deg"``. ``spread_method`` is as :func:`linear` takes it.
    """
    return Sweep(_stops(stops, turning=True), transforming.angle("start", start), _point(at), _spread(spread_method))


def _point(value) -> tuple:
    # A fill is laid against the box alone, with no type to take an em or a rem from.
    return transforming.origin("at", "center center" if value == "center" else value, relative=False)


# A gradient as CSS writes one, the parts between its commas, and the parts of one of those: brackets are kept whole.
_GRADIENT = re.compile(r"\s*(repeating-)?(linear|radial|conic)-gradient\((.*)\)\s*", re.DOTALL | re.IGNORECASE)
_LISTED = re.compile(r"(?:[^,()]|\((?:[^()]|\([^()]*\))*\))+")
_WORD = re.compile(r"[^\s()]+(?:\((?:[^()]|\([^()]*\))*\))?")


@lru_cache(maxsize=1024)
def css(text: str) -> Laid | None:
    """The fill a CSS gradient's text states, or ``None`` when the text is no gradient.

    It is ``linear-gradient(...)``, ``radial-gradient(...)`` or
    ``conic-gradient(...)``, or one of them repeating. A stop's colour may
    have two places, and a length is in px or pt.
    """
    found = _GRADIENT.fullmatch(text)
    if found is None:
        return None
    kind = found[2].lower()
    parts = [_WORD.findall(part) for part in _LISTED.findall(found[3])]
    if not parts or not all(parts):
        raise ValueError(f"'{text}' is not a gradient: write its colours with commas between them")
    spread_method = "repeat" if found[1] else "pad"
    try:
        if kind == "linear":
            head = " ".join(parts[0])
            toward = [head] if parts[0][0] == "to" or _is_angle(head) else ["0rad"] if head == "0" else []
            return linear(*toward, *_listed(parts[len(toward):]), spread_method=spread_method)
        head = parts[0] if _heads(parts[0], kind) else []
        stops = _listed(parts[1:] if head else parts)
        named = _named(head, kind)
        return (radial if kind == "radial" else sweep)(*stops, **named, spread_method=spread_method)
    except (TypeError, ValueError) as problem:
        raise ValueError(f"'{text}' is not a gradient a box is filled with: {problem}") from None


def _heads(words: list[str], kind: str) -> bool:
    """Whether the first part of a gradient says where it is laid, and is no stop."""
    return words[0] in ("at", "from") or kind == "radial" and words[0] in SHAPES + SIZES


def _named(words: list[str], kind: str) -> dict:
    """What the first part of a radial or a conic gradient states, by the names :func:`radial` and :func:`sweep` use."""
    named: dict = {}
    index = 0
    while index < len(words):
        word = words[index]
        if word == "at":
            point = words[index + 1:]
            named["at"] = _position(point)
            break
        if kind == "conic" and word == "from" and index + 1 < len(words):
            named["start"] = "0rad" if words[index + 1] == "0" else words[index + 1]
            index += 1
        elif kind == "radial" and word in SHAPES:
            named["shape"] = word
        elif kind == "radial" and word in SIZES:
            named["size"] = word
        else:
            raise ValueError(f"'{word}' does not say where it is laid")
        index += 1
    return named


def _position(words: list[str]) -> tuple[str, str]:
    """A CSS position of one or two parts, as across then down."""
    if len(words) == 1:
        words = ["center", words[0]] if words[0] in ("top", "bottom") else [words[0], "center"]
    if len(words) != 2:
        raise ValueError(f"'{' '.join(words)}' is not a point: write across, then down")
    across, down = words
    return (down, across) if across in ("top", "bottom") or down in ("left", "right") else (across, down)


def position(name: str, value) -> tuple:
    """A point of a room, as CSS writes a position: one part or two, each a side, a length or a percentage."""
    words = value.split() if isinstance(value, str) else value
    if isinstance(words, (tuple, list)) and words and all(isinstance(word, str) for word in words):
        words = _position(list(words))
    return transforming.origin(name, words)


def _listed(parts: list[list[str]]) -> list:
    """The stops CSS text states, a colour with two places being two stops."""
    stops: list = []
    for words in parts:
        colour, places = words[0], words[1:]
        if len(places) > 2:
            raise ValueError(f"'{' '.join(words)}' is not a stop: write a colour and one place or two")
        stops += [(colour, "0%" if place == "0" else place) for place in places] or [colour]
    return stops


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
