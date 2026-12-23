"""Ten brushes, one curve: each stock brush of sigil.brush along the same line, its name beside it.

The right-hand column is what a brush answers besides: the pressure and
the speed of the hand, a tip of the sketch's own, a paper whose tooth the
stroke catches on, and one brush crossing itself.

EDIT THESE FIRST
  STOCK  — the brushes, each with the colour it is drawn in.
  curve  — the line every one of them follows.
  ANSWERS — what the second column draws, one function a row.
"""

import math
from dataclasses import replace

import numpy

from sigil import Graphics, Image, Path, brush, kit, sketch

GROUND, INK, QUIET = "#f4eddd", "#2b2723", "#8b8172"

STOCK = {
    "pencil": "#39363a",
    "ink": "#15171c",
    "nib": "#243a5e",
    "marker": "#e08a1e",
    "charcoal": "#26221f",
    "pastel": "#3f7f8c",
    "crayon": "#c23b2c",
    "dry_brush": "#1d3b34",
    "watercolor": "#2d6fa8",
    "spray": "#7a3f86",
}

TOP, PITCH = 128, 78


def curve(x: float, y: float, width: float) -> Path:
    line = Path()
    line.move_to(x, y + 8)
    line.curve_to(x + width * 0.22, y - 44, x + width * 0.34, y - 30, x + width * 0.5, y)
    line.curve_to(x + width * 0.66, y + 30, x + width * 0.8, y + 36, x + width, y - 12)
    return line


def tooth(side: int = 128) -> Image:
    """A tile of paper: opaque on its ridges, clear in its hollows, meeting itself at every edge."""
    field = numpy.random.default_rng(5).normal(size=(side, side))
    waves = numpy.hypot(*numpy.meshgrid(numpy.fft.fftfreq(side), numpy.fft.fftfreq(side)))
    field = numpy.fft.ifft2(numpy.fft.fft2(field) * numpy.exp(-((waves / 0.3) ** 2))).real
    pixels = numpy.full((side, side, 4), 255, numpy.uint8)
    pixels[..., 3] = numpy.clip(field / field.std() * 170 + 150, 0, 255)
    return Image.from_rgba8(side, side, pixels)


PAPER = tooth().pattern()
LEAF = Path.from_svg("M0 0C3 -5 9 -5 14 0C9 5 3 5 0 0Z")


def pressed(graphics, line):
    brush.paint(graphics, line, brush.ink, color="#15171c", size=22, pressure=(0.1, 1, 0.15, 0.9, 0.1, 0.7, 0))


def hurried(graphics, line):
    can = replace(brush.spray, size_by=(brush.Drive("speed", (0.35, 1), over=(0, 900)), *brush.spray.size_by),
                  flow_by=brush.Drive("speed", (1, 0.3), over=(0, 900)))
    brush.paint(graphics, line, can, color="#7a3f86", size=54, speed=(0, 900, 0))


def leaning(graphics, line):
    flat = replace(brush.nib, size=26, spacing=0.25, roundness=0.1, rotate=0,
                   rotate_by=brush.Drive("twist", (0, 2 * math.tau), over=(0, 2 * math.tau)))
    brush.paint(graphics, line, flat, color="#2f6b52", twist=(0, 2 * math.tau))


def leaves(graphics, line):
    sprig = brush.Brush(size=18, tip=LEAF, spacing=0.42, scatter=0.45, opacity=0.9,
                        size_by=brush.Drive("random", (0.5, 1.2)), rotate_by=brush.Drive("random", (-1.1, 1.1)))
    brush.paint(graphics, line, sprig, color="#5d7a2a")


def on_paper(graphics, line):
    stick = brush.Brush(size=26, spacing=0.05, hardness=0.6, flow=0.5, paper=PAPER, pressure=(0.6, 1, 1, 0.6),
                        size_by=brush.Drive("pressure"))
    brush.paint(graphics, line, stick, color="#a4502a")


def unfinished(graphics, line):
    brush.paint(graphics, line, brush.pencil, color="#b9b0a0")
    brush.paint(graphics, line, brush.dry_brush, color="#1d3b34", end=0.6)


def crossing(graphics, line):
    left, top, right, bottom = line.bounds()
    middle = (top + bottom) / 2
    for step, color in enumerate(("#e08a1e", "#2d6fa8", "#c23b2c")):
        x = left + step * (right - left) / 3
        loop = Path()
        loop.move_to(x, middle + 34)
        loop.curve_to(x + 210, middle - 80, x - 90, middle - 80, x + 116, middle + 34)
        brush.paint(graphics, loop, (brush.marker, brush.watercolor, brush.pastel)[step], color=color)


ANSWERS = [("pressure", pressed), ("speed", hurried), ("twist", leaning), ("a tip of one's own", leaves),
           ("paper", on_paper), ("end=0.6", unfinished), ("crossing itself", crossing)]


@sketch(size=(1240, 920))
class Brushes:
    def draw(self):
        graphics = Graphics(*self.context.size)
        graphics.clear(GROUND)
        graphics.no_stroke()
        graphics.fill(INK)
        graphics.text_font(kit.SANS, 26)
        graphics.text("One curve, ten brushes", 48, 62)
        graphics.text_size(13)
        for row, (name, color) in enumerate(STOCK.items()):
            y = TOP + row * PITCH
            graphics.fill(QUIET)
            graphics.text(name, 48, y + 12)
            brush.paint(graphics, curve(150, y, 420), getattr(brush, name), color=color)
        for row, (name, answer) in enumerate(ANSWERS):
            y = TOP + row * PITCH * 1.5
            graphics.fill(QUIET)
            graphics.text(name, 640, y + 12)
            answer(graphics, curve(780, y, 410))
        return graphics
