"""Paints that go on past their edge, and an image drawn whole, in part and by its nearest pixel.

Each figure stands over the call that made it. The first two rows are
gradients and an image as paints, told each way to go on. The third is a
sheet of eight marks, each eight pixels a side: the sheet smooth and as
squares of its own colours, one mark cut out of it, and marks cut out one
after another to write a line. Nothing moves here.

EDIT THESE FIRST
  STOPS, MARKS — the colours that repeat and the marks on the sheet.
  FIGURES — the calls, shown as they are written.
"""

from sigil import Gradient, Graphics, Image, kit, sketch
from sigil.elements import Tree, box, grid, image, text

PALETTE = kit.PALETTE
WIDTH, HEIGHT = 264, 132
STOPS = [(0, PALETTE.figure), (0.5, PALETTE.cool), (1, PALETTE.warm)]

#: Eight marks, eight pixels a side, a row of a mark to a number.
MARKS = [
    (0x00, 0x18, 0x3C, 0x7E, 0x7E, 0x3C, 0x18, 0x00), (0x00, 0x7E, 0x42, 0x42, 0x42, 0x42, 0x7E, 0x00),
    (0x18, 0x18, 0x18, 0xFF, 0xFF, 0x18, 0x18, 0x18), (0x81, 0x42, 0x24, 0x18, 0x18, 0x24, 0x42, 0x81),
    (0x01, 0x03, 0x07, 0x0F, 0x1F, 0x3F, 0x7F, 0xFF), (0xAA, 0x55, 0xAA, 0x55, 0xAA, 0x55, 0xAA, 0x55),
    (0x3C, 0x42, 0x81, 0x99, 0x99, 0x81, 0x42, 0x3C), (0xFF, 0x00, 0xFF, 0x00, 0xFF, 0x00, 0xFF, 0x00),
]


def draw_sheet() -> Image:
    """The marks side by side, one pixel to a bit, on a ground of two tones so that each part's edge shows."""
    inks = [(245, 214, 110, 255), (126, 199, 214, 255)]
    grounds = [(36, 44, 58, 255), (60, 40, 58, 255)]
    pixels = bytearray()
    for row in range(8):
        for index, mark in enumerate(MARKS):
            for column in range(8):
                pixels.extend((inks if mark[row] >> (7 - column) & 1 else grounds)[index % 2])
    return Image.from_rgba8(64, 8, bytes(pixels))


SHEET = draw_sheet()
MARK = (24, 0, 8, 8)


def painted(paint) -> Graphics:
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.fill(paint)
    graphics.rect(0, 0, WIDTH, HEIGHT)
    return graphics


def write_line(graphics: Graphics) -> None:
    for place, mark in enumerate((0, 2, 6, 3, 1, 4, 0, 5)):
        graphics.image(SHEET, 4 + place * 32, 50, 32, 32, source_rect=(mark * 8, 0, 8, 8), image_rendering="pixelated")


def linear(spread_method: str) -> Gradient:
    return Gradient.linear(90, 0, 150, 30, STOPS, spread_method=spread_method)


def shown(draw) -> Graphics:
    graphics = Graphics(WIDTH, HEIGHT)
    draw(graphics)
    return graphics


FIGURES = [
    lambda: painted(linear("pad")),
    lambda: painted(linear("repeat")),
    lambda: painted(linear("reflect")),
    lambda: painted(Gradient.radial(132, 66, 30, STOPS, spread_method="repeat")),

    lambda: painted(SHEET),
    lambda: painted(SHEET.pattern()),
    lambda: painted(SHEET.pattern("reflect")),
    lambda: painted(Gradient.conic(132, 66, 0, 0.7, STOPS, spread_method="reflect")),

    lambda: shown(lambda pen: pen.image(SHEET, 0, 50, 264)),
    lambda: shown(lambda pen: pen.image(SHEET, 0, 50, 264, image_rendering="pixelated")),
    lambda: shown(lambda pen: pen.image(SHEET, 66, 0, 132, source_rect=MARK)),
    lambda: shown(write_line),
]


def figure(call):
    """What a call answers, over the call."""
    return box(box(image(call()), background=PALETTE.cell, overflow="hidden"),
               text(kit.source(call), font_size=9.5, color=PALETTE.ash, font_family=kit.MONO), gap=8, min_width=0)


@sketch(size=(1172, 610))
class Repeats:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=24, gap=16, background=PALETTE.background,
                         color=PALETTE.foreground, font_family=kit.SANS)
        self.figures = [figure(call) for call in FIGURES]

    def draw(self):
        self.tree.render([
            text("Paints that go on, and parts of an image", font_size=18, font_weight=600),
            grid(self.figures, grid_template_columns="repeat(4, 1fr)", gap=(16, 20)),
        ])
        return self.tree
