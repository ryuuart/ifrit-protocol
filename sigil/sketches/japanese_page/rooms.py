"""The room between two characters: the blank half of a mark, the room beside letters, and what a house writes in its table."""

from japanese_page.squares import GREY, HAIR, INK, RED, ROSE, blanks, placed, squares, tall
from sigil import Graphics, kit
from sigil.elements import Element, canvas, column, text

# The house's own table, in ems: what comes first, what comes next, and the room between them. A mark's blank half is stated beside it.
# "closing" is the brackets with the commas and the stops, so where a stop differs it is named by itself, after them.
TABLE = {("closing", "ideographs"): 0.25, ("closing", "opening"): 0.25, ("closing", "digits"): 0.25, ("closing", "letters"): 0.25,
         ("。", "ideographs"): 0.5, ("。", "opening"): 0.5, ("。", "digits"): 0.5, ("。", "letters"): 0.5,
         ("ideographs", "opening"): 0.25, ("digits", "opening"): 0.25, ("letters", "opening"): 0.25,
         ("ideographs", "digits"): 0.25, ("digits", "ideographs"): 0.25, ("ideographs", "letters"): 0.25, ("letters", "ideographs"): 0.25}
HOUSE = dict(mojikumi=TABLE, text_spacing_trim="trim-all")
KINDS = {"opening": "「", "closing": "」", "commas": "、", "stops": "。", "middle": "・", "ideographs": "夜", "digits": "4", "letters": "G"}
LINE = "昭和64年「冬・春」の夜、GPU展。"
WAYS = [
    ("Solid", "no-autospace, space-all", "Every mark is whole.", dict(text_autospace="no-autospace", text_spacing_trim="space-all")),
    ("Unstated", "unstated", "Letters stand an eighth off.", {}),
    ("The house's table", "mojikumi=TABLE, trim-all", "No mark has a blank of its own.", HOUSE),
]

TRIMS = "space-all", "normal", "space-first", "trim-start", "space-adjacent", "space-end", "trim-both", "trim-all"
# Where a mark stands: the text that puts it there, how many characters deep, the columns' first character that is shown and how many, and its marks.
PLACES = [
    ("At the head of a paragraph", "「春の夜", 4, 0, 2, "「"),
    ("At the head of a later column", "冬の朝の「春の", 4, 4, 2, "「"),
    ("Between two marks", "冬」「春", 5, 0, 4, "」「"),
    ("At a foot with room", "冬の朝」春の", 4, 1, 3, "」"),
    ("At a foot without", "冬の朝」春の", 3.5, 1, 3, "」"),
    ("Alone inside", "朝「春」の", 6, 0, 5, "「」"),
]

MIXED = "第3回のGPU展"
BESIDE = [
    ("unstated", "An eighth, each side.", {}),
    ('"no-autospace"', "None.", dict(text_autospace="no-autospace")),
    ('"ideograph-alpha"', "Beside letters.", dict(text_autospace="ideograph-alpha")),
    ('"ideograph-numeric"', "Beside digits.", dict(text_autospace="ideograph-numeric")),
    ("…_size=0.25", "A quarter, as of old.", dict(text_autospace_size=0.25)),
    ("…_size=0.5", "A half.", dict(text_autospace_size=0.5)),
]
SPACED, SPACINGS = "文字の間に流れる白い空間", (0, 0.06, 0.12, 0.25)


def stands(place: tuple, trim: str, em: float = 20) -> Element:
    """The squares about a mark, what of it is blank in pale red, and how much it gave back."""
    _, words, depth, first, count, marks = place
    made = tall(words, em, height=depth * em, text_spacing_trim=trim)
    moved = place[0] == "At a foot without" and made.text[made.lines[0].end - 1] not in marks
    whole = tall(words, em, height=99 * em, text_spacing_trim="space-all")
    mine = [(line, character, start, long) for line, character, start, long in placed(made, em) if first <= character < first + count]
    shown = mine[0][0]
    mine = [each for each in mine if each[0] == shown]
    top = mine[0][2] if mine[0][1] != made.lines[shown].start else 0
    given = sum(full - long for (_, character, _, long), (*_, full) in zip(placed(made, em), placed(whole, em))
                if first <= character < first + count and made.text[character] in marks)
    kept = [glyph for glyph in made.glyphs if glyph.line == shown and first <= glyph.character < first + count]
    foot = depth if "foot" in place[0] else None
    line, long = made.lines[shown], max(count, (foot or 0) - top)

    def draw(pen: Graphics):
        pen.translate(-line.left - (line.width - em) / 2, -top * em)
        left = line.left + (line.width - em) / 2
        pen.no_fill()
        pen.stroke(HAIR)
        for square in range(int(long + 0.51)):
            if foot is None or top + square < foot - 0.01:
                pen.rect(left, (top + square) * em, em, em if foot is None else min(1, foot - top - square) * em)
        pen.no_stroke()
        pen.fill(ROSE)
        for at, start, gap in blanks(made, em, None, halves=True):
            if at == shown and top - 0.01 <= start < mine[-1][2] + mine[-1][3]:
                pen.rect(left, start * em, em, gap * em)
        if foot:
            pen.fill(INK)
            pen.rect(left - 4, foot * em, em + 8, 1.6)
        pen.fill(INK)
        pen.glyphs(made, [made.rest(glyph)._replace(fill=RED if made.text[glyph.character] in marks else None) for glyph in kept])
        pen.fill(RED if given > 0.1 else GREY)
        pen.text_style(kit.SANS, 11, font_weight=700 if given > 0.1 else 400)
        pen.text_align("left", "alphabetic")
        pen.text("goes over" if moved else f"{given:g}", left + em + 9, top * em + 11)
    return canvas(draw, width=em + (64 if moved else 36), height=max(count, long) * em + 3)


def trims():
    rows = [(text(place[0]), *(stands(place, trim) for trim in TRIMS)) for place in PLACES]
    return kit.section("Eight words for the blank half", kit.table(rows, heads=("where the mark stands", *TRIMS), left=range(1, 9),
                                                                   grid_template_columns="1fr repeat(8, 86px)"),
                       note="Pale red is what is still blank. The number is the ems given back.", code="text_spacing_trim=…", minor=True)


def table_of_rooms():
    """What comes first against what comes next, as a house writes it: how far the table moves the second, from marks with no blank of their own."""
    def second(before: str, after: str, **stated) -> float:
        return [start for _, _, start, _ in placed(tall(KINDS[before] + KINDS[after], 100, **stated), 100)][-1]

    def cell(before: str, after: str):
        return said(second(before, after, **HOUSE) - second(before, after, text_spacing_trim="trim-all", text_autospace="no-autospace"))

    def said(value: float):
        return text(f"{value:.2f}".lstrip("0"), color=RED, font_weight=700) if value > 0.005 else text("0", color=GREY)

    def foot(before: str):
        """What is left between a character that ends a column and the foot."""
        made = tall("夜" + KINDS[before], 100, **HOUSE)
        return said(made.lines[0].bottom / 100 - second("ideographs", before, **HOUSE) - tall(KINDS[before], 100, text_spacing_trim="trim-all").lines[0].bottom / 100)

    def head(after: str):
        return said([start for _, _, start, _ in placed(tall(KINDS[after], 100, **HOUSE), 100)][0])
    rows = [("the head", *(head(after) for after in KINDS), ""), *((f"{sample} {before}", *(cell(before, after) for after in KINDS), foot(before))
                                                                   for before, sample in KINDS.items())]
    return kit.table(rows, heads=("first, then", *KINDS.values(), "foot"), grid_template_columns="1fr repeat(9, 33px)")


def house():
    columns = [kit.figure(kit.well(squares(LINE, 17, foot=False, halves=True, said=0.12, line_height=1.6, **stated), height=17 * 16 + 30, padding=(14, 0),
                                   place="start center"), label=label, code=code.replace(", ", "\n"), caption=caption) for label, code, caption, stated in WAYS]
    return kit.section("What a house writes down", kit.comparison(columns), table_of_rooms(),
                       note="In ems, between marks that have no blank of their own. A table names no edge: trim-all has every head and foot flush.", minor=True)


def letters():
    return kit.section(
        "Beside letters and digits",
        kit.comparison(kit.figure(kit.well(squares(MIXED, 33, foot=False, said=0.12, **stated), height=346, padding=(14, 0), place="start center"),
                                  code=code, caption=caption) for code, caption, stated in BESIDE),
        code="text_autospace=…", minor=True)


def spacings():
    return kit.section(
        "Room after every character",
        kit.comparison(kit.figure(kit.well(squares(SPACED, 11.5, foot=False, said=9, letter_spacing=f"{spacing}em"), height=200, padding=(14, 0),
                                           place="start center"), code=f'"{spacing}em"' if spacing else "unstated",
                                  caption=f"{tall(SPACED, 11.5, letter_spacing=f'{spacing}em').lines[0].bottom / 11.5:.4g} em.") for spacing in SPACINGS),
        code="letter_spacing=…", minor=True)


def section():
    return kit.section(
        "The room between two characters",
        kit.columns(column([trims(), letters()], gap=26), column([house(), spacings()], gap=26), spans=(8, 4)),
        index=5, note="A bracket or a stop is ink in half its square and blank in the other. Two blanks that face one another share.")
