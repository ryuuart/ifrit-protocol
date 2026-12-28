"""A skin as files: what a skinner drew, and the rectangles that the program cuts out of it and lays on the window.

There are two halves, alike to the unit. The left has the twelve pictures of
what the large player wears and the right those of another skin, and both are
drawn from the same table. So what is alike in the two is the skeleton, and
what differs is paint. The picture of the ground is shown bare, with the
rectangle of every piece over it. Under it the window is put together from
that ground over and over: a rectangle lights in a file and in the window, in
both halves at once, and the piece is laid.

A part of a picture that no rectangle reaches is not shown, whatever is in it:
the grey of the tray is seen there. The pictures lie on the grey of a window
of 1998, in the paint program of which such pictures were drawn: its edge is
two pixels, a light one and a dark one.
"""

from functools import cache

import numpy as np

from sigil import Graphics, io
from sigil.elements import Element, box, canvas, span, text
from sigil.signals import computed

from interface_gloss.deck import Program, lay, spell
from interface_gloss.lights import PIXEL
from interface_gloss.skeleton import (CELLS, CLOCK, CUTS, DIGIT, DIGITS, FRAME, HANDLE, HEIGHT, KEYS, LETTER, LEVELS, LIT, RATE, RUNS, THUMBS, TITLE, WIDTH,
                                      rectangles)
from interface_gloss.skeleton import FILES as SIZES
from interface_gloss.skin import Skin

ROUND, FIRST, EACH = 15.0, 0.5, 0.42            # seconds in a round, before the first piece is laid, and from one to the next
HIGH, HALF, APART = 752, 656, 684               # how high the tray is, how wide a half, and how far the second is from the first
PAPER, LINE, RIM = "#c9c6bd", "#ff1fd2", "#17000f"      # no skin has the colour of the line, nor one that is near it
TYPE = dict(font_family="Tahoma, Verdana, Geneva", font_size=12, line_height=1.2, color="#101010")
GROUND, WINDOW = (0, 130), (0, 330)             # where in a half the bare ground stands, and the window that is put together

# What is shown of the files: which, what part of it, where in a half, and how many units a pixel of it is.
FILES = [
    ("titlebar", (0, 0, 302, 29), 0, 18, 1.5), ("numbers", (0, 0, 90, 13), 472, 18, 2),
    ("posbar", (0, 0, 307, 10), 0, 88, 1.5), ("playpaus", (0, 0, 27, 9), 472, 88, 1.5),
    ("cbuttons", (0, 0, 136, 36), 0, 530, 3), ("text", (0, 0, 155, 18), 424, 130, 1.5),
    ("volume", (0, 0, 68, 210), 424, 184, 1), ("volume", (0, 210, 68, 210), 496, 184, 1), ("volume", (0, 422, 29, 11), 424, 397, 1.5),
    ("balance", (9, 0, 38, 210), 568, 184, 1), ("balance", (9, 210, 38, 210), 610, 184, 1), ("balance", (0, 422, 29, 11), 568, 397, 1.5),
    ("shufrep", (0, 0, 92, 85), 424, 442, 1.5), ("monoster", (0, 0, 56, 24), 568, 442, 1.5), ("titlebar", (304, 0, 40, 87), 568, 506, 1.5),
    ("pledit", (0, 0, 276, 111), 424, 596, 0.5),
]
NAMES = [
    (0, 0, "titlebar.bmp", "its marks, and the bar in use over the bar that is not"), (472, 0, "numbers.bmp", ""),
    (0, 70, "posbar.bmp", "the groove, the thumb, the thumb held"), (472, 70, "playpaus.bmp", ""),
    (0, 112, "main.bmp", "the bare ground, and where on it each piece will land"), (0, 312, "", "The window, put together from them a piece at a time"),
    (0, 512, "cbuttons.bmp", "at rest; under it the other half: held, on its own ground"),
    (424, 112, "text.bmp", "all on one flat ground"), (424, 166, "volume.bmp", "28 steps"), (568, 166, "balance.bmp", ""),
    (424, 424, "shufrep.bmp", "off, on"), (568, 424, "monoster.bmp", ""), (568, 488, "titlebar.bmp", ""), (424, 578, "pledit.bmp", "the list"),
    (0, 647, "viscolor.txt", ""), (568, 644, "pledit.txt", ""),
]
# In the order they are laid.
PIECES = ("bar", "options", "minimise", "shade", "close", "strip", "state", "digits", "title", "rate", "clock", "mono", "stereo", "position", "volume", "balance",
          "equaliser", "list", *KEYS, "eject", "shuffle", "repeat")


@cache
def reached(file: str) -> list[tuple[int, int, int, int]]:
    """The rectangles that are cut from a picture."""
    if file == "main":
        return [(0, 0, WIDTH, HEIGHT)]
    if file == "numbers":
        return [(DIGIT[0] * digit, 0, *DIGIT) for digit in range(10)]
    if file == "text":
        return [(*cell, *LETTER) for cell in CELLS.values()]
    cuts = [*CUTS.values(), *THUMBS.values(), *FRAME.values(), HANDLE]
    return [(*form, cut.width, cut.height) for cut in cuts if cut.file == file for form in cut.forms]


@cache
def veil(file: str):
    """The grey of the tray over all of a picture that no rectangle reaches."""
    wide, high = SIZES[file]
    over = np.zeros((high, wide, 4), np.uint8)
    over[:] = *bytes.fromhex(PAPER[1:]), 255
    for x, y, across, down in reached(file):
        over[y:y + down, x:x + across] = 0
    return io.image(over)


def landing(name: str) -> tuple[int, int, int, int]:
    """The rectangle that a piece takes in the window."""
    if name == "digits":
        return DIGITS[0][0], DIGITS[0][1], DIGITS[-1][0] + DIGIT[0] - DIGITS[0][0], DIGIT[1]
    if name in ("title", "rate", "clock"):
        (x, y), count = {"title": (TITLE[:2], TITLE[2]), "rate": (RATE, 3), "clock": (CLOCK, 2)}[name]
        return x, y, LETTER[0] * count, LETTER[1]
    cut = CUTS[name]
    return *cut.lands, cut.width, cut.height


def sources(name: str, program: Program, skin: Skin) -> list[tuple]:
    """The rectangles it is cut from, each with its file."""
    if name == "digits":
        now = int(program.at())
        return [("numbers", DIGIT[0] * int(digit), 0, *DIGIT) for digit in f"{now // 60:02d}{now % 60:02d}"]
    if name in ("title", "rate", "clock"):
        return [("text", 0, 0, *SIZES["text"])]
    cuts = [(CUTS[name], form_of(name, program))] + ([(THUMBS[name], 0)] if name in THUMBS else [])
    return [(cut.file, *cut.forms[form], cut.width, cut.height) for cut, form in cuts if cut.forms[form][1] + cut.height <= skin.sheets[cut.file].shape[0]]


def form_of(name: str, program: Program) -> int:
    """Which form of a piece is laid while nothing is held and no window is doubled."""
    if name in program.on:
        return 2 * program.on[name]()
    if name == "volume":
        return round(program.shares[name]() * (LEVELS - 1))
    if name == "balance":
        return round(abs(2 * program.shares[name]() - 1) * (LEVELS - 1))
    return {"mono": 1, "bar": LIT}.get(name, 0)


def laid(pen: Graphics, program: Program, skin: Skin, name: str):
    """One piece as the program lays it, with all at rest."""
    if name == "digits":
        now = int(program.at())
        for (x, y), digit in zip(DIGITS, f"{now // 60:02d}{now % 60:02d}"):
            pen.image(skin.pictures["numbers"], x, y, *DIGIT, source_rect=(DIGIT[0] * int(digit), 0, *DIGIT), image_rendering="pixelated")
    elif name in ("title", "rate", "clock"):
        spell(pen, skin, {"title": program.words(), "rate": "128", "clock": "44"}[name], *landing(name)[:2])
    else:
        lay(pen, skin, CUTS[name], form_of(name, program))
        if name in THUMBS:
            lay(pen, skin, THUMBS[name], 0, round(program.shares[name]() * RUNS[name]))


def outlined(pen: Graphics, x: float, y: float, wide: float, high: float, color: str = LINE, thick: float = 1.0, out: float | None = None):
    """A line round a rectangle, its outer side so far ``out`` of it: half its thickness, if that is not said, so that two that touch have one between them."""
    out = thick / 2 if out is None else out
    x, y, wide, high = x - out, y - out, wide + 2 * out, high + 2 * out
    pen.no_stroke()
    pen.fill(color)
    pen.rect(x, y, wide, thick)
    pen.rect(x, y + high - thick, wide, thick)
    pen.rect(x, y, thick, high)
    pen.rect(x + wide - thick, y, thick, high)


def marked(pen: Graphics, x: float, y: float, wide: float, high: float):
    """The piece that is laid just now, here and in its file: a line that stands off all of it, between two dark ones."""
    outlined(pen, x, y, wide, high, RIM, 4, 4)
    outlined(pen, x, y, wide, high, LINE, 2, 3)


def sheets(pen: Graphics, skin: Skin):
    """The files as they were drawn, and where they are cut."""
    for file, (x, y, wide, high), left, top, zoom in FILES:
        shown = min(high, skin.sheets[file].shape[0] - y)
        if shown <= 0:                                              # a picture that ends above its thumb
            continue
        there = dict(source_rect=(x, y, wide, shown), image_rendering="pixelated")
        pen.image(skin.pictures[file], left, top, wide * zoom, shown * zoom, **there)
        pen.image(veil(file), left, top, wide * zoom, shown * zoom, **there)
        fine = file == "text"                                       # its cells are too small for a line that could be told from a letter
        for from_x, from_y, over, down in reached(file) if zoom > 1 else ():
            if x <= from_x < x + wide and y <= from_y < y + high:
                outlined(pen, left + zoom * (from_x - x), top + zoom * (from_y - y), zoom * over, zoom * down, PAPER if fine else LINE, 0.5 if fine else 1)
    left, top = GROUND
    pen.image(skin.pictures["main"], left, top, WIDTH * PIXEL, HEIGHT * PIXEL, image_rendering="pixelated")
    # The ground may be as bright as the line is, so there is a dark one under it. All the dark ones go first, since some of the pieces touch.
    for color, thick in (RIM, 2.5), (LINE, 1):
        for name in PIECES:
            outlined(pen, *(at + PIXEL * part for at, part in zip((left, top, 0, 0), landing(name))), color, thick)


def colored(pen: Graphics, skin: Skin):
    """The two lists of colours: a chip to a line of the file."""
    pen.no_stroke()
    for place, color in enumerate(skin.view):
        pen.fill(tuple(int(part) / 255 for part in color))
        pen.rect(76 + 13 * place, 648, 13, 13)
    for place, color in enumerate(skin.listed):
        pen.fill(color)
        pen.rect(568 + 13 * place, 660, 13, 13)
    outlined(pen, 76, 648, 13 * 24, 13, "#101010")
    outlined(pen, 568, 660, 13 * 4, 13, "#101010")


def assembled(pen: Graphics, program: Program, skin: Skin, count: int):
    """The window with so many pieces laid, the last of them lit here and in its file."""
    left, top = WINDOW
    with pen.state():
        pen.translate(left, top)
        pen.scale(PIXEL)
        pen.image(skin.pictures["main"], 0, 0, WIDTH, HEIGHT, image_rendering="pixelated")
        for name in PIECES[:count]:
            laid(pen, program, skin, name)
    if 0 < count <= len(PIECES):
        name = PIECES[count - 1]
        marked(pen, *(at + PIXEL * part for at, part in zip((left, top, 0, 0), landing(name))))
        for file, x, y, wide, high in sources(name, program, skin):
            for shown, (from_x, from_y, over, down), at_x, at_y, zoom in FILES:
                if shown == file and from_x <= x < from_x + over and from_y <= y < from_y + down:
                    marked(pen, at_x + zoom * (x - from_x), at_y + zoom * (y - from_y), zoom * wide, zoom * high)


def half(program: Program, time, place: int, left: float, title: str) -> Element:
    skin = lambda: program.wears(place)
    # One more than there are pieces is all of them, with none lit.
    count = computed(lambda: min(max(int((time() % ROUND - FIRST) / EACH) + 1, 0), len(PIECES) + 1))
    over = dict(position="absolute", left=0, top=0, width=HALF + 6, height=HIGH - 62)
    words = [text(span(file, font_weight=700), f"   {said}" if file and said else said, position="absolute", left=x, top=y, white_space="pre") for x, y, file, said in NAMES]

    def told() -> str:
        region = "no region" if skin().rectangles == 1 else f"a region of {skin().rectangles:,} rectangles"
        return f"{len(SIZES)} pictures; {rectangles()} rectangles cut from them, the same in every skin; {skin().colors} colours; {region}."

    return box(text(computed(lambda: skin().name + title), position="absolute", left=0, top=-24, font_size=14, font_weight=700),
               canvas(lambda pen: sheets(pen, skin()), **over), canvas(lambda pen: colored(pen, skin()), **over), *words,
               text(computed(lambda: "cut short: no thumb" if skin().sheets["volume"].shape[0] < THUMBS["volume"].forms[0][1] else ""), position="absolute", left=424, top=398),
               text(computed(told), position="absolute", left=0, top=668),
               canvas(lambda pen: assembled(pen, program, skin(), count()), **over), position="absolute", left=left, top=54, width=HALF, height=HIGH - 62)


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
               text("A skin is files. The same rectangles are cut out of both, and only the paint is another", position="absolute", left=11, top=6.5, color="white",
                    font_weight=700, font_size=13),
               half(program, time, 0, 12, ", which the large player wears"), half(program, time, 1, APART, ", which another player wears"),
               position="absolute", left=left, top=top, width=wide, height=HIGH, **TYPE)
