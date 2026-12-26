"""Six moving stickers on a wall that no edge can hide on, and each in turn cut out and taken off by hand.

THE THING. A sticker for a message is one file with a clear ground that loops in a second or two. Nobody knows what it
will be stuck on, so its maker tries it on white, on black, on a colour and on a pattern, and looks at its edge: a GIF
has a pixel or has none, a WebP and an AVIF have 256 steps from there to not there, and a WebM carries a second film that
says how much of the first is seen. So five of the six lie bare on the wall at every moment.

HOW ONE IS MADE. The sixth is made as a sticker of vinyl is, in about five seconds, and then it is the next one's turn. The
picture is printed on a sheet, a knife goes round it a little way out, what is left over is pulled off, and what stays
is lifted by a corner. Where the knife goes is worked out from the alpha of every frame, so its line moves with what it
goes round. A picture that is mostly half clear is cut from clear film, any other from white. The sheet is bent round a
cylinder when it is lifted, and what is on it bends with it.

At the foot is the strip that the frames of that one come from. A piece is as long as its frame is held, and the frame
that is on the wall is gone from it. The square at the left is a few pixels of the edge of its first frame.

The files are drawn by the folder beside this one and stand in for some that would have been downloaded. They are made
when the sketch is first opened, which takes some seconds, and kept.

EDIT THESE FIRST
  DRAWN in `sticker_collection/files.py`: the files. `opened()` there may answer files of your own.
  WALL: where each of the six is stuck, how large, how it is turned, how far into its loop it begins, which way it is
    lifted, and the edge that is shown.
  ORDER, BEGUN: whose turn follows whose, and how far into the first of them the sketch begins.
  STROKE, TURN, CURL in `sticker_collection/sticker.py`: the white round a picture, the tightest turn of the knife, and
    the cylinder that a sheet is bent round, in pixels of a picture of 512.
"""

from math import cos, radians, sin
from typing import NamedTuple

from sigil import Graphics, fills, sketch, use_time
from sigil.elements import box, canvas
from sigil.signals import computed
from sticker_collection import strips
from sticker_collection.files import opened
from sticker_collection.sticker import GONE, LAID, ROOM, eased, sticker
from sticker_collection.strips import BESIDE, FACE, INK, LIGHT, PLATE, SAID

WIDTH, HEIGHT = 1080, 1350
PINK = "#ff34a7"


class Stuck(NamedTuple):
    middle: tuple[float, float]
    size: float                 # how wide its picture is
    turn: float                 # in degrees, as is `lift`
    ahead: float                # seconds
    lift: float
    edge: tuple[float, float]   # a place on the edge of its first frame, as shares of the picture


STAR, SQUARE, SPARKLES, DIAMOND, HEART, DANCER = range(6)
WALL = [
    Stuck((210, 340), 280, -8, 0.0, 40, (0.36, 0.25)),
    Stuck((545, 330), 290, 7, 0.27, 140, (0.0, 0.25)),
    Stuck((870, 340), 270, -4, 0.51, 30, (0.273, 0.35)),
    Stuck((215, 830), 300, 9, 0.76, 2, (0.115, 0.25)),
    Stuck((542, 825), 318, -6, 1.03, -30, (0.152, 0.25)),
    Stuck((870, 830), 172, 5, 0.42, 40, (0.367, 0.25)),
]
ORDER = HEART, STAR, DANCER, SQUARE, DIAMOND, SPARKLES
BEGUN = 1.8
TAKES = GONE + 0.3          # how many seconds a turn is: the making, and then the file is there again as it was


@sketch(size=(WIDTH, HEIGHT), capture_at=2.35, pixel_ratio=2)
def sticker_collection():
    time = use_time()
    files = opened()
    # Which of the six is being made, and for how many seconds it has been.
    made = computed(lambda: ORDER[int((time() + BEGUN) // TAKES) % len(ORDER)])
    moment = computed(lambda: (time() + BEGUN) % TAKES)

    def stuck(pen: Graphics):
        # The one that is being made lies over the others.
        for index in sorted(range(len(files)), key=lambda index: index == made()):
            file, (middle, size, turn, ahead, lift, _) = files[index], WALL[index]
            picture = file.frame(time() + ahead)
            with pen.state():
                pen.translate(*middle)
                pen.rotate(radians(turn))
                in_hand = index == made() and moment() < GONE
                if not in_hand or moment() < LAID:
                    back = (moment() - GONE) / (TAKES - GONE) if index == made() and not in_hand else 1
                    with pen.layer(opacity=back):
                        pen.image(picture, -size / 2, -size / 2, size, size)
                if in_hand:
                    side = round(size * ROOM)            # whole, so that no row of its pixels is half there
                    sheet = sticker(picture, moment(), side, 1 / 2, clear=file.sheer > 0.5,
                                    lift=(cos(radians(lift)), sin(radians(lift))))
                    pen.image(sheet.keyed("sheet"), -side / 2, -side / 2, side, side)

    def ticket(pen: Graphics):
        strips.ticket(pen, files[made()], WALL[made()].edge)

    # The strip is drawn in from the right as its turn comes.
    drawn_in = computed(lambda: (1 - eased(moment() / 0.5)) * WIDTH)
    strip = box(
        canvas(lambda pen: strips.strip(pen, files[made()]), position="absolute", inset=0),
        canvas(lambda pen: strips.taken(pen, files[made()], time() + WALL[made()].ahead), position="absolute", inset=0),
        position="absolute", inset=0, translate_x=drawn_in)
    return box(*(canvas(draw, position="absolute", inset=0) for draw in (wall, stuck, header)), strip,
               canvas(ticket, position="absolute", inset=0), overflow="hidden")


def wall(pen: Graphics):
    """Black, white, a colour and a pattern: all that a sticker is tried on, at once."""
    pen.no_stroke()
    pen.fill(fills.checker(INK, LIGHT, size=90))
    pen.rect(0, 0, WIDTH, HEIGHT)
    pen.no_fill()
    pen.stroke(PINK)
    pen.stroke_width(24)
    for strand in range(4):
        pen.begin_shape()
        for step in range(-1, 182):
            pen.vertex(WIDTH * step / 180, 290 + 265 * strand + 58 * sin(0.155 * step + 1.4 * strand))
        pen.end_shape()


def header(pen: Graphics):
    pen.no_stroke()
    pen.fill(PLATE)
    pen.rect(40, 38, 1000, 112)
    pen.text_align("left", "alphabetic")
    pen.fill(SAID)
    pen.text_style(FACE, 31)
    pen.text("Moving pictures, transparent edges", 62, 90)
    pen.fill(BESIDE)
    pen.text_style(FACE, 13.5)
    pen.text("GIF · WebP · AVIF sequences · alpha WebM", 63, 116)
