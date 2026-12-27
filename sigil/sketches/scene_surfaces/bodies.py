"""What a page can be worn by, and what being worn does to it.

A body is called with a material and with how wide and how high the page is
to be on it. All of them are asked for one page alike, so any goes with any;
the globe alone has one proportion, and takes the page as it can. How far a
body stretches what it wears is read off its mesh, triangle by triangle.
"""

from collections.abc import Callable
from math import cos, hypot, pi, radians, sin, tau

import numpy as np

from sigil import curves, solids
from sigil.world import Mesh, curved_plane, lathe, model, parametric, plane

BOW = "110deg"


def flat(made, wide, high):
    return plane(wide, high, material=made)


def bowed_in(made, wide, high):
    return curved_plane(wide, high, f"-{BOW}", position=(0, 0, -0.18 * wide), material=made)


def bowed_out(made, wide, high):
    return curved_plane(wide, high, BOW, position=(0, 0, 0.18 * wide), material=made)


def column(made, wide, high):
    """Once round: the page is as wide as the column is about, and half of it is behind."""
    radius = wide / tau
    return lathe([(radius, high / 2), (radius, -high / 2)], segments=96, material=made)


def corner(made, wide, high):
    """Two panels at a right angle, which one page goes across."""
    half, side = wide / 2, wide / 2 * sin(radians(45))
    points = [(-side, high / 2, side), (0, high / 2, 0), (0, high / 2, 0), (side, high / 2, side)]
    points += [(x, -y, z) for x, y, z in points]
    facing = [(sin(radians(45)), 0, cos(radians(45)))] * 2 + [(-sin(radians(45)), 0, cos(radians(45)))] * 2
    uvs = [(share, down) for down in (0, 1) for share in (0, 0.5, 0.5, 1)]
    corners = [each for left in (0, 2) for each in (left, left + 4, left + 1, left + 1, left + 4, left + 5)]
    return model(Mesh.triangles(points, corners, facing * 2, uvs), position=(0, 0, -0.18 * half), material=made)


def cone(made, wide, high):
    """As a lampshade: the page goes once round it, so its top edge is drawn together and its foot let out."""
    middle, lean = wide / tau, 0.45
    return lathe([(middle * (1 - lean), high / 2), (middle * (1 + lean), -high / 2)], segments=96, material=made)


def ribbon(made, wide, high):
    """A band that swings toward you, up and away again, as long as the page is wide."""
    def line(size):
        return curves.curve([(size * (share - 0.5), 0.05 * size * sin(tau * share), 0.13 * size * sin(1.5 * tau * share))
                             for share in np.linspace(0, 1, 13)], upright=True)
    return model(curves.ribbon(line(wide * wide / line(wide).length()), high), material=made)


def globe(made, wide, high, radius=None):
    radius = radius or 0.5 * min(high * 1.25, 0.72)
    return model(solids.superellipsoid((radius, radius, radius), 2, width_segments=128, height_segments=96), material=made)


def saddle(made, wide, high):
    """Bent up one way and down the other at every place, as no sheet can be."""
    deep = 0.62 * high
    return parametric(lambda u, v: (wide * (u - 0.5), -high * (v - 0.5), deep * (((2 * u - 1) ** 2) - (2 * v - 1) ** 2)),
                      width_segments=48, height_segments=48, material=made)


BODIES: dict[str, Callable] = {"Flat": flat, "Bowed in": bowed_in, "Bowed out": bowed_out, "Corner": corner, "Column": column,
                               "Ribbon": ribbon, "Cone": cone, "Globe": globe}


def stretch(mesh: Mesh, proportion: float) -> tuple[np.ndarray, np.ndarray]:
    """How much longer than wide each triangle leaves a circle of the page, and how large each is, the smallest first."""
    if mesh.kind == "rectangle":
        wide, high = mesh.measures
        ratio = wide / high / proportion
        return np.array([max(ratio, 1 / ratio)]), np.array([1.0])
    points, _, uvs, corners = mesh.measures
    points, corners = np.asarray(points, float), np.asarray(corners).reshape(-1, 3)
    page = np.asarray(uvs, float) * (proportion, 1)
    here, there = points[corners], page[corners]
    sides = np.stack([here[:, 1] - here[:, 0], here[:, 2] - here[:, 0]], axis=2)
    drawn = np.stack([there[:, 1] - there[:, 0], there[:, 2] - there[:, 0]], axis=2)
    kept = np.abs(np.linalg.det(drawn)) > 1e-12
    ways = np.linalg.svd(sides[kept] @ np.linalg.inv(drawn[kept]), compute_uv=False)
    ratio, area = ways[:, 0] / np.maximum(ways[:, 1], 1e-9), np.abs(np.linalg.det(drawn[kept]))
    order = np.argsort(ratio)
    return ratio[order], area[order]


def worst(body, proportion: float, share: float = 0.95) -> float:
    """The most a body stretches the page, over all but the last twentieth of it."""
    ratio, area = stretch(body.mesh, proportion)
    return float(ratio[np.searchsorted(np.cumsum(area) / area.sum(), share - 1e-9).clip(0, len(ratio) - 1)])


def place_on(body, point) -> tuple[float, float]:
    """The way back: the place on the page, from 0 to 1 across and down, of a point of the scene that is on the body.

    What a pointer or a ray meets is told as a point in space, so the triangle that holds it is looked for, and the place is
    mixed of those of its three corners.
    """
    point = np.array(tuple(body.to_local(point)), float)
    if body.mesh.kind == "rectangle":
        wide, high = body.mesh.measures
        return point[0] / wide + 0.5, 0.5 - point[1] / high
    points, _, uvs, corners = body.mesh.measures
    held = np.asarray(points, float)[np.asarray(corners).reshape(-1, 3)]
    one, two, away = held[:, 1] - held[:, 0], held[:, 2] - held[:, 0], point - held[:, 0]
    a, b, c, d, e = ((left * right).sum(axis=1) for left, right in ((one, one), (one, two), (two, two), (away, one), (away, two)))
    whole = np.maximum(a * c - b * b, 1e-18)
    second, third = (c * d - b * e) / whole, (a * e - b * d) / whole
    shares = np.stack([1 - second - third, second, third], axis=1)
    inside = np.clip(shares, 0, 1)
    inside /= inside.sum(axis=1, keepdims=True)
    nearest = int(np.argmin(np.linalg.norm((inside[..., None] * held).sum(axis=1) - point, axis=1)))
    across, down = inside[nearest] @ np.asarray(uvs, float)[np.asarray(corners).reshape(-1, 3)[nearest]]
    return float(across), float(down)


# Meshes that wear a sheet cut to shape: the places on the drawing are given with the points.

def surface(point: Callable, place: Callable, columns: int, rows: int) -> Mesh:
    """A surface through ``point(u, v)`` that wears the drawing at ``place(u, v)``, lit as it is bent."""
    us, vs = np.linspace(0, 1, columns + 1), np.linspace(0, 1, rows + 1)
    points = np.array([[point(u, v) for u in us] for v in vs], float)
    across, down = np.gradient(points, axis=1), np.gradient(points, axis=0)
    facing = np.cross(down, across)
    facing /= np.maximum(np.linalg.norm(facing, axis=2, keepdims=True), 1e-12)
    uvs = [place(u, v) for v in vs for u in us]
    wide = columns + 1
    corners = [each for row in range(rows) for left in range(columns) for at in [row * wide + left]
               for each in (at, at + wide, at + 1, at + 1, at + wide, at + wide + 1)]
    return Mesh.triangles(points.reshape(-1, 3).tolist(), corners, facing.reshape(-1, 3).tolist(), uvs)


class Fan:
    """The sheet of a cone: two arcs about one point. ``slant`` runs down the cone from where its sides would meet."""

    def __init__(self, top: float, foot: float, high: float) -> None:
        self.top, self.foot, self.high = top, foot, high
        self.side = hypot(high, foot - top)
        self.near = top * self.side / (foot - top)
        self.far = self.near + self.side
        self.open = tau * foot / self.far
        half = self.open / 2
        self.wide = 2 * self.far * (sin(half) if half < pi / 2 else 1)
        self.deep = self.far - self.near * cos(half) if half < pi / 2 else self.far - self.far * cos(half)

    def flat(self, u: float, v: float) -> tuple[float, float]:
        """A place of the cone on the sheet, across from its middle and down from the point of the fan."""
        away, turn = self.near + self.side * v, (u - 0.5) * self.open
        return away * sin(turn), away * cos(turn)

    def mesh(self) -> Mesh:
        rise = self.near * cos(self.open / 2) if self.open < pi else self.far * cos(self.open / 2)

        def place(u, v):
            across, down = self.flat(u, v)
            return across / self.wide + 0.5, (down - rise) / self.deep

        def point(u, v):
            radius, turn = self.top + (self.foot - self.top) * v, (u - 0.5) * tau
            return radius * sin(turn), self.high * (0.5 - v), radius * cos(turn)
        return surface(point, place, 96, 12)


def gores(radius: float, count: int = 12) -> list[Mesh]:
    """A ball covered by strips that run from pole to pole, each flat but for its length, cut from a sheet as they lie side by side.

    The width of a strip at each height is taken in the sheet as it is on the ball, so what is drawn there is kept but for the
    little that a strip must bend sideways.
    """
    def one(number: int) -> Mesh:
        def point(u, v):
            turn, up = tau * ((number + u) / count - 0.5), pi * (0.5 - v)
            return radius * cos(up) * sin(turn), radius * sin(up), radius * cos(up) * cos(turn)

        def place(u, v):
            return (number + 0.5 + (u - 0.5) * cos(pi * (0.5 - v))) / count, v
        return surface(point, place, 8, 48)
    return [one(number) for number in range(count)]
