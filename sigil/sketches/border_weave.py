"""The rule around a plaque, dressed five ways.

A rule follows the outline of what it stands in: here a chamfered plate,
so every corner is two sharp turns with the cut between them. The rule
runs all the way round, or stands at the corners alone, or everywhere but
there, or thickens at the turns with a second rule further in. The last
plate is a circle, which turns nowhere, so the rule that stands at the
corners alone draws nothing. Nothing moves.

EDIT THESE FIRST
  WIDTH, INSET — the rule's weight and how far inside the outline it runs.
  ARM — how far either side of a turn a bracket reaches, or a gap.
"""

from functools import partial
from math import sqrt

from sigil import kit, shapes, sketch
from sigil.elements import Stroke, Tree, box, row, text

WIDTH, INSET, ARM = 1.8, 7, 18
PLAQUE, CHAMFER = 148, 14
FIGURE = kit.PALETTE.figure


def cut(inset: float) -> float:
    """The chamfer of a line that runs parallel to the plaque's outline, so far inside it."""
    return CHAMFER - inset * (2 - sqrt(2))


def outline(inset: float, circular: bool):
    return shapes.circle() if circular else partial(shapes.inset, corner_radius=cut(inset), corner_shape="bevel")


def rule(inset: float = INSET, circular: bool = False, **stroke):
    return box(position="absolute", inset=inset, border_shape=outline(inset, circular),
               **{"stroke": FIGURE, "stroke_width": WIDTH, **stroke})


def gaps() -> dict:
    """The dashes that leave out both turns of every corner: one along each side, ``ARM`` short of both its ends.

    The outline starts with the cut at the top left, so the first dash is that and ``ARM`` along.
    """
    side, across = PLAQUE - 2 * INSET - 2 * cut(INSET), cut(INSET) * sqrt(2)
    return {"stroke_dasharray": (side - 2 * ARM, across + 2 * ARM), "stroke_dashoffset": -(across + ARM)}


def specimen(label: str, code: str, caption: str, *rules, circular: bool = False):
    plaque = box(rules, position="relative", width=PLAQUE, height=PLAQUE, background="#26282d",
                 border_shape=outline(0, circular))
    return kit.figure(kit.well(plaque, height=190, place="center"), label=label, code=code, caption=caption)


def sheet():
    return kit.stage(
        kit.section("01  FOLLOW THE SILHOUETTE", kit.comparison(
            specimen("CONTINUOUS", f"stroke_width={WIDTH} · inset={INSET}", "A continuous rule follows every chamfer.", rule()),
            specimen("CORNERS ONLY", f"stroke_corners={ARM}",
                     "Keep the first and last 18 px around each detected turn.", rule(stroke_corners=ARM)),
            specimen("BETWEEN CORNERS", "stroke_dasharray=(side, turn)", "Remove those same corner intervals.",
                     rule(**gaps())),
            specimen("TWO RULES", f"Stroke(corners={ARM}) + box", "Weight the turns, then add a second inset rule.",
                     rule(stroke=[Stroke(FIGURE, WIDTH * 3, corners=ARM), Stroke(FIGURE, WIDTH)]),
                     rule(14, stroke="#75b3db", stroke_width=0.9)),
        ), note="The same inset and weight in each mode", minor=True),
        row(
            kit.section("02  A CURVE WITHOUT CORNERS", specimen(
                "THE CIRCLE COUNTEREXAMPLE", f"stroke_corners={ARM}",
                "No tangent break means no detected corner, so brackets disappear.",
                rule(circular=True, stroke_corners=ARM), circular=True), minor=True, width=240),
            kit.section(
                "READING THE EDGE",
                text("The filled plaque is the source silhouette. The light line is a decoration following that "
                     "outline.", classes="caption"),
                text("Corner modes operate on intervals of the contour. They need no separately positioned corner "
                     "elements.", classes="caption"),
                text("The corner rule scans tangent breaks, not the number of vertices describing the path.",
                     classes="caption"),
                minor=True, width=360, gap=16),
            gap=24, align_items="flex-start"),
        title="An edge, dressed five ways",
        subtitle="First change where a rule appears. Then test what happens when no corner exists.",
        footer="The decoration follows the silhouette; a chamfer or another outline does not require a new layout.",
    )


@sketch(size=(1100, 840))
class BorderWeave:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.PLAIN_STYLESHEET)
        self.tree.render(sheet())

    def draw(self):
        return self.tree
