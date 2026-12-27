"""The roll that a glaze stops in over wiped clay, and the fingers that go down from it when there is more than it can hold."""

from collections.abc import Sequence
from dataclasses import replace
from typing import NamedTuple

import numpy as np

from .coat import Coat, blurred
from .forms import MILLIMETRE, Grid

ROLL, HOLDS = 0.24, 0.305                        # how far over a wiped line a roll reaches, and how much of it is held there, in units times mm
FATTEST = 2.7                                   # how deep a roll is, in millimetres, before it stands higher up and no deeper
APART, WIDE, TALL = 0.16, 0.020, 2.9            # how far one finger is from the next, half as wide as its bead is, and how high, in mm


class Run(NamedTuple):
    """A finger of glaze: round where it goes down, how far along the outline it starts, how far it has come, and how large its bead is."""

    around: float
    start: float
    long: float
    size: float = 1


def fingers(grid: Grid, runs: Sequence[Run], seed: int = 1) -> np.ndarray:
    """How deep some fingers lie: each a track, and at its end the bead that led it, which is what is left of the drop."""
    far, sheet = np.arange(len(grid.line))[:, None] * grid.step, np.zeros((len(grid.line), len(grid.around)), np.float32)
    radius = np.maximum(grid.line[:, :1], 0.02)
    for number, run in enumerate(runs):
        aside = grid.around[None] - run.around if grid.form.width else ((grid.around[None] - run.around + np.pi) % (2 * np.pi) - np.pi) * radius
        down, wide = far - run.start, WIDE * run.size
        aside = aside - 0.4 * wide * np.sin(down / (5 * wide) + number * 2.3 + seed) * np.clip(down / 0.1, 0, 1)
        end = max(run.long - 1.4 * wide, 0)
        bead = np.sqrt(np.clip(1 - (aside / wide) ** 2 - (np.where(down > end, down - end, (down - end) / 2.6) / (1.4 * wide)) ** 2, 0, 1))
        track = np.sqrt(np.clip(1 - (aside / (0.62 * wide)) ** 2, 0, 1)) * np.clip(down / wide, 0, 1) * (down < end)
        # It is wide where it leaves the roll, and drawn in behind the bead.
        track *= 0.5 + 0.3 * np.exp(-np.maximum(down, 0) / 0.03)
        sheet = np.maximum(sheet, TALL * run.size * np.maximum(bead, track) * grid.outside[:, None])
    return sheet


def rolled(coat: Coat, depth: np.ndarray, zone: np.ndarray, over: np.ndarray) -> np.ndarray:
    """A roll as its skin and its weight shape it: round at the edge it hangs by, deepest just over that, and drawn out upward to the coat.

    It is as long as there is glaze for it, less what is ``over``, and no deeper than so much.
    """
    rows = np.flatnonzero(zone)[::-1]
    below = depth[rows]
    wet = below > 0.2
    last = np.where(wet.any(0), wet.argmax(0), len(rows)).astype(np.float32)[None]
    last = blurred(last, 0, max(round(0.03 * depth.shape[1] / float(coat.grid.round[zone].mean())), 1), not coat.form.width)
    up = np.maximum(np.arange(len(rows))[:, None] - last + 1, 0) * coat.grid.step
    edge = np.sqrt(1 - (1 - np.clip(up / 0.024, 0, 1)) ** 2)
    film = np.minimum(below.max(0), below[-1:]) * edge
    more = np.maximum((below.sum(0) - film.sum(0)) * coat.grid.step - over, 1e-6)
    # A small roll is as steep as a large one until it is as deep as it can be, and from there on it is only longer.
    long = np.maximum(np.sqrt(more / 9.0), more / (0.42 * (FATTEST - film.max(0)))) + 1e-4
    shape = edge * np.clip(1 - up / np.minimum(long, 0.9 * ROLL), 0, 1) ** 1.3
    out = depth.copy()
    out[rows] = film + shape * more / np.maximum(shape.sum(0) * coat.grid.step, 1e-6)
    return out


def run_over(coat: Coat, seed: int = 3) -> Coat:
    """What a roll can hold no longer goes down over the wiped clay in fingers, and off the foot on to the shelf.

    A roll that hangs gathers to drops at even distances, so each finger has what was too much for so far to its left and to its right.
    How much that is says how far it comes. None is made or lost.
    """
    grid, form, depth = coat.grid, coat.form, coat.depth
    if form.bare < 0:
        return coat
    rows = np.flatnonzero(grid.outside)
    far = np.arange(len(grid.line)) * grid.step
    line = far[rows[np.argmax(grid.line[rows, 1] < form.bare + 0.004)]]
    foot = far[rows[np.argmax(grid.line[rows, 1] < 0.012)]]
    zone = (far > line - ROLL) & (far < line + 0.02)
    round_ = float(grid.round[zone].mean())
    column = round_ / (depth.shape[1] - (0 if form.width else 1))
    much = depth[zone].sum(0) * grid.step
    over = np.maximum(much - HOLDS, 0)
    if over.max() < 1e-3:
        return replace(coat, depth=rolled(coat, depth, zone, over))
    chance, count = np.random.default_rng(seed + 60), max(round(round_ / APART), 1)
    middles = (np.arange(count) + 0.5 + 0.8 * (chance.random(count) - 0.5)) / count
    share = np.linspace(0, 1, depth.shape[1])
    off = np.abs(share[None] - middles[:, None])
    nearest = (off if form.width else np.minimum(off, 1 - off)).argmin(0)
    runs, spilt = [], []
    for number, middle in enumerate(middles):
        volume = float(over[nearest == number].sum()) * column * (0.3 + 1.4 * chance.random())
        size = min((volume / (2.9 * WIDE ** 2 * 1.4 * TALL)) ** (1 / 3), 1)
        if size < 0.35:
            continue
        bead, track = 2.9 * (WIDE * size) ** 2 * 1.4 * TALL * size, np.pi / 2 * 0.62 * WIDE * size * 0.52 * TALL * size
        long, around = (volume - bead) / track + 1.6 * WIDE * size, (middle - 0.5) * (form.width or 2 * np.pi)
        if line + long > foot:
            spilt.append((float(around), float((line + long - foot) * track + bead) * MILLIMETRE))
        runs.append(Run(around, line - 0.02, min(long, foot - line + 0.01) + 0.02, size))
    kept = rolled(coat, depth, zone, over)
    drawn = fingers(grid, runs, seed)
    return replace(coat, depth=np.maximum(kept, drawn) + 0.3 * np.minimum(kept, drawn), spilt=tuple(spilt))
