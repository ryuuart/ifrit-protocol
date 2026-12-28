"""What a text answers of how it is set, each answer drawn on the same words at the same measure.

The measure is drawn in and out by the clock, and every answer is another one then.
"""

from math import sin, tau
from operator import eq

from sigil import Frame, Graphics, glyphs, kit, use_frame
from sigil.elements import Element, box, canvas, paint, text
from sigil.signals import signal
from sigil.text import Paragraph, layout

from marked_text import marks
from marked_text.marks import ASH, INK, RED, ROSE, RULE
from marked_text.passage import FACE, LAST, place
from marked_text.sheet import BODY

PHRASE = "endless forms most beautiful and most wonderful"
GUTTER = 26                                     # room before the words for what is said of a line
LEAST, MOST = 212, 286                          # the measures it goes between
TALL = 262
FIRST = 6                                       # how many words are numbered
SET = 5                                         # how many lines there is room for in the last of the four


def small(pen: Graphics, words: str, x: float, y: float, color: str = RED, size: float = 9.5, weight: int = 700, align: str = "left") -> None:
    made = layout(words, font_family=kit.SANS, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    pen.no_stroke()
    pen.fill(color)
    pen.text(made, x - {"left": 0, "right": 1, "center": 0.5}[align] * made.width, y)


def panels() -> tuple[Element, list[Element]]:
    measure = signal(float(MOST))
    boxes, lines = signal([], equals=eq), signal([], equals=eq)
    set_ = lambda **more: text(LAST, classes="body", margin_left=GUTTER, width=MOST, **more)
    phrased, ruled, worded, stopped = set_(), set_(), set_(paint=[paint.content, numbers]), set_(max_lines=SET, paint=[unset, paint.content])
    field = box(phrased, canvas(lambda pen: outlined(pen, boxes()), position="absolute", inset=0), classes="field", height=TALL)

    @use_frame
    def ask(frame: Frame) -> None:
        measure.set(round(LEAST + (MOST - LEAST) * (0.5 + 0.5 * sin(frame.time * tau / 13)), 1))
        for words in (phrased, ruled, worded, stopped):
            words.width = measure()
        # Asked after the words were given their width, and so an answer of this picture.
        boxes.set([(*field.to_local(spot.x, spot.y), spot.width, spot.height) for spot in phrased.text_rects(*place(PHRASE, LAST))])
        lines.set(ruled.text.lines)

    def rules(pen: Graphics) -> None:
        """Each line's number, its baseline, how far its letters reach from it, and the longest of them all."""
        asked = lines()
        pen.no_fill()
        for number, line in enumerate(asked, 1):
            for y, color, width in ((line.baseline - line.ascent, RULE, 0.6), (line.baseline + line.descent, RULE, 0.6), (line.baseline, RED, 0.9)):
                pen.stroke(color)
                pen.stroke_width(width)
                pen.line(GUTTER, y, GUTTER + line.width, y)
            small(pen, f"{number}", 0, line.baseline, RED)
            small(pen, f"{line.baseline:.0f}", GUTTER + line.width + 5, line.baseline, ASH, 9, 400)
        if asked:
            longest = max(line.width for line in asked)
            foot = asked[-1].bottom + 9
            pen.no_stroke()
            pen.fill(RED)
            pen.rect(GUTTER, foot, longest, 2)
            small(pen, f"the longest is {longest:.1f}", GUTTER, foot + 14)

    words = Paragraph(LAST, **BODY)
    return kit.comparison(
        kit.figure(field, label="The boxes of a range", code="words.text_rects(start, end)",
                   caption="One for each piece of the phrase, numbered, as wide as the letters and as tall as the line. Rose is how tall the letters are."),
        kit.figure(box(canvas(rules, position="absolute", inset=0), ruled, classes="field", height=TALL), label="Every line", code="words.text.lines",
                   caption="Where it stands from the top of the text, in red, and at its end; how far its letters reach over that and under it; how long it is."),
        kit.figure(box(worded, position="relative", height=TALL), label="A word's place", code='glyphs.split(placed.text, "words")',
                   caption=f"The first {FIRST} by their numbers, with the characters each is made of, counted from the start of the words."),
        kit.figure(box(stopped, position="relative", height=TALL), label="Where it stopped", code="words.text.overflow_start",
                   caption=f"There is room for {SET} lines. The character it answers is the first that has none, and all from there on is grey."),
    ), [
        kit.chart({"how deep": {width: words.measure(width)[1] for width in range(120, 901, 2)}}, x=(120, 900), at=measure, marked="how deep", curve="step-after", names_at=700, height=190,
                  x_ticks=(120, 200, 300, 400, 500, 600, 700, 800, 900)),
        kit.table([(f"{width}", f"{len(words.layout(width).lines)}", f"{words.measure(width)[1]:.1f}", f"{words.measure(width)[0]:.1f}") for width in (120, LEAST, MOST, 400, 640, 900)],
                  heads=("in a room so wide", "lines", "deep", "the longest"), grid_template_columns="minmax(0px, 1fr) 60px 70px 90px"),
    ]


def outlined(pen: Graphics, boxes: list[tuple[float, float, float, float]]) -> None:
    natural = layout("x", font_family=FACE, font_size=BODY["font_size"]).height
    for number, (x, y, width, height) in enumerate(boxes, 1):
        pen.no_stroke()
        pen.fill(ROSE)
        with pen.layer(blend_mode="multiply"):
            pen.rect(x, y + (height - natural) / 2, width, natural)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1)
        pen.rect(x, y, width, height)
        small(pen, f"{number}", 0, y + 0.7 * height)
        small(pen, f"{width:.0f} × {height:.1f}", GUTTER, TALL - 14 * (len(boxes) - number) - 6, weight=400)
        small(pen, f"{number}", 0, TALL - 14 * (len(boxes) - number) - 6)


def numbers(pen: Graphics, placed) -> None:
    """A number over each of the first words, a tick at each word's start, and the characters it is made of."""
    made = placed.text
    foot = made.height + 16
    for word in glyphs.split(made, "words"):
        line = made.lines[word.glyphs[0].line]
        y = line.baseline + line.descent
        pen.no_stroke()
        pen.fill(RED if word.index < FIRST else RULE)
        pen.rect(word.bounds.x, y + (-1.5 if word.index < FIRST else 1), word.bounds.width - 1.5, 1)
        if word.index < FIRST:
            start = word.glyphs[0].character
            end = word.glyphs[-1].character + 1
            small(pen, f"{word.index + 1}", word.bounds.x, line.baseline - line.ascent - 1.5, size=10)
            x, down = 92 * (word.index % 3), 14 * (word.index // 3)
            small(pen, f"{word.index + 1}", x, foot + down)
            small(pen, f"{start} to {end}", x + 12, foot + down, INK, weight=400)
    # The rest of the words are counted and not numbered.
    small(pen, f"{len(glyphs.split(made, 'words'))} words in all", 0, foot + 30, ASH, weight=400)


def unset(pen: Graphics, placed) -> None:
    """What there was no room for, set as it would go on, and a mark at the first character of it."""
    at = placed.text.overflow_start
    whole = layout(LAST, width=placed.inner.width, **BODY)
    if at is None:
        return
    pen.no_stroke()
    pen.fill(kit.PALETTE.sky)
    pen.glyphs(whole, [whole.rest(glyph) for glyph in whole.glyphs if glyph.character >= at])
    here = marks.caret(whole, at)
    pen.fill(RED)
    pen.rect(here.left - 3, here.top, 1.5, here.foot - here.top)
    small(pen, f"{at}", -5, here.baseline, align="right")


def section() -> list[Element]:
    figures, (chart, table) = panels()
    return [figures, kit.columns(
        kit.figure(chart, label="How tall it would be", code="words.measure(width)",
                   caption="Asked for every second unit from 120 to 900, with nothing set for it. The dot is the measure of the four above. A line more or less is one step."),
        kit.figure(table, label="The same, by its numbers", code="Paragraph(LAST).measure(width)"), spans=(8, 4))]
