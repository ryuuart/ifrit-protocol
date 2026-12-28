"""One number at every place of a sheet, and what is worked out of it: a sea bed, the land that stands out of it, and the stream that goes round that land.

A field here is a function of places or an array over a :class:`Grid`. The
library has no word for one, so each verb that takes a field is handed what
it asks for, made from the array.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import cached_property
from math import cos, sin

import numpy as np

from sigil import motion

#: The size of the chart in units, and how many units there are to a sea mile and to a degree of either sort.
WIDTH, HEIGHT, MILE = 1360, 860, 20.0

SEED = 40                                       # which sea
WAVE = 330.0                                    # the length of the longest swell in the number, in units
ISLANDS = 0.18                                  # the level at which there is land: more, and fewer and smaller islands stand out
RELIEF = 180.0                                  # metres to a whole unit of the number
CROSSING = 0.08                                 # knots: a drift from west to east that everything else is laid over
EDDY = -48.0                                    # how much of the stream is made of the number itself
TIDE = 0.085                                    # knots: the tide, which turns through a whole round in HOURS
HOURS = 12.42
LAYER = 40.0                                    # metres: the top of the sea, which is all of it that moves
HOLDS = 34.0                                    # units: how near a coast has to be to be felt
INLAND = 10.0                                   # units: how far under the land the stream's number is carried on
FAR = 6.5 * HOLDS                               # units: past this no coast is felt at all
SHALLOWEST = 10.0                               # metres: water is never taken to be shallower than this, or it would have no bound to its speed

RANGE = 3.6                                     # metres: how far the water rises over the datum at high water springs
NEAPS = 0.5                                     # how much of a tide at springs there is at neaps, in rise and in stream
LATITUDE = 44.0                                 # degrees north, of the middle of the sheet: how much shorter a minute of longitude is hangs on it
VARIATION, YEARLY = -7.0, 9.0                   # degrees that a magnet points east of north, and minutes that it goes on east in a year
SURVEYED = 2026                                 # the year that the variation is told for

#: Thousands of cubic metres a second that one step of the stream's number stands for: a knot through the layer, over one unit.
FLOW = 1852 / 3600 * LAYER * 1852 / MILE / 1000


def number(x, y, octaves: int = 5, seed: object = SEED, wave: float = WAVE, falloff: float = 0.48):
    """The number at every place, from about -1 to 1: noise of several octaves, each finer than the last by half.

    workaround: every octave of ``motion.noise`` is level at the corners of one lattice, whatever its seed, so a slope of it is
    nothing there and a stream made of it is a plan of streets. Here each octave is turned and moved off the one before it.
    """
    total = weight = 0.0
    for octave in range(octaves):
        turned, finer, share = 0.6 + 1.9 * octave, 2 ** octave / wave, falloff ** octave
        across = (cos(turned) * x - sin(turned) * y) * finer + 31.7 * octave
        down = (sin(turned) * x + cos(turned) * y) * finer + 17.3 * octave
        total = total + share * motion.noise((across, down), seed=f"{seed} {octave}")
        weight += share
    return total / weight


@dataclass(frozen=True)
class Grid:
    """Places at the crossings of a lattice over a window of the sheet, with two crossings past it on every side."""

    left: float = 0.0
    top: float = 0.0
    width: float = WIDTH
    height: float = HEIGHT
    cell: float = 4.0

    @cached_property
    def x(self) -> np.ndarray:
        return self.left + self.cell * np.arange(-2, int(np.ceil(self.width / self.cell)) + 3)

    @cached_property
    def y(self) -> np.ndarray:
        return self.top + self.cell * np.arange(-2, int(np.ceil(self.height / self.cell)) + 3)

    @cached_property
    def places(self) -> tuple[np.ndarray, np.ndarray]:
        return np.meshgrid(self.x, self.y)

    def at(self, values: np.ndarray, places: np.ndarray) -> np.ndarray:
        """What an array over the grid is at some places, rows ``(x, y)``: straight between the crossings."""
        across = np.clip((places[..., 0] - self.x[0]) / self.cell, 0, values.shape[1] - 1.001)
        down = np.clip((places[..., 1] - self.y[0]) / self.cell, 0, values.shape[0] - 1.001)
        column, row = across.astype(int), down.astype(int)
        right, under = across - column, down - row
        if values.ndim == 3:
            right, under = right[..., None], under[..., None]
        return ((values[row, column] * (1 - right) + values[row, column + 1] * right) * (1 - under)
                + (values[row + 1, column] * (1 - right) + values[row + 1, column + 1] * right) * under)

    def slope(self, values: np.ndarray) -> np.ndarray:
        """Which way an array rises, and how steeply, as ``(x, y)`` at every crossing."""
        down, across = np.gradient(values, self.cell)
        return np.stack([across, down], axis=-1)

    def curl(self, values: np.ndarray) -> np.ndarray:
        """The way along the level lines of an array, with the higher ground at the right hand, as fast as it is steep there."""
        slope = self.slope(values)
        return np.stack([slope[..., 1], -slope[..., 0]], axis=-1)


def smoothed(values: np.ndarray, times: int) -> np.ndarray:
    """An array with each value drawn toward the four beside it, so many times over."""
    for _ in range(times):
        inner = (4 * values[1:-1, 1:-1] + values[:-2, 1:-1] + values[2:, 1:-1] + values[1:-1, :-2] + values[1:-1, 2:]) / 8
        values = values.copy()
        values[1:-1, 1:-1] = inner
    return values


def patches(of: np.ndarray) -> list[np.ndarray]:
    """The parts of a mask that hang together by their sides, each a mask, the largest first."""
    left, found = of.copy(), []
    while left.any():
        part = np.zeros_like(left)
        part[np.unravel_index(int(left.argmax()), left.shape)] = True
        count = 0
        while count != (count := int(part.sum())):
            # A flood goes along whole rows and columns at a time, as far as the mask lets it.
            for axis in (0, 1):
                for way in (1, -1):
                    ahead = left if way == 1 else np.flip(left, axis)
                    here = part if way == 1 else np.flip(part, axis)
                    part = _swept(here, ahead, axis)
                    part = part if way == 1 else np.flip(part, axis)
        found.append(part)
        left &= ~part
    return sorted(found, key=lambda part: -int(part.sum()))


def _swept(here: np.ndarray, ahead: np.ndarray, axis: int) -> np.ndarray:
    """A part of a mask with whatever of the mask follows it along an axis without a break."""
    order = np.arange(here.shape[axis]).reshape([-1 if each == axis else 1 for each in range(2)])
    last_break = np.maximum.accumulate(np.where(~ahead, order, -1), axis=axis)
    last_here = np.maximum.accumulate(np.where(here, order, -1), axis=axis)
    return ahead & (last_here > last_break)


def far_from(places: Iterable[np.ndarray], outline: np.ndarray) -> np.ndarray:
    """How far each place is from a closed line through some corners."""
    places = np.asarray(places, dtype=np.float32)
    start, side = outline.astype(np.float32), (np.roll(outline, -1, 0) - outline).astype(np.float32)
    length = np.maximum((side ** 2).sum(1), 1e-6)
    # What lies far outside the box round the line is only said to be far: nothing here asks how far.
    near = ((places > outline.min(0) - FAR) & (places < outline.max(0) + FAR)).all(1)
    away_from_it, places = np.full(len(places), 2 * FAR, dtype=np.float32), places[near]
    found = []
    for some in np.array_split(places, max(1, len(places) * len(start) // 400_000)):
        away = some[:, None] - start
        along = np.clip((away * side).sum(-1) / length, 0, 1)
        found.append(np.sqrt(((away - along[..., None] * side) ** 2).sum(-1).min(1)))
    away_from_it[near] = np.concatenate(found)
    return away_from_it


def held(free: np.ndarray, coasts: list[tuple[np.ndarray, np.ndarray]], held_at: Iterable[float] | None = None) -> tuple[np.ndarray, list[float]]:
    """A stream's number bent so that every coast is one level line of it, and the number each island has.

    ``coasts`` are a mask of the island and how far every crossing is from it. An island takes the mean of what the number is under
    it, unless it is told one. Water goes along the level lines of its number, so it goes round, and the difference between the
    numbers of two islands is how much goes between them, however crooked the strait is.
    """
    total, weight = free / HOLDS, np.full_like(free, 1 / HOLDS)
    numbers = list(held_at) if held_at is not None else [float(free[land].mean()) for land, _ in coasts]
    for (land, away), one in zip(coasts, numbers):
        # A little way under the land the number goes on as it came, so that its slope at the coast is the slope of the water there.
        signed = np.where(land, -np.minimum(away, INLAND), away)
        near = np.maximum(1 - (away / FAR) ** 2, 0) ** 2 / np.where(np.abs(signed) < 0.02, 0.02, signed)
        total, weight = total + near * one, weight + near
    bent = total / weight
    for (land, away), one in zip(coasts, numbers):
        bent[land & (away >= INLAND)] = one
    return bent, numbers
