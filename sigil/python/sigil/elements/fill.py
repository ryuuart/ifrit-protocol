"""Fills laid against the box they fill.

A colour, a :class:`sigil.Gradient` or an image fills a box in the
surface's units, measured from the box's top left corner. A fill made here
is laid against the box itself: it is worked out when the box is painted,
from the size layout gave it, the way CSS lays a gradient. The box is the
whole of it, its border with it, which in CSS is what ``background-origin:
border-box`` says::

    box(background=linear_gradient("#ff5a4e", "#5ad1ff"))                    # down the box
    box(background=linear_gradient("135deg", ("#ff5a4e", 0.2), "#5ad1ff"))   # toward the bottom right
    box(background=linear_gradient("to top right", "#ff5a4e", "#5ad1ff"))    # corner to corner
    box(background=radial_gradient("#ffffff", "#101820"))                    # out from the centre to the corners
    box(background=radial_gradient("#ffffff", "#101820", size=("60%", "40%")))   # out to an ellipse of that size
    box(background=conic_gradient("#ff5a4e", "#5ad1ff", "#ff5a4e"))          # round the centre

A stop is a colour, ``"currentcolor"`` being the colour of the element, or
``(colour, place)`` with the place a number, 0 where the colours start and
1 where they end, or a percentage. Stops given no place are spread evenly
between the ones beside them, the first at 0 and the last at 1. A place before 0 or past 1 stands where it is
written, as in CSS: the box shows the colours from 0 to 1 of a gradient
that runs on beyond them, and a radial fill shows its colours past 1
where the box reaches past its edge. A place may be a length too, such as
``"12px"``, that far along the line, or for :func:`conic_gradient` an angle.

``spread_method`` says what lies before the first stop and past the last,
in SVG's words: ``"pad"`` carries their colours on, ``"repeat"`` begins
the stops again, as CSS's repeating gradients do, and ``"reflect"`` runs
them back and forth::

    box(background=linear_gradient("45deg", "#ff5a4e", ("#ff5a4e", "8px"), ("#101820", "8px"), ("#101820", "16px"),
                               spread_method="repeat"))

:func:`css` reads the same fills from CSS's own text, such as
``"repeating-linear-gradient(45deg, red 0 8px, navy 8px 16px)"``, and a
fill is given that text as it is.

Beneath these is one seam: a fill may be any function of the box's width
and height that returns what a graphics fills with::

    box(background=lambda width, height: Gradient.linear(0, 0, width, 0, stops))

A composition, such as a shader or a pattern of :mod:`sigil.fills`, and a
maker of pictures need none of this: given as a fill one is made at the size
of the box, so a program's ``uv`` runs from one corner of it to the other.
Where a ``border_shape`` reaches past the box a pattern goes on, and of any
other composition the colours at the box's edge are carried on, as those of
a gradient past its last stop are.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import lru_cache

from sigil import _angle as angles
from sigil import _length as lengths
from sigil import _native
from sigil import _position as positions
from sigil._laid import Laid
from sigil._stops import Stops, _along, _from_zero, _inked, _once_round, _spanned, _stops
from sigil.geometry import Transform
from .held import held

__all__ = ["ConicGradient", "LinearGradient", "RadialGradient", "conic_gradient", "css", "linear_gradient", "listed",
           "radial_gradient"]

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


def _toward(value) -> float | str | None:
    """A linear fill's direction when ``value`` is one: an angle, or the corner it runs toward."""
    if isinstance(value, bool):
        return None
    if not isinstance(value, str):
        return lengths.number("linear_gradient", value, "an angle") if hasattr(value, "__float__") else None
    text = value.strip()
    if text.startswith("to "):
        sides = text[3:].split()
        if len(sides) == 1 and sides[0] in _SIDES:
            return _SIDES[sides[0]]
        if len(sides) == 2 and frozenset(sides) in _CORNERS:
            return _CORNERS[frozenset(sides)]
        raise ValueError(f"{value!r} is not a direction: write 'to' and a side or a corner, such as 'to top right'")
    if angles._is_angle(text):
        return angles.read("linear_gradient", text)
    return None


def _hold(fill) -> None:
    """Has a fill just made hold its stops, and the point it is laid round, in tuples: a list stays the sketch's to edit."""
    object.__setattr__(fill, "stops", tuple([(colour if isinstance(colour, str) else tuple(colour), place)
                                             for colour, place in fill.stops]))
    if not isinstance(fill, LinearGradient):
        object.__setattr__(fill, "at", held(fill.at))


@dataclass(frozen=True)
class LinearGradient(Laid):
    """Colours along a line through the box's centre, reaching the corners at its two ends."""

    #: The way the line runs: an angle clockwise from straight up, or the
    #: corner it runs toward.
    toward: float | str
    stops: Stops
    spread_method: str = "pad"

    __post_init__ = _hold

    def lay(self, width, height, ink=None):
        stops = _inked(self.stops, ink)
        angle = self.toward
        if isinstance(angle, str):
            diagonal = math.atan2(height, width)
            angle = {"top right": diagonal, "bottom right": math.pi - diagonal,
                     "bottom left": math.pi + diagonal, "top left": -diagonal}[angle]
        across, down = math.sin(angle), -math.cos(angle)
        half = (abs(width * across) + abs(height * down)) / 2
        x, y = width / 2, height / 2
        # The line runs on past its ends to the first and last stops.
        low, high, stops = _spanned(_along(stops, 2 * half), self.spread_method)
        if low == high:
            return (stops[-1][0], None)
        start, end = half * (2 * low - 1), half * (2 * high - 1)
        return (_native.Gradient.linear(x + across * start, y + down * start, x + across * end, y + down * end,
                                        list(stops), spread_method=self.spread_method), None)


@dataclass(frozen=True)
class RadialGradient(Laid):
    """Colours outward from a point in the box."""

    stops: Stops
    at: tuple
    shape: str
    #: One of :data:`SIZES`, or how far across and how far down it reaches, each a length or a share of the box.
    size: str | tuple
    spread_method: str = "pad"

    __post_init__ = _hold

    def lay(self, width, height, ink=None):
        stops = _inked(self.stops, ink)
        x, y = positions._along(self.at[0], width), positions._along(self.at[1], height)
        across, down = self._reach(x, y, width, height)
        if across <= 0.0 or down <= 0.0:
            # Nothing to spread the colours over: the box is all the last one.
            return (stops[-1][0], None)
        stops, spread_method = _along(stops, across), self.spread_method
        if spread_method == "pad":
            # The colours run out from the centre, where they are what they are at 0, and on past the edge to the last.
            _, high, stops = _spanned(_from_zero(stops))
        elif stops[-1][1] == stops[0][1]:
            return (stops[-1][0], None)
        else:
            (high, stops), spread_method = _once_round(stops, spread_method), "repeat"
        across, down = across * high, down * high
        circle = _native.Gradient.radial(x, y, across, list(stops), spread_method=spread_method)
        if across == down:
            return (circle, None)
        squeeze = Transform.translate(x, y) @ Transform.scale(1.0, down / across) @ Transform.translate(-x, -y)
        return (circle, squeeze)

    def _reach(self, x: float, y: float, width: float, height: float) -> tuple[float, float]:
        """How far across and how far down its edge is from the point ``(x, y)`` of a box."""
        if not isinstance(self.size, str):
            return positions._along(self.size[0], width), positions._along(self.size[1], height)
        choose = min if self.size.startswith("closest") else max
        across, down = choose(abs(x), abs(width - x)), choose(abs(y), abs(height - y))
        if self.shape == "circle":
            reach = choose(across, down) if self.size.endswith("side") else math.hypot(across, down)
            return reach, reach
        if self.size.endswith("corner"):
            # The ellipse through the corner that keeps the shape of the one that touches the sides.
            return across * math.sqrt(2.0), down * math.sqrt(2.0)
        return across, down


@dataclass(frozen=True)
class ConicGradient(Laid):
    """Colours round a point in the box, clockwise from an angle that is straight up at zero."""

    stops: Stops
    start: float
    at: tuple
    spread_method: str = "pad"

    __post_init__ = _hold

    def lay(self, width, height, ink=None):
        stops = _inked(self.stops, ink)
        x, y = positions._along(self.at[0], width), positions._along(self.at[1], height)
        # A gradient's own angles start pointing right and do not wrap past
        # a whole turn, so the colours are laid from there and the paint is
        # turned to where they start.
        turned = Transform.translate(x, y) @ Transform.rotate(self.start - math.pi / 2) @ Transform.translate(-x, -y)
        # The turn shows the colours from 0 to 1 of a gradient that runs on past them to the first and last stops.
        low, high, stops = _spanned(stops, self.spread_method)
        if low == high:
            return (stops[-1][0], None)
        return (_native.Gradient.conic(x, y, low * math.tau, high * math.tau, list(stops),
                                       spread_method=self.spread_method), turned)


def linear_gradient(*parts, spread_method: str = "pad") -> LinearGradient:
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
        return LinearGradient(math.pi, _stops(parts, inked=True), spread_method)
    return LinearGradient(toward, _stops(parts[1:], inked=True), spread_method)


def _spread(value: str) -> str:
    if value not in SPREADS:
        raise ValueError(f"{value!r} is not a spread_method: use {', '.join(SPREADS)}")
    return value


def radial_gradient(*stops, at="center", shape: str | None = None,
                    size: str | float | tuple[float | str, float | str] = "farthest-corner",
                    spread_method: str = "pad") -> RadialGradient:
    """Colours outward from a point, as CSS's ``radial-gradient`` lays them.

    ``at`` is the point, written as ``transform_origin`` is: two parts,
    across then down. ``size`` says where the last colour is reached: the
    ``closest-side`` or ``farthest-side`` of the box, or its
    ``closest-corner`` or ``farthest-corner``; or how far that is from the
    point, one length for a circle, such as ``"28px"``, and two for an
    ellipse, across then down, each a length or a percentage of the box's
    width or height, such as ``("60%", "40%")``. ``shape`` is
    ``"circle"`` or ``"ellipse"``; unsaid, it is what the lengths of
    ``size`` are for, and by a word an ellipse, which takes the box's
    proportions. ``spread_method`` is as :func:`linear_gradient` takes it.
    """
    if shape is not None and shape not in SHAPES:
        raise ValueError(f"{shape!r} is not a shape of a radial fill: use {' or '.join(SHAPES)}")
    if isinstance(size, str) and size in SIZES:
        shape = shape or "ellipse"
    else:
        shape, size = _sized(shape, size)
    return RadialGradient(_stops(stops, inked=True), _point(at), shape, size, _spread(spread_method))


def _sized(shape: str | None, size) -> tuple[str, tuple]:
    """The shape of a radial fill whose size is lengths, and how far it reaches across and down."""
    parts = tuple(size.split()) if isinstance(size, str) else tuple(size) if isinstance(size, (tuple, list)) else (size,)
    if isinstance(size, str) and not all(map(_measures, parts)) or not 1 <= len(parts) <= 2:
        raise ValueError(f"{size!r} is not how far a radial fill reaches: use {', '.join(SIZES)}, one length for a "
                         f"circle, such as '28px', or two lengths or percentages for an ellipse, such as '60% 40%'")
    reach = tuple(positions.distance("size", part, relative=False) for part in parts)
    if any(amount < 0.0 for amount, _ in reach):
        raise ValueError(f"'size' takes how far a radial fill reaches, zero or more, not {size!r}")
    if len(reach) == 2:
        if shape == "circle":
            raise ValueError(f"a circle has one size and {size!r} is two: write one length, or the shape 'ellipse'")
        return "ellipse", reach
    if shape == "ellipse":
        raise ValueError(f"an ellipse has two sizes, across then down, and {size!r} is one: write both, such as "
                         f"'60% 40%', or the shape 'circle'")
    if reach[0][1]:
        raise ValueError(f"the size of a circle is a length and not {size!r}, since a box is as wide as one share of it "
                         f"and as high as another: write a length, or two percentages for an ellipse")
    return "circle", reach * 2


def _measures(word: str) -> bool:
    """Whether a word of CSS's text is a length or a percentage and no name: it begins as a number does."""
    return word[0] in "0123456789+-."


def conic_gradient(*stops, start=0.0, at="center", spread_method: str = "pad") -> ConicGradient:
    """Colours round a point, as CSS's ``conic-gradient`` lays them.

    ``start`` is the angle the first colour stands at, clockwise from
    straight up, written as a turn is; ``at`` is the point, written as
    ``transform_origin`` is. A stop's place may be an angle from there,
    such as ``"90deg"``. ``spread_method`` is as :func:`linear_gradient`
    takes it.
    """
    return ConicGradient(_stops(stops, turning=True, inked=True), angles.read("start", start), _point(at),
                         _spread(spread_method))


def _point(value) -> tuple:
    # A fill is laid against the box alone, with no type to take an em or a rem from.
    return positions.origin("at", value, relative=False)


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
            toward = [head] if parts[0][0] == "to" or angles._is_angle(head) else ["0rad"] if head == "0" else []
            return linear_gradient(*toward, *_listed(parts[len(toward):]), spread_method=spread_method)
        head = parts[0] if _heads(parts[0], kind) else []
        stops = _listed(parts[1:] if head else parts)
        named = _named(head, kind)
        return (radial_gradient if kind == "radial" else conic_gradient)(*stops, **named, spread_method=spread_method)
    except (TypeError, ValueError) as problem:
        raise ValueError(f"'{text}' is not a gradient a box is filled with: {problem}") from None


def listed(text: str) -> list[str]:
    """The values CSS text lists with commas between them, a function such as ``linear-gradient(red, blue)`` whole."""
    return [part.strip() for part in _LISTED.findall(text)]


def _heads(words: list[str], kind: str) -> bool:
    """Whether the first part of a gradient says where it is laid, and is no stop."""
    return words[0] in ("at", "from") or kind == "radial" and (words[0] in SHAPES + SIZES or _measures(words[0]))


def _named(words: list[str], kind: str) -> dict:
    """What the first part of a radial or a conic gradient states, by the names those functions take it."""
    named: dict = {}
    index = 0
    while index < len(words):
        word = words[index]
        if word == "at":
            point = words[index + 1:]
            named["at"] = tuple(point)
            break
        if kind == "conic" and word == "from" and index + 1 < len(words):
            named["start"] = "0rad" if words[index + 1] == "0" else words[index + 1]
            index += 1
        elif kind == "radial" and word in SHAPES:
            named["shape"] = word
        elif kind == "radial" and (word in SIZES or _measures(word)) and "size" not in named:
            reach = [word]
            if _measures(word) and index + 1 < len(words) and _measures(words[index + 1]):
                index += 1
                reach.append(words[index])
            named["size"] = " ".join(reach)
        else:
            raise ValueError(f"'{word}' does not say where it is laid")
        index += 1
    return named


def _listed(parts: list[list[str]]) -> list:
    """The stops CSS text states, a colour with two places being two stops."""
    stops: list = []
    for words in parts:
        colour, places = words[0], words[1:]
        if len(places) > 2:
            raise ValueError(f"'{' '.join(words)}' is not a stop: write a colour and one place or two")
        stops += [(colour, "0%" if place == "0" else place) for place in places] or [colour]
    return stops
