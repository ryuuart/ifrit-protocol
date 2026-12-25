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

from itertools import accumulate, pairwise
from math import atan2, degrees, dist, remainder, sqrt, tau

from sigil import Path, kit, shapes, sketch
from sigil.elements import Stroke, Tree, box, text
from sigil.paths import offset

WIDTH, INSET, ARM = 1.8, 7, 18
PLAQUE, CHAMFER, SCALE = 148, 14, 13
FIELD = 180  # how high the field of a plaque is
LEAST = 30  # degrees: an outline that turns by no more than this has no corner there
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


def turns(outline: Path) -> tuple[dict[float, float], float]:
    """How many degrees the rule in an outline turns at each of its points, by how far along the point is, and how long it is.

    The points are those of the straight sides, so that how far along one is holds where the outline has no curve.
    """
    line = offset(outline, -INSET)
    points = line.points()
    sides = [*pairwise([*points, points[0]])]
    headings = [atan2(y - from_y, x - from_x) for (from_x, from_y), (x, y) in sides]
    *starts, _ = accumulate((dist(*side) for side in sides), initial=0.0)
    return {start: abs(degrees(remainder(headings[place] - headings[place - 1], tau)))
            for place, start in enumerate(starts)}, line.length()


def stretches(outline: Path, reach: float) -> list[tuple[float, bool]]:
    """The rule in an outline from its start to its end: how long each stretch is, and whether it is in reach of a corner."""
    turned, around = turns(outline)
    corners = [along for along, turn in turned.items() if turn > LEAST]
    ends = sorted({0.0, around, *((corner + side) % around for corner in corners for side in (-reach, reach))})
    found: list[tuple[float, bool]] = []
    for start, end in pairwise(ends):
        near = any(abs(remainder((start + end) / 2 - corner, around)) < reach for corner in corners)
        length = end - start + (found.pop()[0] if found and found[-1][1] == near else 0)
        found.append((length, near))
    return found


TURNS, AROUND = turns(CHAMFERED)
FIRST, SECOND, THIRD, *_ = TURNS
#: The cut between the two turns of a corner, and the straight side between two corners.
CUT, SIDE = SECOND - FIRST, THIRD - SECOND
#: What one bracket comes to, over the cut and so far on along either side, and what two of them leave of a side.
BRACKET, OPEN = CUT + 2 * ARM, SIDE - 2 * ARM


def share(reach: float) -> float:
    return sum(length for length, near in stretches(CHAMFERED, reach) if near) / AROUND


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


def specimen(index: int, label: str, caption: str, outline: Path, marked, call):
    written = kit.source(call).replace(", stroke_dashoffset", ",\nstroke_dashoffset").replace("), rule(", "),\nrule(")
    return kit.figure(
        kit.well(plaque(call(), outline=outline), height=FIELD),
        # Four lines high whatever it holds, so that what is said of the five stands at one height.
        kit.listing(written, marked=marked, white_space="pre-wrap", font_size=11, line_height="14px", min_height=56),
        index=f"{index}", label=label, caption=caption)


def turning(outline: Path) -> str:
    """How much an outline turns at each of its points, or that it does so in a curve."""
    if any(letter == "C" for letter, _ in outline.segments()):
        return "Curve"
    return f"{max(turns(outline)[0].values()):.3g}°"


def variation(number: str, caption: str, reach: float = ARM, outline: Path = CHAMFERED, label: str | None = None):
    """The corner rule at a reach in an outline, on a plaque that is only drawn round, over the number that differs."""
    drawn = plaque(rule(outline=outline, stroke_corners=reach), outline=outline, background=None, stroke=INK)
    return kit.figure(kit.well(drawn, height=FIELD), kit.numeral(number, minor=True), label=label, caption=caption)


def close():
    """The corner at the top left, many times as large, with its measures in units, and the plaque it is cut from."""
    left, top, width, height = 134, 66, 900, 540

    def at(x: float, y: float) -> tuple[float, float]:
        return left + SCALE * x, top + SCALE * y

    def measure(words: str, start: tuple[float, float], end: tuple[float, float], **said):
        return kit.dimension(words, start=at(*start), end=at(*end), **{"color": PAPER, **said})

    first, last, inside = INSET + CUT / sqrt(2), INSET + CUT / sqrt(2) + ARM, 1.7 / sqrt(2)
    before, below = {"flex_direction": "row-reverse"}, {"flex_direction": "column-reverse"}
    small_left, small_top = 426, 288

    def note(words: str, x: float, y: float):
        across, down = at(x, y)
        return text(words, color=PAPER, position="absolute", left=across, top=down, font_size=11)

    return kit.well(
        box(plaque(rule(stroke=ASH, stroke_width=1 / SCALE), rule(stroke_corners=ARM)), position="absolute", left=left, top=top,
            scale=SCALE, transform_origin="0 0"),
        measure(f"chamfer {CHAMFER}", (0, -1.6), (CHAMFER, -1.6), color=INK),
        measure(f"chamfer {CHAMFER}", (-1.6, 0), (-1.6, CHAMFER), color=INK, **before),
        measure(f"reach {ARM}", (first, INSET - 1.8), (last, INSET - 1.8)),
        measure(f"reach {ARM}", (INSET - 1.8, first), (INSET - 1.8, last), **before),
        measure(f"cut {CUT:.1f}", (INSET + inside, first + inside), (first + inside, INSET + inside), **below),
        measure(None, (last + 1.2, INSET - WIDTH / 2), (last + 1.2, INSET + WIDTH / 2)),
        note(f"weight {WIDTH}", last + 2.1, INSET + 0.4),
        measure(f"inset {INSET}", (last + 11, 0), (last + 11, INSET)),
        box(position="absolute", left=at(INSET, INSET)[0], top=at(INSET, INSET)[1], width=SCALE * (first - INSET),
            border_top=(1, "dashed", ASH)),
        note(f"{TURNS[FIRST]:.0f}°", INSET + 3.2, INSET + 0.4),
        plaque(rule(stroke_corners=ARM), position="absolute", left=small_left, top=small_top, stroke=ASH),
        box(position="absolute", left=small_left - left / SCALE, top=small_top - top / SCALE, width=width / SCALE,
            height=height / SCALE, border=(1, "solid", PAPER)),
        text("The plaque as large as it is. In the frame, what is seen here.", position="absolute",
             left=small_left + PLAQUE + 20, bottom=height - small_top - PLAQUE, width=150, font_size=11, color=ASH),
        position="relative", height=height)


def unrolled():
    """Each line of the five laid out straight from the cut at the top left, as long as it is, with what of it is drawn."""

    def laid(way, weight: float, line: Path = CHAMFERED, inset: float = INSET, reach: float | None = ARM, between: bool = False):
        pieces = [(offset(line, -inset).length(), True)] if reach is None else [
            (length, near != between) for length, near in stretches(line, reach)]
        around, drawn = sum(length for length, _ in pieces), sum(length for length, there in pieces if there)
        # A line that is there at the start and at the end goes on through both, and is one piece.
        count = sum(there for _, there in pieces) - (len(pieces) > 1 and pieces[0][1] and pieces[-1][1])
        return (way, f"{weight:.1f}", inset,
                kit.meter([length / around for length, _ in pieces], bar=[INK if there else HAIR for _, there in pieces],
                          width=f"{100 * around / AROUND:.3f}%", margin_top=3),
                count, f"{drawn:.1f}", f"{around:.1f}", f"{drawn / around:.0%}")

    names = [kit.tag(f"{index}", name) for index, (name, *_) in enumerate(WAYS, 1)]
    return kit.table([
        laid(names[0], WIDTH, reach=None),
        laid(names[1], WIDTH),
        laid(names[2], WIDTH, between=True),
        laid(names[3], WIDTH * 3),
        laid(text("and all the way round", padding_left=24), WIDTH, reach=None),
        laid(text("and further in", padding_left=24), 0.9, inset=14, reach=None),
        laid(names[4], WIDTH, CIRCLE),
    ], heads=("", "weight", "inset", kit.timeline([(mark / AROUND, f"{mark}") for mark in range(0, 501, 100)]),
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
