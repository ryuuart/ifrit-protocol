"""What may break and what may not: the words of a narrow column, a word longer than its line, and the white space of a source."""

import numpy as np

from paragraph_setting.measured import SMALL, Reading, setting
from paragraph_setting.words import FACE, GREY, HAIR, INK, MATTERS, MINCHO, PRINCE, RED, broken
from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, row, text
from sigil.text import TextLayout, layout

COLUMN, SIZE = 192, 12
HELD = [
    ("As the text has them", {}, "unstated"),
    ("Never two in a row", dict(hyphenate_limit_lines=1), "hyphenate_limit_lines=1"),
    ("Long words alone", dict(hyphenate_limit_chars="8 3 3"), "hyphenate_limit_chars=\n  \"8 3 3\""),
    ("Where much is left", dict(hyphenate_limit_zone="3em"), 'hyphenate_limit_zone="3em"'),
    ("None at all", dict(hyphenate_limit_lines=0), "hyphenate_limit_lines=0"),
    ("The old double hyphen", dict(hyphenate_character="⸗"), 'hyphenate_character="⸗"'),
]
# Of Gothic Architecture, in S. C. Cockerell's list of the books.
LECTURE = broken("This lecture was set up at Hammersmith and printed at the New Gallery during the Arts and Crafts Exhibition.")
PLACE = LECTURE.index("Ham"), LECTURE.index(" and")

LONG = {
    "A long name": (232, "The station at Llanfairpwllgwyngyllgogerychwyrndrobwllllantysiliogogogoch is open"),
    "Japanese in English": (172, "The Ideal Book is 理想の書物という本 in Japanese"),
    "An address": (172, "It is at www.gutenberg.org/ebooks/31596 and free"),
}
WAYS = [
    ("", "unstated", {}),
    ("word_break=", '"break-all"', dict(word_break="break-all")),
    ("", '"keep-all"', dict(word_break="keep-all")),
    ("overflow_wrap=", '"break-word"', dict(overflow_wrap="break-word")),
    ("", '"anywhere"', dict(overflow_wrap="anywhere")),
    ("text_overflow=", '"ellipsis"', dict(text_wrap_mode="nowrap", text_overflow="ellipsis")),
]

SOURCE = f"The Golden Legend,\t3 vols.\n\n  Bernard{' ' * 16}Quaritch"
KEPT = {
    "normal": "One space for each run, whatever was typed.",
    "nowrap": "The same, and on one line.",
    "pre-line": "The same, and a return is kept.",
    "pre": "All is kept, and no line is broken to fit.",
    "pre-wrap": "All is kept. What ends a line hangs past it. Unstated it is this.",
    "break-spaces": "All is kept, and what has no room goes on to the next line.",
}


def ladder(pen: Graphics, made: TextLayout, reading: Reading):
    """A bracket along the longest run of lines that end in a broken word, where it is more than one."""
    if len(run := reading.ladder) > 1:
        top, foot, x = reading.lines[run[0]].baseline - 9, reading.lines[run[-1]].baseline + 2, COLUMN + 7
        pen.stroke(RED)
        pen.stroke_width(1.3)
        pen.lines(np.array([(x, top, x, foot), (x - 4, top, x, top), (x - 4, foot, x, foot)]))
        pen.no_stroke()


def hyphens() -> Element:
    words, figures = broken(MATTERS), []
    for label, stated, code in HELD:
        shown, reading = setting(words, COLUMN, SIZE, ladder, room=8, text_wrap="pretty", text_align="justify", line_height="16px", **stated)
        count = f"{reading.hyphens} broken" + (f", {len(reading.ladder)} in a row" if len(reading.ladder) > 1 else "")
        figures.append(kit.figure(kit.well(shown, padding=(12, 0, 12, 7), place="start"), label=label, code=code,
                                  caption=f"{count}. Widest gap {reading.widest:.1f} spaces."))
    return kit.section("What holds a hyphen back", kit.comparison(figures, column_gap=12), minor=True,
                       note="Every hyphen that is held back is paid for in the gaps. A bracket is broken words on lines one after another.")


def names() -> Element:
    def shown(label: str, code: str, words: str, measure: float, marked: tuple[int, int] | None = None, **stated) -> Element:
        spans = [(*marked, dict(color=INK) | stated)] if marked else []
        made = layout(words, width=measure, font_size=13, font_family=FACE, line_height="18px", spans=spans)

        def draw(pen: Graphics):
            pen.fill(GREY)
            pen.text(made, 0, made.baseline)
        return kit.figure(kit.well(canvas(draw, width=measure, height=made.height), padding=12, place="start center"), label=label, code=code)
    whole = f"… {PRINCE[PRINCE.index('cut'):]}"
    loose = whole.replace("\u00a0", " ")
    who = loose.index("Mr. "), loose.index(", and render")
    return kit.section("What is kept whole", kit.comparison(
        shown("A name broken", "unstated", LECTURE, 190, PLACE),
        shown("Held by a span", "span(…, hyphenate_limit_chars=99)", LECTURE, 190, PLACE, hyphenate_limit_chars=99),
        shown("A name parted", '"Mr. E. P. Prince"', loose, 177, who),
        shown("Held by its spaces", r'"Mr.\u00a0E.\u00a0P.\u00a0Prince"', whole, 177, who)), minor=True)


def bounded(words: str, measure: float, size: float, **stated) -> Element:
    """Words in a measure between two hairlines, with what stands out past it in red."""
    made = layout(words, width=measure, font_size=size, font_family=f"{FACE}, {MINCHO}", line_height="17px", **stated)

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(HAIR)
        pen.rect(-1, 0, 1, made.height)
        pen.rect(measure, 0, 1, made.height)
        if made.overflow_start is None:
            pen.fill(INK)
            pen.glyphs(made, [made.rest(glyph)._replace(fill=RED if glyph.x + glyph.advance > measure + 0.5 else None) for glyph in made.glyphs])
        else:
            pen.fill(INK)
            pen.text(made, 0, made.baseline)
    return canvas(draw, width=measure, height=made.height)


def longest() -> Element:
    def narrow(stated: dict) -> Element:
        # Made as narrow as it goes, an element shows whether a word that may be broken counts as one that may be.
        # It stands in a row, where its height is that of its broken lines: in a column it would be that of one.
        return row(box(text("type", font_family=FACE, font_size=12, line_height="13px", color=INK, **stated), width="min-content",
                       background=kit.PALETTE.cell, padding=(4, 7)), align_items="flex-start")
    rows = []
    for name, value, stated in WAYS:
        rows.append((text(name, classes="code"), text(value, classes="code", color=INK),
                     *(bounded(words, measure, 13, **stated) for measure, words in LONG.values()), narrow(stated)))
    return kit.section("Where a word is broken that no line has room for", kit.table(
        rows, heads=("", "", *LONG, "As narrow as it goes"), left=range(1, 6),
        grid_template_columns="96px 96px 410px repeat(2, minmax(0px, 1fr)) 130px", column_gap=16), minor=True,
        note="Between hairlines is the measure, and red stands out past it. break-word and anywhere differ only in how narrow what holds the word may be made.")


def white_space() -> Element:
    measure, size = 114, 13

    def shown(value: str) -> Element:
        made = layout(SOURCE, width=measure, font_size=size, font_family=FACE, white_space=value, line_height="20px")
        keeps_returns = value.startswith(("pre", "break"))

        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(HAIR)
            pen.rect(-1, 0, 1, made.height)
            pen.rect(measure, 0, 1, made.height)
            pen.fill(INK)
            pen.text(made, 0, made.baseline)
            for glyph in made.glyphs:
                if not made.text[glyph.character].isspace():
                    continue
                middle, y = glyph.x + glyph.advance / 2, glyph.y - SMALL * size / 2
                color = RED if glyph.x + glyph.advance > measure + 0.5 else GREY
                if made.text[glyph.character] == "\t" and glyph.advance > 6:
                    pen.stroke(color)
                    end = glyph.x + glyph.advance - 1.5
                    pen.lines(np.array([(glyph.x + 1, y, end, y), (end - 3, y - 2.5, end, y), (end - 3, y + 2.5, end, y)]))
                    pen.no_stroke()
                else:
                    pen.fill(color)
                    pen.circle(middle, y, 1.1)
            pen.fill(GREY)
            pen.text_style(kit.SANS, 11)
            for line in made.lines:
                if keeps_returns and "\n" in made.text[line.start:line.end]:
                    pen.text("↵", line.left + line.width + 3, line.baseline)
        return kit.figure(kit.well(canvas(draw, width=measure, height=6 * 20), padding=(12, 0, 8, 12), place="start", overflow="hidden"),
                          label=value, caption=KEPT[value])
    return kit.section("What is left of the white space", kit.comparison(map(shown, KEPT), column_gap=12), code="white_space=…", minor=True,
                       note="One source: a tab before the number of volumes, an empty line, two spaces to step in and sixteen to push a word along. A dot is a space.")


def section() -> Element:
    return kit.section("What may break, and what is kept", hyphens(), names(), longest(), white_space(), index=5,
                       note="A line can only end where something lets it.")
