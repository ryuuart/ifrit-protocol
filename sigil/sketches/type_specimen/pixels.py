"""A word in whole pixels: what becomes of a stroke that falls between two, and how it is brought to fall on one.

``font_smooth="never"`` says of each pixel that it is the letter's or not, and leaves the outline where it lies. So a stroke
is one pixel wide here and two there, and one thinner than a pixel may be nowhere. A face made for screens carries
instructions that move its strokes onto the grid, and Pillow follows those. This face carries none, but its strokes and
heights are axes, and can be cut to whole pixels before a letter is drawn. The dot of an i has no axis of its own, so it is
put in by hand.
"""

from collections import Counter
from functools import cache
from math import ceil

import numpy
from PIL import Image as Raster, ImageDraw, ImageFont
from sigil import Graphics, Image, io, kit, render_cpu
from sigil.elements import Element, box, canvas, text
from sigil.signals import Readable, computed
from sigil.text import layout

from .faces import FLEX, FLEX_FILE, at
from .head import STATIONS, weight_at
from .pen import ASH, INK, RED, ROSE, filled, words

SIZES = [9, 12, 16]
SAID = "minim"              # a scribe's name for an upright stroke
STROKES, DOTS = 10, 2       # that it is written with
WIDE = {9: 28, 12: 37, 16: 48}      # pixels of a picture across
TIMES = 8                   # as large they are shown, and so many units that a pixel is a whole number of those of the page
INSTRUCTED = "Arial.ttf", "Verdana.ttf", "DejaVuSans.ttf"          # faces whose files hold instructions for few pixels

OWN = {axis.tag: axis.default for axis in FLEX_FILE.axes}
ENDS = {axis.tag: (axis.least, axis.most) for axis in FLEX_FILE.axes}


def fitted(size: int) -> dict[str, float]:
    """The face with its strokes and its heights cut to whole pixels of a size, as near as may be to what they were."""
    unit = 1000 / size

    def whole(tag: str, least: int = 0) -> float:
        low, high = ENDS[tag]
        value = max(least, round(abs(OWN[tag]) / unit)) * unit
        return min(high, max(low, value if OWN[tag] >= 0 else -value))

    return {"opsz": 14, "XOPQ": whole("XOPQ", 1), "YOPQ": whole("YOPQ", 1), **{tag: whole(tag) for tag in ("YTUC", "YTLC", "YTAS", "YTDE", "YTFI")}}


def tall(size: int) -> int:
    """The height of a picture of a line in pixels, from over its tallest letter to under its deepest."""
    return size + 2 * (size // 3)


@cache
def instructed(size: int) -> ImageFont.FreeTypeFont:
    """The first of the faces with instructions that this machine has, or the one Pillow brings."""
    for name in INSTRUCTED:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def pixels(units: float, size: int) -> int:
    """So many thousandths of a size in whole pixels, one at the least."""
    return max(1, round(units * size / 1000))


def set_in_pixels(said: str, size: int, way: str, color: str = "black", dots: bool = True) -> Image:
    """The words in a picture one pixel to a unit, on a line ``size`` down and a third."""
    foot, wide = size + size // 3, WIDE[size]
    if way == "instructed":
        picture = Raster.new("RGBA", (wide, tall(size)))
        pen = ImageDraw.Draw(picture)
        pen.fontmode = "1"
        pen.text((1, foot), said, fill=color, font=instructed(size), anchor="ls")
        return io.image(picture)
    cut = way in ("fitted", "dotted")
    axes = fitted(size) if cut else {"opsz": 14}
    line = layout(said.replace("i", "\u0131") if way == "dotted" else said, font_family=FLEX, font_size=size, font_smooth="auto" if way == "smooth" else "never", **at(**axes))
    graphics = Graphics(wide, tall(size))
    filled(graphics, color)
    placed, x = [], 1
    for glyph in line.glyphs:
        # The first stroke of a letter that is cut to whole pixels has to begin on one too, and to leave room by whole ones.
        if cut:
            room = line.outline(glyph).bounds()[0]
            placed.append(line.rest(glyph._replace(x=x + round(room) - room, y=foot)))
            if way == "dotted" and dots and said[glyph.character] == "i":
                stroke = pixels(axes["XOPQ"], size)
                graphics.rect(x + round(room), foot - pixels(axes["YTLC"], size) - 1 - stroke, stroke, stroke)
        else:
            placed.append(line.rest(glyph._replace(x=glyph.x + 1, y=foot)))
        x += round(glyph.advance)
    graphics.glyphs(line, placed)
    return render_cpu(graphics.finish(), wide, tall(size))


def ink(picture: Image) -> numpy.ndarray:
    """How much of each pixel is ink, from 0 to 255."""
    return numpy.frombuffer(picture.rgba8(), numpy.uint8).reshape(picture.height, picture.width, 4)[..., 3]


def runs(inked: numpy.ndarray) -> list[tuple[int, int]]:
    """Where a row of pixels has ink, and how many of them each time."""
    edges = numpy.flatnonzero(numpy.diff(numpy.concatenate([[0], inked.astype(int), [0]])))
    return [(int(start), int(end - start)) for start, end in edges.reshape(-1, 2)]


def strokes(picture: Image, size: int) -> list[tuple[int, int]]:
    """Where a row through the middle of the small letters crosses ink, and how many pixels wide each crossing is."""
    return runs(ink(picture)[size + size // 3 - 1 - size // 4] > 127)


def dots(picture: Image, size: int) -> int:
    """How many pieces of ink stand clear of the letters, over the first empty row that is met going up from the line."""
    inked = ink(picture)[:size + size // 3] > 127
    empty = numpy.flatnonzero(~inked.any(axis=1))
    return len(runs(inked[:empty[-1]].any(axis=0)))


def ways() -> dict[str, tuple[str, str, str]]:
    own = [OWN["XOPQ"] * size / 1000 for size in SIZES]
    least, *more = (f"{wide:.1f}{' of a pixel wide' if size == SIZES[0] else ''} at {size}" for wide, size in zip(own, SIZES))
    bolder = [f"At {size} a stroke is rounded up to {ceil(wide)}, so the word is bolder than the face." for wide, size in zip(own, SIZES) if wide < pixels(OWN["XOPQ"], size) and wide > 1]
    return {
        "smooth": ("Smooth", 'font_smooth="auto"', "Each pixel is as grey as there is letter in it. Every stroke is there, and hardly one has an edge."),
        "never": ("Whole, where the outline lies", 'font_smooth="never"', f"A pixel is the letter’s or it is not. A stroke is {least}, {' and '.join(more)}, and one that falls between two is lost, or takes both."),
        "fitted": ("Whole, cut to pixels by its axes", 'fitted(9)["XOPQ"] == 1000 / 9', f"The strokes and the heights are rounded before a letter is drawn, so every stroke is there and all are alike. {' '.join(bolder)} "
                   "The dot of an i has no axis of its own, not even YTAS moves it, and at 9 it falls between two rows and is lost."),
        "dotted": ("The same, with its dots by hand", 'said.replace("i", "ı")', "An i without its dot, and over it a square as wide as the stroke, one row clear."),
        "instructed": ("Whole, by instructions in the file", "ImageDraw.fontmode = \"1\"", f"Another face, {' '.join(instructed(12).getname())}, drawn by Pillow. Its file tells each stroke and each dot which pixel to go to. This face has no such instructions."),
    }


def crossing() -> Element:
    """How the word is brought to pixels, down, and at what size, across."""
    over, high = 14, 14 * TIMES + 22           # rows from the line up that are shown, and the height of a cell

    def cell(size: int, way: str) -> Element:
        picture = set_in_pixels(SAID, size, way)
        foot, crossed = size + size // 3, strokes(picture, size)
        usual = Counter(wide for _, wide in crossed).most_common(1)[0][0]

        def draw(pen: Graphics) -> None:
            pen.image(picture, -TIMES, (over - foot) * TIMES, picture.width * TIMES, picture.height * TIMES, image_rendering="pixelated")
            if way == "smooth":
                some = ink(picture)
                words(pen, f"{((some > 0) & (some < 255)).sum()} of {(some > 0).sum()} pixels grey", 0, 10, 10.5, ASH, 600)
                return
            for start, wide in crossed:
                color = INK if wide == usual else RED
                filled(pen, color)
                pen.rect((start - 1) * TIMES, over * TIMES + 4, wide * TIMES - 1, 3)
                words(pen, wide, (start - 1 + wide / 2) * TIMES, over * TIMES + 19, 10.5, color, 600, "center")
            seen = dots(picture, size)
            words(pen, f"{len(crossed)} of {STROKES} strokes", 0, 10, 10.5, INK if len(crossed) == STROKES else RED, 600)
            words(pen, f"{seen} of {DOTS} dots", 98, 10, 10.5, INK if seen == DOTS else RED, 600)

        return canvas(draw, width=(WIDE[size] - 1) * TIMES, height=high)

    rows = [(box(text(label, font_size=13, font_weight=600), text(code, classes="code"), text(note, classes="caption", max_width=340), gap=5), *(cell(size, way) for size in SIZES))
            for way, (label, code, note) in ways().items()]
    return kit.table(rows, heads=("how, down; how large, across", *(f"{size} pixels" for size in SIZES)), left=[1, 2, 3],
                     grid_template_columns="minmax(0px, 1fr) " + " ".join(f"{(WIDE[size] - 1) * TIMES + 34}px" for size in SIZES))


# -- Letters that are kept ---------------------------------------------

KEPT = 16


def tint(color: str) -> tuple[float, ...]:
    return tuple(int(color[place:place + 2], 16) / 255 for place in (1, 3, 5))


@cache
def kept(letter: str) -> tuple[Graphics, int]:
    """A letter drawn into pixels once, white so that it takes any colour, and how many pixels the next one is from it."""
    picture = set_in_pixels(letter, KEPT, "dotted", "white", dots=False)
    mark = Graphics(picture.width, picture.height)
    mark.image(picture, image_rendering="pixelated")
    return mark, round(layout(letter, font_family=FLEX, font_size=KEPT, **at(**fitted(KEPT))).width)


def reused(time: Readable[float]) -> Element:
    """The kept letters with a number that changes, set close and wide and over a second pass, and one dot stamped wherever one is due."""
    axes = fitted(KEPT)
    stroke, foot = pixels(axes["XOPQ"], KEPT), KEPT + KEPT // 3
    dot = Graphics(stroke, stroke)
    filled(dot, "white")
    dot.rect(0, 0, stroke, stroke)
    weight = computed(lambda: weight_at(time()))
    least, most = STATIONS[0], STATIONS[-1]
    marks = 37

    def spell(pen: Graphics, said: str, x: float, line: float, times: int, tracking: int = 0, shade: bool = False) -> None:
        """Some words on a line, a pixel of theirs so many units large."""
        pen.push()
        pen.translate(x, line - foot * times)
        pen.scale(times)
        across, dotted = -1, []
        for letter in said:
            mark, advance = kept(letter)
            if letter != " ":
                pen.instances(mark, [(across + 1, 1), (across, 0)] if shade else [(across, 0)], tint=[tint(ROSE), tint(INK)] if shade else [tint(INK)])
            if letter == "i":
                left = next(column for column, inked in enumerate(ink(set_in_pixels("i", KEPT, "dotted")).any(axis=0)) if inked)
                dotted.append((across + left, foot - pixels(axes["YTLC"], KEPT) - 1 - stroke))
            across += advance + tracking
        if dotted:
            pen.instances(dot, dotted, tint=[tint(RED)] * len(dotted))
        pen.pop()

    def board(pen: Graphics) -> None:
        spell(pen, f"{weight()}", 0, 120, 8, shade=True)
        spell(pen, f"wght {weight()}", 400, 52, 4)
        spell(pen, f"wght {weight()}", 400, 120, 4, 3)
        spell(pen, SAID, 976, 120, 8)
        lit = (weight() - least) / (most - least) * (marks - 1)
        pen.instances(dot, [(37.6 * place, 160) for place in range(marks)], scale=4, tint=[tint(RED if place <= lit else ROSE) for place in range(marks)])

    return kit.figure(canvas(board, width=1362, height=176), label="Drawn once, and shown wherever they are wanted", code="graphics.instances(mark, places, scale=, tint=)",
                      caption=f"The number is the weight that the name at the head of the sheet has now, and the row of squares is the way from {least} to {most}. Every letter is drawn into its pixels once, in white, and takes its colour where it is "
                              "shown: over a paler copy of itself one pixel off, set close, or set three pixels wider. The dot of the i is a picture of its own, and the squares of the row are the same one.")


def parts(time: Readable[float]) -> list[Element]:
    return [kit.section("In whole pixels", crossing(), reused(time),
                        note=f"A minim is a scribe’s name for one upright stroke, and the word has {STROKES} of them and {DOTS} dots. A pixel is shown {TIMES} units large. Under each stroke is how many pixels wide it is, in red where it is not as the others.")]
