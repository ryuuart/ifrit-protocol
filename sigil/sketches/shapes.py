"""An element's outline, and the steps that paint it.

A star is taken apart into the four steps that paint it, from the back to the
front, beside the four laid down in one box. Under it are three ways to say an
outline, the box's own corners, a path and a function of the box's size, and
what the last two come to in boxes of other sizes: a path is stretched, and the
function keeps its corners as large as the figure in red says. Last, one step of
a list is handed another shape, and what a box holds is cut to its outline.

EDIT THESE FIRST
  STEPS — the steps that paint the star, back to front, each with its name and what it covers.
  hatch() — a step of the sketch's own, which asks the element for its outline.
  tag() — a shape written as a function of the box's size, whose corners are CUT.
  SIZES — the boxes a path and the function are both tried in.
"""

from sigil import Path, kit, shapes, sketch
from sigil.elements import Shadow, box, paint, text
from sigil.plot import dimension, path, plot

INK, PAPER, RED = kit.PALETTE.figure, kit.PALETTE.background, kit.PALETTE.warm
SHADOW = Shadow(0, 10, 16, color=f"{INK}6b")
STAR, ROUND = shapes.star(), Path.circle(0, 0, 1)
CUT = 34


def tag(width: float, height: float) -> Path:
    """The box with its corners cut off, by as much however wide or high it is."""
    return shapes.inset(width, height, corner_radius=CUT, corner_shape="bevel")


def hatch(graphics, placed):
    """Slanted lines over the whole box, cut to whatever the element's outline is."""
    width, height = map(int, placed.bounds[2:])
    with graphics.layer(clip=placed.outline):
        graphics.stroke(RED)
        graphics.stroke_width(4)
        for x in range(-height, width, 12):
            graphics.line(x, 0, x + height, height)


STEPS = [
    ("Shadow", "Shown only outside the outline.", lambda: paint.shadow(SHADOW)),
    ("Fill", "All that the outline holds.", lambda: paint.fill(PAPER)),
    ("Hatch", "A step of the sketch's own.", lambda: hatch),
    ("Border", "Just inside the outline.", lambda: paint.border(INK, 6)),
]


def star(side: float, steps, **declared):
    """A box whose outline is the star, painted by some steps."""
    return box(width=side, height=side, flex_shrink=0, border_shape=STAR, paint=[step() for *_, step in steps], **declared)


# The sheet.

SIZES = [(90, 90), (180, 90), (90, 180)]
#: How much of a corner a path of the smallest box leaves out of each size, across and down, and how much the function does.
CUTS = {"Path": [(CUT * width / 90, CUT * height / 90) for width, height in SIZES], "Function": [(CUT, CUT)] * len(SIZES)}


def tried(shape, cuts):
    """A shape in a box of every size, with what it leaves out of the first corner marked in red."""
    return kit.well((
        box(text(f"{width} × {height}"),
            plot(dimension(f"{across:g}", (0, 0), (across, 0), offset=12),
                 dimension(f"{down:g}", (0, 0), (0, down), anchor="left", offset=12),
                 view_box=(0, 0, width, height), position="absolute", inset=-3, color=RED, font_size=11),
            width=width, height=height, align_items="center", justify_content="center", position="relative",
            background=PAPER, border_width=3, border_color=INK, border_shape=shape)
        for (width, height), (across, down) in zip(SIZES, cuts)),
        flex_direction="row", height=246, gap=52, align_items="center", padding=(22, 0, 0, 36))


def badge(letter: str, label: str, code: str, caption: str, *content, **declared):
    """A box that follows some outline, holding its own letter where nothing else is said."""
    shown = dict(width=150, height=150, align_items="center", justify_content="center", background=PAPER, border_width=5,
                 border_color=INK, box_shadow=SHADOW, font_size=58, font_weight=700)
    return kit.figure(kit.well(box(content or text(letter), **{**shown, **declared}), height=218),
                      index=letter, label=label, code=code, caption=caption)


def filled(fill):
    """A box painted by a list, with one fill in it over the paper one."""
    return dict(border_radius=22, color=PAPER,
                paint=[paint.shadow(SHADOW), paint.fill(PAPER), fill, paint.border(INK), paint.content])


@sketch(size=(1200, 1684))
def shape_and_steps():
    word = {"font_size": 84, "color": RED}
    corner = plot(path(tag(180, 180), stroke_width=3), dimension("across", (0, 0), (CUT, 0), offset=10, color=RED),
                  dimension("down", (0, 0), (0, CUT), anchor="left", offset=10, color=RED),
                  view_box=(-34, -18, 100, 78), clip=True, height=118, font_size=11)
    return kit.stage(
        kit.columns(
            kit.section("The steps apart", kit.comparison((
                kit.figure(kit.well(star(330, [step], skew_y="-15deg", scale_x=0.42), height=404, padding=(0, 0, 24)),
                           index=number, label=step[0], code=kit.source(step[2]), caption=step[1])
                for number, step in enumerate(STEPS, 1)), gap=0),
                note="From the back to the front.", code="paint=[…]"),
            kit.section("Laid down in one box", kit.well(star(300, STEPS), height=332),
                        kit.section("Step 3, as it is written", kit.listing(kit.source(hatch), marked="placed.outline", font_size=11),
                                    minor=True),
                        code="border_shape=STAR"),
            spans=(8, 4)),
        kit.columns(
            kit.section("Three ways to say an outline", kit.comparison(
                badge("A", "The box's own corners", "border_radius=22", "The box has them, so no path is needed.", border_radius=22),
                badge("B", "A path, stretched over the box", "border_shape=ROUND", "A circle of radius 1, as large as the box.",
                      border_shape=ROUND),
                badge("C", "A function of the box's size", "border_shape=tag", "Asked again whenever the size changes.",
                      border_shape=tag),
            ), note="Shadow, background and border all follow it."),
            kit.section("What C cuts off a corner",
                        kit.numeral(CUT, aside=corner, caption="units across and as many down, whatever the size of the box"),
                        kit.table([(name, *(f"{across:g}, {down:g}" for across, down in cuts)) for name, cuts in CUTS.items()],
                                  heads=("Across, down", *(f"{width} × {height}" for width, height in SIZES)), marked=1),
                        code="corner_radius=CUT"),
            spans=(8, 4)),
        kit.columns(
            kit.section("A path in three boxes", tried(tag(90, 90), CUTS["Path"]), note="Its corners are stretched with the box.",
                        code="border_shape=tag(90, 90)"),
            kit.section("The function in the same", tried(tag, CUTS["Function"]), note="It is asked again at each size.",
                        code="border_shape=tag")),
        kit.columns(
            kit.section("One step handed another shape", kit.comparison(
                badge("D", "On the outline of the box", "paint.fill(RED)", "The fill covers what the box does.", **filled(paint.fill(RED))),
                badge("E", "In a circle", "paint.fill(RED, ROUND)", "That fill alone covers a circle.", **filled(paint.fill(RED, ROUND))),
            ), note="The rest keep to the box."),
            kit.section("What it holds, cut to it", kit.comparison(
                badge("F", "Running over", 'overflow="visible"', "What is past the outline is shown.", "SIGIL", **word, border_shape=ROUND),
                badge("G", "Cut to the outline", 'overflow="hidden"', "What is past it is left out.", "SIGIL", **word, border_shape=ROUND,
                      overflow="hidden"),
            ), note="A word wider than its circle.")),
        title="One shape, four steps",
        subtitle="An element is painted by a list of steps. Each follows the element's outline, unless it is handed another shape.",
        stylesheet=kit.STYLESHEET,
    )
