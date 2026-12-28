"""A washing line with its sheets and its prop, and the loose rope of a davit: points tied by threads.

The line and all that is pegged to it are one body, since only points of one
body can be tied. So the weight of a wet sheet goes up through its pegs into
the line, and the line into its posts.
"""

from math import atan2
from typing import NamedTuple

import numpy as np

from sigil import Graphics, physics

from .air import GRAVITY, blown
from .pen import INK, WHITE, cloth, filled, stroked, through

POSTS = (470.0, 246.0), (985.0, 230.0)          # where the line is tied, on the page
STONE = 548.0                                   # how far down the page the quay lies
CELL = 7.6                                      # the side of a cell of the weave
HOLD, ROPE_HOLD = 2.0, 0.9                      # how strongly the air takes a sheet along, and a rope


class Sheet(NamedTuple):
    """Where on the line a sheet begins and how much of the line it takes, in links, its pegs, and how large it is woven, in points."""

    name: str
    start: int
    span: int
    pegs: int
    columns: int
    rows: int


SHEETS = [Sheet("a sheet", 4, 16, 3, 23, 22), Sheet("a towel", 25, 8, 2, 13, 13), Sheet("the large sheet", 37, 23, 4, 34, 21)]


class Washing:
    """The line, the prop under the middle of it, and the sheets."""

    def __init__(self):
        (left, high), (right, low) = POSTS
        self.body = body = physics.Points(iterations=20)
        along = np.linspace(0, 1, 66)
        self.line = body.add(np.column_stack([left + (right - left) * along, high + (low - high) * along + 90 * along * (1 - along)]))
        body.pinned[self.line[[0, -1]]] = True
        # It is let out as it was strung, and gives a little where the washing pulls at it.
        body.connect(self.line[:-1], self.line[1:])
        # The prop is a link that pushes: it keeps its length both ways, its foot stands on the stone and its fork holds the line.
        self.prop = body.add([(742, STONE)])[0]
        body.pinned[self.prop] = True
        body.connect(self.prop, self.line[34], 304.0)
        self.sheets = [self.peg(sheet) for sheet in SHEETS]

    def peg(self, sheet: Sheet) -> np.ndarray:
        """Hangs a sheet by pegs that are nearer to each other than it is wide, and answers its points, rows x columns."""
        body, on_line = self.body, self.line[sheet.start:sheet.start + sheet.span + 1]
        across = np.linspace(0, sheet.span, sheet.columns)
        top = np.column_stack([np.interp(across, range(sheet.span + 1), side) for side in body.positions[on_line].T])
        grid = body.add((top[None] + np.arange(sheet.rows)[:, None, None] * (0, CELL)).reshape(-1, 2)).reshape(sheet.rows, sheet.columns)
        # A thread pulls and never pushes, so it may be as short as nothing.
        body.connect(grid[:, :-1].ravel(), grid[:, 1:].ravel(), (0, CELL))
        body.connect(grid[:-1].ravel(), grid[1:].ravel(), (0, CELL))
        for share in np.linspace(0, 1, sheet.pegs):
            body.connect(on_line[round(share * sheet.span)], grid[0, round(share * (sheet.columns - 1))], 0)
        return grid

    def step(self, delta: float, *forces: physics.Force) -> None:
        self.body.step(delta, physics.gravity(GRAVITY), *blown(self.body, HOLD), *forces)

    def lean(self, place: int) -> tuple[float, float, float]:
        """Where a sheet is along the quay, how far its hem is to the lee of its pegs, and how far it has swung out, in radians."""
        grid = self.body.positions[self.sheets[place]]
        top, hem = grid[0].mean(axis=0), grid[-1].mean(axis=0)
        return top[0], hem[0] - top[0], atan2(hem[0] - top[0], hem[1] - top[1])

    def draw(self, pen: Graphics) -> None:
        places = self.body.positions
        stroked(pen, INK, 7)
        for x, y in POSTS:
            pen.line(x, STONE, x, y - 12)
        stroked(pen, "#4b4740", 4, cap="round")
        pen.line(*places[self.prop], *places[self.line[34]])
        for grid in self.sheets:
            cloth(pen, places[grid], CELL)
        stroked(pen, INK, 1.8)
        through(pen, places[self.line])
        filled(pen, INK)
        for sheet, grid in zip(SHEETS, self.sheets):
            for share in np.linspace(0, 1, sheet.pegs):
                x, y = places[grid[0, round(share * (sheet.columns - 1))]]
                pen.rect(x - 1.8, y - 7, 3.6, 13)


class Rope:
    """A rope that is made fast at the jib of a davit and again at its foot, with more of it let out than it needs."""

    JIB, CLEAT = (346.0, 164.0), (310.0, 430.0)

    def __init__(self):
        fast = 22
        self.body = body = physics.rope(*self.JIB, *self.CLEAT, 34, length=33 * 16.4, pins=(0, fast), iterations=24)
        body.positions[:fast + 1] = np.linspace(self.JIB, self.CLEAT, fast + 1)
        body.positions[fast:] = np.linspace(self.CLEAT, (346, STONE - 4), 34 - fast)
        self.fast = fast

    def step(self, delta: float, *forces: physics.Force) -> None:
        # The stone is a constraint: where a point may be. It says nothing of how rough the stone is, so the end slides.
        self.body.step(delta, physics.gravity(GRAVITY), *blown(self.body, ROPE_HOLD), *forces,
                       constraints=[lambda places: np.minimum(places, (np.inf, STONE - 3))])

    def lean(self) -> tuple[float, float, float]:
        belly = self.body.positions[:self.fast + 1]
        out = belly[:, 0].max() - self.JIB[0]
        return self.JIB[0], out, atan2(out, (self.CLEAT[1] - self.JIB[1]) / 2)

    def draw(self, pen: Graphics) -> None:
        stroked(pen, INK, 9)
        pen.line(306, STONE, 306, 150)
        stroked(pen, INK, 6, cap="round")
        pen.line(306, 153, *self.JIB)
        pen.line(306, 214, 334, 160)
        stroked(pen, INK, 4.6, cap="round")
        through(pen, self.body.positions)
        stroked(pen, WHITE, 2.4, cap="round")
        through(pen, self.body.positions)
        stroked(pen, INK, 5, cap="round")
        pen.line(300, self.CLEAT[1] - 7, 320, self.CLEAT[1] + 7)
