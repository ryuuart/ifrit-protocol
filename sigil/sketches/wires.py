"""Wires between boxes and through stops, and curves through points.

Each of the first panels is one wire between the same two boxes, over the
call that made it: the boxes are elements, and the wire asks the tree
where they stand. The next row is one wire through a run of stops, and
the last a curve through points at three tensions, with marks set along
the first.

EDIT THESE FIRST
  WIRES — what each wire is told, as it is written.
  THROUGH, STOPS — what the wires through stops are told, and where those stand.
  POINTS — what the curves go through.
"""

from sigil import arrange, kit, route, shapes, sketch
from sigil.elements import Tree, box, canvas, grid, paint, text

PALETTE = kit.PALETTE

WIRES = [
    dict(corner_radius=10),
    dict(kind="curve"),
    dict(kind="straight"),
    dict(kind="arc"),

    dict(target_side="top", corner_radius=10),
    dict(source_side="bottom", target_side="bottom", corner_radius=10),
    dict(source_side="left", target_side="right", corner_radius=10),
    dict(kind="curve", source_side="top", target_side="right"),
]

STOPS = [(22, 112), (84, 60), (150, 60), (196, 118), (244, 34)]
# Four stops on two rings about one point, so a run that keeps to a ring is a part of it.
MIDDLE = 133, 128
RINGED = [(23, 128), (133, 18), (133, 63), (198, 128)]
THROUGH = [
    (STOPS, dict()),
    (STOPS, dict(corner_radius=14)),
    (STOPS, dict(kind="octilinear", corner_radius=14)),
    (RINGED, dict(around=MIDDLE)),
]

POINTS = [(14, 118), (62, 34), (110, 100), (128, 104), (196, 30), (244, 86)]


def said(call: str, first: str, options: dict) -> str:
    """A call as it is written: the first of what it is given, and its options."""
    told = [f'{name}="{value}"' if isinstance(value, str) else f"{name}={value}" for name, value in options.items()]
    return f"{call}({', '.join([first, *told])})"


def arrowhead(graphics, place) -> None:
    with graphics.state():
        graphics.apply(place.transform)
        graphics.triangle(-9, -5, 0, 0, -9, 5)


def panel(caption: str, *shown, **declared):
    return box(box(*shown, position="relative", height=150, **declared),
               text(caption, font_size=10.5, color=PALETTE.ash, font_family=kit.MONO),
               gap=12, padding=(8, 12, 14), min_width=0, background=PALETTE.cell, border_radius=8)


def end(key: tuple[int, str], **place):
    """One of the two boxes a wire joins."""
    return box(key=key, position="absolute", width=62, height=28, background=PALETTE.rule, border_radius=4, **place)


def pen(graphics, color: str) -> None:
    graphics.no_fill()
    graphics.stroke(color)
    graphics.stroke_width(2)


def threaded(stops, options):
    """A picture of the wire through a run of stops, and of the stops."""
    def draw(graphics):
        pen(graphics, PALETTE.warm)
        graphics.path(route.through(stops, **options))
        graphics.stroke(PALETTE.cell)
        graphics.fill(PALETTE.foreground)
        for x, y in stops:
            graphics.circle(x, y, 5)

    return draw


def curved(**options):
    """A picture of the curve through the points, and of the points."""
    def draw(graphics):
        pen(graphics, PALETTE.cool)
        graphics.path(shapes.curve(POINTS, **options))
        graphics.no_stroke()
        graphics.fill(PALETTE.foreground)
        for x, y in POINTS:
            graphics.circle(x, y, 3.5)

    return draw


def marked(graphics):
    curved()(graphics)
    graphics.fill(PALETTE.warm)
    for place in arrange.along(shapes.curve(POINTS), 16):
        with graphics.state():
            graphics.apply(place.transform)
            graphics.rect(-1, -15, 2, 9)


@sketch(size=(1200, 922))
class Wires:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=20, gap=12, background=PALETTE.background,
                         color=PALETTE.foreground, font_family=kit.SANS)

    def wired(self, index: int, options: dict):
        """A panel of two boxes, painted with the wire between them."""
        def draw(graphics, placed):
            source, target = (self.tree.find((index, name)) for name in ("source", "target"))
            line = route.wire(*((*end.origin, *end.place[2:4]) for end in (source, target)), gap=4, **options)
            graphics.translate(-placed.origin[0], -placed.origin[1])
            pen(graphics, PALETTE.warm)
            graphics.path(line)
            graphics.no_stroke()
            graphics.fill(PALETTE.warm)
            arrowhead(graphics, arrange.on_path(line, "100%"))

        return panel(said("wire", "source, target", options), end((index, "source"), left=30, top=26),
                     end((index, "target"), right=30, bottom=26), paint=[paint.box, draw])

    def draw(self):
        self.tree.render([
            text("Wires between boxes and through stops, and curves through points", font_size=18, font_weight=600),
            grid([self.wired(index, options) for index, options in enumerate(WIRES)],
                 grid_template_columns="repeat(4, 1fr)", gap=10),
            grid([panel(said("through", "stops", options), canvas(threaded(stops, options), height=150))
                  for stops, options in THROUGH],
                 grid_template_columns="repeat(4, 1fr)", gap=10),
            grid(panel("curve(POINTS), and along(curve, 16)", canvas(marked, height=150)),
                 panel("curve(POINTS, tension=0.6)", canvas(curved(tension=0.6), height=150)),
                 panel("curve(POINTS, tension=-0.8)", canvas(curved(tension=-0.8), height=150)),
                 panel("curve(POINTS, closed=True)", canvas(curved(closed=True), height=150)),
                 grid_template_columns="repeat(4, 1fr)", gap=10),
        ])
        return self.tree
