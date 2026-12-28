"""The last page of the book, with every change that was made to it, and a frond that uncoils into its lines."""

from math import cos, tau
from typing import NamedTuple

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas, paint, text
from sigil.signals import Signal, signal
from sigil.text import TextLayout, layout

from marked_text import frond, marks
from marked_text.marks import ASH, INK, RED
from marked_text.passage import FACE, LAWS, TERMS, TEXT, place

WIDE, HIGH = 1360, 1180
LEFT, TOP = 322, 96                             # where the text begins on its page
NARROW, BROAD = 590, 690                        # the measures it goes between, by the clock and by the knob alike
SIZE, LEADING = 21, 1.76
TURN = 16.0                                     # seconds for the measure to be drawn in and out once
NOTES, NOTE_WIDE = 726, 308                     # how far from the text's left edge the notes begin, and how wide they are
LEAST = 130                                     # the narrowest room beside the frond that words are set in


class Note(NamedTuple):
    """What is said of a phrase in the margin, and what is written over the line there, if anything is."""

    phrase: str
    words: str
    inserted: str = ""
    after: bool = False                         # whether that belongs to the word before the place


NOTES_RIGHT = [
    Note("entangled", "a tangled bank, from the fifth edition, 1869. The same bank stands on page 74."),
    Note("on each", "upon, in the sixth, 1872", "up"),
    Note("Inheritance", "misprinted Inheritrnce in 1860"),
    Note("Variability", "its capital left off in 1866, put back in 1869"),
    Note("disuse;", "a colon, 1872"),
    Note("war of nature", "Page 79 consoles: “the war of nature is not incessant.”"),
    Note("into a few", "From the second edition, 1860, and in every one after it. So too on page 484.", "by the Creator", after=True),
    Note("most wonderful", "Not a letter of this was changed in six editions."),
    Note("evolved", "The last word, and the only time the book of 1859 has it."),
]


KEYED = {term.words for term in TERMS}


def swing(time: float) -> float:
    """From 0, the measure at its narrowest and the frond at its closest, to 1 and back."""
    return 0.5 - 0.5 * cos(time * tau / TURN)


def under(pen: Graphics, placed) -> None:
    marks.highlight(pen, placed.text, *place("endless forms most beautiful and most wonderful"))


def over(pen: Graphics, placed) -> None:
    """Everything the editor wrote, from the text as it is set now."""
    made = placed.text
    edge = placed.inner.width + 6
    at = lambda phrase: place(phrase)

    for struck in ("n entangled", "entangled"):
        start = TEXT.index(struck)
        marks.strike(pen, made, start, start + (1 if struck[0] == "n" else 2), 3)
    for phrase in ("Inheritance", "Variability", "disuse;", "war of nature"):
        marks.underline(pen, made, *at(phrase))
    marks.ring(pen, made, *at("evolved"))
    for number, term in enumerate(TERMS, 1):
        marks.key(pen, made, *at(term.words), number)
    page_ends(pen, made)

    said = [marks.hand(note.words, 17, NOTE_WIDE, indent=19 if note is NOTES_RIGHT[0] else 0) for note in NOTES_RIGHT]
    ends = [stands(made, note) for note in NOTES_RIGHT]
    tops = marks.apart([end.baseline - words.baseline for end, words in zip(ends, said)], [words.height for words in said], 9)
    rows = [round(end.baseline) for end in ends]
    for index, (note, words, end, top) in enumerate(zip(NOTES_RIGHT, said, ends, tops)):
        to = (NOTES - 8, top + words.baseline - 5)
        marks.write(pen, words, NOTES, top + words.baseline)
        # The first to leave a line runs the highest over it.
        level = 3.2 * rows[index + 1:].count(rows[index])
        if note.inserted:
            x, y = marks.insertion(pen, made, at(note.phrase)[0], note.inserted, 16.5, after=note.after)
            marks.lead(pen, marks.led([(x + 3, y)], edge, to))
        else:
            marks.lead(pen, marks.leader(made, *at(note.phrase), edge, to, level + 1, clear=7 if note.phrase in KEYED else 0))
    with pen.state():
        pen.translate(NOTES + 1, tops[0] + said[0].baseline)
        marks.pencil(pen, marks.DELETE, 2, lead=marks.FIRM)

    point, middle = marks.brace(pen, marks.reached(made, *at(LAWS)))
    laws(pen, point - 10, middle)


def stands(made: TextLayout, note: Note) -> marks.Reach:
    """The piece whose line a note stands at: that of what is written over the line, or the last of its phrase."""
    start, end = place(note.phrase)
    if note.after:
        return marks.reached(made, start - 2, start)[0]
    return marks.reached(made, start, end)[0 if note.inserted else -1]


def page_ends(pen: Graphics, made: TextLayout) -> None:
    """Where page 489 ended in 1859, in the middle of a word."""
    here = marks.caret(made, TEXT.index("ditions of life"))
    pen.no_stroke()
    pen.fill(RED)
    pen.rect(here.left - 0.5, here.top + 1, 1, here.foot - here.top)
    pen.text(layout("490", font_family=kit.SANS, font_size=10.5, font_weight=700), here.left - 1, here.top - 6)


def laws(pen: Graphics, right: float, middle: float) -> None:
    """The key to the eight figures, at the point of the brace."""
    pitch = 19
    heads = {0: "Four laws,", 4: "and four things that follow"}
    top = middle - (len(TERMS) * pitch + 2 * 27 + 16) / 2
    pen.no_stroke()
    for index, term in enumerate(TERMS):
        if index in heads:
            top += 27 if index == 0 else 43
            words = marks.hand(heads[index], 17)
            marks.write(pen, words, right - words.width, top - 6)
        top += pitch
        name = layout(term.indexed, font_family=kit.SANS, font_size=11.5)
        page = layout(f"{term.page}", font_family=kit.SANS, font_size=11.5, font_variant_numeric="tabular-nums")
        number = layout(f"{index + 1}", font_family=kit.SANS, font_size=11.5, font_weight=700)
        pen.fill(ASH)
        pen.text(name, right - 58 - name.width, top)
        pen.text(page, right - 24 - page.width, top)
        pen.fill(RED)
        pen.text(number, right - number.width, top)
    pen.fill(ASH)
    source = layout("as the index of 1859 has them, by page", font_family=kit.SANS, font_size=11)
    pen.text(source, right - source.width, top + 21)


def page() -> tuple[Element, Element]:
    """The page, and the words on it, which other parts of the sheet ask where a phrase is."""
    words = text(TEXT, font_family=FACE, font_size=SIZE, line_height=LEADING, color=INK, position="absolute", left=LEFT, top=TOP, width=NARROW,
                 paint=[under, paint.content, over])
    way = box(position="absolute", inset=0, wrap_flow="both", shape_outside="border-box")
    held: Signal[float | None] = signal(None)   # where the pointer holds the edge
    grown = signal(None)
    counted, measure = signal(""), signal(float(NARROW))

    @use_frame
    def drawn_in_and_out(frame: Frame) -> None:
        measured = NARROW + (BROAD - NARROW) * swing(frame.time) if held() is None else held()
        words.width = round(measured, 2)
        # The frond winds and loosens by the measure, whether the clock or a hand draws that.
        share = (measured - NARROW) / (BROAD - NARROW)
        shown = frond.frond((200, HIGH + 60), 1090 + 215 * share, 0.35 + 0.26 * share, 1.2, bend=-2.0, reach=0.118)
        outline = frond.outline(shown, 13, LEFT, LEAST)
        way.shape_outside = lambda width, height: outline
        grown.set(shown)
        lines = words.text.lines
        rows = len({round(line.baseline) for line in lines})
        measure.set(words.width)
        counted.set(f"{words.width:.0f} wide, {rows} lines in {len(lines)} pieces")

    def drag(event) -> None:
        if held.peek() is not None:
            held.set(min(BROAD, max(NARROW, event.x - page.bounds.x - LEFT)))

    def take(event) -> None:
        event.set_pointer_capture()
        held.set(words.width)

    grip = box(box(width=9, height=9, border_radius=5, background=INK), position="absolute", top=TOP - 26, height=HIGH - TOP, width=15, align_items="center",
               on_pointer_down=take, on_pointer_move=drag, on_pointer_up=lambda: held.set(None))

    @use_frame
    def grip_follows(frame: Frame) -> None:
        grip.left = LEFT + words.width - 7

    def ruler(pen: Graphics) -> None:
        """How wide the measure is, from edge to edge."""
        wide = measure()
        pen.no_fill()
        pen.stroke(ASH)
        pen.stroke_width(0.8)
        pen.line(0, 21, wide, 21)
        pen.line(0, 17, 0, 25)

    page = box(
        text("CONCLUSION.", font_family=FACE, font_size=13, letter_spacing=2.6, color=INK, position="absolute", left=LEFT, top=34, width=BROAD, text_align="center"),
        text("Chap. XIV.", font_family=FACE, font_size=13, font_style="italic", color=INK, position="absolute", left=LEFT, top=34),
        text("489", font_family=FACE, font_size=15, color=INK, position="absolute", left=LEFT + BROAD - 26, top=33),
        canvas(ruler, position="absolute", left=LEFT, top=TOP - 42, width=BROAD + 40, height=30), grip, words, way, canvas(lambda pen: grown() and frond.draw(pen, grown(), INK), position="absolute", inset=0),
        text(counted, classes="caption", position="absolute", left=LEFT + NOTES, top=TOP - 28),
        position="relative", width=WIDE, height=HIGH, flex_shrink=0, background="#fbfaf6", overflow="hidden")
    return page, words
