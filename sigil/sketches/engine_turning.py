"""A certificate for one unbroken line, with eighteen coupons attached: from the steel it is cut in to the sheet it is cut from.

The material is steel, ink and paper, and each has its marks from what was done to it. In the lathe the tool stands
still and the plate goes round under it, sliding as it goes, driven through three pairs of wheels whose teeth give the
figure: 1,633 loops in seven turns, so that it comes home to where it began and to nowhere else on the way. A groove has
two flanks and flashes where it runs across the light; the face between is a mirror, and shows the lamp and a dark room.
A soft roller takes the figures up and another is rolled against that, so that what is laid down in the plate is the
other way about: the ground sunk, the line standing. (One roller is seen to do the work of the two.) Letters are cut by
hand, backwards, each stroke as wide as the graver was driven deep: a shaded roman, small capitals and a script. Ink is
dabbed over all and a rag takes it off everything that is not sunk. The press drives the paper down into the plate,
which leaves its edge in the sheet and the figure in the back of it, and the ink stands up from the front, darkest and
glossiest where the cut was deepest. That is the only tone there is: ONE LINE is no more than where the line of the
heart was driven deeper, and its shade where the point was all but lifted. The faint waved tint under the writing is
flat, was on the sheet before it came to the press, and does not quite meet what the plate put over it. The number is
type, pressed in by a numbering box whose wheels never sat true, so that it has the same faults wherever it is struck.
Two people sign, with two pens. Held to a lamp the sheet shows the wire of its mould and the silk that was let into the
pulp, and at last the coupons are cut off along a wave, that one half may be tried by the other.

Under each coupon stand its loops or waves to so many turns of the plate, how many lines it is and how long they are,
and in its corner the wheels that turn the first of them, `wheel/pinion`. The sheet is lettered from the drawing, so
every figure on it follows a change.

EDIT THESE FIRST
  LOBES, LOOPS, TURNS: the oval. LOOPS and TURNS may have no factor in common, or it would close before its time.
  coupon_figures(): the settings of the coupons, a line to each; two that are alike are refused.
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
    "cut": (0.3, 9.0), "homed": (9.4, 1.1),
    "taken": (10.5, 2.2), "lettered": (12.8, 2.5), "inked": (15.5, 1.7), "pressed": (17.4, 2.0), "turned": (19.6, 1.3),
    "numbered": (21.1, 1.9), "signed": (23.0, 2.7), "followed": (26.3, 5.4), "held": (32.2, 4.4), "parted": (37.0, 1.6),
}
STILL, DURATION = sum(CUES["signed"]) + 0.3, sum(CUES["parted"]) + 3.4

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

    def angle(self, turn):
        """How far the plate is turned when its line is so far round: it is let go faster past the ends of the oval."""
        return np.interp(np.mod(turn, tau), self._turns, self._angles)

    def place(self, turn, radius):
        """Where the point stands when the plate has gone so far round, so far from the middle."""
        return np.stack(self._ellipse(self.angle(turn), radius), axis=-1)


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


def once(loops: int, turns: int):
    """Refuses a line that would come home before its last turn, and be cut again from there upon itself."""
    shared = math.gcd(loops, turns)
    if shared > 1:
        raise ValueError(f"{loops} loops in {turns} turns are {loops // shared} in {turns // shared}, gone over {shared} times: "
                         "choose two counts with no factor in common")


def length_of(line) -> float:
    return float(np.hypot(*np.diff(line, axis=0).T).sum())


def coil(chuck, course, tube, loops, turns=1, points=18):
    """A line that goes round a small circle while the middle of that follows a course, so many turns of the plate.
    `shapes.trochoid` is this with a round chuck and a course that does not swing."""
    once(loops, turns)
    turn = np.linspace(0, tau * turns, loops * points + 1)
    small = np.stack([np.sin(loops / turns * turn), -np.cos(loops / turns * turn)], -1)
    tube = tube(turn)[:, None] if callable(tube) else tube
    return chuck.place(turn, course(turn)) + tube * small, Fraction(loops, turns)


def band(chuck, low, high, swings, turns, lobes=1, bunch=0.0, points=14):
    """A line that swings between two edges, so often in so many turns of the plate."""
    once(swings, turns)
    turn = np.linspace(0, tau * turns, swings * points + 1)
    low, high = (edge(turn) if callable(edge) else edge for edge in (low, high))
    swing = np.cos(swings / turns * turn + bunch * np.sin(lobes * turn))
    return chuck.place(turn, low + (high - low) * (1 + swing) / 2), Fraction(swings, turns)


def rows(left, right, top: float, foot: float, pitch: float, waved, step=2.0) -> np.ndarray:
    """A line that goes to and fro across a place, a row lower each time, as the straight-line engine cuts: `left` and
    `right` say how far a row reaches, and `waved(x, y)` how far the cam has pushed it off the straight."""
    heights = np.arange(top, foot, pitch)
    line = []
    for index, y in enumerate(heights):
        across = np.linspace(left(y), right(y), max(2, int((right(y) - left(y)) / step)))[:: -1 if index % 2 else 1]
        line.append(np.stack([across, y + waved(across, y)], -1))
    return np.concatenate(line)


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
    pen.stroke(deep(depth))
    pen.stroke_width(weight)
    pen.stroke_linejoin("round")
    for line in lines:
        pen.path(Path.polygon(line, closed=False))


#: The oval is one drawing whose green is when each length of its line was cut, in so many steps of the whole time.
STEPS = 480


def gone(time: float) -> float:
    """How much of the oval's line is cut: a few loops slowly, so that they can be seen to be made, and then at speed."""
    begins, takes = CUES["cut"]
    share = motion.clamp((time - begins) / takes)
    return 0.02 * share + 0.98 * share ** 4 * (5 - 4 * share)


def dated(pen: Graphics, line: np.ndarray, weight: float):
    """A line in the lengths that were cut at each step, the first on top, so that where it crosses itself a place has the
    time at which it was first cut."""
    begins, takes = CUES["cut"]
    reached = [round(gone(begins + takes * step / STEPS) * (len(line) - 1)) for step in range(STEPS + 1)]
    pen.no_fill()
    pen.stroke_width(weight)
    pen.stroke_linejoin("round")
    for step in reversed(range(STEPS)):
        if reached[step + 1] > reached[step]:
            pen.stroke((0.85, 0.85 * (step + 1.5) / (STEPS + 2), 0))
            pen.path(Path.polygon(line[reached[step]: reached[step + 1] + 1], closed=False))


class Figure:
    """One piece of lathe work: its lines in the order they were cut, the ratio of each, and its case."""

    def __init__(self, case: Case, weight: float, *cuts):
        self.case, self.weight = case, weight
        self.lines, self.ratios = zip(*cuts)
        self.length = sum(map(length_of, self.lines))

    def like(self, other: "Figure") -> bool:
        return len(self.lines) == len(other.lines) and all(map(np.array_equal, self.lines, other.lines))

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
COURSE = 202                              # how far from the middle of the oval its line keeps, but for its lobes


def head() -> Figure:
    return Figure(Case(OVAL, LOBES, 221, 24, gap=7), 0.85,
                  coil(OVAL, wave(COURSE, 23, LOBES), 17, LOOPS, TURNS, points=30),
                  band(OVAL, wave(138, 3, 24), wave(166, 5, 24), 24 * 25 + 1, 5, 24, bunch=1.0))


def corner_figure() -> Figure:
    chuck = Chuck(50)
    return Figure(Case(chuck, 16, 41, 9.4, gap=4), 0.6, coil(chuck, wave(37, 6.6, 16), 5, 16 * 9 + 1),
                  band(chuck, 21, wave(26, 2, 16), 16 * 12 + 1, 2, 16))


def coupon_figures() -> list[Figure]:
    """Eighteen figures, no two set up alike."""
    def case(lobes, radius, scallop=0):
        return Case(ROUND, lobes, radius, scallop, gap=3.6)

    def coiled(*setting):
        return coil(ROUND, *setting)

    def swung(*setting, **more):
        return band(ROUND, *setting, **more)

    def fed(*setting):
        return feed(ROUND, *setting)

    def scale(phase):
        return 1.6 * np.abs(np.sin(phase / 2)) - 1

    half = Fraction(1, 2)
    settings = [
        (case(12, 47, 13.5), coiled(wave(38, 15, 12), 7, 12 * 24, 5), fed(17, 4, 9, 12, 1.2)),
        (case(72, 59), fed(57, 5, 34, 38 + half, 2.0)),                                                  # barleycorn
        (case(8, 41, 18), coiled(wave(37, 14, 8), 9, 8 * 24, 5), swung(4, 13, 8 * 5, 1)),
        (case(48, 59), fed(57, 6, 30, 24 + Fraction(1, 12), 1.9, scale)),                                # flinque
        (case(18, 50, 9.6), coiled(wave(44, 9, 18), 5.4, 18 * 15, 7), fed(31, 5, 13, 18 + half, 1.6)),
        (case(6, 33, 27), coiled(wave(33, 11, 6), 15, 6 * 18, 5)),
        (case(48, 59), fed(57, 5, 36, 12 + Fraction(1, 10), 3.2)),
        (case(16, 49, 10.5), swung(34, wave(54, 4, 16), 16 * 11, 3, 16), coiled(wave(21, 6, 8), 6.5, 8 * 14, 3)),
        (case(9, 41, 18.5), coiled(wave(38, 8, 9), 12, 9 * 15, 4), coiled(wave(13, 3, 9), 5, 9 * 5)),
        (case(48, 59), fed(57, 5, 28, 60 + half, 1.5, scale)),
        (case(14, 48, 12), coiled(wave(35, 17, 14), 6.4, 14 * 22, 5)),
        (case(48, 59), fed(57, 4, 32, 18 + Fraction(1, 3), 2.4)),
        (case(7, 37, 23), coiled(wave(36, 10, 7), 13, 7 * 17, 4), coiled(wave(9, 0, 7), 6, 7 * 5)),
        (case(24, 53, 7.4), swung(wave(31, 3, 12), wave(56, 2, 24), 24 * 11, 5, 24, bunch=0.9), fed(24, 5, 11, 24 + half, 1.4)),
        (case(48, 59), fed(57, 5, 34, 8 + Fraction(1, 20), 4.4, scale)),
        (case(5, 31, 29), coiled(wave(31, 11, 5), 16, 5 * 18 + 1, 4)),
        (case(48, 59), fed(57, 5, 32, 30 + Fraction(1, 4), 2.2)),
        (case(36, 55, 5.2), swung(wave(44, 2, 36), wave(57, 2, 36), 36 * 6, 5, 36), coiled(wave(28, 9, 9), 6.5, 9 * 17, 5), fed(14, 4, 7, 9 + half, 1)),
    ]
    figures = [Figure(case, 0.56, *cuts) for case, *cuts in settings]
    for (one, first), (two, second) in combinations(enumerate(figures, 1), 2):
        if first.like(second):
            raise ValueError(f"coupons {one} and {two} are set up alike, and the sheet says that no two are")
    return figures


# ------------------------------------------------------------------ the letters

# A graver cuts a stroke as wide as it is driven deep. An installed face has only its outside, with nothing of the order
# or the depth of its strokes, so each letter is written here as the strokes it is cut in. A capital of the roman, 100
# high, is its width, its strokes and its feet. A stroke is a stem (s), a hair (h), a round that is full at its sides
# (c), full going down only (d) or full in its middle (b), a round whose ends are shut (r), a wedge (w) or a drop (o). A
# foot is at the top (T) or the bottom (F) of a stem, or of a hair (t, f).

ROMAN = {
    "A": (90, "h14 100L41 0|s40 0L70 100|h23 66H59", "f14 F70"), "B": (80, "s20 0V100|h20 0H42|c42 0C57 0 63 12 63 25C63 38 56 48 42 48|h20 48H44|c44 48C61 48 69 60 69 74C69 88 59 100 44 100|h20 100H44", "F20 T20"),
    "C": (86, "r76 30C72 10 60 0 47 0C27 0 13 20 13 50C13 80 27 100 47 100C61 100 73 92 78 74|w76 32V0", ""),
    "D": (92, "s20 0V100|h20 0H38|c38 0C62 0 78 20 78 50C78 80 62 100 38 100|h20 100H38", "F20 T20"),
    "E": (80, "s20 0V100|h20 0H66|h20 49H48|h20 100H70|w66 32V0|w70 66V100|w48 33V49.5|w48 65V48.5", "F20 T20"),
    "F": (74, "s20 0V100|h20 0H66|h20 49H48|w66 32V0|w48 33V49.5|w48 65V48.5", "F20 T20"),
    "G": (96, "r76 30C72 10 60 0 47 0C27 0 13 20 13 50C13 80 27 100 47 100C61 100 70 96 78 88|w76 32V0|s78 56V96", "T78:56"),
    "H": (100, "s20 0V100|s80 0V100|h20 49H80", "F20 T20 F80 T80"), "I": (40, "s20 0V100", "F20 T20"),
    "J": (58, "s38 0V70|d38 70C38 92 30 100 18 100C9 100 5 94 6 84|o9 82", "T38"),
    "K": (92, "s20 0V100|h72 0L20 64|s40 40L76 100", "F20 T20 t72 F76"), "L": (76, "s20 0V100|h20 100H66|w67 60V100", "F20 T20"),
    "M": (118, "h18 0V100|s20 0L58 100|h56 100L94 0|s98 0V100", "f18 F98 T98 t14"), "N": (98, "h18 0V100|s20 0L80 100|h80 0V100", "f18 t80 t14"),
    "O": (94, "c47 0C27 0 13 20 13 50C13 80 27 100 47 100C67 100 81 80 81 50C81 20 67 0 47 0Z", ""),
    "P": (78, "s20 0V100|h20 0H42|c42 0C59 0 67 12 67 27C67 42 59 55 42 55|h20 55H42", "F20 T20"),
    "Q": (94, "c47 0C27 0 13 20 13 50C13 80 27 100 47 100C67 100 81 80 81 50C81 20 67 0 47 0Z|b38 88C54 76 62 122 86 106", ""),
    "R": (90, "s20 0V100|h20 0H42|c42 0C57 0 64 11 64 25C64 40 56 50 42 50|h20 50H42|d44 50C66 50 60 70 64 88C66 98 74 101 84 95", "F20 T20"),
    "S": (74, "b61 27C58 9 48 0 36 0C20 0 11 10 11 24C11 40 23 45 36 49C52 54 64 60 64 76C64 90 52 100 37 100C22 100 13 90 9 74|w62 2V32|w8 98V68", ""),
    "T": (84, "s42 0V100|h8 0H76|w8 32V0|w76 32V0", "F42"), "U": (96, "s20 0V64|d20 64C20 88 30 100 48 100C64 100 78 88 78 64|h78 66V0", "T20 t78"),
    "V": (94, "s18 0L48 100|h48 100L78 0", "T18 t78"), "W": (134, "s18 0L46 100|h46 100L70 0|s66 0L94 100|h94 100L118 0", "T18 t118"),
    "X": (92, "s20 0L74 100|h72 0L18 100", "T20 t72 f18 F74"), "Y": (90, "s16 0L46 54|h46 54L76 0|s46 50V100", "T16 t76 F46"),
    "Z": (80, "h12 0H68|s62 0L16 100|h12 100H70|w12 32V0|w70 66V100", ""),
    "0": (76, "c38 0C22 0 12 20 12 50C12 80 22 100 38 100C54 100 64 80 64 50C64 20 54 0 38 0Z", ""), "1": (50, "s26 0V100|b26 5C22 15 16 20 9 21", "F26"),
    "2": (72, "c14 27C14 9 24 0 36 0C51 0 60 11 60 25C60 50 28 60 10 98|h8 100H62|w62 72V100|o16 27", ""),
    "3": (70, "c12 22C14 6 24 0 34 0C49 0 57 10 57 24C57 38 47 47 30 48|c30 48C51 48 61 58 61 73C61 90 48 100 32 100C18 100 10 92 9 80|o14 22|o12 80", ""),
    "4": (74, "h48 0L6 70|h6 70H68|s46 0V100", "F46"), "5": (70, "h15 0H56|h15 0V48|c15 48C22 40 30 38 36 38C53 38 61 50 61 68C61 88 48 100 32 100C18 100 10 92 9 80|b14 6C28 11 46 11 58 1|o12 80", ""),
    "6": (74, "c58 13C54 4 46 0 38 0C20 0 11 26 11 54C11 84 22 100 37 100C53 100 63 86 63 68C63 50 53 40 39 40C26 40 14 50 11 64", ""),
    "7": (66, "h8 0H60|w8 30V0|s60 0L28 100", ""), "8": (72, "b52 30C58 14 48 0 36 0C22 0 12 10 12 24C12 40 26 45 38 49C54 54 62 62 62 76C62 90 50 100 36 100C20 100 10 90 10 76C10 62 22 54 36 48C48 43 56 34 54 20", ""),
    "9": (74, "c16 87C20 96 28 100 36 100C54 100 63 74 63 46C63 16 52 0 37 0C21 0 11 14 11 32C11 50 21 60 35 60C48 60 60 50 63 36", ""),
    " ": (40, "", ""), ".": (26, "o13 94", ""), ",": (26, "o13 94|h15 96L9 116", ""), ":": (26, "o13 94|o13 46", ""), "-": (48, "h8 58H40", ""), "/": (56, "h6 110L50 -8", ""),
}



def evenly(way: np.ndarray, pitch: float) -> np.ndarray:
    """A line in steps of one length."""
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(way, axis=0).T))]
    steps = np.linspace(0, along[-1], max(9, int(along[-1] / pitch)))
    return np.stack([np.interp(steps, along, way[:, axis]) for axis in (0, 1)], -1)


def quads(way: np.ndarray, step: np.ndarray, half: np.ndarray) -> np.ndarray:
    """A line that is so wide to either side at each of its steps, in the pieces between them. `brush.ribbon` is this for a
    line that turns gently, but it goes round every corner in an arc, and an engraver's corner is sharp."""
    aside = step[:, ::-1] * (-1, 1) / np.maximum(np.hypot(*step.T), 1e-6)[:, None] * half[:, None]
    left, right = way + aside, way - aside
    return np.stack([left[:-1], left[1:], right[1:], right[:-1]], 1)


def swelling(line: np.ndarray, half: np.ndarray) -> Path:
    return Path.polygons(quads(line, np.gradient(line, axis=0), half))


def facing(corners) -> np.ndarray:
    """A polygon run the way of the clock, so that pieces of one letter that overlap are filled as one."""
    corners = np.asarray(corners, float)
    x, y = corners.T
    return corners if np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) > 0 else corners[::-1]


@cache
def roman(letter: str, stem: float, hair: float) -> tuple:
    """The pieces of a capital 100 high as an engraver builds it: stems and the sides of rounds cut deep and so wide, what
    runs across hardly touched, and a thin foot set to each end with its corners eased."""
    _, strokes, feet = ROMAN[letter]
    pieces = []

    def inset(y):
        return hair / 2 + y * (1 - hair / 100)
    for stroke in filter(None, strokes.split("|")):
        kind, path = stroke[0], stroke[1:]
        if kind == "o":
            x, y = map(float, path.split())
            size = max(stem * 0.42, hair * 0.9)
            y = min(y, 100 - size)
            pieces.append([(x + size * math.cos(a), y + size * math.sin(a)) for a in np.linspace(0, tau, 17)[:-1]])
            continue
        way = np.array(Path.from_svg("M" + path).points(0.15))
        if path.endswith("Z"):
            way = np.r_[way, way[:1]]
        if kind in "sh" and len(way) == 2:
            (x0, y0), (x1, y1) = way
            wide = stem if kind == "s" else hair
            if y0 == y1:
                y = inset(y0)
                pieces.append([(x0, y - hair / 2), (x1, y - hair / 2), (x1, y + hair / 2), (x0, y + hair / 2)])
            else:                                                       # its ends lie on the lines that the letters stand between
                across = wide / 2 * math.hypot(x1 - x0, y1 - y0) / abs(y1 - y0)
                pieces.append([(x0 - across, y0), (x0 + across, y0), (x1 + across, y1), (x1 - across, y1)])
            continue
        if kind == "w":                                                 # the wedge that ends an arm
            (x0, y0), (x1, y1) = way
            bends = np.linspace(0, 1, 7)
            reach = (stem * 0.55 + hair) * bends ** 2.2
            inward = -1 if x0 > 40 else 1
            pieces.append(np.r_[np.c_[np.full(7, x0), y0 + (y1 - y0) * bends], np.c_[x0 + inward * (hair * 0.7 + reach), y0 + (y1 - y0) * bends][::-1]])
            continue
        way = evenly(way, 2.5)
        way[:, 1] = inset(way[:, 1])
        step = np.gradient(way, axis=0)
        if path.endswith("Z"):
            step[0] = step[-1] = way[1] - way[-2]
        sinks = step[:, 1] / np.maximum(np.hypot(*step.T), 1e-6)
        share = np.linspace(0, 1, len(way))
        full = {"c": np.abs(sinks), "d": np.clip(sinks, 0, 1), "b": np.sin(pi * share) ** 2.4,
                "r": np.abs(sinks) * np.clip(np.minimum(share, 1 - share) * 6, 0, 1)}[kind]
        pieces.extend(quads(way, step, (hair + (stem * 1.05 - hair) * full ** 1.7) / 2))
    for foot in feet.split():
        place, _, y = foot[1:].partition(":")
        x, top, wide = float(place), foot[0] in "tT", stem if foot[0] in "FT" else hair
        y = float(y or (0 if top else 100))
        inward, reach = (1 if top else -1), wide / 2 + 11
        ease = np.linspace(0, 1, 6)
        side = np.stack([wide / 2 - 0.5 + (reach * 0.75 - wide / 2) * (1 - ease) ** 2.2, hair + 9 * ease ** 1.4], -1)
        side = np.r_[[(reach, 0), (reach, hair * 0.85)], side]
        whole = np.r_[side, side[::-1] * (-1, 1)]
        pieces.append(whole * (1, inward) + (x, y))
    return tuple(facing(piece) for piece in pieces)


# A letter of the script, its short letters 40 high and upright until it is leant over: how far it is to the next, how high
# its last hair stands there, and its strokes. ME is where the hair of the letter before it comes in; O is a drop.

SCRIPT = {
    "a": (52, -18, "ME C4 -24 7 -30 10 -33|M31 -31C30 -37 26 -40 22 -40C13 -40 6 -28 6 -15C6 -5 10 0 15 0C23 0 29 -9 31 -21|M31 -40V-12C31 -3 34 0 38 0C45 0 49 -9 52 -18"),
    "b": (44, -31, "ME C10 -32 22 -68 22 -87C22 -96 20 -100 17 -100C12 -100 11 -90 11 -80V-14C11 -4 15 0 20 0C28 0 35 -10 35 -23C35 -33 32 -38 29 -39C31 -32 38 -29 44 -31"),
    "c": (35, -18, "ME C4 -24 7 -30 10 -33|M27 -32C28 -37 25 -40 20 -40C12 -40 6 -29 6 -15C6 -5 10 0 17 0C25 0 31 -9 35 -18|O25.5 -32"),
    "d": (52, -18, "ME C4 -24 7 -30 10 -33|M31 -31C30 -37 26 -40 22 -40C13 -40 6 -28 6 -15C6 -5 10 0 15 0C23 0 29 -9 31 -21|M31 -96V-12C31 -3 34 0 38 0C45 0 49 -9 52 -18"),
    "e": (35, -18, "ME C13 -18 27 -22 27 -32C27 -37 24 -40 20 -40C12 -40 6 -28 6 -15C6 -5 10 0 17 0C25 0 31 -9 35 -18"),
    "f": (34, -18, "ME C12 -32 26 -68 26 -87C26 -96 24 -100 21 -100C15 -100 14 -90 14 -78V30C14 43 16 50 19 50C25 50 27 34 25 18C24 8 21 0 15 -1C23 0 30 -9 34 -18"),
    "g": (52, -18, "ME C4 -24 7 -30 10 -33|M31 -31C30 -37 26 -40 22 -40C13 -40 6 -28 6 -15C6 -5 10 0 15 0C23 0 29 -9 31 -21|M31 -40V26C31 43 26 52 19 52C13 52 9 46 11 40C15 26 39 4 52 -18"),
    "h": (54, -18, "ME C10 -32 22 -68 22 -87C22 -96 20 -100 17 -100C12 -100 11 -90 11 -80V0|M11 -14C14 -29 20 -40 26 -40C32 -40 33 -34 33 -28V-12C33 -3 36 0 40 0C47 0 51 -9 54 -18"),
    "i": (32, -18, "ME C4 -25 8 -33 11 -40|M11 -40V-12C11 -3 14 0 18 0C25 0 29 -9 32 -18|O11 -58"),
    "j": (32, -18, "ME C4 -25 8 -33 11 -40|M11 -40V26C11 43 6 52 -1 52C-7 52 -11 46 -9 40C-5 26 19 4 32 -18|O11 -58"),
    "k": (50, -18, "ME C10 -32 22 -68 22 -87C22 -96 20 -100 17 -100C12 -100 11 -90 11 -80V0|M11 -14C16 -29 22 -40 28 -40C35 -40 34 -26 23 -22C19 -21 15 -21 13 -21C24 -22 27 -14 28 -8C29 -2 32 0 36 0C42 0 47 -9 50 -18"),
    "l": (32, -18, "ME C10 -32 22 -68 22 -87C22 -96 20 -100 17 -100C12 -100 11 -90 11 -80V-12C11 -3 14 0 18 0C25 0 29 -9 32 -18"),
    "m": (80, -18, "ME C4 -30 7 -40 12 -40C16 -40 16 -34 16 -29V0|M16 -14C19 -29 24 -40 30 -40C36 -40 37 -34 37 -28V0|M37 -14C40 -29 46 -40 52 -40C58 -40 59 -34 59 -28V-12C59 -3 62 0 66 0C73 0 77 -9 80 -18"),
    "n": (59, -18, "ME C4 -30 7 -40 12 -40C16 -40 16 -34 16 -29V0|M16 -14C19 -29 25 -40 31 -40C37 -40 38 -34 38 -28V-12C38 -3 41 0 45 0C52 0 56 -9 59 -18"),
    "o": (46, -31, "ME C4 -24 7 -30 10 -33|M25 -40C14 -40 6 -28 6 -16C6 -6 11 0 19 0C29 0 36 -12 36 -24C36 -34 32 -40 25 -40C27 -32 38 -28 46 -31"),
    "p": (50, -18, "ME C5 -28 10 -42 14 -52|M14 -52V50|M14 -14C17 -29 22 -40 28 -40C35 -40 38 -32 38 -21C38 -8 32 0 25 0C20 0 16 -3 14 -8|M25 0C37 0 45 -8 50 -18"),
    "q": (52, -18, "ME C4 -24 7 -30 10 -33|M31 -31C30 -37 26 -40 22 -40C13 -40 6 -28 6 -15C6 -5 10 0 15 0C23 0 29 -9 31 -21|M31 -40V50|M31 26C37 12 46 -4 52 -18"),
    "r": (45, -18, "ME C4 -27 9 -40 12 -46C12 -39 15 -36 21 -38C24 -39 24 -34 24 -30V-12C24 -3 27 0 31 0C38 0 42 -9 45 -18|O12 -44"),
    "s": (38, -18, "ME C6 -26 13 -38 17 -46|M17 -46C16 -34 27 -28 27 -13C27 -4 21 0 15 0C9 0 6 -4 7 -8|M16 0C28 -1 34 -10 38 -18|O8 -7"),
    "t": (32, -18, "ME C4 -25 8 -33 11 -40|M11 -66V-12C11 -3 14 0 18 0C25 0 29 -9 32 -18|M1 -42C8 -43 16 -42 24 -43"),
    "u": (54, -18, "ME C4 -25 8 -33 11 -40|M11 -40V-12C11 -3 14 0 18 0C25 0 30 -9 33 -21|M33 -40V-12C33 -3 36 0 40 0C47 0 51 -9 54 -18"),
    "v": (46, -31, "ME C4 -30 7 -40 11 -40C16 -40 16 -32 17 -24C18 -8 20 0 24 0C31 0 37 -13 37 -26C37 -35 34 -40 31 -39C32 -32 39 -29 46 -31"),
    "w": (64, -31, "ME C4 -25 8 -33 11 -40|M11 -40V-12C11 -3 14 0 18 0C25 0 30 -9 33 -21|M33 -40V-12C33 -3 36 0 41 0C49 0 55 -13 55 -26C55 -35 52 -40 49 -39C50 -32 57 -29 64 -31"),
    "x": (44, -18, "ME C4 -30 7 -40 12 -40C19 -40 19 -30 20 -20C21 -8 23 0 29 0C36 0 40 -9 44 -18|M4 -2C14 0 18 -8 20 -20C22 -30 26 -40 36 -38"),
    "y": (59, -18, "ME C4 -30 7 -40 11 -40C16 -40 16 -34 16 -28V-12C16 -3 19 0 23 0C30 0 35 -9 38 -21|M38 -40V26C38 43 33 52 26 52C20 52 16 46 18 40C22 26 46 4 59 -18"),
    "z": (44, -18, "ME C4 -31 9 -40 14 -40C22 -40 27 -34 25 -26C22 -16 12 -6 8 0C18 -4 27 2 26 20C25 40 20 52 13 52C7 52 6 44 9 37C15 23 34 4 44 -18"),
    "T": (63, -18, "M44 -86C44 -50 42 -30 36 -15C31 -3 23 1 14 1C6 1 1 -5 3 -13|M12 -62C2 -70 2 -94 20 -95C34 -96 46 -86 60 -86C70 -86 77 -91 80 -100|O5 -12|O13 -64"),
    "C": (60, -18, "M36 -78C38 -64 58 -64 60 -80C61 -92 54 -100 44 -100C22 -100 8 -68 8 -38C8 -12 19 1 34 1C46 1 55 -8 60 -18"),
    "B": (79, -18, "M34 -90C34 -56 33 -32 28 -16C24 -3 16 1 8 1C1 1 -3 -5 0 -13|M8 -60C-2 -78 14 -100 42 -100C58 -100 66 -92 66 -80C66 -64 52 -54 38 -53C56 -53 69 -44 69 -28C69 -10 56 1 42 1C34 1 30 -4 31 -10|O2 -12|O9 -61"),
    "O": (76, -31, "M44 -100C22 -100 6 -70 6 -38C6 -13 17 1 33 1C55 1 71 -32 71 -62C71 -86 60 -98 48 -96C32 -93 24 -74 32 -64C42 -54 60 -62 76 -76"),
    "P": (66, -18, "M34 -90C34 -56 33 -32 28 -16C24 -3 16 1 8 1C1 1 -3 -5 0 -13|M8 -60C-2 -78 14 -100 42 -100C59 -100 68 -91 68 -77C68 -60 54 -49 37 -50|O2 -12|O9 -61"),
    "F": (60, -18, "M44 -86C44 -50 42 -30 36 -15C31 -3 23 1 14 1C6 1 1 -5 3 -13|M12 -62C2 -70 2 -94 20 -95C34 -96 46 -86 60 -86C70 -86 77 -91 80 -100|M28 -46C38 -48 48 -44 58 -50|O5 -12|O13 -64"),
    ",": (20, -18, "M14 -5C15 2 13 8 9 13|O13 -4"), ";": (20, -18, "M14 -5C15 2 13 8 9 13|O13 -4|O13 -32"), ".": (16, -18, "O11 -4"), "-": (24, -18, "M4 -20C10 -22 16 -20 22 -22"),
}
SLANT = 0.66                              # how far the script leans, to its height


@cache
def scripted(letter: str, comes: float, heavy: float, light: float) -> tuple:
    """The strokes of a letter of the writing engraver, its short letters 40 high: opened going down and shut going up."""
    pieces = []
    for stroke in SCRIPT[letter][2].split("|"):
        if stroke[0] == "O":
            x, y = map(float, stroke[1:].split())
            turn = np.linspace(0, tau, 15)[:-1]
            pieces.append(np.stack([x + heavy * 0.62 * np.cos(turn), y + heavy * 0.62 * np.sin(turn)], -1))
            continue
        way = np.array(Path.from_svg(stroke.replace("ME", f"M0 {comes}")).points(0.06))
        way = evenly(way, 1.6)
        step = np.gradient(way, axis=0)
        down = np.clip(step[:, 1] / np.maximum(np.hypot(*step.T), 1e-6), 0, 1) ** 2.6
        # A square end where a stem is begun or left at full depth, so only what is between is evened out.
        window = np.hanning(9)[1:-1]
        down = np.convolve(np.pad(down, 3, mode="edge"), window / window.sum(), "valid")
        half = (light + (heavy - light) * down) / 2
        pieces.extend(quads(way, step, half))
    lean = np.array([[1, 0], [-SLANT, 1]])
    return tuple(facing(piece @ lean) for piece in pieces)


def drawn_out(pieces, far: float) -> Path:
    """What a letter goes over when it is moved so far down and as far to the right."""
    swept = []
    for piece in pieces:
        after = np.roll(piece, -1, 0)
        swept += [piece, piece + far, *map(facing, np.stack([piece, after, after + far, piece + far], 1))]
    return Path.polygons(swept)


#: Letters that lean away from each other are set closer, by so much of a hundred.
CLOSER = {"LA": 10, "RA": 8, "AT": 14, "TA": 14, "AW": 14, "WA": 14, "AV": 14, "TO": 6, "RT": 6, "LT": 12, "KE": 4, "AC": 6, "OA": 4}


def spelled(words: str, spacing: float) -> list[tuple[str, float, float]]:
    """The capitals of a line, how large each is and where it stands, in hundredths of its height. What is written small
    is a small capital."""
    at, before, places = 0.0, "", []
    for letter in words:
        capital = letter.upper()
        if capital not in ROMAN:
            raise ValueError(f"the roman has no {capital!r}: write its strokes in ROMAN")
        size = 0.76 if letter != capital else 1.0
        at -= CLOSER.get(before + capital, 0) * size
        places.append((capital, size, at))
        at += ROMAN[capital][0] * size + spacing
        before = capital
    return places + [("", 1.0, at - spacing)]


def written(words: str) -> list[tuple[str, float, float]]:
    """The letters of a line of the script, how high the hair stands that each comes from, and where it begins."""
    at, comes, places = 0.0, -18.0, []
    for letter in words:
        if letter == " ":
            at, comes = at + 27, -18.0
            continue
        if letter not in SCRIPT:
            raise ValueError(f"the script has no {letter!r}: write its strokes in SCRIPT")
        places.append((letter, comes, at))
        at, comes = at + SCRIPT[letter][0], SCRIPT[letter][1]
    return places + [("", 0.0, at)]


def broken(words: str, wide: float) -> list[str]:
    """Words of the script in lines no wider than this, in its own units."""
    lines = [""]
    for word in words.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and written(longer)[-1][2] > wide:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


class Graver:
    """What is cut by hand, piece by piece: the green of each is its place in the order they are cut in."""

    def __init__(self):
        self.marks = []                                # (a path, how wide it is stroked or nothing to fill it, how deep it is)

    def roman(self, words: str, x: float, y: float, high: float, *, stem=17.0, hair=6.5, spacing=16.0, anchor=0.0, along=None, shade=0.0):
        """Capitals that stand on `y`, `anchor` of their length to the left of `x`, or on a curve from the middle of it.
        A `shade` is a second cut beside the first, clear of it, as though the letters stood and the light came past."""
        *places, (_, _, whole) = spelled(words, spacing)
        size = high / 100
        for letter, share, at in places:
            begins = (at - anchor * whole) * size
            if along:
                middle = ROMAN[letter][0] * share * size / 2
                (px, py), heading = along(begins + middle)
                c, s = math.cos(heading), math.sin(heading)
                base = (c, s, -s, c, px - middle * c + high * share * s, py - middle * s - high * share * c)
            else:
                base = (1, 0, 0, 1, x + begins, y - high * share)
            if letter == " ":
                continue
            a, b, c, d, e, f = base
            pieces = [piece * size * share @ np.array([[a, b], [c, d]]) + (e, f) for piece in roman(letter, stem, hair)]
            if shade:
                self.marks += [(drawn_out(pieces, shade), None, 0.62), (Path.polygons(pieces), shade * 0.9, 0.0)]
            self.marks.append((Path.polygons(pieces), None, 0.92))

    def script(self, words: str, x: float, y: float, size: float, *, anchor=0.0, heavy=9.0, light=1.7):
        """A line of the script on `y`, its short letters `size` high."""
        *places, (_, _, whole) = written(words)
        size /= 40
        for letter, comes, at in places:
            self.marks.append((Path.polygons([piece * size + (x + (at - anchor * whole) * size, y) for piece in scripted(letter, comes, heavy, light)]), None, 0.86))

    def raised(self, words: str, x: float, y: float, high: float, *, stem=24.0, hair=7.0, spacing=8.0, reach=7):
        """Letters that are left standing in a sunk ground, about the middle `x`: a line is left round them and round their
        shade, the shade is sunk deepest of all, and their faces are ruled from the middle to the foot."""
        *places, (_, _, whole) = spelled(words, spacing)
        size = high / 100
        letters = [[piece * size * share + (x + (at - whole / 2) * size, y - high * share) for piece in roman(letter, stem, hair)]
                   for letter, share, at in places if letter != " "]
        shades = [drawn_out(pieces, reach) for pieces in letters]
        faces = list(map(Path.polygons, letters))
        self.marks += [mark for shape in shades for mark in ((shape, 3.6, 0.0), (shape, None, 0.0))]
        self.marks += [(shape, None, 1.0) for shape in shades]
        self.marks += [mark for shape in faces for mark in ((shape, 1.8, 0.0), (shape, None, 0.0))]
        for shape in faces:
            left, top, wide, tall = shape.bounds()
            for share in np.arange(0.40, 0.985, 2.1 / tall):
                row = top + share * tall
                on = [shape.contains(at, row) for at in np.arange(left, left + wide, 0.5)]
                edges = np.flatnonzero(np.diff(np.r_[False, on, False].astype(int)))
                runs = [(left + begin * 0.5 + 0.9, left + end * 0.5 - 1.4) for begin, end in edges.reshape(-1, 2) if end - begin > 6]
                if runs:
                    self.marks.append((Path.polygons([[(a, row), (b, row)] for a, b in runs], closed=False), 0.35 + 0.75 * share, 0.6))

    def line(self, points: np.ndarray, weight: float):
        self.marks.append((Path.polygon(points, closed=False), weight, 0.8 if weight > 0.5 else 0.62))

    def lines(self, runs, weight: float):
        """Lines that are cut one after another at one setting, a few dozen of them to a step of the order."""
        for first in range(0, len(runs), 40):
            self.marks.append((Path.polygons(np.array(runs[first:first + 40]), closed=False), weight, 0.62))

    def lifted(self, *outlines):
        """What lies under a thing that stands before it is not cut, but for what is seen through its openings."""
        self.marks.append((Path.polygons(outlines), None, 0.0))

    def drawn(self, pen: Graphics):
        pen.stroke_linejoin("round")
        pen.stroke_linecap("butt")
        pen.fill_rule("nonzero")
        for index, (path, weight, depth) in enumerate(self.marks):
            sunk = max(depth, 0.004)
            color = (sunk, sunk * (index + 1) / len(self.marks), 0)
            if weight:
                pen.no_fill()
                pen.stroke(color)
                pen.stroke_width(weight)
            else:
                pen.no_stroke()
                pen.fill(color)
            pen.path(path)


def lettered(points: np.ndarray, words: str, high: float, wide: float, *shifts: float) -> list[np.ndarray]:
    """Which points lie within a line of fat capitals about the middle, and within them when they are moved down and to the
    right by each of these. `Path.contains` answers this for one point at a time."""
    *places, (_, _, whole) = spelled(words, 9)
    across = wide / whole
    pieces = [piece * (across, high / 100) + (at * across - wide / 2, -high / 2)
              for letter, _, at in places if letter != " " for piece in roman(letter, 31, 7)]
    answers = []
    for shift in (0, *shifts):
        x, y = (points - shift).T
        found = np.zeros(len(points), bool)
        for piece in pieces:
            (left, top), (right, foot) = piece.min(0), piece.max(0)
            near = np.flatnonzero((x > left) & (x < right) & (y > top) & (y < foot))
            crossed = np.zeros(len(near), bool)
            for (x0, y0), (x1, y1) in zip(piece, np.roll(piece, -1, 0)):
                if y0 != y1:
                    crossed ^= ((y0 > y[near]) != (y1 > y[near])) & (x[near] < x0 + (y[near] - y0) * (x1 - x0) / (y1 - y0))
            found[near] |= crossed
        answers.append(found)
    return answers


# ------------------------------------------------------------------ the wheels, drawn as they stand in the lathe


def geared(x: float, y: float, pairs, module: float, turn: float):
    """The train from the plate's arbor to the point's, along one line: each pair as its wheel and its pinion, `(x, y, teeth,
    how far it is turned)`, a wheel turned until its teeth stand in those of the pinion it drives."""
    placed = []
    for teeth, leaves in pairs:
        there = (x + (teeth + leaves) * module / 2, y)
        fits = pi + pi / leaves - turn * teeth / leaves
        placed.append(((x, y, teeth, turn), (*there, leaves, fits)))
        (x, y), turn = there, fits
    return placed


def toothed(x: float, y: float, teeth: int, turn: float, module: float) -> tuple[np.ndarray, list[np.ndarray]]:
    """The outline of a wheel with every one of its teeth, and the openings between its arms; a pinion has none."""
    tip, root = (teeth / 2 + 0.9) * module, (teeth / 2 - 1.05) * module
    turns = turn + (np.arange(teeth)[:, None] + (-0.27, -0.13, 0.13, 0.27)) * tau / teeth
    radii = np.broadcast_to((root, tip, tip, root), turns.shape)
    outline = np.stack([x + radii * np.cos(turns), y + radii * np.sin(turns)], -1).reshape(-1, 2)
    openings = []
    if teeth > 25:
        arms, rim, hub = 6 if teeth > 80 else 5, root - 3.4 * module, teeth * module * 0.055
        near, away = 2.6 * module / hub, 1.9 * module / rim
        for arm in range(arms):
            begins, ends = turn + arm * tau / arms, turn + (arm + 1) * tau / arms
            openings.append(np.r_[circle(x, y, rim, begins + away, ends - away), circle(x, y, hub + 2.4 * module, ends - near * 0.62, begins + near * 0.62)])
    return outline, openings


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


def metal_at(points: np.ndarray, x: float, y: float, teeth: int, turn: float, module: float) -> np.ndarray:
    """Which points lie on the rim, an arm or the boss of a wheel."""
    root, off = (teeth / 2 - 1.05) * module, points - (x, y)
    far, heading = np.hypot(*off.T), np.arctan2(off[:, 1], off[:, 0]) - turn
    if teeth <= 25:
        return far < root
    arms, rim, hub = 6 if teeth > 80 else 5, root - 3.4 * module, teeth * module * 0.055
    side = np.abs((heading + pi / arms) % (tau / arms) - pi / arms) * far
    return ((far > rim) & (far < root)) | ((side < 2.1 * module) & (far <= rim)) | (far < hub + 2 * module)


def wheel(graver: Graver, x: float, y: float, teeth: int, turn: float, module: float):
    """A wheel in line: its edges cut, its face in the ruling machine's shade, and ruled again on the side from the light."""
    outline, openings = toothed(x, y, teeth, turn, module)
    root = (teeth / 2 - 1.05) * module
    bounds = (x - root, y - root, x + root, y + root)
    graver.lifted(facing(outline), *(facing(opening)[::-1] for opening in openings))
    for edge, weight in (outline, 0.8), *((opening, 0.7) for opening in openings):
        graver.line(np.r_[edge, edge[:1]], weight)
    small = teeth <= 25

    def dark(points):
        return (points - (x, y)) @ (0.6, 0.8) > 0.2 * root
    graver.lines(ruled(lambda points: metal_at(points, x, y, teeth, turn, module), bounds, 1.7, 0.6), 0.42)
    graver.lines(ruled(lambda points: metal_at(points, x, y, teeth, turn, module) & (dark(points) | small), bounds, 1.7, 0.6 + pi / 2), 0.42)
    if not small:
        graver.line(circle(x, y, root - 1.1 * module), 0.9)


def train_in_line(graver: Graver, x: float, y: float, pairs, module: float):
    """The three pairs in their frame, with a wall behind them that takes their shadow and a floor that they stand on."""
    placed = geared(x, y, pairs, module, 0.05)
    first, last = x, placed[-1][1][0]
    floor, tall = y + (pairs[0][0] / 2 + 5) * module, 13.0
    chance = np.random.default_rng(5)
    wheels = [at for pair in placed for at in pair]

    # the wall: ruled flat, each line let down and lifted where the hand would have it, closer in the shadow
    middle, reach = (first + last) / 2 - 14, (last - first) / 2 + 118
    wall = []
    for row in np.arange(y - (pairs[0][0] / 2 + 7) * module, floor, 2.5):
        half = reach * math.sqrt(max(0.05, 1 - ((row - y - 6) / (floor - y + 10)) ** 2)) - chance.uniform(0, 26)
        wall.append(np.array([(middle - half, row), (middle + half, row)]))
    graver.lines(wall, 0.36)
    graver.lines(ruled(lambda points: np.any([metal_at(points - (10, 13), *at, module) for at in wheels], axis=0) & (points[:, 1] < floor),
                       (first - 100, y - 100, last + 60, floor), 1.9, -0.9), 0.55)
    # the floor, and the frame's feet on it
    for index, row in enumerate(np.arange(floor + 1, floor + 11, 1.9)):
        graver.line(np.array([(middle - reach + index * 17 + chance.uniform(0, 12), row), (middle + reach - index * 15 - chance.uniform(0, 12), row)]), 0.8 - 0.07 * index)
    for foot in (first, last):
        post = np.array([(foot - 7, y), (foot - 7, floor - 8), (foot - 15, floor - 3), (foot - 15, floor + 1), (foot + 15, floor + 1), (foot + 15, floor - 3), (foot + 7, floor - 8), (foot + 7, y)])
        graver.lifted(facing(post))
        graver.line(np.r_[post, post[:1]], 0.8)
        graver.lines([np.array([(foot + aside, y), (foot + aside, floor - 7)]) for aside in np.arange(-1.0, 6.9, 1.3)], 0.42)
    bar = np.r_[circle(last, y, tall, -pi / 2, pi / 2), circle(first, y, tall, pi / 2, 3 * pi / 2)]
    graver.lifted(facing(bar))
    graver.line(np.r_[bar, bar[:1]], 0.9)
    graver.lines([np.array([(first - 6, row), (last + 6, row)]) for row in np.arange(y - 6, y + tall - 1, 1.5)], 0.42)

    for (wheel_at, pinion) in reversed(placed):
        wheel(graver, *wheel_at, module)
        wheel(graver, *pinion, module)
    for px, py, *_ in (placed[0][0], *(pinion for _, pinion in placed)):          # the arbors, and the light on each
        graver.lifted(facing(circle(px, py, 3.6)))
        graver.line(circle(px, py, 3.6), 0.9)
        graver.line(circle(px + 0.5, py + 0.5, 1.6), 1.6)
    return placed


# ------------------------------------------------------------------ the sheet

SHEET = (-90, -80, WIDTH + 90, HEIGHT + 80)           # its edges, past those of the picture
PLATE = (24, 22, WIDTH - 24, HEIGHT - 20)             # and those of the plate, which it was pressed into
ACROSS, DOWN, PARTED = 24, 15, 17                     # how many eyes there are along the sheet, down it, and to where the coupons begin
LEFT, RIGHT, UPPER, LOWER = 86, 1834, 80, 1191        # the middles of the bands
STRIP = LEFT + (RIGHT - LEFT) * PARTED / ACROSS       # the band the coupons are cut off through
EDGE = 27                                             # how far the solid goes to either side
BANDS = [*(((LEFT, y), (RIGHT, y), ACROSS) for y in (UPPER, LOWER)), *(((x, UPPER), (x, LOWER), DOWN) for x in (LEFT, STRIP, RIGHT))]
KNOTS = [(x, y) for y in (UPPER, LOWER) for x in (LEFT, STRIP, RIGHT)]
INSIDE = LEFT + 41, STRIP - 41                        # what the frame leaves of the main sheet
MARGINS = INSIDE[0] + 20, INSIDE[1] - 20
HEAD = sum(MARGINS) / 2, 411
PANEL = HEAD[0], 779, 940, 72                         # the middle of the second panel, how wide it is and how high
COLUMNS, ROWS = 3, 6
SLIP = (STRIP + 42, UPPER + 42, RIGHT - STRIP - 84, LOWER - UPPER - 84)
CELL = SLIP[2] / COLUMNS, SLIP[3] / ROWS
SMALLER, KNOT = 0.94, 0.84                            # the figures of the coupons and of the knots, to the size they are drawn at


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

    def laid(self, pen: Graphics, depth: float):
        """Its dies: a flower in every eye, two at every crossing, and the pearls."""
        for lines, weight, places, scale in ((EYE_LINES, 0.6, self.middles, 1), *((EYE_LINES, 0.8, places, 0.56) for places in self.crossings),
                                             *((PEARL_LINES, 0.6, places, 1) for places in self.pearls)):
            mark = Graphics(40, 40)
            cut(mark, lines, depth, weight)
            pen.instances(mark, places, rotate=self.heading, scale=scale)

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
        self.laid(pen, 0)

    def length(self) -> float:
        dies = sum(map(length_of, EYE_LINES)) * (len(self.middles) + 0.56 * sum(map(len, self.crossings)))
        return sum(map(length_of, self.strands)) + dies + length_of(PEARL_LINES[0]) * sum(map(len, self.pearls))


EYE_LINES = [coil(Chuck(12), wave(6.2, 2.4, 6), 2.7, 6 * 3 + 1)[0], coil(Chuck(12), wave(1.2, 0, 1), 1.2, 4)[0]]
PEARL_LINES = [coil(Chuck(8), wave(3.0, 0, 1), 2.1, 9, points=14)[0]]


def heart_line():
    """The line of the heart, to and fro across the oval, and half how wide it is at each step: the letters are where the
    point is driven deeper, their shade where it is all but lifted, and are nothing else. It turns back under the band."""
    pitch, radius, high = 2.7, 139, 122

    def reach(y):
        return (OVAL.over + radius) * math.sqrt(1 - (y / radius) ** 2)
    line = rows(lambda y: -reach(y), reach, 1 - radius, radius - 1, pitch,
                lambda x, y: 1.9 * np.cos(x * tau / 47 + 0.7 * np.sin(y / 40)) + 1.2 * np.cos(x * tau / 171 - y / 70), step=0.8)
    inside, *moved = lettered(line, "ONE LINE", high, 644, 1.2, 2.4, 3.6, 4.8, 6.0, 7.2, 8.4, 9.6)
    clear, shade = np.any(moved[:2], 0), np.any(moved[2:], 0)
    foot = np.clip(line[:, 1] / high + 0.5, 0, 1)
    half = np.where(inside, pitch * (0.475 - 0.145 * foot ** 1.5), np.where(shade & ~clear, 0.07, 0.27))
    # The point goes down and comes up over a few of its own widths.
    window = np.hanning(5)[1:-1]
    return line, np.convolve(np.pad(half, 1, mode="edge"), window / window.sum(), "valid")[: len(line)]


def panel_lines() -> list[np.ndarray]:
    """The net in the second panel: two lines that go to and fro in it, half a wave out of step."""
    _, _, wide, high = PANEL
    return [rows(lambda y: -wide / 2 + 9, lambda y: wide / 2 - 9, 13 - high / 2, high / 2 - 10, 6.4, lambda x, y: way * 5.2 * np.cos(x * tau / 41))
            for way in (1, -1)]


def lay_panel(pen: Graphics, net, sunk):
    """The second panel before it is lettered: a solid in its frame of lines, and the net left standing in it."""
    pen.no_stroke()
    for more, depth in ((6, HAIRLINE), (5.1, 0), (2.4, SOLID), (0, 0), (-1.6, SOLID)):
        pen.fill(sunk(depth))
        pen.path(panel_shape(more))
    pen.no_fill()
    pen.stroke(sunk(0))
    pen.stroke_width(0.62)
    with pen.state():
        pen.translate(*PANEL[:2])
        for line in net:
            pen.path(Path.polygon(line, closed=False))


def panel_shape(more: float) -> Path:
    """The second panel, a quarter of a round taken out of each corner."""
    x, y, wide, high = PANEL
    corners = [circle(x + across * wide / 2, y + down * high / 2, 11 - more, start, start + pi / 2 if turns else start - pi / 2)
               for across, down, start, turns in ((-1, -1, pi / 2, False), (1, -1, pi, False), (1, 1, 3 * pi / 2, False), (-1, 1, 0, False))]
    grown = [corner + more * np.array([across, down]) for corner, (across, down) in zip(corners, ((-1, -1), (1, -1), (1, 1), (-1, 1)))]
    return Path.polygon(np.concatenate(grown))


SURFACES = f"""
const SIZE = vec2<f32>({WIDTH}.0, {HEIGHT}.0);
const FIRST_EYE = {UPPER}.0;
""" + """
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
// Which way out of the plate the nearest of its edges faces.
fn outward(p: vec2<f32>) -> vec2<f32> {
    let off = p - (params.plate.xy + params.plate.zw) / 2.0;
    return normalize(max(abs(off) - (params.plate.zw - params.plate.xy) / 2.0 + 12.0, vec2<f32>(0.0001))) * sign(off);
}
fn die(q: vec2<f32>) -> f32 {
    let d = sample(input0, q / SIZE);
    // What was cut before has no time. A place that a line only brushes has too little of either to tell it by, and waits.
    return select(0.0, d.r, d.g < 0.002 || d.g + 0.0025 <= d.r * params.step || params.step >= 1.0);
}
// How deep the plate is cut at a place of the sheet: by the lathe alone, or once the rollers have been over it.
fn plate(q: vec2<f32>, taken: bool) -> f32 {
    if !taken { return die(q); }
    let d = sample(input1, q / SIZE);
    if d.g <= d.r * params.lettered + 0.002 { return d.r; }
    return sample(input0, q / SIZE).b;               // not cut yet: what the roller left there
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
// What a polished face shows from over it: the lamp's window with the light gone soft at its edges, in a dark room.
fn mirrored(p: vec2<f32>) -> f32 {
    let off = p - SIZE * vec2<f32>(0.40, 0.42) - 420.0 * vec2<f32>(sin(params.lamp + 2.3), 0.4 * cos(params.lamp + 2.3));
    let turned = vec2<f32>(dot(off, vec2<f32>(0.90, -0.44)), dot(off, vec2<f32>(0.44, 0.90)));
    let past = max(abs(turned) - vec2<f32>(760.0, 170.0), vec2<f32>(0.0));
    return exp(-dot(past, past) / 26000.0);
}
// The iron table that carries the plate round: it was turned, so every ring of it has the lamp at the same two places.
fn faceplate(p: vec2<f32>, about: vec2<f32>, floor: vec3<f32>) -> vec3<f32> {
    let off = p - params.chuck.xy;
    let far = length(off);
    let own = vec2<f32>(off.x * about.x - off.y * about.y, off.x * about.y + off.y * about.x);
    let lobe = pow(abs(dot(off, lamp())) / max(far, 1.0), 10.0);
    let feed = noise(vec2<f32>(far * 1.1, 1.0)) * 0.5 + noise(vec2<f32>(far * 0.23, 5.0)) * 0.5;
    var iron = vec3<f32>(0.150, 0.163, 0.168) * (0.8 + 0.4 * feed) + vec3<f32>(0.34, 0.36, 0.36) * lobe * (0.55 + 0.6 * feed);
    // the slots that it is bolted down by, and rings to set it true
    let slot = min(abs(own.x), abs(own.y));
    iron = mix(iron * 0.16, iron, smoothstep(9.0, 10.0, slot)) + vec3<f32>(0.13) * exp(-pow((slot - 11.0) / 0.9, 2.0));
    iron *= 1.0 - 0.7 * exp(-pow((fract(far / 118.0) - 0.5) * 118.0 / 1.1, 2.0));
    // and round the rim the degrees that it has gone
    let degree = atan2(own.y, own.x) * 57.29578;
    let mark = abs(fract(degree) - 0.5) / 57.29578 * far;
    let long = select(select(20.0, 28.0, abs(fract(degree / 5.0 + 0.1) - 0.2) < 0.1), 36.0, abs(fract(degree / 10.0 + 0.05) - 0.1) < 0.05);
    iron += vec3<f32>(0.42, 0.44, 0.43) * smoothstep(1.0, 0.4, mark) * step(662.0 - long, far) * step(far, 656.0);
    iron += vec3<f32>(0.22) * exp(-pow((far - 666.0) / 1.5, 2.0));
    return mix(iron, floor * (1.0 - 0.7 * exp(-(far - 668.0) / 26.0)), smoothstep(667.0, 669.0, far));
}
// The plate, seen at `p`, where its own place is `m` and that of the sheet pressed on it `q`; `about` is how it is turned.
fn metal(p: vec2<f32>, m: vec2<f32>, q: vec2<f32>, about: vec2<f32>, taken: bool) -> vec3<f32> {
    let depth = plate(q, taken);
    let across = slope(q, taken) * vec2<f32>(-1.0, 1.0);
    let g = vec2<f32>(across.x * about.x + across.y * about.y, across.y * about.x - across.x * about.y);
    let steep = length(g);
    // No face is quite flat, and its unevenness goes round with it.
    let uneven = vec2<f32>(noise(m * 0.006), noise(m * 0.006 + 40.0)) - 0.5;
    let window = mirrored(p + 150.0 * uneven);
    var face = mix(vec3<f32>(0.150, 0.168, 0.176) + 0.055 * (1.0 - p.y / SIZE.y), vec3<f32>(0.80, 0.83, 0.83), window);
    let scratch = sample(input4, q / SIZE).g;
    face = mix(face, vec3<f32>(0.52, 0.55, 0.55), 0.5 * scratch);
    // A groove has two flanks, and one of them flashes where it runs across the light.
    let flash = pow(abs(dot(g, lamp())) / max(steep, 0.001), 5.0) * smoothstep(0.05, 0.5, steep);
    var color = face * (1.0 - 0.60 * depth * window) + vec3<f32>(0.07) * depth * (1.0 - window) + vec3<f32>(0.95, 0.97, 0.95) * flash * (0.85 - 0.45 * window);
    if taken {
        // What was sunk has a tooth to hold the ink, and gives no light back.
        let tooth = noise(q * 1.7);
        color = mix(face, vec3<f32>(0.13, 0.145, 0.15) * (0.6 + 0.9 * tooth), smoothstep(0.05, 0.7, depth)) + vec3<f32>(0.95) * flash * (0.5 - 0.22 * window);
    }
    // The ink is dabbed over everything and wiped off all that is not cut.
    let way = (p.x + p.y * 0.4) / (SIZE.x + SIZE.y * 0.4);
    let coat = smoothstep(0.0, 0.05, params.inked * 2.3 - way - 0.08 + 0.05 * wiping(p));
    let rag = smoothstep(0.0, 0.10, params.inked * 2.3 - 1.2 - way + 0.09 * wiping(p));
    let film = coat * mix(0.75 + 0.35 * wiping(p.yx), max(depth * 1.05, 0.05 * wiping(p)), rag);
    color = mix(color, INK * (0.75 + 0.7 * window), clamp(film * 1.25, 0.0, 1.0)) + vec3<f32>(0.10, 0.13, 0.12) * coat * (1.0 - rag) * window * wiping(p.yx);
    // The edge of the plate is filed to a slope, and past it is the bed that it lies on.
    let edge = outside(m, params.plate, 9.0);
    let out = outward(m);
    let facing = dot(vec2<f32>(out.x * about.x + out.y * about.y, out.y * about.x - out.x * about.y), lamp());
    color = mix(color, vec3<f32>(0.42, 0.45, 0.46) * (0.62 + 0.9 * max(facing, -0.4)), smoothstep(-5.0, -4.2, edge) * (1.0 - 0.7 * coat * (1.0 - rag)));
    var bed = vec3<f32>(0.090, 0.112, 0.106) * (0.94 + 0.12 * noise(p * 0.35));
    if params.bridge > -200.0 {
        // The frame of the lathe is painted, and only the two ways that the carriage slides on are bare and bright.
        let across = min(abs(p.y - 390.0), abs(p.y - 1010.0));
        let bright = vec3<f32>(0.20, 0.215, 0.22) + vec3<f32>(0.44, 0.46, 0.46) * mirrored(p) + 0.05 * step(across, 20.0);
        var frame = mix(bright, bed, smoothstep(33.0, 34.0, across));
        frame *= 1.0 - 0.75 * exp(-pow((across - 35.0) / 1.8, 2.0)) - 0.35 * exp(-max(across - 35.0, 0.0) / 9.0) * step(35.0, across);
        bed = mix(bed, faceplate(p, about, frame), smoothstep(-200.0, 60.0, params.bridge));
    }
    bed *= 1.0 - 0.75 * exp(-max(edge, 0.0) / 13.0);
    return mix(color, bed, smoothstep(-0.6, 0.6, edge));
}

// The paper: calendered smooth where the plate was, and left as it was made outside. `side` is 1 on the printed face.
const PAPER = vec3<f32>(0.948, 0.944, 0.912);
fn paper(q: vec2<f32>, side: f32) -> vec3<f32> {
    let light = lamp() * vec2<f32>(side, 1.0);
    let edge = outside(q, params.plate, 9.0);
    let pressed = smoothstep(1.0, -2.0, edge);
    let made = sample(input2, q / SIZE);
    let laid = sample(input4, q / SIZE);
    let depth = plate(q, true);
    let g = slope(q, true);
    var color = PAPER * (1.015 - 0.07 * smoothstep(-0.9, 1.0, -dot(q - SIZE * 0.5, light) / 1100.0));
    // The mark of the plate is a crease: the sheet goes down over the filed edge, sharp on the plate's side of it and
    // easing off on the other, and deepest at the corners, where all the weight of the roller comes on a point.
    let off = abs(q - (params.plate.xy + params.plate.zw) / 2.0) - (params.plate.zw - params.plate.xy) / 2.0;
    let bite = 1.0 + 1.1 * smoothstep(-75.0, 0.0, min(off.x, off.y));
    let falls = side * dot(outward(q), light);
    let crease = exp(-pow((edge - 0.4) / 0.9, 2.0)) * select(0.10, 0.22, falls > 0.0) + exp(-max(edge, 0.0) / 3.0) * step(0.0, edge) * select(0.02, 0.10, falls > 0.0);
    color *= 1.0 - crease * bite * falls;
    // Outside it the fibres lie as they fell.
    let rough = vec2<f32>(sample(input4, (q + vec2<f32>(0.8, 0.0)) / SIZE).b, sample(input4, (q + vec2<f32>(0.0, 0.8)) / SIZE).b) - laid.b;
    color *= 1.0 + dot(rough, light) * mix(0.085, 0.012, pressed) - 0.012 * laid.b;
    if side < 0.0 {
        // The back: where the plate was cut, the paper was driven into it, and has stayed there.
        color *= 1.0 + 0.24 * dot(g, light) * pressed;
        color *= mix(vec3<f32>(1.0), vec3<f32>(0.93, 0.955, 0.945), depth);
    } else {
        // The tint was printed flat before the sheet came to this press, and lies a hair off from where it should.
        let turned = q - SIZE * 0.5;
        let tint = sample(input4, (q + vec2<f32>(1.5, -1.1) + 0.0007 * vec2<f32>(-turned.y, turned.x)) / SIZE).r;
        color *= pow(INK, vec3<f32>(0.105 * tint));
        // A wide cut is scooped by the rag, and prints thinner in its middle than along its sides.
        var wide = 0.0;
        for (var i = 0; i < 6; i++) {
            let a = f32(i) * 1.0472;
            wide += plate(q + 4.0 * vec2<f32>(cos(a), sin(a)), true);
        }
        // And what it scoops it lets go again on the smooth steel past the cut, on the side that it was going to.
        var let_go = 0.0;
        for (var i = 1; i < 4; i++) {
            let back = f32(i) * 7.0;
            let_go += plate(q + vec2<f32>(0.94, -0.34) * back, true) * exp(-back / 11.0);
        }
        let full = smoothstep(0.55, 0.90, depth);
        let tooth = noise(q * 1.7) * 0.6 + noise(q * 3.1) * 0.4;
        var ink = depth * (1.0 + 0.42 * full - 0.20 * full * smoothstep(0.5, 0.86, wide / 6.0) - 0.11 * full * tooth);
        ink += pressed * 0.020 * let_go * (1.0 - full) * noise(q * 0.09);
        ink += 0.6 * exp(-pow((edge + 0.6) / 0.8, 2.0)) * smoothstep(0.60, 0.74, noise(vec2<f32>(q.x + q.y, 3.0) * 0.045)) * noise(q * 0.4);
        color *= pow(INK, vec3<f32>(ink * 1.1));
        // It stands up from the paper. What of its edge is turned from the lamp is in its own shade, the paper beside that
        // is in the shade that it throws, and the edge that is turned to the lamp has the lamp in it.
        let stands = plate(q + light * 1.1, true) - depth;
        color *= (1.0 - 0.42 * max(dot(g, light), 0.0)) * (1.0 - 0.25 * max(stands, 0.0) * (1.0 - depth));
        color += vec3<f32>(0.62, 0.72, 0.67) * pow(max(-dot(g, light), 0.0), 1.3) * 0.80 * smoothstep(0.30, 0.75, depth);
        // Where it is thick it dries to a skin that is not quite even, and glistens where the lamp stands over it.
        let sheen = mirrored(q);
        let skin = smoothstep(0.50, 0.92, noise(q * vec2<f32>(0.75, 0.95) + 2.0 * noise(q * 0.3)));
        color += vec3<f32>(0.40, 0.50, 0.46) * full * sheen * (0.10 + 0.34 * skin);
    }
    // Where the wire of the mould stood the sheet is thinner, and lies a hair lower.
    color *= 1.0 - 0.018 * made.r;
    // Silk let into the pulp lies in the sheet, each fibre now at the face of it and now under, and the ink goes over it.
    let silk = made.g * smoothstep(0.25, 0.75, noise(q * 0.07 + 3.0));
    color *= mix(vec3<f32>(1.0), mix(vec3<f32>(0.80, 0.16, 0.13), vec3<f32>(0.20, 0.36, 0.60), step(0.5, made.b)), silk * (1.0 - 0.8 * depth));
    return color;
}

// What came after the plate: the numbering box in red, and two pens.
fn over_print(q: vec2<f32>, under: vec3<f32>) -> vec3<f32> {
    let here = sample(input3, q / SIZE);
    var about = vec2<f32>(0.0);
    var bite = vec2<f32>(0.0);
    for (var i = 0; i < 6; i++) {
        let way = vec2<f32>(cos(f32(i) * 1.0472), sin(f32(i) * 1.0472));
        let there = sample(input3, (q + way * 1.5) / SIZE).rg;
        about += there / 6.0;
        bite += way * there.r / 3.0;
    }
    if here.r + here.g + about.r + about.g < 0.004 { return under; }
    var color = under;
    // Type is pressed into the sheet: its ink is squashed out to the edge of each figure and lies thin in the middle.
    let rim = smoothstep(0.95, 0.55, about.r);
    let type_ink = here.r * (0.66 + 0.55 * rim - 0.22 * smoothstep(0.45, 0.8, noise(q * 0.8)) * (1.0 - rim));
    color *= pow(vec3<f32>(0.66, 0.11, 0.075), vec3<f32>(type_ink * 1.15));
    color *= 1.0 + 0.30 * dot(bite, lamp());
    // A pen leaves thin ink in the paper and not on it, darkest where it was pressed and at the end, where it stood. Damp
    // and pressure have broken the size of the sheet, and there it creeps out of the stroke along the fibres.
    let creeps = smoothstep(0.22, 0.62, about.g) * smoothstep(0.47, 0.72, noise(q * vec2<f32>(0.42, 0.66) + 3.0 * noise(q * 0.13)));
    let pen = max(here.g * (0.72 + 0.55 * here.b) * (0.90 + 0.2 * noise(q * 0.5)), 0.65 * creeps);
    color *= pow(vec3<f32>(0.10, 0.085, 0.10), vec3<f32>(pen));
    return color;
}
// The sheet held up with a lamp behind it: light comes through where it is thin, and stops at ink and at silk.
fn held(q: vec2<f32>) -> vec3<f32> {
    let made = sample(input2, q / SIZE);
    // The pulp settles in flocks, drawn out and torn by the shake of the mould.
    let shaken = q + 34.0 * (vec2<f32>(noise(q * 0.031), noise(q * 0.031 + 9.0)) - 0.5);
    let flock = noise(shaken * vec2<f32>(0.10, 0.17)) * 0.45 + noise(shaken * vec2<f32>(0.31, 0.24) + 5.0) * 0.35 + noise(q * 0.8) * 0.20;
    let lamp_there = exp(-pow(length((q - SIZE * vec2<f32>(0.42, 0.55)) / vec2<f32>(1300.0, 1000.0)), 2.0));
    var light = vec3<f32>(1.0, 0.955, 0.850) * (0.58 + 0.44 * lamp_there) * (0.90 + 0.10 * flock - 0.09 * sample(input4, q / SIZE).b + 0.27 * made.r);
    light *= exp(-vec3<f32>(2.5, 1.75, 1.95) * plate(q, true)) * (1.0 - 0.55 * made.g) * pow(INK, vec3<f32>(0.05 * sample(input4, q / SIZE).r));
    let over = sample(input3, q / SIZE);
    return light * exp(-1.6 * over.r * vec3<f32>(0.3, 1.2, 1.3)) * exp(-2.0 * over.g);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * SIZE;
    var color = vec3<f32>(0.0);
    if params.turned < 1.0 {
        // In the lathe the plate goes round a place that stands still, and slides across it by its own long side.
        let about = params.about;
        let from_there = p - params.chuck.xy;
        let m = params.home + vec2<f32>(from_there.x * about.x - from_there.y * about.y, from_there.x * about.y + from_there.y * about.x) + vec2<f32>(params.chuck.z, params.chuck.w);
        let back = vec2<f32>(SIZE.x - m.x, m.y);
        // The first cylinder takes the figure up and lays it down again, the other way about; the second prints.
        let laid = params.turned <= 0.0 && params.pressed > -400.0 && p.x < params.pressed;
        if laid { color = paper(back, -1.0); } else { color = metal(p, m, back, about, p.x < params.taken); }
        color *= 1.0 - 0.62 * exp(-max(p.y - params.bridge, 0.0) / 34.0) * step(1.0, params.bridge);
        let roll = p.x - params.taken;
        if abs(roll) < 78.0 {
            let away = roll / 78.0;
            let from_under = vec2<f32>(SIZE.x - (params.taken - 78.0 * (3.1416 + asin(away))), p.y);
            let stands = die(from_under);
            let round = sqrt(1.0 - away * away);
            let shine = exp(-pow((away + 0.38) / 0.13, 2.0)) + 0.30 * exp(-pow((away - 0.55) / 0.2, 2.0));
            color = vec3<f32>(0.27, 0.29, 0.30) * (0.20 + 0.70 * round) + vec3<f32>(0.66, 0.69, 0.69) * shine;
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
        let knife = params.strip + 7.0 * sin((q.y - FIRST_EYE) * 0.0879) + 2.5 * sin((q.y - FIRST_EYE) * 0.031);
        let off = q.x - params.gap - knife;
        var parted = -9.0;
        if params.gap > 0.0 {
            parted = -abs(off);
            if off > 0.0 { q.x -= params.gap; } else { parted = max(q.x - knife, -9.0); }
        } else if params.knife > 0.0 && q.y < params.knife { parted = 0.75 - abs(q.x - knife); }
        let edge = max(outside(q, params.sheet, 2.0), parted);
        if params.turned < 1.0 { color *= 0.45; }
        else if edge > -0.5 {                                            // it lies on the blanket of the press
            color = vec3<f32>(0.46, 0.44, 0.39) * (0.80 + 0.3 * noise(p * 1.3)) * (0.75 - 0.60 * exp(-max(edge, 0.0) / 3.0));
        }
        if near > 0.0 && edge < 0.5 {
            let side = select(1.0, -1.0, facing > 0.0);
            var sheet = paper(q, side) * (1.0 - 0.42 * sin(half_turn) * select(0.25, 0.6, facing > 0.0));
            if side > 0.0 {
                sheet = over_print(q, sheet);
                if params.held > 0.0 { sheet = mix(sheet, held(q), params.held); }
            }
            color = mix(sheet, color, smoothstep(-0.5, 0.5, edge));
        }
    }
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


# ------------------------------------------------------------------ the lathe that stands over the plate

POINT = WIDTH - HEAD[0], 352.0                        # where the tool stands, whatever the plate does
BRIDGE = 226                                          # how far down the picture the slide reaches that holds it
GEARS = POINT[0] - 533, 152, 3.2                     # the plate's arbor, and the size of a tooth


def turned_steel(x: float, y: float, dark: str, light: str) -> Gradient:
    """A face that was turned: every ring of it has the lamp at the same two places, however the wheel goes round."""
    return Gradient.conic(x, y, -2.3, -2.3 + tau, [(light, 0), (dark, 0.13), (dark, 0.36), (light, 0.5), (dark, 0.64), (dark, 0.87), (light, 1)])


@cache
def cast(teeth: int, smooth: bool) -> Path:
    """A wheel of the lathe about its own middle, or the round that its teeth are smeared to."""
    outline, openings = toothed(0, 0, teeth, 0, GEARS[2])
    return Path.polygons([facing(circle(0, 0, teeth / 2 * GEARS[2]) if smooth else outline), *(facing(opening)[::-1] for opening in openings)])


def wheelwork(pen: Graphics, pairs, turn: float, speed: float):
    """The three pairs as they stand on the slide, turned so far. A wheel whose teeth go by faster than can be seen, at so
    many radians of the plate in a frame, is the round they are smeared to, and one whose arms do is a ring."""
    module = GEARS[2]
    placed = geared(*GEARS[:2], pairs, module, turn)
    rates = [speed]
    for teeth, leaves in pairs:
        rates.append(rates[-1] * teeth / leaves)
    for pair, (wheel_at, pinion) in reversed(list(enumerate(placed))):
        for (x, y, count, angle), rate, tones in ((wheel_at, rates[pair], ("#5d4c2a", "#dcc68c")), (pinion, rates[pair + 1], ("#3c4548", "#dfe6e4"))):
            smeared = motion.clamp(rate * 6 / tau * 2.4 - 0.4) if count > 25 else 0
            root, tip = (count / 2 - 1.05) * module, (count / 2 + 0.9) * module
            c, s = math.cos(angle), math.sin(angle)
            shape = cast(count, rate * count / tau > 0.45).transformed((c, s, -s, c, x, y))         # smooth past half a tooth in a frame
            with pen.layer(blur=4.5, opacity=0.62):
                pen.no_stroke()
                pen.fill("#05080a")
                pen.path(shape.transformed((1, 0, 0, 1, 7, 11)))
            face = turned_steel(x, y, *tones)
            pen.no_stroke()
            if smeared < 1:
                pen.fill(face)
                pen.path(shape)
                pen.no_fill()
                pen.stroke(Gradient.linear(x - tip * 0.7, y - tip * 0.7, x + tip * 0.7, y + tip * 0.7, [("#fff6dcc0", 0), ("#fff6dc20", 0.5), ("#0a0c0cc0", 1)]))
                pen.stroke_width(0.7)
                pen.path(shape)
            if smeared > 0:
                with pen.layer(opacity=smeared):
                    pen.no_fill()
                    pen.stroke(face)
                    pen.stroke_width(tip - root * 0.92)
                    pen.circle(x, y, (tip + root * 0.92) / 2)
    for x, y, *_ in (placed[0][0], *(pinion for _, pinion in placed)):
        pen.no_stroke()
        pen.fill("#14181a")
        pen.circle(x, y, 11)
        pen.fill(turned_steel(x, y, "#4e5a5e", "#eef3f1"))
        pen.circle(x, y, 9.6)
        pen.fill("#1b2022")
        pen.circle(x, y, 2.4)


def bar(pen: Graphics, x: float, y: float, wide: float, high: float, tones=("#d3dbda", "#59656a", "#3a4448", "#67747a", "#1c2224"), eased=3.0):
    """A bar of polished steel seen from over it, its long edges eased with a file."""
    pen.no_stroke()
    lit, near, middle, far, dark = tones
    pen.fill(Gradient.linear(x, y, x, y + high, [(lit, 0), (lit, eased / high * 0.6), (near, eased / high), (middle, 0.52), (far, 1 - eased / high), (dark, 1 - eased / high * 0.8), (dark, 1)]))
    pen.rect(x, y, wide, high)


def screw(pen: Graphics, x: float, y: float, radius: float, slot: float):
    pen.no_stroke()
    pen.fill("#0d1113")
    pen.circle(x + 0.6, y + 0.9, radius + 1.2)
    pen.fill(turned_steel(x, y, "#1d2b45", "#7f97c4"))          # blued
    pen.circle(x, y, radius)
    pen.stroke("#080b10")
    pen.stroke_width(radius * 0.3)
    pen.no_fill()
    way = np.array([math.cos(slot), math.sin(slot)]) * radius * 0.92
    pen.line(*(np.array([x, y]) - way), *(np.array([x, y]) + way))


def lay_slide(pen: Graphics):
    """What stands still over the plate: the slide across it, and on that the tool in its box."""
    x, y = POINT
    bar(pen, -20, 14, WIDTH + 40, BRIDGE - 14, eased=5)
    pen.fill("#0c1011")
    pen.rect(-20, 24, WIDTH + 40, 3.2)
    pen.rect(-20, BRIDGE - 21, WIDTH + 40, 3.2)
    for at in range(60, WIDTH, 300):
        if abs(at - x) > 90 and not GEARS[0] - 170 < at < x:
            screw(pen, at, BRIDGE - 40, 8.5, at * 0.7)
            screw(pen, at, 44, 8.5, at * 0.3 + 1)
    # The tool: a square bar ground to a point, the flat of the grinding turned to the lamp. It is lifted toward its box, so
    # its shadow leaves it from the point on.
    pen.no_stroke()
    pen.fill((0.01, 0.015, 0.02, 0.55))
    pen.polygon([(x, y), (x + 14, y - 38), (x + 40, BRIDGE), (x + 12, BRIDGE), (x - 6, y - 46)])
    for corners, tones in (([(x, y), (x - 12, y - 46), (x - 12, BRIDGE - 6), (x + 1, BRIDGE - 6), (x + 1, y - 36)], ("#f2f6f4", "#9aa7aa")),
                           ([(x, y), (x + 12, y - 46), (x + 12, BRIDGE - 6), (x + 1, BRIDGE - 6), (x + 1, y - 36)], ("#5a676b", "#20282b")),
                           ([(x, y), (x - 12, y - 46), (x + 1, y - 62), (x + 12, y - 46)], ("#ffffff", "#b9c6c6"))):
        pen.fill(Gradient.linear(x, y, x, BRIDGE, [(tones[0], 0), (tones[1], 0.55), (tones[0], 1)]))
        pen.polygon(corners)
    # its box on the slide, and the head of the screw that lets it down
    pen.fill((0.01, 0.015, 0.02, 0.6))
    pen.rect(x - 50, 40, 112, BRIDGE - 22, 4)
    bar(pen, x - 56, 30, 112, BRIDGE - 22, ("#e8eeec", "#8b999d", "#5d6a6f", "#93a1a5", "#242b2e"))
    for side in (-38, 38):
        for down in (56, BRIDGE - 22):
            screw(pen, x + side, down, 7, side * down)
    pen.fill("#0f1315")
    pen.circle(x + 1, 129, 37)
    pen.fill(turned_steel(x, 128, "#59666b", "#eef3f1"))
    pen.circle(x, 128, 35)
    pen.stroke("#12181a")
    pen.stroke_width(0.9)
    for mark in range(50):
        way = np.array([math.cos(mark * tau / 50), math.sin(mark * tau / 50)])
        pen.line(*(way * (28 if mark % 5 else 24) + (x, 128)), *(way * 33 + (x, 128)))
    pen.no_stroke()
    pen.fill(turned_steel(x, 128, "#30393c", "#aab6b7"))
    pen.circle(x, 128, 17)


def chip(pen: Graphics, loops: float):
    """What the tool lifts out of the groove comes away in a curl, which grows until its own weight breaks it off."""
    x, y = POINT
    grown = min(1, loops % 41 / 36)
    along = np.linspace(0, 1, 420)[: max(3, int(420 * grown))]
    turn, radius = along * tau * 8.5 - pi / 2, 2.5 + 7.5 * along ** 0.8
    # A coil seen from the side of it: narrow along its axis, and as wide as it is across.
    way, across = np.array([0.93, 0.36]), np.array([-0.36, 0.93])
    line = np.array([x + 2, y + 1]) + (92 * along + 0.42 * radius * np.cos(turn))[:, None] * way + (radius * (np.sin(turn) + 1) - 3)[:, None] * across
    pen.no_stroke()
    pen.fill((0.01, 0.015, 0.02, 0.40))
    pen.path(swelling(line + (5, 8), np.full(len(line), 0.8)))
    near = np.cos(turn) > 0
    for part, tone in ((~near, "#49565a"), (near, "#f4f9f7")):                # the inside of the coil first, then what lies over it
        pen.fill(tone)
        for begin, end in np.flatnonzero(np.diff(np.r_[False, part, False].astype(int))).reshape(-1, 2):
            if end - begin > 2:
                pen.path(swelling(line[begin:end + 1], np.full(len(line[begin:end + 1]), 0.85)))


# ------------------------------------------------------------------ what is done to the sheet by hand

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


# The turner writes the whole of his name without lifting a broad pen; the transferrer has a fine one, and somewhere else
# to be.
TURNER = (
    [(1, -25), (5, -34), (13, -38), (18, -33), (14, -16), (8, 6), (1, 20), (-7, 21), (-9, 13), (1, 4), (15, -4), (26, -14), (34, -29), (38, -35), (38, -22),
     (35, -1), (39, -15), (47, -31), (51, -33), (50, -18), (47, -2), (52, -16), (60, -30), (63, -31), (62, -16), (60, -3), (64, 0), (71, -5), (79, -11),
     (74, -11), (71, -4), (74, 0), (79, -3), (80, -9), (78, -12), (83, -9), (89, -13), (96, -25), (100, -35), (97, -38), (93, -28), (90, 0), (92, -7),
     (97, -12), (100, -10), (99, -3), (102, 0), (107, -4), (112, -13), (114, -9), (119, -11), (118, -4), (122, 0), (134, -4), (152, -13), (166, -16),
     (158, -5), (120, 7), (70, 12), (44, 11), (52, 7), (90, 9)],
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
            pen.fill((0, 0.9, 0.6))                       # where the pen stood
            for x, y, half in part[0], *(part[-1:] if left >= 0 else ()):
                pen.circle(x, y, half * 0.9 + 0.1)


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
    """What is in the sheet: in red the wire that was sewn to the mould, in green silk let into the wet pulp as a band."""
    pen.clear((0, 0, 0))
    chance = np.random.default_rng(4)
    wire = coil(Chuck(190, 150), wave(100, 22, 9), 26, 28, points=60)[0] + (HEAD[0], 905)
    pen.no_fill()
    pen.stroke_linejoin("round")
    for weight, thin in ((5.0, 0.16), (3.4, 0.42), (1.8, 0.78)):                # round, so thinnest under its middle
        pen.stroke((thin, 0, 0))
        pen.stroke_width(weight)
        pen.path(Path.polygon(wire))
    ways = np.gradient(wire, axis=0)[::15]
    pen.no_stroke()
    pen.fill((1, 0, 0))
    pen.instances(Path.rect(-0.7, -3.6, 1.4, 7.2), wire[::15], rotate=np.arctan2(ways[:, 1], ways[:, 0]))       # its stitches
    pen.no_fill()
    pen.stroke_linecap("round")
    for _ in range(170):
        x, y, heading = SILK + chance.uniform(-12, 12), chance.uniform(-20, HEIGHT + 20), chance.uniform(0, tau)
        steps = np.cumsum(chance.normal(0, 0.16, 12)) + heading
        points = (x, y) + np.cumsum(np.stack([np.cos(steps), np.sin(steps)], -1), 0) * chance.uniform(0.7, 1.3)
        pen.stroke((0, 1, float(chance.random() < 0.3)))
        pen.stroke_width(0.7)
        pen.path(Path.polygon(points, closed=False))


SILK = MARGINS[1] - 235                               # the middle of its band


def lay_ground(pen: Graphics, oval: Case):
    """What is flat: in red the tint the sheet was printed with first, in green what the plate was scratched by on its way
    here, in blue the fibres of the paper."""
    pen.clear((0, 0, 0))
    chance = np.random.default_rng(9)
    left, right = INSIDE                                # it turns back under the border
    pen.no_fill()
    pen.stroke((1, 0, 0))
    pen.stroke_width(0.75)
    pen.path(Path.polygon(rows(lambda y: left - 5, lambda y: right + 5, UPPER + 44, LOWER - 42, 3.9,
                               lambda x, y: 4.2 * np.cos(x * tau / 74 + 1.5 * np.sin(y / 37)) + 2.0 * np.cos(x * tau / 213 + y / 60)), closed=False))
    pen.no_stroke()
    pen.fill((0, 0, 0))
    pen.path(oval.shape(17).transformed((1, 0, 0, 1, *HEAD)))
    pen.path(panel_shape(8))
    with pen.layer(blend_mode="plus-lighter"):
        pen.no_fill()
        for index in range(26):
            at, heading, far = chance.uniform((0, 0), (WIDTH, HEIGHT)), chance.uniform(0, tau), chance.uniform(40, 520) if index % 3 else 900
            way = np.array([math.cos(heading), math.sin(heading)])
            bent = at + way * far / 2 + np.array([-way[1], way[0]]) * chance.normal(0, far * 0.04)
            pen.stroke((0, chance.uniform(0.25, 0.9), 0))
            pen.stroke_width(chance.uniform(0.35, 0.8))
            pen.path(shapes.curve([at, bent, at + way * far]))
    with pen.layer(blend_mode="plus-lighter"):
        pen.no_fill()
        pen.stroke_width(0.8)
        for bend in (0.5, -1.2, 2.2, -2.8, 0.1):
            count = 6000
            pen.stroke((0, 0, 0.34))
            pen.instances(shapes.curve([(-7, 0), (-2, bend), (3, -bend * 0.6), (8, bend)]), chance.uniform((0, 0), (WIDTH, HEIGHT), (count, 2)),
                          rotate=chance.uniform(0, tau, count), scale=chance.uniform(0.25, 1.0, count), blend_mode="plus-lighter")


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=STILL, duration=DURATION)
def engine_turning():
    clock = use_time()

    def lit(time: float) -> float:
        begins, takes = CUES["held"]
        return motion.tween(time, 0, 1, 0.8, delay=begins, easing="sine-in-out") - motion.tween(time, 0, 1, 0.8, delay=begins + takes - 0.8, easing="sine-in-out")

    def share(name: str, time: float, easing="linear") -> float:
        begins, takes = CUES[name]
        return motion.tween(time, 0, 1, takes, delay=begins, easing=easing)

    once(LOOPS, TURNS)
    headpiece, corner, coupons = head(), corner_figure(), coupon_figures()
    heart, deepness = heart_line()
    net = panel_lines()
    bands = [Band(*band) for band in BANDS]
    slips = [(SLIP[0] + (index % COLUMNS + 0.5) * CELL[0], SLIP[1] + index // COLUMNS * CELL[1] + 73) for index in range(COLUMNS * ROWS)]
    oval_line, ring_line = headpiece.lines

    def at(pen: Graphics, place, draw, scale=1.0):
        with pen.state():
            pen.translate(*place)
            pen.scale(scale)
            draw(pen)

    # the dies: all of them cut before, but for the line of the oval

    def lay_dies(pen: Graphics):
        def lines(figure):
            return lambda pen: cut(pen, figure.lines, 0.85, figure.weight)

        def heart_in(pen):
            pen.no_stroke()
            pen.fill(deep(0.85))
            pen.path(swelling(heart, deepness))

        pen.clear((0, 0, 0))
        for band in bands:
            for strand in band.strands:
                cut(pen, [strand], 0.85, 0.6)
            band.laid(pen, 0.85)
        for place in KNOTS:
            at(pen, place, lambda pen: (pen.no_stroke(), pen.fill(deep(0)), pen.path(corner.case.shape(corner.case.gap))), KNOT)
            at(pen, place, lines(corner), KNOT)
        for place, figure in zip(slips, coupons):
            at(pen, place, lines(figure), SMALLER)
        at(pen, PANEL[:2], lambda pen: cut(pen, net, 0.85, 0.7))
        at(pen, HEAD, heart_in)
        at(pen, HEAD, lambda pen: cut(pen, [ring_line], 0.85, 0.8))
        at(pen, HEAD, lambda pen: dated(pen, oval_line, 0.8))
        with pen.layer(blend_mode="plus-lighter"):          # and in blue what the roller leaves where a letter is still to be cut
            lay_panel(pen, net, lambda depth: (0, 0, depth))

    # the plate, as the rollers leave it

    def one(pen: Graphics):
        """The figure 1 left standing in the boss that the tool cannot reach."""
        pen.no_stroke()
        pen.fill(deep(0))
        pen.path(Path.polygons([piece * 0.27 - (6.6, 13.5) for piece in roman("1", 24.0, 8.0)]))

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
        lay_panel(pen, net, deep)

    # what is cut by hand, in the order it is cut

    graver = Graver()
    left, right = MARGINS
    arch = OVAL.place(np.linspace(-1.25, 1.25, 400), np.full(400, 246 + 20.0)) + HEAD
    run = np.r_[0, np.cumsum(np.hypot(*np.diff(arch, axis=0).T))]

    def over_the_oval(at):
        ends = np.array([[np.interp(run[-1] / 2 + at + step, run, arch[:, axis]) for axis in (0, 1)] for step in (-1, 1)])
        return ends.mean(0), math.atan2(*(ends[1] - ends[0])[::-1])

    graver.roman("INCORPORATED UNDER THE LAWS OF THE CIRCLE", 0, 0, 18, stem=22, hair=6, spacing=24, anchor=0.5, along=over_the_oval, shade=2.6)

    def figure_under(name: str, value: str, x: float, y: float):
        graver.roman(name, x, y, 9, anchor=0.5)
        graver.line(np.array([(x - 36, y + 6), (x + 36, y + 6)]), 0.7)
        graver.roman(value, x, y + 37, 25, stem=25, hair=6, spacing=12, anchor=0.5)

    figure_under("Lobes", f"{LOBES}", left + 62, 152)
    figure_under("Feet of Line", f"{int(length_of(oval_line) / INCH / 12)}", right - 62, 618)

    graver.script("This Certifies that the Bearer is entitled to", HEAD[0], 713, 17, anchor=0.5, heavy=9.6)
    graver.raised("ONE LINE WITHOUT A BREAK", HEAD[0], PANEL[1] + 17, 37)
    clause = (f"set going at the Oval above and turned {in_words(LOOPS)} times upon itself in going {in_words(TURNS)} times about it, "
              "until it came again upon the Place where it was begun; "
              f"and to {in_words(len(coupons))} other Figures attached, no two of them set up alike. "
              "The Bearer may at any time put a finger to it here, and follow it home.")
    size = next(size for size in np.arange(12, 4, -0.1) if len(broken(clause, (right - left) / size * 40)) <= 3)
    for index, line in enumerate(broken(clause, (right - left) / size * 40)):
        graver.script(line, HEAD[0], 851 + index * 36, size, anchor=0.5, heavy=9.4, light=2.2)

    ratio = Fraction(LOOPS, TURNS)
    pairs = train(ratio)
    turns_of = f"{LOOPS // TURNS} {LOOPS % TURNS}/{TURNS}"
    tables = ((left, "The Setting of the Lathe", [("Loops", f"{LOOPS:,}"), ("Turns of the Plate", f"{TURNS}"), ("Loops to a Turn", turns_of),
                                                  ("Comes Home Within", f"{math.hypot(*(oval_line[-1] - oval_line[0])) / INCH:.3f} in.")]),
              (right - 290, "The Wheels That Turn It", [(name, f"{teeth} to {leaves}") for name, (teeth, leaves) in zip(("First Pair", "Second", "Third"), pairs)]
               + [("Multiplied Together", turns_of)]))
    for x, title, table in tables:
        graver.roman(title, x + 145, 968, 11.5, stem=21, spacing=20, anchor=0.5)
        for row, (name, value) in enumerate(table):
            y = 989 + row * 17
            graver.roman(name, x, y, 8.6)
            graver.roman(value, x + 290, y, 8.6, anchor=1)
            graver.line(np.array([(x, y + 4.8), (x + 290, y + 4.8)]), 0.45)

    module = 1.72
    long = sum(sum(pair) for pair in pairs) * module / 2
    placed = train_in_line(graver, HEAD[0] - long / 2 + 28, 1046, pairs, module)
    for (x, y, teeth, _), way in zip((at for pair in placed for at in pair), (-2.5, 1.45, -1.0, 1.45, -0.9, 0.0)):
        out = np.array([math.cos(way), math.sin(way)])
        edge = np.array([x, y]) + out * (teeth / 2 + 2.5) * module
        note = np.array([x, y]) + out * max((teeth / 2 + 8) * module, 70 if way > 1 else 0)
        graver.line(np.array([edge, note]), 0.6)
        graver.roman(f"{teeth}", *(note + out * 8 + (0, 4)), 9, anchor=0.5)

    total = (sum(map(length_of, headpiece.lines)) + length_of(heart) + sum(band.length() for band in bands)
             + SMALLER * sum(figure.length for figure in coupons) + KNOT * len(KNOTS) * corner.length)
    graver.roman("Cut on the Geometrical Lathe, taken up on the Roller and laid down in the Plate", LEFT + 56, LOWER + 51, 7)
    graver.roman(f"In Oval, Border and Coupons, {measure(total)} of Line", RIGHT - 56, LOWER + 51, 7, anchor=1)

    x0, y0, width, height = SLIP
    for index, figure in enumerate(coupons):
        x, y = slips[index]
        ratio = figure.ratios[0]
        lines = in_words(len(figure.lines))
        graver.roman(f"{ratio.numerator} to {ratio.denominator}", x, y + 78, 9.6, stem=20, anchor=0.5)
        graver.roman(f"{lines.capitalize()} Line{'s' if len(figure.lines) > 1 else ''}, {measure(figure.length * SMALLER)}", x, y + 90, 7, anchor=0.5)
        for row, (teeth, leaves) in enumerate(train(ratio)):
            graver.roman(f"{teeth}/{leaves}", x - CELL[0] / 2 + (7 if index % COLUMNS else 3), y - 73 + 12 + row * 8.4, 6)
    for x in np.linspace(x0, x0 + width, COLUMNS + 1)[1:-1]:
        graver.line(np.array([(x, y0), (x, y0 + height)]), 0.6)
    for y in np.linspace(y0, y0 + height, ROWS + 1)[1:-1]:
        graver.line(np.array([(x0, y), (x0 + width, y)]), 0.6)

    signing = 1124
    for x, office in (left, "Turner"), (right - 290, "Transferrer"):
        graver.line(np.array([(x, signing), (x + 290, signing)]), 0.7)
        graver.roman(office, x, signing + 14, 8)

    dies, plate, made, ground, added = (Graphics(WIDTH, HEIGHT) for _ in range(5))
    lay_dies(dies)
    lay_plate(plate)
    graver.drawn(plate)
    strew(made)
    lay_ground(ground, headpiece.case)
    slide = Graphics(WIDTH, HEIGHT / 3)
    lay_slide(slide)

    # what is done to the sheet once it is off the plate

    large, small = NumberingBox(40, 3), NumberingBox(19, 8)
    names = [signature(TURNER, left + 104, signing - 7, 1.25, 0.42, 0.30, 1.9), signature(TRANSFERRER, right - 214, signing - 4, 1.2, 0.70, 0.22, 1.35)]

    def add(time: float):
        """The number, struck by the box at each side and on every coupon in turn, and the two names."""
        added.clear()
        struck = share("numbered", time) * (2 + len(coupons))
        chance = np.random.default_rng(12)
        for index in range(int(struck)):
            turn, ink = chance.normal(0, 0.006), chance.uniform(0.72, 1)
            if index < 2:
                x, y = ((right, 176), (left + 6 * large.pitch, 655))[index]
                large.stamp(added, f"{LOOPS:06}", x, y, turn, ink)
            else:
                x, y = slips[index - 2]
                small.stamp(added, f"{index - 1:02}", x + CELL[0] / 2 - 7, y - 73 + 18, turn, ink)
        going = share("signed", time)
        write(added, names[0], motion.clamp(going / 0.55))
        write(added, names[1], motion.clamp((going - 0.6) / 0.4))

    even = OVAL.place(np.linspace(0, tau * TURNS, len(oval_line)), np.full(len(oval_line), COURSE))
    home = np.array([WIDTH - HEAD[0], HEAD[1]])

    def in_the_lathe(time: float):
        """How the plate lies: how it is turned, what stands still under the point of the tool, and how far it has slid."""
        cut_so_far = gone(time)
        turn = cut_so_far * TURNS
        angle = OVAL.angle(turn * tau) if 0 < cut_so_far < 1 else 0.0
        # What the plate does for each loop can be followed while they are few to the second; past that only its middle can.
        quick = (gone(time + 0.02) - gone(time - 0.02)) / 0.04 * LOOPS
        followed = 1 - motion.clamp((quick - 9) / 26)
        near = min(int(cut_so_far * (len(oval_line) - 1)), len(oval_line) - 1)
        aside = (oval_line[near] - even[near]) * followed if 0 < cut_so_far < 1 else np.zeros(2)
        lifted = share("homed", time, "sine-in-out")
        stands = np.array([POINT[0], POINT[1] + COURSE]) * (1 - lifted) + home * lifted
        return angle, stands, np.array([-OVAL.over * math.sin(angle) - aside[0], aside[1]]), lifted, turn

    done = []

    def draw(pen: Graphics):
        time = clock()
        begins, takes = CUES["cut"]
        if not done:
            add(time)
            if time > sum(CUES["signed"]):
                done.append(True)
        angle, stands, slid, lifted, turn = in_the_lathe(time)
        withdrawn = lifted * (BRIDGE + 160)
        pen.image(shader(SURFACES, dies, plate, made, added, ground, step=motion.clamp((time - begins) / takes),
                         home=tuple(home), about=(math.cos(angle), -math.sin(angle)), chuck=(*stands, *slid), bridge=BRIDGE - withdrawn if lifted < 1 else 0.0,
                         taken=-200 + share("taken", time, "sine-in-out") * (WIDTH + 400), lettered=share("lettered", time),
                         inked=share("inked", time), pressed=-300 + share("pressed", time, "sine-in-out") * (WIDTH + 600) if time > CUES["pressed"][0] else -1000,
                         turned=share("turned", time, "sine-in-out"), lamp=-2.3 + 0.5 * math.sin(time * 0.35),
                         held=lit(time), strip=STRIP, knife=share("parted", time) * (HEIGHT + 60),
                         gap=motion.tween(time, 0, 9, 1.0, delay=sum(CUES["parted"]) + 0.1, easing="sine-in-out"), plate=PLATE, sheet=SHEET),
                  0, 0, WIDTH, HEIGHT)
        if lifted < 1:
            with pen.state():
                pen.translate(0, -withdrawn)
                pen.image(slide, 0, 0, WIDTH, HEIGHT / 3)
                wheelwork(pen, pairs, turn * tau, (gone(time) - gone(time - 1 / 60)) * TURNS * tau)
                if 0 < gone(time) < 1:
                    chip(pen, gone(time) * LOOPS)
        since = time - CUES["followed"][0]
        if since > 0 and share("held", time) < 1:
            follow(pen, since / CUES["followed"][1], 1 - max(lit(time), share("held", time)))

    per_loop = (len(oval_line) - 1) // LOOPS
    thread = oval_line[:-1] + HEAD
    last_of_it = 64 * per_loop

    def follow(pen: Graphics, since: float, shown: float):
        """The end of the line, gone over with a finger: a bead of red runs along it with a short tail, and comes home to
        where the line was begun."""
        gone_over = last_of_it * motion.tween(since, 0, 1, 1, easing="sine-in-out")
        near = len(thread) - last_of_it + int(gone_over)
        x, y = thread[near % len(thread)] + (thread[(near + 1) % len(thread)] - thread[near % len(thread)]) * (gone_over % 1)
        tail = np.arange(max(near - int(1.6 * per_loop), len(thread) - last_of_it), near + 1)
        pen.no_stroke()
        if len(tail) > 2:
            fades = np.linspace(0, 1, len(tail))
            pen.fill((0.80, 0.13, 0.09, 0.9 * shown))
            pen.path(swelling(np.r_[thread[tail[:-1] % len(thread)], [(x, y)]], 1.1 * fades))
        pen.fill((0.80, 0.10, 0.07, shown))
        pen.circle(x, y, 4.2)
        pen.fill((1, 0.80, 0.72, 0.9 * shown))
        pen.circle(x - 1.3, y - 1.4, 1.1)

    return canvas(draw, width=WIDTH, height=HEIGHT)
