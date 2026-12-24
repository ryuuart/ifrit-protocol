"""Six ways to place a thought: six arrangements on one specimen sheet.

Each specimen is a small board of elements whose places a few lines of
Python work out: on a ring, down an oblique axis, at equal steps along a
curve, on a rhythm of baselines, on a shaken grid. The sixth is a
function remembered by its arguments, one of which is a palette it hands
to its subtree as custom properties.

EDIT THESE FIRST
  radial(), diagonal(), along_path(), baseline(), jittered() — the boards.
  CURVE — the contour the beads of the third board follow.
  INSET — the palette the sixth board is remembered by.
"""

import random
from dataclasses import replace
from functools import cache
from math import ceil, cos, pi, radians, sin, tan, tau

from sigil import Path, kit, motion, sketch
from sigil import text as typesetting
from sigil.page import Element, Page, canvas, column, div, row, text
from sigil.compositor import solid, stack

WIDTH, HEIGHT = 352, 214
TEAL, RUST, GOLD = "#356c69", "#bd704c", "#bd994f"
PAPER = "#e8e3d7"
CURVE = Path.from_svg("M 26 160 C 94 -13, 226 231, 328 51")
INSET = replace(kit.PALETTE, foreground="#e9efda", figure="#dab26a", rule="#84a493", cell="#254a48")

# A well is the surface a specimen is shown on. A board is a well whose
# children each stand where their own left and top put them.
STYLESHEET = f"""
.well {{ position: relative; width: {WIDTH}px; height: {HEIGHT}px; overflow: hidden; border-radius: 6px; }}
.board > * {{ position: absolute; }}
.centred {{ display: flex; align-items: center; justify-content: center; }}
"""


def board(*children) -> Element:
    return div(*children, classes="well board", background=PAPER)


def bead(index: int, x: float, y: float, diameter: float = 12) -> Element:
    """A dot centred on a point, in a colour its place in the run decides."""
    colors = (TEAL, TEAL, TEAL, RUST, GOLD)
    return div(left=x - diameter / 2, top=y - diameter / 2, width=diameter, height=diameter,
               border_radius=diameter / 2, background=colors[index % len(colors)])


def radial() -> Element:
    # Twelve places on the ellipse 0.71 of the way from the board's centre
    # to its edges, the first at twelve o'clock.
    numbers = []
    for index in range(12):
        angle = tau * index / 12 - pi / 2
        x = WIDTH / 2 * (1 + 0.71 * cos(angle))
        y = HEIGHT / 2 * (1 + 0.71 * sin(angle))
        numbers.append(div(f"{index + 1:02}", classes="centred", left=x - 12, top=y - 12, width=24, height=24,
                           font_size=10, color=TEAL))
    orbit = div(left=WIDTH / 2 - 73, top=HEIGHT / 2 - 73, width=146, height=146, border_radius="50%",
                border="0.8px solid #b9bead")
    core = div("360°", classes="centred", inset=0, font_size=27, color=TEAL)
    return board(orbit, numbers, core)


def diagonal() -> Element:
    # Rows stacked 30 apart, each moved along a line leaning 14 degrees
    # from upright, so the run steps to the left as it goes down.
    left, top, lean = 62, 29, tan(radians(-14))
    words = ("ORIGIN", "MEASURE", "OFFSET", "REPEAT", "RESOLVE")
    last = (len(words) - 1) * 30
    return board(
        row(div(width=4, height=19, background=RUST), text(word, font_size=11, color="#f7f1e5"),
            left=left + lean * (index * 30 - last), top=top + index * 30, width=194, height=22, gap=12,
            align_items="center", background=TEAL)
        for index, word in enumerate(words)
    )


def along_path() -> Element:
    def guide(graphics) -> None:
        graphics.no_fill()
        graphics.stroke("#a5b4a2")
        graphics.stroke_width(1.2)
        graphics.path(CURVE)

    # Twenty-two beads at equal distances along the curve, both ends included.
    length = CURVE.length()
    return board(canvas(guide, inset=0),
                 (bead(index, *CURVE.point_at_length(length * index / 21)[:2]) for index in range(22)))


def baseline() -> Element:
    left, top, rhythm, gap = 28, 28, 28, 4
    verse = (("Light", 30, TEAL), ("through the", 16, "#72766c"), ("leaves.", 29, RUST))
    guides = [div(left=left, top=top + rhythm * line - 1, width=296, height=1, background="#c4c6b6")
              for line in range(1, 6)]
    lines, flow = [], 0.0
    for words, size, color in verse:
        # Each line is set where the one before leaves it, then moved down
        # until its baseline is on the next line of the rhythm.
        measured = typesetting.layout(words, font_family=kit.SANS, font_size=size)
        dropped = rhythm * ceil((flow + measured.baseline) / rhythm - 1e-4) - measured.baseline
        lines.append(text(words, left=left, top=top + dropped, font_size=size, line_height="normal", color=color))
        flow = dropped + measured.height + gap
    return board(guides, lines)


def jittered() -> Element:
    # Thirty-five beads on a grid of six by six, each shaken up to 0.82 of
    # half a cell off its place and held inside the field.
    left, top, width, height, across, down = 25, 25, 302, 164, 6, 6
    shake = random.Random(37)
    beads = []
    for index in range(35):
        diameter = 8 + (index % 4) * 4
        x = (index % across + 0.5 + 0.41 * shake.uniform(-1, 1)) * width / across
        y = (index // across + 0.5 + 0.41 * shake.uniform(-1, 1)) * height / down
        beads.append(bead(index, left + motion.clamp(x, diameter / 2, width - diameter / 2),
                          top + motion.clamp(y, diameter / 2, height - diameter / 2), diameter))
    return board(beads)


@cache
def captured_palette(words: str, look: kit.Palette) -> Element:
    """A well that is built once for each caption and palette it is asked for.

    The palette's colours are custom properties on the well, and the
    swatches and the caption under them read those by name.
    """
    swatches = row((div(width=72, height=84, border_radius=3, background=f"var({name})")
                    for name in ("--ink", "--figure", "--rule")), gap=10)
    return div(
        column(swatches, text(words, font_size=11, color="var(--ink)"), gap=18),
        classes="well centred", background="var(--cell)",
        style={"--ink": look.foreground, "--figure": look.figure, "--rule": look.rule, "--cell": look.cell},
    )


def specimen(picture: Element, index: int, label: str, note: str, t: float) -> Element:
    """A well under its label and over its note, faded in a little after the one before it."""
    return column(
        text(f"{index:02} / {label}", classes="label", margin_bottom=10),
        picture,
        text(note, classes="caption", margin_top=4),
        opacity=motion.tween(t, 0.0, 1.0, 0.45, index * 0.05),
    )


def sheet(t: float) -> Element:
    first = row(
        specimen(radial(), 1, "Radial", "Twelve labels share one ring.", t),
        specimen(diagonal(), 2, "Diagonal", "Measured rows follow a single oblique axis.", t),
        specimen(along_path(), 3, "Along a path", "Equal arc-length steps along a cubic contour.", t),
        gap=20,
    )
    second = row(
        specimen(baseline(), 4, "Baseline grid", "Different type sizes land on the same rhythm.", t),
        specimen(jittered(), 5, "Jittered", "A seeded field keeps every specimen inside its cell.", t),
        specimen(captured_palette("A theme carried in a key", INSET), 6, "Custom properties",
                 "Its key holds a theme the function sets as properties.", t),
        gap=20,
    )
    return kit.page(
        column(first, second, gap=30),
        title="Six ways to place a thought",
        subtitle="Arrangement by arithmetic · inherited theme · ordinary Python",
        footer="Six arrangements / one inherited sheet",
    )


@sketch(size=(1200, 760), capture_at=1.1)
class KitSpecimen:
    def setup(self):
        self.page = Page(*self.context.size, stylesheet=kit.PAGE_STYLESHEET + STYLESHEET)

    def draw(self):
        self.page.render(sheet(self.context.clock.time))
        return stack(solid(kit.PALETTE.background), self.page)
