"""The first plate of Chladni's sound figures, 1787: rung in brass, cut in copper, and printed.

A round plate that is bowed at its edge does not move everywhere. Sand strewn
on it is thrown off the parts that do and comes to lie on the lines that do
not. Ernst Chladni found this, and Capieux of Leipzig engraved what he saw:
twelve discs in the order of their tones, each with its number and the letters
that his text goes by. Both men are at work here. On the right, at the corner
of the table, a disc of brass is held in a clamp by one still place and bowed
at another; on the left lies the copper, the wrong way round, and what the
sand has just drawn is cut into it. When all twelve are cut the plate is inked
and wiped, a damp sheet is pulled from it and turned, and the discs are rung
once more, slowly, beside the clean proof.

The copper is set out first with a dry point, which only scratches: the lines
that the discs stand on, the lines at equal angles, and the compass circles
whose points stand outside a disc. Then the graver goes over it.

Nothing in the stars is drawn by eye. The shape a disc bends into is worked out
from the equation of a thin plate with a free edge, and a grain lies still
where the disc moves less than an eightieth of what its rim does. In the middle
nothing moves much, and the more lines there are the wider that middle is: so
the stars grow from a needle to a black sun with fourteen rays. The sheet of
notes shows it for all six and marks beside each what the engraver cut. The
tones come from the same equation, and how often the disc swings in a second
from its brass. A line of the notes is written when its disc has sounded.

Two of the twelve are not sand. In 3 and 5 a bowl of water is bowed at its
edge. The bow's bite sends rings in over the water; then the parts of the edge
that swing raise it in ribs, as close as water carries waves half as quick as
the tone, and between them it stays smooth. The graver has that short and dark
at the rim, running out in hairs. And in 7, 9 and 10 the disc is held off its
middle, so the same tones as in 6 and 8 have other lines, which are arcs of
circles here, struck from the points that the dry point left.

EDIT THESE FIRST
  STILL: how little of the rim's motion leaves a grain lying. Larger, and every star grows.
  HEAP: how much wider the sand lies than the line it lies on.
  BENDS: how a sheet of the metal narrows as it is stretched, a third for brass. It moves the tones and the stars.
  ACROSS, THICK, STIFF, HEAVY: the disc in metres, and its brass. They make every tone higher or lower alike.
  THROWN: how hard the bowl must swing at a place to throw the water there, against the most it swings. Less, and the
    white stars shrink.
  FIGURES: where each figure stands, how many lines it has, its letters, and by which of them it is held and bowed.
  COPPER, BRASS, SAND, PAPER, INK, BROWN: what everything is made of.
  LEAN, OUTWARD, EYE: how far the bow leans along the rim and away from it, and how high over the disc the eye is.
  SET, FIRST, QUICK: when the copper is set out, when the first disc is laid down, and how long each has the first time.
  WIPED, TURNED: when the plate is inked and wiped, and when its print is pulled and turned.
  AGAIN, SLOW: when the discs are rung beside the proof, and how long each has then.
"""

from dataclasses import dataclass, field
from functools import cache
from math import atan2, ceil, cos, hypot, log2, pi, radians, sin, sqrt, tan, tau

import numpy as np

from sigil import Graphics, Path, brush, motion, sketch, use_time
from sigil.color import rgba
from sigil.compositor import shader
from sigil.elements import canvas

WIDTH, HEIGHT = 2560, 2020
BED = 1600                                            # how much of the width the copper and its print have
SCALE = 0.9756                                        # of the plate's own measures, to units
RADIUS = 179 * SCALE
FRAME = 48.0, 148.0, 48 + 1469 * SCALE, 148 + 1824 * SCALE
PLATE = 20.0, 34.0, 1540.0, 1986.0
LEAF = -14.0, -16.0, 1577.0, 2036.0                   # only its right side ends within the picture

DISC, WIDE = (2046.0, 492.0), 288.0                   # the middle of the disc on the table, and from there to its rim
EDGE = DISC[0] + 0.42 * WIDE                          # where the table ends: the bow needs room to go down past it
CARD = 1636.0, 950.0, 2524.0, 1990.0                  # the sheet of notes

STILL, HEAP, BENDS = 1 / 80, 0.022, 0.33
ACROSS, THICK, STIFF, HEAVY = 0.120, 0.00054, 1.0e11, 8500.0
MILLIMETRE = WIDE / (ACROSS * 500)                    # what one is on the table, in units
THROWN = 0.17
HELD = 0.02                                           # the first disc is fixed in its middle, by a screw so wide
LEAN, OUTWARD, EYE = radians(13), radians(2), 1000.0  # the eye is so many millimetres over the disc

SET = 0.2, 2.6                                        # each pair is when a thing begins and how long it takes
FIRST, QUICK = 2.6, 2.1
CUTS = FIRST + 12 * QUICK + 0.8                       # when the last line of the plate is cut
WIPED, TURNED = (CUTS + 0.3, 1.9), (CUTS + 2.5, 1.9)
AGAIN, SLOW = CUTS + 4.8, 3.9
STRUCK = AGAIN + 3.76 * SLOW                          # the fourth disc still sounds, and its sand has come to lie
LOOP = AGAIN + 12 * SLOW

LIGHT = np.array([-0.62, -0.78])                      # the window is at the upper left of everything
PAPER, INK, NOTES, BROWN = "#ece2cb", "#1d1916", "#c6c3b8", "#4a2a14"
COPPER, BRASS, GLAZE = "#c98062", "#b79d62", "#f1f1ea"
SAND = ["#e9dcbd", "#dcc79c", "#c8ab78", "#b08d5e", "#f0e8d4", "#94795a", "#d3bd95"]

ENGRAVED = "Didot, 'Bodoni 72', 'Bodoni Moda', serif"
PENNED = "'Snell Roundhand', 'Savoye LET', 'Apple Chancery', cursive"


# ------------------------------------------------------------------ how a disc moves

def cylinder(order: int, at: np.ndarray) -> dict[str, np.ndarray]:
    """The four functions that a plate's bending is made of: two that wave and two that do not.

    These are the Bessel functions of a whole order. NumPy has only the third of them, and that for order 0 alone, and
    the package that has them all is not one that a sketch can count on, so they are summed here from their
    integrals."""
    at = np.asarray(at, float)[..., None]
    turn = (np.arange(240) + 0.5) / 240 * pi
    far = (np.arange(900) + 0.5) / 900 * 9.0
    ends = np.exp(order * far) + (-1) ** order * np.exp(-order * far)
    return {
        "J": np.cos(order * turn - at * np.sin(turn)).mean(-1),
        "I": (np.exp(at * np.cos(turn)) * np.cos(order * turn)).mean(-1),
        "Y": np.sin(at * np.sin(turn) - order * turn).mean(-1) - (ends
                                                                  * np.exp(-at * np.sinh(far))).sum(-1) * 0.01 / pi,
        "K": (np.exp(-at * np.cosh(far)) * np.cosh(order * far)).sum(-1) * 0.01,
    }


def edges(lines: int, wave: float, held: float) -> tuple[list[str], np.ndarray]:
    """What must come to nothing for the disc to sound: the bending and the push at its free edge, and where it is held
    also its motion and its slope."""
    names = ["J", "I", "Y", "K"] if held else ["J", "I"]
    rows = []
    for radius in (1.0, held) if held else (1.0,):
        here, below = cylinder(lines, wave * radius), cylinder(lines - 1, wave * radius)
        value = np.array([here[name] for name in names])
        slope = np.array([(-1 if name == "K" else 1) * below[name] for name in names]) * wave - lines / radius * value
        if radius < 1:
            rows += [value, slope]
            continue
        sign = np.array([1 if name in "IK" else -1 for name in names]) * wave ** 2
        rows += [sign * value - (1 - BENDS) * (slope - lines ** 2 * value),
                 sign * slope + (1 - BENDS) * lines ** 2 * (value - slope)]
    return names, np.array(rows)


REACH = np.linspace(0, 1, 501)


@cache
def sounded(lines: int) -> tuple[float, np.ndarray]:
    """How fast a disc swings that is divided by so many lines through its middle, and how far it moves from the middle
    to the rim, half way between two of them, as a share of the rim."""
    held = HELD if lines == 1 else 0.0
    waves = np.linspace(0.6 + 0.8 * lines, 2.2 + 1.15 * lines, 160)
    signs = [np.linalg.det(edges(lines, wave, held)[1]) for wave in waves]
    first = int(np.flatnonzero(np.diff(np.sign(signs)))[0])
    low, high = waves[first], waves[first + 1]
    for _ in range(40):
        middle = (low + high) / 2
        same = np.sign(np.linalg.det(edges(lines, middle, held)[1])) == np.sign(signs[first])
        low, high = (middle, high) if same else (low, middle)
    names, rows = edges(lines, low, held)
    shares = np.linalg.svd(rows / np.abs(rows).max(1, keepdims=True))[2][-1]
    at = np.maximum(REACH, max(held, 1e-3))
    parts = cylinder(lines, low * at)
    moves = sum(share * parts[name] for share, name in zip(shares, names))
    return low ** 2, np.abs(moves / moves[-1])


def higher(lines: int) -> float:
    """How many semitones a disc sounds above the one with two lines, its lowest when it is not fixed anywhere."""
    return 12 * log2(sounded(lines)[0] / sounded(2)[0])


def hub(lines: int) -> float:
    """How far out the disc is still half way between two lines: where the hollow between two rays of its star is."""
    return float(np.interp(STILL, sounded(lines)[1], REACH))



@cache
def ray(lines: int) -> np.ndarray:
    """Half the angle that a ray of the star takes up, at every distance from the middle. The disc moves least on its
    line; to either side a grain is still up to `STILL`, and those thrown there lie against it."""
    moves = sounded(lines)[1]
    aside = np.linspace(0, pi / 2, 721)[:, None]
    against = HEAP * (1 - REACH) * moves * lines / np.maximum(REACH, 0.02) * np.cos(aside)
    lies = np.sin(aside) * moves - STILL - against < 0
    return np.where(lies, aside, 0).max(0) / lines


def second(lines: int) -> float:
    """How often in a second the disc swings: what its shape gives, times the stiffness of a sheet so thick over the
    weight of it."""
    plate = STIFF * THICK ** 2 / (12 * HEAVY * (1 - BENDS ** 2))
    return sounded(lines)[0] * sqrt(plate) / (tau * (ACROSS / 2) ** 2)


@cache
def ribs(lines: int) -> float:
    """How far apart the ribs stand on water that is shaken at the tone of the disc, in metres. They rise and fall once
    while its edge swings twice, and waves so short are carried by the water's skin more than by its weight."""
    waves = np.linspace(100, 20000, 40000)
    swings = np.sqrt(9.81 * waves + 7.3e-5 * waves ** 3) / tau
    return tau / float(np.interp(second(lines) / 2, swings, waves))


# ------------------------------------------------------------------ the twelve figures

@dataclass(frozen=True)
class Figure:
    """A figure of the plate. Angles are degrees from the top, clockwise, and lengths shares of the disc."""
    number: int
    middle: tuple[float, float]                       # as measured on the plate, with the engraver's own wandering
    lines: int
    letters: str = ""                                 # "n 0, m 90 1.16": a letter, its angle, how far out if not 1.15
    bowed: tuple[str, float] = ("", 0)
    held: tuple[str, float, float] = ("middle", 0, 0)
    arm: float | None = None                          # which way the clamp comes in, if not between two lines
    water: bool = False
    arcs: tuple = ()                                  # the angle and distance of a compass's point, and how it opens
    hub: float = 0.0                                  # how far out its hollows are cut on the plate

    @property
    def place(self) -> np.ndarray:
        return (np.array(self.middle) - (48, 153)) * SCALE + FRAME[:2]

    @property
    def lettered(self) -> list[tuple[str, float, float]]:
        words = [entry.split() for entry in self.letters.split(",") if entry]
        return [(letter, float(angle), float(*out or (1.15,))) for letter, angle, *out in words]


EIGHT = "g 0, p 45, q 90, n 135, t 180, m 225, r 270, f 315"
TWELVE = "h 0, q 30, g 60, r 90, t 120, p 150, f 180, b 210, o 240, ∂ 270, n 300, m 330"
FIGURES = [
    Figure(1, (289, 394), 1, "n 0, m 90 1.17, p 180, q 270", ("m", 90), hub=0.05),
    Figure(2, (776, 392), 2, EIGHT, ("p", 45), ("g", 0, 1), hub=0.11),
    Figure(3, (1253, 392), 2, EIGHT, ("p", 45), ("g", 0, 1), water=True),
    Figure(4, (293, 845), 3, TWELVE, ("r", 90), ("f", 180, 1), hub=0.18),
    Figure(5, (776, 843), 3, "h 0, r 90, p 150, f 180, o 240, n 300", ("r", 90), ("f", 180, 1), water=True),
    Figure(6, (1261, 843), 4, "", ("", 67.5), hub=0.24),
    Figure(7, (297, 1304), 4, "n 312, f 48, p 163 0.34, s 205 1.13, r 158 1.13", ("f", 48), ("p", 180, 0.432), 214,
           arcs=((0, 0, 0), (297, 1.10, 0.58), (63, 1.10, 0.58), (180, 1.50, 1.068))),
    Figure(8, (780, 1292), 5, "", ("", 54), hub=0.36),
    Figure(9, (1257, 1296), 5, "k 308, n 52, p 312 0.15, q 197 0.43, o 202 1.14, m 165 1.13", ("n", 52),
           ("p", 180, 0.07), 277,
           arcs=((0, 0, 0), (306.4, 1.145, 0.495), (53.6, 1.145, 0.495), (180, 2.07, 2.00), (180, 1.52, 1.00))),
    Figure(10, (305, 1752), 5, "t 322 1.16, n 37, r 328 0.57, s 37 0.60, k 285 1.13, l 65 1.14", ("n", 37),
           ("r", 318, 0.469), 304,
           arcs=((306, 1.058, 0.606), (54, 1.058, 0.606), (0, 1.933, 1.613), (180, 1.836, 1.536), (180, 1.540, 0.850))),
    Figure(11, (780, 1744), 6, "", ("", 45), hub=0.42),
    Figure(12, (1257, 1748), 7, "", ("", 450 / 7), hub=0.46),
]


def heard(number: int) -> float:
    """When a disc is laid down the first time, while its figure is about to be cut."""
    return FIRST + QUICK * (number - 1)


def round_from_top(angle, out=1.0) -> np.ndarray:
    """A place on a disc by its angle from the top, in radians, and its distance from the middle."""
    return np.stack(np.broadcast_arrays(np.sin(angle) * out, -np.cos(angle) * out), -1)


def struck(arc, beyond=0.0) -> np.ndarray:
    """What of a compass's circle lies on the disc, from rim to rim, or so much further round. With the compass shut it
    is a line through the middle."""
    angle, out, opened = arc
    if not opened:
        return np.linspace(1, -1, 200)[:, None] * round_from_top(radians(angle))
    point = round_from_top(radians(angle), out)
    half = np.arccos((out * out + opened * opened - 1) / (2 * out * opened)) + beyond
    toward = atan2(-point[1], -point[0])
    turn = np.linspace(toward - half, toward + half, 200)
    return point + opened * np.stack([np.cos(turn), np.sin(turn)], -1)


def star(figure: Figure) -> tuple[list[np.ndarray], np.ndarray]:
    """The rays of a star, each from one hollow out to its tip at the rim and in again, and the star whole."""
    out = np.linspace(hub(figure.lines), 1, 160)
    half = np.interp(out, REACH, ray(figure.lines))
    # The graver comes out of the copper at a point.
    half = half * np.minimum((1 - out) / 0.3, 1) ** 0.6
    # Hollow meets hollow, whatever the steps of the angle were.
    half[0] = pi / 2 / figure.lines
    chance = np.random.default_rng(figure.number)
    rays = []
    for index in range(2 * figure.lines):
        unsteady = np.interp(out, np.linspace(0, 1, 40), chance.normal(0, 0.0015, 40)) / out * (1 - out) ** 0.3
        middle = index * pi / figure.lines
        rays.append(np.concatenate([round_from_top(middle - half + unsteady, out),
                                    round_from_top(middle + half + unsteady, out)[::-1]]))
    return rays, np.concatenate(rays)


def shaken(figure: Figure, angle, out):
    """How hard the water of a bowl is shaken at a place, 1 where the edge swings most and 0 on the lines and in the
    middle. It is the stillest shape between such an edge and such lines. Where it is over `THROWN` the water is
    thrown."""
    return out ** figure.lines * np.abs(np.sin(figure.lines * angle))


# ------------------------------------------------------------------ the plate is cut

@dataclass
class Graver:
    """Every cut of the plate in its order. How deep it goes is the red of the drawing, and when it was made the
    green."""
    cuts: list = field(default_factory=list)          # when, a path, how wide it is stroked or 0 to fill it, how deep
    words: list = field(default_factory=list)         # when, a text, where, how large, how deep

    def lines(self, begins: float, ends: float, runs, wide: float, deep: float, steps: int = 12):
        """Lines cut one after another, some to a step of the clock."""
        many = max(ceil(len(runs) / steps), 1)
        for step, first in enumerate(range(0, len(runs), many)):
            when = begins + (ends - begins) * step * many / len(runs)
            self.cuts.append((when, Path.polygons(runs[first:first + many], closed=False), wide, deep))

    def shapes(self, begins: float, ends: float, shapes, deep: float, steps: int = 12):
        many = max(ceil(len(shapes) / steps), 1)
        for step, first in enumerate(range(0, len(shapes), many)):
            when = begins + (ends - begins) * step * many / len(shapes)
            self.cuts.append((when, Path.polygons(shapes[first:first + many]), 0, deep))

    def swelling(self, begins: float, ends: float, line: np.ndarray, wide, deep: float, steps: int = 14):
        """One line as the graver cuts it: in at a point, wide where it is pressed, and out at a point."""
        along = np.gradient(line, axis=0)
        aside = along[:, ::-1] * (-1, 1) / np.hypot(*along.T)[:, None] * np.asarray(wide)[..., None] / 2
        cuts = np.array_split(np.arange(len(line)), min(steps, len(line) // 3))
        parts = [np.r_[part, min(part[-1] + 1, len(line) - 1)] for part in cuts]
        self.shapes(begins, ends, [np.concatenate([(line + aside)[part], (line - aside)[part][::-1]])
                                   for part in parts], deep, steps)

    def drawn(self, pen: Graphics):
        pen.clear((0, 0, 0))
        pen.stroke_linecap("round")
        for when, path, wide, deep in sorted(self.cuts, key=lambda cut: cut[0]):
            color = (deep, deep * min(max(when / CUTS, 0.004), 1), 0)
            pen.no_fill() if wide else pen.fill(color)
            pen.stroke(color) if wide else pen.no_stroke()
            if wide:
                pen.stroke_width(wide)
            pen.path(path)
        pen.no_stroke()
        pen.text_align("center", "alphabetic")
        for when, words, x, y, size, deep in self.words:
            pen.fill((deep, deep * min(when / CUTS, 1), 0))
            pen.text_style(ENGRAVED, size, font_style="italic")
            pen.text(words, x, y)


def cut_star(graver: Graver, figure: Figure, begins: float, ends: float):
    """The outline of every ray first, then the whole of it crossed three ways. The lines lie so close that they print
    black, but for the grains of copper left standing where three of them meet."""
    rays, whole = star(figure)
    at = lambda points: points * RADIUS + figure.place
    third = begins + (ends - begins) * 0.4
    for index, one in enumerate(rays):
        when = begins + (third - begins) * index / len(rays)
        graver.cuts.append((when, Path.polygon(at(one), closed=False), 1.1, 0.92))
        # At the tip the graver only just enters.
        graver.shapes(when, when, [at(one)[100:-100]], 0.9, 1)
    region = Path.polygon(at(whole))
    for course, angle in enumerate((8, 68, 128)):
        hatched = brush.hatch(region, 2.05, angle=f"{angle + figure.number * 7}deg", jitter=0.05, seed=figure.number)
        runs = [np.array(line.points(0.2)) for line in hatched.subpaths()]
        first = third + (ends - third) * course / 3
        graver.lines(first, first + (ends - third) / 3, runs, 1.58, 0.90 + 0.03 * course)


def cut_water(graver: Graver, figure: Figure, begins: float, ends: float):
    """Flicks of the graver in rows from the rim inward, each the way the water is thrown: thick and close at the rim,
    and running out in hairs where the water is quiet."""
    chance = np.random.default_rng(figure.number)
    lines, rows = figure.lines, 17
    for row in range(rows):
        # Along a row the water is shaken alike. The first is the rim itself.
        level = (1 + (THROWN ** (1 / lines) + 0.03 - 1) * row / (rows - 1)) ** lines if row else 0.0
        turn = np.linspace(0, tau, 2880, endpoint=False) + 1e-4
        swings = np.abs(np.sin(lines * turn))
        out = (np.minimum(level / swings, 1) ** (1 / lines)) if row else np.ones_like(turn)
        line = round_from_top(turn, out)
        length = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
        count = int(length[-1] * RADIUS / (1.05 + 1.35 * row / rows))
        at = (np.arange(count) + chance.uniform(0, 1, count)) / count * length[-1]
        angle = np.interp(at, length, turn)
        start = np.minimum(np.interp(at, length, out) + chance.normal(0, 0.011, count) * (row > 0), 0.996)
        here = shaken(figure, angle, start)
        quiet = np.clip((1 - here) / (1 - THROWN), 0, 1)
        # Downhill, to where it is shaken less: aside toward the nearer line, and inward.
        aside = -np.cos(lines * angle) * np.sign(np.sin(lines * angle))
        inward = np.abs(np.sin(lines * angle))
        way = round_from_top(angle + pi / 2) * aside[:, None] - round_from_top(angle) * inward[:, None]
        long = np.minimum(chance.uniform(0.055, 0.105, count), (here - 0.36 * THROWN) / (lines * start ** (lines - 1)))
        keep = (long > 0.014) & ((row == 0) | (swings[np.searchsorted(turn, angle).clip(0, len(turn) - 1)] > level))
        base = round_from_top(angle, start)
        across = way[:, ::-1] * (-1, 1)
        bow = chance.normal(0.005, 0.005, count)[:, None] * across
        wide = (chance.uniform(0.75, 1.15, count) * (0.0078 - 0.0046 * quiet))[:, None] * across
        long = long[:, None]
        blade = [base - wide * 0.4]
        for part, open_to, bent in ((0.35, 1, 0.8), (0.7, 0.55, 1)):
            blade.append(base + way * long * part - wide * open_to + bow * bent)
        blade.append(base + way * long)
        for part, open_to, bent in ((0.7, 0.55, 1), (0.35, 1, 0.8)):
            blade.append(base + way * long * part + wide * open_to + bow * bent)
        blade = np.stack([*blade, base + wide * 0.4], 1)[keep]
        first = begins + (ends - begins) * row / rows
        graver.shapes(first, first + (ends - begins) / rows, blade * RADIUS + figure.place, 0.9 - 0.3 * row / rows, 4)


def cut_lettering(graver: Graver):
    """The numbers and the letters round the discs, all upright, each cut after its figure. Last come the table's own
    number, whose T has a flourish of its own, and the graver's name below."""
    for figure in FIGURES:
        x, y = figure.place
        words = [(f"{figure.number}.", x - 0.88 * RADIUS, y - 1.03 * RADIUS, 41, 0.9)]
        for letter, angle, out in figure.lettered:
            across, down = round_from_top(radians(angle), out) * RADIUS + figure.place
            words.append((letter, across, down + 8, 32, 0.88))
        for index, word in enumerate(words):
            graver.words.append((heard(figure.number) + 2.0 + 0.7 * index / len(words), *word))
    right, ends = FRAME[2], CUTS - 0.1
    graver.words += [(ends - 0.4, "ab. I.", right - 62, FRAME[1] - 22, 58, 0.9),
                     (ends, "Capieux. sculps. 1786.", right - 92, FRAME[3] + 27, 19, 0.74)]
    # A bar that begins in a loop, and a leaning stem.
    corner = np.array([right - 158, FRAME[1] - 63])
    turn = np.linspace(0, 1, 60)
    curl = 2.2 + 4.6 * turn
    loop = np.stack([-3 + 18 * np.cos(curl), 11 - 11 * np.sin(curl)], -1)[::-1] * np.linspace(0.55, 1, 60)[:, None]
    bar = np.stack([loop[-1, 0] + turn[1:] * 58, loop[-1, 1] - 8 * np.sin(turn[1:] * 2.6) + turn[1:]], -1)
    bar = np.concatenate([loop, bar])
    pressed = np.sin(np.linspace(0, pi, len(bar))) ** 2
    graver.swelling(ends - 0.6, ends - 0.5, bar + corner, 1.2 + 3.0 * pressed, 0.9)
    stem = np.stack([34 - 11 * turn + 2 * np.sin(turn * pi), 4 + 37 * turn], -1)
    graver.swelling(ends - 0.5, ends - 0.4, stem + corner, 1.6 + 4.0 * np.sin(turn * pi) ** 0.6, 0.9)


def cut_frame(graver: Graver, begins: float):
    """Two rules, the outer the heavier, each side of them one long cut."""
    left, top, right, bottom = FRAME
    chance = np.random.default_rng(1786)
    for index, (inset, wide) in enumerate(((0, 3.3), (11, 1.4))):
        corners = [(left + inset, top + inset), (right - inset, top + inset),
                   (right - inset, bottom - inset), (left + inset, bottom - inset)]
        for side in range(4):
            along = np.linspace(0, 1, 120)
            start, stop = np.array(corners[side]), np.array(corners[(side + 1) % 4])
            unsteady = 1 + 0.10 * np.interp(along, np.linspace(0, 1, 16), chance.normal(0, 1, 16))
            when = begins + index * 0.5 + side * 0.12
            graver.swelling(when, when + 0.12, start + (stop - start) * along[:, None], wide * unsteady, 0.92
                            - 0.12 * index, 10)


def cut_arcs(graver: Graver, figure: Figure, begins: float, ends: float):
    """The lines of a figure that was struck with a compass, each in at a point and out at a point."""
    chance = np.random.default_rng(figure.number)
    along = np.linspace(0, 1, 200)
    each = (ends - begins) / len(figure.arcs)
    for order, arc in enumerate(figure.arcs):
        heavy = np.interp(along, np.linspace(0, 1, 34), chance.normal(3.1, 0.17, 34))
        heavy *= np.minimum(12 * along, 12 * (1 - along)).clip(0.45, 1)
        when = begins + each * order
        graver.swelling(when, when + each, struck(arc) * RADIUS + figure.place, heavy, 0.9)


def cut_plate() -> Graver:
    """The whole plate, in the order it is worked: the frame, the discs, their figures from the lowest tone up."""
    graver = Graver()
    cut_frame(graver, 1.7)
    chance = np.random.default_rng(1787)
    turn = np.linspace(0, tau, 361)
    for figure in FIGURES:
        # A compass that cuts goes in a hair deeper on the pull than on the push.
        wander = chance.normal(0, 0.0011, 72)
        rim = round_from_top(turn, 1 + np.interp(turn, np.linspace(0, tau, 73), np.r_[wander, wander[0]]))
        when = 2.3 + figure.number * 0.09
        graver.swelling(when, when + 0.35, rim * RADIUS + figure.place, 1.4 + 0.35 * np.sin(turn + figure.number), 0.78,
                        24)
        begins = heard(figure.number) + 0.8
        cut = cut_water if figure.water else cut_arcs if figure.arcs else cut_star
        cut(graver, figure, begins, begins + 1.5)
    cut_lettering(graver)
    return graver


def set_out(pen: Graphics):
    """What the dry point leaves before anything is cut: the lines that the discs stand on, the lines at equal angles,
    and for the figures struck with a compass its circles and the points that it stood in. How bright a scratch is is
    the red of the drawing, and when it was made the green."""
    pen.clear((0, 0, 0))
    pen.no_fill()
    begins, lasts = SET
    left, top, right, bottom = FRAME
    marks = []                                        # when, as a share of the work, a path, how wide, how bright
    for column in range(3):
        x = np.mean([figure.place[0] for figure in FIGURES[column::3]])
        marks.append((0.05 * column, [(x, top - 44), (x, bottom + 40)], 1.0, 0.62))
    for row in range(4):
        y = np.mean([figure.place[1] for figure in FIGURES[row * 3:row * 3 + 3]])
        marks.append((0.15 + 0.05 * row, [(left - 18, y), (right + 40, y)], 1.0, 0.62))
    for figure in FIGURES:
        when = 0.35 + 0.045 * figure.number
        at = lambda points: np.asarray(points) * RADIUS + figure.place
        for index in range(0 if figure.arcs else figure.lines):
            one = round_from_top(index * pi / figure.lines, 1.05)
            marks.append((when + 0.04 * index / figure.lines, at([one, -one]), 0.9, 0.72))
        for index, (angle, out, opened) in enumerate(figure.arcs):
            if not opened:
                continue
            point, circle = round_from_top(radians(angle), out), struck((angle, out, opened), 0.24)
            first = when + 0.03 * index
            for part in range(6):
                marks.append((first + 0.004 * part, at(circle[part * 33:part * 33 + 35]), 1.0, 0.9))
            marks.append((first, at([point, circle[100]]), 0.9, 0.7))
            for reach in ((0.04, 0), (0, 0.04)):
                marks.append((first, at([point - reach, point + reach]), 1.3, 1.0))
    for when, points, wide, bright in marks:
        pen.stroke((bright, bright * min((begins + lasts * when) / CUTS, 1), 0))
        pen.stroke_width(wide)
        pen.polygon(points, closed=False)


# ------------------------------------------------------------------ the reader's notes

NATURAL = {0: (0, 0), 1: (0, 1), 2: (1, 0), 3: (1, 1), 4: (2, 0), 5: (3, 0), 6: (3, 1), 7: (4, 0), 8: (4, 1),
           9: (5, 0), 10: (6, -1), 11: (6, 0)}
COLUMNS = [(1,), (2, 3), (4, 5), (6, 7), (8, 9, 10), (11,), (12,)]
STAFF, GAP = (44.0, 618.0, 846.0), 9.0                # the middle line between the two staves, and from line to line


def noted(lines: int) -> tuple[float, float, int]:
    """Where the note of a disc stands on the sheet, with the lowest tone of a free disc taken for the C below the
    middle one, and whether it is sharp or flat."""
    semitones = round(higher(lines))
    step, sharp = NATURAL[semitones % 12]
    column = next(index for index, numbers in enumerate(COLUMNS) if FIGURES[numbers[0] - 1].lines == lines)
    return 226 + column * 100, STAFF[1] - GAP / 2 * (semitones // 12 * 7 + step - 7), sharp


class Quill:
    """The reader's pen: how much ink a stroke holds is the red of the drawing, and when it was written the green. What
    the sheet has from the start is a drawing apart, so that a later stroke over a line leaves it whole until then."""

    def __init__(self, ruled: Graphics, written: Graphics):
        self.ruled, self.written, self.when = ruled, written, 0.0
        for pen in (ruled, written):
            pen.clear((0, 0, 0))
            pen.stroke_linecap("round")

    @property
    def pen(self) -> Graphics:
        return self.written if self.when else self.ruled

    def to(self, seconds: float):
        self.when = seconds / CUTS

    def color(self, much=0.85):
        return much, much * min(self.when, 1), 0

    def line(self, points, wide=1.2, much=0.75):
        self.pen.no_fill()
        self.pen.stroke(self.color(much))
        self.pen.stroke_width(wide)
        self.pen.polygon(points, closed=False)

    def cross(self, x, y, half=4.0, wide=1.3, much=0.95, turned=False):
        ends = [(half, 0), (0, half)] if turned else [(half, half), (half, -half)]
        for dx, dy in ends:
            self.line([(x - dx, y - dy), (x + dx, y + dy)], wide, much)

    def write(self, words: str, x: float, y: float, size=21.0, align="left", much=0.9, face=PENNED):
        self.pen.no_stroke()
        self.pen.fill(self.color(much))
        self.pen.text_style(face, size, font_weight=700 if face == PENNED else 400)
        self.pen.text_align(align, "alphabetic")
        self.pen.text(words, x, y)

    def dot(self, x, y, radius):
        self.pen.no_stroke()
        self.pen.fill(self.color())
        self.pen.circle(x, y, radius)


def write_stars(quill: Quill):
    """How far a disc moves from its middle outward, for two lines to seven, over the little that leaves a grain lying,
    and where the one passes the other: there the hollows of its star are."""
    left, foot, wide, high, most = 48.0, 386.0, 400.0, 255.0, 5.1
    level = high / most
    quill.to(0)
    quill.write(f"A disc of brass, {ACROSS * 1000:.0f} mm across and {THICK * 1000:.2f} mm thick", 40, 50, 29)
    quill.write("How far it moves, by how many lines it has", 40, 86, 21)
    quill.line([(left, foot - high), (left, foot), (left + wide, foot)], 1.4)
    quill.line([(left, foot - level), (left + wide, foot - level)], 1.1, 0.65)
    for words, y in (("is thrown", foot - level - 28), (f"1/{1 / STILL:.0f} of the rim", foot - level + 6),
                     ("lies", foot - 12)):
        quill.write(words, left + wide + 9, y, 19)
    for part, words in enumerate(("0", "", "¼", "", "½")):
        x = left + wide * part / 4
        quill.line([(x, foot), (x, foot + (9 if words else 5))], 1.0)
        quill.write(words, x, foot + 29, 19, "center")
    for lines in range(2, 8):
        figure = next(figure for figure in FIGURES if figure.lines == lines and figure.hub)
        quill.to(heard(figure.number) + 1.4)
        moves = np.minimum(sounded(lines)[1] / STILL, most)
        on = (moves < most) & (REACH < 0.6)
        points = np.stack([left + wide * REACH[on] / 0.5, foot - level * moves[on]], -1)
        quill.line(points, 1.5, 0.85)
        quill.write(str(lines), points[-1, 0] + 2, points[-1, 1] - 6, 20, "center")
        x = left + wide * hub(lines) / 0.5
        quill.line([(x, foot - level), (x, foot)], 1.0, 0.55)
        quill.dot(x, foot - level, 3.0)
        quill.cross(left + wide * figure.hub / 0.5, foot + 10)
    quill.to(0)
    quill.write("From the middle out. Where a line is crossed, a hollow of the star", 40, foot + 58, 20)
    quill.write("ends;  ×  there Capieux cut it.", 40, foot + 83, 20)


def write_compass(quill: Quill):
    """How the seventh figure is struck: where the compass stands, and how far it is opened."""
    figure = FIGURES[6]
    middle, radius = np.array([706.0, 214.0]), 100.0
    quill.to(heard(7) + 1.2)
    quill.write("Fig. 7. with the compass", 706, 86, 21, "center")
    turn = np.linspace(0, tau, 120)
    quill.line(round_from_top(turn) * radius + middle, 1.1, 0.7)
    for angle, out, opened in figure.arcs:
        quill.line(struck((angle, out, opened)) * radius + middle, 2.4, 0.95)
        if not opened:
            continue
        point = round_from_top(radians(angle), out) * radius + middle
        quill.line(struck((angle, out, opened), 0.3) * radius + middle, 0.9, 0.45)
        quill.cross(*point, 6, 1.4, turned=True)
        toward = (middle - point) / hypot(*(middle - point))
        quill.line([point, point + toward * opened * radius], 1.0, 0.6)
        aside = 28 if angle == 180 else 24 if angle < 180 else -24
        quill.write(f"{opened:.2f}", point[0] + aside, point[1] + (6 if angle == 180 else 24), 18, "center")
    quill.write("+ its point, out", 706, 418, 19, "center")
    outs = ", ".join(f"{out:.2f}" for _, out, opened in figure.arcs[1:])
    quill.write(f"{outs} of the disc", 706, 442, 19, "center")


def write_tones(quill: Quill):
    """The tones of the twelve on two staves, and under each what the equation gives for it, and where it is held and
    bowed."""
    left, middle, right = STAFF
    quill.to(0)
    for line in (*range(1, 6), *range(-5, 0)):
        quill.line([(left, middle - line * GAP), (right, middle - line * GAP)], 1.0, 0.6)
    quill.line([(left, middle - 5 * GAP), (left, middle + 5 * GAP)], 1.8)
    music = "'Apple Symbols', 'Noto Music', 'Bravura Text'"
    quill.write("𝄞", left + 30, middle - 2 * GAP + 11, 66, "center", face=music)
    quill.write("𝄢", left + 30, middle + 4 * GAP + 3, 45, "center", face=music)
    rows = ["lines", "degrees apart", "to the lowest", "in a second", "semitones", "held at", "bowed at",
            "water's ribs, mm"]
    at = [742 + 36 * index for index in range(len(rows))]
    quill.write("Fig.", left - 4, 515, 23)
    for name, y in zip(rows, at):
        quill.write(name, left - 4, y, 20)
    head = np.stack([1.42 * GAP / 2 * np.cos(np.linspace(0, tau, 24)),
                     0.88 * GAP / 2 * np.sin(np.linspace(0, tau, 24))], -1)
    head = head @ np.array([[0.92, -0.38], [0.38, 0.92]])
    for numbers in COLUMNS:
        figures = [FIGURES[number - 1] for number in numbers]
        lines = figures[0].lines
        quill.to(heard(numbers[0]) + 1.3)
        x, y, sharp = noted(lines)
        quill.line(head + (x, y), 2.4, 0.95)
        for ledger in range(6, int(abs(middle - y) / GAP + 0.1) + 1):
            across = middle - np.sign(middle - y) * ledger * GAP
            quill.line([(x - 13, across), (x + 13, across)], 1.2)
        if sharp < 0:
            flat = [(-21, -18), (-21, 5), (-15.5, 1.4), (-13.6, -3.4), (-16, -5.6), (-21, -2.1)]
            quill.line(np.array(flat) + (x, y), 1.6)
        elif sharp:
            for dx in (-22, -17):
                quill.line([(x + dx, y - 10), (x + dx, y + 11)], 1.4)
            for dy in (-3, 4):
                quill.line([(x - 26, y + dy + 1.5), (x - 13, y + dy - 2)], 2.3)
        water = [figure for figure in figures if figure.water]
        cells = [f"{lines}", f"{180 / lines:.1f}".removesuffix(".0"), f"{sounded(lines)[0] / sounded(2)[0]:.2f}",
                 f"{second(lines):.0f}", quarters(higher(lines)),
                 ". ".join(dict.fromkeys(figure.held[0] for figure in figures)),
                 ". ".join(dict.fromkeys(figure.bowed[0] or "between" for figure in figures)),
                 f"{ribs(lines) * 1000:.1f}" if water else ""]
        quill.write(". ".join(map(str, numbers)) + ".", x, 515, 24, "center")
        for cell, down in zip(cells, at):
            quill.write(cell, x, down, 21 if len(cell) < 8 else 16.5, "center")
    quill.to(0)
    quill.line([(left - 4, 716), (right, 716)], 0.9, 0.45)


def quarters(semitones: float) -> str:
    """A number of semitones to the nearest quarter, as it is written by hand."""
    whole = round(abs(semitones) * 4) / 4
    part = {0: "", 0.25: "¼", 0.5: "½", 0.75: "¾"}[whole % 1]
    return ("−" if semitones < -0.1 else "") + f"{int(whole)}{part}"


# ------------------------------------------------------------------ what the light falls on

GROUND = f"""
const PICTURE = vec2<f32>({WIDTH}.0, {HEIGHT}.0);
const BED = vec2<f32>({BED}.0, {HEIGHT}.0);
const PLATE = vec4<f32>({', '.join(map(str, PLATE))});
const LEAF = vec4<f32>({', '.join(map(str, LEAF))});
const CARD = vec4<f32>({', '.join(map(str, CARD))});
const EDGE = {EDGE};
const LIGHT = vec2<f32>({LIGHT[0]}, {LIGHT[1]});
""" + """
// How far outside a rectangle a place is, below 0 within it.
fn outside(p: vec2<f32>, edges: vec4<f32>, radius: f32) -> f32 {
    let q = abs(p - (edges.xy + edges.zw) / 2.0) - (edges.zw - edges.xy) / 2.0 + radius;
    return length(max(q, vec2<f32>(0.0))) + min(max(q.x, q.y), 0.0) - radius;
}
fn outward(p: vec2<f32>, edges: vec4<f32>) -> vec2<f32> {
    let off = p - (edges.xy + edges.zw) / 2.0;
    return normalize(max(abs(off) - (edges.zw - edges.xy) / 2.0 + 9.0, vec2<f32>(0.0001))) * sign(off);
}
fn soft(p: vec2<f32>) -> f32 { return noise(p) * 0.55 + noise(p * 2.17 + 7.0) * 0.30 + noise(p * 4.6 + 3.0) * 0.15; }

// An oak board, planed and dark with use: its years run up it, wider and narrower, its pores lie in the soft of each,
// and where two boards meet there is a joint. Past the table's edge lies the floor, far down and out of the light.
fn table(p: vec2<f32>) -> vec3<f32> {
    let board = floor((p.x + 330.0) / 436.0);
    let across = p.x + 60.0 * noise(vec2<f32>(p.y * 0.0009, board * 9.0)) + board * 770.0;
    let ring = across * 0.055 + 2.6 * noise(vec2<f32>(across * 0.011, p.y * 0.0011 + board * 5.0));
    let year = pow(fract(ring), 2.2);
    let pore = smoothstep(0.60, 0.78, noise(vec2<f32>(p.x * 0.85 + board * 31.0, p.y * 0.026))) * (1.0 - year);
    let joint = abs(fract((p.x + 330.0) / 436.0 + 0.5) - 0.5) * 436.0;
    var wood = mix(vec3<f32>(0.300, 0.206, 0.136), vec3<f32>(0.205, 0.134, 0.086), year)
        * (0.92 + 0.16 * chance(vec2<f32>(board, 2.0)));
    wood *= (1.0 - 0.42 * pore) * (0.94 + 0.12 * soft(p * vec2<f32>(0.05, 0.004)))
        * (1.0 - 0.8 * exp(-joint * joint * 0.30));
    let lit = 1.14 - 0.50 * length(p / PICTURE - vec2<f32>(0.42, 0.10));
    // Its edge is rounded over, away from the window.
    let round = clamp((p.x - EDGE + 13.0) / 13.0, 0.0, 1.0);
    wood *= 1.0 - 0.78 * round * round;
    let plank = fract((p.y + 90.0) / 270.0);
    let floor_board = vec3<f32>(0.098, 0.076, 0.062) * (0.8 + 0.4 * noise(p * vec2<f32>(0.004, 0.05)))
        * (0.55 + 0.45 * smoothstep(0.0, 0.05, min(plank, 1.0 - plank)));
    let near = 1.0 - 0.6 * exp(-(p.x - EDGE) / 60.0);
    return mix(wood * lit, floor_board * near, smoothstep(-0.7, 0.7, p.x - EDGE));
}

// The face of laid paper, 1 where it lies level: fibres as they fell, and the wires of the mould they fell on, which
// are a close ribbing down the sheet and, a thumb's width apart, the chains that held it.
fn laid(q: vec2<f32>, light: vec2<f32>, ironed: f32) -> f32 {
    let e = 0.9;
    let tooth = vec2<f32>(soft((q + vec2<f32>(e, 0.0)) * 0.34), soft((q + vec2<f32>(0.0, e)) * 0.34)) - soft(q * 0.34);
    let wire = sin(q.x * 0.838 + 1.5 * noise(q * vec2<f32>(0.01, 0.004)));
    let chain = exp(-pow((fract((q.y + 4.0 * noise(vec2<f32>(q.x * 0.006, 3.0))) / 212.0 + 0.3) - 0.5) * 212.0 / 2.6,
        2.0));
    let fibre = smoothstep(0.80, 0.93, noise(vec2<f32>(dot(q, vec2<f32>(0.8, 0.6)) * 0.055,
        dot(q, vec2<f32>(-0.6, 0.8)) * 0.9)));
    return (1.0 - 0.15 * dot(tooth, light) * ironed) * (1.0 + (0.006 * wire - 0.020 * chain) * (0.5 + noise(q * 0.02))
        * ironed)
        * (1.0 - 0.030 * fibre);
}
"""

# The copper, and the sheet that is printed from it. `input0` is what is cut and `input1` what is scratched: how deep,
# and when, as a share of the work that `params.clock` goes through.
PRINT = GROUND + """
fn cut_at(q: vec2<f32>) -> f32 {
    let d = sample(input0, q / BED);
    return select(0.0, d.r, d.g <= d.r * params.clock + 0.002);
}
fn scratch_at(q: vec2<f32>) -> f32 {
    let d = sample(input1, q / BED);
    return select(0.0, d.r, d.g <= d.r * params.clock + 0.002);
}
fn slope(q: vec2<f32>, e: f32) -> vec2<f32> {
    return vec2<f32>(cut_at(q + vec2<f32>(e, 0.0)) - cut_at(q - vec2<f32>(e, 0.0)), cut_at(q + vec2<f32>(0.0, e))
        - cut_at(q - vec2<f32>(0.0, e)));
}
// The rag goes over the plate slantwise, and what it leaves is drawn out that way.
fn wiped(q: vec2<f32>) -> f32 {
    let along = dot(q, vec2<f32>(0.88, 0.47));
    let across = dot(q, vec2<f32>(-0.47, 0.88));
    return noise(vec2<f32>(along * 0.004, across * 0.05)) * 0.55 + noise(vec2<f32>(along * 0.012, across * 0.33)) * 0.30
        + noise(vec2<f32>(along * 0.03, across * 1.1)) * 0.15;
}

// The plate at `p`, where the print will have the place `q`.
fn metal(p: vec2<f32>, q: vec2<f32>) -> vec3<f32> {
    let depth = cut_at(q);
    let g = slope(q, 0.6) * vec2<f32>(-1.0, 1.0);
    let steep = length(g);
    // Hammered flat, scraped, and rubbed with charcoal one way: a dull mirror that has the window across it in one
    // band, which bends a little where the hammer went.
    let uneven = vec2<f32>(noise(p * 0.0045), noise(p * 0.0045 + 40.0)) - 0.5;
    let at = p + 170.0 * uneven + 26.0 * (vec2<f32>(noise(p * 0.021), noise(p * 0.021 + 40.0)) - 0.5);
    let pane = dot(at - BED * vec2<f32>(0.44, 0.40), vec2<f32>(0.80, 0.60));
    let window = 0.86 * exp(-pow(pane / 560.0, 2.0)) + 0.10;
    let charcoal = noise(vec2<f32>(dot(p, vec2<f32>(0.6, 0.8)) * 1.3, dot(p, vec2<f32>(-0.8, 0.6)) * 0.012)) - 0.5;
    var face = params.copper.rgb * (0.50 + 0.52 * window + 0.09 * charcoal);
    face += vec3<f32>(0.17, 0.14, 0.12) * pow(window, 3.0);
    // The dry point ploughs up a burr and leaves bare metal in it: a bright thread with a dark one along it.
    let on_plate = step(outside(q, PLATE, 7.0), -5.5);
    let scratched = scratch_at(q) * on_plate;
    let burr = scratch_at(q + vec2<f32>(1.3, -1.5)) * on_plate;
    face = mix(face, face * 0.44, 0.75 * burr * (1.0 - scratched));
    face = mix(face, vec3<f32>(1.0, 0.86, 0.75) * (0.80 + 0.20 * window), min(scratched * 1.15, 1.0));
    // A cut is a groove with one flank to the window and one away from it. New copper is pink, until the air has been
    // at it.
    let d = sample(input0, q / BED);
    let age = params.clock - d.g / max(d.r, 0.01);
    let fresh = exp(-max(age, 0.0) * 34.0) * step(0.02, depth);
    let lit = dot(g, LIGHT) / max(steep, 0.001) * smoothstep(0.03, 0.4, steep);
    var groove = mix(face * 0.40, vec3<f32>(0.80, 0.47, 0.35) * (0.40 + 0.35 * window), 0.40);
    groove = mix(groove, vec3<f32>(1.0, 0.80, 0.68), 0.75 * fresh);
    var color = mix(face, groove, smoothstep(0.1, 0.7, depth));
    color += vec3<f32>(0.60, 0.46, 0.38) * max(-lit, 0.0) * 0.8 - vec3<f32>(0.30, 0.22, 0.18) * max(lit, 0.0);
    // Ink is dabbed over all of it, and the rag takes it off what is not sunk.
    let way = (p.x * 0.6 + p.y) / (BED.x * 0.6 + BED.y);
    let ragged = 0.10 * wiped(p) + 0.03 * noise(p * 0.06);
    let coat = smoothstep(0.0, 0.03, params.inked * 2.6 - way - 0.14 + ragged);
    let rag = smoothstep(0.0, 0.07, params.inked * 2.5 - 1.3 - way + ragged);
    let film = coat * mix(0.82 + 0.25 * wiped(p.yx), max(smoothstep(0.1, 0.5, depth), 0.09 * wiped(p)), rag);
    color = mix(color, params.ink.rgb * (0.7 + 0.9 * window * coat * (1.0 - rag)), clamp(film * 1.1, 0.0, 1.0));
    // Filed to a slope all round, so that it does not cut the paper.
    let edge = outside(q, PLATE, 7.0);
    let facing = dot(outward(q, PLATE) * vec2<f32>(-1.0, 1.0), LIGHT);
    color = mix(color, params.copper.rgb * (0.75 + 0.65 * facing), smoothstep(-5.5, -4.6, edge));
    let bed = table(p) * (1.0 - 0.72 * exp(-max(edge, 0.0) / (9.0 + 16.0 * step(facing, 0.0))));
    return mix(color, bed, smoothstep(-0.5, 0.5, edge));
}

// How the sheet lies: it is printed damp, and dries with a slow wave in it that the plate's own face does not have.
fn cockle(q: vec2<f32>) -> f32 { return noise(q * vec2<f32>(0.0042, 0.0026) + 3.0)
    + 0.4 * noise(q * vec2<f32>(0.010, 0.006) + 20.0); }

// Its edge as it came from the mould, where the pulp ran thin under the frame.
fn torn(q: vec2<f32>) -> f32 {
    let along = q.x + q.y;
    return outside(q, LEAF, 1.0) + 2.4 * noise(vec2<f32>(along * 0.021, 2.0))
        + 1.1 * noise(vec2<f32>(along * 0.13, 5.0))
        + 0.6 * noise(vec2<f32>(along * 0.6, 7.0)) + 4.5 * pow(noise(vec2<f32>(along * 0.011, 9.0)), 4.0);
}

fn sheet(q: vec2<f32>, side: f32) -> vec3<f32> {
    let light = LIGHT * vec2<f32>(side, 1.0);
    let edge = outside(q, PLATE, 7.0);
    let pressed = smoothstep(1.0, -2.0, edge);
    // Damp paper is darker and cooler, and lies flat until it is dry. The light falls off over it from the window.
    var color = params.paper.rgb * mix(vec3<f32>(0.86, 0.875, 0.88), vec3<f32>(1.0), params.dried);
    color *= 1.035 - 0.115 * smoothstep(0.1, 1.1, length(q / BED - vec2<f32>(0.25, 0.15)));
    let apart = 9.0;
    let wave = vec2<f32>(cockle(q + vec2<f32>(apart, 0.0)), cockle(q + vec2<f32>(0.0, apart))) - cockle(q);
    color *= 1.0 - 1.2 * dot(wave, light) * mix(1.0, 0.35, pressed) * (0.35 + 0.65 * params.dried);
    // The press has ironed the plate's own ground smooth. Where the plate stopped, the sheet goes over its filed edge.
    color *= laid(q, light, mix(1.0, 0.5, pressed));
    let falls = dot(outward(q, PLATE), light);
    color *= 1.0 + falls * (0.24 * exp(-pow((edge - 0.6) / 1.4, 2.0))
        + 0.07 * exp(-max(edge, 0.0) / 6.0) * step(0.0, edge));
    let depth = cut_at(q);
    let g = slope(q, 0.7);
    if side < 0.0 {
        color *= 1.0 - 0.22 * dot(g, light) * pressed;
        return color * mix(vec3<f32>(1.0), vec3<f32>(0.90, 0.88, 0.85), depth);
    }
    // What the rag did not take: a veil over the whole plate, more of it where a cut was full, and a line at its edge.
    var near = 0.0;
    for (var index = 1; index < 4; index++) { near += cut_at(q - vec2<f32>(0.88, 0.47) * f32(index) * 5.0)
        * exp(-f32(index) * 0.7); }
    let veil = pressed * (0.003 + 0.020 * wiped(q) + 0.022 * near * (0.5 + noise(q * 0.12)));
    let rim = exp(-pow((edge + 0.8) / 0.9, 2.0)) * smoothstep(0.52, 0.68, noise(vec2<f32>((q.x + q.y) * 0.021, 4.0)))
        * (0.3 + 0.6 * noise(q * 0.35));
    // A thread of ink stays in a scratch as well.
    let scratched = pressed * scratch_at(q) * (0.35 + 0.65 * smoothstep(0.35, 0.65, noise(q * 0.03 + 8.0)));
    let grain = soft(q * 0.9);
    var ink = depth * (0.96 + 0.16 * depth) - 0.10 * smoothstep(0.62, 0.85, grain) * smoothstep(0.4, 0.8, depth);
    ink = clamp(max(ink, max(veil, max(rim * 0.8, 0.22 * scratched))), 0.0, 1.0);
    color *= exp(-ink * (vec3<f32>(1.0) - params.ink.rgb) * vec3<f32>(2.75, 2.85, 2.95));
    // It stands up from the sheet: lit along the side to the window, and throwing a little shade on the other.
    let stands = cut_at(q + light * 0.8) - depth;
    color *= (1.0 - 0.20 * max(stands, 0.0) * (1.0 - depth));
    color += vec3<f32>(0.30, 0.28, 0.25) * pow(max(dot(g, light), 0.0), 1.2) * smoothstep(0.3, 0.8, depth) * 0.55;
    color += vec3<f32>(0.050, 0.047, 0.042) * smoothstep(0.55, 0.9, depth)
        * smoothstep(0.45, 0.8, noise(q * vec2<f32>(0.5, 0.7)));
    return color;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * BED;
    let axis = LEAF.z / 2.0;
    var color = vec3<f32>(0.0);
    if params.turned < 1.0 || p.x > LEAF.z - 14.0 { color = metal(p, vec2<f32>(LEAF.z - p.x, p.y)); }
    if params.turned > 0.0 {
        // The sheet is taken up by its edge and turned over. The eye is a good way above it.
        let turn = params.turned * 3.14159265;
        let across = p.x - axis;
        let facing = cos(turn) * 4200.0 + across * sin(turn);
        let along = across * 4200.0 / facing;
        let near = 4200.0 / (4200.0 - along * sin(turn));
        let q = vec2<f32>(axis - along, BED.y * 0.5 + (p.y - BED.y * 0.5) / near);
        let edge = torn(q);
        color *= (1.0 - 0.45 * sin(turn)) * (1.0 - 0.5 * exp(-max(edge, 0.0) / 5.0));
        if near > 0.0 && edge < 0.6 {
            let side = select(1.0, -1.0, facing > 0.0);
            let seen = sheet(q, side) * (1.0 - 0.38 * sin(turn) * select(0.3, 0.7, facing > 0.0));
            color = mix(seen, color, smoothstep(-0.6, 0.6, edge));
        }
    }
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""

# The rest of the table, with the box of sand and the sheet of notes on it. `input0` is what the sheet has from the
# start and `input1` what is written as the discs sound.
TABLE = GROUND + """
fn written(at: vec2<f32>) -> f32 {
    let note = sample(input1, at);
    return max(sample(input0, at).r, select(0.0, note.r, note.g <= note.r * params.clock + 0.002));
}
// A box turned of pear wood, seen into from above: a wall with its rim rounded over, and the sand it is kept for.
fn box_of_sand(p: vec2<f32>, under: vec3<f32>) -> vec3<f32> {
    let middle = vec2<f32>(1704.0, 112.0);
    let d = p - middle;
    let far = length(d);
    let out = d / max(far, 0.01);
    var color = under * (1.0 - 0.62 * (1.0 - smoothstep(-9.0, 24.0, length(d + LIGHT * 22.0) - 84.0)));
    let bend = clamp((far - 70.0) / 16.0, 0.0, 1.0) * 2.0 - 1.0;
    let toward = dot(out, LIGHT) * bend;
    let grain = noise(vec2<f32>(d.x * 0.5, d.y * 0.035)) * 0.6 + noise(vec2<f32>(far * 1.3, 3.0)) * 0.4;
    let wall = vec3<f32>(0.55, 0.33, 0.19) * (0.62 + 0.42 * toward) * (0.84 + 0.3 * grain)
        + vec3<f32>(0.22, 0.19, 0.15) * exp(-pow((toward - 0.5) / 0.16, 2.0));
    let grit = noise(p * 0.62) * 0.6 + noise(p * 0.93 + 9.0) * 0.4;
    let heap = dot(vec2<f32>(noise(d * 0.045 + 0.4) - noise(d * 0.045), noise(d * 0.045 + vec2<f32>(0.0, 0.4))
        - noise(d * 0.045)), LIGHT);
    let shaded = smoothstep(-10.0, 26.0, 70.0 - length(d - LIGHT * -20.0));
    let sand = vec3<f32>(0.80, 0.69, 0.50) * (0.50 + 0.74 * grit) * (1.0 - 0.55 * heap) * (0.38 + 0.62 * shaded);
    color = mix(wall, color, smoothstep(85.4, 86.6, far));
    return mix(sand, color, smoothstep(69.4, 70.6, far));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * (PICTURE - vec2<f32>(BED.x, 0.0)) + vec2<f32>(BED.x, 0.0);
    var color = box_of_sand(p, table(p));
    // The notes are on a stout grey sheet, cut with a knife. On the table it throws a close shadow, past the edge none.
    let edge = outside(p, CARD, 2.0) + 0.5 * noise(vec2<f32>((p.x + p.y) * 0.3, 1.0));
    let far = outside(p + LIGHT * 7.0, CARD, 2.0);
    color *= 1.0 - 0.66 * (1.0 - smoothstep(-5.0, 9.0, far)) * step(p.x, EDGE + 1.0);
    if edge < 0.7 {
        let q = p - CARD.xy;
        let at = q / (CARD.zw - CARD.xy);
        let bow = noise(q * vec2<f32>(0.0026, 0.0034) + 50.0) - noise(q * vec2<f32>(0.0026, 0.0034) + 50.03);
        var sheet = params.notes.rgb * (1.05 - 0.13 * length(at - vec2<f32>(0.1, 0.05))) * laid(q + 900.0, LIGHT, 1.15)
            * (1.0 + 3.0 * bow);
        sheet *= 1.0 + 0.10 * dot(outward(p, CARD), LIGHT) * exp(-max(-edge, 0.0) / 1.8);
        // The ink has gone into the sheet; it is darkest where a stroke ended and along its sides.
        let ink_at = q / (PICTURE - vec2<f32>(BED.x, 0.0));
        let note = written(ink_at);
        if note > 0.01 {
            let e = 1.1 / (PICTURE - vec2<f32>(BED.x, 0.0));
            let around = (written(ink_at + vec2<f32>(e.x, 0.0)) + written(ink_at - vec2<f32>(e.x, 0.0))
                + written(ink_at + vec2<f32>(0.0, e.y)) + written(ink_at - vec2<f32>(0.0, e.y))) / 4.0;
            let load = note * (0.72 + 0.38 * smoothstep(0.85, 0.5, around)) * (0.80 + 0.40 * noise(q * 0.045))
                * (0.92 + 0.16 * soft(q * 0.9));
            sheet *= exp(-load * (vec3<f32>(1.0) - params.brown.rgb) * 2.3);
        }
        color = mix(sheet, color, smoothstep(-0.6, 0.6, edge));
    }
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""

# A thing at the corner of the table. `params.at` is its middle and how large it is, `laid` how near it is to standing
# there, `rung` how hard it is bowed, and `lines` how it divides, or 0 where its lines are not through the middle.
THING = GROUND + """
fn laid_on(uv: vec2<f32>) -> vec2<f32> { return (uv - 0.5) * params.span / params.at.z; }
fn edge_of(d: vec2<f32>) -> f32 { return (length(d) - 1.0) * params.at.z; }

// Its shadow, which falls on the table and not past the table's edge. It stands a little clear of the wood, and a
// window is wide: the shadow lies well to one side and has no sharp line.
fn shaded(d: vec2<f32>, dark: f32, clear: f32) -> f32 {
    let high = clear + 0.35 * (1.0 - params.laid);
    let wide = 5.0 + 120.0 * high;
    let far = edge_of(d + LIGHT * high);
    let under = 1.0 - smoothstep(-2.0, 9.0, d.x * params.at.z + params.at.x - EDGE + 8.0);
    return dark * (1.0 - smoothstep(-wide, wide, far)) * under;
}
fn laid_over(color: vec3<f32>, whole: f32, shadow: f32) -> vec4<f32> {
    let dark = shadow * (1.0 - whole);
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)) * whole + vec3<f32>(0.04, 0.025, 0.015) * dark, whole
        + dark);
}
"""

BRASSES = THING + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let d = laid_on(uv);
    let edge = edge_of(d);
    let there = smoothstep(0.0, 0.6, params.laid);
    let shadow = shaded(d, 0.66, 0.17) * there;
    if edge > 1.5 { return laid_over(vec3<f32>(0.0), 0.0, shadow); }
    let p = d * params.at.z + params.at.xy;
    let far = length(d);
    let angle = atan2(d.x, 0.00001 - d.y);
    let out = d / max(far, 0.001);
    let round = vec2<f32>(-out.y, out.x);
    // Rolled brass, rubbed with a stone one way: a dull mirror, bent by nothing but its own hammering, with the window
    // across it in one broad band.
    let tilt = (vec2<f32>(noise(p * 0.010), noise(p * 0.010 + 30.0)) - 0.5) * 0.20;
    // While it sounds each part of it swings through, too fast to be seen but for what it does to that band.
    let reach = pow(far, max(params.lines, 1.5));
    let swing = (out * sin(params.lines * angle) * reach * 1.4 + round * cos(params.lines * angle) * reach)
        * params.rung;
    let still = dot(d + tilt, vec2<f32>(0.78, 0.62));
    var window = 0.0;
    for (var index = -2; index <= 2; index++) {
        let at = still + dot(swing, vec2<f32>(0.78, 0.62)) * f32(index) * 0.34;
        window += exp(-pow((at + 0.20) / 0.52, 2.0)) / 5.0;
    }
    let along = vec2<f32>(dot(p, vec2<f32>(0.92, 0.39)), dot(p, vec2<f32>(-0.39, 0.92)));
    let rubbed = noise(along * vec2<f32>(0.03, 1.3)) * 0.6 + noise(along * vec2<f32>(0.011, 0.33) + 60.0) * 0.4;
    var color = params.brass.rgb * (0.50 + 0.56 * window + 0.15 * (rubbed - 0.5));
    color += vec3<f32>(0.17, 0.165, 0.145) * pow(window, 1.8);
    // The cut edge is eased with a file, and takes the light on one side.
    let facing = dot(out, LIGHT);
    let filed = smoothstep(-3.4, -2.4, edge);
    color = mix(color, params.brass.rgb * (0.66 + 0.72 * facing) + vec3<f32>(0.28) * pow(max(facing, 0.0), 6.0), filed);
    return laid_over(color, (1.0 - smoothstep(-0.6, 0.6, edge)) * there, shadow);
}
"""

BOWL = THING + """
const WATER = 0.93;                                   // how far out the water goes
// How high the water stands, in lengths of the bowl's own radius. `ribs` is how many waves a radius has.
fn water(d: vec2<f32>) -> f32 {
    let far = length(d) / WATER;
    let angle = atan2(d.x, 0.00001 - d.y);
    let from_wall = 1.0 - far;
    // Where the edge swings it raises ribs, crossed by others along the wall; both waver, since the bow does.
    let shaken = pow(far, params.lines) * abs(sin(params.lines * angle));
    let dies = smoothstep(params.thrown * 0.55, params.thrown * 1.9, shaken) * (0.45 + 0.55 * shaken);
    let turn = 6.2831853;
    let waver = vec2<f32>(noise(d * 8.0 + vec2<f32>(3.31, 7.62) + params.time * 0.7),
        noise(d * 8.0 + vec2<f32>(40.17, 44.83) - params.time * 0.6)) - 0.5;
    let about = floor(params.ribs * 4.4);
    let raised = cos(angle * about + 7.0 * waver.y) * (0.55 + 0.45
        * cos(from_wall * params.ribs * turn + 6.0 * waver.x + params.time * 5.0))
        + 0.35 * cos(from_wall * params.ribs * 0.8 * turn - 5.0 * waver.y);
    // Each time the bow bites, a few rings leave the wall and go in to the middle.
    let since = fract(params.time / 0.62) * 1.25;
    let behind = from_wall - since;
    let rings = cos(behind * params.ribs * 0.5 * turn) * exp(-pow(behind / 0.12, 2.0)) * 0.5 * (1.0 - 0.55 * since);
    return (dies * raised * (0.6 + 0.8 * noise(d * 5.0 + vec2<f32>(9.43, 2.71) + params.time * 0.4)) + rings)
        * params.rung * 0.062 / params.ribs;
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let d = laid_on(uv);
    let edge = edge_of(d);
    let there = smoothstep(0.0, 0.6, params.laid);
    let shadow = shaded(d, 0.66, 0.13) * there;
    if edge > 1.5 { return laid_over(vec3<f32>(0.0), 0.0, shadow); }
    let far = length(d);
    let out = d / max(far, 0.001);
    let e = 0.0042;
    let here = water(d);
    let left = water(d - vec2<f32>(e, 0.0));
    let right = water(d + vec2<f32>(e, 0.0));
    let up = water(d - vec2<f32>(0.0, e));
    let down = water(d + vec2<f32>(0.0, e));
    let g = vec2<f32>(right - left, down - up) / (2.0 * e);
    let bends = (left + right + up + down - 4.0 * here) / (e * e);
    // The bowl under the water, white glaze over a pale body, still with the soft rings of the thrower's fingers. Its
    // near wall stands in its own shade and the far one is lit. It is seen a part of the slope aside, and the light
    // that comes down is drawn together under each crest and thinned under each hollow.
    let seen = d - g * 0.15;
    let deep = smoothstep(0.90, 0.45, length(seen));
    let wall = dot(normalize(seen + 0.0001), LIGHT) * smoothstep(0.42, 0.93, length(seen));
    let thrown = sin(length(seen) * 52.0 + atan2(seen.x, seen.y) + 1.5 * noise(seen * 3.0));
    let glazed = noise(seen * 5.0 + 3.4) * 0.6 + noise(seen * 17.0) * 0.4;
    var color = params.glaze.rgb * (0.80 - 0.20 * wall + 0.022 * thrown + 0.06 * (glazed - 0.5));
    color *= mix(vec3<f32>(1.0), vec3<f32>(0.915, 0.945, 0.925), deep);
    color *= clamp(1.0 - 0.0062 * bends, 0.42, 1.40);
    // Water gives back a little of what is over it, and each place of it another part of the room: the window from
    // where the water is flat at the upper left, and from every slope elsewhere that is turned to it. The rest of the
    // room is dark, and a slope that leans from the light shows that.
    let given = d * 0.52 + g * 1.5 - LIGHT * 0.40;
    let across = vec2<f32>(dot(given, vec2<f32>(0.62, 0.78)), dot(given, vec2<f32>(-0.78, 0.62)));
    let bright = (1.0 - smoothstep(0.05, 0.17, abs(across.x))) * (1.0 - smoothstep(0.09, 0.27, abs(across.y)));
    color *= 1.0 - 0.75 * smoothstep(0.05, 0.50, dot(g, LIGHT));
    color += vec3<f32>(0.34, 0.36, 0.38) * bright;
    // Water climbs the wall it wets, and a thin bright line stands there.
    color += vec3<f32>(0.20) * exp(-pow((far - WATER + 0.012) / 0.005, 2.0)) * (0.5 + 0.5 * dot(out, -LIGHT));
    // The lip: glaze runs thin over it, so that the body shows warm there, and the light lies along its round.
    let lip = (far - WATER) / (1.0 - WATER);
    if lip > -0.4 {
        let bend = clamp(lip, 0.0, 1.0) * 2.0 - 1.0;
        let turned = dot(out, LIGHT) * bend;
        var glaze = params.glaze.rgb * (0.74 + 0.28 * turned)
            * mix(vec3<f32>(1.0), vec3<f32>(0.93, 0.82, 0.68), exp(-bend * bend * 7.0) * 0.6);
        glaze += vec3<f32>(0.34) * exp(-pow((turned - 0.55) / 0.12, 2.0));
        color = mix(color * (1.0 - 0.30 * smoothstep(-0.4, 0.0, lip) * max(dot(out, LIGHT) + 0.4, 0.0)), glaze,
            smoothstep(-0.04, 0.04, lip));
    }
    return laid_over(color, (1.0 - smoothstep(-0.6, 0.6, edge)) * there, shadow);
}
"""


# ------------------------------------------------------------------ the sand

GRAINS = np.array([rgba(color)[:3] for color in SAND])
GRID = 401
STEPS = 72


class Sand:
    """The sand of one disc, grain by grain, from where it fell to where it came to lie."""

    def __init__(self, figure: Figure):
        chance = np.random.default_rng(figure.number * 61)
        self.moves, down, across = self.motion(figure)
        still = (self.moves <= 0) & (np.hypot(*np.meshgrid(*[np.linspace(-1, 1, GRID)] * 2)) < 1)
        count = int(np.clip(still.mean() * 4 * WIDE ** 2 / 2.0, 3600, 18000))
        places = round_from_top(chance.uniform(0, tau, count), 0.985 * np.sqrt(chance.uniform(0, 1, count)))
        track = [places.astype(np.float32)]
        for step in range(STEPS):
            for _ in range(3):
                row, column = self.cell(places)
                far = self.moves[row, column]
                thrown = np.where(far > 0, 0.010 + 0.075 * np.maximum(far, 0) ** 0.7, 0)[:, None]
                # A grain goes up off a slope that is swinging, and comes down lower on it more often than higher.
                downhill = np.stack([across[row, column], down[row, column]], -1)
                places = places + thrown * (chance.normal(0, 0.75, (count, 2)) + 0.42 * downhill)
                # One that lies is knocked along by those that come after it, and a heap runs out into the middle.
                knocked = places + chance.normal(0, 0.016, (count, 2))
                lies = (far <= 0) & (self.moves[self.cell(knocked)] <= 0)
                places = np.where(lies[:, None], knocked, places)
                out = np.hypot(*places.T)
                places = np.where((out > 0.985)[:, None], places / out[:, None]
                                  * (1.97 - np.minimum(out, 1.5)[:, None]), places)
            track.append(places.astype(np.float32))
        self.track = np.stack(track) * WIDE
        self.turned = chance.uniform(0, tau, count)
        self.size = chance.lognormal(0.02, 0.24, count).clip(0.6, 1.8)
        self.falls = chance.uniform(0, 1, count)
        colors = GRAINS[chance.integers(0, len(GRAINS), count)]
        self.color = np.clip(colors * chance.uniform(0.86, 1.05, (count, 1)), 0, 1)

    @staticmethod
    def cell(places):
        at = np.clip(((places + 1) / 2 * (GRID - 1)).round().astype(int), 0, GRID - 1)
        return at[:, 1], at[:, 0]

    @staticmethod
    def motion(figure: Figure):
        """How far each place of the disc moves, nothing where a grain lies still, and which way is down from there."""
        x, y = np.meshgrid(*[np.linspace(-1, 1, GRID)] * 2)
        out, angle = np.hypot(x, y), np.arctan2(x, -y)
        if figure.arcs:
            off = np.full_like(x, 9.0)
            for turned, far, opened in figure.arcs:
                px, py = round_from_top(radians(turned), far)
                off = np.minimum(off, np.abs(np.hypot(x - px, y - py) - opened) if opened else np.abs(x))
            moves = np.minimum(off * 2.4, 1)
            lies = off < 0.013
        else:
            aside = np.abs((angle * figure.lines + pi / 2) % pi - pi / 2)
            moves = np.sin(aside) * np.interp(out, REACH, sounded(figure.lines)[1])
            lies = aside / figure.lines < np.maximum(np.interp(out, REACH, ray(figure.lines)),
                                                     0.008 / np.maximum(out, 0.01))
        down, across = np.gradient(-moves)
        steep = np.maximum(np.hypot(down, across), 1e-9)
        return np.where(lies, 0, moves), down / steep, across / steep

    def draw(self, pen: Graphics, sieved: float, walked: float):
        """The grains as they lie when so much of the sieve is empty and the bow has gone so far."""
        step = min(walked, 0.9999) * STEPS
        now, then = self.track[int(step)], self.track[int(step) + 1]
        part = step % 1
        hop = np.hypot(*(then - now).T)
        high = np.minimum(hop * 0.5, 7) * 4 * part * (1 - part)
        drop = np.clip((sieved * 1.35 - self.falls) / 0.35, 0, 1)
        high = high + 44 * (1 - drop)
        there = drop > 0
        at = (now + (then - now) * part)[there]
        high, turned, size = high[there], self.turned[there] + hop[there] * part * 0.3, self.size[there]
        shadow = np.column_stack([np.full((len(at), 3), (0.16, 0.09, 0.02)), 0.62 / (1 + 0.35 * high)])
        pen.no_stroke()
        pen.instances(GRAIN, at + np.array([0.75, 0.95]) * (0.9 + high[:, None]), rotate=turned, scale=size * 1.05,
                      fill=shadow)
        lifted = at - np.array([0.0, 0.25]) * high[:, None]
        pen.instances(GRAIN, lifted, rotate=turned, scale=size, fill=self.color[there] * 0.78)
        # A flat of a grain here and there is turned to the window.
        bright = self.falls[there] % 0.1 > 0.045
        pen.instances(GRAIN, (lifted - np.array([0.30, 0.38]))[bright], rotate=turned[bright] + 1,
                      scale=size[bright] * 0.5, fill=np.minimum(self.color[there][bright] * 1.1, 1))


GRAIN = Path.polygon([(1.5, 0.1), (0.7, 1.05), (-0.6, 1.0), (-1.4, 0.15), (-0.8, -0.95), (0.6, -1.1)])
ROUND = Path.circle(0, 0, 1)


# ------------------------------------------------------------------ what the disc is held and bowed with

def seen(places) -> np.ndarray:
    """Where a place is seen that is so many millimetres right of the disc's middle, below it and over it: what is
    nearer to the eye is larger, and goes away from what is under it."""
    places = np.asarray(places, float)
    return places[..., :2] * MILLIMETRE * (EYE / (EYE - places[..., 2:]))


def draw_bow(pen: Graphics, figure: Figure, tip: float, press: float):
    """The bow, which goes up and down across the edge of the disc. It stands nearly in the line of sight, so its forty
    centimetres are seen as a few: the point rises toward the eye, and the frog goes down into the dark past the table.

    It is drawn from the lowest part up. ``tip`` is how many millimetres the point is over the disc just then."""
    long, angle = 420.0, radians(figure.bowed[1])
    out, along = np.array([sin(angle), -cos(angle)]), np.array([cos(angle), sin(angle)])
    foot = out * (ACROSS * 500 + 1 + 7 * (1 - press))

    def at(high, away, side=0.0) -> np.ndarray:
        """So high over the disc, so far from the hair toward the stick, and so far aside of the middle of the hair."""
        high, away, side = np.broadcast_arrays(*(np.asarray(value, float) for value in (high, away, side)))
        flat = foot + np.outer(away + high * tan(OUTWARD), out) + np.outer(side - high * tan(LEAN), along)
        return seen(np.column_stack([flat, high]))

    def sunk(high) -> np.ndarray:
        """How much of the light comes down there."""
        return np.clip(1 + np.minimum(high, 0) / 150, 0.10, 1)[..., None]

    def slab(low: float, high: float, near, far, half: float, color, cap):
        """A block of the bow, its sides drawn as it rises and its upper face last. ``near`` and ``far`` are how far
        from the hair it begins and ends, below and above."""
        for level in np.linspace(low, high, 40):
            share = (level - low) / (high - low)
            inner, outer = (pair[0] + (pair[1] - pair[0]) * share for pair in (near, far))
            pen.fill(tuple((np.array(cap if level == high else color) * sunk(level)).tolist()))
            pen.polygon(at([level] * 4, [inner, inner, outer, outer], [-half, half, half, -half]))

    pen.no_stroke()
    levels = np.linspace(tip - long - 12, tip - 14, 260)
    share = (levels - tip + long) / long
    away = 17 - 7 * np.sin(np.clip(share, 0, 1) * pi)
    thick = 3.4 - 1.0 * np.clip(share, 0, 1)
    size = thick * MILLIMETRE * EYE / (EYE - levels)
    middles, dark = at(levels, away), sunk(levels)
    slab(tip - long, tip - long + 38, (0, 0), (21, 21), 6.5, (0.10, 0.085, 0.08), (0.16, 0.14, 0.13))
    for aside, share_of, color in ((0.0, 1.0, (0.17, 0.075, 0.035)), (0.22, 0.76, (0.36, 0.16, 0.07)),
                                   (0.40, 0.34, (0.72, 0.44, 0.24))):
        pen.instances(ROUND, middles + LIGHT * (size * aside)[:, None], scale=size * share_of,
                      fill=np.array(color) * dark)
    # The hair, a flat band that is seen nearly along its face. Rosin has greyed it where it is played.
    steps = np.linspace(tip - long + 30, tip - 0.5, 24)
    light = sunk((steps[:-1] + steps[1:]) / 2)
    pen.stroke_width(1.5)
    for strand in np.linspace(-4.2, 4.2, 15):
        line = at(steps, 0.0, strand)
        shade = np.array([0.93, 0.89, 0.79]) * (0.86 + 0.14 * sin(strand * 9.1))
        pen.lines(np.column_stack([line[:-1], line[1:]]), stroke=shade * light)
    pen.no_stroke()
    # The head is cut from the stick and leans out over the hair. Its face is ivory, and the hair is wedged behind that.
    slab(tip - 22, tip, (12, 1), (18, 19), 3.6, (0.25, 0.11, 0.05), (0.43, 0.215, 0.105))
    pen.fill("#e9e0ca")
    pen.polygon(at([tip] * 4, [-0.7, -0.7, 2.8, 2.8], [-3.7, 3.7, 3.7, -3.7]))
    pen.no_fill()
    pen.stroke("#c98d5c")
    pen.stroke_width(1.2)
    pen.polygon(at([tip] * 3, [2.8, 19, 19], [-3.6, -3.6, 3.6]), closed=False)


def draw_clamp(pen: Graphics, figure: Figure, there: float):
    """The upper jaw of the clamp: an iron arm that comes in over the disc from a post on the table and stands on it
    with a screw, through a cork, at the one place that is held."""
    _, turned, out = figure.held
    foot = round_from_top(radians(turned), out * WIDE)
    if figure.arm is not None:
        way = figure.arm
    elif out:
        way = turned
    else:
        # Between two lines, where no sand comes to lie, and from the side away from the bow.
        way = min(((index + 0.5) * 180 / figure.lines for index in range(2 * figure.lines)),
                  key=lambda angle: abs(angle - 248))
    toward = round_from_top(radians(way))
    # As far as the post, which stands clear of the disc.
    along = float(foot @ toward)
    reach = -along + sqrt(along ** 2 - foot @ foot + (WIDE + 58) ** 2)
    aside = toward[::-1] * (-1, 1)
    post = foot + toward * reach
    arm = [foot + aside * 8, post + aside * 13, post - aside * 13, foot - aside * 8]
    lit = 1 if aside @ LIGHT > 0 else -1
    with pen.state(), pen.layer(opacity=0.50 * there, blur=5.0):
        pen.translate(24, 30)
        pen.no_stroke()
        pen.fill("#140c06")
        pen.polygon(arm)
        pen.circle(*foot, 19)
    with pen.layer(opacity=there):
        pen.no_stroke()
        pen.fill("#7b5a38")
        pen.circle(*foot, 23)
        pen.fill("#b08a5c")
        pen.circle(*(foot + LIGHT * 1.6), 20.5)
        with pen.state():
            pen.translate(*post)
            pen.rotate(radians(way))
            pen.fill("#17161a")
            pen.rect(-27, -24, 54, 48, 5)
            pen.fill("#3a383d")
            pen.rect(-25, -22, 49, 43, 4)
        pen.fill("#1d1c20")
        pen.polygon(arm)
        pen.fill("#4a484d")
        pen.polygon([foot + aside * 6 * lit, post + aside * 11 * lit, post - aside * 2 * lit, foot - aside * 1.5 * lit])
        pen.stroke("#a9a7aa")
        pen.stroke_width(1.6)
        pen.line(*(foot + aside * 7 * lit), *(post + aside * 12 * lit))
        pen.no_stroke()
        # The screw's head, with the slot it is turned by, and the nut that holds the arm to the post.
        for middle, size in ((foot, 14.0), (post, 15.0)):
            pen.fill("#131215")
            pen.circle(*middle, size)
            pen.fill("#5d5a5f")
            pen.circle(*(middle + LIGHT * size * 0.10), size * 0.86)
            pen.fill("#8d8a8d")
            pen.circle(*(middle + LIGHT * size * 0.28), size * 0.45)
        slot = round_from_top(0.6 + figure.number, 11.0)
        pen.stroke("#0e0d10")
        pen.stroke_width(3.2)
        pen.line(*(foot - slot), *(foot + slot))


def draw_pin(pen: Graphics, lines: int, there: float):
    """A pin with a head of red wax, stuck in the notes over the tone that sounds."""
    x, y, _ = noted(lines)
    x, y = CARD[0] + x + 24, CARD[1] + y - 24
    with pen.layer(opacity=there):
        with pen.layer(opacity=0.5, blur=2.0):
            pen.stroke("#1a1008")
            pen.stroke_width(4)
            pen.line(x - 17, y + 17, x + 20, y + 13)
        pen.stroke("#d9d9d6")
        pen.stroke_width(2)
        pen.line(x - 17, y + 17, x, y)
        pen.no_stroke()
        pen.fill("#8f1f16")
        pen.circle(x, y, 8.5)
        pen.fill("#c23a2a")
        pen.circle(x - 1.8, y - 2.2, 5.6)
        pen.fill("#f0b0a0")
        pen.circle(x - 3.2, y - 4, 1.9)


# ------------------------------------------------------------------ the picture

@cache
def sand_of(number: int) -> Sand:
    return Sand(FIGURES[number - 1])


def spilled() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Grains that sprang off the discs and lie on the table round them, in the order they fell."""
    chance = np.random.default_rng(1787)
    places = round_from_top(chance.uniform(0, tau, 1500), WIDE * (1.01 + chance.exponential(0.16, 1500)))
    places = places[(places[:, 0] + DISC[0] < EDGE - 10) & (places[:, 1] + DISC[1] < CARD[1] - 8)
                    & (places[:, 0] + DISC[0] > BED + 20)]
    return (places, chance.uniform(0, tau, len(places)), chance.uniform(0.8, 1.5, len(places)),
            GRAINS[chance.integers(0, len(GRAINS), len(places))] * 0.8)


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=1.5, capture_at=STRUCK, duration=LOOP, tags=["study", "science"])
def chladni_tab1():
    clock = use_time()
    plate, scratches = Graphics(BED, HEIGHT), Graphics(BED, HEIGHT)
    ruled, written = (Graphics(CARD[2] - CARD[0], CARD[3] - CARD[1]) for _ in range(2))
    cut_plate().drawn(plate)
    set_out(scratches)
    quill = Quill(ruled, written)
    write_stars(quill)
    write_compass(quill)
    write_tones(quill)
    loose = spilled()
    span = 2.9 * WIDE

    def share(cue, time: float, easing="linear") -> float:
        return motion.tween(time, 0, 1, cue[1], delay=cue[0], easing=easing)

    def ring(pen: Graphics, figure: Figure, part: float, seconds: float):
        """One thing in the clamp, ``part`` of the time it has gone by: set in, strewn, bowed until its sand lies, left
        for a breath, and taken away. ``seconds`` is that time in seconds."""
        laid = share((0, 0.11), part, "cubic-out") - share((0.91, 0.09), part, "cubic-in")
        press = share((0.24, 0.04), part) - share((0.80, 0.04), part)
        # Down and up again, some hand's breadth of the bow at a stroke.
        tip = 105 + 42 * sin(seconds * 7.5)
        size = WIDE * (1 + 0.05 * (1 - laid))
        with pen.state():
            pen.translate(*(np.array(DISC) - (0, 16 * (1 - laid))))
            if press > 0:
                with pen.layer(opacity=press):
                    draw_bow(pen, figure, tip, press)
            known = {"at": (*DISC, size), "span": span, "laid": laid, "rung": press}
            if figure.water:
                shown = shader(BOWL, **known, lines=figure.lines, time=seconds, thrown=THROWN, glaze=GLAZE,
                               ribs=ACROSS / 2 / ribs(figure.lines))
            else:
                shown = shader(BRASSES, **known, lines=0 if figure.arcs else figure.lines, brass=BRASS)
            pen.image(shown.keyed(figure.number), -span / 2, -span / 2, span, span)
            if not figure.water and laid > 0.3:
                with pen.layer(opacity=min((laid - 0.3) / 0.4, 1)):
                    pen.scale(size / WIDE)
                    sand_of(figure.number).draw(pen, share((0.09, 0.15), part), share((0.25, 0.47), part))
            draw_clamp(pen, figure, max(laid, 0))
            if press > 0:
                # The same bow again, but only the half of it that has come up past the disc.
                turned = radians(figure.bowed[1])
                corners = np.array([(-WIDE, 0.8 * WIDE), (0, 0.8 * WIDE), (0, 2 * WIDE), (-WIDE, 2 * WIDE)])
                risen = corners @ np.array([(cos(turned), sin(turned)), (sin(turned), -cos(turned))])
                with pen.layer(opacity=press, clip=Path.polygon(risen)):
                    draw_bow(pen, figure, tip, press)
        draw_pin(pen, figure.lines, press)

    def draw(pen: Graphics):
        time = clock()
        worked = share((0, CUTS), time)
        pen.image(shader(PRINT, plate, scratches, clock=worked, inked=share(WIPED, time),
                         turned=share(TURNED, time, "sine-in-out"),
                         dried=share((TURNED[0] + 1.5, 4.0), time), copper=COPPER, paper=PAPER, ink=INK),
                  0, 0, BED, HEIGHT)
        pen.image(shader(TABLE, ruled, written, clock=worked, notes=NOTES, brown=BROWN), BED, 0, WIDTH - BED, HEIGHT)
        places, turned, size, colors = loose
        fallen = int(len(places) * share((FIRST, CUTS - FIRST), time))
        if fallen:
            pen.no_stroke()
            with pen.state():
                pen.translate(*DISC)
                pen.instances(GRAIN, places[:fallen] + 1.3, rotate=turned[:fallen], scale=size[:fallen],
                              fill=np.full((fallen, 4), (0, 0, 0, 0.55)))
                pen.instances(GRAIN, places[:fallen], rotate=turned[:fallen], scale=size[:fallen], fill=colors[:fallen])
        begun, each = (AGAIN, SLOW) if time >= AGAIN else (FIRST, QUICK)
        turn, part = divmod((time - begun) / each, 1)
        if 0 <= turn and (time >= AGAIN or turn < 12):
            ring(pen, FIGURES[int(turn) % 12], part, part * each)

    return canvas(draw, width=WIDTH, height=HEIGHT)
