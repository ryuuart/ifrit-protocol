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

from sigil import Gradient, Graphics, Image, kit, sketch
from sigil.compositor import shader
from sigil.elements import Tree, image, row, rule, text

FOCUS = 44
WINDOW = 45, 315

CELL, PICTURE, RADIUS = 328, 210, 92
MIDDLE = CELL / 2, PICTURE / 2

# One ramp for every radial, so what differs between them is the falloff and never the colours.
EMBER = [(0, (1.00, 0.96, 0.82)), (0.35, (0.98, 0.62, 0.24)), (1, (0.12, 0.10, 0.16))]
# The wheel ends on the colour it began with, so the only seam in it is the one at the start angle.
WHEEL = [(0, (0.94, 0.34, 0.32)), (0.25, (0.94, 0.82, 0.32)), (0.5, (0.36, 0.86, 0.56)), (0.75, (0.40, 0.60, 0.96)),
         (1, (0.94, 0.34, 0.32))]

# The interface face in the wide cut that small sizes are read in.
SHEET = [
    kit.PLAIN_SHEET,
    rule(":root", family="system-ui", variations="'opsz' 17"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4, variations="'opsz' 20"),
    rule(".content", gap=26),
    rule(".comparison", gap=18),
    rule(".figure", gap=7),
    rule(".well", height=PICTURE),
]

# How far a point is along the ray from the focus, through it, to the circle; the colour there is the one
# the plain radial, input0, has at that share of its radius.
REFOCUS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let ray = uv * params.size - params.focus;
    let inward = params.focus - params.middle;
    let across = dot(ray, inward);
    let room = params.radius * params.radius - dot(inward, inward);
    let share = dot(ray, ray) / max(sqrt(across * across + dot(ray, ray) * room) - across, 1e-6);
    return sample(input0, (params.middle + vec2(min(share, 1.0) * params.radius, 0.0)) / params.size);
}
"""


def radial():
    return Gradient.radial(*MIDDLE, RADIUS, EMBER)


def focal(across, down):
    """The same radial with its focus moved from the centre, and its outer circle left where it was."""
    plain = Graphics(CELL, PICTURE)
    plain.fill(radial())
    plain.rect(0, 0, CELL, PICTURE)
    return image(shader(REFOCUS, plain, size=(CELL, PICTURE), middle=MIDDLE, radius=RADIUS,
                        focus=(MIDDLE[0] + across, MIDDLE[1] + down)), width=CELL, height=PICTURE)


def sweep(start=0, end=360):
    return Gradient.sweep(*MIDDLE, radians(start), radians(end), WHEEL)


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
        self.tree = Tree(*self.context.size, sheet=SHEET)
        self.sheet = kit.stage(
            kit.section("MOVE THE FOCUS, KEEP THE EDGE", kit.comparison(
                cell("RADIAL REFERENCE", "Paint::radial(centre, 92, ember)",
                     "The hot spot and the outer circle share a centre.", fill=radial()),
                cell("CONICAL · LEFT", "conical(focus, 0, centre, 92, ember)",
                     "Move the focus while keeping the outer circle fixed.", focal(-FOCUS, -0.6 * FOCUS)),
                cell("CONICAL · RIGHT", "…with the focus moved across",
                     "Move the focus across the same fixed circle.", focal(1.3 * FOCUS, 0.8 * FOCUS)),
            ), note="Read the outer circle as well as the bright centre."),
            row(
                kit.section("AN ANGULAR WINDOW", kit.comparison(
                    cell("FULL TURN", "Paint::sweep(centre, wheel)", "The colour ramp completes a full turn.",
                         fill=sweep()),
                    cell("CLAMPED WINDOW", "sweep(centre, wheel, 45, 315)",
                         "Angles outside 45°–315° clamp to the nearest stop.", fill=sweep(*WINDOW)),
                ), width=2 * CELL + 18),
                kit.section("PUBLISHED PIXELS", cell(
                    "RASTER BUFFER", "Paint::buffer(pixels)", "Caller-owned pixels, published by commit().",
                    fill=raster().pattern()), width=CELL),
                gap=18,
            ),
            text("The buffer's revision changes when the caller publishes new pixels; an identical description "
                 "between commits repaints nothing.", classes="caption"),
            title="Paints a plain gradient cannot spell",
            subtitle="A focus, an angular window and a raster source",
            footer="The examples keep the colour stops fixed while changing the coordinate or source contract.",
            ruled=True,
        )

    def draw(self):
        self.tree.render(self.sheet)
        return self.tree
