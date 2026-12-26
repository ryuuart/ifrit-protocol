"""A certificate for one unbroken line, with eighteen coupons attached: from the steel it is cut in to the sheet it is cut from.

The material is steel, ink and paper, and each has its marks from what was done to it. The lathe cuts one line in the
plate, which goes round under a tool that stands still, driven through three pairs of wheels whose teeth give the
figure: 1,633 loops in seven turns, so that it comes home to where it began and to nowhere else on the way. A groove
has two flanks and flashes where it runs across the light. A soft roller takes the figure up and another is rolled
against that, so that what is laid down in the plate is the other way about: the ground sunk, the line standing. (One
roller is seen to do the work of the two.) Letters are cut by hand, backwards; ink is dabbed over all and a rag takes
it off everything that is not sunk. The press drives the paper down into the plate, which leaves its edge in the sheet
and the figure in the back of it, and the ink stands up from the front, darkest where the cut was deepest. That is the
only tone there is: ONE LINE is no more than where the line of the heart was driven deeper. The number is type,
pressed in by a numbering box whose wheels never sat true, so that it has the same faults wherever it is struck. Two
people sign. Held to a lamp the sheet shows the wire of its mould and the silk that fell in the pulp, and at last the
coupons are cut off along a wave, that one half may be tried by the other.

Under each coupon stand its loops or waves to so many turns of the plate and how long its line is, and in its corner the
wheels that turn it, `wheel/pinion`. The sheet is lettered from the drawing, so every figure on it follows a change.

EDIT THESE FIRST
  LOBES, LOOPS, TURNS: the oval. It closes once where LOOPS and TURNS have no factor in common.
  coupon_figures(): the settings of the coupons, a line to each.
  PINIONS, WHEELS: the wheels there are; a ratio that no three pairs of them give is refused.
  CUES: when each thing is cut, laid down, inked, printed, turned over, numbered, signed, held up and cut off.
  INK, PAPER in SURFACES: what the green lets through at its deepest, and the sheet.
"""

import math
from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from itertools import combinations, combinations_with_replacement
from math import pi, tau

import numpy as np

from sigil import Gradient, Graphics, Path, motion, shapes, sketch, text as typesetting, use_time
from sigil.compositor import shader
from sigil.elements import canvas

WIDTH, HEIGHT = 1920, 1280
INCH = 120                                # of the plate, in units

#: The oval: its lobes, and how often the line goes round upon itself in so many turns of the plate.
LOBES, LOOPS, TURNS = 48, 1633, 7

#: The wheels that the lathe is driven through, by their teeth: every count whose factors are small enough to be divided
#: out on a plate, and one of 71, which was cut for the oval and serves nothing else.
PINIONS = (12, 14, 15, 16, 18, 20, 22, 24)
WHEELS = (*(count for count in range(25, 121) if all(count % prime for prime in (29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113))), 71)

#: When each thing begins, and how long it takes.
CUES = {
    "border": (0.2, 5.6), "corners": (4.4, 1.4), "head": (0.2, 5.4), "ring": (4.6, 1.2), "heart": (2.6, 3.2),
    "taken": (6.3, 2.2), "lettered": (8.7, 2.5), "inked": (11.4, 1.7), "pressed": (13.3, 2.0), "turned": (15.5, 1.3),
    "numbered": (17.0, 1.9), "signed": (18.9, 2.7), "followed": (21.0, 4.6), "held": (27.2, 4.2), "parted": (32.0, 1.6),
}
STILL, DURATION = 24.6, 37

# ------------------------------------------------------------------ the lathe


class Chuck:
    """What holds the plate: a round one, or an oval one, whose ellipses lie at equal distances inside one another."""

    def __init__(self, across: float, down: float | None = None):
        self.down = down or across
        self.over = across - self.down
        self._angles = np.linspace(0, tau, 2049)
        x, y = self._ellipse(self._angles, self.down * 0.86)
        along = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
        self._turns = along / along[-1] * tau

    def _ellipse(self, angle, radius):
        return (self.over + radius) * np.sin(angle), -radius * np.cos(angle)

    def place(self, turn, radius):
        """Where the point stands when the plate has gone so far round, so far from the middle."""
        return np.stack(self._ellipse(np.interp(np.mod(turn, tau), self._turns, self._angles), radius), axis=-1)


@cache
def three_wheels() -> dict[int, tuple[int, ...]]:
    return {math.prod(three): three for three in combinations(sorted(WHEELS, reverse=True), 3)}


@cache
def train(ratio: Fraction) -> tuple[tuple[int, int], ...]:
    """Three wheels and the pinions they drive, `(wheel, pinion)` each, that turn one arbor so many times to the other's one."""
    for pinions in combinations_with_replacement(PINIONS, 3):
        product = ratio * math.prod(pinions)
        if product.denominator == 1 and int(product) in three_wheels():
            return tuple(zip(three_wheels()[int(product)], sorted(pinions, reverse=True)))
    raise ValueError(f"no three of the lathe's wheels give {ratio}: its numerator needs a wheel that is not in WHEELS")


def length_of(line) -> float:
    return float(np.hypot(*np.diff(line, axis=0).T).sum())


def coil(chuck, course, tube, loops, turns=1, points=18):
    """A line that goes round a small circle while the middle of that follows a course, so many turns of the plate.
    `shapes.trochoid` is this with a round chuck and a course that does not swing."""
    turn = np.linspace(0, tau * turns, loops * points + 1)
    small = np.stack([np.sin(loops / turns * turn), -np.cos(loops / turns * turn)], -1)
    tube = tube(turn)[:, None] if callable(tube) else tube
    return chuck.place(turn, course(turn)) + tube * small, Fraction(loops, turns)


def band(chuck, low, high, swings, turns, lobes=1, bunch=0.0, points=14):
    """A line that swings between two edges, so often in so many turns of the plate."""
    turn = np.linspace(0, tau * turns, swings * points + 1)
    low, high = (edge(turn) if callable(edge) else edge for edge in (low, high))
    swing = np.cos(swings / turns * turn + bunch * np.sin(lobes * turn))
    return chuck.place(turn, low + (high - low) * (1 + swing) / 2), Fraction(swings, turns)


def feed(chuck, outer, inner, turns, waves, swing, bumps=np.cos, points=12):
    """A line that is fed in to the middle, wave upon wave, as the rose engine cuts: what each turn is out of step by
    with the one before it is the pattern."""
    waves = Fraction(waves)
    turn = np.linspace(0, tau * turns, int(turns * waves * points) + 1)
    radius = np.linspace(outer, inner, len(turn))
    return chuck.place(turn, radius + swing * (radius / outer) * bumps(float(waves) * turn)), waves


def wave(middle, swing, lobes):
    return lambda turn: middle + swing * np.cos(lobes * turn)


@dataclass
class Case:
    """The solid that a figure is cut out of, scalloped to its lobes, and the hairline that follows it."""

    chuck: Chuck
    lobes: int
    radius: float
    scallop: float
    gap: float = 5

    def shape(self, more: float) -> Path:
        turns = np.linspace(0, tau, 361)[:-1]
        shape = Path.polygon(self.chuck.place(turns, np.full(360, self.radius + more)))
        if self.scallop:
            for x, y in self.chuck.place(np.arange(self.lobes) * tau / self.lobes, np.full(self.lobes, self.radius)):
                shape.extend(Path.circle(x, y, self.scallop + more))
        return shape


# Every drawing below is of depth: red is how deep the plate is cut, from nothing to 1. Ink stands on the paper as high
# as the cut it came out of was deep, so the depth is the tone too.


def deep(depth: float):
    return (depth, 0, 0)


HAIRLINE, SOLID = 0.42, 0.86


def cut(pen: Graphics, lines, depth: float, weight: float):
    pen.no_fill()
    if depth is not None:
        pen.stroke(deep(depth))
    pen.stroke_width(weight)
    pen.stroke_linejoin("round")
    for line in lines:
        pen.path(Path.polygon(line, closed=False))


#: The cutting is one drawing whose green is when each length of line was cut, in so many steps of its whole time.
STEPS, CUTTING = 200, 6.1


@dataclass
class Work:
    """A line in the lathe: where its die lies, when the point is let down on it and lifted, and how wide it cuts."""

    line: np.ndarray
    begins: float
    takes: float
    place: tuple = (0, 0)
    scale: float = 1
    weight: float = 0.6
    half: np.ndarray | None = None
    tool: float = 0
    easing: str = "linear"

    def reached(self, step: int) -> int:
        going = motion.tween(step / STEPS * CUTTING, 0, 1, self.takes, delay=self.begins, easing=self.easing)
        return int(going * (len(self.line) - 1))

    def dated(self, pen: Graphics):
        """The line in the lengths that were cut at each step, the first on top, so that where it crosses itself a place
        has the time at which it was first cut."""
        with pen.state():
            pen.translate(*self.place)
            pen.scale(self.scale)
            pen.stroke_width(self.weight)
            pen.stroke_linejoin("round")
            for step in reversed(range(STEPS)):
                start, end = self.reached(step), self.reached(step + 1)
                if end <= start:
                    continue
                pen.no_fill()
                pen.no_stroke()
                (pen.stroke if self.half is None else pen.fill)(cut_at(step))
                part = slice(start, end + 1)
                pen.path(Path.polygon(self.line[part], closed=False) if self.half is None else swelling(self.line[part], self.half[part]))


def cut_at(step):
    return (0.85, 0.85 * (step + 0.5) / STEPS, 0)


class Figure:
    """One piece of lathe work: its lines in the order they were cut, the ratio of the first, and its case."""

    def __init__(self, case: Case, weight: float, *cuts):
        self.case, self.weight = case, weight
        self.lines, self.ratios = zip(*cuts)
        self.length = sum(map(length_of, self.lines))

    def solid(self, pen: Graphics):
        pen.no_stroke()
        for more, depth in ((self.case.gap + 0.9, HAIRLINE), (self.case.gap, 0), (0, SOLID)):
            pen.fill(deep(depth))
            pen.path(self.case.shape(more))

    def struck(self, pen: Graphics):
        """The figure once it has been through the rollers: the ground is sunk, and the line is left standing."""
        self.solid(pen)
        cut(pen, self.lines, 0, self.weight)


# ------------------------------------------------------------------ the figures

OVAL = Chuck(505, 246)
ROUND = Chuck(60)


def head() -> Figure:
    return Figure(Case(OVAL, LOBES, 221, 24, gap=7), 0.85,
                  coil(OVAL, wave(202, 23, LOBES), 17, LOOPS, TURNS),
                  band(OVAL, wave(136, 3, 24), wave(166, 5, 24), 24 * 25 + 1, 5, 24, bunch=1.0))


def corner_figure() -> Figure:
    chuck = Chuck(50)
    return Figure(Case(chuck, 16, 41, 9.4, gap=4), 0.6, coil(chuck, wave(37, 6.6, 16), 5, 16 * 9 + 1),
                  band(chuck, 21, wave(26, 2, 16), 16 * 12 + 1, 2, 16))


def coupon_figures() -> list[Figure]:
    """Eighteen figures, no two set up alike."""
    c, b, f, w = (lambda *a, **k: coil(ROUND, *a, **k)), (lambda *a, **k: band(ROUND, *a, **k)), (lambda *a, **k: feed(ROUND, *a, **k)), wave
    case = lambda lobes, radius, scallop=0: Case(ROUND, lobes, radius, scallop, gap=3.6)
    half, bump = Fraction(1, 2), lambda phase: 1.6 * np.abs(np.sin(phase / 2)) - 1
    sets = [
        (case(12, 47, 13.5), c(w(38, 15, 12), 7, 12 * 24, 5), f(17, 4, 9, 12, 1.2)),
        (case(72, 59), f(57, 5, 34, 38 + half, 2.0)),                                                    # barleycorn
        (case(8, 41, 18), c(w(37, 14, 8), 9, 8 * 24, 5), b(4, 13, 8 * 5, 1)),
        (case(48, 59), f(57, 6, 30, 24 + Fraction(1, 12), 1.9, bump)),                                   # flinque
        (case(18, 50, 9.6), c(w(44, 9, 18), 5.4, 18 * 15, 7), f(31, 5, 13, 18 + half, 1.6)),
        (case(6, 33, 27), c(w(33, 11, 6), 15, 6 * 18, 5)),
        (case(48, 59), f(57, 5, 36, 12 + Fraction(1, 10), 3.2)),
        (case(16, 49, 10.5), b(34, w(54, 4, 16), 16 * 11, 3, 16), c(w(21, 6, 8), 6.5, 8 * 14, 3)),
        (case(9, 41, 18.5), c(w(38, 8, 9), 12, 9 * 15, 4), c(w(13, 3, 9), 5, 9 * 5)),
        (case(48, 59), f(57, 5, 28, 60 + half, 1.5, bump)),
        (case(14, 48, 12), c(w(35, 17, 14), 6.4, 14 * 22, 5)),
        (case(48, 59), f(57, 4, 32, 18 + Fraction(1, 3), 2.4)),
        (case(7, 37, 23), c(w(36, 10, 7), 13, 7 * 17, 4), c(w(9, 0, 7), 6, 7 * 5)),
        (case(24, 53, 7.4), b(w(31, 3, 12), w(56, 2, 24), 24 * 11, 5, 24, bunch=0.9), f(24, 5, 11, 24 + half, 1.4)),
        (case(48, 59), f(57, 5, 34, 8 + Fraction(1, 20), 4.4, bump)),
        (case(5, 31, 29), c(w(31, 11, 5), 16, 5 * 18, 4)),
        (case(48, 59), f(57, 5, 32, 30 + Fraction(1, 4), 2.2)),
        (case(36, 55, 5.2), b(w(44, 2, 36), w(57, 2, 36), 36 * 6, 5, 36), c(w(28, 9, 9), 6.5, 9 * 17, 5), f(14, 4, 7, 9 + half, 1)),
    ]
    return [Figure(case, 0.56, *cuts) for case, *cuts in sets]


# ------------------------------------------------------------------ the letters

# A graver cuts a letter as strokes of one width, in an order, and a face that is installed has only its outside: so each
# letter is written here as its strokes, `(how wide it is, the strokes)` with the capitals 100 high.

STROKES = {
    "A": (84, "M2 100L42 0L82 100M17 64H67"), "B": (72, "M8 0V100M8 0H42A24 24 0 0 1 42 48H8M42 48A26 26 0 0 1 42 100H8"),
    "C": (88, "M82 22A43 50 0 1 0 82 78"), "D": (90, "M8 0V100M8 0H36A46 50 0 0 1 36 100H8"),
    "E": (68, "M8 0V100M8 0H64M8 48H54M8 100H64"), "F": (64, "M8 0V100M8 0H62M8 48H52"),
    "G": (94, "M82 22A43 50 0 1 0 84 76V54H54"), "H": (84, "M8 0V100M76 0V100M8 48H76"), "I": (16, "M8 0V100"),
    "J": (54, "M46 0V72A21 28 0 0 1 4 72"), "K": (78, "M8 0V100M72 0L8 62M32 40L76 100"), "L": (62, "M8 0V100H60"),
    "M": (100, "M8 100V0L50 72L92 0V100"), "N": (84, "M8 100V0L76 100V0"), "O": (98, "M6 50A43 50 0 1 1 92 50A43 50 0 1 1 6 50"),
    "P": (70, "M8 0V100M8 0H40A27 27 0 0 1 40 54H8"), "Q": (98, "M6 50A43 50 0 1 1 92 50A43 50 0 1 1 6 50M58 76L88 106"),
    "R": (76, "M8 0V100M8 0H42A26 26 0 0 1 42 52H8M44 52L74 100"),
    "S": (74, "M66 20C62 6 50 0 37 0C20 0 9 9 9 25C9 42 23 45 38 49C56 53 68 58 68 75C68 91 54 100 37 100C20 100 9 92 5 77"),
    "T": (76, "M4 0H72M38 0V100"), "U": (84, "M8 0V64A34 36 0 0 0 76 64V0"), "V": (82, "M2 0L41 100L80 0"),
    "W": (118, "M2 0L31 100L59 6L87 100L116 0"), "X": (80, "M4 0L76 100M76 0L4 100"), "Y": (80, "M2 0L40 50L78 0M40 50V100"),
    "Z": (74, "M6 0H68L4 100H70"), "0": (78, "M6 50A33 50 0 1 1 72 50A33 50 0 1 1 6 50"), "1": (42, "M8 20L28 0V100"),
    "2": (70, "M7 26A28 26 0 1 1 57 44L5 100H66"), "3": (70, "M8 0H62L32 38A31 31 0 1 1 5 80"), "4": (76, "M56 100V0L4 70H74"),
    "5": (70, "M60 0H16L11 44A31 31 0 1 1 6 82"), "6": (74, "M58 2C28 20 7 44 7 69A30 31 0 1 0 67 69A30 31 0 0 0 9 60"),
    "7": (68, "M4 0H64L24 100"), "8": (72, "M36 46A23 23 0 1 1 36.1 46A29 27 0 1 1 35.9 46"),
    "9": (74, "M16 98C46 80 67 56 67 31A30 31 0 1 0 7 31A30 31 0 0 0 65 40"), " ": (46, ""), ".": (22, "M10 87V100"),
    ",": (22, "M12 87L6 113"), ";": (22, "M10 34V47M11 87L6 112"), "-": (50, "M6 54H44"), "/": (54, "M4 108L50 -8"),
    ":": (22, "M10 34V47M10 87V100"), "\u00d7": (64, "M12 30L52 74M52 30L12 74"), "=": (70, "M8 40H62M8 66H62"),
    "&": (90, "M84 100L26 28C16 14 24 0 38 0C54 0 60 16 48 28L20 52C-2 74 12 100 36 100C60 100 72 80 78 52"),
}


@cache
def strokes_of(letter: str) -> list[np.ndarray]:
    return [np.array(part.points(0.4)) for part in Path.from_svg(STROKES[letter][1]).subpaths()] if STROKES[letter][1] else []


def measured(words: str, high: float, spacing: float) -> float:
    return sum(STROKES[letter][0] * high / 100 + spacing for letter in words) - spacing


def broken(words: str, wide: float, high: float, spacing: float) -> list[str]:
    """Words in lines no wider than this."""
    lines = [""]
    for word in words.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and measured(longer, high, spacing) > wide:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


class Graver:
    """What is cut by hand, stroke by stroke: the green of each is its place in the order they are cut in."""

    def __init__(self):
        self.strokes = []

    def cut(self, words: str, x: float, y: float, high: float, *, weight=None, spacing=None, anchor=0.0, along=None):
        """Words that stand on `y`, `anchor` of their length to the left of `x`; or on a curve, from the middle of it."""
        spacing = high * 0.17 if spacing is None else spacing
        weight = weight or 0.42 + high * 0.09
        at = -anchor * measured(words, high, spacing)
        for letter in words:
            wide = STROKES[letter][0] * high / 100
            for stroke in strokes_of(letter):
                points = stroke * high / 100 - (0, high)
                if along:
                    place, heading = along(at + wide / 2)
                    points = (points - (wide / 2, 0)) @ np.array([[math.cos(heading), math.sin(heading)], [-math.sin(heading), math.cos(heading)]]) + place
                else:
                    points = points + (x + at, y)
                self.strokes.append((points, weight))
            at += wide + spacing
        return at

    def line(self, points: np.ndarray, weight: float):
        self.strokes.append((points, weight))

    def lines(self, runs, weight: float):
        """Lines that are cut one after another at one setting, a few dozen of them to a step of the order."""
        for first in range(0, len(runs), 40):
            self.strokes.append((np.array(runs[first:first + 40]), weight))

    def lifted(self, *outlines):
        """What lies under a thing that stands before it is not cut, but for what is seen through its openings."""
        self.strokes.append((outlines, 0))

    def drawn(self, pen: Graphics):
        pen.stroke_linejoin("miter")
        pen.stroke_linecap("butt")
        for index, (points, weight) in enumerate(self.strokes):
            pen.no_fill()
            depth = 0.8 if weight > 0.5 else 0.62
            pen.stroke((depth, depth * (index + 1) / len(self.strokes), 0))
            pen.stroke_width(weight)
            if not weight:
                pen.no_stroke()
                pen.fill((0, 0, 0))
                pen.fill_rule("evenodd")
                pen.path(Path.polygons(points))
            else:
                pen.path(Path.polygons(points, closed=False) if points.ndim == 3 else Path.polygon(points, closed=False))


def within(points: np.ndarray, words: str, middle, high: float, wide: float, heavy: float, spacing: float) -> np.ndarray:
    """How far each point lies outside the heavy letters of a line of words, below 0 inside: their ends are cut square."""
    tall = (high - heavy) / 100
    across = (wide - len(words) * heavy - (len(words) - 1) * spacing) / sum(STROKES[letter][0] - 8 for letter in words)
    x, far = middle[0] - wide / 2 + heavy / 2, np.full(len(points), 1e3)
    for letter in words:
        for stroke in strokes_of(letter):
            corners = (stroke - (4, 0)) * (across, tall) + (x, middle[1] - (high - heavy) / 2)
            for (x0, y0), (x1, y1) in zip(corners, corners[1:]):
                long = math.hypot(x1 - x0, y1 - y0)
                way = np.array([x1 - x0, y1 - y0]) / long
                off = points - (x0, y0)
                on, aside = off @ way, np.abs(off @ np.array([-way[1], way[0]]))
                far = np.minimum(far, np.maximum(aside, np.maximum(-on, on - long)) - heavy / 2)
        x += (STROKES[letter][0] - 8) * across + spacing + heavy
    return np.maximum(far, np.abs(points[:, 1] - middle[1]) - high / 2)


# ------------------------------------------------------------------ the wheels, drawn as they stand in the lathe


def ruled(kept, bounds, pitch: float, slant: float) -> list[np.ndarray]:
    """What the ruling machine cuts: lines side by side at one slant, let down only where a place is `kept`.
    `brush.hatch` cuts lines to a path; here the rim, the arms and the dark side of them are easier told of a place."""
    left, top, right, foot = bounds
    way, across = np.array([math.cos(slant), math.sin(slant)]), np.array([-math.sin(slant), math.cos(slant)])
    middle, reach = np.array([left + right, top + foot]) / 2, math.hypot(right - left, foot - top) / 2
    along = np.arange(-reach, reach, 0.4)
    lines = []
    for step in np.arange(-reach, reach, pitch):
        points = middle + across * step + along[:, None] * way
        on = np.r_[False, kept(points), False]
        starts, ends = np.flatnonzero(on[1:] & ~on[:-1]), np.flatnonzero(on[:-1] & ~on[1:]) - 1
        lines += [points[[start, end]] for start, end in zip(starts, ends) if end > start]
    return lines


def circle(x: float, y: float, radius: float, start=0.0, end=tau) -> np.ndarray:
    turn = np.linspace(start, end, max(12, int(abs(end - start) * (radius + 4) * 1.2)))
    return np.stack([x + radius * np.cos(turn), y + radius * np.sin(turn)], -1)


def wheel(graver: Graver, x: float, y: float, teeth: int, module: float, turn: float, arms: int):
    """A wheel with every one of its teeth, seen from above, its rim and arms in the ruling machine's shade."""
    pitch, tip, root = teeth * module / 2, (teeth / 2 + 0.9) * module, (teeth / 2 - 1.05) * module
    turns = turn + (np.arange(teeth)[:, None] + (-0.27, -0.13, 0.13, 0.27)) * tau / teeth
    radii = np.broadcast_to((root, tip, tip, root), turns.shape)
    outline = np.stack([x + radii * np.cos(turns), y + radii * np.sin(turns)], -1).reshape(-1, 2)
    if not arms:
        graver.lifted(outline)
        graver.line(np.r_[outline, outline[:1]], 0.8)
        graver.line(circle(x, y, root * 0.42), 0.7)
        graver.lines(ruled(lambda p: (np.hypot(*(p - (x, y)).T) < root * 0.84) & (np.hypot(*(p - (x, y)).T) > root * 0.42),
                           (x - root, y - root, x + root, y + root), 1.5, 0.6), 0.5)
        return
    rim, hub = root - 3.4 * module, pitch * 0.11
    openings = []
    for arm in range(arms):
        begins, ends = turn + arm * tau / arms, turn + (arm + 1) * tau / arms
        near, away = 2.6 * module / hub, 1.9 * module / rim
        openings.append(np.r_[circle(x, y, rim, begins + away, ends - away), circle(x, y, hub + 2.4 * module, ends - near * 0.62, begins + near * 0.62)])
    graver.lifted(outline, *openings)
    for edge, weight in (outline, 0.8), *((opening, 0.7) for opening in openings):
        graver.line(np.r_[edge, edge[:1]], weight)
    graver.line(circle(x, y, root - 1.0 * module), 0.45)
    for radius, weight in (hub, 0.7), (2.4, 1.6):
        graver.line(circle(x, y, radius), weight)

    def shaded(p):
        off = p - (x, y)
        far, heading = np.hypot(*off.T), np.arctan2(off[:, 1], off[:, 0]) - turn
        side = np.abs((heading + pi / arms) % (tau / arms) - pi / arms) * far
        rimmed = (far > rim + 0.6) & (far < root - 1.0 * module - 0.5)
        return rimmed | ((side < 1.7 * module) & (far > hub + 1) & (far <= rim + 0.6))
    bounds = (x - root, y - root, x + root, y + root)
    graver.lines(ruled(shaded, bounds, 1.9, 0.6), 0.45)
    # and ruled again, across, on the side that is turned from the light
    graver.lines(ruled(lambda p: shaded(p) & ((p - (x, y)) @ (0.6, 0.8) > 0.25 * pitch), bounds, 1.9, 0.6 + pi / 2), 0.45)


def wheels_in_mesh(graver: Graver, x: float, y: float, pairs, module: float, ways, notes):
    """The train from the plate's arbor to the point's, each wheel turned until its teeth stand in those of its pinion."""
    turn, placed = 0.0, []
    for (teeth, leaves), way in zip(pairs, ways):
        apart = (teeth + leaves) * module / 2
        there = (x + apart * math.cos(way), y + apart * math.sin(way))
        fits = way + pi + pi / leaves - (turn - way) * teeth / leaves
        placed.append(((x, y, teeth, turn, 5 if teeth < 90 else 6), (*there, leaves, fits)))
        (x, y), turn = there, fits
    for (x0, y0, teeth, turned, arms), (x1, y1, leaves, fits) in placed:
        wheel(graver, x0, y0, teeth, module, turned, arms)
        wheel(graver, x1, y1, leaves, module, fits, 0)
    for (x, y, teeth, *_), way in zip((at for pair in placed for at in pair), notes):
        if way is not None:
            out = np.array([math.cos(way), math.sin(way)])
            edge = np.array([x, y]) + out * (teeth / 2 + 2.5) * module
            graver.line(np.array([edge, edge + out * 13]), 0.6)
            graver.cut(f"{teeth}", *(edge + out * 22 + (0, 4)), 8.5, anchor=0.5)


# ------------------------------------------------------------------ the sheet

SHEET = (14, 12, WIDTH - 14, HEIGHT - 12)             # its edges
PLATE = (52, 46, WIDTH - 52, HEIGHT - 46)             # and those of the plate, which it was pressed into
ACROSS, DOWN, PARTED = 24, 15, 18                     # how many there are along the sheet, down it, and to where the coupons begin
LEFT, RIGHT, UPPER, LOWER = 116, 1804, 104, 1176      # the middles of the two bands, and where they end
STRIP = LEFT + (RIGHT - LEFT) * PARTED / ACROSS       # the band the coupons are cut off through
EDGE = 27                                             # how far the solid goes to either side
BANDS = [((LEFT, UPPER), (RIGHT, UPPER), ACROSS), ((LEFT, LOWER), (RIGHT, LOWER), ACROSS), ((STRIP, UPPER), (STRIP, LOWER), DOWN)]
KNOTS = [(x, y) for y in (UPPER, LOWER) for x in (LEFT, STRIP, RIGHT)]
MARGINS = 88, STRIP - 52
HEAD = sum(MARGINS) / 2, 434
COLUMNS, ROWS = 3, 6
SLIP = (STRIP + 45, UPPER + 43, WIDTH - 82 - STRIP - 45, LOWER - UPPER - 86)
CELL = SLIP[2] / COLUMNS, SLIP[3] / ROWS
SMALLER, KNOT = 0.92, 0.84                            # the figures of the coupons and of the knots, to the size they are drawn at


class Band:
    """One run of the border: two strands, each a coil that swings from side to side and crosses the other between every
    two eyes, with a die laid in each eye and at each crossing, and pearls along both sides. The lines stand white where they cross, as they do off a roller, so nothing
    passes over or under and `paths.weave` has no part in it."""

    def __init__(self, start, end, eyes: int):
        self.start, self.end, self.eyes = np.array(start, float), np.array(end, float), eyes
        self.along = (self.end - self.start) / eyes
        self.outward = np.array([self.along[1], -self.along[0]]) / np.hypot(*self.along)
        self.heading = math.atan2(self.along[1], self.along[0])
        eye = np.linspace(0, eyes, eyes * 25 * 16 + 1)
        small = 7.2 * np.stack([np.sin(tau * 25 * eye), -np.cos(tau * 25 * eye)], -1)
        self.strands = [self.at(eye, way * 16.4 * np.cos(pi * eye)) + small for way in (1, -1)]
        self.middles = self.at(np.arange(eyes + 1.0))
        self.crossings = [self.at(np.arange(eyes) + 0.5, side * 20.5) for side in (1, -1)]
        self.pearls = [self.at(np.arange(eyes * 5 + 1) / 5, side * EDGE) for side in (1, -1)]

    def at(self, eye, aside=0.0):
        return self.start + np.multiply.outer(eye, self.along) + np.multiply.outer(np.broadcast_to(aside, np.shape(eye)), self.outward)

    def laid(self, pen: Graphics, tint=None):
        """Its dies: a flower in every eye, two at every crossing, and the pearls."""
        for lines, weight, places, scale in ((EYE_LINES, 0.6, self.middles, 1), *((EYE_LINES, 0.8, places, 0.56) for places in self.crossings),
                                             *((PEARL_LINES, 0.6, places, 1) for places in self.pearls)):
            far = (places - self.start) @ self.along / (self.along @ self.along) / self.eyes
            mark = Graphics(40, 40)
            mark.stroke("white" if tint else "black")
            cut(mark, lines, None, weight)
            pen.instances(mark, places, rotate=self.heading, scale=scale, tint=tint(far) if tint else None)

    def struck(self, pen: Graphics):
        for more, depth in ((4.6, HAIRLINE), (3.9, 0), (0, SOLID)):
            pen.no_fill()
            pen.stroke(deep(depth))
            pen.stroke_width(2 * (EDGE + more))
            pen.line(*self.start, *self.end)
            pen.no_stroke()
            pen.fill(deep(depth))
            for places in self.pearls:
                pen.instances(Path.circle(0, 0, 7.2 + more), places)
        for strand in self.strands:
            cut(pen, [strand], 0, 0.6)
        self.laid(pen)


EYE_LINES = [coil(Chuck(12), wave(6.2, 2.4, 6), 2.7, 6 * 3 + 1)[0], coil(Chuck(12), wave(1.2, 0, 1), 1.2, 4)[0]]
PEARL_LINES = [coil(Chuck(8), wave(3.0, 0, 1), 2.1, 9, points=14)[0]]


def swelling(line: np.ndarray, half: np.ndarray) -> Path:
    """A line as wide at each step as the point was deep there. `brush.ribbon` rounds every corner of one, and is slow at
    a line of so many steps."""
    aside = np.gradient(line, axis=0)[:, ::-1] * (-1, 1)
    aside *= (half / np.maximum(np.hypot(*aside.T), 1e-6))[:, None]
    left, right = line + aside, line - aside
    return Path.polygons(np.stack([left[:-1], left[1:], right[1:], right[:-1]], 1))


def heart_line():
    """The line of the heart, fed in from the band to the middle, and how deep it runs: the letters are where it is
    driven deeper, and are nothing else."""
    each = 24 * 90
    line, _ = feed(OVAL, 127, -0.6, 33.5, 24, 3.0, points=90)
    # how far it is, straight across, to where the line comes by again
    aside = np.gradient(line, axis=0)[:, ::-1] * (-1, 1)
    aside /= np.hypot(*aside.T)[:, None]
    after = np.abs(np.sum((line[each:] - line[:-each]) * aside[:-each], 1))
    room = np.clip(np.r_[after, np.full(each, after[-each:].mean())], 1.4, 3.8)
    inside = np.clip(0.5 - within(line, "ONE LINE", (0, 0), 122, 660, 25, 9), 0, 1)
    return line, 0.32 + (room * 0.40 - 0.32) * inside


SURFACES = """
const SIZE = vec2<f32>(1920.0, 1280.0);
const INK = vec3<f32>(0.052, 0.160, 0.130);          // what a full depth of the green lets through of the light
fn chance(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(chance(i), chance(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(chance(i + vec2<f32>(0.0, 1.0)), chance(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
// How far outside a rectangle with rounded corners a place is, below 0 within it.
fn outside(p: vec2<f32>, edges: vec4<f32>, radius: f32) -> f32 {
    let q = abs(p - (edges.xy + edges.zw) / 2.0) - (edges.zw - edges.xy) / 2.0 + radius;
    return length(max(q, vec2<f32>(0.0))) + min(max(q.x, q.y), 0.0) - radius;
}
fn die(q: vec2<f32>) -> f32 {
    let d = sample(input0, q / SIZE);
    // A place that a line only brushes has too little of either to tell its time by, and waits for more.
    if params.step >= 1.0 { return d.r; }
    return d.r * step(d.g + 0.012, d.r * params.step);
}
// How deep the plate is cut at a place of the sheet: by the lathe alone, or once the rollers have been over it.
fn plate(q: vec2<f32>, taken: bool) -> f32 {
    if !taken { return die(q); }
    let d = sample(input1, q / SIZE);
    return d.r * step(d.g, d.r * params.lettered + 0.002);
}
fn slope(q: vec2<f32>, taken: bool) -> vec2<f32> {
    let e = 0.6;
    return vec2<f32>(plate(q + vec2<f32>(e, 0.0), taken) - plate(q - vec2<f32>(e, 0.0), taken),
                     plate(q + vec2<f32>(0.0, e), taken) - plate(q - vec2<f32>(0.0, e), taken));
}
fn lamp() -> vec2<f32> { return vec2<f32>(cos(params.lamp), sin(params.lamp)); }

// The rag goes over the plate slantwise, so what it leaves is drawn out that way.
fn wiping(p: vec2<f32>) -> f32 {
    let along = dot(p, vec2<f32>(0.94, 0.34));
    let across = dot(p, vec2<f32>(-0.34, 0.94));
    return noise(vec2<f32>(along * 0.006, across * 0.22)) * 0.6 + noise(vec2<f32>(along * 0.02, across * 0.9)) * 0.4;
}
fn metal(p: vec2<f32>, q: vec2<f32>, taken: bool) -> vec3<f32> {
    let depth = plate(q, taken);
    let g = slope(q, taken) * vec2<f32>(-1.0, 1.0);
    let steep = length(g);
    // Steel is as bright as what it faces: the lamp's long window, drawn out over a face that was ground one way.
    let grain = noise(vec2<f32>(p.x * 0.012, p.y * 1.9)) * 0.6 + noise(vec2<f32>(p.x * 0.05, p.y * 0.7)) * 0.4;
    let over = dot(p - SIZE * 0.5, lamp()) / 760.0 + 0.35 + (grain - 0.5) * 0.10;
    let window = exp(-over * over * 2.2);
    var face = mix(vec3<f32>(0.33, 0.355, 0.365), vec3<f32>(0.80, 0.825, 0.83), window) * (0.95 + 0.1 * grain);
    // A groove has two flanks, and one of them flashes where it runs across the light.
    let flash = pow(abs(dot(g, lamp())) / max(steep, 0.001), 5.0) * smoothstep(0.05, 0.5, steep);
    var color = face * (1.0 - 0.62 * depth) + vec3<f32>(0.97, 0.98, 0.96) * flash * (0.30 + 0.45 * window);
    if taken {
        // What was sunk has a tooth to hold the ink, and gives no light back.
        let tooth = 0.5 + 0.5 * sin((q.x + q.y) * 2.6) * sin((q.x - q.y) * 2.6);
        color = mix(face, vec3<f32>(0.17, 0.185, 0.19) * (0.7 + 0.5 * tooth), smoothstep(0.05, 0.7, depth)) + vec3<f32>(0.95) * flash * (0.12 + 0.3 * window);
    }
    // The ink is dabbed over everything and wiped off all that is not cut.
    let way = (p.x + p.y * 0.4) / (SIZE.x + SIZE.y * 0.4);
    let coat = smoothstep(0.0, 0.05, params.inked * 2.3 - way - 0.08 + 0.05 * wiping(p));
    let rag = smoothstep(0.0, 0.10, params.inked * 2.3 - 1.2 - way + 0.09 * wiping(p));
    let film = coat * mix(0.75 + 0.35 * wiping(p.yx), max(depth * 1.05, 0.05 * wiping(p)), rag);
    color = mix(color, INK * (0.75 + 0.7 * window), clamp(film * 1.25, 0.0, 1.0)) + vec3<f32>(0.10, 0.13, 0.12) * coat * (1.0 - rag) * window * wiping(p.yx);
    // The edge of the plate is filed to a slope, and past it is the bed of the press.
    let edge = outside(p, params.plate, 9.0);
    color *= 1.0 + 0.5 * smoothstep(-5.0, -3.0, edge) * dot(normalize(p - SIZE * 0.5), lamp());
    let bed = vec3<f32>(0.105, 0.115, 0.115) * (0.8 + 0.4 * noise(p * 0.7)) * (1.0 - 0.6 * exp(-max(edge, 0.0) / 7.0));
    return mix(color, bed, smoothstep(-0.6, 0.6, edge));
}

// The paper: calendered smooth where the plate was, and left as it was made outside. `side` is 1 on the printed face.
const PAPER = vec3<f32>(0.950, 0.943, 0.908);
fn felt(q: vec2<f32>) -> f32 { return noise(q * 0.55) * 0.5 + noise(q * 1.3 + 7.0) * 0.5; }
fn paper(q: vec2<f32>, side: f32) -> vec3<f32> {
    let light = lamp() * vec2<f32>(side, 1.0);
    let edge = outside(q, params.plate, 9.0);
    let pressed = smoothstep(1.0, -3.0, edge);
    let made = sample(input2, q / SIZE);
    let depth = plate(q, true);
    let g = slope(q, true);
    var color = PAPER * (1.015 - 0.075 * smoothstep(-0.9, 1.0, -dot(q - SIZE * 0.5, light) / 1100.0));
    // The mark of the plate: the sheet was driven down over its filed edge.
    let away = normalize(vec2<f32>(max(abs(q.x - SIZE.x * 0.5) - 900.0, 0.0), max(abs(q.y - SIZE.y * 0.5) - 586.0, 0.0)) + 0.0001) * sign(q - SIZE * 0.5);
    color *= 1.0 + side * 0.16 * exp(-pow(edge / 1.8, 2.0)) * dot(away, light);
    let rough = vec2<f32>(felt(q + vec2<f32>(0.9, 0.0)) - felt(q), felt(q + vec2<f32>(0.0, 0.9)) - felt(q));
    color *= 1.0 + dot(rough, light) * mix(0.10, 0.018, pressed);
    if side < 0.0 {
        // The back: where the plate was cut, the paper was driven into it, and has stayed there.
        color *= 1.0 + 0.24 * dot(g, light) * pressed;
        color *= mix(vec3<f32>(1.0), vec3<f32>(0.93, 0.955, 0.945), depth);
    } else {
        // A wide cut is scooped by the rag, and prints thinner in its middle than along its sides.
        var wide = 0.0;
        for (var i = 0; i < 6; i++) {
            let a = f32(i) * 1.0472;
            wide += plate(q + 4.0 * vec2<f32>(cos(a), sin(a)), true);
        }
        let tooth = 0.5 + 0.5 * sin((q.x + q.y) * 2.6) * sin((q.x - q.y) * 2.6);
        var ink = depth * (1.12 - 0.17 * smoothstep(0.45, 0.86, wide / 6.0) - 0.12 * tooth * smoothstep(0.5, 0.8, depth));
        ink += 0.009 * pressed * wiping(q);
        color *= pow(INK, vec3<f32>(ink * 1.1));
        // It stands up from the paper, so one side of a line is lit and the other in its own shade.
        color *= 1.0 - 0.24 * dot(g, light);
        color += vec3<f32>(0.75, 0.82, 0.78) * pow(max(-dot(g, light), 0.0), 2.0) * 0.26 * smoothstep(0.2, 0.7, depth);
    }
    // Where the wire of the mould stood the sheet is thinner, and lies a hair lower.
    color *= 1.0 - 0.018 * made.r;
    // Silk strewn on the pulp lies in the sheet, each fibre now at the face of it and now under.
    let silk = made.g * smoothstep(0.25, 0.75, noise(q * 0.07 + 3.0));
    color *= mix(vec3<f32>(1.0), mix(vec3<f32>(0.80, 0.16, 0.13), vec3<f32>(0.20, 0.36, 0.60), step(0.5, made.b)), silk * (1.0 - 0.7 * depth));
    return color;
}

// What came after the plate: the numbering box in red, and two pens.
fn over_print(q: vec2<f32>, under: vec3<f32>) -> vec3<f32> {
    let here = sample(input3, q / SIZE);
    if here.a < 0.004 { return under; }
    var about = vec2<f32>(0.0);
    var bite = vec2<f32>(0.0);
    for (var i = 0; i < 6; i++) {
        let way = vec2<f32>(cos(f32(i) * 1.0472), sin(f32(i) * 1.0472));
        let there = sample(input3, (q + way * 1.5) / SIZE).rg;
        about += there / 6.0;
        bite += way * there.r / 3.0;
    }
    var color = under;
    // Type is pressed into the sheet: its ink is squashed out to the edge of each figure and lies thin in the middle.
    let rim = smoothstep(0.95, 0.55, about.r);
    let type_ink = here.r * (0.66 + 0.55 * rim - 0.22 * smoothstep(0.45, 0.8, noise(q * 0.8)) * (1.0 - rim));
    color *= pow(vec3<f32>(0.66, 0.11, 0.075), vec3<f32>(type_ink * 1.15));
    color *= 1.0 + 0.30 * dot(bite, lamp());
    // A pen leaves thin ink in the paper and not on it, darkest where it was pressed and at the end, where it stood.
    color *= pow(vec3<f32>(0.10, 0.095, 0.13), vec3<f32>(here.g * (0.75 + 0.5 * here.b) * (0.94 + 0.12 * noise(q * 0.8))));
    return color;
}
// The sheet held up with a lamp behind it: light comes through where it is thin, and stops at ink and at silk.
fn held(q: vec2<f32>) -> vec3<f32> {
    let made = sample(input2, q / SIZE);
    let pulp = noise(q * 0.07) * 0.34 + noise(q * 0.16 + 5.0) * 0.36 + noise(q * 0.4 + 9.0) * 0.30;
    let wire = made.r;
    let lamp_there = exp(-pow(length((q - SIZE * vec2<f32>(0.45, 0.55)) / vec2<f32>(1500.0, 1150.0)), 2.0));
    var light = vec3<f32>(1.0, 0.965, 0.875) * (0.68 + 0.42 * lamp_there) * (0.84 + 0.13 * pulp + 0.16 * wire);
    light *= exp(-vec3<f32>(2.5, 1.75, 1.95) * plate(q, true)) * (1.0 - 0.55 * made.g);
    let over = sample(input3, q / SIZE);
    return light * exp(-1.6 * over.r * vec3<f32>(0.3, 1.2, 1.3)) * exp(-2.0 * over.g);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * SIZE;
    let back = vec2<f32>(SIZE.x - p.x, p.y);
    var color = vec3<f32>(0.0);
    if params.turned < 1.0 {
        // The first cylinder takes the figure up and lays it down again, the other way about; the second prints.
        let laid = params.turned <= 0.0 && params.pressed > -400.0 && p.x < params.pressed;
        let edge = outside(p, params.sheet, 2.0) + 1.6 * (noise(p * 0.12) - 0.5);
        if !laid || edge > -0.5 { color = metal(p, back, p.x < params.taken); }
        if laid { color = mix(paper(back, -1.0), color * (1.0 - 0.5 * exp(-max(edge, 0.0) / 5.0)), smoothstep(-0.5, 0.5, edge)); }
        let roll = p.x - params.taken;
        if abs(roll) < 78.0 {
            let away = roll / 78.0;
            let from_there = vec2<f32>(SIZE.x - (params.taken - 78.0 * (3.1416 + asin(away))), p.y);
            let stands = die(from_there);
            let round = sqrt(1.0 - away * away);
            let shine = exp(-pow((away + 0.38) / 0.15, 2.0)) + 0.35 * exp(-pow((away - 0.55) / 0.2, 2.0));
            color = vec3<f32>(0.30, 0.32, 0.33) * (0.25 + 0.75 * round) + vec3<f32>(0.62, 0.65, 0.65) * shine * (0.8 + 0.2 * noise(vec2<f32>(p.x * 0.05, p.y * 1.7)));
            color = mix(color * 0.8, vec3<f32>(0.90, 0.92, 0.90) * (0.25 + 0.75 * round), stands * 0.75);
        } else { color *= 1.0 - 0.62 * exp(-(abs(roll) - 78.0) / 26.0); }
        let press = p.x - params.pressed;
        if abs(press) < 128.0 {
            let away = press / 128.0;
            let round = sqrt(1.0 - away * away);
            let wool = noise(p * vec2<f32>(0.5, 0.9)) * 0.5 + noise(p * 1.7) * 0.5;
            color = vec3<f32>(0.70, 0.675, 0.61) * (0.22 + 0.80 * pow(max(round * 0.86 - away * 0.42, 0.0), 0.8)) * (0.86 + 0.28 * wool);
            color *= 1.0 - 0.10 * step(0.5, fract(p.y / 9.0 + 0.4 * noise(p * 0.02))) * wool;
        } else { color *= 1.0 - 0.5 * exp(-(abs(press) - 128.0) / 34.0); }
    }
    if params.turned > 0.0 {
        // The sheet is taken off the plate by an edge and turned over on its middle.
        let half_turn = params.turned * 3.14159265;
        let across = p.x - SIZE.x * 0.5;
        let facing = cos(half_turn) * 3000.0 + across * sin(half_turn);
        let along = across * 3000.0 / facing;
        let near = 3000.0 / (3000.0 - along * sin(half_turn));
        var q = vec2<f32>(SIZE.x * 0.5 - along, SIZE.y * 0.5 + (p.y - SIZE.y * 0.5) / near);
        // The coupons are cut off along a wave, through the middle of the strip, so that each half can be tried by the other.
        let knife = params.strip + 7.0 * sin((q.y - 104.0) * 0.0879) + 2.5 * sin((q.y - 104.0) * 0.031);
        let off = q.x - params.gap - knife;
        var parted = -9.0;
        if off > 0.0 && params.gap > 0.0 { q.x -= params.gap; }
        else if params.knife > 0.0 { parted = select(min(q.x - knife, 9.0), -9.0, q.y > params.knife); }
        if params.gap > 0.0 { parted = max(parted, -9.0); if off > 0.0 { parted = -off; } }
        if params.gap <= 0.0 && parted > -9.0 { parted = 0.75 - abs(q.x - knife); }
        let edge = max(outside(q, params.sheet, 2.0) + 1.6 * (noise(q * 0.12) - 0.5), parted);
        if params.turned < 1.0 { color *= 0.45; }
        else if edge > -0.5 { color = vec3<f32>(0.105, 0.115, 0.115) * (0.75 - 0.6 * exp(-max(edge, 0.0) / 4.0)); }
        if near > 0.0 && edge < 0.5 {
            let side = select(1.0, -1.0, facing > 0.0);
            var sheet = paper(q, side) * (1.0 - 0.42 * sin(half_turn) * select(0.25, 0.6, facing > 0.0));
            if side > 0.0 { sheet = mix(over_print(q, sheet), held(q), params.held); }
            color = mix(sheet, color, smoothstep(-0.5, 0.5, edge));
        }
    }
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


# ------------------------------------------------------------------ what is done to the sheet by hand

#: What the tool keeps the light from, on the plate a little below it.
SHADOW = [(0, 0), (40, 5), (150, 22), (230, 22), (230, 60), (150, 60), (150, 38), (40, 20)]


def graver_at(pen: Graphics, x: float, y: float, size: float):
    """The tool, seen from over it: a square bar of hard steel set on its corner in a fixed rest and ground off to a
    point, so that it shows two of its sides and the flat of the grinding."""
    with pen.state():
        pen.translate(x, y)
        pen.rotate(-0.92)
        pen.scale(size)
        pen.no_stroke()
        lit = Gradient.linear(20, 0, 150, 0, [("#f4f7f5", 0), ("#aab4b4", 0.45), ("#dfe5e3", 0.62), ("#7d8888", 1)])
        shade = Gradient.linear(20, 0, 150, 0, [("#4b5557", 0), ("#2f3638", 0.5), ("#5a6466", 0.7), ("#2a3032", 1)])
        for corners, steel in (([(0, 0), (30, -9), (150, -9), (150, 0)], lit), ([(0, 0), (30, 9), (150, 9), (150, 0)], shade),
                               ([(0, 0), (30, -9), (46, 0), (30, 9)], "#c9d1d0")):
            pen.fill(steel)
            pen.polygon(corners)
        # the rest that it is clamped in, and the screw
        pen.fill("#262c2e")
        pen.rect(136, -25, 74, 50, 3)
        pen.fill(Gradient.linear(0, -25, 0, 25, [("#8b9596", 0), ("#525c5e", 0.25), ("#3b4446", 1)]))
        pen.rect(138, -24, 71, 46, 2)
        pen.fill("#1d2224")
        pen.circle(173, 0, 13)
        pen.fill(Gradient.linear(162, -10, 184, 10, [("#c4cccb", 0), ("#5d686a", 1)]))
        pen.circle(173, -1, 11)
        pen.fill("#1d2224")
        pen.rect(162, -2.4, 22, 3)


ONES = ("", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
        "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")


def in_words(number: int) -> str:
    if number >= 1000:
        return f"{in_words(number // 1000)} thousand {in_words(number % 1000)}".strip()
    if number >= 100:
        rest = in_words(number % 100)
        return f"{ONES[number // 100]} hundred{' and ' + rest if rest else ''}"
    if number >= 20:
        return TENS[number // 10] + ("-" + ONES[number % 10] if number % 10 else "")
    return ONES[number]


def measure(length: float) -> str:
    inches = round(length / INCH)
    return f"{inches // 12:,} FT. {inches % 12} IN."


# The turner writes upright, stops between letters and leans on the pen; the transferrer has somewhere else to be.
TURNER = (
    [(-3, -29), (6, -35), (17, -33), (16, -20), (13, 0), (9, 14), (0, 19), (-7, 13), (1, 4), (13, -3), (23, -8)],
    [(28, -1.4), (28.6, -0.4)],
    [(35, 0), (38, -14), (42, -29), (44, -31), (47, -16), (51, -2), (57, -17), (63, -31), (65, -30), (66, -14), (69, -1), (74, -2), (78, -6)],
    [(89, -10), (84, -9), (82, -4), (85, 0), (90, -2), (92, -7), (89, -10), (93, -7), (98, -9)],
    [(100, -12), (105, -24), (107, -34), (103, -36), (101, -28), (100, -12), (100, 0), (103, -7), (108, -10), (110, -6), (110, -1), (114, 0), (118, -4)],
    [(121, -9), (122, -4), (122, 0), (124, -7), (128, -10), (132, -9)],
    [(40, 12), (80, 9), (134, 7), (142, 8)],
)
TRANSFERRER = (
    [(23, -29), (17, -36), (7, -33), (6, -24), (14, -19), (7, -17), (-3, -9), (0, 0), (12, 1), (25, -8)],
    [(31, -25), (36, -32), (40, -25), (42, -8), (45, 0), (51, -15), (59, -35), (68, -40), (73, -34), (66, -29)],
    [(71, -8), (65, -9), (61, -3), (65, 0), (71, -5), (73, -9), (72, -1), (76, -1), (81, -8), (81, -1), (86, -8), (90, -7), (90, -1), (95, -2),
     (101, -6), (101, -9), (97, -8), (97, -2), (103, 0), (124, -5), (158, -17), (171, -28), (163, -33), (136, -20), (84, 4), (30, 17), (2, 17),
     (8, 11), (60, 9), (120, 9), (168, 3)],
)


def signature(name, x: float, y: float, size: float, slant: float, light: float, heavy: float) -> list[np.ndarray]:
    """A name in strokes of a steel pen, `(x, y, half the width of the line)` at each step. The nib opens when it is
    drawn down and shuts going up or along, and a stroke begun or ended slowly leaves a little more ink."""
    strokes = []
    for stroke in name:
        way = np.array(shapes.curve([((a - slant * b) * size, b * size) for a, b in stroke]).points(0.02))
        along = np.r_[0, np.cumsum(np.hypot(*np.diff(way, axis=0).T))]
        at = np.linspace(0, along[-1], max(6, int(along[-1] * 2)))
        way = np.stack([np.interp(at, along, way[:, axis]) for axis in (0, 1)], -1)
        step = np.gradient(way, axis=0)
        down = np.clip((step[:, 1] - slant * step[:, 0] * 0.4) / np.maximum(np.hypot(*step.T), 1e-6), 0, 1) ** 1.6
        width = min(17, len(down) // 2 * 2 - 1)
        window = np.hanning(width + 2)[1:-1]
        down = np.convolve(np.pad(down, width // 2, mode="edge"), window / window.sum(), "valid")
        strokes.append(np.c_[way + (x, y), light + (heavy - light) * down])
    return strokes


def write(pen: Graphics, strokes, share: float):
    """The first `share` of a name, as wide at each step as the pen was open there."""
    left = share * sum(map(len, strokes))
    pen.no_stroke()
    for stroke in strokes:
        part = stroke[: int(max(0, left))]
        left -= len(stroke)
        if len(part) > 2:
            pen.fill((0, 0.9, 0))
            pen.path(swelling(part[:, :2], part[:, 2]))
            pen.fill((0, 0.9, 1))                       # where the pen stood
            for x, y, half in part[0], *(part[-1:] if left >= 0 else ()):
                pen.circle(x, y, half + 0.12)


class NumberingBox:
    """Wheels of cast figures on one arbor. Each wheel sits a little off, always by as much, so that every impression
    of the box is out of true in the same places; how hard it comes down and how straight is another matter each time.
    A line of text sets its figures true, so each is taken as its outline and placed."""

    def __init__(self, size: float, seed: int):
        chance = np.random.default_rng(seed)
        self.size, self.off = size, np.stack([chance.uniform(-0.012, 0.012, 8), chance.uniform(-0.03, 0.03, 8), chance.uniform(-0.016, 0.016, 8)], -1) * (size, size, 1)
        self.figures = {figure: typesetting.layout(figure, font_family="'Bodoni 72', Didot, serif", font_size=size, font_weight=700, font_variant_numeric="lining-nums").outline() for figure in "0123456789"}
        self.pitch = size * 0.62

    def stamp(self, pen: Graphics, number: str, x: float, y: float, turn: float, ink: float):
        """The number with its last figure ending at `x`."""
        with pen.state():
            pen.translate(x, y)
            pen.rotate(turn)
            pen.no_stroke()
            pen.fill((ink, 0, 0))
            for place, figure in enumerate(reversed(number)):
                outline = self.figures[figure]
                left, _, width, _ = outline.bounds()
                with pen.state():
                    pen.translate(-(place + 0.5) * self.pitch + self.off[place, 0], self.off[place, 1])
                    pen.rotate(self.off[place, 2])
                    pen.translate(-left - width / 2, -self.size * 0.92)
                    pen.path(outline)


def strew(pen: Graphics):
    """What is in the sheet: in red the wire that was sewn to the mould, in green silk let fall on the wet pulp in a stream."""
    pen.clear((0, 0, 0))
    chance = np.random.default_rng(4)
    pen.no_fill()
    pen.stroke_linejoin("round")
    pen.stroke((1, 0, 0))
    pen.stroke_width(2.4)
    wire = coil(Chuck(190, 150), wave(100, 22, 9), 26, 28, points=60)[0]
    pen.path(Path.polygon(wire + (HEAD[0], 912)))
    pen.stroke_linecap("round")
    for _ in range(64):
        x, y, heading = chance.normal(975, 42), chance.uniform(20, HEIGHT - 20), chance.uniform(0, tau)
        steps = np.cumsum(chance.normal(0, 0.16, 12)) + heading
        points = (x, y) + np.cumsum(np.stack([np.cos(steps), np.sin(steps)], -1), 0) * chance.uniform(1.0, 2.0)
        pen.stroke((0, 1, float(chance.random() < 0.25)))
        pen.stroke_width(0.6)
        pen.path(Path.polygon(points, closed=False))


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=STILL, duration=DURATION)
def engine_turning():
    clock = use_time()

    def lit(time: float) -> float:
        begins, takes = CUES["held"]
        return motion.tween(time, 0, 1, 0.8, delay=begins, easing="sine-in-out") - motion.tween(time, 0, 1, 0.8, delay=begins + takes - 0.8, easing="sine-in-out")

    def share(name: str, time: float, easing="linear") -> float:
        begins, takes = CUES[name]
        return motion.tween(time, 0, 1, takes, delay=begins, easing=easing)

    headpiece, corner, coupons = head(), corner_figure(), coupon_figures()
    heart, deepness = heart_line()
    bands = [Band(*band) for band in BANDS]
    slips = [(SLIP[0] + (index % COLUMNS + 0.5) * CELL[0], SLIP[1] + index // COLUMNS * CELL[1] + 72) for index in range(COLUMNS * ROWS)]

    def at(pen: Graphics, place, draw, scale=1.0):
        with pen.state():
            pen.translate(*place)
            pen.scale(scale)
            draw(pen)

    # the dies, as the lathe cuts them

    works = [Work(strand, *CUES["border"], tool=0.7 if band is not bands[2] and way == 0 else 0, easing="sine-in-out")
             for band in bands for way, strand in enumerate(band.strands)]
    for index, figure in enumerate(coupons):
        works.append(Work(np.concatenate(figure.lines), 0.4 + 0.22 * index, 1.5, slips[index], SMALLER, figure.weight, tool=0.5))
    for place in KNOTS:
        works.append(Work(np.concatenate(corner.lines), *CUES["corners"], place, KNOT))
    works.append(Work(headpiece.lines[1], *CUES["ring"], HEAD, 1, 0.8))
    works.append(Work(heart, *CUES["heart"], HEAD, half=deepness, tool=1))
    works.append(Work(headpiece.lines[0], *CUES["head"], HEAD, 1, 0.8, tool=1.25, easing="sine-in-out"))

    def laid_at(far):
        """The die of an eye is laid in as the two strands come past it: their ease, read the other way."""
        begins, takes = CUES["border"]
        when = begins + takes * np.arccos(1 - 2 * np.clip(far, 0, 1)) / pi
        return np.stack([np.full(len(far), 0.85), 0.85 * when / CUTTING, 0 * far], -1)

    def lay_dies(pen: Graphics):
        pen.clear((0, 0, 0))
        for band in bands:
            band.laid(pen, laid_at)
        plaits = 2 * len(bands)
        for work in works[:plaits]:
            work.dated(pen)
        for place in KNOTS:
            at(pen, place, lambda pen: (pen.no_stroke(), pen.fill(deep(0)), pen.path(corner.case.shape(corner.case.gap))), KNOT)
        for work in works[plaits:]:
            work.dated(pen)

    # the plate, as the rollers leave it

    def one(pen: Graphics):
        """The figure 1 left standing in the boss that the tool cannot reach."""
        pen.no_stroke()
        pen.fill(deep(0))
        pen.polygon([(-7, -7), (1, -13), (4.5, -13), (4.5, 10), (9, 10), (9, 13), (-6, 13), (-6, 10), (-1, 10), (-1, -7.5), (-7, -3.5)])

    def lay_plate(pen: Graphics):
        pen.clear((0, 0, 0))
        for band in bands:
            band.struck(pen)
        for place in KNOTS:
            at(pen, place, corner.struck, KNOT)
            at(pen, place, one)
        at(pen, HEAD, headpiece.struck)
        with pen.state():
            pen.translate(*HEAD)
            pen.no_stroke()
            pen.fill(deep(0))
            pen.path(swelling(heart, deepness))
        for place, figure in zip(slips, coupons):
            at(pen, place, figure.struck, SMALLER)

    # what is cut by hand, in the order it is cut

    graver = Graver()
    left, right = MARGINS
    arch = OVAL.place(np.linspace(-1.25, 1.25, 400), np.full(400, 246 + 21.0)) + HEAD
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(arch, axis=0).T))]

    def over_the_oval(at):
        ends = np.array([[np.interp(run[-1] / 2 + at + step, run, arch[:, axis]) for axis in (0, 1)] for step in (-1, 1)])
        return ends.mean(0), math.atan2(*(ends[1] - ends[0])[::-1])

    graver.cut("INCORPORATED UNDER THE LAWS OF THE CIRCLE", 0, 0, 11.5, spacing=4.4, anchor=0.5, along=over_the_oval)

    oval_line = headpiece.lines[0]
    ratio = Fraction(LOOPS, TURNS)
    pairs = train(ratio)
    graver.cut("THIS CERTIFIES THAT THE BEARER IS", left, 768, 11)
    graver.cut("ENTITLED TO ONE LINE", left, 790, 11)
    graver.cut("WITHOUT A BREAK,", left, 812, 11)
    clause = (f"set going at the oval above and turned {in_words(LOOPS)} times upon itself in going {in_words(TURNS)} times about it, "
              "until it came again upon the place where it was begun; "
              f"and to {in_words(len(coupons))} others attached, no two of them set up alike. "
              "The bearer may at any time put a finger to it here, and follow it home.").upper()
    y = 840
    for line in broken(clause, 336, 7.6, 1.35):
        graver.cut(line, left, y, 7.6, spacing=1.35)
        y += 16

    table = [("LOBES", f"{LOBES}"), ("LOOPS", f"{LOOPS:,}"), ("TURNS OF THE PLATE", f"{TURNS}"), ("LOOPS TO A TURN", f"{LOOPS // TURNS} {LOOPS % TURNS}/{TURNS}"),
             *((name, f"{teeth} TO {leaves}") for name, (teeth, leaves) in zip(("FIRST WHEELS", "SECOND", "THIRD"), pairs)),
             ("LINE IN THE OVAL", measure(length_of(oval_line))), ("COMES HOME WITHIN", f"{math.hypot(*(oval_line[-1] - oval_line[0])) / INCH:.3f} IN.")]
    graver.cut("THE SETTING OF THE LATHE", right - 300, 768, 11)
    for row, (name, value) in enumerate(table):
        y = 794 + row * 19
        graver.cut(name, right - 300, y, 7.6, spacing=1.35)
        graver.cut(value, right, y, 7.6, spacing=1.35, anchor=1)
        graver.line(np.array([(right - 300, y + 5.6), (right, y + 5.6)]), 0.45)

    wheels_in_mesh(graver, HEAD[0] - 74, 888, pairs, 1.66, (-0.62, 0.72, -0.5), (2.4, None, -1.9, None, 1.2, 0.2))

    total = (length_of(oval_line) + length_of(headpiece.lines[1]) + length_of(heart) + sum(length_of(strand) for band in bands for strand in band.strands)
             + SMALLER * sum(figure.length for figure in coupons) + KNOT * len(KNOTS) * corner.length)
    graver.cut("CUT ON THE GEOMETRICAL LATHE, TAKEN UP ON THE ROLLER AND LAID DOWN IN THE PLATE", LEFT + 56, LOWER + 47, 5.6)
    graver.cut(f"IN ALL {measure(total)} OF LINE", RIGHT - 56, LOWER + 47, 5.6, anchor=1)

    x0, y0, width, height = SLIP
    for index, figure in enumerate(coupons):
        x, y = slips[index]
        ratio = figure.ratios[0]
        graver.cut(f"{ratio.numerator} TO {ratio.denominator}", x, y + 72, 7.4, anchor=0.5)
        graver.cut(measure(figure.length * SMALLER), x, y + 84, 5.8, anchor=0.5)
        for row, (teeth, leaves) in enumerate(train(ratio)):
            graver.cut(f"{teeth}/{leaves}", x - CELL[0] / 2 + (7 if index % COLUMNS else 3), y - 72 + 11 + row * 7.6, 4.8)
    for x in np.linspace(x0, x0 + width, COLUMNS + 1)[1:-1]:
        graver.line(np.array([(x, y0), (x, y0 + height)]), 0.6)
    for y in np.linspace(y0, y0 + height, ROWS + 1)[1:-1]:
        graver.line(np.array([(x0, y), (x0 + width, y)]), 0.6)

    signing = 1092
    for x, office in (left, "TURNER"), (right - 300, "TRANSFERRER"):
        graver.line(np.array([(x, signing), (x + 300, signing)]), 0.7)
        graver.cut(office, x, signing + 15, 6.6)

    dies, plate, made, added = (Graphics(WIDTH, HEIGHT) for _ in range(4))
    lay_dies(dies)
    lay_plate(plate)
    graver.drawn(plate)
    strew(made)

    # what is done to the sheet once it is off the plate

    large, small = NumberingBox(40, 3), NumberingBox(19, 8)
    names = [signature(TURNER, left + 60, signing - 5, 1.2, 0.08, 0.42, 1.5), signature(TRANSFERRER, right - 212, signing - 4, 1.18, 0.62, 0.3, 0.95)]

    def add(time: float):
        """The number, struck by the box at each side and on every coupon in turn, and the two names."""
        added.clear()
        struck = share("numbered", time) * (2 + len(coupons))
        chance = np.random.default_rng(12)
        for index in range(int(struck)):
            turn, ink = chance.normal(0, 0.006), chance.uniform(0.72, 1)
            if index < 2:
                x, y = ((right, 190), (left + 6 * large.pitch, 700))[index]
                large.stamp(added, f"{LOOPS:06}", x, y, turn, ink)
            else:
                x, y = slips[index - 2]
                small.stamp(added, f"{index - 1:02}", x + CELL[0] / 2 - 8, y - 72 + 18, turn, ink)
        going = share("signed", time)
        write(added, names[0], motion.clamp(going / 0.55))
        write(added, names[1], motion.clamp((going - 0.6) / 0.4))

    done = []

    def draw(pen: Graphics):
        time = clock()
        step = int(min(time / CUTTING, 1) * STEPS)
        if not done:
            add(time)
            if time > sum(CUES["signed"]):
                done.append(True)
        pen.image(shader(SURFACES, dies, plate, made, added, step=step / STEPS,
                         taken=-200 + share("taken", time, "sine-in-out") * (WIDTH + 400), lettered=share("lettered", time),
                         inked=share("inked", time), pressed=-300 + share("pressed", time, "sine-in-out") * (WIDTH + 600) if time > CUES["pressed"][0] else -1000,
                         turned=share("turned", time, "sine-in-out"), lamp=-2.3 + 0.5 * math.sin(time * 0.35),
                         held=lit(time), strip=STRIP, knife=share("parted", time) * (HEIGHT + 60),
                         gap=motion.tween(time, 0, 9, 1.0, delay=sum(CUES["parted"]) + 0.1, easing="sine-in-out"), plate=PLATE, sheet=SHEET),
                  0, 0, WIDTH, HEIGHT)
        if time < CUTTING:
            at_the_point(pen, step)
        since = time - CUES["followed"][0]
        if since > 0:
            follow(pen, since)

    def at_the_point(pen: Graphics, step: int):
        """The tools that are at work, each where its line ends. The plate is seen from the back of the print."""
        at_work = []
        for work in works:
            reached = work.reached(step) if work.tool else 0
            if 0 < reached < len(work.line) - 1:
                x, y = work.line[reached] * work.scale + work.place
                at_work.append((WIDTH - x, y, work.tool))
        if at_work:
            places, sizes = np.array(at_work)[:, :2], np.array(at_work)[:, 2]
            with pen.layer(blur=3.5, opacity=0.55):
                pen.no_stroke()
                pen.fill("#0a0d0d")
                pen.instances(Path.polygon(SHADOW), places, rotate=-0.92, scale=sizes)
            for tool in at_work:
                graver_at(pen, *tool)

    thread = oval_line[:-1] + HEAD
    once_about = len(thread) // TURNS

    def follow(pen: Graphics, since: float):
        """A finger's length of the line, once about the oval, gone over in red on its way home."""
        head = int(since / CUES["followed"][1] * once_about)
        tail = max(0, head - once_about)
        pen.no_fill()
        pen.stroke((0.76, 0.22, 0.15, 1 - 0.6 * lit(clock())))
        pen.stroke_width(1.0)
        pen.stroke_linejoin("round")
        pen.path(Path.polygon(thread[np.arange(tail, head + 1) % len(thread)], closed=False))

    return canvas(draw, width=WIDTH, height=HEIGHT)

