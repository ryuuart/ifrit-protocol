"""What stands beside a column: a reading, a gloss, marks of stress, a line down a phrase, and a note in the margin."""

from collections.abc import Iterator

from japanese_page.squares import GREY, INK, RED, ROSE, squares, tall
from sigil import Graphics, glyphs, kit
from sigil.elements import Element, canvas, column, text
from sigil.text import TextLayout, layout

LATIN = dict(font_family=kit.SANS, lang="en", font_size="0.42em")
BASES = [
    ("a Han", "紫が", 1, "むらさき", {}),
    ("compound", "東京駅", 2, "とうきょう", {}),
    ("gloss", "紫陽花が", 3, "hydrangea", LATIN),
    ("number", "38年", 2, "さんじゅうはち", {}),
]
SECOND = {"紫が": "violet", "東京駅": "Tokyo", "紫陽花が": "あじさい", "38年": "since 1963"}
POSITIONS = [
    ('"over"', dict(ruby_position="over"), False), ('"under"', dict(ruby_position="under"), False),
    ('"alternate"', {}, True), ('"over", both', dict(ruby_position="over"), True),
]
ALIGNED = [("fewer", "国語辞典", "じてん", {}), ("as many", "漢字", "かんじ", {}), ("far more", "志", "こころざし", {}), ("Latin", "紫陽花", "hydrangea", LATIN)]
ALIGNS = "space-around", "space-between", "center", "start"
LEANT = [("kana", "この志を"), ("Han", "大志士"), ("brackets", "「志」"), ("spaces", "の　志　を")]
OVERHANGS = "auto", "spaces", "none"

STRESSED = "見逃す。"
SHAPES = "sesame", "dot", "circle", "double-circle", "triangle"
MARKS = [
    *((f"{shape}", f'"{shape}"', dict(text_emphasis=f"{shape} {RED}")) for shape in SHAPES),
    *((f"open {shape.removesuffix('-circle')}", f'"open {shape}"', dict(text_emphasis=f"open {shape} {RED}")) for shape in SHAPES),
    ("one's own", "\"'※'\"", dict(text_emphasis=f"'※' {RED}")),
    ("in ink", '"sesame"', dict(text_emphasis="sesame")),
    ("at the left", '"over left"', dict(text_emphasis=f"sesame {RED}", text_emphasis_position="over left")),
    ("a reading", "ruby", dict(text_emphasis=f"sesame {RED}", ruby=[(1, 2, "のが")])),
]

PHRASE = "傍線を引く"
LINES = [
    ("At the right", "underline", dict(text_decoration=f"underline {RED} 1.6px", text_underline_offset="0.55em")),
    ("At the left", "position left", dict(text_decoration=f"underline {RED} 1.6px", text_underline_position="left", text_underline_offset="0.55em")),
    ("At both", "overline too", dict(text_decoration=f"underline overline {RED} 1.6px", text_underline_offset="0.55em")),
    ("Wavy", "wavy", dict(text_decoration=f"underline wavy {RED} 1.4px", text_underline_offset="0.55em")),
    ("Double", "double", dict(text_decoration=f"underline double {RED} 1.4px", text_underline_offset="0.55em")),
    ("A wash", "background", dict(background=ROSE)),
]
READ, READING = "吾輩は猫である", [(0, 2, "わがはい"), (3, 4, "ねこ")]
MET = [
    ("As it is set", "unstated", {}),
    ("Moved out", "offset 1.12em", dict(text_underline_offset="1.12em")),
    ("Moved over", "position left", dict(text_underline_position="left", text_underline_offset="0.55em")),
]
CROSSED = "第12回GPU展を見に行った"                      # lined for eleven of its fourteen, over the foot of a column of seven

ABOUT, NOTED = "どこで生れたかとんと見当がつかぬ。何でも薄暗いじめじめした所でニャーニャー泣いていた事だけは記憶している。", "薄暗いじめじめした所"


def read(base: tuple, stated: dict, two: bool, em: float = 18) -> Element:
    """A word and what comes after it, with a reading and, for ``two``, what it means besides."""
    _, words, end, reading, own = base
    other = SECOND[words]
    second = [(0, end, other, LATIN if other.isascii() else {})] if two else []
    return squares(words, em, foot=False, said=9, line_height=1.1, text_combine_upright="digits 2",
                   ruby=[(0, end, reading, own | {"color": RED}), *((*each[:3], each[3] | {"color": GREY}) for each in second)], **stated)


def aligned(case: tuple, align: str, em: float = 18) -> Element:
    _, words, reading, own = case
    return squares(words, em, foot=False, said=0.12, line_height=1.1, ruby=[(0, len(words), reading, own | {"color": RED})], ruby_align=align)


def leant(words: str, overhang: str, em: float = 18) -> Element:
    """A reading of five over one Han, and how many ems its base was opened by."""
    made = tall(words, em, line_height=1.1, ruby=[(words.index("志"), words.index("志") + 1, "こころざし", {"color": RED})], ruby_overhang=overhang)
    opened = (made.lines[0].bottom - tall(words, em).lines[0].bottom) / em
    return column([squares(made, em, foot=False, said=9), text(f"{round(opened, 2):g} em", font_size=11, color=RED if opened > 0.01 else GREY,
                                                             font_weight=700 if opened > 0.01 else 400)], gap=4, align_items="flex-start")


def readings():
    tables = [
        kit.section("Which side", kit.table([(name, *(read(base, stated, two) for base in BASES)) for name, stated, two in POSITIONS],
                                            heads=("", *(base[0] for base in BASES)), left=range(1, 5), grid_template_columns="1fr repeat(4, 72px)"),
                    code="ruby_position=…", minor=True),
        kit.section("The narrower in the room of the wider",
                    kit.table([(name, *(aligned(case, name) for case in ALIGNED)) for name in ALIGNS], heads=("", *(case[0] for case in ALIGNED)), left=range(1, 5),
                              grid_template_columns="1fr repeat(4, 72px)"), code="ruby_align=…", minor=True),
        kit.section("What a long one leans over",
                    kit.table([(name, *(leant(words, name) for _, words in LEANT)) for name in OVERHANGS], heads=("", *(name for name, _ in LEANT)), left=range(1, 5),
                              grid_template_columns="1fr repeat(4, 72px)"), code="ruby_overhang=…", minor=True),
    ]
    return kit.columns(*tables)


def stressed():
    return kit.section(
        "Marks of stress",
        kit.comparison(kit.figure(kit.well(squares(STRESSED, 24, foot=False, said=9, line_height=1.7, **stated), height=122, padding=(12, 0),
                                           place="start center"), label=label, code=code) for label, code, stated in MARKS),
        note="One for each character, but for a stop and for a character with a reading on that side.", code="text_emphasis=…", minor=True)


def lined(words: str, start: int, end: int, stated: dict, em: float = 25, depth: float | None = None, **style) -> Element:
    return squares(words, em, depth, foot=depth is not None, said=9, spans=[(start, end, stated)], **{"line_height": 1.9} | style)


def sidelines():
    def case(label: str, code: str, body: Element, caption: str | None = None):
        return kit.figure(kit.well(body, height=184, padding=(14, 0), place="start center"), label=label, code=code, caption=caption)
    line = dict(text_decoration=f"underline {RED} 1.6px")

    def over_foot(**stated):
        # The columns stand far enough apart that each line is nearer its own.
        return lined(CROSSED, 0, 11, line | {"text_underline_offset": "0.55em"}, 20, 7, line_height=2.6, **stated)
    return kit.columns(
        kit.section("A line down the side of a phrase",
                    kit.comparison(case(label, code, lined("ここに" + PHRASE, 3, 8, stated, 19),
                                        "The offset moves the right one alone." if label == "At both" else None)
                                   for label, code, stated in LINES),
                    code="text_decoration=…", minor=True),
        kit.section("Where it meets a reading",
                    kit.comparison(case(label, code, lined(READ, 0, 4, line | stated, 22, ruby=READING)) for label, code, stated in MET),
                    code="text_underline_…=…", minor=True),
        kit.section("Over figures, letters and a foot", kit.comparison([
            case("Turned", "unstated", over_foot(), "It stops with the characters."),
            case("Set across", '"digits 2"', over_foot(text_combine_upright="digits 2"), "And goes on at the next head.")]), minor=True),
        spans=(6, 3, 3))


def standing():
    """The room of everything that stands beside one layout, outlined, and the same as the layout says it."""
    em = 25
    made = tall("東京の夜を見る", em, line_height=2, ruby=[(0, 2, "とうきょう"), (5, 6, "み", dict(ruby_position="under"))],
                spans=[(3, 4, dict(text_emphasis="sesame"))])

    def draw(pen: Graphics):
        pen.fill(INK)
        pen.text(made, 0, 0)
        pen.no_fill()
        for index, note in enumerate(made.annotations, 1):
            pen.stroke(RED)
            pen.stroke_width(1)
            pen.rect(note.x, note.y, note.width, note.height)
            pen.no_stroke()
            pen.fill(RED)
            pen.text_style(kit.SANS, 10.5, font_weight=700)
            left = note.x < made.width / 2
            pen.text_align("right" if left else "left", "top")
            pen.text(str(index), note.x - 4 if left else note.x + note.width + 4, note.y)
            pen.no_fill()
    rows = [(f"{index}", "a reading" if note.width * 1.5 < note.height or note.x < 1 else "a mark", made.text[note.start:note.end],
             f"{note.x:.0f}, {note.y:.0f}", f"{note.width:.0f} × {note.height:.0f}")
            for index, note in enumerate(made.annotations, 1)]
    return kit.section(
        "Where it all stands",
        kit.columns(kit.well(canvas(draw, width=made.width, height=made.height), height=200, padding=0),
                    column(kit.table(rows, heads=("", "", "beside", "x, y", "width × height"), left=(1, 2)),
                           kit.listing("for note in layout.annotations:", "    pen.rect(note.x, note.y,", "             note.width, note.height)",
                                       marked="annotations", font_size=12), gap=20), spans=(5, 7)),
        code="layout.annotations", minor=True)


def phrase(made: TextLayout, words: str) -> Iterator[tuple[float, float, float, float]]:
    """The room a phrase takes in each column it stands in, as wide as its characters: x, y, width and height."""
    start = made.text.index(words)
    held: dict[int, list] = {}
    for piece in glyphs.split(made):
        if start <= piece.glyphs[0].character < start + len(words):
            held.setdefault(piece.glyphs[0].line, []).append(piece.bounds)
    for index, bounds in held.items():
        line = made.lines[index]
        yield line.baseline - line.descent, bounds[0].y, line.ascent + line.descent, bounds[-1].y + bounds[-1].height - bounds[0].y


def margin():
    """A note whose leader ends at the words it is about, wherever they have been set."""
    em, across, reach = 18, 640.0, 190.0
    made = tall(ABOUT, em, height=9.5 * em, line_height=1.9, spans=[(ABOUT.index(NOTED), ABOUT.index(NOTED) + len(NOTED), dict(background=ROSE))])
    note = layout("A dim, damp place.\nThe leader ends at these words, not at a point: set the column shorter and it follows.",
                  width=reach - 30, font_family=kit.SANS, font_size=12, line_height=1.45, spans=[(0, 18, dict(font_weight=700))])

    def draw(pen: Graphics):
        pen.translate(across - made.width, 0)
        pen.fill(INK)
        pen.text(made, 0, 0)
        # Over the heads, and down between two columns to the middle of the phrase, so that it crosses no character.
        x, y, _, long = list(phrase(made, NOTED))[-1]
        gap, over, middle = x - 0.45 * em, -9, y + long / 2
        pen.no_fill()
        # Grey, for a red line beside a column is a sideline.
        pen.stroke(GREY)
        pen.stroke_width(0.8)
        pen.lines([(made.width - across, over, gap, over), (gap, over, gap, middle), (gap, middle, x - 2, middle)])
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(x - 1, middle, 5)
        pen.fill(INK)
        pen.text(note, made.width - across, 2 + note.lines[0].baseline)
    return kit.section("A note in the margin", kit.well(canvas(draw, width=across, height=9.5 * em + 4), height=200, padding=0),
                       code="glyphs.split(layout), Piece.bounds", minor=True)


def section():
    return kit.section(
        "What stands beside",
        readings(), stressed(), sidelines(), kit.columns(standing(), margin()),
        index=6, note="Over a line is at the right of a column, and under it at the left.")
