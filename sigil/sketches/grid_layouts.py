"""Four ways to place twelve cards: a filled grid, a sheared stack, a baseline rhythm, and a grid run as a programme.

The cards are the same in every well, text at 12, 16 and 20 in turn, so
where they stand is all that differs. The grid gives each card its cell's
size. The stack keeps each card's own size and slides it along one
sloping line. The rhythm keeps its size too, and lowers it until its
letters stand on a rule, so the letters line up and the cards do not.

The last well is Karl Gerstner's grid for Capital: a measure of 58 units
divides into one to six columns with two units always between them. It
steps to the next division every few seconds, as a snap, since the six
are alternatives and not frames of one.

EDIT THESE FIRST
  COLUMNS, ROWS, GUTTER — the grid the first well is cut into.
  SHEAR — how far the second well's line leans.
  PITCH — the distance between the third well's rules, no less than the tallest card.
  PROGRAMME, HOLD — the six divisions, and how many seconds each stands.
"""

from math import ceil

from sigil import kit, sketch
from sigil.elements import Tree, box, grid, rule, text
from sigil.text import layout

COLUMNS, ROWS, GUTTER = 3, 4, 10
SHEAR = 12
PITCH = 32

MEASURE, BETWEEN = 58, 2  # units
PROGRAMME = [(1, 58), (2, 28), (3, 18), (4, 13), (5, 10), (6, 8)]  # columns, and the units each is wide
OPENING = 3
HOLD = 2.6

CARDS = 12
SIZES = (12, 16, 20)
TYPE = {"font_family": kit.MONO, "line_height": 1.164}
PAD = (3, 8)
WIDTH, INSET = 328, 20
UNIT = (WIDTH - 2 * INSET) / MEASURE

PALETTE = kit.PALETTE
STYLESHEET = [
    kit.STYLESHEET,
    rule(":root", line_height=1.2),
    rule(".title", font_weight=400),
    rule(".subtitle", font_size=12),
    rule(".header", margin_bottom=13, padding_bottom=12, border_width=(0, 0, 1, 0), border_color=PALETTE.rule),
    rule(".footer", margin_top=0, padding_top=12, border_width=(1, 0, 0, 0), border_color=PALETTE.rule),
    rule(".content", gap=26),
    rule(".comparison", gap=18, width=4 * WIDTH + 3 * 18),
    rule(".well", border_radius=0, position="relative"),
    # The list is filled with the rules' colour, which shows in the gaps between its readings.
    rule(".readings", width=501, margin_top=-5, gap=1, background=PALETTE.rule),
    rule(".reading", padding=(5, 0), background=PALETTE.background),
    rule(".output", font_family=kit.SANS, letter_spacing=0.5),
    rule(".card", **TYPE, color=PALETTE.figure, background="#2b2e36", padding=PAD),
    rule(".placed", position="absolute", inset=INSET),
]


def card(index, **declared):
    return text(f"{index + 1:02} Aa", font_size=SIZES[index % 3], classes="card", **declared)


def tracks(columns, rows, gap):
    """The cards filling a grid, each as large as its cell."""
    return grid(map(card, range(CARDS)), classes="placed", gap=gap, grid_template_columns=columns,
                grid_template_rows=f"repeat({rows}, minmax(0px, 1fr))")


def sheared():
    """A stack leaned by its foot, where the last card stands, with every card leaned back upright."""
    *stack, last = (card(index, skew_x=f"{SHEAR}deg", transform_origin="left top") for index in range(CARDS))
    return box(stack, box(last, height=0), gap=6, align_items="start", position="absolute", left=INSET, top=INSET,
               skew_x=f"{-SHEAR}deg", transform_origin="left bottom")


def on_rules():
    """The rules, and a card let down to each until its letters stand on it."""
    def lowered(index):
        baseline = PAD[0] + layout("Aa", font_size=SIZES[index % 3], **TYPE).baseline
        return box(card(index, translate_y=PITCH - baseline), height=PITCH, align_items="start")

    return [
        box((box(height=1, margin_top=PITCH - 1, flex_shrink=0, background=PALETTE.rule) for _ in range(CARDS + 1)),
            classes="placed"),
        box(map(lowered, range(CARDS)), classes="placed"),
    ]


def specimen(label, code, placed, caption):
    return kit.figure(kit.well(placed, height=424), label=label, code=code, caption=caption)


@sketch(size=(1460, 780), capture_at=0.05)
class GridLayouts:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        columns, width = PROGRAMME[(OPENING + int(self.context.clock.time / HOLD)) % len(PROGRAMME)]
        between = f" + {columns - 1} × {BETWEEN} = {MEASURE}"
        self.tree.render(kit.stage(
            kit.comparison(
                specimen("FILL THE MODULE", f"{COLUMNS} columns × {ROWS} rows · {GUTTER} px gutters",
                         tracks(f"repeat({COLUMNS}, minmax(0px, 1fr))", ROWS, GUTTER),
                         "Every card takes its cell's width and height. Type size stays unchanged."),
                specimen("FOLLOW A SHEAR", f"−{SHEAR}° · 6 px between cards", sheared(),
                         "Measured sizes stay intact. Each left edge follows the same sloping line."),
                specimen("SHARE A BASELINE RHYTHM", f"{PITCH} px pitch · mixed type sizes", on_rules(),
                         "Each first baseline moves down to the next rule. The spacing absorbs the difference in size."),
                specimen("RUN THE 58-UNIT PROGRAMME", f"{columns} × {width}{between}" if columns > 1 else f"{width}",
                         tracks(f"repeat({columns}, {width * UNIT}px)", ceil(CARDS / columns),
                                (GUTTER, BETWEEN * UNIT)),
                         "One to six columns, always two units apart. The programme steps; the cards reflow."),
            ),
            kit.output({
                "Input": "12 measured text leaves",
                "Grid and programme change": "position + extent",
                "Diagonal / baseline change": "position only",
            }),
            title="Four ways to place twelve cards",
            subtitle="The same text leaves at 12, 16 and 20 px · resize the cells, shear a stack, align the baselines, "
                     "or run a programme",
            footer="The baseline rules share the layout's origin. Letters land on the rules; the card edges need not "
                   "align.",
        ))
        return self.tree
