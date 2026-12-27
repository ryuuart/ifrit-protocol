"""Where a line ends: three ways to break crossed with two edges and with words that may be broken, each counted, and what stands at an edge."""

from collections.abc import Mapping

from paragraph_setting.measured import half_shut, ledger, setting
from paragraph_setting.words import FACE, HEBREW, HEBREW_TITLE, NEWS, PRINCE, RED, RIVERS, broken
from sigil import kit
from sigil.elements import Element, column, row, text

MEASURE, SIZE, SHARE = 173, 11.5, 0.44
BREAKS = "wrap", "pretty", "balance"
EDGES = {"Ragged": ("start", False), "Ragged, words broken": ("start", True), "Justified": ("justify", False), "Justified, words broken": ("justify", True)}
COUNTED = {"rag": "rag, em", "widest": "widest gap", "river": "river", "ladder": "ladder", "hyphens": "hyphens"}


def crossing() -> Element:
    cells, counts = {}, {}
    for text_wrap in BREAKS:
        for edge, (text_align, may_break) in EDGES.items():
            words = broken(RIVERS) if may_break else RIVERS
            style = dict(text_wrap=text_wrap, text_align=text_align, line_height="14px")
            shown, reading = setting(words, MEASURE, SIZE, **style)
            cells[text_wrap, edge] = row(shown, half_shut(words, MEASURE, SIZE, SHARE, **style), gap=10, align_items="flex-start")
            counts[text_wrap, edge] = ledger(reading)
    # A line that reaches both edges has no rag, and one set to a ragged edge no gap that was opened.
    worst = {name: max(each[name] for each in counts.values()) for name in COUNTED}

    def counted(count: Mapping[str, float], justified: bool) -> Element:
        def cell(name: str) -> Element:
            value = count[name]
            silent = name == "rag" and justified or name in ("widest", "river") and not justified
            said = "–" if silent else f"{value:.2f}" if name in ("rag", "widest") else f"{value}"
            return column(text(said, classes="output", **({"color": RED, "font_weight": 700} if value == worst[name] and value and not silent else {})),
                          text(COUNTED[name], classes="caption", font_size=10), gap=1)
        return row(map(cell, COUNTED), justify_content="space-between", width="100%")

    rows = [(column(text(text_wrap, font_weight=700, font_size=13), text(note, classes="caption"), gap=4),
             *(column(kit.well(cells[text_wrap, edge], padding=10, place="start"), counted(counts[text_wrap, edge], text_align == "justify"), gap=8)
               for edge, (text_align, _) in EDGES.items()))
            for text_wrap, note in zip(BREAKS, ("Each line takes all it can hold.", "The whole is weighed, for the least ragged edge.",
                                                "The narrowest measure that takes no more lines. It is for headings."))]
    return kit.table(rows, heads=("text_wrap=…", *EDGES), left=range(1, 5), grid_template_columns="84px repeat(4, minmax(0px, 1fr))", column_gap=14)


def edges() -> Element:
    def titled(words: str, family: str, size: float, text_align: str) -> Element:
        shown, _ = setting(words, 108, size, font_family=family, text_align=text_align, text_wrap="wrap", line_height="17px")
        return kit.well(shown, padding=(10, 5), place="start center")
    ways = "start", "end", "left", "right", "center", "justify"
    rows = [(name, *(titled(words, family, size, way) for way in ways))
            for name, words, family, size in (("English", NEWS, FACE, 11), ("Hebrew", HEBREW_TITLE, HEBREW, 13))]
    return kit.section("At which edge", kit.table(rows, heads=("text_align=…", *ways), left=range(1, 7),
                                                  grid_template_columns="58px repeat(6, minmax(0px, 1fr))", column_gap=8),
                       note="Start is the side a language reads from, and left is the left of the page.", minor=True)


def last_lines() -> Element:
    def closed(word: str) -> Element:
        shown, _ = setting(PRINCE, 190, 12, text_align="justify", text_align_last=word, text_wrap="pretty", line_height="16px")
        return kit.figure(kit.well(shown, padding=(10, 8), place="start center"), code=f'"{word}"')
    return kit.section("How the last line stands", kit.comparison(
        map(closed, ("start", "center", "end", "justify")), columns=2, column_gap=12), code="text_align_last=…", minor=True)


def section() -> Element:
    return kit.section(
        "Where a line ends", crossing(), kit.columns(edges(), last_lines(), spans=(8, 4)), index=3,
        note=f"One passage, {MEASURE} wide. Rag is how far the lengths of its lines scatter, the last left out. A river is gaps of a space and a half under one another, "
             "in lines, and a ladder is broken words on one line after another. The worst of each count is red.")
