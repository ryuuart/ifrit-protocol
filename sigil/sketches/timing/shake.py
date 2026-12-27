"""A shake: a viewfinder held in a hand, and the lines that its place walks by one seed, by two, and by two that turn at other moments."""

from math import radians

import numpy as np

from sigil import Graphics
from sigil.elements import box, canvas
from sigil.motion import decay, noise
from sigil.signals import computed

from timing import throw
from timing.drawing import ASH, FAINT, INK, RULE, WARM, filled, stroked, through, words

SEEDS = "x", "y", "roll"                        # one for each axis: make two the same and they go as one
REACH, OFTEN = 26, 3                            # units either way, and how many times a second it sets out for a new place
LASTS = 6                                       # seconds of it that are drawn
FREQUENCIES, OCTAVES = (2, 6, 12), (1, 2, 4)
AXIS = 2.0                                      # seconds along each of those


def held(seconds, seed, later: float = 0.0, frequency: float = OFTEN, octaves: int = 1, reach: float = 1.0):
    """One axis of a shake.

    Noise sets out for its next value at the same moments whatever its seed,
    so that an axis that is to turn at others is asked at another time:
    ``later`` is how much, in steps.
    """
    return noise(seconds + later / frequency, -reach, reach, frequency=frequency, seed=seed, num_octaves=octaves)


def hand(seconds):
    """Where a hand has a camera at a moment, or at each of an array of them: across and down in units, and rolled in radians."""
    return held(seconds, "x", 0, 2.2, 3, REACH), held(seconds, "y", 0.5, 2.2, 3, REACH), np.radians(held(seconds, "roll", 0.25, 1.4, 2, 5))


FINDER = 430, 262                               # the viewfinder, how small the picture is in it, and the place it is rolled about
SMALL, ABOUT = 0.62, (545, 183)
EARLIER = 0.75, 0.5, 0.25                       # seconds ago, of the frames that are left standing in the picture


def corners(pen: Graphics, color, width: float):
    wide, high = FINDER
    stroked(pen, color, width)
    for x, across in ((22, 1), (wide - 22, -1)):
        for y, down in ((22, 1), (high - 22, -1)):
            through(pen, [(x + 24 * across, y), (x, y), (x, y + 24 * down)])


def finder(time):
    """The head of this sheet through a viewfinder. The picture is moved, and the frame is the hand's."""
    wide, high = FINDER
    now = computed(lambda: hand(time()))
    aside = -330, -52                           # of the picture, from the corner of the frame

    def framed(pen: Graphics):
        """The frame as it stood in the picture a little earlier, paler the longer ago, each by the way back from where the hand had it."""
        for ago in EARLIER:
            across, down, roll = hand(time() - ago)
            with pen.layer(opacity=0.9 - ago), pen.state():
                pen.translate(*ABOUT)
                pen.scale(1 / SMALL)
                pen.rotate(-roll)
                pen.translate(-ABOUT[0] - across - aside[0], -ABOUT[1] - down - aside[1])
                corners(pen, WARM, 1.6)

    picture = box(canvas(throw.light_table, position="absolute", inset=0), canvas(framed, position="absolute", inset=0),
                  position="absolute", left=aside[0], top=aside[1], width=throw.WIDE, height=throw.HIGH, transform_origin=f"{ABOUT[0]}px {ABOUT[1]}px",
                  scale=SMALL, translate_x=computed(lambda: now()[0]), translate_y=computed(lambda: now()[1]), rotate=computed(lambda: float(now()[2])))

    def marks(pen: Graphics):
        corners(pen, INK, 2)
        stroked(pen, INK, 1)
        pen.line(wide / 2 - 9, high / 2, wide / 2 + 9, high / 2)
        pen.line(wide / 2, high / 2 - 9, wide / 2, high / 2 + 9)

    def lanes(pen: Graphics):
        """The three axes over the last two seconds, each between its rails."""
        at = np.linspace(time() - 2, time(), 160)
        for row, (name, reach, walked) in enumerate(zip(("across", "down", "roll"), (REACH, REACH, radians(5)), hand(at))):
            left, y = 64, 14 + 26 * row
            words(pen, name, 0, y + 3.5, 10.5, INK, 700)
            stroked(pen, RULE, 1)
            pen.line(left, y, pen.width - 8, y)
            places = list(zip(np.linspace(left, pen.width - 8, len(at)).tolist(), (y + 13 * walked / reach).tolist()))
            stroked(pen, INK, 1.2)
            through(pen, places)
            filled(pen, WARM)
            pen.circle(*places[-1], 3.2)

    return box(box(picture, canvas(marks, position="absolute", inset=0), position="relative", width="100%", height=high, overflow="hidden", border=(1, "solid", RULE)),
               canvas(lanes, height=80), gap=10)


WALKS = [
    ("One seed", "x and y by seed=1", (1, 0.0), (1, 0.0), "They are one number. It slides on a line."),
    ("A seed each", "x by seed=1, y by seed=2", (1, 0.0), (2, 0.0), "It stops on both at once, and goes straight between."),
    ("And at other moments", "y asked half a step later", (1, 0.0), (2, 0.5), "One axis is on its way while the other turns."),
]


def locus(pen: Graphics, across, down):
    """The line a point walks, inside the rails of a noise, with a dot wherever it all but stands still."""
    side = min(pen.width, pen.height) - 16
    middle, half = (pen.width / 2, pen.height / 2), side / 2
    stroked(pen, ASH, 1, (4, 3))
    pen.rect(middle[0] - half, middle[1] - half, side, side)
    at = np.linspace(0, LASTS, 2401)
    x, y = held(at, *across), held(at, *down)
    stroked(pen, INK, 1.3)
    pen.stroke_linejoin("round")
    through(pen, zip(middle[0] + half * x, middle[1] + half * y))
    speed = np.hypot(np.diff(x), np.diff(y)) * 2400 / LASTS
    filled(pen, INK)
    for step in range(1, LASTS * OFTEN):
        near = step * 400 // OFTEN
        if speed[near - 1:near + 1].max() < 0.1:
            pen.circle(middle[0] + half * x[near], middle[1] + half * y[near], 2.8)


def walking(time, across, down):
    def draw(pen: Graphics):
        half = (min(pen.width, pen.height) - 16) / 2
        now = time() % LASTS
        at = np.linspace(max(0.0, now - 0.5), now, 40)
        stroked(pen, WARM, 2)
        pen.stroke_linecap("round")
        through(pen, zip(pen.width / 2 + half * held(at, *across), pen.height / 2 + half * held(at, *down)))
        filled(pen, WARM)
        pen.circle(pen.width / 2 + half * held(now, *across), pen.height / 2 + half * held(now, *down), 5)
        pen.stroke_linecap("butt")
    return draw


def walks(time):
    return [(name, code, box(canvas(lambda pen, across=across, down=down: locus(pen, across, down), position="absolute", inset=0),
                             canvas(walking(time, across, down), position="absolute", inset=0), position="relative", height=262), says) for name, code, across, down, says in WALKS]


def on_the_whole(octaves: int) -> float:
    """How far out it is on the whole, as a share of its reach: the root of the mean of its square, over a long time."""
    long = held(np.linspace(0, 2000, 200_001), 1, 0, 3, octaves)
    return float(np.sqrt(np.mean(long * long)))


def rates(pen: Graphics):
    """How often across, how rough down."""
    side, top, row = 92, 18, 66
    wide = (pen.width - side) / len(FREQUENCIES)
    for column, frequency in enumerate(FREQUENCIES):
        words(pen, f"frequency={frequency}", side + wide * column, 10, 10.5, INK, 700)
    for at, octaves in enumerate(OCTAVES):
        y = top + row * at
        stroked(pen, RULE, 1)
        pen.line(0, y, pen.width, y)
        words(pen, f"{on_the_whole(octaves):.2f}", 0, y + 26, 20, INK, 700)
        words(pen, f"num_octaves={octaves}", 0, y + 42, 9.5, ASH)
        for column, frequency in enumerate(FREQUENCIES):
            left, room = side + wide * column, wide - 18
            stroked(pen, FAINT, 1, (4, 3))
            for rail in (-1, 1):
                pen.line(left, y + 33 - 27 * rail, left + room, y + 33 - 27 * rail)
            seconds = np.linspace(0, AXIS, 700)
            stroked(pen, INK, 1.3)
            through(pen, zip(left + room * seconds / AXIS, y + 33 - 27 * held(seconds, 1, 0, frequency, octaves)))


def blow(pen: Graphics):
    """A shake that is told how much is left of a blow."""
    wide, middle, half = pen.width - 4, pen.height / 2 - 4, pen.height / 2 - 12
    seconds = np.linspace(0, 2, 1200)
    left = decay(seconds, 0.4)
    stroked(pen, FAINT, 1, (4, 3))
    for side in (1, -1):
        through(pen, zip(wide * seconds / 2, middle - side * half * left))
    stroked(pen, INK, 1.4)
    through(pen, zip(wide * seconds / 2, middle - half * left * held(seconds, 4, 0, 14, 2)))
    words(pen, "0", 0, pen.height - 1, 9.5, ASH)
    words(pen, "2 s", wide, pen.height - 1, 9.5, ASH, align="right")
