"""Six ways to place a thought: six arrangements on one specimen sheet, each with the lines it was worked out by.

Each specimen is a small board of elements whose places a few lines of
Python work out: on a ring, down an oblique axis, at equal steps along a
curve, on a rhythm of baselines, on a shaken grid. A drawing under each
shows what it was measured from, and red is the measure itself. The sixth is a
function remembered by its arguments, one of which is a palette it hands
to its subtree as custom properties.

EDIT THESE FIRST
  radial(), diagonal(), along_path(), baseline(), jittered() — the boards.
  CURVE — the contour the beads of the third board follow.
  INSET — the palette the sixth board is remembered by, beside the sheet's own.
"""

import random
from dataclasses import fields
from functools import cache
from math import ceil, cos, pi, radians, sin, tan, tau

from sigil import Graphics, Path, kit, motion, sketch
from sigil import text as typesetting
from sigil.page import Element, Page, canvas, column, div, p, row, text

WIDTH, HEIGHT = 360, 236
INK, RED, GREY, HAIR, FIELD = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "sky", "cell"))
CURVE = Path.from_svg("M 28 182 C 96 9, 228 253, 332 73")
INSET = kit.DARK

# A board is a well whose children each stand where their own left and top put them.
STYLESHEET = f"""
.sheet {{ display: grid; grid-template-columns: repeat(3, {WIDTH}px); gap: 32px 20px; }}
.specimen {{ display: flex; flex-direction: column; gap: 6px; }}
.specimen > .head {{ padding-top: 8px; border-top: 3px solid var(--foreground); align-items: center; }}
.well {{ position: relative; height: {HEIGHT}px; overflow: hidden; }}
.board > * {{ position: absolute; }}
.centred {{ display: flex; align-items: center; justify-content: center; }}
.half {{ flex: 1; padding: 14px; display: flex; flex-direction: column; justify-content: space-between;
         background: var(--background); color: var(--foreground); border: 1px solid var(--rule); }}
.swatch {{ width: 34px; height: 13px; }}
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
              for angle in (tau * index / 12 - pi / 2 for index in range(12))]

    def guide(pen: Graphics) -> None:
        pen.ellipse(WIDTH / 2, HEIGHT / 2, 0.78 * WIDTH / 2, 0.78 * HEIGHT / 2)
        for x, y in places:
            pen.line(WIDTH / 2, HEIGHT / 2, x, y)
        pen.stroke(RED)
        pen.stroke_width(1.5)
        for x, y in places[:2]:
            pen.line(WIDTH / 2, HEIGHT / 2, x, y)

    return board(guide, (figure(f"{index + 1:02}", x, y, INK) for index, (x, y) in enumerate(places)),
                 div("30°", classes="centred number minor", left=WIDTH / 2 - 34, top=HEIGHT / 2 - 22, width=68, height=44,
                     background=FIELD))


def diagonal() -> Element:
    # Rows stacked 36 apart, each moved along a line leaning 14 degrees
    # from upright, so the run steps to the left as it goes down.
    left, top, step, lean = 74, 36, 36, tan(radians(-14))
    words = ("ORIGIN", "MEASURE", "OFFSET", "REPEAT", "RESOLVE")
    last = (len(words) - 1) * step

    def guide(pen: Graphics) -> None:
        foot = left - lean * (HEIGHT - top - last)
        pen.line(left, 0, left, HEIGHT)
        pen.stroke(RED)
        pen.stroke_width(1.5)
        pen.line(left + lean * (HEIGHT - top - last), HEIGHT, left - lean * (last + top), 0)

    return board(
        guide,
        (row(text(word), text(f"{-lean * (last - index * step):.1f}", color=HAIR), classes="output",
             left=left + lean * (index * step - last), top=top + index * step, width=212, height=24, padding=(0, 10),
             align_items="center", justify_content="space-between", background=INK, color=kit.PALETTE.background)
         for index, word in enumerate(words)),
        figure("14°", left - 22, 16, RED))


def along_path() -> Element:
    # Twenty-two beads at equal distances along the curve, both ends included.
    length = CURVE.length()
    places = [CURVE.point_at_length(length * index / 21)[:2] for index in range(22)]
    return board(lambda pen: pen.path(CURVE),
                 (bead(x, y, 12, INK if index % 7 else RED) for index, (x, y) in enumerate(places)),
                 (figure(f"{length * index / 21:.0f}", places[index][0], places[index][1] + (20 if index < 21 else -20), RED)
                  for index in range(0, 22, 7)))


def baseline() -> Element:
    left, top, rhythm, gap = 52, 34, 34, 4
    verse = (("Light", 42, INK), ("through the", 20, INK), ("leaves.", 42, INK))
    lines, flow = [], 0.0
    for words, size, color in verse:
        # Each line is set where the one before leaves it, then moved down
        # until its baseline is on the next line of the rhythm.
        measured = typesetting.layout(words, font_family=kit.SANS, font_size=size)
        dropped = rhythm * ceil((flow + measured.baseline) / rhythm - 1e-4) - measured.baseline
        lines.append(text(words, left=left, top=top + dropped, font_size=size, line_height="normal", color=color))
        flow = dropped + measured.height + gap

    def guide(pen: Graphics) -> None:
        pen.stroke(RED)
        for line in range(6):
            pen.line(left, top + rhythm * line, WIDTH - 24, top + rhythm * line)

    return board(guide, lines, (figure(f"{rhythm * line}", 28, top + rhythm * line, RED) for line in range(6)))


def jittered() -> Element:
    # Thirty-five beads on a grid of six by six, each shaken up to 0.82 of
    # half a cell off its place and held inside the field.
    left, top, width, height, across, down = 24, 24, 312, 188, 6, 6
    shake = random.Random(37)
    beads, ties = [], []
    for index in range(35):
        diameter = 8 + (index % 4) * 4
        at_x, at_y = (index % across + 0.5) * width / across, (index // across + 0.5) * height / down
        x = motion.clamp(at_x + 0.41 * shake.uniform(-1, 1) * width / across, diameter / 2, width - diameter / 2)
        y = motion.clamp(at_y + 0.41 * shake.uniform(-1, 1) * height / down, diameter / 2, height - diameter / 2)
        beads.append(bead(left + x, top + y, diameter))
        ties.append((left + at_x, top + at_y, left + x, top + y))

    def guide(pen: Graphics) -> None:
        for line in range(across + 1):
            pen.line(left + line * width / across, top, left + line * width / across, top + height)
            pen.line(left, top + line * height / down, left + width, top + line * height / down)

    def shaken(pen: Graphics) -> None:
        pen.stroke(RED)
        pen.stroke_width(1.5)
        for tie in ties:
            pen.line(*tie)

    return board(guide, beads, canvas(shaken, inset=0))


@cache
def captured_palette(words: str, look: kit.Palette) -> Element:
    """Half a board that is built once for each caption and palette it is asked for.

    The palette's colours are custom properties on it, and the title, the
    swatches and their names read those.
    """
    shown = ("foreground", "ash", "rule", "cell", "warm")
    return div(
        text(words, font_size=30, font_weight=700, letter_spacing=-1, line_height=1),
        column((row(div(classes="swatch", background=f"var(--{name})"), text(f"--{name}", classes="code"), gap=8,
                    align_items="center") for name in shown), gap=5),
        classes="half", style={f"--{each.name}": getattr(look, each.name) for each in fields(look)})


def two_palettes() -> Element:
    return row(captured_palette("One sheet", kit.PALETTE), captured_palette("One sheet", INSET), classes="well")


SPECIMENS = [
    ("On a ring", "cos(tau * index / 12 - pi / 2)", radial, "Twelve labels, a twelfth of a turn apart on one ellipse."),
    ("Down a slope", "left + tan(radians(-14)) * y", diagonal, "Rows follow one axis, and each says how far it was moved."),
    ("Along a path", "point_at_length(length * i / 21)", along_path, "Equal steps along the curve, not across the board."),
    ("On baselines", "34 * ceil((y + baseline) / 34)", baseline, "Three lines in two sizes stand on one rhythm."),
    ("Shaken off a grid", "(column + 0.5 + shake) * 52", jittered, "In red, how far each bead lies from the middle of its cell."),
    ("In a palette", 'background="var(--warm)"', two_palettes, "One function, remembered by a palette it hands down."),
]


def specimen(index: int, label: str, code: str, picture, note: str, t: float) -> Element:
    """A board under its number, its name and the line that places things on it, faded in after the one before it."""
    return div(
        div(text(f"{index}", classes="index"), text(label, classes="heading"), text(code, classes="code far"), classes="head"),
        picture(), p(note, classes="caption"), classes="specimen", opacity=motion.tween(t, 0.0, 1.0, 0.45, index * 0.05))


@sketch(size=(1200, 780), capture_at=1.1)
class KitSpecimen:
    def setup(self):
        self.page = Page(*self.context.size, stylesheet=kit.PAGE_STYLESHEET + STYLESHEET + ".header { border: 0; }")

    def draw(self):
        self.page.render(kit.page(
            div((specimen(index + 1, *each, self.context.clock.time) for index, each in enumerate(SPECIMENS)), classes="sheet"),
            title="Six ways to place a thought",
            subtitle="Where a thing stands is worked out in ordinary Python. Red is what was measured, and grey what it was "
                     "measured from.",
            footer="A page of HTML, framed by kit.page and styled by kit.PAGE_STYLESHEET",
        ))
        return self.page
