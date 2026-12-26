"""Solids from outlines and from numbers, and meshes from files, each as a :class:`sigil.world.Mesh`.

:func:`extrude` pushes a path into a solid, :func:`lathe` turns a profile
round an axis, :func:`superellipsoid` is a box as round as it is told to
be, and :func:`read` reads glTF, OBJ, STL and PLY. What each answers is
what :func:`sigil.world.model` places in a scene::

    model(solids.extrude(shapes.star(), 0.4, bevel_size=0.03), rotation=(0, 0.5, 0), material=material("gold"))

A path is drawn with y running down and a scene has y running up: a solid
stands the way its path looks, about the same origin, so a path drawn
round (0, 0) makes a solid that turns about its middle.

:func:`extrude`, :func:`lathe` and :func:`superellipsoid` answer the same
mesh for the same arguments, so each may be called where a frame is built.
A file is read again each time it is asked for, so it is read once and kept.
"""

from __future__ import annotations

import base64
import binascii
import bisect
import json
import math
import os
import re
import struct
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path as File
from typing import Any, Literal, NamedTuple, TypeAlias
from urllib.parse import unquote

from . import _files
from ._checked import MOST, count, number
from ._mesh import Mesh
from ._native import Path
from ._numpy import numpy
from ._angle import read as angle
from .paths import FillRule

__all__ = ["Part", "extrude", "lathe", "read", "superellipsoid"]

#: A part of an extrusion.
Part: TypeAlias = Literal["front", "sides", "back"]

PARTS: tuple[Part, ...] = ("front", "sides", "back")
#: The angle between two faces up to which the edge they share is rounded over by their light.
CREASE = "30deg"


def extrude(path: Path, depth: float, *, bevel_size: float = 0.0, bevel_thickness: float | None = None,
            bevel_segments: int = 4, fill_rule: FillRule = "nonzero", parts: Part | Sequence[Part] = PARTS,
            crease_angle: float | str = CREASE, tolerance: float | None = None) -> Mesh:
    """What a path encloses pushed into a solid ``depth`` thick, its holes kept, half before z = 0 and half behind.

    A bevel turns the edges of both faces: the faces stand in from the
    outline by ``bevel_size`` and the turn takes ``bevel_thickness`` of the
    depth, as much as its size until said and never past the middle. It is
    round in ``bevel_segments`` steps, and one step is a chamfer. A
    ``bevel_size`` that would close a face up or part it is made as large
    as fits, the same all over, down to none where nothing does; a neck
    too narrow to see, as between petals that meet at a point, does not
    count. The outline and the depth stay what they were.

    What is inside is what a graphics fills: an outline inside another is
    a hole where it runs the other way round, as ``path.reversed()`` does,
    or with ``fill_rule="evenodd"`` whichever way it runs. ``parts`` leaves
    some of the solid out, so that the front wears one material and the
    sides another; the bevel is part of the sides. A texture covers a face
    edge to edge, and wraps the sides once round each outline.

    Walls that turn by no more than ``crease_angle`` are lit as one curve.
    ``tolerance`` is how far a wall may stand from the curve it is for, in
    the path's units: a thousandth of the size of each outline until said.
    """
    if not isinstance(path, Path):
        raise TypeError(f"what is extruded is a Path, not {path!r}")
    depth, bevel_size = _from_zero("depth", depth), _from_zero("bevel_size", bevel_size)
    thickness = None if bevel_thickness is None else _from_zero("bevel_thickness", bevel_thickness)
    if fill_rule not in ("evenodd", "nonzero"):
        raise ValueError(f"{fill_rule!r} is not a fill rule: use evenodd or nonzero")
    wanted = (parts,) if isinstance(parts, str) else tuple(parts)
    if not wanted or any(part not in PARTS for part in wanted):
        raise ValueError(f"the parts of an extrusion are {', '.join(PARTS)}, not {parts!r}")
    return _extruded(path.to_svg(), depth, bevel_size, thickness, count("bevel_segments", bevel_segments, least=1),
                     fill_rule, frozenset(wanted), angle("crease_angle", crease_angle), _tolerance(tolerance))


def lathe(profile: Path | Iterable[Sequence[float]], *, segments: int = 64, start: float | str = "-180deg",
          end: float | str = "180deg", crease_angle: float | str = CREASE, tolerance: float | None = None) -> Mesh:
    """A profile turned round the y axis: pairs of a radius and a height, or a path drawn to the right of the axis.

    The outside is the side away from the axis, whichever end the profile
    begins at. It is turned from ``start`` to ``end``, angles from the
    side toward the viewer and round to the right, all the way until
    said; a part of a turn is left open at its two ends. A texture wraps
    from the one to the other, its top at the top of the profile.

    Where the profile turns by more than ``crease_angle`` it has an edge,
    and so has the turn where its ``segments`` do: six make a solid with
    six flat sides. ``tolerance`` is how far the profile may stand from a
    path's curves, a thousandth of its size until said.
    """
    start, end = angle("start", start), angle("end", end)
    segments = count("segments", segments, least=3 if abs(end - start) > math.pi else 1)
    if not 0.0 < end - start <= math.tau + 1e-9:
        raise ValueError(f"a lathe turns forward and once round at most, not from {start:g} to {end:g}")
    if isinstance(profile, Path):
        given: str | tuple[tuple[float, float], ...] = profile.to_svg()
    else:
        given = tuple((number("profile", radius), number("profile", height)) for radius, height in profile)
    return _lathed(given, segments, start, end, angle("crease_angle", crease_angle), _tolerance(tolerance))


def superellipsoid(radii: Sequence[float], exponent: float = 4.0, *, width_segments: int = 48,
                   height_segments: int = 32) -> Mesh:
    """A solid between a ball and a box, reaching ``radii`` from its middle along x, y and z.

    An ``exponent`` of 2 is an ellipsoid, and the higher it is the nearer
    the solid comes to a box with its edges rounded over; 1 is a solid of
    eight flat faces. It is drawn in ``width_segments`` round the y
    axis and ``height_segments`` from top to bottom. A texture wraps once
    round it, its middle toward the viewer and its top at the top.
    """
    try:
        across, up, deep = (number("radii", radius) for radius in radii)
    except (TypeError, ValueError):
        raise TypeError(f"'radii' takes three numbers, along x, y and z, not {radii!r}") from None
    if not min(across, up, deep) > 0.0:
        raise ValueError(f"'radii' are more than 0, not {radii!r}")
    exponent = number("exponent", exponent)
    if exponent < 1.0:
        raise ValueError(f"'exponent' is at least 1, not {exponent:g}")
    columns = count("width_segments", width_segments, least=3)
    rows = count("height_segments", height_segments, least=2)
    if columns * rows > MOST:
        raise ValueError(f"'width_segments' times 'height_segments' is at most {MOST}, not {columns} times {rows}")
    return _superellipsoid((across, up, deep), exponent, columns, rows)


def read(file: str | os.PathLike[str], *, size: float | None = None, crease_angle: float | str = CREASE) -> Mesh:
    """Every mesh in a glTF (``.glb``, ``.gltf``), OBJ, STL or PLY file, as one mesh.

    A glTF's meshes stand where its scene places them. A file's materials
    and movement are left behind. With a ``size`` the mesh is centred on
    its origin and scaled to be that long in its longest direction;
    without one it keeps the file's own units and place.

    A mesh whose file gives no normals is lit as one curve where its
    faces meet at no more than ``crease_angle``. What cannot be read,
    such as compressed data, is refused by name.

    A relative path is looked for beside the sketch's own file first, and
    then from the working folder. The file is read once, however often it is
    asked for in the same way, and again when it has changed on disk; a
    ``.gltf``, which may name other files that hold its points, is read at
    every call.
    """
    file = File(file)
    if file.suffix.lower() not in READERS:
        raise ValueError(f"'{file.name}' is not a mesh this reads: it reads {', '.join(READERS)}")
    size = None if size is None else _from_zero("size", size)
    crease = angle("crease_angle", crease_angle)
    path = _files.find(file)
    if file.suffix.lower() == ".gltf":
        return _read(File(path), size, crease)
    return _meshes.get(path, lambda: _read(File(path), size, crease), (size, crease))


# The meshes read from files, as many as have this many points.
_meshes: _files.Kept[Mesh] = _files.Kept(500_000, lambda mesh: len(mesh.measures[0]))


def _read(file: File, size: float | None, crease: float) -> Mesh:
    reader, data = READERS[file.suffix.lower()], file.read_bytes()
    try:
        surfaces = [surface for surface in reader(data, file.parent) if len(surface.triangles)]
        for surface in surfaces:
            surface.check()
    except _Refused as problem:
        raise ValueError(f"'{file.name}' {problem}") from None
    except (ValueError, LookupError, TypeError, AttributeError, struct.error) as problem:
        raise ValueError(f"'{file.name}' is not a whole {file.suffix.lower()} file: {problem}") from problem
    try:
        return _joined(surfaces, size, crease)
    except _Refused as problem:
        raise ValueError(f"'{file.name}' {problem}") from None


# -- what is asked for -------------------------------------------------------


def _from_zero(name: str, value: float) -> float:
    return number(name, value, "a number, 0 or more", least=0.0)


def _tolerance(value: float | None) -> float | None:
    if value is not None and not number("tolerance", value) > 0.0:
        raise ValueError(f"'tolerance' is more than 0, not {value!r}")
    return value


# -- a path as straight lines ------------------------------------------------

#: The most a curve turns from one of its lines to the next, so that no crease is seen between them.
TURN = math.radians(15.0)
#: The most lines that stand for one curve.
LINES = 1000


class _Contour(NamedTuple):
    """A subpath as straight lines."""

    #: Its points, y up.
    points: numpy.ndarray
    closed: bool
    #: How far its lines may stand from the curves they are for, and 0 where it was drawn in straight lines.
    strays: float


def _contours(written: str, tolerance: float | None) -> list[_Contour]:
    """Each subpath of a path's SVG text."""
    contours = []
    for subpath in Path.from_svg(written).subpaths():
        closed = subpath.is_closed()
        steps = [list(zip(numbers[::2], numbers[1::2])) for _, numbers in subpath.segments() if numbers]
        near = tolerance or _near(numpy.array([point for given in steps for point in given]))
        points = [*steps[0]]
        for given in steps[1:]:
            points += _lines([points[-1], *given], near)
        curved = any(len(given) > 1 for given in steps[1:])
        contours.append(_Contour(numpy.array(points) * (1.0, -1.0), closed, near if curved else 0.0))
    return contours


def _near(points: numpy.ndarray) -> float:
    """How far lines may stand from the curve they are for until it is said: a thousandth of its size."""
    return max(float(numpy.ptp(points, axis=0).max()), 1e-12) / 1000.0


def _lines(hull: list[tuple[float, float]], tolerance: float) -> list[tuple[float, float]]:
    """The points past the first of the lines that stand for the curve with these handles."""
    degree = len(hull) - 1
    if degree == 1:
        return hull[1:]
    # A curve cut into equal parts leaves each part's chord by no more than its second difference allows.
    bend = max(math.hypot(a[0] - 2.0 * b[0] + c[0], a[1] - 2.0 * b[1] + c[1])
               for a, b, c in zip(hull, hull[1:], hull[2:]))
    legs = [complex(b[0] - a[0], b[1] - a[1]) for a, b in zip(hull, hull[1:]) if a != b]
    turned = sum(abs(math.atan2((b * a.conjugate()).imag, (b * a.conjugate()).real)) for a, b in zip(legs, legs[1:]))
    parts = max(math.ceil(math.sqrt(degree * (degree - 1) * bend / (8.0 * tolerance))), math.ceil(turned / TURN), 1)
    if parts > LINES:
        raise ValueError(f"a 'tolerance' of {tolerance:g} would cut one curve of this path into {parts} lines, "
                         f"and {LINES} is the most")
    weights = [math.comb(degree, index) for index in range(degree + 1)]
    points = []
    for part in range(1, parts):
        t = part / parts
        shares = [weight * t ** index * (1.0 - t) ** (degree - index) for index, weight in enumerate(weights)]
        points.append((sum(share * x for share, (x, _) in zip(shares, hull)),
                       sum(share * y for share, (_, y) in zip(shares, hull))))
    return [*points, hull[-1]]


# -- what a path encloses ----------------------------------------------------

#: How many edges are held against all the others at once.
ROWS = 512
#: The steps a path's size is divided in: points closer than one are one point.
LATTICE = 1e9
#: How many times as far as lines stray from their curves the crumbs between them may be across.
CRUMB = 3.0


def _cross(a: numpy.ndarray, b: numpy.ndarray) -> numpy.ndarray:
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def _bodies(contours: Iterable[_Contour], fill_rule: str) -> list[list[numpy.ndarray]]:
    """The rings round what outlines enclose, those of outlines that are near each other together.

    Outlines whose bounds stand apart have nothing to do with each other,
    so a line of text is as many small bodies as it has letters.
    """
    groups: list[tuple[numpy.ndarray, numpy.ndarray, list[_Contour]]] = []
    for contour in sorted((contour for contour in contours if len(contour.points) > 2),
                          key=lambda each: each.points[:, 0].min()):
        low, high, members = contour.points.min(axis=0), contour.points.max(axis=0), [contour]
        while True:
            near = [group for group in groups if (group[0] <= high).all() and (low <= group[1]).all()]
            if not near:
                break
            groups = [group for group in groups if not any(group is each for each in near)]
            low = numpy.min([low, *(group[0] for group in near)], axis=0)
            high = numpy.max([high, *(group[1] for group in near)], axis=0)
            members = [member for group in near for member in group[2]] + members
        groups.append((low, high, members))
    bodies = [_rings([member.points for member in members], fill_rule, max(member.strays for member in members))
              for *_, members in groups]
    return [rings for rings in bodies if rings]


def _rings(contours: list[numpy.ndarray], fill_rule: str, strays: float = 0.0) -> list[numpy.ndarray]:
    """The edges of what outlines enclose, as rings that never cross and have the inside on their left.

    So a ring round a part runs anticlockwise and a ring round a hole
    clockwise, whichever way the outlines were drawn. Outlines are cut
    where they cross or touch, and a piece is an edge where one side of it
    is inside and the other is not.

    Where curves cross at one point, the lines that stand for them, each up
    to ``strays`` from its curve, cross near it and enclose a crumb that
    the curves do not. A ring is one where it lies between such crossings
    and is no larger than a few times ``strays`` each way.
    """
    every = numpy.concatenate(contours)
    corner = every.min(axis=0)
    step = max(float((every.max(axis=0) - corner).max()), 1e-300) / LATTICE
    contours = [numpy.rint((contour - corner) / step) for contour in contours]
    starts = numpy.concatenate(contours)
    ends = numpy.concatenate([numpy.roll(contour, -1, axis=0) for contour in contours])
    moves = (starts != ends).any(axis=1)
    starts, ends = starts[moves], ends[moves]
    if not len(starts):
        return []
    drawn = set(map(tuple, starts.tolist()))
    first, last = _pieces(starts, ends)
    # A piece run over twice is one piece, by how many more times it is run one way than the other.
    ways = numpy.where((first[:, 0] < last[:, 0]) | ((first[:, 0] == last[:, 0]) & (first[:, 1] < last[:, 1])), 1, -1)
    low, high = (numpy.where((ways == way)[:, None], first, last) for way in (1, -1))
    kept, which = _same(numpy.concatenate([low, high], axis=1))
    first, last, runs = low[kept], high[kept], numpy.bincount(which, ways).astype(int)
    # The two sides of a piece are told apart by the piece itself and by no step aside, since another may run beside
    # it nearer than any step. What goes round its middle but for the piece is what goes round its right side when it
    # climbs, and its left when it does not.
    middle = _winding((first + last) / 2.0, first, last, runs)
    left = numpy.where(first[:, 1] < last[:, 1], middle + runs, middle)
    right = left - runs
    if fill_rule == "evenodd":
        left, right = left % 2, right % 2
    inside, outside = left != 0, right != 0
    edges = inside != outside
    first, last, inside = first[edges], last[edges], inside[edges][:, None]
    first, last = numpy.where(inside, first, last), numpy.where(inside, last, first)
    rings = _chained(first, last)
    areas = [abs(_area(ring)) * step * step for ring in rings]
    crumb = min((CRUMB * strays) ** 2, max(areas, default=0.0) / 1000.0)
    return [ring * step + corner for ring, area in zip(rings, areas)
            if area > crumb or sum(tuple(point) not in drawn for point in ring.tolist()) < 2]


def _pieces(starts: numpy.ndarray, ends: numpy.ndarray) -> tuple[numpy.ndarray, numpy.ndarray]:
    """Edges on a lattice whose step is 1, cut until they meet only at their ends.

    A place where two cross goes to the nearest point of the lattice, which
    bends both of them there, so what is cut is looked at again.
    """
    near = 1.0
    while True:
        edges, places = _meetings(starts, ends, near, 0.0)
        # Nearer from here on than two points of the lattice are to each other, or edges would go on pulling each
        # other over.
        near = 0.5
        places = numpy.rint(places)
        inside = (places != starts[edges]).any(axis=1) & (places != ends[edges]).any(axis=1)
        if not inside.any():
            return starts, ends
        edge = numpy.concatenate([numpy.arange(len(starts)), edges[inside]])
        point = numpy.concatenate([starts, places[inside]])
        distance = numpy.hypot(*(point - starts[edge]).T)
        order = numpy.lexsort((distance, edge))
        edge, point = edge[order], point[order]
        follows = numpy.append(edge[1:] == edge[:-1], False)
        until = numpy.where(follows[:, None], numpy.roll(point, -1, axis=0), ends[edge])
        moves = (point != until).any(axis=1)
        starts, ends = point[moves], until[moves]


def _meetings(starts: numpy.ndarray, ends: numpy.ndarray, near: float,
              margin: float) -> tuple[numpy.ndarray, numpy.ndarray]:
    """Where edges meet inside one of them, on a lattice whose step is 1: which edge it is inside, and the place.

    A corner is on an edge it stands within ``near`` of, and inside is
    further than ``margin`` from both ends.
    """
    low, high = numpy.minimum(starts, ends) - 1.0, numpy.maximum(starts, ends) + 1.0
    along = ends - starts
    length = numpy.hypot(along[:, 0], along[:, 1])
    along = along / length[:, None]
    edges, places = [numpy.empty(0, int)], [numpy.empty((0, 2))]
    for first in range(0, len(starts), ROWS):
        rows = slice(first, first + ROWS)
        beside = (low[rows, None, 0] <= high[:, 0]) & (low[:, 0] <= high[rows, None, 0])
        beside &= (low[rows, None, 1] <= high[:, 1]) & (low[:, 1] <= high[rows, None, 1])
        one, other = numpy.nonzero(beside)
        one += first
        apart = one != other
        one, other = one[apart], other[apart]
        between = starts[other] - starts[one]
        reach = (between * along[one]).sum(axis=1)
        on = (numpy.abs(_cross(along[one], between)) <= near) & (reach > margin) & (reach < length[one] - margin)
        edges.append(one[on])
        places.append(starts[other[on]])
        once = one < other
        one, other, between = one[once], other[once], between[once]
        slant = _cross(along[one], along[other])
        level = numpy.abs(slant) < 1e-12
        slant = numpy.where(level, 1.0, slant)
        here, there = _cross(between, along[other]) / slant, _cross(between, along[one]) / slant
        crossed = ~level & (here > margin) & (here < length[one] - margin)
        crossed &= (there > margin) & (there < length[other] - margin)
        place = starts[one[crossed]] + along[one[crossed]] * here[crossed][:, None]
        edges += [one[crossed], other[crossed]]
        places += [place, place]
    return numpy.concatenate(edges), numpy.concatenate(places)


def _winding(points: numpy.ndarray, starts: numpy.ndarray, ends: numpy.ndarray,
             runs: numpy.ndarray | None = None) -> numpy.ndarray:
    """How many times the edges go round each point, anticlockwise less clockwise.

    Given how many times each edge is run, the points are the edges' own
    middles, and each is told without the edge it is on.
    """
    winding = numpy.zeros(len(points), int)
    for first in range(0, len(points), ROWS):
        height = points[first:first + ROWS, 1][:, None]
        begins, stops = starts[:, 1] <= height, ends[:, 1] <= height
        point, edge = numpy.nonzero(begins != stops)
        side = _cross(ends[edge] - starts[edge], points[first + point] - starts[edge])
        climbs = begins[point, edge]
        turns = numpy.where(climbs, side > 0.0, -1.0 * (side < 0.0))
        if runs is not None:
            turns *= runs[edge] * (edge != first + point)
        winding += numpy.bincount(first + point, turns, len(points)).astype(int)
    return winding


def _chained(starts: numpy.ndarray, ends: numpy.ndarray) -> list[numpy.ndarray]:
    """Edges joined end to end into rings; where several meet, a ring turns as far left as it can."""
    begins, stops = [tuple(point) for point in starts.tolist()], [tuple(point) for point in ends.tolist()]
    leaving: dict[tuple[float, float], list[int]] = {}
    for edge, point in enumerate(begins):
        leaving.setdefault(point, []).append(edge)
    rings = []
    for first, waiting in leaving.items():
        while waiting:
            start = edge = waiting.pop()
            ring = []
            while True:
                ring.append(begins[edge])
                came = (stops[edge][0] - begins[edge][0], stops[edge][1] - begins[edge][1])
                ways = leaving.get(stops[edge], [])
                if stops[edge] == first:
                    ways = [start, *ways]
                edge = ways[0] if len(ways) == 1 else max(
                    ways, key=lambda each: _turning(came, begins[each], stops[each]))
                if edge == start:
                    break
                leaving[begins[edge]].remove(edge)
            rings.append(numpy.array(ring))
    return rings


def _turning(came: tuple[float, float], start: tuple[float, float], end: tuple[float, float]) -> float:
    """How far left of the way a ring came the edge from ``start`` to ``end`` turns: straight back is the least."""
    across, down = end[0] - start[0], end[1] - start[1]
    turn = math.atan2(came[0] * down - came[1] * across, came[0] * across + came[1] * down)
    return -math.pi if turn == math.pi else turn


# -- triangles that fill rings -----------------------------------------------


def _area(ring: numpy.ndarray) -> float:
    from_first = ring - ring[0]
    return float(_cross(from_first, numpy.roll(from_first, -1, axis=0)).sum()) / 2.0


def _parents(rings: list[numpy.ndarray]) -> list[int]:
    """For each ring, itself, or for one round a hole the ring round the part the hole is in, and -1 for none."""
    areas = [_area(ring) for ring in rings]
    outer = sorted((index for index, area in enumerate(areas) if area > 0.0), key=lambda index: areas[index])
    low = numpy.array([rings[index].min(axis=0) for index in outer]).reshape(-1, 2)
    high = numpy.array([rings[index].max(axis=0) for index in outer]).reshape(-1, 2)
    parents = []
    for index, ring in enumerate(rings):
        if areas[index] > 0.0:
            parents.append(index)
            continue
        # A point just inside the part the hole is in: beside the middle of the hole's longest edge.
        along = numpy.roll(ring, -1, axis=0) - ring
        lengths = numpy.hypot(along[:, 0], along[:, 1])
        longest = int(lengths.argmax())
        aside = numpy.array([-along[longest, 1], along[longest, 0]]) * 1e-6
        beside = (ring[longest] + along[longest] / 2.0 + aside)[None]
        around = numpy.flatnonzero(((low <= beside) & (beside <= high)).all(axis=1))
        parents.append(next((each for each in (outer[at] for at in around)
                             if _winding(beside, rings[each], numpy.roll(rings[each], -1, axis=0))[0]), -1))
    return parents


def _filled(rings: list[numpy.ndarray]) -> numpy.ndarray:
    """Triangles, anticlockwise, that fill rings, as places in the rings' points end to end."""
    points = numpy.concatenate(rings)
    first = numpy.cumsum([0, *(len(ring) for ring in rings)])
    members = [list(range(first[index], first[index + 1])) for index in range(len(rings))]
    parents = _parents(rings)
    triangles: list[tuple[int, int, int]] = []
    for index, parent in enumerate(parents):
        if parent != index:
            continue
        ring = members[index]
        holes = [members[hole] for hole, holder in enumerate(parents) if holder == index and hole != index]
        for hole in sorted(holes, key=lambda hole: -points[hole, 0].max()):
            ring = _bridged(points, ring, hole)
        triangles += _ears(points, ring)
    return numpy.array(triangles, int).reshape(-1, 3)


def _bridged(points: numpy.ndarray, ring: list[int], hole: list[int]) -> list[int]:
    """A ring that goes into a hole by a line, round it and back by the same line."""
    leaves = int(points[hole, 0].argmax())
    x, y = points[hole[leaves]]
    here = points[ring]
    there, before = numpy.roll(here, -1, axis=0), numpy.roll(here, 1, axis=0)
    # The wall the hole looks at to its right, and where it sees it.
    climbs = (here[:, 1] <= y) & (there[:, 1] >= y) & (here[:, 1] < there[:, 1])
    rise = numpy.where(climbs, there[:, 1] - here[:, 1], 1.0)
    seen = numpy.where(climbs, here[:, 0] + (y - here[:, 1]) / rise * (there[:, 0] - here[:, 0]), numpy.inf)
    seen[seen < x] = numpy.inf
    wall = int(seen.argmin())
    if not math.isfinite(seen[wall]):
        return ring
    end = wall if here[wall, 0] > there[wall, 0] else (wall + 1) % len(ring)
    # A corner that stands between the two is seen before the end of the wall, the flattest line first.
    a, b, c = numpy.array([x, y]), numpy.array([seen[wall], y]), here[end]
    facing = 1.0 if c[1] >= y else -1.0
    within = (facing * _cross(b - a, here - a) >= 0.0) & (facing * _cross(c - b, here - b) >= 0.0)
    within &= facing * _cross(a - c, here - c) >= 0.0
    within[end] = True
    behind, ahead = _cross(here - before, a - before), _cross(there - here, a - here)
    convex = _cross(here - before, there - here) > 0.0
    within &= numpy.where(convex, (behind >= 0.0) & (ahead >= 0.0), (behind > 0.0) | (ahead > 0.0))
    corners = numpy.flatnonzero(within)
    if len(corners):
        across, down = (here[corners] - a).T
        end = int(corners[numpy.lexsort((across, numpy.arctan2(numpy.abs(down), across)))[0]])
    return ring[:end + 1] + hole[leaves:] + hole[:leaves + 1] + ring[end:]


def _ears(points: numpy.ndarray, ring: list[int]) -> list[tuple[int, int, int]]:
    """Triangles that fill one ring, each cut off a corner that nothing else of the ring stands in."""
    x, y = points[ring].T
    across, down = x.tolist(), y.tolist()
    count = len(ring)
    before, after = [index - 1 for index in range(count)], [index + 1 for index in range(count)]
    before[0], after[-1] = count - 1, 0

    def bulge(corner: int) -> float:
        a, c = before[corner], after[corner]
        return ((across[corner] - across[a]) * (down[c] - down[a])
                - (down[corner] - down[a]) * (across[c] - across[a]))

    # Only a corner that does not bulge can stand in the way of another.
    dents = numpy.array([bulge(corner) <= 0.0 for corner in range(count)])

    def clear(a: int, b: int, c: int) -> bool:
        within = dents.copy()
        for start, end in ((a, b), (b, c), (c, a)):
            within &= ((across[end] - across[start]) * (y - down[start])
                       - (down[end] - down[start]) * (x - across[start])) >= 0.0
            within &= (x != across[start]) | (y != down[start])
        return not within.any()

    triangles = []
    corner, passed, left = 0, 0, count
    while left > 2:
        a, c = before[corner], after[corner]
        # A ring that rounding has folded leaves no clear corner: then any that bulges is cut.
        if bulge(corner) > 0.0 and (left == 3 or passed > left or clear(a, corner, c)):
            triangles.append((ring[a], ring[corner], ring[c]))
            after[a], before[c] = c, a
            dents[corner], dents[a], dents[c] = False, bulge(a) <= 0.0, bulge(c) <= 0.0
            corner, passed, left = after[c], 0, left - 1
        else:
            corner, passed = c, passed + 1
            if passed > 2 * left:
                break
    return triangles


# -- rings drawn in ----------------------------------------------------------


def _drawn_in(ring: numpy.ndarray, sizes: Sequence[float]) -> list[numpy.ndarray]:
    """A ring moved toward its inside by each of ``sizes``, rising, a point for each of its own."""
    return _drawn_through(ring, sizes)[0]


#: For a corner of a ring, how far the ring was drawn in at each turn the corner took on its way, and where that was.
_Bends: TypeAlias = "dict[int, list[tuple[float, tuple[float, float]]]]"


def _drawn_through(ring: numpy.ndarray, sizes: Sequence[float]) -> tuple[list[numpy.ndarray], _Bends]:
    """A ring moved toward its inside by each of ``sizes``, and where its corners turn between them.

    Every edge moves square to itself. One that has shrunk to nothing is
    gone, and its two corners go on as one, another way than either came:
    so a corner rounder than the move ends sharp. The rows end before the
    first size that leaves nothing of the ring.
    """
    place = ring.copy()
    along = numpy.roll(ring, -1, axis=0) - ring
    along = along / numpy.hypot(along[:, 0], along[:, 1])[:, None]
    owner = numpy.arange(len(ring))
    # Which of the ring's own edges each one left is, and which of them are gone.
    left, gone = numpy.arange(len(ring)), numpy.zeros(len(ring), bool)
    moved, rows, bends = 0.0, [], {}
    for size in sizes:
        while True:
            earlier = numpy.roll(along, 1, axis=0)
            speed = _speeds(along, earlier)
            length = ((numpy.roll(place, -1, axis=0) - place) * along).sum(axis=1)
            shrinks = -((numpy.roll(speed, -1, axis=0) - speed) * along).sum(axis=1)
            lasts = numpy.where(shrinks > 1e-12, numpy.maximum(length, 0.0) / numpy.maximum(shrinks, 1e-12),
                                numpy.inf)
            soonest = float(lasts.min())
            if soonest > size - moved:
                break
            place = place + speed * soonest
            moved += soonest
            stays = lasts > soonest + 1e-12 * max(size, 1e-300)
            if stays.sum() < 3:
                return rows, bends
            # A corner with an edge of the ring's own beside it that was still there turns with it.
            turns = (~stays | numpy.roll(~stays, 1))[owner] & ~(gone & numpy.roll(gone, 1))
            gone[left[~stays]] = True
            # The corner after an edge that is gone is the corner before it.
            keeps = numpy.roll(stays, 1)
            named = numpy.cumsum(keeps) - 1
            owner = named[owner] % keeps.sum()
            # And the edge it goes on with is the first after it that is not.
            edges = numpy.flatnonzero(stays)
            goes_on = edges[numpy.searchsorted(edges, numpy.flatnonzero(keeps)) % len(edges)]
            place, along, left = place[keeps], along[goes_on], left[goes_on]
            for corner, point in zip(numpy.flatnonzero(turns).tolist(), map(tuple, place[owner[turns]].tolist())):
                bends.setdefault(corner, []).append((moved, point))
        place = place + speed * (size - moved)
        moved = size
        rows.append(place[owner])
    return rows, bends


def _speeds(along: numpy.ndarray, earlier: numpy.ndarray) -> numpy.ndarray:
    """How a corner between two sides moves as both move toward the inside at a speed of 1."""
    inward = numpy.stack([-along[:, 1] - earlier[:, 1], along[:, 0] + earlier[:, 0]], axis=1)
    return inward / numpy.maximum(1.0 + (along * earlier).sum(axis=1), 1e-9)[:, None]


#: Shares of an outline's size: the longest line a neck is cut along, how little such a neck has to be drawn in by to
#: close, how little a hole has to be to be none, and how near one corner is to the next to be the same.
NECK, CLOSES, SPECK, SAME = 1.0 / 200.0, 1.0 / 1000.0, 1.0 / 10000.0, 1.0 / 20000.0


class _Cut(NamedTuple):
    """A line across a neck: from a corner to a place on the side it runs into as rings are drawn in."""

    side: int
    corner: tuple[float, float]
    place: tuple[float, float]


def _parted(rings: list[numpy.ndarray]) -> list[numpy.ndarray]:
    """Rings cut in two at every neck so narrow that it holds the parts beside it to next to nothing.

    Petals that meet at one point overlap there by what lines stray from
    curves and curves from each other, and one size for every ring would be
    the overlap's. Each part is a ring by itself, with a side along the
    cut, and the outline stays where it is. What is left between two cuts
    and is itself no more than a neck is left out.
    """
    size = float(numpy.ptp(numpy.concatenate(rings), axis=0).max())
    narrow = size * CLOSES
    done: list[numpy.ndarray] = []
    waiting = [[_spaced(ring, size * SAME) for ring in rings
                if not _crumb(ring if _area(ring) > 0.0 else ring[::-1], size, size * SPECK)]]
    while waiting:
        body = waiting.pop()
        parents = _parents(body)
        for part in dict.fromkeys(parents):
            group = [ring for ring, holder in zip(body, parents) if holder == part]
            drawn = [row for ring in group for row in _drawn_in(ring, [narrow])]
            cuts = [] if len(drawn) == len(group) and _room(group, list(map(_corners, drawn))) else _cuts(group, size)
            if cuts:
                ends = _dead_ends(_cut(group, cuts), cuts, narrow)
                cuts = [cut for cut in cuts if cut not in ends]
            if cuts:
                waiting.append([ring for ring in _cut(group, cuts)
                                if _area(ring) < 0.0 or not _crumb(ring, size, narrow)])
            else:
                done += group
    # An outline that is no more than necks and crumbs all over stays what it is.
    whole = numpy.concatenate(rings)
    left = numpy.concatenate(done or [whole[:1]])
    apart = numpy.abs([left.min(axis=0) - whole.min(axis=0), left.max(axis=0) - whole.max(axis=0)]).max()
    return done if apart <= narrow else rings


def _cut(rings: list[numpy.ndarray], cuts: list[_Cut]) -> list[numpy.ndarray]:
    """Rings with a side along each cut, one for the part to either side of it."""
    starts = [tuple(point) for ring in rings for point in ring.tolist()]
    ends = [tuple(point) for ring in rings for point in numpy.roll(ring, -1, axis=0).tolist()]
    places: dict[int, set[tuple[float, float]]] = {}
    for side, _, place in cuts:
        places.setdefault(side, set()).add(place)
    lines = []
    for side, (start, end) in enumerate(zip(starts, ends)):
        between = sorted(places.get(side, set()) - {start, end}, key=lambda place: math.dist(start, place))
        lines += zip([start, *between], [*between, end])
    for _, corner, place in cuts:
        lines += [(corner, place), (place, corner)]
    begin, stop = numpy.array(lines).transpose(1, 0, 2)
    return [ring for ring in _chained(begin, stop) if len(ring) > 2]


def _dead_ends(pieces: list[numpy.ndarray], cuts: list[_Cut], narrow: float) -> set[_Cut]:
    """The cuts that do no more than take off a tip: as it is drawn in it is gone before its two sides meet.

    What is no longer than ``narrow`` is no tip, and its cut stays.
    """
    ways = {way: cut for cut in cuts for way in ((cut.corner, cut.place), (cut.place, cut.corner))}
    beside: dict[_Cut, list[int]] = {cut: [] for cut in cuts}
    held: list[set[_Cut]] = []
    for index, piece in enumerate(pieces):
        points = [tuple(point) for point in piece.tolist()]
        held.append({ways[way] for way in zip(points, [*points[1:], points[0]]) if way in ways})
        for cut in held[-1]:
            beside[cut].append(index)
    thin = [bool(_area(piece) > 0.0 and numpy.ptp(piece, axis=0).max() > narrow)
            and not any(_area(inner) > 0.0 for inner in _drawn_in(piece, [narrow])) for piece in pieces]
    ends: set[_Cut] = set()
    tips = [index for index, cuts_held in enumerate(held) if thin[index] and len(cuts_held) == 1]
    while tips:
        for cut in held[tips.pop()] - ends:
            ends.add(cut)
            # What the tip is given back to may be the rest of a longer one.
            tips += [index for index in beside[cut] if thin[index] and len(held[index] - ends) == 1]
    return ends


def _crumb(ring: numpy.ndarray, size: float, narrow: float) -> bool:
    """Whether a ring round a part is no longer than a neck and has nothing left of it drawn in by ``narrow``."""
    return bool(numpy.ptp(ring, axis=0).max() <= 2.0 * size * NECK) and not any(
        _area(inner) > 0.0 for inner in _drawn_in(ring, [narrow]))


def _spaced(ring: numpy.ndarray, apart: float) -> numpy.ndarray:
    """A ring without the corners that stand nearer than ``apart`` to the one before."""
    if (numpy.hypot(*(ring - numpy.roll(ring, 1, axis=0)).T) > apart).all():
        return ring
    kept = [ring[0]]
    for corner in ring[1:]:
        if math.dist(corner, kept[-1]) > apart:
            kept.append(corner)
    if len(kept) > 1 and math.dist(kept[-1], kept[0]) <= apart:
        kept.pop()
    return numpy.array(kept) if len(kept) > 2 else ring


def _cuts(rings: list[numpy.ndarray], size: float) -> list[_Cut]:
    """Where corners of rings drawn in run into a side across a neck, each where it does first."""
    starts = numpy.concatenate(rings)
    ends = numpy.concatenate([numpy.roll(ring, -1, axis=0) for ring in rings])
    before = numpy.concatenate([numpy.roll(numpy.arange(len(ring)), 1) for ring in rings])
    first = numpy.repeat(numpy.cumsum([0, *(len(ring) for ring in rings[:-1])]), [len(ring) for ring in rings])
    before += first
    after = numpy.empty_like(before)
    after[before] = numpy.arange(len(before))
    along = _unit(ends - starts)
    length = numpy.hypot(*(ends - starts).T)
    inward = numpy.stack([-along[:, 1], along[:, 0]], axis=1)
    speed = _speeds(along, along[before])
    dents = numpy.flatnonzero(_cross(along[before], along) < -1e-9)
    found: list[tuple[float, int, int, tuple[float, float]]] = []
    for at in range(0, len(dents), ROWS):
        corner = dents[at:at + ROWS]
        between = starts[corner][:, None] - starts
        away = _cross(along, between)
        closing = 1.0 - speed[corner] @ inward.T
        time = away / numpy.where(closing > 1e-9, closing, 1.0)
        near = (closing > 1e-9) & (away >= 0.0) & (time <= size * CLOSES)
        near &= (starts != starts[corner][:, None]).any(axis=2) & (ends != starts[corner][:, None]).any(axis=2)
        row, edge = numpy.nonzero(near)
        corner, time = corner[row], time[row, edge]
        reach = ((starts[corner] + speed[corner] * time[:, None] - starts[edge]) * along[edge]).sum(axis=1)
        begins = (speed[edge] * along[edge]).sum(axis=1) * time
        stops = length[edge] + (speed[after[edge]] * along[edge]).sum(axis=1) * time
        slack = size * SAME
        hits = (reach >= begins - slack) & (reach <= stops + slack)
        for each, side, when, far in zip(*(lane[hits].tolist() for lane in (corner, edge, time, reach))):
            place = (starts[side] if far <= slack else ends[side] if far >= length[side] - slack
                     else starts[side] + along[side] * far)
            if math.dist(place, starts[each]) <= size * NECK:
                found.append((when, side, each, tuple(place.tolist())))
    # A side that is there already, as one along an earlier cut to a hole is, is no cut.
    sides = {(tuple(start), tuple(end)) for start, end in zip(starts.tolist(), ends.tolist())}
    cuts: list[_Cut] = []
    for _, side, each, place in sorted(found):
        here = tuple(starts[each].tolist())
        if any(cut.corner == here for cut in cuts) or not sides.isdisjoint(((here, place), (place, here))):
            continue
        lines = numpy.array([[cut.corner, cut.place] for cut in cuts]).reshape(-1, 2, 2)
        if not (_through(here, place, starts, ends) or _through(here, place, lines[:, 0], lines[:, 1])):
            sides.add((here, place))
            cuts.append(_Cut(side, here, place))
    return cuts


def _through(start: tuple[float, float], end: tuple[float, float], starts: numpy.ndarray, ends: numpy.ndarray) -> bool:
    """Whether a line goes through any of others, and not only from one."""
    a, b = numpy.array(start), numpy.array(end)
    one, other = _cross(b - a, starts - a), _cross(b - a, ends - a)
    here, there = _cross(ends - starts, a - starts), _cross(ends - starts, b - starts)
    return bool(((one * other < 0.0) & (here * there < 0.0)).any())


def _fitting(bodies: list[list[numpy.ndarray]], size: float) -> float:
    """The most that every ring can be drawn in by, up to ``size``: within a thousandth of it, and 0 for none."""
    def fitting(sizes: Sequence[float]) -> int:
        """How many of ``sizes``, rising, there is room for."""
        drawn = [[_drawn_in(ring, sizes) for ring in rings] for rings in bodies]
        whole = min(len(rows) for body in drawn for rows in body)
        return bisect.bisect_left(range(whole), True, key=lambda row: not all(
            _room(rings, [_corners(rows[row]) for rows in body]) for rings, body in zip(bodies, drawn)))

    # A ring drawn in by half the way across it has nothing left.
    across = min(float(numpy.ptp(ring, axis=0).min()) for rings in bodies for ring in rings if _area(ring) > 0.0) / 2.0
    if size < across and fitting([size]):
        return size
    size = min(size, across)
    least, most = 0.0, size
    while most - least > max(least / 1000.0, size / 1e6):
        sizes = numpy.linspace(least, most, 17).tolist()
        found = fitting(sizes[1:-1])
        least, most = sizes[found], sizes[found + 1]
    return least


def _corners(ring: numpy.ndarray) -> numpy.ndarray:
    """A ring whose corners that have become one are one."""
    return ring[(ring != numpy.roll(ring, 1, axis=0)).any(axis=1)]


def _room(rings: list[numpy.ndarray], drawn: list[numpy.ndarray]) -> bool:
    """Whether rings drawn in still go round the same parts and holes, and nowhere cross."""
    if any(len(inner) < 3 for inner in drawn):
        return False
    if any(_area(ring) * _area(inner) <= 0.0 for ring, inner in zip(rings, drawn)):
        return False
    if _parents(rings) != _parents(drawn):
        return False
    step = max(float(numpy.ptp(numpy.concatenate(rings), axis=0).max()), 1e-300) / LATTICE
    starts = numpy.concatenate(drawn) / step
    ends = numpy.concatenate([numpy.roll(ring, -1, axis=0) for ring in drawn]) / step
    moves = numpy.hypot(*(ends - starts).T) > 2.0
    return not len(_meetings(starts[moves], ends[moves], 1.0, 1.0)[0])


# -- light on a line's two sides ---------------------------------------------


def _facing(line: numpy.ndarray, closed: bool, crease: float) -> tuple[numpy.ndarray, numpy.ndarray]:
    """The way each edge of a line faces, to the right of the way it runs, at its start and at its end.

    Two edges that turn by no more than ``crease`` face one way where they
    meet, the longer counting for more.
    """
    along = (numpy.roll(line, -1, axis=0) - line)[:None if closed else -1]
    outward = numpy.stack([along[:, 1], -along[:, 0]], axis=1)
    unit = _unit(outward)
    earlier, later = numpy.roll(outward, 1, axis=0), numpy.roll(outward, -1, axis=0)
    smooth = (unit * numpy.roll(unit, 1, axis=0)).sum(axis=1) >= math.cos(min(crease, math.pi)) - 1e-9
    if not closed:
        smooth[0] = False
    begins = numpy.where(smooth[:, None], _unit(outward + earlier), unit)
    ends = numpy.where(numpy.roll(smooth, -1)[:, None], _unit(outward + later), unit)
    return begins, ends


def _unit(vectors: numpy.ndarray) -> numpy.ndarray:
    length = numpy.sqrt((vectors * vectors).sum(axis=-1, keepdims=True))
    return vectors / numpy.where(length > 0.0, length, 1.0)


# -- extruding ---------------------------------------------------------------


@lru_cache(maxsize=64)
def _extruded(written: str, depth: float, size: float, thickness: float | None, segments: int, fill_rule: str,
              parts: frozenset[str], crease: float, tolerance: float | None) -> Mesh:
    bodies = _bodies(_contours(written, tolerance), fill_rule)
    if not bodies:
        raise ValueError("a path that is extruded encloses something, and this one encloses nothing")
    if size > 0.0:
        bodies = [_parted(rings) for rings in bodies]
        size = _fitting(bodies, size)
    # Faces that do not stand in from the outline have no turn between them and the walls to take any of the depth.
    thickness = min(size if thickness is None else thickness, depth / 2.0) if size > 0.0 else 0.0
    steps = [math.pi / 2.0 * step / segments for step in range(segments + 1)] if size > 0.0 else [math.pi / 2.0]
    insets = [size * (1.0 - math.sin(step)) for step in steps]
    every = numpy.concatenate([ring for rings in bodies for ring in rings])
    left, bottom = every.min(axis=0)
    width, height = every.max(axis=0) - (left, bottom)
    drawn, flats = [], []
    for rings in bodies:
        ways = [_drawn_through(ring, insets[::-1]) if size > 0.0 else ([ring], {}) for ring in rings]
        drawn += zip(rings, ways)
        if "front" in parts or "back" in parts:
            faces = [_corners(rows[-1]) for rows, _ in ways]
            flats.append(numpy.concatenate(faces)[_filled(faces)])
    made: list[Corners] = []
    if flats:
        flat = numpy.concatenate(flats)
        u, v = (flat[..., 0] - left) / width, 1.0 - (flat[..., 1] - bottom) / height
        for part, way in (("front", 1), ("back", -1)):
            if part in parts:
                # From behind, left and right change places, and so does the way round a triangle.
                points = numpy.concatenate([flat, numpy.full((*flat.shape[:2], 1), way * depth / 2.0)], axis=2)
                texture = numpy.stack([u if way > 0 else 1.0 - u, v], axis=2)
                made.append((points[:, ::way], numpy.broadcast_to((0.0, 0.0, float(way)), points.shape),
                             texture[:, ::way]))
    if "sides" in parts and depth > 0.0:
        lanes = _lanes(steps, size, thickness, depth)
        for ring, (rows, bends) in drawn:
            begins, ends = _facing(ring, True, crease)
            lengths = numpy.hypot(*(numpy.roll(ring, -1, axis=0) - ring).T)
            around = numpy.concatenate([[0.0], numpy.cumsum(lengths)]) / lengths.sum()
            bands = _bent(ring, rows, bends, insets[::-1])
            for front, back in lanes:
                bent, straight = bands.get(len(rows) - 1 - max(front[0], back[0]), (None, slice(None)))
                if bent is not None and front[0] != back[0]:
                    made.append(_turned(bent, (begins, ends), around, front, back))
                else:
                    straight = slice(None)
                (a, d), (b, c) = (
                    [(_beside(points, z), _beside(facing * out, forward), _beside(u[:, None], v))
                     for points, facing, u in ((rows[-1 - row], begins, around[:-1]),
                                               (numpy.roll(rows[-1 - row], -1, axis=0), ends, around[1:]))]
                    for row, z, out, forward, v in (front, back))
                made += _halves(*([lane[straight] for lane in corner] for corner in (a, b, c, d)))
    if not made:
        raise ValueError("an extrusion with no depth has no sides")
    return _made(made)


class _Bent(NamedTuple):
    """Triangles of a bevel's band, anticlockwise as the front sees them: a row a corner, three rows a triangle."""

    #: The edge of the ring the face is on, and 0 at the start of the edge and 1 at its end.
    edge: numpy.ndarray
    end: numpy.ndarray
    #: How far each is from the outer side of the band to the inner one, and where it is.
    share: numpy.ndarray
    points: numpy.ndarray


def _bent(ring: numpy.ndarray, rows: list[numpy.ndarray], bends: _Bends,
          sizes: Sequence[float]) -> dict[int, tuple[_Bent, numpy.ndarray]]:
    """The faces between two rows that have a corner turning on its way, by the outer row, and which edges have none.

    Such a face has more than four corners, or three where its edge is gone
    on the way. A line straight from one row to the next would leave the
    slope there and fold the bevel over.
    """
    count = len(ring)
    along = _unit(numpy.roll(ring, -1, axis=0) - ring)
    turned = sorted({edge % count for corner in bends for edge in (corner - 1, corner)})
    bands = {}
    for row, (low, high) in enumerate(zip(sizes[:len(rows)], sizes[1:len(rows)])):
        found, straight = [], numpy.ones(count, bool)
        for edge in turned:
            ways = [bends.get(corner, []) for corner in (edge, (edge + 1) % count)]
            both = set(ways[0]) & set(ways[1])
            closes = min((size for size, _ in both), default=math.inf)
            if closes <= low or not any(low < size < high for way in ways for size, _ in way):
                continue
            straight[edge] = False
            sides = []
            for end, way in enumerate(ways):
                corner = (edge + end) % count
                side = [(end, (size - low) / (high - low), point) for size, point in way if low < size < min(high, closes)]
                side.insert(0, (end, 0.0, tuple(rows[row][corner].tolist())))
                if closes > high:
                    side.append((end, 1.0, tuple(rows[row + 1][corner].tolist())))
                sides.append(side)
            if closes <= high:
                sides[1] += [(1, (closes - low) / (high - low), point) for size, point in ways[1] if size == closes][:1]
            face = [*sides[1], *reversed(sides[0])]
            face = [each for each, before in zip(face, [face[-1], *face]) if each[2] != before[2]]
            if len(face) < 3:
                continue
            places = numpy.array([point for *_, point in face])
            seen = numpy.stack([(places - ring[edge]) @ along[edge], [share for _, share, _ in face]], axis=1)
            triangles = _ears(seen, list(range(len(face)))) if len(face) > 3 else [(0, 1, 2)]
            if len(triangles) < len(face) - 2:
                # All that is left is on one line, and closes the face all the same.
                triangles = [(0, middle, middle + 1) for middle in range(1, len(face) - 1)]
            found += [(edge, *face[corner]) for triangle in triangles for corner in triangle]
        if found:
            edges, ends, shares, points = zip(*found)
            bands[row] = (_Bent(numpy.array(edges), numpy.array(ends), numpy.array(shares), numpy.array(points)), straight)
    return bands


def _turned(bent: _Bent, facing: tuple[numpy.ndarray, numpy.ndarray], around: numpy.ndarray, front: Rim,
            back: Rim) -> Corners:
    """Faces with turning corners set in a band of wall, which goes from its front edge to its back one."""
    inner, outer = (front, back) if front[0] < back[0] else (back, front)
    share = bent.share[:, None]
    z, out, forward, v = (share * numpy.array(near) + (1.0 - share) * numpy.array(far)
                          for near, far in zip(inner[1:], outer[1:]))
    outward = numpy.where(bent.end[:, None] == 0, facing[0][bent.edge], facing[1][bent.edge])
    lanes = (numpy.concatenate([bent.points, z], axis=1), _unit(numpy.concatenate([outward * out, forward], axis=1)),
             numpy.concatenate([around[bent.edge + bent.end][:, None], v], axis=1))
    # On the back they are seen from the other side.
    return tuple(lane.reshape(-1, 3, lane.shape[1])[:, ::1 if inner is front else -1] for lane in lanes)


def _beside(rows: numpy.ndarray, value: float) -> numpy.ndarray:
    """Rows with one more number at the end of each."""
    return numpy.concatenate([rows, numpy.full((len(rows), 1), value)], axis=1)


#: One edge of a band of wall: its step of the bevel, its z, how far it faces out and forward, and its place down a
#: texture.
Rim: TypeAlias = tuple[int, float, float, float, float]


def _lanes(steps: list[float], size: float, thickness: float, depth: float) -> list[tuple[Rim, Rim]]:
    """The bands of wall from the front face to the back one, each by its front edge and its back one."""
    half = depth / 2.0
    # The bevel's section, front to outline: how far in it stands, its z and the way it faces.
    section = [(index, size * (1.0 - math.sin(step)), half - thickness * (1.0 - math.cos(step)),
                math.sin(step) * thickness, math.cos(step) * size) for index, step in enumerate(steps)]
    # The turn ends where the wall begins to the last digit, so that two turns that meet in the middle share their edge.
    index, inset, _, *facing = section[-1]
    section[-1] = (index, inset, half - thickness, *facing)
    bands = []
    for (first, inset, z, *facing), (second, outer, below, *faces) in zip(section, section[1:]):
        if len(steps) == 2:
            facing = faces = [thickness, size]
        bands.append(((first, z, *facing), (second, below, *faces), math.hypot(outer - inset, below - z)))
    last = len(steps) - 1
    wall = half - thickness
    if wall > 0.0:
        bands.append(((last, wall, 1.0, 0.0), (last, -wall, 1.0, 0.0), 2.0 * wall))
    bands += [((below[0], -below[1], below[2], -below[3]), (above[0], -above[1], above[2], -above[3]), length)
              for above, below, length in reversed(bands) if length and above[0] != below[0]]
    total = sum(length for *_, length in bands)
    lanes, passed = [], 0.0
    for front, back, length in bands:
        rims = []
        for (row, z, out, forward), at in ((front, passed), (back, passed + length)):
            whole = math.hypot(out, forward)
            rims.append((row, z, out / whole, forward / whole, at / total))
        passed += length
        lanes.append((rims[0], rims[1]))
    return lanes


# -- turning -----------------------------------------------------------------


@lru_cache(maxsize=64)
def _lathed(profile: str | tuple[tuple[float, float], ...], segments: int, start: float, end: float, crease: float,
            tolerance: float | None) -> Mesh:
    if isinstance(profile, str):
        contours = _contours(profile, tolerance)
        line, closed, _ = contours[0] if contours else (numpy.empty((0, 2)), False, 0.0)
    else:
        line, closed = numpy.array(profile, float).reshape(-1, 2), False
    if len(line) > 3 and (line[0] == line[-1]).all():
        line, closed = line[:-1], True
    line = line[numpy.append(True, (line[1:] != line[:-1]).any(axis=1))] if len(line) else line
    if len(line) < 2 or not numpy.isfinite(line).all():
        raise ValueError("a lathe turns a profile of at least two points")
    # A radius that is nothing but rounding is a point of the axis.
    line = numpy.where(numpy.abs(line) < 1e-9 * numpy.abs(line).max(), 0.0, line)
    if line[:, 0].min() < 0.0:
        raise ValueError("a lathe's profile stands to one side of its axis: no radius is less than 0")
    # Closed along the axis, a profile that has its outside on its right goes round anticlockwise.
    ends = numpy.empty((0, 2)) if closed else numpy.array([(0.0, line[-1, 1]), (0.0, line[0, 1])])
    if _area(numpy.concatenate([line, ends])) < 0.0:
        line = line[::-1]
    begins, stops = _facing(line, closed, crease)
    later = numpy.roll(line, -1, axis=0)[:len(begins)]
    earlier = line[:len(begins)]
    lengths = numpy.concatenate([[0.0], numpy.cumsum(numpy.hypot(*(later - earlier).T))])
    down = 1.0 - lengths / lengths[-1]
    angles = numpy.linspace(start, end, segments + 1)
    turn = (end - start) / segments
    whole = abs(end - start - math.tau) < 1e-9
    sines, cosines = numpy.sin(angles), numpy.cos(angles)
    if whole:
        sines[-1], cosines[-1] = sines[0], cosines[0]
    # Past a crease each side is flat: it faces the way its middle does, and the profile seen there is nearer the axis.
    flat = turn > crease + 1e-9
    middle = (angles[:-1] + angles[1:]) / 2.0

    def edge(side: int, points: numpy.ndarray, facing: numpy.ndarray, v: numpy.ndarray) -> Corners:
        """The points of one side of every quad and one end of every edge of the profile, a row an edge."""
        column = slice(side, segments + side)
        sine, cosine = sines[column], cosines[column]
        lit, across = (numpy.sin(middle), numpy.cos(middle)) if flat else (sine, cosine)
        climbs = facing[:, 1:] * (math.cos(turn / 2.0) if flat else 1.0)
        radius, height = points[:, :1], numpy.broadcast_to(points[:, 1:], (len(points), segments))
        return (numpy.stack([radius * sine, height, radius * cosine], axis=2),
                _unit(numpy.stack([facing[:, :1] * lit, numpy.broadcast_to(climbs, height.shape),
                                   facing[:, :1] * across], axis=2)),
                numpy.stack(numpy.broadcast_arrays(numpy.linspace(0.0, 1.0, segments + 1)[column], v[:, None]), axis=2))

    a, b = edge(0, earlier, begins, down[:-1]), edge(1, earlier, begins, down[:-1])
    d, c = edge(0, later, stops, down[1:]), edge(1, later, stops, down[1:])
    return _made(_halves(a, b, c, d))


@lru_cache(maxsize=64)
def _superellipsoid(radii: tuple[float, float, float], exponent: float, columns: int, rows: int) -> Mesh:
    down, around = numpy.linspace(0.0, math.pi, rows + 1), numpy.linspace(-math.pi, math.pi, columns + 1)

    def raised(values: numpy.ndarray, power: float) -> numpy.ndarray:
        # What is nothing but rounding would be something once it is raised to a small power.
        values = numpy.where(numpy.abs(values) < 1e-12, 0.0, values)
        return numpy.sign(values) * numpy.abs(values) ** power

    level, height = raised(numpy.sin(down), 2.0 / exponent), raised(numpy.cos(down), 2.0 / exponent)
    side, front = raised(numpy.sin(around), 2.0 / exponent), raised(numpy.cos(around), 2.0 / exponent)
    # Where each point is along each radius, from -1 to 1.
    shares = numpy.stack([level[:, None] * side, numpy.broadcast_to(height[:, None], (rows + 1, columns + 1)),
                          level[:, None] * front], axis=2)
    points, facing = shares * radii, _unit(raised(shares, exponent - 1.0) / radii)
    u, v = numpy.meshgrid(numpy.linspace(0.0, 1.0, columns + 1), numpy.linspace(0.0, 1.0, rows + 1))
    lanes = (points, facing, numpy.stack([u, v], axis=2))
    a, b, c, d = (tuple(lane[below:rows + below, right:columns + right] for lane in lanes)
                  for below, right in ((1, 0), (1, 1), (0, 1), (0, 0)))
    return _made(_halves(a, b, c, d))


# -- a mesh of triangles -----------------------------------------------------

#: Points, the way each faces and where on a texture it is: a row a corner.
Corners: TypeAlias = "tuple[numpy.ndarray, numpy.ndarray, numpy.ndarray]"


def _same(rows: numpy.ndarray) -> tuple[numpy.ndarray, numpy.ndarray]:
    """The first of each row that differs from those before it, and which of them every row is."""
    rows = numpy.ascontiguousarray(rows + 0.0)
    width, data = rows.itemsize * rows.shape[1], rows.tobytes()
    seen: dict[bytes, int] = {}
    which = numpy.fromiter((seen.setdefault(data[at:at + width], len(seen)) for at in range(0, len(data), width)),
                           int, len(rows))
    first = numpy.empty(len(seen), int)
    first[which[::-1]] = numpy.arange(len(rows))[::-1]
    return first, which


def _apart(corners: numpy.ndarray) -> numpy.ndarray:
    """Which triangles have three corners in three places."""
    return ((corners != numpy.roll(corners, 1, axis=1)).any(axis=2)).all(axis=1)


def _halves(a: Corners, b: Corners, c: Corners, d: Corners) -> list[Corners]:
    """The two triangles of each four-sided piece, given its corners anticlockwise."""
    return [tuple(numpy.stack(lanes, axis=-2).reshape(-1, 3, lanes[0].shape[-1])  # type: ignore[misc]
                  for lanes in zip(*three)) for three in ((a, b, c), (a, c, d))]


def _made(triangles: list[Corners]) -> Mesh:
    """A mesh of triangles given corner by corner, a point for each corner that differs from the others."""
    rows = numpy.concatenate([numpy.concatenate(lanes, axis=2) for lanes in triangles]).astype("f4")
    rows = rows[_apart(rows[..., :3])].reshape(-1, 8)
    first, which = _same(rows)
    rows = rows[first]
    try:
        return _mesh(rows[:, :3], which, rows[:, 3:6], rows[:, 6:])
    except _Refused as problem:
        raise ValueError(f"what this makes {problem}") from None


def _mesh(positions: numpy.ndarray, indices: numpy.ndarray, normals: numpy.ndarray, uvs: numpy.ndarray) -> Mesh:
    """A mesh of what was made or read, which has something to see and nothing that is at no number."""
    if not len(indices) or not _apart(positions[indices].reshape(-1, 3, 3)).any():
        raise _Refused("holds no triangles")
    for name, lane in (("point", positions), ("normal", normals), ("texture coordinate", uvs)):
        if not numpy.isfinite(lane.astype("f4")).all():
            raise _Refused(f"has a {name} that is not a number")
    return Mesh.triangles(positions.tolist(), indices.tolist(), normals.tolist(), uvs.tolist())


# -- meshes from files -------------------------------------------------------


class _Refused(Exception):
    """What a mesh or the file it is read from holds that this does not take."""


@dataclass(frozen=True, eq=False)
class _Surface:
    """Triangles as a file gives them: three places a row in its points."""

    positions: numpy.ndarray
    triangles: numpy.ndarray
    normals: numpy.ndarray | None = None
    uvs: numpy.ndarray | None = None

    def check(self) -> None:
        if self.triangles.min() < 0 or self.triangles.max() >= len(self.positions):
            raise ValueError(f"a triangle has a corner that is none of its {len(self.positions)} points")
        if not numpy.isfinite(self.positions).all():
            raise ValueError("a point is not at a number")
        for lane in (self.normals, self.uvs):
            if lane is not None and len(lane) != len(self.positions):
                raise ValueError(f"{len(self.positions)} points are given {len(lane)} normals or texture coordinates")

    def lit(self, crease: float) -> "_Surface":
        """The same triangles with a normal a point: the file's, or by how the faces round each point meet."""
        if self.normals is not None:
            normals = _unit(self.normals.astype(float))
            if numpy.isfinite(normals).all() and (numpy.abs(normals).max(axis=1) > 0.0).all():
                return replace(self, normals=normals)
        corners = self.positions[self.triangles]
        whole = _apart(corners)
        corners, triangles = corners[whole], self.triangles[whole]
        normals = _creased(corners, crease)
        uvs = numpy.zeros((len(triangles), 3, 2)) if self.uvs is None else self.uvs[triangles]
        first, which = _same(numpy.concatenate([corners, normals, uvs], axis=2).reshape(-1, 8).astype("f4"))
        return _Surface(corners.reshape(-1, 3)[first], which.reshape(-1, 3), normals.reshape(-1, 3)[first],
                        uvs.reshape(-1, 2)[first])


def _creased(corners: numpy.ndarray, crease: float) -> numpy.ndarray:
    """A normal for each corner of each triangle: the way the faces there face that meet its own within ``crease``.

    A face counts by its area and by how wide it is at the corner, so how
    a flat side was cut into triangles does not show.
    """
    if not len(corners):
        return corners
    ahead, behind = numpy.roll(corners, -1, axis=1) - corners, numpy.roll(corners, 1, axis=1) - corners
    face = numpy.cross(ahead[:, 0], behind[:, 0])
    facing = numpy.repeat(_unit(face), 3, axis=0)
    wide = numpy.arccos(numpy.clip((_unit(ahead) * _unit(behind)).sum(axis=2), -1.0, 1.0))
    counts = (numpy.repeat(face, 3, axis=0) * wide.reshape(-1, 1))
    _, place = _same(corners.reshape(-1, 3))
    meeting = numpy.argsort(place, kind="stable")
    many = numpy.bincount(place)
    begins = (numpy.cumsum(many) - many)[place]
    many = many[place]
    least = math.cos(min(crease, math.pi)) - 1e-6
    normals = numpy.empty((len(place), 3))
    # As many corners at a time as keep the pairs they make to what is quickly held.
    limits = numpy.searchsorted(numpy.cumsum(many), numpy.arange(0, many.sum(), 1 << 20))
    for first, last in zip(limits, [*limits[1:], len(place)]):
        if first == last:
            continue
        run = many[first:last]
        own = numpy.repeat(numpy.arange(last - first), run)
        nth = numpy.arange(len(own)) - numpy.repeat(numpy.cumsum(run) - run, run)
        other = meeting[begins[first:last][own] + nth]
        agrees = (facing[first + own] * facing[other]).sum(axis=1) >= least
        for axis in range(3):
            normals[first:last, axis] = numpy.bincount(own[agrees], counts[other[agrees], axis], last - first)
    normals = _unit(normals)
    normals[(normals == 0.0).all(axis=1)] = (0.0, 0.0, 1.0)
    return normals.reshape(corners.shape)


def _joined(surfaces: list[_Surface], size: float | None, crease: float) -> Mesh:
    """Surfaces as one mesh."""
    if not surfaces:
        raise _Refused("holds no triangles")
    surfaces = [surface.lit(crease) for surface in surfaces]
    first = numpy.cumsum([0, *(len(surface.positions) for surface in surfaces)])
    positions = numpy.concatenate([surface.positions for surface in surfaces]).astype(float)
    if size is not None:
        used = positions[numpy.concatenate([surface.triangles.ravel() + start
                                            for surface, start in zip(surfaces, first)])]
        low, high = used.min(axis=0), used.max(axis=0)
        positions = (positions - (low + high) / 2.0) * (size / max(float((high - low).max()), 1e-300))
    uvs = [numpy.zeros((len(surface.positions), 2)) if surface.uvs is None else surface.uvs for surface in surfaces]
    return _mesh(
        positions,
        numpy.concatenate([surface.triangles.ravel() + start for surface, start in zip(surfaces, first)]),
        numpy.concatenate([surface.normals for surface in surfaces]),
        numpy.concatenate(uvs))


def _polygons(points: numpy.ndarray, counts: numpy.ndarray) -> numpy.ndarray:
    """Triangles of polygons given corner by corner, one after another, as places among the corners."""
    begins = numpy.cumsum(counts) - counts
    found = [numpy.empty((0, 3), int)]
    for count in numpy.unique(counts):
        if count < 3:
            continue
        corners = begins[counts == count][:, None] + numpy.arange(count)
        if count > 3:
            polygon = points[corners] - points[corners[:, :1]]
            normal = numpy.cross(polygon, numpy.roll(polygon, -1, axis=1)).sum(axis=1)
            along = numpy.roll(polygon, -1, axis=1) - polygon
            turns = (numpy.cross(numpy.roll(along, 1, axis=1), along) * normal[:, None]).sum(axis=2)
            dented = (turns < 0.0).any(axis=1)
            for each in numpy.flatnonzero(dented):
                # Seen along its own normal, a polygon is flat and runs anticlockwise.
                across = numpy.cross(numpy.eye(3)[numpy.abs(normal[each]).argmin()], normal[each])
                flat = polygon[each] @ numpy.stack([_unit(across), _unit(numpy.cross(normal[each], across))], axis=1)
                found.append(corners[each][numpy.array(_ears(flat, list(range(count))), int).reshape(-1, 3)])
            corners = corners[~dented]
        found += [corners[:, [0, step, step + 1]] for step in range(1, count - 1)]
    return numpy.concatenate(found)


# OBJ.


def _obj(data: bytes, folder: File) -> list[_Surface]:
    lanes: dict[str, list[list[float]]] = {"v": [], "vt": [], "vn": []}
    counts: list[int] = []
    corners: list[tuple[int, int, int]] = []
    for line in data.decode("utf-8", "replace").replace("\\\r\n", " ").replace("\\\n", " ").splitlines():
        words = line.split("#", 1)[0].split()
        if not words:
            continue
        if words[0] in lanes:
            lanes[words[0]].append([float(word) for word in words[1:4]])
        elif words[0] == "f":
            counts.append(len(words) - 1)
            for word in words[1:]:
                named = [int(part) if part else 0 for part in word.split("/")] + [0, 0]
                corners.append(tuple(  # type: ignore[arg-type]
                    # A corner counts from 1, or back from the last given so far; 0 stands for none.
                    each - 1 if each > 0 else each + len(lane) if each < 0 else -1
                    for each, lane in zip(named, lanes.values())))
        elif words[0] in ("curv", "curv2", "surf"):
            raise _Refused("holds curved surfaces, and only polygons are read from an .obj")
    if not corners:
        return []
    index = numpy.array(corners)
    positions = numpy.array([(*point, 0.0, 0.0)[:3] for point in lanes["v"]], float).reshape(-1, 3)
    if index[:, 0].min() < 0 or any(index[:, at].max() >= len(lane) for at, lane in enumerate(lanes.values())):
        raise ValueError("a face has a corner that was not given")
    points = positions[index[:, 0]]
    triangles = _polygons(points, numpy.array(counts))
    normals = uvs = None
    if (index[:, 2] >= 0).all():
        normals = numpy.array(lanes["vn"], float)[index[:, 2]]
    if (index[:, 1] >= 0).any():
        across = numpy.array([(*pair, 0.0)[:2] for pair in lanes["vt"]], float)
        uvs = numpy.where(index[:, 1:2] >= 0, across[index[:, 1]] * (1.0, -1.0) + (0.0, 1.0), 0.0)
    given = [points] + [lane for lane in (normals, uvs) if lane is not None]
    first, which = _same(numpy.concatenate(given, axis=1))
    return [_Surface(points[first], which[triangles], None if normals is None else normals[first],
                     None if uvs is None else uvs[first])]


# STL.


def _stl(data: bytes, folder: File) -> list[_Surface]:
    count = struct.unpack_from("<I", data, 80)[0] if len(data) >= 84 else -1
    if len(data) == 84 + 50 * count:
        facets = numpy.frombuffer(data, [("numbers", "<f4", (4, 3)), ("spare", "<u2")], count, 84)
        points = facets["numbers"][:, 1:].reshape(-1, 3)
    elif data.lstrip()[:5].lower() == b"solid":
        words = re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data, re.I)
        points = numpy.array([[float(word) for word in each] for each in words], float).reshape(-1, 3)
        if len(points) % 3:
            raise ValueError("its last facet is cut short")
    else:
        raise ValueError("it is as long as no number of facets")
    if not len(points):
        return []
    first, which = _same(points)
    return [_Surface(points[first].astype(float), which.reshape(-1, 3))]


# PLY.

#: The number each of PLY's names for a type stands for.
SCALARS = {name: kind for names, kind in (
    ("char int8", "i1"), ("uchar uint8", "u1"), ("short int16", "i2"), ("ushort uint16", "u2"), ("int int32", "i4"),
    ("uint uint32", "u4"), ("float float32", "f4"), ("double float64", "f8")) for name in names.split()}


def _ply(data: bytes, folder: File) -> list[_Surface]:
    head = re.match(rb"ply\r?\n.*?\nend_header[ \t]*\r?\n", data, re.S)
    if head is None:
        raise ValueError("it has no header")
    form, elements = "", []
    for line in head[0].decode("ascii", "replace").splitlines():
        words = line.split()
        if words[:1] == ["format"]:
            form = words[1]
        elif words[:1] == ["element"]:
            elements.append((words[1], int(words[2]), []))
        elif words[:1] == ["property"]:
            # A list is how many there are, then each of them.
            elements[-1][2].append((words[-1], *(SCALARS[word] for word in words[1:-1] if word != "list")))
    if form == "ascii":
        lines = [line.split() for line in data[head.end():].splitlines() if line.strip()]
    elif form not in ("binary_little_endian", "binary_big_endian"):
        raise _Refused(f"is a PLY of the format '{form}', which is not one of PLY's")
    order, at, found = "<" if form == "binary_little_endian" else ">", head.end(), {}
    for name, count, properties in elements:
        if form == "ascii":
            if len(lines) < at - head.end() + count:
                raise ValueError(f"it ends before the last {name}")
            rows = lines[at - head.end():at - head.end() + count]
            found[name] = _ply_rows(rows, properties)
            at += count
        else:
            found[name], at = _ply_bytes(data, at, order, count, properties)
    if "tristrips" in found:
        raise _Refused("holds its triangles as strips, which are not read from a .ply")
    vertex, face = found.get("vertex", {}), found.get("face", {})
    corners = face.get("vertex_indices", face.get("vertex_index"))
    if corners is None:
        raise _Refused("holds points and no faces")
    counts, index = corners
    positions = numpy.stack([vertex[axis] for axis in "xyz"], axis=1).astype(float)
    index = index.astype(int)
    if len(index) and (index.min() < 0 or index.max() >= len(positions)):
        raise ValueError("a face has a corner that was not given")
    normals = uvs = None
    if "nx" in vertex:
        normals = numpy.stack([vertex[axis] for axis in ("nx", "ny", "nz")], axis=1)
    for across, up in (("u", "v"), ("s", "t"), ("texture_u", "texture_v")):
        if across in vertex:
            uvs = numpy.stack([vertex[across], 1.0 - vertex[up]], axis=1)
    return [_Surface(positions, index[_polygons(positions[index], counts)], normals, uvs)]


def _ply_rows(rows: list[list[bytes]], properties: list[tuple[str, ...]]) -> dict[str, Any]:
    """An element's properties from lines of words: an array, or for a list how many each row has and all of them."""
    if all(len(kinds) == 1 for _, *kinds in properties):
        table = numpy.array([[float(word) for word in row[:len(properties)]] for row in rows])
        return {name: table.reshape(-1, len(properties))[:, at] for at, (name, _) in enumerate(properties)}
    found: dict[str, tuple[list, list]] = {name: ([], []) for name, *_ in properties}
    for row in rows:
        at = 0
        for name, *kinds in properties:
            many = 1
            if len(kinds) == 2:
                many = int(row[at])
                at += 1
            if at + many > len(row):
                raise ValueError("a row is shorter than its list")
            found[name][0].append(many)
            found[name][1].extend(float(word) for word in row[at:at + many])
            at += many
    return {name: (numpy.array(found[name][0], int), numpy.array(found[name][1])) if len(kinds) == 2
            else numpy.array(found[name][1]) for name, *kinds in properties}


def _ply_bytes(data: bytes, at: int, order: str, count: int,
               properties: list[tuple[str, ...]]) -> tuple[dict[str, Any], int]:
    """An element's properties from bytes, as :func:`_ply_rows` answers them, and where the next begins."""
    if not count:
        return {name: (numpy.empty(0, int), numpy.empty(0)) if len(kinds) == 2 else numpy.empty(0)
                for name, *kinds in properties}, at
    # Rows are nearly always as long as the first, and then all are read at once.
    fields, here = [], at
    for name, *kinds in properties:
        if len(kinds) == 2:
            kind = numpy.dtype(order + kinds[0])
            many = int(numpy.frombuffer(data, kind, 1, here)[0])
            fields += [(f"{name} count", kind), (name, order + kinds[1], (many,))]
            here += kind.itemsize + many * numpy.dtype(kinds[1]).itemsize
        else:
            fields.append((name, order + kinds[0]))
            here += numpy.dtype(kinds[0]).itemsize
    row = numpy.dtype(fields)
    if at + row.itemsize * count <= len(data):
        table = numpy.frombuffer(data, row, count, at)
        if all((table[f"{name} count"] == table[f"{name} count"][0]).all() for name, *kinds in properties
               if len(kinds) == 2):
            return {name: (table[f"{name} count"].astype(int), table[name].ravel()) if len(kinds) == 2
                    else table[name] for name, *kinds in properties}, at + row.itemsize * count
    found: dict[str, tuple[list, list]] = {name: ([], []) for name, *_ in properties}
    for _ in range(count):
        for name, *kinds in properties:
            many = 1
            if len(kinds) == 2:
                kind = numpy.dtype(order + kinds[0])
                many = int(numpy.frombuffer(data, kind, 1, at)[0])
                at += kind.itemsize
            values = numpy.frombuffer(data, order + kinds[-1], many, at)
            at += values.nbytes
            found[name][0].append(many)
            found[name][1].append(values)
    return {name: (numpy.array(found[name][0], int), numpy.concatenate(found[name][1])) if len(kinds) == 2
            else numpy.concatenate(found[name][1]) for name, *kinds in properties}, at


# glTF.

#: What each of glTF's component types is, and how many components each of its shapes has.
COMPONENTS = {5120: "<i1", 5121: "<u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
#: What a file may require and still have its meshes read: only how they look, or numbers held in fewer bits.
LOOKS = ("KHR_materials_", "KHR_texture_", "EXT_texture_", "KHR_lights_", "KHR_mesh_quantization")
COMPRESSED = ("KHR_draco_mesh_compression", "EXT_meshopt_compression", "KHR_meshopt_compression")


def _gltf(data: bytes, folder: File) -> list[_Surface]:
    held = None
    if data[:4] == b"glTF":
        chunks, at = {}, 12
        while at + 8 <= len(data):
            length, kind = struct.unpack_from("<II", data, at)
            chunks.setdefault(kind, data[at + 8:at + 8 + length])
            at += 8 + length
        data, held = chunks[0x4E4F534A], chunks.get(0x004E4942)
    document = json.loads(data)
    if not str(document["asset"]["version"]).startswith("2"):
        raise _Refused(f"is glTF {document['asset']['version']}, and only glTF 2 is read")
    for name in document.get("extensionsRequired", ()):
        if not name.startswith(LOOKS):
            raise _Refused(f"needs {name}, which is not read" + (
                ": save it again without compression" if name in COMPRESSED else ""))
    return _GlTF(document, held, folder).surfaces()


class _GlTF:
    """A glTF document and the bytes it names."""

    def __init__(self, document: dict, held: bytes | None, folder: File):
        self.document, self.held, self.folder = document, held, folder
        self.buffers: dict[int, bytes] = {}

    def surfaces(self) -> list[_Surface]:
        """Every mesh of the scene where its node stands, or of the file when nothing places them."""
        nodes, scenes = self.document.get("nodes", []), self.document.get("scenes", [])
        if not nodes:
            return [surface for mesh in self.document.get("meshes", []) for surface in self._mesh(mesh)]
        if scenes:
            roots = scenes[self.document.get("scene", 0)].get("nodes", [])
        else:
            below = {child for node in nodes for child in node.get("children", ())}
            roots = [index for index in range(len(nodes)) if index not in below]
        found, waiting, met = [], [(index, numpy.eye(4)) for index in reversed(roots)], set()
        while waiting:
            index, placed = waiting.pop()
            if index in met:
                raise ValueError(f"node {index} stands in two places")
            met.add(index)
            node = nodes[index]
            placed = placed @ _placement(node)
            if "mesh" in node:
                surfaces = self._mesh(self.document["meshes"][node["mesh"]])
                # A mesh with a skin stands where its skin puts it, and not where its node is.
                found += surfaces if "skin" in node else [_moved(surface, placed) for surface in surfaces]
            waiting += [(child, placed) for child in reversed(node.get("children", ()))]
        return found

    def _mesh(self, mesh: dict) -> list[_Surface]:
        found = []
        for primitive in mesh["primitives"]:
            mode, lanes = primitive.get("mode", 4), primitive["attributes"]
            if mode not in (4, 5, 6) or "POSITION" not in lanes:
                continue
            if COMPRESSED[0] in primitive.get("extensions", {}) \
                    and "bufferView" not in self.document["accessors"][lanes["POSITION"]]:
                raise _Refused(f"holds a mesh compressed with {COMPRESSED[0]}: save it again without compression")
            positions = self._lane(lanes["POSITION"])
            index = (self._lane(primitive["indices"]).ravel().astype(int) if "indices" in primitive
                     else numpy.arange(len(positions)))
            if mode == 4:
                if len(index) % 3:
                    raise ValueError("a mesh ends within a triangle")
                triangles = index.reshape(-1, 3)
            elif mode == 5:
                # Along a strip every other triangle is wound the other way.
                triangles = numpy.stack([index[:-2], index[1:-1], index[2:]], axis=1)
                triangles[1::2] = triangles[1::2, ::-1]
            else:
                triangles = numpy.stack([numpy.full(len(index[2:]), index[0]), index[1:-1], index[2:]], axis=1)
            found.append(_Surface(positions, triangles,
                                  self._lane(lanes["NORMAL"]) if "NORMAL" in lanes else None,
                                  self._lane(lanes["TEXCOORD_0"]) if "TEXCOORD_0" in lanes else None))
        return found

    def _lane(self, index: int) -> numpy.ndarray:
        """An accessor's numbers, a row an element."""
        accessor = self.document["accessors"][index]
        if "sparse" in accessor:
            raise _Refused("holds sparse data, which is not read")
        kind = numpy.dtype(COMPONENTS[accessor["componentType"]])
        width, count = WIDTHS[accessor["type"]], accessor["count"]
        if "bufferView" not in accessor:
            return numpy.zeros((count, width))
        view = self.document["bufferViews"][accessor["bufferView"]]
        for name in COMPRESSED[1:]:
            if name in view.get("extensions", {}):
                raise _Refused(f"holds data compressed with {name}: save it again without compression")
        row = kind.itemsize * width
        stride = view.get("byteStride", row)
        whole = memoryview(self._buffer(view["buffer"]))
        data = whole[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
        begins = accessor.get("byteOffset", 0)
        if not count:
            return numpy.empty((0, width))
        if begins + stride * (count - 1) + row > len(data):
            raise ValueError(f"its data ends before accessor {index} does")
        values = numpy.ndarray((count, width), kind, data, begins, (stride, kind.itemsize))
        if not accessor.get("normalized"):
            return values
        # A whole number that stands for a share of the largest its type holds.
        return numpy.maximum(values / float(numpy.iinfo(kind).max), -1.0)

    def _buffer(self, index: int) -> bytes:
        if index not in self.buffers:
            address = self.document["buffers"][index].get("uri")
            if address is None:
                if self.held is None or index:
                    raise ValueError(f"buffer {index} is not in the file")
                self.buffers[index] = self.held
            elif address.startswith("data:"):
                kind, _, written = address.partition(",")
                try:
                    self.buffers[index] = (base64.b64decode(written) if kind.endswith(";base64")
                                           else unquote(written, "latin-1").encode("latin-1"))
                except binascii.Error as problem:
                    raise ValueError(f"buffer {index} is not base64: {problem}") from None
            elif re.match(r"[a-zA-Z][a-zA-Z0-9+.-]+:", address):
                raise _Refused(f"keeps its data at '{address}', and only files beside it are read")
            else:
                self.buffers[index] = (self.folder / unquote(address)).read_bytes()
        return self.buffers[index]


def _placement(node: dict) -> numpy.ndarray:
    """The matrix a node stands by: its own, or its scale, then its turn, then its move."""
    if "matrix" in node:
        return numpy.array(node["matrix"], float).reshape(4, 4).T
    x, y, z, w = _unit(numpy.array(node.get("rotation", (0.0, 0.0, 0.0, 1.0)), float))
    placed = numpy.eye(4)
    placed[:3, :3] = numpy.array([
        [1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - z * w), 2.0 * (x * z + y * w)],
        [2.0 * (x * y + z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - x * w)],
        [2.0 * (x * z - y * w), 2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)],
    ]) * numpy.array(node.get("scale", (1.0, 1.0, 1.0)), float)
    placed[:3, 3] = node.get("translation", (0.0, 0.0, 0.0))
    return placed


def _moved(surface: _Surface, placed: numpy.ndarray) -> _Surface:
    """A surface under a node's matrix; one that mirrors it turns its triangles over to face out again."""
    turned = placed[:3, :3]
    mirrored = numpy.linalg.det(turned) < 0.0
    # What stands square to a surface goes by the cofactors, which a scale of nothing does not break.
    square = numpy.stack([numpy.cross(turned[(row + 1) % 3], turned[(row + 2) % 3]) for row in range(3)])
    return replace(
        surface, positions=surface.positions @ turned.T + placed[:3, 3],
        triangles=surface.triangles[:, ::-1] if mirrored else surface.triangles,
        normals=None if surface.normals is None else surface.normals @ (square.T * (-1.0 if mirrored else 1.0)))


#: What reads each kind of file.
READERS: dict[str, Callable[[bytes, File], list[_Surface]]] = {
    ".glb": _gltf, ".gltf": _gltf, ".obj": _obj, ".stl": _stl, ".ply": _ply}
