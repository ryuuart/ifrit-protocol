"""The first plate of Chladni's sound figures, 1787: cut in copper, printed, and rung again on its own leaf.

A round plate that is bowed at its edge does not move everywhere. Sand strewn
on it is thrown off the parts that do and comes to lie on the lines that do
not. Ernst Chladni found this, and Capieux of Leipzig engraved what he saw:
twelve discs in the order of their tones, each with its number and the letters
that his text goes by. The picture is that leaf in its book, with a reader's
notes in brown ink at the foot.

What is seen first is the copper, the wrong way round. It is set out with a
dry point: the middles of the discs, the lines at equal angles, the compass
circles whose points stand outside a disc. Then the graver goes over it. Ink is
rubbed in and wiped off, and the damp sheet is pulled from the plate and
turned. From then on the things themselves are laid on the print, each over
its own figure and up the scale: a disc of brass, sand from a sieve, the bow at
a letter that Chladni bows at, and the sand walks until it is where the disc is
still. The note that sounds is ringed in the notes.

Nothing in the stars is drawn by eye. The shape a disc bends into is worked out
from the equation of a thin plate with a free edge, and a grain lies still
where the disc moves less than an eightieth of what its rim does. In the middle
nothing moves much, and the more lines there are the wider that middle is: so
the stars grow from a needle to a black sun with fourteen rays. The notes show
it for all six and prick beside each what the engraver cut. The tones come from
the same equation.

Two of the twelve are not sand. In 3 and 5 a bowl of water is bowed at its
edge, and the parts that swing throw the water inward: the graver flicks it
short and dark at the rim and lets it run out in hairs. And in 7, 9 and 10 the
disc is held off its middle, so the same tones as in 6 and 8 have other lines,
which are arcs of circles here, struck from the points that the dry point left.

EDIT THESE FIRST
  STILL: how little of the rim's motion leaves a grain lying. Larger, and every star grows.
  HEAP: how much wider the sand lies than the line it lies on.
  BENDS: how a sheet of the metal narrows as it is stretched, a third for brass. It moves the tones and the stars.
  THROWN: how hard the bowl must swing at a place to throw the water there, against the most it swings. Less, and the white stars shrink.
  FIGURES: where each figure stands, how many lines it has, its letters, and by which of them it is held and bowed.
  COPPER, BRASS, SAND, PAPER, INK, BROWN: what everything is made of.
  CUT, WIPED, TURNED, WRITTEN: when the plate is cut, inked, printed and written under.
  ROUND, APART, RINGS: when the first disc is laid down, how far apart they come, and how long each lies there.
"""

from dataclasses import dataclass, field
from functools import cache
from math import atan2, ceil, cos, hypot, log2, pi, radians, sin, tau

import numpy as np

from sigil import Graphics, Path, brush, motion, sketch, use_time
from sigil.compositor import shader
from sigil.elements import canvas

WIDTH, HEIGHT = 1560, 2020
SCALE = 0.8                                           # of the plate's own measures, to units
RADIUS = 179 * SCALE
FRAME = 92.0, 128.0, 92 + 1469 * SCALE, 128 + 1824 * SCALE
PLATE = FRAME[0] - 24, 32.0, FRAME[2] + 58, FRAME[3] + 54
LEAF = -40.0, 20.0, 1502.0, 1994.0                    # its left edge is sewn in

STILL, HEAP, BENDS = 1 / 80, 0.022, 0.33
THROWN = 0.17
HELD = 0.02                                           # the first disc is fixed in its middle, by a screw so wide

CUT, WIPED, TURNED, WRITTEN = (0.3, 9.6), (9.9, 1.8), (11.8, 1.7), (13.2, 1.8)    # when, and for how long
ROUND, APART, RINGS = 13.8, 1.45, 6.5
STRUCK = ROUND + 7 * APART + 0.75                     # the eighth disc has its sand, the bow is at the seventh
LOOP = ROUND + 12 * APART + RINGS

PAPER, INK, BROWN = "#ece1ca", "#1d1916", "#5b3517"
COPPER, BRASS, GLAZE, BLUE = "#c98062", "#b79d62", "#f1f1ea", "#3b567f"
SAND = ["#e9dcbd", "#dcc79c", "#c8ab78", "#b08d5e", "#f0e8d4", "#94795a", "#d3bd95"]

ENGRAVED = "Cochin, 'Hoefler Text', 'Big Caslon', Baskerville, serif"
PENNED = "'Snell Roundhand', 'Savoye LET', 'Apple Chancery', cursive"


# ------------------------------------------------------------------ how a disc moves

def cylinder(order: int, at: np.ndarray) -> dict[str, np.ndarray]:
    """The four functions that a plate's bending is made of, by their integrals: two that wave and two that do not."""
    at = np.asarray(at, float)[..., None]
    turn = (np.arange(240) + 0.5) / 240 * pi
    far = (np.arange(900) + 0.5) / 900 * 9.0
    ends = np.exp(order * far) + (-1) ** order * np.exp(-order * far)
    return {
        "J": np.cos(order * turn - at * np.sin(turn)).mean(-1),
        "I": (np.exp(at * np.cos(turn)) * np.cos(order * turn)).mean(-1),
        "Y": np.sin(at * np.sin(turn) - order * turn).mean(-1) - (ends * np.exp(-at * np.sinh(far))).sum(-1) * 0.01 / pi,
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


# ------------------------------------------------------------------ the twelve figures

@dataclass(frozen=True)
class Figure:
    """A figure of the plate. Angles are degrees from the top, clockwise, and lengths shares of the disc."""
    number: int
    middle: tuple[float, float]                       # as measured on the plate, with the engraver's own wandering
    lines: int
    letters: str = ""                                 # "n 0, m 90 1.16": a letter, its angle, and how far out if not 1.15
    bowed: tuple[str, float] = ("", 0)
    held: str = ""
    water: bool = False
    arcs: tuple = ()                                  # the angle and distance of a compass's point, and how far it is open
    hub: float = 0.0                                  # how far out its hollows are cut on the plate

    @property
    def place(self) -> np.ndarray:
        return (np.array(self.middle) - (48, 153)) * SCALE + FRAME[:2]

    @property
    def lettered(self) -> list[tuple[str, float, float]]:
        words = [entry.split() for entry in self.letters.split(",") if entry]
        return [(letter, float(angle), float(*out or (1.15,))) for letter, angle, *out in words]


EIGHT = "g 0, p 45, q 90, n 135, t 180, m 225, r 270, f 315"
FIGURES = [
    Figure(1, (289, 394), 1, "n 0, m 90 1.17, p 180, q 270", ("q", 270), "middle", hub=0.05),
    Figure(2, (776, 392), 2, EIGHT, ("p", 45), "g", hub=0.11),
    Figure(3, (1253, 392), 2, EIGHT, ("p", 45), "g", water=True),
    Figure(4, (293, 845), 3, "h 0, q 30, g 60, r 90, t 120, p 150, f 180, b 210, o 240, ∂ 270, n 300, m 330", ("r", 90), "f", hub=0.18),
    Figure(5, (776, 843), 3, "h 0, r 90, p 150, f 180, o 240, n 300", ("r", 90), "f", water=True),
    Figure(6, (1261, 843), 4, "", ("", 22.5), "middle", hub=0.24),
    Figure(7, (297, 1304), 4, "n 312, f 48, p 163 0.34, s 205 1.13, r 158 1.13", ("f", 48), "p",
           arcs=((0, 0, 0), (297, 1.10, 0.58), (63, 1.10, 0.58), (180, 1.50, 1.068))),
    Figure(8, (780, 1292), 5, "", ("", 18), "middle", hub=0.36),
    Figure(9, (1257, 1296), 5, "k 308, n 52, p 312 0.15, q 197 0.43, o 202 1.14, m 165 1.13", ("k", 308), "p",
           arcs=((0, 0, 0), (306.4, 1.145, 0.495), (53.6, 1.145, 0.495), (180, 2.07, 2.00), (180, 1.52, 1.00))),
    Figure(10, (305, 1752), 5, "t 322 1.16, n 37, r 328 0.57, s 37 0.60, k 285 1.13, l 65 1.14", ("n", 37), "r",
           arcs=((306, 1.058, 0.606), (54, 1.058, 0.606), (0, 1.933, 1.613), (180, 1.836, 1.536), (180, 1.540, 0.850))),
    Figure(11, (780, 1744), 6, "", ("", 15), "middle", hub=0.42),
    Figure(12, (1257, 1748), 7, "", ("", 90 / 7), "middle", hub=0.46),
]


def round_from_top(angle, out=1.0) -> np.ndarray:
    """A place on a disc by its angle from the top, in radians, and its distance from the middle."""
    return np.stack(np.broadcast_arrays(np.sin(angle) * out, -np.cos(angle) * out), -1)


def struck(arc) -> np.ndarray:
    """What of a compass's circle lies on the disc, from rim to rim. With the compass shut it is a line through the
    middle."""
    angle, out, opened = arc
    if not opened:
        return np.linspace(1, -1, 200)[:, None] * round_from_top(radians(angle))
    point = round_from_top(radians(angle), out)
    half = np.arccos((out * out + opened * opened - 1) / (2 * out * opened))
    toward = atan2(-point[1], -point[0])
    turn = np.linspace(toward - half, toward + half, 200)
    return point + opened * np.stack([np.cos(turn), np.sin(turn)], -1)


def star(figure: Figure) -> tuple[list[np.ndarray], np.ndarray]:
    """The rays of a star, each from one hollow out to its tip at the rim and in again, and the star whole."""
    out = np.linspace(hub(figure.lines), 1, 160)
    half = np.interp(out, REACH, ray(figure.lines))
    # Hollow meets hollow, whatever the steps of the angle were.
    half[0] = pi / 2 / figure.lines
    chance = np.random.default_rng(figure.number)
    rays = []
    for index in range(2 * figure.lines):
        unsteady = np.interp(out, np.linspace(0, 1, 40), chance.normal(0, 0.0015, 40)) / out * (1 - out) ** 0.3
        middle = index * pi / figure.lines
        rays.append(np.concatenate([round_from_top(middle - half + unsteady, out), round_from_top(middle + half + unsteady, out)[::-1]]))
    return rays, np.concatenate(rays)


def shaken(figure: Figure, angle, out):
    """How hard the water of a bowl is shaken at a place, 1 where the edge swings most and 0 on the lines and in the middle.
    It is the stillest shape between such an edge and such lines. Where it is over `THROWN` the water is thrown."""
    return out ** figure.lines * np.abs(np.sin(figure.lines * angle))


# ------------------------------------------------------------------ the plate is cut

@dataclass
class Graver:
    """Every cut of the plate in its order. How deep it goes is the red of the drawing, and when it was made the green."""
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
        self.shapes(begins, ends, [np.concatenate([(line + aside)[part], (line - aside)[part][::-1]]) for part in parts], deep, steps)

    def drawn(self, pen: Graphics, lasts: float):
        pen.clear((0, 0, 0))
        pen.stroke_linecap("round")
        for when, path, wide, deep in sorted(self.cuts, key=lambda cut: cut[0]):
            color = (deep, deep * min(max(when / lasts, 0.004), 1), 0)
            pen.no_fill() if wide else pen.fill(color)
            pen.stroke(color) if wide else pen.no_stroke()
            if wide:
                pen.stroke_width(wide)
            pen.path(path)
        pen.no_stroke()
        pen.text_align("center", "alphabetic")
        for when, words, x, y, size, deep in self.words:
            pen.fill((deep, deep * min(when / lasts, 1), 0))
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
    """Flicks of the graver in rows from the rim inward, each the way the water is thrown: thick and close at the rim, and
    running out in hairs where the water is quiet."""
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
        blade = np.stack([base - wide * 0.4, base + way * long * 0.35 - wide + bow * 0.8, base + way * long * 0.7 - wide * 0.55 + bow, base + way * long,
                          base + way * long * 0.7 + wide * 0.55 + bow, base + way * long * 0.35 + wide + bow * 0.8, base + wide * 0.4], 1)[keep]
        first = begins + (ends - begins) * row / rows
        graver.shapes(first, first + (ends - begins) / rows, blade * RADIUS + figure.place, 0.9 - 0.3 * row / rows, 4)


def cut_lettering(graver: Graver, begins: float, ends: float):
    """The numbers, the letters round the discs, all upright, the table's own number, and the graver's name below."""
    words = []
    for figure in FIGURES:
        x, y = figure.place
        words.append((f"{figure.number}.", x - 0.88 * RADIUS, y - 1.03 * RADIUS, 34, 0.86))
        for letter, angle, out in figure.lettered:
            across, down = round_from_top(radians(angle), out) * RADIUS + figure.place
            words.append((letter, across, down + 6, 25, 0.80))
    left, right = FRAME[0], FRAME[2]
    words += [("ab. I.", right - 48, FRAME[1] - 15, 45, 0.86), ("Capieux. sculps. 1786.", right - 72, FRAME[3] + 21, 14.5, 0.66)]
    graver.words = [(begins + (ends - begins) * index / len(words), *word) for index, word in enumerate(words)]
    # The T has its own flourish: a bar that begins in a loop, and a leaning stem.
    corner = np.array([right - 124, FRAME[1] - 46])
    turn = np.linspace(0, 1, 60)
    loop = np.stack([-3 + 15 * np.cos(2.2 + 4.6 * turn), 9 - 9 * np.sin(2.2 + 4.6 * turn)], -1)[::-1] * np.linspace(0.55, 1, 60)[:, None]
    bar = np.concatenate([loop + (0, 0), np.stack([loop[-1, 0] + turn[1:] * 46, loop[-1, 1] - 7 * np.sin(turn[1:] * 2.6) + 1 * turn[1:]], -1)])
    graver.swelling(ends - 0.2, ends - 0.1, bar + corner, 1.1 + 2.0 * np.sin(np.linspace(0, pi, len(bar))) ** 2, 0.86)
    stem = np.stack([27 - 9 * turn + 1.5 * np.sin(turn * pi), 3 + 28 * turn], -1)
    graver.swelling(ends - 0.1, ends, stem + corner, 1.6 + 2.5 * np.sin(turn * pi) ** 0.7, 0.88)


def cut_plate() -> Graver:
    """The whole plate, in the order it is worked: the frame, the discs, their figures from the lowest tone up, the words."""
    graver = Graver()
    left, top, right, bottom = FRAME
    chance = np.random.default_rng(1786)
    for index, (inset, wide) in enumerate(((0, 3.9), (9, 1.25))):
        corners = np.array([(left, top), (right, top), (right, bottom), (left, bottom), (left, top)]) + np.array([(1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)]) * inset
        for side, (start, stop) in enumerate(zip(corners, corners[1:])):
            along = np.linspace(0, 1, 120)[:, None]
            line = start + (stop - start) * along
            when = 1.3 + index * 0.5 + side * 0.12
            graver.swelling(when, when + 0.12, line, wide * (1 + 0.10 * np.interp(along[:, 0], np.linspace(0, 1, 16), chance.normal(0, 1, 16))), 0.92 - 0.12 * index, 10)
    for index, figure in enumerate(FIGURES):
        when = 2.4 + index * 0.09
        turn = np.linspace(0, tau, 361)
        # A compass that cuts goes in a hair deeper on the pull than on the push.
        rim = round_from_top(turn, 1 + np.interp(turn, np.linspace(0, tau, 73), np.r_[(wander := chance.normal(0, 0.0011, 72)), wander[0]]))
        graver.swelling(when, when + 0.35, rim * RADIUS + figure.place, 1.15 + 0.3 * np.sin(turn + index), 0.74, 24)
        begins = 3.5 + index * 0.42
        ends = begins + 0.9
        if figure.water:
            cut_water(graver, figure, begins, ends)
        elif figure.arcs:
            for order, arc in enumerate(figure.arcs):
                line = struck(arc) * RADIUS + figure.place
                heavy = np.interp(np.linspace(0, 1, 200), np.linspace(0, 1, 34), chance.normal(2.7, 0.16, 34)) * np.minimum(np.linspace(0, 12, 200), np.linspace(12, 0, 200)).clip(0.45, 1)
                first = begins + 0.9 * order / len(figure.arcs)
                graver.swelling(first, first + 0.9 / len(figure.arcs), line, heavy, 0.9)
        else:
            cut_star(graver, figure, begins, ends)
    cut_lettering(graver, 8.3, 9.4)
    return graver


def set_out(pen: Graphics):
    """What the dry point left before anything was cut: the middles of the discs, the lines at equal angles, and for the
    figures struck with a compass its whole circles and the points that it stood in."""
    pen.no_fill()
    pen.stroke_width(0.7)
    pen.stroke((0, 0, 0.55))
    left, top, right, bottom = FRAME
    for column in range(3):
        x = np.mean([figure.place[0] for figure in FIGURES[column::3]])
        pen.line(x, top - 30, x, bottom + 30)
    for row in range(4):
        y = np.mean([figure.place[1] for figure in FIGURES[row * 3:row * 3 + 3]])
        pen.line(left - 14, y, right + 40, y)
    for figure in FIGURES:
        with pen.state():
            pen.translate(*figure.place)
            pen.stroke((0, 0, 0.6))
            if not figure.arcs:
                for index in range(figure.lines):
                    x, y = round_from_top(index * pi / figure.lines, RADIUS + 7)
                    pen.line(x, y, -x, -y)
            pen.stroke((0, 0, 1.0))
            for angle, out, opened in figure.arcs:
                if opened:
                    x, y = round_from_top(radians(angle), out * RADIUS)
                    toward = atan2(-y, -x)
                    wide = 0.24 + np.arccos((out * out + opened * opened - 1) / (2 * out * opened))
                    pen.arc(x, y, opened * RADIUS, opened * RADIUS, toward - wide, toward + wide)
                    pen.line(x, y, x + opened * RADIUS * cos(toward), y + opened * RADIUS * sin(toward))
                    pen.circle(x, y, 2.4)
                    pen.line(x - 5, y, x + 5, y)
                    pen.line(x, y - 5, x, y + 5)


# ------------------------------------------------------------------ the reader's notes

NATURAL = {0: (0, 0), 1: (0, 1), 2: (1, 0), 3: (1, 1), 4: (2, 0), 5: (3, 0), 6: (3, 1), 7: (4, 0), 8: (4, 1), 9: (5, 0), 10: (6, -1), 11: (6, 0)}
COLUMNS = [(1,), (2, 3), (4, 5), (6, 7), (8, 9, 10), (11,), (12,)]
STAFF, GAP = (700.0, 1762.0, 1452.0), 6.4            # the middle line between the two staves, and from line to line


def noted(lines: int) -> tuple[float, float, int]:
    """Where the note of a disc stands, with the lowest tone of a free disc taken for the C below the middle one."""
    semitones = round(higher(lines))
    step, sharp = NATURAL[semitones % 12]
    column = next(index for index, numbers in enumerate(COLUMNS) if FIGURES[numbers[0] - 1].lines == lines)
    return STAFF[0] + 104 + column * 104, STAFF[1] - GAP / 2 * (semitones // 12 * 7 + step - 7), sharp


class Quill:
    """The reader's pen: how much ink a stroke holds is the red of the drawing, and when it was written the green."""

    def __init__(self, pen: Graphics):
        self.pen, self.when = pen, 0.0
        pen.clear((0, 0, 0))
        pen.stroke_linecap("round")

    def to(self, when: float):
        self.when = when

    def color(self, much=0.85):
        return much, much * max(min(self.when, 1), 0.01), 0

    def line(self, points, wide=1.2, much=0.75):
        self.pen.no_fill()
        self.pen.stroke(self.color(much))
        self.pen.stroke_width(wide)
        self.pen.path(Path.polygon(np.asarray(points, float), closed=False))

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
    """How far a disc moves from its middle to its rim, for two lines to seven, over the little that leaves a grain lying,
    and where the one passes the other: there the hollows of its star are."""
    left, foot, wide, high = 118.0, 1890.0, 440.0, 152.0
    level, top = 26.0, 9.0 * STILL
    quill.line([(left, foot - high - 6), (left, foot), (left + wide + 10, foot)], 1.3)
    quill.line([(left, foot - level), (left + wide, foot - level)], 1.0, 0.6)
    quill.write("lies", left + wide + 9, foot - level + 11, 18)
    quill.write("is thrown", left + wide - 46, foot - level - 30, 18)
    quill.write("How far a disc of 2 lines to 7 moves, middle to rim", left - 4, foot - high - 34, 22)
    for tenth in range(11):
        x = left + wide * tenth / 10
        quill.line([(x, foot), (x, foot + (8 if tenth % 5 == 0 else 5))], 0.9)
    quill.write("0", left, foot + 25, 16, "center")
    quill.write("1", left + wide, foot + 25, 16, "center")
    for order, lines in enumerate(range(2, 8)):
        quill.to(0.08 + 0.05 * order)
        moves = sounded(lines)[1]
        on = moves < top
        points = np.stack([left + wide * REACH[on], foot - level * moves[on] / STILL], -1)
        points = points[points[:, 1] > foot - high]
        quill.line(points, 1.25, 0.85)
        quill.write(str(lines), points[-1, 0] + 1, points[-1, 1] - 3, 17, "center")
        x = left + wide * hub(lines)
        quill.line([(x, foot - level), (x, foot)], 0.9, 0.55)
        quill.dot(x, foot - level, 2.4)
        cut = next(figure.hub for figure in FIGURES if figure.lines == lines and figure.hub)
        x = left + wide * cut
        quill.line([(x - 3, foot + 7), (x + 3, foot + 13)], 1.2, 0.95)
        quill.line([(x - 3, foot + 13), (x + 3, foot + 7)], 1.2, 0.95)
    quill.to(0.4)
    quill.write(f"A grain lies where the disc moves less than 1/{1 / STILL:.0f} of its rim: there", left - 4, foot + 50, 20)
    quill.write("the hollows of its star are. × where Capieux cut them.", left - 4, foot + 74, 20)


def write_tones(quill: Quill):
    """The tones of the twelve on two staves, and under each its lines, how much faster it swings than the lowest, how
    many semitones that is, and where the disc is held and bowed."""
    left, middle, right = STAFF
    quill.to(0.45)
    for line in (*range(1, 6), *range(-5, 0)):
        quill.line([(left + 34, middle - line * GAP), (right, middle - line * GAP)], 0.8, 0.6)
    quill.line([(left + 34, middle - 5 * GAP), (left + 34, middle + 5 * GAP)], 1.4)
    quill.write("𝄞", left + 50, middle - GAP * 0.4 + 2, 34, "center", face="'Apple Symbols', 'Noto Music', 'Bravura Text'")
    quill.write("𝄢", left + 51, middle + 5 * GAP - 2, 27, "center", face="'Apple Symbols', 'Noto Music', 'Bravura Text'")
    rows = [("Fig.", 1684), ("lines", 1833), ("swings", 1859), ("semitones", 1885), ("held", 1911), ("bowed", 1937)]
    for name, y in rows:
        quill.write(name, left + 34, y, 20, "right" if name == "Fig." else "center")
    lowest = sounded(2)[0]
    for order, numbers in enumerate(COLUMNS):
        quill.to(0.5 + 0.5 * order / len(COLUMNS))
        figures = [FIGURES[number - 1] for number in numbers]
        lines = figures[0].lines
        x, y, sharp = noted(lines)
        head = np.stack([5.0 * np.cos(np.linspace(0, tau, 24)), 3.1 * np.sin(np.linspace(0, tau, 24))], -1) @ np.array([[0.92, -0.38], [0.38, 0.92]])
        quill.line(head + (x, y), 1.7, 0.95)
        for ledger in range(6, int(abs(middle - y) / GAP + 0.1) + 1):
            across = middle - np.sign(middle - y) * ledger * GAP
            quill.line([(x - 9, across), (x + 9, across)], 0.9)
        if sharp < 0:
            quill.line([(x - 15, y - 13), (x - 15, y + 4), (x - 11, y + 1), (x - 9.6, y - 2.4), (x - 11.4, y - 4), (x - 15, y - 1.5)], 1.2)
        elif sharp:
            for dx in (-15.5, -12):
                quill.line([(x + dx, y - 7), (x + dx, y + 8)], 1.0)
            for dy in (-2, 3):
                quill.line([(x - 18, y + dy + 1), (x - 9.5, y + dy - 1.5)], 1.7)
        quill.write(". ".join(map(str, numbers)) + ".", x, 1684, 22, "center")
        above = higher(lines)
        whole = round(above * 4) / 4
        part = {0: "", 0.25: "¼", 0.5: "½", 0.75: "¾"}[abs(whole) % 1]
        said = ("−" if whole < 0 else "") + (str(int(abs(whole))) + part if whole else "0")
        held = [figure.held for figure in figures]
        bows = [figure.bowed[0] for figure in figures]
        cells = [str(lines), f"{sounded(lines)[0] / lowest:.2f}", said, ". ".join(dict.fromkeys(held)),
                 ". ".join(dict.fromkeys(bow or "between" for bow in bows))]
        for (_, y), cell in zip(rows[1:], cells):
            quill.write(cell, x, y, 20 if len(cell) < 9 else 17.5, "center")


# ------------------------------------------------------------------ what the light falls on

GROUND = f"""
const SIZE = vec2<f32>({WIDTH}.0, {HEIGHT}.0);
const PLATE = vec4<f32>({', '.join(map(str, PLATE))});
const LEAF = vec4<f32>({', '.join(map(str, LEAF))});
const LIGHT = vec2<f32>(-0.62, -0.78);                // the window is at the upper left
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
"""

# The copper, and the leaf that was printed from it.
PRINT = GROUND + """
fn cut_at(q: vec2<f32>) -> f32 {
    let d = sample(input0, q / SIZE);
    return select(0.0, d.r, d.g <= d.r * params.cut + 0.002);
}
fn slope(q: vec2<f32>, e: f32) -> vec2<f32> {
    return vec2<f32>(cut_at(q + vec2<f32>(e, 0.0)) - cut_at(q - vec2<f32>(e, 0.0)), cut_at(q + vec2<f32>(0.0, e)) - cut_at(q - vec2<f32>(0.0, e)));
}
// The rag goes over the plate slantwise, and what it leaves is drawn out that way.
fn wiped(q: vec2<f32>) -> f32 {
    let along = dot(q, vec2<f32>(0.88, 0.47));
    let across = dot(q, vec2<f32>(-0.47, 0.88));
    return noise(vec2<f32>(along * 0.004, across * 0.05)) * 0.55 + noise(vec2<f32>(along * 0.012, across * 0.33)) * 0.30 + noise(vec2<f32>(along * 0.03, across * 1.1)) * 0.15;
}

fn bench(p: vec2<f32>) -> vec3<f32> {
    // The bench: an oak board under a window, dark with use, its rays and pores along the grain.
    let grain = vec2<f32>(p.x + 26.0 * noise(p * vec2<f32>(0.003, 0.0011)), p.y);
    let year = noise(vec2<f32>(grain.x * 0.045, grain.y * 0.0012)) * 0.6 + noise(vec2<f32>(grain.x * 0.16, grain.y * 0.003)) * 0.4;
    let pore = smoothstep(0.62, 0.80, noise(vec2<f32>(grain.x * 0.75, grain.y * 0.022))) * smoothstep(0.35, 0.6, year);
    let joint = min(abs(p.x - 62.0), abs(p.x - 1388.0));
    let tone = mix(vec3<f32>(0.170, 0.108, 0.070), vec3<f32>(0.265, 0.180, 0.118), year) * (1.0 - 0.45 * pore) * (1.0 - 0.75 * exp(-joint * joint * 0.35));
    return tone * (1.12 - 0.55 * length(p / SIZE - vec2<f32>(0.3, 0.25)));
}

// The plate at `p`, where the print will have the place `q`.
fn metal(p: vec2<f32>, q: vec2<f32>) -> vec3<f32> {
    let depth = cut_at(q);
    let g = slope(q, 0.6) * vec2<f32>(-1.0, 1.0);
    let steep = length(g);
    // Hammered flat, scraped, and rubbed with charcoal one way: a dull mirror with the window across it.
    let uneven = vec2<f32>(noise(p * 0.008), noise(p * 0.008 + 40.0)) - 0.5;
    let at = p + 210.0 * uneven;
    let pane = dot(at - SIZE * vec2<f32>(0.40, 0.34), vec2<f32>(0.80, 0.60));
    let window = exp(-pow(pane / 330.0, 2.0)) * 0.9 + 0.25 * exp(-pow((pane - 720.0) / 150.0, 2.0));
    let charcoal = noise(vec2<f32>(dot(p, vec2<f32>(0.6, 0.8)) * 1.3, dot(p, vec2<f32>(-0.8, 0.6)) * 0.012)) - 0.5;
    let tarnish = soft(p * 0.004 + 9.0);
    var face = params.copper.rgb * (0.44 + 0.62 * window + 0.10 * charcoal) * mix(vec3<f32>(1.0), vec3<f32>(0.90, 0.82, 0.80), smoothstep(0.4, 0.75, tarnish));
    face += vec3<f32>(0.24, 0.20, 0.17) * pow(window, 3.0);
    // The dry point only scratches: a thread of light, from whichever side it is seen.
    let scratched = sample(input0, q / SIZE).b * step(outside(q, PLATE, 7.0), -5.5);
    face = mix(face, vec3<f32>(1.0, 0.82, 0.70) * (0.62 + 0.38 * window), 0.55 * scratched);
    // A cut is a groove with one flank to the window and one away from it. New copper is pink, until the air has been at it.
    let d = sample(input0, q / SIZE);
    let age = params.cut - d.g / max(d.r, 0.01);
    let fresh = exp(-max(age, 0.0) * 14.0) * step(0.02, depth);
    let lit = dot(g, LIGHT) / max(steep, 0.001) * smoothstep(0.03, 0.4, steep);
    var groove = mix(face * 0.42, vec3<f32>(0.86, 0.52, 0.40) * (0.45 + 0.4 * window), 0.45);
    groove = mix(groove, vec3<f32>(1.0, 0.76, 0.62), 0.55 * fresh);
    var color = mix(face, groove, smoothstep(0.1, 0.7, depth));
    color += vec3<f32>(0.60, 0.46, 0.38) * max(-lit, 0.0) * 0.8 - vec3<f32>(0.30, 0.22, 0.18) * max(lit, 0.0);
    // Ink is dabbed over all of it, and the rag takes it off what is not sunk.
    let way = (p.x * 0.6 + p.y) / (SIZE.x * 0.6 + SIZE.y);
    let ragged = 0.10 * wiped(p) + 0.03 * noise(p * 0.06);
    let coat = smoothstep(0.0, 0.03, params.inked * 2.5 - way - 0.02 + ragged);
    let rag = smoothstep(0.0, 0.07, params.inked * 2.5 - 1.3 - way + ragged);
    let film = coat * mix(0.82 + 0.25 * wiped(p.yx), max(smoothstep(0.1, 0.5, depth), 0.09 * wiped(p)), rag);
    color = mix(color, params.ink.rgb * (0.7 + 0.9 * window * coat * (1.0 - rag)), clamp(film * 1.1, 0.0, 1.0));
    // Filed to a slope all round, so that it does not cut the paper.
    let edge = outside(q, PLATE, 7.0);
    let facing = dot(outward(q, PLATE) * vec2<f32>(-1.0, 1.0), LIGHT);
    color = mix(color, params.copper.rgb * (0.75 + 0.65 * facing), smoothstep(-5.5, -4.6, edge));
    let bed = bench(p) * (1.0 - 0.72 * exp(-max(edge, 0.0) / (9.0 + 16.0 * step(facing, 0.0))));
    return mix(color, bed, smoothstep(-0.5, 0.5, edge));
}

// How the sheet lies: it was printed damp, and dried with a slow wave in it that the plate's own face does not have.
fn cockle(q: vec2<f32>) -> f32 { return noise(q * vec2<f32>(0.0042, 0.0026) + 3.0) + 0.4 * noise(q * vec2<f32>(0.010, 0.006) + 20.0); }

// Its edge as it came from the mould, where the pulp ran thin under the frame, or where the binder's knife went.
fn torn(q: vec2<f32>, sheet: f32) -> f32 {
    let off = outside(q, LEAF, 1.0);
    let along = q.x + q.y + sheet * 311.0;
    let thin = 2.4 * noise(vec2<f32>(along * 0.021, 2.0)) + 1.1 * noise(vec2<f32>(along * 0.13, 5.0)) + 0.6 * noise(vec2<f32>(along * 0.6, 7.0))
        + 4.5 * pow(noise(vec2<f32>(along * 0.011, 9.0)), 4.0);
    return off + select(0.4 * noise(vec2<f32>(along * 0.4, 1.0)), thin, q.x > LEAF.z - 14.0 || q.y < LEAF.y + 14.0);
}

fn spot(q: vec2<f32>, wide: f32, among: f32) -> f32 {
    // Iron in the pulp, rusted where the damp stood: a dark grain in a stain that has crept out round it.
    let square = floor(q / wide);
    if chance(square + wide) > among { return 0.0; }
    let at = (square + 0.2 + 0.6 * vec2<f32>(chance(square + 11.0), chance(square + 23.0))) * wide;
    let reach = wide * (0.05 + 0.13 * chance(square + 31.0) * chance(square + 37.0) * 2.0);
    let far = length(q - at) / reach * (0.8 + 0.5 * noise(q * 0.09 + wide));
    return exp(-far * far * 1.6) * (0.35 + 0.4 * chance(square + 41.0)) + 0.35 * exp(-pow(far * 5.0, 2.0));
}

fn paper(q: vec2<f32>, side: f32) -> vec3<f32> {
    let light = LIGHT * vec2<f32>(side, 1.0);
    let edge = outside(q, PLATE, 7.0);
    let pressed = smoothstep(1.0, -2.0, edge);
    var color = params.paper.rgb;
    // The sheet in its book: it comes up out of the sewing at the left, and lies.
    color *= 1.0 - 0.52 * exp(-max(q.x + 8.0, 0.0) / 34.0) - 0.12 * exp(-max(q.x, 0.0) / 150.0);
    let apart = 9.0;
    let wave = vec2<f32>(cockle(q + vec2<f32>(apart, 0.0)), cockle(q + vec2<f32>(0.0, apart))) - cockle(q);
    color *= 1.0 - 1.35 * dot(wave, light) * mix(1.0, 0.35, pressed);
    // Fibres as they fell, and the wires of the mould they fell on: a close ribbing down the page and, a thumb's width
    // apart, the chains that held it, which run across since the sheet was folded twice. The press has ironed the plate's
    // own ground smooth.
    let e = 0.9;
    let tooth = vec2<f32>(soft((q + vec2<f32>(e, 0.0)) * 0.34), soft((q + vec2<f32>(0.0, e)) * 0.34)) - soft(q * 0.34);
    color *= 1.0 - 0.17 * dot(tooth, light) * mix(1.0, 0.42, pressed);
    let wire = sin(q.x * 0.838 + 1.5 * noise(q * vec2<f32>(0.01, 0.004)));
    let chain = exp(-pow((fract((q.y + 4.0 * noise(vec2<f32>(q.x * 0.006, 3.0))) / 188.0 + 0.3) - 0.5) * 188.0 / 2.6, 2.0));
    color *= 1.0 + (0.0055 * wire - 0.018 * chain) * (0.5 + noise(q * 0.02)) * mix(1.0, 0.5, pressed);
    let fibre = smoothstep(0.80, 0.93, noise(vec2<f32>(dot(q, vec2<f32>(0.8, 0.6)) * 0.055, dot(q, vec2<f32>(-0.6, 0.8)) * 0.9)));
    color *= 1.0 - 0.035 * fibre;
    // Air and hands browned it from the edges in, damp from the foot.
    let from_edge = min(min(LEAF.z - q.x, q.y - LEAF.y), LEAF.w - q.y);
    let browned = 0.30 * exp(-max(from_edge, 0.0) / (13.0 + 24.0 * noise(q * 0.008))) + 0.10 * exp(-max(from_edge, 0.0) / 120.0)
        + 0.16 * smoothstep(0.52, 0.75, soft(q * 0.0045 + 30.0)) * smoothstep(900.0, 2000.0, q.y + 0.25 * q.x);
    color *= mix(vec3<f32>(1.0), vec3<f32>(0.80, 0.66, 0.46), clamp(browned, 0.0, 1.0));
    let damp = 0.35 + 0.65 * smoothstep(0.42, 0.62, soft(q * 0.0036 + 11.0));
    let rust = clamp(spot(q, 170.0, 0.22 * damp) + spot(q + 60.0, 74.0, 0.12 * damp) + 0.8 * spot(q + 20.0, 31.0, 0.05 * damp), 0.0, 1.0);
    color *= mix(vec3<f32>(1.0), vec3<f32>(0.80, 0.60, 0.38), 0.62 * rust);
    // Where the plate stopped, the sheet goes over its filed edge.
    let falls = dot(outward(q, PLATE), light);
    color *= 1.0 + falls * (0.24 * exp(-pow((edge - 0.6) / 1.4, 2.0)) + 0.07 * exp(-max(edge, 0.0) / 6.0) * step(0.0, edge));
    let depth = cut_at(q);
    let g = slope(q, 0.7);
    if side < 0.0 {
        color *= 1.0 - 0.22 * dot(g, light) * pressed;
        return color * mix(vec3<f32>(1.0), vec3<f32>(0.90, 0.88, 0.85), depth);
    }
    // What the rag did not take: a veil over the whole plate, more of it where a cut was full, and a line at its edge.
    var near = 0.0;
    for (var index = 1; index < 4; index++) { near += cut_at(q - vec2<f32>(0.88, 0.47) * f32(index) * 5.0) * exp(-f32(index) * 0.7); }
    let veil = pressed * (0.003 + 0.024 * wiped(q) + 0.026 * near * (0.5 + noise(q * 0.12)));
    let rim = exp(-pow((edge + 0.8) / 0.9, 2.0)) * smoothstep(0.52, 0.68, noise(vec2<f32>((q.x + q.y) * 0.021, 4.0))) * (0.3 + 0.6 * noise(q * 0.35));
    // A thread of ink stays in a scratch as well.
    let scratched = pressed * sample(input0, q / SIZE).b * (0.35 + 0.65 * smoothstep(0.35, 0.65, noise(q * 0.03 + 8.0)));
    let grain = soft(q * 0.9);
    var ink = depth * (0.96 + 0.16 * depth) - 0.10 * smoothstep(0.62, 0.85, grain) * smoothstep(0.4, 0.8, depth);
    ink = clamp(max(ink, max(veil, max(rim * 0.8, (0.13 + 0.14 * step(0.8, sample(input0, q / SIZE).b)) * scratched))), 0.0, 1.0);
    color *= exp(-ink * (vec3<f32>(1.0) - params.ink.rgb) * vec3<f32>(2.75, 2.85, 2.95));
    // It stands up from the sheet: lit along the side to the window, and throwing a little shade on the other.
    let stands = cut_at(q + light * 0.8) - depth;
    color *= (1.0 - 0.20 * max(stands, 0.0) * (1.0 - depth));
    color += vec3<f32>(0.30, 0.28, 0.25) * pow(max(dot(g, light), 0.0), 1.2) * smoothstep(0.3, 0.8, depth) * 0.55;
    color += vec3<f32>(0.050, 0.047, 0.042) * smoothstep(0.55, 0.9, depth) * smoothstep(0.45, 0.8, noise(q * vec2<f32>(0.5, 0.7)));
    // The reader's ink has gone into the sheet, and has browned; it is darkest at the end of a stroke and along its sides.
    let note = sample(input1, q / SIZE);
    if note.r > 0.01 && note.g <= note.r * params.written + 0.002 {
        let around = (sample(input1, (q + vec2<f32>(1.1, 0.0)) / SIZE).r + sample(input1, (q - vec2<f32>(1.1, 0.0)) / SIZE).r
            + sample(input1, (q + vec2<f32>(0.0, 1.1)) / SIZE).r + sample(input1, (q - vec2<f32>(0.0, 1.1)) / SIZE).r) / 4.0;
        let load = note.r * (0.72 + 0.38 * smoothstep(0.85, 0.5, around)) * (0.78 + 0.44 * noise(q * 0.045)) * (0.92 + 0.16 * grain);
        color *= exp(-load * (vec3<f32>(1.0) - params.brown.rgb) * 1.9);
    }
    return color;
}

// Beyond the leaf lie the edges of those under it, and then the table.
fn under(p: vec2<f32>) -> vec3<f32> {
    var color = vec3<f32>(0.115, 0.098, 0.088) * (0.8 + 0.4 * noise(p * vec2<f32>(0.5, 0.05)));
    for (var index = 5; index >= 1; index--) {
        let deep = f32(index);
        let shift = vec2<f32>(4.0 * deep + 7.0 * chance(vec2<f32>(deep, 3.0)), 0.8 * deep - 7.0 * chance(vec2<f32>(deep, 7.0)));
        let edge = torn(p - shift, deep);
        let sheet = params.paper.rgb * vec3<f32>(0.80, 0.74, 0.64) * (0.80 + 0.14 * chance(vec2<f32>(deep, 1.0))) * (0.9 + 0.2 * noise(p * 0.3 + deep * 20.0));
        color *= 1.0 - 0.45 * exp(-max(edge, 0.0) / 3.5);
        color = mix(sheet, color, smoothstep(-0.6, 0.6, edge));
    }
    return color * (1.0 - 0.55 * exp(-max(torn(p, 0.0), 0.0) / 4.5));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * SIZE;
    var color = vec3<f32>(0.0);
    let axis = LEAF.z / 2.0;
    if params.turned < 1.0 { color = metal(p, vec2<f32>(LEAF.z - p.x, p.y)); }
    if params.turned > 0.0 {
        // The sheet is taken up by its edge and turned over. The eye is a good way above it.
        let turn = params.turned * 3.14159265;
        let across = p.x - axis;
        let facing = cos(turn) * 4200.0 + across * sin(turn);
        let along = across * 4200.0 / facing;
        let near = 4200.0 / (4200.0 - along * sin(turn));
        let q = vec2<f32>(axis - along, SIZE.y * 0.5 + (p.y - SIZE.y * 0.5) / near);
        let back = under(p);
        color = mix(color * (1.0 - 0.5 * params.turned), back, smoothstep(0.80, 1.0, params.turned));
        let edge = torn(q, 0.0);
        if near > 0.0 && edge < 0.6 {
            let side = select(1.0, -1.0, facing > 0.0);
            let sheet = paper(q, side) * (1.0 - 0.38 * sin(turn) * select(0.3, 0.7, facing > 0.0));
            color = mix(sheet, color, smoothstep(-0.6, 0.6, edge));
        }
    }
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""

# A thing laid on the leaf. `params.at` is its middle on the leaf and how large it is, `laid` how near it is to lying there,
# `rung` how hard it is bowed, and `lines` how it divides.
THING = GROUND + """
struct Swing { much: f32, way: vec2<f32> }

fn laid_on(uv: vec2<f32>) -> vec2<f32> { return (uv - 0.5) * params.span / params.at.z; }

fn edge_of(d: vec2<f32>) -> f32 { return (length(d) - 1.0) * params.at.z; }

fn shaded(d: vec2<f32>, dark: f32) -> f32 {
    // Its shadow, wider and fainter the higher it is held.
    let lifted = 1.0 - params.laid;
    let far = edge_of(d + LIGHT * (0.022 + 0.30 * lifted));
    let contact = edge_of(d + LIGHT * 0.006);
    let wide = 2.6 + 34.0 * lifted;
    return dark * (1.0 - smoothstep(-wide, wide, far)) * (1.0 - 0.6 * lifted) + 0.30 * params.laid * exp(-max(contact, 0.0) / 2.2);
}
"""

DISC = THING + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let d = laid_on(uv);
    let edge = edge_of(d);
    let there = smoothstep(0.0, 0.25, params.laid);
    let shadow = shaded(d, 0.50) * there * step(-1.5, edge);
    if edge > 1.5 { return vec4<f32>(vec3<f32>(0.10, 0.06, 0.03) * shadow, shadow); }
    let p = d * params.at.z + params.at.xy;
    let far = length(d);
    let angle = atan2(d.x, -d.y);
    // Sheet brass, hammered and rubbed: nearly flat, with the window lying across it, and scratches the way it was rubbed.
    var tilt = (vec2<f32>(noise(p * 0.016), noise(p * 0.016 + 30.0)) - 0.5) * 0.16 + (vec2<f32>(noise(p * 0.06), noise(p * 0.06 + 30.0)) - 0.5) * 0.045;
    // While it sounds each part of it swings through, too fast to be seen but for what it does to the light.
    let lines = params.lines;
    let reach = pow(far, max(lines, 1.5));
    let out = d / max(far, 0.001);
    let round = vec2<f32>(-out.y, out.x);
    let swing = (out * sin(lines * angle) * reach * 1.4 + round * cos(lines * angle) * reach) * params.rung;
    let still = dot(d + tilt, vec2<f32>(0.78, 0.62));
    var window = 0.0;
    for (var index = -2; index <= 2; index++) {
        let at = still + dot(swing, vec2<f32>(0.78, 0.62)) * f32(index) * 0.34;
        window += (exp(-pow((at + 0.16) / 0.40, 2.0)) + 0.30 * exp(-pow((at - 0.74) / 0.12, 2.0))) / 5.0;
    }
    let rubbed = noise(vec2<f32>(dot(p, vec2<f32>(0.92, 0.39)) * 0.03, dot(p, vec2<f32>(-0.39, 0.92)) * 1.5));
    let tarnish = soft(p * 0.02 + 5.0);
    var color = params.brass.rgb * (0.60 + 0.50 * window + 0.16 * (rubbed - 0.5)) * mix(vec3<f32>(1.0), vec3<f32>(0.86, 0.80, 0.74), smoothstep(0.45, 0.8, tarnish));
    color += vec3<f32>(0.16, 0.155, 0.14) * pow(window, 1.6);
    // The cut edge is eased with a file, and takes the light on one side.
    let facing = dot(out, LIGHT);
    let filed = smoothstep(-2.6, -1.8, edge);
    color = mix(color, params.brass.rgb * (0.72 + 0.75 * facing) + vec3<f32>(0.25) * pow(max(facing, 0.0), 6.0), filed);
    let whole = (1.0 - smoothstep(-0.5, 0.5, edge)) * there;
    return vec4<f32>(color * whole + vec3<f32>(0.10, 0.06, 0.03) * shadow * (1.0 - whole), whole + shadow * (1.0 - whole));
}
"""

VESSEL = THING + """
// The bowl below the water: white glaze with a blue line round it, its near wall in its own shade and the far one lit.
fn below(d: vec2<f32>) -> vec3<f32> {
    let far = length(d);
    let steep = smoothstep(0.50, 0.93, far);
    let lit = -dot(d / max(far, 0.001), LIGHT) * steep;
    let grey = 0.86 + 0.15 * lit - 0.10 * steep + 0.02 * soft(d * 5.0);
    let line = exp(-pow((far - 0.865) / 0.011, 2.0)) + 0.8 * exp(-pow((far - 0.83) / 0.005, 2.0));
    return mix(params.glaze.rgb * grey, params.blue.rgb * (0.8 + 0.3 * noise(d * 14.0)), clamp(line, 0.0, 1.0) * 0.85);
}
// How high the water stands. The parts of the bowl that swing shake it into ribs, which run in from the edge and cross
// one another, and die away where the thrown water does.
fn water(d: vec2<f32>) -> f32 {
    let far = length(d) / 0.93;
    let angle = atan2(d.x, -d.y);
    let shaken = pow(far, params.lines) * abs(sin(params.lines * angle));
    let dies = smoothstep(params.thrown * 0.35, params.thrown * 2.6, shaken) * (0.45 + 0.55 * shaken);
    let run = params.time * 17.0;
    let ribs = sin(far * 88.0 + run + 2.2 * noise(d * 9.0)) * cos(angle * 46.0 + 1.6 * noise(d * 11.0 + 5.0));
    let threads = sin(angle * 74.0 + 3.0 * noise(d * vec2<f32>(7.0, 7.0) + params.time * 0.9)) * 0.7;
    let calm = 0.10 * sin(far * 31.0 + run * 0.35) * far * far * (1.0 - 0.6 * dies);
    return (dies * (ribs + threads * (1.0 - smoothstep(0.35, 0.9, shaken))) + calm) * params.rung;
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let d = laid_on(uv);
    let edge = edge_of(d);
    let there = smoothstep(0.0, 0.25, params.laid);
    let shadow = shaded(d, 0.26) * there * step(-1.5, edge);
    if edge > 1.5 { return vec4<f32>(vec3<f32>(0.10, 0.09, 0.07) * shadow, shadow); }
    let far = length(d);
    let out = d / max(far, 0.001);
    let e = 0.006;
    let here = water(d);
    let g = vec2<f32>(water(d + vec2<f32>(e, 0.0)) - here, water(d + vec2<f32>(0.0, e)) - here) / e * 0.018;
    let lens = (water(d + vec2<f32>(e * 2.5, 0.0)) + water(d - vec2<f32>(e * 2.5, 0.0)) + water(d + vec2<f32>(0.0, e * 2.5)) + water(d - vec2<f32>(0.0, e * 2.5)) - 4.0 * here);
    var color = below(d - g * 0.085) * vec3<f32>(0.93, 0.965, 0.955);
    // A crest gathers the light on the page under it, and a hollow scatters it. Each slope has the window in it once.
    color *= 1.0 - 0.15 * clamp(lens, -2.2, 1.8);
    let facing = dot(g, -LIGHT);
    color += vec3<f32>(0.62, 0.66, 0.68) * pow(clamp(facing * 0.95, 0.0, 1.0), 1.8);
    color -= vec3<f32>(0.52, 0.47, 0.42) * pow(clamp(-facing * 1.0, 0.0, 1.0), 1.5);
    // The window whole, where the water is flat.
    let seen = d + g * 0.55 - vec2<f32>(-0.10, -0.16);
    let square = vec2<f32>(dot(seen, vec2<f32>(0.62, 0.78)), dot(seen, vec2<f32>(-0.78, 0.62)));
    let bars = min(abs(square.x), min(abs(square.y), abs(abs(square.y) - 0.34)));
    let pane = max(abs(square.x) - 0.26, abs(square.y) - 0.66);
    color += vec3<f32>(0.085, 0.095, 0.105) * (1.0 - smoothstep(-0.03, 0.03, pane)) * smoothstep(0.008, 0.024, bars);
    // The lip: glaze runs thin over it, so that the body shows warm there, and the light lies along its round.
    let lip = (far - 0.93) / 0.07;
    if lip > -0.4 {
        let bend = clamp(lip, 0.0, 1.0) * 2.0 - 1.0;
        let toward = dot(out, LIGHT) * bend;
        var glaze = params.glaze.rgb * (0.80 + 0.26 * toward) * mix(vec3<f32>(1.0), vec3<f32>(0.97, 0.90, 0.80), exp(-bend * bend * 9.0) * 0.5);
        glaze += vec3<f32>(0.40) * exp(-pow((toward - 0.52) / 0.13, 2.0));
        color = mix(color * (1.0 - 0.22 * smoothstep(-0.4, 0.0, lip) * max(dot(out, LIGHT) + 0.4, 0.0)), glaze, smoothstep(-0.04, 0.04, lip));
    }
    let whole = (1.0 - smoothstep(-0.5, 0.5, edge)) * there;
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)) * whole + vec3<f32>(0.10, 0.09, 0.07) * shadow * (1.0 - whole), whole + shadow * (1.0 - whole));
}
"""


# ------------------------------------------------------------------ the sand

GRID = 401
STEPS = 72


class Sand:
    """The sand of one disc, grain by grain, from where it fell to where it came to lie."""

    def __init__(self, figure: Figure):
        chance = np.random.default_rng(figure.number * 61)
        self.moves, down, across = self.motion(figure)
        still = (self.moves <= 0) & (np.hypot(*np.meshgrid(*[np.linspace(-1, 1, GRID)] * 2)) < 1)
        count = int(np.clip(still.mean() * 4 * RADIUS ** 2 / 1.75, 2200, 12000))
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
                places = np.where((out > 0.985)[:, None], places / out[:, None] * (1.97 - np.minimum(out, 1.5)[:, None]), places)
            track.append(places.astype(np.float32))
        self.track = np.stack(track) * RADIUS
        self.turned = chance.uniform(0, tau, count)
        self.size = chance.lognormal(-0.22, 0.24, count).clip(0.5, 1.4)
        self.falls = chance.uniform(0, 1, count)
        self.color = np.array([[int(color[at:at + 2], 16) / 255 for at in (1, 3, 5)] for color in SAND])[chance.integers(0, len(SAND), count)]
        self.color = np.clip(self.color * chance.uniform(0.86, 1.05, (count, 1)), 0, 1)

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
            lies = aside / figure.lines < np.maximum(np.interp(out, REACH, ray(figure.lines)), 0.008 / np.maximum(out, 0.01))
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
        high = high + 26 * (1 - drop)
        there = drop > 0
        at = (now + (then - now) * part)[there]
        high, turned, size = high[there], self.turned[there] + hop[there] * part * 0.3, self.size[there]
        shadow = np.column_stack([np.full((len(at), 3), (0.16, 0.09, 0.02)), 0.62 / (1 + 0.35 * high)])
        pen.no_stroke()
        pen.instances(GRAIN, at + np.array([0.75, 0.95]) * (0.9 + high[:, None]), rotate=turned, scale=size * 1.05, fill=shadow)
        lifted = at - np.array([0.0, 0.25]) * high[:, None]
        pen.instances(GRAIN, lifted, rotate=turned, scale=size, fill=self.color[there] * 0.78)
        # A flat of a grain here and there is turned to the window.
        bright = self.falls[there] % 0.1 > 0.045
        pen.instances(GRAIN, (lifted - np.array([0.30, 0.38]))[bright], rotate=turned[bright] + 1, scale=size[bright] * 0.5, fill=np.minimum(self.color[there][bright] * 1.1, 1))


GRAIN = Path.polygon([(1.5, 0.1), (0.7, 1.05), (-0.6, 1.0), (-1.4, 0.15), (-0.8, -0.95), (0.6, -1.1)])


def lay_bow(pen: Graphics, figure: Figure, stroke: float, press: float):
    """The bow, which goes up and down past the edge and leans along it, so that from above it is seen much shortened. The
    end with the head stands highest, and there its shadow is farthest from it."""
    slid = 38 * sin(stroke)
    back, front = -84 + slid, 84 + slid
    stick = Path.from_svg(f"M{back - 6} -13.4 Q{slid} -7.6 {front} -12.6 L{front} -10.6 Q{slid} -5.0 {back - 6} -10.4 Z")
    head = Path.from_svg(f"M{front - 9} -11.8 Q{front - 3} -13.6 {front + 5.5} -13.0 L{front + 1.5} -0.6 L{front - 3.5} -0.6 Q{front - 2} -8 {front - 9} -9.8 Z")
    frog = Path.from_svg(f"M{back} -10.8 L{back + 17} -10.8 Q{back + 14} -6 {back + 18} -1.2 L{back} -1.2 Z")
    hair = Path.rect(back + 14, -2.3, front - back - 15, 2.3)
    angle = radians(figure.bowed[1])
    with pen.state():
        pen.translate(*round_from_top(angle, RADIUS + 0.6 + 12 * (1 - press)))
        with pen.state(), pen.layer(opacity=0.42 * press, blur=2.0):
            # The light comes from the upper left of the page, whichever way the bow lies on it.
            pen.apply((1.0, 0.0, 0.0, 1.0, 9.0, 11.5))
            pen.rotate(angle + 0.07)
            pen.no_stroke()
            pen.fill("#1a1008")
            for part in (stick, head, frog, hair):
                pen.path(part)
        with pen.layer(opacity=press):
            pen.rotate(angle)
            pen.no_stroke()
            pen.fill("#f1ead8")
            pen.path(hair)
            pen.fill("#b9ae93")
            pen.rect(back + 14, -0.7, front - back - 15, 0.6)
            pen.fill("#5a2c16")
            pen.path(stick)
            pen.path(head)
            pen.fill("#e8dfca")
            pen.polygon([(front - 3.6, -1.6), (front + 1.8, -1.6), (front + 1.4, 0), (front - 3.4, 0)])
            pen.fill("#17120f")
            pen.path(frog)
            pen.fill("#d8d3c8")
            pen.circle(back + 7, -6, 1.8)
            pen.rect(back + 14.5, -3.4, 4.4, 3.4, 0.6)
            pen.rect(back - 10, -13.2, 4.5, 2.7, 0.8)
            pen.no_fill()
            pen.stroke("#b06b3c")
            pen.stroke_width(0.7)
            pen.path(Path.from_svg(f"M{back - 4} -12.7 Q{slid} -6.9 {front - 2} -12.1"))


# ------------------------------------------------------------------ the picture

@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=STRUCK, duration=LOOP, tags=["study", "science"])
def chladni_tab1():
    clock = use_time()
    plate, notes = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
    cut_plate().drawn(plate, CUT[1])
    with plate.layer(blend_mode="plus-lighter"):
        set_out(plate)
    quill = Quill(notes)
    write_stars(quill)
    write_tones(quill)
    sand = {figure.number: Sand(figure) for figure in FIGURES if not figure.water}
    span = 2.5 * RADIUS

    def share(cue, time: float, easing="linear") -> float:
        return motion.tween(time, 0, 1, cue[1], delay=cue[0], easing=easing)

    def ring(pen: Graphics, figure: Figure, since: float):
        """One thing on the leaf: let down, strewn, bowed until its sand lies, left for a breath, and taken away."""
        laid = motion.tween(since, 0, 1, 0.5, easing="cubic-out") - motion.tween(since, 0, 1, 0.45, delay=RINGS - 0.45, easing="cubic-in")
        press = motion.tween(since, 0, 1, 0.25, delay=1.05) - motion.tween(since, 0, 1, 0.3, delay=5.5)
        x, y = figure.place - np.array([0, 16]) * (1 - laid)
        size = RADIUS * (1 + 0.05 * (1 - laid))
        with pen.state():
            pen.translate(x, y)
            if figure.water:
                shown = shader(VESSEL, at=(x, y, size), span=span, laid=laid, rung=press, lines=figure.lines, time=since, thrown=THROWN, glaze=GLAZE, blue=BLUE)
            else:
                shown = shader(DISC, at=(x, y, size), span=span, laid=laid, rung=press, lines=figure.lines, brass=BRASS)
            pen.image(shown.keyed(figure.number), -span / 2, -span / 2, span, span)
            if not figure.water and laid > 0.3:
                with pen.layer(opacity=min((laid - 0.3) / 0.4, 1)):
                    pen.scale(size / RADIUS)
                    sand[figure.number].draw(pen, share((0.45, 0.6), since), share((1.1, 4.1), since))
            if press > 0:
                lay_bow(pen, figure, since * 7, press)
        # What is heard is ringed where it stands in the notes.
        note_x, note_y, _ = noted(figure.lines)
        pen.no_fill()
        pen.stroke((0.66, 0.16, 0.09, 0.85 * press))
        pen.stroke_width(1.8)
        pen.ellipse(note_x, note_y, 12.5, 9.5)

    def draw(pen: Graphics):
        time = clock()
        pen.image(shader(PRINT, plate, notes, cut=share(CUT, time), inked=share(WIPED, time), turned=share(TURNED, time, "sine-in-out"), written=share(WRITTEN, time),
                         copper=COPPER, paper=PAPER, ink=INK, brown=BROWN), 0, 0, WIDTH, HEIGHT)
        for index, figure in enumerate(FIGURES):
            since = (time - ROUND - index * APART) % (12 * APART) if time > ROUND + index * APART else -1.0
            if 0 <= since < RINGS:
                ring(pen, figure, since)

    return canvas(draw, width=WIDTH, height=HEIGHT)
