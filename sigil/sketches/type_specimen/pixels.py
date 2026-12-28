"""A word in whole pixels: what becomes of a stroke that falls between two, and two ways to have it fall on one.

``font_smooth="never"`` says of each pixel that it is the letter's or not, and leaves the outline where it lies. So a stroke
is one pixel wide here and two there, and one thinner than a pixel may be nowhere. A face made for screens carries
instructions that move its strokes onto the grid, and Pillow follows those. This face carries none, but its strokes and
heights are axes, and can be cut to whole pixels before a letter is drawn.
"""

from collections import Counter
from functools import cache
from math import ceil

import numpy
from PIL import Image as Raster, ImageDraw, ImageFont
from sigil import Graphics, Image, io, kit, render_cpu
from sigil.elements import Element, canvas, text
from sigil.signals import Readable, computed
from sigil.text import layout

from .faces import FLEX, FLEX_FILE, at
from .pen import INK, RED, filled, words

SIZES = [9, 12, 16]
SAID = "minim"              # a scribe's name for an upright stroke
STROKES = 10                # that it is written with
WIDE = 54                   # pixels of a picture across, and TIMES as large they are shown
TIMES = 6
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


def set_in_pixels(said: str, size: int, way: str, color: str = "black") -> Image:
    """The words in a picture one pixel to a unit, on a line ``size`` down and a third."""
    foot = size + size // 3
    if way == "instructed":
        for name in INSTRUCTED:
            try:
                face = ImageFont.truetype(name, size)
                break
            except OSError:
                continue
        else:
            face = ImageFont.load_default(size)
        picture = Raster.new("RGBA", (WIDE, tall(size)))
        pen = ImageDraw.Draw(picture)
        pen.fontmode = "1"
        pen.text((1, foot), said, fill=color, font=face, anchor="ls")
        return io.image(picture)
    axes = fitted(size) if way == "fitted" else {"opsz": 14}
    line = layout(said, font_family=FLEX, font_size=size, font_smooth="auto" if way == "smooth" else "never", **at(**axes))
    graphics = Graphics(WIDE, tall(size))
    filled(graphics, color)
    placed, x = [], 1
    for glyph in line.glyphs:
        # The first stroke of a letter that is cut to whole pixels has to begin on one too, and to leave room by whole ones.
        if way == "fitted":
            room = line.outline(glyph).bounds()[0]
            placed.append(line.rest(glyph._replace(x=x + round(room) - room, y=foot)))
        else:
            placed.append(line.rest(glyph._replace(x=glyph.x + 1, y=foot)))
        x += round(glyph.advance)
    graphics.glyphs(line, placed)
    return render_cpu(graphics.finish(), WIDE, tall(size))


def strokes(picture: Image, size: int) -> list[tuple[int, int]]:
    """Where a row through the middle of the small letters crosses ink, and how many pixels wide each crossing is."""
    pixels = numpy.frombuffer(picture.rgba8(), numpy.uint8).reshape(picture.height, picture.width, 4)[..., 3][size + size // 3 - 1 - size // 4] > 127
    edges = numpy.flatnonzero(numpy.diff(numpy.concatenate([[0], pixels.astype(int), [0]])))
    return [(int(start), int(end - start)) for start, end in edges.reshape(-1, 2)]


WAYS = {
    "smooth": ("Smooth", 'font_smooth="auto"'),
    "never": ("Whole pixels, where the outline lies", 'font_smooth="never"'),
    "fitted": ("Whole pixels, cut to them by its axes", '"XOPQ", "YTLC", … in whole pixels'),
    "instructed": ("Whole pixels, by instructions in the file", "Pillow, in another face"),
}


def crossing() -> Element:
    def cell(size: int, way: str) -> Element:
        picture = set_in_pixels(SAID, size, way)
        crossed = strokes(picture, size)
        usual = Counter(wide for _, wide in crossed).most_common(1)[0][0] if crossed else 0
        high = tall(size) * TIMES

        def draw(pen: Graphics) -> None:
            pen.image(picture, 0, 0, WIDE * TIMES, high, image_rendering="pixelated")
            if way != "smooth":
                for start, wide in crossed:
                    filled(pen, INK if wide == usual else RED)
                    pen.rect(start * TIMES, high - 2, wide * TIMES - 1, 3)
                    words(pen, wide, (start + wide / 2) * TIMES, high + 13, 10.5, INK if wide == usual else RED, 600, "center")

                words(pen, f"{len(crossed)} of {STROKES}", pen.width - 6, 14, 10.5, INK if len(crossed) == STROKES else RED, 600, "right")

        return canvas(draw, width=WIDE * TIMES, height=high + 18)

    return kit.comparison(*(
        kit.figure(*(cell(size, way) for size in SIZES), text(code, classes="code"), label=label) for way, (label, code) in WAYS.items()))


# -- Letters that are kept ---------------------------------------------

LIT = (1.0, 0.72, 0.36)
SHADE = tuple(channel / 4 for channel in LIT)


@cache
def kept(letter: str, size: int = 16) -> tuple[Graphics, int]:
    """A letter drawn into pixels once, white so that it takes any colour, and how many pixels the next one is from it."""
    picture = set_in_pixels(letter, size, "fitted", "white")
    mark = Graphics(picture.width, picture.height)
    mark.image(picture, image_rendering="pixelated")
    return mark, ceil(layout(letter, font_family=FLEX, font_size=size, **at(**fitted(size))).width)


def disc(pixels: int) -> Image:
    """A white disc with a soft edge, two pixels clear of the picture's own."""
    graphics = Graphics(pixels, pixels)
    filled(graphics, "white")
    graphics.circle(pixels / 2, pixels / 2, pixels / 2 - 2)
    return render_cpu(graphics.finish(), pixels, pixels)


def reused(time: Readable[float]) -> Element:
    """The kept letters as a board has them: a number that counts, set close and wide, a second pass, and one dot stamped."""
    dot = disc(32)
    count = computed(lambda: f"{1100 + 11 * int(time() * 10):04d}")

    def spell(pen: Graphics, said: str, x: float, y: float, tracking: int, times: int, shade: bool) -> None:
        pen.push()
        pen.translate(x, y)
        pen.scale(times)
        across = 0
        for letter in said:
            mark, advance = kept(letter)
            if letter != " ":
                places = [(across + 1, 1), (across, 0)] if shade else [(across, 0)]
                pen.instances(mark, places, tint=[SHADE, LIT] if shade else [LIT])
            across += advance + tracking
        pen.pop()

    def board(pen: Graphics) -> None:
        spell(pen, f"{count()} px", 26, 0, 0, 6, True)
        spell(pen, f"{count()} px", 560, 38, 0, 2, False)
        spell(pen, f"{count()} px", 560, 86, 4, 2, False)
        # One white dot, in as many colours and sizes as it is asked for.
        pen.instances(dot, [(960 + 128 * place, 58) for place in range(3)], scale=100 / dot.width, tint=[(1, 1, 1), LIT, (1.0, 0.18, 0.31)])
        lit = int(time() * 5) % 20
        pen.instances(dot, [(910 + 18.9 * place, 140) for place in range(20)], scale=14 / dot.width, tint=[LIT if place <= lit else SHADE for place in range(20)])

    return kit.figure(kit.well(canvas(board, width=1320, height=160), dark=True, height=196),
                      code="graphics.instances(mark, places, scale=, tint=)",
                      caption="Every letter is drawn into its pixels once, in white, and shown as often as it is wanted: over a darker copy of itself one pixel off, close and wide, in any colour. So is the dot.")


def parts(time: Readable[float]) -> list[Element]:
    return [kit.section("In whole pixels", crossing(), reused(time),
                        note=f"At {SIZES[0]}, {SIZES[1]} and {SIZES[2]} pixels, {TIMES} times as large. Under each stroke is how many pixels wide it is, in red where it is not as the others, and over it how many of the ten are there. Minim is a scribe\u2019s name for one such stroke.")]
