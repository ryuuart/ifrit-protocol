"""The edge a column of type seems to have, which its marks blur, and the way its lines are read, which may turn about within one."""

from itertools import groupby, pairwise

from paragraph_setting.measured import squinted
from paragraph_setting.words import FACE, HAIR, HEBREW, INK, MARGINS, RED, broken
from sigil import Graphics, kit
from sigil.elements import Element, canvas, row
from sigil.text import layout

SIZE, PITCH, MEASURE = 14, 19, 226
NEAR = 3                                       # lines shown near to
# Marks that are little more than white, and how much of each stands out past the line.
WHOLE = {"-": (0, 1), ",.;": (0, 1), "‘’": 1}
HALF = {marks: tuple(share / 2 for share in shares) if isinstance(shares, tuple) else shares / 2 for marks, shares in WHOLE.items()}
HUNG = [
    ("All within", "unstated", {}, "The edge has a notch at every mark."),
    ("Half out", 'hanging_marks={"-": (0, 0.5), …}', dict(hanging_marks=HALF), "Two edges, and the eye settles between them."),
    ("Whole", 'hanging_marks={"-": (0, 1), …}', dict(hanging_marks=WHOLE), "The letters are what lines up."),
    ("By CSS’s words", 'hanging_punctuation="first force-end"', dict(hanging_punctuation="first force-end"), "Stops and commas, and no hyphen."),
]

# "William Morris (William Morris) founded the Kelmscott Press in 1891 at Hammersmith in London, and printed 53 books at it in seven years."
MORRIS = "ויליאם מוריס (William Morris) ייסד בשנת 1891 את בית הדפוס Kelmscott Press בהמרסמית׳ שבלונדון, והדפיס בו 53 ספרים בשבע שנים."
# "Golden Type is Morris's first letter, and it was cut after the letter of Nicholas Jenson of Venice, of the year 1470."
GOLDEN = "Golden Type היא האות הראשונה של מוריס, והיא נחתכה לפי האות של Nicholas Jenson מוונציה, משנת 1470."


def hung() -> Element:
    words = broken(MARGINS)

    def shown(label: str, code: str, stated: dict, caption: str) -> Element:
        made = layout(words, width=MEASURE, font_size=SIZE, font_family=FACE, line_height=f"{PITCH}px", text_align="justify", text_wrap="pretty",
                      max_lines=9, **stated)
        apart, close, far = 10, 3.2, 0.52
        last = [made.text[line.start:line.end].rstrip()[-1] for line in made.lines]
        first = max(range(len(last) - NEAR + 1), key=lambda at: len({*last[at:at + NEAR]} & {*"\u00ad,.;"}))

        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(HAIR)
            pen.rect(apart - 1, 0, 1, made.height)
            pen.rect(apart + MEASURE, 0, 1, made.height)
            pen.fill(INK)
            pen.text(made, apart, made.baseline)

        def enlarged(pen: Graphics):
            """The right edge where lines one after another end in the most kinds of mark, near to."""
            pen.scale(close)
            pen.translate(-(MEASURE - 26), -made.lines[first].top - 3)
            pen.no_stroke()
            pen.fill(HAIR)
            pen.rect(MEASURE, 0, 1 / close, made.height)
            pen.fill(INK)
            pen.text(made, 0, made.baseline)

        def small(pen: Graphics):
            pen.scale(far)
            pen.fill("#000000")
            pen.text(made, apart, made.baseline)
        shut = squinted(canvas(small, width=(MEASURE + 2 * apart) * far, height=made.height * far), SIZE * far)
        near = canvas(enlarged, width=(26 + 8) * close, height=(NEAR * PITCH - 5) * close, overflow="hidden")
        return kit.figure(kit.well(canvas(draw, width=MEASURE + 2 * apart, height=made.height), padding=(12, 0)),
                          kit.well(row(near, shut, gap=20, align_items="center"), padding=(10, 0)), label=label, code=code, caption=caption)
    return kit.section("Marks past the edge", kit.comparison((shown(*each) for each in HUNG), column_gap=12), minor=True,
                       note="Three line ends near to, and the same column with the eyes half shut.")


def read_through() -> Element:
    measure, size = 296, 17

    def shown(label: str, code: str, words: str, caption: str, **stated) -> Element:
        made = layout(words, width=measure, font_size=size, font_family=HEBREW, line_height="40px", text_align="start", **stated)
        placed = []
        for word in made.words:
            # A bracket stands at the other end of its word where the two are read opposite ways.
            inked = [glyph for glyph in word if made.text[glyph.character].isalnum()]
            if inked:
                left, right = min(glyph.x for glyph in inked), max(glyph.x + glyph.advance for glyph in inked)
                placed.append((min(glyph.character for glyph in inked), inked[0].line, (left + right) / 2))
        placed.sort()

        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(INK)
            pen.text(made, 0, made.baseline)
            pen.text_style(kit.SANS, 10, font_weight=700)
            pen.text_align("center")
            for at, (_, line, middle) in enumerate(placed, 1):
                pen.text(f"{at}", middle, made.lines[line].baseline + 24)
            for line, of_line in groupby(placed, lambda word: word[1]):
                points, y = [middle for _, _, middle in of_line], made.lines[line].baseline + 6
                pen.no_fill()
                pen.stroke(RED)
                pen.stroke_width(1.2)
                for here, there in pairwise(points):
                    passed = any(min(here, there) < point < max(here, there) for point in points)
                    dip = 9 if passed else 0
                    pen.bezier(here, y, here, y + dip, there, y + dip, there, y)
                pen.no_stroke()
                pen.fill(RED)
                for point in points:
                    pen.circle(point, y, 1.8)
        return kit.figure(kit.well(canvas(draw, width=measure, height=made.height), padding=12, place="start center"), label=label, code=code, caption=caption)
    return kit.section("The way a line is read", kit.comparison(
        shown("Hebrew first", "unstated", MORRIS, "The first letter says it: from the right. The two words in brackets are read from the left."),
        shown("Told the other way", 'direction="ltr"', MORRIS, "Each run is in order, and the runs are not.", direction="ltr"),
        shown("English first", "unstated", GOLDEN, "The first letter says it, and is wrong."),
        shown("Told so", 'direction="rtl"', GOLDEN, "Hebrew that starts with a name.", direction="rtl"), column_gap=12), minor=True,
        note="Numbers are the order the words are read in. Red goes from each to the next, and dips where it passes over others.")


def section() -> Element:
    return kit.section("The edge, and which way it is read from", hung(), read_through(), index=10,
                       note="A line ends where it looks to end.")
