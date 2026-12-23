"""The silhouette shelf: every shape, and every way of cutting its corners, drawn at two sizes from one value.

Both copies stand on one baseline. The small one is not the large one
scaled: it is the same construction in a smaller box, so a corner cut by a
fixed number of units takes more of it. The words under a cell are the
call that made it. An open arc has no inside, so it is stroked and not
filled. One traced heart stands twice in a box wider than itself,
stretched to its edges and held to its own proportions. Nothing moves.

EDIT THESE FIRST
  LARGE, SMALL — the two boxes every shape is drawn in.
  SHELF — the calls, shown as they are written.
"""

from functools import partial
from math import dist, inf, radians, tan

from sigil import Path, kit, sketch
from sigil.elements import Tree, box, row, rule, text
from sigil.shapes import arrow, blob, circle, contain, inset, polygon, regular_polygon, sector, star

LARGE, SMALL = 96, 44
CELL, BED = 168, 118
BODY, LINE = (0.90, 0.55, 0.37), (0.56, 0.76, 0.88)

HEART = Path.from_svg("M50 88 C 18 62 4 44 4 28 C 4 12 16 4 28 4 C 38 4 46 10 50 18 "
                      "C 54 10 62 4 72 4 C 84 4 96 12 96 28 C 96 44 82 62 50 88 Z")

SHEET = [
    kit.PLAIN_SHEET,
    rule(":root", family="system-ui"),
    rule(".stage", padding="22px 30px 24px"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=16),
    rule(".well", width=CELL, height=BED, position="relative"),
    rule(".label", margin_top=10),
    rule(".caption", margin_top=3),
]


def inscribed(shape):
    """A shape as a function of its box: one drawn round the origin has its circle touch the sides."""
    if not isinstance(shape, Path):
        return shape
    return contain(shape, view_box=(-1, -1, 2, 2) if shape.bounds()[0] < 0 else None)


def parallelogram(degrees):
    """A box whose top edge is shifted along by a lean, the whole of it still inside the box."""
    def shape(width, height):
        lean = height * tan(radians(degrees))
        return polygon([(lean, 0), (width, 0), (width - lean, height), (0, height)])
    return shape


def notched(across, down, *, bottom=True):
    """A box with a bite out of each corner, or of the top two, that leaves some of every side standing."""
    def shape(width, height):
        bite = min(across, 0.45 * width), min(down, 0.45 * height)
        return inset(width, height, corner_radius=(bite, bite, *(bite if bottom else 0,) * 2), corner_shape="notch")
    return shape


def rounded(inner, reach):
    """A shape of straight sides, each corner bent from ``reach`` before it to ``reach`` after, or half a side."""
    def shape(width, height):
        corners = inscribed(inner)(width, height).points()
        made = Path()
        for index, corner in enumerate(corners):
            enters, leaves = (
                [here + (there - here) * min(0.5, reach / dist(corner, beside)) for here, there in zip(corner, beside)]
                for beside in (corners[index - 1], corners[(index + 1) % len(corners)]))
            (made.line_to if index else made.move_to)(*enters)
            made.quad_to(*corner, *leaves)
        made.close()
        return made
    return shape


SHELF = [
    [(lambda: contain(HEART), "an SVG path-d, parsed once; the bounds map onto the box"),
     (lambda: regular_polygon(6, start="-75deg"),
      "regular N-gon inscribed in the box, first vertex up unless rotated"),
     (lambda: star(5, inner=0.42), "N points, inner radius as a ratio"),
     (lambda: star(9, inner=0.62, waist=0.14), "a positive waist engraves the arms; a negative one bulges them"),
     (lambda: circle(), "the inscribed ellipse — exact conics, not a sampled polyline"),
     (lambda: partial(inset, distance=10, corner_radius=inf), "pulled inside the box by a stated number of px")],

    [(lambda: sector(inner=0.55), "even-odd, so it fills as a ring"),
     (lambda: partial(inset, corner_radius=inf, corner_shape=2), "|x|^e + |y|^e = 1 · 4 is the app-icon softness"),
     (lambda: partial(inset, corner_radius=inf, corner_shape=3.58), "large exponents approach the rectangle"),
     (lambda: blob(7, amplitude=0.22, lobes=9), "seeded lobes on a Catmull-Rom loop — chaos you can cache"),
     (lambda: sector(start="200deg", stop="450deg", inner=1),
      "OPEN: it begins at its own start, so an arc-length reveal needs no wrap arithmetic"),
     (lambda: sector(start="200deg", stop="450deg", inner=0.45), "the closed, fillable wedge — the coxcomb's mark")],

    [(lambda: parallelogram(18), "the top edge shifts by h·tan(skew), staying inside the box"),
     (lambda: arrow(head_width=1, width=0.34, head_length=0.42),
      "along +x: a shaft of the height, a head of the width"),
     (lambda: HEART, "corner to corner: the bounds stretch to fill both edges", True),
     (lambda: contain(HEART), "fitted: the spare width stays outside the silhouette", True),
     (lambda: rounded(star(5, inner=0.42), 8),
      "a shape OVER a shape: the radius is px, so the small copy is rounder in proportion"),
     (lambda: rounded(regular_polygon(3), 12),
      "what a box-corner radius cannot do for a figure with no box corners")],

    [(lambda: partial(inset, corner_radius=14, corner_shape="bevel"),
      "the cut is px too — at 44 px it takes most of the box"),
     (lambda: partial(inset, corner_radius=(14, 0), corner_shape="bevel"),
      "a corner mask: only the diagonal pair is cut, which reads as a tab"),
     (lambda: notched(26, 10), "a notch per corner, width and depth in px"),
     (lambda: notched(26, 10, bottom=False), "the mask picks the top pair; the bottom stays square"),
     (lambda: rounded(notched(26, 10), 5), "operators compose: the notch stays, its new corners soften")],
]


def cell(call, note, wide=False):
    """A shape at both sizes on one baseline, or in one wide box, over the call that made it and what it is."""
    shape, words = call(), kit.source(call)
    if wide:
        words += " · wide box"
        shown = [box(box(fill=BODY, shape=shape, width="100%", height="100%"), stroke=LINE, stroke_width=1,
                     position="absolute", left=8, bottom=8, width=CELL - 16, height=60)]
    else:
        shape = inscribed(shape)
        shown = [box(position="absolute", left=left, bottom=8, width=side, height=side, shape=shape,
                     fill=BODY if shape(side, side).is_closed() else None, stroke=LINE, stroke_width=1.4)
                 for side, left in ((LARGE, 8), (SMALL, LARGE + 22))]
    return box(kit.well(*shown), text(words, classes="label"), text(note, classes="caption"), width=CELL, min_width=0)


@sketch(size=(1120, 980))
class ShapeTour:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)
        self.shelf = [row([cell(*each) for each in cells], gap=12, align_items="flex-start") for cells in SHELF]

    def draw(self):
        self.tree.render(kit.stage(
            *self.shelf,
            title="The silhouette shelf",
            subtitle="Every generator and operator, each drawn at 96 px and 44 px from the same parameters.",
            footer="Closed silhouettes are filled; the open arc is stroked. "
                   "Pixel-based corners change proportion at the smaller size.",
            ruled=True,
        ))
        return self.tree
