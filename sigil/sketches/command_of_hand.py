"""A writing master's sheet: the word Aurelia, and round it one line that is a worm, its covering and a fly.

An aurelia was the word for a chrysalis. The sheet is the master's own, written
for an engraver to cut after, and all of it is written: there is no type on it.
It is ruled in lead. A pen cut very broad writes the word in black letter; a lesser one,
cut the same way, comes on at the worm, goes out from it in three great ovals,
winds two scrolls over the word, coils down the aurelia, lies down in three
eights that run beside one another, and climbs to the body of the fly, whose
wings it makes before it goes off by a feeler. A finer pen writes the rest in
round hand. A scholar copies the last line, and everything he is told not to do
is what he does.

What makes each mark. The broad pen lies at one slope and is never turned, so
the way it goes is what makes a full or a hair. The fine one lies level and is
pressed: its slit opens coming down and closes going up. Both carry iron-gall
ink, which goes on pale and wet and turns black in the air; it is thicker where
two strokes cross, gathers along the edges of a stroke and at its foot, for the
desk slopes, and thins out as the pen empties, until it catches only on the
ribs that the mould left in the paper. The great line is struck with one dip,
so it is black at the worm and dry at the fly. In two hundred years the ink
goes brown and stains the paper round it.

EDIT THESE FIRST
  SWINGS: the great line, as the ovals the arm goes round.
  BROAD, FINE, BLUNT: the three pens, as they are cut and as they lie.
  VERSES, RULES, COPY: what is written.
  HOURS: when each piece of it is.
"""

import math
from dataclasses import dataclass, replace
from functools import cache

import numpy as np

from sigil import Frame, Gradient, Graphics, Path, filters, motion, sketch, use_frame, use_time
from sigil.compositor import shader
from sigil.elements import box, canvas
from sigil.signals import signal

WIDTH, HEIGHT = 1900, 1400
INCH = 100                                                   # the sheet is nineteen inches by fourteen
LEFT, RIGHT = 122, 1778

VERSES = [["Wound in one Thread the patient Worm shall lie,", "Till Time unwinds it, and sends forth the Fly;",
           "So from one Stroke, that neither lifts nor stays,", "The Pen draws out its long and winding Ways."],
          ["Full never croſses Full, but each to each", "Gives Answer, fair as far as Arm can reach;",
           "And what seems Maze the Eye may yet unwind:", "One Line it is, and one the Hand and Mind."]]
RULES = ["Hold the Pen full to the Paper, and turn it not: the Nib, lying always one Way, makes its own Fulls and Smalls.",
         "Swing from the Shoulder, Arm and Hand together, and let nothing touch the Paper but the Pen.",
         "Cut every Oval through the Middle, and croſs as square as you can.",
         "Lead no two Strokes through one Point, nor lay one Full over another.",
         "Fill the Whites alike; here crowded, there bare, is a Learner’s Mark.",
         "Come upon the Paper moving, and so go off it; a Pen that stands will blot.",
         "Mend nothing. What is once struck is struck; take a new Sheet."]
COPY = "Let not the Pen be turn’d in the Stroke."
#: When the pen begins each piece of the sheet and when it is done, in seconds.
HOURS = {"word": (.6, 4), "line": (4.4, 14.4), "figures": (15, 19.4), "heading": (19.6, 21.4), "verses": (21.6, 25.6),
         "rules": (25.8, 29.4), "names": (29.6, 31.6), "copy": (31.8, 33.2), "scholar": (33.8, 37.6)}
STANDS, AGES, OLD, AGAIN = 39, 51, 59, 66                    # done, begins to brown, is brown, and a new sheet is taken
PASSES = 42, 50                                              # the pen goes over the great line once more, in the air
DRYING = 2.6


@dataclass(frozen=True)
class Pen:
    """A quill as it is cut and as it is held."""
    full: float                                              # the breadth of its nib
    hair: float                                              # the thickness of its edge
    lies: float                                              # the slope of the nib on the paper, in degrees
    holds: float                                             # how much paper one dip will cover
    pressed: bool = False                                    # a full is got by bearing on it, not by its breadth


BROAD = Pen(8.8, .95, -42, 26000)
FINE = Pen(.20, .034, -12, 2600, pressed=True)               # its full and its hair are shares of the height of an o
BLUNT = Pen(.21, .062, -12, 1500, pressed=True)


# ---- curves

def velocity(theta, phi):
    st, ct, sp, cp = math.sin(theta), math.cos(theta), math.sin(phi), math.cos(phi)
    top = 2 + math.sqrt(2) * (st - sp / 16) * (sp - st / 16) * (ct - cp)
    return min(4.0, max(0.15, top / (3 * (1 + 0.5 * (math.sqrt(5) - 1) * ct + 0.5 * (3 - math.sqrt(5)) * cp))))


def curve(knots, spacing):
    """The curve METAFONT would draw through knots: a place, the heading come in by and, at a corner, that gone out by.

    ``shapes.curve`` draws through places alone; a penman's knot is a place
    and the way the hand is going there, which is what gives an o its shape.
    """
    points = []
    for one, two in zip(knots, knots[1:]):
        (x0, y0), (x1, y1) = one[:2], two[:2]
        out, into = math.radians(one[-1]), math.radians(two[2])
        length, chord = math.hypot(x1 - x0, y1 - y0), math.atan2(y1 - y0, x1 - x0)
        theta = (out - chord + math.pi) % math.tau - math.pi
        phi = (chord - into + math.pi) % math.tau - math.pi
        u, v = velocity(theta, phi) * length, velocity(phi, theta) * length
        t = np.linspace(0, 1, max(4, round(1.25 * length / spacing)), endpoint=False)[:, None]
        a, d = np.array([x0, y0]), np.array([x1, y1])
        b, c = a + u * np.array([math.cos(out), math.sin(out)]), d - v * np.array([math.cos(into), math.sin(into)])
        points.append((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d)
    return np.concatenate([*points, np.array([knots[-1][:2]], dtype=float)])


def ways(points):
    """Which way the line goes at each of its points."""
    along = np.gradient(points, axis=0)
    return along / np.maximum(np.linalg.norm(along, axis=1), 1e-9)[:, None]


def heading(step):
    return math.degrees(math.atan2(step[1], step[0]))


def smooth(values, reach):
    span = int(3 * reach)
    weights = np.exp(-.5 * (np.arange(-span, span + 1) / reach) ** 2)
    return np.convolve(np.pad(values, span, "edge"), weights / weights.sum(), "valid")


def walked(points):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])


def even(points, spacing=2.4):
    along = walked(points)
    at = np.linspace(0, along[-1], round(along[-1] / spacing))
    return np.stack([np.interp(at, along, points[:, axis]) for axis in (0, 1)], axis=1)


def turning(points):
    along = ways(points)
    return np.gradient(np.unwrap(np.arctan2(along[:, 1], along[:, 0])))


# ---- the pen on the paper

@dataclass
class Stroke:
    """What the pen does between one lift and the next: where it goes, how wide the nib stands and how it lies there."""
    points: np.ndarray
    breadth: np.ndarray
    hair: float
    lies: float | np.ndarray                                 # in radians
    drop: float = 0                                          # a dot is the pen set down, and this its radius

    def edges(self):
        """The two sides of the stroke: the nib carried along the points, each of its ends drawing one of them.

        ``brush.nib`` lays such a pen as many dabs of one colour and
        ``brush.ribbon`` a band of a width across its path; here a stroke is
        wanted as a run of quads, each with ink of its own, whose ends are cut
        as the nib lies.
        """
        along = ways(self.points)
        across = np.stack([-along[:, 1], along[:, 0]], axis=1)
        nib = np.stack([np.cos(self.lies), np.sin(self.lies)], axis=-1) * np.ones((len(across), 1))
        # The end of the nib that leads changes over where the pen goes edgeways, and there the two are one.
        side = np.tanh(6 * (across * nib).sum(axis=1))
        tip = nib * (side * self.breadth / 2)[:, None] + across * self.hair / 2
        return self.points + tip, self.points - tip


# ---- black letter, in widths of a stem, y upwards from the line

STEM = 34.0
WORD_AT = 583, 520


def foot(x):
    return [(x - .04, 1.2, -92, -52), (x + .50, .62, -42, 42), (x + 1.15, 1.22, 42)]


def minim(x):
    return [(x - .55, 4.50, -40), (x, 3.95, -52, -88), *foot(x)]


#: How far on the next letter stands, and the strokes, each a run of knots.
BLACK = {
    "u": (4.05, [minim(0), minim(2.0)]),
    "r": (2.75, [minim(0), [(.25, 3.75, 42), (.95, 4.40, 42, -28), (1.70, 4.0, -42)]]),
    "e": (2.85, [[(.0, 3.65, 42), (.80, 4.40, 42, -36), (1.42, 3.72, -62, 222), (.05, 2.45, 222)],
                 [(0, 3.7, -90), *foot(0)[:2], (1.45, 1.5, 42)]]),
    "l": (2.1, [[(-.55, 7.35, -40), (0, 6.8, -52, -88), *foot(0)]]),
    "i": (2.1, [minim(0), [(-.25, 6.2, -42), (.15, 5.82, -42, 42), (.75, 6.4, 42)]]),
    "a": (3.7, [[(-.35, 3.75, 42), (.45, 4.50, 38, -28), (1.6, 3.80, -62, -88), *foot(1.6)],
                [(1.5, 2.85, 222), (.12, 1.85, 226, -85), (.10, 1.3, -88, -50), (.62, .68, -42, 42), (1.35, 1.32, 42)]]),
}
#: The capital: the strokes of the full nib, and the hairs made with its corner.
CAPITAL = [[(-1.7, 5.0, 70), (-.4, 6.75, 28), (1.5, 6.7, -28), (3.6, 5.0, -62), (4.1, 3.6, -86), *foot(4.1)],
           [(1.15, 6.0, -108), (.62, 4.0, -94), (.60, 1.75, -92)],
           [(-1.9, .25, 42), (-.75, 1.35, 6), (.6, .98, -34), (1.35, .42, -42, 42), (2.2, 1.2, 42)]]
CORNER = [[(1.15, 3.33, 8), (2.2, 3.45, -6), (4.0, 3.35, 8)], [(2.10, 6.3, -90), (2.10, 1.0, -90)], [(2.60, 6.2, -90), (2.60, 1.3, -90)]]


def black_letter(x, y):
    nib, lies = STEM / math.cos(math.radians(BROAD.lies)), math.radians(BROAD.lies)

    def struck(knots, breadth):
        points = curve([(x + STEM * a, y - STEM * b, *(-h for h in turns)) for a, b, *turns in knots], 2)
        return Stroke(points, np.full(len(points), breadth), 1.9, lies)
    strokes = [struck(knots, nib) for knots in CAPITAL] + [struck(knots, .8) for knots in CORNER]
    x += STEM * 6.6
    for letter in "urelia":
        advance, parts = BLACK[letter]
        strokes += [struck(knots, nib) for knots in parts]
        x += STEM * advance
    return strokes


# ---- round hand, in heights of an o, y upwards from the line and upright; the slant is given to it after

SLANT = math.tan(math.radians(33))


def turn(x):
    return [(x, .30, -90), (x + .17, 0, 0), (x + .47, .60, 60)]


def arch(x):
    return [(x, .10, 82), (x + .40, 1.0, 0), (x + .60, .70, -90)]


def tail(x):
    return [(x, 1, -90), (x - .02, -.35, -92), (x - .34, -.95, 180), (x - .52, -.76, 90), (x + .02, -.08, 44), (x + .47, .58, 52)]


def stem(x):
    return [(x + .10, 1.86, -94), (x, .95, -88), (x - .34, 0, 180), (x - .62, .22, 84)]


BOWL = [(.55, .84, 118), (.34, 1, 180), (0, .46, -90), (.22, 0, 0), (.60, .66, 70)]
LINK = [(.40, .97, -55), (.62, .80, 0), (.90, .92, 40)]
LOOP = [(.10, 1.05, 66), (.44, 1.70, 82), (.33, 1.88, 180), (.05, 1.35, -94)]
WAVE = [(-.02, 1.32, 108), (.20, 1.84, 22), (.62, 1.88, -8), (1.24, 2.02, 34)]
RISE = [(-.18, 1.42, 88), (.02, 1.88, 0), (.20, 1.55, -88)]

#: How far on the next letter stands, the strokes in the order they are made, and the dots: a place and a radius.
ROUND = {
    "a": (1.24, [BOWL, [(.62, 1, -90), *turn(.62)]], []),
    "b": (.84, [[(0, 1.88, -90), (0, .34, -90), (.21, 0, 0), (.54, .52, 90), (.38, .97, 160)], LINK], []),
    "c": (.72, [[(.52, .82, 90), (.32, 1, 180), (0, .46, -90), (.24, 0, 0), (.62, .60, 58)]], [(.49, .83, .07)]),
    "d": (1.24, [BOWL, [(.62, 1.88, -90), *turn(.62)]], []),
    "e": (.74, [[(.02, .40, 20), (.47, .78, 80), (.31, 1, 180), (0, .46, -90), (.24, 0, 0), (.64, .60, 58)]], []),
    "f": (.60, [[*LOOP, (0, .4, -90), (0, -.88, -90)], [(-.20, .99, 4), (.40, 1.02, 2)]], []),
    "g": (1.24, [BOWL, tail(.62)], []),
    "h": (1.22, [[(0, 1.88, -90), (0, 0, -90)], [*arch(0), *turn(.60)]], []),
    "i": (.62, [[(0, 1, -90), *turn(0)]], [(0, 1.46, .08)]),
    "k": (1.10, [[(0, 1.88, -90), (0, 0, -90)], [(0, .2, 78), (.36, 1.0, 0), (.50, .80, -95), (.16, .52, 185)],
                 [(.16, .52, 15), (.42, .30, -88), (.58, 0, 0), (.90, .60, 60)]], []),
    "l": (.62, [[(0, 1.88, -90), *turn(0)]], []),
    "m": (1.82, [[(0, 1, -90), (0, 0, -90)], [*arch(0), (.60, 0, -90)], [*arch(.60), *turn(1.20)]], []),
    "n": (1.22, [[(0, 1, -90), (0, 0, -90)], [*arch(0), *turn(.60)]], []),
    "o": (.86, [[(.40, .98, 165), (.30, 1, 182), (0, .47, -90), (.25, 0, 0), (.58, .54, 90), (.33, 1, 180)], LINK], []),
    "p": (1.22, [[(-.20, .72, 58), (0, 1.12, 62)], [(0, 1.12, -90), (0, -.88, -90)], [*arch(0), *turn(.60)]], []),
    "q": (1.26, [BOWL, [(.62, 1, -90), (.62, -.85, -90)], [(.62, .1, 70), (.98, .62, 58)]], []),
    "r": (.66, [[(0, 1, -90), (0, 0, -90)], [(0, .15, 82), (.34, 1.0, 12), (.50, .90, -40)]], [(.47, .90, .07)]),
    "s": (.78, [[(-.10, .30, 48), (.36, 1.12, 62)], [(.36, 1.12, -98), (.45, .52, -76), (.24, 0, 180), (.05, .10, 120)],
                [(.20, 0, 0), (.66, .60, 60)]], [(.07, .14, .07)]),
    "ſ": (.56, [[*LOOP, (0, .1, -91), (-.34, -.95, 180), (-.52, -.76, 90), (0, -.06, 44), (.46, .60, 52)]], []),
    "t": (.62, [[(0, 1.38, -90), *turn(0)], [(-.20, .99, 4), (.32, 1.02, 2)]], []),
    "u": (1.24, [[(0, 1, -90), *turn(0)], [(.62, 1, -90), *turn(.62)]], []),
    "v": (.96, [[(-.16, .76, 62), (.04, 1, 0), (.15, .74, -90), (.15, .34, -90), (.34, 0, 0), (.66, .56, 90), (.50, .98, 165)],
                [(.52, .97, -55), (.72, .82, 0), (.98, .92, 40)]], []),
    "w": (1.44, [[(-.16, .74, 60), (0, .98, 0), (.03, .7, -90), (.03, .30, -90), (.20, 0, 0), (.58, .74, 72)],
                 [(.60, 1, -90), (.60, .32, -90), (.79, 0, 0), (1.11, .56, 90), (.96, .98, 165)],
                 [(.98, .97, -55), (1.18, .82, 0), (1.46, .92, 40)]], []),
    "x": (1.0, [[(-.02, .84, 80), (.13, 1, 0), (.30, .7, -88), (.34, .3, -88), (.52, 0, 0), (.82, .60, 60)],
                [(.70, .86, 90), (.58, .98, 180), (.32, .5, -112), (.08, 0, 180), (-.06, .12, 90)]], [(.68, .87, .07), (-.04, .13, .07)]),
    "y": (1.24, [[(0, 1, -90), (0, .30, -90), (.17, 0, 0), (.62, .80, 64)], tail(.62)], []),
    "z": (.92, [[(-.04, .76, 70), (.12, 1.0, 0), (.34, .92, -12), (.62, 1.02, 30)], [(.62, 1.02, -132), (0, 0, -132)],
                [(0, 0, 60), (.18, .13, 0), (.44, 0, -10), (.84, .60, 60)]], []),
    "A": (1.76, [[(.26, .52, 90), (.06, .60, 200), (-.10, .28, -90), (.18, 0, 0), (.76, 1.0, 68), (1.16, 1.88, 74)],
                 [(1.16, 1.88, -90), *turn(1.16)], [(.54, .60, 40), (.84, .72, -8), (1.26, .84, 30)]], []),
    "C": (.98, [[(.80, 1.5, 100), (.58, 1.90, 180), (0, .74, -90), (.36, 0, 0), (.88, .60, 56)]], [(.80, 1.54, .085)]),
    "D": (1.26, [[(.44, 1.72, -95), (.32, .8, -90), (.0, 0, 180), (-.24, .13, 80), (.12, .19, -14), (.52, 0, 0), (1.10, .95, 90),
                  (.52, 1.92, 180), (-.04, 1.50, -90), (.16, 1.24, 10)]], []),
    "E": (.98, [[(.80, 1.56, 90), (.58, 1.90, 180), (.24, 1.46, -90), (.56, 1.02, 0)],
                [(.56, 1.02, 180), (0, .48, -90), (.34, 0, 0), (.88, .60, 56)]], [(.80, 1.60, .08)]),
    "F": (1.02, [stem(.62), WAVE, [(.38, .96, -12), (.66, .98, 12), (.88, 1.10, 50)]], [(.05, .23, .085), (.02, 1.33, .06)]),
    "G": (1.14, [[(.84, 1.54, 90), (.60, 1.90, 180), (0, 1.02, -90), (.32, .52, 0), (.80, 1.10, 82)],
                 [(.80, 1.10, -90), (.74, .45, -92), (.40, 0, 180), (.10, .22, 86)]], [(.84, 1.58, .085), (.13, .22, .085)]),
    "H": (1.48, [[(-.08, 1.30, 112), (.10, 1.80, 34), (.34, 1.84, -72), (.28, 1.0, -90), (-.04, 0, 180), (-.30, .20, 84)],
                 [(1.26, 1.70, 100), (1.10, 1.90, 180), (.90, 1.4, -90), (.86, .32, -90), (1.03, 0, 0), (1.33, .60, 60)],
                 [(.28, .90, 8), (.87, 1.0, 8)]], [(-.26, .22, .08), (1.24, 1.72, .08)]),
    "I": (.96, [stem(.62), [(.02, 1.20, 120), (.08, 1.64, 52), (.40, 1.72, -8), (.72, 1.86, 40)]], [(.05, .23, .085)]),
    "L": (1.10, [[(.30, 1.42, 170), (.16, 1.60, 90), (.48, 1.92, 0), (.60, 1.62, -96), (.42, .75, -92), (.06, .0, 180),
                  (-.18, .13, 84), (.06, .23, 0), (.56, 0, -8), (1.04, .50, 58)]], []),
    "M": (1.84, [[(-.14, .22, -80), (.06, 0, 0), (.42, .95, 74), (.62, 1.88, 80)], [(.62, 1.88, -88), (.66, 0, -88)],
                 [(.66, 0, 72), (1.22, 1.88, 78)], [(1.22, 1.88, -90), *turn(1.22)]], [(-.11, .22, .085)]),
    "N": (1.42, [[(-.14, .22, -80), (.06, 0, 0), (.44, 1.0, 76), (.60, 1.88, 82)], [(.60, 1.88, -84), (.88, 0, -84)],
                 [(.88, 0, 80), (1.10, 1.50, 80), (1.32, 1.90, 0), (1.44, 1.76, -80)]], [(-.11, .22, .085), (1.41, 1.77, .085)]),
    "O": (1.24, [[(.84, 1.82, 158), (.62, 1.90, 180), (0, .84, -90), (.40, 0, 0), (1.02, 1.05, 90), (.62, 1.90, 180), (.26, 1.40, -92)]], []),
    "P": (1.10, [[(.40, 1.72, -95), (.30, .8, -90), (.0, 0, 180), (-.26, .12, 80), (.02, .20, 0), (.5, .0, -8)],
                 [(.06, .98, 160), (-.20, 1.28, 90), (.40, 1.93, 0), (.98, 1.46, -90), (.40, .90, 190)]], []),
    "S": (.94, [[(.44, .98, 52), (.86, 1.66, 88), (.66, 1.90, 180), (.36, 1.50, -90), (.52, .95, -72), (.50, .40, -96),
                 (.12, 0, 180), (-.16, .22, 84)]], [(-.12, .22, .085)]),
    "T": (1.06, [stem(.62), WAVE], [(.05, .23, .085), (.02, 1.33, .06)]),
    "U": (1.52, [[*RISE[:2], (.18, 1.5, -90), (.16, .45, -90), (.42, 0, 0), (.90, .9, 80)], [(.92, 1.88, -90), *turn(.92)]], []),
    "V": (1.02, [[*RISE, (.26, 0, -88)], [(.26, 0, 72), (.62, 1.35, 78), (.88, 1.90, 0), (1.0, 1.76, -80)]], [(.97, 1.77, .085)]),
    "W": (1.54, [[*RISE, (.24, 0, -88)], [(.24, 0, 70), (.82, 1.88, 78)], [(.82, 1.88, -88), (.86, 0, -88)],
                 [(.86, 0, 72), (1.22, 1.35, 78), (1.48, 1.90, 0), (1.60, 1.76, -80)]], [(1.57, 1.77, .085)]),
    "0": (.84, [[(.30, 1.30, 180), (0, .62, -90), (.24, 0, 0), (.54, .68, 90), (.30, 1.30, 180)]], []),
    "1": (.60, [[(-.18, .98, 45), (.05, 1.30, 60)], [(.05, 1.30, -90), (.05, 0, -90)]], []),
    "2": (.88, [[(.02, 1.02, 90), (.28, 1.32, 0), (.52, 1.0, -90), (0, 0, -132)], [(0, 0, 55), (.18, .12, 0), (.44, 0, -8), (.62, .24, 75)]],
          [(.06, 1.03, .08)]),
    "3": (.82, [[(.04, 1.10, 90), (.28, 1.32, 0), (.50, 1.04, -90), (.20, .74, 190)], [(.20, .74, 0), (.54, .38, -90), (.22, 0, 180), (0, .22, 90)]],
          [(.07, 1.08, .075), (.04, .22, .08)]),
    "4": (.88, [[(.44, 1.32, -118), (0, .38, -128)], [(0, .38, 0), (.66, .38, 0)], [(.46, .85, -90), (.46, -.12, -90)]], []),
    "5": (.82, [[(.12, 1.28, -92), (.07, .74, -92)], [(.07, .74, 45), (.28, .84, 0), (.52, .42, -90), (.20, 0, 180), (0, .20, 90)],
                [(.12, 1.28, 0), (.56, 1.36, 20)]], [(.04, .20, .08)]),
    "6": (.84, [[(.54, 1.36, 185), (0, .48, -90), (.26, 0, 0), (.52, .40, 90), (.28, .76, 180), (.02, .46, -92)]], []),
    "7": (.78, [[(0, 1.12, 80), (.14, 1.30, 0), (.36, 1.24, -8), (.60, 1.32, 40)], [(.60, 1.32, -122), (.18, -.10, -94)]], []),
    "8": (.86, [[(.52, 1.10, 90), (.32, 1.32, 180), (.10, 1.04, -90), (.48, .34, -90), (.24, 0, 180), (0, .32, 90), (.52, 1.10, 72)]], []),
    "9": (.86, [[(.50, .96, 90), (.28, 1.32, 180), (0, .92, -90), (.20, .56, 0), (.50, .98, 80)], [(.50, 1.0, -90), (.06, -.10, -150)]], []),
    "&": (1.15, [[(.90, .80, -86), (.56, .16, 214), (.24, 0, 180), (0, .28, 90), (.46, .98, 58), (.42, 1.32, 180), (.24, 1.06, -90),
                  (.62, .14, -66), (.96, .10, 50)]], []),
    "/": (.50, [[(0, -.1, 66), (.30, 1.35, 66)]], []),
    ",": (.40, [[(.10, .06, -70), (.02, -.22, -120)]], [(.06, .06, .08)]),
    ".": (.40, [], [(.06, .06, .08)]),
    ";": (.42, [[(.10, .06, -70), (.02, -.22, -120)]], [(.06, .06, .08), (.06, .72, .08)]),
    ":": (.42, [], [(.06, .06, .08), (.06, .72, .08)]),
    "’": (.26, [[(.06, 1.66, -70), (-.02, 1.40, -120)]], [(.02, 1.66, .075)]),
    " ": (.68, [], []),
}


def measure(words, wide=1.1):
    """How long words are, in heights of an o."""
    return sum(ROUND[letter][0] * wide for letter in words)


@cache
def formed(letter):
    """A letter's strokes, upright, and how hard each is pressed at every point."""
    formed = []
    for knots in ROUND[letter][1]:
        points = curve(knots, 1 / 12)
        leant = ways(np.stack([points[:, 0] + SLANT * points[:, 1], -points[:, 1]], axis=1))
        press = np.clip((leant @ (-math.sin(math.radians(33)), math.cos(math.radians(33))) - .30) / .55, 0, 1)
        # A wave that lies along is struck by leaning on it, since the hand does not come down there.
        press = .6 * np.sin(np.linspace(0, math.pi, len(points))) ** 1.5 if knots is WAVE else press ** 2 * (3 - 2 * press)
        formed.append((points, np.clip(smooth(press, 1.6), 0, 1)))
    return formed


def round_hand(words, x, y, size, pen=FINE, wide=1.1, chance=None):
    """Words in round hand from a place on the line, by a master, whose letters are never twice quite the same."""
    chance = chance or np.random.default_rng(len(words))
    strokes, at = [], 0.0
    for letter in words:
        rise, grown, leans = chance.normal(0, .012, 3)
        lean = SLANT * (1 + leans)
        for points, press in formed(letter):
            across, up = points[:, 0] * wide, points[:, 1] * (1 + grown) + rise
            strokes.append(Stroke(np.stack([x + size * (at + across + lean * up), y - size * up], axis=1),
                                  pen.full * size * press, max(.62, pen.hair * size), math.radians(pen.lies)))
        for across, up, radius in ROUND[letter][2]:
            strokes.append(Stroke(np.array([[x + size * (at + across * wide + lean * up), y - size * up]]), np.zeros(1), 0, 0, radius * size))
        at += ROUND[letter][0] * wide
    return strokes


def copied(words, x, y, size, width):
    """The same line by a scholar: he draws the letters, turns the pen, goes heavily, and runs out of room."""
    chance = np.random.default_rng(23)
    strokes, at, lies, share = [], 0.0, 0.0, 0.0
    plan = np.linspace(1.24, .84, len(words))                # what he gives each letter, before he has seen how far the line will go
    plan *= width / size / sum(ROUND[letter][0] * wide for letter, wide in zip(words, plan))
    for index, letter in enumerate(words):
        wide, share = plan[index], index / len(words)
        lies += chance.normal(0, 13) - .25 * lies
        lean = SLANT * (.80 + chance.normal(0, .13))
        rise, grown = .09 * math.sin(index * .55) - .10 * share + chance.normal(0, .03), chance.normal(-.04 * share, .06)
        for points, press in formed(letter):
            count = len(points)
            across, up = points[:, 0] * wide * (1 + chance.normal(0, .05)), points[:, 1] * (1 + grown) + rise
            shake = np.stack([smooth(chance.normal(0, .055, count), 2.2), smooth(chance.normal(0, .055, count), 2.2)], axis=1)
            line = np.stack([at + across + lean * up, up], axis=1) + shake + chance.normal(0, .025, 2)
            heavy = np.clip(press * chance.uniform(.55, 1.25) + chance.uniform(0, .16), 0, 1.2)
            strokes.append(Stroke(np.stack([x + size * line[:, 0], y - size * line[:, 1]], axis=1), BLUNT.full * size * heavy,
                                  BLUNT.hair * size, math.radians(BLUNT.lies + lies)))
        for across, up, radius in ROUND[letter][2]:
            place = np.array([[x + size * (at + across * wide + lean * up), y - size * (up + rise)]]) + chance.normal(0, .05, 2) * size
            strokes.append(Stroke(place, np.zeros(1), 0, 0, radius * size * chance.uniform(1, 1.5)))
        at += ROUND[letter][0] * wide
    return strokes


# ---- the arm: ovals that roll into one another

def on(oval, angle):
    """The place on an oval at an angle, and the way there with the angle growing."""
    x, y, across, down, tilt = oval
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    a, b, u, v = across * math.cos(angle), down * math.sin(angle), -across * math.sin(angle), down * math.cos(angle)
    return np.array([x + a * c - b * s, y + a * s + b * c]), np.array([u * c - v * s, u * s + v * c])


def labour(points):
    """How hard a line is to swing: how much it bends, and still more how suddenly; the same at any size."""
    step = np.diff(points, axis=0)
    length = np.maximum(np.linalg.norm(step, axis=1), 1e-6)
    bend = np.diff(np.unwrap(np.arctan2(step[:, 1], step[:, 0]))) / ((length[1:] + length[:-1]) / 2)
    return (np.diff(bend) ** 2 / length[2:]).sum() * length.sum() ** 3 / 40 + (bend ** 2 * length[1:]).sum() * length.sum()


def crossing(one, sense, other, other_sense):
    """At what angle the arm leaves one oval and meets the next, for the S between them to be the easiest."""
    best = math.inf, 0, 0
    for leave in np.radians(np.arange(0, 360, 12)):
        for meet in np.radians(np.arange(0, 360, 12)):
            (start, away), (end, into) = on(one, leave), on(other, meet)
            away, into, across = away * sense, into * other_sense, end - start
            reach = math.hypot(*across)
            if min(away @ across / math.hypot(*away), into @ across / math.hypot(*into)) < .35 * reach:
                continue
            link = curve([(*start, heading(away)), (*end, heading(into))], reach / 14)
            before = [on(one, leave - sense * t)[0] for t in (.36, .27, .18, .09)]
            after = [on(other, meet + other_sense * t)[0] for t in (.09, .18, .27, .36)]
            best = min(best, (labour(np.concatenate([before, link, after])), leave, meet))
    return best[1:]


def between(rows, share):
    """The oval at each share of the way through a list of them, by Catmull and Rom's cubic."""
    rows = np.array(rows, dtype=float)
    if len(rows) == 1:
        return np.repeat(rows, len(share), axis=0)
    padded = np.concatenate([2 * rows[:1] - rows[1:2], rows, 2 * rows[-1:] - rows[-2:-1]])
    place = np.clip(share, 0, 1) * (len(rows) - 1)
    first = np.minimum(place.astype(int), len(rows) - 2)
    t = (place - first)[:, None]
    a, b, c, d = (padded[first + i] for i in range(4))
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


def swung(groups, start, end):
    """One line through ovals. A group is the way it turns, how often more than it must, and its ovals in order."""
    links = [crossing(one[2][-1], one[0], two[2][0], two[0]) for one, two in zip(groups, groups[1:])]
    pieces, entry = [], math.radians(start)
    for index, (sense, laps, ovals) in enumerate(groups):
        leave = links[index][0] if index < len(links) else math.radians(end)
        turned = ((leave - entry) * sense) % math.tau + math.tau * laps
        size = np.mean([oval[2:4] for oval in ovals])
        share = np.linspace(0, 1, max(16, round(turned * size / 2.5), round(turned / .1)))
        x, y, across, down, tilt = between(ovals, share).T
        angle, tilt = entry + sense * turned * share, np.radians(tilt)
        a, b = across * np.cos(angle), down * np.sin(angle)
        round_it = np.stack([x + a * np.cos(tilt) - b * np.sin(tilt), y + a * np.sin(tilt) + b * np.cos(tilt)], axis=1)
        if pieces:
            last = pieces[-1]
            pieces.append(curve([(*last[-1], heading(last[-1] - last[-2])), (*round_it[0], heading(round_it[1] - round_it[0]))], 2.5)[1:-1])
        pieces.append(round_it)
        entry = links[index][1] if index < len(links) else 0
    return np.concatenate(pieces)


WORM = [(244 + 20 * i, 418 - 34 * math.sin(math.pi * i / 8), 9 + 12 * math.sin(math.pi * (.1 + .8 * i / 8)),
         14 + 19 * math.sin(math.pi * (.1 + .8 * i / 8)), 12) for i in range(9)]
AURELIA = [(1488 + 5 * math.sin(i), 318 + 37.5 * i, across, max(across * .35, 9), -9)
           for i, across in enumerate((20, 46, 62, 68, 64, 53, 38, 23, 14))]
FLY = 1702, 352, 156, -14                                    # the middle of its body, its size and how far it leans
BODY = [(FLY[0] + 26 * (1 - i / 7), FLY[1] + 14 + 66 * (1 - i / 7), 4 + 9 * math.sin(math.pi * (.1 + .55 * i / 7)),
         2.5 + 3.5 * math.sin(math.pi * (.1 + .6 * i / 7)), -8) for i in range(8)]
#: Each group turns one way: with the sun or against it, how often more than it must, and its ovals, as a middle, two radii and a tilt.
SWINGS = [
    (1, 9, [*WORM, (392, 428, 48, 42, 0), (324, 420, 162, 110, 22), (314, 402, 188, 142, 19), (292, 412, 221, 194, 17), (380, 378, 290, 270, 6)]),
    (-1, 3, [(960, 160, 270, 98, 5), (944, 170, 206, 74, 5), (965, 172, 152, 54, 5), (925, 182, 96, 34, 5), (940, 186, 50, 18, 5)]),
    (1, 2, [(1278, 160, 214, 104, 5), (1262, 172, 156, 74, 5), (1290, 176, 104, 48, 5), (1262, 186, 56, 26, 5)]),
    (-1, 0, [(1440, 196, 40, 26, 0)]),
    (1, 0, [(1520, 146, 104, 86, 10)]),
    (-1, 12, AURELIA),
    (1, 0, [(1352, 704, 80, 38, 8)]), (-1, 0, [(850, 702, 176, 88, 8)]),
    (1, 0, [(1336, 712, 124, 60, 8)]), (-1, 0, [(840, 704, 126, 58, 8)]),
    (1, 0, [(1320, 712, 172, 90, 8)]), (-1, 0, [(830, 706, 76, 30, 8)]),
    (1, 0, [(1396, 704, 190, 106, 8)]),
    (-1, 0, [(1654, 680, 118, 140, 0)]),
    (-1, 8, BODY),
]
#: The fly over its body, in its own size: each place, the way the pen goes there and how full it is let be.
WINGS = [
    (.02, .02, 40, .3), (.50, .64, 48, 1), (.94, .98, 10, 1), (1.08, .82, -92, 1), (.92, .40, -118, .9), (.50, .14, 196, .6), (.12, .10, 170, .3),
    (.18, .15, 40, .3), (.50, .42, 38, .6), (.80, .60, -20, .7), (.80, .46, -120, .6), (.54, .22, 208, .4), (.10, .05, 215, .2),
    (-.10, .06, 150, .2), (-.40, .62, 112, .8), (-.60, .86, 180, 1), (-.80, .54, -88, 1), (-.46, .10, -28, .5), (-.10, .02, -10, .1),
    (-.05, .12, 110, .1), (-.38, .46, 124, .5), (-.56, .52, -120, .5), (-.40, .22, -40, .3), (.02, -.04, -36, .1),
    (.40, -.16, 0, .6), (.84, -.46, -88, 1), (.52, -.82, 185, 1), (.20, -.44, 112, .5), (.10, -.10, 74, .2), (.20, -.08, -16, .2),
    (.56, -.30, -60, .5), (.46, -.52, -170, .6), (.24, -.30, 122, .4), (.0, -.06, 150, .1),
    (-.34, -.14, 192, .5), (-.62, -.44, -90, 1), (-.40, -.70, 0, 1), (-.16, -.36, 78, .4), (-.03, .06, 72, .1),
    (-.09, .50, 108, .1), (-.23, .74, 150, .2), (-.27, .67, -60, .1), (-.11, .48, -72, .1), (.01, .14, -40, .1), (.05, .20, 80, .1),
    (.10, .60, 80, .15), (.28, .82, 0, .3), (.32, .70, 215, .1)]


def struck_line():
    """The whole line, and how full the hand lets each point of it be."""
    line = swung(SWINGS, 200, -60)
    x, y, size, lean = FLY
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    knots = [(*line[-1], heading(line[-1] - line[-2])),
             *((x + size * (u * c + v * s), y - size * (v * c - u * s), lean - way) for u, v, way, _ in WINGS)]
    fly = curve(knots, 2)
    points = even(np.concatenate([line, fly[1:]]))
    begins = walked(line)[-1]
    # An arm has weight, so no bend begins at once; tight work is left to the fingers.
    radius = 1 / np.maximum(smooth(np.abs(turning(points)) / 2.4, 12), 1e-4)
    place = np.arange(len(points)) * 2.4
    free = smooth(np.clip((radius - 38) / 40, 0, 1), 10) * np.clip(np.minimum(place, begins - place) / 60, 0, 1)
    for axis in (0, 1):
        points[:, axis] += (smooth(points[:, axis], 8.3) - points[:, axis]) * free
    bear = smooth(np.clip(radius / 110, .1, 1) ** .5, 14)
    knot_at = begins + walked(np.array([knot[:2] for knot in knots])) / walked(np.array([knot[:2] for knot in knots]))[-1] * (place[-1] - begins)
    winged = np.interp(place, knot_at[1:], [knot[3] for knot in WINGS])
    bear = np.where(place > begins, .72 * smooth(winged, 6), bear)
    # The hand is let go lighter wherever the pen runs along its own edge, which is what makes a hair fine.
    along = ways(points)
    lie = np.abs(along[:, 0] * math.sin(math.radians(BROAD.lies)) - along[:, 1] * math.cos(math.radians(BROAD.lies)))
    return Stroke(points, BROAD.full * bear * lie ** 1.1, BROAD.hair, math.radians(BROAD.lies))


def turns(points):
    """How often a line goes about with the sun, and how often against it."""
    turned = np.diff(np.unwrap(np.arctan2(*np.diff(points, axis=0).T[::-1]))) / math.tau
    return round(turned[turned > 0].sum()), round(-turned[turned < 0].sum())


def crossings(points, run=32):
    """The steps of a line that cross one another, in pairs: every step against every other, but run against run by the rooms they fill."""
    starts, steps = points[:-1], np.diff(points, axis=0)
    rooms = np.arange(0, len(steps), run)
    low = np.array([points[r:r + run + 1].min(axis=0) for r in rooms])
    high = np.array([points[r:r + run + 1].max(axis=0) for r in rooms])
    met = np.triu((low[:, None] <= high[None]).all(axis=2) & (high[:, None] >= low[None]).all(axis=2))
    pairs = []
    for i, j in rooms[np.argwhere(met)]:
        p, r, q, s = starts[i:i + run, None], steps[i:i + run, None], starts[None, j:j + run], steps[None, j:j + run]
        area = r[..., 0] * s[..., 1] - r[..., 1] * s[..., 0]
        area = np.where(area == 0, np.inf, area)
        gap = q - p
        t, u = (gap[..., 0] * s[..., 1] - gap[..., 1] * s[..., 0]) / area, (gap[..., 0] * r[..., 1] - gap[..., 1] * r[..., 0]) / area
        pairs.append(np.argwhere((t >= 0) & (t < 1) & (u >= 0) & (u < 1)) + (i, j))
    pairs = np.concatenate(pairs)
    return pairs[pairs[:, 1] - pairs[:, 0] > 1]


RUN = 5


def parted(pairs, count):
    """The drawing that every piece of a line is laid in, so that where it crosses itself the two are never in the same one."""
    channel, crosses = np.zeros(count // RUN + 1, dtype=int), {}
    for one, other in pairs // RUN:
        # The pieces beside a crossing lie over it too, where the strokes are broad.
        for near in range(-2, 3):
            crosses.setdefault(other + near, set()).update(range(one - 2, one + 3))
    for piece in range(len(channel)):
        met = [channel[at] for at in crosses.get(piece, ()) if at < piece]
        channel[piece] = 1 - round(sum(met) / len(met)) if met else channel[piece - 1]
    return channel


# ---- the figures to be practised

FIGURES_Y, NAMES_Y = 1144, 1213


def struck(points, full, hair=.8, taper=14):
    """A line struck by the broad pen's way of lying, that comes on moving and goes off moving."""
    points = even(points, 2)
    along, place = ways(points), walked(points)
    lie = np.abs(along[:, 0] * math.sin(math.radians(BROAD.lies)) - along[:, 1] * math.cos(math.radians(BROAD.lies)))
    ends = np.clip(np.minimum(place, place[-1] - place) / min(taper, place[-1] / 3), 0, 1)
    return Stroke(points, full * lie ** 1.1 * ends, hair, math.radians(BROAD.lies))


def comma(x, y, size):
    """The fat little wave that stands in a white."""
    return struck(curve([(x - size, y + .30 * size, -62), (x - .45 * size, y - .22 * size, 8), (x + .45 * size, y + .22 * size, 8),
                         (x + size, y - .30 * size, -62)], 1), 9, taper=4)


def figures():
    """Each figure: the middle of its name, the name, and its strokes."""
    y = FIGURES_Y
    direct = swung([(1, 5, [(222, y, 98, 47, -15), (222, y, 62, 28, -15), (222, y, 22, 8, -15)])], 170, 200)
    back = swung([(-1, 4, [(402, y + 2, 64, 36, 14), (402, y + 2, 40, 21, 14), (402, y + 2, 14, 6, 14)])], 10, -20)
    screw = swung([(1, 10, [(502, y + 14, 8, 14, 20), (548, y + 4, 15, 30, 20), (606, y - 2, 21, 44, 20),
                       (660, y + 4, 15, 30, 20), (700, y + 12, 7, 13, 20)])], 180, -20)
    column = swung([(-1, 9, [(784 + 2 * math.sin(i), y - 46 + 13.2 * i, across, max(3, across * .3), -8)
                             for i, across in enumerate((6, 24, 35, 38, 33, 24, 13, 5))])], 200, 0)
    volute = swung([(1, 3, [(882, y + 4, 5, 4, 0), (884, y + 3, 26, 20, 4), (892, y, 50, 40, 6)]),
                    (-1, 3, [(992, y + 2, 50, 40, 6), (998, y + 2, 26, 20, 4), (1000, y, 5, 4, 0)])], 0, 180)
    eight = swung([(-1, 0, [(1116, y - 2, 46, 42, 6)]), (1, 0, [(1240, y - 6, 34, 24, 6)]), (-1, 0, [(1114, y - 1, 34, 28, 6)]),
                   (1, 0, [(1238, y, 46, 36, 6)]), (-1, 0, [(1112, y, 21, 13, 6)]), (1, 0, [(1236, y + 1, 58, 48, 6)])], -30, 100)
    great = curve([(1322, y + 26, -84), (1386, y - 32, 0), (1458, y + 8, 40), (1514, y + 44, 0), (1556, y - 26, -80)], 2)
    beside = [curve([(1350, y + 24, -84), (1390, y - 16, 0), (1452, y + 22, 40), (1500, y + 50, 14)], 2),
              curve([(1420, y - 46, 20), (1464, y - 9, 42), (1504, y + 24, 0), (1537, y - 20, -80)], 2)]
    spokes = [np.array([1704, y]) + np.array([math.cos(a), math.sin(a)]) * np.linspace(17, 50, 24)[:, None]
              for a in np.arange(24) * math.tau / 24]
    return [(222, "Oval direct", [struck(direct, 6)]), (402, "Oval reverse", [struck(back, 4.6)]),
            (602, "Screw, or Worm", [struck(screw, 4.6)]), (784, "Column, or Aurelia", [struck(column, 3.6)]),
            (940, "Volute, in & out", [struck(volute, 6)]), (1176, "Eight, laid down", [struck(eight, 5.4)]),
            (1460, "The great Stroke", [struck(great, 15, 1), *(struck(line, 2, .7) for line in beside)]),
            (1590, "Commas", [comma(1604, y - 28, 13), comma(1596, y, 17), comma(1604, y + 30, 13)]),
            (1704, f"Nib, at {-BROAD.lies} Degrees", [struck(line, 7, .8, taper=.5) for line in spokes])]


# ---- the sheet as it is planned: what is ruled, what is written, and when

HEADING_Y, RULED_1, RULED_2, RULED_3, COPY_Y = 868, 890, 1080, 1230, 1296
VERSE, VERSE_Y, LEADING = 10.9, 928, 43
SMALL, COPY_SIZE = 7.0, 22.5


def straight(x0, y0, x1, y1, breadth):
    points = np.stack([np.linspace(x0, x1, 40), np.linspace(y0, y1, 40)], axis=1)
    return Stroke(points, np.zeros(40), breadth, 0)


def lines_of(words, room):
    """Words broken into lines no longer than a room, in heights of an o."""
    lines = [""]
    for word in words.split():
        longer = f"{lines[-1]} {word}".strip()
        lines[-1:] = [longer] if measure(longer) <= room else [lines[-1], word]
    return lines


def block(words, x, y, size, room, leading):
    strokes = []
    for index, line in enumerate(lines_of(words, room / size)):
        strokes += round_hand(line, x, y + index * leading, size)
    return strokes


def centred(words, x, y, size):
    return round_hand(words, x - measure(words) * size / 2, y, size)


def eighths(length):
    """A length in inches as a rule gives it."""
    whole, part = divmod(round(length / INCH * 8), 8)
    top, under = (part, 8) if part % 2 else (part // 2, 4) if part % 4 else (part // 4, 2)
    return f"{whole} {top}/{under}" if part else f"{whole}"


def lead_work():
    """What is ruled and pricked before a pen is dipped, and the ovals set out: their middles, their lengths and breadths."""
    lines = [straight(x, 850, x, 1372, .8) for x in (LEFT, RIGHT)]
    lines += [straight(LEFT, y, RIGHT, y, .7) for y in (HEADING_Y, HEADING_Y - 19)]
    lines += [straight(450, WORD_AT[1] - STEM * up, 1430, WORD_AT[1] - STEM * up, .8) for up in (.16, 5.0)]
    for row in range(4):
        for left, right in ((LEFT, 616), (656, 1166)):
            lines += [straight(left, y, right, y, .6) for y in (VERSE_Y + LEADING * row, VERSE_Y + LEADING * row - VERSE)]
    lines += [straight(LEFT, COPY_Y - COPY_SIZE * up, RIGHT, COPY_Y - COPY_SIZE * up, .8) for up in (-.9, 0, 1, 1.88)]
    lines += [straight(x, COPY_Y + 22, x + 69 * SLANT, COPY_Y - 47, .5) for x in range(LEFT, RIGHT - 40, 69)]
    for index, which, x, y in ((0, -2, 262, 592), (1, 0, 986, 50), (2, 0, 1300, 44), (7, 0, 852, 818), (10, 0, 1322, 822)):
        oval = SWINGS[index][2][which]
        middle, (a, _), (b, _) = np.array(oval[:2]), on(oval, 0), on(oval, math.pi / 2)
        for end, over in ((a, 14), (b, 10)):
            reach = (end - middle) * (1 + over / math.hypot(*(end - middle)))
            lines.append(straight(*(middle - reach), *(middle + reach), .7))
            tick = np.array([-reach[1], reach[0]]) / math.hypot(*reach) * 4
            lines += [straight(*(middle + way * (end - middle) - tick), *(middle + way * (end - middle) + tick), .7) for way in (-1, 1)]
        words = f"{eighths(2 * oval[2])} by {eighths(2 * oval[3])} In."
        lines += round_hand(words, x, y, 8, replace(FINE, hair=.10))
    return lines


def set_out():
    """What does not change: all that is ruled in lead, and the room that is written in the scholar's ink."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    pen.fill((0, 1, 0))
    pen.rect(950, COPY_Y - 60, WIDTH - 950, 90)
    pen.fill((.8, 0, 0))
    for stroke in lead_work():
        if stroke.drop:
            pen.path(Path.circle(*stroke.points[0], stroke.drop + .3))
        else:
            one, other = stroke.edges()
            pen.path(Path.polygon(np.concatenate([one, other[::-1]])))
    return pen


LINE = struck_line()
FEET, INCHES = divmod(round(walked(LINE.points)[-1] / INCH), 12)
SUNWISE, AGAINST = turns(LINE.points)
CROSSINGS = crossings(LINE.points)
NOTE = (f"Note. This Line is {FEET} Feet {INCHES} Inch{'es' * (INCHES != 1)} long, and struck with one Dip of the Pen. "
        f"It goes {SUNWISE} times about with the Sun and {AGAINST} against it, and croſses itself {len(CROSSINGS)} times; yet the Pen never quits the Paper.")
HEADING = "The Worm, its Covering, and the Fly; struck in one continued Line by Command of Hand."


def blot(x, y, size):
    """Ink let fall where the pen stood: a round that has run a little along the fibres, and what sprang from it."""
    chance = np.random.default_rng(5)
    angle = np.linspace(0, math.tau, 72, endpoint=False)
    edge = size * (1 + sum(chance.normal(0, .16 / k) * np.cos(k * angle + chance.uniform(0, math.tau)) for k in range(2, 9)))
    drops = [(x + size * 1.9, y - size * .7, size * .17), (x + size * 2.5, y + size * .5, size * .10), (x - size * 1.5, y + size * 1.1, size * .12)]
    return [Path.polygon(np.stack([x + edge * np.cos(angle), y + edge * np.sin(angle)], axis=1)), *(Path.circle(*drop) for drop in drops)]


#: The drawings that strokes are laid in. A shape painted over another hides it, and ink adds to ink: so strokes that cross lie in
#: two drawings, turn about, and the shader sums them. A layer that adds would do it in one, but then a line that is laid in many
#: pictures would add up at every joint. The word has a drawing to itself, since the line runs through it.
ONE, OTHER, WORD = range(3)


class Laid:
    """All that is on the sheet in the order it comes there: each a small piece of a stroke, when it is laid and how much ink."""

    def __init__(self):
        self.pieces, self.pen = [], []

    def write(self, strokes, hours, holds=math.inf, full=.34, least=.16, run=99, bead=.12, breadth=3.0, channels=(ONE, OTHER), channel=None):
        """Strokes made one after another within some hours. A hand slows in a tight turn, and so by the cube root of its bend."""
        spent, clock = [], 0.0
        for index, stroke in enumerate(strokes):
            if index:
                clock += .35 * math.hypot(*(stroke.points[0] - strokes[index - 1].points[-1]))
            if len(stroke.points) > 1:
                step = np.maximum(np.diff(walked(stroke.points)), 1e-6)
                bend = np.convolve(np.abs(turning(stroke.points)), np.ones(5) / 5, "same")[1:] / step
                spent.append(clock + np.concatenate([[0], np.cumsum(step * np.clip(bend, 1 / 320, 1 / 6) ** (1 / 3) * 6)]))
            else:
                spent.append(np.array([clock]))
            clock = spent[-1][-1] + 1
        begins, ends = hours
        area = sum(((s.breadth[1:] + s.hair) * np.diff(walked(s.points))).sum() for s in strokes if len(s.points) > 1)
        holds, used = area if holds == math.inf else holds, 0.0
        for index, (stroke, at) in enumerate(zip(strokes, spent)):
            into = channels[index % 2] if channel is None else channel
            at = begins + (ends - begins) * at / clock
            self.pen.append(np.column_stack([at, stroke.points, np.degrees(stroke.lies) * np.ones(len(at)), np.full(len(at), breadth)]))
            if used > holds:
                used = 0.0                                   # he dips
            if stroke.drop or len(stroke.points) == 1:
                self.pieces.append((at[0], Path.circle(*stroke.points[0], max(stroke.drop, .8)), full * 1.1, into))
                continue
            place = walked(stroke.points)
            left = 1 - (used + np.concatenate([[0], np.cumsum((stroke.breadth[1:] + stroke.hair) * np.diff(place))])) / holds
            used = holds * (1 - left[-1])
            # A full comes to rest with a bead of ink before the pen, and leaves it there.
            rest = bead * np.exp(-(place[-1] - place) / (stroke.breadth[-3:].mean() * .5 + .8)) * (stroke.breadth[-3:].mean() > 2 * stroke.hair)
            volume = least + (full - least) * np.clip(left, 0, 1) ** .6 + rest
            (one, other), along = stroke.edges(), ways(stroke.points)
            for number, i in enumerate(range(0, len(place) - 1, run)):
                # A piece runs on under the next, so that no paper shows at the joint, but where that is in the other drawing by a hair.
                same = np.isscalar(into) or into[number] == into[min(number + 1, len(into) - 1)]
                part = slice(i, i + run + 1 + same)
                sides = one[part].copy(), other[part].copy()
                for side in () if same else sides:
                    side[-1] += .15 * along[min(i + run, len(along) - 1)]
                self.pieces.append((at[i], Path.polygon(np.concatenate([sides[0], sides[1][::-1]])), float(volume[part].mean()),
                                    into if np.isscalar(into) else int(into[number])))

    def done(self):
        self.pieces.sort(key=lambda piece: piece[0])
        self.times = np.array([piece[0] for piece in self.pieces])
        self.pen = np.concatenate(self.pen)
        return self


@cache
def sheet():
    """Everything that will be on the sheet."""
    laid = Laid()
    laid.write(black_letter(*WORD_AT), HOURS["word"], holds=BROAD.holds, full=.38, least=.19, bead=.07,
               breadth=STEM / math.cos(math.radians(BROAD.lies)), run=1, channels=(WORD, ONE))
    laid.write([LINE], HOURS["line"], full=.40, least=.11, breadth=BROAD.full, run=RUN, channel=parted(CROSSINGS, len(LINE.points)))
    shown = figures()
    laid.write([straight(LEFT, y, RIGHT, y, thick) for ruled in (RULED_1, RULED_2, RULED_3) for y, thick in ((ruled, 2.6), (ruled + 5.4, .8))]
               + [stroke for *_, strokes in shown for stroke in strokes], HOURS["figures"], holds=9000, breadth=BROAD.full, run=8)
    laid.write(centred(HEADING, WIDTH / 2, HEADING_Y, 19), HOURS["heading"], holds=FINE.holds, run=5)
    laid.write([stroke for column, x in zip(VERSES, (LEFT + 8, 662)) for row, words in enumerate(column)
                for stroke in round_hand(words, x, VERSE_Y + LEADING * row, VERSE)], HOURS["verses"], holds=FINE.holds)
    strokes, y = [], 916
    for index, words in enumerate(RULES):
        lines = lines_of(words, 540 / SMALL)
        strokes += round_hand(f"{index + 1}.", 1204, y, SMALL)
        for line in lines:
            strokes += round_hand(line, 1228, y, SMALL)
            y += 17.2
    laid.write(strokes, HOURS["rules"], holds=FINE.holds)
    names = [stroke for index, (x, name, _) in enumerate(shown) for stroke in centred(f"{index + 1}. {name}", x, NAMES_Y, 6.8)]
    names += [stroke for x, y, words in ((290, 472, "a. the Worm"), (1552, 606, "b. the Aurelia"), (1706, 520, "c. the Fly"))
              for stroke in round_hand(words, x, y, 9)]
    names += block(NOTE, LEFT + 8, 712, 9, 470, 23)
    names += round_hand("27", RIGHT - 34, 84, 15)
    names += round_hand("For the Engraver. Cut this as it stands, and place it after Page 26.", LEFT + 8, 1360, SMALL)
    maker = "Invented, written and struck by the Author, for the Use of Schools."
    names += round_hand(maker, RIGHT - 8 - measure(maker) * SMALL, 1360, SMALL)
    laid.write(names, HOURS["names"], holds=FINE.holds)
    laid.write(round_hand(COPY, LEFT + 14, COPY_Y, COPY_SIZE), HOURS["copy"], holds=FINE.holds * 2, run=4)
    begins, ends = HOURS["scholar"]
    laid.write(copied(COPY, 966, COPY_Y, COPY_SIZE, RIGHT - 976), (begins, ends), holds=BLUNT.holds, full=.52, least=.115, bead=.2, run=4)
    laid.pieces += [(begins + .55 * (ends - begins), shape, .8, ONE) for shape in blot(1478, COPY_Y + 14, 10)]
    return laid.done()


# ---- the paper, and what the ink does in it

GATHERED = """
fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(sample(input0, uv).r, sample(input1, uv).r, sample(input2, uv).r, 1.0); }
"""
#: `input0` is how much ink lies where, by drawing; `input1` the same, spread; `input2` how lately it was laid; `input3` what is ruled in
#: lead, and which ink is the scholar's.
SHEET = """
fn chance(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(chance(i), chance(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(chance(i + vec2<f32>(0.0, 1.0)), chance(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
// How high the paper stands: a felt of fibres, on the ribs that the wires of the mould left in it, tied at every inch.
fn tooth(p: vec2<f32>) -> f32 {
    let felt = 0.5 * noise(p * vec2<f32>(0.55, 0.9)) + 0.3 * noise(p.yx * vec2<f32>(1.3, 0.8) + 40.0) + 0.2 * noise(p * 2.1);
    let ribs = 0.5 + 0.5 * cos(p.y * 1.32 + 0.6 * noise(p * 0.02) * 6.28);
    let tied = exp(-pow((fract(p.x / 100.0 + 0.5) - 0.5) * 100.0 / 1.6, 2.0));
    return 0.78 * felt + 0.16 * ribs + 0.06 * tied;
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let p = uv / unit;
    let height = tooth(p);
    // Ink creeps a hair's breadth along the fibres it meets.
    let crept = uv + (vec2<f32>(noise(p * 0.7), noise(p * 0.7 + 17.0)) - 0.5) * 0.4 * unit;
    let ink = sample(input0, crept).rgb;
    let apart = sample(input3, uv);
    var near = vec3<f32>(0.0);
    var full = ink;
    for (var i = 0; i < 6; i++) {
        let toward = vec2<f32>(cos(f32(i) * 1.0472), sin(f32(i) * 1.0472)) * unit;
        near += sample(input0, crept + toward * 1.6).rgb / 6.0;
        full = max(full, sample(input0, crept + toward * 0.6).rgb);
    }
    let one = vec3<f32>(1.0);
    let laid = dot(ink, one);
    let fall = vec2<f32>(0.0, 1.0) * unit;
    // As it dries ink goes to the edges of what is wet; and since the desk slopes, it has run down to the lowest of them.
    let edge = clamp(dot(ink - near, one) / max(laid, 0.02), 0.0, 1.0);
    let fallen = sample(input1, crept - fall * 7.0).rgb - sample(input1, crept + fall * 7.0).rgb;
    let run = clamp(vec3<f32>(fallen.rr + fallen.gg, fallen.b) / max(full, vec3<f32>(0.02)), -one, one);
    let settled = 0.84 + 0.6 * edge + 0.42 * run + 0.10 * (noise(p * 0.45) - 0.5);
    // A pen that has little left touches only what stands up.
    let caught = smoothstep(vec3<f32>(height - 0.12), vec3<f32>(height + 0.12), full * 4.4 + 0.06);
    let lately = sample(input2, crept);
    let wet = clamp(lately.r, 0.0, 1.0) * step(0.02, laid);
    let master = 1.0 - apart.g;
    // What it takes out of the light: fresh from the oak gall it is a pale grey, then the iron blackens, then it rusts.
    let black = mix(vec3<f32>(4.6, 6.4, 8.2), vec3<f32>(7.6, 8.4, 9.2), master);
    let rust = mix(vec3<f32>(2.9, 5.0, 7.4), vec3<f32>(4.9, 7.0, 9.4), master);
    let takes = mix(mix(black, rust, params.old), vec3<f32>(2.7, 2.75, 2.6), pow(wet, 0.6));
    let stained = dot(sample(input1, uv).rgb, vec3<f32>(1.0));

    let lit = tooth(p + vec2<f32>(0.7, 0.7)) - height;
    var paper = mix(params.fresh.rgb, params.aged.rgb, params.old);
    paper *= 1.0 - 0.045 * lit + 0.012 * (noise(p * 0.035) - 0.5);
    paper *= exp(-stained * (0.08 + 0.5 * params.old) * vec3<f32>(0.16, 0.42, 0.86));
    // Lead is rubbed off on the tops of the grain and nowhere else.
    paper *= 1.0 - apart.r * 0.95 * smoothstep(0.30, 0.58, height) * vec3<f32>(0.62, 0.60, 0.56);
    // Each drawing holds the ink of one stroke here: how much of the place it covers, and how it darkens what it covers.
    let covers = clamp(ink / max(full, vec3<f32>(0.004)), vec3<f32>(0.0), one) * caught;
    var color = paper;
    for (var i = 0; i < 3; i++) { color *= mix(one, exp(-full[i] * settled[i] * takes), covers[i]); }
    // While it is wet it stands up in the light of a window at the left.
    let rim = clamp(dot(ink - sample(input0, crept - fall * 1.5).rgb, one) * 3.0, 0.0, 1.0);
    color += wet * wet * rim * 0.35 * vec3<f32>(0.95, 0.98, 1.0) * (1.0 - color);
    return vec4<f32>(color, 1.0);
}
"""
FRESH_PAPER, AGED_PAPER = "#f2eee4", "#e9dfc9"


# ---- the pen itself

def quill(pen, x, y, slope, breadth, up):
    """A goose quill stripped of its barbs, seen from over the hand: it stands square to its nib and leans to the shoulder."""
    half, barrel = breadth / 2, max(8.2, breadth * .42)

    def outline():
        return Path.polygon([(0, -half), (0, half), (30, half + .6), (52, barrel * .94), (96, barrel), (390, barrel * .62), (398, 0),
                             (390, -barrel * .62), (96, -barrel), (52, -barrel * .94), (30, -half - .6)])
    # The light is at the left, so its shadow falls to the right, and meets it at the nib when that is down.
    with pen.state():
        pen.translate(x + up * .8, y + up * .3)
        with pen.layer(blur=4 + up * .15, opacity=.20):
            pen.rotate(math.radians(slope + 90 - 11))
            pen.fill("#3a2c1c")
            pen.path(outline())
    with pen.state():
        pen.translate(x, y - up * .5)
        pen.rotate(math.radians(slope + 90))
        pen.fill(Gradient.linear(0, barrel, 0, -barrel, [("#8d7449", 0), ("#cdb685", .3), ("#efe3c2", .62), ("#d8c499", .86), ("#a78c5c", 1)]))
        pen.path(outline())
        # The scoop that makes the nib, the ink that stands in it, and the slit.
        pen.fill(Gradient.linear(0, 0, 80, 0, [("#17120d", 0), ("#2a2018", .45), ("#8f7a50", .8), ("#b9a26f", 1)]))
        pen.path(Path.polygon([(.5, .4 - half), (.5, half - .4), (30, half - .4), (50, barrel * .7), (70, barrel * .6), (84, 0),
                               (70, -barrel * .6), (50, -barrel * .7), (30, .4 - half)]))
        pen.fill("#0b0806")
        pen.rect(0, -.35, 36, .7)


def held(laid, now):
    """Where the pen is, how its nib lies, how broad that is and how far it is off the paper; nothing when no one holds it."""
    if PASSES[0] < now < PASSES[1]:
        # Nothing is to be mended, so the hand goes over its line in the air and leaves none.
        at = motion.tween(now, 0, len(LINE.points) - 1, PASSES[1] - PASSES[0], delay=PASSES[0])
        return *LINE.points[int(at)], BROAD.lies, BROAD.full, 26
    if not laid.pen[0, 0] <= now <= laid.pen[-1, 0]:
        return None
    after = int(np.clip(np.searchsorted(laid.pen[:, 0], now, "right"), 1, len(laid.pen) - 1))
    one, other = laid.pen[after - 1], laid.pen[after]
    share = (now - one[0]) / max(other[0] - one[0], 1e-6)
    far = math.hypot(*(other[1:3] - one[1:3]))
    x, y, slope, _ = one[1:] + (other[1:] - one[1:]) * share
    return x, y, slope, one[4], min(34, far * .25) * math.sin(math.pi * share) if far > 8 else 0


# ---- what moves

@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=STANDS + 1.2, duration=AGAIN)
def command_of_hand():
    laid = sheet()
    drawings, lately, apart = [Graphics(WIDTH, HEIGHT) for _ in range(3)], Graphics(WIDTH, HEIGHT), set_out()
    ink = shader(GATHERED, *drawings)
    clock = use_time()
    shown = {"count": 0, "wet": 0}
    old = signal(0.0)

    @use_frame
    def lay(frame: Frame):
        """Lays what has been written since the last picture over what was there, and says how wet the last of it is."""
        now = clock() % AGAIN
        count = int(np.searchsorted(laid.times, now, "right"))
        if count < shown["count"]:
            for drawing in drawings:
                drawing.clear()
            shown["count"] = 0
        for _, shape, volume, channel in laid.pieces[shown["count"]:count]:
            drawings[channel].no_stroke()
            drawings[channel].fill((volume, volume, volume))
            drawings[channel].path(shape)
        first = int(np.searchsorted(laid.times, now - DRYING))
        lately.clear()
        lately.no_stroke()
        for at, shape, *_ in laid.pieces[first:count]:
            lately.fill((1 - (now - at) / DRYING, 0, 0))
            lately.path(shape)
        if shown["count"] != count or shown["wet"]:
            written.repaint()
        shown["count"], shown["wet"] = count, count - first
        old.set(motion.tween(now, 0, 1, OLD - AGES, delay=AGES, easing="sine-in-out"))

    def show(pen: Graphics):
        pen.image(shader(SHEET, ink, filters.blur(ink, 5), lately, apart, old=old(), fresh=FRESH_PAPER, aged=AGED_PAPER), 0, 0, WIDTH, HEIGHT)

    def hold(pen: Graphics):
        pen.no_stroke()
        if place := held(laid, clock() % AGAIN):
            quill(pen, *place)

    whole = dict(position="absolute", inset=0)
    written = canvas(show, **whole)
    return box(written, canvas(hold, **whole), background=FRESH_PAPER)
