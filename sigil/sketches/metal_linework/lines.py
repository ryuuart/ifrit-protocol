"""A line made into a body: a path on the ground, and the section it has where it is cut.

A section is pairs of how far across and how far up, from one foot over the top to the other, or all the way round and back to the first.
"""

from collections.abc import Callable
from math import cos, pi, radians, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Path, curves, paths, solids
from sigil.world import Material, Mesh, group, instances, model


class Edge(NamedTuple):
    """A line of straight sides, point by point, with each point that is a corner there twice, once for either side of it."""
    at: np.ndarray
    way: np.ndarray                             # how it runs there
    out: np.ndarray                             # square to that, and as much longer as a mitre needs
    far: np.ndarray                             # how much of the line lies before


def edged(points, closed=False, step=0.0, crease=radians(28)) -> Edge:
    points = np.asarray(points, float)
    if closed:
        points = np.vstack([points, points[:1]])
    points = points[np.r_[True, np.hypot(*np.diff(points, axis=0).T) > 1e-6]]
    if step:                                    # what changes along a line needs points between its corners
        cuts = (max(1, round(long / step)) for long in np.hypot(*np.diff(points, axis=0).T))
        points = np.vstack([*(np.linspace(a, b, cut, endpoint=False) for a, b, cut in zip(points, points[1:], cuts)), points[-1:]])
    sides = np.diff(points, axis=0)
    long = np.hypot(*sides.T)
    sides /= long[:, None]
    before, after = np.vstack([sides[-1 if closed else 0], sides]), np.vstack([sides, sides[0 if closed else -1]])
    mean = before + after
    mean /= np.maximum(np.hypot(*mean.T), 1e-6)[:, None]
    longer = 1 / np.maximum((mean * after).sum(1), 0.35)
    sharp = (before * after).sum(1) < cos(crease)
    each = np.repeat(np.arange(len(points)), 1 + sharp)
    second = np.r_[False, each[1:] == each[:-1]]
    way = np.where(sharp[each, None], np.where(second[:, None], after[each], before[each]), mean[each])
    out = np.stack([-mean[:, 1], mean[:, 0]], 1) * longer[:, None]
    return Edge(points[each], way, out[each], np.r_[0, np.cumsum(long)][each])


def swept(line: Path, section, *, swell: Callable | None = None, rise: Callable | None = None, over: Callable | None = None,
          tapered=True, sunk=False, step=0.0) -> Mesh:
    """A section set along one line that lies on the ground, a texture's length along it and its width over the section.

    ``swell`` answers how wide the line is at each distance along it, as a part of its width, and ``rise`` how high it is lifted there;
    ``over`` is the height of the ground at a place. A strip that is not ``tapered`` keeps its height as it narrows. One that is
    ``sunk`` is the wall of a cut, and is seen from inside.
    ``curves.sweep`` has one outline for all of its length, and joins the sides of a bend with one normal, so a mitre is a smear there.
    """
    around, along = edged(section), edged(line.points(0.003), line.is_closed(), step)
    girth, long = around.far[-1], along.far[-1]
    facing = np.stack([around.way[:, 1], -around.way[:, 0]], 1)
    if (((around.at - np.mean(section, axis=0)) * facing).sum() < 0) != sunk:
        facing = -facing
    size = np.ones(len(along.far)) if swell is None else np.asarray(swell(along.far, long), float)
    side = np.stack([-along.way[:, 1], along.way[:, 0]], 1)
    flat = along.at + around.at[:, None, :1] * size[None, :, None] * along.out
    up = around.at[:, None, 1] * (size if tapered else np.ones_like(size))
    if rise:
        up = up + rise(along.far)
    if over:
        up = up + over(flat[..., 0], flat[..., 1])
    rows, columns = up.shape
    places = np.stack([flat[..., 0], up, flat[..., 1]], -1).reshape(-1, 3)
    climb = np.gradient(rise(along.far), np.maximum.accumulate(along.far + 1e-6 * np.arange(columns))) if rise else np.zeros(columns)
    upward = np.stack([-climb * along.way[:, 0], np.ones(columns), -climb * along.way[:, 1]], -1) / np.hypot(1, climb)[:, None]
    level = np.stack([side[:, 0], np.zeros(columns), side[:, 1]], -1)
    normals = (facing[:, None, None, 0] * level + facing[:, None, None, 1] * upward).reshape(-1, 3)
    corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    faces = np.stack([corner, corner + columns, corner + 1, corner + 1, corner + columns, corner + columns + 1], 1).reshape(-1, 3)
    a, b, c = places[faces.T]
    if (np.cross(b - a, c - a) * normals[faces[:, 0]]).sum() < 0:
        faces = faces[:, ::-1]
    uvs = np.stack(np.broadcast_arrays((along.far / long)[None], (around.far / girth)[:, None]), -1).reshape(-1, 2)
    return Mesh.triangles(places.tolist(), faces.ravel().tolist(), normals.tolist(), uvs.tolist())


def crowned(face: Mesh, wide: float, long: float, across: float, along: float) -> Mesh:
    """A flat face lit as one that is a little bowed, by so many radians at its edges. No face is ever quite true, and on one that were, what
    it mirrors would come and go all at once. A slope as slow as this is in the mesh, for a normal map has 255 steps and each would show."""
    places, _, uvs, corners = face.measures
    return Mesh.triangles(places, corners, [(2 * across * x / wide, 2 * along * y / long, 1) for x, y, _ in places], uvs)


def cut_ends(line: Path, section, made: Material, rise: Callable | None = None):
    """The flat faces a line has where it was sawn through, which no brush has been over."""
    for at, turned in ((0, pi), (line.length(), 0)):
        x, y, way = line.point_at_length(at)
        outline = Path.polygon([(across if turned else -across, -up) for across, up in section])
        yield model(solids.extrude(outline, 0.01, parts="front"), position=(x, float(rise(np.array([at]))[0]) if rise else 0, y),
                    rotation=(0, pi / 2 - way + turned, 0), material=made)


def stretch(line: Path, width: float, swell: Callable | None = None, step=0.0) -> Path:
    """The ground a line covers, as an area: what is etched from a sheet, or opened in one. A stroke is only ever ink, so it is made here."""
    along = edged(line.points(0.003), step=step)
    half = width / 2 * (np.ones(len(along.far)) if swell is None else np.maximum(np.asarray(swell(along.far, along.far[-1]), float), 0.002))
    left, right = along.at + half[:, None] * along.out, along.at - half[:, None] * along.out
    return paths.union(Path.polygon(np.vstack([left, right[::-1]])))


# Sections, for a width.

def bowed(width: float, high: float, points: int = 17):
    return [(width / 2 * cos(turn), high * sin(turn)) for turn in np.linspace(0, pi, points)]


def etched(width: float, thick: float | None = None):
    """The acid eats sideways as it goes down, so a wall leans, and the shoulder is a little gone."""
    thick = thick or min(0.45, 0.35 * width)
    lean, gone = 0.3 * thick, min(0.07, 0.15 * thick)
    half = [(width / 2, 0), (width / 2 - 0.7 * lean, 0.4 * thick), (width / 2 - lean, thick - gone),
            (width / 2 - lean - 0.3 * gone, thick - 0.3 * gone), (width / 2 - lean - gone, thick)]
    return half + [(-across, up) for across, up in reversed(half)]


def lacquered(width: float, thick: float | None = None):
    """Lacquer over an etched line: it hangs on the shoulders, a hair thick there, and fills the corner at the foot."""
    thick = thick or min(0.45, 0.35 * width)
    turns = np.linspace(0, pi, 33)
    square = lambda amount: np.sign(amount) * np.abs(amount) ** 0.55
    return [((width / 2 + 0.16) * across, (thick + 0.05) * up) for across, up in zip(square(np.cos(turns)), square(np.sin(turns)))]


def wire(width: float):
    return [(width / 2 * sin(turn), width / 2 * (1 - cos(turn))) for turn in np.linspace(0, tau, 29)]


SECTIONS = {
    "etched": etched,
    "half round": lambda width: bowed(width, width / 2),
    "round": wire,
    "knife edge": lambda width: [(width / 2, 0), (0.02 * width, 0.42 * width), (-0.02 * width, 0.42 * width), (-width / 2, 0)],
    "cut": lambda width: [(across, -up) for across, up in bowed(width, 0.28 * width)],      # a round graver leaves a channel
    "cut to a V": lambda width: [(width / 2, 0), (0, -0.42 * width), (-width / 2, 0)],
    "on edge": lambda width: [(width / 2, 0), (width / 2, 5 * width), (-width / 2, 5 * width), (-width / 2, 0)],
    "lacquered": lacquered,
}
SUNK = "cut", "cut to a V"


def shoulder(section) -> float:
    """How far round a section it is from the foot to where the top begins, for one that has a flat top, and 0 for any other."""
    points = np.asarray(section, float)
    top = points[points[:, 1] > points[:, 1].max() - 1e-6]
    if np.ptp(top[:, 0]) < 0.3 * np.ptp(points[:, 0]):
        return 0.0
    return float(np.hypot(*np.diff(points[:np.argmax(points[:, 1]) + 1], axis=0).T).sum())


def strung(line: Path, spacing: float, up: float, over: Callable | None = None) -> np.ndarray:
    """Places along a line, evenly, a whole number of them."""
    long, closed = line.length(), line.is_closed()
    places = np.array([line.point_at_length(far)[:2] for far in np.linspace(0, long, max(2, round(long / spacing)), endpoint=not closed)])
    return np.stack([places[:, 0], up + (over(*places.T) if over else np.zeros(len(places))), places[:, 1]], 1)


def grains(places, radius: float, made: Material):
    return instances(model(solids.superellipsoid((radius,) * 3, 2, width_segments=24, height_segments=16), material=made), np.asarray(places))


def beaded(line: Path, width: float, made: Material, over=None, sawn: Material | None = None):
    return grains(strung(line, 0.86 * width, 0.42 * width, over), width / 2, made)


def twisted(line: Path, width: float, made: Material, over=None, sawn: Material | None = None, pitch=2.4, hand=1, strands=2):
    """Wires wound round one another. A closed line has a whole number of turns, or its ends would not meet. ``sawn`` is what cut ends are of."""
    long, closed, radius = line.length(), line.is_closed(), width / 4
    turns = max(1, round(long / (pitch * width)))
    far = np.linspace(0, long, 16 * turns + 1)[:-1 if closed else None]
    x, y, way = np.array([line.point_at_length(each) for each in far]).T
    wires = []
    for strand in range(strands):
        turn = hand * tau * (far / long * turns + strand / strands)
        across, up = radius * np.cos(turn), radius * (2 + np.sin(turn))
        x_out, y_out = x - np.sin(way) * across, y + np.cos(way) * across
        up = up + over(x_out, y_out) if over else up
        wound = curves.curve(np.stack([x_out, up, y_out], 1).tolist(), closed=closed)
        wires.append(model(curves.tube(wound, 1.06 * radius, segments=1, radial_segments=12, open_ended=sawn is not None), material=made))
        if sawn and not closed:
            for end, turned in ((0, pi), (-1, 0)):
                wires.append(model(solids.extrude(Path.circle(0, 0, 1.06 * radius), 0.01, parts="front"), material=sawn,
                                   position=(x_out[end], up[end], y_out[end]), rotation=(0, pi / 2 - way[end] + turned, 0)))
    return group(*wires)


STRANDS = {"twisted": twisted, "beaded": beaded}
