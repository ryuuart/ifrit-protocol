"""The writing of the world, from one family name: who stands in, how letters join, stack and change places, and one character in four countries."""

from functools import cache

from sigil import Graphics, Path, kit
from sigil.elements import Element, box, canvas, row, ruby, span, text
from sigil.text import installed, layout

from .faces import FLEX
from .made_up import drawing, stand_ins
from .pen import ASH, CELL, INK, RED, RULE, drawn, filled, measured, outline, stroked, words
from .sizes import x_height
from .white import BAR

# The word for a letter, or for letters, in each.
WORDS = [
    ("en", "English", "letter"), ("el", "Greek", "γράμμα"), ("ru", "Russian", "буква"), ("vi", "Vietnamese", "chữ cái"), ("ka", "Georgian", "ასო"),
    ("hy", "Armenian", "տառ"), ("he", "Hebrew", "אוֹת"), ("ar", "Arabic", "حرف"), ("ur", "Urdu", "حرف"), ("am", "Amharic", "ፊደል"),
    ("hi", "Hindi", "अक्षर"), ("bn", "Bengali", "অক্ষর"), ("ta", "Tamil", "எழுத்து"), ("bo", "Tibetan", "ཡི་གེ"), ("th", "Thai", "อักษร"),
    ("lo", "Lao", "ອັກສອນ"), ("km", "Khmer", "អក្សរ"), ("ko", "Korean", "글자"), ("ja", "Japanese", "文字"), ("zh-Hans", "Chinese", "字母"),
]
SIZE = 54


def scripts() -> Element:
    def one(lang: str, language: str, said: str) -> Element:
        line = layout(said, font_family=FLEX, font_size=SIZE, lang=lang)
        baseline = 64

        def draw(pen: Graphics) -> None:
            stroked(pen, RULE, 1)
            pen.line(0, baseline, pen.width, baseline)
            pen.line(0, baseline - x_height(SIZE) * SIZE, pen.width, baseline - x_height(SIZE) * SIZE)
            pen.fill(INK)
            pen.text(line, 0, baseline)

        family, *alike = stand_ins(said, lang, named=language) or ["not to be told on this machine"]
        return kit.figure(canvas(draw, height=94), text(language, " ", span(f'"{lang}"', font_family=kit.MONO, font_size=11, color=ASH), font_weight=600),
                          text("the face itself", classes="caption", color=ASH) if family == FLEX else
                          text(span(family, color=RED), f", or {' or '.join(alike)}" if alike else "", classes="caption", color=ASH), gap=2)

    return kit.comparison((one(*each) for each in WORDS), columns=5, row_gap=14)


def weights() -> Element:
    """One line of six writings at three weights, and which of them are drawn no lighter at the least of these than at the usual one."""
    said = ["a ", ("حرف", "ar"), " ", ("अक्षर", "hi"), " ", ("อักษร", "th"), " ", ("文字", "ja"), " ", ("글자", "ko")]
    names = {lang: language for lang, language, _ in WORDS}
    stuck = [names[lang] for word, lang in said[1::2] if drawing(word, FLEX, lang, font_weight=100) == drawing(word, FLEX, lang, font_weight=400)]
    lines = row(*(kit.figure(text(*(part if isinstance(part, str) else span(part[0], lang=part[1]) for part in said), font_family=FLEX, font_size=34, font_weight=weight, line_height=1.5, white_space="nowrap"),
                            text(f"font_weight={weight}", classes="code"), gap=0) for weight in (100, 400, 800)), justify_content="space-between", margin_top=14)
    return box(lines, text(f"Who stands in brings the weights it has. At 100 the {' and the '.join(stuck)} came out as at 400, for want of anything lighter; the others are lighter, each by as much as its family goes." if stuck else
                           "Every family that stood in has a lighter drawing for 100.", classes="caption"), gap=8)


# -- Arabic ------------------------------------------------------------

def arabic() -> Element:
    """One letter in the four shapes its neighbours ask of it, and a word with the places where its letters join."""
    size = 108

    def shapes(pen: Graphics) -> None:
        x = pen.width
        alone, three = (layout(said, font_family=FLEX, font_size=size, lang="ar") for said in ("ع", "ععع"))
        last, between, first = three.glyphs         # a line's glyphs are in the order they stand in, from the left
        for line, glyph, name in ((alone, alone.glyphs[0], "alone"), (three, first, "first"), (three, between, "between"), (three, last, "last")):
            x -= glyph.advance
            filled(pen, INK)
            drawn(pen, line.outline(glyph), x, 78)
            measured(pen, x, x + glyph.advance, 142, RED, 3)
            words(pen, f"{1000 * glyph.advance / size:.0f}", x + glyph.advance / 2, 158, 11, RED, 600, "center")
            words(pen, name, x + glyph.advance / 2, 173, 11, ASH, align="center")
            x -= 34

    def joined(pen: Graphics) -> None:
        line = layout("معلم", font_family=FLEX, font_size=132, lang="ar")
        left, foot = pen.width - line.width, 112
        filled(pen, INK)
        drawn(pen, outline("معلم", font_family=FLEX, font_size=132, lang="ar"), left, foot)
        stroked(pen, RED, 1.4)
        for glyph in sorted(line.glyphs, key=lambda each: each.x)[1:]:
            pen.line(left + glyph.x, foot - 26, left + glyph.x, foot + 12)
        x = pen.width
        for letter in "معلم":
            alone = layout(letter, font_family=FLEX, font_size=34, lang="ar")
            x -= alone.width
            filled(pen, ASH)
            drawn(pen, outline(letter, font_family=FLEX, font_size=34, lang="ar"), x, 190)
            x -= 16

    direction = text("الخط Roboto Flex له 13 محورًا.", font_family=FLEX, font_size=25, lang="ar", line_height=1.5)
    return box(
        kit.figure(canvas(shapes, height=180), caption="The letter ain alone, and three of it in a row, taken apart. Its neighbours decide which of four shapes it has."),
        kit.figure(canvas(joined, height=208), caption="Four letters as they are typed, from the right, and the word they make: teacher. Red is where one letter runs into the next."),
        kit.figure(direction, caption="A line that runs from the right, with a name and a number in it that run from the left: the face Roboto Flex has 13 axes."),
        gap=16)


# -- Devanagari and Thai -----------------------------------------------

def typed(characters: str) -> Element:
    """The characters of a syllable one by one as they are typed, a mark on the ring that stands for whatever it is put on."""
    return row(*(box(text("\u25cc" + each if "\u0900" <= each < "\u0980" and not each.isalpha() else each, font_family=FLEX, font_size=21, lang="th" if "\u0e00" <= each < "\u0e80" else "hi", line_height=1.6, white_space="nowrap"), background=CELL, min_width=30, height=36, align_items="center", justify_content="center")
                 for each in characters), gap=3)


def devanagari() -> Element:
    def one(said: str, note: str, marked: int | None = None) -> Element:
        line = layout(said, font_family=FLEX, font_size=92, lang="hi")

        def draw(pen: Graphics) -> None:
            for index, glyph in enumerate(line.glyphs):
                filled(pen, RED if index == marked else INK)
                drawn(pen, line.outline(glyph), glyph.x, 84)

        return row(box(typed(said), flex_grow=1), canvas(draw, width=108, height=108), text(note, classes="caption", width=150), gap=12, align_items="center", border_width=(1, 0, 0, 0), border_color=RULE)

    word = layout("देवनागरी", font_family=FLEX, font_size=92, lang="hi")

    def bar(pen: Graphics) -> None:
        """The word with its bar in red: what of the letters lies in the band that the bar of one of them fills."""
        letters = outline("देवनागरी", font_family=FLEX, font_size=92, lang="hi")
        filled(pen, INK)
        drawn(pen, letters, 0, 88)
        top = layout("क", font_family=FLEX, font_size=92, lang="hi")
        _, high, _, _ = top.outline(top.glyphs[0]).bounds()
        with pen.layer(clip=Path.rect(-6, 88 + high - 0.5, word.width + 12, 92 * BAR)):
            filled(pen, RED)
            drawn(pen, letters, 0, 88)

    return box(
        one("क्ष", "Three characters, and one letter that shows none of them."),
        one("र्क", "An r that has lost its vowel is a hook over the letter after it.", 1),
        one("कि", "The vowel is typed after the letter, said after it, and stands before it.", 0),
        kit.figure(canvas(bar, height=112), caption=f"The name of this writing, in {len('देवनागरी')} characters. It hangs from one bar, in red, and the bar must run through."), gap=0)


@cache
def stories(said: str) -> tuple[list[tuple[Path, int]], float]:
    """The letters of a Thai syllable as separate shapes, each with its story: 0 on the line, 1 over it, 2 over that."""
    size = 118
    line = layout(said, font_family=FLEX, font_size=size, lang="th")
    shapes: list[Path] = []
    for glyph in line.glyphs:
        for contour in line.outline(glyph).transformed((1, 0, 0, 1, glyph.x, 0)).subpaths():
            left, top, wide, high = contour.bounds()
            around = next((shape for shape in shapes if (own := shape.bounds())[0] <= left and own[1] <= top and own[0] + own[2] >= left + wide and own[1] + own[3] >= top + high), None)
            if around is None:
                shapes.append(contour)
            else:
                around.extend(contour)
    placed = []
    for shape in shapes:
        _, top, _, high = shape.bounds()
        foot = -(top + high) / size
        placed.append((shape, 0 if foot < 0.4 else 1 if foot < 0.73 else 2))
    return placed, line.width


def thai() -> Element:
    def one(said: str, note: str) -> Element:
        shapes, wide = stories(said)

        def draw(pen: Graphics) -> None:
            stroked(pen, RULE, 1)
            pen.line(0, 146, pen.width, 146)
            for shape, story in shapes:
                filled(pen, (INK, RED, ASH)[story])
                drawn(pen, shape, 0, 146)

        return row(box(typed(said), flex_grow=1), canvas(draw, width=136, height=166), text(note, classes="caption", width=150), gap=12, align_items="center", border_width=(1, 0, 0, 0), border_color=RULE)

    return box(one("ที่", "A letter, a vowel over it in red, and a tone over that in grey."), one("ปี่", "Here the tail of the letter is in the way, and both have moved to the left."),
               one("น้ำ", "The tone is typed before the ring and stands over it."))


# -- One character in four countries -----------------------------------

COUNTRIES = [("ja", "Japan", "'Noto Serif JP', 'Hiragino Mincho ProN'"), ("zh-Hans", "China", "'Noto Serif SC', 'Songti SC'"), ("zh-Hant", "Taiwan", "'Noto Serif TC', 'Songti TC'"),
             ("ko", "Korea", "'Noto Serif KR', 'AppleMyungjo'")]
ALIKE = "田"                 # a field, which all four write the same way
CHARACTERS = [("骨", "ほね", "bone"), ("直", "なお", "straight"), ("誤", "ご", "a mistake"), ("令", "れい", "an order")]


@cache
def one_size(character: str, lang: str, family: str) -> Path:
    """A character about the middle of its square, as large as its family has to be for the character all four write alike to be one unit high."""
    alike, own = (outline(each, font_family=family, font_size=1000, lang=lang) for each in (ALIKE, character))
    left, top, wide, high = alike.bounds()
    return own.transformed((1 / high, 0, 0, 1 / high, -(left + wide / 2) / high, -(top + high / 2) / high))


def one_character() -> Element:
    size = 92

    def cell(character: str, lang: str, family: str) -> Element:
        def draw(pen: Graphics) -> None:
            middle, large = size / 2 + 2, 0.72 * size
            if lang != "ja":
                filled(pen, "#ee9aa8")
                drawn(pen, one_size(character, "ja", family if family == FLEX else COUNTRIES[0][2]), middle, middle, large)
            filled(pen, INK)
            drawn(pen, one_size(character, lang, family), middle, middle, large)

        return canvas(draw, width=size + 6, height=size + 4)

    def alike(family: str | None) -> list[str]:
        """The countries whose characters all came out as those of the one before."""
        def drawn_in(lang: str, own: str) -> list[str]:
            return [(line := layout(character, font_family=family or own, font_size=1000, lang=lang)).outline(line.glyphs[0]).to_svg() for character, *_ in CHARACTERS]

        return [other[1] for one, other in zip(COUNTRIES, COUNTRIES[1:]) if drawn_in(one[0], one[2]) == drawn_in(other[0], other[2])]

    def block(family: str | None) -> Element:
        rows = [(box(text(ruby(character, reading), font_family=COUNTRIES[0][2], font_size=22, lang="ja", line_height=1.5), text(meaning, classes="caption")),
                 *(cell(character, lang, family or own) for lang, _, own in COUNTRIES)) for character, reading, meaning in CHARACTERS]
        return kit.table(rows, heads=("", *(text(f'{country} "{lang}"', color=RED if country in alike(family) else ASH) for lang, country, _ in COUNTRIES)), left=[1, 2, 3, 4], grid_template_columns="86px repeat(4, minmax(0px, 1fr))")

    found = alike(FLEX)
    said = f"{' and '.join(found)} came out as the one before it, character for character. At the right is how it should be. " if found else "All four came out apart. "
    named = [family.split("'")[1] for *_, family in COUNTRIES]
    rose = f"Rose, behind the others, is the Japanese drawing. Each family is brought to one size by {ALIKE}, which all four write alike."
    return kit.columns(
        kit.section("One character, by lang alone", block(FLEX), note=said + rose, code='lang="zh-Hant"'),
        kit.section("The same, by naming a family for each", block(None), code='font_family="Noto Serif TC"', note=rose + " So the rose that is left is mostly how each country writes, and what the hand of each family adds to it." + ("" if all(map(installed, named)) else " Not all of the families named are on this machine.")))


def parts() -> list[Element]:
    return [
        kit.section("The world’s letters, from one name", scripts(), weights(), code='text("อักษร", lang="th", font_family="Roboto Flex")',
                    note="The word for letter. Red is the family that stood in on this machine; where two draw the word alike, the second is in grey. The two lines are the foot and the height of the face’s own small letters."),
        kit.columns(kit.section("Letters that join", arabic()), kit.section("Letters that change places", devanagari(), note="As they are typed, and as they are set."),
                    kit.section("Letters that stack", thai(), note="Each story is moved for the one below."), spans=(4, 4, 4)),
        one_character(),
    ]
