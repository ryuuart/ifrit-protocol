"""A pear and a jug on a table by a window: how light every place of them is, and the strokes that go round them.

Lengths are a jug's own: it is 1.6 high. ``x`` runs to the right, ``y`` toward whoever draws and ``z`` up. Nothing in here
knows of a brush. It answers lines on the page, and for every place of a line how light it is there, from 0 to 1.
"""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from math import cos, pi, radians, sin

import numpy as np

from sigil import Path, brush, paths, shapes

ABOVE = radians(16)                             # how far the eye looks down
EYE = np.array([0, cos(ABOVE), sin(ABOVE)])
WINDOW, BROAD, PANES = np.array([-0.72, 0.02, 0.62]), 0.13, 12     # the way to the window, how broad it is, and how many places of it are asked
SKY = 10                                        # and how many ways into the room besides


@dataclass
class Line:
    """A stroke that waits for a tool: its places on the page, how light each is, and how far off its own start each stands."""
    at: np.ndarray
    light: np.ndarray

    def __post_init__(self):
        self.along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(self.at, axis=0).T))])

    def path(self) -> Path:
        return Path.polygon(self.at, closed=False)

    def moved(self, x: float, y: float, scale: float = 1) -> "Line":
        return Line(self.at * scale + (x, y), self.light)

    def where(self, wanted: np.ndarray, least: int = 5) -> Iterator["Line"]:
        """The stretches of it where something holds, but for those too short to be drawn."""
        for start, end in np.flatnonzero(np.diff(np.concatenate([[False], wanted, [False]]))).reshape(-1, 2):
            if end - start >= least:
                yield Line(self.at[start:end], self.light[start:end])


@dataclass
class Surface:
    """A skin over two measures from 0 to 1, which of them goes round, and what is solid under it."""
    place: Callable[[np.ndarray, np.ndarray], np.ndarray]
    solid: Callable[[np.ndarray], np.ndarray] = lambda at: np.zeros(at.shape[:-1], bool)
    outward: float = 1.0
    light: np.ndarray = field(default=None, repr=False)

    def normal(self, along, turn) -> np.ndarray:
        step = 1e-3
        across = np.cross(self.place(along + step, turn) - self.place(along - step, turn),
                          self.place(along, turn + step) - self.place(along, turn - step))
        return self.outward * across / np.maximum(np.linalg.norm(across, axis=-1, keepdims=True), 1e-9)


def turned(outline: np.ndarray, foot: Sequence[float], lean: Callable = lambda z: 0 * z, wall: float | None = None,
           swell: Callable = lambda z, turn: 0 * z) -> Surface:
    """An outline of rows ``(radius, height)`` turned round an upright that may lean, solid, or as thick as its ``wall``."""
    steps, top = np.linspace(0, 1, len(outline)), outline[:, 1].max()

    def place(along, turn):
        along, turn = np.broadcast_arrays(along, 2 * pi * np.asarray(turn, float))
        out, z = np.interp(along, steps, outline[:, 0]), np.interp(along, steps, outline[:, 1])
        out = out * (1 + swell(z, turn))
        return np.stack([foot[0] + lean(z) + out * np.sin(turn), foot[1] + out * np.cos(turn), z], -1)

    def solid(at):
        x, y, z = at[..., 0] - foot[0] - lean(at[..., 2]), at[..., 1] - foot[1], at[..., 2]
        out = np.hypot(x, y)
        reach = np.interp(z, outline[:, 1], outline[:, 0]) * (1 + swell(z, np.arctan2(x, y))) - 0.012
        inside = (out < reach) & (z > 0) & (z < top)
        return inside if wall is None else inside & ((out > reach - wall) | (z < 0.1))

    return Surface(place, solid)


def handle(middle: np.ndarray, y: float, thick: float, broad: float) -> Surface:
    """A strap of clay along a line of rows ``(x, z)`` in the plane at ``y``."""
    steps, near = np.linspace(0, 1, len(middle)), middle[::3]
    way = np.gradient(middle, axis=0)
    out = np.stack([-way[:, 1], way[:, 0]], 1) / np.hypot(*way.T)[:, None]

    def place(along, turn):
        along, turn = np.broadcast_arrays(along, 2 * pi * np.asarray(turn, float))
        x, z = (np.interp(along, steps, middle[:, part]) + thick * np.cos(turn) * np.interp(along, steps, out[:, part])
                for part in (0, 1))
        return np.stack([x, y + broad * np.sin(turn), z], -1)

    def solid(at):
        near_it = (np.abs(at[..., 1] - y) < broad) & (at[..., 0] < middle[:, 0].max() + thick) & (at[..., 2] < 1.7)
        inside = np.zeros(at.shape[:-1], bool)
        asked = at[near_it]
        if len(asked):
            off = np.hypot(asked[:, None, 0] - near[:, 0], asked[:, None, 2] - near[:, 1]).min(1)
            inside[near_it] = (off / thick) ** 2 + ((asked[:, 1] - y) / broad) ** 2 < 0.9
        return inside

    return Surface(place, solid)


def table_at(depth: tuple[float, float], width: tuple[float, float]) -> Surface:
    """A flat table: along it to the right, and across it toward the eye."""
    def place(along, turn):
        along, turn = np.broadcast_arrays(np.asarray(along, float), turn)
        return np.stack([width[0] + (width[1] - width[0]) * along, depth[0] + (depth[1] - depth[0]) * turn, 0 * along], -1)
    return Surface(place)


class Still:
    """Things on a table in the light of one window, drawn at so many units to a length about a place of the page."""

    def __init__(self, things: dict[str, Surface], table: Surface, scale: float, middle: tuple[float, float],
                 window: Sequence[float] = WINDOW):
        self.things, self.table, self.scale, self.middle = {**things, "table": table}, table, scale, middle
        chance = np.random.default_rng(1).normal(size=(PANES, 3))
        self.window = np.asarray(window)
        self.panes = self.window + BROAD * chance
        self.panes /= np.linalg.norm(self.panes, axis=1)[:, None]
        round_about = 2 * pi * np.arange(SKY) * 0.618
        up = np.linspace(0.12, 0.95, SKY)
        self.sky = np.stack([np.sqrt(1 - up * up) * np.cos(round_about), np.sqrt(1 - up * up) * np.sin(round_about), up], 1)
        for surface in self.things.values():
            along, turn = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 140), indexing="ij")
            surface.light = self.lit(surface.place(along, turn), surface.normal(along, turn))

    def seen(self, at: np.ndarray) -> np.ndarray:
        """Where on the page a place of the room is seen."""
        across, toward, up = at[..., 0], at[..., 1], at[..., 2]
        return np.stack([self.middle[0] + self.scale * across,
                         self.middle[1] - self.scale * (up * cos(ABOVE) - toward * sin(ABOVE))], -1)

    def blocked(self, at: np.ndarray, way: np.ndarray, far: float, steps: int) -> np.ndarray:
        """Whether anything solid stands on the way from each place, by going that way a step at a time."""
        met = np.zeros(at.shape[:-1], bool)
        for step in np.geomspace(0.02, far, steps):
            left = ~met
            on = at[left] + step * way
            met[left] = np.any([thing.solid(on) for thing in self.things.values()], axis=0)
        return met

    def lit(self, at: np.ndarray, normal: np.ndarray) -> np.ndarray:
        """How light a place is: as much of the window and of the room as it faces and sees, and a little back from the table."""
        light = np.zeros(at.shape[:-1])
        for ways, much, far, steps in ((self.panes, 0.80 / PANES, 3.0, 44), (self.sky, 0.36 / SKY, 1.6, 16)):
            for way in ways:
                faced = np.clip(normal @ way, 0, 1)
                sees = faced > 0
                sees[sees] = ~self.blocked(at[sees] + 0.02 * normal[sees], way, far, steps)
                light += much * faced * sees
        back = np.clip(normal @ (0.75, -0.3, -0.45), 0, 1) * np.clip(at[..., 2] / 0.5, 0, 1)
        return np.clip(light + 0.02 + 0.20 * back, 0, 1)

    def line(self, name: str, along, turn) -> Iterator[Line]:
        """The parts that can be seen of a line on one of the things."""
        surface = self.things[name]
        along, turn = np.broadcast_arrays(np.asarray(along, float), np.asarray(turn, float))
        at, normal = surface.place(along, turn), surface.normal(along, turn)
        faces = normal @ EYE > 0.02
        faces[faces] = ~self.blocked(at[faces] + 0.02 * normal[faces], EYE, 3.0, 60)
        down, across = np.clip(along, 0, 1) * 89, turn % 1 * 139 if name != "table" else np.clip(turn, 0, 1) * 139
        row, column = down.astype(int).clip(0, 88), across.astype(int).clip(0, 138)
        lower, right, light = down - row, across - column, surface.light
        read = ((light[row, column] * (1 - right) + light[row, column + 1] * right) * (1 - lower)
                + (light[row + 1, column] * (1 - right) + light[row + 1, column + 1] * right) * lower)
        yield from Line(self.seen(at), read).where(faces)

    def rounds(self, name: str, count: int, between=(0.0, 1.0), slant: float = 0.0) -> list[Line]:
        """Rings round a thing, one above another."""
        turn = np.linspace(-0.5, 0.5, 170)
        return [line for along in np.linspace(*between, count + 2)[1:-1]
                for line in self.line(name, np.clip(along + slant * np.sin(2 * pi * turn), 0, 1), turn)]

    def lengths(self, name: str, count: int, between=(0.0, 1.0)) -> list[Line]:
        """Lines along a thing, side by side round it. On the table they run away from the eye."""
        along = np.linspace(*between, 170)
        return [line for turn in np.linspace(0, 1, count, endpoint=False) for line in self.line(name, along, np.full(170, turn))]

    def across_table(self, count: int) -> list[Line]:
        return self.lengths("table", count)

    def cast(self, at: np.ndarray) -> np.ndarray:
        """Where on the page the shadow falls of places above the table."""
        way = self.window / self.window[2]
        return self.seen(np.stack([at[:, 0] - at[:, 2] * way[0], at[:, 1] - at[:, 2] * way[1], 0 * at[:, 2]], -1))

    def outline(self, name: str) -> Path:
        """The edge of a thing as it is seen."""
        along, turn = np.meshgrid(np.linspace(0, 1, 400), np.linspace(0, 1, 500), indexing="ij")
        x, y = self.seen(self.things[name].place(along, turn)).reshape(-1, 2).T
        level = np.linspace(y.min(), y.max(), 200)
        ends = [(row, x[near].min(), x[near].max()) for row in level for near in [np.abs(y - row) < (level[1] - level[0])]]
        return Path.polygon([(left, row) for row, left, _ in ends] + [(right, row) for row, _, right in ends[::-1]])


def curve(places: Sequence[tuple[float, float]], count: int = 240) -> np.ndarray:
    drawn = shapes.curve(places)
    return np.array([drawn.point_at_length(at)[:2] for at in np.linspace(0, drawn.length(), count)])


def rising(places: Sequence[tuple[float, float]]) -> np.ndarray:
    """An outline from the foot up, whose heights never fall, so that a height has one radius."""
    drawn = curve(places)
    drawn[:, 1] = np.maximum.accumulate(drawn[:, 1]) + np.linspace(0, 1e-4, len(drawn))
    return drawn


PEAR = rising([(0.02, 0.0), (0.30, 0.015), (0.50, 0.13), (0.59, 0.38), (0.50, 0.66), (0.33, 0.87), (0.235, 1.05), (0.185, 1.18),
               (0.10, 1.25), (0.012, 1.262)])
JUG = rising([(0.02, 0.0), (0.40, 0.0), (0.43, 0.05), (0.40, 0.10), (0.58, 0.36), (0.665, 0.66), (0.60, 0.98), (0.42, 1.22), (0.345, 1.40),
              (0.375, 1.58), (0.43, 1.70)])
STRAP = [(-0.33, 1.52), (-0.60, 1.60), (-0.88, 1.42), (-0.92, 1.12), (-0.80, 0.84), (-0.60, 0.70)]
STALK = np.array([(0.02, 1.24), (0.05, 1.36), (0.13, 1.47), (0.20, 1.52)])


def bowed(z: np.ndarray) -> np.ndarray:
    """How far to the right the pear leans at a height: a fruit is not turned on a wheel."""
    return 0.10 * np.clip(z, 0, None) ** 2


def spout(z: np.ndarray, turn: np.ndarray) -> np.ndarray:
    """How far the lip is pulled out, to the right and a little toward the eye."""
    off = (turn - 1.25 + pi) % (2 * pi) - pi
    return 0.42 * np.clip((z - 1.34) / 0.36, 0, 1) ** 1.6 * np.exp(-((off / 0.36) ** 2))


def pear(x: float, y: float) -> Surface:
    return turned(PEAR, (x, y), lean=bowed)


def jug(x: float, y: float) -> dict[str, Surface]:
    """The jug, the strap that is its handle, and the inside of its neck."""
    neck = JUG[JUG[:, 1] > 1.16] - (0.05, 0)
    inside = turned(neck, (x, y), swell=spout)
    return {"jug": turned(JUG, (x, y), wall=0.05, swell=spout), "handle": handle(curve(STRAP, 60) + (x, 0), y, 0.05, 0.10),
            "neck": Surface(inside.place, outward=-1)}


def silhouette(still: Still) -> Path:
    """The jug as one region of the page, with the hole that its handle leaves."""
    strap = still.seen(still.things["handle"].place(np.linspace(0, 1, 60), 0.25))
    return paths.union(still.outline("jug"), brush.ribbon(Path.polygon(strap, closed=False), 0.13 * still.scale))
