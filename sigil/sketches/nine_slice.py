"""One carved frame as an image, cut into nine and stretched to frame a panel of any size.

The corners keep their size, the edges stretch along one axis and the
centre along both. The guides over the image mark where it is cut. The
first pair of panels says how many of its pixels make a unit, two and then
one; where two corners are taller than the panel they are squeezed to
share it. The second pair wears one image twice, as the paint of a box and
drawn by the pen. The panel at the foot changes size all the time.

EDIT THESE FIRST
  draw_frame() — the frame that is cut.
  OAK, CRIMSON, AZURE — its parchment, its wood and its gold.
  slices() — where it is cut, and how large each part is drawn.
"""

from itertools import product
from math import sin

import sigil
from sigil import Graphics, kit, sketch
from sigil.elements import Tree, box, canvas, image, paint, row, rule, text
from sigil.fills import region

WIDTH, HEIGHT = 250, 96
OAK = (0.88, 0.80, 0.62), (0.36, 0.22, 0.11), (0.85, 0.64, 0.22)
CRIMSON = (0.94, 0.86, 0.76), (0.55, 0.14, 0.16), (0.84, 0.60, 0.22)
AZURE = (0.93, 0.89, 0.78), (0.13, 0.23, 0.52), (0.82, 0.62, 0.20)
LETTERING, GUIDE = (0.169, 0.110, 0.043), (0.86, 0.88, 0.94)

RULE = kit.PALETTE.rule
STYLESHEET = [
    kit.STYLESHEET,
    rule(":root", line_height=1.18, font_size=11),
    rule(".stage", padding="34px 40px 22px"),
    rule(".header", padding_bottom=12, margin_bottom=13, border_width=(0, 0, 1, 0), border_color=RULE),
    rule(".title", font_weight=400, line_height=1.2),
    rule(".subtitle", font_size=12),
    rule(".footer", padding_top=12, margin_top=13, border_width=(1, 0, 0, 0), border_color=RULE),
    rule(".section", gap=28),
    rule(".heading", font_size=11.5, font_weight=400, font_family=kit.MONO, letter_spacing=1.4),
    rule(".comparison", gap=28),
    rule(".well", border_radius=0),
    rule(".readout", letter_spacing=0.5, color=kit.PALETTE.figure),
]


def draw_frame(colors, size: int) -> sigil.Image:
    """A band of wood between two gold trims, a boss in each corner and a stud on each side, round parchment."""
    parchment, wood, gold = colors
    drawing = Graphics(size, size)

    def ring(inset, radius):
        drawing.rect(size * inset, size * inset, size * (1 - 2 * inset), size * (1 - 2 * inset), size * radius)

    drawing.no_stroke()
    drawing.fill((*parchment, 0.96))
    drawing.rect(5, 5, size - 10, size - 10, size * 0.14)
    drawing.no_fill()
    drawing.stroke(wood)
    drawing.stroke_weight(size * 0.10)
    ring(0.07, 0.16)
    drawing.stroke(gold)
    drawing.stroke_weight(1.6)
    ring(0.135, 0.10)
    ring(0.02, 0.20)
    drawing.no_stroke()
    for x, y in product((size * 0.13, size * 0.87), repeat=2):
        drawing.fill(tuple(channel * 0.6 for channel in wood))
        drawing.circle(x, y, size * 0.17)
        drawing.fill(gold)
        reach = size * 0.042
        drawing.quad(x, y - reach, x + reach, y, x, y + reach, x - reach, y)
    for x, y in ((0.5, 0.075), (0.5, 0.925), (0.075, 0.5), (0.925, 0.5)):
        drawing.circle(size * x, size * y, 5.2)
    return sigil.render_cpu(drawing.finish(), size, size)


def slices(pixels: int, room: float, density: float):
    """The thirds of a side of the image, each as where it starts in pixels, then where it is drawn and how long."""
    third = pixels // 3
    corner = min(third / density, room / 2)
    return (0, 0, corner), (third, corner, room - 2 * corner), (2 * third, room - corner, corner)


def draw_sliced(graphics, frame, width, height, density=1):
    """The nine parts of a frame over a rectangle, ``density`` of its pixels to a unit in the corners."""
    third = frame.width // 3
    for (left, x, across), (top, y, down) in product(slices(frame.width, width, density),
                                                     slices(frame.height, height, density)):
        if across > 0 and down > 0:
            graphics.image(region(frame, left, top, third, third), x, y, across, down)


def sliced(frame, density=1):
    """The nine parts as a step of an element's paint, over its box."""
    return lambda graphics, placed: draw_sliced(graphics, frame, *placed.bounds[2:], density)


def direct(graphics):
    """The nine parts drawn by the pen, over a canvas."""
    draw_sliced(graphics, azure, graphics.width, graphics.height)


def draw_guides(graphics, placed):
    """A line at each third of the image."""
    graphics.no_stroke()
    graphics.fill(GUIDE)
    for third in (64, 128):
        graphics.rect(third, 0, 1, 192)
        graphics.rect(0, third, 192, 1)


def panel(words, *behind, width=WIDTH, height=HEIGHT, **declared):
    """A line of type in the middle of a frame."""
    return box(*behind, text(words, font_size=17, color=LETTERING), width=width, height=height, align_self="center",
               align_items="center", justify_content="center", position="relative", **declared)


def framed(words, call, label, caption):
    """A panel painted by a call, under the call."""
    return kit.figure(panel(words, paint=[call()]), label=label, code=kit.source(call), caption=caption)


# What the calls are written with.
oak, crimson, azure = draw_frame(OAK, 192), draw_frame(CRIMSON, 192), draw_frame(AZURE, 96)


@sketch(size=(1100, 830), capture_at=6.0)
class NineSlice:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        stretch = 0.5 + 0.5 * sin(self.context.clock.time * 1.4)
        width, height = WIDTH + 66 * stretch, HEIGHT + 26 * stretch
        self.tree.render(kit.stage(
            row(
                box(
                    text("ONE SOURCE TEXTURE", classes="label"),
                    text("192 × 192 px · 2× density", classes="readout"),
                    kit.well(image(oak, paint=[paint.content, draw_guides]), height=244),
                    text("The four corners retain their size. Edge bands stretch along one axis; the centre "
                         "stretches along both."),
                    text("The guides mark thirds of the source image. Density converts those source pixels into "
                         "layout units."),
                    width=288, gap=18,
                ),
                box(
                    kit.comparison(
                        framed("BEGIN QUEST", lambda: sliced(oak, density=2), "DECLARED DENSITY",
                               "The generated bands land at their intended weight."),
                        framed("BEGIN QUEST", lambda: sliced(oak, density=1), "SOURCE PIXELS AS UNITS",
                               "The same bands occupy twice the layout space."),
                    ),
                    kit.comparison(
                        framed("DECOMPOSED", lambda: sliced(azure), "COMPOSE DECORATION",
                               "The decoration divides the texture into rectangles."),
                        kit.figure(panel("DIRECT", canvas(direct, position="absolute", inset=0)),
                                   label="DIRECT CANVAS", code="draw_sliced(graphics, azure, width, height)",
                                   caption="The same rectangles through the explicit draw call."),
                    ),
                    width=700, gap=30,
                ),
                gap=32,
            ),
            kit.section(
                "LIVE RESIZE",
                row(
                    kit.well(panel("RESIZE THE MIDDLE", width=width, height=height,
                                   paint=[sliced(crimson, density=2)]), width=500, height=160),
                    box(
                        text(f"{width:.0f} × {height:.0f} layout units", classes="readout"),
                        text("The destination is laid out again every frame. Watch the straight bands grow while the "
                             "carved corners retain their shape.", width=360),
                        gap=14,
                    ),
                    gap=32,
                ),
                note="Corner bands keep their dimensions",
            ),
            title="A frame that can change size",
            subtitle="Nine regions, one texture. Separate source density from the draw path and the changing "
                     "destination.",
            footer="Both draw paths use rectangles supported by raster and device backends.",
        ))
        return self.tree
