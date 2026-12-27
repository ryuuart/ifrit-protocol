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

from .coat import Coat
from .forms import noise

LONGEST = 6.0                                   # the longest hold that a drawing of crystals can say, in hours
ROWS, COLUMNS = 96, 208                         # places at which it is known how far the next crack is


class Crack(NamedTuple):
    path: np.ndarray                            # how far across and how far down the drawing, from 0 to 1
    early: bool
    born: float                                 # when it opened, of all of them
    ends: int = 2                               # how many of its two ends came to another crack or to an edge of the glaze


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
    older = np.zeros((0, 2))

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

    def nearest(across, down, wide):
        """The nearest place on an older crack: how far it is, which way it lies, and where."""
        aside = older[:, 0] - across if slab else (older[:, 0] - across + 0.5) % 1 - 0.5
        away = np.hypot(aside * wide, (older[:, 1] - down) * length)
        at = int(away.argmin())
        return away[at], atan2((older[at, 1] - down) * length, aside[at] * wide), (across + aside[at], older[at, 1])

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
        ends, landed = [], 0
        for start in (heading, heading + pi):
            x, y, angle, sway, way = across, down, start, 0.0, []
            for walked in range(700 if early else 260):
                at = min(int(max(y, 0) * ROWS), ROWS - 1)
                sway = 0.94 * sway + (0.016 if early else 0.018) * chance.normal()
                # A straight way over a form that opens turns toward the open end, as a line past the middle of a disc leads out of it.
                angle += sway * 0.35 + step * cos(angle) * widening[at] / max(round_[at] / tau, 0.02)
                close = look(far, x, y)
                turns = max(0.034, 0.36 * wanted[min(at, ROWS - 1), min(int(x % 1 * COLUMNS), COLUMNS - 1)])
                if walked > 3 and close < turns + 0.02 and len(older):
                    # Along the older crack there is no pull left, so what comes near one is drawn round until it goes at it square.
                    left, way_to, there = nearest(x, y, round_[at])
                    turn = (way_to - angle + pi) % tau - pi
                    if left < 1.3 * step:
                        way.append(there)
                        landed += 1
                        break
                    if left < turns and abs(turn) < 2.2:
                        angle += turn * min(1, 1.9 * step / left)
                x, y = x + step * cos(angle) / round_[at], y + step * sin(angle) / length
                if slab and not 0.004 < x < 0.996 or not 0.0 < y < 1 or look(depth, x, y) < 0.05:
                    landed += 1
                    break
                way.append((x, y))
            ends.append(way)
        path = [*reversed(ends[1]), (across, down), *ends[0]]
        if len(path) < 6:
            far[row, column] = 0
            continue
        path = np.array(path)
        inner = path[7:-7]
        if len(inner) and not early and np.mean([look(far, *place) < 0.3 * look(wanted, *place) for place in inner]) > 0.25:
            # It would run beside an older one, where what it would relieve is relieved already.
            far[row, column] = 0
            continue
        found.append(Crack(path, early, number, landed))
        older = np.concatenate([older, path])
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
    let since = params.hold - crystal.r * params.longest;
    // In the first half of red the melt ahead of a front has spent what a crystal is made of, and in the second there is crystal.
    let spent = smoothstep(-0.65, -0.02, since) * smoothstep(0.0, 0.5, params.hold);
    return vec4<f32>(0.5 * spent + 0.5 * smoothstep(0.0, 0.16, since), crystal.g, crystal.b, 1.0);
}
"""


def opened(net: Graphics, until: float):
    """As much of a drawn net as is there when so much of the cooling is done, from 0 to 1."""
    return shader(OPENED, net, until=until)


def grown(crystals_, hold: float):
    """What has come out of a glaze after a hold of so many hours."""
    return shader(GROWN, crystals_, hold=hold, longest=LONGEST)


@lru_cache(maxsize=64)
def crystals(coat: Coat, *, count: int = 34, seed: int = 4, size: float = 0.17) -> np.ndarray:
    """Discs of needles from a few seeds: how long a hold it takes until a place is crystal, how its needle shines, and which tint its disc has.

    Each has grown since it was born, alike on every side, and holds what it came to first. ``size`` is how far one grows in three hours,
    which goes by how hot the hold is.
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
    born, tint = chance.random(count) ** 1.5 * 0.75, chance.random(count)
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
    first = 3 * (first + np.clip((0.22 - deep) / 0.1, 0, 1) ** 2 * 2)
    # A sheaf opens to two sides before it closes to a disc.
    fan = 0.72 + 0.28 * np.cos(2 * turn + who * 1.7)
    shine = np.clip((0.25 + 1.0 * needles) * fan + 0.35 * np.exp(-near / 0.008), 0, 1)
    # What a disc is tinted by is used up as it grows, so it goes to pale at its edge.
    return np.stack([np.minimum(first / LONGEST, 1), shine, np.clip(tint[who] * (1.15 - near / size), 0, 1)], -1).astype(np.float32)


def cells(places: np.ndarray, seed: int, amount: float = 1, reach=lambda luck: 1.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Of points strewn in space, one to a whole place: how far the nearest is, how far the next one, and a number the nearest has by chance.

    With an ``amount`` under 1 only so many of them are there. ``reach`` is how far a point reaches by its number, and what is near is then
    counted in that, so that a small one does not cut a piece out of a large one beside it.
    """
    by_chance = np.random.default_rng(seed).random((32, 32, 32, 4), np.float32)
    whole = np.floor(places)
    near, second, luck = (np.full(places.shape[:-1], start, np.float32) for start in (9.0, 9.0, 0.0))
    for index in np.ndindex(3, 3, 3):
        cell = whole + index - 1
        key = cell.astype(np.int32) & 31
        point = by_chance[key[..., 0], key[..., 1], key[..., 2]]
        away = np.sqrt(((cell + 0.12 + 0.76 * point[..., :3] - places) ** 2).sum(-1))
        away = np.where(point[..., 3] < amount, away / reach(point[..., 3] / amount), 9)
        nearer = away < near
        second = np.where(nearer, near, np.minimum(second, away))
        near, luck = np.where(nearer, away, near), np.where(nearer, point[..., 3] / amount, luck)
    return near, second, luck


def edges(places: np.ndarray, seed: int) -> np.ndarray:
    """How far each place is from the nearest edge of the cell it is in, with no crease where two edges are as near."""
    by_chance = np.random.default_rng(seed).random((32, 32, 32, 4), np.float32)
    whole = np.floor(places)

    def point(index):
        cell = whole + index
        key = cell.astype(np.int32) & 31
        return cell + 0.12 + 0.76 * by_chance[key[..., 0], key[..., 1], key[..., 2], :3]
    near, middle = np.full(places.shape[:-1], 9.0, np.float32), np.zeros_like(places)
    for index in np.ndindex(3, 3, 3):
        other = point(np.array(index) - 1)
        away = ((other - places) ** 2).sum(-1)
        middle, near = np.where((away < near)[..., None], other, middle), np.minimum(near, away)
    total = np.zeros_like(near)
    for index in np.ndindex(3, 3, 3):
        other = point(np.array(index) - 1)
        between = np.sqrt(((other - middle) ** 2).sum(-1))
        away = (((other - places) ** 2).sum(-1) - near) / (2 * np.maximum(between, 1e-6))
        total += np.where(between > 1e-4, np.exp(-16 * away), 0)
    return -np.log(total) / 16


@lru_cache(maxsize=64)
def spots(coat: Coat, size: float = 0.016, *, amount: float = 0.7, seed: int = 8) -> np.ndarray:
    """What bubbles brought up and left at the surface: how much of a spot there is, how light it is, and how far it has gone to rust.

    A place that bubbles come up at stays where it is, and the face of the glaze slides past it. So a spot is as long as it was wide, and
    as far as the face has slid besides: nothing else makes a hair of it.
    """
    grid = coat.grid
    # Counted along the wall in steps as long as a spot there is.
    far = np.cumsum(grid.step / (size + coat.slid))[:, None]
    wide = max(float(grid.line[:, 0].max()), 0.05)
    held, rust = np.zeros(coat.depth.shape, np.float32), np.zeros(coat.depth.shape, np.float32)
    for part, (times, share) in enumerate(((1, amount), (1.9, min(1.15 * amount, 1)))):
        places = np.stack([wide * np.sin(grid.around) * times / size + 0 * far, far * times + 0 * grid.around,
                           wide * np.cos(grid.around) * times / size + 0 * far], -1) if not coat.form.width else np.stack(
                               [grid.around * times / size + 0 * far, far * times + 0 * grid.around, 0 * far + 0 * grid.around + 0.5], -1)
        near, _, luck = cells(places.astype(np.float32), seed + part, share, lambda luck: 0.13 + 0.33 * luck ** 1.5)
        one = np.clip((1.1 - near) / 0.3, 0, 1)
        rust = np.where(one > held, 1.15 - one * (0.35 + 0.9 * luck), rust)
        held = np.maximum(held, one)
    held = held * np.clip(coat.depth / 0.2 - 0.5, 0, 1)
    return np.stack([held, 0.30 + 0.3 * noise(grid.places * 90, seed) + 0.25 * held ** 3, np.clip(rust, 0, 1)], -1).astype(np.float32)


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
            if older is not None and nearest < 0.010 and all(np.hypot(*((end - np.array(one.place)) * size)) > 0.012 for one in found):
                own, across = (end - before) * size, older * size
                turned = np.degrees(np.arccos(np.clip(abs(own @ across) / max(np.hypot(*own) * np.hypot(*across), 1e-9), 0, 1)))
                found.append(Joint((float(end[0]), float(end[1])), 90 - float(turned)))
    return found


def sides(net: tuple[Crack, ...]) -> float:
    """How many sides a pane of a slab has, one with another. One slab has four corners. A crack that lands at both its ends makes one pane
    two, and each end that lands gives a corner to the pane on either side of it."""
    return (4 + 2 * sum(crack.ends for crack in net)) / (1 + sum(crack.ends == 2 for crack in net))
