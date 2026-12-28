"""The thirteen axes of the face, each with what it moves, three of them as one field, and a grade that rolls along a still word.

An axis is worth driving from frame to frame in a line that is read only where it leaves the line where it is. That goes by
one thing, whether the axis changes how far one letter stands from the next, and is measured here and not known by its name.
"""

from functools import cache

from sigil import Graphics, kit, motion
from sigil.elements import Element, box, canvas, text
from sigil.signals import Readable
from sigil.text import layout

from .faces import FLEX, FLEX_FILE, Axis, at
from .pen import ASH, CELL, INK, RED, RULE, drawn, filled, outline, stroked, words

SETS = {"capitals": "HAMBURGEFONTSIV", "small": "hamburgefontsiv", "figures": "0123456789"}
SHOWN = {"YTFI": "0179", "YTAS": "hdl"}         # what an axis is shown on, where the usual three letters have nothing for it to move
USUAL = "Hag"
WHAT = {
    "opsz": "Optical size", "wght": "Weight", "GRAD": "Grade", "wdth": "Width", "slnt": "Slant", "XOPQ": "Thick strokes", "YOPQ": "Thin strokes",
    "XTRA": "White inside", "YTUC": "Height of capitals", "YTLC": "Height of small letters", "YTAS": "Height of ascenders", "YTDE": "Depth of tails", "YTFI": "Height of figures"}


@cache
def grows(axis: Axis, said: str) -> float:
    """How much longer some letters come to be from the least end of an axis to the most, in shares of their length at the least."""
    ends = [layout(said, font_family=FLEX, font_size=1000, **at(**{"opsz": 14, axis.tag: value})).width for value in (axis.least, axis.most)]
    return ends[1] / ends[0] - 1


def table() -> Element:
    """Every axis: its ends, a few letters at both of them, and how much it moves each kind of character."""
    high = 56

    def rail(axis: Axis) -> Element:
        def draw(pen: Graphics) -> None:
            def across(value: float) -> float:
                return 1 + (value - axis.least) / (axis.most - axis.least) * (pen.width - 2)

            stroked(pen, INK, 1)
            pen.line(0, 17, pen.width, 17)
            filled(pen, INK)
            pen.rect(max(0, min(across(axis.default) - 1, pen.width - 2)), 12, 2, 10)
            words(pen, f"{axis.least:g}".replace("-", "\u2212"), 0, 33, 10.5, ASH)
            words(pen, f"{axis.most:g}".replace("-", "\u2212"), pen.width, 33, 10.5, ASH, align="right")
            if axis.default not in (axis.least, axis.most):
                words(pen, f"{axis.default:g}".replace("-", "\u2212"), max(6, across(axis.default)), 8, 10.5, INK, align="center")

        return canvas(draw, width=132, height=36)

    def ends(axis: Axis) -> Element:
        said = SHOWN.get(axis.tag, USUAL)
        size, foot = 48, 41

        def draw(pen: Graphics) -> None:
            least, most = ({"font_family": FLEX, "font_size": size, **at(**{"opsz": 14, axis.tag: value})} for value in (axis.least, axis.most))
            filled(pen, "#c9c4b8")
            drawn(pen, outline(said, **least), 0, foot)
            stroked(pen, RED, 1.1)
            drawn(pen, outline(said, **most), 0, foot)

        return canvas(draw, width=132, height=high)

    def share(axis: Axis, said: str) -> str:
        change = grows(axis, said)
        return "0" if abs(change) < 0.0005 else f"{change:+.0%}".replace("-", "\u2212")

    def middle(*content: Element, align: str = "flex-end") -> Element:
        return box(*content, height=high, justify_content="center", align_items=align)

    rows = []
    for axis in FLEX_FILE.axes:
        still = all(abs(grows(axis, said)) < 0.0005 for said in SETS.values())
        rows.append((middle(text(WHAT[axis.tag], font_size=13, font_weight=600), text(axis.tag, classes="code"), align="flex-start"), middle(rail(axis)), ends(axis),
                     *(middle(text(share(axis, said))) for said in SETS.values()),
                     middle(text("stands still" if still else "moves the run", color=RED if still else INK, font_weight=700 if still else 400))))
    return kit.table(rows, heads=("the axis", "least, its own, most", "grey the least, red the most", *SETS, "the run"), left=[1, 2],
                     grid_template_columns="1fr auto auto auto auto auto 92px")


WEIGHTS, WIDTHS = [100, 250, 400, 700, 1000], [25, 60, 100, 151]
GRADES = [-200, 0, 150]
LETTER = "a"


@cache
def stem(weight: float, width: float, grade: float) -> float:
    """How thick the upright of the letter is a quarter of the way up, in thousandths of its size."""
    path = outline(LETTER, font_family=FLEX, font_size=1000, font_weight=weight, font_stretch=width / 100, **at(opsz=14, GRAD=grade))
    left, _, wide, _ = path.bounds()
    place = right = next(left + wide - step for step in range(int(wide)) if path.contains(left + wide - step, -130))
    while path.contains(place, -130):
        place -= 1
    return right - place


def field() -> Element:
    """Weight down by width across, and in each crossing one letter at three grades side by side, with the stem of each."""
    size, wide, gap, tall = 78, 670, 34, 178

    def style(weight: float, width: float, grade: float) -> dict:
        return {"font_family": FLEX, "font_size": size, "font_weight": weight, "font_stretch": width / 100, **at(opsz=14, GRAD=grade)}

    # Every column is as wide as three of its heaviest letters.
    columns = [3 * layout(LETTER, **style(1000, width, 0)).width for width in WIDTHS]
    between = (wide - gap - sum(columns)) / (len(WIDTHS) - 1)
    lefts = [gap + sum(columns[:place]) + between * place for place in range(len(WIDTHS))]

    def draw(pen: Graphics) -> None:
        for left, width in zip(lefts, WIDTHS):
            words(pen, f"{width}", left, 12, 11, INK, 600)
        words(pen, "width", 0, 12, 11, ASH)
        for down, weight in enumerate(WEIGHTS):
            top = 22 + down * tall
            stroked(pen, RULE, 1)
            pen.line(0, top, pen.width, top)
            words(pen, f"{weight}", 0, top + 84, 11, INK, 600)
            if not down:
                words(pen, "weight", 0, top + 16, 11, ASH)
                words(pen, "grade", 0, top + 32, 11, ASH)
            for left, width, column in zip(lefts, WIDTHS, columns):
                foot, step = top + 92, column / 3
                rooms = [layout(LETTER, **style(weight, width, grade)).width for grade in GRADES]
                same = max(rooms) - min(rooms) < 0.01
                for place, (grade, room) in enumerate(zip(GRADES, rooms)):
                    begin = left + place * step
                    if not down:
                        words(pen, f"{grade}".replace("-", "\u2212"), begin, top + 32, 10.5, ASH)
                    filled(pen, INK)
                    drawn(pen, outline(LETTER, **style(weight, width, grade)), begin, foot)
                    words(pen, f"{stem(weight, width, grade):.0f}", begin, foot + 22, 11, INK, 600)
                    filled(pen, RED if same else INK)
                    pen.rect(begin, foot + 34, room - 2, 1.5)
                words(pen, f"{rooms[1] / size * 1000:.0f}", left, foot + 50, 10.5, RED if same else INK, 600)

    return canvas(draw, width=wide, height=22 + tall * len(WEIGHTS))


# -- A crest along a word ----------------------------------------------

WORD = "HAMBURGEFONTSIV"            # the proofing word of type designers: most of the shapes a Latin face has to get right
LIGHT, HEAVY = -200, 150
EACH, SWELL, CREST, PERIOD = 0.085, 0.62, 0.236, 3.2

# A letter climbs to its crest quicker than it falls from it, so the wave leans the way it travels.
swell = motion.keyframes([(0, 0), (CREST, 1), (SWELL, 0)], "sine-in-out")


def crest(time: Readable[float]) -> Element:
    """The word set once with the grade rolling along it, over the same roll on the axis of weight, which sets it anew."""
    face = dict(font_family=FLEX, font_weight=600, font_stretch=1.1)
    # The room between letters grows with the type, the cut for the size does not, so the size is found and not divided out.
    size = 100.0
    for _ in range(6):
        size *= 1358 / layout(WORD, font_size=size, **face).width
    still = layout(WORD, font_size=size, **face)

    def amount(index: int) -> float:
        return swell(time() % PERIOD - index * EACH)

    word = text(WORD, font_size=size, line_height=0.86, white_space="nowrap", **face,
                move=lambda piece: at(GRAD=round(motion.lerp(LIGHT, HEAVY, amount(piece.index)))))

    def guides(pen: Graphics) -> None:
        stroked(pen, RED, 0.8)
        for glyph in still.glyphs:
            pen.line(glyph.x, 0, glyph.x, pen.height)

    def meter(pen: Graphics) -> None:
        """The grade each letter is drawn at, as ink standing in a bar as wide as its letter."""
        for index, glyph in enumerate(still.glyphs):
            filled(pen, CELL)
            pen.rect(glyph.x, 0, glyph.advance - 4, pen.height)
            filled(pen, INK)
            high = max(1.0, amount(index) * pen.height)
            pen.rect(glyph.x, pen.height - high, glyph.advance - 4, high)

    small = 66
    heavier = dict(font_family=FLEX, font_size=small, font_stretch=1.1)

    @cache
    def reach(letter: str, weight: int) -> float:
        return layout(letter, font_weight=weight, **heavier).width

    def pushed(pen: Graphics) -> None:
        """Every letter begins where the one before it ends, so each that swells pushes along all that come after it."""
        rest = x = 0.0
        filled(pen, INK)
        for index, letter in enumerate(WORD):
            weight = round(motion.lerp(300, 900, amount(index)))
            stroked(pen, RULE, 0.8)
            pen.line(rest, 0, rest, pen.height)
            if abs(x - rest) > 0.4:
                stroked(pen, RED, 0.8)
                pen.line(x, 0, x, pen.height)
            filled(pen, INK)
            drawn(pen, outline(letter, font_weight=weight, **heavier), x, 56)
            rest, x = rest + reach(letter, 300), x + reach(letter, weight)
        words(pen, f"{1000 * (x - rest) / small:.0f} thousandths of the size farther" if x - rest > 0.5 else "at rest", x + 12, 54, 12, RED if x - rest > 0.5 else ASH, 600)

    wide = layout(WORD, font_weight=900, **heavier).width + 200
    stands = box(canvas(guides, position="absolute", inset=0), word, position="relative", width=1360)
    return box(
        kit.figure(stands, canvas(meter, width=1360, height=30), label="Grade from \u2212200 to 150, letter after letter. The word is set once, and the red lines are where its letters begin.",
                   code='text(WORD, move=lambda piece: dict(font_variation_settings=f\'"GRAD" {…}\'))'),
        kit.columns(
            kit.figure(canvas(pushed, width=wide, height=74), label="The same crest on the axis of weight, from 300 to 900. Grey is where a letter began, red where it is."),
            kit.figure(text("A weight is wider when it is heavier, so the line has to be set again in every frame and goes on moving under the eye. A grade is a heavier drawing cut to the same "
                            "width: for ink that spreads, for light type on dark, or for a word that is to light up without a step aside.", font_size=12.5, line_height=1.45, color=ASH)),
            spans=(8, 4)), gap=22)


def parts(time: Readable[float]) -> list[Element]:
    still = sum(all(abs(grows(axis, said)) < 0.0005 for said in SETS.values()) for axis in FLEX_FILE.axes)
    return [
        kit.columns(
            kit.section("Its thirteen axes", table(), note=f"How much longer a line gets from one end of each to the other. {still} of them leave every letter where it was.", code='font_variation_settings=\'"XTRA" 603\''),
            kit.section("Weight, width and grade", field(), note="One letter at the lightest grade, the face’s own and the heaviest. Under each is how thick its upright is, and in red the room it takes, which is one for all three. In thousandths of the size. At weight 1000 the heaviest grade has hardly anywhere left to go."),
            spans=(6, 6)),
        kit.section("Heavier, and not wider", crest(time)),
    ]
