"""What every sign of the chart says, what it is found by, and how many of it there are: each drawn by the function that draws it on the chart."""

from collections.abc import Callable
from math import tau

import numpy as np

from sigil import Graphics, Path
from sigil.elements import Element, box, canvas, span, text

from . import survey, symbols
from .chart import FLOATS
from .contour import contours
from .field import Grid
from .pen import DOT, ENGRAVED, INK, RED, filled, stroked, words
from .plan import Buoy, LEVELS, Sounding, plan
from .relief import hachures
from .sea import sea
from .survey import Rock
from .symbols import DRIES, LAND, LAND_INK, PAPER, SHORE, TINTS, WATER_INK

WIDE, HIGH = 84, 44                             # units: the piece of the chart that a sign is shown on
MIDDLE = np.array([WIDE / 2, HIGH / 2])
SHOAL = dict(TINTS)[-10.0]


def level(left: float, right: float, down: float = MIDDLE[1], places: int = 17) -> np.ndarray:
    return np.column_stack([np.linspace(left, right, places), np.full(places, down)])


def bowed(left: float, right: float, down: float, rise: float = 4.0) -> np.ndarray:
    line = level(left, right, down)
    line[:, 1] -= rise * np.sin(np.linspace(0, np.pi, len(line)))
    return line


def stream(pen: Graphics) -> None:
    for fast, down in ((0.1, 7), (0.5, 16), (2.0, 26), (7.0, 37)):
        filled(pen, symbols.STREAM)
        pen.path(symbols.ribbon(bowed(6, 54, down, 1.5), np.full(17, symbols.wide(fast))))
        words(pen, f"{fast:g} kn", 60, down + 2.5, 8, WATER_INK, 400, "left", ENGRAVED, font_style="italic")


def depth_lines(pen: Graphics) -> None:
    for index, each in enumerate(LEVELS):
        down = 5 + 6.8 * index
        dash, wide = symbols.PATTERNS[each]
        stroked(pen, symbols.LINE, wide, dash)
        pen.line(6, down, 62, down)
        words(pen, f"{-each:.0f}", 67, down + 2.5, 7.5, symbols.LINE, 600, "left", ENGRAVED)


def hollow(pen: Graphics) -> None:
    turn = np.linspace(0, tau, 40)[:-1]
    line = np.column_stack([MIDDLE[0] + 28 * np.cos(turn), MIDDLE[1] + 14 * np.sin(turn)])
    symbols.depth_line(pen, -50.0, [line])
    symbols.falls_inward(pen, [line])


def soundings(pen: Graphics) -> None:
    symbols.sounding(pen, Sounding((18, 14), 8.6), 12)
    symbols.sounding(pen, Sounding((44, 28), 46.0), 12)
    symbols.sounding(pen, Sounding((68, 14), 112.0), 12)


def bottoms(pen: Graphics) -> None:
    for x, deep, letter in ((14, 68, "M"), (33, 41, "fS"), (52, 16.3, "S"), (71, 9.1, "G")):
        symbols.sounding(pen, Sounding((x, 16), deep, letter), 11)


def dries(pen: Graphics) -> None:
    ground = np.vstack([[(0, 0), (84, 0)], level(84, 0, 33, 30) + np.column_stack([np.zeros(30), 3 * np.sin(np.arange(30) / 2.4)])])
    filled(pen, DRIES)
    pen.polygon(ground)
    stroked(pen, SHORE, 0.75, (symbols.ON, 1.9))
    pen.polygon(ground[2:], closed=False)
    filled(pen, LAND)
    pen.rect(0, 0, WIDE, 9)
    stroked(pen, SHORE, 1.5)
    pen.line(0, 9, WIDE, 9)
    symbols.sounding(pen, Sounding((30, 21), -1.4), 11)
    symbols.sounding(pen, Sounding((60, 20), -2.8), 11)


def rocks(pen: Graphics) -> None:
    for x, high in ((14, 0.7), (45, -1.4), (69, -4.2)):
        symbols.rock(pen, Rock((x, 22), high))


def danger(pen: Graphics) -> None:
    one, two = Rock((33, 22), -3.1), Rock((49, 22), -4.4)
    fine = Grid(0, 0, WIDE, HIGH, 1)
    x, y = fine.places
    away = np.minimum(*(np.hypot(x - each.at[0], y - each.at[1]) for each in (one, two)))
    symbols.danger(pen, contours(fine, -away, -9.0, least=20))
    for each in (one, two):
        symbols.rock(pen, each)


def overfalls(pen: Graphics) -> None:
    symbols.overfalls(pen, np.array([(x + 5 * (row % 2), 10 + 8 * row, 0.0, 1.0) for row in range(4) for x in (22, 34, 46, 58)]))


def eddies(pen: Graphics) -> None:
    symbols.eddy(pen, 26, 22, 1.0, 1.35)
    symbols.eddy(pen, 58, 22, -1.0, 1.35)


def parting(pen: Graphics) -> None:
    at = np.linspace(-1.35, 1.35, 30)
    symbols.parting(pen, [np.column_stack([MIDDLE[0] - 2 + 26 * at, MIDDLE[1] + 13 * at]), np.column_stack([MIDDLE[0] - 2 + 26 * at, MIDDLE[1] - 13 * at])])
    words(pen, "slack", 60, 24, 9.5, WATER_INK, 400, "left", ENGRAVED, font_style="italic")


def tidal(is_flood: bool) -> Callable[[Graphics], None]:
    def draw(pen: Graphics) -> None:
        line = bowed(18, 66, 27)
        symbols.tidal_arrow(pen, line, is_flood, 1.25)
        symbols.rate_beside(pen, line[8], np.array([1.0, 0.0]), 2.7 if is_flood else 0.3, 8.5, 9)
    return draw


def current(pen: Graphics) -> None:
    line = level(18, 66, 27, 40)
    symbols.current_arrow(pen, line, 1.25)
    symbols.rate_beside(pen, line[20], np.array([1.0, 0.0]), 0.4, 8.5, 9)


def track(pen: Graphics) -> None:
    symbols.track(pen, np.array([(2, 31), (52, 26), (82, 9)]))
    words(pen, "095°—275°", 6, 23, 8.5, symbols.MAGENTA, 400, "left", ENGRAVED)


def leading(pen: Graphics) -> None:
    symbols.leading_line(pen, np.array([28.0, 28.0]), np.array([12.0, 34.0]), np.array([80.0, 8.5]))


def clearing(pen: Graphics) -> None:
    symbols.clearing_line(pen, np.array([8.0, 10.0]), np.array([80.0, 26.0]))
    symbols.danger(pen, [np.column_stack([54 + 8 * np.cos(np.linspace(0, tau, 24)[:-1]), 33 + 8 * np.sin(np.linspace(0, tau, 24)[:-1])])])
    symbols.rock(pen, Rock((54, 33), -1.2))


def light(pen: Graphics) -> None:
    x, y = 26.0, 24.0
    symbols.light(pen, x, y, 0.0)
    for colour, start, end, wide in ((symbols.FLARE, -0.9, -0.2, 1.6), (symbols.RED_SECTOR, -0.2, 0.25, 2.2), (symbols.FLARE, 0.25, 0.8, 1.6)):
        turns = np.linspace(start, end, 16)
        stroked(pen, colour, wide, cap="butt")
        pen.polygon(np.column_stack([x + 34 * np.cos(turns), y + 34 * np.sin(turns)]), closed=False)
    words(pen, "R", 66, 28, 8, symbols.RED_SECTOR, 600, "left", ENGRAVED)


def buoys(pen: Graphics) -> None:
    for index, quarter in enumerate("NESW"):
        symbols.buoy(pen, Buoy((13 + 19.5 * index, 33), quarter))


def slopes(pen: Graphics) -> None:
    grid = Grid(0, 0, WIDE, HIGH, 2)
    x, y = grid.places
    height = 44 * np.exp(-(((x - 38) / 25) ** 2 + ((y - 20) / 17) ** 2)) + 3.6
    filled(pen, LAND_INK)
    pen.path(Path.polygons(hachures(grid, height)))


def cliffs(pen: Graphics) -> None:
    line = bowed(4, 80, 32, 7)
    filled(pen, SHOAL)
    pen.polygon(np.vstack([line, [(84, 44), (0, 44)]]))
    symbols.cliff(pen, line, -1.0)
    stroked(pen, SHORE, 1.5)
    pen.polygon(line, closed=False)


def heights(pen: Graphics) -> None:
    filled(pen, SHORE)
    pen.circle(34, 22, 1.4)
    words(pen, 34, 40, 26, 11, SHORE, 400, "left", ENGRAVED)


def numbered(pen: Graphics) -> None:
    stroked(pen, LAND_INK, 0.7)
    pen.circle(*MIDDLE, 7.5)
    words(pen, "C", *(MIDDLE + (0, 4)), 11, SHORE, 600, "center", ENGRAVED)


def names(pen: Graphics) -> None:
    filled(pen, LAND)
    pen.rect(0, 0, WIDE, HIGH / 2)
    words(pen, "Land", WIDE / 2, 15, 12, SHORE, 400, "center", ENGRAVED)
    words(pen, "Water", WIDE / 2, 37, 12, WATER_INK, 400, "center", ENGRAVED, font_style="italic")


def floats(pen: Graphics) -> None:
    turn = np.linspace(0, 3.4 * tau, 180)
    way = np.column_stack([6 + 3.1 * turn - 6 * np.sin(turn), 23 + 6 * np.cos(turn)])
    filled(pen, RED)
    pen.path(symbols.ribbon(way, 0.2 + 1.7 * np.linspace(0, 1, 180) ** 1.5))
    pen.instances(DOT, way[-1:], scale=2.9)


def entries() -> list[tuple[str, list[tuple[Callable[[Graphics], None], object, str, str, int | str]]]]:
    """In four columns: the sign, what it is drawn on, what it is called, what it is found by, and how many there are."""
    made, here = plan(), sea()
    letters = sum(bool(each.bottom) for each in made.soundings)
    least = survey.way_through()[1]
    return [
        ("The water", [
            (stream, PAPER, "The steady stream", "The way it goes with the tide taken out. The spacing is even; the width is the speed.", len(survey.streams())),
            (floats, PAPER, "A float", "Where it has been in the last three tides, a loop for each: the tide pushes it over the lines. Press on the water to let one go.", FLOATS),
            (tidal(True), PAPER, "Flood", "Where the tide turns the stream about: the way three hours before high water, feathered, with its rate at springs.", len(made.turnings)),
            (tidal(False), PAPER, "Ebb", "The way three hours after high water at the same place, plain.", len(made.turnings)),
            (current, PAPER, "A stream that never turns", "Where the steady part is stronger than any tide. No two are within seven miles.", len(made.currents)),
            (overfalls, SHOAL, "Overfalls", "Where speed times the rise of the bed under it is in the worst hundredth and a half.", sum(len(each) for each in made.overfalls)),
            (eddies, PAPER, "An eddy", "Where the stream's number has a top or a pit, wound the way the water goes round.", len(made.eddies)),
            (parting, PAPER, "Slack, and the lines that part there", "Where the number is a pass. Water on either side of a line goes another way.", 1),
        ]),
        ("The bed", [
            (depth_lines, PAPER, "Lines of depth", "Level lines of the bed, in metres. Each is told by its dots and dashes, and its figure breaks it.", len(made.numbers)),
            (hollow, PAPER, "A hollow", "A closed line with deeper water inside: the short strokes point down.", ""),
            (soundings, PAPER, "Soundings", "As many as there is room for, the shoalest first. What is over a tenth is cut off, never rounded up.", len(made.soundings)),
            (bottoms, PAPER, "The bottom", "Mud, fine sand, sand, gravel, rock: what the fastest water of a tide leaves lying.", letters),
            (rocks, SHOAL, "A rock", "Where eight octaves stand over the bed of five. A star covers and uncovers, a cross is under less than two metres, and a figure is its depth.", len(made.rocks)),
            (danger, SHOAL, "The line of danger", "A line of dots round a rock, and one round two that are near.", len(survey.danger_lines())),
        ]),
        ("The way for a ship", [
            (track, PAPER, "The way through", f"The deepest there is from west to east: nowhere less than {least:.0f} metres.", len(survey.way_through()[0]) - 1),
            (leading, PAPER, "Beacons in line", "The longest straight way in to an anchorage, with ground behind it for two marks. It is steered where the line is whole.", 1),
            (clearing, SHOAL, "A clearing bearing", "From a light, just past a rock. Keep to the side it says and the rock is missed.", 1),
            (light, SHOAL, "A light", "On the place of a coast that sees the most water. Red over a rock, and nothing where land is in the way.", len(made.lights)),
            (numbered_diamond, PAPER, "A tidal diamond", "A place with a column of its own in the table: the narrows, the open stream, an eddy, slack water.", 4),
            (buoys, PAPER, "A buoy", "Where the way goes within two miles of ten metres: pass to the north, east, south or west of it, by its cones.", len(made.buoys)),
            (anchorage, SHOAL, "An anchorage", "6 to 20 metres, never eight tenths of a knot, and the most land round it.", len(survey.anchorages())),
        ]),
        ("The land", [
            (slopes, LAND, "Slopes", "A stroke runs down from one level to the next. It is thicker where the ground is steeper, and away from the north west.", f"{len(hachures(here.grid, here.height)):,}"),
            (dries, SHOAL, "Ground that dries", "Between the lines of low and high water. A figure with a line under it is a height over the datum.", len(made.drying)),
            (cliffs, LAND, "A cliff", "The coast where the ground behind it is of the steepest eighth.", len(survey.cliffs())),
            (heights, LAND, "A height", "The tops, in metres over high water.", len(made.summits)),
            (numbered, LAND, "An island's letter", "In the order of their size. By it an island is found in the tables.", len(made.letters)),
            (names, SHOAL, "Names", f"Upright for land and leaning for water, where they cover nothing that matters. {made.refused} marks found no room and were left out.", len(made.names)),
        ]),
    ]


def numbered_diamond(pen: Graphics) -> None:
    symbols.diamond(pen, *MIDDLE.tolist(), "A", 11)


def anchorage(pen: Graphics) -> None:
    symbols.anchor(pen, *MIDDLE.tolist(), 1.5)


def legend() -> Element:
    def entry(draw: Callable[[Graphics], None], ground: object, name: str, found_by: str, many: int | str) -> Element:
        def clipped(pen: Graphics) -> None:
            with pen.layer(clip=Path.rect(0, 0, WIDE, HIGH)):
                draw(pen)
        return box(canvas(clipped, width=WIDE, height=HIGH, background=ground, flex_shrink=0),
                   box(text(span(name, font_weight=700, color=INK), f"  {many}" if many != "" else "", classes="caption"), text(found_by, classes="caption", font_size=10.5, line_height=1.3)),
                   display="grid", grid_template_columns=f"{WIDE}px 1fr", column_gap=11, align_items="start")

    def column(name: str, of: list) -> Element:
        return box(text(name, classes="label"), *(entry(*each) for each in of), display="flex", flex_direction="column", gap=9)
    return box(*(column(name, of) for name, of in entries()), display="grid", grid_template_columns="repeat(4, minmax(0px, 1fr))", column_gap=26)
