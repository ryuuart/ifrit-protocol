"""The forms of a face where they are of use: a founder's bill, a text with years and notes in it, small capitals, and case by language."""

from itertools import groupby

from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, row, span, text
from sigil.text import installed, layout

from .faces import FLEX, STIX, at
from .made_up import stand_ins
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
            words(pen, f"cut for {cut}: {more:.0f} thousandths of its size longer, " + ("all in the comma and the point" if alike else "every figure wider"), 0, foot + 22, 11, INK if alike else RED, 600)

    return canvas(draw, height=212)


# -- Asked, and not asked ----------------------------------------------

STIX_NAME, HOEFLER, SERIF = "STIX Two Text", "'Hoefler Text', 'EB Garamond', serif", "'Noto Serif', serif"
# What for, the word and its value, the family and its name, what is before it, what it is asked of, and what is after.
FORMS = [
    ("Years in a text", "numeric", "oldstyle-nums", STIX, STIX_NAME, "cast in ", "1702", ""),
    ("Initials in a text", "caps", "all-small-caps", STIX, STIX_NAME, "under the ", "OFL", ""),
    ("A name at the head", "caps", "small-caps", STIX, STIX_NAME, "", "Grandjean", ", 1702"),
    ("A share", "numeric", "diagonal-fractions", STIX, STIX_NAME, "", "11/12", " inch high"),
    ("The mark of a note", "position", "super", STIX, STIX_NAME, "cut by eye", "12", ""),
    ("A count of atoms", "position", "sub", STIX, STIX_NAME, "H", "2", "O and CO"),
    ("f before i and l", "ligatures", "normal", FLEX, FLEX, "", "first office, afloat", ""),
    ("c and s before t", "ligatures", "discretionary-ligatures", HOEFLER, "Hoefler Text", "", "strict act", ""),
    ("A zero that is no O", "numeric", "slashed-zero", SERIF, "Noto Serif", "O ", "2070", ""),
    ("The older character", "east_asian", "traditional", MINCHO, "Hiragino Mincho ProN", "", "国学", "の文字"),
    ("A picture, or a sign", "emoji", "text", FLEX, "Apple Color Emoji, Zapf Dingbats", "", "\u2764 \u2702 \u2714", ""),
    ("Figures that fit", "numeric", "proportional-nums", FLEX, FLEX, "", "1117 7411", ""),
]
PLAIN = {"normal": "none", "text": "emoji"}         # what stands beside a form where not to ask is to have it


def changed(said: str, family: str, word: str, value: str, lang: str) -> set[int]:
    """The places of the characters that a form drew otherwise. One drawing of several characters is that of each of them."""
    def drawn_as(asked: str) -> list[tuple[int, str]]:
        line = layout(said, font_family=family, font_size=1000, lang=lang, **{f"font_variant_{word}": asked})
        starts = [glyph.character for glyph in line.glyphs] + [len(said)]
        return [(start, line.outline(glyph).to_svg()) for glyph, start, end in zip(line.glyphs, starts, starts[1:]) for _ in range(start, end)]

    return {place for place, (one, other) in enumerate(zip(drawn_as(PLAIN.get(value, "normal")), drawn_as(value))) if one != other}


def forms() -> tuple[list[Element], int]:
    """One line without a form and with it, for each form in a line that has a use for it, and how many of them the face has."""
    def line(name: str, word: str, value: str, family: str, stated: str, before: str, said: str, after: str) -> tuple:
        lang = "ja" if word == "east_asian" else "en"
        places = changed(said, family, word, value, lang)
        plain, asked = ({f"font_variant_{word}": each} for each in (PLAIN.get(value, "normal"), value))
        runs = [(is_red, "".join(letter for _, letter in run)) for is_red, run in groupby(enumerate(said), lambda each: each[0] in places)]

        def set_(own: dict, *shown: object) -> Element:
            more = [span("2", **own, color=RED if own is asked else INK)] if name == "A count of atoms" else []
            return text(before, span(*shown, **own), after, *more, font_family=family, lang=lang, font_size=27, line_height="50px", white_space="nowrap")

        first = family.split(",")[0].strip("'")
        note = f"in {stated}" if installed(first) else f"in what stands in for {stated}"
        code = f'{word} "{value}"' if value not in PLAIN else f'{word} "{PLAIN[value]}", "{value}"'
        return (box(text(name), text(note, classes="caption"), text(code, classes="code"), gap=1, padding_top=2), set_(plain, said),
                set_(asked, *(span(part, color=RED) if is_red else part for is_red, part in runs)))

    # A form of a character that another face would lend is not counted as the face's own.
    held = sum(FLEX in stand_ins(said, "en") and bool(changed(said, FLEX, word, value, "en")) for _, word, value, _, _, _, said, _ in FORMS)
    lines = [line(*each) for each in FORMS]
    return [kit.table(half, heads=("what for, in which face, and the word", "not asked", "asked"), left=[1, 2], grid_template_columns="236px 1fr 1fr") for half in (lines[:6], lines[6:])], held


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

        return kit.figure(canvas(draw, height=62), text(f'"{align}"', classes="code", white_space="nowrap", font_size=9))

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
    """What is written and what it is set as, by language. The full-width letters are characters of their own, which the face lacks."""
    wide = next(iter(stand_ins("Ａｇ", "ja")), "another face")
    rows = [("German", "de", "Straße", "uppercase", "SS is the rule; the face has a ẞ too"), ("English", "en", "istanbul", "uppercase", ""),
            ("Turkish", "tr", "istanbul", "uppercase", "i keeps its dot"), ("Greek", "el", "γράμμα", "uppercase", "capitals have no accent"),
            ("Dutch", "nl", "ijsje", "capitalize", "ij is one letter"), ("English", "en", "an island", "capitalize", ""),
            ("Turkish", "tr", "DIŞ KAPI", "lowercase", "I without a dot is another letter"), ("Japanese", "ja", "Ag 12", "full-width", f"each as wide as a character, from {wide}")]
    face = dict(font_family=FLEX, font_size=24, line_height="31px", white_space="nowrap")
    return kit.table([(text(language, line_height="31px"), text(written, lang=lang, **face), row(text(written, lang=lang, text_transform=case, color=RED, **face), text("STRAẞE", color=ASH, **face), gap=18) if lang == "de" else text(written, lang=lang, text_transform=case, color=RED, **face), text(f'"{case}"', classes="code", line_height="31px"), text(note, classes="caption", line_height="31px"))
                      for language, lang, written, case, note in rows], heads=("", "as it is written", "as it is set", "text_transform", ""), left=[1, 2, 3, 4], align_items="stretch",
                     grid_template_columns="66px 1fr 1fr auto auto")


def slavic() -> Element:
    """One text in Cyrillic italics as Russian has them and as Serbian does."""
    face = dict(font_family=NOTO, font_style="italic", font_size=62, line_height=1.2)
    said = "бгдпт"
    other = sum(len({outline(letter, font_family=NOTO, font_style="italic", font_size=1000, lang=lang).to_svg() for lang in ("ru", "sr")}) > 1 for letter in said)
    note = f"The same {len(said)} characters. Serbian writes {'all' if other == len(said) else other} of them otherwise." + (
        "" if installed("Noto Serif") else " Noto Serif is not on this machine, and this is what stands in for it.")
    turkish = "In Turkish i and ı are two letters, so f and i are not made into one drawing, in which the dot of the i may go."
    return box(
        kit.figure(row(*(box(text(said, lang=lang, **face), text(f'lang="{lang}"', classes="code"), gap=2) for lang in ("ru", "sr")), gap=44), caption=note),
        kit.figure(row(*(box(text("fi", lang=lang, font_family=FLEX, font_size=104, line_height=1.05), text(f'lang="{lang}"', classes="code"),
                             text(f"drawings: {len(layout('fi', lang=lang, font_family=FLEX, font_size=104).glyphs)}", classes="caption"), gap=2) for lang in ("en", "tr")), gap=90), caption=turkish), gap=22)


def parts() -> list[Element]:
    tables, held = forms()
    return [
        kit.columns(
            kit.section("Figures of one width", bill("tabular-nums"), code='"tabular-nums"', note="Every figure between two lines."),
            kit.section("As wide as each comes", bill("proportional-nums"), code='"proportional-nums"', note="The same lines."),
            kit.section("A total in bold", duplexed(), note="Grey is the bold, black over it the usual."), spans=(4, 4, 4)),
        kit.section("Forms a face holds", kit.columns(*tables), note=f"{FLEX} holds {held} of these {len(FORMS)}, and for the others a face is set that has them. Each word begins with font_variant_, and red is every letter that it drew otherwise."),
        kit.columns(kit.section("Small capitals", small_capitals(), note="The stem of an I, in thousandths of the size of the full capitals. One that is shrunk is thin beside them."),
                    kit.section("Raised and sunk", raised(), note="vertical_align of a span at 16 in a line at 38."), spans=(7, 5)),
        kit.columns(kit.section("Case goes by the language", cases()), kit.section("So does a letter", slavic(), note="In Noto Serif, and in the face itself."), spans=(8, 4)),
    ]
