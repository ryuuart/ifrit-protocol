"""An opening of a book of hours of Paris, about 1410: the calendar of December, and a lesson in a border of ivy.

The page is pricked and ruled in pale red. One hand writes the calendar and
the other page's lesson with a quill cut broad, the rubrics after them. Then
the gold is laid, flat, over red bole; a finer pen joins it with hairlines
that spring from the forks of the bars, wave down the margins and throw a coil
at every bend; the colours are brushed in, and last of all the white. When all
is done a light goes slowly over the opening, and each leaf of gold, lying at
an angle of its own, turns from brown to bright and back as burnished gold
does. A pointer on the page is the candle.

The letters are strokes of a nib held at forty degrees and the vine is grown:
a stem waves along each margin, a coil at each of its bends holds a flower,
and leaves take what room is left, each on a stalk that leaves its stem
forwards. December has the feasts, the golden numbers and the letters of a
Paris calendar of that time; the lesson is Ecclesiasticus 24, where wisdom
speaks as a vine.

EDIT THESE FIRST
  LESSON, FEASTS — what is written.
  SEED, ROOM — another vine, and how close its leaves stand.
  INKS, BLUE, ROSE, RED, BOLE, GOLD — the pots.
"""

import math
import random

import numpy as np

from sigil import Frame, Graphics, Path, motion, paths, sketch, use_frame, use_time
from sigil.elements import box, canvas
from sigil.signals import computed, signal

WIDTH, HEIGHT, FOLD = 1840, 1290, 920
SEED = 11
ROOM = 1.0

VELLUM, FOLDED, RULING = "#ebe1cb", "#d9ccb1", "#c9806e"
INKS, LINE = ["#2d2017", "#32241a", "#38281c", "#3e2d1f", "#443323", "#4b3927", "#523f2b"], "#2a1f18"
BLUE, SKY, ROSE, BLUSH, RED, GREEN = "#27488f", "#8ea6cf", "#a8596a", "#dcb0ab", "#c4402b", "#5d7a45"
RUBRIC, AZURE, WHITE = "#bf3a2b", "#2c4c93", "#fbf6ea"
BOLE = "#a2553a"
#: Burnished gold as it is seen from dark, turned away from the light, to bright.
GOLD = np.array([[0x6b, 0x4e, 0x20], [0x96, 0x6c, 0x26], [0xbb, 0x8a, 0x30], [0xd3, 0xa5, 0x41], [0xe9, 0xc5, 0x65], [0xfa, 0xe6, 0xa6]]) / 255
SHELL_GOLD = "#a87619"

# The page: seventeen lines of ruling, the outer margin twice the inner one and the foot the deepest.
LINES, PITCH, HEAD, MEASURE = 17, 47.5, 168, 440
FOOT = HEAD + LINES * PITCH
RECTO, VERSO = 1068, 332                # where the writing begins on each page
NIB, SMALL_NIB = 6.4, 3.25

# When each hand begins and ends.
RULES, WRITING, GILDING, VINE, PAINTING, WHITENING, STILL = (0, 1.7), (1.2, 7.6), (7.2, 9.4), (8.8, 16.2), (13.6, 17.4), (16.6, 19.2), 20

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
ROMAN = ["", "i", "ij", "iij", "iiij", "v", "vj", "vij", "viij", "ix", "x", "xi", "xij", "xiij", "xiiij", "xv", "xvj", "xvij", "xviij", "xix"]


X = 4.3                      # x-height, in widths of the nib
A = 6.0                      # the centre of the nib at the head of an ascender
T, B, D = X - .32, .32, -1.7
EDGE = math.cos(math.radians(40)) / 2, math.sin(math.radians(40)) / 2

def minim(x, top=T): return [(x - .44, top), (x, top - .55), (x, B + .5), (x + .42, B)]
def bow(x, y=T): return [(x - .7, y), (x, y - .62), (x, B + .6), (x - .85, B)]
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


def eased(time: float, span: tuple[float, float]) -> float:
    return motion.clamp((time - span[0]) / (span[1] - span[0]))


# ---- lines and the pen ----------------------------------------------------------------------------------------------

def bend(*points, step: float = 3.5) -> np.ndarray:
    """A Bezier curve of two to four control points, as places about `step` apart."""
    control = np.array(points, float)
    last = len(control) - 1
    count = max(4, int(np.hypot(*np.diff(control, axis=0).T).sum() / step))
    t = np.linspace(0, 1, count + 1)[:, None]
    return sum(math.comb(last, k) * (1 - t) ** (last - k) * t ** k * control[k] for k in range(last + 1))


def ribbon(points: np.ndarray, width) -> np.ndarray:
    """A pen's line as four-sided patches, one a step, `width` across: a number, or a run of them along the line."""
    points = np.asarray(points, float)
    width = np.interp(np.linspace(0, 1, len(points)), np.linspace(0, 1, np.size(width)), np.ravel(width))
    ahead = np.gradient(points, axis=0)
    ahead /= np.maximum(np.hypot(*ahead.T), 1e-9)[:, None]
    across = np.stack([-ahead[:, 1], ahead[:, 0]], 1) * width[:, None] / 2
    left, right = points + across, points - across
    return np.stack([left[:-1], left[1:], right[1:], right[:-1]], 1)


def outline(points: np.ndarray, width) -> Path:
    """The same line as one shape."""
    patches = ribbon(points, width)
    return Path.polygon(np.concatenate([patches[:, 0], patches[-1:, 1], patches[-1:, 2], patches[::-1, 3]]))


class Reel:
    """Patches in the order they are drawn; what is finished is kept as whole paths."""

    LENGTH = 1200

    def __init__(self, patches: np.ndarray, times: np.ndarray):
        order = np.argsort(times, kind="stable")
        self.patches, self.times, self.whole = patches[order], times[order], {}

    def draw(self, pen: Graphics, time: float):
        count = int(np.searchsorted(self.times, time, "right"))
        for start in range(0, count, self.LENGTH):
            end = start + self.LENGTH
            if end <= count or count == len(self.times):
                if start not in self.whole:
                    self.whole[start] = Path.polygons(self.patches[start:end])
                pen.path(self.whole[start])
            else:
                pen.path(Path.polygons(self.patches[start:count]))


# ---- the forms on the vine ------------------------------------------------------------------------------------------

def leaf(kind: str) -> Path:
    """A leaf one unit long, its stalk at the origin and its tip along x."""
    return Path.from_svg({
        "ivy": "M0 -.05 Q.05 -.2 -.07 -.42 Q.06 -.4 .19 -.52 Q.18 -.26 .36 -.15 Q.64 -.17 1 0 Q.64 .17 .36 .15 Q.18 .26 .19 .52 Q.06 .4 -.07 .42 Q.05 .2 0 .05 Z",
        "bird": "M0 -.05 Q.02 -.2 -.1 -.32 Q.1 -.4 .34 -.64 Q.24 -.32 .36 -.13 Q.66 -.22 1.02 .06 Q.68 .17 .38 .15 Q.22 .26 .16 .58 Q.06 .36 -.14 .33 Q.0 .18 0 .05 Z",
        "burr": "M0 0 Q.12 -.3 .42 -.31 Q.76 -.27 1 0 Q.76 .27 .42 .31 Q.12 .3 0 0 Z",
        "ball": "M0 0 C0 -.55 .85 -.55 .85 0 C.85 .55 0 .55 0 0 Z",
        "bean": "M.05 -.1 C-.1 -.6 .5 -.75 .55 -.35 C.62 -.12 .62 .12 .55 .35 C.5 .75 -.1 .6 .05 .1 Q.16 0 .05 -.1 Z",
        "painted": "M0 -.05 C-.24 -.34 .02 -.62 .3 -.5 Q.4 -.42 .42 -.24 Q.66 -.26 1 0 Q.66 .26 .42 .24 Q.4 .42 .3 .5 C.02 .62 -.24 .34 0 .05 Z",
        "vine": "M0 -.05 Q-.02 -.2 -.2 -.28 L-.06 -.36 Q-.1 -.5 -.02 -.62 L.14 -.52 Q.3 -.6 .46 -.74 Q.42 -.5 .5 -.38 L.44 -.24 L.6 -.26 Q.72 -.2 .8 -.24 Q.86 -.08 1.1 0 Q.86 .08 .8 .24 Q.72 .2 .6 .26 L.44 .24 L.5 .38 Q.42 .5 .46 .74 Q.3 .6 .14 .52 L-.02 .62 Q-.1 .5 -.06 .36 L-.2 .28 Q-.02 .2 0 .05 Z",
    }[kind])


def whiskers(kind: str) -> np.ndarray:
    """The hairs the pen adds to a leaf of that kind, as patches: the tails of its points and the bristles of a burr."""
    hairs = []
    if kind in ("ivy", "bird", "painted"):
        hairs.append(bend((.94, 0), (1.12, .03), (1.22, -.05), (1.36, .02), step=.06))
    if kind == "ivy":
        for y in (-1, 1):
            hairs.append(bend((-.06, .41 * y), (-.11, .48 * y), (-.18, .47 * y), step=.05))
            hairs.append(bend((.19, .5 * y), (.21, .6 * y), (.29, .66 * y), step=.05))
    if kind == "bird":
        hairs.append(bend((.33, -.6), (.42, -.74), (.56, -.72), step=.05))
        hairs.append(bend((.18, .58), (.16, .74), (.28, .82), step=.05))
    if kind == "burr":
        for x in (.16, .32, .48, .64, .8):
            y = .31 * math.sin(math.pi * x ** .85)
            for side in (-1, 1):
                hairs.append(bend((x, side * y), (x + .03, side * (y + .09)), (x + .11, side * (y + .13)), step=.05))
        hairs.append(bend((.98, 0), (1.12, -.02), (1.24, .04), step=.06))
    if kind == "ball":
        for angle in (-.9, 0, .9):
            c, s = math.cos(angle), math.sin(angle)
            hairs.append(bend((.42 + .42 * c, .41 * s), (.42 + .6 * c, .58 * s), (.42 + .72 * c + .06 * s, .72 * s), step=.05))
        hairs.append(bend((.02, 0), (.3, -.12), (.6, -.1), step=.06))
    if kind == "bean":
        hairs.append(bend((.12, 0), (.3, .05), (.5, 0), step=.06))
        hairs.append(bend((.6, 0), (.75, .04), (.9, -.04), step=.05))
    return np.concatenate([ribbon(hair, (.055, .035)) for hair in hairs]) if hairs else np.zeros((0, 4, 2))


def placed(patches: np.ndarray, x, y, angle, size) -> np.ndarray:
    c, s = math.cos(angle) * size, math.sin(angle) * size
    return patches @ np.array([[c, s], [-s, c]]) + (x, y)


class Vine:
    """Hairlines, and the leaves and flowers they carry, grown into the margins that are left open to it."""

    def __init__(self, fields, seed: int):
        self.chance = random.Random(seed)
        spots = [np.stack(np.meshgrid(np.arange(x, x + w, 6.0), np.arange(y, y + h, 6.0)), -1).reshape(-1, 2) for x, y, w, h in fields]
        self.open = np.concatenate(spots)
        self.clear = np.full(len(self.open), 99.0)
        self.patches, self.times = [], []
        self.stems = np.zeros((0, 6))           # x, y, the heading, the time there, how far from the first stem
        self.discs = np.zeros((0, 3))
        self.leaves, self.flowers = [], []      # (kind, x, y, angle, size, time)

    def take(self, places: np.ndarray, radius):
        low, high = places.min(0) - 60, places.max(0) + 60
        near = np.flatnonzero(((self.open > low) & (self.open < high)).all(1))
        if len(near):
            away = np.hypot(*(self.open[near][:, None] - places[None]).transpose(2, 0, 1)) - radius
            self.clear[near] = np.minimum(self.clear[near], away.min(1))

    def stem(self, points: np.ndarray, width, time: float, level: int, sprouts: bool = True) -> np.ndarray:
        """Draws a line from its first place on, at the pace of the pen, and answers when the pen is at each place."""
        steps = np.hypot(*np.diff(points, axis=0).T)
        times = time + np.concatenate([[0], np.cumsum(steps)])
        self.patches.append(ribbon(points, width))
        self.times.append(times[:-1])
        ahead = np.gradient(points, axis=0)
        ahead /= np.maximum(np.hypot(*ahead.T), 1e-9)[:, None]
        if sprouts:
            self.stems = np.concatenate([self.stems, np.column_stack([points, ahead, times, np.full(len(points), level)])])
        self.take(points, 1)
        return times

    def bear(self, kind: str, x: float, y: float, angle: float, size: float, time: float, radius: float):
        (self.flowers if kind.startswith("flower") else self.leaves).append((kind, x, y, angle, size, time))
        middle = np.array([[x, y]])
        self.discs = np.concatenate([self.discs, [[x, y, radius]]])
        self.take(middle, radius)

    def wave(self, start, heading, axis, across, bends, time: float, radius: float = 0, width=1.5):
        """A stem from `start` through its bends, each `(along, off, side)` from the axis; a coil in each if it has a radius."""
        axis, across = np.array(axis, float), np.array(across, float)
        here, ahead = np.array(start, float), np.array(heading, float)
        for index, (place, side) in enumerate(bends):
            place = np.array(place, float)
            pull = np.linalg.norm(place - here) * .42
            line = bend(here, here + ahead * pull, place - axis * pull, place)
            times = self.stem(line, (width, width * .8, width * 1.05), time, 0)
            if radius and index:                        # a second line beside the first, which meets it at both ends
                bow = np.sin(np.linspace(0, math.pi, len(line)))[:, None] * 3.6 * side
                self.stem(line + bow * np.stack([-np.gradient(line[:, 1]), np.gradient(line[:, 0])], 1) / 3.5, (.6, .95, .6), time + 14, 1, False)
            middle = len(line) * 11 // 20
            if index or not radius:
                self.bear("node", *line[middle], 0, 5.4 if radius else 4.4, times[middle], 6)
            time, here, ahead = times[-1], place, axis
            if radius:
                hub = place - across * side * radius
                turn = math.copysign(1, side * (axis[1] * across[0] - axis[0] * across[1]))
                first = math.atan2(*(place - hub)[::-1])
                sweep = np.linspace(0, math.radians(322), 60)
                shrink = radius * (1 - .16 * sweep / sweep[-1])
                angles = first + turn * sweep
                coil = hub + np.stack([np.cos(angles), np.sin(angles)], 1) * shrink[:, None]
                ends = self.stem(coil, (1.4, 1.0, .8), time, 1)
                inward = bend(coil[-1], coil[-1] + (coil[-1] - coil[-2]) * 3, hub + (coil[-1] - hub) * .45)
                self.stem(inward, (.8, .7), ends[-1], 2, False)
                self.bear(f"flower {self.chance.randrange(5)}", *hub, self.chance.uniform(-.5, .5), radius * .66, ends[-1], radius * .74)
        return time

    def join(self, x: float, y: float, size: float, reach: float, gap: float, straight: float = .72):
        """The stalk that brings a leaf of that size to a place, from the stem that can send one there best."""
        away = np.array([x, y]) - self.stems[:, :2]
        distance = np.hypot(*away.T)
        along = (away * self.stems[:, 2:4]).sum(1) / np.maximum(distance, 1e-9)
        good = np.flatnonzero((distance > size * .55 + 3) & (distance < reach) & (along > .1) & (along < .97))
        for index in good[np.argsort(distance[good] + 34 * abs(along[good] - straight) + 5 * self.stems[good, 5])][:24:3]:
            source, ahead, time = self.stems[index, :2], self.stems[index, 2:4], self.stems[index, 4]
            elbow = source + ahead * distance[index] * .58
            way = np.array([x, y]) - elbow
            way /= np.linalg.norm(way)
            line = bend(source, elbow, np.array([x, y]) - way * size * .5, step=3)
            tested = line[3:]
            near = self.stems[(distance < reach) & (np.hypot(*(self.stems[:, :2] - source).T) > 13), :2]
            if len(near) and np.hypot(*(tested[:, None] - near[None]).transpose(2, 0, 1)).min() < gap:
                continue
            if len(self.discs):
                spots = self.discs[np.hypot(*(self.discs[:, :2] - (x, y)).T) < reach + 40]
                if len(spots) and (np.hypot(*(tested[:, None] - spots[None, :, :2]).transpose(2, 0, 1)) - spots[:, 2]).min() < 1:
                    continue
            return line, math.atan2(way[1], way[0]), time, int(self.stems[index, 5]) + 1
        return None

    def fill(self, size: float, room: float, kinds: list[str], reach: float):
        """Leaves in what is still open, wherever a stalk can come to them."""
        tried = np.zeros(len(self.open), bool)
        while True:
            fit = np.flatnonzero((self.clear >= room) & ~tried)
            if not len(fit):
                return
            snug = fit[self.clear[fit] < room + 5]
            index = self.chance.choice(list(snug if len(snug) else fit))
            tried[index] = True
            x, y = self.open[index]
            grown = size * self.chance.uniform(.92, 1.1)
            found = self.join(x, y, grown, reach, 3.2)
            if not found:
                tried |= np.hypot(*(self.open - (x, y)).T) < 9
            if found:
                line, angle, time, level = found
                times = self.stem(line, (1.15, .8, .95), time, level)
                base = line[-1]
                kind = self.chance.choice(kinds)
                self.bear(kind, *base, angle, grown * {"ball": .56, "burr": .92, "bean": .6}.get(kind, 1), times[-1], 0)
                self.discs[-1] = x, y, room * .8
                self.take(np.array([[x, y]]), room * .8)

    def curl(self, room: float, reach: float):
        """Bare tendrils that end in a small ring or a blot, and last the commas the pen drops in what is left."""
        tried = np.zeros(len(self.open), bool)
        while True:
            fit = np.flatnonzero((self.clear >= room) & ~tried)
            if not len(fit):
                break
            index = self.chance.choice(list(fit))
            tried[index] = True
            x, y = self.open[index]
            found = self.join(x, y, 1, reach, 2.6, .8)
            if not found:
                tried |= np.hypot(*(self.open - (x, y)).T) < 9
            if found:
                line, angle, time, _ = found
                times = self.stem(line, (1.0, .7, .7), time, 4, False)
                side = self.chance.choice((-1, 1))
                ring = np.linspace(0, math.tau * .95, 12) - side * math.pi / 2 + angle
                loop = np.stack([np.cos(side * (ring - angle) + angle), np.sin(side * (ring - angle) + angle)], 1) * 2.1
                self.stem(line[-1] - loop[0] + loop, .95, times[-1], 4, False)
                self.take(np.array([[x, y]]), 5)
        while True:
            fit = np.flatnonzero((self.clear >= room + 1) & (self.clear < 15))
            if not len(fit):
                break
            index = self.chance.choice(list(fit))
            x, y = self.open[index]
            angle = self.chance.uniform(0, math.tau)
            turn = np.array([[math.cos(angle), math.sin(angle)], [-math.sin(angle), math.cos(angle)]])
            nearest = self.stems[np.argmin(np.hypot(*(self.stems[:, :2] - (x, y)).T)), 4]
            self.stem(np.array(bend((-3.4, 1), (0, -2.6), (3.2, .4), (2, 2.4), step=1.2)) @ turn + (x, y), (.6, 1.3, .7), nearest + 40, 4, False)
            self.take(np.array([[x, y]]), 9)


LEFT_BAR, RIGHT_BAR, FOOT_BAR = RECTO - 41, RECTO + MEASURE + 44, FOOT + 36
CROWN, ROOT = 138, FOOT + 62            # where the bars fork, above the writing and below it
STAFF = VERSO - 30


def tips(x: float, y: float, way: int) -> list[tuple[float, float]]:
    """Where the two horns of a fork end, the left one first."""
    return [(x - 27, y + 33 * way), (x + 27, y + 33 * way)]


def grow() -> dict:
    """Both pages' vines, and everything on them, their times brought to the hours of the vine."""
    down, up, east, west = (0, 1), (0, -1), (1, 0), (-1, 0)
    recto = Vine([(950, 48, 850, 72), (948, 120, 42, 944), (1602, 120, 200, 944), (950, 1066, 850, 178)], SEED)
    verso = Vine([(60, 118, 218, 966)], SEED + 1)
    for vine, forks in ((recto, [(LEFT_BAR, CROWN, -1), (RIGHT_BAR, CROWN, -1), (LEFT_BAR, ROOT, 1), (RIGHT_BAR, ROOT, 1)]),
                        (verso, [(STAFF, CROWN, -1), (STAFF, ROOT, 1)])):
        for x, y, way in forks:
            vine.take(np.array([[x, y + 20 * way], [x - 16, y + 26 * way], [x + 16, y + 26 * way]]), 17)
    (nw, ne), (NW, NE) = tips(LEFT_BAR, CROWN, -1), tips(RIGHT_BAR, CROWN, -1)
    (sw, se), (SW, SE) = tips(LEFT_BAR, ROOT, 1), tips(RIGHT_BAR, ROOT, 1)
    outer = [((1700 + 52 * side, 204 + 166 * index), side) for index, side in enumerate((1, -1, 1, -1, 1))]
    recto.wave(NE, (.9, -.4), down, east, outer, 0, 36)
    recto.wave(SE, (.9, .3), east, down, [((1690, 1196), 1)], 40, 36)
    recto.wave(SW, (-.7, .7), west, down, [((1452, 1200), 1), ((1340, 1112), -1)], 40, 36)
    recto.wave(se, (.7, .7), east, down, [((1130, 1200), 1), ((1240, 1112), -1)], 40, 36)
    recto.wave(NW, (-.9, -.4), west, down, [((1476, 70), -1), ((1400, 100), 1), ((1324, 68), -1)], 0)
    recto.wave(ne, (.9, -.4), east, down, [((1106, 70), -1), ((1180, 100), 1), ((1254, 68), -1)], 0)
    for start, way, first in ((nw, 1, 178), (sw, -1, 994)):
        recto.wave(start, (-.9, .2 * way), (0, way), east,
                   [((969 + 9 * side, first + way * 86 * index), side) for index, side in enumerate((-1, 1, -1, 1, -1))], 0)
    recto.wave(sw, (-.6, .7), down, east, [((966, 1130), -1)], 40)
    over, _ = tips(STAFF, CROWN, -1)
    under, _ = tips(STAFF, ROOT, 1)
    verso.wave(over, (-.9, -.4), down, east, [((166 + 54 * side, 228 + 170 * index), side) for index, side in enumerate((-1, 1, -1))], 0, 36)
    verso.wave(under, (-.9, .2), up, east, [((166 - 54, 922), -1), ((166 + 54, 752), 1)], 0, 36)

    grown = {"patches": [], "times": [], "leaves": [], "flowers": []}
    for vine in (recto, verso):
        for size, room, kinds, reach in ((26, 17.5, ["ivy", "ivy", "bird", "bird", "burr"], 84), (26, 17, ["ivy", "bird", "burr"], 130), (26, 16, ["ivy", "bird", "burr"], 130),
                                         (24, 13.5, ["ivy", "bird", "burr", "burr", "ball", "bean"], 84), (24, 12, ["ball", "ball", "burr", "bean"], 78)):
            vine.fill(size, room * ROOM, kinds, reach)
        vine.curl(7.5, 50)
        last = max(times.max() for times in vine.times)

        def hour(time, last=last):
            return VINE[0] + (VINE[1] - VINE[0]) * (np.asarray(time) / last) ** .85
        grown["patches"] += vine.patches
        grown["times"] += [hour(times) for times in vine.times]
        grown["leaves"] += [(*rest, float(hour(time))) for *rest, time in vine.leaves]
        grown["flowers"] += [(*rest, float(hour(time))) for *rest, time in vine.flowers]
    return grown


# ---- what is gilded and painted --------------------------------------------------------------------------------------

class Bench:
    """What lies on the page in gold, in colour and in white: each piece a shape and the moment it is laid."""

    def __init__(self):
        self.gold, self.paint, self.white, self.chance = [], [], [], random.Random(SEED)

    def gild(self, shape: Path, x: float, y: float, time: float, line: float = 1.5, tilt: tuple[float, float] | None = None):
        """A piece of leaf and the pen's line round it. It lies at a tilt of its own unless given that of the sheet it was cut from."""
        self.gold.append((shape, x, y, tilt or (self.chance.gauss(0, .3), self.chance.gauss(0, .3)), GILDING[0] + (GILDING[1] - GILDING[0]) * time))
        if line:
            self.rule(shape, GILDING[1] - .4 + time, line)

    def rule(self, shape: Path, time: float, width: float, colour: str = LINE):
        self.paint.append((shape, None, colour, width, time))

    def lay(self, shape: Path, colour: str, time: float, line: float = 0):
        self.paint.append((shape, colour, LINE if line else None, line, time))

    def draw(self, points: np.ndarray, width, colour: str, time: float):
        self.lay(Path.polygons(ribbon(points, width)), colour, time)

    def trace(self, points: np.ndarray, width, time: float):
        self.white.append((Path.polygons(ribbon(np.asarray(points, float), width)), time))

    def dot(self, x: float, y: float, radius: float, time: float):
        self.white.append((Path.circle(x, y, radius), time))


def painting(share: float) -> float:
    return PAINTING[0] + (PAINTING[1] - PAINTING[0]) * share


def whitening(share: float) -> float:
    return WHITENING[0] + (WHITENING[1] - WHITENING[0]) * share


def turned(shape: Path, x: float, y: float, angle: float, size: float) -> Path:
    return shape.transformed((math.cos(angle) * size, math.sin(angle) * size, -math.sin(angle) * size, math.cos(angle) * size, x, y))


TINTS = {BLUE: SKY, ROSE: BLUSH, RED: "#e9a183"}


def painted_leaf(bench: Bench, x: float, y: float, angle: float, size: float, colour: str, share: float, kind: str = "painted"):
    """A leaf in colour: its lobes paler on one side, a white line along them, the pen's tail at its tip."""
    shape = turned(leaf(kind), x, y, angle, size)
    bench.lay(shape, colour, painting(share), 1.7)
    pale = Path.from_svg("M0 -.02 C-.2 -.3 .02 -.54 .27 -.44 Q.34 -.3 .3 -.1 Q.14 -.12 0 -.02 Z" if kind == "painted" else
                         "M.06 -.06 Q.04 -.2 -.1 -.27 L.0 -.35 Q-.03 -.48 .03 -.55 L.15 -.45 Q.29 -.53 .4 -.63 Q.36 -.48 .42 -.37 L.34 -.2 Q.2 -.16 .06 -.06 Z")
    bench.lay(turned(pale, x, y, angle, size), TINTS[colour], painting(share))
    frame = np.array([[math.cos(angle), math.sin(angle)], [-math.sin(angle), math.cos(angle)]]) * size
    bench.draw(bend((.96, 0), (1.12, .05), (1.2, -.06), (1.34, .03), step=.06) @ frame + (x, y), (1.5, .8), LINE, painting(share))
    bench.trace(bend(*(((.2, -.4), (.34, -.2), (.34, .2), (.2, .4)) if kind == 'painted' else ((.2, -.44), (.2, -.12), (.2, .12), (.2, .44))), step=.06) @ frame + (x, y), (.8, 1.2, .8), whitening(share))
    bench.trace(bend((.34, 0), (.6, -.03), (.8, 0), step=.08) @ frame + (x, y), (.9, .5), whitening(share))


def cusped(points: np.ndarray, half: float, cusp: float, count: float) -> tuple[np.ndarray, np.ndarray]:
    """The two edges of a band of gold along a line, hollowed between points as holly's are."""
    ahead = np.gradient(points, axis=0)
    ahead /= np.hypot(*ahead.T)[:, None]
    across = np.stack([-ahead[:, 1], ahead[:, 0]], 1)
    along = np.linspace(0, count, len(points))
    reach = (half + cusp * (1 - abs(np.sin(math.pi * along))) ** 1.6)[:, None]
    return points + across * reach, points - across * reach


def fork(bench: Bench, x: float, y: float, way: int, share: float, colours=(BLUE, ROSE)):
    """The end of a bar: two cusped horns of gold with a painted stem in each, a red stone at their tips, a gold thorn between."""
    thorn = Path.from_svg("M0 -.3 Q.3 -.24 .46 -.5 Q.5 -.18 1.1 0 Q.5 .18 .46 .5 Q.3 .24 0 .3 Z")
    bench.gild(turned(thorn, x, y + 12 * way, way * math.pi / 2, 22), x, y, share)
    horns = [bend((x + 2 * side, y), (x + 3 * side, y + 18 * way), (x + 12 * side, y + 27 * way), (end[0], end[1]), step=1.2)
             for side, end in zip((-1, 1), tips(x, y, way))]
    for horn in horns:
        one, other = cusped(horn, 5.5, 5.5, 3)
        bench.gild(Path.polygon(np.concatenate([one, [horn[-1] * 1.6 - horn[-6] * .6], other[::-1]])), *horn[len(horn) // 2], share, 0)
        for edge in (one, other, np.array([one[-1], horn[-1] * 1.6 - horn[-6] * .6, other[-1]])):
            bench.draw(edge, 1.5, LINE, GILDING[1] - .4 + share)
    for horn, colour in zip(horns, colours):
        stem = horn[: len(horn) * 5 // 6]
        bench.draw(stem, (7.2, 6.4), LINE, painting(share))
        bench.draw(stem, (5, 4.2), colour, painting(share))
        bench.trace(stem, (.9, 1.2, .7), whitening(share))
        (ax, ay), (bx, by) = horn[-1], horn[-4]
        angle = math.atan2(ay - by, ax - bx)
        stone = turned(Path.from_svg("M-.6 0 L0 -.42 L.6 0 L0 .42 Z"), *horn[-6], angle, 12)
        bench.lay(stone, RED, painting(share), 1.5)
        bench.dot(*horn[-6], .9, whitening(share))


def twined_bar(bench: Bench, start, end, first: int = 0, met: tuple[int, float] = (0, 0)):
    """A bar of gold with a blue and a rose stem twined along it, over and under by turns, and a leaf at every swell.

    `met` is the side on which another bar meets this one, and how far along, where there is no room for leaves.
    """
    start, end = np.array(start, float), np.array(end, float)
    long = np.linalg.norm(end - start)
    ahead = (end - start) / long
    across = np.array([-ahead[1], ahead[0]])
    count = round(long / 30)
    half = long / count

    def at(along, off):
        return start + ahead * np.asarray(along)[..., None] + across * np.asarray(off)[..., None]
    for index in range(count + 1):
        reach = np.linspace(max(0, index - .5), min(count, index + .5), 13)
        edge = 6.4 + 7.4 * (1 - abs(np.sin(math.pi * reach))) ** 2.2
        both = np.concatenate([at(reach * half, edge), at(reach * half, -edge)[::-1]])
        share = index / count
        bench.gild(Path.polygon(both), *at(index * half, 0), share, 0)
        for side in (-1, 1):
            bench.draw(at(reach * half, side * edge), 1.5, LINE, GILDING[1] - .4 + share)
        strands = [(BLUE, 1), (ROSE, -1)]
        if (index + first) % 2:
            strands.reverse()
        fine = np.linspace(reach[0], reach[-1], 15)
        for order, (colour, side) in enumerate(strands):
            line = at(fine * half, side * 6 * np.sin(math.pi * fine))
            bench.draw(line, 6.6, LINE, painting(share * .9))
            bench.draw(line, 4.4, colour, painting(share * .9))
            for part in ((line,) if order else (line[:5],) if index == count else (line[-5:],) if not index else (line[:5], line[-5:])):
                bench.trace(part, 1.0, whitening(share))
    colours = (RED, BLUE, ROSE, RED, ROSE, BLUE)
    for index in range(count):
        for side in (-1, 1):
            along = (index + .5) * half
            if side == met[0] and abs(along - met[1]) < 24:
                continue
            share = (index + .5) / count
            foot, head = at(along - 5, side * 7.4), at(along + 1, side * 14)
            stalk = bend(foot, (foot + head) / 2 + ahead * 3, head, step=1)
            bench.draw(stalk, 4.2, LINE, painting(share))
            bench.draw(stalk, 2.4, BLUE if side * (-1) ** index > 0 else ROSE, painting(share))
            lean = math.atan2(*(across * side + ahead * .12)[::-1])
            painted_leaf(bench, *head, lean, 17.5, colours[(index * 2 + (side > 0) * 3 + first) % 6], share)


def staff(bench: Bench, x: float, top: float, bottom: float):
    """The plainer bar of the calendar: a strip of gold beside a rod that is blue, then rose, then blue."""
    count = 24
    for index in range(count):
        a, b = top + (bottom - top) * index / count, top + (bottom - top) * (index + 1) / count
        bench.gild(Path.rect(x - 7, a, 7.4, b - a), x - 4, (a + b) / 2, index / count, 0,
                   (.05 * (index * 5 % 7 - 3), .04 * (index * 3 % 5 - 2)))
    bench.rule(Path.rect(x - 7, top, 7.4, bottom - top), GILDING[1], 1.6)
    third = (bottom - top) / 3
    for index, colour in enumerate((BLUE, ROSE, BLUE)):
        above, below = 7 * (index > 0), 7 * (index < 2)         # room for the clasp of gold between two lengths
        piece = Path.rect(x + .4, top + third * index + above, 6, third - above - below)
        bench.lay(piece, colour, painting(.2 + index * .2), 1.6)
        bench.trace([(x + 3.4, top + third * index + above + 5), (x + 3.4, top + third * (index + 1) - below - 5)], 1.1, whitening(.2 + index * .2))
    for index in (1, 2):
        y = top + third * index
        bench.gild(Path.polygon([(x - 9, y - 7), (x + 8.4, y - 7), (x + 5.5, y), (x + 8.4, y + 7), (x - 9, y + 7), (x - 6, y)]), x, y, .5)


# ---- the initials ----------------------------------------------------------------------------------------------------

def ring(x, y, outer_x, outer_y, inner_x, inner_y) -> Path:
    return paths.subtract(Path.ellipse(x, y, outer_x, outer_y), Path.ellipse(x, y, inner_x, inner_y))


def arc(x, y, across, down, start, end) -> np.ndarray:
    angle = np.radians(np.linspace(start, end, 12 + int(abs(end - start) * max(across, down) / 200) + (28 if across < 1 else 0)))
    return np.stack([x + across * np.cos(angle), y + down * np.sin(angle)], 1)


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
              outline(bend((.06, .96), (.45, .78), (.7, 1.08), (.96, .62), step=.03), (.04, .12, .17, .02))],
        "a": [outline(bend((.52, .06), (.34, .5), (.1, .94), step=.04), (.06, .09, .1)), outline(bend((.44, .06), (.68, .5), (.82, .94), step=.04), (.12, .22, .22)),
              outline(bend((.24, .62), (.5, .56), (.72, .62), step=.04), .06), outline(bend((.1, .1), (.4, .0), (.66, .08), step=.04), .07),
              outline(bend((0, .95), (.12, .92), (.26, .95), step=.04), .05), outline(bend((.64, .95), (.82, .92), (1, .95), step=.04), .05)],
    }[letter]
    return paths.union(*strokes)


def curlicue(x, y, size, turn=1, lean=0.0) -> np.ndarray:
    angle = np.linspace(0, math.tau * 1.3, 26)
    reach = size * (1 - angle / angle[-1] * .82)
    return np.stack([x + reach * np.cos(turn * angle + lean), y + reach * np.sin(turn * angle + lean)], 1)


def champie(bench: Bench, letter: str, x: float, y: float, size: float, share: float, blue_ground: bool, tracery: bool = True):
    """A gold letter on a ground of blue and rose, traced over in white."""
    ground = Path.polygon([(x - 1.5, y - 1), (x + size + 1, y - 2), (x + size - .5, y + size + 1), (x, y + size + 2)])
    inset = size * .1
    shape = turned(lombard(letter), x + inset, y + inset, 0, size - 2 * inset)
    field = {"q": Path.ellipse(x + size * .47, y + size * .47, size * .3, size * .34),
             "e": Path.ellipse(x + size * .53, y + size * .5, size * .32, size * .36),
             "a": Path.polygon([(x + size * .5, y + inset), (x + size * .82, y + size * .86), (x + size * .2, y + size * .86)])}.get(
                 letter, Path.polygon(arc(x + size * .28, y + size * .5, size * .6, size * .37, -90, 90)))
    outside, inside = (BLUE, ROSE) if blue_ground else (ROSE, BLUE)
    bench.gild(shape, x + size / 2, y + size / 2, share, 1.5)
    bench.lay(paths.subtract(ground, field, shape), outside, painting(share * .8))
    line = min(1.4, size * .036)
    bench.lay(paths.subtract(field, shape), inside, painting(share * .8 + .05), line * .7)
    bench.rule(shape, painting(share * .8 + .06), line)
    bench.rule(ground, painting(share * .8 + .06), line)
    if not tracery:
        return
    done, edge, far = whitening(share), size * .055, size * .945
    corners = [(x + edge, y + edge), (x + far, y + edge), (x + far, y + far), (x + edge, y + far)]
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        bench.trace(bend((ax, ay), (bx, by), step=4), .8, done)
    for across, down, reach, turn, lean in {"q": ((.47, .47, .12, 1, 0),), "e": ((.52, .32, .08, 1, 0), (.52, .69, .08, -1, 2)),
                                            "k": ((.42, .27, .06, 1, 2.6), (.43, .76, .06, -1, 3.4), (.77, .47, .06, 1, 1.6)),
                                            "l": ((.56, .42, .13, 1, 2.2),)}[letter]:
        sprig(bench, x + size * across, y + size * down, size * reach, turn, lean, done)
    for side, up in ((0, 0), (1, 0), (1, 1), (0, 1)) if size < 60 else ():
        cx, cy = x + size * (.14 + .72 * side), y + size * (.14 + .72 * up)
        if not shape.contains(cx, cy):
            bench.dot(cx, cy, .9, done)
    if size > 60:                                               # a large one has room for a second line and for sprigs outside the letter
        near, off = edge + 3.4, far - 3.4
        for ends in (((near, near), (off, near)), ((off, near), (off, off)), ((off, off), (near, off)), ((near, off), (near, near))):
            bench.trace([(x + ends[0][0], y + ends[0][1]), (x + ends[1][0], y + ends[1][1])], .6, done)
        for across, down, turn, lean in ((.82, .2, 1, 2.4), (.83, .82, -1, 3.6), (.16, .5, -1, 2)) if letter == "l" else ((.135, .5, -1, 2),):
            sprig(bench, x + size * across, y + size * down, size * .042, turn, lean, done)


def sprig(bench: Bench, x: float, y: float, size: float, turn: int, lean: float, time: float):
    """A curl of white with three berries round its back."""
    bench.trace(curlicue(x, y, size, turn, lean), (1, .6), time)
    if size > 4:
        for step in (1.5, 2.3, 3.1):
            angle = lean + turn * step
            ax, ay, bx, by = (reach * size * f(angle) for reach in (1.0, 1.45) for f in (math.cos, math.sin))
            bench.trace([(x + ax, y + ay), (x + bx, y + by)], .6, time)
            bench.dot(x + bx, y + by, min(1.2, size * .14), time)


def great_initial(bench: Bench, x: float, y: float, wide: float, high: float):
    """The Q that opens the lesson: a rose letter on blue in a frame of gold, and a vine in its eye on gold."""
    right, bottom, cx, cy = x + wide, y + high, x + wide * .47, y + high * .475
    band = 6
    plate = Path.rect(x + band, y + band, wide - 2 * band, high - 2 * band)
    frame = paths.subtract(Path.rect(x, y, wide, high), plate)
    bench.gild(frame, x + wide / 2, y + high / 2, .2, 0, (.1, .1))
    eye = Path.ellipse(cx, cy, 68, 86)
    tail = outline(bend((cx + 26, cy + 80), (cx + 66, cy + 66), (cx + 62, cy + 116), (right - 12, cy + 88), step=2), (2, 15, 22, 17, 2))
    body = paths.subtract(paths.union(Path.ellipse(cx, cy, 99, 101), tail), eye)
    bench.gild(eye, cx, cy, .3, 0, (0, 0))
    for column in range(3):
        for row in range(4):
            tile = Path.rect(cx - 70 + column * 47, cy - 88 + row * 44, 47.5, 44.5)
            bench.gild(paths.intersect(tile, eye), cx, cy, .3 + .05 * row, 0, (.05 * ((column * 2 + row * 3) % 5 - 2), .04 * ((column + row * 2) % 3 - 1)))
    bench.lay(paths.subtract(plate, body, eye), BLUE, painting(.05))
    bench.lay(body, ROSE, painting(.12), 2)
    bench.rule(eye, painting(.13), 2)
    bench.rule(plate, painting(.13), 1.6)
    bench.rule(Path.rect(x, y, wide, high), painting(.13), 2)

    # The vine in the eye: half of it drawn, and the same turned about the middle.
    centre = np.array([cx, cy])
    hub, reach = np.array([5, -42]), 33
    out = bend((0, 0), (26, -4), (hub[0] + reach, hub[1] + 26), (hub[0] + reach, hub[1]), step=2)
    angle = np.linspace(0, -math.radians(325), 60)
    coil = hub + np.stack([np.cos(angle), np.sin(angle)], 1) * (reach * (1 - .3 * angle / angle[-1]))[:, None]
    lines = [np.concatenate([out, coil[1:]])]
    line = lines[0]
    sprays = []                                 # where a stalk leaves the vine, the way to its leaf, how large that is, its colour
    for place, (dx, dy), size, colour in ((len(out) + 30, (-17, 11), 27, ROSE), (len(out) * 6 // 10, (15, 2), 25, RED)):
        sprays.append((line[place], line[place] + np.array([dx, dy]) * .55, math.atan2(dy, dx), size, colour))
    stubs = []                                  # and the short hooks between the leaves
    for place, turn in ((len(out) + 3, .9), (len(out) + 12, .8), (len(out) + 21, .8), (len(out) + 40, .8), (len(out) + 12, -.9), (len(out) + 36, -.9), (5, -1)):
        ahead = line[place + 1] - line[place - 1]
        ahead /= np.linalg.norm(ahead)
        side = np.array([-ahead[1], ahead[0]]) * turn
        stubs.append(bend(line[place], line[place] + ahead * 5 + side * 2, line[place] + ahead * 7 + side * 9, step=1))
    end = coil[-1]
    inner = bend(end, end + (coil[-1] - coil[-3]) * 3, hub + (-6, 9), step=1.5)
    lines.append(inner)
    for half in (1, -1):
        for stub in stubs:
            bench.draw(centre + half * stub, 5.2, LINE, painting(.28))
            bench.draw(centre + half * stub, 3, BLUE, painting(.29))
        for line in lines:
            bench.draw(centre + half * line, 7, LINE, painting(.3))
            bench.draw(centre + half * line, 4.8, BLUE, painting(.32))
            bench.trace(centre + half * line, 1.1, whitening(.2))
        turn = 0 if half > 0 else math.pi
        painted_leaf(bench, *(centre + half * inner[-1]), -math.pi / 2 + .5 + turn, 25, RED, .5, "vine")
        for root, foot, angle, size, colour in sprays:
            stalk = bend(centre + half * root, centre + half * foot, step=1)
            bench.draw(stalk, 5.4, LINE, painting(.36))
            bench.draw(stalk, 3.2, BLUE, painting(.37))
            painted_leaf(bench, *(centre + half * foot), angle + turn, size, colour, .55, "vine")
    for spot in ((-49, 50), (49, -50)):
        bench.lay(Path.circle(cx + spot[0], cy + spot[1], 3.6), RED, painting(.5), 1.4)
        bench.dot(cx + spot[0], cy + spot[1], 1, whitening(.5))

    # The white: a line inside every edge, scallops and rings on the broad parts, sprigs in the corners.
    bench.trace(arc(cx, cy, 95, 97, 72, 390), 1.1, whitening(.4))
    bench.trace(arc(cx, cy, 71.5, 89.5, 0, 360), .9, whitening(.45))
    for side in (0, 180):
        for step in range(-5, 6):
            angle = math.radians(side + step * 7.5)
            px, py = cx + 83.5 * math.cos(angle), cy + 94 * math.sin(angle)
            size = 4.6 - abs(step) * .5
            bench.trace(arc(px, py, size, size, 0, 360), .8, whitening(.5 + step * .02))
            bench.dot(px, py, .8, whitening(.6))
        for step in (-1, 1):
            angle = math.radians(side + step * 52)
            px, py = cx + 82 * math.cos(angle), cy + 93.5 * math.sin(angle)
            for spoke in range(4):
                a = angle + spoke * math.pi / 4
                bench.trace([(px - 6 * math.cos(a), py - 6 * math.sin(a)), (px + 6 * math.cos(a), py + 6 * math.sin(a))], (.5, 1, .5), whitening(.62))
    bench.trace(bend((cx + 40, cy + 84), (cx + 66, cy + 80), (cx + 64, cy + 112), (right - 18, cy + 91), step=2), (.6, 1.3, .6), whitening(.66))
    sprig(bench, right - 21, cy + 50, 6, -1, 2.2, whitening(.8))
    for sx, sy in ((1, 1), (-1, 1), (1, -1)):
        corner = np.array([x if sx > 0 else right, y if sy > 0 else bottom], float)
        for inset, reach in ((band + 4, 60), (band + 7.5, 52)):
            bench.trace(corner + np.array([[inset, reach], [inset, inset], [reach, inset]]) * (sx, sy), .9, whitening(.7))
        spot = corner + np.array([24, 24]) * (sx, sy)
        bench.trace(curlicue(*spot, 6.5, sx * sy, math.atan2(-sy, -sx)), (1, .7), whitening(.75))
        for a, b in ((37, 20), (45, 19), (20, 37), (19, 45)):
            bench.dot(*(corner + np.array([a, b]) * (sx, sy)), 1, whitening(.8))


def line_filler(bench: Bench, left: float, right: float, y: float, high: float, pattern: int, share: float):
    """What closes a line that the words leave short: a bar of blue and rose between ends of gold."""
    cap, middle, half = 9, (left + right) / 2, high / 2
    bench.gild(Path.rect(left, y - half, cap, high), left, y, share)
    bench.gild(Path.rect(right - cap, y - half, cap, high), right, y, share)
    a, b = left + cap, right - cap
    paint, done = painting(share), whitening(share)
    if pattern == 0:                                            # two lengths that meet at a ball of gold
        ball = Path.ellipse(middle, y, high * .62, half)
        bench.gild(ball, middle, y, share)
        for start, end, colour in ((a, middle, ROSE), (middle, b, BLUE)):
            bench.lay(paths.subtract(Path.rect(start, y - half, end - start, high), ball), colour, paint, 1.4)
            inner = np.linspace(start + 7, end - 7, 60) + (high * .5 if start == middle else -high * .5) * np.linspace(1 if start == middle else 0, 0 if start == middle else 1, 60)
            swing = np.sin(np.linspace(0, math.pi * max(2, round((end - start) / 17)), 60))
            bench.trace(np.stack([inner, y + swing * half * .4], 1), (.7, 1.2, .7), done)
            for side in (-1, 1):
                bench.trace([(inner[0] - 3, y + side * half * .76), (inner[-1] + 3, y + side * half * .76)], .7, done)
            crests = np.flatnonzero((abs(swing[1:-1]) >= abs(swing[:-2])) & (abs(swing[1:-1]) >= abs(swing[2:]))) + 1
            for crest in crests:
                bench.trace(curlicue(inner[crest] + 1, y - math.copysign(half * .1, swing[crest]), half * .26, int(math.copysign(1, swing[crest])), 0), (.8, .5), done)
    elif pattern == 3:                                          # quatrefoils on squares of the two colours by turns
        count = max(3, round((b - a) / high))
        wide = (b - a) / count
        for index in range(count):
            x = a + (index + .5) * wide
            eye = Path.circle(x, y, 2.6)
            bench.lay(paths.subtract(Path.rect(x - wide / 2, y - half, wide, high), eye), (BLUE, ROSE)[index % 2], paint + index * .02, 1.4)
            bench.gild(eye, x, y, share, 1)
            for turn in range(4):
                angle = turn * math.pi / 2 + (math.pi / 4) * (index % 2)
                frame = np.array([[math.cos(angle), math.sin(angle)], [-math.sin(angle), math.cos(angle)]]) * half
                petal = np.concatenate([bend((.3, 0), (.45, -.42), (.8, -.3), (.8, 0), step=.1), bend((.8, 0), (.8, .3), (.45, .42), (.3, 0), step=.1)])
                bench.trace(petal @ frame + (x, y), .9, done + index * .02)
                bench.dot(*(np.array([.92, .92] if not index % 2 else [1.12, 0]) @ frame * .8 + (x, y)), .8, done + index * .02)
    elif pattern == 1:                                          # leaning lengths, gold between them
        count = max(3, round((b - a) / 34))
        wide = (b - a) / count
        for index in range(count):
            left_x, lean = a + index * wide, wide * .36
            bench.lay(Path.polygon([(left_x, y - half), (left_x + wide * .55, y - half), (left_x + wide * .55 + lean, y + half), (left_x + lean, y + half)]),
                      (BLUE, ROSE)[index % 2], paint, 1.4)
            for spot in (.2, .5, .8):
                bench.trace(bend((left_x + lean * spot + wide * .16, y - half + high * spot + 1.6), (left_x + lean * spot + wide * .4, y - half + high * spot - 1.6), step=1), (.6, 1.2), done)
            gap = Path.polygon([(left_x + wide * .55, y - half), (left_x + wide, y - half), (left_x + wide + min(lean, b - left_x - wide), y + half), (left_x + wide * .55 + lean, y + half)])
            bench.gild(gap, left_x + wide, y, share)
    else:                                                       # teeth of the two colours, that bite across a line of gold
        count = max(4, round((b - a) / 20))
        wide = (b - a) / count
        for index in range(count):
            x0, x1, up = a + index * wide, a + (index + 1) * wide, index % 2
            tooth = [(x0 + 2, y + half - 1), ((x0 + x1) / 2, y - half + 5), (x1 - 2, y + half - 1)]
            other = [(x0 - wide / 2 + 2, y - half + 1), (x0, y + half - 5), (x0 + wide / 2 - 2, y - half + 1)]
            bench.lay(Path.polygon(tooth), BLUE if up else ROSE, paint, 1.3)
            bench.dot((x0 + x1) / 2, y + half * .3, 1, done)
            if index:
                bench.lay(Path.polygon(other), ROSE if up else BLUE, paint, 1.3)
                bench.dot(x0, y - half * .3, 1, done)
            bench.gild(Path.rect(x0, y - half, wide, high), x0, y, share, 0)
    bench.rule(Path.rect(left, y - half, right - left, high), paint, 1.6)


def flower(bench: Bench, kind: int, x: float, y: float, angle: float, size: float, share: float):
    """One of five: a heartsease, a rose of four petals, a strawberry, a columbine and a daisy, in body colour with no line round it."""
    def petal(turn, reach, wide, colour, from_=.1):
        a = angle + turn
        frame = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) * size
        both = np.concatenate([bend((from_, 0), (reach * .5, -wide), (reach * 1.05, -wide * .9), (reach, 0), step=.08),
                               bend((reach, 0), (reach * 1.05, wide * .9), (reach * .5, wide), (from_, 0), step=.08)]) @ frame + (x, y)
        bench.lay(Path.polygon(both), colour, painting(share))
        return frame

    def light(frame, *points):
        bench.trace(bend(*points, step=.08) @ frame + (x, y), (.5, 1, .4), whitening(share))
    if kind == 0:
        petal(-1.57, .75, .22, GREEN)
        for turn, colour, reach, wide in ((-2.45, SKY, .85, .3), (-.7, SKY, .85, .3), (2.6, BLUE, 1, .4), (.55, BLUE, 1, .4), (1.57, BLUE, .95, .38)):
            frame = petal(turn, reach, wide, colour)
            light(frame, (.4, -.08), (.8, -.1))
        bench.gild(Path.circle(x, y, size * .15), x, y, .9, 1)
    elif kind == 1:
        for turn in (0, 1.571, 3.142, 4.712):
            petal(turn + .785, 1.15, .1, GREEN)
        for turn in (0, 1.571, 3.142, 4.712):
            frame = petal(turn, .95, .52, ROSE)
            petal(turn + .16, .84, .24, BLUSH, .3)
            light(frame, (.4, .16), (.86, .16))
        bench.gild(Path.circle(x, y, size * .21), x, y, .9, 1.1)
    elif kind == 2:
        frame = petal(1.57, 1.0, .72, RED, -.35)
        for a, b in ((.0, 0), (.25, -.24), (.25, .24), (.5, 0), (.55, -.3), (.55, .3), (.78, .1)):
            spot = np.array([a, b]) @ frame + (x, y)
            bench.dot(*spot, .85, whitening(share))
        for turn in (-1.57, -2.4, -.75, 2.9, .25):
            petal(turn, .75 if turn == -1.57 else .55, .15, GREEN, -.1)
    elif kind == 3:
        for turn, reach in ((-1.57, 1.05), (-2.25, .95), (-.9, .95)):
            petal(turn, reach, .24, BLUE)
        for turn in (2.75, .4, 2.1, 1.05):
            frame = petal(turn, .95, .22, RED)
            light(frame, (.3, 0), (.8, -.05))
        petal(1.57, .55, .16, GREEN)
        bench.gild(Path.circle(x, y, size * .15), x, y, .9, 1)
    else:
        for index in range(9):
            frame = petal(index * math.tau / 9, .95, .2, (SKY, BLUE)[index % 2])
            light(frame, (.4, 0), (.82, 0))
        bench.gild(Path.circle(x, y, size * .24), x, y, .9, 1.1)


# ---- the writing -----------------------------------------------------------------------------------------------------

class Script:
    """Lines of writing by the colour they are written in, each stroke of the nib at its own moment."""

    def __init__(self):
        self.strokes: dict[str, tuple[list, list]] = {}
        self.dipped = 0

    def line(self, words: str, x: float, y: float, nib: float, start: float, end: float, colour: str | None = None, space: float = 1.35):
        """Writes the words from `x` on, their feet on `y`; with no colour in ink, which pales until the quill is dipped again."""
        total = advance(words, space)
        begun = x
        for word in words.split(" "):
            self.dipped += len(word)
            if self.dipped > 46:
                self.dipped = 0
            strokes = write(word, x, y, nib)
            wide = advance(word) * nib
            for index, stroke in enumerate(strokes):
                wet = self.dipped - len(word) * (1 - index / len(strokes))
                pot = colour or INKS[int(motion.clamp(wet / 46) * (len(INKS) - 1))]
                patches, times = self.strokes.setdefault(pot, ([], []))
                when = start + (end - start) * ((x - begun) + wide * index / len(strokes)) / (total * nib)
                patches += stroke
                times += [when] * len(stroke)
            x += wide + space * nib
        return x - space * nib

    def reels(self) -> list[tuple[str, Reel]]:
        return [(colour, Reel(np.array(patches), np.array(times))) for colour, (patches, times) in self.strokes.items()]


def write_lesson(script: Script, bench: Bench):
    row, share, pattern = 0, 0, 0
    first, last = WRITING
    pace = (last - first - .8) / (LINES - 1)
    for letter, deep, *lines in LESSON:
        for index, words in enumerate(lines):
            y = HEAD + (row + 1) * PITCH - 13
            left = RECTO
            if letter == "Q":
                left += 249
            elif letter and letter != "red" and index < deep:
                left += PITCH + 5
            closes = words.endswith("|")
            words = words.rstrip("|")
            start = first + pace * (row - 1)
            if letter == "red":
                script.line(words, left, y, NIB, last - .8, last, RUBRIC)
            else:
                gaps, spare = words.count(" "), RECTO + MEASURE - left - advance(words) * NIB
                space = 1.35 if closes or not gaps else 1.35 + min(max(spare / NIB / gaps, -.35), .9)
                end = script.line(words, left, y, NIB, start, start + pace, None, space)
                if closes:
                    line_filler(bench, end + 9, RECTO + MEASURE, y - NIB * X / 2, 25, pattern % 4, .3 + .15 * pattern)
                    pattern += 1
            if letter and letter not in ("red", "Q") and not index:
                share += 1
                champie(bench, letter, RECTO, y - NIB * X / 2 - (PITCH - 5) / 2, PITCH - 5, .2 + .2 * share, share % 2 == 0)
            row += 1
    great_initial(bench, RECTO, HEAD + PITCH + 5, 236, 5 * PITCH - 12)


def write_calendar(script: Script, bench: Bench):
    first, last = WRITING
    side = 2 * PITCH - 10
    champie(bench, "k", VERSO, HEAD + 3, side, .1, True)
    champie(bench, "l", VERSO + side + 3, HEAD + 3, side, .2, False)
    left = VERSO + 2 * side + 18
    script.line("^decembre a .xxxj.", left, HEAD + PITCH - 13, 6, last - .8, last - .4, RUBRIC)
    script.line("iours. la lune .xxx.", left, HEAD + 2 * PITCH - 13, 5.7, last - .4, last, RUBRIC)
    top = HEAD + 2 * PITCH + 6
    pitch = (FOOT - top) / 31
    nib = SMALL_NIB
    for day in range(1, 32):
        y = top + day * pitch - 5.5
        when = first + (last - first - .9) * (day - 1) / 31
        number, letter = NUMBERS[day - 1], "gabcdef"[(day + 5) % 7]
        if number != ".":
            script.line(number, VERSO + 2, y, nib, last - 1.4 + day * .02, last - 1.2 + day * .02, SHELL_GOLD)
        if letter == "a":
            champie(bench, "a", VERSO + 61, y - 17, 19, day / 31, day % 2 == 0, False)
        else:
            script.line(letter, VERSO + 66, y, nib, when, when + .05)
        ahead, name = ((6 - day, "no") if day < 6 else (14 - day, "id") if day < 14 else (33 - day, "kl"))
        count = "" if ahead == 1 else ROMAN[ahead]
        words = "^kl" if day == 1 else {"no": "nonas", "id": "idus"}[name] if ahead == 1 else f"{count} {name}"
        script.line(words.replace("^", ""), VERSO + 100, y, nib, when + .05, when + .15)
        feast = FEASTS[day - 1]
        colour = SHELL_GOLD if feast[0] == "*" else (RUBRIC, AZURE)[day % 2]
        late = {SHELL_GOLD: 0, RUBRIC: -2.4, AZURE: -1.2}[colour]
        script.line(feast.lstrip("*"), VERSO + 192, y, nib, last - .5 + late + day * .014, last - .3 + late + day * .014, colour)


def snail(pen: Graphics, x: float, y: float, stretch: float):
    """A snail on a line, going to the right: its foot on `y`, and drawn out by `stretch`, which is about 0 to 1."""
    with pen.state():
        pen.translate(x, y)
        head = 19 + 4 * stretch
        body = Path.from_svg(f"M-21 0 Q-12 -4.5 -6 -6 L7 -6 Q{head - 6} -6 {head - 4} -12 Q{head - 1} -16.5 {head + 3} -13.5 Q{head + 6} -10.5 {head + 1.5} -7 "
                             f"Q{head - 1} -1.5 {head - 7} 0 Z")
        pen.stroke_linejoin("round")
        pen.stroke_linecap("round")
        pen.no_fill()
        pen.stroke(LINE)
        pen.stroke_width(1.1)
        for lean, long in ((2.5, 9), (7, 7.5)):
            tip = head + 2 + lean, -13 - long
            pen.path(Path.polygon([(head + 1.5, -14), tip], closed=False))
            pen.circle(*tip, .8)
        pen.fill("#cdb383")
        pen.path(body)
        pen.fill(ROSE)
        pen.stroke_width(1.5)
        pen.circle(-3, -15.5, 12.5)
        pen.no_stroke()
        turns = np.linspace(0, math.tau * 2.1, 60)
        reach = 12 * (1 - turns / turns[-1]) ** .8
        whorl = np.stack([-3 + reach * np.cos(1.35 - turns), -15.5 + reach * np.sin(1.35 - turns)], 1)
        pen.fill(LINE)
        pen.path(outline(whorl, (1.6, 1.1)))
        pen.fill(WHITE)
        pen.path(outline(np.stack([-3 + (reach[4:-14] - 2.4) * np.cos(1.35 - turns[4:-14]), -15.5 + (reach[4:-14] - 2.4) * np.sin(1.35 - turns[4:-14])], 1), (.4, 1, .4)))


# ---- the opening -----------------------------------------------------------------------------------------------------

def rulings() -> tuple[np.ndarray, np.ndarray]:
    """The ruling of both pages as patches: two uprights the height of the leaf, and the lines the letters stand on."""
    patches, times = [], []

    def rule(ax, ay, bx, by, start, long=.5):
        line = np.linspace((ax, ay), (bx, by), 24)
        patches.append(ribbon(line, (.75, .5, .7)))
        times.append(start + long * np.linspace(0, 1, 23))
    for page, inner, outer in ((VERSO, FOLD - 6, 26), (RECTO, FOLD + 6, WIDTH - 26)):
        for index, x in enumerate((page - 5, page + MEASURE + 5)):
            rule(x, 22, x, HEIGHT - 22, .1 * index)
        for index in range(LINES + 1):
            y = HEAD + index * PITCH
            far = index in (0, 1, LINES - 1, LINES)
            if page == VERSO and 1 < index < LINES:
                continue
            rule(inner if far else (page - 5 if page > FOLD else page + MEASURE + 5), y, outer if far else (page + MEASURE + 5 if page > FOLD else page - 5), y, .3 + .06 * index, .35)
    top = HEAD + 2 * PITCH + 6
    for day in range(1, 31):
        y = top + day * (FOOT - top) / 31
        rule(VERSO - 5, y, VERSO + MEASURE + 5, y, .5 + .035 * day, .25)
    for x in (VERSO + 54, VERSO + 89, VERSO + 182):
        rule(x, top, x, FOOT, 1.2, .3)
    return np.concatenate(patches), np.concatenate(times)


def leaf_tones(places: np.ndarray, tilts: np.ndarray, candle) -> np.ndarray:
    """The one flat tone of each piece of gold, by how it lies to the candle."""
    toward = (np.asarray(candle) - places) / 760
    glint = np.exp(-((tilts - toward) ** 2).sum(1) / .2)
    tone = np.clip(.5 - .09 * np.hypot(*toward.T) + .13 * tilts[:, 0] + .55 * glint, 0, 1) * (len(GOLD) - 1)
    low = np.minimum(tone.astype(int), len(GOLD) - 2)
    return GOLD[low] + (GOLD[low + 1] - GOLD[low]) * (tone - low)[:, None]


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=STILL, duration=34, tags=("ornament", "lettering"))
def book_of_hours():
    clock = use_time()
    script, bench, grown = Script(), Bench(), grow()
    write_lesson(script, bench)
    write_calendar(script, bench)
    script.line("xiiij", WIDTH - 74, 32, 3.4, WRITING[1] - .1, WRITING[1], RUBRIC)

    fork(bench, LEFT_BAR, CROWN, -1, .02)
    fork(bench, RIGHT_BAR, CROWN, -1, .05, (ROSE, BLUE))
    fork(bench, LEFT_BAR, ROOT, 1, .9)
    fork(bench, RIGHT_BAR, ROOT, 1, .95, (ROSE, BLUE))
    twined_bar(bench, (LEFT_BAR + 6, FOOT_BAR), (RIGHT_BAR - 6, FOOT_BAR), 1)
    twined_bar(bench, (LEFT_BAR, CROWN), (LEFT_BAR, ROOT), 0, (-1, FOOT_BAR - CROWN))
    twined_bar(bench, (RIGHT_BAR, CROWN), (RIGHT_BAR, ROOT), 1, (1, FOOT_BAR - CROWN))
    fork(bench, STAFF, CROWN, -1, .02)
    fork(bench, STAFF, ROOT, 1, .8)
    staff(bench, STAFF, CROWN - 2, ROOT + 2)
    for index, (kind, x, y, angle, size, _) in enumerate(grown["flowers"]):
        flower(bench, index % 5, x, y, angle, size, .3 + .6 * index / len(grown["flowers"]))

    ruled = Reel(*rulings())
    reels = script.reels()

    # The leaves of the vine by their kind, in the order the pen comes to them.
    chance = np.random.default_rng(SEED)
    shapes = {kind: [item for item in grown["leaves"] if item[0] == kind] for kind in ("ivy", "bird", "burr", "ball", "bean", "node")}
    leaves = {}
    hairs, hair_times = list(grown["patches"]), list(grown["times"])
    for kind, items in shapes.items():
        form = "ball" if kind == "node" else kind
        items.sort(key=lambda item: item[-1])
        table = np.array([item[1:] for item in items], float)
        if kind == "node":
            table[:, 0] -= table[:, 3] * .5
            table[:, 3] *= 1.25
        leaves[form if kind != "node" else kind] = (leaf(form), table, chance.normal(0, .5, (len(table), 2)))
        for _, x, y, angle, size, time in items:
            if kind != "node":
                patches = placed(whiskers(kind), x, y, angle, size)
                hairs.append(patches)
                hair_times.append(np.full(len(patches), time + .35))
    pen_work = Reel(np.concatenate(hairs), np.concatenate(hair_times))
    gilt_places = np.array([(x, y) for _, x, y, *_ in bench.gold])
    gilt_tilts = np.array([tilt for *_, tilt, _ in bench.gold])

    rules_time = computed(lambda: min(clock(), 2.6))
    writing_time = computed(lambda: min(clock(), WRITING[1] + .2))
    vine_time = computed(lambda: min(clock(), VINE[1] + 1.4))
    paint_time = computed(lambda: motion.clamp(clock(), GILDING[1] - .6, STILL))
    candle = signal((0.0, 0.0))
    held = {"at": None}

    @use_frame
    def carry(frame: Frame):
        """The candle goes slowly to and fro over the opening; a pointer on the page takes it."""
        time = frame.time
        path = WIDTH * (.55 - .5 * math.cos(time * .19)), HEIGHT * (.42 + .3 * math.sin(time * .31))
        target = (frame.pointer.x, frame.pointer.y) if frame.pointer.inside else path
        at = held["at"] or path
        near = 1 - math.exp(-3 * frame.delta) if frame.pointer.inside or math.dist(at, path) > 30 else 1
        held["at"] = at[0] + (target[0] - at[0]) * near, at[1] + (target[1] - at[1]) * near
        if time > GILDING[0]:
            candle.set(held["at"])

    def draw_page(pen: Graphics):
        pen.no_stroke()
        pen.fill(FOLDED)
        pen.rect(FOLD - 5, 0, 10, HEIGHT)
        pen.stroke("#8d7b5c")
        pen.stroke_width(1.2)
        pen.line(FOLD, 0, FOLD, HEIGHT)
        pen.stroke("#b9a888")
        pen.stroke_width(.8)
        for inset in (3.5, 6.5, 9):
            pen.line(inset, 0, inset, HEIGHT)
            pen.line(WIDTH - inset, 0, WIDTH - inset, HEIGHT)
        pen.stroke("#f4eedd")
        pen.stroke_width(1.5)
        for top in (150, 505, 860):                             # the sewing, seen where a gathering is open at its middle
            pen.line(FOLD, top, FOLD, top + 190)
        pen.no_stroke()
        pen.fill("#8d7d62")
        for index in range(LINES + 1):                          # the pricks the ruling was measured from
            for x in (20, WIDTH - 20):
                pen.circle(x, HEAD + index * PITCH, 1)

    def draw_rules(pen: Graphics):
        pen.no_stroke()
        pen.fill(RULING)
        ruled.draw(pen, rules_time())

    def draw_writing(pen: Graphics):
        time = writing_time()
        pen.stroke_width(.5)
        pen.stroke_linejoin("round")
        for colour, reel in reels:
            pen.fill(colour)
            pen.stroke(colour)
            reel.draw(pen, time)

    def draw_gold(pen: Graphics):
        light, time = candle(), clock()
        if time < GILDING[0]:
            return
        pen.stroke_linejoin("round")
        tones = leaf_tones(gilt_places, gilt_tilts, light)
        for (shape, *_, laid), tone in zip(bench.gold, tones):
            if time >= laid:
                pen.no_stroke()
                pen.fill(tuple(tone) if time > laid + .45 else BOLE)
                pen.path(shape)
        for shape, table, tilts in leaves.values():
            x, y, angle, size, laid = table.T
            count = int(np.searchsorted(laid - .35, time, "right"))
            if not count:
                continue
            places, turned_by = table[:count, :2], angle[:count]
            grown_to = np.clip((time - laid[:count] + .35) / .2, .05, 1) * size[:count]
            pen.fill(BOLE)
            pen.stroke(BOLE)
            pen.stroke_width(.07)
            pen.instances(shape, places + tilts[:count] * .7, rotate=turned_by + tilts[:count, 1] * .1, scale=grown_to)
            leafed = int(np.searchsorted(laid - .05, time, "right"))
            if leafed:
                pen.no_stroke()
                pen.instances(shape, places[:leafed], rotate=turned_by[:leafed], scale=size[:leafed] * .97,
                              fill=leaf_tones(places[:leafed], tilts[:leafed], light))

    def draw_vine(pen: Graphics):
        time = vine_time()
        pen.no_stroke()
        pen.fill(LINE)
        pen_work.draw(pen, time)
        pen.no_fill()
        pen.stroke(LINE)
        pen.stroke_linejoin("round")
        pen.stroke_width(1.35)
        for shape, table, _ in leaves.values():
            count = int(np.searchsorted(table[:, 4] + .15, time, "right"))
            if count:
                pen.instances(shape, table[:count, :2], rotate=table[:count, 2], scale=table[:count, 3], stroke_scaling=False)

    def draw_paint(pen: Graphics):
        time = paint_time()
        pen.stroke_linejoin("round")
        for shape, fill, line, width, when in bench.paint:
            if time >= when:
                if fill:
                    pen.fill(fill)
                else:
                    pen.no_fill()
                if line:
                    pen.stroke(line)
                    pen.stroke_width(width)
                else:
                    pen.no_stroke()
                pen.path(shape)
        pen.no_stroke()
        pen.fill(WHITE)
        for shape, when in bench.white:
            if time >= when:
                pen.path(shape)

    def draw_snail(pen: Graphics):
        """On the last line ruled, when the work is done: it goes a little at a time towards the fold, and rests short of it."""
        gone = min(max(0.0, clock() - WHITENING[1] + .8), 40)
        if gone:
            step = gone * .8
            stride = math.floor(step) + motion.ease("sine-in-out")(step % 1)
            with pen.layer(opacity=min(1, gone / .7)):
                snail(pen, 806 + stride * 2.4, FOOT, math.sin(math.pi * (step % 1)))

    whole = dict(position="absolute", inset=0)
    return box(canvas(draw_page, **whole), canvas(draw_rules, **whole), canvas(draw_writing, **whole), canvas(draw_gold, **whole),
               canvas(draw_vine, **whole), canvas(draw_paint, **whole), canvas(draw_snail, **whole), background=VELLUM)
