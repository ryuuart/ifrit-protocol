"""What takes no room in a text and what makes it: three notes put five ways, a block three ways, and a box in the line by its
height and its drop.

Every depth here is read from the text once it is set. Rose is the room that was made in it.
"""

from collections.abc import Callable
from functools import cache
from typing import NamedTuple

from sigil import Graphics, Path, kit, shapes
from sigil.elements import Element, box, canvas, row, text
from sigil.plot import dimension, label, plot
from sigil.text import InlineBox, TextLayout, layout

from marked_text import frond, marks
from marked_text.asked import small
from marked_text.marks import ASH, INK, PAPER, RED, ROSE
from marked_text.passage import FACE, LAST, place

WORDS = LAST[LAST.index("having been"):]
NOTES = {"breathed": "by the Creator", "into one": "see page 484", "evolved": "only here"}
MEASURE = 176                                   # the width all of these are set to
TYPE = dict(font_family=FACE, font_size=13.5, line_height=1.45)
SLOT = "\ufffc"
BAND = 12                                       # the room kept by every line, where it is kept by all
SLIP, SLIP_DROP = 22, 7                         # how tall the slip is that stands in a line, and how far it hangs under the baseline
CUT = (40, 36, 8)                               # the block that is set in the line: its width, its height and its drop

LINE = layout("x", **TYPE)
ASK = LINE.height
OVER, UNDER = LINE.baseline, ASK - LINE.baseline         # how far a line of type alone reaches, its leading in that


class Setting(NamedTuple):
    """The words as they were set one way, the room made in them, and what is drawn with them."""

    made: TextLayout
    room: list[tuple[float, float]]
    draw: Callable[[Graphics], None]

    @property
    def lines(self) -> int:
        return len(self.made.lines)

    @property
    def added(self) -> float:
        return sum(deep for _, deep in self.room)


def opened(made: TextLayout, over: float = OVER, under: float = UNDER) -> list[tuple[float, float]]:
    """The strips by which a line is deeper than its type asks, over the letters and under them."""
    strips = []
    for line in made.lines:
        for top, foot in ((line.top, line.baseline - over), (line.baseline + under, line.bottom)):
            if foot - top > 0.01:
                # What is left under one line and over the next is one strip.
                top = strips.pop()[0] if strips and top - sum(strips[-1]) < 0.01 else top
                strips.append((top, foot - top))
    return strips


def noted(size: float) -> list[tuple[str, TextLayout]]:
    return [(phrase, marks.hand(words, size)) for phrase, words in NOTES.items()]


def in_the_margin() -> Setting:
    made = layout(WORDS, width=MEASURE, **TYPE)

    def draw(pen: Graphics) -> None:
        for phrase, said in noted(11.5):
            last = marks.reached(made, *place(phrase, WORDS))[-1]
            marks.lead(pen, marks.leader(made, *place(phrase, WORDS), MEASURE - 4, (MEASURE + 8, last.baseline - 3)), 0.7)
            marks.write(pen, said, MEASURE + 11, last.baseline)
    return Setting(made, [], draw)


def between_the_lines() -> Setting:
    made = layout(WORDS, width=MEASURE, **TYPE)
    return Setting(made, [], lambda pen: over_the_words(pen, made, lambda last: last.top + 0.8, 8.5))


def over_the_words(pen: Graphics, made: TextLayout, baseline: Callable[[marks.Reach], float], size: float) -> None:
    for phrase, said in noted(size):
        last = marks.reached(made, *place(phrase, WORDS))[-1]
        marks.write(pen, said, max(0, min(last.right - 0.6 * said.width, MEASURE - said.width)), baseline(last))


def in_a_band(before: float, after: float) -> Setting:
    made = layout(WORDS, width=MEASURE, line_margin=(before, after), **TYPE)
    room = [(line.top - before, before) for line in made.lines if before] + [(line.bottom, after) for line in made.lines[:-1] if after]

    def baseline(last: marks.Reach) -> float:
        line = made.lines[last.line]
        return line.top - 3 if before else line.bottom + 8.5
    return Setting(made, room, lambda pen: over_the_words(pen, made, baseline, 11))


def in_the_line() -> Setting:
    words = WORDS
    for phrase in NOTES:
        words = words.replace(phrase, f"{phrase} {SLOT}", 1)
    said = [said for _, said in noted(12.5)]
    made = layout(words, width=MEASURE, inline_boxes=[InlineBox(each.width + 10, SLIP, vertical_align=-SLIP_DROP) for each in said], **TYPE)

    def draw(pen: Graphics) -> None:
        for slip, each in zip(made.inline_boxes, said):
            pen.fill(PAPER)
            pen.stroke(RED)
            pen.stroke_width(1)
            pen.rect(slip.x + 0.5, slip.y + 0.5, slip.width - 1, slip.height - 1)
            marks.write(pen, each, slip.x + 5, slip.y + SLIP - SLIP_DROP)
    return Setting(made, opened(made), draw)


# -- One block, three ways to make room for it -------------------------


HEAD = frond.frond((0, 0), 1000, 0.24, 0.05, bend=-0.5, reach=0.1)
#: The room of its coil, from where the stem begins to turn.
HEAD_BOX = Path.polygon(HEAD.stem[HEAD.stem.shape[0] // 4:].tolist()).bounds()


def block(pen: Graphics, x: float, y: float, width: float, height: float) -> None:
    """A wood block as a printer sets it among type: the head of a frond, left white in the ink."""
    pen.no_stroke()
    pen.fill(INK)
    pen.rect(x, y, width, height)
    with pen.state(), pen.layer(clip=shapes.xywh(x, y, width, height)):
        left, top, wide, tall = HEAD_BOX
        size = 0.8 * min(width / wide, height / tall)
        pen.translate(x + 0.52 * width, y + 0.52 * height)
        pen.scale(size)
        pen.translate(-left - wide / 2, -top - tall / 2)
        frond.draw(pen, HEAD, PAPER)


def with_the_block(width: float, height: float, drop: float, **more) -> Setting:
    style = TYPE | more
    made = layout(WORDS.replace("breathed", f"breathed {SLOT}", 1), width=MEASURE, inline_boxes=[InlineBox(width, height, vertical_align=-drop)], **style)
    [slot] = made.inline_boxes
    return Setting(made, opened(made), lambda pen: block(pen, *slot[2:]))


DEEP = max(OVER, CUT[1] - CUT[2]) + max(UNDER, CUT[2])
WAYS = [
    ("In the margin", "no room", "It takes none, and no line knows of it.", in_the_margin()),
    ("Between the lines", "no room", f"The leading is {ASK - layout('x', font_family=FACE, font_size=13.5).height:.1f}, so a note of 8.5 runs into the letters.", in_the_margin()._replace(draw=between_the_lines().draw)),
    ("A band before", f"line_margin=({BAND}, 0)", "Over every line, the first among them.", in_a_band(BAND, 0)),
    ("A band after", f"line_margin=(0, {BAND})", "Under every line that another follows. A note under the last hangs out.", in_a_band(0, BAND)),
    ("A slip in the line", f"InlineBox(width, {SLIP})", "In the lines that hold one, and no other.", in_the_line()),
]
BLOCKS = [
    ("Its own line", "InlineBox(40, 36)", "The line it stands in is opened, and the rest are as they were.", with_the_block(*CUT)),
    ("Whole lines", f'line_height_step="{ASK:.1f}px"', "Its line is as deep as two, so all after it stand level with the next column’s.", with_the_block(*CUT, line_height_step=f"{ASK}px")),
    ("Every line", f'line_height="{DEEP:.0f}px"', "What a height stated for the text does. The line of the block is deeper still, by the leading under its letters.", with_the_block(*CUT, line_height=f"{DEEP:.0f}px")),
]


def drawn(setting: Setting, ruled: bool, under: float) -> Element:
    def draw(pen: Graphics) -> None:
        pen.no_stroke()
        pen.fill(ROSE)
        for top, deep in setting.room:
            pen.rect(0, top, MEASURE, deep)
        if ruled:
            pen.fill(RED)
            for number in range(1, round(setting.made.height / ASK) + 1):
                pen.rect(MEASURE + 6, number * ASK, 12, 0.8)
        pen.fill(INK)
        pen.text(setting.made, 0, setting.made.baseline)
        setting.draw(pen)
        pen.no_stroke()
        pen.fill(INK)
        pen.rect(MEASURE - 22, setting.made.height + 3, 22, 1.5)
    return canvas(draw, width=256, height=setting.made.height + under)


def shown(index: int) -> Element:
    """One of the eight, with how deep it is close under it, so that the end of each is where its depth is read."""
    name, code, said, setting = (WAYS + BLOCKS)[index]
    return kit.figure(drawn(setting, name == "Whole lines", 16 if name == "A band after" else 6),
                      box(kit.numeral(f"{setting.made.height:.1f}", "deep", minor=True, font_size=26), text(code, classes="code"), gap=4),
                      index=f"{index + 1}", label=name, caption=said)


def sums() -> Element:
    deepest = max(way[3].made.height for way in WAYS + BLOCKS)
    rows = []
    for index, (name, _, _, setting) in enumerate(WAYS + BLOCKS, 1):
        type_ = setting.made.height - setting.added
        rows.append((kit.tag(index, name), f"{setting.lines} × {type_ / setting.lines:.1f}", f"{setting.added:.1f}", f"{setting.made.height:.1f}",
                     kit.meter((type_ / deepest, setting.added / deepest), bar=(INK, RED), track=False, width="100%")))
    return kit.table(rows, heads=("", "lines", "room", "deep", ""), marked=max(range(len(rows)), key=lambda at: (WAYS + BLOCKS)[at][3].added),
                     grid_template_columns="minmax(0px, 1fr) 70px 46px 50px 170px")


# -- A box in the line, large ------------------------------------------


NATURAL = dict(font_family=FACE, font_size=14)
PLAIN = layout("x", **NATURAL)
ASCENT, DESCENT = PLAIN.baseline, PLAIN.height - PLAIN.baseline


def enlarged() -> Element:
    """Two lines, one with the block in it and one without, and what the depth of either is made of."""
    width, height, drop = CUT
    size, left, top = 4.9, 118, 26
    made = layout(f"originally breathed {SLOT}\ninto a few forms or into", inline_boxes=[InlineBox(width, height, vertical_align=-drop)], **NATURAL)
    [slot] = made.inline_boxes
    first, second = made.lines
    wide = max(line.width for line in made.lines) + 2
    room = opened(made, ASCENT, DESCENT)

    def lines(pen: Graphics, field) -> None:
        pen.translate(field.x(0), field.y(0))
        pen.scale(size)
        pen.no_stroke()
        pen.fill(PAPER)
        pen.rect(0, 0, wide, made.height)
        pen.fill(ROSE)
        for y, deep in room:
            pen.rect(0, y, wide, deep)
        pen.fill(INK)
        pen.text(made, 0, made.baseline)
        block(pen, *slot[2:])
        pen.fill(RED)
        for line in (first, second):
            pen.rect(0, line.baseline, wide, 0.9 / size)

    said = dict(font_size=15, font_weight=500)
    marks_ = []
    for name, start, end, color in [("height − drop", first.top, first.baseline, INK), ("drop", first.baseline, first.bottom, INK),
                                    ("ascent", second.top, second.baseline, INK), ("descent", second.baseline, second.bottom, INK)]:
        marks_ += [dimension(f"{end - start:.1f}", (0, start), (0, end), anchor="left", offset=12, color=color, **said),
                   label(name, 0, (start + end) / 2, text_align="right", offset=(-62, 2), color=ASH, font_size=11)]
    for (start, deep), name in zip(room, ("room over the type", "room under it")):
        marks_ += [dimension(f"{deep:.1f}", (wide, start), (wide, start + deep), anchor="right", offset=12, color=RED, **said),
                   label(name, wide, start + deep / 2, text_align="left", offset=(58, 2), color=RED, font_size=11)]
    return kit.well(plot(lines, marks_, origin=(left + 20, top), unit=size), height=made.height * size + 2 * top, place="stretch", padding=0, flex_grow=1)


def summed() -> Element:
    """The rule both depths come from, with the numbers of the two lines in it."""
    width, height, drop = CUT
    def one(deep: float, name: str, *parts: tuple[str, float, float]) -> Element:
        return box(kit.numeral(f"{deep:.1f}", name, minor=True, font_size=30),
                   [row(text(f"max({asked}, {type_:.1f})", classes="code"), text(f"{max(value, type_):.1f}", font_size=13, font_weight=700, color=RED if value > type_ else INK),
                        justify_content="space-between") for asked, value, type_ in parts], gap=5)
    return box(one(height, "with the block", (f"{height} − {drop}", height - drop, ASCENT), (f"{drop}", drop, DESCENT)),
               one(ASCENT + DESCENT, "without", ("0", 0, ASCENT), ("0", 0, DESCENT)),
               text("A line is as deep as the farthest that anything in it reaches over the baseline, and the farthest that anything reaches under it. "
                    "The two are found apart, so a block no taller than the line can still open it.", classes="caption"), gap=22, width=262, flex_shrink=0)


# -- Height by drop ----------------------------------------------------

HEIGHTS = (12, 20, 28, 36)
DROPS = (-12, -6, 0, 4, 8, 12, 16, 22)


@cache
def tried(height: float, drop: float) -> TextLayout:
    return layout(f"one {SLOT} form", inline_boxes=[InlineBox(24, height, vertical_align=-drop)], **TYPE)


def grid() -> Element:
    def cell(height: float, drop: float) -> Element:
        made = tried(height, drop)
        deep = made.height
        costs = deep - ASK > 0.05

        def draw(pen: Graphics) -> None:
            pen.no_stroke()
            pen.fill(PAPER)
            pen.rect(0, 0, 92, deep)
            pen.fill(ROSE)
            for top, more in opened(made):
                pen.rect(0, top, 92, more)
            pen.fill(INK)
            pen.text(made, 6, made.baseline)
            [slot] = made.inline_boxes
            block(pen, slot.x + 6, slot.y, slot.width, slot.height)
            pen.fill(RED)
            pen.rect(0, made.baseline, 92, 0.7)
            small(pen, f"{deep:.1f}", 98, made.baseline, RED if costs else INK, 11, 700)
        return canvas(draw, width=128, height=max(tried(height, each).height for each in DROPS) + 4)
    return kit.table([(text(f"{height} high", font_size=12), *(cell(height, drop) for drop in DROPS)) for height in HEIGHTS],
                     heads=("", *(f"drop {drop}".replace("-", "−") for drop in DROPS)), left=range(1, len(DROPS) + 1), grid_template_columns=f"58px repeat({len(DROPS)}, minmax(0px, 1fr))")


def by_drop() -> Element:
    return kit.chart({f"{height} high": lambda drop, height=height: tried(height, round(drop, 2)).height for height in (20, 36)},
                     *(label(f"{tried(height, drop).height:.1f}", drop, tried(height, drop).height, background=RED if height == 36 else INK, color=PAPER, padding=(2, 5), font_weight=700)
                       for height in (20, 36) for drop in (-6, 4, 16)),
                     x=(-10, 24), y=(16, 53), marked="36 high", names_at=11, x_ticks={-6: "−6", 0: "0", 4: "4", 10: "10", 16: "16", 24: "drop 24"}, y_ticks=(ASK, 28, 36, 44), y_tick_format=".1f", height=190)


def section() -> list[Element]:
    column = lambda *children: box(*children, gap=26, flex_basis=0, flex_grow=1)
    return [
        row(box(row(column(shown(0)), column(shown(1)), gap=20, align_items="flex-start"),
                kit.section("What each comes to", sums(), note="Its type in ink, the room made in red.", minor=True),
                kit.section("The depth of a line by the drop of its block", by_drop(), minor=True, note=f"More is asked under it only past {UNDER:.1f}."),
                gap=26, width=532, flex_shrink=0),
            column(shown(2), shown(5)), column(shown(3), shown(6)), column(shown(4), shown(7)), gap=20, align_items="flex-start"),
        kit.section("A block in the line, large", row(enlarged(), summed(), gap=30), minor=True,
                    note="The first line holds a block 40 wide and 36 high, let down by 8. The second holds none, and is as deep as its letters.", code="InlineBox(40, 36, vertical_align=-8)"),
        kit.section("Its height by its drop", grid(), minor=True, code="InlineBox(24, height, vertical_align=-drop)",
                    note=f"Beside each, how deep its line is: in ink where the block costs nothing over the {ASK:.1f} of the type and its leading. The hairline is the baseline."),
    ]
