"""The church the window is in: its stone, made as points and triangles that every take of it shares.

It has two aisles as high as the nave, so its piers stand free and the vault runs over all three. z is nothing at the wall
with the window and grows toward whoever looks. Every body is in the room's own metres, which is what lets a take of its
depth or of the way it faces give each point that number in place of its colour.
"""

from dataclasses import dataclass
from functools import cache
from math import cos, hypot, pi, sin, tau

import numpy as np

from sigil import Transform, paths, shapes, solids
from sigil.world import Mesh

from float_planes.glass import FIELD, LANCETS, MIDDLE, RADIUS, lancet, openings

NAVE, AISLE = 4.7, 9.4                  # how far from the middle the piers stand, and the outer walls
PIERS = (0.25, 5.1, 10.0, 14.9, 19.8)   # how far before the window each row of piers stands
CAPITAL, CROWN = 6.6, 12.6              # how high the piers end, and how high the vault goes
FAR = 20.0


@dataclass
class Body:
    """Points, which way each faces, where on its stone's picture each lies, and the triangles over them."""

    points: np.ndarray
    normals: np.ndarray
    places: np.ndarray
    triangles: np.ndarray

    def moved(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> "Body":
        return Body(self.points + (x, y, z), self.normals, self.places, self.triangles)

    def mesh(self, places: np.ndarray | None = None) -> Mesh:
        """What the renderer reads. `Mesh.triangles` walks every point in Python; what it makes takes arrays as they are."""
        return Mesh("triangles", (self.points, self.normals, self.places if places is None else places, self.triangles))


def joined(*bodies: Body) -> Body:
    starts = np.cumsum([0, *(len(body.points) for body in bodies[:-1])])
    return Body(np.concatenate([body.points for body in bodies]), np.concatenate([body.normals for body in bodies]),
                np.concatenate([body.places for body in bodies]), np.concatenate([body.triangles + start for body, start in zip(bodies, starts)]))


def of(mesh: Mesh) -> Body:
    points, normals, places, triangles = mesh.measures
    return Body(np.array(points, float), np.array(normals, float), np.array(places, float), np.array(triangles, np.int64))


def on_wall(body: Body) -> Body:
    """A body whose stone runs on with that of the wall behind it, wherever it lies."""
    x, y, z = body.points.T
    return Body(body.points, body.normals, np.column_stack([(x + z * 0.7 + AISLE) / (2 * AISLE), 1 - y / CROWN]), body.triangles)


def turned_up(body: Body) -> Body:
    """What was pushed toward the viewer, stood on end: its depth becomes its height."""
    turn = np.array([(1, 0, 0), (0, 0, 1), (0, -1, 0)], float)
    return Body(body.points @ turn.T, body.normals @ turn.T, body.places, body.triangles)


# ------------------------------------------------------------------ the wall with the window

def _rose(path):
    """A path in shares of the rose, in metres about the middle of the wall's foot."""
    return path.transformed(Transform.translate(0, -MIDDLE) @ Transform.scale(RADIUS))


def wall() -> dict[str, Body]:
    """The coursed stone the lights are cut in, and the carved stone of the window: a plate, a roll round every light, and rings that bind them."""
    half = AISLE + 0.3
    lights = [lancet(x) for x in LANCETS]
    rose = shapes.circle(radius=RADIUS * 1.035, y=-MIDDLE)
    outer = solids.extrude(paths.subtract(shapes.xywh(-half, -CROWN - 0.6, 2 * half, CROWN + 0.6), rose, *lights), 0.5, bevel_size=0.09, bevel_segments=4)
    cut = [_rose(outline) for kind in openings().values() for outline, *_ in kind]
    plate = solids.extrude(paths.subtract(shapes.circle(radius=RADIUS * 1.06, y=-MIDDLE), *cut), 0.30, bevel_size=0.045, bevel_segments=4)
    rolls = [solids.extrude(paths.subtract(paths.offset(each, 0.060), paths.offset(each, 0.008)), 0.12, bevel_size=0.024, bevel_segments=5) for each in cut]
    rings = [solids.extrude(paths.subtract(shapes.circle(radius=RADIUS * large, y=-MIDDLE), shapes.circle(radius=RADIUS * small, y=-MIDDLE)), deep, bevel_size=0.05, bevel_segments=4)
             for small, large, deep in ((1.0, 1.05, 0.20), (1.085, 1.125, 0.16), (0.562, 0.592, 0.14))]
    heads = [solids.extrude(paths.subtract(paths.offset(each, 0.17), paths.offset(each, 0.09)), 0.16, bevel_size=0.035, bevel_segments=4) for each in lights]
    sills = [solids.extrude(shapes.xywh(-NAVE, -y - high, 2 * NAVE, high), deep, bevel_size=0.05, bevel_segments=3) for y, high, deep in ((4.02, 0.17, 0.4), (0.62, 0.15, 0.5), (0.0, 0.28, 0.6))]
    return {"wall": joined(*(on_wall(of(body).moved(z=z)) for body, z in [(outer, -0.25), *((sill, 0.05) for sill in sills)])),
            "tracery": joined(*(on_wall(of(body).moved(z=z)) for body, z in [
                (plate, -0.19), *((roll, -0.02) for roll in rolls), (rings[0], 0.0), (rings[1], 0.02), (rings[2], 0.0), *((head, 0.02) for head in heads)]))}


def glass() -> Body:
    """One flat sheet in the plate's thickness; where stone stands before it, it is not seen."""
    half, foot, head = FIELD
    return Body(np.array([(-half, foot, -0.27), (half, foot, -0.27), (half, head, -0.27), (-half, head, -0.27)]), np.array([(0.0, 0, 1)] * 4),
                np.array([(0.0, 1), (1, 1), (1, 0), (0, 0)]), np.array([0, 1, 2, 0, 2, 3]))


# ------------------------------------------------------------------ piers, and what they carry

def _lathed(profile, sides: int = 48) -> Body:
    return of(solids.lathe(profile, segments=sides))


def _about(body: Body, angle: float) -> Body:
    """A body turned about the upright through nothing."""
    turn = np.array([(cos(angle), 0, -sin(angle)), (0, 1, 0), (sin(angle), 0, cos(angle))])
    return Body(body.points @ turn, body.normals @ turn, body.places, body.triangles)


def _crocket(far: float, high: float, curl: float, wide: float) -> Body:
    """A leaf that climbs the bell of a capital, bends out from it and rolls up on itself, at the right of the pier.

    `far` and `high` are where the middle of its roll lies, `curl` is how large the roll is and `wide` how wide the leaf.
    """
    rise = np.linspace(0, 1, 16)[:-1, None]
    foot, bend, top = np.array((0.60, 0.0)), np.array((0.60, high + 0.7 * curl)), np.array((far - 0.35 * curl, high + 0.94 * curl))
    stem = (1 - rise) ** 2 * foot + 2 * rise * (1 - rise) * bend + rise**2 * top
    turns = np.linspace(0.61 * pi, -1.75 * pi, 34)
    size = curl * np.linspace(1, 0.22, 34)
    roll = np.column_stack([far + size * np.cos(turns), high + size * np.sin(turns)])
    line = np.vstack([stem, roll])
    along = np.linspace(0, 1, len(line))
    # It is narrow at its foot, broadest where it bends, lobed along its edges, and drawn in as it rolls up.
    breadth = wide / 2 * (0.42 + 0.58 * np.sin(pi * np.clip(along / 0.62, 0, 1) ** 1.3)) * (1 + 0.16 * np.cos(along * 9 * tau)) * np.where(along > 0.62, 1.25, 1)
    thick = 0.030 * (1 - 0.35 * along)
    leaf = np.array([(1, 0.1), (0.6, -0.5), (0, -0.7), (-0.6, -0.5), (-1, 0.1), (-0.62, 0.55), (-0.3, 0.45), (-0.13, 1.2), (0.13, 1.2), (0.3, 0.45), (0.62, 0.55)])
    return _swept(np.column_stack([line, np.zeros(len(line))]), np.array((0.0, 0, 1)), leaf[None] * np.dstack([breadth, thick]).reshape(-1, 1, 2))


@cache
def pier() -> Body:
    """A round core with eight shafts, on a moulded foot, under a bell and a slab."""
    core = shapes.circle(radius=0.40)
    shafts = [shapes.circle(radius=0.145 if k % 2 == 0 else 0.095, x=0.45 * cos(k * tau / 8), y=0.45 * sin(k * tau / 8)) for k in range(8)]
    high = CAPITAL - 1.0
    stem = turned_up(of(solids.extrude(paths.union(core, *shafts), high, parts="sides"))).moved(y=0.55 + high / 2)
    parts = [stem]
    foot = [(0.86, 0.0), (0.86, 0.22), (0.80, 0.27), (0.70, 0.28), (0.74, 0.33), (0.745, 0.38), (0.70, 0.42), (0.63, 0.43), (0.62, 0.47), (0.66, 0.50), (0.64, 0.545), (0.52, 0.56)]
    bell = [(0.56, -0.02), (0.63, 0.0), (0.64, 0.035), (0.60, 0.06), (0.585, 0.09), (0.60, 0.22), (0.66, 0.36), (0.76, 0.44), (0.82, 0.46)]
    parts.append(_lathed(foot))
    parts.append(_lathed(bell).moved(y=CAPITAL - 0.55))
    slab = turned_up(of(solids.extrude(shapes.regular_polygon(8, radius=0.93), 0.16, bevel_size=0.035, bevel_segments=3)))
    parts.append(slab.moved(y=CAPITAL - 0.01))
    large, small = _crocket(0.84, 0.405, 0.115, 0.20), _crocket(0.725, 0.225, 0.075, 0.14)
    for k in range(8):                      # a large leaf under each corner of the slab, and a small one between two of them
        parts += [_about(large, k * tau / 8).moved(y=CAPITAL - 0.55), _about(small, (k + 0.5) * tau / 8).moved(y=CAPITAL - 0.55)]
    whole = joined(*parts)
    whole.places[:, 1] = 1 - whole.points[:, 1] / CROWN         # the courses lie level however a moulding swells
    return whole


def _pointed(share: np.ndarray) -> np.ndarray:
    """How high a pointed arch is at a share of the way from its middle, 0, to its foot, 1: one arc of a circle that is wider than it is."""
    wide = 1.55
    return np.sqrt(np.maximum(wide**2 - (np.abs(share) + wide - 1) ** 2, 0)) / np.sqrt(wide**2 - (wide - 1) ** 2)


def _ceiling(x: np.ndarray, z: np.ndarray, left: float, right: float, near: float, far: float) -> np.ndarray:
    """The vault over one bay: two pointed tunnels that cross, and the higher of them at every place."""
    across, along = 2 * (x - left) / (right - left) - 1, 2 * (z - near) / (far - near) - 1
    return CAPITAL + (CROWN - CAPITAL) * np.maximum(_pointed(across), _pointed(along))


def _bays():
    for left, right in ((-AISLE, -NAVE), (-NAVE, NAVE), (NAVE, AISLE)):
        for near, far in zip(PIERS, PIERS[1:]):
            yield left, right, near, far


def _sheet(points: np.ndarray, normals: np.ndarray, places: np.ndarray, flip: bool = False) -> Body:
    rows, columns = points.shape[:2]
    corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    faces = [corner, corner + columns, corner + 1, corner + 1, corner + columns, corner + columns + 1]
    triangles = np.stack(faces if not flip else [faces[k] for k in (0, 2, 1, 3, 5, 4)], axis=1).ravel()
    return Body(points.reshape(-1, 3), normals.reshape(-1, 3), places.reshape(-1, 2), triangles)


def webs() -> Body:
    """The shells of the vault, each bay in four parts that meet along its diagonals."""
    parts = []
    for left, right, near, far in _bays():
        u, v = np.meshgrid(np.linspace(0, 1, 41), np.linspace(0, 1, 41))
        x, z = left + (right - left) * u, near + (far - near) * v
        y = _ceiling(x, z, left, right, near, far)
        step = 1e-3
        dx = (_ceiling(x + step, z, left, right, near, far) - _ceiling(x - step, z, left, right, near, far)) / (2 * step)
        dz = (_ceiling(x, z + step, left, right, near, far) - _ceiling(x, z - step, left, right, near, far)) / (2 * step)
        normal = np.dstack([dx, -np.ones_like(dx), dz])
        normal /= np.linalg.norm(normal, axis=2, keepdims=True)
        lies = np.where(_pointed(2 * u - 1) > _pointed(2 * v - 1), v, u)
        parts.append(_sheet(np.dstack([x, y, z]), normal, np.dstack([0.1 + 0.8 * lies, (y - CAPITAL) / (CROWN - CAPITAL)]), flip=True))
    return joined(*parts)


def _swept(line: np.ndarray, side: np.ndarray, outline: np.ndarray) -> Body:
    """An outline carried along a line that lies in one upright plane, `side` being square to that plane. It may be another at every point of the line."""
    way = np.gradient(line, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    up = np.cross(way, np.broadcast_to(side, way.shape))
    around = np.broadcast_to(outline, (len(line), *outline.shape[-2:]))
    around = np.concatenate([around, around[:, :1]], axis=1)
    points = line[:, None] + around[..., :1] * side + around[..., 1:] * up[:, None]
    slope = np.gradient(around, axis=1)
    outward = np.dstack([-slope[..., 1], slope[..., 0]])
    outward /= np.linalg.norm(outward, axis=2, keepdims=True)
    normals = outward[..., :1] * side + outward[..., 1:] * up[:, None]
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    places = np.dstack(np.broadcast_arrays(np.linspace(0, 1, around.shape[1])[None], (along / 12)[:, None]))
    return _sheet(points, normals, places)


def _moulding(wide: float, deep: float) -> np.ndarray:
    """A rib as it is cut across: a roll below, a hollow on either side of it, and a square block above."""
    roll = 0.30 * wide
    turns = np.linspace(-0.15 * pi, 1.15 * pi, 13)
    low = [(roll * cos(turn), -deep + roll - roll * sin(turn)) for turn in turns]
    right = [(0.34 * wide, -0.55 * deep), (0.5 * wide, -0.42 * deep), (0.5 * wide, 0.0)]
    return np.array([*right[::-1], *low, *[(-x, y) for x, y in right]])


def ribs() -> Body:
    """An arch from pier to pier each way, and two that cross each bay from corner to corner."""
    parts, turn = [], np.linspace(-1, 1, 49)
    heavy, light = _moulding(0.46, 0.44), _moulding(0.27, 0.30)

    def arch(start, end, outline, bay) -> None:
        (x0, z0), (x1, z1) = start, end
        x, z = x0 + (x1 - x0) * (turn + 1) / 2, z0 + (z1 - z0) * (turn + 1) / 2
        length = hypot(x1 - x0, z1 - z0)
        line = np.column_stack([x, _ceiling(x, z, *bay) + 0.03, z])
        parts.append(_swept(line, np.array([(z1 - z0) / length, 0, -(x1 - x0) / length]), outline))

    for left, right, near, far in _bays():
        bay = left, right, near, far
        arch((left, near), (right, near), heavy, bay)
        if right <= NAVE:
            arch((right, near), (right, far), heavy, bay)
        arch((left, near), (right, far), light, bay)
        arch((left, far), (right, near), light, bay)
        x, z = (left + right) / 2, (near + far) / 2
        boss = turned_up(of(solids.extrude(paths.union(*[shapes.circle(radius=0.11, x=0.17 * cos(k * tau / 8), y=0.17 * sin(k * tau / 8)) for k in range(8)], shapes.circle(radius=0.2)), 0.2, bevel_size=0.05, bevel_segments=3)))
        parts.append(boss.moved(x, CROWN - 0.26, z))
    return joined(*parts)


def floor() -> Body:
    return Body(np.array([(-AISLE, 0.0, FAR), (AISLE, 0, FAR), (AISLE, 0, -0.3), (-AISLE, 0, -0.3)]), np.array([(0.0, 1, 0)] * 4), np.array([(0.0, 1), (1, 1), (1, -0.3 / FAR), (0, -0.3 / FAR)]), np.array([0, 1, 2, 0, 2, 3]))


def sides() -> Body:
    """The two outer walls."""
    parts = []
    for x in (-AISLE, AISLE):
        towards = 1.0 if x < 0 else -1.0
        corners = np.array([(x, 0.0, 0.0), (x, 0, FAR), (x, CROWN, FAR), (x, CROWN, 0)])
        order = [0, 1, 2, 0, 2, 3] if towards < 0 else [0, 2, 1, 0, 3, 2]
        parts.append(Body(corners, np.array([(towards, 0.0, 0)] * 4), np.array([(0.05, 1.0), (0.95, 1), (0.95, 0), (0.05, 0)]), np.array(order)))
    return joined(*parts)


@cache
def room() -> dict[str, Body]:
    """Every body of the church, by the stone it is of."""
    stand = [(side * NAVE, z) for side in (-1, 1) for z in PIERS] + [(side * AISLE, z) for side in (-1, 1) for z in PIERS]
    return {**wall(), "sides": sides(), "piers": joined(*(pier().moved(x=x, z=z) for x, z in stand)), "ribs": ribs(), "webs": webs(), "floor": floor()}
