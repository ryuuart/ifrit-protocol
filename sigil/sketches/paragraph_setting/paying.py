"""Who pays for a justified line, and in what order: its spaces, the room between its letters, and the letters themselves."""

from itertools import groupby, pairwise
from typing import NamedTuple

from paragraph_setting.measured import SMALL, read, space, whites
from paragraph_setting.words import FACE, GREY, HAIR, INK, MINCHO, RED, RIVERS, broken
from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, column, row, text
from sigil.text import TextLayout, layout

SIZE, MEASURE, PITCH = 14, 168, 19
NARROW = broken(RIVERS[:RIVERS.index(" Modern printers")])
SPACES, LETTERS, WIDTHS = dict(word_spacing=(0.8, 1.35)), dict(letter_spacing=(-0.01, 0.025)), dict(horizontal_scale=(0.98, 1.02))
OPENED = [
    ("The spaces alone", None, "Unstated, a line is only ever opened."),
    ("Spaces, within limits", SPACES, "A line may be drawn together, so the breaks are others."),
    ("Then the letters", SPACES | LETTERS, "Room between them, up to a fortieth of an em."),
    ("Then their width", SPACES | LETTERS | WIDTHS, "Two parts in a hundred. No eye finds it."),
]
EVEN = dict(word_spacing=(1, 1))
ASKED = [
    ("Too much room between letters", EVEN | dict(letter_spacing=(-0.02, 0.12)), "Every line but one has even gaps, and its letters stand as they can."),
    ("Too much of their width", EVEN | dict(horizontal_scale=(0.88, 1.15)), "Every gap is even, and hardly two lines are in one type."),
]


class Spent(NamedTuple):
    """What a line had to spare and who took it, in units: a sum below 0 was given up to hold more."""

    spaces: float
    letters: float
    widths: float
    over: float                             # what the spaces took past the most that was asked of them
    wider: float                            # how many times as wide as it was drawn each letter is
    room: float                             # what was put between two letters, in ems


def natural(words: str, size: float, **style) -> dict[int, float]:
    """How far each character stands from the next where no line has to be filled."""
    return {glyph.character: glyph.advance for glyph in layout(words, font_size=size, **{"font_family": FACE} | style).glyphs}


def spent(made: TextLayout, own: dict[int, float], measure: float, most: float | None) -> list[Spent]:
    """Who paid for each line. The setting does not say, so it is worked back out of how far apart its letters stand.

    The last letter of a word is as much wider as all of its line are, and any other has the room that was put between
    two letters besides.
    """
    found = []
    for _, glyphs in groupby(made.glyphs, lambda glyph: glyph.line):
        glyphs = [glyph for glyph in glyphs if made.text[glyph.character] != "\u00ad"]
        line, single = made.lines[glyphs[0].line], space(SIZE)
        letters = [glyph for glyph in glyphs if made.text[glyph.character] != " "]
        last = [here for here, there in pairwise(glyphs) if made.text[here.character] != " " and made.text[there.character] == " "]
        gaps = [glyph.advance for glyph in glyphs if made.text[glyph.character] == " " and glyph.x + glyph.advance < line.left + line.width - 0.5]
        wider = sum(glyph.advance for glyph in last) / sum(own[glyph.character] for glyph in last) if last else 1
        took = sum(gap - single for gap in gaps)
        limit = max(0, (most - 1) * single * len(gaps)) if most else took
        between = sum(glyph.advance - wider * own[glyph.character] for glyph in letters)
        joined = sum(made.text[here.character] != " " != made.text[there.character] for here, there in pairwise(glyphs))
        room = between / max(1, joined) / SIZE
        found.append(Spent(min(took, limit) if took > 0 else took, between,
                           (wider - 1) * sum(own[glyph.character] for glyph in letters), max(0, took - limit), wider, room))
    return found


def paid(limits: dict | None) -> Element:
    """The passage beside a bar for each line, as long as what the line had to spare: who took how much of it."""
    style = dict(text_align="justify", text_wrap="pretty", line_height=f"{PITCH}px") | ({"justification_limits": limits} if limits else {})
    made = layout(NARROW, width=MEASURE, font_size=SIZE, font_family=FACE, **style)
    reading = read(made, SIZE)
    sums = spent(made, natural(NARROW, SIZE), MEASURE, limits["word_spacing"][1] if limits else None)
    zero = MEASURE + 26

    def draw(pen: Graphics):
        whites(pen, reading)
        pen.fill(INK)
        pen.text(made, 0, made.baseline)
        pen.fill(HAIR)
        pen.rect(zero - 0.5, 2, 1, made.height - 4)
        for line, sum_ in zip(reading.lines[:-1], sums):
            top, ends = line.baseline - SMALL * SIZE - 0.5, {1: zero, -1: zero}
            for units, color in ((sum_.spaces, RED), (sum_.letters, INK), (sum_.widths, GREY)):
                side = 1 if units > 0 else -1
                if abs(units) > 0.3:
                    pen.no_stroke()
                    pen.fill(color)
                    pen.rect(min(ends[side], ends[side] + units), top, abs(units), 7)
                    ends[side] += units
            if sum_.over > 0.3:
                pen.no_fill()
                pen.stroke(RED)
                pen.stroke_width(1)
                pen.rect(ends[1] + 0.5, top + 0.5, sum_.over - 1, 6)
                pen.no_stroke()
    return canvas(draw, width=MEASURE + 92, height=14 * PITCH)


def called(limits: dict | None) -> str:
    return "\n".join(f"{name}={least:g}, {most:g}" for name, (least, most) in limits.items()) if limits else "unstated"


def limits_opened() -> Element:
    return kit.section(
        "Opened one at a time", kit.comparison(
            kit.figure(kit.well(paid(limits), padding=(14, 10)), label=label, code=called(limits), caption=caption)
            for label, limits, caption in OPENED),
        row(kit.legend([(RED, "the spaces"), (INK, "the room between letters"), (GREY, "the width of the letters")], flex_direction="row", gap=28),
            row(box(width=18, height=7, border=f"1px solid {RED}"), text("given back to the spaces, past the most that was asked of them",
                                                                       font_size=13, font_weight=700),
                gap=8, align_items="center"), gap=28, align_items="center"),
        note="Beside each line is what it had to spare, as long as it was, and left of the upright what was given up to hold more.",
        code="justification_limits=dict(…)", minor=True)


def worst_two(limits: dict, share: float) -> tuple[Element, str]:
    """The two lines on end whose letters part furthest, near to, and how far: in how wide they are where that may differ, or in how far apart."""
    made = layout(NARROW, width=MEASURE, font_size=SIZE, font_family=FACE, line_height=f"{PITCH}px", text_align="justify", text_wrap="pretty",
                  justification_limits=limits)
    # The last line comes to no edge, and has its letters as the face has them.
    sums = spent(made, natural(NARROW, SIZE), MEASURE, None)[:-1]
    by_width = "horizontal_scale" in limits
    each = [sum_.wider if by_width else sum_.room for sum_ in sums]
    first = max(range(len(each) - 1), key=lambda at: abs(each[at] - each[at + 1]))
    two = first, first + 1

    def draw(pen: Graphics):
        pen.scale(share)
        pen.translate(0, -made.lines[first].top)
        pen.fill(INK)
        pen.glyphs(made, [made.rest(glyph) for glyph in made.glyphs if glyph.line in two])
    # A room that rounds to none is said without a sign.
    said = " and ".join(f"{100 * each[at]:.0f}" if by_width else f"{each[at] + 0.0:.2f}".replace("-0.00", "0.00").replace("-", "−") for at in two)
    return (canvas(draw, width=MEASURE * share, height=2 * PITCH * share),
            f"Letters {said} hundredths as wide as the face has them." if by_width else f"{said} of an em between one letter and the next.")


def asked_too_much() -> Element:
    def shown(label: str, limits: dict, caption: str) -> Element:
        near, said = worst_two(limits, 2.15)
        return kit.figure(kit.well(row(paid(limits), near, gap=22, align_items="center"), padding=(14, 10)), label=label, code=called(limits),
                          caption=f"{caption} Near to, two lines on end: {said[0].lower()}{said[1:]}")
    return kit.section("Asked for too much", kit.comparison((shown(*each) for each in ASKED), column_gap=12), minor=True,
                       note="The gaps are held at one space, so that one other thing has to pay for all of it.")


def enlarged() -> Element:
    """The two lines that part furthest by the limits no eye finds."""
    def shown(label: str, limits: dict) -> Element:
        near, said = worst_two(limits, 2.4)
        return kit.figure(kit.well(near, padding=6), label=label, caption=said)
    return kit.section("Two lines of those above, near to", column(*(shown(label, limits) for label, limits, _ in OPENED[2:]), gap=12), minor=True)


def spread() -> Element:
    measure, size = 226, 16
    lines = {"A line of words": "those ugly rivers of lines", "One word": "fifteenth", "With Japanese in it": "called 組版 in Japan"}

    def shown(words: str, text_justify: str) -> Element:
        style = dict(font_family=f"{FACE}, {MINCHO}", line_height="24px")
        made = layout(words, width=measure, font_size=size, text_align="justify", text_align_last="justify", text_justify=text_justify, **style)
        own = natural(words, size, **style)

        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(RED)
            tall = SMALL * size
            for glyph in made.glyphs:
                more = glyph.advance - own[glyph.character]
                if more > 0.1:
                    is_space = words[glyph.character] == " "
                    pen.rect(glyph.x + own[glyph.character] * (0.5 if is_space else 1), glyph.y - tall, more, tall)
            end = made.lines[0].left + made.lines[0].width
            if measure - end > 0.5:
                pen.rect(end, made.baseline - tall, measure - end, tall)
            pen.fill(INK)
            pen.text(made, 0, made.baseline)
        return kit.well(canvas(draw, width=measure, height=made.height), padding=(8, 10), place="start center")
    rows = [(word, *(shown(words, word) for words in lines.values())) for word in ("auto", "inter-word", "inter-character", "none")]
    return kit.section("Where a line opens", kit.table(rows, heads=("text_justify=…", *lines), left=(1, 2, 3),
                                                       grid_template_columns="104px repeat(3, minmax(0px, 1fr))", column_gap=14), minor=True,
                       note="Stretched to both edges by text_align_last. The two letters this face draws as one are not parted.")


def section() -> Element:
    return kit.section("Who pays for it, and in what order", limits_opened(), asked_too_much(), kit.columns(enlarged(), spread(), spans=(4, 8)), index=4,
                       note="A narrow measure is the hard case: few gaps for as much white.")
