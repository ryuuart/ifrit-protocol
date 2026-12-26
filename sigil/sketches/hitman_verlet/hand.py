"""A ballpoint in the hand of someone who draws plans: capitals of a few strokes each, and the marks by which a proof is corrected.

What is wrong is struck through where it stands, and what is to stand there is written in the margin with a stroke after it, so
that two on one line are told apart.
"""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from sigil import Path

#: A letter's strokes on a net of five by seven, a pair of digits to a place, across and down. One after a ``~`` is round.
LETTERS = {
    "A": "06 20 46/13 33", "B": "00 06/~00 30 41 23 03/~03 33 45 36 06", "C": "~41 20 01 05 26 45",
    "D": "00 06/~00 20 43 26 06", "E": "40 00 06 46/03 33", "F": "40 00 06/03 33", "G": "~41 20 01 05 26 45 43/43 23",
    "H": "00 06/40 46/03 43", "I": "20 26", "J": "~30 35 16 04", "K": "00 06/40 03 46", "L": "00 06 46",
    "M": "06 00 24 40 46", "N": "06 00 46 40", "O": "~20 01 04 26 45 42 20 11", "P": "00 06/~00 30 42 33 03",
    "Q": "~20 01 04 26 45 42 20 11/24 46", "R": "00 06/~00 30 42 33 03/23 46", "S": "~41 20 01 12 33 45 26 05",
    "T": "00 40/20 26", "U": "~00 04 26 44 40", "V": "00 26 40", "W": "00 16 22 36 40", "X": "00 46/40 06",
    "Y": "00 23 40/23 26", "Z": "00 40 06 46", "x": "02 46/42 06", "0": "~20 02 04 26 44 42 20 11", "1": "11 20 26",
    "2": "~01 20 41 33 06/06 46", "3": "~01 20 41 23/~23 44 26 05", "4": "30 04 44/30 36",
    "5": "40 10 02/~02 32 44 26 05", "6": "~30 03 05 26 44 23 04", "7": "00 40 16", "8": "~41 20 01 23 45 26 05 23 41",
    "9": "~41 20 01 23 42 41 44 26", "+": "03 43/21 25", "-": "03 43", "=": "02 42/04 44", ".": "25 26", ",": "25 17",
    "/": "40 06", "(": "~30 12 14 36", ")": "~10 32 34 16", ":": "21 22/25 26", "!": "20 24/25 26", "'": "20 21",
    "*": "11 33/31 13/20 24", ">": "03 43/21 43 25", "%": "40 06/~10 00 01 11 10/~35 34 44 46 35", "|": "20 26",
    "<": "41 03 45", "?": "~01 20 41 23 24/25 26", " ": "",
}
#: How wide the letters are that are narrower than the rest.
NARROW = {"I": 0.62, "1": 0.7, **dict.fromkeys(".,:!|", 0.55), "'": 0.5, " ": 0.75, "(": 0.7, ")": 0.7}


def rounded(points, steps=7):
    """A line that goes through some places without a corner."""
    points = np.asarray(points, float)
    if len(points) < 3:
        return points
    padded = np.vstack([2 * points[0] - points[1], points, 2 * points[-1] - points[-2]])
    t = np.linspace(0, 1, steps, endpoint=False)[:, None]
    a, b, c, d = (padded[None, first:len(padded) - 3 + first] for first in range(4))
    t = t[:, None]
    through = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3)
    return np.vstack([through.swapaxes(0, 1).reshape(-1, 2), points[-1:]])


@dataclass
class Hand:
    """Someone writing: the strokes in the order they are made, which is the order in which they are asked for."""

    seed: int = 1

    def __post_init__(self):
        self.strokes, self.chance = [], np.random.default_rng(self.seed)

    def stroke(self, *points, shake=0.5, round_=True):
        """One movement of the pen through some places."""
        points = np.array(points, float) + self.chance.normal(0, shake, (len(points), 2))
        self.strokes.append(rounded(points) if round_ else points)

    def write(self, words, x, y, size=9.0):
        """A line of capitals that stands on ``y``, ``size`` high; the answer is where it ends."""
        unit = size / 6
        lean, begin = -0.10, x
        for letter in words:
            shape = LETTERS[letter]
            large, drop = self.chance.normal(1, 0.05), self.chance.normal(0, 0.035 * size)
            shift = 1.0 if letter in "I1.,:!'|" else 0.0
            for stroke in filter(None, shape.split("/")):
                places = np.array([(int(pair[0]) - shift, int(pair[1])) for pair in stroke.lstrip("~").split()], float)
                places += self.chance.normal(0, 0.16, places.shape)
                across, down = places[:, 0] * 0.86, places[:, 1] - 6
                line = y + drop - 0.012 * (x - begin)        # which climbs a little as it goes
                places = np.column_stack([x + (across + lean * down) * unit * large, line + down * unit * large])
                self.strokes.append(rounded(places) if stroke[0] == "~" else places)
            x += 5.0 * unit * NARROW.get(letter, 1.0)
        return x

    def ring(self, x, y, wide, high):
        """A ring round something, that does not quite close."""
        turn = np.linspace(-2.0, 4.6, 14)
        grown = np.linspace(0.96, 1.08, 14)
        self.stroke(*np.column_stack([x + wide * np.cos(turn) * grown, y + high * np.sin(turn) * grown]), shake=0.35)

    def drawing(self, share, tint, width=1.25):
        """The function of a canvas that shows as much of it as ``share``, a live number, says has been written."""
        drawn = [np.linalg.norm(np.diff(stroke, axis=0), axis=1).sum() for stroke in self.strokes]
        long = np.maximum(drawn, 1.0) + 3.0                  # and the way to the next
        until = np.cumsum(long)

        @lru_cache(maxsize=1)
        def made(count):
            path = Path()
            for stroke in self.strokes[:count]:
                path.move_to(*stroke[0])
                for place in stroke[1:]:
                    path.line_to(*place)
            return path

        def draw(pen):
            gone = share() * until[-1]
            count = int(np.searchsorted(until, gone, side="right"))
            pen.no_fill()
            pen.stroke(tint)
            pen.stroke_width(width)
            pen.stroke_linecap("round")
            pen.stroke_linejoin("round")
            if count:
                pen.path(made(count))
            if count < len(self.strokes):
                stroke = self.strokes[count]
                part = max(int(len(stroke) * (gone - until[count] + long[count]) / long[count]), 1)
                if part > 1:
                    pen.polygon(stroke[:part], closed=False)
        return draw
