"""Paint laid on what is already there.

A sheet is held as numbers and not as drawings: how high it stands, what light
it sends back, how wet it is and what is in it. A brush goes over it along a
line, and what it leaves depends on what it meets. It rides on the peaks and
reaches down by what it carries, so a full brush covers all and one that has run
dry leaves colour on the crests alone. It ploughs what is wet, takes some of it
up and carries it on. A clear paint lies level, thin over crests and deep in
valleys, and is as dark as it is deep.

Colour is kept as what absorbs and what scatters, after Kubelka and Munk. One
formula answers for a paint that hides, for one that does not and for a glaze,
and blue and yellow make green.

Lengths are in units of the sheet, and chance goes by a mark and by a place, so
any part of a picture may be laid alone, and as finely as it is to be seen.
"""

from collections.abc import Callable, Sequence
from typing import NamedTuple

import numpy as np

from sigil.color import rgba


class Paint(NamedTuple):
    color: str                                  # as it is seen where it hides all, or a clear one over white, as deep as its body
    body: float                                 # how high a full brush leaves it
    stiff: float = 0.8                          # 1 keeps the mark of every hair, 0 flows until it is level
    hides: float = 1.0                          # how much light a unit of it scatters: 0 is clear
    oil: float = 0.4                            # what makes it shine once it is dry
    lead: float = 0.0
    carbon: float = 0.0
    glow: str = "#000000"                       # what it gives back under ultraviolet
    metal: bool = False                         # leaf, which is laid on clay and not brushed


class Tool(NamedTuple):
    width: float
    hair: float = 0.8                           # from one hair to the next
    load: float = 1.0                           # how full it is
    runs: float = 340.0                         # how far it goes before it is dry
    lip: float = 0.6                            # how much paint it shoves aside
    furrow: float = 1.0                         # how deep its hairs cut. A blade cuts none
    streak: float = 0.5                         # how unevenly what it is loaded with lies among its hairs
    pick: float = 0.02                          # how much of what is wet it takes up in a unit
    ragged: float = 0.09                        # what share of a stroke its hairs start and lift apart over


class Mark(NamedTuple):
    """One stroke: the points it goes through, a unit or so apart, and what is told of it alone."""
    line: np.ndarray
    seed: int
    size: float = 1.0                           # times the tool's width
    load: float = 1.0
    parts: Sequence[float] = (1.0,)             # how much of each of the paints of its pass


def linear(color: str) -> np.ndarray:
    encoded = np.array(rgba(color)[:3])
    return np.where(encoded < 0.04045, encoded / 12.92, ((encoded + 0.055) / 1.055) ** 2.4)


def encoded(light: np.ndarray) -> np.ndarray:
    light = np.clip(light, 0, 1)
    return np.where(light < 0.0031308, light * 12.92, 1.055 * np.maximum(light, 1e-9) ** (1 / 2.4) - 0.055)


def optics(paint: Paint) -> tuple[np.ndarray, float]:
    """What a unit of a paint absorbs of red, green and blue, and what it scatters."""
    seen = np.clip(linear(paint.color), 0.004, 0.996)
    if paint.hides < 0.05:
        return -np.log(seen) / 2 / paint.body, 0.002
    return paint.hides * (1 - seen) ** 2 / (2 * seen), paint.hides


def over(ground: np.ndarray, absorbs: np.ndarray, scatters: np.ndarray, deep: np.ndarray) -> np.ndarray:
    """What is seen of a ground under a paint that lies ``deep`` on it."""
    scatters = np.maximum(scatters, 0.002)[..., None]
    share = 1 + absorbs / scatters
    root = np.sqrt(share * share - 1)
    through = root / np.tanh(np.clip(root * scatters * deep[..., None], 1e-5, 30))
    return np.clip((1 - ground * (share - through)) / (share - ground + through), 0.002, 1)


def smoothstep(low, high, value):
    share = np.clip((value - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


def blurred(field: np.ndarray, sigma: float, across: float | None = None) -> np.ndarray:
    """A field gone soft, its edge carried on past itself. ``across`` is told where its columns are to go soft otherwise than its rows."""
    for axis, sigma in enumerate((sigma, sigma if across is None else across)):
        if sigma < 0.25:
            continue
        reach = max(1, int(2.6 * sigma + 0.5))
        weights = np.exp(-0.5 * (np.arange(-reach, reach + 1) / sigma) ** 2).astype(np.float32)
        weights /= weights.sum()
        # A sum of the field slid by each step is quick where the kernel is short. A long one is taken on every few cells.
        step = max(1, reach // 9)
        taken = weights[reach % step::step] / weights[reach % step::step].sum()
        padded = np.pad(field, [(reach, reach) if each == axis else (0, 0) for each in (0, 1)], mode="edge")
        length, total = field.shape[axis], np.zeros_like(field)
        for weight, start in zip(taken, range(reach % step, 2 * reach + 1, step)):
            total += weight * (padded[start:start + length] if axis == 0 else padded[:, start:start + length])
        field = total
    return field


def soft_line(chance: np.random.Generator, count: int, sigma: float) -> np.ndarray:
    """Chance along a line, gone soft over ``sigma`` steps, with a mean of 0 and a spread of 1."""
    reach = int(3 * sigma) + 1
    found = np.convolve(chance.normal(size=count + 2 * reach), np.exp(-0.5 * (np.arange(-reach, reach + 1) / max(sigma, 0.3)) ** 2), "valid")
    return (found - found.mean()) / (found.std() + 1e-6)


def noise(x, y, across: float, down: float | None = None, seed: int = 0):
    """Smooth chance by place, about 0 and mostly within 1, with a knot every so many units each way."""
    knots = np.random.default_rng(seed).normal(size=(256, 256)).astype(np.float32)
    x, y = np.asarray(x) / across, np.asarray(y) / (down or across)
    column, line = np.floor(x).astype(int), np.floor(y).astype(int)
    right, under = x - column, y - line
    right, under = right * right * (3 - 2 * right), under * under * (3 - 2 * under)
    column, line, after, below = column & 255, line & 255, (column + 1) & 255, (line + 1) & 255
    return ((knots[line, column] * (1 - right) + knots[line, after] * right) * (1 - under)
            + (knots[below, column] * (1 - right) + knots[below, after] * right) * under)


class Sheet:
    """A part of a panel, from ``left`` and ``top``, held in ``fine`` cells to a unit."""

    def __init__(self, left: float, top: float, wide: float, high: float, fine: float = 1.0):
        self.left, self.top, self.wide, self.high, self.fine = left, top, wide, high, fine
        self.shape = rows, columns = round(high * fine), round(wide * fine)
        self.y, self.x = np.meshgrid(top + (np.arange(rows, dtype=np.float32) + 0.5) / fine,
                                     left + (np.arange(columns, dtype=np.float32) + 0.5) / fine, indexing="ij")

        def of(value, *more):
            return np.full((*self.shape, *more), value, np.float32)

        self.height, self.color, self.scatter = of(0), of(0.5, 3), of(1)
        self.wet, self.rough, self.metal = of(0), of(0.8), of(0)
        self.coat, self.haze = of(0), of(0)     # where a clear layer shines, and how dull it is
        self.film, self.level = of(0), of(0)    # how deep it is, and where its own top is
        self.old = of(0)                        # how old that is
        self.lead, self.carbon, self.glow = of(0), of(0), of(0, 3)
        self.grain = of(0)                      # how dense the wood is
        self.strata: list[tuple[np.ndarray, np.ndarray]] = []           # how high the first coats stood, and their colours
        self.bare = of(1)                       # 0 where tape keeps the paint off
        self.dried = self.height.copy(), self.color.copy()

    def copy(self) -> "Sheet":
        other = object.__new__(Sheet)
        other.__dict__.update({name: value.copy() if isinstance(value, np.ndarray) else value for name, value in self.__dict__.items()})
        return other

    def dry(self) -> None:
        """What is laid from now on finds nothing wet, and a scratch goes down to here."""
        self.wet[:] = 0
        self.dried = self.height.copy(), self.color.copy()

    def read(self, x: np.ndarray, y: np.ndarray, *fields: np.ndarray) -> list[np.ndarray]:
        """The fields at places of the sheet, between its cells. Past an edge the edge goes on."""
        rows, columns = self.shape
        across = np.clip((x - self.left) * self.fine - 0.5, 0, columns - 1.001)
        down = np.clip((y - self.top) * self.fine - 0.5, 0, rows - 1.001)
        return between(down, across, *fields)

    def levelled(self, where: np.ndarray, over_units: float) -> None:
        """Paint that flows: relief goes, and the closer together it is the sooner, by the fourth power."""
        if over_units <= 0.05:
            return
        rows, columns = self.shape
        turns = np.fft.rfftfreq(columns)[None] ** 2 + np.fft.fftfreq(rows)[:, None] ** 2
        kept = np.exp(-(turns * (2 * np.pi * over_units * self.fine) ** 2) ** 2)
        flowed = np.fft.irfft2(np.fft.rfft2(self.height) * kept, self.shape).astype(np.float32)
        self.height += (flowed - self.height) * where


def between(down: np.ndarray, across: np.ndarray, *fields: np.ndarray) -> list[np.ndarray]:
    line, column = down.astype(np.int32), across.astype(np.int32)
    under, right = (down - line).astype(np.float32), (across - column).astype(np.float32)
    weights = (1 - under) * (1 - right), (1 - under) * right, under * (1 - right), under * right
    found = []
    for field in fields:
        width = field.shape[1]
        flat = field.reshape(-1, *field.shape[2:])
        at = line * width + column
        parts = (flat[at], flat[at + 1], flat[at + width], flat[at + width + 1])
        found.append(sum((weight if field.ndim == 2 else weight[..., None]) * part for weight, part in zip(weights, parts)))
    return found


def nearest(sheet: Sheet, line: np.ndarray, half: float):
    """The cells within ``half`` of a line: where they are, how far along it each lies and how far aside."""
    ways = np.gradient(line, axis=0)
    ways /= np.linalg.norm(ways, axis=1, keepdims=True) + 1e-9
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    rows, columns = sheet.shape

    def window(points):
        low, high = points.min(0) - half - 1, points.max(0) + half + 1
        first = np.floor((low - (sheet.left, sheet.top)) * sheet.fine).astype(int)
        last = np.ceil((high - (sheet.left, sheet.top)) * sheet.fine).astype(int)
        return max(first[1], 0), min(last[1], rows), max(first[0], 0), min(last[0], columns)

    up, down, left, right = window(line)
    if up >= down or left >= right:
        return None
    first, last = line[0], line[-1]
    straight = np.linalg.norm(last - first) > 0.98 * run[-1]
    if straight and np.abs((line - first) @ ((first - last)[::-1] * (1, -1))).max() < 0.4 * run[-1]:
        way = (last - first) / run[-1]
        off_x, off_y = sheet.x[up:down, left:right] - first[0], sheet.y[up:down, left:right] - first[1]
        along, aside = off_x * way[0] + off_y * way[1], off_y * way[0] - off_x * way[1]
        row, column = np.nonzero((np.abs(aside) < half) & (along > -half) & (along < run[-1] + half))
        return (row + up, column + left), along[row, column], aside[row, column]
    closest = np.full((down - up, right - left), np.inf, np.float32)
    along, aside = np.zeros_like(closest), np.zeros_like(closest)
    stride = max(24, int(1.6 * half))            # as long as it is broad, so that few cells are asked in vain
    for start in range(0, len(line) - 1, stride):
        part = slice(start, start + stride + 1)
        first, last, one, other = window(line[part])
        if first >= last or one >= other:
            continue
        inside = np.s_[first - up:last - up, one - left:other - left]
        x, y = sheet.x[first:last, one:other], sheet.y[first:last, one:other]
        # A few points are asked which is near, and then the one that it leads to: a cell is placed by the way the line goes there.
        places = np.unique(np.append(np.arange(start, min(start + stride + 1, len(line)), stride // 8), min(start + stride, len(line) - 1)))
        away = (x[..., None] - line[places, 0].astype(np.float32)) ** 2 + (y[..., None] - line[places, 1].astype(np.float32)) ** 2
        found = places[np.argmin(away, -1)]
        for _ in range(2):
            on = run[found] + (x - line[found, 0]) * ways[found, 0] + (y - line[found, 1]) * ways[found, 1]
            found = np.interp(on, run, np.arange(len(line))).round().astype(int)
        off_x, off_y = x - line[found, 0], y - line[found, 1]
        on = run[found] + off_x * ways[found, 0] + off_y * ways[found, 1]
        off = off_y * ways[found, 0] - off_x * ways[found, 1]
        far = np.abs(off) + np.maximum(0, np.maximum(-on, on - run[-1]))
        nearer = far < closest[inside]
        for field, value in ((closest, far), (along, on), (aside, off)):
            field[inside][nearer] = value[nearer]
    row, column = np.nonzero(closest < half)
    return (row + up, column + left), along[row, column], aside[row, column]


def highest(field: np.ndarray, reach: int, axis: int) -> np.ndarray:
    """The highest within ``reach`` steps to each side."""
    padded = np.pad(field, [(reach, reach) if each == axis else (0, 0) for each in (0, 1)], mode="edge")
    return np.lib.stride_tricks.sliding_window_view(padded, 2 * reach + 1, axis).max(-1)


def stroke(sheet: Sheet, mark: Mark, tool: Tool, paints: Sequence[Paint]) -> None:
    """A tool drawn along a line, with what it carries, over what is there."""
    width = tool.width * mark.size
    cells = nearest(sheet, mark.line, 0.56 * width + 1)
    if cells is None or not len(cells[1]):
        return
    place, along, aside = cells
    chance = np.random.default_rng(mark.seed)
    steps = np.linalg.norm(np.diff(mark.line, axis=0), axis=1)
    length = float(steps.sum())
    # The stroke unrolled: a row for each unit of its length, and two or three columns to a hair across.
    long, broad = max(4, int(length) + 1), max(5, int(2.4 * width / tool.hair) + 1)
    s, t = np.linspace(0, length, long, dtype=np.float32)[:, None], np.linspace(-1, 1, broad, dtype=np.float32)[None]
    spots = np.interp(s[:, 0], np.concatenate([[0], np.cumsum(steps)]), np.arange(len(mark.line)))
    line = np.stack([np.interp(spots, np.arange(len(mark.line)), mark.line[:, axis]) for axis in (0, 1)], -1)
    ways = np.gradient(line, axis=0)
    ways /= np.linalg.norm(ways, axis=1, keepdims=True) + 1e-9
    x, y = line[:, :1] - ways[:, 1:] * t * width / 2, line[:, 1:] + ways[:, :1] * t * width / 2
    under, wet, seen, scattering = sheet.read(x, y, sheet.height, sheet.wet, sheet.color, sheet.scatter)

    # The hairs. Each is itself for some way, and then its neighbours close in on it.
    knots = max(2, int(length / 55) + 2)
    drawn = np.stack([0.8 * soft_line(chance, broad, 0.8) + 0.42 * soft_line(chance, broad, 1.9) + 0.14 * soft_line(chance, broad, 7) for _ in range(knots)])
    turn = np.linspace(0, knots - 1.001, long)
    before, share = turn.astype(int), smoothstep(0, 1, turn % 1)[:, None]
    hair = (drawn[before] * (1 - share) + drawn[before + 1] * share).astype(np.float32)

    body = sum(part * paint.body for part, paint in zip(mark.parts, paints)) / sum(mark.parts)
    body *= min(1.2, (width / 24) ** 0.75)                  # a small brush holds less
    stiff = sum(part * paint.stiff for part, paint in zip(mark.parts, paints)) / sum(mark.parts)
    start = tool.ragged * length * chance.random((1, broad)) ** 2 * 0.6
    lift = length - tool.ragged * length * np.clip(0.5 + 0.3 * soft_line(chance, broad, 9) + 0.12 * soft_line(chance, broad, 2), 0, 1.3)[None]
    full = tool.load * mark.load * (1 - np.clip(s / tool.runs, 0, 1) ** 1.4) * np.clip(1 + 0.36 * tool.furrow * hair, 0.05, 1.8)

    # What it touches: it rides on the peaks round it, and reaches down from them by what it carries.
    # Its hairs give a little of themselves, so one with a thin paint finds the hollows too.
    span = int(np.clip(0.6 * width, 6, 24))
    rides = blurred(highest(highest(under, span, 0), 9, 1), 4)
    reaches = 2.2 * max(body, 2.4) * full ** 1.5
    touched = smoothstep(-0.25, 0.35, under - rides + reaches) * (full > 0.02)
    edge = 1 + 0.07 * soft_line(chance, long, 6)[:, None] * np.minimum(1, 12 / width) - 0.5 * np.exp(-s / (0.22 * width))
    touched *= smoothstep(0, 1.1, (edge - np.abs(t)) * width / 2) * smoothstep(-0.6, 0.6, s - start) * smoothstep(-0.6, 0.6, lift - s)

    if stiff < 0.8:
        # What is loose runs together over a gap that it leaves.
        closed = smoothstep(0.3, 0.6, blurred(touched, 2.2, 5.3 / tool.hair))
        touched = np.maximum(touched, closed * (1 - stiff / 0.8) * (touched.max(1, keepdims=True) > 0.5))

    # What it leaves: a face levelled over what was there, furrows, a lip down each side and a crest where it lifts.
    lumps = np.clip(0.8 + 0.5 * soft_line(chance, long, 5), 0.1, 2)[:, None] * np.clip(1 + chance.normal() * 0.6 * np.sign(t), 0.15, 2)
    from_edge = (edge - np.abs(t)) * width / 2
    lip = np.exp(-((from_edge - 1.5) / 1.1) ** 2) * lumps
    crest = np.exp(-((lift - s - 1.6) / 1.7) ** 2) * np.clip(0.8 + 0.5 * soft_line(chance, broad, 4), 0, 2)[None]
    face = body * np.minimum(full, 1.2) * np.clip(0.55 + 0.14 * tool.furrow * (0.4 + 0.6 * stiff) * hair, 0.16, 1.3)
    # No paint stands higher than it can hold itself up.
    shoved = 0.7 * body * np.tanh(tool.lip * np.sqrt(np.clip(tool.load * mark.load, 0, 1)) * (0.9 * lip + 1.1 * crest) * (0.35 + 0.65 * stiff))
    levels = np.clip(1.2 * full, 0, 1 - 0.05 * min(tool.furrow, 1))
    # It fills hollows and bridges them as far as there is enough of it, and is pressed thin on crests.
    enough = 0.55 * body * np.minimum(blurred(full, 2, 12 / tool.hair), 1.2)
    fills = np.clip(blurred(under, 10, 12 / tool.hair) - under, -0.85 * enough, 1.8 * enough) * levels
    rise = face + shoved + fills - 0.3 * body * wet * levels
    rise = np.where(wet > 0.3, rise, np.maximum(rise, 0.15 * face))
    deep = np.maximum(rise, 0.45 * face)

    # What it carries: its own paints, unevenly among its hairs, and more and more of what it crosses while that is wet.
    parts = np.array(mark.parts, np.float32)[None] * np.exp(
        tool.streak * np.stack([soft_line(chance, broad, 5) for _ in paints], -1)).astype(np.float32)
    parts /= parts.sum(-1, keepdims=True)
    known = [optics(paint) for paint in paints]
    absorbs = parts @ np.array([absorbed for absorbed, _ in known], np.float32)
    scatters = parts @ np.array([scattered for _, scattered in known], np.float32)
    carried = np.concatenate([absorbs, scatters[:, None]], -1)
    everywhere = np.broadcast_to(carried, (long, broad, 4))
    if tool.pick and wet.max() > 0.05:
        found = np.concatenate([scattering[..., None] * (1 - seen) ** 2 / (2 * seen), scattering[..., None]], -1)
        taken = 1 - (1 - tool.pick * np.clip(wet, 0, 1) * np.clip(1 - 0.3 * hair, 0.3, 2)) ** 4
        everywhere = np.empty((long, broad, 4), np.float32)
        for step in range(0, long, 4):
            carried = carried + (found[step] - carried) * (taken[step] * touched[step])[:, None]
            everywhere[step:step + 4] = carried

    column, row = np.clip((aside / width + 0.5) * (broad - 1), 0, broad - 1.001), np.clip(along / length * (long - 1), 0, long - 1.001)
    inside = (np.abs(aside) <= width / 2) & (along >= 0) & (along <= length)
    covered, rise, deep, everywhere, stood, fills = between(row, column, touched.astype(np.float32), rise.astype(np.float32), deep.astype(np.float32), everywhere,
                                                            under.astype(np.float32), (enough * levels).astype(np.float32))
    # A ridge finer than a step of the unrolled stroke is filled here, cell by cell.
    finer = np.clip(stood - sheet.height[place], -0.85 * fills, 0.8 * fills)
    rise, deep = np.maximum(rise + finer, np.minimum(rise, 0.3 * deep)), np.maximum(deep + finer, 0.6 * deep)
    covered = covered * inside * sheet.bare[place]
    deep = deep * covered
    sheet.height[place] += rise * covered
    sheet.color[place] = over(sheet.color[place], everywhere[..., :3], everywhere[..., 3], deep)
    sheet.scatter[place] += (everywhere[..., 3] - sheet.scatter[place]) * covered
    sheet.wet[place] = np.maximum(sheet.wet[place] * (1 - 0.3 * covered), covered)
    shares = parts.mean(0)
    sheet.rough[place] += (0.86 - 0.55 * float(shares @ [paint.oil for paint in paints]) - sheet.rough[place]) * covered
    sheet.metal[place] *= 1 - covered
    sheet.coat[place] *= 1 - covered
    sheet.film[place] *= 1 - covered
    sheet.lead[place] += float(shares @ [paint.lead for paint in paints]) * deep
    sheet.carbon[place] = sheet.carbon[place] * np.exp(-0.03 * deep) + float(shares @ [paint.carbon for paint in paints]) * covered
    glow = shares @ np.array([linear(paint.glow) for paint in paints])
    sheet.glow[place] += (glow.astype(np.float32) - sheet.glow[place]) * covered[..., None]


def reached(sheet: Sheet, marks: Sequence[Mark], tool: Tool, paints: Sequence[Paint]) -> np.ndarray:
    """How far a pass would cover each cell, from 0 to 1, with nothing laid."""
    trial = sheet.copy()
    trial.wet[:] = 0
    for mark in marks:
        stroke(trial, mark, tool, paints)
    return trial.wet


def lay(sheet: Sheet, marks: Sequence[Mark], tool: Tool, paints: Sequence[Paint], after: Callable[[], None] | None = None) -> None:
    """Every mark of a pass, one after another, which then flows as far as its paint is loose. A clear paint finds its level instead.

    ``after`` is called when each mark has been laid.
    """
    if max(paint.hides for paint in paints) < 0.05:
        runny = [paint._replace(body=max(paint.body, 9)) for paint in paints]         # it finds its way into hollows
        glaze(sheet, reached(sheet, marks, tool, runny), paints[0], paints[0].body * tool.load)
        return
    before = sheet.height.copy()
    for mark in marks:
        stroke(sheet, mark, tool, paints)
        if after:
            after()
    stiff = np.mean([paint.stiff for paint in paints])
    if stiff < 0.95:
        # What is a little loose loses its hairs. What is quite loose runs for some way.
        sheet.levelled(smoothstep(0, 0.4, np.abs(sheet.height - before)), 1.3 * (1 - stiff) + 5 * (1 - stiff) ** 4)


def glaze(sheet: Sheet, where: np.ndarray, paint: Paint, deep: float, across: float = 10, hollow: float = 1.0) -> None:
    """A clear paint, thinner than what it lies on is rough: it runs off crests and stands in what is a ``hollow`` below its neighbourhood."""
    where = where * sheet.bare
    lies = deep * np.clip(1 + (blurred(sheet.height, across * sheet.fine) - sheet.height) / hollow, 0.4, 3) * where
    absorbs, scatters = optics(paint)
    sheet.color = over(sheet.color, absorbs.astype(np.float32), np.full(sheet.shape, scatters, np.float32), lies).astype(np.float32)
    sheet.film += lies
    sheet.level = blurred(sheet.height + sheet.film, 0.7 * sheet.fine)          # its own skin draws it smooth
    sheet.coat = np.minimum(sheet.coat + np.clip(where, 0, 1), 1)
    sheet.glow += (linear(paint.glow).astype(np.float32) - sheet.glow) * np.clip(1.4 * lies / deep, 0, 0.8)[..., None]


def scratch(sheet: Sheet, mark: Mark, width: float, burr: float = 0.9) -> None:
    """The wrong end of a brush drawn through wet paint, down to what had dried, with what it shoved out at both sides."""
    cells = nearest(sheet, mark.line, 1.6 * width)
    if cells is None:
        return
    place, along, aside = cells
    chance = np.random.default_rng(mark.seed)
    length = np.linalg.norm(np.diff(mark.line, axis=0), axis=1).sum()
    ends = smoothstep(0, 3, along) * smoothstep(0, 9, length - along)
    cut = smoothstep(0.62, 0.38, np.abs(aside) / width) * ends
    lumps = np.clip(1 + 0.5 * np.interp(along, np.arange(0, 24 * 40, 24 / 4), soft_line(chance, 160, 1.5)), 0.2, 2)
    height, color = (field[place] for field in sheet.dried)
    raised = burr * lumps * ends * np.exp(-((np.abs(aside) / width - 0.85) / 0.24) ** 2)
    sheet.height[place] += (height + 0.2 - sheet.height[place]) * cut + raised * (sheet.wet[place] > 0.2)
    sheet.color[place] += (color - sheet.color[place]) * cut[..., None]


def bowed(x: float, y: float, angle: float, length: float, bend: float = 0.0) -> np.ndarray:
    """The points of a short stroke about a place, a unit apart: which way it goes and how far it bows aside."""
    along = np.linspace(-0.5, 0.5, max(4, int(length) + 1))
    aside = bend * length * (0.25 - along ** 2) * 4
    return np.stack([x + length * along * np.cos(angle) - aside * np.sin(angle), y + length * along * np.sin(angle) + aside * np.cos(angle)], -1)
