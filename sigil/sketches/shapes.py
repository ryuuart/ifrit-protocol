"""An element's outline, and the steps that paint it.

A star is taken apart into the four steps that paint it, each on a plane of
its own from the back to the front, beside the four laid down in one box.
Under it are three ways to say an outline, the box's own corners, a path and a
function of the box's size, and what the last two come to in boxes of other
sizes: a path is stretched, and the function keeps its corners as large as the
figure in red says. Last, one step of a list is handed another shape, and what
a box holds is cut to its outline.

EDIT THESE FIRST
  STEPS — the steps that paint the star, back to front, each with its name and what it covers.
  hatch() — a step of the sketch's own, which asks the element for its outline.
  tag() — a shape written as a function of the box's size, whose corners are CUT.
  SIZES — the boxes a path and the function are both tried in.
"""

from inspect import getsource
from math import radians, tan

from sigil import Path, kit, shapes, sketch
from sigil.elements import Shadow, Tree, box, canvas, paint, text

INK, PAPER, RED = kit.PALETTE.figure, kit.PALETTE.background, kit.PALETTE.warm
SHADOW = Shadow(0, 10, 16, color=f"{INK}6b")
STAR, ROUND = shapes.star(), Path.circle(0, 0, 1)
CUT = 34


def tag(width: float, height: float) -> Path:
    """The box with its corners cut off, by as much however wide or high it is."""
    return shapes.inset(width, height, corner_radius=CUT, corner_shape="bevel")


OCTAGON = tag(90, 90)
SIZES = [(90, 90), (180, 90), (90, 180)]


# Slanted lines over the whole box, cut to whatever the element's outline is.
def hatch(graphics, placed):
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
SIDE, FIELD = 300, 218
BADGE = dict(width=150, height=150, align_items="center", justify_content="center", background=PAPER, border_width=5,
             border_color=INK, box_shadow=SHADOW, font_size=58, font_weight=700)


def apart(pitch: float = 190, side: float = 338, narrow: float = 0.42, lean: float = radians(-15), height: float = 404):
    """Each step on a star of its own that leans away, with a line from every tip to the same tip of the next."""
    x, y, wide, high = STAR.bounds()
    # Where each tip is from the middle of its star, across and, once that leans, down.
    tips = [((along - x) / wide - 0.5, (down - y) / high - 0.5) for along, down in STAR.points()[::2]]
    tips = [(across * side * narrow, (down + across * tan(lean)) * side) for across, down in tips]
    middle = height / 2 - (min(down for _, down in tips) + max(down for _, down in tips)) / 2

    def ties(graphics):
        graphics.stroke(kit.PALETTE.sky)
        for across, down in tips:
            start = pitch / 2 - 10 + across
            graphics.line(start, middle + down, start + pitch * (len(STEPS) - 1), middle + down)

    return kit.well(ties, [
        box(position="absolute", left=pitch * (place + 0.5) - 10 - side / 2, top=middle - side / 2, width=side, height=side,
            border_shape=STAR, skew_y=lean, scale_x=narrow, paint=[step()])
        for place, (_, _, step) in enumerate(STEPS)
    ], height=height, position="relative")


def first_corner(outline: Path) -> tuple[float, float]:
    """How much of the first corner of a box an outline leaves out, across and down."""
    points = outline.points()
    return min(x for x, y in points if y < 0.01), min(y for x, y in points if x < 0.01)


def stretched(width: float, height: float) -> Path:
    """The octagon as a box that has it for its shape stretches it.

    It is worked out here beside the boxes, since an element answers its outline only while it is painted.
    """
    _, _, wide, high = OCTAGON.bounds()
    return OCTAGON.transformed((width / wide, 0, 0, height / high, 0, 0))


def tried(shape, outline):
    """A shape in a box of every size, with what it leaves out of the first corner marked in red."""
    def one(width: float, height: float):
        across, down = first_corner(outline(width, height))
        return box(
            box(text(f"{width} × {height}"), width=width, height=height, align_items="center", justify_content="center",
                background=PAPER, border_width=3, border_color=INK, border_shape=shape),
            kit.dimension(f"{across:.0f}", position="absolute", left=0, top=-26, width=across, color=RED),
            kit.dimension(f"{down:.0f}", orientation="vertical", flex_direction="row-reverse", position="absolute", top=0,
                          right=width + 6, height=down, color=RED),
            position="relative")
    return kit.well([one(*size) for size in SIZES], flex_direction="row", height=246, gap=52, align_items="center",
                    padding=(22, 0, 0, 36))


def one_corner(scale: float = 1.5):
    """The corner at the top left of a box as the function cuts it, half as large again, with what is cut off in red."""
    left, top, cut, width, height = 50, 24, scale * CUT, 149, 118

    def draw(graphics):
        graphics.no_fill()
        graphics.stroke(INK)
        graphics.stroke_width(3)
        graphics.polygon([(left, height), (left, top + cut), (left + cut, top), (width, top)], closed=False)
        graphics.stroke(RED)
        graphics.stroke_width(1)
        graphics.stroke_dasharray([3, 3])
        graphics.polygon([(left, top + cut - 3), (left, top), (left + cut - 3, top)], closed=False)

    return box(canvas(draw, position="absolute", inset=0),
               kit.dimension("across", start=(left, top - 10), end=(left + cut, top - 10)),
               kit.dimension("down", start=(left - 10, top), end=(left - 10, top + cut), flex_direction="row-reverse"),
               position="relative", width=width, height=height, color=RED)


def badge(letter: str, label: str, code: str, caption: str, *content, **declared):
    """A box that follows some outline, holding its own letter where nothing else is said."""
    return kit.figure(kit.well(box(content or text(letter), **{**BADGE, **declared}), height=FIELD),
                      index=letter, label=label, code=code, caption=caption)


def filled(fill):
    """A box painted by a list, with one fill in it over the paper one."""
    return dict(border_radius=22, color=PAPER,
                paint=[paint.shadow(SHADOW), paint.fill(PAPER), fill, paint.border(INK), paint.content])


@sketch(size=(1200, 1684))
class Shapes:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)

    def draw(self):
        written = kit.listing(getsource(hatch).rstrip(), marked="placed.outline", font_size=11)
        word = text("SIGIL", font_size=84, color=RED)
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("The steps apart", apart(), kit.comparison(
                    kit.figure(index=number, label=name, code=kit.source(step), caption=covers)
                    for number, (name, covers, step) in enumerate(STEPS, 1)
                ), note="From the back to the front. A line joins each tip to the same tip of the next step.", code="paint=[…]"),
                kit.section("Laid down in one box", kit.well(
                    box(width=SIDE, height=SIDE, border_shape=STAR, paint=[step() for *_, step in STEPS]), height=SIDE + 32),
                            kit.section("Step 3, as it is written", written, minor=True),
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
                            kit.numeral(CUT, aside=one_corner(), caption="units across and as many down, whatever the size of the box"),
                            kit.table([(name, *("{:.0f}, {:.0f}".format(*first_corner(outline(*size))) for size in SIZES))
                                       for name, outline in (("Path", stretched), ("Function", tag))],
                                      heads=("Across, down", *(f"{width} × {height}" for width, height in SIZES)), marked=1),
                            code="corner_radius=CUT"),
                spans=(8, 4)),
            kit.columns(
                kit.section("A path in three boxes", tried(OCTAGON, stretched), note="Its corners are stretched with the box.",
                            code="border_shape=tag(90, 90)"),
                kit.section("The function in the same", tried(tag, tag), note="It is asked again at each size.",
                            code="border_shape=tag")),
            kit.columns(
                kit.section("One step handed another shape", kit.comparison(
                    badge("D", "On the outline of the box", "paint.fill(RED)", "The fill covers what the box does.", **filled(paint.fill(RED))),
                    badge("E", "In a circle", "paint.fill(RED, ROUND)", "That fill alone covers a circle.",
                          **filled(paint.fill(RED, ROUND))),
                ), note="The rest keep to the box."),
                kit.section("What it holds, cut to it", kit.comparison(
                    badge("F", "Running over", 'overflow="visible"', "What is past the outline is shown.", word, border_shape=ROUND),
                    badge("G", "Cut to the outline", 'overflow="hidden"', "What is past it is left out.", word, border_shape=ROUND,
                          overflow="hidden"),
                ), note="A word wider than its circle.")),
            title="One shape, four steps",
            subtitle="An element is painted by a list of steps. Each follows the element's outline, unless it is handed another shape.",
        ))
        return self.tree
