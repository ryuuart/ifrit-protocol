"""Four ways to place twelve cards: a grid run as a programme, a filled grid, a sheared stack, and a baseline rhythm.

The cards are the same in every well, text at 12, 16 and 20 in turn, so
where they stand is all that differs. Red is what each way goes by: the room
between columns, the sloping line, the rules.

The large well is Karl Gerstner's grid for Capital: a measure of 58 units
divides into one to six columns with two units always between them. It
steps to the next division every few seconds, as a snap, since the six
are alternatives and not frames of one.

Under it the filled grid gives each card its cell's size. The stack keeps
each card's own size and slides it along one sloping line. The rhythm keeps
its size too, and lowers it until its letters stand on a rule, so the
letters line up and the cards do not. The table at the foot sets the size
of three of the cards side by side, as they are and as each way leaves them.

EDIT THESE FIRST
  PROGRAMME, HOLD — the six divisions, and how many seconds each stands.
  COLUMNS, ROWS, GUTTER — the grid the second well is cut into.
  SHEAR — how far the third well's line leans.
  PITCH — the distance between the fourth well's rules, no less than the tallest card.
"""

from math import ceil, cos, radians, sin, tan

from sigil import kit, sketch
from sigil.elements import Tree, box, grid, rule, text
from sigil.text import layout

MEASURE, BETWEEN = 58, 2  # units
PROGRAMME = [(1, 58), (2, 28), (3, 18), (4, 13), (5, 10), (6, 8)]  # columns, and the units each is wide
OPENING = 3
HOLD = 2.6

COLUMNS, ROWS, GUTTER = 3, 4, 10
SHEAR, APART = 12, 6
PITCH = 32

CARDS = 12
SIZES = (12, 16, 20)
TYPE = {"font_family": kit.SANS, "font_weight": 500, "line_height": 1.164}
PAD = (3, 8)
SET = [layout("00 Aa", font_size=size, font_variant_numeric="tabular-nums", **TYPE) for size in SIZES]
TALL = [setting.height + 2 * PAD[0] for setting in SET]

# The large well holds the measure at a whole number of px to a unit, and the small ones a field of one size.
UNIT = 15
DEEP = 462
WIDE, HIGH = 380, 390
LEFT, TOP = 14, 34

INK, RED = kit.PALETTE.figure, kit.PALETTE.warm
STYLESHEET = [
    kit.STYLESHEET,
    rule(".title.long", font_size=62),
    rule(".well", position="relative", height=TOP + HIGH + 14),
    rule(".card", **TYPE, font_variant_numeric="tabular-nums", color=kit.PALETTE.background, background=INK, padding=PAD),
    rule(".placed", position="absolute"),
    rule(".size", font_size=12, font_weight=500, line_height=1, font_variant_numeric="tabular-nums"),
]


def card(index, **declared):
    return text(f"{index + 1:02} Aa", font_size=SIZES[index % 3], classes="card", **declared)


def tracks(columns, rows, gap, **placed):
    """The cards filling a grid, each as large as its cell."""
    return grid(map(card, range(CARDS)), classes="placed", gap=gap, grid_template_columns=columns,
                grid_template_rows=f"repeat({rows}, minmax(0px, 1fr))", **placed)


def sizes(count, size, between, unit=1, down=False, **placed):
    """How large each track of a grid is and, in red, how much lies between two, each number beside what it tells."""
    along = "height" if down else "width"
    told = [(between, RED) if place % 2 else (size, INK) for place in range(2 * count - 1)]
    return box((box(text(f"{number:g}", classes="size", color=color, white_space="nowrap"), align_items="center",
                    justify_content="center", flex_shrink=0, **{along: number * unit}) for number, color in told),
               classes="placed", flex_direction="column" if down else "row", **placed)


def programme(columns, width):
    """The cards in one division of the measure, the units between its columns in red, over a ruler of all 58."""
    edge = UNIT
    field = {"left": edge, "top": TOP, "width": MEASURE * UNIT, "height": DEEP}
    return kit.well(
        sizes(columns, width, BETWEEN, UNIT, left=edge, top=13),
        (box(classes="placed", background=RED, left=edge + (place * (width + BETWEEN) - BETWEEN) * UNIT, top=TOP,
             width=BETWEEN * UNIT, height=DEEP) for place in range(1, columns)),
        tracks(f"repeat({columns}, {width * UNIT}px)", ceil(CARDS / columns), (GUTTER, BETWEEN * UNIT), **field),
        kit.timeline([(unit / MEASURE, f"{unit}") if unit % 10 == 0 or unit == MEASURE else unit / MEASURE
                      for unit in range(MEASURE + 1)],
                     position="absolute", left=edge, top=TOP + DEEP + 10, width=MEASURE * UNIT),
        height=TOP + DEEP + 42)


def divided(columns, width, on):
    """One division of the measure as a bar, 4 px to a unit."""
    return box((box(width=width * 4, background=INK if on else kit.PALETTE.sky) for _ in range(columns)),
               flex_direction="row", gap=BETWEEN * 4, height=22, margin=(3, 0))


def divisions(step):
    """The six divisions of the programme, and in red the one that is on."""
    return kit.table(
        [(divided(columns, width, place == step), f"{columns} × {width}", f"{columns - 1} × {BETWEEN}",
          rows, rows * columns - CARDS)
         for place, (columns, width) in enumerate(PROGRAMME) for rows in [ceil(CARDS / columns)]],
        heads=("The same 58 units", "columns", "between", "rows", "left empty"), marked=step, line_height="28px")


def filled():
    """The cards in a grid of even columns and rows, with the size of a cell and of a gutter along two of its edges."""
    wide, high = (WIDE - (COLUMNS - 1) * GUTTER) / COLUMNS, (HIGH - (ROWS - 1) * GUTTER) / ROWS
    return kit.well(
        tracks(f"repeat({COLUMNS}, minmax(0px, 1fr))", ROWS, GUTTER, left=LEFT, top=TOP, width=WIDE, height=HIGH),
        sizes(COLUMNS, wide, GUTTER, left=LEFT, top=13),
        sizes(ROWS, high, GUTTER, down=True, left=LEFT + WIDE + 12, top=TOP))


def sheared():
    """A stack leaned by its foot, where the last card stands, with every card leaned back upright.

    A line from the upright to each card is how far the lean has moved it,
    and an arc under the last is how far the line leans.
    """
    *stack, last = (card(index, skew_x=f"{SHEAR}deg", transform_origin="left top") for index in range(CARDS))
    tops = [sum(TALL[card % 3] + APART for card in range(index)) for index in range(CARDS)]
    slope, upright = tan(radians(SHEAR)), 200
    moved = [(TOP + top + TALL[index % 3] / 2, slope * (tops[-1] - top)) for index, top in enumerate(tops)]

    def lines(pen):
        pen.stroke(kit.PALETTE.cool)
        pen.line(upright, 0, upright, pen.height)
        for y, far in moved:
            pen.line(upright, y, upright + far, y)
        pen.stroke(RED)
        pen.stroke_width(1.5)
        foot = TOP + tops[-1]
        pen.line(upright + slope * foot, 0, upright - slope * (pen.height - foot), pen.height)
        pen.no_fill()
        pen.polygon([(upright - 50 * sin(radians(turn)), foot + 50 * cos(radians(turn))) for turn in range(SHEAR + 1)], closed=False)

    return kit.well(
        lines,
        box(stack, box(last, height=0), gap=APART, align_items="start", classes="placed", left=upright, top=TOP,
            skew_x=f"{-SHEAR}deg", transform_origin="left bottom"),
        text("moved, px", classes="placed caption", left=upright - 94, width=80, text_align="right", top=11),
        (text(f"{far:.1f}", classes="placed size", left=upright - 70, width=56, text_align="right", top=y - 6)
         for y, far in moved),
        kit.numeral(f"-{SHEAR}°", minor=True, color=RED, classes="placed", right=WIDE + 60 - upright + 24, bottom=8))


def on_rules():
    """The rules, a card let down to each until its letters stand on it, and how far each was let down.

    A rule is laid over its card, right under the letters, where it is seen that they stand on it. The number at
    its other end stands on it too.
    """
    figures = layout("0", font_family=kit.SANS, font_size=12, font_weight=500, line_height=1).baseline
    lowered = [PITCH - PAD[0] - SET[index % 3].baseline for index in range(CARDS)]
    return kit.well(
        text("let down, px", classes="placed caption", right=14, top=11),
        box((box(card(index, translate_y=down), height=PITCH, align_items="start") for index, down in enumerate(lowered)),
            classes="placed", left=LEFT, top=TOP),
        ((box(classes="placed", left=LEFT, right=14, top=TOP + (index + 1) * PITCH + 1, height=2, background=RED),
          text(f"{down:.1f}", classes="placed size", right=14, top=TOP + (index + 1) * PITCH - figures))
         for index, down in enumerate(lowered)))


def way(index, heading, code, well, caption):
    return kit.section(heading, kit.figure(well, caption=caption), index=index, code=code)


def outcomes(division, columns, width):
    """How wide and high the first card of each size stands, by itself and in each of the four ways."""
    def cell(wide, high, rows):
        return [f"{wide:.0f} × {(high - (rows - 1) * GUTTER) / rows:.0f}"] * len(SIZES)

    own = [f"{setting.width + 2 * PAD[1]:.0f} × {tall:.0f}" for setting, tall in zip(SET, TALL)]
    ways = [
        ("By itself", 'text("01 Aa", font_size=12)', "", own),
        (kit.tag(1, "Run a programme"), f"grid(cards, {division})", "place and size", cell(width * UNIT, DEEP, ceil(CARDS / columns))),
        (kit.tag(2, "Fill the module"), f'grid(cards, grid_template_columns="repeat({COLUMNS}, minmax(0px, 1fr))")', "place and size",
         cell((WIDE - (COLUMNS - 1) * GUTTER) / COLUMNS, HIGH, ROWS)),
        (kit.tag(3, "Follow a shear"), f'box(text(…, skew_x="{SHEAR}deg"), skew_x="-{SHEAR}deg")', "place only", own),
        (kit.tag(4, "Share a baseline"), f"box(text(…, translate_y={PITCH} - baseline), height={PITCH})", "place only", own),
    ]
    return kit.table(
        [(name, text(call, classes="code", line_height="16px"), changed, *stands) for name, call, changed, stands in ways],
        heads=("", "made by", "what changes", *(f"{index:02}, set at {size}" for index, size in enumerate(SIZES, 1))),
        left=[1, 2], marked=1, grid_template_columns="216px 460px minmax(0px, 1fr) repeat(3, 148px)")


@sketch(size=(1440, 1478), capture_at=0.05)
class GridLayouts:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        step = (OPENING + int(self.context.clock.time / HOLD)) % len(PROGRAMME)
        columns, width = PROGRAMME[step]
        division = f'grid_template_columns="repeat({columns}, {width * UNIT}px)"'
        between = f" + {columns - 1} × {BETWEEN}" if columns > 1 else ""
        self.tree.render(kit.stage(
            kit.columns(
                way(1, "Run a programme", division, programme(columns, width),
                    f"One to six columns of one measure, always two units apart, and {GUTTER} px between rows. It steps every {HOLD} s, "
                    "and the cards flow into the columns there are."),
                kit.section(
                    "How wide a column is", kit.numeral(width, "units", font_size=200),
                    kit.numeral(f"{columns} × {width}{between} = {columns * width + (columns - 1) * BETWEEN}", minor=True,
                                caption="the columns, and the units between them"),
                    divisions(step), code=f"PROGRAMME[{step}]", gap=16),
                spans=(8, 4)),
            kit.columns(
                way(2, "Fill the module", f'"repeat({COLUMNS}, minmax(0px, 1fr))"', filled(),
                    "Every card takes its cell's width and height, and its type stays as it is."),
                way(3, "Follow a shear", f'skew_x="-{SHEAR}deg"', sheared(),
                    f"Each card keeps its size, {APART} px from the next, with its upper corner on the line."),
                way(4, "Share a baseline", f"translate_y={PITCH} - baseline", on_rules(),
                    "Each card comes down to its rule, so the letters line up and the cards do not.")),
            kit.section("What becomes of a card", outcomes(division, columns, width),
                        note="The first three of the twelve, how wide and high each stands, in px."),
            title="Four ways to place twelve cards",
            subtitle="The same twelve texts, at 12, 16 and 20 px in turn. Red is what each way goes by: its gutters, "
                     "its slope, its rules.",
        ))
        return self.tree
