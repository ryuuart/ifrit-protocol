"""An opening of a book of hours of Paris, about 1410: the calendar of December, and a lesson in a border of ivy.

What it is made of, and where its marks come from. The skin is a calf's: both
pages show the flesh side, for like is folded to like, with the nap the knife
left and a vein or two where blood stayed; it is held at the fold and has
cockled across from there. An awl pricked the outer margins, lines were ruled
from prick to prick, and the writing hangs between them. The ink is iron and
gall, which goes on pale and turns brown where the quill had little to give.
Gold is leaf on a cushion of gesso under red earth, rubbed with a tooth until
it is a mirror; so it has no colour of its own but shows the room, dark, with
one window in it, and earth where the leaf broke at an edge. A colour is one
ground stone laid flat, glazed deeper with itself, and closed with hairs of
lead white. The pen that goes round the gold is cut fine and held aslant, so
its line is thin one way and thick the other.

It is made here in that order, one hand at each part of the work: ruled,
written, planned in lead, then gesso, earth, leaf, burnish, the pen, colour,
glaze, white. The vine is grown: a stem waves down each margin with a coil at
every bend, leaves go forwards from it on stalks of their own, and then the
hand looks for what is bare and brings a leaf to it. At the foot of the
calendar is one spray in its eight states, as a book of models has it, and
under that what is owed for, counted. When all is done the book tilts slowly
under its window and the light goes over the gold; a pointer tilts it by hand.

December has the feasts, the golden numbers and the letters of a Paris
calendar of that time; the lesson is Ecclesiasticus 24, where wisdom speaks
as a vine.

EDIT THESE FIRST
  LESSON, FEASTS: what is written.
  SEED: another vine.
  WORK: how long each part of the making takes.
  INKS, BLUE, ROSE, RED, GREEN: the pots.
  LIGHT, in `room`: the window that the gold shows, and the wall round it.
"""

import math
from contextlib import contextmanager
from functools import cache

import numpy as np

from sigil import Frame, Graphics, Path, paths, sketch, use_frame, use_time
from sigil.compositor import shader, stack
from sigil.elements import box, canvas
from sigil.signals import signal

LEAF_WIDTH, HEIGHT, DESK = 920, 1290, 44
FOLD, WIDTH = LEAF_WIDTH, 2 * LEAF_WIDTH
SEED = 11

SKIN, RULING, LEAD = "#efe7d6", "#cf8f80", "#8d8a88"
INKS = ["#22180f", "#2a1d13", "#332417", "#3e2c1b", "#4b3521", "#5a4128", "#6a4e31"]
LINE = "#1f1712"
BLUE, ROSE, RED, GREEN = "#1f45a0", "#b0596b", "#d23c22", "#4f7f52"
SHADES = {BLUE: "#122a6c", ROSE: "#7c2f45", RED: "#97220f", GREEN: "#2c5434"}
TINTS = {BLUE: "#8fb0e4", ROSE: "#ecc6c2", RED: "#f5b29a", GREEN: "#a9c79a"}
RUBRIC, AZURE, WHITE = "#c0392a", "#2546a0", "#fdf9f0"

# The page: seventeen lines of ruling, the outer margin twice the inner one and the foot the deepest.
LINES, PITCH, HEAD, MEASURE = 17, 47.5, 168, 440
FOOT = HEAD + LINES * PITCH
RECTO, VERSO = 1068, 332                # where the writing begins on each page
NIB, SMALL_NIB = 6.4, 3.25

#: The order of the work, and when each part of it begins and ends.
WORK = {"rule": (0.2, 3), "write": (2.6, 11), "plan": (10.4, 12.6), "ground": (12, 15.2), "leaf": (14.6, 17.6), "burnish": (16.8, 20.4),
        "pen": (19.6, 28.6), "colour": (27.4, 33), "shade": (32, 34.6), "white": (34, 37.4)}
STILL = 39


LESSON = [
    ("red", 0, "^lectio libri sapiencie."),
    ("Q", 5, "uasi cedrus", "exaltata sum", "in libano et", "quasi cipres", "sus in monte"),
    ("", 0, "syon.|"),
    ("q", 1, "uasi palma exaltata sum", "in cades. et quasi plantacio", "rose in iericho.|"),
    ("e", 1, "go quasi terebintus exten", "di ramos meos. et rami mei", "honoris et gracie.|"),
    ("e", 1, "go quasi uitis fructificaui", "suauitatem odoris. et flores", "mei fructus honoris et hone", "statis.|"),
]
#: The golden numbers of December, and the feast of each of its days; one that begins with a star is written in gold.
NUMBERS = "xiij ij . x . xviij vij . xv iiij . xij i . ix . xvij vj . xiiij iij . xj xix . viij . xvj v . xiij".split()
FEASTS = """*^saint eloy;^saint flami;^saint claudrien;^saint ambroise;^sainte barbe;*^saint nicholas;^sainte farre;*^nostre dame;
^saint cyprien;^sainte eulalie;^saint fuscien;^saint ualeri;^sainte luce;^saint nicaise;^saint maxime;^sainte sapience;^saint ladre;
^saint gracien;^saint auit;^sainte emille;*^saint thomas apostre;^saint uictor;^saint bertin;^vigile;*^le iour de noel;
*^saint estienne;*^saint iehan;*^les innocens;^saint thomas;^saint soupplice;^saint siluestre""".replace("\n", "").split(";")


X = 4.3                      # x-height, in widths of the nib
A = 6.0                      # the centre of the nib at the head of an ascender
T, B, D = X - .32, .32, -1.7
EDGE = math.cos(math.radians(40)) / 2, math.sin(math.radians(40)) / 2

def minim(x, top=T): return [(x - .44, top), (x, top - .55), (x, B + .5), (x + .42, B)]
LEFT = [(1.5, T), (.8, T - .62), (.8, B + .58), (1.45, B)]
HANDS = {
 'a': (2.8, [(.72, T - .5), (1.12, T), (2.05, T - .72), (2.05, B + .5), (2.47, B)], [(2.0, T - 1.45), (.8, T - 2.25), (.8, B + .55), (1.3, B), (1.95, B + .55)]),
 'b': (3.0, [(.42, A), (.8, A - .5), (.8, B + .5), (1.45, B)], [(.95, T - .7), (1.65, T), (2.35, T - .65), (2.35, B + .6), (1.5, B)]),
 'c': (2.25, LEFT + [(2.05, B + .5)], [(1.4, T), (1.98, T - .5)]),
 'd': (2.95, LEFT, [(.75, A - .3), (1.35, T + .75), (2.3, T - .65), (2.3, B + .6), (1.45, B)]),
 'e': (2.4, LEFT + [(2.1, B + .55)], [(1.35, T), (2.08, T - .62), (.95, T - 1.6)]),
 'f': (1.75, [(1.15, A - .02), (.8, A - .4), (.8, B + .15)], [(1.1, A), (1.75, A - .5)], [(.3, T), (1.75, T)]),
 'g': (2.95, [(1.5, T), (.8, T - .62), (.8, B + 1.3), (1.4, B + .75), (2.1, B + 1.35)], [(1.35, T), (2.2, T - .6), (2.2, -.55), (1.35, -1.3)], [(.35, -.7), (1.35, -1.3)], [(2.0, T - .12), (2.85, T - .12)]),
 'h': (3.0, [(.42, A), (.8, A - .5), (.8, B + .5), (1.2, B)], [(.95, T - .7), (1.85, T), (2.38, T - .6), (2.38, B + .4), (1.6, -.95)]),
 'i': (1.62, minim(.8)),
 'j': (1.62, [(.36, T), (.8, T - .55), (.8, B), (.05, -1.0)]),
 'k': (2.75, [(.42, A), (.8, A - .5), (.8, B + .5), (1.2, B)], [(.95, T - .75), (1.55, T), (2.0, T - .5), (.95, T - 1.65)], [(1.15, T - 1.65), (2.2, B)]),
 'l': (1.62, [(.36, A), (.8, A - .55), (.8, B + .5), (1.22, B)]),
 'm': (4.86, minim(.8), [(.95, T - .72), (1.95, T)] + minim(2.42)[1:], [(2.57, T - .72), (3.57, T)] + minim(4.04)[1:]),
 'n': (3.24, minim(.8), [(.95, T - .72), (1.95, T)] + minim(2.42)[1:]),
 'o': (2.95, LEFT, [(1.35, T), (2.25, T - .65), (2.25, B + .6), (1.45, B)]),
 'p': (3.0, [(.36, T), (.8, T - .55), (.8, D)], [(.95, T - .7), (1.65, T), (2.35, T - .65), (2.35, B + .6), (1.5, B)], [(.42, B + .5), (1.5, B)]),
 'q': (3.0, LEFT + [(2.1, B + .55)], [(1.35, T), (2.2, T - .6), (2.2, D)]),
 'r': (2.2, minim(.8), [(.95, T - .72), (1.66, T), (2.06, T - .45)]),
 'R': (2.05, [(.3, T - .4), (.68, T), (1.4, T - .6), (1.32, T - 1.4), (.45, B + .75), (.62, B + .52), (1.62, B)]),
 's': (2.55, [(1.35, T), (.8, T - .5), (.8, T - 1.2), (2.0, B + 1.45), (2.0, B + .75), (1.3, B)], [(1.3, T), (2.05, T - .6)], [(.42, B + .62), (1.3, B)]),
 'S': (1.72, [(1.15, A - .02), (.8, A - .4), (.8, B + .15)], [(1.1, A), (1.75, A - .5)]),
 't': (2.0, [(.95, T + .75), (.8, T + .5), (.8, B + .55), (1.32, B), (1.85, B + .45)], [(.35, T - .04), (1.75, T - .04)]),
 'u': (3.24, minim(.8) + [(2.2, B + .72)], minim(2.42)),
 'v': (3.0, [(.45, T + .65), (.85, T), (.8, B + .6), (1.5, B)], [(1.3, T), (2.25, T - .65), (2.25, B + .65), (1.5, B)]),
 'x': (2.35, [(.52, T), (.95, T - .55), (.95, B + .5), (1.4, B)], [(1.1, T - .72), (1.7, T), (2.05, T - .45)], [(.9, B + .5), (.1, -.35)], [(.45, 2.15), (1.5, 2.15)]),
 'y': (3.1, minim(.8) + [(2.2, B + .72)], [(1.98, T), (2.42, T - .55), (2.42, B + .3), (1.5, -.95)]),
 'z': (2.5, [(.55, T - .1), (2.0, T - .1), (.55, B + .3), (1.0, B + .12), (2.1, B + .12)]),
 '.': (1.5, [(.55, 1.05), (.98, .55)]),
 ':': (1.5, [(.55, 1.05), (.98, .55)], [(.55, 3.4), (.98, 2.9)]),
 '-': (1.2, [(.3, 1.6), (1.1, 2.3)]),
 ' ': (1.35,),
 # letters that head a line, taller and with a hairline down the counter
 '1S': (3.35, [(1.7, A - .1), (.85, A - .85), (.85, A - 1.7), (2.6, B + 1.9), (2.6, B + .85), (1.6, B)], [(1.6, A - .1), (2.75, A - 1.0)], [(.4, B + .8), (1.6, B)]),
 '1N': (3.5, [(.35, A - .6), (.95, A - 1.2), (.95, B + .5), (1.4, B)], [(1.1, T - .1), (2.05, T + .95), (2.85, T), (2.85, B + .7), (1.95, -.6)]),
 '1L': (3.0, [(.45, A), (.95, A - .6), (.95, B + .6)], [(.45, B + .45), (1.35, B), (2.6, B + .35)], [(2.0, A - .7), (2.0, B + 1.5)]),
 '1V': (3.4, [(.35, A - .3), (.95, A - 1.0), (.95, B + .75), (1.75, B)], [(1.3, T + .75), (2.65, T - .3), (2.65, B + .8), (1.75, B)]),
 '1D': (3.6, [(1.8, T + .4), (.9, T - .5), (.9, B + .7), (1.7, B)], [(.8, A + .1), (1.6, T + 1.2), (2.75, T - .4), (2.75, B + .8), (1.7, B)]),
 '1E': (3.0, [(1.9, A - .7), (.9, A - 1.7), (.9, B + .7), (1.7, B), (2.6, B + .7)], [(1.8, A - .7), (2.7, A - 1.4)], [(1.1, 2.6), (2.3, 2.6)]),
}
ROUND = {'o', 'b', 'p', 'd'}

def rounded(points, radius=.3, steps=3):
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        la, lc = math.dist(a, b), math.dist(b, c)
        r = min(radius, la * .45, lc * .45)
        p = (b[0] + (a[0] - b[0]) * r / la, b[1] + (a[1] - b[1]) * r / la)
        q = (b[0] + (c[0] - b[0]) * r / lc, b[1] + (c[1] - b[1]) * r / lc)
        for i in range(steps + 1):
            t = i / steps
            out.append(tuple((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * b[k] + t * t * q[k] for k in (0, 1)))
    out.append(points[-1])
    return out

def quill(points):
    """The places a nib held at forty degrees covers as it is drawn along: one four-sided patch a step."""
    quads = []
    dx, dy = EDGE
    points = rounded(points)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        quad = [(ax - dx, ay - dy), (ax + dx, ay + dy), (bx + dx, by + dy), (bx - dx, by - dy)]
        area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(quad, quad[1:] + quad[:1]))
        quads.append(quad if area > 0 else quad[::-1])
    return quads

def spell(words):
    """A line's letters by the names of their forms: the long s but at a word's end, the round r after a bow, a capital after `^`."""
    out, i = [], 0
    while i < len(words):
        c = words[i]
        if c == '^': i += 1; c = '1' + words[i].upper()
        elif c == 's' and i + 1 < len(words) and words[i + 1].isalpha(): c = 'S'
        elif c == 'r' and i and words[i - 1] in ROUND: c = 'R'
        out.append(c); i += 1
    return out

def advance(words, space=1.35):
    return sum(space if c == ' ' else HANDS[c][0] for c in spell(words))

def write(words, x, y, nib, space=1.35):
    """The pen strokes of a line whose foot is at `(x, y)`, each a list of four-sided patches, in the order they are made."""
    strokes = []
    for index, name in enumerate(spell(words)):
        width, *lines = HANDS[name]
        lift = .05 * math.sin(index * 2.3 + y)
        for line in lines:
            strokes.append([[(x + px * nib, y - (py + lift) * nib) for px, py in quad] for quad in quill(line)])
        if name == 'i' and 'inmu' .count((spell(words) + ['', ''])[index + 1][:1] or '-'):
            strokes.append([[(x + px * nib, y - py * nib) for px, py in quad] for quad in quill([(.75, T + .75), (1.35, T + 1.3)])])
        x += (space if name == ' ' else width) * nib
    return strokes


def hour(part: str, share):
    """The moment that share of a part of the work is done."""
    begun, ended = WORK[part]
    return begun + (ended - begun) * np.asarray(share, float)


# ---- lines and the pen ----------------------------------------------------------------------------------------------

def bend(*points, step: float = 3.0) -> np.ndarray:
    """A Bezier curve of two to four control points, as places about `step` apart."""
    control = np.array(points, float)
    last = len(control) - 1
    count = max(3, int(np.hypot(*np.diff(control, axis=0).T).sum() / step))
    t = np.linspace(0, 1, count + 1)[:, None]
    return sum(math.comb(last, k) * (1 - t) ** (last - k) * t ** k * control[k] for k in range(last + 1))


def headings(points: np.ndarray, closed: bool = False) -> np.ndarray:
    """The way a line goes at each of its places, one unit long."""
    ahead = np.roll(points, -1, 0) - np.roll(points, 1, 0) if closed else np.gradient(points, axis=0)
    return ahead / np.maximum(np.hypot(*ahead.T), 1e-9)[:, None]


def wound(polygons: np.ndarray) -> np.ndarray:
    """The same polygons, all going round the same way, so that where two overlap neither makes a hole in the other."""
    x, y = polygons[..., 0], polygons[..., 1]
    area = (x * np.roll(y, -1, -1) - np.roll(x, -1, -1) * y).sum(-1)
    return np.where((area < 0)[:, None, None], polygons[:, ::-1], polygons)


def ribbon(points, width) -> np.ndarray:
    """A line as four-sided patches, one a step, `width` across: a number, or a run of them along the line."""
    points = np.asarray(points, float)
    width = np.interp(np.linspace(0, 1, len(points)), np.linspace(0, 1, np.size(width)), np.ravel(width))[:, None]
    ahead = headings(points)
    across = np.stack([-ahead[:, 1], ahead[:, 0]], 1)
    left, right = points + across * width / 2, points - across * width / 2
    return wound(np.stack([left[:-1], left[1:], right[1:], right[:-1]], 1))


def inked(points, width, chance: np.random.Generator) -> np.ndarray:
    """A line as a cut quill draws it on the nap of the skin: broad across the slope of its edge, fine along it, and never quite even."""
    points = np.asarray(points, float)
    width = np.interp(np.linspace(0, 1, len(points)), np.linspace(0, 1, np.size(width)), np.ravel(width))
    ahead = headings(points)
    slope = abs(ahead[:, 0] * math.sin(NIB_SLOPE) + ahead[:, 1] * math.cos(NIB_SLOPE))
    uneven = np.interp(np.arange(len(points)), np.arange(0, len(points) + 4, 4), chance.uniform(.72, 1.22, len(np.arange(0, len(points) + 4, 4))))
    return ribbon(points, width * (.72 + .5 * slope) * uneven)


NIB_SLOPE = math.radians(40)


def contour(points: np.ndarray, width: float, out: float = .3) -> np.ndarray:
    """The pen's line round a shape, most of it outside: hair-thin where the edge of the nib goes along, thicker across it."""
    points = wound(np.asarray(points, float)[None])[0]
    ahead = headings(points, True)
    across = np.stack([ahead[:, 1], -ahead[:, 0]], 1)
    slope = abs(ahead[:, 0] * math.sin(NIB_SLOPE) + ahead[:, 1] * math.cos(NIB_SLOPE))
    broad = (width * (.55 + .8 * slope))[:, None]
    outer, inner = points + across * broad * (.5 + out), points - across * broad * (.5 - out)
    return wound(np.stack([outer, np.roll(outer, -1, 0), np.roll(inner, -1, 0), inner], 1))


def outline(points: np.ndarray, width) -> Path:
    """A line of that width as one shape."""
    points = np.asarray(points, float)
    width = np.interp(np.linspace(0, 1, len(points)), np.linspace(0, 1, np.size(width)), np.ravel(width))[:, None]
    ahead = headings(points)
    across = np.stack([-ahead[:, 1], ahead[:, 0]], 1) * width / 2
    return Path.polygon(np.concatenate([points + across, (points - across)[::-1]]))


def turned(points, x: float, y: float, angle: float = 0, size: float = 1) -> np.ndarray:
    """Places drawn about the origin, brought to where they belong."""
    c, s = math.cos(angle) * size, math.sin(angle) * size
    return np.asarray(points, float) @ np.array([[c, s], [-s, c]]) + (x, y)


def sent(shape: Path, x: float, y: float, size: float = 1) -> Path:
    return shape.transformed((size, 0, 0, size, x, y))


class Sheet:
    """A drawing that marks are only added to, in the order they are made, so that what is done is never drawn again.

    A colour is what the shader reads: of the page and of what lies over it the colour itself; of the gold how a piece
    leans, across and down, and how far the work on it has come.
    """

    def __init__(self):
        self.pen = Graphics(WIDTH + 2 * DESK, HEIGHT + 2 * DESK)
        self.pen.translate(DESK, DESK)
        self.pen.no_stroke()
        self.marks: list[tuple] = []
        self.done = 0

    def lay(self, shape, colour, time: float, line: float = 0):
        """A path, or polygons in an array of shape `(n, corners, 2)`; of a path with a `line` that wide, its edge."""
        if not isinstance(shape, Path):
            shape = wound(np.asarray(shape, float) if np.ndim(shape) == 3 else np.asarray(shape, float)[None])
        self.marks.append((float(time), colour, (shape, line) if line else shape))

    def run(self, patches: np.ndarray, colour, times: np.ndarray, piece: int = 8):
        """Patches that are laid one after another, a few at a time, each few over the end of the last unless the colour is thin."""
        joined = colour not in (RULING, LEAD)
        for start in range(0, len(patches), piece):
            self.marks.append((float(times[start]), colour, patches[max(start - joined, 0):start + piece]))

    def draw(self, time: float):
        """Adds what has been done since it was last drawn."""
        if not self.done:
            self.marks.sort(key=lambda mark: mark[0])
        elif self.marks[self.done - 1][0] > time:       # begun again
            self.pen.clear()
            self.pen.translate(DESK, DESK)
            self.done = 0
        held, colour = [], None
        while self.done < len(self.marks) and self.marks[self.done][0] <= time:
            _, paint, shape = self.marks[self.done]
            self.done += 1
            if held and (paint != colour or not isinstance(shape, np.ndarray)):
                self.flush(held, colour)
                held = []
            colour = paint
            if isinstance(shape, tuple):
                with self.pen.state():
                    self.pen.no_fill()
                    self.pen.stroke(paint)
                    self.pen.stroke_width(shape[1])
                    self.pen.stroke_linejoin("round")
                    self.pen.path(shape[0])
            elif isinstance(shape, Path):
                self.pen.fill(paint)
                self.pen.path(shape)
            else:
                held += list(shape)
        if held:
            self.flush(held, colour)

    def flush(self, polygons, colour):
        self.pen.fill(colour)
        self.pen.path(Path.polygons(polygons))


# How far the work on a piece of gold has come, as the third number of its colour.
ASSISE, BOLE, MAT, SHELL, BRUNI = .1, .3, .5, .7, 1.0


class Bench:
    """The two pages as four drawings: what lies on the skin, the gold, what is drawn and painted over it, and the glazes on that."""

    def __init__(self):
        self.page, self.gold, self.over, self.glaze = Sheet(), Sheet(), Sheet(), Sheet()
        self.chance = np.random.default_rng(SEED)
        self.count = {"gold": 0, "colour": 0, "letters": 0, "flowers": 0, "champies": 0}
        self.now = 0.0, 1.0
        self.hand: dict[str, list] = {part: [] for part in WORK}       # where each tool is, and when

    @contextmanager
    def turn(self, first: float, last: float):
        """What is made within this takes its turn between these two shares of each part of the work, so that one hand can do it all."""
        before, self.now = self.now, (first, last)
        yield
        self.now = before

    def hour(self, part: str, share):
        first, last = self.now
        return hour(part, first + (last - first) * np.asarray(share, float))

    def at(self, part: str, share: float, x: float, y: float) -> float:
        time = float(self.hour(part, share))
        self.hand[part].append((time, x, y))
        return time

    def gild(self, shape, x: float, y: float, share: float, stages: int = 4, lean: float = .5, under: float = .8):
        """A piece of gold: gesso, a red earth over it that comes a hair past its edge, leaf, and the leaf burnished."""
        across, down = np.clip(self.chance.normal(.5, .1 * lean, 2), .05, .95)
        slip = self.chance.normal(0, under * .5, 2)
        moved = shape.transformed((1, 0, 0, 1, *slip)) if isinstance(shape, Path) else np.asarray(shape) + slip
        for stage, part, late, piece in ((ASSISE, "ground", 0, moved), (BOLE, "ground", .25, moved), (MAT, "leaf", 0, shape), (BRUNI, "burnish", 0, shape))[:stages]:
            self.gold.lay(piece, (across, down, stage), self.at(part, share, x, y) + late)

    def ink(self, points, width, share: float):
        self.over.lay(inked(points, width, self.chance), LINE, self.hour("pen", share))

    def trace(self, points, width, share: float):
        """A line of lead white."""
        points = np.asarray(points, float)
        self.over.lay(ribbon(points, width), WHITE, self.at("white", share, *points[-1]))

    def dot(self, x: float, y: float, radius: float, share: float):
        self.over.lay(Path.circle(x, y, radius), WHITE, self.at("white", share, x, y))

    def paint(self, shape, colour: str, share: float, x: float, y: float, part: str = "colour"):
        (self.glaze if part == "shade" else self.over).lay(shape, colour, self.at(part, share, x, y))


# ---- the leaves -----------------------------------------------------------------------------------------------------

def lobed(chance: np.random.Generator, kind: str) -> tuple[np.ndarray, list, np.ndarray]:
    """A leaf one unit long, its stalk at the origin and its tip along x: its outline, its points and which way each looks, its middle.

    Every leaf is drawn afresh: three lobes about a middle, of a length, a breadth and a lean of their own, each brought
    from the hollow beside it out over a shoulder to its end, which is a point or is cut off square.
    """
    def about(value, spread):
        return value * chance.uniform(1 - spread, 1 + spread)
    if kind == "painted":               # ivy proper, with a sharp shoulder on every lobe
        lobes = [(about(1.62, .1) * -1, about(.5, .12), .15, .5, "sharp"), (chance.normal(0, .1), .8, .17, .5, "sharp"), (about(1.62, .1), about(.5, .12), .15, .5, "sharp")]
        hollow = .15
    elif kind == "gilt":                # the same with fuller lobes
        lobes = [(about(1.75, .12) * -1, about(.52, .14), .15, .55, "sharp"), (chance.normal(0, .16), .8, .16, .5, "sharp"), (about(1.75, .12), about(.52, .14), .15, .55, "sharp")]
        hollow = .15
    else:                               # the small trefoil of the pen's vine: two lobes of it cut square, or none
        square = "cut" if kind == "trefoil" else "full"
        lobes = [(about(2.0, .12) * -1, about(.46, .16), .165, .6, square), (chance.normal(0, .2), about(.78, .08), .165, .42, "full"), (about(2.0, .12), about(.46, .16), .165, .6, square)]
        hollow = .16
    middle = np.array([hollow, 0.0])
    pieces, points = [], []
    for index, (angle, long, wide, shoulder, end) in enumerate(lobes):
        before = lobes[index - 1][0] - (math.tau if not index else 0)
        after = lobes[(index + 1) % 3][0] + (math.tau if index == 2 else 0)
        u = np.array([math.cos(angle), math.sin(angle)])
        n = np.array([-u[1], u[0]])
        def bay(turn):
            return middle + hollow * np.array([math.cos(turn), math.sin(turn)])
        first, last = bay((before + angle) / 2), bay((angle + after) / 2)
        for side, foot in ((-1, first), (1, last)):
            out = middle + u * long * shoulder + n * side * wide * about(1, .15)
            tip = middle + u * long + (n * side * wide * .8 if end == "cut" else 0)
            rise = bend(foot, middle + u * long * shoulder * .5 + n * side * wide * (.7 if end != "sharp" else .5), out, step=.05)
            run = bend(out, middle + u * long * (shoulder + (1 - shoulder) * .5) + n * side * wide * {"sharp": .3, "full": .95, "cut": 1.0}[end], tip, step=.05)
            half = np.concatenate([rise, run[1:]])
            if side < 0:
                pieces.append(half)
                if end == "cut":
                    pieces.append(bend(tip, middle + u * long * .86, middle + u * long + n * wide * .8, step=.05)[1:-1])
            else:
                pieces.append(half[::-1])
        for corner in (-.8, .8) if end == "cut" else (0,):      # the hairs of an end that is cut off part from its two corners
            points.append((middle + u * long + n * wide * corner, (u + n * corner) / math.hypot(1, corner)))
    return np.concatenate(pieces), points, middle


def small(chance: np.random.Generator, kind: str) -> tuple[list[np.ndarray], list]:
    """What else grows on the pen's vine, one unit long: its pieces of gold, and the hairs the pen gives them."""
    hairs = []
    if kind == "burr":
        wide = chance.uniform(.26, .34)
        top = bend((0, 0), (.08, -wide * 1.35), (.6, -wide * 1.2), (1, 0), step=.08)
        shape = np.concatenate([top, (top * (1, -1))[::-1][1:-1]])
        for place in np.linspace(.12, .82, 6):
            root = top[int(place * (len(top) - 1))]
            for side in (-1, 1):
                x, y = root * (1, -side)
                hairs.append(bend((x, y), (x + .02, y + side * .1), (x + .1, y + side * .16), step=.05))
        hairs.append(bend((1, 0), (1.12, .03), (1.25, -.04), step=.05))
        return [shape], hairs
    if kind == "four":
        petals = []
        for turn in range(4):
            angle = turn * math.pi / 2 + .785
            petals.append(turned(np.concatenate([bend((.05, 0), (.14, -.26), (.44, -.24), (.48, 0), step=.08), bend((.48, 0), (.44, .24), (.14, .26), (.05, 0), step=.08)[1:-1]]), .48, 0, angle))
            hairs.append(turned(bend((.16, 0), (.4, .03), (.62, -.05), step=.06), .48, 0, angle + .785))
        return petals, hairs
    if kind == "bean":
        shape = np.concatenate([bend((.05, -.1), (-.1, -.6), (.5, -.75), (.55, -.35), step=.08), bend((.55, -.35), (.63, 0), (.55, .35), step=.08)[1:],
                                bend((.55, .35), (.5, .75), (-.1, .6), (.05, .1), step=.08)[1:], bend((.05, .1), (.16, 0), (.05, -.1), step=.05)[1:-1]])
        return [shape], [bend((.12, 0), (.3, .05), (.5, 0), step=.06), bend((.6, 0), (.78, .05), (.98, -.05), step=.05)]
    angle = np.linspace(0, math.tau, 22)[:-1]
    shape = np.stack([.4 - .4 * np.cos(angle), -.4 * np.sin(angle)], 1)
    for turn in (-1.15, -.4, .4, 1.15) if kind == "ball" else ():
        c, s = math.cos(turn), math.sin(turn)
        hairs.append(bend((.4 + .4 * c, .4 * s), (.4 + .62 * c, .6 * s), (.4 + .74 * c + .08 * s, .76 * s), step=.05))
    if kind == "barred":
        hairs += [bend((.12, -.12), (.4, -.02), (.7, -.12), step=.06), bend((.1, .08), (.4, .16), (.7, .08), step=.06)]
    return [shape], hairs


# ---- the vine -------------------------------------------------------------------------------------------------------

@cache
def disc(radius: int) -> np.ndarray:
    spots = np.stack(np.meshgrid(*[np.arange(-radius, radius + 1)] * 2), -1).reshape(-1, 2)
    return spots[np.hypot(*spots.T) <= radius + .3]


class Vine:
    """A plant grown into the room left open to it.

    From the stems that were set out for it sprays leave forwards, to one side and the other by turns, bend away from
    their stem and end in a leaf that looks the way the spray was going; a spray has sprays of its own. Whatever would
    touch what is there already is not grown.
    """

    def __init__(self, open_to, seed: int, painted: bool = False):
        self.chance = np.random.default_rng(seed)
        self.taken = np.ones((HEIGHT, WIDTH), bool)
        for x, y, w, h in open_to if isinstance(open_to, list) else ():
            self.taken[int(y):int(y + h), int(x):int(x + w)] = False
        if not isinstance(open_to, list):
            rows, columns = np.mgrid[0:HEIGHT, 0:WIDTH]
            self.taken = ~open_to(columns, rows)
        self.painted = painted
        self.stems: list[dict] = []
        self.leaves: list[dict] = []

    def is_free(self, places: np.ndarray) -> bool:
        x, y = np.round(places).astype(int).T
        if x.min() < 0 or y.min() < 0 or x.max() >= WIDTH or y.max() >= HEIGHT:
            return False
        return not self.taken[y, x].any()

    def take(self, places: np.ndarray, radius: int):
        spots = (np.round(places).astype(int)[:, None] + disc(radius)).reshape(-1, 2)
        spots = spots[((spots >= 0) & (spots < (WIDTH, HEIGHT))).all(1)]
        self.taken[spots[:, 1], spots[:, 0]] = True

    def cover(self, place, angle: float, size: float):
        """Keeps the room of a leaf."""
        self.take(turned(HULL, *place, angle, size), max(2, int(size * .09)))

    def stem(self, points: np.ndarray, width, order: int = 0, root: dict | None = None, at: float = 0) -> dict:
        points = np.asarray(points, float)
        along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
        grown = dict(points=points, ahead=headings(points), along=along, width=width, order=order, root=root, at=at, out=[])
        if root:
            root["out"].append(grown)
        else:
            self.stems.append(grown)
        self.take(points, 2 if not self.painted else 3)
        return grown

    def every(self) -> list[dict]:
        found, left = [], list(self.stems)
        while left:
            stem = left.pop(0)
            found.append(stem)
            left += stem["out"]
        return found

    def bear(self, kind: str, stem: dict, place: np.ndarray, angle: float, size: float) -> dict:
        born = dict(kind=kind, stem=stem, place=np.asarray(place, float), angle=angle, size=size)
        stem.setdefault("leaves", []).append(born)
        self.leaves.append(born)
        return born

    def sprout(self, size: float, reaches: tuple, every: float, orders: range, kinds: list, room: float = 1.12, turn=(.9, 1.5), leave: float = .45, width=(1.0, .75)):
        """Goes along the stems and lets a spray out wherever one has room, the longest that has."""
        for stem in self.every():
            if stem["order"] not in orders:
                continue
            long = stem["along"][-1]
            side = 1 if self.chance.random() < .5 else -1
            place = self.chance.uniform(.3, 1) * every
            while place < long - 3:
                grown = size * self.chance.uniform(.88, 1.12)
                for way in (side, -side):
                    if self.spray(stem, place, way, grown, reaches, kinds, room, turn, leave, width):
                        side = -way
                        break
                place += every * self.chance.uniform(.8, 1.25)

    def spray(self, stem, place, side, size, reaches, kinds, room, turn, leave, width) -> bool:
        index = int(np.searchsorted(stem["along"], place))
        root, (ax, ay) = stem["points"][index], stem["ahead"][index]
        heading = math.atan2(ay, ax)
        kind = str(self.chance.choice(kinds))
        for long in self.chance.permutation(reaches):
            long = long * self.chance.uniform(.9, 1.1)
            for bent in self.chance.permutation(np.linspace(*turn, 3)):
                steps = max(4, int(long / 3))
                share = np.linspace(0, 1, steps)
                angles = heading + side * (leave + bent * share ** 1.3)
                line = root + np.concatenate([[[0, 0]], np.cumsum(np.stack([np.cos(angles), np.sin(angles)], 1)[1:] * long / (steps - 1), axis=0)])
                last = float(angles[-1])
                head = line[-1] + np.array([math.cos(last), math.sin(last)]) * size * .5
                if not self.is_free(head[None]) or not self.is_free(line[2 if not self.painted else 3:]):
                    continue
                if not self.is_free(turned(HULL, *line[-1], last, size * room)):
                    continue
                grown = self.stem(line, width, stem["order"] + 1, stem, stem["along"][index])
                self.bear(kind, grown, line[-1], last, size)
                self.cover(line[-1], last, size)
                return True
        return False

    def seek(self, size: float, kinds: list, reach: float = 74, room: float = 1.0, apart: int = 9, width=(1.0, .75)):
        """Looks for what is still bare and brings a leaf to it, from whichever stem near by can be left going forwards."""
        rows, columns = np.nonzero(~self.taken[::apart, ::apart])
        spots = np.stack([columns, rows], 1) * float(apart)
        self.chance.shuffle(spots)
        for spot in spots:
            if not self.is_free(spot + disc(int(size * .33))):
                continue
            stems = [stem for stem in self.every() if stem["order"] < 4]
            places = np.concatenate([stem["points"] for stem in stems])
            ways = np.concatenate([stem["ahead"] for stem in stems])
            owner = np.repeat(np.arange(len(stems)), [len(stem["points"]) for stem in stems])
            toward = spot - places
            far = np.hypot(*toward.T)
            forward = (toward * ways).sum(1) / np.maximum(far, 1)
            fit = np.flatnonzero((far < reach) & (far > size * .6) & (forward > .1) & (forward < .93))
            for index in fit[np.argsort(far[fit])][:120:7]:
                root, end = places[index], spot - toward[index] / far[index] * size * .4
                (ax, ay), (tx, ty) = ways[index], toward[index]
                aside = np.array([-ay, ax]) * math.copysign(1, ax * ty - ay * tx)
                knee = root + (ways[index] * .82 + aside * .57) * far[index] * .5
                line = bend(root, knee, end, step=2.5)
                last = math.atan2(*(end - knee)[::-1])
                if len(line) < 5 or not self.is_free(line[4:]) or not self.is_free(turned(HULL, *end, last, size * room)):
                    continue
                stem = stems[owner[index]]
                first = index - int(np.argmax(owner == owner[index]))
                grown = self.stem(line, width, stem["order"] + 1, stem, stem["along"][first])
                self.bear(str(self.chance.choice(kinds)), grown, end, last, size)
                self.cover(end, last, size)
                break

    def wisp(self, every: float, reaches: tuple, gap: float = 3):
        """The short hairs between the leaves, that end in a hook and a blot."""
        for stem in self.every():
            long, side, place = stem["along"][-1], 1 if self.chance.random() < .5 else -1, every * self.chance.uniform(.2, 1)
            while place < long - 2:
                index = int(np.searchsorted(stem["along"], place))
                heading = math.atan2(*stem["ahead"][index][::-1])
                for way in (side, -side):
                    for reach in reaches:
                        reach = reach * self.chance.uniform(.85, 1.15)
                        share = np.linspace(0, 1, max(6, int(reach / 1.6)))
                        curl = 1 if self.chance.random() < .6 else -1
                        angles = heading + way * (.5 + 1.0 * share + curl * 3.6 * np.maximum(share - .72, 0) / .28)
                        line = stem["points"][index] + np.concatenate([[[0, 0]], np.cumsum(np.stack([np.cos(angles), np.sin(angles)], 1)[1:] * reach / (len(share) - 1), axis=0)])
                        tested = line[2:]
                        if self.is_free(tested) and self.is_free(tested + (gap, 0)) and self.is_free(tested - (gap, 0)) and self.is_free(tested + (0, gap)) and self.is_free(tested - (0, gap)):
                            stem.setdefault("wisps", []).append(line)
                            self.take(line, 2)
                            side = -way
                            break
                    else:
                        continue
                    break
                place += every * self.chance.uniform(.7, 1.3)


#: The room a leaf one unit long takes, as places all over it: the length of it, and across that its two lower lobes.
HULL = np.array([(x, y) for x in np.arange(-.12, 1.2, .11) for y in np.arange(-.66, .67, .11)
                 if ((x - .5) / .68) ** 2 + (y / .3) ** 2 < 1 or ((x - .12) / .27) ** 2 + (y / .64) ** 2 < 1])


def through(places, step: float = 3.0) -> np.ndarray:
    """A line that swings through the places given."""
    places = np.asarray(places, float)
    ways = np.gradient(places, axis=0)
    ways[0], ways[-1] = (places[1] - places[0]), (places[-1] - places[-2])
    parts = [bend(a, a + u / 2.6, b - v / 2.6, b, step=step) for a, b, u, v in zip(places, places[1:], ways, ways[1:])]
    return np.concatenate([parts[0]] + [part[1:] for part in parts[1:]])


def coil(start, hub, way: int, turns: float, left: float) -> np.ndarray:
    """A line that winds in from `start` about `hub`, until `left` of its reach is left."""
    start, hub = np.asarray(start, float), np.asarray(hub, float)
    reach, first = math.dist(start, hub), math.atan2(*(start - hub)[::-1])
    share = np.linspace(0, 1, max(20, int(reach * turns * 1.6)))
    angle = first + way * share * turns * math.tau
    return hub + np.stack([np.cos(angle), np.sin(angle)], 1) * (reach * (1 - (1 - left) * share ** 1.1))[:, None]


def in_order(vine: Vine) -> tuple[list, float]:
    """The stems as the pen draws them, each with its sprays after it, and how far the pen has gone when it begins each."""
    found, gone = [], 0.0

    def walk(stem):
        nonlocal gone
        found.append((stem, gone))
        gone += stem["along"][-1] + 6 * len(stem.get("leaves", ())) + 8 * len(stem.get("wisps", ()))
        for child in sorted(stem["out"], key=lambda each: each["at"]):
            walk(child)
    for stem in vine.stems:
        walk(stem)
    return found, gone


def pen_vine(bench: Bench, vine: Vine, span: tuple[float, float]):
    """The vine of hairlines and gold: the gold is laid first, where the leaves will be, and the pen finds it afterwards."""
    chance = vine.chance
    order, whole = in_order(vine)
    for stem, gone in order:
        def share(run, gone=gone):
            return span[0] + (span[1] - span[0]) * (gone + run) / whole
        points = stem["points"]
        shares = share(stem["along"])
        width = {0: (1.45, 1.05, 1.15), 1: (1.1, .75, .85)}.get(stem["order"], stem["width"])
        times = bench.hour("pen", shares)
        bench.over.run(inked(points, width, chance), LINE, times)
        bench.hand["pen"] += list(zip(times[::6], *points[::6].T))
        if stem["order"] < 2:
            bench.page.run(ribbon(points, .7), LEAD, bench.hour("plan", shares), 12)
            bench.hand["plan"] += list(zip(bench.hour("plan", shares[::8]), *points[::8].T))
        end = share(stem["along"][-1])
        for line in stem.get("wisps", ()):
            bench.ink(line, (.95, .7, .75), end)
            bench.over.lay(Path.circle(*line[-1], chance.uniform(.8, 1.15)), LINE, bench.hour("pen", end))
        for leaf in stem.get("leaves", ()):
            kind, (x, y), angle, size = leaf["kind"], leaf["place"], leaf["angle"], leaf["size"]
            if kind == "node":
                shape = turned(np.stack([np.cos(np.linspace(0, math.tau, 18)[:-1]), np.sin(np.linspace(0, math.tau, 18)[:-1])], 1), x, y, 0, size)
                bench.gild(shape, x, y, end, under=.5)
                bench.over.lay(contour(shape, 1.1), LINE, bench.hour("pen", end))
                continue
            if kind.startswith("flower"):
                flower(bench, kind, x, y, angle, size, end)
                continue
            if kind in ("trefoil", "full"):
                shape, points_out, _ = lobed(chance, kind)
                shapes, hairs = [shape], []
                for tip, way in points_out:
                    out = 1 if chance.random() < .5 else -1
                    n = np.array([-way[1], way[0]]) * out
                    long = chance.uniform(.16, .3)
                    hairs.append(bend(tip - way * .02, tip + way * long * .5, tip + way * long * .7 + n * .02, tip + way * long + n * .1, step=.05))
                bench.count["gold"] += 1
            else:
                size *= {"ball": .5, "barred": .5, "burr": .95, "bean": .5, "four": .92}[kind]
                shapes, hairs = small(chance, kind)
                bench.count["gold"] += 1
            for shape in shapes:
                placed = turned(shape, x, y, angle, size)
                middle = placed.mean(0)
                bench.gild(placed, *middle, end)
                bench.over.lay(contour(placed, 1.0), LINE, bench.hour("pen", end))
            for hair in hairs:
                bench.ink(turned(hair, x, y, angle, size), (1.1, .65), end)


def painted_leaf(bench: Bench, x: float, y: float, angle: float, size: float, colour: str, share: float, chance: np.random.Generator,
                 stages: tuple = ("pen", "colour", "shade", "white"), hairs: bool = True, gild_to: int = 4):
    """A leaf in colour, or, for no colour, in gold: the pen's line and barbs, a flat coat, a deeper glaze of the same, pale tips, and white."""
    shape, points, middle = lobed(chance, "painted" if colour else "gilt")
    placed = turned(shape, x, y, angle, size)
    centre = turned(middle[None], x, y, angle, size)[0]
    if colour:
        bench.count["colour"] += 1
    else:
        bench.count["gold"] += 1
        bench.gild(placed, *centre, share, gild_to)
    if "pen" in stages:
        bench.over.lay(contour(placed, 1.55), LINE, bench.hour("pen", share))
        for tip, way in points if hairs else ():
            out = 1 if chance.random() < .5 else -1
            n, long = np.array([-way[1], way[0]]) * out, chance.uniform(.24, .44)
            barb = bend(tip - way * .05, tip + way * long * .6, tip + way * long + n * .02, tip + way * long * .9 + n * .16, step=.05)
            bench.over.lay(ribbon(turned(barb, x, y, angle, size), (2.0, 1.1, .8)), LINE, bench.hour("pen", share))
    if not colour:
        return
    if "colour" in stages:
        bench.paint(placed, colour, share, *centre)
    if "shade" in stages:                       # the glaze lies where the lobes meet and down one side of each
        for tip, way in points:
            n = np.array([-way[1], way[0]])
            side = bend(middle + n * .06, middle + (tip - middle) * .5 + n * .11, tip - way * .2 + n * .03, step=.05)
            bench.paint(ribbon(turned(side, x, y, angle, size), (size * .16, size * .09, size * .02)), SHADES[colour], share, *centre, "shade")
        for tip, way in points:                 # and the ends are left pale
            n = np.array([-way[1], way[0]])
            pale = np.stack([tip, tip - way * .16 + n * .08, tip - way * .27 - n * .01, tip - way * .16 - n * .08])
            bench.glaze.lay(turned(pale, x, y, angle, size), TINTS[colour], bench.hour("shade", share) + .2)
    if "white" in stages:
        bench.trace(turned(bend((.09, -.17), (.0 + .15, -.03), (.0 + .15, .03), (.09, .17), step=.05), x, y, angle, size), (.7, 1.2, .7), share)
        side = 1 if chance.random() < .5 else -1
        bench.trace(turned(bend((.26, .05 * side), (.42, .1 * side), (.68, .03 * side), step=.06), x, y, angle, size), (.9, .5), share)


def painted_stem(bench: Bench, points: np.ndarray, width, colour: str, span: tuple[float, float], stages: tuple = ("pen", "colour", "white"), crossed: bool = False):
    """A stem in colour between two lines of ink, with a line of white along it. One that crosses another takes its ink with its colour."""
    points = np.asarray(points, float)
    broad = np.interp(np.linspace(0, 1, len(points)), np.linspace(0, 1, np.size(width)), np.ravel(width))
    shares = np.linspace(*span, len(points))
    if crossed:
        bench.over.lay(ribbon(points, broad + 2.3), LINE, bench.hour("colour", span[0]))
    elif "pen" in stages:
        ahead = headings(points)
        across = np.stack([-ahead[:, 1], ahead[:, 0]], 1) * (broad[:, None] / 2 + .5)
        for side in (1, -1):
            bench.over.run(inked(points + across * side, 1.35, bench.chance), LINE, bench.hour("pen", shares))
        bench.hand["pen"] += list(zip(bench.hour("pen", shares[::6]), *points[::6].T))
    if "colour" in stages:
        if crossed:
            bench.over.lay(ribbon(points, broad), colour, bench.hour("colour", span[0]))
        else:
            bench.over.run(ribbon(points, broad), colour, bench.hour("colour", shares))
        bench.hand["colour"] += list(zip(bench.hour("colour", shares[::6]), *points[::6].T))
        ahead = headings(points)
        low = points + np.stack([-ahead[:, 1], ahead[:, 0]], 1) * broad[:, None] * .28
        (bench.over if crossed else bench.glaze).lay(ribbon(low, broad * .34), SHADES[colour], bench.hour("shade" if not crossed else "colour", span[0]))
    if "white" in stages:
        ahead = headings(points)
        high = points - np.stack([-ahead[:, 1], ahead[:, 0]], 1) * broad[:, None] * .1
        bench.trace(high, (.7, 1.05, .7), span[1])


def painted_vine(bench: Bench, vine: Vine, span: tuple[float, float], colour_of):
    """A vine of coloured stems. Its leaves are gold and colour by turns, and where no leaf had room there is a cut thorn."""
    chance = vine.chance
    order, whole = in_order(vine)
    seen = 0
    drawn = []
    for stem, gone in order:
        first, last = (span[0] + (span[1] - span[0]) * (gone + run) / whole for run in (0, stem["along"][-1]))
        colour = colour_of(stem)
        drawn.append((stem, first, last, colour))
    for stem, first, last, colour in sorted(drawn, key=lambda each: -each[0]["order"]):     # what is thin first, so the main stem lies whole over it
        width = {0: (5.4, 4.4, 3.6), 1: (4.0, 3.2, 2.6)}.get(stem["order"], (2.6, 2.4)) if "flower" not in stem else (3, 2)
        painted_stem(bench, stem["points"], width, colour, (first, last))
        for line in stem.get("wisps", ()):
            painted_stem(bench, line, (1.9, 2.9), colour, (first, last))
    for stem, first, last, colour in drawn:
        for leaf in stem.get("leaves", ()):
            seen += 1
            pot = (None, RED, None, BLUE if colour != BLUE else ROSE, None, ROSE if colour != ROSE else RED)[seen % 6]
            painted_leaf(bench, *leaf["place"], leaf["angle"], leaf["size"], pot, last, chance)


def flower(bench: Bench, kind: str, x: float, y: float, angle: float, size: float, share: float):
    """A flower at the end of its stem, drawn round by the pen, coated, glazed and lit with white: a periwinkle, a pink, a strawberry or a daisy."""
    chance = bench.chance
    bench.count["flowers"] += 1

    def petal(turn, reach, wide, colour, foot=.1, notch=0.0, shade=True):
        turn = turn + chance.normal(0, .05)
        reach = reach * chance.uniform(.93, 1.07)
        edge = bend((foot, 0), (reach * .35, -wide * 1.1), (reach * 1.05, -wide * 1.1), (reach - notch, 0), step=.07)
        shape = np.concatenate([edge, (edge * (1, -1))[::-1][1:-1]])
        placed = turned(shape, x, y, angle + turn, size)
        middle = placed.mean(0)
        bench.over.lay(contour(placed, 1.3), LINE, bench.hour("pen", share))
        bench.paint(placed, colour, share, *middle)
        if shade:
            deep = np.array([foot, 0]) + (shape - (foot, 0)) * (.62, .6)
            bench.paint(turned(deep, x, y, angle + turn, size), SHADES[colour], share, *middle, "shade")
            rim = bend((reach * .62, -wide * .62), (reach * 1.0, -wide * .72), (reach * .94 - notch, -.02), step=.07)
            bench.glaze.lay(ribbon(turned(rim, x, y, angle + turn, size), size * .16), TINTS[colour], bench.hour("shade", share) + .2)
        return angle + turn

    def light(way, *points):
        bench.trace(turned(bend(*points, step=.08), x, y, way, size), (.5, 1.1, .4), share)

    if kind in ("flower periwinkle", "flower pink"):
        colour = BLUE if kind == "flower periwinkle" else ROSE
        for turn in range(5):                    # sepals first, seen between the petals
            petal((turn + .5) * math.tau / 5, .92, .1, GREEN, .3, shade=False)
        for turn in range(5):
            way = petal(turn * math.tau / 5, 1.0, .46, colour, .08, .1)
            light(way, (.3, 0), (.6, .06), (.84, .02))
        bench.over.lay(Path.circle(x, y, size * .2), "#e8b23a", bench.hour("shade", share) + .3)
        for turn in range(5):
            spot = turned([(.13, 0)], x, y, turn * math.tau / 5, size)[0]
            bench.over.lay(Path.circle(*spot, size * .045), LINE, bench.hour("white", share))
    elif kind == "flower berry":
        body = np.concatenate([bend((-.05, 0), (.0, -.62), (.75, -.62), (1.05, 0), step=.07), bend((1.05, 0), (.75, .62), (.0, .62), (-.05, 0), step=.07)[1:-1]])
        placed = turned(body, x, y, angle, size)
        bench.over.lay(contour(placed, 1.4), LINE, bench.hour("pen", share))
        bench.paint(placed, RED, share, x, y)
        bench.paint(turned(np.array([.05, .1]) + body * (.86, .62), x, y, angle, size), SHADES[RED], share, x, y, "shade")
        bench.paint(turned(np.array([.04, .02]) + body * (.84, .6), x, y, angle, size), RED, share, x, y, "shade")
        for a in np.arange(.2, 1.0, .19):
            for b in np.arange(-.36, .4, .18) + .09 * (round(a / .19) % 2):
                if abs(b) < .46 * math.sin(math.pi * (a * .85 + .1)):
                    seed = turned([(a - .035, b), (a + .045, b)], x, y, angle, size)
                    bench.over.lay(ribbon(np.linspace(*seed, 3), (1.3, .6)), "#f8dc9c", bench.hour("white", share))
        for turn in (-2.0, 2.0, -.85, .85, 0):
            petal(turn, .52, .15, GREEN, -.02, shade=False)
        for turn in (-.85, .85, 0):
            light(angle + turn, (.06, 0), (.4, .02))
    else:                                       # a daisy from the side: white rays tipped with red in a green cup
        cup = np.concatenate([bend((-.05, 0), (.02, -.42), (.42, -.36), step=.07), bend((.42, .36), (.02, .42), (-.05, 0), step=.07)[:-1]])
        for turn in np.linspace(-.66, .66, 7):
            ray = turned(np.concatenate([bend((.3, -.02), (.7, -.09), (1.0, -.07), (1.06, 0), step=.07), bend((1.06, 0), (1.0, .07), (.7, .09), (.3, .02), step=.07)[1:]]), 0, 0, turn, 1)
            placed = turned(ray, x, y, angle, size)
            bench.over.lay(contour(placed, 1.0), LINE, bench.hour("pen", share))
            bench.paint(placed, "#f7f1e4", share, x, y)
            tip = turned(np.array([(.86, -.07), (1.0, -.05), (1.05, 0), (1.0, .05), (.86, .07)]), 0, 0, turn, 1)
            bench.over.lay(turned(tip, x, y, angle, size), RED, bench.hour("shade", share))
        placed = turned(cup, x, y, angle, size)
        bench.over.lay(contour(placed, 1.3), LINE, bench.hour("pen", share))
        bench.paint(placed, GREEN, share, x, y)
        bench.paint(turned(cup * (.9, .5) + (.02, .1), x, y, angle, size), SHADES[GREEN], share, x, y, "shade")
        light(angle, (.06, -.1), (.2, -.2), (.36, -.22))


LEFT_BAR, RIGHT_BAR, FOOT_BAR = RECTO - 41, RECTO + MEASURE + 44, FOOT + 36
CROWN, ROOT = 138, FOOT + 62            # where the bars fork, above the writing and below it
STAFF = VERSO - 30
GILT = ["trefoil", "trefoil", "full", "full", "burr", "four"]
SMALL = ["trefoil", "burr", "ball", "barred", "bean", "ball"]


def tips(x: float, y: float, way: int) -> list[tuple[float, float]]:
    """Where the two horns of a fork end, the left one first."""
    return [(x - 30, y + 34 * way), (x + 30, y + 34 * way)]


def grow_recto() -> Vine:
    """The vine of the lesson: a stem from each horn of the bars, waving along its margin, with a coil in the hollow of every bend."""
    fields = [(948, 34, 868, 86), (946, 118, 52, 970), (1598, 116, 212, 956), (946, 1066, 864, 190)]
    vine = Vine(fields, SEED)
    for x, y, way in ((LEFT_BAR, CROWN, -1), (RIGHT_BAR, CROWN, -1), (LEFT_BAR, ROOT, 1), (RIGHT_BAR, ROOT, 1)):
        horns = np.array([[x, y + 18 * way], [x - 14, y + 26 * way], [x + 14, y + 26 * way]])
        vine.take(horns, 17)
    (nw, ne), (NW, NE) = tips(LEFT_BAR, CROWN, -1), tips(RIGHT_BAR, CROWN, -1)
    (sw, se), (SW, SE) = tips(LEFT_BAR, ROOT, 1), tips(RIGHT_BAR, ROOT, 1)
    flowers = iter(["flower periwinkle", "flower berry", "flower pink", "flower daisy"] * 4)

    def along(places, coils):
        stem = vine.stem(through(places), 1.3)
        for index, side, radius in coils:
            x, y = places[index]
            near = int(np.argmin(np.hypot(*(stem["points"] - (x, y)).T)))
            start, ahead = stem["points"][near], stem["ahead"][near]
            hub = start + np.array([-ahead[1], ahead[0]]) * side * radius
            kind = next(flowers)
            size = {"flower berry": 20, "flower daisy": 23}.get(kind, 19)
            wound_in = vine.stem(coil(start, hub, side, 1.18 if kind in ("flower berry", "flower daisy") else 1.32, .4 if kind in ("flower berry", "flower daisy") else .16), 1, 1, stem, stem["along"][near])
            wound_in["coil"] = True
            last = wound_in["ahead"][-1]
            angle = math.atan2(last[1], last[0])
            vine.bear(kind, wound_in, wound_in["points"][-1], angle , size)
            low, high = (0, 1.05) if kind in ("flower berry", "flower daisy") else (0, 0)
            vine.take(wound_in["points"][-1] + last * size * np.linspace(low, high, 6)[:, None], int(size * (.7 if high else 1.25)))
            vine.bear("node", stem, stem["points"][max(0, near - 5)], 0, 3.5)
        end, last = stem["points"][-1], math.atan2(*stem["ahead"][-1][::-1])
        vine.bear("trefoil", stem, end, last, 26)
        vine.cover(end, last, 26)
        return stem
    along([NE, (1662, 112), (1756, 196), (1652, 372), (1756, 548), (1652, 724), (1756, 900), (1690, 1040)], [(2, 1, 40), (3, -1, 40), (4, 1, 40), (5, -1, 40), (6, 1, 40)])
    along([SW, (1438, 1082), (1384, 1206), (1262, 1108), (1160, 1206), (1100, 1150)], [(2, 1, 40), (3, -1, 40), (4, 1, 38)])
    along([SE, (1610, 1092), (1690, 1212), (1776, 1130), (1768, 1066)], [(2, -1, 38)])
    along([NW, (1420, 74), (1330, 92), (1240, 66), (1150, 90)], [])
    along([ne, (1090, 74), (1130, 60)], [])
    along([nw, (976, 92), (970, 230), (978, 350), (964, 470), (978, 590)], [])
    along([sw, (978, 1050), (966, 940), (978, 820), (966, 700)], [])
    along([se, (1072, 1092), (1062, 1130)], [])
    along([sw, (974, 1110), (988, 1190), (1040, 1226)], [])
    fill(vine)
    return vine


def fill(vine: Vine, size: float = 27):
    """Sprays into what is left, the long ones first; then what is smaller; then the hairs between."""
    vine.sprout(size, (62, 52), 62, range(0, 1), GILT)
    vine.sprout(size, (20, 28), 36, range(0, 2), GILT)
    vine.seek(size * .98, GILT)
    vine.seek(size * .84, GILT)
    vine.wisp(26, (22, 16, 11))
    vine.seek(size * .66, SMALL, 50)
    vine.wisp(10, (20, 14, 9))
    vine.wisp(8, (13, 8), 2)


def grow_verso() -> tuple[Vine, Vine]:
    """The vines of the calendar: coloured stems from the horns of its bar, a spray over the writing and one under it, and by the fold a vine of the pen."""
    over, under = tips(STAFF, CROWN, -1), tips(STAFF, ROOT, 1)
    outer = Vine([(34, 36, 250, 1218), (285, 36, 530, 92), (285, 992, 520, 160)], SEED + 1, painted=True)
    for y, way in ((CROWN, -1), (ROOT, 1)):
        outer.take(np.array([[STAFF, y + 18 * way], [STAFF - 14, y + 26 * way], [STAFF + 14, y + 26 * way]]), 17)
    outer.take(np.array([[STAFF, y] for y in range(int(CROWN), int(ROOT), 8)]), 13)
    (nw, ne), (sw, se) = over, under

    def along(places, hub, way, turns=1.12, left=.42):
        stem = outer.stem(np.concatenate([through(places), coil(places[-1], hub, way, turns, left)[1:]]), 4)
        end, last = stem["points"][-1], stem["ahead"][-1]
        outer.bear("painted", stem, end, math.atan2(last[1], last[0]), 32)
        outer.cover(end, math.atan2(last[1], last[0]), 32)
        return stem
    along([nw, (232, 74), (196, 52)], (178, 94), -1, 1.1)
    along([nw, (236, 128), (208, 220), (226, 330), (206, 440)], (166, 440), 1)
    along([sw, (236, 1056), (214, 960), (228, 850), (206, 740)], (166, 742), -1)
    along([sw, (232, 1106), (226, 1180)], (184, 1178), 1, 1.1)
    along([ne, (400, 74), (520, 96), (640, 72), (738, 60)], (742, 90), 1, 1.0, .4)
    along([se, (396, 1088), (500, 1064), (610, 1090), (700, 1098)], (704, 1062), -1, 1.05, .42)
    outer.sprout(31, (17, 21), 22, range(0, 1), ["painted"], room=1.02, turn=(.3, .9), leave=.65)
    outer.sprout(29, (14, 24), 14, range(0, 1), ["painted"], room=1.02, turn=(.1, 1.2), leave=.65)
    for stem in list(outer.every()):            # a thorn wherever there is no leaf
        if stem["order"] == 0:
            thorns(outer, stem)

    inner = Vine([(800, 140, 96, 850)], SEED + 2)
    inner.stem(through([(846, 975), (858, 860), (838, 740), (858, 620), (838, 500), (858, 380), (838, 260), (850, 160)]), 1.3)
    inner.bear("trefoil", inner.stems[0], np.array([850, 160]), -1.2, 25)
    inner.cover((850, 160), -1.2, 25)
    inner.bear("node", inner.stems[0], np.array([846, 975]), 0, 4)
    fill(inner, 25)
    return outer, inner


def thorns(vine: Vine, stem: dict, gap: float = 14, long: float = 9):
    side = 1
    for place in np.arange(10, stem["along"][-1] - 8, gap):
        index = int(np.searchsorted(stem["along"], place))
        heading = math.atan2(*stem["ahead"][index][::-1])
        for way in (side, -side):
            share = np.linspace(0, 1, 6)
            angles = heading + way * (.55 + .75 * share)
            line = stem["points"][index] + np.concatenate([[[0, 0]], np.cumsum(np.stack([np.cos(angles), np.sin(angles)], 1)[1:] * long / 5, axis=0)])
            if vine.is_free(line[3:]):
                stem.setdefault("wisps", []).append(line)
                vine.take(line[3:], 3)
                side = -way
                break


# ---- the bars and the initials ---------------------------------------------------------------------------------------

def cusped(points: np.ndarray, half: float, cusp: float, count: float) -> tuple[np.ndarray, np.ndarray]:
    """The two edges of a band of gold along a line, hollowed between points as holly's are."""
    ahead = headings(points)
    across = np.stack([-ahead[:, 1], ahead[:, 0]], 1)
    along = np.linspace(.5, count, len(points))
    reach = (half + cusp * (1 - abs(np.sin(math.pi * along))) ** 1.6)[:, None]
    return points + across * reach, points - across * reach


def fork(bench: Bench, x: float, y: float, way: int, share: float, colours=(BLUE, ROSE), crossing: bool = False):
    """The end of a bar: two holly-edged horns of gold, a coloured stem in each, and at its tip a red stone."""
    for side, end, colour in zip((-1, 1), tips(x, y, way), colours):
        horn = bend((x + 2.5 * side, y - 6 * way), (x + 3 * side, y + 18 * way), (x + 13 * side, y + 28 * way), end, step=1.2)
        one, other = cusped(horn, 6, 6.5, 3)
        point = horn[-1] * 1.9 - horn[-6] * .9
        shape = np.concatenate([one, [point], other[::-1]])
        bench.gild(shape, *horn[len(horn) // 2], share)
        for edge in (np.concatenate([one, [point]]), np.concatenate([other, [point]])):     # left open at the foot, where it grows out of the bar
            edge = edge if crossing else edge[((edge[:, 1] - y) * way > 8) | (abs(edge[:, 0] - x) > 10)]      # clear of the clasp
            bench.over.lay(inked(edge, 1.8, bench.chance), LINE, bench.hour("pen", share))
        stem = horn[: len(horn) * 3 // 5].copy()
        if crossing:                            # the two come out of the last crossing of the bar
            stem[:, 0] -= side * 2.5 * np.linspace(1, 0, len(stem)) ** 2
        else:                                   # or from behind the clasp at the end of the staff
            stem = stem[(stem[:, 1] - y) * way > 8]
        painted_stem(bench, stem, (5.2, 4.4), colour, (share, share), ("pen", "colour"))
        bench.trace(stem[len(stem) // 3 :] - (1, 0), (.6, 1.05, .7), share)
        (ax, ay), (bx, by) = horn[-1], horn[-4]
        stone = turned([(-.62, -.16), (-.2, -.42), (.75, 0), (-.2, .42), (-.62, .16)], *horn[-8], math.atan2(ay - by, ax - bx), 15)
        bench.over.lay(contour(stone, 1.4), LINE, bench.hour("pen", share))
        bench.paint(stone, RED, share, *horn[-8])
        bench.trace(turned([(-.5, -.1), (-.18, -.26), (.45, 0)], *horn[-8], math.atan2(ay - by, ax - bx), 15), .8, share)
        bench.dot(*horn[-8], .9, share)


def twined_bar(bench: Bench, start, end, first: int = 0, met: tuple[int, float] = (0, 0)):
    """A bar of gold with a blue and a rose stem twined along it, over and under by turns, that let a leaf out on either side at every swell.

    The swells are set by eye, no two of a length. `met` is the side on which another bar meets this one, and how far
    along, where there is no room for leaves.
    """
    chance = bench.chance
    start, end = np.array(start, float), np.array(end, float)
    long = np.linalg.norm(end - start)
    ahead = (end - start) / long
    across = np.array([-ahead[1], ahead[0]])
    count = round(long / 35)
    lengths = chance.uniform(.84, 1.16, count)
    knots = np.concatenate([[0], np.cumsum(lengths)]) * long / lengths.sum()       # where the two stems cross
    sway = np.concatenate([[0], chance.normal(0, .8, count - 1), [0]])             # how far off the middle they do
    broad = chance.uniform(5.2, 7.2, count)

    def at(along, off):
        along = np.asarray(along, float)
        return start + ahead * along[..., None] + across * (np.asarray(off) + np.interp(along, knots, sway))[..., None]
    runs = np.linspace(0, long, int(long / 1.6))
    place = np.interp(runs, knots, np.arange(count + 1))
    edge = 6.2 + 8.6 * (1 - abs(np.sin(math.pi * place))) ** 2.4 * np.interp(place, np.arange(count + 1), chance.uniform(.8, 1.15, count + 1))
    whole = np.concatenate([at(runs, edge), at(runs, -edge)[::-1]])
    for piece in range(count + 1):              # one cushion of gesso, gilded a length at a time
        within = (runs >= knots[max(piece - 1, 0)]) & (runs <= knots[piece])
        if within.any():
            bench.at("burnish", piece / count, *at(knots[piece], 0))
    bench.gild(whole, *at(long / 2, 0), .5)
    for side in (1, -1):
        for piece in range(count):
            within = (place >= piece - .1) & (place <= piece + 1.1)
            bench.over.lay(inked(at(runs[within], side * edge[within]), 1.6, chance), LINE, bench.hour("pen", piece / count))
    for index in range(count + 1):
        near = (place >= index - .57) & (place <= index + .57)
        swing = np.sin(math.pi * place[near]) * broad[np.clip(place[near].astype(int), 0, count - 1)]
        strands = [(BLUE, 1), (ROSE, -1)]
        if (index + first) % 2:
            strands.reverse()
        for order, (colour, side) in enumerate(strands):
            painted_stem(bench, at(runs[near], side * swing), 4.5, colour, (index / count,) * 2, ("colour",), crossed=True)
            high = np.abs(place[near] - index) > (.22 if not order else -1)
            line = at(runs[near], side * swing - .5)
            for part in np.split(np.arange(len(line)), np.flatnonzero(np.diff(high.astype(int))) + 1):
                if high[part[0]] and len(part) > 2:
                    bench.trace(line[part], (.7, 1.1, .7), index / count)
    colours = (RED, BLUE, ROSE, RED, ROSE, BLUE, RED)
    for index in range(count):
        middle = (knots[index] + knots[index + 1]) / 2
        for side in (-1, 1):
            along = middle + chance.normal(side * 2.2, 1.5)
            if side == met[0] and abs(along - met[1]) < 40:
                continue
            share = (index + .5) / count
            swell = broad[index]
            foot, head = at(along - 6, side * swell * .9), at(along + chance.uniform(-1, 2), side * (14 + chance.uniform(-.8, 1)))
            strand = BLUE if side * (-1) ** (index + first * 0) > 0 else ROSE
            painted_stem(bench, bend(foot, (foot + head) / 2 + ahead * 3.5, head, step=1), 2.6, strand, (share,) * 2, ("colour",), crossed=True)
            lean = math.atan2(*(across * side + ahead * chance.normal(.12, .16))[::-1])
            painted_leaf(bench, *head, lean, 23 * chance.uniform(.9, 1.08), colours[(index * 3 + (side > 0) * 2 + first) % 7], share, chance)


def staff(bench: Bench, x: float, top: float, bottom: float):
    """The plainer bar of the calendar: a strip of gold beside a rod that is blue, then rose, then blue."""
    shape = Path.polygon(np.concatenate([bend((x - 8, top), (x - 7.4, (top + bottom) / 2), (x - 8.2, bottom), step=20), bend((x + .6, bottom), (x + .2, (top + bottom) / 2), (x + .6, top), step=20)]))
    bench.gild(shape, x - 4, (top + bottom) / 2, .5, lean=0)
    third = (bottom - top) / 3
    for index, colour in enumerate((BLUE, ROSE, BLUE)):
        first, last = top + third * index + 8, top + third * (index + 1) - 8        # with room for the clasps of gold
        for edge in (x - 7.9, x + .5):
            line = bend((edge, first), (edge + .5, (first + last) / 2), (edge, last), step=6)
            bench.over.run(inked(line, 1.7, bench.chance), LINE, bench.hour("pen", np.linspace(.1 + index * .3, .38 + index * .3, len(line))))
        rod = np.linspace((x + 3.6, first), (x + 3.6, last), 60)
        painted_stem(bench, rod, 5.2, colour, (.1 + index * .3, .38 + index * .3))
    for index in range(4):
        y = top + third * index
        clasp = np.array([(x - 11, y - 9), (x + 9.6, y - 9), (x + 6.4, y), (x + 9.6, y + 9), (x - 11, y + 9), (x - 7, y)])
        bench.gild(clasp, x, y, .5)
        bench.over.lay(contour(clasp, 1.6), LINE, bench.hour("pen", .5))


def ring(x, y, outer_x, outer_y, inner_x, inner_y) -> Path:
    return paths.subtract(Path.ellipse(x, y, outer_x, outer_y), Path.ellipse(x, y, inner_x, inner_y))


def arc(x, y, across, down, start, end) -> np.ndarray:
    angle = np.radians(np.linspace(start, end, 12 + int(abs(end - start) * max(across, down) / 200) + (28 if across < 1 else 0)))
    return np.stack([x + across * np.cos(angle), y + down * np.sin(angle)], 1)


@cache
def lombard(letter: str) -> Path:
    """A versal in a square of one unit: strokes that swell, closed by hairlines."""
    strokes = {
        "q": [ring(.46, .46, .44, .45, .25, .37), outline(bend((.4, .7), (.62, .74), (.66, 1.02), (1.02, .9), step=.03), (.02, .17, .13, .03))],
        "e": [outline(arc(.54, .5, .36, .43, -52, -308), (.05, .1, .24, .24, .1, .05)), outline(bend((.2, .5), (.5, .52), (.9, .47), step=.05), (.07, .06, .1)),
              outline(bend((.76, .1), (.98, .3), (.98, .7), (.76, .9), step=.05), (.09, .03, .09))],
        "k": [outline(bend((.2, .02), (.22, .5), (.2, .98), step=.05), (.2, .15, .15, .2)), outline(bend((.02, .03), (.2, .06), (.4, .02), step=.05), .05),
              outline(bend((.02, .97), (.2, .94), (.4, .98), step=.05), .05),
              outline(bend((.26, .52), (.62, .46), (.4, .06), (.92, .08), step=.03), (.03, .1, .17, .04)),
              outline(bend((.4, .47), (.7, .5), (.56, .98), (1, .9), step=.03), (.03, .2, .16, .04))],
        "l": [outline(bend((.24, .02), (.26, .5), (.24, .9), step=.05), (.2, .15, .15, .18)), outline(bend((.04, .03), (.24, .06), (.46, .02), step=.05), .05),
              outline(bend((.06, .95), (.4, .84), (.66, 1.0), (.97, .6), step=.03), (.05, .13, .15, .02))],
        "a": [outline(bend((.52, .06), (.34, .5), (.1, .94), step=.04), (.06, .09, .1)), outline(bend((.44, .06), (.68, .5), (.82, .94), step=.04), (.12, .22, .22)),
              outline(bend((.24, .62), (.5, .56), (.72, .62), step=.04), .06), outline(bend((.1, .1), (.4, .0), (.66, .08), step=.04), .07),
              outline(bend((0, .95), (.12, .92), (.26, .95), step=.04), .05), outline(bend((.64, .95), (.82, .92), (1, .95), step=.04), .05)],
    }[letter]
    return paths.union(*strokes)


def curlicue(x, y, size, turn=1, lean=0.0) -> np.ndarray:
    angle = np.linspace(0, math.tau * 1.3, 26)
    reach = size * (1 - angle / angle[-1] * .82)
    return np.stack([x + reach * np.cos(turn * angle + lean), y + reach * np.sin(turn * angle + lean)], 1)


def sprig(bench: Bench, x: float, y: float, size: float, turn: int, lean: float, share: float):
    """A curl of white with three berries round its back."""
    bench.trace(curlicue(x, y, size, turn, lean), (1, .6), share)
    if size > 4:
        for step in (1.5, 2.3, 3.1):
            angle = lean + turn * step
            ax, ay, bx, by = (reach * size * f(angle) for reach in (1.0, 1.45) for f in (math.cos, math.sin))
            bench.trace([(x + ax, y + ay), (x + bx, y + by)], .6, share)
            bench.dot(x + bx, y + by, min(1.2, size * .14), share)


def champie(bench: Bench, letter: str, x: float, y: float, size: float, share: float, blue_ground: bool, tracery: bool = True):
    """A gold letter on a ground of blue and rose, traced over in white."""
    bench.count["champies"] += 1
    corners = [(x - 1.5, y - 1), (x + size + 1, y - 2), (x + size - .5, y + size + 1), (x, y + size + 2)]
    ground = Path.polygon(np.concatenate([np.linspace(a, b, 5)[:-1] + bench.chance.normal(0, .3, (4, 2)) for a, b in zip(corners, corners[1:] + corners[:1])]))
    inset = size * .1
    shape = sent(lombard(letter), x + inset, y + inset, size - 2 * inset)
    field = {"q": Path.ellipse(x + size * .47, y + size * .47, size * .3, size * .34),
             "e": Path.ellipse(x + size * .53, y + size * .5, size * .32, size * .36),
             "a": Path.polygon([(x + size * .5, y + inset), (x + size * .82, y + size * .86), (x + size * .2, y + size * .86)])}.get(
                 letter, Path.polygon(arc(x + size * .28, y + size * .5, size * .6, size * .37, -90, 90)))
    outside, inside = (BLUE, ROSE) if blue_ground else (ROSE, BLUE)
    middle = x + size / 2, y + size / 2
    bench.gild(shape, *middle, share)
    line = min(1.5, size * .036)
    bench.paint(paths.subtract(ground, field, shape), outside, share, *middle)
    bench.paint(paths.subtract(field, shape), inside, share, *middle)
    for each in (paths.subtract(field, shape), shape, ground):
        bench.over.lay(each, LINE, bench.hour("colour", share) + .1, line)
    if not tracery:
        return
    edge, far = size * .055, size * .945
    corners = [(x + edge, y + edge), (x + far, y + edge), (x + far, y + far), (x + edge, y + far)]
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        bench.trace(bend((ax, ay), (bx, by), step=4), .8, share)
    room = paths.offset(paths.subtract(field, shape), -line - size * .03)      # the ground inside the letter: a line within its edge, and circles
    bench.over.lay(room, WHITE, bench.hour("white", share) + .1, .8)
    for across, down, reach, turn, lean in {"q": ((.47, .47, .12, 1, 0),), "e": ((.52, .32, .08, 1, 0), (.52, .69, .08, -1, 2)),
                                            "k": (), "l": ((.55, .43, .11, 1, 2.2),)}[letter]:
        sprig(bench, x + size * across, y + size * down, size * reach, turn, lean, share)
    for across, down in ((.415, .28), (.42, .755), (.76, .47)) if letter == "k" else ():
        bench.trace(arc(x + size * across, y + size * down, size * .034, size * .034, 0, 360), .8, share)
        bench.dot(x + size * across, y + size * down, .9, share)
    for side, up in ((0, 0), (1, 0), (1, 1), (0, 1)) if size < 60 else ():
        cx, cy = x + size * (.14 + .72 * side), y + size * (.14 + .72 * up)
        if not shape.contains(cx, cy):
            bench.dot(cx, cy, .9, share)
    if size > 60:                                               # a large one has room for a second line and for sprigs outside the letter
        near, off = edge + 3.4, far - 3.4
        for ends in (((near, near), (off, near)), ((off, near), (off, off)), ((off, off), (near, off)), ((near, off), (near, near))):
            bench.trace([(x + ends[0][0], y + ends[0][1]), (x + ends[1][0], y + ends[1][1])], .6, share)
        for a in np.arange(near + 3, off - 1, (off - near - 6) / 26):           # and for a row of points between the two
            for px, py in ((a, (edge + near) / 2), (a, (far + off) / 2), ((edge + near) / 2, a), ((far + off) / 2, a)):
                bench.dot(x + px, y + py, .62, share)
        for across, down, turn, lean in {"l": ((.82, .2, 1, 2.4), (.83, .83, -1, 3.6), (.16, .3, -1, 2), (.16, .7, 1, 4.2)),
                                         "k": ((.135, .3, -1, 2), (.135, .7, 1, 4.2), (.88, .3, 1, 2.4), (.9, .72, -1, 3.6))}[letter]:
            if not shape.contains(x + size * across, y + size * down):
                sprig(bench, x + size * across, y + size * down, size * .042, turn, lean, share)


def great_initial(bench: Bench, x: float, y: float, wide: float, high: float):
    """The Q that opens the lesson: a rose letter on blue in a frame of gold, and a vine that fills its eye, on gold laid as one sheet."""
    right, bottom, cx, cy = x + wide, y + high, x + wide * .47, y + high * .475
    chance, band = bench.chance, 7
    plate = Path.rect(x + band, y + band, wide - 2 * band, high - 2 * band)
    bench.gild(paths.subtract(Path.rect(x, y, wide, high), plate), x + wide / 2, y, .2, lean=0)
    across, down = 70, 88
    eye = Path.ellipse(cx, cy, across, down)
    tail = outline(bend((cx + 26, cy + 82), (cx + 66, cy + 66), (cx + 62, cy + 116), (right - 11, cy + 88), step=2), (2, 15, 22, 17, 2))
    body = paths.subtract(paths.union(Path.ellipse(cx, cy, 99, 101), tail), eye)
    bench.gild(eye, cx, cy, .3, lean=0)
    for turn in range(76):                      # pressed with a point round the edge, where the light catches in each
        angle = math.tau * turn / 76
        for reach, radius in ((.945, 1.15),):
            spot = cx + across * reach * math.cos(angle), cy + down * reach * math.sin(angle)
            bench.gold.lay(Path.circle(*spot, radius), (.5, .5, .86), bench.hour("burnish", .32) + .004 * turn)
    bench.paint(paths.subtract(plate, body, eye), BLUE, .05, cx, cy)
    bench.paint(body, ROSE, .12, cx, cy)
    # The letter is glazed deeper toward both its edges, and the middle of it is left as it was laid.
    for shape in (ring(cx, cy, 99, 101, 95, 97.5), ring(cx, cy, 73, 91, across, down)):
        bench.paint(shape, SHADES[ROSE], .1, cx, cy, "shade")
    bench.paint(ring(cx, cy, 91.5, 98.5, 77.5, 90), "#c98287", .12, cx, cy, "shade")
    for shape, line in ((body, 2.2), (plate, 1.6), (Path.rect(x, y, wide, high), 2.2)):
        bench.over.lay(shape, LINE, bench.hour("colour", .14), line)

    # The vine: one stem that comes from a leaf at the middle and winds both ways, and what sprays the eye has room for.
    vine = Vine(lambda px, py: ((px - cx) / (across - 5)) ** 2 + ((py - cy) / (down - 5)) ** 2 < 1, SEED + 3, painted=True)
    middle = np.array([cx, cy])
    for half in (1, -1):
        out = through([(0, 0), (17, -7), (34, -20), (41, -40)])
        hub = np.array([8, -42])
        line = np.concatenate([out, coil(out[-1], hub, -1, 1.0, .5)[1:]])
        stem = vine.stem(middle + half * line, 4)
        end, last = stem["points"][-1], stem["ahead"][-1]
        vine.bear("painted", stem, end, math.atan2(last[1], last[0]) - .5, 27)
        vine.cover(end, math.atan2(last[1], last[0]) - .5, 25)
    vine.sprout(27, (20, 14, 9), 9, range(0, 1), ["painted"], room=.9, turn=(.2, 1.4), leave=.6)
    vine.sprout(25, (14, 8, 5), 5, range(0, 2), ["painted"], room=.86, turn=(.0, 1.7), leave=.6)
    vine.sprout(19, (12, 7, 4), 4, range(0, 2), ["painted"], room=.84, turn=(.0, 1.8), leave=.6)
    vine.seek(21, ["painted"], 60, apart=5)
    for stem in vine.stems:
        thorns(vine, stem, 12, 8)
    order, _ = in_order(vine)
    for stem, _ in reversed(order):
        main = stem["order"] == 0
        for line in stem.get("wisps", ()):
            painted_stem(bench, line, (2.4, 2.6), BLUE, (.3, .3))
        painted_stem(bench, stem["points"], (8.5, 5, 4.2, 3.4) if main else (3, 2.6), BLUE, (.3, .34))
    for index, leaf in enumerate(vine.leaves):
        painted_leaf(bench, *leaf["place"], leaf["angle"], leaf["size"], (RED, ROSE)[index % 2], .4 + index * .01, chance, hairs=False)
    for spot in np.argwhere(~vine.taken[int(cy - down):int(cy + down), int(cx - across):int(cx + across)])[::1]:
        place = spot[::-1] + (int(cx - across), int(cy - down))
        if vine.is_free(place + disc(6)):       # and a berry wherever nothing would go
            vine.take(place[None], 9)
            bench.over.lay(Path.circle(*map(float, place), 3.4), LINE, bench.hour("pen", .5), 2.4)
            bench.paint(Path.circle(*map(float, place), 3.4), (BLUE, RED)[int(place[1]) % 2], .5, *place)
            bench.dot(*map(float, place), 1, .5)

    # The white: a line inside every edge, scallops and rings on the broad parts, sprigs in the corners.
    bench.trace(arc(cx, cy, 95, 97, 72, 390), 1.1, .4)
    bench.trace(arc(cx, cy, 74, 91.8, 0, 360), .9, .45)
    for side in (0, 180):
        for step in range(-5, 6):
            angle = math.radians(side + step * 7.5)
            px, py = cx + 84.5 * math.cos(angle), cy + 95 * math.sin(angle)
            size = 4.4 - abs(step) * .5
            bench.trace(arc(px, py, size, size, 0, 360), .8, .5 + step * .02)
            bench.dot(px, py, .8, .6)
        for step in (-1, 1):
            angle = math.radians(side + step * 52)
            px, py = cx + 83 * math.cos(angle), cy + 94.5 * math.sin(angle)
            for spoke in range(4):
                a = angle + spoke * math.pi / 4
                bench.trace([(px - 6 * math.cos(a), py - 6 * math.sin(a)), (px, py), (px + 6 * math.cos(a), py + 6 * math.sin(a))], (.5, 1, .5), .62)
    bench.trace(bend((cx + 40, cy + 86), (cx + 66, cy + 80), (cx + 64, cy + 112), (right - 18, cy + 91), step=2), (.6, 1.3, .6), .66)
    sprig(bench, right - 22, cy + 50, 6, -1, 2.2, .8)
    for sx, sy in ((1, 1), (-1, 1), (1, -1)):
        corner = np.array([x if sx > 0 else right, y if sy > 0 else bottom], float)
        for inset, reach in ((band + 4, 60), (band + 7.5, 52)):
            bench.trace(corner + np.array([[inset, reach], [inset, inset + 10], [inset, inset], [inset + 10, inset], [reach, inset]]) * (sx, sy), .9, .7)
        for along in np.arange(20, 50, 6.0):
            for a, b, turn in ((along, band + 7.5, 0), (band + 7.5, along, 90)):
                centre = corner + np.array([a, b]) * (sx, sy)
                half = arc(0, 0, 3, 3, *((-90, 90) if turn else (0, 180)))
                bench.trace(centre + half * (sx, sy), .7, .72)
        spot = corner + np.array([27, 27]) * (sx, sy)
        bench.trace(curlicue(*spot, 6.5, sx * sy, math.atan2(-sy, -sx)), (1, .7), .75)
        for a, b in ((40, 24), (48, 23), (24, 40), (23, 48)):
            bench.dot(*(corner + np.array([a, b]) * (sx, sy)), 1, .8)


def line_filler(bench: Bench, left: float, right: float, y: float, high: float, pattern: int, share: float):
    """What closes a line that the words leave short: a bar of blue and rose between ends of gold."""
    cap, middle, half = 9, (left + right) / 2, high / 2
    for edge in (left, right - cap):
        bench.gild(Path.rect(edge, y - half, cap, high), edge, y, share)
        bench.over.lay(Path.rect(edge, y - half, cap, high), LINE, bench.hour("colour", share) + .1, 1.4)
    a, b = left + cap, right - cap

    def coat(shape, colour):
        bench.paint(shape, colour, share, middle, y)
        bench.over.lay(shape, LINE, bench.hour("colour", share) + .05, 1.3)
    if pattern == 0:                                            # two lengths that meet at a ball of gold
        ball = Path.ellipse(middle, y, high * .62, half)
        bench.gild(ball, middle, y, share)
        for start, end, colour in ((a, middle, ROSE), (middle, b, BLUE)):
            coat(paths.subtract(Path.rect(start, y - half, end - start, high), ball), colour)
            inner = np.linspace(start + 7, end - 7, 60) + (high * .5 if start == middle else -high * .5) * np.linspace(1 if start == middle else 0, 0 if start == middle else 1, 60)
            swing = np.sin(np.linspace(0, math.pi * max(2, round((end - start) / 17)), 60))
            bench.trace(np.stack([inner, y + swing * half * .4], 1), (.7, 1.2, .7), share)
            for side in (-1, 1):
                bench.trace([(inner[0] - 3, y + side * half * .76), (inner[-1] + 3, y + side * half * .76)], .7, share)
            crests = np.flatnonzero((abs(swing[1:-1]) >= abs(swing[:-2])) & (abs(swing[1:-1]) >= abs(swing[2:]))) + 1
            for crest in crests:
                bench.trace(curlicue(inner[crest] + 1, y - math.copysign(half * .1, swing[crest]), half * .26, int(math.copysign(1, swing[crest])), 0), (.8, .5), share)
    elif pattern == 3:                                          # quatrefoils on squares of the two colours by turns
        count = max(3, round((b - a) / high))
        wide = (b - a) / count
        for index in range(count):
            x = a + (index + .5) * wide
            eye = Path.circle(x, y, 2.6)
            bench.gild(eye, x, y, share, under=.2)
            coat(paths.subtract(Path.rect(x - wide / 2, y - half, wide, high), eye), (BLUE, ROSE)[index % 2])
            for turn in range(4):
                petal = np.concatenate([bend((.3, 0), (.45, -.42), (.8, -.3), (.8, 0), step=.1), bend((.8, 0), (.8, .3), (.45, .42), (.3, 0), step=.1)])
                angle = turn * math.pi / 2 + (math.pi / 4) * (index % 2)
                bench.trace(turned(petal, x, y, angle, half), .9, share)
                bench.dot(*turned(np.array([[.92, .92]] if not index % 2 else [[1.12, 0]]) * .8, x, y, angle, half)[0], .8, share)
    elif pattern == 1:                                          # leaning lengths, gold between them
        count = max(3, round((b - a) / 34))
        wide = (b - a) / count
        for index in range(count):
            left_x, lean = a + index * wide, wide * .36
            gap = Path.polygon([(left_x + wide * .55, y - half), (left_x + wide, y - half), (left_x + wide + min(lean, b - left_x - wide), y + half), (left_x + wide * .55 + lean, y + half)])
            bench.gild(gap, left_x + wide, y, share)
            coat(Path.polygon([(left_x, y - half), (left_x + wide * .55, y - half), (left_x + wide * .55 + lean, y + half), (left_x + lean, y + half)]), (BLUE, ROSE)[index % 2])
            for spot in (.2, .5, .8):
                bench.trace(bend((left_x + lean * spot + wide * .16, y - half + high * spot + 1.6), (left_x + lean * spot + wide * .4, y - half + high * spot - 1.6), step=1), (.6, 1.2), share)
    else:                                                       # teeth of the two colours, that bite across a line of gold
        count = max(4, round((b - a) / 20))
        wide = (b - a) / count
        bench.gild(Path.rect(a, y - half, b - a, high), middle, y, share)
        for index in range(count):
            x0, x1, up = a + index * wide, a + (index + 1) * wide, index % 2
            coat(Path.polygon([(x0 + 2, y + half - 1), ((x0 + x1) / 2, y - half + 5), (x1 - 2, y + half - 1)]), BLUE if up else ROSE)
            bench.dot((x0 + x1) / 2, y + half * .3, 1, share)
            if index:
                coat(Path.polygon([(x0 - wide / 2 + 2, y - half + 1), (x0, y + half - 5), (x0 + wide / 2 - 2, y - half + 1)]), ROSE if up else BLUE)
                bench.dot(x0, y - half * .3, 1, share)
    bench.over.lay(Path.rect(left, y - half, right - left, high), LINE, bench.hour("colour", share) + .1, 1.7)


# ---- the writing -----------------------------------------------------------------------------------------------------

def roman(number: int) -> str:
    """A number as a hand of the time writes it: four strokes and not a taking away, and the last of them drawn long."""
    out = ""
    for value, sign in ((1000, "m"), (500, "d"), (100, "c"), (50, "l"), (10, "x"), (5, "v"), (1, "i")):
        out += sign * (number // value)
        number %= value
    return out[:-1] + "j" if out.endswith("i") and len(out) > 1 else out


class Script:
    """Lines of writing on the page, each stroke of the nib at its own moment."""

    def __init__(self, bench: Bench):
        self.bench, self.dipped = bench, 0

    def line(self, words: str, x: float, y: float, nib: float, span: tuple[float, float], colour: str | None = None, space: float = 1.35, part: str = "write"):
        """Writes the words from `x` on, their feet on `y`.

        With no colour it is ink of iron and gall, which pales until the quill is dipped again, is thin and brown where
        the nib goes along its edge, and dark where a stroke ends and the ink runs down to it.
        """
        total = advance(words, space)
        begun = x
        for word in words.split(" "):
            self.dipped += len(word)
            if self.dipped > 46:
                self.dipped = 0
            strokes = write(word, x, y, nib)
            wide = advance(word) * nib
            self.bench.count["letters"] += sum(letter.isalpha() for letter in word)
            for index, stroke in enumerate(strokes):
                time = float(self.bench.hour(part, span[0] + (span[1] - span[0]) * ((x - begun) + wide * index / len(strokes)) / (total * nib)))
                self.bench.hand[part].append((time, *np.mean(stroke[-1], 0)))
                if colour == "gold":
                    self.bench.gold.lay(np.array(stroke), (0, .5, SHELL), time)
                elif colour:
                    self.bench.page.lay(np.array(stroke), colour, time)
                else:
                    wet = self.dipped - len(word) * (1 - index / len(strokes))
                    patches = np.array(stroke)
                    long = np.hypot(*(patches[:, 0] - patches[:, 3]).T)
                    area = abs((patches[:, :, 0] * np.roll(patches[:, :, 1], -1, 1) - np.roll(patches[:, :, 0], -1, 1) * patches[:, :, 1]).sum(1)) / 2
                    thin = 1 - np.clip(area / np.maximum(long, .01) / nib, 0, 1)
                    foot = np.linspace(0, 1, len(patches))
                    pots = np.clip(np.round(wet / 46 * 3.4 + 2.6 * thin - 1.4 * (foot > .7) + .4), 0, len(INKS) - 1).astype(int)
                    self.bench.page.lay(patches, INKS[int(np.median(pots))], time)
                    for pot in np.unique(pots):
                        self.bench.page.lay(patches[pots == pot], INKS[pot], time)
            x += wide + space * nib
        return x - space * nib


def write_lesson(script: Script, bench: Bench):
    row, share, pattern = 0, 0, 0
    last = .86
    pace = last / (LINES - 1)
    for letter, deep, *lines in LESSON:
        for index, words in enumerate(lines):
            y = HEAD + (row + 1) * PITCH - 11
            left = RECTO
            if letter == "Q":
                left += 249
            elif letter and letter != "red" and index < deep:
                left += PITCH + 5
            closes = words.endswith("|")
            words = words.rstrip("|")
            start = pace * (row - 1)
            if letter == "red":
                script.line(words, left, y, NIB, (.88, .93), RUBRIC)
            else:
                gaps, spare = words.count(" "), RECTO + MEASURE - left - advance(words) * NIB
                space = 1.35 if closes or not gaps else 1.35 + min(max(spare / NIB / gaps, -.35), .9)
                end = script.line(words, left, y, NIB, (start, start + pace), None, space)
                if closes:
                    with bench.turn(.68, .72):
                        line_filler(bench, end + 9, RECTO + MEASURE, y - NIB * X / 2, 25, pattern % 4, row / LINES)
                    pattern += 1
            if letter and letter not in ("red", "Q") and not index:
                share += 1
                with bench.turn(.68, .72):
                    champie(bench, letter, RECTO, y - NIB * X / 2 - (PITCH - 5) / 2, PITCH - 5, row / LINES, share % 2 == 0)
            row += 1
    with bench.turn(.6, .68):
        great_initial(bench, RECTO, HEAD + PITCH + 6, 236, 5 * PITCH - 12)


def write_calendar(script: Script, bench: Bench):
    side = 2 * PITCH - 10
    with bench.turn(.3, .38):
        champie(bench, "k", VERSO, HEAD + 3, side, 0, True)
        champie(bench, "l", VERSO + side + 3, HEAD + 3, side, .2, False)
    left = VERSO + 2 * side + 18
    script.line("^decembre a .xxxj.", left, HEAD + PITCH - 11, 6, (.8, .83), RUBRIC)
    script.line("iours. la lune .xxx.", left, HEAD + 2 * PITCH - 11, 5.7, (.83, .86), RUBRIC)
    top = HEAD + 2 * PITCH + 6
    pitch = (FOOT - top) / 31
    nib = SMALL_NIB
    for day in range(1, 32):
        y = top + day * pitch - 5.5
        when = .79 * (day - 1) / 31
        number, letter = NUMBERS[day - 1], "gabcdef"[(day + 5) % 7]
        if number != ".":
            script.line(number, VERSO + 2, y, nib, (.86 + day * .0008, .8608 + day * .0008), (AZURE, RUBRIC)[day % 2])
        if letter == "a":
            with bench.turn(.33, .38):
                champie(bench, "a", VERSO + 61, y - 17, 19, day / 31, day % 2 == 0, False)
        else:
            script.line(letter, VERSO + 66, y, nib, (when, when + .006))
        ahead, name = ((6 - day, "no") if day < 6 else (14 - day, "id") if day < 14 else (33 - day, "kl"))
        words = "kl" if day == 1 else {"no": "nonas", "id": "idus"}[name] if ahead == 1 else f"{roman(ahead)} {name}"
        script.line(words, VERSO + 100, y, nib, (when + .006, when + .02))
        feast = FEASTS[day - 1]
        colour = "gold" if feast[0] == "*" else (RUBRIC, AZURE)[day % 2]
        late = {RUBRIC: .885, AZURE: .92, "gold": .955}[colour]
        script.line(feast.lstrip("*"), VERSO + 192, y, nib, (late + day * .001, late + .001 + day * .001), colour)


STAGES = ("plon", "assiete", "or", "bruni", "trait", "couleur", "ombre", "blanc")


def model(script: Script, bench: Bench):
    """The leaf of the border in the eight states it goes through, at the foot of the calendar: one in gold and one in colour of each."""
    left, right, y = VERSO + 4, FOLD - 44, 1194
    chance = np.random.default_rng(SEED + 4)
    step = (right - left) / 8
    along = through([(left + step * index, y + 5 * (-1) ** index) for index in np.arange(0, 8.2, 1)])
    bench.page.run(ribbon(along, .8), LEAD, bench.hour("plan", np.linspace(0, 1, len(along))), 12)
    for index, name in enumerate(STAGES):
        x = left + step * (index + .5)
        within = (along[:, 0] >= x - step / 2) & (along[:, 0] <= x + step / 2 + 2)
        piece = along[within]
        done = tuple(part for part, column in (("pen", 4), ("colour", 5), ("shade", 6), ("white", 7)) if index >= column)
        share = index / 8
        if index >= 4:
            painted_stem(bench, piece, 3.8, BLUE, (share, share), tuple(part for part in done if part != "shade"))
        for up, colour in ((-1, None), (1, RED if index % 2 else ROSE)):
            root = piece[len(piece) // 2 + up * 2]
            foot = root + (6, 13 * up)
            stalk = bend(root, root + (5, 4 * up), foot, step=1.5)
            lean = up * 1.35
            seed = np.random.default_rng(SEED + 9 + up)
            before = bench.count.copy()
            shape = turned(lobed(np.random.default_rng(SEED + 9 + up), "painted" if colour else "gilt")[0], *foot, lean, 34)
            bench.page.lay(contour(shape, .8), LEAD, bench.hour("plan", share))
            bench.page.lay(ribbon(stalk, .8), LEAD, bench.hour("plan", share))
            if index >= 4:
                painted_stem(bench, stalk, 2.6, BLUE, (share, share), tuple(part for part in done if part != "shade"))
            if index == 2 and not colour:       # leaf is laid in a square larger than its place, and what has no size under it is brushed away
                x0, y0 = shape.mean(0)
                rag = np.concatenate([np.linspace(a, b, 9)[:-1] + chance.normal(0, 1.0, (8, 2)) for a, b in zip([(-18, -20), (19, -18), (18, 20), (-19, 19)], [(19, -18), (18, 20), (-19, 19), (-18, -20)])])
                bench.gild(shape, x0, y0, share, 2)
                bench.gold.lay(rag + (x0, y0), (.5, .5, MAT), bench.hour("leaf", share))
            elif index or colour:
                painted_leaf(bench, *foot, lean, 34, colour, share, seed, done, gild_to={1: 2}.get(index, 4))
            bench.count = before                # these are for show, and are not in the reckoning
        words = f"{roman(index + 1)}. {name}"
        nib = 2.15
        script.line(words, x - advance(words) * nib / 2, y + 66, nib, (index / 8, index / 8 + .1), RUBRIC)


def reckoning(script: Script, bench: Bench):
    """What the illuminator is owed for, counted: written small in lead at the foot of the leaf, as it was for whoever paid."""
    count = bench.count
    words = (f"cy sont fueilles dor .{roman(count['gold'])}. de couleur .{roman(count['colour'])}. fleurs .{roman(count['flowers'])}. "
             f"champies .{roman(count['champies'])}. lettres .{roman(count['letters'])}.")
    script.line(words, VERSO, 1276, 1.9, (.5, 1), "#77706a", part="white")


# ---- the skin and the light ------------------------------------------------------------------------------------------

def leaf_edge(side: int, slip: float, chance: np.random.Generator) -> np.ndarray:
    """The outline of a leaf of skin, `slip` further out than the one over it: cut straight, and moved since by the damp."""
    fold, fore = FOLD, FOLD + side * (LEAF_WIDTH + slip)
    top, foot = -2 + slip * .25, HEIGHT + slip * .55
    def wander(a, b, much):
        line = np.linspace(a, b, 40)
        share = np.linspace(0, 1, 40)
        off = sum(much / k * math.sin(chance.uniform(0, 6)) * np.sin(math.pi * k * share) for k in range(1, 5))
        way = (np.array(b, float) - a) / math.dist(a, b)
        return line + off[:, None] * np.array([-way[1], way[0]])
    return np.concatenate([wander((fold, top + 3), (fore, top), 4), wander((fore, top), (fore - side * 2, foot), 3), wander((fore - side * 2, foot), (fold, foot - 4), 4)])


def skins(bench: Bench):
    """The leaves of the book under the two that are open, and those, pricked down their margins and ruled from prick to prick."""
    chance = np.random.default_rng(SEED + 6)
    page = bench.page
    for side in (-1, 1):
        for under in range(5, 0, -1):
            shape = leaf_edge(side, under * 3.4, chance)
            page.lay(shape, "#8a7a5e", 0)
            page.lay(shape - (side * 1.0, .8), ("#ddd0b4", "#e9dfca")[under % 2], 0)
        page.lay(leaf_edge(side, .8, chance), "#a3947a", 0)
        page.lay(leaf_edge(side, 0, chance), SKIN, 0)
    page.lay(np.array([(FOLD - .7, 0), (FOLD + .7, 0), (FOLD + .7, HEIGHT - 3), (FOLD - .7, HEIGHT - 3)]), "#4a3d2b", 0)
    for top in (150, 505, 860):                             # the sewing, seen where a gathering is open at its middle
        thread = bend((FOLD - .4, top), (FOLD + .6, top + 90), (FOLD - .2, top + 190), step=6)
        page.lay(ribbon(thread, 3.2), "#6b5b43", 0)
        page.lay(ribbon(thread - (.3, 0), 2.0), "#f6f0e2", 0)

    def rule(ax, ay, bx, by, first, last):
        line = np.linspace((ax, ay), (bx, by), max(8, int(math.dist((ax, ay), (bx, by)) / 14)))
        times = hour("rule", np.linspace(first, last, len(line)))
        page.run(ribbon(line, chance.uniform(.45, .95, len(line))), RULING, times, 4)
        bench.hand["rule"] += list(zip(times, *line.T))
    for sheet, (origin, inner, outer) in enumerate(((VERSO, FOLD - 6, 22), (RECTO, FOLD + 6, WIDTH - 22))):
        for index in range(LINES + 1):                      # an awl through the whole gathering: a hole, and the lip it raised
            for x in (outer + (6 if sheet == 0 else -6),):
                y = HEAD + index * PITCH
                time = hour("rule", .06 * (sheet + index / LINES))
                page.lay(Path.circle(x + .7, y + .8, 1.8), "#fbf6ea", time)
                page.lay(Path.circle(x, y, 1.45), "#5d4c36", time)
        near, far = (origin - 5, origin + MEASURE + 5)
        for index, x in enumerate((near, far)):
            rule(x, 18, x, HEIGHT - 18, .14 + sheet * .4 + .04 * index, .18 + sheet * .4 + .04 * index)
        for index in range(LINES + 1):
            y = HEAD + index * PITCH
            through_ = index in (0, 1, LINES - 1, LINES)
            if sheet == 0 and 1 < index < LINES:
                continue
            a, b = (inner, outer) if through_ else ((near, far) if sheet else (far, near))
            rule(min(a, b), y, max(a, b), y, .22 + sheet * .4 + index * .018, .236 + sheet * .4 + index * .018)
    top = HEAD + 2 * PITCH + 6
    for day in range(1, 31):
        y = top + day * (FOOT - top) / 31
        rule(VERSO - 5, y, VERSO + MEASURE + 5, y, .26 + .01 * day, .268 + .01 * day)
    for index, x in enumerate((VERSO + 54, VERSO + 89, VERSO + 182)):
        rule(x, top, x, FOOT, .96 + index * .01, .97 + index * .01)


# `input0` is the page with its ruling and its ink, `input1` the gold, `input2` the paint and the pen, `input3` the
# gold blurred, which is how high its cushion stands. The surface of a world would light a drawing in relief too, but
# it takes one roughness and one relief from a drawing laid over a body, and leaves out what is wanted here: an edge
# of earth where the leaf stopped, a leaf not yet burnished beside one that is, and a hair of ink kept to its pixel.
LIGHT = """
fn chance(p: vec2<f32>) -> f32 {
    var q = fract(vec3<f32>(p.x, p.y, p.x) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(chance(i), chance(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(chance(i + vec2<f32>(0.0, 1.0)), chance(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
// How high the skin lies: it is drawn into the fold, and it has cockled across from where it was held.
fn lie(p: vec2<f32>) -> f32 {
    let away = abs(p.x - params.fold);
    let gutter = -26.0 * exp(-away / 26.0) + 9.0 * exp(-(away - 120.0) * (away - 120.0) / 14000.0);
    let warp = noise(vec2<f32>(p.x * 0.0035 + 3.0, p.y * 0.0085 + p.x * 0.0012)) * 9.0
             + noise(vec2<f32>(p.x * 0.006 - 7.0, p.y * 0.021)) * 2.6;
    return gutter + warp;
}
// Nought along the veins of a skin.
fn vessel(p: vec2<f32>) -> f32 {
    let drift = p + 38.0 * vec2<f32>(noise(p * 0.017 + 5.0), noise(p * 0.017 + 71.0));
    return noise(drift * vec2<f32>(0.0092, 0.0070) + 13.0) - 0.5;
}
// The room a burnished thing sees, by where in it a ray goes: a dim wall, and one window, warm where it is dim.
fn room(ray: vec2<f32>, soft: f32) -> vec3<f32> {
    let q = ray - params.light;
    let wide = vec2<f32>(0.17, 0.24);
    let edge = vec2<f32>(0.05 + soft);
    let inside = smoothstep(wide + edge, wide - edge, abs(q));
    let window = inside.x * inside.y;
    let wall = pow(smoothstep(-0.75, 0.85, dot(ray, vec2<f32>(-0.62, -0.78))), 1.5);
    return vec3<f32>(0.060, 0.036, 0.020) + vec3<f32>(1.05, 0.90, 0.66) * wall + vec3<f32>(3.1, 3.0, 2.8) * window / (1.0 + soft * 3.0);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let p = uv / unit - params.desk;
    let page = sample(input0, uv);
    if page.a < 0.004 { return vec4<f32>(0.0); }
    let toward = normalize(vec2<f32>(-0.62, -0.78) + params.light * 0.5);
    let slope = vec2<f32>(lie(p + vec2<f32>(2.0, 0.0)) - lie(p - vec2<f32>(2.0, 0.0)), lie(p + vec2<f32>(0.0, 2.0)) - lie(p - vec2<f32>(0.0, 2.0))) / 4.0;

    // The nap of the flesh side, scraped one way, and the skin a little yellower where it was thick.
    let nap = noise(p * vec2<f32>(1.1, 0.8)) * 0.5 + noise(p * vec2<f32>(2.3, 2.0) + 9.0) * 0.5 - 0.5;
    let thick = noise(p * 0.004 + 2.0) * 0.6 + noise(p * 0.013) * 0.4;
    var skin = page.rgb / page.a;
    let bare = smoothstep(0.72, 0.84, min(skin.r, min(skin.g, skin.b)));
    skin *= 1.0 + 0.030 * nap * bare;
    skin *= mix(vec3<f32>(1.0), mix(vec3<f32>(0.965, 0.945, 0.900), vec3<f32>(1.015, 1.015, 1.02), thick), bare);
    // A vein that the blood was not all out of: a faint line that forks, where the skin was thin.
    let own = p + select(0.0, 517.0, p.x > params.fold);
    let at = vessel(own);
    let steep = length(vec2<f32>(vessel(own + vec2<f32>(3.0, 0.0)) - at, vessel(own + vec2<f32>(0.0, 3.0)) - at)) / 3.0;
    let vein = smoothstep(2.6, 0.2, abs(at) / max(steep, 0.0012)) * smoothstep(0.0012, 0.0030, steep) * smoothstep(0.50, 0.32, thick);
    skin *= 1.0 - vein * bare * vec3<f32>(0.026, 0.042, 0.062);
    // Ink of iron and gall bites where it lay wet and leaves the nap bare between.
    let bitten = (1.0 - bare) * smoothstep(0.52, 0.95, noise(p * 1.35 + 31.0));
    skin += bitten * vec3<f32>(0.085, 0.066, 0.045) * smoothstep(0.55, 0.25, skin.r);
    var lit = clamp(1.0 + 0.54 * dot(slope, toward), 0.35, 1.03);
    var color = skin;

    let height = sample(input3, uv).a;
    let gold = sample(input1, uv);
    let hop = unit * 1.0;
    // The cushion stands off the skin and keeps the light from it on the far side.
    let thrown = sample(input3, uv + hop * toward * 1.9);
    let unraised = 1.0 - smoothstep(0.08, 0.20, thrown.r / max(thrown.a, 0.01));     // gold used as ink has no cushion
    let behind = thrown.a * (1.0 - unraised);
    color *= 1.0 - 0.34 * clamp(behind - height * 0.55, 0.0, 1.0) * (1.0 - gold.a);
    if gold.a > 0.004 {
        let made = gold.rgb / gold.a;
        let stage = made.b;
        let rise = vec2<f32>(sample(input3, uv + vec2<f32>(hop.x, 0.0)).a - sample(input3, uv - vec2<f32>(hop.x, 0.0)).a,
                             sample(input3, uv + vec2<f32>(0.0, hop.y)).a - sample(input3, uv - vec2<f32>(0.0, hop.y)).a);
        let fine = unit * 0.5;
        let press = vec2<f32>(made.b - sample(input1, uv - vec2<f32>(fine.x, 0.0)).b / max(sample(input1, uv - vec2<f32>(fine.x, 0.0)).a, 0.01),
                              made.b - sample(input1, uv - vec2<f32>(0.0, fine.y)).b / max(sample(input1, uv - vec2<f32>(0.0, fine.y)).a, 0.01));
        let facing = clamp(dot(rise, toward), -1.0, 1.0);
        let gesso = vec3<f32>(0.90, 0.83, 0.77) * (1.0 + 0.5 * facing);
        let bole = vec3<f32>(0.60, 0.285, 0.20) * (1.0 + 0.7 * facing) * (0.93 + 0.14 * noise(p * 0.9));

        // The tooth goes to and fro and leaves its ways in the leaf; the ground under it is never quite level.
        let along = p.x * 0.42 + p.y * 0.91 + 5.0 * noise(p * 0.03);
        let ways = (noise(vec2<f32>(along * 1.5, (p.x - p.y) * 0.05)) - 0.5) * 0.10 + (noise(vec2<f32>(along * 0.35, 4.0)) - 0.5) * 0.10;
        let uneven = vec2<f32>(noise(p * 0.026 + 11.0) - 0.5, noise(p * 0.026 + 47.0) - 0.5) * 0.20;
        let normal = normalize(vec3<f32>(-rise * 1.15 + (made.rg - 0.5) * 1.5 + uneven + vec2<f32>(0.42, 0.91) * ways - press * 2.2, 1.0));
        let eye = normalize(vec3<f32>(params.fold - p.x, 620.0 - p.y, 2300.0));
        let ray = 2.0 * dot(normal, eye) * normal - eye;
        let burnished = vec3<f32>(1.0, 0.64, 0.165) * room(ray.xy, 0.0);
        // Leaf that was only laid down, and gold ground to powder in gum, send the light every way.
        let mat = vec3<f32>(1.0, 0.62, 0.17) * (0.62 + 0.22 * facing) * (0.85 + 0.3 * noise(p * 1.7));
        let shell = vec3<f32>(0.47, 0.232, 0.026) * (0.85 + 1.5 * smoothstep(0.62, 0.95, noise(p * 2.6)));
        var metal = select(select(mat, shell, stage > 0.6), burnished, stage > 0.78);
        metal = pow(metal / (1.0 + metal * 0.22), vec3<f32>(1.0 / 2.2));
        // At the edge the leaf had least to hold to, and there the earth comes through it.
        let torn = smoothstep(0.62, 0.86, noise(p * 0.75 + 5.0) + (0.62 - height) * 0.75) * select(0.0, 0.85, stage > 0.78);
        let laid = mix(select(bole, gesso, stage < 0.2), mix(metal, bole, torn), select(0.0, 1.0, stage > 0.4));
        color = mix(color, laid, gold.a);
        lit = mix(lit, mix(lit, 1.0, 0.5), gold.a);
    }

    // The pots: ground stone lies in grains, the coarser the bluer; lead white stands up and takes the light along one edge.
    let over = sample(input2, uv);
    if over.a > 0.004 {
        var paint = over.rgb / over.a;
        // A glaze is the same colour with more gum, drawn out wet over the flat coat, and stays off the ink.
        let wet = sample(input4, uv);
        if wet.a > 0.004 {
            let coat = smoothstep(0.24, 0.40, max(paint.r, max(paint.g, paint.b))) * (1.0 - smoothstep(0.72, 0.86, min(paint.r, min(paint.g, paint.b))));
            paint = mix(paint, wet.rgb / wet.a, wet.a * coat * 0.9);
        }
        let blue = clamp((paint.b - paint.r) * 1.8, 0.0, 1.0);
        let grain = noise(p * 2.1 + 3.0) - 0.5;
        paint *= 1.0 + grain * (0.10 + 0.34 * blue);
        paint += blue * smoothstep(0.80, 0.98, noise(p * 2.7 + 17.0)) * vec3<f32>(0.10, 0.14, 0.16);
        let white = smoothstep(0.80, 0.93, min(paint.r, min(paint.g, paint.b)));
        let nearer = sample(input2, uv + hop * toward * 0.7);
        let shut = smoothstep(0.80, 0.93, min(nearer.r, min(nearer.g, nearer.b))) * (1.0 - white);
        paint *= 1.0 - 0.30 * shut;
        color = mix(color, paint, over.a);
    }
    let fall = 1.03 - 0.10 * length((p - vec2<f32>(params.fold * 0.75, 330.0)) / vec2<f32>(1500.0, 1300.0));
    return vec4<f32>(clamp(color * pow(vec3<f32>(lit * fall), vec3<f32>(0.86, 1.0, 1.24)), vec3<f32>(0.0), vec3<f32>(1.0)) * page.a, page.a);
}
"""


# ---- the tools -------------------------------------------------------------------------------------------------------

def tool(pen: Graphics, part: str):
    """What makes the marks of that part of the work, its working end at the origin, lying away to the right hand."""
    def shaft(points, width, colour):
        pen.fill(colour)
        pen.path(outline(bend(*points, step=6), width))
    if part in ("write", "pen", "white", "rule"):           # a goose quill, stripped of its barbs and cut
        curve = [(0, 0), (90, -10), (190, -8), (330, 34)]
        blade = bend((120, -9), (215, -8), (325, 32), step=7)
        for side, wide, colour in ((-1, 15, "#cfc8ba"), (1, 24, "#a89f90")):        # what is left of the barbs, up by the end
            reach = np.sin(np.linspace(0, math.pi, len(blade)) ** 1.15 / math.pi ** .15) * wide * side
            ahead = headings(blade)
            pen.fill(colour)
            pen.path(Path.polygon(np.concatenate([blade, (blade + np.stack([-ahead[:, 1], ahead[:, 0]], 1) * reach[:, None] + ahead * abs(reach)[:, None] * .7)[::-1]])))
        shaft(curve, (1.2, 9, 9, 7, 5, 3, 1.2), "#dfd3b2")
        shaft([(6, 2.4), (90, -7), (190, -5), (300, 22)], (.6, 2.4, 2.2, 1.4, .5), "#a8966c")
        stained = {"rule": RULING, "white": "#f7f1e2"}.get(part, "#2a2019")
        shaft([(0, 0), (14, -1.4), (30, -3)], (1.0, 4.6, 7.4), stained)
        pen.fill("#8f7f5a")
        pen.path(outline(bend((9, -.6), (24, -2), step=3), .7))
    elif part in ("ground", "colour", "shade"):             # hair of a squirrel's tail in the barrel of a small quill, on a stick
        shaft([(40, -2), (170, 2), (320, 14)], (7, 7.5, 6, 3), "#8b5a35")
        shaft([(24, -1), (58, -1.4)], (7, 8.6), "#e7dcb9")
        shaft([(0, 0), (12, -.4), (27, -1)], (.6, 5.6, 6.6), "#4b3425")
        shaft([(0, 0), (8, -.2)], (.6, 4), {"ground": "#a2553a", "colour": BLUE, "shade": SHADES[ROSE]}[part])
    elif part == "burnish":                                 # a dog's tooth set in a handle
        shaft([(52, -14), (190, -6), (330, 16)], (12, 15, 13, 6), "#6d4527")
        shaft([(40, -14), (58, -14)], (11, 13.5), "#b99a4e")
        shaft([(-3, 2), (4, -16), (26, -16), (44, -14)], (3, 9, 11, 10), "#f2ead6")
        shaft([(2, -3), (9, -15), (28, -14)], (.8, 2.4, 1), "#ffffff")
    elif part == "leaf":                                    # a square of gold on a pad
        shaft([(4, -10), (120, -8), (250, 8)], (26, 9, 7, 5), "#d8c6a0")
    else:                                                   # a point of lead
        shaft([(0, 0), (30, -2), (200, 6)], (.8, 6, 6, 5), "#75736f")
        shaft([(6, -1.6), (30, -3.6), (190, 3)], (.5, 1.4, .6), "#b3b1ab")


STAYS = .25


class Hands:
    """Where the tool of each part of the work is: at the mark it is making, and between two on its way from one to the other."""

    def __init__(self, bench: Bench):
        self.ways = {}
        for part, marks in bench.hand.items():
            marks = np.array(sorted(marks))
            moment, first = np.unique(np.round(marks[:, 0] / .02), return_index=True)
            self.ways[part] = np.column_stack([moment * .02] + [np.add.reduceat(marks[:, axis], first) / np.diff(np.append(first, len(marks))) for axis in (1, 2)])

    def draw(self, pen: Graphics, time: float):
        for part, way in self.ways.items():
            if way[0, 0] - STAYS < time < way[-1, 0] + STAYS:
                x, y = np.interp(time, way[:, 0], way[:, 1]), np.interp(time, way[:, 0], way[:, 2])
                shown = min(1.0, (time - way[0, 0] + STAYS) / STAYS, (way[-1, 0] + STAYS - time) / STAYS)
                for shadow in (True, False):
                    with pen.layer(opacity=shown * (.34 if shadow else 1), blur=4 if shadow else 0), pen.state():
                        pen.translate(x, y)
                        pen.rotate(-.72 + (.13 if shadow else 0))       # the shadow meets the tool where that meets the page
                        if shadow:
                            pen.fill("#20160c")
                            pen.path(outline(bend((0, 0), (90, 0), (320, 24), step=9), (1, 9, 12, 8)))
                        else:
                            tool(pen, part)


@sketch(size=(WIDTH + 2 * DESK, HEIGHT + 2 * DESK), pixel_ratio=2, capture_at=STILL, duration=64, tags=("ornament", "lettering"))
def book_of_hours():
    clock = use_time()
    bench = Bench()
    script = Script(bench)
    skins(bench)
    with bench.turn(0, .42):
        write_calendar(script, bench)
    with bench.turn(.42, .97):
        write_lesson(script, bench)
        script.line("xiiij", WIDTH - 74, 32, 3.4, (.95, .99), RUBRIC)

    outer, inner = grow_verso()
    pots = {}
    def colour_of(stem):
        while stem["root"]:
            stem = stem["root"]
        return pots.setdefault(id(stem), (BLUE, ROSE)[len(pots) % 2])
    with bench.turn(0, .08):
        fork(bench, STAFF, CROWN, -1, 0)
        staff(bench, STAFF, CROWN - 2, ROOT + 2)
        fork(bench, STAFF, ROOT, 1, 1)
    with bench.turn(.08, .3):
        painted_vine(bench, outer, (0, 1), colour_of)
    with bench.turn(.38, .46):
        pen_vine(bench, inner, (0, 1))
    for first, bar in ((.46, LEFT_BAR), (.55, RIGHT_BAR)):
        with bench.turn(first, first + .05):
            fork(bench, bar, CROWN, -1, 0, (ROSE, BLUE), crossing=True)
            twined_bar(bench, (bar, CROWN), (bar, ROOT), int(bar == RIGHT_BAR), (-1 if bar == LEFT_BAR else 1, FOOT_BAR - CROWN))
            fork(bench, bar, ROOT, 1, 1, crossing=True)
    with bench.turn(.51, .55):
        twined_bar(bench, (LEFT_BAR + 6, FOOT_BAR), (RIGHT_BAR - 6, FOOT_BAR), 1)
    with bench.turn(.72, .97):
        pen_vine(bench, grow_recto(), (0, 1))
    with bench.turn(.97, 1):
        model(script, bench)
    reckoning(script, bench)
    hands = Hands(bench)

    window = signal((-.12, -.2))
    held = {"at": None}
    sheets = bench.page, bench.gold, bench.over, bench.glaze

    @use_frame
    def work(frame: Frame):
        """Adds what is done by now, and tilts the book a little under its window; a pointer on it tilts it by hand."""
        for sheet in sheets:
            sheet.draw(frame.time)
        turn = max(0, frame.time - STILL) * .35
        rest = -.10 + .30 * math.sin(turn), -.16 + .22 * math.sin(turn * .73)
        target = ((frame.pointer.x / frame.size[0] - .5) * 1.1, (frame.pointer.y / frame.size[1] - .5) * .9) if frame.pointer.inside else rest
        at = held["at"] or rest
        near = 1 - math.exp(-4 * frame.delta) if frame.pointer.inside or math.dist(at, rest) > .02 else 1
        held["at"] = at[0] + (target[0] - at[0]) * near, at[1] + (target[1] - at[1]) * near
        window.set(held["at"])

    def draw_desk(pen: Graphics):
        """The slope the book lies on, in its own shade, and the shade of the book on it."""
        pen.no_stroke()
        pen.fill("#1d1814")
        pen.rect(0, 0, pen.width, pen.height)
        with pen.layer(blur=14, opacity=.8):
            pen.fill("#060403")
            pen.rect(DESK - 8, DESK + 6, WIDTH + 34, HEIGHT + 30)

    def draw_book(pen: Graphics):
        clock()
        page, gold, over, glaze = (sheet.pen for sheet in sheets)
        pen.image(shader(LIGHT, page, gold, over, stack(gold).blurred(1.5), stack(glaze).blurred(.9), light=window(), fold=float(FOLD), desk=float(DESK)), 0, 0, pen.width, pen.height)

    def draw_hands(pen: Graphics):
        time = clock()
        if time < WORK["white"][1] + STAYS:
            pen.translate(DESK, DESK)
            pen.no_stroke()
            hands.draw(pen, time)

    whole = dict(position="absolute", inset=0)
    return box(canvas(draw_desk, **whole), canvas(draw_book, **whole), canvas(draw_hands, **whole))
