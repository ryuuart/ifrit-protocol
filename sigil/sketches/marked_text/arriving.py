"""Marks that come with their words: what is under a word as far as the word has come, a box that opens to what its words
want, and a card that lights up with the number it belongs to."""

from collections.abc import Callable
from math import sin, tau

from sigil import Frame, Graphics, glyphs, kit, motion, use_frame
from sigil.elements import Element, box, paint, row, text

from marked_text import marks
from marked_text.marks import INK, PAPER, RED, RULE
from marked_text.passage import FACE, LAST, place

LINE = "endless forms most beautiful and most wonderful"
START, EACH, LASTS, AGAIN = 0.2, 0.32, 0.75, 4.6        # when the first word sets out, how long after it the next, and how long each takes
SHARES = (0.35, 0.9, 1.45, 2.0, 2.9)                    # the moments of the strip
EXCERPT = LAST[LAST.index("having been"):]
CARD = 542                                              # how wide a card is
CARDS = [
    ("breathed", "Put in from 1860", "“by the Creator”, and never taken out."),
    ("into one", "Page 484 has", "“some one primordial form”."),
    ("evolved", "Only here", "The last word of the book, and in no other place in it."),
]
LIT = 2.4                                               # how long a card is lit


def come(index: int, time: float) -> float:
    """How far a word has come, from none to all of it."""
    return motion.tween(time, 0, 1, LASTS, START + motion.stagger(index, EACH))


def arriving(time: Callable[[], float], size: float) -> Element:
    """The line with its words on their way, and under each a bar and a stroke that are as far as it is."""
    def beneath(pen: Graphics, placed) -> None:
        pen.no_stroke()
        for word in glyphs.split(placed.text, "words"):
            line = placed.text.lines[word.glyphs[0].line]
            foot, wide = line.baseline + 0.5 * size, word.bounds.width - 0.2 * size
            for share, tint in ((1, RULE), (come(word.index, time()), RED)):
                pen.fill(tint)
                pen.rect(word.bounds.x, foot, wide * share, 0.07 * size)

    def stroke(pen: Graphics, placed) -> None:
        for word in glyphs.split(placed.text, "words"):
            start = word.glyphs[0].character
            marks.underline(pen, placed.text, start, start + len(LINE[start:].split()[0]), 0.75 + 0.028 * size, come(word.index, time()))

    return text(LINE, font_family=FACE, font_size=size, line_height=1.55, width="100%", by="words", paint=[beneath, paint.content, stroke],
                move=lambda word: glyphs.enter(word.index, time() - START, glyphs.Move((0, 0.7 * size), opacity=0), each=EACH, duration=LASTS))


def running() -> Element:
    """The line over and over, by the clock of the picture."""
    now = [0.0]

    @use_frame
    def tick(frame: Frame):
        now[0] = frame.time % AGAIN
    return arriving(lambda: now[0], 64)


def opening() -> Element:
    """A box that opens as far as its words want: how tall they would be is asked of them while it is shut."""
    inside = text(LAST, classes="body")
    lid = box(inside, overflow="hidden", width="100%", border_width=(1, 0), border_style="solid", border_color=INK, padding_top=6)
    said = text("", classes="body", color=RED)

    @use_frame
    def open_(frame: Frame):
        _, tall = inside.measure(lid.place.inner.width)
        shown = tall * motion.clamp(0.5 + 0.62 * sin((frame.time + 3.2) * tau / 9))
        lid.height = 8 + shown
        said.content = f"open to {shown:.0f} of {tall:.0f} units"
    return box(lid, said, gap=8, height=188, width="100%")


def passing() -> tuple[Element, Element]:
    """The cards beside the words, one of them lit. The ring in the text is the colour its card has come to at that moment."""
    names = [(text(name, font_weight=700, font_size=13), text(told, font_size=12, line_height=1.4)) for _, name, told in CARDS]
    cards = [box(*said, classes="card", width=CARD) for said in names]
    rings = [box(text(f"{number}", font_size=11, font_weight=700), classes="ring") for number, _ in enumerate(CARDS, 1)]
    colors = [RED] * len(CARDS)

    def leaders(pen: Graphics, placed) -> None:
        for (phrase, *_), card, color in zip(CARDS, cards, colors):
            y = field.to_local(card.place.x, card.place.y)[1] - field.to_local(words.place.x, words.place.y)[1]
            marks.lead(pen, marks.leader(placed.text, *place(phrase, EXCERPT), 314, (394, y + 18)), 1.6, color=color)
    words = text(EXCERPT, classes="body", width=310, line_height=1.75, paint=[leaders, paint.content])
    field = box(words, rings, box(cards, position="absolute", left=424, top=0, gap=12), classes="field", padding_left=30, height=196)
    said = text("", classes="caption")

    @use_frame
    def follow(frame: Frame):
        lit = int(frame.time / LIT) % len(CARDS)
        for index, ((phrase, *_), card, ring, name) in enumerate(zip(CARDS, cards, rings, names)):
            card.classes = "card lit" if index == lit else "card"
            colors[index] = card.computed_style.background
            red, green, blue, _ = colors[index]
            for each in name:
                each.color = INK if red + green + blue > 1.7 else PAPER
            first = words.text_rects(*place(phrase, EXCERPT))[0]
            ring.border_color = colors[index]
            ring.left, ring.top = 0, field.to_local(first.x, first.y)[1] + 2
        red, green, blue, _ = colors[lit]
        said.content = f"Card {lit + 1} has come to red {red:.2f}, green {green:.2f}, blue {blue:.2f}, and its ring, its leader and the ink of its words are set from that."
    return field, said


def section() -> list[Element]:
    field, said = passing()
    return [
        running(),
        kit.comparison((kit.figure(arriving(lambda moment=moment: moment, 19), label=f"{moment:.2f} seconds") for moment in SHARES), column_gap=22),
        row(kit.figure(opening(), label="As tall as its words", code="inside.measure(width)", width=334, flex_shrink=0,
                       caption="The words are asked how tall they would be, and the box is opened to that."),
            kit.figure(field, said, label="A card and its number", code="ring.border_color = card.computed_style.background", flex_grow=1), gap=60, align_items="flex-start"),
    ]
