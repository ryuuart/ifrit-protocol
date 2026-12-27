"""How far apart lines stand: what the eye has to do from one to the next, where the room is put, and what it does to a page."""

from math import atan2, degrees

from paragraph_setting.words import FACE, GREY, HAIR, INK, LEADING, MARGINS, MATTERS, RIVERS, ROSE, broken
from paragraph_setting.measured import SMALL
from sigil import Graphics, kit
from sigil.elements import Element, canvas, text
from sigil.text import TextLayout, layout

# A measure in ems of the type for about 35, 60 and 95 letters.
MEASURES = {"35 letters": 15.5, "60 letters": 26.5, "95 letters": 42.0}
GRID = 21
NOTES = ("Of the Troy type. It was first used in 1892, and is larger than the Golden. The Chaucer type is the Troy again, cut smaller, "
         "and the great book was set in it. All three were cut by Prince.")


def returned() -> Element:
    """The way of the eye from the end of a line to the start of the next, for every measure at every leading."""
    size = 11.5

    def shown(ems: float, height: float) -> Element:
        made = layout(RIVERS, width=ems * size, font_size=size, font_family=FACE, line_height=height, max_lines=4)
        end, start = made.lines[1], made.lines[2]
        rise = made.lines[2].baseline - made.lines[1].baseline
        angle = degrees(atan2(rise, end.left + end.width))

        def draw(pen: Graphics):
            lift = 0.24 * size
            ends = (end.left + end.width + 4, end.baseline - lift), (start.left - 5, start.baseline - lift)
            pen.stroke(ROSE)
            pen.stroke_width(3)
            pen.line(*ends[0], *ends[1])
            pen.no_stroke()
            pen.fill(INK)
            pen.text(made, 0, made.baseline)
            for x, y in ends:
                pen.circle(x, y, 2)
            pen.text_style(kit.SANS, 11, font_weight=700)
            pen.text(f"{angle:.1f}°", ems * size + 10, start.baseline)
        return kit.well(canvas(draw, width=ems * size + 40, height=made.height), padding=(8, 12), place="start")
    rows = []
    for height in (1.15, 1.35, 1.6):
        rows.append((text(f"{height}", font_weight=700), *(shown(ems, height) for ems in MEASURES.values())))
    return kit.section("The way back", kit.table(rows, heads=("line_height", *MEASURES), left=range(1, 4),
                                                  grid_template_columns="72px 268px 395px minmax(0px, 1fr)", column_gap=14),
                       minor=True, note="Rose is the way of the eye to the start of the next line, and beside it how steep that is. "
                                        "The flatter it lies, the easier it is to land on the wrong one.")


def sized() -> Element:
    """One measure in units, at three leadings and in three sizes, with the white that is left between the small letters of two lines."""
    measure = 346

    def shown(size: float, pitch: int) -> Element:
        made = layout(RIVERS, width=measure, font_size=size, font_family=FACE, line_height=f"{pitch}px", max_lines=3)
        above, below = made.lines[0], made.lines[1]
        white = pitch - SMALL * size

        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(ROSE)
            pen.rect(0, above.baseline, measure, below.baseline - SMALL * size - above.baseline)
            pen.fill(INK)
            pen.text(made, 0, made.baseline)
            pen.text_style(kit.SANS, 11, font_weight=700)
            pen.text(f"×{pitch / size:.2f}", measure + 8, made.lines[2].baseline)
            pen.text_style(kit.SANS, 11, font_weight=400)
            pen.fill(GREY)
            pen.text(f"{white / (SMALL * size):.1f}", measure + 8, below.baseline - white / 2 - SMALL * size + 4)
        return kit.well(canvas(draw, width=measure + 40, height=made.height), padding=(8, 5), place="start")
    sizes = 10, 13, 17
    rows = [(text(f'"{pitch}px"', font_weight=700), *(shown(size, pitch) for size in sizes)) for pitch in (15, 19, 24)]
    return kit.section("One leading in another size", kit.table(rows, heads=("line_height", *(f"{size}px" for size in sizes)), left=range(1, 4),
                                                              grid_template_columns="72px repeat(3, minmax(0px, 1fr))", column_gap=8), minor=True,
                       note="All in one measure of 346, so the way back is as steep all along a row. Rose is the white between the small letters of two lines, "
                            "grey how many of them would stand in it, and black how many times the size the leading is.")


def meant() -> Element:
    """The boxes of three lines, for each way of saying how far apart they are."""
    said = {
        "line_height unstated": ({}, "The face says: here {0:.1f}px for 15px type."),
        "line_height=1.7": (dict(line_height=1.7), "So many times the size. Half of what is added is above."),
        'line_height="24px"': (dict(line_height="24px"), "The same whatever the size is."),
        "line_height_step=24": (dict(line_height_step=24), "The least number of steps that holds the line."),
        "line_margin=(8, 0)": (dict(line_margin=(8, 0)), "Eight before every line, the first too."),
        "line_margin=(0, 8)": (dict(line_margin=(0, 8)), "Eight after every line, the last too."),
    }

    def shown(code: str, stated: dict, caption: str) -> Element:
        made = layout(MARGINS, width=170, font_size=15, font_family=FACE, max_lines=3, **stated)

        def draw(pen: Graphics):
            pen.no_stroke()
            for at, line in enumerate(made.lines):
                pen.fill(HAIR if at % 2 else kit.PALETTE.background)
                pen.rect(-8, line.top, 186, line.bottom - line.top)
            pen.fill(INK)
            pen.text(made, 0, made.baseline)
        return kit.figure(kit.well(canvas(draw, width=170, height=96), padding=12, place="start center"), code=code,
                          caption=caption.format(made.lines[1].baseline - made.lines[0].baseline))
    return kit.section("Where the room is put", kit.comparison((shown(code, *each) for code, each in said.items()), column_gap=12), minor=True,
                       note="A band is the box of one line. What shows between two of them is a margin.")


def together() -> Element:
    """A column and its notes over one grid of lines, with a dot wherever a line of each falls on the same one."""
    words = f"On leading\n{broken(LEADING)}"
    spans = [(0, 10, dict(font_size=20, font_weight=700)), (words.index("‘"), words.index("’") + 1, dict(font_size=19))]

    def shown(label: str, code: str, caption: str, columns: dict, notes: dict, level: bool = True, larger: bool = True) -> Element:
        left = layout(words, width=192, font_size=15, font_family=FACE, max_lines=9, spans=spans if larger else spans[:1], **columns)
        right = layout(broken(NOTES), width=88, font_size=10.5, font_family=FACE, **notes)
        # The first note stands by the first line under the heading: its type level with it, as in a row whose
        # align_items is "baseline", or the head of its box level with the head of the other.
        first = left.lines[1].baseline
        places = [(left, 0, 0.0), (right, 216, first - right.baseline if level else left.lines[1].top)]

        def draw(pen: Graphics):
            pen.stroke(HAIR)
            for step in range(11):
                pen.line(-6, first + (step - 1) * GRID, 306, first + (step - 1) * GRID)
            pen.no_stroke()
            pen.fill(INK)
            for made, x, y in places:
                pen.text(made, x, y + made.baseline)
            for step in range(9):
                line_of_grid = first + step * GRID
                if all(any(abs(y + line.baseline - line_of_grid) < 0.6 for line in made.lines) for made, _, y in places):
                    pen.circle(204, line_of_grid - 3, 2.6)
        return kit.figure(kit.well(canvas(draw, width=306, height=10 * GRID + 8), padding=12, place="start", overflow="hidden"),
                          label=label, code=code, caption=caption)
    step = dict(line_height_step=GRID)
    return kit.section("Two columns on the same lines", kit.comparison(
        shown("Each at its own", "line_height=1.45 and 1.5", "Level where they begin, and never again.", dict(line_height=1.45), dict(line_height=1.5), larger=False),
        shown("Both on one step", "line_height_step=21", "Boxes level, type not: small letters stand higher in a box as tall. "
              "A larger word takes two steps, and stands off the line.", step, step, False),
        shown("The first two set level", '… align_items="baseline"', "Every line of the notes stands on one of the text, but beside the larger word.", step, step),
        shown("Three of one to two of the other", '… line_height="14px"', "The notes keep their own leading, and every third of them meets every second of the text.",
              step, dict(line_height="14px"), larger=False), column_gap=12), minor=True,
        note=f"A hairline is every {GRID} from the first line of the text. A dot is where a line of both stands on it.")


def seated() -> Element:
    """Five ways for a few lines to stand in a frame that is taller than they are."""
    size, measure, deep = 15, 190, 144
    base = dict(width=measure, font_size=size, font_family=FACE, line_height="21px")
    plain = layout(MATTERS, max_lines=4, **base)
    cut = layout(plain.text[:plain.lines[-1].end], text_box_trim="trim-both", text_box_edge="cap alphabetic", **base)
    words = cut.text
    plain = layout(words, **base)
    spare = deep - plain.height
    feathered = layout(words, line_margin=(0, spare / (len(plain.lines) - 1)), **base)

    def shown(label: str, code: str, made: TextLayout, y: float) -> Element:
        def draw(pen: Graphics):
            pen.no_fill()
            pen.stroke(HAIR)
            pen.rect(-8, 0, measure + 16, deep)
            pen.no_stroke()
            pen.fill(INK)
            pen.text(made, 0, y + made.baseline)
            top, foot = y + made.lines[0].baseline - 0.7 * size, deep - y - made.lines[-1].baseline
            pen.fill(GREY)
            pen.text_style(kit.SANS, 11)
            pen.text(f"{abs(top):.0f}", measure + 14, max(9, top))
            pen.text(f"{abs(foot):.0f}", measure + 14, deep)
        return kit.figure(kit.well(canvas(draw, width=measure + 30, height=deep), padding=(14, 6)), label=label, code=code)
    return kit.section("Where a few lines stand in a deep frame", kit.comparison(
        shown("At the head", "unstated", plain, 0),
        shown("By its capitals", 'text_box_trim="trim-both"\ntext_box_edge="cap alphabetic"', cut, 0),
        shown("In the middle", 'the same, trimmed\nalign_items="center"', cut, (deep - cut.height) / 2),
        shown("On the foot", 'the same, trimmed\nalign_items="end"', cut, deep - cut.height),
        shown("Opened to fill it", f"line_margin=(0, {spare / (len(plain.lines) - 1):.3g})", feathered, 0), column_gap=12), minor=True,
        note="Beside each is what is left over the capitals and under the last line. No word asks that lines be opened to fill a frame: it is worked out here.")


def section() -> Element:
    return kit.section("How far apart the lines stand", returned(), sized(), meant(), together(), seated(), index=7,
                       note="Leading is a price too. The longer the line, the more it needs.")
