"""Strokes: lines drawn along the outline of an element, in SVG's words.

``stroke`` is the colour or the paint of one, and ``stroke_width``,
``stroke_linecap``, ``stroke_linejoin``, ``stroke_miterlimit``,
``stroke_dasharray`` and ``stroke_dashoffset`` are SVG's. Four are not:
``stroke_start`` and ``stroke_end`` are the part of the way round that is
drawn, ``stroke_corners`` draws the corners alone, and
``stroke_align`` is the side of the outline the line lies on.

A :class:`Stroke` is one stroke as a value, and ``stroke`` takes a list of
them, the first over the rest. What one of them leaves unsaid is what the
element's own ``stroke_width`` and the others say, and SVG's initial value
where they say nothing.

A stroke takes no room in layout. The outline of a box starts where SVG
starts a rectangle's, at the left end of the top side, and runs clockwise;
that of a shape starts where its path does.
"""

from __future__ import annotations

import math
from contextlib import nullcontext
from dataclasses import dataclass
from typing import Iterator

from sigil import _laid as laying
from sigil import _length as lengths
from sigil import _native
from sigil.draw import Graphics
from sigil.geometry import coefficients
from sigil.paths import around_corners
from . import band, ink
from . import outline as outlines

__all__ = ["ALIGNMENTS", "LENGTHS", "NAMES", "READ", "Stroke", "declared", "dashes", "draw", "said", "strokes"]

#: The parts of a :class:`Stroke` that are lengths, or lists of them.
LENGTHS = ("width", "dasharray", "dashoffset", "corners")

#: The sides of an outline a stroke lies on.
ALIGNMENTS = ("inside", "center", "outside")

_LINECAPS = ("butt", "round", "square")
_LINEJOINS = ("miter", "round", "bevel")

# A dash with no length still has its caps, which are drawn round a line this long.
# workaround: the renderer leaves a dash of no length out, caps and all.
_DOT = 1e-3

# The most dashes a part of an outline is drawn in.
_MOST = 100_000


# -- reading ----------------------------------------------------------------


def _length(name: str, value) -> float | str:
    read = lengths.read(name, value)
    if lengths.resolved(read, 1.0, 1.0) < 0:
        raise ValueError(f"'{name}' takes a length of zero or more, not {value!r}")
    return read


def _one_of(names: tuple[str, ...]):
    def read(name: str, value) -> str:
        if not isinstance(value, str) or value not in names:
            raise ValueError(f"'{name}' takes one of {', '.join(names)}, not {value!r}")
        return value
    return read


def _miterlimit(name: str, value) -> float:
    return lengths.number(name, value, "a multiple of the width of one or more", least=1.0)


def _dasharray(name: str, value) -> tuple:
    """Lengths of dash and gap in turn, an odd number of them twice over as SVG repeats them; none for a solid line."""
    if isinstance(value, str):
        listed = () if value.strip() == "none" else tuple(value.replace(",", " ").split())
    else:
        listed = tuple(value) if isinstance(value, (tuple, list)) else (value,)
    try:
        read = tuple(lengths.read(name, each) for each in listed)
    except TypeError:
        raise TypeError(f"'{name}' takes lengths of dash and gap in turn, such as (4, 2) or '4 2', or 'none', "
                        f"not {value!r}") from None
    if any(lengths.resolved(each, 1.0, 1.0) < 0 for each in read):
        raise ValueError(f"'{name}' takes lengths of zero or more, not {value!r}")
    return read * 2 if len(read) % 2 else read


def _fraction(name: str, value) -> float:
    return lengths.number(name, value, "a fraction of the way round the outline, such as 0.5")


# How each part of a stroke is read, given the name it is declared by.
_PARTS = {
    "paint": ink.read,
    "width": _length,
    "linecap": _one_of(_LINECAPS),
    "linejoin": _one_of(_LINEJOINS),
    "miterlimit": _miterlimit,
    "dasharray": _dasharray,
    "dashoffset": lengths.read,
    "start": _fraction,
    "end": _fraction,
    "corners": _length,
    "align": _one_of(ALIGNMENTS),
}

# What each part is where nothing says.
_INITIAL = {"width": 1.0, "linecap": "butt", "linejoin": "miter", "miterlimit": 4.0, "dasharray": (),
            "dashoffset": 0.0, "start": 0.0, "end": 1.0, "corners": None, "align": "center"}


@dataclass(frozen=True)
class Stroke:
    """One line along an outline: its paint, and how it is drawn, each part SVG's property of that name.

    ``paint`` is a colour, any paint, or a fill laid against the box.
    ``width`` is how wide the line is. ``linecap`` says how the ends of
    it and of its dashes are cut, ``"butt"``, ``"round"`` or
    ``"square"``; ``linejoin`` how it turns a corner, ``"miter"``,
    ``"round"`` or ``"bevel"``, a miter longer than ``miterlimit`` times
    the width being cut. ``dasharray`` is lengths of dash and gap in turn,
    and ``dashoffset`` how far into them the line starts.

    ``start`` and ``end`` are fractions of the outline's length, and the
    line is drawn from the one to the other: from 0 to 0.5 is the first
    half of the way round. Dashes stand where they do on the whole line.
    A part that runs past 1 goes on from the start of the outline, and one
    that ends no further than it starts is nothing.

    ``corners`` draws the line round the corners of the outline alone, so
    far either side of each: brackets. A corner is where the outline turns
    by more than 30 degrees at a point, and a curve between two straight
    lines, the whole of which is drawn.

    ``align`` is the side of the outline the line lies on:
    ``"center"`` has the outline along its middle, ``"inside"`` and
    ``"outside"`` along its edge.

    A part left ``None`` is the element's own ``stroke_width``,
    ``stroke_linecap`` and so on.
    """

    paint: object = ink.CURRENT
    width: float | str | None = None
    linecap: str | None = None
    linejoin: str | None = None
    miterlimit: float | None = None
    dasharray: object = None
    dashoffset: float | str | None = None
    start: float | None = None
    end: float | None = None
    corners: float | str | None = None
    align: str | None = None

    def __post_init__(self):
        for part, read in _PARTS.items():
            value = getattr(self, part)
            if value is not None:
                object.__setattr__(self, part, read("stroke" if part == "paint" else f"stroke_{part}", value))


def strokes(name: str, value) -> tuple[Stroke, ...]:
    """What ``stroke`` was given, as strokes in the order they were listed: a paint, a stroke, or a list of either."""
    if isinstance(value, Stroke):
        return (value,)
    if isinstance(value, str) and value == "none":
        return ()
    # Numbers are a colour's, or the size of a surface after its name.
    if isinstance(value, (tuple, list)) and not any(hasattr(each, "__float__") for each in value):
        return tuple(each if isinstance(each, Stroke) else Stroke(each) for each in value)
    return (Stroke(ink.read(name, value)),)


#: How each declaration of a stroke is read, by name.
READ = {"stroke": strokes, **{f"stroke_{part}": read for part, read in _PARTS.items() if part != "paint"}}

#: What an element states of the strokes along its outline.
NAMES = frozenset(READ)


def declared(own: dict) -> tuple[Stroke, ...]:
    """The strokes an element declares, each with every part of it said."""
    return tuple(said(one, own) for one in own.get("stroke", ()))


def said(one: Stroke, own: dict) -> Stroke:
    """A stroke with what it leaves unsaid as the element's ``own`` declarations say it, or as SVG has it unasked."""
    said = object.__new__(Stroke)
    object.__setattr__(said, "paint", one.paint)
    for part, initial in _INITIAL.items():
        value = getattr(one, part)
        object.__setattr__(said, part, own.get(f"stroke_{part}", initial) if value is None else value)
    return said


# -- drawing ----------------------------------------------------------------


def draw(graphics: Graphics, placed, listed: tuple[Stroke, ...], shape=None) -> None:
    """Draws strokes along a placed element's outline, or along ``shape`` in its box, the first listed on top."""
    width, height = placed.place[2:4]
    boxed = shape is None and "border_shape" not in placed.own
    # A shape may be a line, which a box with no height has room for.
    if min(width, height) <= 0.0 if boxed else max(width, height) <= 0.0:
        return
    path = None if boxed else outlines.of(placed, shape)
    radii = outlines.corners(placed, width, height) if boxed else 0.0
    for one in reversed(listed):
        if one.width <= 0.0 or one.end <= one.start:
            continue
        paint, placing = laying.laid(placed.color if one.paint == ink.CURRENT else one.paint, width, height,
                                     placed.color)
        near, far = {"inside": (-one.width, 0.0), "center": (-one.width / 2, one.width / 2),
                     "outside": (0.0, one.width)}[one.align]
        # How far it stands out from the outline, more so at a sharp corner.
        out = far if path is None else far * max(one.miterlimit, 2.0)
        x, y, wide, high = (0.0, 0.0, width, height) if path is None else path.bounds()
        # A shape that is a line may lie in a box with no height, which is a unit high to what is made in it.
        paint, moved = graphics._paint_against(paint, width or 1.0, height or 1.0,
                                               (x - out, y - out, wide + 2 * out, high + 2 * out))
        line = _Line(graphics, one, paint, moved if placing is None else coefficients(placing))
        if path is None:
            middle = band.middle(width, height, radii, near, far)
            outer = band.traced(0.0, 0.0, width, height, radii)
            if middle is not None:
                with graphics.layer(clip=outer) if middle[1] else nullcontext():
                    line(middle[0], one.width)
            elif one.align == "inside" and _whole(one) and not any(one.dasharray):
                # A line with no room left inside it covers the box.
                graphics.picture.fill(outer, paint, coefficients(graphics.transform), False, line.placing)
            else:
                band.along(graphics, outer, near, far, line, one.miterlimit)
            continue
        band.along(graphics, path, near, far, line, one.miterlimit)


class _Line:
    """Draws one stroke along whatever path it is given, at whatever width, in a paint as the picture takes it."""

    __slots__ = ("graphics", "stroke", "paint", "placing")

    def __init__(self, graphics: Graphics, stroke: Stroke, paint, placing):
        self.graphics, self.stroke, self.paint, self.placing = graphics, stroke, paint, placing

    def __call__(self, path: _native.Path, width: float) -> None:
        stroke = self.stroke
        pattern = dashes(stroke)
        if _whole(stroke):
            self._draw(path, width, pattern, stroke.dashoffset)
            return
        contours = [(contour, contour.length()) for contour in path.subpaths()]
        whole = math.fsum(length for _, length in contours)
        if whole <= 0.0:
            return
        start = stroke.start % 1.0 * whole
        end = start + (stroke.end - stroke.start) * whole
        if end - start >= whole:
            parts = ((0.0, whole),)
        elif end <= whole * (1.0 + 1e-9):
            parts = ((start, min(end, whole)),)
        else:
            parts = ((0.0, end - whole), (start, whole))
        before = 0.0
        for contour, length in contours:
            within = [(max(0.0, first - before), min(length, last - before)) for first, last in parts
                      if first < before + length and last > before]
            before += length
            if stroke.corners is not None:
                within = _both(within, around_corners(contour, stroke.corners))
            if within == [(0.0, length)]:
                self._draw(contour, width, pattern, stroke.dashoffset)
                continue
            if pattern is not None:
                within = [each for part in within for each in _dashed(pattern, stroke.dashoffset, *part)]
            if within:
                self._draw(contour, width, *_spelled(within, length, contour.is_closed()))

    def _draw(self, path: _native.Path, width: float, pattern, offset: float) -> None:
        graphics, stroke = self.graphics, self.stroke
        graphics.picture.stroke(path, self.paint, width, coefficients(graphics.transform),
                                stroke.linecap, stroke.linejoin, stroke.miterlimit,
                                None if pattern is None else list(pattern), offset, self.placing)


def _whole(stroke: Stroke) -> bool:
    """Whether a stroke is drawn all the way round."""
    return stroke.end - stroke.start >= 1.0 and stroke.corners is None


def dashes(stroke: Stroke) -> tuple | None:
    """The dashes and gaps a stroke is drawn in, those of no length long enough to have their caps, or ``None`` for none."""
    pattern = stroke.dasharray
    if not any(pattern):
        return None
    if stroke.linecap == "butt" or all(pattern[::2]):
        return pattern
    return tuple(_DOT if index % 2 == 0 and each == 0.0 else each for index, each in enumerate(pattern))


def _both(one: list[tuple[float, float]], other: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The stretches that lie in both of two lists of them."""
    return [(max(begun, start), min(ended, stop)) for begun, ended in one for start, stop in other
            if max(begun, start) < min(ended, stop)]


def _dashed(dashes: tuple, offset: float, start: float, end: float) -> Iterator[tuple[float, float]]:
    """The dashes of a line whose pattern begins ``offset`` in, cut to the part of it from ``start`` to ``end``."""
    round_, count = math.fsum(dashes), len(dashes)
    if (end - start) / round_ * count > _MOST:
        raise ValueError(f"'stroke_dasharray' takes no more than {_MOST} dashes along an outline, "
                         f"and {dashes!r} comes to more")
    # Where along the line the round of the pattern that ``start`` is in began.
    at = start - (offset + start) % round_
    while at < end:
        for index in range(0, count, 2):
            begun, ended = max(at, start), min(at + dashes[index], end)
            if ended > begun:
                yield begun, ended
            at += dashes[index] + dashes[index + 1]


def _spelled(within: list[tuple[float, float]], length: float, closed: bool) -> tuple[list[float], float]:
    """The parts of a contour ``length`` long that are drawn, as one round of dashes and gaps and its offset.

    A part that runs up to the end of a closed contour and one that runs
    on from its start are one dash, so that the line turns the corner there.
    """
    slack = length * 1e-9
    if closed and len(within) > 1 and within[0][0] <= slack and within[-1][1] >= length - slack:
        within = [(within[-1][0], length + within[0][1]), *within[1:-1]]
        within[1:] = [(begun + length, ended + length) for begun, ended in within[1:]]
        whole = length
    else:
        # The last gap runs on past the end, so that no dash begins there.
        whole = length + 1.0
    first = within[0][0]
    pattern: list[float] = []
    for index, (begun, ended) in enumerate(within):
        following = within[index + 1][0] if index + 1 < len(within) else first + whole
        pattern += (ended - begun, following - ended)
    return pattern, (whole - first) % whole
