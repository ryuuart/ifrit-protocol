"""An opening of a book of hours of Paris, about 1410: the calendar of December, and a lesson in a border of ivy.

The volume lies open at a slant on a desk of oak, in boards covered in red
sheepskin, and every mark on it has a cause. The skin is a calf's: both pages
show the flesh side, for like is folded to like, with the nap the knife left
and a vein or two where blood stayed; it is held at the fold and has cockled
across from there, and its lower corners are dark with thumbs. The other side
of each leaf shows through it, the wrong way round and grey: that sheet was
written and painted first, with November and with the page the lesson goes on
to. An awl pricked the outer margins, lines were ruled from prick to prick,
and the writing hangs between them. The ink is iron and gall, which goes on
pale and turns brown where the quill had little to give. Gold is leaf on a
thin cushion of gesso under red earth, rubbed with a tooth until it is a
mirror; so it has no colour of its own but shows the room, a warm wall and one
window, and earth where the leaf broke at an edge. No two cushions dry level,
so of two leaves side by side one burns and the other is a deep yellow. A
colour is one ground stone laid flat, glazed deeper with itself, and closed
with hairs of lead white; the grains of the blue sank while it was wet. The
pen that goes round the gold is cut fine and held aslant, so its line is thin
one way and thick the other.

It is made here in that order: ruled, written, planned in lead, then gesso,
earth, leaf laid on in loose squares, the burnish that rubs away what had
nothing under it, the pen, colour, glaze, white. The vine is grown: a stem
waves down each margin with a coil at every bend, leaves go forwards from it
on stalks of their own, then the hand looks for what is bare and brings a leaf
to it, and last come the hairs and dots that hang on nothing. A snail with the
head of a man walks on it at the foot and blows a horn. At the foot of the
calendar is one spray in its eight states, as a book of models has it, and
under that what is owed for, counted. When all is done the light goes over the
opening from the fold to one fore-edge and across to the other, and some of
the gold is always burning; a pointer moves it by hand.

December has the feasts, the golden numbers and the letters of a Paris
calendar of that time; the lesson is Ecclesiasticus 24, where wisdom speaks
as a vine.

EDIT THESE FIRST
  LESSON, LESSON_BEHIND: what is written, and what shows through it. Either is
    to have as many lines as LINES.
  DECEMBER, NOVEMBER, FEASTS, NUMBERS: the same for the calendar.
  The hand writes every small letter, the points . : - and, after a ^, the
    capitals A to I, K to V. A verse begins with a gold letter a d e i k l m o
    p q s t, or with the great Q. Any other is refused by name.
  SEED: another vine.
  WORK: how long each part of the making takes; the still and the length of
    the piece follow it.
  INKS, BLUE, ROSE, RED, GREEN: the pots, with SHADES and TINTS of each.
  FRAME, SLANT, PLACED: how the book lies in the picture.
  SNAIL: where he walks. SWEEP: how long the light takes to go and come back.
  `room`, in LIGHT: the window that the gold shows, and the wall round it.
"""

import math
from contextlib import contextmanager
from functools import cache

import numpy as np

from sigil import Frame, Graphics, Path, paths, sketch, use_frame, use_time
from sigil.compositor import shader, stack
from sigil.elements import box, canvas
from sigil.signals import signal

LEAF_WIDTH, HEIGHT = 920, 1290
FOLD, WIDTH = LEAF_WIDTH, 2 * LEAF_WIDTH
#: The picture, and how the book lies in it: turned by so much, its middle so far off the picture's.
FRAME, SLANT, PLACED = (1920, 1372), math.radians(-3.4), (6, 2)
SEED = 11

SKIN, RULING, LEAD = "#f3ede0", "#cf8f80", "#8d8a88"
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
WORK = {"rule": (0.2, 3), "write": (2.6, 11), "plan": (10.4, 12.6), "ground": (12, 15.2), "leaf": (14.6, 18), "burnish": (17.2, 21),
        "pen": (20.2, 28.6), "colour": (27.4, 33), "shade": (32, 34.6), "white": (34, 37.4)}
DONE = WORK["white"][1] + 1.6           # when the light begins to go over the page
SWEEP = 26                              # how long it takes to go from one edge to the other and back


#: Each verse by its first letter, how many lines deep that is, and its lines, one ending in a bar where the rest of the
#: line is filled up. "red" is a rubric and "Q" the great letter. They are to fill the page's ruling, line for line.
LESSON = [
    ("red", 0, "^lectio libri sapiencie."),
    ("Q", 5, "uasi cedrus", "exaltata sum", "in libano et", "quasi cipres", "sus in monte"),
    ("", 0, "syon.|"),
    ("q", 1, "uasi palma exaltata sum", "in cades. et quasi plantacio", "rose in iericho.|"),
    ("e", 1, "go quasi terebintus exten", "di ramos meos. et rami mei", "honoris et gracie.|"),
    ("e", 1, "go quasi uitis fructificaui", "suauitatem odoris. et flores", "mei fructus honoris et hone", "statis.|"),
]
#: What stands on the other side of that leaf, and shows through it.
LESSON_BEHIND = [
    ("e", 1, "go mater pulcre dilectionis", "et timoris et agnicionis et", "sancte spei.|"),
    ("i", 1, "n me gracia omnis uie et", "ueritatis. in me omnis spes", "uite et uirtutis.|"),
    ("t", 1, "ransite ad me omnes qui", "concupiscitis me. et a gene", "rationibus meis implemini.|"),
    ("s", 1, "piritus enim meus super", "mel dulcis. et hereditas mea", "super mel et fauum.|"),
    ("m", 1, "emoria mea in generationes", "seculorum. qui edunt me", "adhuc esurient. et qui bi", "bunt me adhuc sicient.|"),
    ("red", 0, "^responsorium."),
]
#: The golden numbers of December, and the feast of each of its days; one that begins with a star is written in gold.
NUMBERS = "xiij ij . x . xviij vij . xv iiij . xij i . ix . xvij vj . xiiij iij . xj xix . viij . xvj v . xiij".split()
FEASTS = """*^saint eloy;^saint flami;^saint claudrien;^saint ambroise;^sainte barbe;*^saint nicholas;^sainte farre;*^nostre dame;
^saint cyprien;^sainte eulalie;^saint fuscien;^saint ualeri;^sainte luce;^saint nicaise;^saint maxime;^sainte sapience;^saint ladre;
^saint gracien;^saint auit;^sainte emille;*^saint thomas apostre;^saint uictor;^saint bertin;^vigile;*^le iour de noel;
*^saint estienne;*^saint iehan;*^les innocens;^saint thomas;^saint soupplice;^saint siluestre""".replace("\n", "").split(";")
#: And those of November, on the other side.
NUMBERS_BEHIND = ". xiij ij . x . xviij vij . xv iiij . xij i . ix . xvij vj . xiiij iij . xj xix . viij . xvj v".split()
FEASTS_BEHIND = """*^toussains;^les mors;^saint marcel;^saint cler;^saint lie;^saint lienart;^saint florens;^les quatre martirs;
^saint mathurin;^saint martin pape;*^saint martin;^saint rene;^saint brice;^saint maclou;^saint eugene;^saint edme;^saint aignan;
^saint mande;^sainte elisabeth;^saint edmont;^saint columban;^sainte cecile;*^saint clement;^saint grisogone;*^sainte katherine;
^sainte geneuieue;^saint uital;^saint ruf;^uigile;*^saint andrieu""".replace("\n", "").split(";")


X_HEIGHT = 4.3               # of the letters, in widths of the nib
WAIST, FEET = X_HEIGHT - .32, .32                       # where the middle of the nib is at the head of a short letter, and at its foot
ASCENDER, DESCENDER = 6.0, -1.7                         # and at the end of a long one
EDGE = math.cos(math.radians(40)) / 2, math.sin(math.radians(40)) / 2


def minim(x, top=WAIST):
    return [(x - .44, top), (x, top - .55), (x, FEET + .5), (x + .42, FEET)]


LEFT = [(1.5, WAIST), (.8, WAIST - .62), (.8, FEET + .58), (1.45, FEET)]
#: Every letter as its width and the ways the nib goes for it, one list of places for each stroke.
HANDS = {
 'a': (2.8, [(.72, WAIST - .5), (1.12, WAIST), (2.05, WAIST - .72), (2.05, FEET + .5), (2.47, FEET)], [(2.0, WAIST - 1.45), (.8, WAIST - 2.25), (.8, FEET + .55), (1.3, FEET), (1.95, FEET + .55)]),
 'b': (3.0, [(.42, ASCENDER), (.8, ASCENDER - .5), (.8, FEET + .5), (1.45, FEET)], [(.95, WAIST - .7), (1.65, WAIST), (2.35, WAIST - .65), (2.35, FEET + .6), (1.5, FEET)]),
 'c': (2.25, LEFT + [(2.05, FEET + .5)], [(1.4, WAIST), (1.98, WAIST - .5)]),
 'd': (2.95, LEFT, [(.75, ASCENDER - .3), (1.35, WAIST + .75), (2.3, WAIST - .65), (2.3, FEET + .6), (1.45, FEET)]),
 'e': (2.4, LEFT + [(2.1, FEET + .55)], [(1.35, WAIST), (2.08, WAIST - .62), (.95, WAIST - 1.6)]),
 'f': (1.75, [(1.15, ASCENDER - .02), (.8, ASCENDER - .4), (.8, FEET + .15)], [(1.1, ASCENDER), (1.75, ASCENDER - .5)], [(.3, WAIST), (1.75, WAIST)]),
 'g': (2.95, [(1.5, WAIST), (.8, WAIST - .62), (.8, FEET + 1.3), (1.4, FEET + .75), (2.1, FEET + 1.35)], [(1.35, WAIST), (2.2, WAIST - .6), (2.2, -.55), (1.35, -1.3)], [(.35, -.7), (1.35, -1.3)], [(2.0, WAIST - .12), (2.85, WAIST - .12)]),
 'h': (3.0, [(.42, ASCENDER), (.8, ASCENDER - .5), (.8, FEET + .5), (1.2, FEET)], [(.95, WAIST - .7), (1.85, WAIST), (2.38, WAIST - .6), (2.38, FEET + .4), (1.6, -.95)]),
 'i': (1.62, minim(.8)),
 'j': (1.62, [(.36, WAIST), (.8, WAIST - .55), (.8, FEET), (.05, -1.0)]),
 'k': (2.75, [(.42, ASCENDER), (.8, ASCENDER - .5), (.8, FEET + .5), (1.2, FEET)], [(.95, WAIST - .75), (1.55, WAIST), (2.0, WAIST - .5), (.95, WAIST - 1.65)], [(1.15, WAIST - 1.65), (2.2, FEET)]),
 'l': (1.62, [(.36, ASCENDER), (.8, ASCENDER - .55), (.8, FEET + .5), (1.22, FEET)]),
 'm': (4.86, minim(.8), [(.95, WAIST - .72), (1.95, WAIST)] + minim(2.42)[1:], [(2.57, WAIST - .72), (3.57, WAIST)] + minim(4.04)[1:]),
 'n': (3.24, minim(.8), [(.95, WAIST - .72), (1.95, WAIST)] + minim(2.42)[1:]),
 'o': (2.95, LEFT, [(1.35, WAIST), (2.25, WAIST - .65), (2.25, FEET + .6), (1.45, FEET)]),
 'p': (3.0, [(.36, WAIST), (.8, WAIST - .55), (.8, DESCENDER)], [(.95, WAIST - .7), (1.65, WAIST), (2.35, WAIST - .65), (2.35, FEET + .6), (1.5, FEET)], [(.42, FEET + .5), (1.5, FEET)]),
 'q': (3.0, LEFT + [(2.1, FEET + .55)], [(1.35, WAIST), (2.2, WAIST - .6), (2.2, DESCENDER)]),
 'r': (2.2, minim(.8), [(.95, WAIST - .72), (1.66, WAIST), (2.06, WAIST - .45)]),
 'R': (2.05, [(.3, WAIST - .4), (.68, WAIST), (1.4, WAIST - .6), (1.32, WAIST - 1.4), (.45, FEET + .75), (.62, FEET + .52), (1.62, FEET)]),
 's': (2.55, [(1.35, WAIST), (.8, WAIST - .5), (.8, WAIST - 1.2), (2.0, FEET + 1.45), (2.0, FEET + .75), (1.3, FEET)], [(1.3, WAIST), (2.05, WAIST - .6)], [(.42, FEET + .62), (1.3, FEET)]),
 'S': (1.72, [(1.15, ASCENDER - .02), (.8, ASCENDER - .4), (.8, FEET + .15)], [(1.1, ASCENDER), (1.75, ASCENDER - .5)]),
 't': (2.0, [(.95, WAIST + .75), (.8, WAIST + .5), (.8, FEET + .55), (1.32, FEET), (1.85, FEET + .45)], [(.35, WAIST - .04), (1.75, WAIST - .04)]),
 'u': (3.24, minim(.8) + [(2.2, FEET + .72)], minim(2.42)),
 'v': (3.0, [(.45, WAIST + .65), (.85, WAIST), (.8, FEET + .6), (1.5, FEET)], [(1.3, WAIST), (2.25, WAIST - .65), (2.25, FEET + .65), (1.5, FEET)]),
 'w': (4.5, [(.45, WAIST + .65), (.85, WAIST), (.8, FEET + .6), (1.5, FEET)], [(1.9, WAIST + .65), (2.3, WAIST), (2.25, FEET + .6), (3.0, FEET)], [(2.75, WAIST), (3.7, WAIST - .65), (3.7, FEET + .65), (3.0, FEET)]),
 'x': (2.35, [(.52, WAIST), (.95, WAIST - .55), (.95, FEET + .5), (1.4, FEET)], [(1.1, WAIST - .72), (1.7, WAIST), (2.05, WAIST - .45)], [(.9, FEET + .5), (.1, -.35)], [(.45, 2.15), (1.5, 2.15)]),
 'y': (3.1, minim(.8) + [(2.2, FEET + .72)], [(1.98, WAIST), (2.42, WAIST - .55), (2.42, FEET + .3), (1.5, -.95)]),
 'z': (2.5, [(.55, WAIST - .1), (2.0, WAIST - .1), (.55, FEET + .3), (1.0, FEET + .12), (2.1, FEET + .12)]),
 '.': (1.5, [(.55, 1.05), (.98, .55)]),
 ':': (1.5, [(.55, 1.05), (.98, .55)], [(.55, 3.4), (.98, 2.9)]),
 '-': (1.2, [(.3, 1.6), (1.1, 2.3)]),
 ' ': (1.35,),
 # letters that head a line, taller and with a hairline down the counter
 '1S': (3.35, [(1.7, ASCENDER - .1), (.85, ASCENDER - .85), (.85, ASCENDER - 1.7), (2.6, FEET + 1.9), (2.6, FEET + .85), (1.6, FEET)], [(1.6, ASCENDER - .1), (2.75, ASCENDER - 1.0)], [(.4, FEET + .8), (1.6, FEET)]),
 '1N': (3.5, [(.35, ASCENDER - .6), (.95, ASCENDER - 1.2), (.95, FEET + .5), (1.4, FEET)], [(1.1, WAIST - .1), (2.05, WAIST + .95), (2.85, WAIST), (2.85, FEET + .7), (1.95, -.6)]),
 '1L': (3.0, [(.45, ASCENDER), (.95, ASCENDER - .6), (.95, FEET + .6)], [(.45, FEET + .45), (1.35, FEET), (2.6, FEET + .35)], [(2.0, ASCENDER - .7), (2.0, FEET + 1.5)]),
 '1V': (3.4, [(.35, ASCENDER - .3), (.95, ASCENDER - 1.0), (.95, FEET + .75), (1.75, FEET)], [(1.3, WAIST + .75), (2.65, WAIST - .3), (2.65, FEET + .8), (1.75, FEET)]),
 '1D': (3.6, [(1.8, WAIST + .4), (.9, WAIST - .5), (.9, FEET + .7), (1.7, FEET)], [(.8, ASCENDER + .1), (1.6, WAIST + 1.2), (2.75, WAIST - .4), (2.75, FEET + .8), (1.7, FEET)]),
 '1E': (3.0, [(1.9, ASCENDER - .7), (.9, ASCENDER - 1.7), (.9, FEET + .7), (1.7, FEET), (2.6, FEET + .7)], [(1.8, ASCENDER - .7), (2.7, ASCENDER - 1.4)], [(1.1, 2.6), (2.3, 2.6)]),
 '1A': (3.4, [(1.5, ASCENDER - .3), (.9, ASCENDER - 1.1), (.9, FEET + .5), (1.35, FEET)], [(1.3, ASCENDER - .2), (2.5, ASCENDER - 1.1), (2.5, FEET + .5), (2.95, FEET)], [(.9, 2.7), (2.5, 2.7)]),
 '1B': (3.5, [(.4, ASCENDER - .4), (.95, ASCENDER - 1), (.95, FEET + .6), (1.7, FEET)], [(1.1, ASCENDER - .6), (1.8, ASCENDER - .1), (2.5, ASCENDER - .9), (2.3, 3.5), (1.2, 3.0)], [(1.2, 3.1), (2.0, 3.4), (2.75, 2.5), (2.75, FEET + .7), (1.7, FEET)]),
 '1C': (3.0, [(1.9, ASCENDER - .5), (.9, ASCENDER - 1.5), (.9, FEET + .7), (1.7, FEET), (2.6, FEET + .7)], [(1.8, ASCENDER - .5), (2.7, ASCENDER - 1.3)]),
 '1F': (2.7, [(1.7, ASCENDER - .6), (.9, ASCENDER - 1.5), (.9, FEET + .2), (.5, -.8)], [(1.6, ASCENDER - .6), (2.6, ASCENDER - 1.2)], [(.9, 3.1), (2.2, 3.1)]),
 '1G': (3.5, [(1.9, ASCENDER - .5), (.9, ASCENDER - 1.5), (.9, FEET + .7), (1.8, FEET)], [(1.8, ASCENDER - .5), (2.7, ASCENDER - 1.3)], [(1.8, 3.0), (2.7, 2.6), (2.7, FEET + .7), (1.8, FEET)]),
 '1H': (3.4, [(.4, ASCENDER), (.95, ASCENDER - .6), (.95, FEET + .5), (1.4, FEET)], [(1.1, WAIST - .5), (2.0, WAIST + .2), (2.65, WAIST - .6), (2.65, FEET + .4), (1.8, -.95)]),
 '1I': (2.2, [(1.9, ASCENDER - .4), (.9, ASCENDER - .8), (1.2, ASCENDER - 1.5), (1.2, FEET + .9), (.4, FEET + .2)], [(.3, 2.7), (1.2, 3.0)]),
 '1K': (3.3, [(.4, ASCENDER), (.95, ASCENDER - .6), (.95, FEET + .5), (1.4, FEET)], [(1.1, 3.2), (1.8, 4.6), (2.5, WAIST), (1.2, 2.9)], [(1.4, 2.9), (2.5, FEET + .5), (3, FEET)]),
 '1M': (4.7, [(1.7, ASCENDER - .7), (.85, ASCENDER - 1.6), (.85, FEET + .6), (1.5, FEET)], [(1.55, ASCENDER - .7), (2.5, ASCENDER - 1.5), (2.5, FEET + .5), (2.9, FEET)], [(2.6, ASCENDER - 1.5), (3.3, ASCENDER - .7), (4.0, ASCENDER - 1.6), (4.0, FEET + .6), (3.3, -.7)]),
 '1O': (3.5, [(1.8, WAIST + .7), (.9, WAIST - .3), (.9, FEET + .7), (1.75, FEET)], [(1.7, WAIST + .7), (2.7, WAIST - .3), (2.7, FEET + .7), (1.75, FEET)], [(1.8, WAIST), (1.8, FEET + 1.1)]),
 '1P': (3.4, [(.4, WAIST + 1.2), (.95, WAIST + .6), (.95, DESCENDER)], [(1.1, WAIST + .4), (1.9, WAIST + 1.1), (2.7, WAIST + .1), (2.7, FEET + .7), (1.6, FEET)], [(.5, FEET + .5), (1.6, FEET)]),
 '1Q': (3.5, [(1.8, WAIST + .7), (.9, WAIST - .3), (.9, FEET + .7), (1.75, FEET)], [(1.7, WAIST + .7), (2.7, WAIST - .3), (2.7, FEET + .7), (1.75, FEET)], [(1.7, FEET + .3), (2.9, -.8)]),
 '1R': (3.4, [(.4, ASCENDER - .4), (.95, ASCENDER - 1), (.95, FEET + .5), (1.4, FEET)], [(1.1, ASCENDER - .6), (1.8, ASCENDER - .1), (2.5, ASCENDER - 1), (2.4, 3.6), (1.2, 3.0)], [(1.5, 3.1), (2.5, FEET + .7), (3.0, FEET)]),
 '1T': (3.2, [(.4, ASCENDER - 1.2), (1.0, ASCENDER - .5), (2.0, ASCENDER - .9), (2.9, ASCENDER - .4)], [(1.9, ASCENDER - 1.0), (1.0, ASCENDER - 1.9), (1.0, FEET + .7), (1.8, FEET), (2.7, FEET + .7)]),
 '1U': (3.4, [(.35, ASCENDER - .3), (.95, ASCENDER - 1.0), (.95, FEET + .75), (1.75, FEET)], [(1.3, WAIST + .75), (2.65, WAIST - .3), (2.65, FEET + .8), (1.75, FEET)]),
}
ROUND = {'o', 'b', 'p', 'd'}


def rounded(points, radius=.3):
    """The same way with its corners taken round, as a hand takes them."""
    way = [points[0]]
    for before, corner, after in zip(points, points[1:], points[2:]):
        back, ahead = math.dist(before, corner), math.dist(corner, after)
        cut = min(radius, back * .45, ahead * .45)
        enters = [at + (to - at) * cut / back for at, to in zip(corner, before)]
        leaves = [at + (to - at) * cut / ahead for at, to in zip(corner, after)]
        for share in (0, 1 / 3, 2 / 3, 1):
            way.append(tuple((1 - share) ** 2 * a + 2 * share * (1 - share) * b + share ** 2 * c for a, b, c in zip(enters, corner, leaves)))
    return [*way, points[-1]]


def quill(points):
    """The places a nib held at forty degrees covers as it is drawn along: one four-sided patch a step.

    `brush.nib` lays the same edge, as one stroke of one paint; here each patch is wanted by itself, since the ink in it
    depends on how the edge went there and has a moment of its own.
    """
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
    names, place = [], 0
    while place < len(words):
        letter = words[place]
        if letter == '^' and place + 1 < len(words):
            place += 1
            letter = '1' + words[place].upper()
        elif letter == 's' and words[place + 1:place + 2].isalpha():
            letter = 'S'
        elif letter == 'r' and place and words[place - 1] in ROUND:
            letter = 'R'
        if letter not in HANDS:
            small = " ".join(sorted(name for name in HANDS if name.islower()))
            large = " ".join(sorted(name[1] for name in HANDS if len(name) == 2))
            raise ValueError(f"this hand has no {words[place]!r} for {words!r}: it writes {small}, the points . : -, and after a ^ the capitals {large}")
        names.append(letter)
        place += 1
    return names


def advance(words, space=1.35):
    return sum(space if name == ' ' else HANDS[name][0] for name in spell(words))


def write(words, x, y, nib, space=1.35):
    """The pen strokes of a line whose foot is at `(x, y)`, each a list of four-sided patches, in the order they are made."""
    strokes = []
    names = spell(words)
    for index, name in enumerate(names):
        width, *lines = HANDS[name]
        lift = .05 * math.sin(index * 2.3 + y)
        if name == 'i' and names[index + 1:index + 2] in (['i'], ['n'], ['m'], ['u']):      # a hair over an i that would be lost among minims
            lines = [*lines, [(.75, WAIST + .75), (1.35, WAIST + 1.3)]]
        for line in lines:
            strokes.append([[(x + across * nib, y - (up + lift) * nib) for across, up in quad] for quad in quill(line)])
        x += (space if name == ' ' else width) * nib
    return strokes


def hour(part: str, share):
    """The moment that share of a part of the work is done."""
    begun, ended = WORK[part]
    return begun + (ended - begun) * np.asarray(share, float)


# ---- lines and the pen ----------------------------------------------------------------------------------------------

# A line is an array of places here and a band of it an array of patches, where the library has `shapes.curve`,
# `shapes.spiral`, `shapes.sector` and `brush.ribbon`: each of those gives one path, and a stroke of a pen that is seen
# to be drawn is laid a few patches at a time, each in an ink of its own, while the vine asks of every place on a line
# whether there is room for it.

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
    """A line of that width as one shape, cut square at its ends and with its corners left as they fall."""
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


def laid(pen: Graphics) -> Graphics:
    """A pen that draws where the book lies: in the measure of its pages, from the top of its left leaf."""
    pen.translate(FRAME[0] / 2 + PLACED[0], FRAME[1] / 2 + PLACED[1])
    pen.rotate(SLANT)
    pen.translate(-WIDTH / 2, -HEIGHT / 2)
    pen.no_stroke()
    return pen


class Sheet:
    """A drawing that marks are only added to, in the order they are made, so that what is done is never drawn again.

    A colour is what the shader reads: of the page and of what lies over it the colour itself; of the gold how a piece
    leans, across and down, and how far the work on it has come.
    """

    def __init__(self):
        self.pen = laid(Graphics(*FRAME))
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

    def draw(self, time: float) -> bool:
        """Adds what has been done since it was last drawn, and says whether there was anything."""
        if not self.done:
            self.marks.sort(key=lambda mark: mark[0])
        elif self.marks[self.done - 1][0] > time:       # begun again
            self.pen.clear()
            laid(self.pen)
            self.done = 0
        first = self.done
        while self.done < len(self.marks) and self.marks[self.done][0] <= time:
            self.done += 1
        put(self.pen, [mark[1:] for mark in self.marks[first:self.done]])
        return self.done > first


def put(pen: Graphics, marks: list):
    """Draws marks in their order, those of one colour that follow each other as one shape."""
    held, colour = [], None

    def flush():
        if held:
            pen.fill(colour)
            pen.path(Path.polygons(held))
            held.clear()
    for paint, shape in marks:
        if paint != colour or not isinstance(shape, np.ndarray):
            flush()
        colour = paint
        if isinstance(shape, np.ndarray):
            held += list(shape)
        elif isinstance(shape, Path):
            pen.fill(paint)
            pen.path(shape)
        else:
            path, line = shape
            with pen.state():
                pen.no_fill()
                pen.stroke(paint)
                pen.stroke_width(line)
                pen.stroke_linejoin("round")
                pen.path(path)
    flush()


# How far the work on a piece of gold has come, as the third number of its colour.
ASSISE, BOLE, MAT, SHELL, BRUNI = .1, .3, .5, .7, 1.0


class Bench:
    """The two pages as four drawings: what lies on the skin, the gold, what is drawn and painted over it, and the glazes on that."""

    def __init__(self, seed: int = SEED):
        self.page, self.gold, self.over, self.glaze = Sheet(), Sheet(), Sheet(), Sheet()
        self.chance = np.random.default_rng(seed)
        self.count = {"leaves": 0, "buds": 0, "colour": 0, "letters": 0, "flowers": 0, "champies": 0}
        self.now = 0.0, 1.0
        self.loose: list[tuple] = []        # leaf that lies past the edge of its gesso until it is rubbed away

    @contextmanager
    def turn(self, first: float, last: float):
        """What is made within this takes its turn between these two shares of each part of the work, so that one hand can do it all."""
        before, self.now = self.now, (first, last)
        yield
        self.now = before

    @contextmanager
    def uncounted(self):
        """What is made within this is for show, and is left out of the reckoning."""
        before = self.count.copy()
        yield
        self.count = before

    def hour(self, part: str, share):
        first, last = self.now
        return hour(part, first + (last - first) * np.asarray(share, float))

    def ground(self, shape, share: float, under: float = .8):
        """What gold is laid on: gesso, and a red earth over it that comes a hair past its edge."""
        slip = self.chance.normal(0, under * .5, 2)
        moved = shape.transformed((1, 0, 0, 1, *slip)) if isinstance(shape, Path) else np.asarray(shape) + slip
        self.gold.lay(moved, (.5, .5, ASSISE), self.hour("ground", share))
        self.gold.lay(moved, (.5, .5, BOLE), self.hour("ground", share) + .25)

    def leaf(self, shape, share: float, lean: float = 1):
        """A leaf of gold on its ground, and that rubbed bright. No two cushions dry quite level, so each piece leans its own way, by `lean` of what is usual."""
        across, down = np.clip(self.chance.normal(.5, .085 * lean, 2), .2, .8)
        self.gold.lay(shape, (across, down, MAT), self.hour("leaf", share))
        self.gold.lay(shape, (across, down, BRUNI), self.hour("burnish", share))
        left, top, wide, high = shape.bounds() if isinstance(shape, Path) else (*np.min(shape, 0), *np.ptp(shape, 0))
        self.loose.append((float(self.hour("leaf", share)), float(self.hour("burnish", share)), ragged(left, top, wide, high, self.chance)))

    def gild(self, shape, share: float, lean: float = 1, under: float = .8):
        self.ground(shape, share, under)
        self.leaf(shape, share, lean)

    def ink(self, points, width, share: float):
        self.over.lay(inked(points, width, self.chance), LINE, self.hour("pen", share))

    def trace(self, points, width, share: float):
        """A line of lead white."""
        self.over.lay(ribbon(points, width), WHITE, self.hour("white", share))

    def dot(self, x: float, y: float, radius: float, share: float):
        self.over.lay(Path.circle(x, y, radius), WHITE, self.hour("white", share))

    def paint(self, shape, colour: str, share: float, part: str = "colour"):
        (self.glaze if part == "shade" else self.over).lay(shape, colour, self.hour(part, share))


def ragged(left: float, top: float, wide: float, high: float, chance: np.random.Generator) -> np.ndarray:
    """A square of leaf cut to go well past what it is for, with the torn edge it has from the cushion it was cut on."""
    past = chance.uniform(4, 10, 4)
    corners = np.array([(left - past[0], top - past[1]), (left + wide + past[2], top - past[1]), (left + wide + past[2], top + high + past[3]), (left - past[0], top + high + past[3])])
    corners = corners + chance.normal(0, 1.6, (4, 2))
    sides = [np.linspace(a, b, max(3, int(math.dist(a, b) / 6)))[:-1] for a, b in zip(corners, np.roll(corners, -1, 0))]
    edge = np.concatenate(sides)
    return edge + chance.normal(0, .8, edge.shape)


# ---- the leaves -----------------------------------------------------------------------------------------------------

#: The leaves by name: how far its side lobes reach and how far they look back, and how broad its long one is at the shoulder.
LEAVES = {"painted": (.56, 1.5, .245), "gilt": (.55, 1.55, .22), "trefoil": (.52, 1.75, .2), "slender": (.5, 1.4, .175)}


def ivy(chance: np.random.Generator, kind: str) -> tuple[np.ndarray, list, np.ndarray]:
    """A leaf one unit long, its stalk at the origin and its tip along x: its outline, its points and which way each looks, its middle.

    Three lobes drawn out to sharp points, with a waist between the two at the stalk and the shoulders of the long one.
    Each is drawn afresh, and no side is the mirror of the other.
    """
    reach, back, broad = LEAVES[kind]
    tip = np.array([1.0, chance.normal(0, .06)])
    halves, points = [], [(tip, tip / np.hypot(*tip))]
    for side in (-1, 1):
        def about(x, y, spread=.012):
            return np.array([x, side * y]) + chance.normal(0, spread, 2)
        turn, long = back * chance.uniform(.93, 1.07), reach * chance.uniform(.88, 1.12)
        way = np.array([math.cos(turn), side * math.sin(turn)])
        horn = np.array([.1, 0]) + way * long
        waist, shoulder = about(.37, .1), about(.56, broad, .02)
        halves.append(np.concatenate([
            bend((0, 0), about(-.05, .1), horn - way * .3 - (.13, 0), horn, step=.05),
            bend(horn, horn - way * .16 + (.03, 0), about(.33, .27), waist, step=.05)[1:],
            bend(waist, about(.41, .1), about(.44, broad), shoulder, step=.05)[1:],
            bend(shoulder, about(.7, broad * .95), tip - (.2, -side * .035), tip, step=.05)[1:]]))
        points.append((horn, way))
    return np.concatenate([halves[0], halves[1][-2:0:-1]]), points, np.array([.2, 0.0])


def barb(chance: np.random.Generator, tip, way, long: float, bent: float) -> np.ndarray:
    """The line with which the pen runs out past the point of a leaf, to one side or the other."""
    aside = np.array([-way[1], way[0]]) * chance.choice([-1, 1])
    return bend(tip - way * .1, tip + way * long * .6, tip + way * long + aside * .02, tip + way * long * .92 + aside * bent, step=.05)


def small(chance: np.random.Generator, kind: str) -> tuple[list[np.ndarray], list]:
    """What else grows on the pen's vine, one unit long: its pieces of gold, and the hairs the pen gives them."""
    hairs = []
    if kind == "burr":                          # a seed-case with hairs all round and a longer one at its point
        wide = chance.uniform(.27, .34)
        top = bend((0, 0), (.06, -wide * 1.35), (.6, -wide * 1.25), (1, 0), step=.08)
        for place in np.linspace(.12, .86, 6):
            root = top[int(place * (len(top) - 1))]
            for side in (-1, 1):
                x, y = root * (1, -side)
                hairs.append(bend((x, y), (x + .02, y + side * .1), (x + .1, y + side * .18), step=.05))
        hairs.append(bend((.98, 0), (1.14, .03), (1.3, -.05), step=.05))
        return [np.concatenate([top, (top * (1, -1))[::-1][1:-1]])], hairs
    if kind == "four":
        petals = []
        for turn in range(4):
            angle = turn * math.pi / 2 + .785
            petals.append(turned(np.concatenate([bend((.05, 0), (.14, -.26), (.44, -.24), (.48, 0), step=.08), bend((.48, 0), (.44, .24), (.14, .26), (.05, 0), step=.08)[1:-1]]), .48, 0, angle))
            hairs.append(turned(bend((.16, 0), (.4, .03), (.62, -.05), step=.06), .48, 0, angle + .785))
        return petals, hairs
    angle = np.linspace(0, math.tau, 22)[:-1]
    count = chance.integers(3, 5)
    around = np.arange(count) * math.tau / count + chance.uniform(0, 1) if kind == "alone" else np.arange(4) * 1.25 - 1.9
    for turn in around:
        curl = [(.4, 0), (.6, .16), (.74, -.26), (.95, -.02), (1.05, .12)][:5 if kind == "alone" else 4]
        hairs.append(turned(through(np.array(curl) * (1, chance.choice([-1, 1])), .05), .4, 0, turn))
    return [np.stack([.4 - .4 * np.cos(angle), -.4 * np.sin(angle)], 1)], hairs


def flourish(chance: np.random.Generator) -> tuple[list, list]:
    """What a pen puts where nothing else will go, one unit long: a curl, a few strokes after it one by one, and a hair that ends in a hook."""
    curl, hook = [(.12, 0), (0, .02), (.01, .2), (.14, .16)], [(.6, .12), (.76, -.1), (.84, .26), (1, .02)]
    strokes = [[(x, .0), (x + .03, .07), (x - .01, .15)] for x in (.26, .37, .48)]
    choices = [[curl, *strokes, hook], [curl, *strokes[:2], [(.44, .13), (.62, -.1), (.8, .24), (1, .0)]], [*strokes, hook],
               [[(0, 0), (.3, -.22), (.7, .3), (.95, .02), (.86, -.08)]], [[(.05, .16), (.4, .0), (.72, .26), (.9, .12)], [(.1, -.04), (.4, -.18), (.7, .06), (.84, -.06)]]]
    return [], [bend(*line, step=.05) for line in choices[chance.integers(5)]]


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
        self.strewn: list[tuple] = []           # what hangs on no stem: its kind, its place, its angle and its size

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
        stems = [stem for stem in self.every() if stem["order"] < 4]
        places, ways = (np.concatenate([stem[each] for stem in stems]) for each in ("points", "ahead"))
        owner = np.repeat(np.arange(len(stems)), [len(stem["points"]) for stem in stems])
        for spot in spots:
            if not self.is_free(spot + disc(int(size * .33))):
                continue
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
                if grown["order"] < 4:
                    places, ways = np.concatenate([places, grown["points"]]), np.concatenate([ways, grown["ahead"]])
                    owner = np.append(owner, np.full(len(line), len(stems)))
                    stems.append(grown)
                break

    def strew(self, sizes, apart: int = 5):
        """Puts gold dots with hairs and the pen's own flourishes where nothing would grow, the larger first, until the white between is even."""
        for size in sizes:
            rows, columns = np.nonzero(~self.taken[::apart, ::apart])
            spots = np.stack([columns, rows], 1) * float(apart)
            self.chance.shuffle(spots)
            for spot in spots:
                if self.is_free(spot + disc(int(size * .5))):
                    if self.chance.random() < .3 and self.is_free(spot + disc(int(size * .5) + 3)):
                        long = min(size * .8, 12) * self.chance.uniform(.8, 1.1)
                        self.strewn.append(("alone", spot - (long * .4, 0), 0.0, long))
                        self.take(spot[None], int(size * .5) + 3)
                        continue
                    for angle in self.chance.uniform(0, math.tau, 4):       # a flourish is longer than it is broad
                        way = np.array([math.cos(angle), math.sin(angle)])
                        long = min(size * 1.6, 30)
                        line = spot + way * np.linspace(-.5, .5, 8)[:, None] * long
                        if self.is_free((line[:, None] + disc(3)).reshape(-1, 2)):
                            self.strewn.append(("flourish", line[0], angle, long))
                            self.take(line, 5)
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
                        tested = line[5:]              # clear of the stem it leaves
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
    last = span[0] + (span[1] - span[0]) * .82

    def gold_and_hairs(shapes, hairs, x, y, angle, size, share):
        for shape in shapes:
            placed = turned(shape, x, y, angle, size)
            bench.gild(placed, share)
            bench.over.lay(contour(placed, 1.0), LINE, bench.hour("pen", share))
        for hair in hairs:
            bench.ink(turned(hair, x, y, angle, size), (1.15, .6), share)
    for stem, gone in order:
        def share(run, gone=gone):
            return span[0] + (last - span[0]) * (gone + run) / whole
        points = stem["points"]
        shares = share(stem["along"])
        width = {0: (1.45, 1.05, 1.15), 1: (1.1, .75, .85)}.get(stem["order"], stem["width"])
        bench.over.run(inked(points, width, chance), LINE, bench.hour("pen", shares))
        if stem["order"] < 2:
            bench.page.run(ribbon(points, .7), LEAD, bench.hour("plan", shares), 12)
        end = share(stem["along"][-1])
        for line in stem.get("wisps", ()):
            bench.ink(line, (.95, .7, .75), end)
            bench.over.lay(Path.circle(*line[-1], chance.uniform(.8, 1.15)), LINE, bench.hour("pen", end))
        for leaf in stem.get("leaves", ()):
            kind, (x, y), angle, size = leaf["kind"], leaf["place"], leaf["angle"], leaf["size"]
            if kind.startswith("flower"):
                flower(bench, kind, x, y, angle, size, end)
            elif kind == "node":
                bench.count["buds"] += 1
                gold_and_hairs(small(chance, "node")[0], [], x - size, y, 0, size * 2.5, end)
            elif kind in LEAVES:
                shape, points_out, _ = ivy(chance, kind)
                bench.count["leaves"] += 1
                gold_and_hairs([shape], [barb(chance, tip, way, chance.uniform(.2, .34), .12) for tip, way in points_out], x, y, angle, size, end)
            else:
                bench.count["buds"] += 1
                gold_and_hairs(*small(chance, kind), x, y, angle, size * {"ball": .55, "burr": .95, "four": .92}[kind], end)
    strewn = sorted(vine.strewn, key=lambda each: each[1][1])       # and down the page again for what is left bare
    for index, (kind, (x, y), angle, size) in enumerate(strewn):
        bench.count["buds"] += kind == "alone"
        gold_and_hairs(*(flourish(chance) if kind == "flourish" else small(chance, "alone")), x, y, angle, size, last + (span[1] - last) * index / len(strewn))


def painted_leaf(bench: Bench, x: float, y: float, angle: float, size: float, colour: str | None, share: float, chance: np.random.Generator,
                 stages: tuple = ("pen", "colour", "shade", "white"), hairs: bool = True, gilt: bool = True):
    """A leaf in colour, or, for no colour, in gold: the pen's line and barbs, a flat coat, a deeper glaze of the same, pale tips, and white."""
    shape, points, middle = ivy(chance, "painted" if colour else "gilt")
    placed = turned(shape, x, y, angle, size)
    bench.count["colour" if colour else "leaves"] += 1
    if not colour:
        (bench.gild if gilt else bench.ground)(placed, share)
    if "pen" in stages:
        bench.over.lay(contour(placed, 1.5), LINE, bench.hour("pen", share))
        for tip, way in points if hairs else ():
            bench.over.lay(ribbon(turned(barb(chance, tip, way, chance.uniform(.26, .44), .16), x, y, angle, size), (2.0, 1.1, .8)), LINE, bench.hour("pen", share))
    if not colour:
        return
    if "colour" in stages:
        bench.paint(placed, colour, share)
    if "shade" in stages:                       # the glaze lies where the lobes meet and down one side of each
        for tip, way in points:
            aside = np.array([-way[1], way[0]])
            side = bend(middle + aside * .06, middle + (tip - middle) * .5 + aside * .11, tip - way * .2 + aside * .03, step=.05)
            bench.paint(ribbon(turned(side, x, y, angle, size), (size * .16, size * .09, size * .02)), SHADES[colour], share, "shade")
        for tip, way in points:                 # and the ends are left pale
            aside = np.array([-way[1], way[0]])
            pale = np.stack([tip, tip - way * .16 + aside * .08, tip - way * .27 - aside * .01, tip - way * .16 - aside * .08])
            bench.glaze.lay(turned(pale, x, y, angle, size), TINTS[colour], bench.hour("shade", share) + .2)
    if "white" in stages:
        bench.trace(turned(bend((.06, -.2), (.16, -.03), (.16, .03), (.06, .2), step=.05), x, y, angle, size), (.7, 1.2, .7), share)
        side = chance.choice([-1, 1])
        bench.trace(turned(bend((.28, .04 * side), (.44, .1 * side), (.72, .03 * side), step=.06), x, y, angle, size), (.9, .5), share)


def painted_stem(bench: Bench, points: np.ndarray, width, colour: str, span: tuple[float, float], stages: tuple = ("pen", "colour", "white"), crossed: bool = False):
    """A stem in colour between two lines of ink, with a line of white along it. One that crosses another takes its ink with its colour."""
    points = np.asarray(points, float)
    broad = np.interp(np.linspace(0, 1, len(points)), np.linspace(0, 1, np.size(width)), np.ravel(width))
    shares = np.linspace(*span, len(points))
    ahead = headings(points)
    across = np.stack([-ahead[:, 1], ahead[:, 0]], 1) * broad[:, None]
    if crossed:
        bench.over.lay(ribbon(points, broad + 2.3), LINE, bench.hour("colour", span[0]))
    elif "pen" in stages:
        for side in (1, -1):
            bench.over.run(inked(points + (across * .5 + across / broad[:, None] * .5) * side, 1.35, bench.chance), LINE, bench.hour("pen", shares))
    if "colour" in stages:
        shade = ribbon(points + across * .28, broad * .34)
        if crossed:
            bench.paint(ribbon(points, broad), colour, span[0])
            bench.paint(shade, SHADES[colour], span[0])
        else:
            bench.over.run(ribbon(points, broad), colour, bench.hour("colour", shares))
            bench.paint(shade, SHADES[colour], span[0], "shade")
    if "white" in stages:
        bench.trace(points - across * .1, (.7, 1.05, .7), span[1])


def painted_vine(bench: Bench, vine: Vine, span: tuple[float, float], colour_of):
    """A vine of coloured stems. Its leaves are gold and colour by turns, and where no leaf had room there is a cut thorn."""
    order, whole = in_order(vine)
    seen = 0
    drawn = []
    for stem, gone in order:
        first, last = (span[0] + (span[1] - span[0]) * (gone + run) / whole for run in (0, stem["along"][-1]))
        drawn.append((stem, first, last, colour_of(stem)))
    for stem, first, last, colour in sorted(drawn, key=lambda each: -each[0]["order"]):     # what is thin first, so the main stem lies whole over it
        width = {0: (5.4, 4.6, 3.8), 1: (4.4, 3.4, 2.8)}.get(stem["order"], (2.6, 2.4)) if stem["order"] == 0 or stem.get("coil") else (2.8, 2.4)
        painted_stem(bench, stem["points"], width, colour, (first, last))
        for line in stem.get("wisps", ()):
            painted_stem(bench, line, (1.9, 2.9), colour, (first, last))
    for stem, first, last, colour in drawn:
        for leaf in stem.get("leaves", ()):
            seen += 1
            pot = (None, RED, None, BLUE if colour != BLUE else ROSE, None, ROSE if colour != ROSE else RED)[seen % 6]
            painted_leaf(bench, *leaf["place"], leaf["angle"], leaf["size"], pot, last, vine.chance)


def flower(bench: Bench, kind: str, x: float, y: float, angle: float, size: float, share: float):
    """A flower on the end of its stalk, made as the leaves are: the pen's line, a flat coat, a glaze down one side, hairs of white.

    A periwinkle or a pink is four petals about a ball of gold, seen from above; a strawberry and a daisy hang in a green cup.
    """
    chance = bench.chance
    bench.count["flowers"] += 1

    def here(points, turn=0.0):
        return turned(turned(points, 0, 0, turn), x, y, angle, size)

    def leaf_of(shape, colour, turn=0.0, line=1.2):
        bench.over.lay(contour(here(shape, turn), line), LINE, bench.hour("pen", share))
        bench.paint(here(shape, turn), colour, share)

    def light(turn, *points):
        bench.trace(here(bend(*points, step=.08), turn), (.5, 1.0, .4), share)

    if kind in ("flower periwinkle", "flower pink"):
        colour, first = (BLUE if kind == "flower periwinkle" else ROSE), chance.uniform(-.12, .12)
        for turn in np.arange(4) * math.tau / 4 + first + math.pi / 4:       # a green tooth between each two petals
            leaf_of(np.concatenate([bend((.12, -.07), (.6, -.1), (1.02, 0), step=.08), bend((1.02, 0), (.6, .1), (.12, .07), step=.08)[1:]]), GREEN, turn, 1.0)
        for turn in np.arange(4) * math.tau / 4 + first:
            turn, wide, long = turn + chance.normal(0, .06), chance.uniform(.5, .57), chance.uniform(.93, 1.05)
            edge = bend((.12, -.05), (.26, -wide), (long, -wide * 1.25), (long * .93, -.02), step=.06)
            low = edge * (1, -1)
            leaf_of(np.concatenate([edge, low[::-1][1:-1]]), colour, turn)
            bench.paint(here(np.concatenate([low, bend((long * .9, .04), (.6, .17), (.14, .02), step=.06)]), turn), SHADES[colour], share, "shade")       # the glaze, down one side
            for lean, reach in ((-.24, .74), (-.1, .84), (.03, .76)):
                light(turn, (.3, lean * .4), (.5, lean * .8), (reach * long, lean))
        ball = Path.circle(x, y, size * .19)
        bench.gild(ball, share, under=.3)
        bench.over.lay(ball, LINE, bench.hour("colour", share) + .1, 1.1)
        return
    if kind == "flower berry":
        body = np.concatenate([bend((-.05, 0), (.0, -.6), (.72, -.6), (1.08, 0), step=.07), bend((1.08, 0), (.72, .6), (.0, .6), (-.05, 0), step=.07)[1:-1]])
        leaf_of(body, RED)
        bench.paint(here(np.concatenate([bend((.02, .1), (.05, .5), (.68, .56), (1.04, .02), step=.07), bend((1.04, .02), (.6, .24), (.02, .1), step=.07)[1:-1]])), SHADES[RED], share, "shade")
        for row, along in enumerate(np.arange(.24, .98, .17)):
            for across in np.arange(-.36, .4, .18) + .09 * (row % 2):
                if abs(across) < .4 * math.sin(math.pi * (along * .85 + .1)):
                    bench.trace(here(np.array([(along - .035, across), (along + .045, across)])), (1.3, .6), share)
        cup, teeth, long = GREEN, (-2.0, 2.0, -.8, .8, 0), .5
    else:                                       # white rays tipped with red
        for turn in np.linspace(-.62, .62, 6):
            ray = np.concatenate([bend((.26, -.03), (.7, -.11), (1.0, -.1), (1.08, 0), step=.07), bend((1.08, 0), (1.0, .1), (.7, .11), (.26, .03), step=.07)[1:]])
            leaf_of(ray, "#f7f1e4", turn, 1.0)
            bench.paint(here([(.84, -.08), (1.0, -.07), (1.06, 0), (1.0, .07), (.84, .08)], turn), RED, share)
        cup, teeth, long = GREEN, (-.75, .75, -.25, .25), .44
    for turn in teeth:
        leaf_of(np.concatenate([bend((-.06, -.06), (.2, -.2), (long, 0), step=.07), bend((long, 0), (.2, .2), (-.06, .06), step=.07)[1:]]), cup, turn, 1.0)
        light(turn, (.04, -.02), (long * .8, -.02))


LEFT_BAR, RIGHT_BAR, FOOT_BAR = RECTO - 41, RECTO + MEASURE + 44, FOOT + 36
CROWN, ROOT = 138, FOOT + 62            # where the bars fork, above the writing and below it
STAFF = VERSO - 30
GILT = ["trefoil", "slender", "trefoil", "gilt", "burr", "slender", "four"]
SMALL = ["trefoil", "burr", "ball", "slender", "ball"]
SNAIL = 1378, 1233, 1.0                 # where the snail stands, and how large it is


def tips(x: float, y: float, way: int) -> list[tuple[float, float]]:
    """Where the two horns of a fork end, the left one first."""
    return [(x - 30, y + 34 * way), (x + 30, y + 34 * way)]


def coiled(vine: Vine, stem: dict, place, side: int, radius: float, turns: float, left: float) -> dict:
    """A coil that leaves a stem at the place on it nearest to `place`, and winds in on one side of it."""
    near = int(np.argmin(np.hypot(*(stem["points"] - place).T)))
    start, ahead = stem["points"][near], stem["ahead"][near]
    hub = start + np.array([-ahead[1], ahead[0]]) * side * radius
    grown = vine.stem(coil(start, hub, side, turns, left), 1, 1, stem, stem["along"][near])
    grown["coil"], grown["hub"] = True, hub
    return grown


def end_of(stem: dict) -> tuple[np.ndarray, float]:
    """The last place of a stem and the way it goes there."""
    return stem["points"][-1], math.atan2(stem["ahead"][-1][1], stem["ahead"][-1][0])


def grow_recto(seed: int, seen_through: bool = False) -> Vine:
    """The vine of the lesson: a stem from each horn of the bars, waving along its margin, with a coil in the hollow of every bend.

    One that is only `seen_through` the skin has no snail, and none of the hairs, which do not show there.
    """
    fields = [(948, 34, 868, 86), (946, 118, 52, 970), (1598, 116, 212, 956), (946, 1066, 864, 190)]
    vine = Vine(fields, seed)
    for x, y, way in ((LEFT_BAR, CROWN, -1), (RIGHT_BAR, CROWN, -1), (LEFT_BAR, ROOT, 1), (RIGHT_BAR, ROOT, 1)):
        horns = np.array([[x, y + 18 * way], [x - 14, y + 26 * way], [x + 14, y + 26 * way]])
        vine.take(horns, 17)
    (nw, ne), (NW, NE) = tips(LEFT_BAR, CROWN, -1), tips(RIGHT_BAR, CROWN, -1)
    (sw, se), (SW, SE) = tips(LEFT_BAR, ROOT, 1), tips(RIGHT_BAR, ROOT, 1)
    flowers = iter(["flower periwinkle", "flower berry", "flower pink", "flower daisy"] * 4)

    def along(places, coils=()):
        stem = vine.stem(through(places), 1.3)
        for index, side, radius in coils:
            kind = next(flowers)
            hanging = kind in ("flower berry", "flower daisy")
            size = radius * (.95 if hanging else .66)
            wound_in = coiled(vine, stem, places[index], side, radius, .98 if hanging else 1.06, .56 if hanging else .24)
            end, last = end_of(wound_in)
            if hanging:                         # it hangs across the eye of the coil from where the stalk stops
                last += side * .75
            vine.bear(kind, wound_in, end, last, size)
            way = np.array([math.cos(last), math.sin(last)])
            vine.take(end + way * size * np.linspace(0, .9 if hanging else 0, 6)[:, None], int(size * (.62 if hanging else 1.12)))
            vine.take(wound_in["hub"][None], int(radius * .82))
            vine.bear("node", stem, stem["points"][int(np.argmin(np.hypot(*(stem["points"] - places[index]).T)))], 0, 3.2)
        end, last = end_of(stem)
        vine.bear("trefoil", stem, end, last, 22)
        vine.cover(end, last, 22)
    along([NE, (1662, 112), (1756, 196), (1652, 372), (1756, 548), (1652, 724), (1756, 900), (1690, 1040)], [(2, 1, 38), (3, -1, 47), (4, 1, 40), (5, -1, 46), (6, 1, 42)])
    along([SW, (1498, 1150), (1450, 1230), (1318, 1238), (1222, 1184), (1130, 1094), (1050, 1150), (1022, 1222)], [(4, -1, 34), (5, -1, 43)])
    along([SW, (1450, 1098), (1372, 1088), (1290, 1098), (1262, 1086)])
    along([SE, (1610, 1092), (1690, 1214), (1778, 1130), (1768, 1066)], [(2, -1, 46)])
    along([NW, (1420, 74), (1330, 92), (1240, 66), (1150, 90)])
    along([ne, (1090, 74), (1130, 60)])
    along([nw, (976, 92), (970, 230), (978, 350), (964, 470), (978, 590)])
    along([sw, (978, 1050), (966, 940), (978, 820), (966, 700)])
    along([se, (1072, 1092), (1062, 1130)])
    along([sw, (974, 1110), (988, 1190), (1002, 1232)])
    if not seen_through:                        # and room for whoever is walking on it
        x, y, size = SNAIL
        for across, up, reach in ((-15, 42, 44), (45, 72, 36), (-15, 92, 20), (92, 76, 32), (-52, 8, 14), (40, 22, 26)):
            vine.take(np.array([[x + across * size, y - up * size]]), int(reach * size))
    fill(vine, hairs=not seen_through)
    return vine


def fill(vine: Vine, size: float = 21, hairs: bool = True):
    """Sprays into what is left, the long ones first; then what is smaller; then the hairs, and what hangs on nothing, until no place is bare."""
    vine.sprout(size, (54, 44), 50, range(0, 1), GILT)
    vine.sprout(size, (17, 25), 29, range(0, 2), GILT)
    vine.seek(size, GILT)
    vine.seek(size * .86, GILT)
    if not hairs:
        return
    vine.wisp(26, (27, 20, 14))
    vine.seek(size * .72, SMALL, 50)
    vine.wisp(15, (24, 17, 11), 2.5)
    vine.strew((20, 16, 13))


def grow_verso(seed: int, long: float = 1, seen_through: bool = False) -> tuple[Vine, Vine]:
    """The vines of the calendar: coloured stems from the horns of its bar, a spray over the writing and one under it, and by the fold a vine of the pen.

    Down the outer margin one climbs from the foot and one comes down from the head, coiling now wide and now close, and
    they all but meet.
    """
    outer = Vine([(34, 36, 250, 1218), (285, 36, 530, 92), (285, 992, 520, 160)], seed, painted=True)
    for y, way in ((CROWN, -1), (ROOT, 1)):
        outer.take(np.array([[STAFF, y + 18 * way], [STAFF - 14, y + 26 * way], [STAFF + 14, y + 26 * way]]), 17)
    outer.take(np.array([[STAFF, y] for y in range(int(CROWN), int(ROOT), 8)]), 13)
    (nw, ne), (sw, se) = tips(STAFF, CROWN, -1), tips(STAFF, ROOT, 1)

    def along(places, hub, way, turns=1.12, left=.42, coils=()):
        *places, hub = np.array([*places, hub], float) * (1, long) + (0, places[0][1] * (1 - long))
        stem = outer.stem(np.concatenate([through(places), coil(places[-1], hub, way, turns, left)[1:]]), 4)
        for index, side, radius in coils:
            wound_in = coiled(outer, stem, places[index], side, radius, 1.08, .4)
            end, last = end_of(wound_in)
            size = min(32, radius * .72)
            outer.bear("painted", wound_in, end, last, size)
            outer.cover(end, last, size)
        end, last = end_of(stem)
        size = min(32, math.dist(places[-1], hub) * .74)
        outer.bear("painted", stem, end, last, size)
        outer.cover(end, last, size)
    along([nw, (234, 74), (194, 50)], (172, 95), -1, 1.1)
    along([nw, (240, 132), (212, 222), (232, 330), (206, 430), (226, 520), (206, 592)], (164, 592), 1, coils=((2, 1, 56), (4, 1, 37)))
    along([sw, (240, 1050), (212, 968), (232, 880), (206, 796), (228, 728), (202, 694)], (176, 720), -1, coils=((2, -1, 38), (4, -1, 57)))
    along([sw, (234, 1106), (228, 1172)], (176, 1172), 1, 1.12)
    along([ne, (400, 74), (520, 96), (640, 72), (738, 60)], (742, 90), 1, 1.0, .4)
    along([se, (396, 1088), (500, 1064), (610, 1090), (700, 1098)], (704, 1062), -1, 1.05, .42)
    outer.sprout(30, (17, 21), 21, range(0, 2), ["painted"], room=1.02, turn=(.3, .9), leave=.65)
    outer.sprout(28, (14, 24), 13, range(0, 2), ["painted"], room=1.0, turn=(.1, 1.2), leave=.65)
    for stem in list(outer.every()):            # a thorn wherever there is no leaf
        if not stem["order"] or stem.get("coil"):
            thorns(outer, stem)

    inner = Vine([(800, 140, 96, 850)], seed + 1)
    inner.stem(through([(846, 975), (858, 860), (838, 740), (858, 620), (838, 500), (858, 380), (838, 260), (850, 160)]), 1.3)
    inner.bear("trefoil", inner.stems[0], np.array([850, 160]), -1.2, 22)
    inner.cover((850, 160), -1.2, 22)
    inner.bear("node", inner.stems[0], np.array([846, 975]), 0, 3.6)
    fill(inner, 20, hairs=not seen_through)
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


def snail(bench: Bench, x: float, y: float, size: float, share: float):
    """Who walks on the vine: a snail as far as the shell, and from there a man in a red hood who blows a horn of gold.

    He is made in the order everything else is.
    """
    def here(points):
        return np.asarray(points, float) * size + (x, y)

    def part(shape, colour, line=1.4):
        bench.over.lay(contour(here(shape), line), LINE, bench.hour("pen", share))
        bench.paint(here(shape), colour, share)

    def glaze(shape, colour):
        bench.paint(here(shape), colour, share, "shade")

    def light(*points, width=(.5, 1.1, .4)):
        bench.trace(here(bend(*points, step=1.5)), width, share)
    flesh, slime = "#edcfb4", "#b9a26c"
    body = np.concatenate([bend((-66, -1), (-50, -7), (-34, -12), (10, -12), step=2), bend((10, -12), (30, -14), (28, -34), (34, -48), step=2)[1:],
                           bend((34, -48), (48, -50), (56, -44), step=2)[1:], bend((56, -44), (58, -22), (52, 0), (28, 0), step=2)[1:]])
    part(body, slime)
    glaze(np.concatenate([bend((-60, -1), (-10, -5), (36, -3), (50, -34), step=2), bend((50, -34), (56, -12), (46, 0), (28, 0), step=2)[1:]]), "#76622f")
    for along in np.linspace(-44, 40, 12):      # the wrinkles of the foot
        light((along, -1.6), (along + 1, -5), (along + 3.5, -7.5), width=(.8, .4))
    angle = np.linspace(0, math.tau, 46)[:-1]
    shell = np.stack([-15 + 35 * np.cos(angle), -42 + 33 * np.sin(angle)], 1)
    part(shell, BLUE, 1.7)
    turns = np.linspace(0, math.tau * 2.35, 90)
    reach = 33 * (1 - turns / turns[-1]) ** .86
    whorl = np.stack([-15 + reach * np.cos(1.2 - turns), -42 + reach * .95 * np.sin(1.2 - turns)], 1)
    bench.over.lay(ribbon(here(whorl[4:]), np.array([2.2, 1.5, 1.1]) * size), LINE, bench.hour("colour", share) + .1)
    inside = np.stack([-15 + (reach - 4.6) * np.cos(1.2 - turns), -42 + (reach - 4.6) * .95 * np.sin(1.2 - turns)], 1)[6:66]
    bench.glaze.lay(ribbon(here(inside), np.array([3, 7, 5, 2]) * size), SHADES[BLUE], bench.hour("shade", share))
    middle = np.stack([-15 + reach * np.cos(1.2 - turns), -42 + reach * .95 * np.sin(1.2 - turns)], 1)
    for step in range(8, 66, 4):                # white across each whorl, the finer the further in
        across = np.array([-15, -42]) - middle[step]
        out = across / np.hypot(*across)
        light(middle[step] + out * 2.4, middle[step] + out * (3 + reach[step] * .16), width=(.5, 1.0))
    horn = bend((68, -66), (84, -67), (100, -76), (112, -96), step=2)
    wide = np.interp(np.linspace(0, 1, len(horn)), [0, .6, .85, 1], [2.4, 5, 8, 17]) / 2
    ahead = headings(horn)
    across = np.stack([-ahead[:, 1], ahead[:, 0]], 1) * wide[:, None]
    trumpet = np.concatenate([horn + across, (horn - across)[::-1]])
    bench.gild(here(trumpet), share, .6)
    bench.over.lay(contour(here(trumpet), 1.3), LINE, bench.hour("pen", share))
    face = np.array([(48, -84), (58, -86), (63.5, -81), (64.5, -77), (69.5, -72.5), (65.6, -70.6), (67.4, -68), (66.6, -65.4), (65.6, -61), (60, -57.6), (52, -58), (46, -66)])
    part(face, flesh, 1.2)
    glaze([(52, -72), (58, -73), (60, -68), (56, -64), (51, -66)], "#cf7f6a")
    bench.over.lay(ribbon(here([(58.6, -77.4), (60.6, -78.2), (62.8, -77.2)]), (.8, 1.5, .8)), LINE, bench.hour("white", share))       # his eye, and its brow
    bench.over.lay(ribbon(here([(58, -80.6), (60.6, -82), (63.4, -80.4)]), (.5, 1.0, .5)), LINE, bench.hour("white", share))
    hood = np.concatenate([bend((62, -84), (56, -100), (36, -98), (33, -78), step=2), bend((33, -78), (31, -66), (24, -58), (20, -46), step=2)[1:],
                           [(27, -41), (31, -47), (37, -38), (41, -46), (48, -37), (51, -46), (58, -39)], bend((58, -39), (62, -48), (60, -55), (56, -57), step=2)[1:],
                           bend((56, -57), (46, -62), (46, -78), (62, -84), step=2)[1:-1]])
    tail = np.concatenate([bend((38, -91), (20, -112), (-2, -92), (-26, -104), step=2), bend((-26, -104), (-4, -84), (18, -100), (34, -82), step=2)[1:]])
    part(tail, RED)
    part(hood, RED)
    glaze(np.concatenate([bend((36, -90), (34, -70), (28, -56), (24, -46), step=2), bend((24, -46), (38, -44), (44, -60), (42, -80), step=2)[1:]]), SHADES[RED])
    glaze(bend((-20, -101), (-2, -88), (20, -103), (34, -84), step=2), SHADES[RED])
    light((42, -92), (52, -96), (58, -86))
    light((44, -58), (50, -50), (54, -44))
    light((30, -92), (16, -105), (2, -95), width=(.4, 1.0, .4))
    sleeve = np.concatenate([bend((44, -50), (58, -36), (70, -46), (82, -63), step=2), bend((82, -63), (86, -66), (87, -70), step=2)[1:], bend((87, -70), (72, -58), (62, -54), (52, -56), step=2)[1:]])
    part(sleeve, GREEN)
    light((52, -50), (64, -46), (76, -60))
    hand = turned(np.array([(0, -3), (5, -3.6), (8, -2), (8, 2), (4, 3.4), (0, 3)]), 82, -67.5, -.7)
    part(hand, flesh, 1.0)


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
        bench.gild(shape, share)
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
        bench.paint(stone, RED, share)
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
    bench.ground(whole, .5)                     # one cushion of gesso, gilded a length at a time
    for piece in range(count):
        within = (runs >= knots[piece] - 2) & (runs <= knots[piece + 1] + 2)
        bench.leaf(np.concatenate([at(runs[within], edge[within]), at(runs[within], -edge[within])[::-1]]), piece / count)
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
            strand = BLUE if side * (-1) ** index > 0 else ROSE
            painted_stem(bench, bend(foot, (foot + head) / 2 + ahead * 3.5, head, step=1), 2.6, strand, (share,) * 2, ("colour",), crossed=True)
            lean = math.atan2(*(across * side + ahead * chance.normal(.12, .16))[::-1])
            painted_leaf(bench, *head, lean, 23 * chance.uniform(.9, 1.08), colours[(index * 3 + (side > 0) * 2 + first) % 7], share, chance)


def staff(bench: Bench, x: float, top: float, bottom: float):
    """The plainer bar of the calendar: a strip of gold beside a rod that is blue, then rose, then blue."""
    shape = Path.polygon(np.concatenate([bend((x - 8, top), (x - 7.4, (top + bottom) / 2), (x - 8.2, bottom), step=20), bend((x + .6, bottom), (x + .2, (top + bottom) / 2), (x + .6, top), step=20)]))
    bench.ground(shape, .5)
    for y in np.arange(top, bottom, 118):
        bench.leaf(paths.intersect(shape, Path.rect(x - 20, y - 1, 40, 121)), (y - top) / (bottom - top), .6)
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
        bench.gild(clasp, .5)
        bench.over.lay(contour(clasp, 1.6), LINE, bench.hour("pen", .5))


def ring(x, y, outer_x, outer_y, inner_x, inner_y) -> Path:
    return paths.subtract(Path.ellipse(x, y, outer_x, outer_y), Path.ellipse(x, y, inner_x, inner_y))


def arc(x, y, across, down, start, end) -> np.ndarray:
    angle = np.radians(np.linspace(start, end, 12 + int(abs(end - start) * max(across, down) / 200) + (28 if across < 1 else 0)))
    return np.stack([x + across * np.cos(angle), y + down * np.sin(angle)], 1)


def serif(x: float, y: float, wide: float) -> Path:
    """The hairline that closes the end of an upright."""
    return outline(bend((x - wide / 2, y + .02), (x, y - .02), (x + wide / 2, y + .02), step=.04), .05)


@cache
def lombard(letter: str) -> Path:
    """A versal in a square of one unit: strokes that swell, closed by hairlines."""
    upright, round_bow = outline(bend((.2, .03), (.22, .5), (.2, .97), step=.05), (.2, .15, .15, .2)), outline(arc(.4, .5, .42, .44, -100, 100), (.05, .15, .26, .15, .05))
    strokes = {
        "d": [upright, serif(.2, .02, .34), serif(.2, .96, .34), round_bow],
        "i": [outline(bend((.5, .03), (.52, .5), (.5, .97), step=.05), (.26, .18, .18, .26)), serif(.5, .02, .46), serif(.5, .96, .46), Path.ellipse(.5, .5, .15, .09)],
        "m": [outline(arc(.36, .52, .3, .44, -95, -265), (.05, .14, .22, .14, .05)), outline(arc(.62, .52, .32, .44, -85, 85), (.05, .14, .22, .14, .05)),
              outline(bend((.5, .06), (.5, .5), (.5, .97), step=.05), (.12, .15, .2)), serif(.5, .96, .36)],
        "o": [ring(.5, .5, .46, .46, .26, .38)],
        "p": [upright, serif(.2, .02, .34), serif(.2, .96, .34), outline(arc(.36, .32, .42, .29, -100, 100), (.05, .14, .24, .14, .05))],
        "s": [outline(bend((.86, .24), (.7, -.02), (.14, .02), (.14, .3), step=.03), (.12, .06, .16)), outline(bend((.14, .28), (.14, .56), (.84, .44), (.84, .72), step=.03), (.16, .28, .16)),
              outline(bend((.84, .7), (.84, 1.02), (.26, 1.0), (.12, .76), step=.03), (.16, .06, .12))],
        "t": [outline(arc(.56, .56, .38, .4, -100, -300), (.06, .14, .26, .16, .05)), outline(bend((.06, .2), (.3, .0), (.66, .2), (.96, .04), step=.04), (.03, .15, .15, .03))],
        "q": [ring(.46, .46, .44, .45, .25, .37), outline(bend((.4, .7), (.62, .74), (.66, 1.02), (1.02, .9), step=.03), (.02, .17, .13, .03))],
        "e": [outline(arc(.54, .5, .36, .43, -52, -308), (.05, .1, .24, .24, .1, .05)), outline(bend((.2, .5), (.5, .52), (.9, .47), step=.05), (.07, .06, .1)),
              outline(bend((.76, .1), (.98, .3), (.98, .7), (.76, .9), step=.05), (.09, .03, .09))],
        "k": [upright, serif(.2, .02, .38), serif(.2, .96, .38),
              outline(bend((.26, .52), (.62, .46), (.4, .06), (.92, .08), step=.03), (.03, .1, .17, .04)),
              outline(bend((.4, .47), (.7, .5), (.56, .98), (1, .9), step=.03), (.03, .2, .16, .04))],
        "l": [outline(bend((.24, .02), (.26, .5), (.24, .9), step=.05), (.2, .15, .15, .18)), outline(bend((.04, .03), (.24, .06), (.46, .02), step=.05), .05),
              outline(bend((.06, .95), (.4, .84), (.66, 1.0), (.97, .6), step=.03), (.05, .13, .15, .02))],
        "a": [outline(bend((.52, .06), (.34, .5), (.1, .94), step=.04), (.06, .09, .1)), outline(bend((.44, .06), (.68, .5), (.82, .94), step=.04), (.12, .22, .22)),
              outline(bend((.24, .62), (.5, .56), (.72, .62), step=.04), .06), outline(bend((.1, .1), (.4, .0), (.66, .08), step=.04), .07),
              outline(bend((0, .95), (.12, .92), (.26, .95), step=.04), .05), outline(bend((.64, .95), (.82, .92), (1, .95), step=.04), .05)],
    }
    if letter not in strokes:
        raise ValueError(f"there is no gold letter {letter!r} for the head of a verse: there are {' '.join(sorted(strokes))}")
    return paths.union(*strokes[letter])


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
    bench.gild(shape, share, .5)
    line = min(1.5, size * .036)
    bench.paint(paths.subtract(ground, field, shape), outside, share)
    bench.paint(paths.subtract(field, shape), inside, share)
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
                                            "k": (), "l": ((.55, .43, .11, 1, 2.2),)}.get(letter, ((.5, .5, .09, 1, 0),)):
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
    bench.gild(paths.subtract(Path.rect(x, y, wide, high), plate), .2, .6)
    across, down = 70, 88
    eye = Path.ellipse(cx, cy, across, down)
    tail = outline(bend((cx + 26, cy + 82), (cx + 66, cy + 66), (cx + 62, cy + 116), (right - 11, cy + 88), step=2), (2, 15, 22, 17, 2))
    body = paths.subtract(paths.union(Path.ellipse(cx, cy, 99, 101), tail), eye)
    bench.ground(eye, .3)                       # one cushion, and it takes four leaves to cover it, each lapped over the last
    for index, (side, up) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        torn = ragged(min(cx, cx + side * across) - 2, min(cy, cy + up * down) - 2, across + 2, down + 2, chance)
        bench.leaf(paths.intersect(eye, Path.polygon(torn)), .3 + index * .02, .32)
    for turn in range(76):                      # pressed with a point round the edge: a pit, whose sides look every way, so that one of them always finds the window
        angle = math.tau * turn / 76
        spot = np.array([cx + across * .94 * math.cos(angle), cy + down * .94 * math.sin(angle)])
        for side in np.arange(6) * math.tau / 6:
            wedge = spot + 1.5 * np.array([(0, 0), (math.cos(side), math.sin(side)), (math.cos(side + 1.05), math.sin(side + 1.05))])
            bench.gold.lay(wedge, (.5 - .17 * math.cos(side + .52), .5 - .17 * math.sin(side + .52), BRUNI), bench.hour("burnish", .38) + .004 * turn)
    bench.paint(paths.subtract(plate, body, eye), BLUE, .05)
    bench.paint(body, ROSE, .12)
    # The letter is glazed deeper toward both its edges, and the middle of it is left as it was laid.
    for shape in (ring(cx, cy, 99, 101, 95, 97.5), ring(cx, cy, 73, 91, across, down)):
        bench.paint(shape, SHADES[ROSE], .1, "shade")
    bench.paint(ring(cx, cy, 91.5, 98.5, 77.5, 90), "#c98287", .12, "shade")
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
    for spot in np.argwhere(~vine.taken[int(cy - down):int(cy + down), int(cx - across):int(cx + across)]):
        place = spot[::-1] + (int(cx - across), int(cy - down))
        if vine.is_free(place + disc(6)):       # and a berry wherever nothing would go
            vine.take(place[None], 9)
            bench.over.lay(Path.circle(*map(float, place), 3.4), LINE, bench.hour("pen", .5), 2.4)
            bench.paint(Path.circle(*map(float, place), 3.4), (BLUE, RED)[int(place[1]) % 2], .5)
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
        bench.gild(Path.rect(edge, y - half, cap, high), share)
        bench.over.lay(Path.rect(edge, y - half, cap, high), LINE, bench.hour("colour", share) + .1, 1.4)
    a, b = left + cap, right - cap

    def coat(shape, colour):
        bench.paint(shape, colour, share)
        bench.over.lay(shape, LINE, bench.hour("colour", share) + .05, 1.3)
    if pattern == 0:                                            # two lengths that meet at a ball of gold
        ball = Path.ellipse(middle, y, high * .62, half)
        bench.gild(ball, share)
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
            bench.gild(eye, share, under=.2)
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
            bench.gild(gap, share)
            coat(Path.polygon([(left_x, y - half), (left_x + wide * .55, y - half), (left_x + wide * .55 + lean, y + half), (left_x + lean, y + half)]), (BLUE, ROSE)[index % 2])
            for spot in (.2, .5, .8):
                bench.trace(bend((left_x + lean * spot + wide * .16, y - half + high * spot + 1.6), (left_x + lean * spot + wide * .4, y - half + high * spot - 1.6), step=1), (.6, 1.2), share)
    else:                                                       # teeth of the two colours, that bite across a line of gold
        count = max(4, round((b - a) / 20))
        wide = (b - a) / count
        bench.ground(Path.rect(a, y - half, b - a, high), share)
        for index in range(math.ceil((b - a) / 60)):
            bench.leaf(Path.rect(a + index * 60, y - half, min(61, b - a - index * 60), high), share)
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


def write_lesson(script: Script, bench: Bench, lesson: list):
    lines_given = sum(len(lines) for _, _, *lines in lesson)
    if lines_given != LINES:
        raise ValueError(f"the page is ruled for {LINES} lines and the lesson has {lines_given}")
    row, share, pattern = 0, 0, 0
    pace = .86 / (LINES - 1)
    for letter, deep, *lines in lesson:
        for index, words in enumerate(lines):
            y = HEAD + (row + 1) * PITCH - 11
            left = RECTO
            if letter == "Q":
                left += 249
                if not index:
                    with bench.turn(.6, .68):
                        great_initial(bench, RECTO, HEAD + row * PITCH + 6, 236, 5 * PITCH - 12)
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
                        line_filler(bench, end + 9, RECTO + MEASURE, y - NIB * X_HEIGHT / 2, 25, pattern % 4, row / LINES)
                    pattern += 1
            if letter and letter not in ("red", "Q") and not index:
                share += 1
                with bench.turn(.68, .72):
                    champie(bench, letter, RECTO, y - NIB * X_HEIGHT / 2 - (PITCH - 5) / 2, PITCH - 5, row / LINES, share % 2 == 0)
            row += 1


#: A month as its name, its days, the feasts and the golden numbers of them, the letter of its first day, and the days its nones and its ides fall on.
DECEMBER = "^decembre", 31, FEASTS, NUMBERS, "f", 5, 13
NOVEMBER = "^nouembre", 30, FEASTS_BEHIND, NUMBERS_BEHIND, "d", 5, 13


def write_calendar(script: Script, bench: Bench, month: tuple):
    name, days, feasts, numbers, first, nones, ides = month
    side = 2 * PITCH - 10
    with bench.turn(.3, .38):
        champie(bench, "k", VERSO, HEAD + 3, side, 0, True)
        champie(bench, "l", VERSO + side + 3, HEAD + 3, side, .2, False)
    left = VERSO + 2 * side + 18
    script.line(f"{name} a .{roman(days)}.", left, HEAD + PITCH - 11, 6, (.8, .83), RUBRIC)
    script.line("iours. la lune .xxx.", left, HEAD + 2 * PITCH - 11, 5.7, (.83, .86), RUBRIC)
    top = HEAD + 2 * PITCH + 6
    pitch = (FOOT - top) / 31
    nib = SMALL_NIB
    for day in range(1, days + 1):
        y = top + day * pitch - 5.5
        when = .79 * (day - 1) / 31
        number, letter = numbers[day - 1], "abcdefg"[("abcdefg".index(first) + day - 1) % 7]
        if number != ".":
            script.line(number, VERSO + 2, y, nib, (.86 + day * .0008, .8608 + day * .0008), (AZURE, RUBRIC)[day % 2])
        if letter == "a":
            with bench.turn(.33, .38):
                champie(bench, "a", VERSO + 61, y - 17, 19, day / 31, day % 2 == 0, False)
        else:
            script.line(letter, VERSO + 66, y, nib, (when, when + .006))
        ahead, before = (nones + 1 - day, "no") if day <= nones else (ides + 1 - day, "id") if day <= ides else (days + 2 - day, "kl")
        words = "kl" if day == 1 else {"no": "nonas", "id": "idus"}[before] if ahead == 1 else f"{roman(ahead)} {before}"
        script.line(words, VERSO + 100, y, nib, (when + .006, when + .02))
        feast = feasts[day - 1]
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
            shape = turned(ivy(np.random.default_rng(SEED + 9 + up), "painted" if colour else "gilt")[0], *foot, lean, 34)
            bench.page.lay(contour(shape, .8), LEAD, bench.hour("plan", share))
            bench.page.lay(ribbon(stalk, .8), LEAD, bench.hour("plan", share))
            if index >= 4:
                painted_stem(bench, stalk, 2.6, BLUE, (share, share), tuple(part for part in done if part != "shade"))
            if index == 2 and not colour:       # leaf is laid in a square larger than its place, and what has no size under it is brushed away
                x0, y0 = shape.mean(0)
                rag = np.concatenate([np.linspace(a, b, 9)[:-1] + chance.normal(0, 1.0, (8, 2)) for a, b in zip([(-18, -20), (19, -18), (18, 20), (-19, 19)], [(19, -18), (18, 20), (-19, 19), (-18, -20)])])
                bench.ground(shape, share)
                bench.gold.lay(rag + (x0, y0), (.5, .5, MAT), bench.hour("leaf", share))
            elif index or colour:
                painted_leaf(bench, *foot, lean, 34, colour, share, seed, done, gilt=index != 1)
        words = f"{roman(index + 1)}. {name}"
        nib = 2.15
        script.line(words, x - advance(words) * nib / 2, y + 66, nib, (index / 8, index / 8 + .1), RUBRIC)


def reckoning(script: Script, bench: Bench):
    """What the illuminator is owed for, counted: written small in lead at the foot of the leaf, as it was for whoever paid."""
    count = bench.count
    words = (f"cy sont fueilles dor .{roman(count['leaves'])}. boutons dor .{roman(count['buds'])}. fueilles de couleur .{roman(count['colour'])}. fleurs .{roman(count['flowers'])}. "
             f"champies .{roman(count['champies'])}. lettres .{roman(count['letters'])}.")
    script.line(words, VERSO, 1276, 1.9, (.5, 1), "#77706a", part="white")


# ---- the skin and what shows through it -------------------------------------------------------------------------------

def leaf_edge(side: int, slip: float, chance: np.random.Generator, rough: float = 1.0) -> np.ndarray:
    """The outline of a leaf of skin, `slip` further out than the one over it: cut straight, and moved since by the damp."""
    fold, fore = FOLD, FOLD + side * (LEAF_WIDTH + slip)
    top, foot = -2 + slip * .2, HEIGHT + slip * .34

    def wander(a, b, much):
        line, share = np.linspace(a, b, 60), np.linspace(0, 1, 60)
        off = sum(much / k ** .8 * chance.uniform(-1, 1) * np.sin(math.pi * k * share) for k in range(1, 8))
        way = (np.array(b, float) - a) / math.dist(a, b)
        return line + off[:, None] * np.array([-way[1], way[0]])
    return np.concatenate([wander((fold, top + 3), (fore, top), 3 * rough), wander((fore, top), (fore - side * 2, foot), 2.4 * rough), wander((fore - side * 2, foot), (fold, foot - 4), 3 * rough)])


def skins(bench: Bench):
    """The boards of the book, its leaves under the two that are open, and those, pricked down their margins and ruled from prick to prick."""
    chance = np.random.default_rng(SEED + 6)
    page = bench.page
    for side in (-1, 1):
        for out, colour in ((37, "#4a150f"), (35.5, "#7d2a1d"), (33.5, "#8f3322")):         # sheepskin over oak, dyed red and turned over the edge
            page.lay(leaf_edge(side, out, chance, .3), colour, 0)
        slips = np.sort(chance.uniform(1.5, 25, 17))[::-1]       # the leaves lie fanned toward the fore-edge, no two gaps alike
        for index, slip in enumerate(slips):
            shape = leaf_edge(side, slip, chance, .8)
            page.lay(shape, "#6f5b3e", 0)
            thick = chance.uniform(.45, 1.1)
            page.lay(shape - (side * thick, thick * .8), ("#d9c9a6", "#e6dac0", "#cdb98f", "#e2d3b2")[chance.integers(4)], 0)
            if index % 5 == 2:                  # the gilding of the cut edge, on the few leaves that catch it
                edge = shape[62:118]
                page.lay(ribbon(edge[int(chance.integers(0, 12)):int(chance.integers(30, 56))] - (side * .3, 0), (.1, 1.0, .7, .1)), "#d9a63f", 0)
        page.lay(leaf_edge(side, .8, chance), "#a3947a", 0)
        page.lay(leaf_edge(side, 0, chance), SKIN, 0)
    page.lay(np.array([(FOLD - .7, 0), (FOLD + .7, 0), (FOLD + .7, HEIGHT - 3), (FOLD - .7, HEIGHT - 3)]), "#4a3d2b", 0)
    for top in (150, 505, 860):                             # the sewing, seen where a gathering is open at its middle
        thread = bend((FOLD - .4, top), (FOLD + .6, top + 90), (FOLD - .2, top + 190), step=6)
        page.lay(ribbon(thread, 3.2), "#6b5b43", 0)
        page.lay(ribbon(thread - (.3, 0), 2.0), "#f6f0e2", 0)

    def rule(ax, ay, bx, by, first, last):
        line = np.linspace((ax, ay), (bx, by), max(8, int(math.dist((ax, ay), (bx, by)) / 14)))
        page.run(ribbon(line, chance.uniform(.45, .95, len(line))), RULING, hour("rule", np.linspace(first, last, len(line))), 4)
    for sheet, (origin, inner, outer) in enumerate(((VERSO, FOLD - 6, 22), (RECTO, FOLD + 6, WIDTH - 22))):
        for index in range(LINES + 1):                      # an awl through the whole gathering: a hole, and the lip it raised
            x, y = outer + (6 if sheet == 0 else -6), HEAD + index * PITCH
            time = hour("rule", .06 * (sheet + index / LINES))
            page.lay(Path.circle(x + .7, y + .8, 1.8), "#fbf6ea", time)
            page.lay(Path.circle(x, y, 1.45), "#5d4c36", time)
        near, far = origin - 5, origin + MEASURE + 5
        for index, x in enumerate((near, far)):
            rule(x, 18, x, HEIGHT - 18, .14 + sheet * .4 + .04 * index, .18 + sheet * .4 + .04 * index)
        for index in range(LINES + 1):
            y = HEAD + index * PITCH
            across = index in (0, 1, LINES - 1, LINES)      # the first and the last two lines run to the edge of the leaf
            if sheet == 0 and not across:
                continue
            a, b = (inner, outer) if across else (near, far)
            rule(min(a, b), y, max(a, b), y, .22 + sheet * .4 + index * .018, .236 + sheet * .4 + index * .018)
    top = HEAD + 2 * PITCH + 6
    for day in range(1, 31):
        y = top + day * (FOOT - top) / 31
        rule(VERSO - 5, y, VERSO + MEASURE + 5, y, .26 + .01 * day, .268 + .01 * day)
    for index, x in enumerate((VERSO + 54, VERSO + 89, VERSO + 182)):
        rule(x, top, x, FOOT, .96 + index * .01, .97 + index * .01)


def behind() -> Graphics:
    """What is on the other side of the two leaves, as it is seen from this one: November, and the page the lesson goes on to.

    The two leaves are one sheet, which was written and painted on its other face first. Both faces were ruled from the
    same holes, so the lines and the bars of one lie on those of the other, and only the writing runs the other way.
    """
    ghost = laid(Graphics(*FRAME))
    grown = Bench(SEED + 20)
    outer, inner = grow_verso(SEED + 21, .86, seen_through=True)
    painted_vine(grown, outer, (0, 1), lambda stem: BLUE)
    pen_vine(grown, inner, (0, 1))
    staff(grown, STAFF, CROWN - 2, ROOT + 2)
    pen_vine(grown, grow_recto(SEED + 22, seen_through=True), (0, 1))
    for bar in (LEFT_BAR, RIGHT_BAR):
        twined_bar(grown, (bar, CROWN), (bar, ROOT))
    twined_bar(grown, (LEFT_BAR + 6, FOOT_BAR), (RIGHT_BAR - 6, FOOT_BAR))
    calendar, lesson = Bench(SEED + 23), Bench(SEED + 24)
    write_calendar(Script(calendar), calendar, NOVEMBER)
    write_lesson(Script(lesson), lesson, LESSON_BEHIND)

    def through_skin(colour):
        """How much of a colour the skin lets by: metal and azurite stop the light altogether, a lake hardly."""
        if isinstance(colour, tuple):
            return "#a08f6e70" if colour[2] in (BRUNI, SHELL) else None
        if colour in (LEAD, WHITE):
            return None
        return {LINE: "#4f4840d8", BLUE: "#64749868", AZURE: "#4f5a78b0", ROSE: "#b88f9660", RED: "#c08c7c60", RUBRIC: "#b9877c90", GREEN: "#71826ca0"}.get(colour, "#4e4a4698" if colour in INKS else None)
    for bench, middle in ((grown, None), (calendar, VERSO + MEASURE / 2), (lesson, RECTO + MEASURE / 2)):
        with ghost.state():
            if middle is not None:
                ghost.translate(2 * middle, 0)
                ghost.scale(-1, 1)
            for sheet in (bench.page, bench.gold, bench.over):
                put(ghost, [(paint, mark[2]) for mark in sorted(sheet.marks, key=lambda mark: mark[0]) if (paint := through_skin(mark[1]))])
    return ghost


# ---- the light -------------------------------------------------------------------------------------------------------

# Two passes, because only the gold shows the room. GROUND is all the rest, and is made again only when a mark was added:
# `input0` is the page with its ruling and its ink, `input1` the gold, `input2` the paint and the pen, `input3` the
# glazes, spread a little, `input4` what is on the other side. It leaves a hole where gold is to be seen, which LIGHT
# fills in every frame. The surface of a world would light a drawing in relief too, but it takes one roughness and one
# relief from a drawing laid over a body, and leaves out what is wanted here: an edge of earth where the leaf stopped, a
# leaf not yet burnished beside one that is, a lean for every piece, and a hair of ink kept to its pixel.
COMMON = """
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
// Where a place in the picture is on the opening, from the top of the left leaf.
fn on_page(uv: vec2<f32>) -> vec2<f32> {
    let f = uv * frame.resolution / frame.pixel_ratio - params.middle;
    return vec2<f32>(params.slant.x * f.x + params.slant.y * f.y, params.slant.x * f.y - params.slant.y * f.x) + params.half;
}
"""
GROUND = COMMON + """
// How high the skin lies: it is drawn into the fold, and it has cockled across from where it was held.
fn lie(p: vec2<f32>) -> f32 {
    let away = abs(p.x - params.half.x);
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
// The slope of oak the book lies on: a board sawn beside the heart of its log, so that the rings of the tree, near
// enough round, are cut through as long lines that crowd together where the cut runs across them.
fn desk(f: vec2<f32>) -> vec3<f32> {
    let board = floor((f.y + 1000.0) / 430.0);
    let across = fract((f.y + 1000.0) / 430.0) * 430.0;
    let own = board * 37.0;
    let heart = vec2<f32>(across - 150.0 - 60.0 * chance(vec2<f32>(board, 3.0)) + f.x * 0.035 + 12.0 * noise(vec2<f32>(f.x * 0.004 + own, own)), 46.0 + 0.05 * f.x);
    let ring = length(heart) / 11.0 + 0.5 * noise(vec2<f32>(f.x * 0.01, across * 0.05) + own);
    let year = fract(ring);
    let pores = exp(-year * 4.5) * (0.55 + 0.45 * noise(vec2<f32>(f.x * 0.10, across * 1.6) + own));      // the wood of spring is open, and dirt has filled it
    let seam = smoothstep(2.6, 0.4, min(across, 430.0 - across));
    return vec3<f32>(0.37, 0.255, 0.165) * (0.92 + 0.16 * chance(vec2<f32>(floor(ring), own))) * (1.0 - 0.38 * pores) * (1.0 - 0.7 * seam);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let p = on_page(uv);
    let toward = normalize(vec2<f32>(-0.62, -0.78));
    let page = sample(input0, uv);
    let beyond = p - params.half - toward * -13.0;
    let clear = length(max(abs(beyond) - params.half - vec2<f32>(24.0, 0.0), vec2<f32>(0.0)));
    let wood = desk(uv / unit - params.middle) * mix(0.16, 1.0, smoothstep(-6.0, 46.0, clear)) * (1.25 - 0.36 * dot(uv - 0.5, -toward) - 0.1);
    if page.a < 0.004 { return vec4<f32>(wood, 1.0); }
    let slope = vec2<f32>(lie(p + vec2<f32>(2.0, 0.0)) - lie(p - vec2<f32>(2.0, 0.0)), lie(p + vec2<f32>(0.0, 2.0)) - lie(p - vec2<f32>(0.0, 2.0))) / 4.0;
    let out = max(abs(p.x - params.half.x) - params.half.x, max(-p.y, p.y - params.half.y * 2.0));
    let leaf = smoothstep(2.0, 0.0, out);                   // the open leaves, and not the edges of the ones under them

    // The nap of the flesh side, scraped one way, and the skin a little yellower where it was thick.
    let nap = noise(p * vec2<f32>(1.1, 0.8)) * 0.5 + noise(p * vec2<f32>(2.3, 2.0) + 9.0) * 0.5 - 0.5;
    let thick = noise(p * 0.004 + 2.0) * 0.6 + noise(p * 0.013) * 0.4;
    var skin = page.rgb / page.a;
    let bare = smoothstep(0.72, 0.84, min(skin.r, min(skin.g, skin.b))) * leaf;
    skin *= 1.0 + 0.030 * nap * bare;
    skin *= mix(vec3<f32>(1.0), mix(vec3<f32>(0.970, 0.955, 0.922), vec3<f32>(1.012, 1.014, 1.02), thick), bare);
    // What is on the other side comes through as a grey, the more of it the thinner the skin, and not where ink lies over it.
    let other = sample(input4, uv);
    skin *= 1.0 - (vec3<f32>(1.0) * other.a - other.rgb * 0.72) * bare * mix(0.25, 0.09, smoothstep(0.30, 0.70, thick));
    // A vein that the blood was not all out of: a faint line that forks, where the skin was thin.
    let own = p + select(0.0, 517.0, p.x > params.half.x);
    let at = vessel(own);
    let steep = length(vec2<f32>(vessel(own + vec2<f32>(3.0, 0.0)) - at, vessel(own + vec2<f32>(0.0, 3.0)) - at)) / 3.0;
    let vein = smoothstep(2.6, 0.2, abs(at) / max(steep, 0.0012)) * smoothstep(0.0012, 0.0030, steep) * smoothstep(0.50, 0.32, thick);
    skin *= 1.0 - vein * bare * vec3<f32>(0.026, 0.042, 0.062);
    // The corner a leaf is turned by is dark with thumbs, on it and on every leaf under it, and the dirt sits in the nap.
    let corner = (vec2<f32>(params.half.x - abs(p.x - params.half.x), params.half.y * 2.0 - p.y) - vec2<f32>(6.0, 78.0)) / vec2<f32>(64.0, 104.0);
    let thumbed = exp(-dot(corner, corner)) * (0.55 + 0.9 * noise(p * 0.06 + 3.0) * noise(p * 0.8));
    skin *= 1.0 - thumbed * (0.6 + 0.8 * (1.0 - leaf)) * vec3<f32>(0.17, 0.22, 0.29);
    // Ink of iron and gall bites where it lay wet and leaves the nap bare between.
    let bitten = (1.0 - bare) * leaf * smoothstep(0.52, 0.95, noise(p * 1.35 + 31.0));
    skin += bitten * vec3<f32>(0.085, 0.066, 0.045) * smoothstep(0.55, 0.25, skin.r);
    let lit = clamp(1.0 + 0.54 * dot(slope, toward), 0.35, 1.03);
    var color = skin;

    // A leaf stands off the skin by the thickness of a card: a hair of shade on the side away from the light, and no more.
    let gold = sample(input1, uv);
    let side = sample(input1, uv + unit * toward * 1.5);
    let raised = 1.0 - smoothstep(0.02, 0.10, abs(side.b / max(side.a, 0.01) - 0.7));                      // gold used as ink has no cushion
    color *= 1.0 - 0.42 * side.a * (1.0 - raised) * (1.0 - gold.a);

    // The pots. Azurite is ground coarse, or it is grey: its grains sank while the coat was wet, and lie thickest along the
    // lower edge of a field and where the skin is hollow. Lead white stands up and keeps the light from what is under it.
    let over = sample(input2, uv);
    if over.a > 0.004 {
        var paint = over.rgb / over.a;
        // A glaze is the same colour with more gum, drawn out wet over the flat coat, and stays off the ink.
        let wet = sample(input3, uv);
        if wet.a > 0.004 {
            let coat = smoothstep(0.24, 0.40, max(paint.r, max(paint.g, paint.b))) * (1.0 - smoothstep(0.72, 0.86, min(paint.r, min(paint.g, paint.b))));
            paint = mix(paint, wet.rgb / wet.a, wet.a * coat * 0.9);
        }
        let blue = clamp((paint.b - paint.r) * 1.8, 0.0, 1.0);
        let below = sample(input2, uv + vec2<f32>(0.0, unit.y * 7.0));
        let ended = 1.0 - clamp((below.b - below.r) * 1.8, 0.0, 1.0);
        let settled = clamp(0.85 * ended + 1.5 * (noise(p * 0.045 + 8.0) - 0.42), 0.0, 1.0);
        let grain = noise(p * 1.7 + 3.0) - 0.5;
        paint *= 1.0 - blue * settled * (0.10 - 0.42 * grain) + 0.07 * (noise(p * 0.11 + 21.0) - 0.5) + 0.05 * grain;
        let white = smoothstep(0.80, 0.93, min(paint.r, min(paint.g, paint.b)));
        let nearer = sample(input2, uv + unit * toward * 0.7);
        let shut = smoothstep(0.80, 0.93, min(nearer.r, min(nearer.g, nearer.b))) * (1.0 - white);
        paint *= 1.0 - 0.30 * shut;
        color = mix(color, paint, over.a);
    }
    color = clamp(color * pow(vec3<f32>(lit), vec3<f32>(0.86, 1.0, 1.24)), vec3<f32>(0.0), vec3<f32>(1.0));
    let shown = 1.0 - gold.a * (1.0 - over.a);
    let kept = mix(select(color, vec3<f32>(0.0), gold.a > 0.99 && over.a < 0.01), color, shown);
    return vec4<f32>(mix(wood, kept, page.a) * shown, shown);
}
"""

# `input0` is GROUND, `input1` the gold and `input2` the gold spread a little, which is how its cushion falls away at
# the edge.
LIGHT = COMMON + """
// The room a burnished thing sees, by where in it a ray goes: a limewashed wall, warm with the light on it, and one
// tall window. Leaf that faces the wall is a deep yellow, since what comes back from it has been gold twice over.
fn room(ray: vec2<f32>) -> vec3<f32> {
    let q = abs(ray - params.light) / vec2<f32>(1.0, 1.9);
    let window = smoothstep(0.58, 0.10, length(q)) * 0.66 + smoothstep(0.25, 0.15, max(q.x, q.y)) * 0.50 + smoothstep(0.15, 0.03, length(q)) * 0.45;       // the sky in it, and what it lights round about
    let wall = smoothstep(-0.8, 0.9, dot(ray - params.light * 0.5, vec2<f32>(-0.62, -0.78)));
    return mix(vec3<f32>(0.52, 0.40, 0.16), vec3<f32>(0.80, 0.68, 0.42), wall) + vec3<f32>(1.02, 1.04, 1.02) * window;
}
fn lean_at(uv: vec2<f32>) -> vec3<f32> {
    let there = sample(input1, uv);
    return there.rgb / max(there.a, 0.01);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let ground = sample(input0, uv);
    let p = on_page(uv);
    let f = uv / unit - params.middle;
    // The window falls on the skin too, broad and faint, and goes over it with the light on the gold.
    let away = (f - vec2<f32>(params.light.x * 1150.0, params.light.y * 1150.0 - 120.0)) / vec2<f32>(1500.0, 1300.0);
    let fall = 1.035 - 0.13 * dot(away, away) / (0.35 + length(away));
    if ground.a > 0.998 { return vec4<f32>(ground.rgb * fall, 1.0); }

    let toward = normalize(vec2<f32>(-0.62, -0.78) + params.light * 0.5);
    let made = lean_at(uv);
    let stage = made.b;
    let hop = unit * 0.6;
    let height = sample(input2, uv).a;
    let rise = vec2<f32>(sample(input2, uv + vec2<f32>(hop.x, 0.0)).a - sample(input2, uv - vec2<f32>(hop.x, 0.0)).a,
                         sample(input2, uv + vec2<f32>(0.0, hop.y)).a - sample(input2, uv - vec2<f32>(0.0, hop.y)).a);
    let wide = unit * 2.2;
    let crown = vec2<f32>(sample(input2, uv + vec2<f32>(wide.x, 0.0)).a - sample(input2, uv - vec2<f32>(wide.x, 0.0)).a,
                          sample(input2, uv + vec2<f32>(0.0, wide.y)).a - sample(input2, uv - vec2<f32>(0.0, wide.y)).a);     // gesso sinks a little toward its edge as it dries
    let facing = clamp(dot(rise, -toward), -1.0, 1.0);      // light comes from above, and on the near side the edge turns up to it
    var metal = vec3<f32>(0.90, 0.83, 0.77) * (1.0 - 0.4 * facing);                                       // gesso
    let bole = vec3<f32>(0.60, 0.285, 0.20) * (1.0 - 0.5 * facing) * (0.93 + 0.14 * noise(p * 0.9));
    if stage > 0.2 { metal = bole; }
    if stage > 0.4 {                                        // leaf only laid down, which sends the light every way
        metal = pow(vec3<f32>(1.0, 0.62, 0.17) * (0.62 - 0.22 * facing) * (0.85 + 0.3 * noise(p * 1.7)), vec3<f32>(1.0 / 2.2));
    }
    if stage > 0.6 {                                        // and gold ground to powder in gum
        metal = pow(vec3<f32>(0.47, 0.232, 0.026) * (0.85 + 1.5 * smoothstep(0.62, 0.95, noise(p * 2.6))), vec3<f32>(1.0 / 2.2));
    }
    if stage > 0.78 {
        // The tooth followed the shape until no stroke of it was left; what is left is that the gesso was never quite level.
        let uneven = vec2<f32>(noise(p * 0.028 + 11.0) - 0.5, noise(p * 0.028 + 47.0) - 0.5) * 0.17 + vec2<f32>(noise(p * 0.10 + 5.0) - 0.5, noise(p * 0.10 + 83.0) - 0.5) * 0.10;
        // A bubble in the gesso is a pit in the gold.
        let cell = floor(p / 15.0);
        let bubble = (cell + 0.2 + 0.6 * vec2<f32>(chance(cell + 3.0), chance(cell + 57.0))) * 15.0 - p;
        let pit = select(0.0, smoothstep(1.3, 0.3, length(bubble)), chance(cell + 91.0) < 0.07);
        let here = made.rg;
        let lap = abs(here - lean_at(uv - vec2<f32>(hop.x, 0.0)).rg) + abs(here - lean_at(uv - vec2<f32>(0.0, hop.y)).rg);      // where one leaf ends upon another
        let normal = normalize(vec3<f32>(-rise * 0.40 - crown * 0.10 + (here - 0.5) * 1.5 + uneven + bubble * 0.35 * pit, 1.0));
        let eye = normalize(vec3<f32>(-f.x, -f.y - 30.0, 1650.0));
        let ray = 2.0 * dot(normal, eye) * normal - eye;
        let seen = room(ray.xy);
        metal = vec3<f32>(1.0, 0.640, 0.170) * seen;
        metal = pow(metal / (1.0 + metal * 0.13), vec3<f32>(1.0 / 2.2)) * (1.0 - 0.35 * smoothstep(0.01, 0.06, lap.x + lap.y) * step(lap.x + lap.y, 0.13));
        // At the edge the leaf had least to hold to, and there the earth comes through it.
        let torn = smoothstep(0.66, 0.90, noise(p * 0.75 + 5.0) + (0.80 - height) * 0.85) * 0.85;
        metal = mix(metal, bole, max(torn, pit * 0.35));
    }
    return vec4<f32>(clamp((ground.rgb + metal * (1.0 - ground.a)) * fall, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


# Leaf that nothing holds down: thinner than breath, it falls in folds, and each face between them looks another way.
CRUMPLED = COMMON + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = on_page(uv) + params.lot * vec2<f32>(311.0, 173.0);
    let drawn = p + 7.0 * vec2<f32>(noise(p * 0.05), noise(p * 0.05 + 40.0));
    var nearest = 9.0;
    var next = 9.0;
    var face = vec2<f32>(0.0);
    let cell = floor(drawn / 15.0);
    for (var i = -1; i <= 1; i++) {
        for (var j = -1; j <= 1; j++) {
            let there = cell + vec2<f32>(f32(i), f32(j));
            let away = length(there + vec2<f32>(chance(there), chance(there + 19.0)) - drawn / 15.0);
            if away < nearest {
                next = nearest;
                nearest = away;
                face = there;
            } else if away < next { next = away; }
        }
    }
    let looks = 0.5 * chance(face + 7.0) + 0.5 * noise(p * 0.02 + 60.0);
    let fold = smoothstep(0.07, 0.0, next - nearest);
    let light = 0.50 + 0.34 * looks + 0.20 * fold * (chance(face + 31.0) - 0.3) + 0.05 * params.lot + 0.06 * (noise(p * 0.9) - 0.5);
    return vec4<f32>(pow(vec3<f32>(1.0, 0.62, 0.17) * light, vec3<f32>(1.0 / 2.2)), 1.0);
}
"""


@sketch(size=FRAME, pixel_ratio=2, capture_at=DONE, duration=DONE + SWEEP, tags=("ornament", "lettering"))
def book_of_hours():
    clock = use_time()
    bench = Bench()
    script = Script(bench)
    skins(bench)
    with bench.turn(0, .42):
        write_calendar(script, bench, DECEMBER)
    with bench.turn(.42, .97):
        write_lesson(script, bench, LESSON)
        script.line("xiiij", WIDTH - 74, 32, 3.4, (.95, .99), RUBRIC)

    outer, inner = grow_verso(SEED + 1)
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
        pen_vine(bench, grow_recto(SEED), (0, 1))
        snail(bench, *SNAIL, .9)
    with bench.turn(.97, 1), bench.uncounted():
        model(script, bench)
    reckoning(script, bench)
    lots = [bench.loose[lot::4] for lot in range(4)]        # which of four crumplings a square of leaf has
    laid_first, rubbed_last = min(square[0] for square in bench.loose), max(square[1] for square in bench.loose)

    window = signal((0.0, 0.0))
    held = {"at": None, "whole": False}
    where = dict(middle=(FRAME[0] / 2 + PLACED[0], FRAME[1] / 2 + PLACED[1]), half=(WIDTH / 2, HEIGHT / 2), slant=(math.cos(SLANT), math.sin(SLANT)))
    onto = np.array([(math.cos(SLANT), math.sin(SLANT)), (-math.sin(SLANT), math.cos(SLANT)), (0, 0)])      # from the page to the picture, whose own pen the crumpled leaf is laid with
    onto[2] = where["middle"] - np.array(where["half"]) @ onto[:2]
    ghost, cushion, ground = behind(), Graphics(*FRAME), Graphics(*FRAME)

    @use_frame
    def work(frame: Frame):
        """Adds what is done by now, and once all is, sends the light over the gold; a pointer on the page moves it by hand."""
        page, gold, over, glaze = [sheet.draw(frame.time) for sheet in (bench.page, bench.gold, bench.over, bench.glaze)]
        if gold or not held["whole"]:
            cushion.clear()
            cushion.image(stack(bench.gold.pen).blurred(.62), 0, 0, *FRAME)
        if page or gold or over or glaze or not held["whole"]:
            ground.clear()
            ground.image(shader(GROUND, bench.page.pen, bench.gold.pen, bench.over.pen, stack(bench.glaze.pen).blurred(.8), stack(ghost).blurred(.5), **where), 0, 0, *FRAME)
        held["whole"] = True
        turn = math.tau * max(0, frame.time - DONE) / SWEEP
        rest = .40 * math.sin(turn + .2), -.03 + .10 * math.sin(turn * 2)       # from the fold to one fore-edge, and across to the other
        target = ((frame.pointer.x / frame.size[0] - .5) * 1.1, (frame.pointer.y / frame.size[1] - .5) * .9) if frame.pointer.inside else rest
        at = held["at"] or rest
        near = 1 - math.exp(-4 * frame.delta) if frame.pointer.inside or math.dist(at, rest) > .02 else 1
        held["at"] = at[0] + (target[0] - at[0]) * near, at[1] + (target[1] - at[1]) * near
        window.set(held["at"])

    def draw_book(pen: Graphics):
        clock()
        pen.image(shader(LIGHT, ground, bench.gold.pen, cushion, light=window(), **where), 0, 0, *FRAME)

    def draw_loose(pen: Graphics):
        """The leaf that lies about the page before it is burnished: laid in squares over the gesso, and gone where the tooth has been."""
        time = clock()
        if laid_first <= time <= rubbed_last:
            for lot, squares in enumerate(lots):
                lying = [edge for laid_at, rubbed, edge in squares if laid_at <= time < rubbed]
                if lying:
                    pen.fill(shader(CRUMPLED, lot=float(lot), **where))
                    pen.no_stroke()
                    pen.path(Path.polygons([edge @ onto[:2] + onto[2] for edge in lying]))

    whole = dict(position="absolute", inset=0)
    return box(canvas(draw_book, **whole), canvas(draw_loose, **whole))
