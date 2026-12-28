"""A size is a drawing of its own: the same letters as they are cut for a caption, for a text and for a poster, brought to one height."""

from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, text
from sigil.text import layout

from .faces import FLEX, at
from .pen import ASH, INK, RED, drawn, filled, outline, stroked, words

DRAWINGS = [8, 14, 24, 48, 144]
SAID = "Rag 8"
LINE = "The average space between two words is the width of the letter o."      # Johnston, page 78


def style(drawing: float) -> dict:
    return dict(font_family=FLEX, **at(opsz=drawing))


def x_height(drawing: float) -> float:
    """How high an x is, in shares of the size: a text whose room is cut back to its x is as high as that."""
    return layout("x", font_size=1000, text_box_trim="trim-both", text_box_edge="ex alphabetic", **style(drawing)).height / 1000


def measured(drawing: float) -> list[float]:
    """What the drawing is made of, in thousandths of the size."""
    def bounds(letter: str) -> tuple[float, float, float, float]:
        return outline(letter, font_size=1000, **style(drawing)).bounds()

    n = layout("n", font_size=1000, **style(drawing))
    return [bounds("I")[3], 1000 * x_height(drawing), bounds("l")[2], bounds("-")[3], bounds("n")[0], n.width]


def one(drawing: float) -> Element:
    size = 74 / x_height(drawing)

    def draw(pen: Graphics) -> None:
        foot = 112
        stroked(pen, RED, 0.8)
        pen.line(0, foot - 74, pen.width, foot - 74)
        pen.line(0, foot, pen.width, foot)
        filled(pen, INK)
        drawn(pen, outline("Rag", font_size=size, **style(drawing)), 0, foot)
        own = outline("Rag", font_family=FLEX, font_size=drawing)
        drawn(pen, own, 0, 262)
        words(pen, f"{drawing}, as large as it is meant to be", 0, 306, 11, ASH)

    return kit.figure(canvas(draw, width=256, height=310), label=f"Cut for {drawing}", code=f"'\"opsz\" {drawing}'")


def over_one_another() -> Element:
    def draw(pen: Graphics) -> None:
        high, foot = 112, 186
        small, large = (outline(SAID, font_size=high / x_height(drawing), **style(drawing)) for drawing in (8, 144))
        filled(pen, "#c9c4b8")
        drawn(pen, small, 0, foot)
        filled(pen, RED)
        drawn(pen, large, 0, foot)
        stroked(pen, INK, 0.8)
        pen.line(0, foot - high, pen.width, foot - high)
        pen.line(0, foot, pen.width, foot)

    return kit.figure(canvas(draw, height=242), label="Cut for 144, over cut for 8", caption="At one height of the small letters the large cut has a thinner stroke, closer letters and taller capitals.")


def table() -> Element:
    names = ["capital", "small letter", "stem", "hyphen", "white before n", "room of n"]
    columns = [measured(drawing) for drawing in DRAWINGS]
    return kit.table([(name, *(f"{column[place]:.0f}" for column in columns)) for place, name in enumerate(names)],
                     heads=("in thousandths of the size", *map(str, DRAWINGS)), marked=1)


def lines() -> Element:
    ways = [("Cut for 9, untold", {}), ("Cut for 144: thin, tight and grey", at(opsz=144)), ("As the file has it by itself, which is for 14", dict(font_optical_sizing="none"))]
    codes = ["font_size=9", "font_variation_settings='\"opsz\" 144'", 'font_optical_sizing="none"']
    return box((kit.figure(text(LINE, font_family=FLEX, font_size=9, lang="en", line_height=1.3, **declared), label=label, code=code) for (label, declared), code in zip(ways, codes)), gap=16)


def parts() -> list[Element]:
    return [kit.section("Drawn for its size", kit.comparison(map(one, DRAWINGS)),
                        kit.columns(over_one_another(), table(), lines(), spans=(5, 4, 3), margin_top=22),
                        note="Five cuts of the face with their small letters brought to one height. A small size needs a larger eye, a stouter stroke and more white, and gets them untold.")]
