"""The lines that are drawn with letters: each kind in each style, where it stands, what it lets through, and whose it is."""

from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, row, span, text
from sigil.text import layout

from .faces import FLEX, STIX
from .pen import ASH, INK, RED

LINES = ["underline", "overline", "line-through", "underline overline"]
STYLES = ["solid", "double", "dotted", "dashed", "wavy"]
WORD = "typography"
MINCHO = "'Hiragino Mincho ProN', 'Noto Serif JP', serif"


def crossing() -> Element:
    """Which line down, how it is drawn across: a word of the one and a word of the other are the whole of each cell."""
    def cell(line: str, style: str) -> Element:
        return text(WORD, font_family=FLEX, font_size=40, line_height="62px", text_decoration=f"{line} {style} {RED} 2px")

    return kit.table([(text(line, classes="code", line_height="62px"), *(cell(line, style) for style in STYLES)) for line in LINES],
                     heads=("", *(text(style, classes="code") for style in STYLES)), left=[1, 2, 3, 4, 5], grid_template_columns="150px repeat(5, minmax(0px, 1fr))")


def places() -> Element:
    def one(code: str, **declared: object) -> Element:
        return kit.figure(text("jumpy", font_family=FLEX, font_size=58, line_height=1.45, **{"text_decoration": f"underline {RED}", **declared}), text(code, classes="code"))

    return kit.comparison(
        one("as the face has it"),
        one('thickness "12%"', text_decoration_thickness="12%"),
        one('thickness "from-font"', text_decoration_thickness="from-font"),
        one('offset "0.3em"', text_underline_offset="0.3em"),
        one('position "under"', text_underline_position="under"),
        one('skip_ink "none"', text_decoration_skip_ink="none"), columns=3)


def skipped() -> Element:
    """The tail of a p in its line, large: the gap on either side of it is as wide as the line is thick."""
    def draw(pen: Graphics) -> None:
        line = layout("opq", font_family=FLEX, font_size=190, color=INK, text_decoration=f"underline {RED} 14px", text_underline_offset="0.09em")
        pen.fill(INK)
        pen.text(line, 0, 128)

    return kit.figure(canvas(draw, height=186), caption="What reaches into a line under it has room there: on either side as much as the line is thick.")


def whose() -> Element:
    def one(code: str, *said: object) -> Element:
        return kit.figure(text(*said, font_family=STIX, font_size=27, line_height="52px", text_decoration=f"underline {RED} 2px", white_space="nowrap"), text(code, classes="code"))

    return kit.comparison(
        one("a larger word, span font_size=44", "one ", span("word", font_size=44, line_height=0), " in it"),
        one("a word of another colour", "one ", span("word", color=ASH), " in it"),
        one('a word with "none"', "one ", span("word", text_decoration="none"), " in it"),
        one("a word with a line of its own", "one ", span("word", text_decoration=f"overline {INK} 2px"), " in it"),
        one("an exponent", "mc", span("2", vertical_align="super", font_size="0.62em", line_height=0), " and H", span("2", vertical_align="sub", font_size="0.62em", line_height=0), "O"),
        one("another script, by the same line", "one حرف in it"), columns=3)


def columns() -> Element:
    def one(code: str, **declared: object) -> Element:
        return box(text("縦に組む Ag", writing_mode="vertical-rl", font_family=MINCHO, font_size=25, height=172, text_decoration=f"underline {RED} 2px", **declared),
                   text(code, classes="code"), gap=10, align_items="flex-start")

    return row(one('lang\n"ja"', lang="ja"), one('lang\n"zh"', lang="zh"), one('position\n"left"', lang="ja", text_underline_position="left"),
               one("offset\n\u22125", lang="ja", text_underline_offset=-5), one('skip_ink\n"all"', lang="ja", text_underline_offset=-5, text_decoration_skip_ink="all"),
               justify_content="space-between")


def parts() -> list[Element]:
    return [
        kit.section("Lines drawn with letters", crossing(), code='text_decoration="underline wavy #e4002b 2px"', note="Which line, down. How it is drawn, across."),
        kit.columns(
            kit.section("Where it stands", places(), note="And how thick."),
            kit.section("What it lets through", skipped()),
            spans=(8, 4)),
        kit.columns(
            kit.section("Whose line it is", whose(), note="It belongs to the text that asked for it, and runs at one height and in one colour under all that text holds."),
            kit.section("Beside a column", columns(), note="At the right for Japanese, at the left for Chinese."), spans=(8, 4)),
    ]
