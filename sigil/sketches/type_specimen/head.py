"""The name of the face across the sheet, and what its file says of it.

The name is as wide in every weight. A heavier letter is a wider one, so for each weight the axis of width is looked up at
which the ink of the line ends on the margin again, and what grows heavier grows narrower.
"""

from functools import cache

from sigil import Graphics, kit, motion
from sigil.elements import Element, box, canvas, text
from sigil.signals import Readable, computed
from sigil.text import register_font

from .faces import FLEX, FLEX_FILE, HERE
from .pen import INK, filled, outline

NAME = "Roboto Flex"
MEASURE = 1360
SIZE = 243
STATIONS = [100, 250, 400, 700, 1000]
COLUMN = (MEASURE + 20) / 5 / MEASURE         # from where one of the five starts to where the next does, as a share of the measure
# From one weight to the next and back, with a rest at each.
REST, GO = 1.6, 1.4
ROUND = [1000, 100, 400, 700]


def ends(weight: float, width: float, size: float) -> tuple[float, float]:
    """Where the ink of the name starts and how wide it is."""
    left, _, wide, _ = outline(NAME, font_family=FLEX, font_size=size, font_weight=round(weight, 1), font_stretch=round(width, 4)).bounds()
    return left, wide


@cache
def fitted(weight: float, measure: float = MEASURE, size: float = SIZE) -> float:
    """The width, as a share of the usual one, at which the name in this weight is as wide as the measure."""
    low, high = 0.25, 1.51
    for _ in range(14):
        middle = (low + high) / 2
        low, high = (middle, high) if ends(weight, middle, size)[1] < measure else (low, middle)
    return low


def weight_at(time: float) -> float:
    """The weight of the name at a moment."""
    turn, along = divmod(time / (REST + GO), 1)
    here, there = ROUND[int(turn) % len(ROUND)], ROUND[(int(turn) + 1) % len(ROUND)]
    way = motion.smoothstep(0, 1, motion.clamp((along * (REST + GO) - REST) / GO))
    # The eye reads weight by ratios, so it goes by them.
    return round(here * (there / here) ** way)


def share(weight: float) -> float:
    """Where a weight stands along the row of the five, the light end of which is each one's own left edge."""
    place = max(index for index, each in enumerate(STATIONS[:-1]) if each <= weight)
    here, there = STATIONS[place:place + 2]
    return COLUMN * (place + (weight - here) / (there - here))


def name(time: Readable[float]) -> Element:
    weight = computed(lambda: weight_at(time()))
    width = computed(lambda: fitted(weight()))

    def draw(pen: Graphics) -> None:
        left, _ = ends(weight(), width(), SIZE)
        filled(pen, INK)
        pen.path(outline(NAME, font_family=FLEX, font_size=SIZE, font_weight=weight(), font_stretch=round(width(), 4)).transformed((1, 0, 0, 1, -left, 0.735 * SIZE)))

    def station(each: float) -> Element:
        measure = (MEASURE - 4 * 20) / 5
        width = fitted(each, measure - 2, 46)
        near = computed(lambda: abs(weight() - each) < 1)
        return kit.figure(text(NAME, font_family=FLEX, font_size=46, font_weight=each, font_stretch=width, white_space="nowrap", line_height=1),
                          text(f"weight {each}, width {width * 100:.0f}", color=computed(lambda: kit.PALETTE.warm if near() else kit.PALETTE.ash), classes="caption"))

    return box(
        canvas(draw, width=MEASURE, height=0.78 * SIZE),
        box(kit.timeline([COLUMN * place for place in range(len(STATIONS))], at=computed(lambda: share(weight())), height=14),
            kit.comparison(map(station, STATIONS)), gap=8), gap=18)


def facts() -> Element:
    face = FLEX_FILE
    file = f"{face.path.parent.name}/{face.path.name}"
    lists = [
        {"Family": face.names[1], "Drawn by": face.names[9], "Version": face.names[5].split(";")[0].removeprefix("Version ")},
        {"Licence": "SIL Open Font License 1.1", "File": file, "Bytes": f"{len(face.data):,}"},
        {"Units to the em": f"{face.units:,}", "Drawings": f"{face.glyphs}", "Characters": f"{face.characters}"},
        {"Axes": f"{len(face.axes)}", "Weight and slant it states": f"{face.weight}, {face.slant}", "Other forms": ", ".join(face.forms)},
    ]
    return kit.section("One face, from a file beside the sketch", kit.comparison(map(kit.output, lists), gap=40),
                       note="What is said here is read from the tables of the file, for the library answers only the name.",
                       code=kit.source(lambda: register_font(HERE / "RobotoFlex.ttf")))
