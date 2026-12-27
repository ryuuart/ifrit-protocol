"""What a page can be worn by, and what being worn does to it.

A body is called with a material and with how wide and how high the page is
to be on it. All of them are asked for one page alike, so any goes with any;
the globe alone has one proportion, and takes the page as it can. How far a
body stretches what it wears is read off its mesh, triangle by triangle, and
of the globe, whose rows end in a point, it is worked out.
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
    return lathe([(middle * (1 + lean * way), -way * high / 2) for way in np.linspace(-1, 1, 41)], segments=96, material=made)


def ribbon(made, wide, high):
    """A band that swings toward you, up and away again, as long as the page is wide."""
    def line(size):
        return curves.curve([(size * (share - 0.5), 0.05 * size * sin(tau * share), 0.13 * size * sin(1.5 * tau * share))
                             for share in np.linspace(0, 1, 13)], upright=True)
    return model(curves.ribbon(line(wide * wide / line(wide).length()), high), material=made)


def globe(made, wide, high, radius=None):
    radius = radius or 0.5 * min(high * 1.25, 0.72)
    return model(solids.superellipsoid((radius, radius, radius), 2, width_segments=128, height_segments=96), material=made)


def saddled(wide, high) -> Callable:
    """The places of a surface that is bent up one way and down the other everywhere, as no sheet can be."""
    deep = 0.62 * high
    return lambda u, v: (wide * (u - 0.5), -high * (v - 0.5), deep * (((2 * u - 1) ** 2) - (2 * v - 1) ** 2))


def saddle(made, wide, high):
    return parametric(saddled(wide, high), width_segments=48, height_segments=48, material=made)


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


def worst_of_a_globe(proportion: float, share: float = 0.95) -> float:
    """The same of a page that goes once round a ball and from pole to pole. A row of it is as long as the ball is about there."""
    long = 2 * np.cos(pi * ((np.arange(20000) + 0.5) / 20000 - 0.5)) / proportion
    return float(np.quantile(np.maximum(long, 1 / long), share))


def figured(much: float) -> str:
    """A stretch in as many figures as hold: past ten the last of them is a matter of where one stops counting."""
    return f"{much:.2f}" if much < 10 else f"{much:.0f}"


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


class Leaning:
    """A straight strip laid along a line that is always bending: it leans as the line does, and keeps every length.

    Each straight line across it lies along what the strip turns about there, so it is only ever bent, and never pulled. The
    line is told as places, close together.
    """

    def __init__(self, places, wide: float) -> None:
        self.places, self.wide = np.asarray(places, float), wide
        steps = np.linalg.norm(np.diff(self.places, axis=0), axis=1)
        self.along = np.concatenate([[0], np.cumsum(steps)])

        def rate(what):
            return np.gradient(what, self.along, axis=0, edge_order=2)
        ahead = rate(self.places)
        ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
        bend = rate(ahead)
        curved = np.linalg.norm(bend, axis=1)
        self.up = np.cross(bend / curved[:, None], ahead)
        self.up *= np.sign(self.up[len(self.up) // 2, 1])
        twist = -(rate(self.up) * bend).sum(axis=1) / curved
        self.lean = twist / curved                  # how far along the strip a line across it runs, for each unit across
        self.across = self.up + self.lean[:, None] * ahead
        ends = self.along + np.array([[-0.5], [0.5]]) * wide * self.lean
        self.left, self.long = float(ends.min()), float(ends.max() - ends.min())

    def flat(self, at: int, height: float) -> tuple[float, float]:
        """A place of the strip on its sheet, from the left and from the top: ``height`` is from the middle, up."""
        return self.along[at] + height * self.lean[at] - self.left, self.wide / 2 - height

    def mesh(self) -> Mesh:
        last = len(self.places) - 1

        def point(u, v):
            at = round(u * last)
            return self.places[at] + self.wide * (0.5 - v) * self.across[at]

        def place(u, v):
            x, y = self.flat(round(u * last), self.wide * (0.5 - v))
            return x / self.long, y / self.wide
        return surface(point, place, last, 6)


class Strips:
    """Any surface cut from top to bottom into strips, each laid flat as it comes and all of them side by side on one sheet.

    A strip is unrolled along its two edges: every length of an edge and every line from one edge to the other is kept, so
    what is lost is only what a strip has of a bend across itself.
    """

    def __init__(self, point: Callable, count: int, rows: int = 48, gap: float = 0.02) -> None:
        self.point, self.count, self.rows, self.edges = point, count, rows, []
        across = gap
        for number in range(count):
            left, right = (np.array([point((number + side) / count, v) for v in np.linspace(0, 1, rows + 1)], float) for side in (0, 1))
            edges = self._unrolled(left, right)
            middle = edges.mean(axis=0)
            turn = middle[-1] - middle[0]
            turn /= np.linalg.norm(turn)
            edges = edges @ np.array([[turn[1], turn[0]], [-turn[0], turn[1]]])
            edges += (across - edges[..., 0].min(), -edges[..., 1].min())
            across = edges[..., 0].max() + gap
            self.edges.append(edges)
        self.wide, self.deep = across, max(edges[..., 1].max() for edges in self.edges)

    @staticmethod
    def _unrolled(left, right) -> np.ndarray:
        """Two edges in the plane, joined as they are in space."""
        def away(one, two):
            return float(np.linalg.norm(one - two))

        def third(one, two, from_one, from_two):
            """The corner of a triangle over a side that is down already, on the far side of it."""
            side = two - one
            long = float(np.hypot(*side))
            along = (from_one ** 2 - from_two ** 2 + long ** 2) / (2 * long)
            out = max(from_one ** 2 - along ** 2, 0) ** 0.5
            return one + (along * side + out * np.array([-side[1], side[0]])) / long
        flat = [np.array([[0.0, 0.0], [away(left[0], right[0]), 0.0]])]
        for row in range(len(left) - 1):
            one, two = flat[-1]
            lower = third(one, two, away(left[row], left[row + 1]), away(right[row], left[row + 1]))
            flat.append(np.array([lower, third(lower, two, away(left[row + 1], right[row + 1]), away(right[row], right[row + 1]))]))
        return np.array(flat).transpose(1, 0, 2)

    def meshes(self) -> list[Mesh]:
        def one(number: int) -> Mesh:
            left, right = self.edges[number]

            def place(u, v):
                at = round(v * self.rows)
                x, y = left[at] + u * (right[at] - left[at])
                return x / self.wide, y / self.deep
            return surface(lambda u, v: self.point((number + u) / self.count, v), place, 6, self.rows)
        return [one(number) for number in range(self.count)]
