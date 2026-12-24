"""Ten brushes, one curve: each stock brush of sigil.brush along the same line, its name beside it.

The middle column is what a brush answers besides: the pressure and
the speed of the hand, a tip of the sketch's own, a paper whose tooth the
stroke catches on, and one brush crossing itself. The right-hand one is
how its dabs are placed, and what fills a region or a band.

EDIT THESE FIRST
  STOCK  — the brushes, each with the colour it is drawn in.
  curve  — the line every one of them follows.
  ANSWERS, PLACES — what the second and third columns draw, one function a row.
"""

import math
from dataclasses import replace

import numpy

from sigil import Gradient, Graphics, Image, Path, brush, kit, shapes, sketch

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
    line.bezier_curve_to(x + width * 0.22, y - 44, x + width * 0.34, y - 30, x + width * 0.5, y)
    line.bezier_curve_to(x + width * 0.66, y + 30, x + width * 0.8, y + 36, x + width, y - 12)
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
        loop.bezier_curve_to(x + 210, middle - 80, x - 90, middle - 80, x + 116, middle + 34)
        brush.paint(graphics, loop, (brush.marker, brush.watercolor, brush.pastel)[step], color=color)


ANSWERS = [("pressure", pressed), ("speed", hurried), ("twist", leaning), ("a tip of one's own", leaves),
           ("paper", on_paper), ("end=0.6", unfinished), ("crossing itself", crossing)]


def beads(graphics, line):
    # Six units apart however lightly the pen is pressed, so its light ends show the beads they are made of.
    bead = brush.Brush(size=26, spacing="6px", flow=0.45, dab_by=brush.Drive("pressure", (0.12, 1)))
    brush.paint(graphics, line, bead, color="#1a4761", pressure=(0, 1, 0))


def shaken(graphics, line):
    for aside, jitter in ((-14, 0), (14, 0.4)):
        rake = brush.Brush(size=20, spacing="7px", roundness=0.1, rotate="90deg", jitter=jitter)
        brush.paint(graphics, line.transformed((1, 0, 0, 1, 0, aside)), rake, color="#c23b2c")


def thrown(graphics, line):
    for scatter_over, start, end in (("radius", 0, 0.47), ("area", 0.53, 1)):
        can = brush.Brush(size=26, dab=0.08, spacing="3px", count=12, scatter=1, scatter_over=scatter_over, flow=0.6)
        brush.paint(graphics, line, can, color="#8c4f1f", start=start, end=end)


def timed(graphics, line):
    # Slow at both ends and quick between: each place's time is all the brush is told.
    slowing = brush.Drive("speed", (1, 0.12), over=(0, 900))
    pen = brush.Brush(size=26, spacing="1px", size_by=slowing)
    brush.paint(graphics, line, pen, color="#15171c", seconds=(0, 0.6, 0.9, 1, 1.1, 1.2, 1.5, 2.1))


def aside(graphics, line):
    brush.paint(graphics, line, brush.Brush(size=1.2), color=QUIET)
    leaning = brush.Brush(size=24, spacing="5px", flow=0.5, roundness=0.2, follow=False, offset=1.2,
                          offset_by=brush.Drive("tilt"), rotate_by=brush.Drive("azimuth", (0, math.tau), over=(0, math.tau)))
    brush.paint(graphics, line, leaning, color="#2f6b52", tilt=(0.2, 1, 0.2), azimuth=(0, math.tau))


def petals(line):
    left, top, right, bottom = line.bounds()
    return [shapes.blob(seed, radius=42, x=left + 62 + seed * 142, y=(top + bottom) / 2) for seed in range(3)]


def hatched(graphics, line):
    looks = ((9, "45deg", brush.pencil), ((5, 16), "0deg", replace(brush.ink, size=4)), (11, "120deg", brush.crayon))
    for petal, (spacing, angle, tool) in zip(petals(line), looks):
        size = min(tool.size, 5)
        brush.paint(graphics, brush.hatch(petal, spacing, angle=angle, jitter=0.15), tool, size=size, color="#1d3b34")


def flooded(graphics, line):
    looks = ((brush.watercolor, "#2d6fa8", 0.7), (brush.charcoal, "#26221f", 0), (brush.pastel, "#c9772c", 0.4))
    for petal, (tool, color, edge) in zip(petals(line), looks):
        brush.fill(graphics, petal, tool, color=color, edge=edge)


def banded(graphics, line):
    left, _, right, _ = line.bounds()
    graphics.fill(Gradient.linear(left, 0, right, 0, [(0, (0.76, 0.23, 0.17, 1)), (0.5, (0.88, 0.54, 0.12, 1)),
                                                      (1, (0.18, 0.44, 0.66, 1))]))
    graphics.path(brush.ribbon(line, (0, 40, 14, 34, 0)))


PLACES = [("spacing in units", beads), ("jitter 0, 0.4", shaken), ("over radius, area", thrown), ("seconds", timed),
          ("offset", aside), ("hatch", hatched), ("fill", flooded), ("ribbon", banded)]


@sketch(size=(1860, 920))
class Brushes:
    def draw(self):
        graphics = Graphics(*self.context.size)
        graphics.clear(GROUND)
        graphics.no_stroke()
        graphics.fill(INK)
        graphics.text_style(kit.SANS, 26)
        graphics.text("One curve, ten brushes", 48, 62)
        graphics.text_style(font_size=13)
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
        for row, (name, placed) in enumerate(PLACES):
            y = TOP + row * PITCH * 1.29
            graphics.fill(QUIET)
            graphics.text(name, 1250, y + 12)
            placed(graphics, curve(1400, y, 410))
        return graphics
