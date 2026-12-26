"""Two hands, and no typeface: the draughtsman's, who letters with a scriber in the grooves of a guide, and the traveller's,
who writes with a steel pen that he dips. A letter of either is the strokes that make it, as places the pen goes through."""

import itertools
from math import cos, hypot, sin

import numpy as np

from sigil import Path


def smooth(points, closed=True, steps=5):
    """A line through places, a place given twice being a corner."""
    points = np.asarray(points, float)
    count = len(points)
    get = (lambda index: points[index % count]) if closed else (lambda index: points[min(max(index, 0), count - 1)])
    made = []
    for index in range(count if closed else count - 1):
        before, one, two, after = (get(index + step) for step in (-1, 0, 1, 2))
        if np.allclose(one, two):
            continue
        out = 0 if np.allclose(one, before) else (two - before) / 2
        into = 0 if np.allclose(two, after) else (after - one) / 2
        t = np.linspace(0, 1, steps, endpoint=False)[:, None]
        made.append((2 * t**3 - 3 * t**2 + 1) * one + (t**3 - 2 * t**2 + t) * out + (3 * t**2 - 2 * t**3) * two + (t**3 - t**2) * into)
    return np.concatenate(made if closed else [*made, points[-1:]])


def turning(x, y, wide, high, start, end):
    """A turn of a letter: part of an oval, in degrees, 90 being its top."""
    angles = np.radians(np.linspace(start, end, max(int(abs(end - start) / 12), 3)))
    return [(x + wide * cos(angle), y + high * sin(angle)) for angle in angles]


#: Letters as a scriber follows them in the grooves of a guide: how far on the next stands, and the strokes.
GUIDE = {
    "A": (.74, [[(0, 0), (.37, 1), (.74, 0)], [(.12, .33), (.62, .33)]]),
    "B": (.60, [[(0, 0), (0, 1), (.28, 1), *turning(.30, .76, .25, .24, 90, -90), (0, .52)], [(.30, .52), *turning(.32, .26, .28, .26, 90, -90), (0, 0)]]),
    "C": (.74, [turning(.42, .5, .42, .5, 48, 312)]), "D": (.72, [[(0, 0), (0, 1), (.24, 1), *turning(.24, .5, .48, .5, 90, -90), (0, 0)]]),
    "E": (.52, [[(.52, 1), (0, 1), (0, 0), (.52, 0)], [(0, .52), (.42, .52)]]), "F": (.50, [[(.50, 1), (0, 1), (0, 0)], [(0, .52), (.40, .52)]]),
    "G": (.80, [[*turning(.42, .5, .42, .5, 48, 340), (.82, .44), (.52, .44)]]), "H": (.66, [[(0, 0), (0, 1)], [(.66, 0), (.66, 1)], [(0, .52), (.66, .52)]]),
    "I": (.02, [[(0, 0), (0, 1)]]), "J": (.42, [[(.42, 1), (.42, .24), *turning(.21, .24, .21, .24, 0, -165)]]), "K": (.60, [[(0, 0), (0, 1)], [(.56, 1), (0, .40)], [(.20, .60), (.60, 0)]]),
    "L": (.48, [[(0, 1), (0, 0), (.48, 0)]]), "M": (.80, [[(0, 0), (0, 1), (.40, .30), (.80, 1), (.80, 0)]]), "N": (.68, [[(0, 0), (0, 1), (.68, 0), (.68, 1)]]),
    "O": (.88, [turning(.44, .5, .44, .5, 90, 450)]), "P": (.56, [[(0, 0), (0, 1), (.28, 1), *turning(.30, .74, .26, .26, 90, -90), (0, .48)]]),
    "Q": (.88, [turning(.44, .5, .44, .5, 90, 450), [(.58, .24), (.86, -.04)]]), "R": (.60, [[(0, 0), (0, 1), (.28, 1), *turning(.30, .74, .26, .26, 90, -90), (0, .48)], [(.28, .48), (.60, 0)]]),
    "S": (.56, [[*turning(.29, .75, .25, .25, 35, 250), *turning(.27, .26, .28, .26, 70, -150)]]), "T": (.64, [[(0, 1), (.64, 1)], [(.32, 1), (.32, 0)]]),
    "U": (.66, [[(0, 1), (0, .32), *turning(.33, .32, .33, .32, 180, 360), (.66, 1)]]), "V": (.70, [[(0, 1), (.35, 0), (.70, 1)]]), "W": (1.0, [[(0, 1), (.25, 0), (.5, .85), (.75, 0), (1.0, 1)]]),
    "X": (.64, [[(0, 1), (.64, 0)], [(.64, 1), (0, 0)]]), "Y": (.64, [[(0, 1), (.32, .46), (.64, 1)], [(.32, .46), (.32, 0)]]), "Z": (.60, [[(0, 1), (.60, 1), (0, 0), (.60, 0)]]),
    "0": (.60, [turning(.30, .5, .30, .5, 90, 450)]), "1": (.22, [[(0, .78), (.20, 1), (.20, 0)]]), "2": (.56, [[*turning(.28, .72, .27, .28, 160, -32), (0, 0), (.56, 0)]]),
    "3": (.56, [[*turning(.27, .76, .24, .24, 145, -90)], [(.24, .52), *turning(.27, .26, .28, .26, 90, -150)]]), "4": (.62, [[(.44, 0), (.44, 1), (0, .28), (.62, .28)]]),
    "5": (.56, [[(.50, 1), (.08, 1), (.03, .54), *turning(.27, .32, .29, .32, 125, -150)]]), "6": (.58, [[(.44, 1), (.16, .70), *turning(.29, .30, .28, .30, 150, 510)]]),
    "7": (.54, [[(0, 1), (.54, 1), (.18, 0)]]), "8": (.56, [turning(.28, .76, .22, .24, -90, 270), turning(.28, .26, .28, .26, 90, 450)]),
    "9": (.58, [[(.14, 0), (.42, .30), *turning(.29, .70, .28, .30, -30, 330)]]), ".": (.04, [[(.02, 0), (.02, .02)]]), ",": (.08, [[(.06, .03), (0, -.16)]]), ":": (.04, [[(.02, .1), (.02, .12)], [(.02, .6), (.02, .62)]]),
    "-": (.34, [[(0, .46), (.34, .46)]]), "×": (.44, [[(0, .22), (.44, .66)], [(.44, .22), (0, .66)]]), "=": (.44, [[(0, .34), (.44, .34)], [(0, .58), (.44, .58)]]), "°": (.22, [turning(.11, .88, .11, .12, 90, 450)]),
    "/": (.44, [[(0, -.05), (.44, 1.05)]]), " ": (.34, []), "+": (.44, [[(0, .46), (.44, .46)], [(.22, .24), (.22, .68)]]),
}
for letter, plain in zip("ÁÉÍÓÚ", "AEIOU", strict=True):
    GUIDE[letter] = (GUIDE[plain][0], [*GUIDE[plain][1], [(GUIDE[plain][0] / 2 - .02, 1.14), (GUIDE[plain][0] / 2 + .12, 1.32)]])


def width_of(words, high, apart=.20):
    """How long words come to with the guide."""
    return (sum(GUIDE[letter][0] + apart for letter in words) - apart) * high


def lettered(pen, words, x, y, high, weight=None, apart=.20, align="left", ink="black"):
    """Words with the guide, all of one weight and round at the ends as its pen is, with a bead of ink where it was set down."""
    long = width_of(words, high, apart)
    x -= {"left": 0, "center": long / 2, "right": long}[align]
    weight = weight or high * .095
    pen.no_fill()
    pen.stroke(ink)
    pen.stroke_width(weight)
    pen.stroke_linecap("round")
    pen.stroke_linejoin("round")
    beads = []
    for letter in words:
        wide, strokes = GUIDE[letter]
        for stroke in strokes:
            placed = [(x + across * high, y - up * high) for across, up in stroke]
            beads.append(placed[0])
            pen.path(Path.polygon(placed, closed=False))
        x += (wide + apart) * high
    pen.no_stroke()
    pen.fill(ink)
    if beads:
        pen.instances(Path.circle(0, 0, weight * (.62 if high < 20 else .54)), np.array(beads))
    return x


#: The traveller's letters: strokes through places, one given twice being a corner; the first begins and the last ends as the hand joins them.
WRITTEN = {
    "a": (1.02, [[(.76, .84), (.50, 1.0), (.20, .78), (.12, .38), (.30, .04), (.56, .18), (.78, .60), (.84, .96), (.84, .96), (.80, .40), (.88, .04), (1.10, .26)]]),
    "b": (.90, [[(.05, .35), (.36, 1.30), (.42, 1.92), (.28, 1.98), (.18, 1.20), (.16, .28), (.34, .0), (.62, .14), (.70, .58), (.52, .86), (.66, .76), (.98, .82)]]),
    "c": (.92, [[(.72, .78), (.52, .98), (.22, .76), (.13, .38), (.32, .02), (.58, .08), (.88, .32)]]),
    "d": (1.04, [[(.74, .84), (.48, .98), (.19, .74), (.12, .34), (.30, .03), (.56, .20), (.80, .80), (.92, 1.90), (.92, 1.90), (.84, .70), (.88, .04), (1.12, .26)]]),
    "e": (.80, [[(.06, .30), (.42, .46), (.66, .76), (.48, .99), (.22, .76), (.15, .36), (.34, .02), (.60, .08), (.88, .32)]]),
    "f": (.66, [[(.05, .30), (.44, 1.0), (.66, 1.80), (.50, 2.02), (.34, 1.50), (.28, .20), (.20, -.80), (.04, -.86)], [(.06, .92), (.66, 1.0)]]),
    "g": (1.0, [[(.76, .84), (.50, 1.0), (.20, .78), (.12, .42), (.30, .10), (.56, .24), (.78, .62), (.84, .96), (.84, .96), (.76, .10), (.64, -.66), (.36, -.90), (.20, -.62), (.52, -.22), (1.06, .26)]]),
    "h": (1.04, [[(.05, .35), (.38, 1.30), (.44, 1.92), (.30, 1.98), (.22, 1.10), (.16, .0), (.16, .0), (.26, .60), (.54, .97), (.74, .78), (.74, .24), (.88, .02), (1.12, .26)]]),
    "i": (.54, [[(.04, .30), (.28, .95), (.28, .95), (.24, .22), (.38, .02), (.62, .26)], [(.36, 1.42), (.38, 1.44)]]),
    "j": (.54, [[(.04, .30), (.32, .95), (.32, .95), (.24, -.10), (.08, -.76), (-.16, -.80), (-.14, -.54), (.20, -.16), (.62, .26)], [(.40, 1.42), (.42, 1.44)]]),
    "k": (.94, [[(.05, .35), (.36, 1.30), (.42, 1.92), (.28, 1.98), (.22, 1.10), (.16, .0)], [(.70, .92), (.26, .46), (.26, .46), (.60, .10), (.80, .02), (1.02, .26)]]),
    "l": (.58, [[(.04, .30), (.36, 1.20), (.46, 1.88), (.32, 1.98), (.22, 1.20), (.22, .24), (.38, .02), (.66, .26)]]),
    "m": (1.44, [[(.04, .55), (.20, .95), (.20, .95), (.16, .0), (.16, .0), (.28, .62), (.50, .97), (.62, .78), (.58, .0), (.58, .0), (.70, .62), (.92, .97), (1.08, .78), (1.08, .22), (1.24, .02), (1.50, .26)]]),
    "n": (1.02, [[(.04, .55), (.20, .95), (.20, .95), (.16, .0), (.16, .0), (.28, .62), (.54, .97), (.72, .78), (.72, .22), (.86, .02), (1.10, .26)]]),
    "ñ": (1.02, [[(.04, .55), (.20, .95), (.20, .95), (.16, .0), (.16, .0), (.28, .62), (.54, .97), (.72, .78), (.72, .22), (.86, .02), (1.10, .26)], [(.22, 1.28), (.42, 1.42), (.58, 1.30), (.78, 1.44)]]),
    "o": (.86, [[(.52, .97), (.24, .84), (.12, .42), (.30, .02), (.58, .12), (.72, .54), (.58, .94), (.44, .88), (.62, .74), (.94, .80)]]),
    "p": (.90, [[(.04, .55), (.24, .95), (.24, .95), (.12, -.88)], [(.20, .44), (.46, .96), (.72, .78), (.72, .34), (.48, .02), (.20, .16)]]),
    "q": (.92, [[(.76, .84), (.50, 1.0), (.20, .78), (.12, .40), (.30, .08), (.56, .22), (.80, .62), (.86, .96), (.86, .96), (.74, -.88), (.92, -.62)]]),
    "r": (.76, [[(.04, .55), (.20, .95), (.20, .95), (.16, .0), (.16, .0), (.26, .58), (.48, .94), (.72, .90)]]),
    "s": (.70, [[(.64, .84), (.42, 1.0), (.22, .80), (.40, .52), (.58, .24), (.40, .0), (.14, .04), (.06, .16)]]),
    "t": (.64, [[(.04, .35), (.32, 1.10), (.38, 1.56), (.38, 1.56), (.26, .30), (.40, .02), (.70, .26)], [(.06, 1.02), (.64, 1.10)]]),
    "u": (1.02, [[(.04, .55), (.18, .95), (.18, .95), (.14, .30), (.32, .02), (.58, .22), (.74, .95), (.74, .95), (.70, .24), (.84, .02), (1.10, .26)]]),
    "v": (.86, [[(.06, .80), (.18, .95), (.26, .50), (.38, .02), (.38, .02), (.62, .55), (.66, .94), (.94, .84)]]),
    "w": (1.10, [[(.06, .80), (.16, .94), (.16, .30), (.32, .02), (.50, .30), (.56, .84), (.56, .84), (.54, .26), (.70, .02), (.90, .36), (.94, .94), (1.18, .84)]]),
    "x": (.86, [[(.08, .84), (.26, .92), (.44, .46), (.64, .02), (.86, .20)], [(.74, .95), (.08, .02)]]),
    "y": (.98, [[(.04, .55), (.18, .95), (.18, .95), (.16, .36), (.36, .08), (.60, .30), (.76, .95), (.76, .95), (.66, .0), (.46, -.74), (.20, -.88), (.12, -.60), (.46, -.20), (1.04, .26)]]),
    "z": (.82, [[(.10, .86), (.66, .94), (.66, .94), (.10, .04), (.10, .04), (.46, .10), (.84, .06)]]),
    "0": (.86, [[(.46, 1.56), (.18, 1.24), (.10, .56), (.32, .0), (.62, .28), (.72, 1.0), (.46, 1.56)]]), "1": (.46, [[(.10, 1.16), (.36, 1.56), (.36, 1.56), (.26, .0)]]),
    "2": (.84, [[(.14, 1.20), (.36, 1.56), (.64, 1.28), (.46, .66), (.08, .02), (.08, .02), (.40, .08), (.76, .04)]]), "3": (.78, [[(.16, 1.36), (.40, 1.56), (.62, 1.26), (.34, .86), (.34, .86), (.64, .58), (.50, .08), (.20, .0), (.04, .22)]]),
    "4": (.86, [[(.44, 1.56), (.06, .52), (.06, .52), (.76, .56)], [(.58, 1.02), (.46, -.12)]]), "5": (.80, [[(.22, 1.50), (.14, .92), (.14, .92), (.46, .98), (.64, .56), (.42, .04), (.06, .12)], [(.22, 1.50), (.70, 1.56)]]),
    "6": (.80, [[(.60, 1.56), (.26, 1.0), (.10, .38), (.32, .0), (.60, .24), (.52, .66), (.26, .64), (.12, .40)]]), "7": (.74, [[(.08, 1.44), (.36, 1.54), (.70, 1.50), (.70, 1.50), (.40, .70), (.24, -.08)]]),
    "8": (.82, [[(.62, 1.34), (.40, 1.56), (.20, 1.28), (.40, .86), (.62, .40), (.38, .0), (.12, .30), (.36, .80), (.62, 1.34)]]), "9": (.80, [[(.62, 1.24), (.40, 1.56), (.14, 1.28), (.28, .88), (.56, 1.04), (.64, 1.40), (.64, 1.40), (.52, .60), (.36, -.06)]]),
    ".": (.40, [[(.16, .02), (.18, .05)]]), ",": (.42, [[(.20, .08), (.18, -.12), (.06, -.30)]]), ":": (.42, [[(.18, .10), (.20, .13)], [(.24, .78), (.26, .81)]]),
    "-": (.70, [[(.12, .50), (.58, .54)]]), "×": (.80, [[(.12, .26), (.60, .80)], [(.60, .26), (.14, .82)]]), "=": (.86, [[(.12, .38), (.72, .42)], [(.12, .70), (.74, .74)]]), "?": (.74, [[(.16, 1.30), (.40, 1.58), (.64, 1.28), (.38, .84), (.34, .46)], [(.30, .04), (.32, .07)]]),
    "T": (1.0, [[(.08, 1.70), (.50, 1.78), (1.04, 1.76)], [(.56, 1.76), (.46, .80), (.36, .0)]]), "R": (1.10, [[(.30, 1.70), (.16, .0)], [(.06, 1.46), (.50, 1.84), (.86, 1.52), (.60, .98), (.28, .88), (.28, .88), (.66, .30), (1.12, .10)]]),
    "I": (.66, [[(.14, 1.66), (.36, 1.74), (.60, 1.74)], [(.40, 1.72), (.24, .0)], [(.02, .02), (.46, .06)]]), "H": (1.22, [[(.32, 1.74), (.16, .0)], [(1.08, 1.74), (.90, .0)], [(.22, .86), (1.02, .92)]]),
    "N": (1.24, [[(.10, .0), (.32, 1.70), (.32, 1.70), (.86, .04), (.86, .04), (1.10, 1.76)]]), "S": (.94, [[(.86, 1.52), (.58, 1.80), (.28, 1.46), (.50, .94), (.72, .44), (.44, .0), (.08, .22)]]),
    "A": (1.08, [[(-.04, .0), (.52, 1.76), (.52, 1.76), (.92, .0)], [(.12, .62), (.84, .68)]]), "W": (1.40, [[(.10, 1.72), (.26, .0), (.26, .0), (.72, 1.40), (.72, 1.40), (.86, .0), (.86, .0), (1.42, 1.76)]]),
    "O": (1.14, [[(.62, 1.76), (.18, 1.20), (.16, .40), (.52, .0), (.94, .52), (.96, 1.34), (.62, 1.76), (.44, 1.60)]]),
    "'": (.30, [[(.22, 1.70), (.12, 1.40)]]),
}
JOINS = set("abdeghijklmnñotuvwxyzr")                       # after these the pen need not be lifted
MET = set("abdefghijklmnñopqrtuvwxy")                       # and before these it need not; a c that is joined reads as an e


class Hand:
    """One man's hand and his pen. The nib opens coming down and closes going up. A dip lasts for some three words, thins,
    and at the end catches only on the tops of the paper; then there is a full, dark letter again."""

    def __init__(self, pen, seed, nib=0.125, lean=0.20, dip=210.0):
        self.pen, self.chance, self.nib, self.lean, self.dip, self.left = pen, np.random.default_rng(seed), nib, lean, dip, dip

    def strokes(self, words):
        """The strokes of a line of writing, in heights of an o, with the letters joined where the hand joins them."""
        made, x, last = [], 0.0, None
        for letter in words:
            if letter == " ":
                x, last = x + .62 + self.chance.normal(0, .06), None
                continue
            wide, strokes = WRITTEN[letter]
            large, drop, tilt = self.chance.normal((1, 0, 0), (.045, .035, .025))
            placed = []
            for stroke in strokes:
                points = np.array(stroke, float)
                up = points[:, 1] * large + drop
                placed.append(np.column_stack([x + points[:, 0] * large + up * (self.lean + tilt), up]) + self.chance.normal(0, .012, points.shape))
            if last is not None and letter in MET:
                made[last] = np.vstack([made[last], placed[0]])
                placed = placed[1:]
            else:
                last = len(made)
                made.append(placed[0])
                placed = placed[1:]
            made += placed
            if letter not in JOINS:
                last = None
            x += wide * large
        return made, x

    def outline(self, points, size, full=1.0):
        """The two sides of a stroke as polygons, a piece at a time, with how much ink each holds."""
        line = smooth(points, closed=False, steps=6)
        step = np.gradient(line, axis=0)
        long = np.maximum(np.linalg.norm(step, axis=1), 1e-6)
        way = step / long[:, None]
        down = np.clip(-way[:, 1], -1, 1)
        wide = self.nib * (0.74 + 0.46 * np.convolve(np.pad(down, 2, "edge"), np.ones(5) / 5, "valid")) * full
        ends = np.minimum(np.arange(len(line)), np.arange(len(line))[::-1])
        wide = wide * np.where(ends < 1, 0.62, 1.0)
        side = np.column_stack([-way[:, 1], way[:, 0]]) * wide[:, None] / 2
        return line + side, line - side, long

    def write(self, words, x, y, size, ink=(1.0, 0.0), align="left", upto=None):
        """Writes words, and answers where they end. ``ink`` is how much of the black and of the red."""
        strokes, long = self.strokes(words)
        x -= {"left": 0, "center": long * size / 2, "right": long * size}[align]
        pen = self.pen
        pen.no_stroke()
        for stroke in strokes:
            one, other, steps = self.outline(stroke, size)
            count = len(one)
            for start in range(0, count - 1, 9):
                part = slice(start, min(start + 10, count))
                if self.left < 1.0:
                    self.left = self.dip * self.chance.uniform(.7, 1.25)
                self.left -= float(steps[part].sum())
                full = 0.42 + 0.58 * np.clip(self.left / self.dip, 0, 1) ** 0.7
                ring = np.concatenate([one[part], other[part][::-1]]) * (size, -size) + (x, y)
                pen.fill((ink[0] * full, ink[1] * full, 0))
                pen.path(Path.polygon(ring.tolist()))
            for tip in (0, count - 1):
                middle = (one[tip] + other[tip]) / 2 * (size, -size) + (x, y)
                pen.circle(float(middle[0]), float(middle[1]), self.nib * size * .40)
        return x + long * size

    def line(self, points, ink=(1.0, 0.0), width=0.8):
        pen, points = self.pen, np.asarray(points, float)
        many = np.concatenate([np.linspace(a, b, max(int(hypot(*(b - a)) / 12), 2), endpoint=False) for a, b in itertools.pairwise(points)] + [points[-1:]])
        many[1:-1] += self.chance.normal(0, .16, many[1:-1].shape)
        pen.no_fill()
        pen.stroke((ink[0] * .85, ink[1] * .85, 0))
        pen.stroke_width(width)
        pen.path(Path.polygon(smooth(many, closed=False, steps=3).tolist(), closed=False))
        pen.no_stroke()
