"""A skin as files: what a skinner drew, and the rectangles that the program cuts out of it and lays on the window.

There are two halves, alike to the unit. The left has the files of what the
large player wears and the right those of another skin, and both are drawn
from the same table. So what is alike in the two is the skeleton, and what
differs is paint. Over and over the window is put together again: a rectangle
lights in a file and in the window, in both halves at once, and the piece is
laid.

They lie on the grey of a window of 1998, in the paint program of which such
pictures were drawn: its edge is two pixels, a light one and a dark one.
"""

from sigil import Graphics
from sigil.elements import Element, box, canvas, span, text
from sigil.signals import computed

from interface_gloss.deck import Program, lay, spell
from interface_gloss.lights import PIXEL
from interface_gloss.skeleton import (CLOCK, CUTS, DIGIT, DIGITS, HEIGHT, KEYS, LETTER, LEVELS, LIT, RATE, RUNS, THUMBS, TITLE, WIDTH, rectangles)
from interface_gloss.skin import Skin

ROUND, FIRST, EACH = 15.0, 0.25, 0.21           # seconds in a round, before the first piece is laid, and from one to the next
HIGH, HALF, APART = 494, 656, 684               # how high the tray is, how wide a half, and how far the second is from the first
PAPER, LINE, HOT = "#c9c6bd", "#ffe600", "#ff2f00"
TYPE = dict(font_family="Tahoma, Verdana, Geneva", font_size=12, line_height=1.2, color="#101010")

# What is shown of the files: which, what part of it, where in a half, and how many units a pixel of it is.
FILES = [
    ("titlebar", (27, 0, 275, 29), 0, 18, 1.5), ("main", (0, 0, WIDTH, HEIGHT), 0, 82, 1.5), ("cbuttons", (0, 0, 136, 36), 0, 276, 3),
    ("numbers", (0, 0, 90, 13), 423, 18, 2), ("text", (0, 0, 155, 18), 423, 66, 1.5),
    ("volume", (0, 0, 68, 148), 423, 115, 1), ("volume", (0, 150, 68, 148), 497, 115, 1), ("volume", (0, 300, 68, 118), 571, 115, 1), ("volume", (0, 422, 29, 11), 571, 236, 1.5),
    ("shufrep", (0, 0, 92, 85), 423, 284, 1.5), ("monoster", (0, 0, 56, 24), 571, 284, 1.5), ("titlebar", (0, 0, 27, 27), 571, 341, 1.5), ("playpaus", (0, 0, 27, 9), 614, 341, 1.5),
]
NAMES = [
    (0, 0, "titlebar.bmp", "lit, over the same not in use"), (0, 64, "main.bmp", "the ground, and where each piece will land on it"),
    (0, 258, "cbuttons.bmp", "at rest; under it the other half: held, on its own ground"),
    (423, 0, "numbers.bmp", ""), (423, 48, "text.bmp", "all on one flat ground"), (423, 97, "volume.bmp", "28 grounds for one slider"),
    (423, 266, "shufrep.bmp", "off and on"), (571, 266, "monoster.bmp", ""), (571, 323, "titlebar", ", state"),
]
# In the order they are laid.
PIECES = ("bar", "options", "minimise", "shade", "close", "strip", "state", "digits", "title", "rate", "clock", "mono", "stereo", "volume", "balance",
          "equaliser", "list", "position", *KEYS, "eject", "shuffle", "repeat")


def landing(name: str) -> tuple[int, int, int, int]:
    """The rectangle that a piece takes in the window."""
    if name == "digits":
        return DIGITS[0][0], DIGITS[0][1], DIGITS[-1][0] + DIGIT[0] - DIGITS[0][0], DIGIT[1]
    if name in ("title", "rate", "clock"):
        (x, y), count = {"title": (TITLE[:2], TITLE[2]), "rate": (RATE, 3), "clock": (CLOCK, 2)}[name]
        return x, y, LETTER[0] * count, LETTER[1]
    cut = CUTS[name]
    return *cut.lands, cut.width, cut.height


def sources(name: str, program: Program) -> list[tuple]:
    """The rectangles it is cut from, each with its file."""
    if name == "digits":
        return [("numbers", 0, 0, DIGIT[0] * 10, DIGIT[1])]
    if name in ("title", "rate", "clock"):
        return [("text", 0, 0, 155, 18)]
    cut = CUTS[name]
    form = {"volume": round(program.shares["volume"]() * (LEVELS - 1)), "mono": 1}.get(name, 2 * program.on[name]() if name in program.on else 0)
    return [(cut.file, *cut.forms[form], cut.width, cut.height)]


def laid(pen: Graphics, program: Program, skin: Skin, name: str):
    """One piece as the program lays it, with all at rest."""
    if name == "digits":
        now = int(program.at())
        for (x, y), digit in zip(DIGITS, f"{now // 60:02d}{now % 60:02d}"):
            pen.image(skin.pictures["numbers"], x, y, *DIGIT, source_rect=(DIGIT[0] * int(digit), 0, *DIGIT), image_rendering="pixelated")
    elif name in ("title", "rate", "clock"):
        spell(pen, skin, {"title": program.words(), "rate": "128", "clock": "44"}[name], *landing(name)[:2])
    else:
        form = {"volume": round(program.shares["volume"]() * (LEVELS - 1)), "mono": 1, "bar": LIT}.get(name, 2 * program.on[name]() if name in program.on else 0)
        lay(pen, skin, CUTS[name], form)
        if name in THUMBS:
            lay(pen, skin, THUMBS[name], 0, round(program.shares[name]() * RUNS[name]))


def outlined(pen: Graphics, x: float, y: float, wide: float, high: float, color: str = LINE, thick: float = 1.0):
    """A line on the edge of a rectangle, half of it within: two rectangles that touch have one between them."""
    x, y, wide, high = x - thick / 2, y - thick / 2, wide + thick, high + thick
    pen.no_stroke()
    pen.fill(color)
    pen.rect(x, y, wide, thick)
    pen.rect(x, y + high - thick, wide, thick)
    pen.rect(x, y, thick, high)
    pen.rect(x + wide - thick, y, thick, high)


def sheets(pen: Graphics, skin: Skin):
    """The files as they were drawn."""
    for file, (x, y, wide, high), left, top, zoom in FILES:
        high = min(high, skin.sheets[file].shape[0] - y)
        if file == "main" or high <= 0:
            continue
        pen.image(skin.pictures[file], left, top, wide * zoom, high * zoom, source_rect=(x, y, wide, high), image_rendering="pixelated")
    # Where the strips are parted, in the grey they lie on, as though they were cut along it.
    pen.no_stroke()
    pen.fill(PAPER)
    for digit in range(1, 10):
        pen.rect(422.5 + 18 * digit, 18, 1, 26)
    for letter in range(1, 31):
        pen.rect(423 + 7.5 * letter - 0.5, 66, 0.5, 27)
    for line in 1, 2:
        pen.rect(423, 66 + 9 * line - 0.5, 232.5, 0.5)
    for key in range(5):
        outlined(pen, 3 * 23 * key, 276, 3 * (23 if key < 4 else 22), 54)
        outlined(pen, 3 * 23 * key, 330, 3 * (23 if key < 4 else 22), 54)
    outlined(pen, 3 * 114, 276, 66, 48)
    outlined(pen, 3 * 114, 324, 66, 48)


def colored(pen: Graphics, skin: Skin):
    """The two lists of colours: a chip to a line of the file."""
    pen.no_stroke()
    for place, color in enumerate(skin.view):
        pen.fill(tuple(int(part) / 255 for part in color))
        pen.rect(76 + 13 * place, 397, 13, 13)
    for place, color in enumerate(skin.listed):
        pen.fill(color)
        pen.rect(571 + 13 * place, 397, 13, 13)
    outlined(pen, 76, 397, 13 * 24, 13, "#101010", 1)
    outlined(pen, 571, 397, 13 * 4, 13, "#101010", 1)


def assembled(pen: Graphics, program: Program, skin: Skin, count: int):
    """The window with so many pieces laid, and the rectangle of each piece over it; the last of them lit, here and in its file."""
    left, top = 0, 82
    with pen.state():
        pen.translate(left, top)
        pen.scale(PIXEL)
        pen.image(skin.pictures["main"], 0, 0, WIDTH, HEIGHT, image_rendering="pixelated")
        for name in PIECES[:count]:
            laid(pen, program, skin, name)
    for name in PIECES:
        x, y, wide, high = landing(name)
        # A letter fills its cell, and so its line keeps outside.
        out = 0.5 if name in ("digits", "title", "rate", "clock") else 0
        outlined(pen, left + PIXEL * x - out, top + PIXEL * y - out, PIXEL * wide + 2 * out, PIXEL * high + 2 * out)
    if 0 < count <= len(PIECES):
        name = PIECES[count - 1]
        x, y, wide, high = landing(name)
        outlined(pen, left + PIXEL * x - 1, top + PIXEL * y - 1, PIXEL * wide + 2, PIXEL * high + 2, HOT, 2)
        for file, x, y, wide, high in sources(name, program):
            for shown, (from_x, from_y, over, down), at_x, at_y, zoom in FILES:
                if shown == file and from_x <= x < from_x + over and from_y <= y < from_y + down:
                    outlined(pen, at_x + zoom * (x - from_x) - 1, at_y + zoom * (y - from_y) - 1, zoom * min(wide, over) + 2, zoom * min(high, down) + 2, HOT, 2)


def half(program: Program, time, place: int, left: float, title: str) -> Element:
    skin = lambda: program.wears(place)
    # One more than there are pieces is all of them, with none lit.
    count = computed(lambda: min(max(int((time() % ROUND - FIRST) / EACH) + 1, 0), len(PIECES) + 1))
    over = dict(position="absolute", left=0, top=0, width=HALF + 6, height=430)
    words = [text(span(file, font_weight=700), said if said[:1] in ("", ",") else f"   {said}", position="absolute", left=x, top=y, white_space="pre") for x, y, file, said in NAMES]

    def told() -> str:
        region = "no region" if skin().rectangles == 1 else f"a region of {skin().rectangles:,} rectangles"
        return f"12 pictures; {rectangles()} rectangles cut from them, the same in every skin; {skin().colors} colours; {region}."

    return box(text(computed(lambda: skin().name + title), position="absolute", left=0, top=-24, font_size=14, font_weight=700),
               canvas(lambda pen: sheets(pen, skin()), **over), canvas(lambda pen: colored(pen, skin()), **over),
               canvas(lambda pen: assembled(pen, program, skin(), count()), **over), *words,
               text("viscolor.txt", position="absolute", left=0, top=396, font_weight=700), text("pledit.txt", position="absolute", left=571, top=381, font_weight=700),
               text(computed(told), position="absolute", left=0, top=416), position="absolute", left=left, top=54, width=HALF, height=430)


def window(pen: Graphics):
    """The grey, with its edge of two pixels of the time, and the bar of its title."""
    wide, high, line = pen.width, pen.height, PIXEL
    pen.no_stroke()
    for inset, light, dark in (0, "#e3e1da", "#1c1c1c"), (line, "#ffffff", "#85827a"):
        pen.fill(dark)
        pen.rect(inset, inset, wide - 2 * inset, high - 2 * inset)
        pen.fill(light)
        pen.rect(inset, inset, wide - 2 * inset - line, high - 2 * inset - line)
    pen.fill(PAPER)
    pen.rect(2 * line, 2 * line, wide - 4 * line, high - 4 * line)
    pen.fill("#0a2468")
    pen.rect(3 * line, 3 * line, wide - 6 * line, 21)
    # A groove between the two halves, a dark pixel and a light one.
    pen.fill("#85827a")
    pen.rect(wide / 2 - line, 36, line, high - 48)
    pen.fill("#ffffff")
    pen.rect(wide / 2, 36, line, high - 48)


def tray(program: Program, time, left: float, top: float, wide: float) -> Element:
    return box(canvas(window, position="absolute", inset=0),
               text("A skin is files. The same rectangles are cut out of both; only the paint is another", position="absolute", left=11, top=6.5, color="white",
                    font_weight=700, font_size=13),
               half(program, time, 0, 12, ", which the large player wears"), half(program, time, 1, APART, ", which the small one at the left wears"),
               position="absolute", left=left, top=top, width=wide, height=HIGH, **TYPE)
