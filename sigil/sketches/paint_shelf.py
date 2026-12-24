"""The paints a plain gradient cannot spell: a focus off the centre, an angular window, and pixels of the sketch's own.

A radial whose centre is moved slides as a whole, its outer edge with it.
Move the focus instead and the outer circle stays where it was while only
the hot spot travels, which is what a highlight on a sphere does. A sweep
runs between two angles, and the part of the turn outside them is the flat
colour of the nearer end. The last cell is a small raster, drawn once and
repeated across the cell pixel for unit. Nothing moves.

EDIT THESE FIRST
  FOCUS — how far the hot spot is moved, in units.
  WINDOW — the angles the second sweep starts and ends at, clockwise from the right.
"""

from math import hypot, radians

from sigil import Gradient, Image, kit, sketch
from sigil.elements import Tree, row, rule, text

FOCUS = 44
WINDOW = 45, 315

CELL, PICTURE, RADIUS = 328, 210, 92
MIDDLE = CELL / 2, PICTURE / 2

# One ramp for every radial, so what differs between them is the falloff and never the colours.
EMBER = [((1.00, 0.96, 0.82), 0), ((0.98, 0.62, 0.24), 0.35), ((0.12, 0.10, 0.16), 1)]
# The wheel ends on the colour it began with, so the only seam in it is the one at the start angle.
WHEEL = [((0.94, 0.34, 0.32), 0), ((0.94, 0.82, 0.32), 0.25), ((0.36, 0.86, 0.56), 0.5), ((0.40, 0.60, 0.96), 0.75),
         ((0.94, 0.34, 0.32), 1)]

# The title is in the interface face's cut for 20 units, which is wider than the one for the title's own size.
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="system-ui"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4, font_variation_settings="'opsz' 20"),
    rule(".content", gap=26),
    rule(".comparison", gap=18),
    rule(".figure", gap=7),
    rule(".well", height=PICTURE),
]


def radial(across=0, down=0):
    """The ember with its focus moved from the centre, and its outer circle left where it is."""
    return Gradient.radial(*MIDDLE, RADIUS, EMBER, focus=(MIDDLE[0] + across, MIDDLE[1] + down))


def conic(start=0, end=360):
    return Gradient.conic(*MIDDLE, radians(start), radians(end), WHEEL)


def raster(width=120, height=90):
    """Nine marks in two rows, as pixels: each is mixed over what is there by how much of the pixel it covers."""
    pixels = bytearray()
    for y in range(height):
        for x in range(width):
            color = 0.09, 0.12, 0.18
            for index in range(9):
                away = hypot(x + 0.5 - 14 - 12 * index, y + 0.5 - 22 - 46 * (index % 2))
                cover = min(max(6.5 + index - away, 0), 1)
                mark = 0.30 + 0.07 * index, 0.86 - 0.05 * index, 0.92 - 0.03 * index
                color = [under + (over - under) * cover for under, over in zip(color, mark)]
            pixels += bytes(round(255 * channel) for channel in (*color, 1))
    return Image.from_rgba8(width, height, pixels)


def cell(label, code, caption, *content, **ground):
    return kit.figure(kit.well(*content, **ground), label=label, code=code, caption=caption)


@sketch(size=(1100, 900), capture_at=0.05, tags=("Materials/Color",))
class PaintShelf:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.sheet = kit.stage(
            kit.section("MOVE THE FOCUS, KEEP THE EDGE", kit.comparison(
                cell("RADIAL REFERENCE", "Gradient.radial(x, y, 92, ember)",
                     "The hot spot and the outer circle share a centre.", background=radial()),
                cell("FOCUS · LEFT", "…, focus=(x - 44, y - 26.4)",
                     "Move the focus while keeping the outer circle fixed.", background=radial(-FOCUS, -0.6 * FOCUS)),
                cell("FOCUS · RIGHT", "…, focus=(x + 57.2, y + 35.2)",
                     "Move the focus across the same fixed circle.", background=radial(1.3 * FOCUS, 0.8 * FOCUS)),
            ), note="Read the outer circle as well as the bright centre."),
            row(
                kit.section("AN ANGULAR WINDOW", kit.comparison(
                    cell("FULL TURN", "Gradient.conic(x, y, 0, tau, wheel)", "The colour ramp completes a full turn.",
                         background=conic()),
                    cell("CLAMPED WINDOW", "conic(x, y, radians(45), radians(315), wheel)",
                         "Angles outside 45°–315° clamp to the nearest stop.", background=conic(*WINDOW)),
                ), width=2 * CELL + 18),
                kit.section("THE SKETCH'S OWN PIXELS", cell(
                    "REPEATED RASTER", "Image.from_rgba8(120, 90, pixels).pattern()",
                    "Drawn once, and laid again and again.",
                    background=raster().pattern()), width=CELL),
                gap=18,
            ),
            text("An image holds its own copy of the pixels it was made from: showing new ones takes another image.",
                 classes="caption"),
            title="Paints a plain gradient cannot spell",
            subtitle="A focus, an angular window and a raster source",
            footer="The examples keep the colour stops fixed while changing the coordinate or source contract.",
            ruled=True,
        )

    def draw(self):
        self.tree.render(self.sheet)
        return self.tree
