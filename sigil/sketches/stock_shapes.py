"""Every stock shape, each over the call that made it.

The first row is CSS's basic shapes and the second its corner shapes.
Then come polygons and stars, the parts of a ring, blobs and arrows, and
the shapes that are lines. The last row is one shape in the three places
that take one: an element, held to its proportions there, and the clip
of a layer. Nothing moves.

EDIT THESE FIRST
  FILLED, STROKED — the calls, shown as they are written.
"""

from sigil import kit, shapes, sketch
from sigil.elements import Tree, box, canvas, grid, text

PALETTE = kit.PALETTE

FILLED = [
    "circle()",
    "ellipse(radius_x=1.5)",
    "rect(top=0, right=90, bottom=60, left=0)",
    "xywh(0, 0, 90, 60, corner_radius=(30, 0))",
    "polygon([(0, 0), (90, 20), (50, 70)], corner_radius=6)",
    "path('M 0 0 L 90 30 L 0 60 Q 30 30 0 0 Z')",

    "inset(90, 60, corner_radius=20, corner_shape='squircle')",
    "inset(90, 60, corner_radius=20, corner_shape='bevel')",
    "inset(90, 60, corner_radius=20, corner_shape='notch')",
    "inset(90, 60, corner_radius=20, corner_shape='scoop')",
    "inset(90, 60, corner_radius=30, corner_shape=(0, 1.5))",
    "inset(90, 60, corner_radius=(20, 8), corner_shape=(0, 1))",

    "regular_polygon(6)",
    "regular_polygon(4, corner_radius=0.4, corner_shape='scoop')",
    "star(5)",
    "star(5, corner_radius=0.08)",
    "star(8, inner=0.48, waist=0.12)",
    "star(12, inner=0.8)",

    "sector(stop=4.5)",
    "sector(inner=0.6)",
    "sector(start=2.4, stop=7, inner=0.7)",
    "blob(seed=7)",
    "blob(seed=4, lobes=5, amplitude=0.4)",
    "arrow(0, 0, 90, 0, width=12)",
]

STROKED = [
    "sector(start=2.4, stop=7, inner=1)",
    "spiral(4)",
    "spiral(4, growth=1.8)",
    "ticks(12)",
    "ticks(60, inner=0.94)",
    "ticks(11, inner=0.8, start=-2.6, stop=-0.5)",
]


def made(call: str):
    """The path a call answers, read as if every shape had been imported by name."""
    return eval(call, dict(vars(shapes)))


def drawn(call: str, stroked: bool):
    """A picture of one shape, as large as fits its room in the shape's own proportions."""
    def draw(graphics):
        if stroked:
            graphics.no_fill()
            graphics.stroke(PALETTE.cool)
            graphics.stroke_weight(2)
        else:
            graphics.no_stroke()
            graphics.fill(PALETTE.figure)
        graphics.path(shapes.contain(made(call))(graphics.width, graphics.height))

    return canvas(draw, width=108, height=78)


def clipped(graphics):
    with graphics.layer(clip=shapes.star(radius=39, x=54, y=43)):
        graphics.stroke(PALETTE.warm)
        graphics.stroke_weight(3)
        for y in range(0, 80, 7):
            graphics.line(0, y, 108, y)


USED = [
    ("box(shape=star())", box(width=108, height=78, fill=PALETTE.warm, shape=shapes.star())),
    ("box(shape=contain(star()))", box(width=108, height=78, fill=PALETTE.warm, shape=shapes.contain(shapes.star()))),
    ("layer(clip=star(radius=39, x=54, y=43))", canvas(clipped, width=108, height=78)),
]


def cell(label: str, shown):
    return box(shown, text(label, size=10.5, ink=PALETTE.ash, align="center", family=kit.MONO),
               gap=12, padding=(14, 8, 10), min_width=0, align_items="center", fill=PALETTE.cell, border_radius=8)


@sketch(size=(1200, 1072))
class StockShapes:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=20, gap=12, fill=PALETTE.ground, ink=PALETTE.ink,
                         family=kit.SANS)

    def draw(self):
        self.tree.render([
            text("Stock shapes", size=18, weight=600),
            grid([cell(call, drawn(call, stroked=False)) for call in FILLED],
                 [cell(call, drawn(call, stroked=True)) for call in STROKED],
                 [cell(label, shown) for label, shown in USED],
                 grid_template_columns="repeat(6, 1fr)", grid_auto_rows="1fr", gap=10, flex_grow=1),
        ])
        return self.tree
