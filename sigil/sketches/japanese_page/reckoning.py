"""Where the squares of the spread went: an account of every one, and how full each column could be set."""

from japanese_page.opening import COLUMNS, DEPTH, told
from japanese_page.squares import GREY, HAIR, INK, RED, ROSE
from sigil import Graphics, kit
from sigil.elements import canvas, text

WHY = {
    "headline": "the headline, over both tiers",
    "figure": "the cat, and the half em kept round it",
    "characters": "characters, one to a square",
    "noted": "two notes in half the size",
    "indents": "one em at the head of each paragraph",
    "ends": "after the last word of each paragraph",
    "carried": "left at a foot, where a stop took its neighbour along",
    "readings": "opened under a reading longer than its word",
    "marks": "given back by two marks that meet",
    "hung": "a stop that stands past its foot",
}
NAMES = dict(noted="notes", ends="paragraph ends", marks="marks that share")
COSTS = "carried", "readings", "marks", "hung"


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
        pen.fill(ROSE if stretch.cause == "carried" and stretch.lack > 0.1 else HAIR)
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


def section():
    sums, stretches = told()
    held = sums._asdict()
    cost = sum(held[name] for name in COSTS)
    rows = [("squares of the spread", f"{4 * COLUMNS} columns of {DEPTH}", signed(sums.squares)),
            *((text(NAMES.get(name, name), **red(name)), why, text(signed(held[name]), **red(name))) for name, why in WHY.items()),
            ("left over", "", f"{abs(sums.balance):.0f}")]
    carried = sum(stretch.cause == "carried" and stretch.lack > 0.1 for stretch in stretches)
    hung = sum(stretch.cause == "hung" for stretch in stretches)
    return kit.section(
        "Where the squares went",
        kit.columns(
            kit.numeral(f"{cost:.3g}", "em", label="What the rules cost",
                        caption=f"of {sums.characters:.0f} characters. {carried} columns are left short at the foot, and {hung} has a stop past it."),
            kit.table(rows, heads=("", "", "em"), left=(1,),
                      grid_template_columns="150px minmax(0px, 1fr) 60px"),
            kit.figure(canvas(feet, width="100%", height=296), label=f"The {len(stretches)} stretches, as they were read",
                       caption="Ink is what was set, and grey the end of a paragraph. Pale red was left by a rule, and red stands past the foot. "
                               "The short ones stand over and under the cat."),
            spans=(3, 5, 4)),
        index=2, note="Every one is accounted for.")
