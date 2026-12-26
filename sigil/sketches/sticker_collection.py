"""Six moving stickers on a wall that no edge can hide on, and under them the strips their frames come from.

THE THING. A sticker for a message is one file with a clear ground: a picture of 512 pixels a side that loops in a few
seconds. Nobody knows what it will be stuck on, so its maker tries it on white, on black, on a colour and on a
pattern, and lays 8 pixels of white all round it. That is how a sticker of vinyl is made too: the picture is printed on a
sheet, a knife goes round it a little way out, what is left over is pulled off, and what stays is lifted by a corner.

HOW IT IS MADE. The files are read as anybody's would be. Where the knife goes is worked out from the alpha of every
frame, so the line moves with what it goes round. A picture that is mostly half clear is cut from clear film, any other
from white. The sheet is bent round a cylinder when it is lifted, and what is on it bends with it. Every three
seconds one of the six is made anew: the bare file, the print, the knife, the waste, the sticker.

Below, each file is a strip of its frames on backing paper. A piece is as long as its frame is held, by the one
ruler at the foot, and the frame that is on the wall is gone from its strip. The square at the left is a few pixels
of the edge of its first frame: the GIF has a pixel or has none, the others fade.

EDIT THESE FIRST
  DRAWN in `sticker_collection/files.py`: the files. `opened()` there may answer files of your own.
  WALL: where each of the six is stuck, how it is turned, when it is made, which way it is lifted, and the edge that is shown.
  STROKE, TURN, CURL in `sticker_collection/sticker.py`: the white round a picture, the tightest turn of the knife, and
    the cylinder that a sheet is bent round, in pixels of a picture of 512.
  ROUND: how many seconds pass until a sticker is made again.
"""

from math import cos, pi, radians, sin

from sigil import Graphics, Path, fills, sketch, use_time
from sigil.elements import box, canvas
from sticker_collection import strips
from sticker_collection.files import opened
from sticker_collection.sticker import CORNER, MAGENTA, PRESS, ROOM, STROKE, TURN, WAIT, sticker
from sticker_collection.strips import FACE, INK, LIGHT

WIDTH, HEIGHT = 1080, 1350
SIZE = 330              # how wide a picture is on the wall
ROUND = 18
PINK = "#ff34a7"

# Its middle on the wall, how it is turned, how many seconds into its round the sketch finds it, which way it is lifted, both in
# degrees, and a place on the edge of its first frame, as shares of the picture.
WALL = [
    ((206, 346), -8, 6.05, 40, (0.354, 0.25)),
    ((540, 346), 7, 9.05, 140, (0.262, 0.25)),
    ((874, 346), -4, 0.05, 30, (0.34, 0.35)),
    ((206, 738), 9, 15.05, 2, (0.188, 0.25)),
    ((540, 738), -6, 12.05, -30, (0.152, 0.25)),
    ((874, 738), 5, 3.45, 40, (0.655, 0.215)),
]
TOP, STEP = 948, 62     # the first strip, and from one to the next


@sketch(size=(WIDTH, HEIGHT), capture_at=2.35, pixel_ratio=2)
def sticker_collection():
    time = use_time()
    files = opened()

    def stuck(pen: Graphics):
        now = time()
        moments = [(now + begun - CORNER) % ROUND + CORNER for _, _, begun, _, _ in WALL]
        # One that is being made lies over those that are done.
        for index in sorted(range(len(files)), key=lambda index: WAIT < moments[index] < PRESS):
            (x, y), turn, _, lift, _ = WALL[index]
            with pen.state():
                pen.translate(x, y)
                pen.rotate(radians(turn))
                side = SIZE * ROOM
                made = sticker(files[index].frame(now), moments[index], side, 1 / 2, clear=files[index].sheer > 0.5,
                               lift=(cos(radians(lift)), sin(radians(lift))))
                pen.image(made.keyed(files[index].path.name), -side / 2, -side / 2, side, side)

    tops = [TOP + STEP * index for index in range(len(files))]

    def paper(pen: Graphics):
        for file, top in zip(files, tops):
            strips.strip(pen, file, top)
            strips.ticket(pen, file, top)
        strips.roll(pen, strips.LEFT + sum(file.durations) * strips.SCALE - 4, top)
        strips.ruler(pen, top + STEP + 4)

    def frames(pen: Graphics):
        for file, top, (*_, edge) in zip(files, tops, WALL):
            strips.stickers(pen, file, top, edge)

    def taken(pen: Graphics):
        for file, top in zip(files, tops):
            strips.taken(pen, file, time(), top)

    return box(*(canvas(draw, position="absolute", inset=0) for draw in (wall, paper, frames, taken, stuck, header)))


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
    """The name of the sheet, on a sticker of its own, and how the knife is set."""
    pen.no_stroke()
    with pen.layer(shadow=(3, 5, 10, "#00000080")):
        pen.fill("white")
        pen.rect(36, 34, 1008, 120, 18)
    pen.fill(INK)
    pen.rect(42, 40, 996, 108, 13)
    pen.fill("white")
    pen.text_align("left", "alphabetic")
    pen.text_style(FACE, 35)
    pen.text("Moving pictures, transparent edges", 66, 93)
    pen.fill("#b9b9c0")
    pen.text_style(FACE, 14.5)
    pen.text("GIF · WebP · AVIF sequences · alpha WebM", 67, 122)

    # An inner corner of a picture, enlarged. The knife keeps `STROKE` off it, and goes round the corner with a turn of `TURN`.
    scale, half, far = 1.8, radians(46), 260
    x, y = 914, 146
    stroke, turn = STROKE * scale, TURN * scale
    middle = y - (stroke + turn) / sin(half)
    way, off = (sin(half), -cos(half)), (cos(half), sin(half))     # along the right side of the corner, and square to it
    knife = Path()
    knife.move_to(x - turn * off[0] - far * way[0], middle + turn * off[1] + far * way[1])
    for step in range(25):
        angle = pi - half - (pi - 2 * half) * step / 24
        knife.line_to(x + turn * cos(angle), middle + turn * sin(angle))
    knife.line_to(x + turn * off[0] + far * way[0], middle + turn * off[1] + far * way[1])
    with pen.layer(clip=Path.rounded_rect(42, 40, 996, 108, 13)), pen.layer(clip=Path.rect(790, 40, 248, 108)):
        pen.fill("white")
        pen.rect(790, 40, 248, 108)
        pen.fill(INK)
        pen.path(knife)
        pen.fill(PINK)
        pen.polygon([(x - far * way[0], y + far * way[1]), (x, y), (x + far * way[0], y + far * way[1]), (x + far, 300), (x - far, 300)])
        pen.no_fill()
        pen.stroke(MAGENTA)
        pen.stroke_width(2)
        pen.path(knife)
        pen.stroke("#8f8f98")
        pen.stroke_width(1)
        pen.stroke_dasharray([3, 3])
        pen.circle(x, middle, turn)
        pen.stroke_dasharray([])
        pen.line(x, middle, x - turn * cos(0.5) + 4, middle - 8)
        pen.no_stroke()
        pen.fill("#b9b9c0")
        pen.circle(x, middle, 2)
    pen.text_style(FACE, 10.5)
    pen.text_align("right", "alphabetic")
    height = middle + 22
    band = x - (y - height) * way[0] / off[0] + stroke / off[0] / 2         # the middle of the white, at that height
    for words, height, end in ((f"turn {TURN} px", middle - 8, x - turn * cos(0.5) + 4), (f"white {STROKE} px", height, band)):
        pen.fill("#b9b9c0")
        pen.text(words, 776, height + 3.5)
        pen.rect(781, height - 0.5, end - 781, 1)
        pen.circle(end, height, 2)
