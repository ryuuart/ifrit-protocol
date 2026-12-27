"""How a character stands in a column: up, on its side, across, or as another drawing of itself."""

from japanese_page.squares import GREY, HAIR, INK, RED, FACE, squares, tall
from sigil import Graphics, kit
from sigil.elements import canvas, row
from sigil.text import layout

MIXED = "第12回GPU展"
WORDS = [
    ("mixed", "By script", "Latin lies along the column."),
    ("upright", "All stood up", "A square for each letter."),
    ("sideways", "All laid down", "A line, turned."),
]
MARKS = "「あっ」、。"
CLOSED = [
    ("space-all", "Six squares", "Half of each mark is blank.", None),
    ('"vhal"', "Half squares", "The face's half forms.", '"vhal"'),
    ('"vpal"', "Their own room", "Kana too.", '"vpal"'),
]
NUMBERS = "7", "38", "365", "1905"
ACROSS = [
    ("none", "Unstated", "unstated", "Each lies on its side.", {}),
    ("two", "Up to two", '"digits 2"', "A pair shares one.", dict(text_combine_upright="digits 2")),
    ("four", "Up to four", '"digits 4"', "Narrowed, stems and all.", dict(text_combine_upright="digits 4")),
    ("hwid", "By the face", '"hwid", "twid"…', "The face's own narrow ones.", dict(text_combine_upright="digits 4")),
    ("full", "One by one", '"full-width"', "A square for every figure.", dict(text_transform="full-width")),
]
# A character in a line, and the drawing the face has of it for a column. Two may be one mark of two squares: of the two
# dashes this face joins the first alone. The last is a pair set across.
FORMS = "「", "」", "（", "）", "、", "。", "ー", "〜", "ゃ", "ッ", "が", "ず", "……", "\u2014\u2014", "\u2015\u2015", "〳〵", "！？"
# The two whose other drawing comes only when it is asked for, and those that need their name said.
ASKED, NAMED = "がず", {"が": '"vkna"', "ず": '"vkna"', "\u2014\u2014": "U+2014", "\u2015\u2015": "U+2015"}


def forms(em: float = 44, step: float = 58):
    """Each form over the square it has in a line, and under it the one it has in a column."""
    def draw(pen: Graphics):
        across = 92.0
        pen.no_stroke()
        pen.text_style(kit.SANS, 11)
        pen.text_align("left", "middle")
        pen.fill(GREY)
        pen.text("In a line", 0, em / 2)
        pen.text("In a column", 0, em + 34 + em / 2)
        for form in FORMS:
            combined = form == "！？"
            long = 1 if combined else len(form)
            flat = layout(form, font_family=FACE, font_size=em, lang="ja", text_spacing_trim="space-all")
            asked = {"text_combine_upright": "all"} if combined else {"font_feature_settings": '"vkna"'} if form in ASKED else {}
            stood = tall(form, em, line_height=1, text_spacing_trim="space-all", **asked)
            pen.no_fill()
            pen.stroke(HAIR)
            for square in range(len(form)):
                pen.rect(across + square * em, 0, em, em)
            for square in range(long):
                pen.rect(across, em + 34 + square * em, em, em)
            pen.no_stroke()
            pen.fill(INK)
            pen.text_align("left", "alphabetic")
            pen.text(flat, across, em / 2 - (flat.lines[0].descent - flat.lines[0].ascent) / 2)
            if form in ASKED:
                pen.text(tall(form, em, line_height=1), across, em + 34)
            pen.fill(RED)
            pen.text(stood, across, em + 34)
            if form in NAMED:
                pen.fill(GREY)
                pen.text_style(kit.MONO, 10.5)
                pen.text(NAMED[form], across, em + 34 + long * em + 15)
            across += len(form) * em + (step - em)
    return canvas(draw, width="100%", height=3 * em + 52)


def numbers(stated: dict, features: bool, em: float = 21):
    """Four years in a column each, their figures before the character they belong to."""
    def each(figures: str):
        narrow = {"font_feature_settings": f'"{("hwid", "twid", "qwid")[len(figures) - 2]}"'} if features and len(figures) > 1 else {}
        return squares(figures + "年", em, line_height=1, foot=False, red=figures, said=9, **stated | narrow)
    return row([each(figures) for figures in NUMBERS], gap=7, align_items="flex-start")


def how_many():
    return kit.section("How many figures share a square", kit.comparison(
        kit.figure(kit.well(numbers(stated, name == "hwid"), height=232, padding=(14, 0), place="start center"),
                   label=label, code=code, caption=caption) for name, label, code, caption, stated in ACROSS),
        code="text_combine_upright=…", minor=True)


def section():
    stands = [kit.figure(kit.well(squares(MIXED, 25, foot=False, said=0.12, text_orientation=word), height=232, padding=(14, 0), place="start center"),
                         label=label, code=f'"{word}"', caption=caption) for word, label, caption in WORDS]
    closed = [kit.figure(kit.well(squares(MARKS, 25, foot=False, halves=feature is None, text_spacing_trim="space-all",
                                          **({"font_feature_settings": feature} if feature else {})),
                                  height=232, padding=(14, 0), place="start center"),
                         label=label, code=code, caption=caption) for code, label, caption, feature in CLOSED]
    return kit.section(
        "How a character stands",
        kit.columns(
            kit.section("Three words for the way up", kit.comparison(stands), code="text_orientation=…", minor=True),
            kit.section("What its marks have blank", kit.comparison(closed), note="This face has no \"valt\".", minor=True),
            how_many(),
            spans=(3, 3, 6)),
        kit.section("Another drawing of itself", forms(),
                    note="The stop moves to the upper right, the long mark is stood up, small kana move right. 〳〵 is only written down a column. "
                         "Asked for vkna, this face draws a voiced kana's two dots in, from where the black ones are. Of the two dashes it joins the first alone.",
                    minor=True),
        index=3, note="A column reads one square at a time, and 38 is one thing to read.")
