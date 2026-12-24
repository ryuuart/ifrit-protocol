"""Curves through points in space: places along one, a tube or a ribbon that follows it, and its line in a picture.

:func:`curve` is the smooth curve through a run of points. :func:`along`
deals places along it and :func:`on_curve` answers one, each a
:class:`Frame`, whose ``position`` and ``rotation`` are what every shape of
:mod:`sigil.world` is placed by::

    wire = curves.curve([(-2, 0, 0), (0, 1, 1), (2, 0, -1)])
    beads = [sphere(0.1, position=place.position) for place in curves.along(wire, 12)]

:func:`tube` and :func:`ribbon` sweep the curve into a
:class:`sigil.world.Mesh`, and :func:`project` is the curve as a camera
sees it, a :class:`sigil.Path` to draw over the world's picture.

A frame turns about the curve no more than the curve makes it, so nothing
set along one flips where the curve bends the other way. The frame at a
place is the same whichever function is asked and whatever part of the
curve it is asked for.

A place is said in the words of CSS's motion path, as :mod:`sigil.arrange`
says one: a distance from the start in the scene's units, or a share of
the curve such as ``"50%"``, held at the ends of an open curve and going
round a closed one.

Everything here is a value, and the same arguments answer the same one, so
any of it may be called where a frame is built.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import NamedTuple

from ._checked import count
from ._native import Path
from ._numpy import numpy
from .arrange import _SAME, _dealt, _units, _whole_turns
from ._angle import read as read_angle
from .solids import _from_zero, _unit
from .world.objects import Mesh
from .world.values import Quaternion, Vector, _vector
from .world.view import Camera

__all__ = ["Curve", "Frame", "along", "curve", "on_curve", "project", "ribbon", "tube"]

#: How many steps the way from one point to the next is measured in.
STEPS = 48
#: How many pieces the way from one point to the next is drawn in where a camera sees it.
PIECES = 8
#: How near to running straight along ``up`` a curve has no upright, as the share of ``up`` square to it.
LEVEL = 0.1
#: How many times its own reach the outside of a corner may stand out, as a stroke's miter limit is counted.
MITER = 4.0


@dataclass(frozen=True)
class Curve:
    """A smooth curve through points in space, as :func:`curve` makes one."""

    points: tuple[Vector, ...]
    tension: float = 0.0
    closed: bool = False
    up: Vector = (0.0, 1.0, 0.0)
    upright: bool = False

    def length(self) -> float:
        """How long the curve is, in the scene's units."""
        return _rail(self).length


class Frame(NamedTuple):
    """A place on a curve: its ``position``, and three ways square to each other that say how a thing stands there.

    ``forward`` is the way the curve runs, ``up`` stands on it and
    ``right`` is to the right of both.
    """

    position: Vector
    forward: Vector
    up: Vector
    right: Vector

    @property
    def rotation(self) -> Quaternion:
        """Turns a body's x axis along the curve, its y axis up and its z axis to the right."""
        (xx, xy, xz), (yx, yy, yz), (zx, zy, zz) = self.forward, self.up, self.right
        # Each is four times one part of the turn squared; the largest divides the others most exactly.
        parts = (1.0 + xx - yy - zz, 1.0 - xx + yy - zz, 1.0 - xx - yy + zz, 1.0 + xx + yy + zz)
        largest = max(range(4), key=parts.__getitem__)
        x, y, z, w = (
            (parts[0], xy + yx, zx + xz, yz - zy),
            (xy + yx, parts[1], yz + zy, zx - xz),
            (zx + xz, yz + zy, parts[2], xy - yx),
            (yz - zy, zx - xz, xy - yx, parts[3]),
        )[largest]
        whole = 2.0 * math.sqrt(parts[largest])
        return (x / whole, y / whole, z / whole, w / whole)


def curve(points: Iterable[Sequence[float]], *, tension: float = 0.0, closed: bool = False,
          up: Sequence[float] = (0.0, 1.0, 0.0), upright: bool = False) -> Curve:
    """The smooth curve through every one of ``points``, in order, and back to the first when ``closed``.

    ``tension`` pulls it straight: at 0 it bends freely, at 1 it is
    straight lines from point to point, and below 0 it swings wider.

    Its frames stand as near to ``up`` as they can where it starts, and
    from there turn about the curve only as it bends; round a closed curve
    what that leaves over is spread along it, so the end meets the start.
    With ``upright`` they stand as near to ``up`` as they can everywhere,
    as a banner hangs, and turn over only where the curve runs along it.
    """
    knots: list[Vector] = []
    for point in points:
        place = _vector(point, "a point of a curve")
        # A point said twice over is one point.
        if not knots or place != knots[-1]:
            knots.append(place)
    if closed and len(knots) > 1 and knots[0] == knots[-1]:
        knots.pop()
    least = 3 if closed else 2
    if len(knots) < least:
        raise ValueError(f"{'a closed' if closed else 'a'} curve goes through at least {least} points, "
                         f"not {len(knots)}")
    stands = _vector(up, "a curve's up")
    if not any(stands):
        raise ValueError("a curve's up is a direction, and (0, 0, 0) is none")
    return Curve(tuple(knots), float(tension), bool(closed), stands, bool(upright))


def on_curve(curve: Curve, offset_distance: float | str = 0.0) -> Frame:
    """The place ``offset_distance`` along a curve: held at the ends of an open one, going round a closed one."""
    rail = _rail(curve)
    return _frames(rail, [_units("offset_distance", offset_distance, rail.length)])[0]


def along(curve: Curve, count: int | None = None, *, spacing: float | str | None = None,
          start: float | str = 0.0, end: float | str = "100%") -> list[Frame]:
    """Places dealt evenly along a curve: ``count`` of them, or one every ``spacing``.

    ``start`` and ``end`` are the part of the curve they are dealt over,
    each read as :func:`on_curve` reads a distance. There is a place at
    both ends, but once round a closed curve the last stops a step short
    of the first. An ``end`` before the ``start`` deals them backwards and
    leaves which way they face alone.
    """
    if (count is None) == (spacing is None):
        raise TypeError("along() takes a count or a spacing, one of the two")
    rail = _rail(curve)
    first = _units("start", start, rail.length)
    extent = _units("end", end, rail.length) - first
    round_again = curve.closed and _whole_turns(extent, rail.length)
    if count is not None:
        return _frames(rail, _dealt(first, extent, count, round_again))
    step = _units("spacing", spacing, rail.length)
    if not step > 0.0:
        raise ValueError(f"a spacing is more than zero, not {spacing!r}")
    steps = abs(extent) / step
    reached = math.floor(steps + _SAME)
    lands_on_start = round_again and abs(steps - reached) <= _SAME
    step = math.copysign(step, extent)
    return _frames(rail, [first + step * index for index in range(reached + (not lands_on_start))])


def tube(curve: Curve, radius: float, *, radial_segments: int = 16, segments: int = 12,
         start: float | str = 0.0, end: float | str = "100%", open_ended: bool = False) -> Mesh:
    """A round tube of ``radius`` that follows a curve, or the part of it from ``start`` to ``end``.

    It has ``radial_segments`` sides, and ``segments`` rings from each
    point of the curve to the next. Its two ends are closed by a flat
    face unless it is ``open_ended``, and a whole closed curve has none. A
    texture runs along it from left to right, wrapped once round with its
    middle to the side and its seam behind.
    """
    return _tube(curve, _from_zero("radius", radius), count("radial_segments", radial_segments, least=3),
                 count("segments", segments, least=1), *_part(curve, start, end), bool(open_ended))


def ribbon(curve: Curve, width: float, *, roll: float | str = 0.0, segments: int = 12,
           start: float | str = 0.0, end: float | str = "100%") -> Mesh:
    """A flat band ``width`` wide that follows a curve, or the part of it from ``start`` to ``end``.

    It stands along the curve's up with its front to the side, as a sheet
    does whose texture runs from left to right along the curve. ``roll``
    turns it about the curve: ``"-90deg"`` lays it flat, front up. Only
    its front is drawn unless what it is made of is ``double_sided``.
    """
    return _ribbon(curve, _from_zero("width", width), read_angle("roll", roll), count("segments", segments, least=1),
                   *_part(curve, start, end))


def project(curve: Curve, camera: Camera, width: float, height: float) -> Path:
    """The curve as ``camera`` sees it, as a path in a picture ``width`` by ``height``.

    For the size of a :class:`sigil.world.World` it lies on what that
    world shows of the curve. What is nearer than the camera's ``near``
    is left out, so a curve that passes the camera is in several parts.
    """
    if not (width > 0.0 and height > 0.0):
        raise ValueError(f"a picture is more than zero units each way, not {width!r} by {height!r}")
    rail = _rail(curve)
    forward = _unit(numpy.subtract(camera.target, camera.position))
    right = numpy.cross(forward, camera.up)
    if not (forward.any() and right.any()):
        raise ValueError("a camera looks at a point away from it, and not straight along its up")
    right = _unit(right)
    lens = numpy.stack([right, numpy.cross(right, forward), forward])
    tall = camera.orthographic
    zoom = height / (2.0 * math.tan(camera.fov / 2.0) if tall is None else tall)

    def depth(places: numpy.ndarray) -> numpy.ndarray:
        return (_cubic(rail.hulls, places)[0] - camera.position) @ forward - camera.near

    # Each piece the camera sees, from one place to another counted in spans.
    grid = numpy.arange(len(rail.hulls) * PIECES + 1) / PIECES
    depths = depth(grid).tolist()
    pieces = []
    for before, after, near, far in zip(grid.tolist(), grid.tolist()[1:], depths, depths[1:]):
        if near <= 0.0 and far <= 0.0:
            continue
        if near <= 0.0 or far <= 0.0:
            hidden, seen = (before, after) if near <= 0.0 else (after, before)
            for _ in range(40):
                middle = (hidden + seen) / 2.0
                hidden, seen = (hidden, middle) if depth(numpy.array([middle]))[0] > 0.0 else (middle, seen)
            before, after = (seen, after) if near <= 0.0 else (before, seen)
        pieces.append((before, after))
    made = Path()
    if not pieces:
        return made
    ends = numpy.array(pieces)
    # The end of one span and the start of the next are one place with a direction to either side of it.
    span = numpy.minimum(numpy.floor(ends.mean(axis=1)), len(rail.hulls) - 1.0)
    share = (ends[:, 1] - ends[:, 0])[:, None] / 3.0
    corners = []
    for column, way in ((0, 1.0), (1, -1.0)):
        point, heading = _cubic(rail.hulls, ends[:, column], span)
        point, heading = (point - camera.position) @ lens.T, heading @ lens.T
        away = point[:, 2:] if tall is None else numpy.ones((len(point), 1))
        flat = point[:, :2] / away
        moves = (heading[:, :2] - flat * heading[:, 2:]) / away if tall is None else heading[:, :2]
        placed = flat * (zoom, -zoom) + (width / 2.0, height / 2.0)
        corners.append((placed, placed + moves * (zoom, -zoom) * share * way))
    (starts, leaves), (stops, enters) = corners
    reached = None
    for (before, after), start, leave, enter, stop in zip(pieces, starts.tolist(), leaves.tolist(), enters.tolist(),
                                                          stops.tolist()):
        if before != reached:
            made.move_to(*start)
        made.bezier_curve_to(*leave, *enter, *stop)
        reached = after
    if curve.closed and len(pieces) == len(grid) - 1 and min(depths) > 0.0:
        made.close()
    return made


# -- a curve, measured -------------------------------------------------------


class _Rail(NamedTuple):
    """A curve measured at even steps of every span, the end of one span and the start of the next both kept."""

    #: The four handles of the cubic each span is.
    hulls: numpy.ndarray
    #: How far along the curve each sample is.
    lengths: numpy.ndarray
    #: How fast each sample moves along the curve as its span is gone through evenly.
    paces: numpy.ndarray
    #: The way up at each sample.
    ups: numpy.ndarray
    length: float
    closed: bool


@lru_cache(maxsize=64)
def _rail(curve: Curve) -> _Rail:
    hulls = _hulls(curve)
    spans = len(hulls)
    span = numpy.repeat(numpy.arange(spans), STEPS + 1)
    share = numpy.tile(numpy.linspace(0.0, 1.0, STEPS + 1), spans)
    _, heading = _cubic(hulls, span + share, span)
    _, between = _cubic(hulls, span + share + 0.5 / STEPS, span)
    pace, middle = numpy.linalg.norm(heading, axis=1), numpy.linalg.norm(between, axis=1)
    # Simpson's rule over each step, and nothing from the end of a span to the start of the next.
    step = (pace + 4.0 * middle + numpy.roll(pace, -1)) / (6.0 * STEPS)
    step[STEPS::STEPS + 1] = 0.0
    lengths = numpy.concatenate([[0.0], numpy.cumsum(step[:-1])])
    length = float(lengths[-1])
    forward = _headings(hulls, span + share, span)
    return _Rail(hulls, lengths, pace, _ups(curve, forward, lengths), length, curve.closed)


def _hulls(curve: Curve) -> numpy.ndarray:
    """The cubic each span is, by its two ends and the handles between them.

    The curve is the Catmull-Rom one whose pace is the root of the
    distance between its points, so a point near one neighbour and far
    from the other bends it no further than the near one allows. At an
    open end it runs toward the neighbour, as a curve does whose end is
    said twice.
    """
    knots = numpy.array(curve.points)
    if curve.closed:
        knots = numpy.concatenate([knots[-1:], knots, knots[:2]])
    else:
        knots = numpy.concatenate([knots[:1], knots, knots[-1:]])
    here, there = knots[1:-2], knots[2:-1]
    loose = 1.0 - curve.tension
    if loose == 0.0:
        # Handles a third of the way along make a straight line of even pace.
        return numpy.stack([here, here + (there - here) / 3.0, there - (there - here) / 3.0, there], axis=1)
    chords = numpy.diff(knots, axis=0)
    spans = numpy.linalg.norm(chords, axis=1)[:, None]
    came, goes = spans[:-1], spans[1:]
    across = came * chords[1:] + goes * chords[:-1]
    slow, fast = numpy.sqrt(came), numpy.sqrt(goes)
    across = across / (slow + fast) * loose / 3.0
    middle = knots[1:-1]
    # An end said twice has no span on its far side, and is answered below.
    leaves = middle + across / numpy.where(slow > 0.0, slow, 1.0)
    enters = middle - across / numpy.where(fast > 0.0, fast, 1.0)
    if not curve.closed:
        leaves[0] = middle[0] + chords[1] * loose / 6.0
        enters[-1] = middle[-1] - chords[-2] * loose / 6.0
    return numpy.stack([here, leaves[:-1], enters[1:], there], axis=1)


def _cubic(hulls: numpy.ndarray, places: numpy.ndarray,
           span: numpy.ndarray | None = None) -> tuple[numpy.ndarray, numpy.ndarray]:
    """The point at each place, counted in spans from the start, and how fast the curve moves on from it there."""
    if span is None:
        span = numpy.minimum(numpy.floor(places), len(hulls) - 1.0)
    share = (places - span)[:, None]
    a, b, c, d = numpy.moveaxis(hulls[span.astype(int)], 1, 0)
    rest = 1.0 - share
    point = rest ** 3 * a + 3.0 * rest * share * (rest * b + share * c) + share ** 3 * d
    moves = 3.0 * (rest * rest * (b - a) + 2.0 * rest * share * (c - b) + share * share * (d - c))
    return point, moves


def _headings(hulls: numpy.ndarray, places: numpy.ndarray, span: numpy.ndarray) -> numpy.ndarray:
    """The way the curve runs at each place; where it stands still to turn back, the way it runs beside there."""
    _, moves = _cubic(hulls, places, span)
    chosen = hulls[span.astype(int)]
    still = numpy.linalg.norm(moves, axis=1) <= 1e-9 * numpy.linalg.norm(chosen[:, 3] - chosen[:, 0], axis=1)
    if still.any():
        inside = span[still] + numpy.clip(places[still] - span[still], 1e-5, 1.0 - 1e-5)
        moves[still] = _cubic(hulls, inside, span[still])[1]
    return _unit(moves)


def _ups(curve: Curve, forward: numpy.ndarray, lengths: numpy.ndarray) -> numpy.ndarray:
    """The way up at each sample, square to the way the curve runs there.

    Each sample is given two ways square to the curve, any two, and what
    is carried along is the angle from the first of them. The smallest
    turn that brings one heading to the next carries an up with it, and
    what it adds to the angle depends on those two samples alone, so the
    whole curve is a running sum.
    """
    across = _unit(numpy.cross(forward, numpy.eye(3)[numpy.abs(forward).argmin(axis=1)]))
    square = numpy.cross(forward, across)
    after, then_across, then_square = (numpy.roll(lane, -1, axis=0) for lane in (forward, across, square))
    together = 1.0 + (forward * after).sum(axis=1, keepdims=True)
    # A curve that turns straight back keeps its up.
    share = numpy.where(together > 1e-9, (across * after).sum(axis=1, keepdims=True) / numpy.maximum(together, 1e-9),
                        0.0)
    carried = across - share * (forward + after)
    turned = numpy.arctan2((carried * then_square).sum(axis=1), (carried * then_across).sum(axis=1))
    first = _first_up(curve.up, forward[0])
    angles = numpy.concatenate([[0.0], numpy.cumsum(turned[:-1])])
    angles += math.atan2(float(first @ square[0]), float(first @ across[0]))
    if curve.closed:
        left_over = math.remainder(float(angles[-1] + turned[-1] - angles[0]), math.tau)
        angles -= left_over * lengths / lengths[-1]
    if curve.upright:
        up = _unit(numpy.array(curve.up))
        height, aside = across @ up, square @ up
        level = numpy.hypot(height, aside) > LEVEL
        if level.any():
            off = numpy.unwrap(numpy.arctan2(aside, height)[level] - angles[level])
            stands = lengths[level]
            if curve.closed:
                # The way from the last upright place to the first goes through the start.
                again = off[0] + math.tau * round((off[-1] - off[0]) / math.tau)
                before = off[-1] - math.tau * round((off[-1] - off[0]) / math.tau)
                stands = numpy.concatenate([[stands[-1] - lengths[-1]], stands, [stands[0] + lengths[-1]]])
                off = numpy.concatenate([[before], off, [again]])
            angles += numpy.interp(lengths, stands, off)
    return numpy.cos(angles)[:, None] * across + numpy.sin(angles)[:, None] * square


def _first_up(up: Vector, forward: numpy.ndarray) -> numpy.ndarray:
    """``up`` made square to the way a curve starts, or where it starts along it, the up that has the viewer aside."""
    for wanted in (numpy.array(up), numpy.cross((0.0, 0.0, 1.0), forward), numpy.array((0.0, 1.0, 0.0))):
        square = wanted - (wanted @ forward) * forward
        if numpy.linalg.norm(square) > 1e-6 * numpy.linalg.norm(wanted) > 0.0:
            break
    return _unit(square)


# -- places on it ------------------------------------------------------------


def _places(rail: _Rail, distances: numpy.ndarray, side: str = "right") -> numpy.ndarray:
    """Which sample each distance is at, with the share of the way to the next; ``side`` is which of a pair."""
    distances = distances % rail.length if rail.closed and side == "right" else numpy.clip(distances, 0.0, rail.length)
    index = numpy.searchsorted(rail.lengths, distances, side=side) - 1
    index = numpy.clip(index, 0, len(rail.lengths) - 2)
    share = (distances - rail.lengths[index]) / (rail.lengths[index + 1] - rail.lengths[index])
    # Over one step the pace changes evenly, so the way gone is a square of the time it takes.
    begins, ends = rail.paces[index], rail.paces[index + 1]
    begins = begins / ((begins + ends) / 2.0)
    return index + 2.0 * share / numpy.maximum(begins + numpy.sqrt(begins ** 2 + 4.0 * (1.0 - begins) * share), 1e-300)


def _standing(rail: _Rail, places: numpy.ndarray) -> tuple[numpy.ndarray, numpy.ndarray, numpy.ndarray]:
    """The point at each place, the way the curve runs there and the way up."""
    span = numpy.minimum(numpy.floor(places / (STEPS + 1)), len(rail.hulls) - 1.0)
    within = span + (places - span * (STEPS + 1)) / STEPS
    point, _ = _cubic(rail.hulls, within, span)
    forward = _headings(rail.hulls, within, span)
    below = numpy.minimum(places.astype(int), len(rail.ups) - 2)
    share = (places - below)[:, None]
    up = rail.ups[below] * (1.0 - share) + rail.ups[below + 1] * share
    return point, forward, _unit(up - (up * forward).sum(axis=1, keepdims=True) * forward)


def _frames(rail: _Rail, distances: Sequence[float]) -> list[Frame]:
    if not distances:
        return []
    point, forward, up = _standing(rail, _places(rail, numpy.array(distances, float)))
    lanes = (lane.tolist() for lane in (point, forward, up, numpy.cross(forward, up)))
    return [Frame(*(tuple(part) for part in each)) for each in zip(*lanes)]


def _part(curve: Curve, start: float | str, end: float | str) -> tuple[float, float]:
    """The part of a curve a body follows, from its first distance to its last: once round a closed one at most."""
    length = _rail(curve).length
    first, last = sorted((_units("start", start, length), _units("end", end, length)))
    if not curve.closed:
        return min(max(first, 0.0), length), min(max(last, 0.0), length)
    return first, min(last, first + length)


# -- bodies that follow it ---------------------------------------------------


class _Rings(NamedTuple):
    """Where a body's rings stand, first to last."""

    points: numpy.ndarray
    forward: numpy.ndarray
    ups: numpy.ndarray
    #: The way across each ring's plane: the way the curve runs, or half way round the corner the ring is on.
    planes: numpy.ndarray
    #: How far through the part each ring is, from 0 to 1.
    shares: numpy.ndarray
    #: Whether the last ring stands where the first does.
    whole: bool

    def reach(self, ways: numpy.ndarray) -> numpy.ndarray:
        """Ways square to the curve, a row of them a ring, slid along the curve into each ring's plane."""
        forward, planes = self.forward[:, None], self.planes[:, None]
        slant = numpy.maximum((forward * planes).sum(axis=2, keepdims=True), 1.0 / MITER)
        return ways - forward * (ways * planes).sum(axis=2, keepdims=True) / slant


def _rings(curve: Curve, segments: int, first: float, last: float) -> _Rings:
    """A ring at every step of the curve in a part of it, and one at each end.

    The rings between the ends stand where they do whatever the part is,
    so a body that grows along a curve does not shimmer.
    """
    rail = _rail(curve)
    length, spans = rail.length, len(rail.hulls)
    if curve.tension == 1.0:
        # A straight span is whole from its ends, and a ring near a corner would stand inside the turn.
        segments = 1
    grid = (numpy.arange(spans)[:, None] * (STEPS + 1) + numpy.linspace(0.0, STEPS, segments + 1)).ravel()
    lengths = numpy.interp(grid, numpy.arange(len(rail.lengths)), rail.lengths)
    if curve.closed:
        lap = math.floor(first / length)
        lengths = numpy.concatenate([lengths + (lap + each) * length for each in range(2)])
        grid = numpy.tile(grid, 2)
        ending = last - length * (math.ceil(last / length - _SAME) - 1)
    else:
        ending = last
    inside = (lengths > first + length * 1e-9) & (lengths < last - length * 1e-9)
    places = numpy.concatenate([_places(rail, numpy.array([first])), grid[inside],
                                _places(rail, numpy.array([ending]), "left")])
    distances = numpy.concatenate([[first], lengths[inside], [last]])
    points, forward, ups = _standing(rail, places)
    whole = curve.closed and _whole_turns(last - first, length)
    # Two rings on one point are the two sides of a corner, unless the curve runs smoothly through it.
    paired = numpy.append((numpy.diff(distances) <= length * 1e-9) & (len(distances) > 2), False)
    planes = forward.copy()
    for one in [*numpy.flatnonzero(paired), *([len(distances) - 1] if whole else [])]:
        other = (one + 1) % len(distances)
        half = forward[one] + forward[other]
        if half @ half > 1e-9:
            planes[one] = planes[other] = _unit(half)
    smooth = paired & ((forward * numpy.roll(forward, -1, axis=0)).sum(axis=1) > 1.0 - 1e-9)
    shares = (distances - first) / max(last - first, 1e-300)
    return _Rings(*(lane[~smooth] for lane in (points, forward, ups, planes, shares)), whole)


@lru_cache(maxsize=32)
def _tube(curve: Curve, radius: float, sides: int, segments: int, first: float, last: float,
          open_ended: bool) -> Mesh:
    rings = _rings(curve, segments, first, last)
    # Round from behind, over the top and down the front, which is the way a texture runs down.
    around = numpy.linspace(-math.pi / 2.0, 1.5 * math.pi, sides + 1)[None, :, None]
    facing = numpy.cos(around) * rings.ups[:, None] + numpy.sin(around) * numpy.cross(rings.forward, rings.ups)[:, None]
    points = rings.points[:, None] + radius * rings.reach(facing)
    points[:, -1] = points[:, 0]
    if open_ended or rings.whole:
        return _woven(points, facing, rings.shares)
    return _woven(points, facing, rings.shares, (-rings.planes[0], rings.planes[-1]))


@lru_cache(maxsize=32)
def _ribbon(curve: Curve, width: float, roll: float, segments: int, first: float, last: float) -> Mesh:
    rings = _rings(curve, segments, first, last)
    sides = numpy.cross(rings.forward, rings.ups)
    ups = math.cos(roll) * rings.ups + math.sin(roll) * sides
    edges = rings.reach(numpy.stack([ups, -ups], axis=1))
    facing = numpy.repeat(numpy.cross(rings.forward, ups)[:, None], 2, axis=1)
    return _woven(rings.points[:, None] + width / 2.0 * edges, facing, rings.shares)


def _woven(points: numpy.ndarray, normals: numpy.ndarray, shares: numpy.ndarray,
           ends: tuple[numpy.ndarray, numpy.ndarray] | None = None) -> Mesh:
    """A surface through rows of points, a row a ring from its top down, and a flat face over each end."""
    rows, columns = points.shape[:2]
    corner = numpy.arange((rows - 1) * columns).reshape(-1, columns)[:, :-1].ravel()
    # Two rings on one point have nothing between them.
    corner = corner[numpy.repeat(numpy.diff(shares) > 0.0, columns - 1)]
    after = corner + columns
    indices = [numpy.stack([corner, corner + 1, after, after, corner + 1, after + 1], axis=1).ravel()]
    down = numpy.linspace(0.0, 1.0, columns)
    uvs = numpy.stack(numpy.broadcast_arrays(shares[:, None], down), axis=2)
    lanes = [[points.reshape(-1, 3)], [normals.reshape(-1, 3)], [uvs.reshape(-1, 2)]]
    if ends is not None:
        fan = numpy.arange(1, columns - 2)
        for at, facing in zip((0, -1), ends):
            first = sum(len(each) for each in lanes[0])
            lanes[0].append(points[at])
            lanes[1].append(numpy.broadcast_to(facing, (columns, 3)))
            lanes[2].append(uvs[at])
            # Seen from its own side, the face at the start goes round the other way.
            pair = (fan + 1, fan) if at == 0 else (fan, fan + 1)
            indices.append(numpy.stack([numpy.zeros_like(fan), *pair], axis=1).ravel() + first)
    placed, facing, worn = (numpy.concatenate(lane).tolist() for lane in lanes)
    return Mesh.triangles(placed, numpy.concatenate(indices).tolist(), facing, worn)
