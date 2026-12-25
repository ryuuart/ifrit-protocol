"""Lines, faces and forms: what CSS's words for type do to one line of it, each shown over the call that did it.

The lines drawn with letters, their five styles, their colour, thickness and
place; whose line it is where one is drawn round another; letters leant over,
thickened and narrowed by hand; the small capitals and figures a face holds;
the case a text is set in; spans raised and sunk; and a grade that swells
along a word whose letters stay where they were set.

EDIT THESE FIRST
  LINE — the colour of every line that states one.
  SERIF — the face of the forms. One that lacks a form is set as it is.
  LEAN — the angle of the letters leant over by hand.
"""

import math

from sigil import kit, sketch
from sigil.elements import Tree, box, row, rule, span, text

PAPER, INK, FAINT, LINE = "#f6f4ef", "#1d1b19", "#615c54", "#c74d33"
SERIF = "'Iowan Old Style', 'Noto Serif', Palatino, serif"
HELD = "'STIX Two Text', 'Noto Serif', serif"
SANS = "'Helvetica Neue', Inter, Helvetica, Arial, sans-serif"
MINCHO = "'Hiragino Mincho ProN', 'Hiragino Mincho Pro', serif"
LEAN = "20deg"
MEASURE = 560

STYLESHEET = [
    kit.stylesheet(kit.DARK, plain=True),
    rule(":root", font_family="system-ui", font_variation_settings="'opsz' 17"),
    rule(".stage", padding=(44, 64, 24, 48)),
    rule(".header", gap=8),
    rule(".paper", background=PAPER, color=INK, padding=22, gap=20, line_height="normal", font_variation_settings="",
         width=MEASURE + 44),
    rule(".rule", height=1, background=FAINT),
    rule(".figure", gap=10, align_items="flex-start"),
    rule(".label", font_family=SANS, font_size=15, letter_spacing=0.6, color=LINE),
    rule(".code", font_family=SANS, font_size=12.5, color=FAINT, width=MEASURE, margin_bottom=2),
    rule(".shown", font_family=SERIF, font_size=25),
]
CALL = [rule(".figure", gap=8), rule(".label", font_family=SANS, font_size=10.5, font_weight=400, letter_spacing=0, color=FAINT)]


def shown(call: str, *words, columns: int = 4, **declared):
    """One line of type over the call that set it, a share of the measure wide."""
    return kit.figure(text(*words, classes="shown", **declared), label=call, stylesheet=CALL,
                      width=(MEASURE - 14 * (columns - 1)) / columns)


def panel(label: str, code: str, *rows):
    return kit.figure([row(each, gap=14, align_items="flex-end") for each in rows], label=label, code=code)


def lines():
    return panel(
        "LINES", "text_decoration: which lines, then a style, a colour and a thickness in any order.",
        [shown('"underline"', "Agility", text_decoration="underline"),
         shown('"overline"', "Agility", text_decoration="overline"),
         shown('"line-through"', "Agility", text_decoration="line-through"),
         shown('"underline overline"', "Agility", text_decoration="underline overline")],
        [shown(f'"underline {style} {LINE} 2px"', "Agility", columns=4,
               text_decoration=f"underline {style} {LINE} 2px") for style in ("double", "dotted", "dashed", "wavy")],
        [shown("text_decoration_line, _style, _color, _thickness", "Agility", text_decoration_line="overline",
               text_decoration_style="solid", text_decoration_color=LINE, text_decoration_thickness="12%"),
         shown("text_underline_offset=\n\"0.3em\"", "Agility", text_decoration="underline", text_underline_offset="0.3em"),
         shown("text_underline_position=\n\"under\"", "Agility", text_decoration="underline", text_underline_position="under"),
         shown("text_decoration_skip_ink=\n\"none\"", "Agility", text_decoration="underline",
               text_decoration_skip_ink="none")])


def whose():
    def nested(call: str, **inner):
        return shown(call, "one ", span("word", **inner), " in it", columns=3, text_decoration=f"underline {LINE} 2px")

    return panel(
        "WHOSE LINE", "A line belongs to what asked for it, and runs on in its colour through all the text in that.",
        [nested('span color="#2b62b8"', color="#2b62b8"), nested('span text_decoration="none"', text_decoration="none"),
         nested('span "overline #2b62b8 2px"', text_decoration="overline #2b62b8 2px")])


def faces():
    return panel(
        "FACES", "Leant over, thickened and narrowed as the letters are set, so the next one follows.",
        [shown('font_style="italic"', "Ragged", font_style="italic"),
         shown('"oblique"', "Ragged", font_style="oblique"),
         shown(f'"oblique {LEAN}"', "Ragged", font_style=f"oblique {LEAN}"),
         shown('"oblique -12deg"', "Ragged", font_style="oblique -12deg")],
        [shown("font_weight=900", "明朝体", font_family=MINCHO, font_weight=900, lang="ja"),
         shown('…, font_synthesis="style"', "明朝体", font_family=MINCHO, font_weight=900, font_synthesis="style", lang="ja"),
         shown("horizontal_scale=0.75", "Ragged", horizontal_scale=0.75),
         shown("horizontal_scale=1.2", "Ragged", horizontal_scale=1.2)])


def forms():
    return panel(
        "FORMS", "The font_variant words ask a face for the forms it holds. None is made up where it holds none.",
        [shown('caps "small-caps"', "Folio 1637", font_variant_caps="small-caps"),
         shown('caps "all-small-caps"', "Folio 1637", font_variant_caps="all-small-caps"),
         shown('numeric "oldstyle-nums"', "Folio 1637", font_variant_numeric="oldstyle-nums"),
         shown('numeric "diagonal-fractions"', "1/2 7/16", font_family=HELD, font_variant_numeric="diagonal-fractions")],
        [shown('ligatures "normal"', "fish, afloat"),
         shown('ligatures "none"', "fish, afloat", font_variant_ligatures="none"),
         shown('position "super", "sub"', "x", span("12", font_variant_position="super"), " + y",
               span("12", font_variant_position="sub"), font_family=HELD),
         shown('east_asian "traditional"', "国学 ", span("国学", font_variant_east_asian="traditional"),
               font_family=MINCHO, lang="ja")],
        [shown('emoji "text"', "\u2600 \u2764 \u2702", font_variant_emoji="text"),
         shown('emoji "emoji"', "\u2600 \u2764 \u2702", font_variant_emoji="emoji"),
         shown('numeric "slashed-zero"', "2070", font_family="'Noto Serif', 'Hiragino Mincho ProN'", font_variant_numeric="slashed-zero"),
         shown('numeric "tabular-nums"', "1117", font_family="system-ui", font_variant_numeric="tabular-nums")])


def cases():
    written = "Straße 5"
    return panel(
        "CASE", "text_transform sets other letters than those written, by the rules of the language.",
        [shown("none", written, lang="de"), shown('"uppercase"', written, text_transform="uppercase", lang="de"),
         shown('"lowercase"', written, text_transform="lowercase", lang="de"),
         shown('"capitalize"', "an island", text_transform="capitalize", lang="en")])


def raised():
    small = dict(font_size=15)

    def at(call: str, align, **declared):
        return shown(call, "Ab", span("up", vertical_align=align, **{**small, **declared}), columns=7,
                     background="#e9e4d8")

    return panel(
        "RAISED AND SUNK", "vertical_align of a span at 15 in a line at 25. It keeps its size, so an exponent states one.",
        [at('"super"', "super"), at('"sub"', "sub"), at('"text-top"', "text-top"), at('"middle"', "middle"),
         at('"text-bottom"', "text-bottom"), at('"0.5em"', "0.5em"), at('"-25%"', "-25%")],
        [shown("an exponent and an index", "E = mc", span("2", vertical_align="super", font_size="0.62em"), ",  H",
               span("2", vertical_align="sub", font_size="0.62em"), "O", columns=2),
         shown("a line runs at one height through both", "mc", span("2", vertical_align="super", font_size="0.62em"),
               " and H", span("2", vertical_align="sub", font_size="0.62em"), "O", columns=2,
               text_decoration=f"underline {LINE} 2px", text_decoration_skip_ink="none")])


def columns():
    def column(call: str, **declared):
        return kit.figure(text("縦に組む Ag", writing_mode="vertical-rl",
                               font_family=MINCHO, font_size=22, height=140, text_decoration=f"underline {LINE} 2px",
                               **declared), label=call, stylesheet=CALL, width=(MEASURE - 56) / 5)

    return kit.figure(
        row(column('lang="ja"', lang="ja"), column('lang="zh"', lang="zh"),
            column('position "left"', lang="ja", text_underline_position="left"),
            column("offset -5", lang="ja", text_underline_offset=-5),
            column('…, skip_ink "all"', lang="ja", text_underline_offset=-5, text_decoration_skip_ink="all"), gap=14),
        label="IN COLUMNS",
        code="A column is underlined at the right for Japanese, at the left for Chinese, or where the text says.")


def paper(first, *panels):
    """Panels one under another on one sheet of paper, ruled apart."""
    return box(first, ((box(classes="rule"), each) for each in panels), classes="paper")


def swell(time: float):
    """A word whose letters thicken one after another, in a text set once."""
    def thickened(piece):
        return dict(font_variation_settings=f"'GRAD' {560 + 160 * math.sin(math.tau * (time / 2 - piece.index / 11)):.0f}")

    return kit.figure(
        text("One grade a letter", font_family="system-ui", font_size=44, font_variation_settings="'opsz' 28",
             move=thickened),
        label="ONE LETTER'S AXIS",
        code="font_variation_settings answered for each piece. The grade thickens a letter and leaves its advance, so "
             "no letter moves.")


@sketch(size=(1360, 1120), capture_at=0.4)
class LinesAndForms:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.left = paper(lines(), whose(), faces(), columns())
        self.right = (forms(), cases(), raised())

    def draw(self):
        self.tree.render(kit.stage(
            row(self.left, paper(*self.right, swell(self.context.clock.time)), gap=40, align_items="flex-start"),
            title="Lines, faces and forms",
            subtitle="CSS's words for what is drawn with letters and which letters are drawn"))
        return self.tree
