"""The forms of a face where they are of use: a founder's bill, a text with years and notes in it, small capitals, and case by language."""

from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, row, span, text
from sigil.text import installed, layout

from .faces import FLEX, STIX, at
from .pen import ASH, INK, RED, drawn, filled, measured, outline, stroked, words

MINCHO = "'Hiragino Mincho ProN', 'Noto Serif JP', serif"
NOTO = "'Noto Serif', 'Hiragino Mincho ProN', serif"

# -- A bill ------------------------------------------------------------

# What a founder was asked for: how many, what, and the price of one.
BILL = [(117, "punches, roman and italic", 1.15), (171, "matrices, struck and fitted", 0.41), (711, "pounds of pica roman", 1.10), (117, "pounds of long primer", 1.17),
        (71, "pounds of brevier", 1.71), (17, "pounds of quads and spaces", 0.71), (1, "carriage to the office", 11.10)]
TOTAL = sum(number * price for number, _, price in BILL)


def bill(figures: str) -> Element:
    """The bill with its figures one way, and red lines where the columns of figures are when all are of one width."""
    size, tall, wide = 14, 21, 420
    face = dict(font_family=FLEX, font_size=size, font_variant_numeric=figures)
    figure = layout("0", font_family=FLEX, font_size=size, font_variant_numeric="tabular-nums").width
    comma = layout(".", font_family=FLEX, font_size=size).width

    def draw(pen: Graphics) -> None:
        def right(said: str, x: float, y: float, **declared: object) -> None:
            style = {**face, **declared}
            filled(pen, INK)
            drawn(pen, outline(said, **style), x - layout(said, **style).width, y)

        foot = tall * len(BILL)
        for edge, whole in ((wide, 4), (wide - 100, 2)):
            for place in range(whole + 3):
                x = edge - place * figure - (comma if place > 1 else 0) - (comma if place > 4 else 0)
                stroked(pen, RED, 0.5)
                pen.line(x, 0, x, foot + (30 if whole == 4 else 0))
        for down, (number, what, price) in enumerate(BILL):
            y = tall * (down + 1) - 6
            right(f"{number}", 40, y)
            filled(pen, INK)
            drawn(pen, outline(what, font_family=FLEX, font_size=size), 52, y)
            right(f"{price:.2f}", wide - 100, y)
            right(f"{number * price:,.2f}", wide, y)
        stroked(pen, INK, 1)
        pen.line(0, foot + 2, wide, foot + 2)
        right(f"{TOTAL:,.2f}", wide, foot + 22, font_weight=700)

    return canvas(draw, width=wide + 1, height=tall * len(BILL) + 32)


def duplexed() -> Element:
    """A sum in the usual weight and in bold over it, in the cut for a text and in that for a heading, both shown large."""
    said, size = f"{TOTAL:,.2f}", 82

    def draw(pen: Graphics) -> None:
        for down, cut in enumerate((14, 24)):
            foot = 74 + down * 108
            plain, bold = (dict(font_family=FLEX, font_size=size, font_weight=weight, **at(opsz=cut)) for weight in (400, 700))
            ends = [layout(said, **style).width for style in (plain, bold)]
            filled(pen, "#c9c4b8")
            drawn(pen, outline(said, **bold), 0, foot)
            filled(pen, INK)
            drawn(pen, outline(said, **plain), 0, foot)
            for end, color in zip(ends, (INK, RED)):
                stroked(pen, color, 1)
                pen.line(end, foot - 64, end, foot + 8)
            more = 1000 * (ends[1] - ends[0]) / size
            figures = [layout("0123456789", **style).width for style in (plain, bold)]
            alike = abs(figures[1] - figures[0]) < 0.01
            words(pen, f"cut for {cut}: {more:.0f} longer, " + ("all of it in the comma and the point" if alike else "and every figure is wider"), 0, foot + 22, 11, INK if alike else RED, 600)

    return canvas(draw, height=212)


# -- Asked, and not asked ----------------------------------------------

def forms() -> list[Element]:
    """One line with a form and without it, for each form there is, in a line that has a use for it."""
    stix = dict(font_family=STIX)
    hoefler = dict(font_family="'Hoefler Text', 'EB Garamond', serif")
    rows = [
        ("Years in a text", 'numeric "oldstyle-nums"', stix, "cast in ", "1702", "", dict(font_variant_numeric="oldstyle-nums")),
        ("Initials in a text", 'caps "all-small-caps"', stix, "under the ", "OFL", "", dict(font_variant_caps="all-small-caps")),
        ("A name at the head", 'caps "small-caps"', stix, "", "Grandjean", ", 1702", dict(font_variant_caps="small-caps")),
        ("A share", 'numeric "diagonal-fractions"', stix, "", "11/12", " inch high", dict(font_variant_numeric="diagonal-fractions")),
        ("The mark of a note", 'position "super"', stix, "cut by eye", "12", "", dict(font_variant_position="super")),
        ("A count of atoms", 'position "sub"', stix, "H", "2", "O and CO", dict(font_variant_position="sub")),
        ("f before i and l", 'ligatures "none", "normal"', stix, "", "first office, afloat", "", dict(font_variant_ligatures="normal")),
        ("c and s before t", 'ligatures "discretionary-ligatures"', hoefler, "", "strict act", "", dict(font_variant_ligatures="discretionary-ligatures")),
        ("A zero that is no O", 'numeric "slashed-zero"', dict(font_family=NOTO), "O ", "2070", "", dict(font_variant_numeric="slashed-zero")),
        ("The older character", 'east_asian "traditional"', dict(font_family=MINCHO, lang="ja"), "", "国学", "の文字", dict(font_variant_east_asian="traditional")),
        ("A picture, or a sign", 'emoji "emoji", "text"', stix, "", "\u2600 \u2764 \u2702", "", dict(font_variant_emoji="text")),
        ("Figures that fit", 'numeric "proportional-nums"', dict(font_family=FLEX), "", "1117 7411", "", dict(font_variant_numeric="proportional-nums")),
    ]
    without = {"f before i and l": dict(font_variant_ligatures="none"), "A picture, or a sign": dict(font_variant_emoji="emoji")}

    def line(name: str, code: str, face: dict, before: str, said: str, after: str, asked: dict) -> tuple:
        def set_(own: dict, color: str) -> Element:
            more = [span("2", **own, color=color)] if name == "A count of atoms" else []
            return text(before, span(said, color=color, **own), after, *more, font_size=27, line_height="38px", white_space="nowrap", **face)

        return (box(text(name), text(code, classes="code"), gap=1, padding_top=4), set_(without.get(name, {}), INK), set_(asked, RED))

    lines = [line(*each) for each in rows]
    return [kit.table(half, heads=("what for, and the word", "not asked", "asked"), left=[1, 2], grid_template_columns="240px 1fr 1fr") for half in (lines[:6], lines[6:])]


# -- Small capitals ----------------------------------------------------

def small_capitals() -> Element:
    """Four ways to a small capital, each beside a full one, with the stem of both measured."""
    size, low = 82, 528 / 711
    flex, stix = dict(font_family=FLEX, font_size=size, **at(opsz=14)), dict(font_family=STIX, font_size=size)
    small = outline("x", font_size=1000, font_family=STIX, font_variant_caps="small-caps").bounds()[3] / outline("X", font_size=1000, font_family=STIX).bounds()[3]
    ways = [
        ("Shrunk", "font_size", flex, {**flex, "font_size": size * low}, "HI"),
        ("Lowered by an axis", '"YTUC" 528', flex, {**flex, **at(opsz=14, YTUC=528)}, "HI"),
        ("Shrunk", "font_size", stix, {**stix, "font_size": size * small}, "HI"),
        ("Drawn", 'caps "small-caps"', stix, {**stix, "font_variant_caps": "small-caps"}, "hi"),
    ]

    def one(label: str, code: str, face: dict, own: dict, said: str) -> Element:
        def stem(letter: str, style: dict) -> tuple[float, float]:
            """Where the upright of a letter is, a third of the way up, and how thick."""
            path = outline(letter, **style)
            left, _, wide, high = path.bounds()
            inside = [left + wide * step / 400 for step in range(401) if path.contains(left + wide * step / 400, -high / 3)]
            return inside[0], inside[-1] - inside[0]

        def draw(pen: Graphics) -> None:
            foot, x = 70, 0.0
            for word, style, color in (("HI", face, "#c9c4b8"), (said, own, INK)):
                line = layout(word, **style)
                filled(pen, color)
                drawn(pen, outline(word, **style), x, foot)
                start, thick = stem(word[1], style)
                start += x + line.glyphs[1].x
                measured(pen, start, start + thick, foot + 10, RED, 3)
                words(pen, f"{1000 * thick / size:.0f}", start + thick / 2, foot + 28, 12, RED, 600, "center")
                x += line.width + 4

        first, rest = ("A", "CADEMY") if said == "HI" else ("A", "cademy")
        in_a_word = {**face, "font_size": 40}
        return kit.figure(canvas(draw, height=102), text(first, span(rest, **{**own, "font_size": 40 * own["font_size"] / size}), white_space="nowrap", line_height=1.1, **in_a_word), label=label, code=code)

    return kit.comparison(*(one(*way) for way in ways))


# -- Raised and sunk ---------------------------------------------------

def raised() -> Element:
    """The places a part of a line can stand at, over the line itself, and an exponent made of each kind."""
    def one(align: str) -> Element:
        line = layout("Rgup", font_family=STIX, font_size=38, spans=[(2, 4, dict(vertical_align=align, font_size=16, color=RED))])

        def draw(pen: Graphics) -> None:
            stroked(pen, ASH, 0.8)
            pen.line(0, 40, pen.width, 40)
            filled(pen, INK)
            pen.text(line, 0, 40)

        return kit.figure(canvas(draw, height=62), text(f'"{align}"', classes="code", white_space="nowrap", font_size=10))

    def power(caption: str, code: str, **own: object) -> Element:
        line = layout("E = mc2", font_family=STIX, font_size=54, spans=[(6, 7, dict(color=RED, **own))])

        def draw(pen: Graphics) -> None:
            pen.fill(INK)
            pen.text(line, 0, 46)

        return kit.figure(canvas(draw, height=56), code=code, caption=caption)

    return box(kit.comparison(map(one, ("super", "0.5em", "text-top", "middle", "text-bottom", "sub", "-25%")), columns=7),
               kit.comparison(power("Drawn small, as stout as the letters beside it.", 'font_variant_position="super"', font_variant_position="super"),
                              power("A full figure shrunk, and thin for it.", 'vertical_align="super"', vertical_align="super", font_size="0.62em")), gap=14)


# -- Case --------------------------------------------------------------

def cases() -> Element:
    rows = [("German", "de", "Straße", "uppercase", "ß has no capital of its own here"), ("English", "en", "istanbul", "uppercase", ""),
            ("Turkish", "tr", "istanbul", "uppercase", "i keeps its dot"), ("Greek", "el", "γράμμα", "uppercase", "capitals have no accent"),
            ("Dutch", "nl", "ijsje", "capitalize", "ij is one letter"), ("English", "en", "an island", "capitalize", ""),
            ("Turkish", "tr", "DIŞ KAPI", "lowercase", "I without a dot is another letter"), ("Japanese", "ja", "Ag 12", "full-width", "each as wide as a character")]
    face = dict(font_family=FLEX, font_size=24, line_height="31px", white_space="nowrap")
    return kit.table([(text(language, line_height="31px"), text(written, lang=lang, **face), text(written, lang=lang, text_transform=case, color=RED, **face), text(f'"{case}"', classes="code", line_height="31px"), text(note, classes="caption", line_height="31px"))
                      for language, lang, written, case, note in rows], heads=("", "as it is written", "as it is set", "text_transform", ""), left=[1, 2, 3, 4], align_items="stretch",
                     grid_template_columns="66px 1fr 1fr auto auto")


def slavic() -> Element:
    """One text in Cyrillic italics as Russian has them and as Serbian does."""
    face = dict(font_family=NOTO, font_style="italic", font_size=62, line_height=1.2)
    note = "The same five characters. Serbian writes four of them otherwise." if installed("Noto Serif") else "Noto Serif is not on this machine, and what stands in may have one form for both."
    turkish = "In Turkish i and ı are two letters, so f and i are not made into one drawing, in which the dot of the i may go."
    return box(
        kit.figure(row(*(box(text("бгдпт", lang=lang, **face), text(f'lang="{lang}"', classes="code"), gap=2) for lang in ("ru", "sr")), gap=44), caption=note),
        kit.figure(row(*(box(text("fi", lang=lang, font_family=FLEX, font_size=104, line_height=1.05), text(f'lang="{lang}"', classes="code"),
                             text(f"drawings: {len(layout('fi', lang=lang, font_family=FLEX, font_size=104).glyphs)}", classes="caption"), gap=2) for lang in ("en", "tr")), gap=90), caption=turkish), gap=22)


def parts() -> list[Element]:
    return [
        kit.columns(
            kit.section("Figures of one width", bill("tabular-nums"), code='"tabular-nums"', note="Every figure between two lines."),
            kit.section("As wide as each comes", bill("proportional-nums"), code='"proportional-nums"', note="The same lines."),
            kit.section("A total in bold", duplexed(), note="Grey is the bold, black over it the usual."), spans=(4, 4, 4)),
        kit.section("Forms a face holds", kit.columns(*forms()), note="Roboto Flex has four of them. STIX Two Text stands in where a text wants more. Each word begins with font_variant_, and red is what it changed."),
        kit.columns(kit.section("Small capitals", small_capitals(), note="The stem of an I, in thousandths of the size of the full capitals. One that is shrunk is thin beside them."),
                    kit.section("Raised and sunk", raised(), note="vertical_align of a span at 16 in a line at 38."), spans=(7, 5)),
        kit.columns(kit.section("Case goes by the language", cases()), kit.section("So does a letter", slavic(), note="In Noto Serif, and in the face itself."), spans=(8, 4)),
    ]
