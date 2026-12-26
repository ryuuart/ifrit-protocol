"""Where there is room to write on the print: bare floor, clear of cases, wells, lamps, doors, the cloth, his line and what he has
written already. A place is asked for and the nearest that touches none of them is given.
"""

from functools import cached_property
from math import cos, pi, sin
from typing import NamedTuple

import numpy as np

from sigil import Path

from .floor import CORNERS, moved, turned, within
from .plate import SHEET, SQUARE, TOP
from .script import reach

SOLID, FLOOR, WELL, CASE, TAKEN = range(5)
PAD = 1.8                                                    # units left about a word
NEAREST = np.array(sorted(((across, down) for across in range(-60, 61) for down in range(-60, 61)), key=lambda each: each[0] ** 2 + each[1] ** 2), float)
FAR = np.hypot(*NEAREST.T)


class Word(NamedTuple):
    """Something written, by where its first letter stands on the line, which is turned by ``angle``."""

    words: str
    x: float
    y: float
    size: float
    angle: float = 0.0

    def box(self, pad=0.0):
        """The corners of what it covers."""
        long, over = reach(self.words) * self.size, (1.86 if any(letter in "bdfhlt" for letter in self.words) else 1.56) * self.size
        under = 0.8 * self.size if any(letter in "fgjpy" for letter in self.words) else 0.1 * self.size
        return turned([(-pad, -over - pad), (long + pad, -over - pad), (long + pad, under + pad), (-pad, under + pad)], self.angle) + (self.x, self.y)

    def patch(self, pad=2.6):
        """What is scraped bare for it, which no knife leaves square."""
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = self.box(pad)
        long, high = np.hypot(x1 - x0, y1 - y0), np.hypot(x3 - x0, y3 - y0)
        return moved(Path.rounded_rect(0, 0, long, high, min(high / 2.4, 7)), x0, y0, 1, self.angle)


def along(line, step=0.5):
    """A line of places as many places, so far apart."""
    gone = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    dense = np.arange(0, gone[-1], step)
    return np.column_stack([np.interp(dense, gone, axis) for axis in np.asarray(line).T])


class Bare:
    """What lies at every place of the floor, from the plan of one room."""

    def __init__(self, plate):
        self.plate, self.floor = plate, plate.floor

    @cached_property
    def cell(self):
        floor = self.floor
        x, y, wide, high = floor.cell
        across, down = np.meshgrid(np.arange(x, x + wide) + 0.5, np.arange(y, y + high) + 0.5)
        places = np.stack([across, down], -1)
        kinds = np.where(within(floor.walked, places), FLOOR, SOLID)
        kinds[within(Path.polygon(CORNERS * floor.rim), places)] = WELL
        for case in floor.cases:
            kinds[within(case, places)] = CASE
        bare = kinds == FLOOR
        kinds[bare & (np.hypot(*(places - floor.shaft).transpose(2, 0, 1)) < floor.stair + 1)] = TAKEN
        for side in (-1, 1):
            kinds[bare & (np.hypot(*(places - floor.lamp * side).transpose(2, 0, 1)) < 8.5)] = TAKEN
        metre, end = floor.scale, floor.reach + floor.hall
        for hinge, level, way in ((floor.reach + 0.15 * metre, -floor.door, 1), (end - 0.15 * metre, floor.door, -1)):
            leaf = (places - (hinge, level)) * way
            kinds[bare & (leaf[..., 0] > -1.5) & (leaf[..., 1] > -1.5) & (np.hypot(*leaf.transpose(2, 0, 1)) < 0.44 * metre + 1.5)] = TAKEN
        return kinds

    def kinds(self, points):
        points = np.asarray(points, float)
        row = np.floor((points[:, 1] - TOP) / self.floor.beside).astype(int)
        middles = np.array([self.plate.room(each, 0) for each in range(int(row.min()), int(row.max()) + 1)])[row - row.min()]
        x, y = (points - middles).T
        x, y = (x + self.floor.reach) % self.floor.pitch, y + self.floor.beside / 2
        return self.cell[np.clip(y.astype(int), 0, self.cell.shape[0] - 1), np.clip(x.astype(int), 0, self.cell.shape[1] - 1)]

    @cached_property
    def free(self):
        """Every place of the sheet, a unit apart, that is bare floor of the print and not at the cloth."""
        plate = self.plate
        across, down = np.arange(int(SHEET[0])) + 0.5, np.arange(int(TOP + plate.high)) + 0.5
        places = np.stack(np.meshgrid(across, down), -1)
        free = (self.kinds(places.reshape(-1, 2)) == FLOOR).reshape(places.shape[:2])
        free[:, (across < plate.left + 1) | (across > plate.left + plate.wide - 1)] = False
        free[down < TOP + 1] = False
        for axis, each in ((0, across), (1, down)):
            at_cloth = np.abs(each - np.round(each / SQUARE[axis]) * SQUARE[axis]) < 3
            free[(slice(None), at_cloth) if axis == 0 else at_cloth] = False
        return free


class Places:
    """The places of one print, which are given away one after another."""

    def __init__(self, bare, lines):
        self.free = bare.free.copy()
        for line in lines:                                   # a line takes what is within two units of it
            for turn in np.linspace(0, 2 * pi, 12, endpoint=False):
                x, y = (along(line) + 2 * np.array([cos(turn), sin(turn)])).astype(int).T
                inside = (x >= 0) & (y >= 0) & (x < self.free.shape[1]) & (y < self.free.shape[0])
                self.free[y[inside], x[inside]] = False

    def keep(self, word):
        """Reserves what a word covers, wherever it stands."""
        x, y = spread(word.box(1.0), 0.7).astype(int).T
        self.free[y, x] = False
        return word

    def near(self, words, x, y, size, align="left", angle=0.0):
        """The word at the clear place nearest to one: smaller if there is none near by for it as it is, and only then farther away."""
        for smaller, some_way in ((1.0, 24), (0.93, 24), (0.86, 24), (1.0, 60), (0.86, 60), (0.75, 60)):
            word = Word(words, 0, 0, size * smaller, angle)
            begins = {"left": 0, "center": -0.5, "right": -1}[align] * reach(words) * word.size
            start = np.array([x + begins * cos(angle), y + begins * sin(angle)])
            points = spread(word.box(PAD), 2.5) + start
            for some in range(0, int(np.searchsorted(FAR, some_way)), 400):  # the nearest first, a few hundred at a time
                across, down = (points[None] + NEAREST[some:some + 400, None]).astype(int).transpose(2, 0, 1)
                inside = (across >= 0) & (down >= 0) & (across < self.free.shape[1]) & (down < self.free.shape[0])
                clear = (inside & self.free[np.where(inside, down, 0), np.where(inside, across, 0)]).all(1)
                if clear.any():
                    at = start + NEAREST[some + int(np.argmax(clear))]
                    return self.keep(word._replace(x=at[0], y=at[1]))
        raise ValueError(f"there is no room for {words!r} by ({x:.0f}, {y:.0f})")

    def near_one(self, words, middles, size):
        """The word near the first of several places, each with an angle, that has room for it."""
        for x, y, angle in middles[:-1]:
            try:
                return self.near(words, x, y, size, "center", angle)
            except ValueError:
                pass
        return self.near(words, *middles[-1][:2], size, "center", middles[-1][2])


def spread(corners, step):
    """Places all over a rectangle that is given by its corners, no farther apart than a step."""
    one, two = corners[1] - corners[0], corners[3] - corners[0]
    across, down = (int(np.hypot(*side) / step) + 2 for side in (one, two))
    shares = np.stack(np.meshgrid(np.linspace(0, 1, across), np.linspace(0, 1, down)), -1).reshape(-1, 2)
    return corners[0] + shares @ np.array([one, two])


def round_a(x, y, radius):
    """A circle as a line of places."""
    turn = np.linspace(0, 2 * pi, 25)
    return np.column_stack([x + radius * np.cos(turn), y + radius * np.sin(turn)])
