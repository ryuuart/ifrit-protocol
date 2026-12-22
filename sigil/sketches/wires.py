"""Wires between boxes, and curves through points.

Each of the first panels is one wire between the same two boxes, over the
call that made it: the boxes are elements, and the wire asks the tree
where they stand. The last row is a curve through points at three
tensions, with marks set along the first.

EDIT THESE FIRST
  WIRES — what each wire is told, as it is written.
  POINTS — what the curves go through.
"""

from sigil import arrange, kit, route, shapes, sketch
from sigil.elements import Tree, box, canvas, grid, paint, text

PALETTE = kit.PALETTE

WIRES = [
    "corner_radius=10",
    "kind='curve'",
    "kind='straight'",
    "kind='arc'",

    "target_side='top', corner_radius=10",
    "source_side='bottom', target_side='bottom', corner_radius=10",
    "source_side='left', target_side='right', corner_radius=10",
    "kind='curve', source_side='top', target_side='right'",
]

POINTS = [(14, 118), (62, 34), (110, 100), (128, 104), (196, 30), (244, 86)]


def told(options: str) -> dict:
    """The options a wire is written with, as a call takes them."""
    return eval(f"dict({options})")


def arrowhead(graphics, place) -> None:
    with graphics.state():
        graphics.apply(place.transform)
        graphics.triangle(-9, -5, 0, 0, -9, 5)


def panel(caption: str, *shown, **declared):
    return box(box(*shown, position="relative", height=150, **declared),
               text(caption, size=10.5, ink=PALETTE.ash, family=kit.MONO),
               gap=12, padding=(8, 12, 14), min_width=0, fill=PALETTE.cell, border_radius=8)


def end(key: tuple[str, str], **place):
    """One of the two boxes a wire joins."""
    return box(key=key, position="absolute", width=62, height=28, fill=PALETTE.rule, border_radius=4, **place)


def pen(graphics, color: str) -> None:
    graphics.no_fill()
    graphics.stroke(color)
    graphics.stroke_weight(2)


def curved(**options):
    """A picture of the curve through the points, and of the points."""
    def draw(graphics):
        pen(graphics, PALETTE.cool)
        graphics.path(shapes.curve(POINTS, **options))
        graphics.no_stroke()
        graphics.fill(PALETTE.ink)
        for x, y in POINTS:
            graphics.circle(x, y, 7)

    return draw


def marked(graphics):
    curved()(graphics)
    graphics.fill(PALETTE.warm)
    for place in arrange.along(shapes.curve(POINTS), 16):
        with graphics.state():
            graphics.apply(place.transform)
            graphics.rect(-1, -15, 2, 9)


@sketch(size=(1200, 696))
class Wires:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=20, gap=12, fill=PALETTE.ground, ink=PALETTE.ink,
                         family=kit.SANS)

    def wired(self, options: str):
        """A panel of two boxes, painted with the wire between them."""
        def draw(graphics, placed):
            source, target = (self.tree.find((options, name)) for name in ("source", "target"))
            line = route.wire(source, target, gap=4, **told(options))
            graphics.translate(-placed.bounds[0], -placed.bounds[1])
            pen(graphics, PALETTE.warm)
            graphics.path(line)
            graphics.no_stroke()
            graphics.fill(PALETTE.warm)
            arrowhead(graphics, arrange.on_path(line, "100%"))

        return panel(options, end((options, "source"), left=30, top=26), end((options, "target"), right=30, bottom=26),
                     paint=[paint.box, draw])

    def draw(self):
        self.tree.render([
            text("Wires between boxes, and curves through points", size=18, weight=600),
            grid([self.wired(options) for options in WIRES],
                 grid_template_columns="repeat(4, 1fr)", gap=10),
            grid(panel("curve(POINTS), and along(curve, 16)", canvas(marked, height=150)),
                 panel("curve(POINTS, tension=0.6)", canvas(curved(tension=0.6), height=150)),
                 panel("curve(POINTS, tension=-0.8)", canvas(curved(tension=-0.8), height=150)),
                 panel("curve(POINTS, closed=True)", canvas(curved(closed=True), height=150)),
                 grid_template_columns="repeat(4, 1fr)", gap=10),
        ])
        return self.tree
