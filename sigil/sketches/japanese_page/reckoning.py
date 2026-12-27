"""Where the squares of the spread went: an account of every one, and how full each column could be set."""

from japanese_page.opening import COLUMNS, DEPTH, told
from japanese_page.squares import FACE, GREY, HAIR, INK, RED, ROSE
from sigil import Graphics, kit
from sigil.elements import canvas, column, span, text

WHY = {
    "headline": "the headline, over both tiers",
    "figure": "the cat, and the half em kept round it",
    "uneven": "beside the cat: cut to whole squares, or under three",
    "characters": "characters, one to a square",
    "noted": "two notes in half the size",
    "indents": "one em at the head of each paragraph",
    "ends": "after the last word of each paragraph",
    "barred": "at a foot: a bracket may not open the next, and took one along",
    "house": "the same for a small kana, by this house's own list",
    "kept": "at a foot: a word under one reading went over whole",
    "parts": "at a foot: less than a square, from readings and notes",
    "readings": "opened under a reading longer than its word",
    "brackets": "a bracket after a space, and a comma before a bracket",
    "hung": "stops that stand past the foot",
}
NAMES = dict(figure="cat", uneven="uneven edge", noted="notes", ends="paragraph ends", barred="barred", house="barred here", kept="kept whole", parts="parts of one",
             brackets="blanks shared")
COSTS = "barred", "house", "kept", "parts", "readings", "brackets", "hung"
LEFT = COSTS[:4]


def signed(value: float) -> str:
    return f"{value:+.4g}".replace("-", "\N{MINUS SIGN}") if value < 0 else f"{value:.4g}"


def red(name: str) -> dict:
    """What a rule costs is said in red."""
    return dict(color=RED, font_weight=700) if name in COSTS else {}


def feet(pen: Graphics):
    """Every stretch of the spread from the first, hung from one head: as long as it was set, and the squares it was left with."""
    _, stretches = told()
    pitch, square = pen.width / len(stretches), (pen.height - 34) / DEPTH
    pen.no_stroke()
    for place, stretch in enumerate(stretches):
        left, wide = place * pitch, pitch - 1.5
        pen.fill(ROSE if stretch.cause in LEFT else HAIR)
        pen.rect(left, 0, wide, stretch.squares * square)
        pen.fill(INK)
        pen.rect(left, 0, wide, min(stretch.squares, stretch.squares - stretch.lack) * square)
        if stretch.cause == "hung":
            pen.fill(RED)
            pen.rect(left, stretch.squares * square, wide, -stretch.lack * square)
    pen.text_style(kit.SANS, 11)
    pen.text_align("left", "alphabetic")
    pen.fill(GREY)
    pen.text("first", 0, pen.height - 6)
    pen.text_align("right", "alphabetic")
    pen.text(f"{len(stretches)}th", pen.width, pen.height - 6)


def whole_squares(stretches: list):
    """The columns with a whole square left: the characters at the foot, those that open the next, and the one that had the room."""
    def said(words: str, first: bool = False):
        return text(span(words[:1], color=RED) if first else words[:1], words[1:], font_family=FACE, font_size=16, lang="ja")
    rows = [(said(stretch.foot), said(stretch.after, True), text(NAMES[stretch.cause], color=RED)) for stretch in stretches if stretch.cause in LEFT[:3]]
    return kit.table(rows, heads=("left at", "goes over", "why"), left=(1, 2), grid_template_columns="84px 84px 1fr")


def section():
    sums, stretches = told()
    held = sums._asdict()
    cost = sum(held[name] for name in COSTS)
    rows = [("the spread", f"{4 * COLUMNS} columns of {DEPTH}", signed(sums.squares)),
            *((text(NAMES.get(name, name), **red(name)), why, text(signed(held[name]), **red(name))) for name, why in WHY.items()),
            ("left over", "", f"{abs(sums.balance):.0f}")]
    short = sum(stretch.cause in LEFT and stretch.lack > 0.1 for stretch in stretches)
    taken, given = (sum(held[name] for name in COSTS if held[name] * sign > 0) for sign in (1, -1))
    return kit.section(
        "Where the squares went",
        kit.columns(
            column(kit.numeral(f"{cost:.3g}", "em", label="What the rules cost",
                        caption=f"over {sums.characters:.0f} characters. Readings and the feet of {short} columns take {taken:.3g}, and stops and brackets give {-given:.3g} back."), whole_squares(stretches), gap=30),
            kit.table(rows, heads=("", "", "em"), left=(1,),
                      grid_template_columns="116px minmax(0px, 1fr) 50px"),
            kit.figure(canvas(feet, width="100%", height=352), label=f"The {len(stretches)} stretches, as they were read",
                       caption="Ink is what was set, and grey the end of a paragraph. Pale red was left by a rule, and red stands past the foot. "
                               "The short ones stand over and under the cat."),
            spans=(3, 5, 4)),
        index=2, note="Every one is accounted for.")
