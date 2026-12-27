"""The one drawing that everything here comes of: how far each place is from the edge of a mark.

A mark is a path. Its field is an array, and what a tool leaves is another, of heights, worked out from it. Both are in units of the
scene and hold what a picture cannot, numbers finer than 256 levels, so the body, the way it faces and the shade in it agree.
"""

from dataclasses import dataclass
from functools import cached_property
from math import cos, pi, sin

import numpy as np

from sigil import Path
from sigil.io import image
from sigil.world import Mesh

__all__ = ["Field", "disc", "field", "levelled", "noise", "sampled", "sheet", "sides", "sky", "turned_map", "ways"]


@dataclass(frozen=True, eq=False)
class Field:
    """A sheet ``wide`` by ``high``, of which ``edge`` says how far inside the mark each place is, and less than 0 outside it.

    Its rows go down from the top, ``density`` of them to a unit, and y goes up, with 0 in the middle of the sheet.
    """

    edge: np.ndarray
    wide: float
    high: float
    density: float
    seed: int = 1

    @cached_property
    def x(self) -> np.ndarray:
        columns = self.edge.shape[1]
        return np.broadcast_to((np.arange(columns) + 0.5) * self.wide / columns - self.wide / 2, self.edge.shape)

    @cached_property
    def y(self) -> np.ndarray:
        rows = self.edge.shape[0]
        return np.broadcast_to((self.high / 2 - (np.arange(rows) + 0.5) * self.high / rows)[:, None], self.edge.shape)

    @cached_property
    def inward(self) -> tuple[np.ndarray, np.ndarray]:
        """Which way it is away from the edge, a step one unit long, to the right and up."""
        down, across = np.gradient(self.edge * self.density)
        length = np.hypot(across, down) + 1e-6
        return across / length, -down / length

    @cached_property
    def along(self) -> np.ndarray:
        """How far on along the edge a place is, true where the edge is straight."""
        across, up = self.inward
        return self.y * across - self.x * up

    def noise(self, size: float, octaves: int = 4, seed: int = 0, stretch: float = 1) -> np.ndarray:
        """Chance about 0, from -1 to 1, that comes and goes over ``size`` units, ``stretch`` times as far to the sides."""
        return noise(self.edge.shape, size * self.density, octaves, self.seed * 101 + seed, stretch)


def field(mark: Path, wide: float, high: float, density: float, reach: float = 0.2, seed: int = 1) -> Field:
    """How far each place of a sheet is from the edge of a mark, looked for no farther off than ``reach``.

    What is inside is what the pen fills. Each short line of the outline is asked only of the places near it, and adds a turn to all
    that lie to its right, so what is inside an outline has turns that do not come to 0.
    """
    rows, columns = round(high * density), round(wide * density)
    nearest, turns = np.full((rows, columns), reach * reach), np.zeros((rows, columns + 1))
    across, down = (np.arange(columns) + 0.5) * wide / columns - wide / 2, (np.arange(rows) + 0.5) * high / rows - high / 2
    for ring in mark.subpaths():
        points = np.asarray(ring.points(0.004 / density), float)     # so fine that a bowl has no corners to mirror
        for (x, y), (to_x, to_y) in zip(points, np.roll(points, -1, 0)):
            step_x, step_y = to_x - x, to_y - y
            length = step_x * step_x + step_y * step_y
            if length < 1e-14:
                continue
            left, right = np.searchsorted(across, (min(x, to_x) - reach, max(x, to_x) + reach))
            top, foot = np.searchsorted(down, (min(y, to_y) - reach, max(y, to_y) + reach))
            if left < right and top < foot:
                off_x, off_y = across[left:right][None] - x, down[top:foot][:, None] - y
                share = np.clip((off_x * step_x + off_y * step_y) / length, 0, 1)
                away = (off_x - share * step_x) ** 2 + (off_y - share * step_y) ** 2
                np.minimum(nearest[top:foot, left:right], away, out=nearest[top:foot, left:right])
            first, last = np.searchsorted(down, (min(y, to_y), max(y, to_y)))
            crossed = np.arange(first, last)
            if len(crossed):
                at = np.searchsorted(across, x + (down[crossed] - y) / step_y * step_x)
                np.add.at(turns, (crossed, at), np.sign(step_y))
    inside = np.rint(np.cumsum(turns, 1)[:, :-1]) != 0
    return Field(np.where(inside, 1, -1) * np.sqrt(nearest), wide, high, density, seed)


def noise(shape: tuple[int, int], size: float, octaves: int, seed: int, stretch: float = 1) -> np.ndarray:
    """Chance at places ``size`` pixels apart and a smooth way between them, with finer added at half the strength."""
    chance, total, strength = np.random.default_rng(seed), np.zeros(shape), 1.0
    rows, columns = shape
    for _ in range(octaves):
        if size < 1:
            break
        cells = chance.random((int(rows / size) + 3, int(columns / size / stretch) + 3)) * 2 - 1
        down, across = np.arange(rows) / size, np.arange(columns) / size / stretch
        row, column = down.astype(int), across.astype(int)
        part_down, part_across = down - row, across - column
        part_down, part_across = part_down ** 2 * (3 - 2 * part_down), part_across ** 2 * (3 - 2 * part_across)
        lines = cells[:, column] * (1 - part_across) + cells[:, column + 1] * part_across
        total += strength * (lines[row] * (1 - part_down[:, None]) + lines[row + 1] * part_down[:, None])
        size, strength = size / 2, strength / 2
    return total / 1.4


def sampled(heights: np.ndarray, at: Field, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Heights at places of a sheet, mixed of the four beside each."""
    rows, columns = heights.shape
    across = np.clip((x / at.wide + 0.5) * columns - 0.5, 0, columns - 1.001)
    down = np.clip((0.5 - y / at.high) * rows - 0.5, 0, rows - 1.001)
    column, row = across.astype(int), down.astype(int)
    right, low = across - column, down - row
    return ((heights[row, column] * (1 - right) + heights[row, column + 1] * right) * (1 - low)
            + (heights[row + 1, column] * (1 - right) + heights[row + 1, column + 1] * right) * low)


def sheet(at: Field, heights: np.ndarray, every: int = 3) -> Mesh:
    """The face of a body, with a point at every few places of a field and the ones beside the edge of the mark moved onto it, so that
    the edge is a line and no stair. It says of itself that it is flat, and a map says which way it faces."""
    rows, columns = (max(2, round(count / every) + 1) for count in heights.shape)
    x, y = np.meshgrid(np.linspace(-at.wide / 2, at.wide / 2, columns), np.linspace(at.high / 2, -at.high / 2, rows))
    edge, (across, up) = sampled(at.edge, at, x, y), (sampled(part, at, x, y) for part in at.inward)
    near = (np.abs(edge) < 0.6 * every / at.density) & (np.hypot(across, up) > 0.8)
    near[[0, -1]] = near[:, [0, -1]] = False
    while True:
        to_x, to_y = np.where(near, x - edge * across, x), np.where(near, y - edge * up, y)
        thin = crushed(to_x, to_y) & near
        if not thin.any():
            return grid(to_x, to_y, sampled(heights, at, to_x, to_y), at)
        near &= ~thin


def crushed(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The points of a net that have a triangle at them turned over or with next to nothing in it. One such shows as a black or white speck."""
    least = 0.12 * abs((x[0, -1] - x[0, 0]) * (y[-1, 0] - y[0, 0])) / (x.shape[0] - 1) / (x.shape[1] - 1)
    found = np.zeros(x.shape, bool)
    corners = {"left": np.s_[:-1, :-1], "right": np.s_[:-1, 1:], "under": np.s_[1:, :-1], "far": np.s_[1:, 1:]}
    for names in (("left", "under", "right"), ("right", "under", "far")):
        (ax, ay), (bx, by), (cx, cy) = ((x[corners[name]], y[corners[name]]) for name in names)
        small = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay) < least
        for name in names:
            found[corners[name]] |= small
    return found


def disc(at: Field, heights: np.ndarray, radius: float, every: int = 3) -> Mesh:
    """The same as a round face, with its points on circles about the middle, the outermost of them its rim."""
    rings, spokes = max(3, round(radius * at.density / every)), max(24, round(6.28 * radius * at.density / every))
    around, out = np.meshgrid(np.linspace(pi / 2, -1.5 * pi, spokes), np.linspace(radius, 0, rings))
    x, y = out * np.cos(around), out * np.sin(around)
    return grid(x, y, sampled(heights, at, x, y), at)


def grid(x: np.ndarray, y: np.ndarray, z: np.ndarray, at: Field) -> Mesh:
    rows, columns = x.shape
    corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    below = corner + columns
    return Mesh.triangles(np.stack([x, y, z], -1).reshape(-1, 3).tolist(),
                          np.stack([corner, below, corner + 1, corner + 1, below, below + 1], 1).ravel().tolist(),
                          [(0.0, 0.0, 1.0)] * x.size,
                          np.stack([x / at.wide + 0.5, 0.5 - y / at.high], -1).reshape(-1, 2).tolist())


def sides(at: Field, heights: np.ndarray, thick: float, every: int = 6, radius: float = 0) -> Mesh:
    """The wall from the rim of a face down to its back, and the back. Without them light comes in under the face and lies in the hollows."""
    wide, high = at.wide / 2, at.high / 2
    if radius:
        around = np.linspace(0, 2 * pi, max(48, round(6.28 * radius * at.density / every)))
        walls = [(radius * np.cos(around), radius * np.sin(around), np.cos(around), np.sin(around))]
    else:
        walls = []
        for x, y, to_x, to_y, way in ((-wide, -high, wide, -high, (0, -1)), (wide, -high, wide, high, (1, 0)), (wide, high, -wide, high, (0, 1)),
                                      (-wide, high, -wide, -high, (-1, 0))):
            on = np.linspace(0, 1, max(2, round(max(abs(to_x - x), abs(to_y - y)) * at.density / every)))
            walls.append((x + (to_x - x) * on, y + (to_y - y) * on, 0 * on + way[0], 0 * on + way[1]))
    points, facing, places, triangles = [], [], [], []
    for x, y, out_x, out_y in walls:
        count, first = len(x), sum(map(len, points))
        points.append(np.column_stack([np.tile(x, 2), np.tile(y, 2), np.concatenate([sampled(heights, at, x, y), np.full(count, -thick)])]))
        facing.append(np.column_stack([np.tile(out_x, 2), np.tile(out_y, 2), np.zeros(2 * count)]))
        places.append(np.column_stack([np.tile(x / at.wide + 0.5, 2), np.tile(0.5 - y / at.high, 2)]))   # what the rim shows runs on down
        rim = first + np.arange(count - 1)
        triangles.append(np.stack([rim, rim + count, rim + 1, rim + 1, rim + count, rim + count + 1], 1).ravel())
    first, foot = sum(map(len, points)), np.concatenate([np.column_stack(wall[:2])[:-1] for wall in walls])
    points.append(np.column_stack([foot, np.full(len(foot), -thick)]))
    facing.append(np.tile((0.0, 0.0, -1.0), (len(foot), 1)))
    places.append(foot / (at.wide, at.high) + 0.5)
    fan = first + np.arange(1, len(foot) - 1)
    triangles.append(np.stack([np.full_like(fan, first), fan + 1, fan], 1).ravel())
    return Mesh.triangles(*(np.concatenate(each).tolist() for each in (points, triangles, facing, places)))


def ways(heights: np.ndarray, density: float) -> tuple[np.ndarray, np.ndarray]:
    """Which way each place faces, a step one unit long, and how much of its light that leaves it.

    On a crease a place is part of one wall and part of the other. The mean of the ways they face is between the two, and shorter than
    a step. It has to be made as long as one to be drawn, and level at the foot of a V it would be a bright thread there, so what it was
    short of is told apart, for the colour.
    """
    high = np.pad(heights * density, 1, mode="edge")
    middle = high[1:-1, 1:-1]
    total = np.zeros((*heights.shape, 3))
    for across in (high[1:-1, 2:] - middle, middle - high[1:-1, :-2]):
        for down in (high[2:, 1:-1] - middle, middle - high[:-2, 1:-1]):
            total += np.dstack([-across, down, np.ones_like(across)]) / (4 * np.sqrt(1 + across ** 2 + down ** 2))[..., None]
    length = np.linalg.norm(total, axis=2)
    return total / length[..., None], length


def levelled(heights: np.ndarray, radius: float) -> np.ndarray:
    """Heights as a liquid leaves them: each place the mean of what is ``radius`` places round it, asked three times."""
    size = max(1, round(radius))
    for _ in range(3):
        for axis in (0, 1):
            added = np.cumsum(np.pad(heights, [(size + 1, size) if each == axis else (0, 0) for each in (0, 1)], mode="edge"), axis)
            wide = 2 * size + 1
            heights = (added[wide:] - added[:-wide] if axis == 0 else added[:, wide:] - added[:, :-wide]) / wide
    return heights


def turned_map(facing: np.ndarray):
    """Ways as a normal map, green toward the top.

    workaround: a map has 256 levels, a third of a degree or more apart, and polished metal shows each as a band. What a place falls short
    of or goes past its level by is left to chance, so that the bands are a grain too fine to be seen. What is flat has no bands, and is
    left the same all over, since a clear glaze would show even that grain.
    """
    chance = np.where(facing[..., 2:] > 0.99999, 0.5, np.random.default_rng(1).random(facing.shape))
    return image(np.floor((facing * 0.5 + 0.5) * 255 + chance).astype(np.uint8))


def sky(heights: np.ndarray, density: float, far: float = 0.3, ways: int = 16) -> np.ndarray:
    """What share of an even sky each place has over it, for how it faces and past what stands round it.

    In each of some directions the horizon is the steepest line up to anything within ``far``. It is asked of every other place and
    mixed between them.
    """
    low = heights[::2, ::2]
    rows, columns = low.shape
    seen, steps = np.zeros_like(low), np.unique(np.rint(np.geomspace(1, max(2, far * density / 2), 11)).astype(int))
    tilt_down, tilt_across = np.gradient(low * density / 2)
    down, across = np.arange(rows), np.arange(columns)
    for way in range(ways):
        right, under = cos(2 * pi * way / ways), sin(2 * pi * way / ways)
        horizon = np.full_like(low, -1e9)
        for step in steps:
            to_x, to_y = round(right * step), round(under * step)
            stands = low[np.clip(down + to_y, 0, rows - 1)][:, np.clip(across + to_x, 0, columns - 1)]
            np.maximum(horizon, (stands - low) * density / 2 / max(1e-6, (to_x ** 2 + to_y ** 2) ** 0.5), out=horizon)
        # Of the slice of sky this way, weighed by how squarely the place faces it, what is over the horizon.
        leans = tilt_across * right + tilt_down * under
        angle = np.arctan(np.maximum(horizon, leans))
        seen += np.cos(angle) ** 2 - leans * (pi / 2 - angle - np.sin(angle) * np.cos(angle))
    seen = np.clip(seen / ways / np.sqrt(1 + tilt_across ** 2 + tilt_down ** 2), 0, 1)
    full = np.repeat(np.repeat(seen, 2, 0), 2, 1)[:heights.shape[0], :heights.shape[1]]
    smooth = np.pad(full, 1, mode="edge")
    return (smooth[:-2, 1:-1] + smooth[2:, 1:-1] + smooth[1:-1, :-2] + smooth[1:-1, 2:] + 2 * full) / 6
