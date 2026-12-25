"""The rule around a plaque, dressed five ways, and what of its outline each way draws.

A rule follows the outline of what it stands in: here a chamfered plate,
so every corner is two sharp turns with the cut between them. The rule
runs all the way round, or stands at the corners alone, or everywhere but
there, or thickens at the turns with a second rule further in. The last
plate is a circle, which turns nowhere, so the rule that stands at the
corners alone draws nothing. One corner is seen many times as large with
its measures, the five are laid out straight under one another, and the
corner rule is given other reaches and other outlines. Nothing moves.

EDIT THESE FIRST
  WIDTH, INSET — the rule's weight and how far inside the outline it runs.
  ARM — how far either side of a turn a bracket reaches, or a gap.
  REACHES, OUTLINES — what else the corner rule is shown with.
  SCALE — how many times as large the one corner is seen.
"""

from itertools import chain, pairwise
from math import degrees

from sigil import Path, kit, shapes, sketch
from sigil.elements import Stroke, Tree, box, text
from sigil.paths import around_corners, corners, offset
from sigil.plot import dimension, label, path, plot

WIDTH, INSET, ARM = 1.8, 7, 18
PLAQUE, CHAMFER, SCALE = 148, 14, 13
INK, RED, HAIR, PAPER, ASH = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.rule, kit.DARK.figure, kit.DARK.ash


def regular(sides: int) -> Path:
    return shapes.regular_polygon(sides, radius=PLAQUE / 2, x=PLAQUE / 2, y=PLAQUE / 2)


def cornered(**corners) -> Path:
    return shapes.xywh(0, 0, PLAQUE, PLAQUE, **corners)


CHAMFERED = cornered(corner_radius=CHAMFER, corner_shape="bevel")
CIRCLE = Path.circle(PLAQUE / 2, PLAQUE / 2, PLAQUE / 2)


def plaque(*rules, outline: Path = CHAMFERED, **style):
    return box(rules, width=PLAQUE, height=PLAQUE, flex_shrink=0, border_shape=lambda *size: outline,
               **{"position": "relative", "background": INK, **style})


def rule(inset: float = INSET, outline: Path = CHAMFERED, **stroke):
    """A line that runs parallel to an outline, so far inside it."""
    line = offset(outline, -inset)
    return box(position="absolute", inset=0, border_shape=lambda *size: line, **{"stroke": RED, "stroke_width": WIDTH, **stroke})


#: The line of the rule, from the cut at the top left on, and the first three of its corners.
LINE = offset(CHAMFERED, -INSET)
FIRST, SECOND, THIRD, *_ = corners(LINE)
#: The cut between the two turns of a corner, and the straight side between two corners.
CUT, SIDE = SECOND.distance - FIRST.distance, THIRD.distance - SECOND.distance
#: What one bracket comes to, over the cut and so far on along either side, and what two of them leave of a side.
BRACKET, OPEN = CUT + 2 * ARM, SIDE - 2 * ARM

WAYS = [
    ("All the way round", "It turns with every chamfer.", CHAMFERED, (), lambda: rule()),
    ("At the corners", "So far either side of each turn, no further.", CHAMFERED, "stroke_corners",
     lambda: rule(stroke_corners=ARM)),
    ("Between them", "Dashes that leave out those same stretches.", CHAMFERED, "stroke_dasharray",
     lambda: rule(stroke_dasharray=(OPEN, BRACKET), stroke_dashoffset=OPEN + ARM)),
    ("Two rules", "Heavy at the turns, and a second one further in.", CHAMFERED, "Stroke",
     lambda: [rule(stroke=[Stroke(RED, WIDTH * 3, corners=ARM), Stroke(RED, WIDTH)]), rule(14, stroke=PAPER, stroke_width=0.9)]),
    ("Round a circle", "The same setting as 2. A circle turns nowhere.", CIRCLE, "CIRCLE",
     lambda: rule(outline=CIRCLE, stroke_corners=ARM)),
]
REACHES = [
    (3, "Each turn has a piece of its own: eight."),
    (8, "Two of them meet over each cut: four brackets."),
    (28, "About half of each side is left."),
    (40, "Less than a third of each side is left."),
    (58, "More than half a side: all the way round."),
]
OUTLINES = [
    ("Sixteen sides", "Sixteen points, and none of them a corner.", regular(16)),
    ("Ten sides", "Ten corners, little past what counts.", regular(10)),
    ("Six sides", "Six corners.", regular(6)),
    ("Square", "Four corners.", cornered()),
    ("Rounded", "A curve between two lines is a corner, all of it.", cornered(corner_radius=30)),
]




# What is said of them.

LEAST = 30  # degrees: an outline that turns by no more than this has no corner there
FIELD = 180  # how high the field of a plaque is


def share(reach: float) -> float:
    """How much of the way round is within reach of a corner."""
    return sum(end - start for start, end in around_corners(LINE, reach)) / LINE.length()


def specimen(index: int, label: str, caption: str, outline: Path, marked, call):
    written = kit.source(call).replace(", stroke_dashoffset", ",\nstroke_dashoffset").replace("), rule(", "),\nrule(")
    return kit.figure(
        kit.well(plaque(call(), outline=outline), height=FIELD),
        # Four lines high whatever it holds, so that what is said of the five stands at one height.
        kit.listing(written, marked=marked, white_space="pre-wrap", font_size=11, line_height="14px", min_height=56),
        index=f"{index}", label=label, caption=caption)


def turning(outline: Path) -> str:
    """How much an outline turns at each of its points, or that it does so in a curve."""
    turns = corners(outline, threshold_angle=0)
    return "Curve" if any(corner.length for corner in turns) else f"{max(degrees(corner.turn) for corner in turns):.3g}°"


def variation(number: str, caption: str, reach: float = ARM, outline: Path = CHAMFERED, label: str | None = None):
    """The corner rule at a reach in an outline, on a plaque that is only drawn round, over the number that differs."""
    drawn = plaque(rule(outline=outline, stroke_corners=reach), outline=outline, background=None, stroke=INK)
    return kit.figure(kit.well(drawn, height=FIELD), kit.numeral(number, minor=True), label=label, caption=caption)


def close():
    """The corner at the top left, many times as large, with its measures in units, and the plaque it is cut from."""
    left, top, width, height, small_left, small_top = 134, 66, 900, 540, 426, 288
    (x, y), (over, above), weight = FIRST.point, SECOND.point, WIDTH / 2
    end = over + ARM
    measures = plot(
        dimension(f"chamfer {CHAMFER}", (0, 0), (CHAMFER, 0), offset=21, color=INK),
        dimension(f"chamfer {CHAMFER}", (0, 0), (0, CHAMFER), anchor="left", offset=21, color=INK),
        dimension(f"reach {ARM}", SECOND.point, (end, above), offset=24),
        dimension(f"reach {ARM}", FIRST.point, (x, y + ARM), anchor="left", offset=24),
        dimension(f"cut {CUT:.1f}", FIRST.point, SECOND.point, anchor="bottom", offset=22),
        dimension(None, (end, INSET - weight), (end, INSET + weight), offset=16),
        label(f"weight {WIDTH}", end, INSET, text_align="left", offset=(27, 13)),
        dimension(f"inset {INSET}", (end + 11, 0), (end + 11, INSET)),
        path(Path.line(INSET, INSET, *SECOND.point), stroke=ASH, stroke_dasharray=(3, 3)),
        label(f"{degrees(FIRST.turn):.0f}°", INSET, INSET, offset=(50, 13)),
        view_box=(-left / SCALE, -top / SCALE, width / SCALE, height / SCALE), position="absolute", inset=0, color=PAPER, font_size=11)
    return kit.well(
        box(plaque(rule(stroke=ASH, stroke_width=1 / SCALE), rule(stroke_corners=ARM)), position="absolute", left=left, top=top,
            scale=SCALE, transform_origin="0 0"),
        measures,
        plaque(rule(stroke_corners=ARM), position="absolute", left=small_left, top=small_top, stroke=ASH),
        box(position="absolute", left=small_left - left / SCALE, top=small_top - top / SCALE, width=width / SCALE,
            height=height / SCALE, border=(1, "solid", PAPER)),
        text("The plaque as large as it is. In the frame, what is seen here.", position="absolute",
             left=small_left + PLAQUE + 20, bottom=height - small_top - PLAQUE, width=150, font_size=11, color=ASH),
        position="relative", height=height)


def unrolled():
    """Each line of the five laid out straight from the cut at the top left, as long as it is, with what of it is drawn."""

    def laid(way, weight: float, drawn=None, line: Path = LINE, inset: float = INSET):
        """The stretches of a line that are drawn, or all of it, each from one distance along it to another."""
        around = line.length()
        drawn = [(0, around)] if drawn is None else drawn
        lengths = [end - start for start, end in pairwise([0, *chain(*drawn), around])]
        # A line that is there at the start and at the end goes on through both, and is one piece.
        count = len(drawn) - (len(drawn) > 1 and lengths[0] == lengths[-1] == 0)
        return (way, f"{weight:.1f}", inset,
                kit.meter([length / around for length in lengths], bar=[(HAIR, INK)[place % 2] for place in range(len(lengths))],
                          width=f"{100 * around / LINE.length():.3f}%", margin_top=3),
                count, f"{sum(lengths[1::2]):.1f}", f"{around:.1f}", f"{sum(lengths[1::2]) / around:.0%}")

    near, names = around_corners(LINE, ARM), [kit.tag(f"{index}", name) for index, (name, *_) in enumerate(WAYS, 1)]
    return kit.table([
        laid(names[0], WIDTH),
        laid(names[1], WIDTH, near),
        laid(names[2], WIDTH, [(end, start) for (_, end), (start, _) in pairwise(near)]),
        laid(names[3], WIDTH * 3, near),
        laid(text("and all the way round", padding_left=24), WIDTH),
        laid(text("and further in", padding_left=24), 0.9, line=offset(CHAMFERED, -14), inset=14),
        laid(names[4], WIDTH, [], line=offset(CIRCLE, -INSET)),
    ], heads=("", "weight", "inset", kit.timeline([(mark / LINE.length(), f"{mark}") for mark in range(0, 501, 100)]),
              "pieces", "drawn", "all round", "of it"),
        marked=1, left=[3], grid_template_columns="162px 50px 50px minmax(0px, 1fr) 60px 60px 74px 50px")


def sheet():
    return kit.stage(
        kit.columns(
            kit.section(f"One corner, {SCALE} times as large", close(),
                        note="The rule is parallel to the edge, and turns twice at each cut.",
                        code="box(plaque(rule(stroke_corners=ARM)), scale=SCALE)"),
            kit.section(
                "How far it reaches",
                kit.numeral(ARM, "units", caption="along the rule, either side of each turn"),
                kit.numeral(f"{ARM} + {CUT:.0f} + {ARM} = {CUT + 2 * ARM:.0f}", minor=True,
                            caption="one bracket: to the cut, over it, and on"),
                kit.figure(kit.chart(share, x=(0, 70), y=(0, 1), at=ARM, marked=True, y_ticks=(0, share(ARM), 1), y_tick_format=".0%",
                                     x_ticks={reach: f"{reach:.3g}" for reach in (0, CUT / 2, ARM, SIDE / 2, 70)}, height=126),
                           label="How much of the way round is drawn, by the reach"),
                kit.table([(f"{reach:.1f}", met, f"{share(reach):.0%}") for reach, met in (
                    (CUT / 2, "the two stretches at a cut meet"), (ARM, "a bracket, as in the plaques below"),
                    (SIDE / 2, "the brackets meet along a side"))],
                          heads=("reach", "what it comes to", "drawn"), marked=1, left=[1], grid_template_columns="60px 1fr auto"),
                code="stroke_corners=ARM", gap=16),
            spans=(8, 4)),
        kit.section("Five ways", kit.comparison(specimen(index, *way) for index, way in enumerate(WAYS, 1)),
                    note="The rule follows the outline of its plaque. No corner is a piece set in place by hand.",
                    code=f"WIDTH, INSET, ARM, BRACKET, OPEN = {WIDTH}, {INSET}, {ARM}, {BRACKET:.0f}, {OPEN:.1f}"),
        kit.section("The same, laid out straight", unrolled(),
                    note="From the cut at the top left, clockwise. In grey, what is left out. Lengths in units."),
        kit.section("Other reaches", kit.comparison(
            variation(f"{reach}", caption, reach) for reach, caption in REACHES),
            note=f"Beside the {ARM} of the plaques above. A stretch that meets the next is one with it.", code="stroke_corners=reach"),
        kit.section("Other outlines", kit.comparison(
            variation(turning(outline), caption, outline=outline, label=label) for label, caption, outline in OUTLINES),
            box(box(position="absolute", left=f"{100 * LEAST / 90:.3f}%", right=0, top=-6, height=6, background=kit.PALETTE.rose),
                kit.timeline([(turned / 90, name) for turned, name in (
                    (0, "a circle, 0°"), (22.5, "22.5°"), (LEAST, f"over {LEAST}°, a corner"), (36, "36°"),
                    (45, "the plaque, 45°"), (60, "60°"), (90, "90°"))], at=LEAST / 90),
                position="relative", margin_top=12),
            note=f"A corner is a turn of more than {LEAST}° at a point, however many points there are.", code="border_shape=outline"),
        title="An edge, dressed five ways",
        subtitle="One rule inside one plaque. What differs is where along the outline it is drawn. A circle has no corner to draw it at.",
        footer="A line follows the outline of its element, so another outline needs no new layout",
    )


@sketch(size=(1440, 2102))
class BorderWeave:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)
        self.tree.render(sheet())

    def draw(self):
        return self.tree
