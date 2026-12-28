"""Eight notes on six lines: where each wants to stand, three ways to keep them off one another, and whether their leaders cross."""

from itertools import pairwise
from typing import NamedTuple

from sigil import Graphics, Path, brush, kit, paths, shapes
from sigil.elements import Element, box, canvas, row
from sigil.text import layout

from marked_text import marks
from marked_text.asked import small
from marked_text.marks import ASH, INK, PAPER, RED
from marked_text.passage import FACE, LAWS, TERMS, place

MEASURE, LEFT, BESIDE = 284, 152, 134           # the words, where they begin in a figure, and how wide a margin's notes are
TYPE = dict(font_family=FACE, font_size=14, line_height=1.5)
MADE = layout(LAWS, width=MEASURE, **TYPE)
SAID = [
    "Its rate, from page 63 on.", "Its laws, page 12. Misprinted in the second edition.", "Its laws, page 131. No capital in 1866.",
    "Page 63. A colon before it from 1872.", "The third chapter has “for Existence”.", "The fourth chapter, from page 80.",
    "Page 111. The one diagram in the book is drawn for it.", "Page 109, and again on page 317.",
]
GAP = 5
TALL = 308                                      # room for where they stand by the three ways, side by side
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


def nearer(gap: float) -> Placing:
    """Each on the side it has the shorter way to: from its first letter to the left edge, or from its last to the right."""
    side = [min(piece.left for piece in marks.reached(MADE, *place(term.words, LAWS))) > MEASURE - end.right for term, end in zip(TERMS, ENDS)]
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
    "In the nearer margin": ("apart(those at the left), apart(those at the right)", nearer(GAP)),
}


def far(placing: Placing) -> list[float]:
    return [abs(top - want) for top, want in zip(placing.tops, WANTED)]


def covering(placing: Placing) -> int:
    """How many notes lie on the one before them, on their own side."""
    return sum(top + tall > after + 0.01 for side in (True, False)
               for (top, tall), (after, _) in pairwise([(top, tall) for top, tall, right in zip(placing.tops, HIGH, placing.right) if right is side]))


def shifts(placing: Placing) -> list[float]:
    """How far to the right each note is put, so that the number of one that is covered by the next is still seen."""
    return [12.0 if number and covering(placing) and abs(top - placing.tops[number - 1]) < 1 else 0.0 for number, top in enumerate(placing.tops)]


def leaders(placing: Placing, over: bool = True) -> list[marks.Leader]:
    """The way from every phrase to its note where it stands, by the white over the lines or by that under them."""
    ways = []
    for index, (term, end, note, top, right, shift) in enumerate(zip(TERMS, ENDS, NOTES, placing.tops, placing.right, shifts(placing))):
        phrase, y = place(term.words, LAWS), top + note.baseline - 3
        on_line = [other for other in range(8) if ENDS[other].line == end.line and placing.right[other]]
        # Of those that leave one line the first runs highest over it, or nearest to it under it.
        level = 2.2 * (sum(other > index for other in on_line) if over else sum(other < index for other in on_line))
        ways.append(marks.leader(MADE, *phrase, MEASURE + 2, (MEASURE + 17, y), level, over, clear=5) if right
                    else marks.leader_back(MADE, *phrase, (-LEFT + note.lines[0].width + 3, y)))
    return ways


def figure(name: str) -> Element:
    code, placing = WAYS[name]
    two = not all(placing.right)
    tall = HEAD + max(MADE.height, *(top + note.height for top, note in zip(placing.tops, NOTES))) + 4

    def draw(pen: Graphics) -> None:
        pen.translate(LEFT if two else 0, HEAD)
        pen.no_stroke()
        pen.fill(INK)
        pen.text(MADE, 0, MADE.baseline)
        for number, term in enumerate(TERMS, 1):
            marks.key(pen, MADE, *place(term.words, LAWS), number, 8.5)
        for way in leaders(placing):
            marks.lead(pen, way, 0.7)
        slips = [shapes.xywh(MEASURE + 18 + shift, top, note.width + 4, note.height) for top, note, shift in zip(placing.tops, NOTES, shifts(placing))]
        for index, (note, top, right, shift) in enumerate(zip(NOTES, placing.tops, placing.right, shifts(placing))):
            if covering(placing):
                slip(pen, slips[index], slips[:index])
            marks.write(pen, note, MEASURE + 20 + shift if right else -LEFT, top + note.baseline)
    return kit.figure(canvas(draw, width=MEASURE + 20 + BESIDE + (LEFT if two else 0), height=tall), label=name, code=code)


def slip(pen: Graphics, here: Path, under: list[Path]) -> None:
    """A note as a slip of paper laid on those before it, hatched where it covers one."""
    pen.no_stroke()
    pen.fill(PAPER)
    pen.path(here)
    pen.no_fill()
    pen.stroke(kit.PALETTE.rule)
    pen.stroke_width(0.8)
    for other in under:
        if (covered := paths.intersect(here, other)).segments():
            pen.path(brush.hatch(covered, 3.6))
    pen.stroke(ASH)
    pen.stroke_width(0.7)
    pen.path(here)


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
        rows.append((name, f"{covering(placing)}", *(f"{marks.crossed(leaders(placing, over))}" for over in (True, False)), f"{max(moved):.0f}", f"{sum(moved):.0f}",
                     kit.meter((sum(moved) / sum(far(WAYS["Pushed down in turn"][1])),), bar=RED, track=False, width="100%")))
    return kit.table(rows, heads=("", "covered", "crossed", "if led under", "farthest", "together", ""), grid_template_columns="minmax(0px, 1fr) 54px 54px 74px 56px 58px 110px")


def section() -> list[Element]:
    crowd, down, least, two = WAYS
    return [
        kit.comparison(figure(name) for name in (crowd, down, least)),
        row(box(figure(two),
                kit.section("What each comes to", counted(), minor=True,
                            note="Of two that leave one line, the first runs the higher over it and is clear of the second. Led under the line, the second would come down through it."),
                gap=26, width=LEFT + MEASURE + 20 + BESIDE, flex_shrink=0),
            box(kit.figure(slopes(), label="Eight notes, wanted and given",
                           caption="Each dot is where a note wants to begin, and each bar the note where it stands. Notes that press on one another go as one."),
                kit.section("How they are moved apart", kit.listing(kit.source(marks.apart), marked=("mean",)), minor=True,
                            note="Two that press become one block, at the mean of what they want."), gap=26, flex_grow=1), gap=30, align_items="flex-start"),
    ]
