"""A port is a place on a thing with the way it faces, and a cord a line of a true length that hangs between two."""

from math import atan2, atanh, cos, hypot, sin, sinh, sqrt
from typing import NamedTuple, TypeAlias

import numpy as np

from sigil import Graphics, Path, kit, route, shapes, use_bounds
from sigil.arrange import Rectangle
from sigil.color import with_alpha
from sigil.elements import Element, box
from sigil.signals import Readable

Point: TypeAlias = tuple[float, float]
Points: TypeAlias = np.ndarray

SIZE = 2                # a port's two marks are this wide, since one of no size cannot be told from one that is not there
REACH = 10              # and the second stands this far out from the first


class Port(NamedTuple):
    """Two small marks on a thing, the second further out the way the port faces: both go with whatever the thing undergoes.

    The box round a mark is upright, as every thing's is, but its middle is
    the middle of the mark however the thing is turned, leaned or scaled.
    One that faces whoever looks at the page has no way across it, and no second mark.
    """
    heel: Readable[Rectangle]
    toe: Readable[Rectangle] | None = None

    def is_there(self) -> bool:
        return self.heel().width > 0

    def place(self) -> Point:
        return self.heel().center[:2]

    def way(self) -> Point:
        """The way it faces, as a step of 1."""
        (x, y), (ahead, down) = self.place(), self.toe().center[:2]
        far = hypot(ahead - x, down - y) or 1
        return (ahead - x) / far, (down - y) / far


def port(x: float, y: float, facing: Point | None = None) -> tuple[list[Element], Port]:
    """The marks to put in a thing, at a place of its own box, and the port they are.

    They are moved there and not laid out there, since the layout has places at whole units alone.
    """
    across, down = facing or (0, 0)
    marks = [box(position="absolute", left=0, top=0, width=SIZE, height=SIZE, pointer_events="none",
                 translate_x=x + REACH * out * across - SIZE / 2, translate_y=y + REACH * out * down - SIZE / 2)
             for out in ((0, 1) if facing else (0,))]
    return marks, Port(*map(use_bounds, marks))


def leaving(one: Port, other: Port, kind: str, stub: float = 16) -> Path:
    """A wire that leaves each port by the way that faces.

    By hand, since a wire of `sigil.route` leaves by one of four sides, and those are the page's.
    """
    (x, y), (across, down) = one.place(), one.way()
    (to_x, to_y), (to_across, to_down) = other.place(), other.way()
    if kind == "straight" or kind == "arc":
        return route.wire((x, y, 0, 0), (to_x, to_y, 0, 0), kind=kind)
    if kind == "curve":
        reach = max(stub, hypot(to_x - x, to_y - y) / 2)
        made = Path()
        made.move_to(x, y)
        made.bezier_curve_to(x + across * reach, y + down * reach, to_x + to_across * reach, to_y + to_down * reach, to_x, to_y)
        return made
    out, into = (x + across * stub, y + down * stub), (to_x + to_across * stub, to_y + to_down * stub)
    middle = (out[0] + into[0]) / 2
    return route.through([(x, y), out, (middle, out[1]), (middle, into[1]), into, (to_x, to_y)], corner_radius=10)


def hung(start: Point, end: Point, length: float, tilt: float = 0, count: int = 28) -> Points | None:
    """The places along a cord of a length that hangs between two ends, evenly far apart, or `None` where it does not reach.

    `tilt` is how far from straight down it is pulled, which is what a cord in the midst of a swing feels. A chain hangs
    as a catenary, and how wide a one is found by halving: sinh(m) / m has no inverse that can be written.
    """
    cosine, sine = cos(tilt), sin(tilt)
    turned = np.array([(x * cosine - y * sine, x * sine + y * cosine) for x, y in (start, end)])
    (x, y), (to_x, to_y) = turned if turned[0][0] <= turned[1][0] else turned[::-1]
    across, down = max(to_x - x, 0.5), to_y - y
    if hypot(across, down) >= length:
        return None
    stretch, low, high = sqrt(length * length - down * down) / across, 1e-6, 40.0
    for _ in range(48):
        middle = (low + high) / 2
        low, high = (middle, high) if sinh(middle) / middle < stretch else (low, middle)
    wide = across / (2 * low)
    lowest = x + across / 2 + wide * atanh(down / length)
    first = wide * sinh((x - lowest) / wide)
    along = lowest + wide * np.arcsinh((first + np.linspace(0, length, count)) / wide)
    depth = y - wide * (np.cosh((along - lowest) / wide) - np.cosh((x - lowest) / wide))
    if turned[0][0] > turned[1][0]:
        along, depth = along[::-1], depth[::-1]
    return np.column_stack((along * cosine + depth * sine, depth * cosine - along * sine))


def straight(start: Point, end: Point, count: int = 28) -> Points:
    return np.linspace(start, end, count)


def sag(distance: float, length: float) -> float:
    """How far under two level ends a cord hangs."""
    points = hung((0, 0), (max(distance, 0.5), 0), length, count=65)
    return 0 if points is None else float(points[:, 1].max())


class Swing:
    """How far to the side the belly of a cord is, behind its ends: a weight on a line as long as the cord is deep."""

    def __init__(self):
        self.aside = self.speed = 0.0
        self.ends: tuple[float, float] | None = None        # where the middle of the two ends was, and how fast it went

    def step(self, delta: float, middle: float, deep: float, gravity: float) -> float:
        """Moves on by a frame, and answers the tilt."""
        deep = max(deep, 12)
        if self.ends is None or delta <= 0:
            self.ends = middle, 0.0
            return atan2(self.aside, deep)
        before, went = self.ends
        goes = (middle - before) / delta
        self.speed -= goes - went
        steps = 8
        for _ in range(steps):
            self.speed -= (gravity / deep * self.aside + 3.2 * self.speed) * delta / steps
            self.aside += self.speed * delta / steps
        self.aside = min(max(self.aside, -0.6 * deep), 0.6 * deep)
        self.ends = middle, goes
        return atan2(self.aside, deep)


class Look(NamedTuple):
    """A cord's colour, that of its edge and that of its shine."""
    color: str
    edge: str
    shine: str


def shadow(pen: Graphics, points: Points, wide: float = 8.5, high: float = 15) -> None:
    """Close to the cord at its plugs, and wide, soft and far from it at the belly, where it stands furthest off the panel."""
    lift = np.sin(np.pi * np.linspace(0, 1, len(points)))[:, None] ** 0.8 * high * wide / 8.5 * np.array((0.55, 1.0))
    line = shapes.curve((points + lift + (0.8, 1.6)).tolist())
    pen.no_fill()
    pen.stroke_linecap("round")
    pen.stroke([(with_alpha("#17130c", share), width * wide / 8.5) for share, width in ((0.10, 8), (0.07, 12.5), (0.045, 17))])
    pen.path(line)


def boot(pen: Graphics, x: float, y: float, wide: float = 8.5) -> None:
    """A plug from in front: its round grip, lit from the upper left."""
    pen.no_stroke()
    size = wide / 8.5
    pen.fill(with_alpha("#17130c", 0.28))
    pen.circle(x + 2.2 * size, y + 3.6 * size, 11.2 * size)
    pen.fill("#0f0e0c")
    pen.circle(x, y, 10.6 * size)
    pen.fill("#3a3732")
    pen.circle(x - 0.7 * size, y - 0.9 * size, 9.2 * size)
    pen.fill("#24221e")
    pen.circle(x, y, 7.6 * size)


def cord(pen: Graphics, points: Points, look: Look, *, wide: float = 8.5, opacity: float = 1) -> None:
    """Its shadow, its plugs and itself, so that the next that is drawn lies on all of it."""
    with pen.layer(opacity=opacity) if opacity < 1 else pen.state():
        shadow(pen, points, wide)
        for x, y in (points[0], points[-1]):
            boot(pen, x, y, wide)
        line = shapes.curve(points.tolist())
        pen.no_fill()
        pen.stroke_linecap("round")
        pen.stroke([(look.color, wide), (look.edge, wide * 1.26)])
        pen.path(line)
        pen.translate(-0.13 * wide, -0.2 * wide)
        pen.stroke(with_alpha(look.shine, 0.75))
        pen.stroke_width(0.17 * wide)
        pen.path(line)


def stretch(points: Points, start: float, end: float) -> Points | None:
    """The part of a cord between two shares of its length."""
    start, end = max(start, 0), min(end, 1)
    if start >= end:
        return None
    shares = np.linspace(0, 1, len(points))
    wanted = np.linspace(start, end, 5)
    return np.column_stack([np.interp(wanted, shares, points[:, axis]) for axis in (0, 1)])


def bead(pen: Graphics, points: Points, share: float, length: float, strength: float = 1, wide: float = 8.5) -> None:
    """A short stretch of a cord alight."""
    part = stretch(points, share - 8 / length, share + 8 / length)
    if part is None or strength < 0.03:
        return
    line = shapes.curve(part.tolist())
    pen.no_fill()
    pen.stroke_linecap("round")
    warm = kit.PALETTE.warm
    pen.stroke([(with_alpha(warm, strength), wide * 0.86), (with_alpha(warm, 0.22 * strength), wide * 2)])
    pen.path(line)
