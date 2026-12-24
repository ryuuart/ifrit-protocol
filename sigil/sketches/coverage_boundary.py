"""One halo and one recessed shadow, worn by the box of a picture and by what is drawn in it.

A star with a hole through it has two outlines: the box it stands in, and
its silhouette, which is traced from the finished drawing: every place
that is at least half opaque. halo() lays the same light and the same
shade along whichever it is given. A star too faint to be half opaque
anywhere has no silhouette, and wears its box. Three discs drawn together
have one silhouette too, though no path describes it. Nothing moves.

EDIT THESE FIRST
  WASH — how opaque the faint star is. From one half on it has a silhouette, and wears that.
  GLOW — how far the light outside an outline is blurred, in units.
  RECESS — how far the shade inside it is.
"""

from sigil import Graphics, Transform, io, kit, render_cpu, shapes, sketch
from sigil.color import with_alpha
from sigil.compositor import layer, solid, stack
from sigil.elements import Tree, box, image, row, rule, text
from sigil.filters import blur, morphology
from sigil.masks import mask

WASH = 0.3
GLOW, RECESS = 11, 5
FIGURE, LIGHT, SHADE = "#dbc99e", "#5cb8fff2", "#0000008c"

WIDTH, HEIGHT = SIZE = 328, 232  # a cell
SIDE = 176  # the box of every picture, in the middle of its cell
LEFT, TOP = (WIDTH - SIDE) / 2, (HEIGHT - SIDE) / 2
DISCS = [(37, 53, 31), (79, 39, 35), (68, 98, 38)]  # the middle and the radius of each, in a box of 132

# The title is in the interface face's cut for 20 units, which is wider than the one for the title's own size.
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="'SF Pro Text', system-ui"),
    rule(".header", gap=9),
    rule(".header.ruled", margin_bottom=12),
    rule(".footer.ruled", padding_top=11),
    rule(".content", gap=27),
    rule(".title", letter_spacing=-0.4, font_variation_settings="'opsz' 20"),
    rule(".section", gap=12),
    rule(".comparison", gap=18),
    rule(".label", margin_bottom=-2),
]


def draw_box():
    """The box itself, opaque from edge to edge."""
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.rect(LEFT, TOP, SIDE, SIDE)
    return graphics


def draw_star(opacity=1.0):
    """A six-pointed star with a hole punched clean through it, on nothing at all."""
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.fill(with_alpha(FIGURE, opacity))
    graphics.path(shapes.star(6, inner_radius=0.46, waist=0.05, radius=SIDE / 2, x=WIDTH / 2, y=HEIGHT / 2))
    with graphics.layer(blend_mode="destination-out"):
        graphics.fill("black")
        graphics.circle(WIDTH / 2, HEIGHT / 2, 0.15 * SIDE)
    return graphics


def draw_discs():
    """Three children that overlap, each a box with round corners."""
    scale = SIDE / 132
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.draw(Tree(WIDTH, HEIGHT).picture([
        box(position="absolute", left=LEFT + scale * (x - radius), top=TOP + scale * (y - radius),
            width=2 * scale * radius, height=2 * scale * radius, border_radius=scale * radius, background=FIGURE)
        for x, y, radius in DISCS]))
    return graphics


def coverage(drawing):
    """The silhouette of a drawing, opaque wherever the drawing is at least half so, or its box where it nowhere is."""
    pixels = io.to_array(render_cpu(drawing.finish(), *SIZE, pixel_ratio=4))
    covered = pixels[..., 3] >= 128
    return io.image(covered, colors=("transparent", "white")) if covered.any() else draw_box()


def halo(drawing, outline):
    """The drawing over a light round the outline, and under a shade within it that is cast downward.

    A box is given both by ``box_shadow``. Here they are made of the
    outline's own opacity, so that any drawing can be the outline: spread
    or thinned, blurred, and filled with a colour.
    """
    light = mask(solid(LIGHT), blur(morphology(outline, "dilate", radius=1), GLOW / 2), size=SIZE)
    # Thinned by more than the blur's deviation, so that the shade is full along the edge and not half.
    unshaded = blur(morphology(outline, "erode", radius=3.5), RECESS / 2)
    shade = mask(solid(SHADE), stack(layer(unshaded, transform=Transform.translate(0, 2))), invert=True, size=SIZE)
    return stack(light, drawing, mask(shade, outline))


def cells(*cases):
    return kit.comparison(
        kit.figure(kit.well(image(call(), width=WIDTH, height=HEIGHT)), label=label, code=kit.source(call),
                   caption=caption)
        for label, call, caption in cases)


@sketch(size=(1100, 940))
class CoverageBoundary:
    def setup(self):
        square, star, faint_star, discs = draw_box(), draw_star(), draw_star(WASH), draw_discs()

        return kit.stage(
            kit.section("ONE IMAGE · TWO OUTLINES", cells(
                ("SOURCE", lambda: star, "An opaque star with a transparent hole."),
                ("THE BOX", lambda: halo(star, square),
                 "Automatic outline: the image rectangle receives the material effects."),
                ("THE DRAWN SILHOUETTE", lambda: halo(star, coverage(star)),
                 "Coverage outline: the visible star and its hole receive the same material effects."),
            )),
            row(
                kit.section("WHEN THE OUTLINE IS NOT GIVEN", cells(
                    ("BELOW THE THRESHOLD", lambda: halo(faint_star, coverage(faint_star)),
                     f"At {WASH:.0%} alpha no pixel reaches the tracing threshold; the box is the fallback."),
                    ("CHILDREN AS ONE OUTLINE", lambda: halo(discs, coverage(discs)),
                     "Three children make one silhouette after drawing. No explicit path describes it."),
                ), width=2 * WIDTH + 18),
                kit.section(
                    "WHAT IS TRACED",
                    text("Coverage reads the completed content, including children. The drawing’s own halo and shadow "
                         "are excluded, so a decoration cannot grow the outline it decorates.", classes="caption"),
                    text("The halo and recessed shadow are identical throughout. Only the decoration outline changes.",
                         classes="caption"),
                    width=WIDTH, gap=18,
                ),
                gap=18, align_items="flex-start",
            ),
            title="Which edge receives the material effects?",
            subtitle="A rectangle, an alpha silhouette, and the limits of tracing",
            footer="Coverage is a raster-derived outline. An empty trace falls back to the drawing’s own box.",
            ruled=True, stylesheet=STYLESHEET,
        )
