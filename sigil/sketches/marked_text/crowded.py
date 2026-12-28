"""Eight notes on six lines: where each wants to stand, and three ways to keep them off one another."""

from itertools import pairwise
from typing import NamedTuple

from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, row
from sigil.text import layout

from marked_text import marks
from marked_text.asked import small
from marked_text.marks import ASH, INK, RED, ROSE
from marked_text.passage import FACE, LAWS, TERMS, place

MEASURE, LEFT, BESIDE = 284, 152, 134           # the words, where they begin in a figure, and how wide a margin's notes are
TYPE = dict(font_family=FACE, font_size=14, line_height=1.5)
MADE = layout(LAWS, width=MEASURE, **TYPE)
SAID = [
    "Its rate, from page 63 on.", "Its laws, page 12. Misprinted in the second edition.", "Its laws, page 131. No capital in 1866.",
    "Page 63. A colon before it from 1872.", "The third chapter has “for Existence”.", "The fourth chapter, from page 80.",
    "Page 111, with the one diagram in the book.", "Page 109, and again on page 317.",
]
GAP = 5
TALL = 308
HEAD = 24                                       # room over the words for the notes that are pushed up


class Placing(NamedTuple):
    """Where each note stands from the top of the words, and on which side of them."""

    tops: list[float]
    right: list[bool]


NOTES = [marks.hand(f"{number}  {words}", 12.5, BESIDE, 1.1) for number, words in enumerate(SAID, 1)]
HIGH = [note.height for note in NOTES]
ENDS = [marks.reached(MADE, *place(term.words, LAWS))[-1] for term in TERMS]
WANTED = [end.baseline - note.lines[0].baseline for end, note in zip(ENDS, NOTES)]


def pushed(wanted: list[float], tall: list[float], gap: float) -> list[float]:
    """Each as near its line as those before it leave it."""
    tops: list[float] = []
    for want, before in zip(wanted, [None, *tall]):
        tops.append(want if before is None else max(want, tops[-1] + before + gap))
    return tops


def both(gap: float) -> Placing:
    """The first four, which are the laws, before the words, and what follows from them after."""
    side = [number > 4 for number in range(1, 9)]
    tops = [0.0] * 8
    for each in (False, True):
        here = [index for index in range(8) if side[index] is each]
        for index, top in zip(here, marks.apart([WANTED[index] for index in here], [HIGH[index] for index in here], gap)):
            tops[index] = top
    return Placing(tops, side)


ALL_RIGHT = [True] * 8
WAYS = {
    "Where each wants to be": ("top = its line", Placing(WANTED, ALL_RIGHT)),
    "Pushed down in turn": ("top = max(its line, the foot of the last)", Placing(pushed(WANTED, HIGH, GAP), ALL_RIGHT)),
    "Moved the least": ("top = apart(wanted, tall)", Placing(marks.apart(WANTED, HIGH, GAP), ALL_RIGHT)),
    "In both margins": ("apart(laws), apart(what follows)", both(GAP)),
}


def far(placing: Placing) -> list[float]:
    return [abs(top - want) for top, want in zip(placing.tops, WANTED)]


def covering(placing: Placing) -> int:
    """How many notes lie on the one before them, on their own side."""
    return sum(top + tall > after + 0.01 for side in (True, False)
               for (top, tall), (after, _) in pairwise([(top, tall) for top, tall, right in zip(placing.tops, HIGH, placing.right) if right is side]))


def figure(name: str) -> Element:
    code, placing = WAYS[name]

    def draw(pen: Graphics) -> None:
        pen.translate(LEFT if name == "In both margins" else 0, HEAD)
        if covering(placing):
            pen.no_stroke()
            pen.fill(ROSE)
            with pen.layer(blend_mode="multiply"):
                for top, note in zip(placing.tops, NOTES):
                    with pen.layer(blend_mode="multiply"):
                        pen.rect(MEASURE + 18, top, note.width + 4, note.height)
        pen.no_stroke()
        pen.fill(INK)
        pen.text(MADE, 0, MADE.baseline)
        rows: dict[int, int] = {}
        for number, (term, end, note, top, right) in enumerate(zip(TERMS, ENDS, NOTES, placing.tops, placing.right), 1):
            start, stop = place(term.words, LAWS)
            marks.key(pen, MADE, start, stop, number, 8.5)
            drop = 2 * rows.get(end.line, 0)
            rows[end.line] = rows.get(end.line, 0) + 1
            if right:
                marks.leader(pen, MADE, start, stop, MEASURE + 2, (MEASURE + 17, top + note.baseline - 3), 0.7, drop)
                marks.write(pen, note, MEASURE + 20, top + note.baseline)
            else:
                marks.write(pen, note, -LEFT, top + note.baseline)
                back(pen, end, -LEFT + note.lines[0].width + 3, top + note.baseline - 3, drop)
    return kit.figure(canvas(draw, width=MEASURE + 20 + BESIDE + (LEFT if name == "In both margins" else 0), height=TALL), label=name, code=code)


def back(pen: Graphics, end: marks.Reach, x: float, y: float, drop: float) -> None:
    """A leader to the other margin, which goes back along the white under the line."""
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(0.7)
    pen.path(marks.led([(end.right - 1, end.foot + 1.5 + drop), (-3 + drop, end.foot + 1.5 + drop)], (x, y)))


def slopes() -> Element:
    """Where each note wants to stand against where it stands, by each way: a cluster goes as one."""
    ways = list(WAYS)[1:]
    wide, between = 214, 48

    def draw(pen: Graphics) -> None:
        pen.translate(0, HEAD)
        for column, name in enumerate(ways):
            placing = WAYS[name][1]
            x = column * (wide + between)
            small(pen, name, x, TALL - HEAD - 4, INK, 12, 700)
            # With notes on both sides the dots stand between them.
            middle = x + (5 if all(placing.right) else wide / 2)
            for number, (want, top, right) in enumerate(zip(WANTED, placing.tops, placing.right), 1):
                pen.no_fill()
                pen.stroke(RED if abs(want - top) > 1 else ASH)
                pen.stroke_width(1.2)
                pen.line(middle, want, x + (wide - 21 if right else 21), top)
                pen.no_stroke()
                pen.fill(INK)
                pen.circle(middle, want, 3)
                pen.rect(x + (wide - 20 if right else 15), top, 5, HIGH[number - 1])
                small(pen, f"{number}", x + (wide - 10 if right else 2), top + 8, RED, 11, 700)
    return canvas(draw, width=3 * wide + 2 * between, height=TALL)


def counted() -> Element:
    rows = []
    for name, (_, placing) in WAYS.items():
        moved = far(placing)
        rows.append((name, f"{covering(placing)}", f"{max(moved):.0f}", f"{sum(moved):.0f}",
                     kit.meter((sum(moved) / sum(far(WAYS["Pushed down in turn"][1])),), bar=RED, track=False, width="100%")))
    return kit.table(rows, heads=("", "covered", "farthest", "together", ""), grid_template_columns="minmax(0px, 1fr) 62px 62px 62px 170px")


def section() -> list[Element]:
    crowd, down, least, two = WAYS
    wide = dict(width=LEFT + MEASURE + 20 + BESIDE, flex_shrink=0)
    return [
        kit.comparison(figure(name) for name in (crowd, down, least)),
        row(box(figure(two), **wide),
            kit.figure(slopes(), label="Eight notes, wanted and given",
                       caption="Each dot is where a note wants to begin, and each bar the note where it stands. Notes that press on one another go as one."), gap=30),
        row(kit.section("What each comes to", counted(), minor=True, note="How far the notes stand from their lines, in red. All keep their order, so no leader crosses another.", **wide),
            kit.section("How they are moved apart", kit.listing(kit.source(marks.apart), marked=("mean",)), minor=True,
                        note="Two that press become one block, at the mean of what they want.", flex_grow=1), gap=30, align_items="flex-start"),
    ]
