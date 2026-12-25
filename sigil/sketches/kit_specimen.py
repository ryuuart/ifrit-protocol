"""Six ways to place a thought: six arrangements on one specimen sheet, each with the lines it was worked out by.

Each specimen is a small board of elements whose places a few lines of
Python work out: on a ring, down an oblique axis, at equal steps along a
curve, on a rhythm of baselines, on a shaken grid. A drawing under each
shows what it was measured from, and red is the measure itself. The line of
code over a board is read from the function that places things on it. The sixth is a
function remembered by its arguments, one of which is a palette it hands
to its subtree as custom properties.

EDIT THESE FIRST
  PLACED — how each board places what is on it. Change one and its words change.
  radial(), diagonal(), along_path(), baseline(), jittered() — the boards.
  CURVE — the contour the beads of the third board follow.
  INSET — the palette the sixth board is remembered by, beside the sheet's own.
"""

import random
from dataclasses import fields
from functools import cache
from math import ceil, cos, hypot, pi, radians, sin, tan, tau

from sigil import Graphics, Path, kit, motion, sketch
from sigil import text as typesetting
from sigil.page import Element, Page, canvas, column, div, p, row, text

WIDTH, HEIGHT = 360, 236
INK, RED, GREY, HAIR, FIELD = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "sky", "cell"))
CURVE = Path.from_svg("M 28 182 C 96 9, 228 253, 332 73")
INSET = kit.DARK

# What each board works its places out by. The words over a board are these, read back.
PLACED = {
    "ring": lambda index: tau * index / 12 - pi / 2,
    "slope": lambda y: tan(radians(-14)) * y,
    "path": lambda index: CURVE.length() * index / 21,
    "baseline": lambda y, baseline: 34 * ceil((y + baseline) / 34),
    "cell": lambda cell, shake, size: (cell + 0.5 + shake) * size,
    "palette": lambda name: f"var(--{name})",
}

# A board is a well whose children each stand where their own left and top put them.
STYLESHEET = f"""
.sheet {{ display: grid; grid-template-columns: repeat(3, {WIDTH}px); gap: 32px 20px; }}
.section {{ gap: 7px; }}
.well {{ position: relative; height: {HEIGHT}px; overflow: hidden; }}
.board > * {{ position: absolute; }}
.centred {{ display: flex; align-items: center; justify-content: center; }}
.half {{ flex: 1; padding: 14px; display: flex; flex-direction: column; justify-content: space-between;
         background: var(--background); color: var(--foreground); border: 1px solid var(--rule); }}
.swatch {{ width: 34px; height: 15px; }}
.swatches {{ padding-top: 10px; border-top: 1px solid var(--rule); }}
"""


def board(guide, *children) -> Element:
    """A well with what stands on it over a drawing of what that was measured from."""
    def drawn(pen: Graphics) -> None:
        pen.no_fill()
        pen.stroke(HAIR)
        guide(pen)

    return div(canvas(drawn, inset=0), *children, classes="well board")


def bead(x: float, y: float, diameter: float = 12, color: str = INK) -> Element:
    """A dot centred on a point."""
    return div(left=x - diameter / 2, top=y - diameter / 2, width=diameter, height=diameter,
               border_radius=diameter / 2, background=color)


def figure(words: str, x: float, y: float, color: str = GREY) -> Element:
    """A small figure centred on a point, over the lines that pass under it."""
    return div(words, classes="centred", left=x - 13, top=y - 8, width=26, height=16, font_size=11, color=color,
               background=FIELD)


def radial() -> Element:
    # Twelve places on the ellipse 0.78 of the way from the board's centre
    # to its edges, the first at twelve o'clock.
    places = [(WIDTH / 2 * (1 + 0.78 * cos(angle)), HEIGHT / 2 * (1 + 0.78 * sin(angle)))
              for angle in map(PLACED["ring"], range(12))]

    def guide(pen: Graphics) -> None:
        pen.ellipse(WIDTH / 2, HEIGHT / 2, 0.78 * WIDTH / 2, 0.78 * HEIGHT / 2)
        for x, y in places:
            pen.line(WIDTH / 2, HEIGHT / 2, x, y)
        pen.stroke(RED)
        pen.stroke_width(1.5)
        for x, y in places[:2]:
            pen.line(WIDTH / 2, HEIGHT / 2, x, y)

    return board(guide, (figure(f"{index + 1:02}", x, y, INK) for index, (x, y) in enumerate(places)),
                 div("30°", classes="centred number minor", left=WIDTH / 2 - 44, top=HEIGHT / 2 - 25, width=88, height=50,
                     font_size=44, color=RED, background=FIELD))


def diagonal() -> Element:
    # Rows stacked 36 apart, each moved along a line leaning 14 degrees
    # from upright, so the run steps to the left as it goes down.
    left, top, step, slope = 74, 36, 36, PLACED["slope"]
    words = ("ORIGIN", "MEASURE", "OFFSET", "REPEAT", "RESOLVE")
    last = (len(words) - 1) * step

    def guide(pen: Graphics) -> None:
        pen.line(left, 0, left, HEIGHT)
        pen.stroke(RED)
        pen.stroke_width(1.5)
        pen.line(left + slope(HEIGHT - top - last), HEIGHT, left + slope(-last - top), 0)

    return board(
        guide,
        (row(text(word), text(f"{abs(slope(index * step - last)):.1f}", color=HAIR), classes="output",
             left=left + slope(index * step - last), top=top + index * step, width=212, height=24, padding=(0, 10),
             align_items="center", justify_content="space-between", background=INK, color=kit.PALETTE.background)
         for index, word in enumerate(words)),
        figure("14°", left - 22, 16, RED))


def along_path() -> Element:
    # Twenty-two beads at equal distances along the curve, both ends included.
    along = PLACED["path"]
    places = [CURVE.point_at_length(along(index))[:2] for index in range(22)]
    return board(lambda pen: pen.path(CURVE),
                 (bead(x, y, 12, INK if index % 7 else RED) for index, (x, y) in enumerate(places)),
                 (figure(f"{along(index):.0f}", places[index][0], places[index][1] + (20 if index < 21 else -20), RED)
                  for index in range(0, 22, 7)))


def baseline() -> Element:
    left, top, gap = 52, 34, 4
    verse = (("Light", 42, INK), ("through the", 20, INK), ("leaves.", 42, INK))
    lines, used, flow = [], [], 0.0
    for words, size, color in verse:
        # Each line is set where the one before leaves it, then moved down
        # until its baseline is on the next line of the rhythm.
        measured = typesetting.layout(words, font_family=kit.SANS, font_size=size)
        used.append(PLACED["baseline"](flow, measured.baseline))
        dropped = used[-1] - measured.baseline
        lines.append(text(words, left=left, top=top + dropped, font_size=size, line_height="normal", color=color))
        flow = dropped + measured.height + gap

    def guide(pen: Graphics) -> None:
        for y in range(0, 6 * 34, 34):
            pen.stroke(RED if y in used else HAIR)
            pen.stroke_width(1.5 if y in used else 1)
            pen.line(left, top + y, WIDTH - 24, top + y)

    return board(guide, lines, (figure(f"{y}", 28, top + y, RED if y in used else GREY) for y in range(0, 6 * 34, 34)))


def jittered() -> Element:
    # Thirty-five beads on a grid of six by six, each shaken up to 0.82 of
    # half a cell off its place and held inside the field.
    left, top, width, height, across, down = 24, 24, 312, 188, 6, 6
    shake = random.Random(37)
    beads, ties = [], []
    for index in range(35):
        diameter = 8 + (index % 4) * 4
        at_x, at_y = (index % across + 0.5) * width / across, (index // across + 0.5) * height / down
        x = motion.clamp(PLACED["cell"](index % across, 0.41 * shake.uniform(-1, 1), width / across), diameter / 2, width - diameter / 2)
        y = motion.clamp(PLACED["cell"](index // across, 0.41 * shake.uniform(-1, 1), height / down), diameter / 2, height - diameter / 2)
        beads.append(bead(left + x, top + y, diameter))
        ties.append((left + at_x, top + at_y, left + x, top + y))

    def length(tie: tuple) -> float:
        return hypot(tie[2] - tie[0], tie[3] - tie[1])

    longest = max(ties, key=length)

    def guide(pen: Graphics) -> None:
        for line in range(across + 1):
            pen.line(left + line * width / across, top, left + line * width / across, top + height)
            pen.line(left, top + line * height / down, left + width, top + line * height / down)

    def shaken(pen: Graphics) -> None:
        for tie in ties:
            pen.stroke(RED if tie is longest else GREY)
            pen.stroke_width(3 if tie is longest else 1)
            pen.line(*tie)

    return board(guide, beads, canvas(shaken, inset=0),
                 figure(f"{length(longest):.0f}", longest[2] - 33, longest[3] - 4, RED))


@cache
def captured_palette(words: str, look: kit.Palette) -> Element:
    """Half a board that is built once for each caption and palette it is asked for.

    The palette's colours are custom properties on it, and the title, the
    swatches and their names read those.
    """
    shown = ("foreground", "ash", "rule", "cell", "warm")
    return div(
        column(text(words, font_size=30, font_weight=700, letter_spacing=-1, line_height=1),
               p("Its title, its line and its rules read what it was handed."), gap=10),
        column((row(div(classes="swatch", background=PLACED["palette"](name)), text(f"--{name}", classes="code"), gap=8,
                    align_items="center") for name in shown), gap=5, classes="swatches"),
        classes="half", style={f"--{each.name}": getattr(look, each.name) for each in fields(look)})


def two_palettes() -> Element:
    return row(captured_palette("One sheet", kit.PALETTE), captured_palette("One sheet", INSET), classes="well")


SPECIMENS = [
    ("On a ring", "ring", radial, "Twelve labels, a twelfth of a turn apart on one ellipse."),
    ("Down a slope", "slope", diagonal, "Rows follow one axis, and each says how far it was moved."),
    ("Along a path", "path", along_path, "Equal steps along the curve, not across the board."),
    ("On baselines", "baseline", baseline, "Three lines in two sizes, each on the next line of one rhythm."),
    ("Shaken off a grid", "cell", jittered, "Each bead is tied to the middle of its cell; in red, the furthest, in px."),
    ("In a palette", "palette", two_palettes, "One function, remembered by a palette it hands down."),
]


def specimen(index: int, label: str, placed: str, picture, note: str, t: float) -> Element:
    """A board under its number, its name and the line that places things on it, faded in after the one before it."""
    return div(
        div(text(f"{index}", classes="index"), text(label, classes="heading"), text(kit.source(PLACED[placed]), classes="code far"), classes="head"),
        picture(), p(note, classes="caption"), classes="section", opacity=motion.tween(t, 0.0, 1.0, 0.45, index * 0.05))


@sketch(size=(1200, 780), capture_at=1.1)
class KitSpecimen:
    def setup(self):
        self.page = Page(*self.context.size, stylesheet=kit.PAGE_STYLESHEET + STYLESHEET)

    def draw(self):
        self.page.render(kit.page(
            div((specimen(index + 1, *each, self.context.clock.time) for index, each in enumerate(SPECIMENS)), classes="sheet"),
            title="Six ways to place a thought",
            subtitle="Where a thing stands is worked out in ordinary Python. Red is what was measured, and grey what it was "
                     "measured from.",
            footer="A page of HTML, framed by kit.page and styled by kit.PAGE_STYLESHEET",
        ))
        return self.page
