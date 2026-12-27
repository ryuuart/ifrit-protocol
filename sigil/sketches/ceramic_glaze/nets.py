"""What draws itself in a glaze as it cools: cracks that end on one another, crystals that grow until they meet, and spots that are drawn out.

A crack relieves the pull on both sides of it. So the next one opens where it is farthest from any other, runs across the pane by the
shorter way and stops where it meets an older one, which it meets square, since along the older one there is no pull left. Crystals
start at points and grow alike on every side, and where two fronts meet they stop on a straight line. The first is a net of four-sided
panes with joints like a T, and the second one of cells.
"""

from functools import lru_cache
from math import atan2, cos, pi, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Graphics
from sigil.compositor import shader

from .flow import Coat
from .forms import noise

LONGEST = 2.0                                   # the longest hold that a drawing of crystals can say
ROWS, COLUMNS = 96, 208                         # places at which it is known how far the next crack is


class Crack(NamedTuple):
    path: np.ndarray                            # how far across and how far down the drawing, from 0 to 1
    early: bool
    born: float                                 # when it opened, of all of them


def pane(depth, apart: float):
    """How wide a pane is, in units, where the glaze is so deep: ``apart`` where it is a millimetre, and wider the deeper it is."""
    return apart * np.clip(depth, 0.3, 2.2) ** 0.7


@lru_cache(maxsize=64)
def cracks(coat: Coat, apart: float = 0.12, *, seed: int = 1, most: int = 700, first: int = 14, climb: float = 0.5) -> tuple[Crack, ...]:
    """The net in a coat, in the order it opened. ``apart`` is how wide a pane is where the glaze is a millimetre deep.

    The first few are of another kind: the whole pot is stretched when they open, so they run far and climb round it.
    """
    chance = np.random.default_rng(seed)
    grid = coat.form.grid(ROWS, COLUMNS)
    rows, columns = np.linspace(0, coat.depth.shape[0] - 1, ROWS).astype(int), np.linspace(0, coat.depth.shape[1] - 1, COLUMNS).astype(int)
    depth = coat.depth[rows][:, columns]
    wanted = pane(depth, apart)
    places, far = grid.places, np.full(depth.shape, 9.0, np.float32)
    slab, length, step = bool(coat.form.width), coat.form.length, 0.006
    round_, widening = grid.round, np.gradient(grid.line[:, 0], grid.step)
    luck = 0.75 + 0.5 * chance.random(depth.shape)
    found: list[Crack] = []

    def look(sheet, across, down):
        """A number of a sheet between the places it is known at."""
        x, y = across % 1 * (COLUMNS - 1), min(max(down, 0), 0.9999) * (ROWS - 1)
        column, row = min(int(x), COLUMNS - 2), min(int(y), ROWS - 2)
        x, y = x - column, y - row
        return ((sheet[row, column] * (1 - x) + sheet[row, column + 1] * x) * (1 - y)
                + (sheet[row + 1, column] * (1 - x) + sheet[row + 1, column + 1] * x) * y)

    def uphill(across, down):
        """The way that the next crack lies: round and along."""
        row, wide = min(int(max(down, 0) * ROWS), ROWS - 1), round_[min(int(max(down, 0) * ROWS), ROWS - 1)]
        near = 0.012
        return ((look(far, across - near / wide, down) - look(far, across + near / wide, down)) / (2 * near),
                (look(far, across, down - near / length) - look(far, across, down + near / length)) / (2 * near), row)

    for number in range(most):
        early = number < first
        room = np.where(depth > 0.06, far / (wanted * (2.6 if early else 1)) * luck, 0)
        if room.max() < 0.5:
            if not early:
                break
            continue
        row, column = np.unravel_index(room.argmax(), room.shape)
        if number == 0:
            column = int(chance.integers(COLUMNS))
        across, down = column / (COLUMNS - 1), row / (ROWS - 1)
        toward = uphill(across, down)
        heading = (climb + 0.4 * chance.normal()) * (1 if chance.random() < 0.8 else -1) if early else (
            atan2(toward[1], toward[0]) + 0.35 * chance.normal() if far[row, column] < 5 else chance.random() * pi)
        ends = []
        for start in (heading, heading + pi):
            x, y, angle, sway, way = across, down, start, 0.0, []
            for walked in range(700 if early else 260):
                at = min(int(max(y, 0) * ROWS), ROWS - 1)
                sway = 0.94 * sway + (0.016 if early else 0.026) * chance.normal()
                # A straight way over a form that opens turns toward the open end, as a line past the middle of a disc leads out of it.
                angle += sway * 0.35 + step * cos(angle) * widening[at] / max(round_[at] / tau, 0.02)
                close = look(far, x, y)
                if walked > 3 and close < 0.030:
                    toward = uphill(x, y)
                    turn = (atan2(toward[1], toward[0]) - angle + pi) % tau - pi
                    if abs(turn) < 1.9:
                        angle += 0.45 * turn
                x, y = x + step * cos(angle) / round_[at], y + step * sin(angle) / length
                if slab and not 0.004 < x < 0.996 or not 0.0 < y < 1:
                    break
                if look(depth, x, y) < 0.05:
                    break
                way.append((x, y))
                if walked > 3 and close < 0.0065:
                    break
            ends.append(way)
        path = [*reversed(ends[1]), (across, down), *ends[0]]
        if len(path) < 6:
            far[row, column] = 0
            continue
        path = np.array(path)
        found.append(Crack(path, early, number))
        thinned = path[::3]
        spots = np.stack([enlarged_at(places[..., part], thinned) for part in range(3)], -1)
        # Two walls of one pot stand back to back. How far it is along the outline tells them apart.
        along = np.abs(np.arange(ROWS)[:, None] * grid.step - thinned[:, 1] * length) * 0.6
        away = np.sqrt(((places[:, :, None] - spots) ** 2).sum(-1))
        far = np.minimum(far, np.maximum(away, along[:, None]).min(-1))
    return tuple(crack._replace(born=crack.born / max(len(found), 1)) for crack in found)


def enlarged_at(sheet: np.ndarray, at: np.ndarray) -> np.ndarray:
    x, y = at[:, 0] % 1 * (sheet.shape[1] - 1), np.clip(at[:, 1], 0, 1) * (sheet.shape[0] - 1)
    column, row = np.minimum(x.astype(int), sheet.shape[1] - 2), np.minimum(y.astype(int), sheet.shape[0] - 2)
    x, y = x - column, y - row
    return ((sheet[row, column] * (1 - x) + sheet[row, column + 1] * x) * (1 - y)
            + (sheet[row + 1, column] * (1 - x) + sheet[row + 1, column + 1] * x) * y)


def drawn(coat: Coat, net, wide: float = 0.0045, size: tuple[int, int] = (2048, 1024)) -> Graphics:
    """A net as marks for the color and the coat: red for the first cracks, green for the later ones and blue for when each opened.

    Each is as wide on the pot wherever it is. A program lays a drawing out at its own size, so what the net is shown on is as large.
    """
    pen, grid = Graphics(*size), coat.form.grid(ROWS, COLUMNS)
    pen.clear("black")
    pen.no_stroke()
    length = coat.form.length
    for crack in net:
        path, half = crack.path, wide * (0.5 if crack.early else 0.32)
        round_ = np.interp(path[:, 1], np.linspace(0, 1, ROWS), grid.round)
        ahead = np.gradient(path, axis=0) * np.stack([round_, np.full(len(path), length)], 1)
        ahead /= np.maximum(np.hypot(*ahead.T), 1e-9)[:, None]
        thin = half * np.minimum(1, np.minimum(np.arange(len(path)), np.arange(len(path))[::-1]) / 5 + 0.4)
        aside = np.stack([-ahead[:, 1] * thin / round_, ahead[:, 0] * thin / length], 1)
        edge = np.concatenate([path + aside, (path - aside)[::-1]]) * size
        pen.fill(f"rgb({255 * crack.early:d} {255 * (not crack.early):d} {255 * crack.born:.0f})")
        low, high = edge[:, 0].min(), edge[:, 0].max()
        for turn in range(-2, 3):
            if high + turn * size[0] > 0 and low + turn * size[0] < size[0]:
                pen.polygon(edge + (turn * size[0], 0))
    return pen


OPENED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let net = sample(input0, uv);
    let there = max(net.r, net.g);
    return vec4<f32>(net.rgb * step(net.b, params.until * max(there, 0.01)), 1.0);
}
"""
GROWN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let crystal = sample(input0, uv);
    return vec4<f32>(smoothstep(0.0, 0.035, params.hold - crystal.r * params.longest), crystal.g, 0.0, 1.0);
}
"""


def opened(net: Graphics, until: float):
    """As much of a drawn net as is there when so much of the cooling is done, from 0 to 1."""
    return shader(OPENED, net, until=until)


def grown(crystals_, hold: float):
    """What has come out of a glaze after a hold of so long."""
    return shader(GROWN, crystals_, hold=hold, longest=LONGEST)


@lru_cache(maxsize=64)
def crystals(coat: Coat, *, count: int = 34, seed: int = 4, size: float = 0.17) -> np.ndarray:
    """Discs of needles from a few seeds: how long a hold it takes until a place is crystal, how its needle shines, and which way it lies.

    Each has grown since it was born, alike on every side, and holds what it came to first.
    """
    chance, grid = np.random.default_rng(seed), coat.grid
    places, deep = grid.places, coat.depth
    fit = np.flatnonzero((grid.outside | bool(coat.form.width)) & (deep.mean(1) > 0.2))
    weight = grid.round[fit] / grid.round[fit].sum()
    seeds = []
    for _ in range(count):
        # Of some places by chance the one that is farthest from the seeds there are: near one, the melt has spent what a crystal is made of.
        tried = np.stack([chance.choice(fit, 6, p=weight), chance.integers(places.shape[1], size=6)], 1)
        alone = [min((np.linalg.norm(places[tuple(one)] - places[tuple(other)]) for other in seeds), default=0) for one in tried]
        seeds.append(tried[int(np.argmax(alone))])
    seeds = np.array(seeds)
    born = chance.random(count) ** 1.5 * 0.75
    first, who, near = np.full(deep.shape, 9.0, np.float32), np.zeros(deep.shape, np.int32), np.zeros(deep.shape, np.float32)
    for number, (row, column) in enumerate(seeds):
        away = np.sqrt(((places - places[row, column]) ** 2).sum(-1))
        front = away / size + born[number]
        nearer = front < first
        first, who, near = np.where(nearer, front, first), np.where(nearer, number, who), np.where(nearer, away, near)
    middle = places[seeds[:, 0], seeds[:, 1]][who]
    off = places - middle
    down = np.stack([grid.along[:, :1] * np.sin(grid.around), np.repeat(grid.along[:, 1:], places.shape[1], 1),
                     grid.along[:, :1] * np.cos(grid.around)], -1)
    around = np.stack([np.cos(grid.around), 0 * grid.around, -np.sin(grid.around)], -1)
    if coat.form.width:
        down, around = np.stack([0 * off[..., 0], np.repeat(grid.along[:, 1:], places.shape[1], 1), np.repeat(grid.along[:, :1], places.shape[1], 1)],
                                -1), np.array((1.0, 0, 0))
    turn = np.arctan2((off * down).sum(-1), (off * around).sum(-1))
    # Needles fork as they grow, so there are as many to a length at the edge as in the middle.
    needles = 0.55 * noise(np.stack([8 * np.cos(turn), 8 * np.sin(turn), near * 5 + who * 3.1], -1), seed) + 0.45 * noise(
        np.stack([26 * np.cos(turn), 26 * np.sin(turn), near * 9 + who * 5.3], -1), seed + 1)
    first = first + np.clip((0.22 - deep) / 0.1, 0, 1) ** 2 * 2
    # A sheaf opens to two sides before it closes to a disc.
    fan = 0.72 + 0.28 * np.cos(2 * turn + who * 1.7)
    shine = np.clip((0.25 + 1.0 * needles) * fan + 0.35 * np.exp(-near / 0.008), 0, 1)
    return np.stack([np.minimum(first / LONGEST, 1), shine, (turn / tau) % 1], -1).astype(np.float32)


def cells(places: np.ndarray, seed: int, amount: float = 1) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Of points strewn in space, one to a whole place: how far the nearest is, how far the next one, and a number the nearest has by chance.

    With an ``amount`` under 1 only so many of them are there.
    """
    by_chance = np.random.default_rng(seed).random((32, 32, 32, 4), np.float32)
    whole = np.floor(places)
    near, second, luck = (np.full(places.shape[:-1], start, np.float32) for start in (9.0, 9.0, 0.0))
    for index in np.ndindex(3, 3, 3):
        cell = whole + index - 1
        key = cell.astype(np.int32) & 31
        point = by_chance[key[..., 0], key[..., 1], key[..., 2]]
        away = np.sqrt(((cell + 0.12 + 0.76 * point[..., :3] - places) ** 2).sum(-1))
        away = np.where(point[..., 3] < amount, away, 9)
        nearer = away < near
        second = np.where(nearer, near, np.minimum(second, away))
        near, luck = np.where(nearer, away, near), np.where(nearer, point[..., 3] / amount, luck)
    return near, second, luck


@lru_cache(maxsize=64)
def spots(coat: Coat, size: float = 0.02, long: float = 1, *, amount: float = 0.6, seed: int = 8) -> np.ndarray:
    """What bubbles brought up and left at the surface: a spot for each, drawn out down the wall so many times as long as it is wide."""
    grid = coat.grid
    if long > 1:
        # Down the wall it is counted along the wall, so that a spot is drawn out the way that the glaze ran.
        far = (np.arange(len(grid.line)) * grid.step)[:, None]
        wide = max(float(grid.line[:, 0].max()), 0.05)
        places = np.stack([wide * np.sin(grid.around) / size + 0 * far, far / size / long + 0 * grid.around,
                           wide * np.cos(grid.around) / size + 0 * far], -1)
    else:
        places = grid.places / size
    near, _, luck = cells(places.astype(np.float32), seed, amount)
    held = np.clip((1.1 - near / (0.2 + 0.3 * luck)) / 0.35, 0, 1) * np.clip(coat.depth / 0.2 - 0.5, 0, 1)
    return np.stack([held, 0.35 + 0.4 * luck, 0 * held], -1).astype(np.float32)


class Joint(NamedTuple):
    place: tuple[float, float]                  # on the drawing, from 0 to 1
    square: float                               # how far from square the later crack meets the older one, in degrees


def joints(coat: Coat, net: tuple[Crack, ...]) -> list[Joint]:
    """Every place where a crack ends on an older one, measured on the drawn net."""
    grid, found = coat.form.grid(ROWS, COLUMNS), []
    for number, crack in enumerate(net):
        for end, before in ((crack.path[0], crack.path[min(4, len(crack.path) - 1)]), (crack.path[-1], crack.path[-min(5, len(crack.path))])):
            size = np.array([np.interp(end[1], np.linspace(0, 1, ROWS), grid.round), coat.form.length])
            nearest, older = 9.0, None
            for other in net[:number]:
                away = np.hypot(*((other.path - end) * size).T)
                at = int(away.argmin())
                if away[at] < nearest:
                    nearest, older = away[at], other.path[max(at - 3, 0)] - other.path[min(at + 3, len(other.path) - 1)]
            if older is not None and nearest < 0.013:
                own, across = (end - before) * size, older * size
                turned = np.degrees(np.arccos(np.clip(abs(own @ across) / max(np.hypot(*own) * np.hypot(*across), 1e-9), 0, 1)))
                found.append(Joint((float(end[0]), float(end[1])), 90 - float(turned)))
    return found
