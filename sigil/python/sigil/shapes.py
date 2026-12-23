"""Stock shapes: each function answers a :class:`sigil.Path`.

A path is what the pen draws, what an element takes as its ``shape`` and
what a layer takes as its ``clip``. The first shapes are CSS's own basic
shapes, whose rectangles take CSS's ``corner-shape`` too; the rest are
the ones CSS has no word for.

A shape that goes round a point is written about ``(x, y)`` at a
``radius``, which are the origin and 1 until they are given: that is all
an element needs, which stretches a path over its box, and the pen says
where and how large. An angle is a number of radians, clockwise from
three o'clock, or CSS's text for one, such as ``"45deg"``.
:func:`inset` is written for a box of a given width and height, so it is
itself a function an element takes as its ``shape``.

Corners are rounded by a radius and cut by a ``corner_shape``, which is
one of CSS's words or the number CSS's ``superellipse()`` takes::

    -inf notch   -1 scoop   0 bevel   1 round   2 squircle   inf square
"""

from __future__ import annotations

import cmath
import math
import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from typing import Literal, TypeAlias, TypeVar, overload

from ._checked import count as read_count
from ._checked import MOST, endless, numbers
from ._checked import seed as read_seed
from ._native import Path
from ._position import distance as read_distance
from ._angle import read as read_angle

__all__ = [
    "CornerShape", "CornerShapes", "arrow", "blob", "circle", "contain", "curve", "ellipse", "harmonograph",
    "inscribed", "inset", "lissajous", "parallelogram", "parametric", "polygon", "rect", "regular_polygon", "rose",
    "rounded", "sector", "spiral", "star", "superellipse", "ticks", "trochoid",
    "xywh",
]

Point: TypeAlias = tuple[float, float]
Value = TypeVar("Value")

#: How a corner is cut: a word of CSS's ``corner-shape``, or the number its ``superellipse()`` takes.
CornerShape: TypeAlias = Literal["round", "squircle", "bevel", "notch", "scoop", "square"] | float

#: One corner shape, or two to four of them clockwise from the top left, in a
#: list or in text as CSS writes them, such as ``"bevel square"``.
CornerShapes: TypeAlias = CornerShape | str | Sequence[CornerShape]

#: One radius, or two to four of them clockwise from the top left as CSS
#: writes them, each a length or ``(across, down)``. A length is a number or
#: CSS's text: ``"26px"``, a share of the rectangle's own side such as
#: ``"45%"``, or the least of several, ``"min(26px, 45%)"``.
CornerRadius: TypeAlias = float | str | Sequence[float | str | tuple[float | str, float | str]]

CURVATURE = {"round": 1.0, "squircle": 2.0, "bevel": 0.0, "notch": -math.inf, "scoop": -1.0, "square": math.inf}

#: The curvature past which a corner is drawn as the square or the notch it all but is.
SHARP = 12.0

UP = -math.pi / 2

#: Into how many cubic curves one whole swing of a traced figure is cut.
PIECES = 12

#: What a traced figure answers for a number: a point, and how fast it moves on from it.
Moving: TypeAlias = Callable[[float], tuple[float, float, float, float]]


# CSS's basic shapes.


def circle(*, radius: float = 1.0, x: float = 0.0, y: float = 0.0) -> Path:
    """A circle about ``(x, y)``."""
    numbers(radius=radius, x=x, y=y)
    return Path.circle(x, y, radius)


def ellipse(*, radius_x: float = 1.0, radius_y: float = 1.0, x: float = 0.0, y: float = 0.0) -> Path:
    """An ellipse about ``(x, y)``, with a radius across and one down."""
    numbers(radius_x=radius_x, radius_y=radius_y, x=x, y=y)
    return Path.ellipse(x, y, radius_x, radius_y)


def xywh(x: float, y: float, width: float, height: float, *, corner_radius: CornerRadius = 0.0,
         corner_shape: CornerShapes = "round") -> Path:
    """A rectangle from its top left corner and its size, its corners cut to a radius and a shape.

    ``corner_radius`` and ``corner_shape`` are one for every corner, or two
    to four clockwise from the top left. Radii too large for the rectangle
    are all scaled down together until they fit; one written
    ``"min(26px, 45%)"`` leaves some of its side standing instead.
    """
    numbers(x=x, y=y, width=width, height=height)
    right, bottom = x + width, y + height
    corners = [(x, y), (right, y), (right, bottom), (x, bottom)]
    radii = [tuple(_radius(part, side) for part, side in zip(
                 radius if isinstance(radius, (tuple, list)) else (radius, radius), (width, height), strict=True))
             for radius in _four("corner_radius", corner_radius)]
    if not any(across > 0.0 and down > 0.0 for across, down in radii):
        return Path.polygon(corners)
    # A radius without an end asks no more than one as long as the whole outline.
    most = 2.0 * (width + height)
    radii = [(min(across, most), min(down, most)) for across, down in radii]
    curvatures = [_curvature(shape) for shape in _four("corner_shape", corner_shapes("corner_shape", corner_shape))]
    # A side runs into the first and third corners down the rectangle and
    # out of them across it, and the other way at the second and fourth.
    cuts = [(across, down) if index % 2 else (down, across) for index, (across, down) in enumerate(radii)]
    return _cornered(corners, _apart(radii, curvatures, width, height, cuts), curvatures)


def rect(*, top: float, right: float, bottom: float, left: float, corner_radius: CornerRadius = 0.0,
         corner_shape: CornerShapes = "round") -> Path:
    """The rectangle between four edges, each measured from the origin; its corners are as :func:`xywh`'s."""
    numbers(top=top, right=right, bottom=bottom, left=left)
    return xywh(left, top, max(0.0, right - left), max(0.0, bottom - top), corner_radius=corner_radius,
                corner_shape=corner_shape)


def inset(width: float, height: float, distance: float | Sequence[float] = 0.0, *, corner_radius: CornerRadius = 0.0,
          corner_shape: CornerShapes = "round") -> Path:
    """A box ``width`` by ``height`` stood in from its sides; its corners are as :func:`xywh`'s.

    ``distance`` is one for every side, or two to four clockwise from the
    top. Distances that meet inside the box are scaled down until they touch.
    """
    return xywh(*_stood_in(width, height, distance), corner_radius=corner_radius, corner_shape=corner_shape)


def polygon(points: Iterable[Point], *, corner_radius: float = 0.0, corner_shape: CornerShape = "round") -> Path:
    """The closed polygon through ``points``, each corner cut to one radius and one shape.

    A radius too large for a side is scaled down at every corner alike.
    """
    points = _points(points)
    corner_radius = endless("corner_radius", corner_radius)
    if corner_radius <= 0.0:
        return Path.polygon(points)
    corners = [point for index, point in enumerate(points) if point != points[index - 1]]
    if len(corners) < 3:
        return Path.polygon(points)
    cuts = []
    for index, (x, y) in enumerate(corners):
        # A circle of the radius touches both sides this far from the corner.
        turn = _turn(corners[index - 1], (x, y), corners[(index + 1) % len(corners)])
        reach = corner_radius * math.tan(min(turn, math.pi - 1e-6) / 2)
        cuts.append((reach, reach))
    return _cornered(corners, cuts, [_curvature(corner_shape)] * len(corners))


# The shapes CSS has no word for.


def curve(points: Iterable[Point], *, tension: float = 0.0, closed: bool = False) -> Path:
    """The smooth curve through every one of ``points``, in order, and back to the first when ``closed``.

    ``tension`` pulls it straight: at 0 it bends freely, at 1 it is
    straight lines from point to point, and below 0 it swings wider. From
    0 to 1 it makes no loop between two points, however unevenly they lie.
    """
    numbers(tension=tension)
    made = Path()
    # A point said twice over is one point.
    knots: list[Point] = []
    for x, y in _points(points):
        if not knots or (x, y) != knots[-1]:
            knots.append((x, y))
    if closed and len(knots) > 1 and knots[0] == knots[-1]:
        knots.pop()
    if not knots:
        return made
    made.move_to(*knots[0])
    loose = 1.0 - tension
    run = knots + knots[:1] if closed and len(knots) > 1 else knots
    if loose == 0.0 or len(knots) == 2:
        for x, y in run[1:]:
            made.line_to(x, y)
    elif len(run) > 1:
        handles = _through(run, loose, closed)
        for (_, leaves), (enters, _), end in zip(handles, handles[1:], run[1:]):
            made.curve_to(*leaves, *enters, *end)
    if closed:
        made.close()
    return made


def regular_polygon(sides: int = 6, *, corner_radius: float = 0.0, corner_shape: CornerShape = "round",
                    start: float | str = UP, radius: float = 1.0, x: float = 0.0, y: float = 0.0) -> Path:
    """A polygon of equal sides whose corners lie on a circle, the first of them at the angle ``start``."""
    sides, start = read_count("sides", sides, least=3), read_angle("start", start)
    numbers(radius=radius, x=x, y=y)
    return polygon(_around(sides, (radius,), start, x, y), corner_radius=corner_radius, corner_shape=corner_shape)


def star(points: int = 5, *, inner: float = 0.5, waist: float = 0.0, corner_radius: float = 0.0,
         corner_shape: CornerShape = "round", start: float | str = UP, radius: float = 1.0, x: float = 0.0,
         y: float = 0.0) -> Path:
    """A star whose points lie on a circle and whose inner corners lie at ``inner`` of its radius.

    ``waist`` bows every side toward the centre by that share of the
    radius, or away from it when negative. A star with a waist keeps its
    corners sharp.
    """
    points, start = read_count("points", points, least=2), read_angle("start", start)
    numbers(inner=inner, waist=waist, radius=radius, x=x, y=y)
    corners = _around(points * 2, (radius, radius * inner), start, x, y)
    if waist == 0.0:
        return polygon(corners, corner_radius=corner_radius, corner_shape=corner_shape)
    if corner_radius > 0.0:
        raise ValueError("a star takes a corner_radius or a waist, not both")
    made = Path()
    made.move_to(*corners[0])
    for index, (from_x, from_y) in enumerate(corners):
        to_x, to_y = corners[(index + 1) % len(corners)]
        toward = start + (index + 0.5) * math.pi / points
        # A quadratic curve passes half way between its chord and its handle.
        pull = 2.0 * waist * radius
        made.quad_to((from_x + to_x) / 2 - pull * math.cos(toward), (from_y + to_y) / 2 - pull * math.sin(toward),
                     to_x, to_y)
    made.close()
    return made


def superellipse(curvature: float = 2.0, *, radius: float = 1.0, x: float = 0.0, y: float = 0.0) -> Path:
    """The curve CSS's ``superellipse()`` names, about ``(x, y)`` and ``radius`` from there to each side.

    ``curvature`` is CSS's number: 1 is the circle, 2 the squircle, ``inf``
    the square, 0 a diamond, and below 0 its sides are hollow. The curve
    is ``|x|**n + |y|**n = 1`` where ``n`` is two to the ``curvature``, so
    an exponent ``n`` is written ``math.log2(n)``.
    """
    numbers(radius=radius, x=x, y=y)
    return xywh(x - radius, y - radius, 2 * radius, 2 * radius, corner_radius=math.inf,
                corner_shape=endless("curvature", curvature))


def sector(*, start: float | str = 0.0, stop: float | str = math.tau, inner: float = 0.0, radius: float = 1.0,
           x: float = 0.0, y: float = 0.0) -> Path:
    """The part of a ring from the angle ``start`` to ``stop``, the ring's hole ``inner`` of its radius.

    With no ``inner`` it is a slice of a disc, over a full turn it is the
    whole ring, and with an ``inner`` of 1 it is the arc alone, which is
    open unless it is a whole circle. A ``stop`` before ``start`` runs
    anticlockwise, and never is there more than one turn.
    """
    start, stop = read_angle("start", start), read_angle("stop", stop)
    numbers(radius=radius, x=x, y=y)
    if not 0.0 <= inner <= 1.0:
        raise ValueError(f"'inner' is a share of the radius from 0 to 1, not {inner!r}")
    sweep = max(-math.tau, min(math.tau, stop - start))
    whole = abs(sweep) >= math.tau - 1e-9
    stop = start + sweep
    made = Path()
    made.move_to(*_on(start, radius, x, y))
    _arc(made, start, stop, radius, x, y)
    if inner == 1.0:
        if whole:
            made.close()
        return made
    if whole:
        made.close()
        if inner > 0.0:
            made.move_to(*_on(stop, radius * inner, x, y))
            _arc(made, stop, start, radius * inner, x, y)
            made.close()
        return made
    made.line_to(*_on(stop, radius * inner, x, y))
    if inner > 0.0:
        _arc(made, stop, start, radius * inner, x, y)
    made.close()
    return made


def blob(seed: int | str = 0, *, lobes: int = 8, amplitude: float = 0.2, radius: float = 1.0, x: float = 0.0,
         y: float = 0.0) -> Path:
    """A smooth closed shape that is the same for the same ``seed``, a whole number or a word.

    It runs through ``lobes`` points at equal angles, each drawn in from
    the circle by a random share of the radius up to ``amplitude``.
    """
    lobes = read_count("lobes", lobes, least=3)
    numbers(amplitude=amplitude, radius=radius, x=x, y=y)
    chance = random.Random(read_seed(seed))
    points = _around(lobes, [radius * (1.0 - amplitude * chance.random()) for _ in range(lobes)], UP, x, y)
    made = Path()
    made.move_to(*points[0])
    for index in range(lobes):
        before, here, there, after = (points[(index + step) % lobes] for step in (-1, 0, 1, 2))
        # At each point the curve runs parallel to the line between its neighbours.
        made.curve_to(here[0] + (there[0] - before[0]) / 6, here[1] + (there[1] - before[1]) / 6,
                      there[0] - (after[0] - here[0]) / 6, there[1] - (after[1] - here[1]) / 6, *there)
    made.close()
    return made


def arrow(x0: float = 0.0, y0: float = 0.0, x1: float = 1.0, y1: float = 0.0, *, width: float | None = None,
          head_width: float | None = None, head_length: float | None = None) -> Path:
    """An arrow from ``(x0, y0)`` whose tip is at ``(x1, y1)``, as a closed shape to fill.

    ``width`` is its shaft's, a fifth of the arrow's length when left out;
    the head is then three times as wide and twice as long as the shaft is
    wide, and never longer than the arrow.
    """
    numbers(x0=x0, y0=y0, x1=x1, y1=y1)
    length = math.hypot(x1 - x0, y1 - y0)
    if length == 0.0:
        return Path()
    shaft = (length / 5 if width is None else width) / 2
    head = shaft * 3 if head_width is None else head_width / 2
    point = shaft * 4 if head_length is None else head_length
    numbers(width=shaft, head_width=head, head_length=point)
    neck = length - min(length, point)
    across, down = (x1 - x0) / length, (y1 - y0) / length
    return Path.polygon([(x0 + along * across - aside * down, y0 + along * down + aside * across)
                         for along, aside in ((0.0, -shaft), (neck, -shaft), (neck, -head), (length, 0.0),
                                              (neck, head), (neck, shaft), (0.0, shaft))])


def spiral(turns: float = 3.0, *, inner: float = 0.0, growth: float = 1.0, start: float | str = UP, radius: float = 1.0,
           x: float = 0.0, y: float = 0.0) -> Path:
    """An open spiral from ``inner`` of the radius out to all of it, begun at the angle ``start``.

    ``growth`` is how many times wider the gap outside each turn is than
    the one inside it: 1 keeps them even, as a record's groove is, and
    more opens as a shell does. Negative ``turns`` run anticlockwise.
    """
    start = read_angle("start", start)
    numbers(turns=turns, inner=inner, growth=growth, radius=radius, x=x, y=y)
    if growth <= 0.0:
        raise ValueError(f"'growth' is a number above 0, not {growth!r}")
    around, rate = abs(turns), math.log(growth)

    def reached(turn: float) -> Point:
        """The radius after ``turn`` turns, and how fast it widens there for each turn."""
        if abs(rate * around) < 1e-9:
            return radius * (inner + (1.0 - inner) * turn / around), radius * (1.0 - inner) / around
        scale = radius * (1.0 - inner) / math.expm1(rate * around)
        return radius * inner + scale * math.expm1(rate * turn), scale * rate * math.exp(rate * turn)

    if around == 0.0:
        return Path()
    way = math.copysign(1.0, turns)

    def at(turn: float) -> tuple[float, float, float, float]:
        reach, widening = reached(turn)
        angle = start + way * math.tau * turn
        cosine, sine, swing = math.cos(angle), math.sin(angle), way * math.tau * reach
        return x + reach * cosine, y + reach * sine, widening * cosine - swing * sine, widening * sine + swing * cosine

    return _followed(at, around, math.ceil(around * PIECES))


def parametric(at: Callable[[float], Point], *, start: float = 0.0, stop: float = math.tau,
               samples: int = 720) -> Path:
    """The line traced by ``at``, which answers the point ``(x, y)`` for a number that goes from ``start`` to ``stop``.

    It is drawn straight between ``samples`` points at equal steps and the
    one it starts from, and is closed when it ends where it began.
    """
    numbers(start=start, stop=stop)
    samples = read_count("samples", samples, least=1)
    points = _points(at(start + (stop - start) * index / samples) for index in range(samples + 1))
    closed = samples > 2 and _meets(points)
    return Path.polygon(points[:-1] if closed else points, closed)


def lissajous(frequency_x: int = 3, frequency_y: int = 2, *, phase: float | str = 0.0, radius: float = 1.0,
              x: float = 0.0, y: float = 0.0) -> Path:
    """The closed figure of a point that swings ``frequency_x`` times across while it swings ``frequency_y`` times down.

    ``phase`` is the angle by which the swing across is ahead. The figure
    is drawn once over, and reaches the ``radius`` each way.
    """
    frequency_x = read_count("frequency_x", frequency_x, least=1)
    frequency_y = read_count("frequency_y", frequency_y, least=1)
    phase = read_angle("phase", phase)
    numbers(radius=radius, x=x, y=y)
    shared = math.gcd(frequency_x, frequency_y)
    across, down = frequency_x // shared, frequency_y // shared

    def at(turned: float) -> tuple[float, float, float, float]:
        return (x + radius * math.sin(across * turned + phase), y + radius * math.sin(down * turned),
                radius * across * math.cos(across * turned + phase), radius * down * math.cos(down * turned))

    return _followed(at, math.tau, max(across, down) * PIECES, closed=True)


def harmonograph(frequency_x: float = 3.0, frequency_y: float = 2.0, *, phase: float | str = 0.0,
                 damping: float = 0.05, precession: float = 0.0, turns: float = 6.0, radius: float = 1.0,
                 x: float = 0.0, y: float = 0.0) -> Path:
    """The open line of two pendulums that die away, one swinging across and one down, over a table that turns.

    At an angle ``t`` that goes round ``turns`` times it is the point of
    :func:`lissajous`, whose frequencies need not be whole here, times
    ``exp(-damping * t)`` and turned by ``precession * t`` about the
    middle.
    """
    phase = read_angle("phase", phase)
    numbers(frequency_x=frequency_x, frequency_y=frequency_y, damping=damping, precession=precession, turns=turns,
            radius=radius, x=x, y=y)
    if turns < 0.0:
        raise ValueError(f"'turns' is a number of 0 or more, not {turns!r}")

    def at(turned: float) -> tuple[float, float, float, float]:
        table = cmath.rect(radius * math.exp(-damping * turned), precession * turned)
        swing = complex(math.sin(frequency_x * turned + phase), math.sin(frequency_y * turned))
        moves = complex(frequency_x * math.cos(frequency_x * turned + phase),
                        frequency_y * math.cos(frequency_y * turned))
        point, pace = table * swing, table * (moves + complex(-damping, precession) * swing)
        return x + point.real, y + point.imag, pace.real, pace.imag

    fastest = max(abs(frequency_x), abs(frequency_y)) + abs(precession) + abs(damping)
    return _followed(at, math.tau * turns, math.ceil(turns * fastest * PIECES))


def rose(frequency: float = 5, *, start: float | str = UP, radius: float = 1.0, x: float = 0.0, y: float = 0.0) -> Path:
    """The closed rose whose reach is ``cos(frequency * angle)``, the tip of a petal at the angle ``start``.

    An odd ``frequency`` has as many petals and an even one twice as many;
    a fraction, such as ``5 / 3``, goes round more than once and its petals
    overlap. It is drawn once over, never back along itself.
    """
    start = read_angle("start", start)
    numbers(radius=radius, x=x, y=y)
    ratio = _ratio("frequency", frequency)
    # Where both parts are odd the second half of the way retraces the first.
    turns = ratio.denominator / (2 if ratio.numerator % 2 and ratio.denominator % 2 else 1)
    frequency = float(ratio)

    def at(turned: float) -> tuple[float, float, float, float]:
        reach, widening = radius * math.cos(frequency * turned), -radius * frequency * math.sin(frequency * turned)
        cosine, sine = math.cos(start + turned), math.sin(start + turned)
        return x + reach * cosine, y + reach * sine, widening * cosine - reach * sine, widening * sine + reach * cosine

    return _followed(at, math.tau * turns, math.ceil(turns * (frequency + 1.0) * PIECES), closed=True)


def trochoid(fixed: float = 5.0, rolling: float = 3.0, pen: float | None = None, *, inside: bool = False,
             start: float | str = UP, radius: float = 1.0, x: float = 0.0, y: float = 0.0) -> Path:
    """The closed line of a pen on a circle that rolls round a ``fixed`` one, as a spirograph draws it.

    ``fixed`` and ``rolling`` are the two circles' radii, and ``pen`` is how
    far the pen is from the rolling one's middle: on its rim, which draws
    cusps, until given. The circle rolls round the outside or, with
    ``inside``, round the inside. Only the proportions of the three
    matter: the pen's furthest reach is the ``radius``. It rolls from the
    angle ``start`` until the line closes.
    """
    start = read_angle("start", start)
    pen = rolling if pen is None else pen
    numbers(fixed=fixed, rolling=rolling, pen=pen, radius=radius, x=x, y=y)
    if min(fixed, rolling) <= 0.0 or pen < 0.0:
        raise ValueError(f"the circles of a trochoid have a radius above 0 and its pen stands 0 or more from the "
                         f"middle, not {(fixed, rolling, pen)!r}")
    if inside and rolling >= fixed:
        raise ValueError(f"a circle rolls inside one larger than it, not {rolling!r} inside {fixed!r}")
    ratio = _ratio("fixed over rolling", fixed / rolling)
    way = -1.0 if inside else 1.0
    middle = fixed + way * rolling
    spin = way * middle / rolling
    scale = radius / (middle + pen)
    middle, arm = middle * scale, -way * pen * scale

    def at(turned: float) -> tuple[float, float, float, float]:
        carried, spun = cmath.rect(middle, start + turned), cmath.rect(arm, start + spin * turned)
        point, pace = carried + spun, 1j * (carried + spin * spun)
        return x + point.real, y + point.imag, pace.real, pace.imag

    # The pen comes nearest the fixed circle once for each part of the
    # ratio's numerator, and a piece ends there so that a cusp stays sharp.
    turns, nearest = ratio.denominator, ratio.numerator
    pieces = nearest * math.ceil(turns * max(1.0, abs(spin)) * PIECES / nearest)
    return _followed(at, math.tau * turns, pieces, closed=True)


def ticks(count: int = 12, *, inner: float = 0.9, start: float | str = UP, stop: float | str | None = None,
          radius: float = 1.0, x: float = 0.0, y: float = 0.0) -> Path:
    """``count`` lines to stroke, at equal angles, each from ``inner`` of the radius out to all of it.

    They go once round from ``start`` until a ``stop`` is given; between
    two angles the first and the last line stand on them.
    """
    count, start = read_count("count", count), read_angle("start", start)
    numbers(inner=inner, radius=radius, x=x, y=y)
    sweep = math.tau if stop is None else read_angle("stop", stop) - start
    gaps = count if abs(sweep) >= math.tau - 1e-9 else count - 1
    made = Path()
    for index in range(count):
        angle = start + sweep * index / max(1, gaps)
        made.move_to(*_on(angle, radius * inner, x, y))
        made.line_to(*_on(angle, radius, x, y))
    return made


# Shapes that are functions of an element's box.


@dataclass(frozen=True)
class _Boxed:
    """A shape written for a box; equal to another that is made the same way of the same values."""

    make: Callable[..., Path]
    values: tuple

    def __call__(self, width: float, height: float) -> Path:
        return self.make(width, height, *self.values)


def contain(path: Path, *, view_box: tuple[float, float, float, float] | None = None) -> Callable[[float, float], Path]:
    """``path`` as an element's ``shape`` that keeps its proportions, centred in the box as large as fits it.

    What is fitted is the path's own bounds, or the ``view_box`` given as
    SVG gives it, ``(x, y, width, height)``.
    """
    return _Boxed(_contained, (path, view_box))


def _contained(width: float, height: float, path: Path, view_box: tuple[float, float, float, float] | None) -> Path:
    if view_box is None:
        left, top, right, bottom = path.bounds()
        view_box = left, top, right - left, bottom - top
    return _fitted(path, view_box, (0.0, 0.0, width, height), "contain")


def inscribed(path: Path, *, distance: float | Sequence[float] = 0.0,
              object_fit: Literal["contain", "cover", "fill"] = "contain") -> Callable[[float, float], Path]:
    """``path`` as an element's ``shape`` laid by the circle it is written about, not by its own bounds.

    The circle of radius 1 about the origin is centred in the box and
    touches its nearer sides, whichever part of it the path draws, so a
    star or an arc keeps its place on it. ``object_fit`` is CSS's:
    ``"cover"`` has the circle reach the further sides, and ``"fill"``
    stretches it to touch all four. ``distance`` stands it in from the
    sides as :func:`inset` does.
    """
    if object_fit not in ("contain", "cover", "fill"):
        raise ValueError(f"'object_fit' takes contain, cover or fill, not {object_fit!r}")
    sides = _four("distance", distance)
    for side in sides:
        numbers(distance=side)
    return _Boxed(_inscribed, (path, sides, object_fit))


def _inscribed(width: float, height: float, path: Path, distance: Sequence[float], object_fit: str) -> Path:
    return _fitted(path, (-1.0, -1.0, 2.0, 2.0), _stood_in(width, height, distance), object_fit)


def parallelogram(lean: float | str = "20deg") -> Callable[[float, float], Path]:
    """An element's ``shape`` whose sides lean by an angle, its corners on the box's top and bottom edges.

    ``lean`` is measured clockwise from upright, so the top edge is shifted
    to the right, or to the left when negative. The angle is the same in
    every box, but for one too narrow for it, where the sides reach from
    corner to corner.
    """
    lean = read_angle("lean", lean)
    if not abs(lean) < math.pi / 2:
        raise ValueError(f"'lean' is less than a quarter turn either way, not {lean!r} radians")
    return _Boxed(_leaning, (lean,))


def _leaning(width: float, height: float, lean: float) -> Path:
    numbers(width=width, height=height)
    shift = min(width, height * math.tan(abs(lean)))
    if lean < 0.0:
        return Path.polygon([(0, 0), (width - shift, 0), (width, height), (shift, height)])
    return Path.polygon([(shift, 0), (width, 0), (width - shift, height), (0, height)])


def _fitted(path: Path, view_box: tuple[float, float, float, float], room: tuple[float, float, float, float],
            object_fit: str) -> Path:
    """``path`` moved and scaled as ``view_box`` is to lie centred in ``room``, both ``(x, y, width, height)``."""
    left, top, across, down = view_box
    scales = [side / extent if extent > 0.0 else None for side, extent in ((room[2], across), (room[3], down))]
    if object_fit != "fill":
        known = [scale for scale in scales if scale is not None]
        scales = [(max if object_fit == "cover" else min)(known) if known else 1.0] * 2
    wide, tall = (1.0 if scale is None else scale for scale in scales)
    return path.transformed([wide, 0.0, 0.0, tall, room[0] + (room[2] - across * wide) / 2 - left * wide,
                             room[1] + (room[3] - down * tall) / 2 - top * tall])


# A shape over a shape.


@overload
def rounded(shape: Path, distance: float) -> Path: ...
@overload
def rounded(shape: Callable[[float, float], Path], distance: float) -> Callable[[float, float], Path]: ...
def rounded(shape, distance):
    """``shape`` with every corner bent, from ``distance`` before it along the outline to as far after it.

    The same length is cut from both sides of a corner whatever its angle,
    and never more than half of either, so a sharp tip keeps its reach
    where a radius would cut it far down. Curved sides are cut as straight
    ones are; where two run smoothly into each other there is no corner,
    and the ends of an open line stay.

    A path answers a path, its ``distance`` in the path's own units. A
    function of a box, such as :func:`inset` or what :func:`inscribed`
    answers, gives another, whose ``distance`` is in the element's units
    however large the box is.
    """
    numbers(distance=distance)
    if isinstance(shape, Path):
        return _rounded(shape, distance)
    if not callable(shape):
        raise TypeError(f"'shape' takes a path or a function of a box's width and height, not {shape!r}")
    return _Boxed(_rounded_in, (shape, distance))


def _rounded_in(width: float, height: float, shape: Callable[[float, float], Path], distance: float) -> Path:
    return _rounded(shape(width, height), distance)


def _rounded(path: Path, distance: float) -> Path:
    if distance <= 0.0:
        return path
    made = Path()
    for subpath in path.subpaths():
        _round_corners(made, _sides(subpath), subpath.is_closed(), distance)
    return made


#: One side of an outline as a cubic curve: its two ends and the handles between them.
Side: TypeAlias = tuple[Point, Point, Point, Point]


def _sides(subpath: Path) -> list[Side]:
    """The sides of one subpath, those of no length left out."""
    sides, here, begins = [], (0.0, 0.0), (0.0, 0.0)
    for command, values in subpath.segments():
        points = list(zip(values[::2], values[1::2]))
        if command == "M":
            here = begins = points[0]
            continue
        end = points[-1] if points else begins
        if command == "Q":
            handles = _toward(here, points[0], 2.0, 3.0), _toward(end, points[0], 2.0, 3.0)
        elif command == "C":
            handles = points[0], points[1]
        else:
            handles = _toward(here, end, 1.0, 3.0), _toward(here, end, 2.0, 3.0)
        if any(math.dist(here, point) > 0.0 for point in (*handles, end)):
            sides.append((here, *handles, end))
        here = end
    if len(sides) > 1 and subpath.is_closed():
        # What closing adds where the last side all but reached the start is no side.
        whole = sum(math.dist(side[0], side[3]) for side in sides)
        if max(math.dist(sides[-1][0], point) for point in sides[-1][1:]) <= whole * 1e-9:
            sides.pop()
    return sides


def _round_corners(made: Path, sides: Sequence[Side], closed: bool, distance: float) -> None:
    """Adds one subpath through ``sides`` to ``made``, bent where two of them meet at an angle."""
    if not sides:
        return
    count = len(sides)
    turns = [(closed or index > 0) and _turned(sides[index - 1], sides[index]) for index in range(count)]
    # The share of each side's parameter its corners leave it.
    kept = []
    for index, side in enumerate(sides):
        first, last = turns[index], turns[(index + 1) % count]
        lengths = _measured(side) if first or last else [0.0]
        reach = min(distance, lengths[-1] / 2)
        kept.append((_share(lengths, reach) if first else 0.0, _share(lengths, lengths[-1] - reach) if last else 1.0))
    cut = [_between(side, *shares) for side, shares in zip(sides, kept)]
    made.move_to(*cut[0][0])
    for index, (whole, side) in enumerate(zip(sides, cut)):
        if not _straight(whole):
            made.curve_to(*side[1], *side[2], *side[3])
        elif math.dist(side[0], side[3]) > 0.0:
            made.line_to(*side[3])
        after = (index + 1) % count
        if turns[after]:
            enters, corner, leaves = side[3], whole[3], cut[after][0]
            in_x, in_y = _heading(whole, kept[index][1])
            out_x, out_y = _heading(sides[after], kept[after][0])
            # Two thirds of the way to the corner, each way along its own side, makes the
            # quadratic curve about the corner where the sides are straight.
            near, far = math.dist(enters, corner) * 2 / 3, math.dist(leaves, corner) * 2 / 3
            made.curve_to(enters[0] + in_x * near, enters[1] + in_y * near,
                          leaves[0] - out_x * far, leaves[1] - out_y * far, *leaves)
    if closed:
        made.close()


def _heading(side: Side, share: float) -> Point:
    """The way a side runs at a share of its parameter, as a step of length 1."""
    if 0.0 < share < 1.0:
        weights = (1.0 - share) ** 2, 2 * share * (1.0 - share), share * share
        steps = [(end[0] - start[0], end[1] - start[1]) for start, end in zip(side, side[1:])]
    else:
        # A handle that lies on the end says nothing, and the next one along does.
        here = side[int(share) * 3]
        weights = (1.0,)
        steps = [next(((end[0] - start[0], end[1] - start[1]) for start, end in (
            ((other, here) for other in side[2::-1]) if share else ((here, other) for other in side[1:]))
            if start != end), (1.0, 0.0))]
    across, down = (sum(weight * step[axis] for weight, step in zip(weights, steps)) for axis in (0, 1))
    length = math.hypot(across, down) or 1.0
    return across / length, down / length


def _turned(before: Side, after: Side) -> bool:
    """Whether the outline turns a corner between two sides, more than what rounding numbers off loses."""
    (in_x, in_y), (out_x, out_y) = _heading(before, 1.0), _heading(after, 0.0)
    return abs(math.atan2(in_x * out_y - in_y * out_x, in_x * out_x + in_y * out_y)) > 1e-3


def _straight(side: Side) -> bool:
    """Whether a side is a straight line, its handles on it."""
    (x, y), *handles, end = side
    across, down = end[0] - x, end[1] - y
    whole = across * across + down * down
    return all(abs((to_x - x) * down - (to_y - y) * across) <= 1e-9 * whole
               and -1e-9 * whole <= (to_x - x) * across + (to_y - y) * down <= (1.0 + 1e-9) * whole
               for to_x, to_y in handles)


def _between(side: Side, begins: float, ends: float) -> Side:
    """The part of a side from one share of its parameter to another."""
    def split(side: Side, share: float) -> tuple[Side, Side]:
        rows = [list(side)]
        while len(rows[-1]) > 1:
            rows.append([_toward(start, end, share, 1.0) for start, end in zip(rows[-1], rows[-1][1:])])
        return tuple(row[0] for row in rows), tuple(row[-1] for row in reversed(rows))

    if ends < 1.0:
        side = split(side, ends)[0]
    if begins > 0.0:
        side = split(side, min(1.0, begins / ends) if ends > 0.0 else 0.0)[1]
    return side


def _measured(side: Side, steps: int = 32) -> list[float]:
    """How far along a side each of ``steps`` equal steps of its parameter is, from 0 to all of it."""
    if _straight(side):
        steps = 1
    lengths, last = [0.0], side[0]
    for index in range(1, steps + 1):
        share = index / steps
        rest = 1.0 - share
        weights = rest ** 3, 3 * rest * rest * share, 3 * rest * share * share, share ** 3
        here = tuple(sum(weight * point[axis] for weight, point in zip(weights, side)) for axis in (0, 1))
        lengths.append(lengths[-1] + math.dist(last, here))
        last = here
    return lengths


def _share(lengths: Sequence[float], length: float) -> float:
    """The share of a side's parameter at which it has run ``length``."""
    for index, (before, after) in enumerate(zip(lengths, lengths[1:])):
        if length <= after:
            return (index + ((length - before) / (after - before) if after > before else 0.0)) / (len(lengths) - 1)
    return 1.0


# What the shapes are made with.


def _points(points: Iterable[Point]) -> list[Point]:
    """The points as they are given, each two finite numbers."""
    points = [(x, y) for x, y in points]
    for x, y in points:
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError(f"'points' takes finite numbers, not {(x, y)!r}")
    return points


def _followed(at: Moving, stop: float, pieces: int, *, closed: bool = False) -> Path:
    """The line of a moving point from 0 to ``stop``, as ``pieces`` cubic curves that leave and enter at its pace."""
    if pieces > MOST:
        raise ValueError(f"a line is drawn in no more than {MOST} pieces, and this one takes {pieces}")
    pieces = max(1, pieces)
    third = stop / pieces / 3
    begins = here = at(0.0)
    made = Path()
    made.move_to(here[0], here[1])
    for index in range(1, pieces + 1):
        there = at(stop * index / pieces)
        if closed and index == pieces:
            # The end is the start itself, not a place beside it.
            there = (*begins[:2], *there[2:])
        made.curve_to(here[0] + here[2] * third, here[1] + here[3] * third, there[0] - there[2] * third,
                      there[1] - there[3] * third, there[0], there[1])
        here = there
    if closed:
        made.close()
    return made


def _ratio(name: str, value: float) -> Fraction:
    """A number above 0 as the fraction of whole numbers it was written as, which says when a figure closes."""
    numbers(**{name: value})
    ratio = Fraction(float(value)).limit_denominator(1000)
    if ratio <= 0 or abs(float(ratio) - value) > 1e-9 * value:
        raise ValueError(f"'{name}' is a whole number above 0 or a fraction of two up to 1000, not {value!r}")
    return ratio


def _meets(points: Sequence[Point]) -> bool:
    """Whether a run of points ends where it began, give or take what working them out loses."""
    reach = max(max(abs(x), abs(y)) for x, y in points)
    return math.dist(points[0], points[-1]) <= reach * 1e-9


def _four(name: str, value: Value | Sequence[Value]) -> tuple[Value, Value, Value, Value]:
    """One value for all four sides or corners, or two to four of them read clockwise as CSS reads them."""
    if not isinstance(value, (tuple, list)):
        return value, value, value, value
    if not 2 <= len(value) <= 4:
        raise ValueError(f"'{name}' is one value or two to four of them, not {len(value)}")
    return tuple(value[index if index < len(value) else index - 2] for index in range(4))


def _radius(value: float | str, side: float) -> float:
    """A corner's radius along a side, in units."""
    if not isinstance(value, str):
        return endless("corner_radius", value)
    text = value.strip()
    if text.startswith("min(") and text.endswith(")"):
        return min(_radius(part, side) for part in text[4:-1].split(","))
    amount, share = read_distance("corner_radius", text, relative=False)
    return amount * side if share else amount


def _stood_in(width: float, height: float, distance: float | Sequence[float]) -> tuple[float, float, float, float]:
    """A box stood in from its sides, as ``(x, y, width, height)``; distances that meet inside it only touch."""
    numbers(width=width, height=height)
    top, right, bottom, left = _four("distance", distance)
    for side in (top, right, bottom, left):
        numbers(distance=side)
    if left + right > width:
        left, right = left * width / (left + right), right * width / (left + right)
    if top + bottom > height:
        top, bottom = top * height / (top + bottom), bottom * height / (top + bottom)
    return left, top, width - left - right, height - top - bottom


def _on(angle: float, radius: float, x: float, y: float) -> Point:
    return x + radius * math.cos(angle), y + radius * math.sin(angle)


def _around(count: int, radii: Sequence[float], start: float, x: float, y: float) -> list[Point]:
    """``count`` points at equal angles about a centre, taking the radii in turn."""
    return [_on(start + math.tau * index / count, radii[index % len(radii)], x, y) for index in range(count)]


def _through(run: Sequence[Point], loose: float, closed: bool) -> list[tuple[Point, Point]]:
    """The two handles at each point of a curve through ``run``, the one it enters by and the one it leaves by.

    The curve is the Catmull-Rom one whose pace is the root of the
    distance between its points, so a point near one neighbour and far
    from the other bends it no further than the near one allows. At an
    open end it runs toward the neighbour by a sixth of the way, as a
    curve does whose end is said twice.
    """
    spans = [math.dist(start, end) for start, end in zip(run, run[1:])]
    handles = []
    for index, (x, y) in enumerate(run):
        # A closed run ends with its first point, whose neighbours are the second and the last but one.
        before = index - 1 if index or not closed else len(spans) - 1
        after = index if index < len(spans) or not closed else 0
        if before < 0 or after >= len(spans):
            near = run[1] if before < 0 else run[-2]
            handle = (x + (near[0] - x) * loose / 6, y + (near[1] - y) * loose / 6)
            handles.append((handle, handle))
            continue
        (from_x, from_y), (to_x, to_y) = run[before], run[after + 1]
        came, goes = spans[before], spans[after]
        slow, fast = math.sqrt(came), math.sqrt(goes)
        across = (came * (to_x - x) + goes * (x - from_x)) / (slow + fast) * loose / 3
        down = (came * (to_y - y) + goes * (y - from_y)) / (slow + fast) * loose / 3
        handles.append(((x - across / fast, y - down / fast), (x + across / slow, y + down / slow)))
    return handles


def _handle(turn: float) -> float:
    """How far along its two sides a curve's handles lie for it to be the arc that turns by ``turn``."""
    half = math.tan(turn / 4)
    return 2 / 3 * (1.0 - half * half)


def _arc(made: Path, start: float, stop: float, radius: float, x: float, y: float) -> None:
    """Goes on round a circle from ``start``, where the path is, to ``stop``."""
    pieces = max(1, math.ceil(abs(stop - start) / (math.pi / 2) - 1e-9))
    step = (stop - start) / pieces
    handle = 4 / 3 * math.tan(step / 4) * radius
    for index in range(pieces):
        before, after = start + index * step, start + (index + 1) * step
        from_x, from_y = _on(before, radius, x, y)
        to_x, to_y = _on(after, radius, x, y)
        made.curve_to(from_x - handle * math.sin(before), from_y + handle * math.cos(before),
                      to_x + handle * math.sin(after), to_y - handle * math.cos(after), to_x, to_y)


def corner_shapes(name: str, value: CornerShapes) -> CornerShape | tuple[CornerShape, ...]:
    """The shape of a rectangle's corners as given: one for all of them, or two to four clockwise from the top left."""
    parts = value.split() if isinstance(value, str) else value if isinstance(value, (tuple, list)) else (value,)
    if not 1 <= len(parts) <= 4:
        raise ValueError(f"'{name}' takes a shape for every corner, or two to four of them, not {value!r}")
    for part in parts:
        if isinstance(part, str) and part not in CURVATURE:
            raise ValueError(f"'{name}' takes {', '.join(CURVATURE)} or a number, not {value!r}")
    if len(parts) == 1:
        return parts[0]
    return tuple(part if isinstance(part, str) else _curvature(part) for part in parts)


def _curvature(shape: CornerShape) -> float:
    """The number a corner's shape is to CSS's ``superellipse()``."""
    if isinstance(shape, str):
        if shape not in CURVATURE:
            raise ValueError(f"'corner_shape' takes {', '.join(CURVATURE)} or a number, not {shape!r}")
        return CURVATURE[shape]
    return endless("corner_shape", shape)


def _turn(before: Point, corner: Point, after: Point) -> float:
    """How far a line through three points turns at the middle one, from none to half a turn."""
    in_x, in_y = corner[0] - before[0], corner[1] - before[1]
    out_x, out_y = after[0] - corner[0], after[1] - corner[1]
    return abs(math.atan2(in_x * out_y - in_y * out_x, in_x * out_x + in_y * out_y))


def _apart(radii: Sequence[Point], curvatures: Sequence[float], width: float, height: float,
           cuts: Sequence[Point]) -> list[Point]:
    """The cuts of a rectangle, scaled down where two across it from each other would meet inside it.

    Only corners cut hollow reach far enough in to meet, and two whose
    radii add up to no more than one of the sides stand clear.
    """
    fits = 1.0
    for one, other in ((0, 2), (1, 3)):
        if min(curvatures[one], curvatures[other]) < 0.0:
            across, down = radii[one][0] + radii[other][0], radii[one][1] + radii[other][1]
            if across > 0.0 and down > 0.0:
                fits = min(fits, max(width / across, height / down))
    return [(before * fits, after * fits) for before, after in cuts]


def _cornered(corners: Sequence[Point], cuts: Sequence[Point], curvatures: Sequence[float]) -> Path:
    """The closed path through ``corners``, each cut as far along the sides before and after it as ``cuts`` say.

    Where the cuts of one side are longer than it, every cut is scaled
    down by what that side asks.
    """
    count = len(corners)
    sides = [math.dist(corner, corners[(index + 1) % count]) for index, corner in enumerate(corners)]
    # A cut longer than the whole outline asks no more than one that long.
    most = sum(sides)
    cuts = [(min(before, most), min(after, most)) if before > 0.0 and after > 0.0 else (0.0, 0.0)
            for before, after in cuts]
    wanted = [cuts[index][1] + cuts[(index + 1) % count][0] for index in range(count)]
    fits = min([1.0, *(side / want for side, want in zip(sides, wanted) if want > 0.0)])
    made, last = Path(), None
    for index, corner in enumerate(corners):
        before, after = cuts[index][0] * fits, cuts[index][1] * fits
        enters = _toward(corner, corners[index - 1], before, sides[index - 1])
        leaves = _toward(corner, corners[(index + 1) % count], after, sides[index])
        if last is None:
            made.move_to(*enters)
        elif math.dist(last, enters) > most * 1e-9:
            made.line_to(*enters)
        if before > 0.0:
            _corner(made, corners[index - 1], enters, corner, leaves, corners[(index + 1) % count], curvatures[index])
        last = leaves
    made.close()
    return made


def _toward(start: Point, end: Point, distance: float, length: float) -> Point:
    share = distance / length if length > 0.0 else 0.0
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share


def _corner(made: Path, before: Point, enters: Point, corner: Point, leaves: Point, after: Point,
            curvature: float) -> None:
    """Goes on from ``enters`` to ``leaves``, bent toward the corner, or away from it when hollow."""
    hollow = (enters[0] + leaves[0] - corner[0], enters[1] + leaves[1] - corner[1])
    toward, from_ = (corner, hollow) if curvature >= 0.0 else (hollow, corner)
    bend = abs(curvature)
    if bend >= SHARP:
        made.line_to(*toward)
        made.line_to(*leaves)
    elif bend < 1e-6:
        made.line_to(*leaves)
    elif bend == 1.0:
        handle = _handle(_turn(before, corner, after))
        made.curve_to(enters[0] + (toward[0] - enters[0]) * handle, enters[1] + (toward[1] - enters[1]) * handle,
                      leaves[0] + (toward[0] - leaves[0]) * handle, leaves[1] + (toward[1] - leaves[1]) * handle,
                      *leaves)
    else:
        across_x, across_y = leaves[0] - from_[0], leaves[1] - from_[1]
        up_x, up_y = enters[0] - from_[0], enters[1] - from_[1]
        for curve in _superellipse(bend):
            made.curve_to(*(value for across, up in curve
                            for value in (from_[0] + across * across_x + up * up_x,
                                          from_[1] + across * across_y + up * up_y)))


@lru_cache(maxsize=64)
def _superellipse(curvature: float, pieces: int = 4) -> tuple[tuple[Point, Point, Point], ...]:
    """A quarter of the curve ``x**n + y**n = 1``, where ``n`` is two to the curvature, as cubic curves.

    It runs from ``(0, 1)`` to ``(1, 0)``. The half of it before the
    diagonal is cut where its direction has turned by equal angles, and
    the half after is that half in a mirror.
    """
    power = 2.0 ** curvature
    turn = math.pi / 4 / pieces
    points = []
    for index in range(pieces + 1):
        slope = math.tan(index * turn)
        ratio = slope ** (1.0 / (power - 1.0))
        up = (1.0 + ratio ** power) ** (-1.0 / power)
        points.append((ratio * up, up, slope))
    curves = []
    for (x, y, slope), (to_x, to_y, to_slope) in zip(points, points[1:]):
        # Where the directions at the two ends meet.
        meet = (y - to_y + slope * x - to_slope * to_x) / (slope - to_slope)
        down = y - slope * (meet - x)
        # The curve's middle lies between the middle of its chord and that
        # meeting, three quarters as far along as its handles reach.
        middle_x, middle_y = (x + to_x) / 2, (y + to_y) / 2
        inside, outside = 0.0, 1.0
        for _ in range(30):
            share = (inside + outside) / 2
            if (middle_x + (meet - middle_x) * share) ** power + (middle_y + (down - middle_y) * share) ** power < 1.0:
                inside = share
            else:
                outside = share
        handle = min(1.0, inside * 4 / 3)
        curves.append(((x + (meet - x) * handle, y + (down - y) * handle),
                       (to_x + (meet - to_x) * handle, to_y + (down - to_y) * handle), (to_x, to_y)))
    starts = [(x, y) for x, y, _ in points]
    mirrored = [((second[1], second[0]), (first[1], first[0]), (start[1], start[0]))
                for start, (first, second, _) in zip(starts, curves)]
    return tuple(curves + mirrored[::-1])
