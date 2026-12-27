"""The edge of a column: what may not open one or close one, who pays for it, and how a column says that it was cut."""

from japanese_page.squares import DOWN, FACE, INK, RED, called, squares, tall
from sigil import Graphics, kit
from sigil.elements import Element, canvas, column, text
from sigil.text import TextLayout, layout

STOP, DEEP = "名前は、まだ無い、猫だ。どこで", 11
COMMAS = {("、", "ideographs"): -0.5}
PAYMENTS = [
    ("Nobody pays", "The stop opens a column, which no reader expects.", dict(line_break="anywhere", text_spacing_trim="space-all")),
    ("The letters pay, spread", "だ goes along with the stop. Ten are spread over eleven.", dict(text_align="justify")),
    ("The margin pays", "The stop stands past the foot, and nothing moves.", dict(hanging_punctuation="allow-end")),
    ("The commas pay", "Each gives its blank half, and no letter moves nearer.",
     dict(mojikumi=COMMAS, text_spacing_trim="space-all")),
    ("The letters pay, pressed", "Seven give a twelfth, and the stop its blank half. The commas keep theirs.",
     dict(text_align="justify", justification_limits=dict(letter_spacing=(-0.125, 0.125)))),
]
STATED = ('line_break="anywhere"', 'text_align="justify"', 'hanging_punctuation="allow-end"', 'mojikumi={("、", "ideographs"): -0.5}',
          "letter_spacing=(-0.125, 0.125)")

# The looser rule lets a small kana, and the mark of a long vowel, open a column. A house may bar the one, or both.
LISTED = "所でニャーニャー泣いて"
HOUSE = {bars: dict(line_break="normal", no_line_start=bars) for bars in ("", "ー", "ーャ")}

BREAKS = "strict", "normal", "loose", "anywhere"
OPENERS = "っャー〜ゝ々・：？！％…、。」）"
CLOSERS = "「（"

OPENINGS = [
    ("One and a half", "1em, space-start", dict(text_indent="1em", text_spacing_trim="space-start")),
    ("One", "1em, trim-start", dict(text_indent="1em", text_spacing_trim="trim-start")),
    ("A half", "0, space-start", dict(text_spacing_trim="space-start")),
    ("None", "0, trim-start", dict(text_spacing_trim="trim-start")),
]

STOPPED = "文字を組む。"
HANGS = [
    ("Room for six", 6, None, "The stop has the last square."),
    ("Made to hang", 6, "force-end", "The letters reach the foot."),
    ("Room for five", 5, None, "む is carried over with it."),
    ("Let hang", 5, "allow-end", "Nothing is carried over."),
]

JAPANESE = dict(words="一行に収まらぬときは末に印を置き、続きは次の頁へ送る", em=20)
LATIN = dict(words="a Latin column turns a quarter turn and so does the marker that cuts it", em=17, font_family=kit.SANS, lang="en")
CUTS = [
    ("Upright", "ellipsis", JAPANESE, dict(text_overflow="ellipsis")),
    ("Turned", "ellipsis", LATIN, dict(text_overflow="ellipsis")),
    ("Unmarked", "clip", JAPANESE, dict(text_overflow="clip")),
    ("In words", "（続く）", JAPANESE, dict(text_overflow="（続く）")),
    ("Of two columns", "max_lines=2", JAPANESE, dict(text_overflow="ellipsis", max_lines=2)),
    ("Stood up", "upright", LATIN, dict(text_overflow="ellipsis", text_orientation="upright")),
]
LENGTH = 172


def payments():
    return kit.comparison(
        kit.figure(kit.well(squares(STOP, 23, DEEP, red="。", halves=True, said=0.4, **stated), height=DEEP * 23 + 44, padding=(14, 0), place="start center"),
                   label=label, code=code, caption=caption) for (label, caption, stated), code in zip(PAYMENTS, STATED))


def house_list():
    """What a house adds to the rules of the language, and how many characters each column then has."""
    def counted(stated: dict) -> str:
        *first, last = (round((line.bottom - line.top) / 25) for line in tall(LISTED, 25, height=100, **stated).lines)
        return f"{', '.join(map(str, first))} and {last} squares."
    figures = [kit.figure(kit.well(squares(LISTED, 21, 4, red="ーャ", **stated), height=192, padding=(18, 0), place="start center"),
                          label=f"With {name}" if name else "The language's alone", code=f'"{name}"' if name else "normal", caption=counted(stated))
               for name, stated in HOUSE.items()]
    return kit.section(
        "The house's own list", kit.comparison(figures),
        code="no_line_start=…", minor=True)


def tried(character: str, line_break: str, em: float = 15) -> Element:
    """Two squares where a column of four ends or the next begins, of a text that would put this character there; in red where it was moved."""
    closing = character in CLOSERS
    made = tall(f"文字列{character}続く" if closing else f"文字の列{character}続", em, height=4 * em, line_break=line_break, text_spacing_trim="space-all")
    next_one = made.lines[1].start
    shown = made.text[next_one - 2:next_one] if closing else made.text[next_one:next_one + 2]
    stays = shown[-1 if closing else 0] == character
    if closing and not stays:
        shown = made.text[next_one - 1:next_one + 1]
        return column(squares(shown[0], em, line_height=1.2, foot=False), squares(shown[1], em, red=character, line_height=1.2, foot=False,
                                                                                text_spacing_trim="space-all"), gap=5)
    return squares(shown, em, foot=False, said=9, line_height=1.2, red="" if stays else character, text_spacing_trim="space-all")


def strictness():
    def head(character: str):
        return text(character, font_family=FACE, font_size=17, lang="ja", color=INK)
    rows = [(line_break, *(tried(character, line_break) for character in OPENERS + CLOSERS)) for line_break in BREAKS]
    return kit.section("What each strictness lets stand at the edge",
                       kit.table(rows, heads=("line_break=…", *map(head, OPENERS + CLOSERS)),
                                 left=range(1, len(OPENERS + CLOSERS) + 1), grid_template_columns=f"100px repeat({len(OPENERS + CLOSERS)}, minmax(0px, 1fr))"),
                       note="The head of the next column, for a character that would be the first of it; for the last two, the foot of this one. "
                            "In red the character was moved.", minor=True)


def openings():
    def opened(stated: dict):
        return squares("「どうも甘く」と", 19, foot=False, halves=True, said=0.4, line_height=1.4, **stated)
    return kit.section(
        "A paragraph that opens with a bracket",
        kit.comparison(kit.figure(kit.well(opened(stated), height=192, padding=(14, 0), place="start center"), label=label, code=code.replace(", ", "\n"))
                       for label, code, stated in OPENINGS),
        note="How much is blank before it.", minor=True)


def hanging():
    return kit.section(
        "Force, or leave",
        kit.comparison(kit.figure(
            kit.well(squares(STOPPED, 24, depth, red="。", **({"text_align": "end"} if depth == 6 else {}),
                             **({"hanging_punctuation": word} if word else {})), height=192, padding=(18, 0), place="start center"),
            label=label, code=f'"{word}"' if word else "unstated", caption=caption) for label, depth, word, caption in HANGS),
        code="hanging_punctuation=…", minor=True)


def cut(words: str, em: float, length: float = LENGTH, **stated) -> tuple[Element, TextLayout]:
    """Words with no more room than a length, a heavy line where it ends, and in red what they are cut by."""
    down = stated.get("writing_mode", DOWN) == DOWN
    made = layout(words, **{"font_family": FACE, "font_size": em, "lang": "ja", "writing_mode": DOWN, "max_lines": 1, "line_height": 1.5,
                            "height" if down else "width": length} | stated)
    at = made.overflow_start

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK)
        pen.rect(*((0, length, made.width, 2) if down else (length, 0, 2, made.height)))
        pen.glyphs(made, [made.rest(glyph)._replace(fill=RED if at is not None and glyph.character >= at else None) for glyph in made.glyphs],
                   0, 0 if down else made.baseline)
    return canvas(draw, width=made.width if down else length + 2, height=length + 2 if down else made.height), made


def marked():
    figures = []
    for label, code, words, stated in CUTS:
        shown, made = cut(**words, **stated)
        figures.append(kit.figure(kit.well(shown, height=LENGTH + 34, padding=0), label=label, code=code,
                                  caption=f"{made.overflow_start} of {len(made.text)} set."))
    across = [cut(**words, text_overflow="ellipsis", writing_mode="horizontal-tb") for words in (JAPANESE, LATIN)]
    figures.append(kit.figure(kit.well(column([shown for shown, _ in across], gap=36), height=LENGTH + 34, padding=0), label="Lines, in the same room",
                              code="horizontal-tb", caption=" and ".join(f"{made.overflow_start} of {len(made.text)}" for _, made in across) + " set."))
    return kit.section("The column that is cut", kit.comparison(figures, grid_template_columns=f"repeat({len(CUTS)}, minmax(0px, 1fr)) 250px"),
                       note="The marker, in red, stands as what it cuts stands, and its room is taken from the words.",
                       code="max_lines=1, text_overflow=…", minor=True)


def section():
    return kit.section(
        "The edge of a column",
        kit.section("One stop with no square left. Who pays?", payments(), code=called(height=f"{DEEP} * em").replace('"', ""), minor=True,
                    note="Twelve characters for eleven squares, and a stop may not open the next column."),
        kit.columns(
            house_list(), hanging(), openings()),
        strictness(),
        marked(),
        index=4, note="The eye that jumps to the next head would meet a fragment there.")
