"""One phrase under every mark, wherever it breaks: a mark for each row and a break for each column."""

from collections.abc import Callable
from itertools import groupby
from math import sin, tau

from sigil import Frame, Graphics, kit, on_mount, use_frame
from sigil.elements import Element, box, canvas, paint, text
from sigil.signals import computed, signal
from sigil.text import TextLayout

from marked_text import frond, marks
from marked_text.marks import INK
from marked_text.passage import FACE, TEXT, place

WORDS = TEXT[TEXT.index("whilst this planet"):]
PHRASE = "endless forms most beautiful"
START, END = place(PHRASE, WORDS)
SIZE, LEADING, TALL = 13.5, 1.5, 124
WIDE = 273                                      # how wide a cell is


def key(pen: Graphics, made: TextLayout, start: int, end: int) -> None:
    marks.key(pen, made, start, end, 1, 9)


def insertion(pen: Graphics, made: TextLayout, start: int, end: int) -> None:
    marks.insertion(pen, made, start + len("endless "), "new", 11.5, 1.9)


def note(pen: Graphics, made: TextLayout, start: int, end: int) -> None:
    """A note at the foot of the words, led to from the last piece by the white under its line and down the piece's own side of
    what stands in the way."""
    edge = marks.beside(made, marks.reached(made, start, end)[-1]) + 4
    said = marks.hand("the same in six editions", 12)
    foot = max(line.bottom for line in made.lines) + 3
    marks.lead(pen, marks.leader(made, start, end, edge, (min(edge + 5, WIDE - 2), foot + 3), over=False), 0.7)
    marks.write(pen, said, max(0, min(edge + 5, WIDE) - said.width), foot + 13)


def beneath(pen: Graphics, made: TextLayout, start: int, end: int) -> None:
    marks.highlight(pen, made, start, end)


def pencilled(mark: Callable, size: float) -> Callable:
    return lambda pen, made, start, end: mark(pen, made, start, end, size=size)


def braces(pen: Graphics, made: TextLayout, start: int, end: int) -> None:
    """Before the lines the phrase is on. Of two columns each has its own, and what stands in the way makes no more of them."""
    for column, pieces in groupby(marks.reached(made, start, end), key=lambda piece: piece.column):
        marks.brace(pen, list(pieces), marks.edges(made, column)[0] - 4, 9, 1.7)


#: The mark, whether it lies under the letters, and what becomes of it where the phrase breaks.
MARKS: dict[str, tuple[Callable, bool, str]] = {
    "Highlight": (beneath, True, "cut in as many pieces"),
    "Underline": (pencilled(marks.underline, 1.9), False, "cut in as many pieces"),
    "Strike": (pencilled(marks.strike, 1.9), False, "cut in as many pieces"),
    "Ring": (pencilled(marks.ring, 1.6), False, "cut, and open at the cut"),
    "Brace": (braces, False, "whole, one for each column"),
    "Number": (key, False, "whole, at the last letter"),
    "Insertion": (insertion, False, "whole, between two letters"),
    "Note": (note, False, "whole, from the last piece, down that piece’s side of the coil"),
}


def coil(left: float) -> tuple[Element, Element]:
    """A young frond that stands in the words from their foot, and what of the room it takes."""
    grown = frond.frond((left, TALL + 4), 176, 0.3, 0.12, bend=-0.3, reach=0.13)
    way = frond.outline(grown, 6, -1e4, 0)
    return (box(position="absolute", inset=0, wrap_flow="both", shape_outside=lambda width, height: way),
            box(canvas(lambda pen: frond.draw(pen, grown, INK), position="absolute", inset=0), position="absolute", inset=0, overflow="hidden"))


def cell(name: str, **set_) -> tuple[Element, Element]:
    mark, under, _ = MARKS[name]
    step = lambda pen, placed: mark(pen, placed.text, START, END)
    stood = set_.pop("coil", None)
    words = text(WORDS, font_family=FACE, font_size=SIZE, line_height=LEADING, color=INK, paint=[step, paint.content] if under else [paint.content, step], **set_)
    return box(words, coil(stood) if stood else (), position="relative", height=TALL + (18 if name == "Note" else 0), width=WIDE), words


BREAKS = {
    "not broken": dict(width=WIDE),
    "over a line": dict(width=238),
    "over a column": dict(width=WIDE, column_count=2, column_gap=28, column_fill="auto", height=6 * SIZE * LEADING + 1),
    "round a coil": dict(width=WIDE, coil=147),
}


def crossing() -> Element:
    pieces = {name: signal(0) for name in BREAKS}
    first: dict[str, Element] = {}

    def line(name: str, told: str) -> tuple[Element, ...]:
        cells = {way: cell(name, **set_) for way, set_ in BREAKS.items()}
        first.update({way: words for way, (_, words) in cells.items() if way not in first})
        return box(text(name, font_weight=700, font_size=13), text(told, classes="caption"), gap=2, padding_top=2), *(shown for shown, _ in cells.values())

    @on_mount
    def count() -> None:
        for name, words in first.items():
            pieces[name].set(len(marks.reached(words.text, START, END)))

    return kit.table([line(name, told) for name, (_, _, told) in MARKS.items()],
                     heads=("", *(text(name, ", ", pieces[name], computed(lambda name=name: " piece" if pieces[name]() == 1 else " pieces")) for name in BREAKS)), left=range(1, 5),
                     grid_template_columns=f"116px repeat(4, {WIDE + 16}px)", column_gap=22)


# -- The same by boxes of the page -------------------------------------

STORY = TEXT[TEXT.index("Thus, from"):]
MARKED = ["with its several powers", PHRASE]


def marked(words: Element, *beside: Element, **declared) -> Element:
    """The words over a box behind each phrase, one for each piece of it, put where the page has the piece."""
    markers = [box(classes="marker") for _ in range(4 * len(MARKED))]
    field = box(markers, words, *beside, classes="field", **declared)

    @use_frame
    def mark(frame: Frame) -> None:
        spots = [spot for phrase in MARKED for spot in words.text_rects(*place(phrase, STORY))]
        for index, marker in enumerate(markers):
            marker.display = "block" if index < len(spots) else "none"
            if index < len(spots):
                spot = spots[index]
                marker.left, marker.top = field.to_local(spot.x - 3, spot.y)
                marker.width, marker.height = spot.width + 6, spot.height

    return field


def moving() -> Element:
    grown = frond.frond((90, 178), 250, 0.33, 0.1, bend=-0.4, reach=0.12)
    outline = frond.outline(grown, 8, -1e4, 0)
    way = box(position="absolute", top=0, left=0, width=200, height=174, wrap_flow="both", shape_outside=lambda width, height: outline)
    seen = canvas(lambda pen: frond.draw(pen, grown, INK), position="absolute", top=0, left=0, width=200, height=174)

    @use_frame
    def drift(frame: Frame) -> None:
        way.left = seen.left = 210 + 150 * sin(frame.time * tau / 14)

    return kit.columns(
        kit.figure(marked(text(STORY, classes="body", width="100%"), way, seen, height=174, overflow="hidden"), label="A coil that drifts through the words", code="words.text_rects(start, end)",
                   caption="Two phrases, and behind every piece a box of the page, placed anew in each picture."),
        kit.figure(marked(text(STORY, classes="body", width="100%", column_count=3, column_gap=24, column_rule=(1, kit.PALETTE.rule))), label="Three columns", code="column_count=3",
                   caption="From the foot of one column to the head of the next. The answer does not say which column a box is in."),
        spans=(6, 6))


def section() -> list[Element]:
    return [crossing(), moving()]
