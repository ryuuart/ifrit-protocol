"""Every stock shape, each over the call that made it.

The first row is CSS's basic shapes and the second its corner shapes.
Then come polygons and stars, the parts of a ring, blobs and arrows, and
the shapes that are lines. The last row is one shape in the three places
that take one: an element, held to its proportions there, and the clip
of a layer. Nothing moves.

EDIT THESE FIRST
  FILLED, STROKED — the calls, shown as they are written.
"""

from sigil import Path, kit, sketch
from sigil.elements import Tree, box, canvas, grid, text
from sigil.shapes import (
    arrow, blob, circle, contain, ellipse, inset, polygon, rect, regular_polygon, sector, spiral, star, ticks, xywh,
)

PALETTE = kit.PALETTE

FILLED = [
    lambda: circle(),
    lambda: ellipse(radius_x=1.5),
    lambda: rect(top=0, right=90, bottom=60, left=0),
    lambda: xywh(0, 0, 90, 60, corner_radius=(30, 0)),
    lambda: polygon([(0, 0), (90, 20), (50, 70)], corner_radius=6),
    lambda: Path.from_svg("M 0 0 L 90 30 L 0 60 Q 30 30 0 0 Z"),

    lambda: inset(90, 60, corner_radius=20, corner_shape="squircle"),
    lambda: inset(90, 60, corner_radius=20, corner_shape="bevel"),
    lambda: inset(90, 60, corner_radius=20, corner_shape="notch"),
    lambda: inset(90, 60, corner_radius=20, corner_shape="scoop"),
    lambda: inset(90, 60, corner_radius=30, corner_shape=(0, 1.5)),
    lambda: inset(90, 60, corner_radius=(20, 8), corner_shape=(0, 1)),

    lambda: regular_polygon(6),
    lambda: regular_polygon(4, corner_radius=0.4, corner_shape="scoop"),
    lambda: star(5),
    lambda: star(5, corner_radius=0.08),
    lambda: star(8, inner_radius=0.48, waist=0.12),
    lambda: star(12, inner_radius=0.8),

    lambda: sector(end=4.5),
    lambda: sector(inner_radius=0.6),
    lambda: sector(start=2.4, end=7, inner_radius=0.7),
    lambda: blob(seed=7),
    lambda: blob(seed=4, lobes=5, amplitude=0.4),
    lambda: arrow(0, 0, 90, 0, width=12),
]

STROKED = [
    lambda: sector(start=2.4, end=7, inner_radius=1),
    lambda: spiral(4),
    lambda: spiral(4, growth=1.8),
    lambda: ticks(12),
    lambda: ticks(60, inner_radius=0.94),
    lambda: ticks(11, inner_radius=0.8, start=-2.6, end=-0.5),
]


def drawn(call, stroked: bool):
    """A picture of one shape, as large as fits its room in the shape's own proportions."""
    def draw(graphics):
        if stroked:
            graphics.no_fill()
            graphics.stroke(PALETTE.cool)
            graphics.stroke_width(2)
        else:
            graphics.no_stroke()
            graphics.fill(PALETTE.figure)
        graphics.path(contain(call())(graphics.width, graphics.height))

    return canvas(draw, width=108, height=78)


def clipped(graphics):
    with graphics.layer(clip=star(radius=39, x=54, y=43)):
        graphics.stroke(PALETTE.warm)
        graphics.stroke_width(3)
        for y in range(0, 80, 7):
            graphics.line(0, y, 108, y)


USED = [
    ("box(border_shape=star())", box(width=108, height=78, background=PALETTE.warm, border_shape=star())),
    ("box(border_shape=\ncontain(star()))",
     box(width=108, height=78, background=PALETTE.warm, border_shape=contain(star()))),
    ("layer(clip=star(radius=39, x=54, y=43))", canvas(clipped, width=108, height=78)),
]


def cell(label: str, shown):
    return box(shown, text(label, font_size=10.5, color=PALETTE.ash, text_align="center", font_family=kit.MONO),
               gap=12, padding=(14, 8, 10), min_width=0, align_items="center", background=PALETTE.cell, border_radius=8)


@sketch(size=(1200, 1072))
class StockShapes:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=20, gap=12, background=PALETTE.background,
                         color=PALETTE.foreground, font_family=kit.SANS)

    def draw(self):
        self.tree.render([
            text("Stock shapes", font_size=18, font_weight=600),
            grid([cell(kit.source(call), drawn(call, stroked=False)) for call in FILLED],
                 [cell(kit.source(call), drawn(call, stroked=True)) for call in STROKED],
                 [cell(label, shown) for label, shown in USED],
                 grid_template_columns="repeat(6, 1fr)", grid_auto_rows="1fr", gap=10, flex_grow=1),
        ])
        return self.tree
