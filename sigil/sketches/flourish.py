"""A typefounder's proof of one flower, which makes nine frames and has nothing added to it, only turned.

A founder of the eighteenth century cast ornament as he cast letters: small
square pieces that a compositor sets side by side, their stems meeting at the
edges, until they are a border. This one is Aurélie, cut on two punches, the
flower and its pendant, which is its mirror image. A stem comes to the middle
of each of its sides, square to the side and of one thickness, so a neighbour
joins it whichever way either is turned. Its four corners are as unlike as ink
allows: a sun under a hatched crescent, a black leaf, an open scroll, and two
berries on a bare tendril. Two hundred and twenty-four of them stand round a
title page, and which corners meet decides what the frame looks like.

The left column is the small stock, by the bodies it is cast on. The right one
has the two punches at four times their size, the nine combinations, the
bodies, and a bill of what stands in the frame. The sheet is made in the order
a shop would work: the rules, the punch, the stock, the frame piece by piece
from its corner round, the words, and the one line in red. Then it rests, and
every so often a turning runs round the frame behind a few red pieces, each
flower is lifted, turned and put back where it was, and it is the next frame.

EDIT THESE FIRST
  COMBINATIONS — the nine frames, each four letters: the corner that the first four flowers turn to one middle.
  REST, TURNING — how long a frame is left to be read, and how long the turning takes to go round it.
  TABLE — the rows of small stock: the body, the pieces that repeat, the room between them, and how a row ends.
  aurelie() — the flower: every line of it is a `shoot`, which grows from a place on another.
"""

import math
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from sigil import Graphics, Path, motion, paths, shapes, sketch, text, use_time
from sigil.elements import box, canvas
from sigil.signals import computed

COMBINATIONS = ["abdc", "aaaa", "abcb", "ccaa", "ccbd", "baab", "acdd", "acca", "abad"]
STILL, REST, TURNING = 12.0, 6.0, 4.5               # when all is printed, and the two parts of the time after it

PAPER, INK, RED = "#f0efea", "#171411", "#d0371c"
FACE, TITLE = "'Hoefler Text', 'Big Caslon', serif", "'Big Caslon', 'Hoefler Text', serif"

WIDTH, HEIGHT = 1968, 1300
POINT = 4 / 3                                       # every body is so many of these
MEASURE = 384                                       # the width of a column, which every body here divides
LEFT, RIGHT, MIDDLE = 112, 1472, WIDTH / 2
HEAD, FOOT = 106, 1194                              # the outer rules of the three parts, and the last line of each
CELL, COLUMNS, ROWS, DEEP = 48, 16, 20, 4           # a flower, and the frame of them: across, down and through
FRAME_LEFT, FRAME_TOP = MIDDLE - COLUMNS * CELL / 2, HEAD + 64
PAGE_TOP = FRAME_TOP + DEEP * CELL                  # the opening in the frame

BODIES = {"Nompareille": 6, "Mignone": 7, "Petit-texte": 8, "Petit-romain": 10, "Philoſophie": 11, "Cicéro": 12,
          "Saint-auguſtin": 14, "Gros-romain": 18, "Petit-parangon": 20, "Paleſtine": 24, "Petit-canon": 28,
          "Triſmégiſte": 36}
#: After the name of a piece `|` is its pendant, and `>`, `v` and `<` turn it by one, two or three quarters.
TABLE = [
    ("Petit-texte", [("etoile", 0.7, "etoile"), ("losange", 0.35, "losange"), ("dent", 0, "dent")]),
    ("Petit-romain", [("fuseau perle", 0.12, "fuseau"), ("trefle", 0.35, "treflev treflev"),
                      ("ramille ramille|", 0.1, "ramille ramille|")]),
    ("Cicéro", [("lis", 0.4, "lisv"), ("gland gland|", 0.3, "gland"), ("crosse etoile crosse|", 0.15, "crosse etoile crosse|")]),
    ("Gros-romain", [("palmette", 0.06, "palmette"), ("arcade", 0, "arcade"), ("vigne", 0, "vigne"),
                     ("rose crosse crosse|", 0.08, "rose")]),
    ("Paleſtine", [("grenade", 0.06, "grenade> grenadev"), ("tulipe grenade", 0.1, "tulipe"), ("soleil", 0.1, "rose")]),
    ("Triſmégiſte", [("aurelie", 0.12, "aurelie> aureliev aurelie<"), ("aurelie|", 0.12, "aurelie|< aurelie|v aurelie|>")]),
]

PATTERNS = [pattern.split() for _, rows in TABLE for pattern, _, _ in rows]


def number(mark: str) -> int:
    """What a piece goes by: the first row it stands in."""
    return next(index for index, pattern in enumerate(PATTERNS, 1) if mark in pattern)


ENGRAVED, FOLDED, STOCKED = 0.4, 3.0, 0.8           # when the flower is cut, its pendant struck, the stock begun
FRAMED = 2.4, 8.2                                   # the first piece of the frame is set, and the last
SETTLES = 0.24                                      # how long a piece takes to come to rest


# The graver ---------------------------------------------------------------------------------------------------------

def shoot(x: float, y: float, heading: float, length: float, *bends: float) -> np.ndarray:
    """A line that grows from a place: rows of x, y and heading. It bends by so many degrees to a unit, evenly along."""
    share = np.linspace(0, 1, 241)
    bend = np.interp(share, np.linspace(0, 1, len(bends)), bends) * length / 240 if len(bends) > 1 else np.zeros(241)
    turned = np.radians(heading + np.concatenate([[0], np.cumsum((bend[1:] + bend[:-1]) / 2)]))
    middle = (turned[1:] + turned[:-1]) / 2
    along = np.concatenate([[[0, 0]], np.cumsum(np.stack([np.cos(middle), np.sin(middle)], 1) * length / 240, axis=0)])
    return np.column_stack([along + (x, y), turned])


def on(line: np.ndarray, share: float, turn: float = 0) -> tuple[float, float, float]:
    """A place so far along a line, and its heading there with a turn, for another to grow from."""
    x, y, heading = line[round(share * (len(line) - 1))]
    return x, y, math.degrees(heading) + turn


def outline(line: np.ndarray, widths: np.ndarray, lean: float, shares: np.ndarray) -> Path:
    """The two sides of a line of these widths as one curve; `lean` gives more of the width to its left side."""
    across = np.stack([np.sin(line[:, 2]), -np.cos(line[:, 2])], 1) * widths[:, None]
    at = np.round(shares * (len(line) - 1)).astype(int)
    made = Path()
    for start, side in ((True, (line[:, :2] + across * (0.5 + lean))[at]), (False, (line[:, :2] - across * (0.5 - lean))[at[::-1]])):
        for kind, values in shapes.curve(side.tolist()).segments():
            {"M": made.move_to if start else made.line_to, "L": made.line_to, "C": made.bezier_curve_to}[kind](*values)
    made.close()
    return made


def stem(line: np.ndarray, start: float, middle: float, end: float) -> Path:
    """A line that swells between its ends."""
    share = np.linspace(0, 1, len(line))
    widths = start + (end - start) * share + (middle - (start + end) / 2) * np.sin(np.pi * share)
    return outline(line, widths, 0, np.linspace(0, 1, 21))


def leaf(line: np.ndarray, width: float, lean: float = 0, root: float = 1.2, belly: float = 0.52, tip: float = 1.4) -> Path:
    """A blade that swells to its belly and runs out to a point; the smaller `tip`, the blunter."""
    share = np.linspace(0, 1, len(line))
    swell = tip * belly / (1 - belly)
    body = share ** swell * (1 - share) ** tip / (belly ** swell * (1 - belly) ** tip)
    return outline(line, root * np.sqrt(1 - share) + width * body, lean, 1 - (1 - np.linspace(0, 1, 15)) ** 2)


def blade(x: float, y: float, heading: float, length: float, width: float, *bends: float, **shape) -> Path:
    return leaf(shoot(x, y, heading, length, *bends), width, **shape)


def dot(x: float, y: float, radius: float) -> Path:
    return shapes.circle(radius=radius, x=x, y=y)


def curl(line: np.ndarray, start: float, middle: float, end: float, ball: float) -> Path:
    """A stem that ends in a ball."""
    return paths.union(stem(line, start, middle, end), dot(*line[-1, :2], ball))


def spray(lobes: list[Path], gap: float = 1.5) -> Path:
    """Leaves laid one over another, each cut round by a white line."""
    made = Path()
    for lobe in lobes:
        made = paths.union(paths.subtract(made, paths.offset(lobe, gap, linejoin="round")), lobe)
    return made


def turned(path: Path, degrees: float) -> Path:
    """About the middle of the body."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return path.transformed((c, s, -s, c, 50 - 50 * c + 50 * s, 50 - 50 * s - 50 * c))


def around(path: Path, count: int) -> Path:
    return paths.union(*(turned(path, 360 * index / count) for index in range(count)))


def both(*parts: Path) -> Path:
    """What is given and its reflection across the middle of the body."""
    half = paths.union(*parts)
    return paths.union(half, half.transformed((-1, 0, 0, 1, 100, 0)))


def polished(path: Path, least: float = 0.06) -> Path:
    """The same outline without its crumbs. Joining and cutting curves leaves hundreds of pieces too short to see where
    they met, and a frame draws every piece of a flower as many times as the flower stands in it."""
    made, at = Path(), (math.inf, math.inf)
    for piece in path.subpaths():
        if abs(piece.area()) < 0.5:                 # no speck is left standing, and no hole that would fill with ink
            continue
        for kind, values in piece.segments():
            if kind != "Z" and max(math.dist(at, values[place:place + 2]) for place in range(0, len(values), 2)) < least:
                continue
            {"M": made.move_to, "L": made.line_to, "Q": made.quadratic_curve_to, "C": made.bezier_curve_to, "Z": made.close}[kind](*values)
            at = values[-2:] if values else at
    return made


def aurelie() -> tuple[Path, list[Path]]:
    """The square flower, 100 to a side, and what the point scribes of it, in order: its stems, then its leaves."""
    joint, quarter = 3.0, 25 * math.pi               # how thick a stem is at an edge, and a quarter turn about a corner
    crescent, bow = shoot(0, 50, 0, quarter, -3.6 / math.pi, -3.6 / math.pi), shoot(50, 100, -90, quarter, 3.6 / math.pi, 3.6 / math.pi)
    volute = shoot(*on(bow, 0.20), 104, 1.0, 1.9, 3.2, 5, 8, 14)
    rib = shoot(*on(bow, 0.42, -11), 72, -2.6, 0.55, 2.75, 0.8, -0.3)
    tendril = shoot(0, 50, 0, 92, 0.2, 1.9, 2.6, 3.0, 4.6, 10)
    side = shoot(*on(tendril, 0.62, -2), 27, 1.8, 4.4)
    # a: the sun, under a crescent hatched across
    share = np.linspace(0, 1, len(crescent))
    swell, fine, inner = joint + 10 * np.sin(np.pi * share) ** 1.2, np.linspace(0, 1, 33), slice(11, -11)
    moon = outline(crescent, swell, 0, fine)
    hollow = outline(crescent[inner], np.maximum(0.1, swell[inner] - 4.2), 0, fine)
    rungs = [Path.polygon([(radius * math.cos(angle + lean), radius * math.sin(angle + lean))
                           for radius, lean in ((41, -0.024), (59, 0.012), (59, 0.05), (41, 0.014))])
             for angle in np.radians(np.arange(1, 19) * 90 / 19)]
    rays = [(9 * math.cos(angle), 9 * math.sin(angle), math.degrees(angle)) for angle in np.radians((0, 30, 60, 90))]
    petals = [blade(*ray, 25, 10.6, 0, root=2, belly=0.5) for ray in rays]
    slits = [blade(*on(shoot(*ray, 10, 0), 0.3), 12, 1.9, 0, root=0.4) for ray in rays]
    seeds = [dot(31 * math.cos(angle), 31 * math.sin(angle), 2.1) for angle in np.radians((15, 45, 75))]
    # b: the great leaf, its lobes from the lowest to the one in the corner
    lobes = [blade(*on(rib, at, turn), length, width, *bends, root=3) for at, turn, length, width, bends in (
        (0.30, 54, 43, 12, (-1.2, 0.6)), (0.26, -46, 38, 11, (2.0, 0.4)), (0.40, 40, 38.5, 15, (-0.9, 0.8)),
        (0.36, -40, 41, 15, (1.7, -0.3)), (0.50, 28, 32.5, 15, (-0.5, 0.9)), (0.48, -34, 34, 15, (1.5, -0.9)),
        (0.52, 0, 39.5, 16, (0.4, -0.4)))]
    # c: the scroll, between two leaves, and d: the berries
    stems = [stem(bow, joint, 6.4, joint), stem(rib[:145], 3, 6, 3), curl(volute, 3.2, 4.8, 1.8, 3.9),
             curl(tendril, joint, 4, 1.5, 3.3), curl(side, 1.6, 2, 1.3, 3.4)]
    leaves = [blade(*on(bow, 0.10, 100), 50, 7, -0.6, -1.4, -2.4, lean=0.1), blade(*on(volute, 0.30, -20), 28, 7, 1.8, 5.6, lean=0.2),
              blade(*on(tendril, 0.16, 40), 24, 6.4, 1, 5, lean=0.1), blade(*on(tendril, 0.38, -30), 32, 7, 1.4, 5.5, lean=-0.1)]
    whole = paths.union(paths.subtract(moon, paths.subtract(hollow, *rungs)), paths.subtract(paths.union(*petals), *slits),
                        dot(0, 0, 6.5), *seeds, *stems, spray(lobes), *leaves)
    body = Path.rect(0, 0, 100, 100)
    return polished(paths.intersect(whole, body)), [paths.intersect(path, body) for path in (
        stems[0], moon, *stems[1:], *leaves, *lobes, *petals, *seeds)]


# The small stock: each piece 100 high ---------------------------------------------------------------------------------

def etoile():
    return around(blade(50, 50, -90, 49, 17, 0, root=5, belly=0.6), 6)


def losange():
    diamond = Path.polygon([(50, 2), (98, 50), (50, 98), (2, 50)])
    return paths.union(paths.subtract(diamond, paths.offset(diamond, -10)), paths.offset(diamond, -20))


def dent():
    return Path.polygon([(0, 100), (0, 88), (50, 4), (100, 88), (100, 100)])


def perle():
    return paths.union(paths.subtract(dot(50, 50, 30), dot(50, 50, 19)), dot(50, 50, 9))


def fuseau():
    spindle = paths.intersect(dot(50, 5, 67), dot(50, 95, 67))
    return paths.union(paths.subtract(spindle, paths.offset(spindle, -6)), paths.offset(spindle, -12))


def trefle():
    return both(dot(50, 21, 17), dot(27, 47, 16), dot(50, 42, 9), stem(shoot(50, 44, 90, 56, 0), 7, 5, 9),
                blade(50, 92, 195, 38, 11, 1.5, 0.5))


def ramille():
    return paths.union(blade(6, 94, -45, 122, 24, 0, root=3), blade(26, 74, -92, 62, 18, 0.9, 0.4, root=3),
                       blade(26, 74, 2, 62, 18, -0.9, -0.4, root=3), dot(12, 36, 7), dot(64, 88, 7))


def lis():
    return both(blade(50, 68, -90, 68, 27, 0, root=5, belly=0.55), curl(shoot(46, 66, -103, 72, -1.4, -1.2, -3.6, -7), 5, 13, 4, 6),
                Path.rect(25, 68, 25, 7), stem(shoot(48, 72, 120, 30, 1, 2), 7, 8, 2), stem(shoot(50, 74, 90, 25, 0), 10, 8, 2))


def gland():
    nut = blade(38, 48, 90, 50, 32, 0, root=14, belly=0.35, tip=0.6)
    cup = paths.subtract(paths.intersect(dot(38, 46, 23), Path.rect(0, 0, 100, 44)), dot(29, 36, 2.6), dot(38, 31, 2.6), dot(47, 36, 2.6))
    return paths.union(nut, cup, stem(shoot(38, 25, -80, 34, 1, 5), 5, 4, 6), blade(52, 10, 42, 72, 21, 0.4, 1.4, 1, root=3, lean=0.1),
                       blade(42, 14, 205, 40, 15, -1.6, -0.6, root=3))


def crosse():
    scroll = shoot(92, 22, 200, 196, -0.4, -1.6, -1.7, -2.1, -3.3, -6.6)
    return paths.union(curl(scroll, 2, 15, 4, 7), dot(92, 22, 6), blade(*on(scroll, 0.26, 40), 40, 13, 1.5, 1),
                       blade(*on(scroll, 0.46, 34), 38, 12, 1.5, 1), blade(*on(scroll, 0.10, -150), 26, 9, -1, -2))


def palmette():
    rays = [blade(50, 76, -90 - angle, length, width, bend, 2 * bend, root=2, belly=0.76, tip=0.5)
            for angle, length, width, bend in ((0, 74, 17, 0), (24, 68, 14, -0.15), (48, 58, 13, -0.35), (72, 48, 12, -0.6))]
    return both(*rays, dot(50, 78, 7), stem(shoot(50, 88, 182, 42, 0, 1.2), 3, 5, 2), Path.rect(0, 95, 50.5, 5))


def arcade():
    beads = [dot(50 - 43 * math.cos(angle), 56 - 43 * math.sin(angle), 4.2) for angle in np.linspace(0, math.pi, 10)]
    return paths.union(*beads, trefle().transformed((0.56, 0, 0, 0.56, 22, 31)), Path.rect(0, 93, 100, 7))


def vigne():
    """A running vine, one wave of it, twice as wide as it is high."""
    wave = shapes.parametric(lambda x: (x, 50 - 22 * math.sin(math.tau * x / 200)), start=-6, end=206, samples=60).points()
    line = np.array([(x, y, math.atan2(-22 * math.tau / 200 * math.cos(math.tau * x / 200), 1)) for x, y in wave])
    grape = [dot(150 + across, 20 + down, 7.6) for across, down in ((-17, -10), (0, -12), (17, -10), (-9, 4), (9, 4), (0, 18))]
    return paths.intersect(paths.union(
        outline(line, np.full(len(line), 7.0), 0, np.linspace(0, 1, 40)), *grape, stem(shoot(150, 74, -90, 34, 0), 5, 4, 4),
        spray([blade(50, 40, 90 + turn, length, 22, *bends, root=4) for turn, length, bends in (
            (62, 46, (-1, 0.5)), (-62, 46, (1, -0.5)), (30, 56, (-0.6, 0.6)), (-30, 56, (0.6, -0.6)), (0, 58, (0, 0)))], 3),
        curl(shoot(24, 34, 250, 62, 1, 3, 7, 10), 4, 4, 3, 5), curl(shoot(176, 66, 70, 62, 1, 3, 7, 10), 4, 4, 3, 5),
        blade(112, 58, 60, 40, 12, 1.2, 1)), Path.rect(0, 0, 200, 100))


def rose():
    petals = paths.subtract(around(dot(50, 24, 20), 5), around(dot(50, 24, 13.5), 5))
    return paths.union(paths.subtract(petals, dot(50, 50, 20)), around(dot(50, 28, 6), 5), turned(around(blade(50, 26, -90, 25, 9, 0), 5), 36),
                       paths.subtract(dot(50, 50, 15.5), dot(50, 50, 10.5)), dot(50, 50, 5.5))


def grenade():
    """An open fruit under a crown, between two scrolls."""
    shell = shapes.ellipse(radius_x=21, radius_y=25, x=50, y=47)
    seeds = [dot(50 + 13 * math.cos(angle), 48 + 17.5 * math.sin(angle), 1.8) for angle in np.arange(14) * math.tau / 14]
    scroll = shoot(50, 73, 110, 68, 3.2, 2.4, 1.8, 3, 8)
    return paths.union(paths.subtract(shell, paths.offset(shell, -3.6)), shapes.ellipse(radius_x=7.5, radius_y=12, x=50, y=48), *seeds, both(
        blade(50, 24, -90, 23, 8, 0, root=4), blade(48, 24, -115, 24, 7, 1, -2), curl(scroll, 5, 4.4, 2.2, 4.4),
        blade(*on(scroll, 0.44, 50), 52, 11, 0.8, -0.4, -1.2), blade(*on(scroll, 0.30, -62), 17, 7, 1.5), dot(50, 90, 5)))


def tulipe():
    """Three petals and two behind them, on a stem with its leaves."""
    outer, middle = blade(48, 66, 200, 70, 20, 2.6, 0.6, -0.6, root=4, lean=0.1), blade(50, 66, -90, 60, 26, 0, root=5, belly=0.5)
    cup = paths.union(both(outer), Path())
    return paths.union(paths.subtract(cup, paths.offset(middle, 2.4)), paths.subtract(middle, blade(50, 58, -90, 36, 3, 0, root=0.5)), both(
        stem(shoot(50, 62, 90, 38, 0), 4.4, 3.4, 4.4), blade(50, 92, 200, 52, 13, 0.8, 1.2, -0.6, root=3), blade(50, 97, 184, 34, 7, 0.4, 0.6),
        curl(shoot(42, 66, 190, 40, 1.5, 0, 3), 2.4, 2.4, 1.6, 3.6)))


def soleil():
    rays = paths.union(blade(50, 26, -90, 26, 5, 0, root=4, belly=0.3), turned(blade(50, 27, -90, 16, 3, 0, root=3, belly=0.3), 11.25))
    return paths.union(around(rays, 16), paths.subtract(dot(50, 50, 19), dot(50, 50, 15.4)), around(blade(50, 47, -90, 11, 5, 0), 6))


FLOWER, SCRIBED = aurelie()
PUNCHES = {punch.__name__: polished(punch()) for punch in (
    etoile, losange, dent, perle, fuseau, trefle, ramille, lis, gland, crosse, palmette, arcade, vigne, rose, grenade, tulipe, soleil)}
PUNCHES["aurelie"] = FLOWER
WIDE = {"vigne": 2}                                 # every other piece is as wide as its body, and can be turned
CASTS = {name: punch.transformed((1, 0, 0, 1, -50 * WIDE.get(name, 1), -50)) for name, punch in PUNCHES.items()}


# The forme ----------------------------------------------------------------------------------------------------------

class Forme:
    """Pieces standing where they were set, by the punch they were cast from."""

    def __init__(self):
        self.pieces = defaultdict(list)

    def put(self, token: str, x: float, y: float, body: float, begins: float, quarter: int = 0):
        """A piece by its middle. It lies a hair off square, as metal does."""
        name = token.rstrip("|>v<")
        quarter += next((" >v<".index(sign) for sign in ">v<" if sign in token[len(name):]), 0)
        chance = np.random.default_rng(abs(hash((round(x), round(y)))))
        slip, lean = chance.normal(0, 0.12, 2), chance.normal(0, 0.004)
        self.pieces[name].append((x + slip[0], y + slip[1], body / 100, -1 if "|" in token else 1, quarter * math.pi / 2 + lean, begins))

    def print(self, pen: Graphics, now: float, ink: str):
        """All that are set by now. A piece comes a little turned and settles against the last."""
        pen.no_stroke()
        pen.fill(ink)
        for name, pieces in self.pieces.items():
            rows = np.array(pieces)
            rows = rows[rows[:, 5] <= now]
            x, y, scale, side, angle, begins = rows.T
            loose = (1 - np.clip((now - begins) / SETTLES, 0, 1)) ** 3
            pen.instances(CASTS[name], np.stack([x + 5 * loose, y], 1), rotate=angle + 0.5 * loose, scale=np.stack([scale * side, scale], 1))


def set_table(forme: Forme) -> tuple[list, list]:
    """The rows of the stock, spread to the foot of the sheet; answers its numbers and the names of its bodies."""
    numbers, names = [], []
    air = (FOOT - FRAME_TOP - sum(len(rows) * BODIES[name] * POINT for name, rows in TABLE) - 27 * len(TABLE)) / (
        sum(len(rows) for _, rows in TABLE) + 0.45 * (len(TABLE) - 1) - 0.15)
    y, begins = FRAME_TOP, STOCKED
    for name, rows in TABLE:
        body = BODIES[name] * POINT
        names.append((name + ".", y + 16, begins))
        y += 27 + 0.85 * air - 6
        for pattern, room, tail in rows:
            unit, tail = pattern.split(), tail.split()
            wide = lambda tokens: sum(body * WIDE.get(token.rstrip("|>v<"), 1) for token in tokens)
            count = int((MEASURE - wide(tail) + room * body + 0.01) // (wide(unit) + room * body * len(unit)))
            run = unit * count + tail
            step = (MEASURE - wide(run)) / (len(run) - 1)
            x = LEFT
            for place, token in enumerate(run):
                forme.put(token, x + wide([token]) / 2, y + body / 2, body, begins + place * 0.011)
                x += wide([token]) + step
            numbers.append((str(len(numbers) + 1), y + body / 2 + 5.4, begins))
            y += body + air
            begins += 0.26
        y += 0.45 * air - 0.85 * air + 6
    return numbers, names


def set_border(black: Forme, red: Forme) -> dict[str, int]:
    """The band and the saw, set from the top left corner round with their heads outward; answers how many of each."""
    counts = defaultdict(int)
    for size, gap, marks, corner in ((32, 18.7, ("grenade", "tulipe"), "rose"), (POINT * 8, 4, ("dent",), "losange")):
        left, top = FRAME_LEFT - gap - size / 2, FRAME_TOP - gap - size / 2
        across, down = COLUMNS * CELL + 2 * gap + size, ROWS * CELL + 2 * gap + size
        passed = 0
        for quarter, (x, y, over, under, length) in enumerate((
                (left, top, 1, 0, across), (left + across, top, 0, 1, down),
                (left + across, top + down, -1, 0, across), (left, top + down, 0, -1, down))):
            count = round(length / size)
            for place in range(count):
                mark, at = marks[(place - 1) % len(marks)] if place else corner, length * place / count
                counts[mark] += 1
                (red if mark in ("tulipe", "losange") else black).put(mark, x + over * at, y + under * at, size,
                    motion.lerp(*FRAMED, (passed + at) / (2 * (across + down))), quarter)
            passed += length
    return counts


def lie(word: str, column: np.ndarray, row: np.ndarray) -> np.ndarray:
    """How many quarters each flower is turned in a combination. The four letters are the corners that the first four
    flowers turn to the middle of sixteen; the other twelve mirror them, and every sixteen of the frame are alike."""
    over, under = column % 4, row % 4
    letters = np.array(["abcd".index(letter) for letter in word])
    corner = letters[np.minimum(under, 3 - under) * 2 + np.minimum(over, 3 - over)]
    middle = np.where(under < 2, np.where(over < 2, 2, 3), np.where(over < 2, 1, 0))     # clockwise from the top left
    pendant = (column + row) % 2                                                          # whose letters run the other way
    return (middle - (corner ^ pendant)) % 4


class Frame:
    """The flowers of the frame, in the order a hand goes round it from the outer ring in."""

    def __init__(self):
        places = []
        for ring in range(DEEP):
            right, foot = COLUMNS - 1 - ring, ROWS - 1 - ring
            round_ = ([(at, ring) for at in range(ring, right)] + [(right, at) for at in range(ring, foot)]
                      + [(at, foot) for at in range(right, ring, -1)] + [(ring, at) for at in range(foot, ring, -1)])
            places += [(column, row, ring, index / len(round_)) for index, (column, row) in enumerate(round_)]
        self.column, self.row = np.array(places, dtype=float)[:, :2].astype(int).T
        self.ring, self.share = np.array(places, dtype=float)[:, 2:].T
        self.begins = motion.lerp(*FRAMED, (self.ring + self.share) / DEEP)
        self.starts = 0.88 * self.share + 0.012 * self.ring           # its turn in a turning, as a share of it
        self.ways = [lie(word, self.column, self.row) for word in COMBINATIONS]
        self.steps = [(way - self.ways[index - 1] + 1) % 4 - 1 for index, way in enumerate(self.ways)]    # to come to each

    def quarters(self, turning: float) -> np.ndarray:
        """How each flower lies when so many turnings have gone by."""
        before = int(turning)
        done = np.clip((turning % 1 - self.starts) / 0.1, 0, 1)
        return self.ways[before % 9] + self.steps[(before + 1) % 9] * done * done * (3 - 2 * done)

    def print(self, pen: Graphics, now: float, turning: float):
        quarters = self.quarters(turning)
        loose = (1 - np.clip((now - self.begins) / SETTLES, 0, 1)) ** 3
        angle = quarters * math.pi / 2 + 0.5 * loose
        lift = CELL / 100 / (np.abs(np.cos(angle)) + np.abs(np.sin(angle)))    # lifted, it turns inside its own square
        side = 1 - 2 * ((self.column + self.row) % 2)
        place = np.stack([FRAME_LEFT + (self.column + 0.5) * CELL + 5 * loose, FRAME_TOP + (self.row + 0.5) * CELL], 1)
        leads = np.zeros(len(place), bool)
        if turning % 1:
            for ring in range(DEEP):                # the last to be taken up in each ring
                leads[np.flatnonzero((self.ring == ring) & (self.starts <= turning % 1))[-1:]] = True
        pen.no_stroke()
        for ink, chosen in ((INK, ~leads), (RED, leads)):
            chosen = chosen & (self.begins <= now)
            pen.fill(ink)
            pen.instances(CASTS["aurelie"], place[chosen], rotate=angle[chosen], scale=np.stack([lift * side, lift], 1)[chosen])


FRAME = Frame()


# Type ---------------------------------------------------------------------------------------------------------------

@dataclass
class Line:
    """Type set once, by its first baseline, and when its first letter is printed and its last."""

    set_: text.TextLayout
    x: float
    y: float
    begins: float
    lasts: float
    ink: str

    def print(self, pen: Graphics, now: float, ink: str | None = None):
        if now < self.begins:
            return
        pen.fill(ink or self.ink)
        glyphs, top = self.set_.glyphs, self.y - self.set_.lines[0].baseline
        shown = math.ceil(len(glyphs) * (now - self.begins) / self.lasts) if self.lasts else len(glyphs)
        pen.glyphs(self.set_, [self.set_.rest(glyph) for glyph in glyphs[:shown]], self.x, top)


def line(words: str, x: float, y: float, size: float, begins: float, align: str = "center", lasts: float = 0.0,
         ink: str = INK, width: float | None = None, **style) -> Line:
    set_ = text.layout(words, width=width, font_size=size, **{"font_family": FACE, "text_align": align if width else "left", **style})
    spaced = style.get("letter_spacing", 0)          # which stands after the last letter too
    return Line(set_, x - (0 if width else {"left": 0, "center": (set_.width - spaced) / 2, "right": set_.width - spaced}[align]),
                y, begins, lasts, ink)


def sample(index: int) -> tuple[float, float]:
    """Where a combination stands in the right column."""
    return RIGHT + index % 3 * 136, 387 + index // 3 * 151


def quad(index: int) -> tuple[float, float]:
    """Where a body stands in the row of them, and how large it is."""
    bodies = [points * POINT for points in BODIES.values()]
    return RIGHT + sum(bodies[:index]) + index * (MEASURE - sum(bodies)) / (len(bodies) - 1), bodies[index]


def set_type(numbers: list, names: list) -> list[Line]:
    italic, open_ = dict(font_style="italic"), dict(letter_spacing=3)
    lines = [
        line("VIGNETTES.", LEFT + MEASURE / 2, HEAD + 34, 23, 0.6, lasts=0.4, letter_spacing=5, **italic),
        line("COMBINAISONS.", RIGHT + MEASURE / 2, HEAD + 34, 23, 0.6, lasts=0.5, letter_spacing=5, **italic),
        line("1", LEFT - 26, HEAD + 34, 24, 1, "right"), line("3", RIGHT + MEASURE + 22, HEAD + 34, 24, 1.1, "left"),
        line("A", MIDDLE, HEIGHT - 70, 15, 11), line("FILETS.", RIGHT + MEASURE, HEIGHT - 70, 13, 11.1, "right", letter_spacing=2),
        line(f"La Fleur, N° {number('aurelie')}.", RIGHT + 88, 363, 15, 2.9, lasts=0.2), line(f"Le Pendant, N° {number('aurelie|')}.", RIGHT + 296, 363, 15, 4.1, lasts=0.2),
        line("Sous chacune, les lettres que les quatre premières pièces tournent vers ſon milieu ; puis les quarts "
             "de tour faits dans tout le Cadre pour y venir.", RIGHT, 846, 13.6, 8, "justify", 0.8, width=MEASURE,
             line_height=1.2, font_feature_settings='"dlig" 0', **italic),
        line("Pièces du Cadre.", RIGHT + MEASURE / 2, 1012, 20, 9, lasts=0.2),
        # the title page
        line("ÉPREUVE", MIDDLE, PAGE_TOP + 62, 30, 8.4, lasts=0.3, letter_spacing=10),
        line("D’UNE SEULE", MIDDLE, PAGE_TOP + 85, 11.5, 8.7, lasts=0.2, **open_),
        line("FLEUR DE FONTE,", MIDDLE, PAGE_TOP + 114, 22.5, 8.8, lasts=0.3, **open_),
        line("NOMMÉE", MIDDLE, PAGE_TOP + 136, 11.5, 9.1, lasts=0.2, **open_),
        line("AURÉLIE,", MIDDLE + 3, PAGE_TOP + 199, 58, 11, ink=RED, font_family=TITLE, letter_spacing=3),
        line("gravée en deux Poinçons,", MIDDLE, PAGE_TOP + 232, 20, 9.2, lasts=0.3, **italic),
        line("la Fleur & ſon Pendant.", MIDDLE, PAGE_TOP + 258, 20, 9.4, lasts=0.3),
        line(text.hyphenate(
            "Chaque pièce porte au milieu de ſes quatre faces le bout d’une tige : de quelque côté qu’on la tourne, les tiges "
            "ſe rejoignent. De deux cent vingt-quatre on a compoſé ce Cadre ; & ſans en changer aucune, mais en les "
            "tournant où elles ſont, on en tire neuf.", "fr"), MIDDLE - 156, PAGE_TOP + 350, 15.5,
            9.6, "justify", 1.0, width=312, line_height=1.27, font_feature_settings='"dlig" 0', spans=[(0, 1, dict(initial_letter=2))]),
        line("Tournez-la, Lecteur : Fleur de fonte ne ſe fane point.", MIDDLE, PAGE_TOP + 474, 14.4, 10.4, lasts=0.3, **italic),
        line("À LYON,", MIDDLE, PAGE_TOP + 509, 15, 10.7, lasts=0.1, **open_),
        line("Chez le Fondeur, rue Mercière, à la Fleur retournée.", MIDDLE, PAGE_TOP + 527, 12.6, 10.7, lasts=0.2),
        line("M. M. XXVI.", MIDDLE, PAGE_TOP + 545, 12.5, 10.9, lasts=0.1, letter_spacing=2),
    ]
    lines += [line(words, LEFT + MEASURE / 2, y, 20, begins, lasts=0.2) for words, y, begins in names]
    lines += [line(words, LEFT - 26, y, 17, begins, "right") for words, y, begins in numbers]
    for letters, x, begins in (("abcd", RIGHT, 3.1), ("badc", RIGHT + 208, 4.2)):
        for letter, (over, under) in zip(letters, ((-9, 12), (185, 12), (185, 174), (-9, 174))):
            lines.append(line(letter, x + over, FRAME_TOP + under, 16, begins, ink=RED, **italic))
    for index, word in enumerate(COMBINATIONS):
        x, y = sample(index)
        lines += [line(" ".join(word), x + 52, y + 129, 15, 5.8 + index * 0.24, "center", **italic),
                  line(f"{np.abs(FRAME.steps[index]).sum()} q.", x + 112, y + 129, 12.5, 6 + index * 0.24, "right")]
    lines += [line(str(points), quad(index)[0] + quad(index)[1] / 2, 956, 11.5, 8 + index * 0.05) for index, points in enumerate(BODIES.values())]
    lines.append(line("Grandeur des Corps, en Points.", RIGHT + MEASURE / 2, 975, 13.6, 8.6, lasts=0.2, **italic))
    return lines


# The sketch ---------------------------------------------------------------------------------------------------------

def draw_rule(pen: Graphics, x: float, y: float, length: float, weight: float, drawn: float = 1, down: bool = False, joint: float = 1):
    """A rule by its upper left corner, laid from there; a long one is pieced from two lengths of metal, and shows it."""
    for start, end in ((0, joint * length - 0.6), (joint * length, length)):
        end = min(end, drawn * length)
        if end > start:
            pen.rect(*((x, y + start, weight, end - start) if down else (x + start, y, end - start, weight)))


def draw_rules(pen: Graphics, now: float):
    pen.no_stroke()
    pen.fill(INK)
    laid = lambda begins, lasts=0.7: motion.tween(now, 0, 1, lasts, delay=begins, easing="quad-in-out")
    for x in (LEFT, RIGHT):
        for y, weight, begins in ((HEAD, 4, 0.1), (HEAD + 7, 1, 0.1), (HEAD + 48, 1, 0.3)):
            draw_rule(pen, x, y, MEASURE, weight, laid(begins))
    draw_rule(pen, LEFT - 15, FRAME_TOP, FOOT - FRAME_TOP, 1, laid(0.5, 1.2), down=True, joint=0.62)
    boxes = [(FRAME_LEFT - 64, HEAD, 4, 0.2), (FRAME_LEFT - 57, HEAD + 7, 1, 0.4), (FRAME_LEFT + 201, PAGE_TOP + 9, 1, 8.2), (FRAME_LEFT + 205, PAGE_TOP + 13, 2.4, 8.2)]
    for index, (x, y, weight, begins) in enumerate(boxes):
        across, down, joint = WIDTH - 2 * x, HEAD + FOOT - 2 * y, 0.38 + 0.21 * (index % 2) if index < 2 else 1
        draw_rule(pen, x, y, across, weight, laid(begins), joint=joint)
        draw_rule(pen, WIDTH - x - weight, y, down, weight, laid(begins + 0.3), down=True, joint=1 - 0.7 * joint if joint < 1 else 1)
        draw_rule(pen, x, y + down - weight, across, weight, laid(begins + 0.6), joint=1.1 - joint if joint < 1 else 1)
        draw_rule(pen, x, y, down, weight, laid(begins + 0.3), down=True, joint=joint)
    draw_rule(pen, MIDDLE - 40, PAGE_TOP + 488, 80, 1, laid(10.6, 0.3))
    for y, begins in ((PAGE_TOP + 9, 4.3), (886, 8), (986, 8.8)):
        draw_rule(pen, RIGHT, y, MEASURE, 1, laid(begins, 0.5))
    for index in range(len(BODIES)):
        if now > 8 + index * 0.05:
            x, body = quad(index)
            pen.rect(x, 943 - body, body, body)


def cut_flower(pen: Graphics, now: float):
    """The flower at four times its size: the point runs along each stem and then into each leaf, and what it has gone
    round is left standing when the ground is cut away. The pendant is struck off it, so it is the flower turned over."""
    size = 176 / 100
    with pen.state():
        pen.translate(RIGHT, FRAME_TOP)
        pen.scale(size)
        cut = motion.tween(now, 0, 1, 0.6, delay=ENGRAVED + 2.1)
        pen.stroke_width(0.4)
        for index, part in enumerate(SCRIBED if cut < 1 else []):
            scribed = motion.tween(now, 0, 1, 0.42, delay=ENGRAVED + 0.072 * index, easing="quad-in-out")
            pen.no_fill()
            pen.stroke(INK)
            if scribed:
                pen.stroke_dasharray([part.length() * scribed + 0.01, 1e4])
                pen.path(part)
        pen.stroke_dasharray(None)
        pen.no_stroke()
        pen.fill(INK)
        if cut:
            with pen.layer(clip=Path.polygon([(0, 0), (210 * cut, 0), (0, 210 * cut)])):
                pen.path(FLOWER)
        folded = motion.tween(now, 0, 1, 0.8, delay=FOLDED, easing="cubic-in-out")
        if folded:
            pen.translate(50 + 208 / size * folded, 50)
            pen.scale(math.cos(math.pi * folded), 1)
            pen.translate(-50, -50)
            pen.path(FLOWER)


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=STILL + 0.5, duration=STILL + (REST + TURNING) * len(COMBINATIONS),
        tags=("Typography/Ornament", "Patterns/Tiling", "Studies/Print"))
def flourish():
    clock = use_time()
    time = computed(lambda: min(clock(), STILL))    # nothing but the frame is drawn again once the sheet is printed

    def turned_at() -> float:
        """How many turnings have gone by: a whole number while the frame rests."""
        after = max(0.0, clock() - STILL)
        return after // (REST + TURNING) + max(0.0, after % (REST + TURNING) - REST) / TURNING

    turning = computed(turned_at)

    black, red = Forme(), Forme()
    lines = set_type(*set_table(black))
    counts = set_border(black, red)
    for index, word in enumerate(COMBINATIONS):
        left, top = sample(index)
        column, row = np.arange(16) % 4, np.arange(16) // 4
        for place, quarter in enumerate(lie(word, column, row)):
            black.put("aurelie|" if (column[place] + row[place]) % 2 else "aurelie", left + 28 * column[place] + 14, top + 28 * row[place] + 14,
                      28, 5.6 + index * 0.24 + place * 0.012, int(quarter))
    for place, mark in ((-1, "crosse"), (0, "soleil"), (1, "crosse|")):
        black.put(mark, MIDDLE + 36 * place, PAGE_TOP + 294, 32, 9.5 + 0.05 * place)

    flowers = len(FRAME.ring)
    bill = [("Fleurs & Pendans, droits", None), ("tournés d’un quart", None), ("de deux quarts", None), ("de trois quarts", None),
            *((f"{words}, N° {number(mark)}", counts[mark]) for words, mark in (
                ("Grenades", "grenade"), ("Tulipes", "tulipe"), ("Dents de ſcie", "dent"), ("Roſes", "rose"), ("Lozanges", "losange"))),
            ("En tout", flowers + sum(counts.values()))]
    for index, (words, count) in enumerate(bill):
        y, begins = FOOT - 18 * (len(bill) - 1 - index), 9.1 + index * 0.12
        inset = 14 if 0 < index < 4 else 0
        name = line(words, RIGHT + inset, y, 15, begins, "left", 0.1)
        dots = int((MEASURE - inset - name.set_.width - 44) / 8)
        lines += [name, line("." * dots, RIGHT + MEASURE - 36, y, 14, begins + 0.1, "right", 0.1, letter_spacing=8 - 3.5)]
        if count is not None:
            lines.append(line(str(count), RIGHT + MEASURE, y, 15, begins + 0.1, "right"))
    numerals = [line(str(index + 1), sample(index)[0], sample(index)[1] + 129, 16, 5.8 + index * 0.24, "left") for index in range(9)]

    def print_sheet(pen: Graphics):
        now = time()
        draw_rules(pen, now)
        cut_flower(pen, now)
        black.print(pen, now, INK)
        red.print(pen, now, RED)
        for each in lines:
            each.print(pen, now)

    def print_frame(pen: Graphics):
        FRAME.print(pen, time(), turning())

    def print_figures(pen: Graphics):
        """What changes with the frame: the number it is set in, in red beside a star, and how its flowers lie."""
        now = time()
        current = round(turning()) % 9 if now > FRAMED[1] else None
        for index, numeral in enumerate(numerals):
            numeral.print(pen, now, RED if index == current else INK)
        if current is not None:
            x, y = sample(current)
            star = Forme()
            star.put("etoile", x + 17, y + 124, 11, 0)
            star.print(pen, now, RED)
        lying = np.bincount(np.round(FRAME.quarters(turning())).astype(int) % 4, minlength=4)
        for index, count in enumerate(lying):
            line(str(count), RIGHT + MEASURE, FOOT - 18 * (len(bill) - 1 - index), 15, 9.2 + index * 0.12, "right").print(pen, now)

    return box(*(canvas(drawing, position="absolute", inset=0) for drawing in (print_sheet, print_frame, print_figures)), background=PAPER)
