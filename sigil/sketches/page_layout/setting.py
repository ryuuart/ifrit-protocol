"""How the type of the page is chosen: a line of 45 to 75 characters takes a size for each width, and four sizes meet on one baseline."""

from functools import cache
from typing import Any

from sigil import kit
from sigil.elements import Element, box, canvas, grid, text
from sigil.signals import computed
from sigil.text import layout
from . import report
from .report import PLANS, across, wide

#: The sizes that are tried in a column of each division, and the four that share a baseline, each with its leading.
TRIED = (9, 11, 13, 16, 20, 24, 26, 32)
LEADED = ((9, 12), (13, 18), (20, 24), (32, 36))
GOOD = range(45, 76)
MEET = 72
RED, HAIR = kit.PALETTE.warm, kit.PALETTE.rule

#: What each of the four says, to the length that fills its column.
SAID = {
    32: "Four sizes of type stand level again every 72 px, since the leading of each goes into 72 a whole number of times.",
    20: "Here 12, 18, 24 and 36 do. They are level on the sixth line of the smallest, on the fourth of the next, on the third of this one and on "
        "every other of the largest. Between those lines nothing agrees, and nothing has to: each column keeps the pace that its own size asks for.",
    13: "A line of small type stands closer to the next than a line of large type does, so sizes that are set side by side fall out of step at once. "
        "A reader who looks across from a note to the text beside it, or from the text to an opening set large, sees two edges that nearly meet, "
        "which is worse than two that plainly do not. Leadings chosen together bring them back in step, and the eye needs no more than that: one line "
        "in four of this column, where a paragraph can begin and a picture can end. What stands between two of the red rules may then be moved from one "
        "column to another without anything beside it being moved.",
    9: "One thing more is needed. A leading is more than the letters are high, and half of what it adds goes over them and half under. That half is "
       "another for each size, and so is what a face keeps under its letters, so four columns that begin at one height have their first letters at "
       "four. No setting of the type says that a first line is to stand on a rule. The sheet asks the layout where the baseline of a line of each "
       "size is, takes that from the leading, and lets the column down by what is left. It is a small distance, no more than a few px, and it is the "
       "whole of the difference between columns that are led alike and columns that stand on one line. Below each column is how far it came down. From "
       "there on the leading alone keeps it in step, for as many lines as the page has.",
}


@cache
def characters(size: float, units: int, unit: float) -> int:
    """How many characters of the page's own paragraph go to a line that many units long, over enough lines that the last counts for little."""
    words = " ".join([report.ENGLISH.paragraph] * 6)
    return round(len(words) / len(layout(words, font_family=kit.SANS, font_size=size, width=units * unit).lines))


def crossing(columns: Any, unit: float) -> Element:
    """Every size in a column of every division, as the characters a line of it holds: in ink where that is a line that reads well.

    The division that is on is marked over its column.
    """
    def cell(size: int, many: int) -> Element:
        held = characters(size, wide(many), unit)
        return text(f"{held}", color=kit.PALETTE.figure if held in GOOD else kit.PALETTE.sky, font_weight=700 if held in GOOD else 400)

    def head(many: int) -> Element:
        return text(f"{many} × {wide(many)}", color=computed(lambda: RED if columns() == many else kit.PALETTE.ash))
    return kit.table([(f"{size} px", *(cell(size, many) for many in PLANS)) for size in TRIED], heads=("Set at", *map(head, PLANS)))


def set_at(columns: Any, unit: float) -> Any:
    """What the page's paragraph is set in now, in words, and whether that reads well in every division."""
    units, held = {}, {}
    for many, (size, _, lines) in report.SETTINGS.items():
        units[many] = (across(report.reach(PLANS[many], "I")[1], many) - report.BETWEEN * (lines - 1)) // lines
        held[many] = characters(size, units[many], unit)
    long = [f"{many}" for many, count in held.items() if count not in GOOD]

    def told() -> str:
        many = columns()
        size, leading, lines = report.SETTINGS[many]
        return (f"The page's paragraph is set at {size} on {leading}, in {'two columns' if lines == 2 else 'lines'} of {units[many]} units: {held[many]} characters. "
                + (f"Of the six divisions, {' and '.join(long)} is out of that range." if long else "The six divisions are all within that range."))
    return computed(told)


def baselines() -> Element:
    """Four sizes side by side, let down onto one set of rules, 12 apart and red where all four stand."""
    high = 3 * MEET
    widths = (2, 3, 3, 4)

    def rules(pen):
        for place in range(high // 12 + 1):
            pen.stroke(RED if place % (MEET // 12) == 0 and place else HAIR)
            pen.line(0, place * 12 + 0.5, pen.width, place * 12 + 0.5)

    def column(size: int, leading: int, span: int) -> Element:
        stands = layout("H", font_family=kit.SANS, font_size=size, line_height=f"{leading}px").baseline
        return box(
            box(text(SAID[size], font_size=size, line_height=f"{leading}px", translate_y=leading - stands), height=high),
            text(f"{size} on {leading}, let down by {leading - stands:.1f}", classes="caption", margin=(8, 0, 0)),
            grid_column=f"span {span}", min_width=0)

    return box(canvas(rules, position="absolute", left=0, right=0, top=0, height=high + 1),
               grid((column(*each, span) for each, span in zip(LEADED, widths)), grid_template_columns="repeat(12, minmax(0, 1fr))", column_gap=20),
               position="relative")
