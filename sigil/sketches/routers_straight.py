"""Routes between two anchors: one pair of boxes, and six ways to run a wire between them.

The boxes stand at the same two places in every well, so the route is all
that differs. The first row crosses the gap straight, by a run down the
middle and by an arc; the second turns once, its corner rounded or cut at
45 degrees, and last follows a run of stops along a leg at 45 degrees.
Every wire runs from the middle of one box to the middle of the other,
over both. Nothing moves.

EDIT THESE FIRST
  SOURCE, TARGET — the middles of the two boxes, as rectangles of no size.
  RADIUS — the corner radius the rounded routes take.
  CHAMFER — how much of each run the cut corner takes.
  BEND — how far the arc is bowed, as a share of its length.
"""

from sigil import kit, route, sketch
from sigil.elements import Tree, rule

SOURCE, TARGET = (49, 40, 0, 0), (279, 150, 0, 0)
GAP = 4
RADIUS = 12
CHAMFER = 14
BEND = 0.26

PALETTE = kit.PALETTE
STYLESHEET = [
    kit.STYLESHEET,
    rule(":root", line_height=1.2),
    rule(".title", font_weight=400),
    rule(".subtitle", font_size=12),
    rule(".header", margin_bottom=13, padding_bottom=12, border_bottom_width=1, border_color=PALETTE.rule),
    rule(".footer", margin_top=0, padding_top=12, border_top_width=1, border_color=PALETTE.rule),
    rule(".content", gap=22),
    rule(".heading", font_size=11.5, font_weight=400, font_family=kit.MONO, letter_spacing=1.4),
    rule(".comparison", gap=18),
    rule(".well", border_radius=0),
]


def bent():
    """Down first and then across, the corner cut."""
    (x0, y0, *_), (x1, y1, *_) = SOURCE, TARGET
    return route.through([(x0, y0 + GAP), (x0, y1 - CHAMFER), (x0 + CHAMFER, y1), (x1 - GAP, y1)])


def threaded():
    """Through two stops, each a gap in from the middle of its box."""
    left, top, width, height = route.wire(SOURCE, TARGET, kind="straight", gap=GAP).bounds()
    return route.through([(left, top), (left + width, top + height)], kind="octilinear", corner_radius=8)


CROSSINGS = [
    ("DIRECT", f'kind="straight" · gap={GAP}', "A direct chord joins the same two endpoint rectangles.",
     route.wire(SOURCE, TARGET, kind="straight", gap=GAP)),
    ("ORTHOGONAL", "route.wire(source, target)", "Split the horizontal distance with a vertical run in the middle.",
     route.wire(SOURCE, TARGET, gap=GAP)),
    ("CURVED", f'kind="arc" · bend={-BEND}', "Bow the chord by 26 per cent of its own length.",
     route.wire(SOURCE, TARGET, kind="arc", bend=-BEND, gap=GAP)),
]
TURNS = [
    ("ROUND AN L", f"corner_radius={RADIUS}", "Travel horizontally first; round the corner at the target column.",
     route.wire(SOURCE, TARGET, source_side="right", target_side="top", corner_radius=RADIUS, gap=GAP)),
    ("CHAMFER AN L", "route.through(points)", "Travel vertically first; cut the corner at 45°.", bent()),
    ("FOLLOW AN ANCHOR RUN", 'kind="octilinear" · corner_radius=8',
     "A run of stops is followed with a 45° leg and a straight remainder.", threaded()),
]


def specimen(label, code, caption, line):
    """The two boxes, and a wire over them."""
    def draw(graphics):
        graphics.no_stroke()
        graphics.fill("#2b2e36")
        for x, y, *_ in (SOURCE, TARGET):
            graphics.rect(x - 33, y - 14, 66, 28)
        graphics.no_fill()
        graphics.stroke(PALETTE.figure)
        graphics.stroke_width(1.6)
        graphics.path(line)

    return kit.figure(kit.well(draw, height=226), label=label, code=code, caption=caption)


@sketch(size=(1100, 900))
class RoutersStraight:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        self.tree.render(kit.stage(
            kit.section("01  A CONNECTOR BETWEEN TWO RECTANGLES", kit.comparison(specimen(*each) for each in CROSSINGS),
                        note="Identical endpoints · three ways to cross the gap"),
            kit.section("02  CONTROL THE TURN", kit.comparison(specimen(*each) for each in TURNS),
                        note="A corner belongs to the route, not the node"),
            title="Routes between two anchors",
            subtitle="Hold the endpoints still and change the path between them.",
            footer="A wire between two nodes consumes their two endpoint rectangles. "
                   "A wire along a run consumes every stop in it.",
        ))
        return self.tree
