"""One halo and one recessed shadow, worn by the box of a picture and by what is drawn in it.

A star with a hole through it has two outlines: the box it stands in, and
its silhouette, which is how opaque it is at each place. halo() lays the
same light and the same shade along whichever it is given. Three discs
drawn together have one silhouette too, though no path describes it.
Nothing moves.

EDIT THESE FIRST
  halo() — the light round an outline and the shade within it.
  WASH — how opaque the faint star is.
"""

from sigil import Graphics, Transform, kit, shapes, sketch
from sigil.color import with_alpha
from sigil.compositor import layer, solid, stack
from sigil.elements import Tree, box, image, row, rule, text
from sigil.filters import blur, morphology
from sigil.masks import mask

WIDTH, HEIGHT = 328, 232
SIDE = 176  # the box of every picture, in the middle of its cell
LEFT, TOP = (WIDTH - SIDE) / 2, (HEIGHT - SIDE) / 2

FIGURE, LIGHT, SHADE = "#dbc99e", "#5cb8fff2", "#0000008c"
WASH = 0.3


def draw_square() -> Graphics:
    """The box itself, opaque from edge to edge."""
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.rect(LEFT, TOP, SIDE, SIDE)
    return graphics


def draw_star(opacity=1.0) -> Graphics:
    """A six-pointed star with a hole punched clean through it, on nothing at all."""
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.fill(with_alpha(FIGURE, opacity))
    graphics.path(shapes.star(6, inner=0.46, waist=0.045, radius=SIDE / 2, x=WIDTH / 2, y=HEIGHT / 2))
    with graphics.layer(blend_mode="destination-out"):
        graphics.fill("black")
        graphics.circle(WIDTH / 2, HEIGHT / 2, 0.3 * SIDE)
    return graphics


def draw_discs() -> Tree:
    """Three children that overlap, each a box with round corners."""
    tree = Tree(WIDTH, HEIGHT)
    tree.render([
        box(position="absolute", left=LEFT + x - radius, top=TOP + y - radius, width=2 * radius, height=2 * radius,
            border_radius=radius, background=FIGURE)
        for x, y, radius in ((49, 71, 41), (105, 52, 47), (91, 131, 51))])
    return tree


def halo(drawing, outline=None):
    """The drawing over a light round the outline, and under a shade within it that is cast downward.

    The outline is the drawing's own silhouette, unless another drawing is given for it.
    """
    outline = outline or drawing
    size = (WIDTH, HEIGHT)
    lit = blur(morphology(outline, "dilate", radius=1), 5.5)
    unshaded = layer(blur(morphology(outline, "erode", radius=3.5), 2.5), transform=Transform.translate(0, 2))
    shade = mask(solid(SHADE), stack(unshaded), invert=True, size=size)
    return stack(mask(solid(LIGHT), lit, size=size), drawing, mask(shade, outline))


star, faint_star, discs, square = draw_star(), draw_star(WASH), draw_discs(), draw_square()

ONE_IMAGE = [
    ("SOURCE", lambda: star, "An opaque star with a transparent hole."),
    ("THE BOX", lambda: halo(star, outline=square), "The image rectangle receives the material effects."),
    ("THE DRAWN SILHOUETTE", lambda: halo(star),
     "The outline of what is drawn: the visible star and its hole receive the same material effects."),
]
FAINT_AND_SHARED = [
    ("A FAINT CUT-OUT", lambda: halo(faint_star, outline=square),
     f"At {WASH:.0%} alpha its own silhouette would cast a halo as faint as itself; it is given the box."),
    ("CHILDREN AS ONE OUTLINE", lambda: halo(discs),
     "Three children make one silhouette after drawing. No explicit path describes it."),
]
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".section", gap=12),
    rule(".comparison", gap=18),
    rule(".label", margin_bottom=-2),
]


def cells(cases):
    return kit.comparison(
        kit.figure(kit.well(image(call(), width=WIDTH, height=HEIGHT)), label=label, code=kit.source(call),
                   caption=caption)
        for label, call, caption in cases)


@sketch(size=(1100, 940))
class CoverageBoundary:
    def setup(self):
        return kit.stage(
            kit.section("ONE IMAGE · TWO OUTLINES", cells(ONE_IMAGE)),
            row(
                kit.section("A FAINT SILHOUETTE · A SHARED ONE", cells(FAINT_AND_SHARED), width=2 * WIDTH + 18),
                kit.section(
                    "WHAT IS READ",
                    text("The outline is the alpha of the finished drawing, children included. The halo and the "
                         "shadow are made from it and are no part of it, so a decoration cannot grow the outline "
                         "it decorates.", classes="caption"),
                    text("The halo and recessed shadow are identical throughout. Only the outline changes.",
                         classes="caption"),
                    width=WIDTH,
                ),
                gap=18, align_items="flex-start",
            ),
            title="Which edge receives the material effects?",
            subtitle="A rectangle, an alpha silhouette, and the limits of reading one",
            footer="An outline is read from how opaque a drawing is at each place, and is as soft as its edges are.",
            ruled=True, stylesheet=STYLESHEET,
        )
