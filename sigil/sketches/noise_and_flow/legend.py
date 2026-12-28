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
from .lettering import Figure
from .plan import Buoy, LEVELS, Sounding, plan
from .relief import hachures
from .sea import sea
from .survey import Lead, Rock
from .symbols import COVERED, DRIES, LAND, LAND_INK, PAPER, SHORE, TINTS, WATER_INK
from .tides import safe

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
        line = bowed(6, 54, down, 1.5)
        pen.path(symbols.ribbon(line, np.full(17, symbols.wide(fast))))
        pen.instances(symbols.HEAD, line[8:9], scale=min(1.5, 0.75 + 0.45 * fast ** 0.5))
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


def drying(pen: Graphics) -> None:
    ground = np.vstack([[(0, 0), (84, 0)], level(84, 0, 33, 30) + np.column_stack([np.zeros(30), 3 * np.sin(np.arange(30) / 2.4)])])
    filled(pen, DRIES)
    pen.polygon(ground)
    stroked(pen, SHORE, 0.75, (symbols.ON, 1.9))
    pen.polygon(ground[2:], closed=False)
    filled(pen, LAND)
    pen.rect(0, 0, WIDE, 9)
    stroked(pen, SHORE, 1.5)
    pen.line(0, 9, WIDE, 9)


def dries(pen: Graphics) -> None:
    drying(pen)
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
    words(pen, "part", 60, 24, 9.5, WATER_INK, 400, "left", ENGRAVED, font_style="italic")


def tidal(is_flood: bool) -> Callable[[Graphics], None]:
    def draw(pen: Graphics) -> None:
        line = bowed(18, 66, 27)
        symbols.tidal_arrow(pen, line, is_flood, 1.25)
        symbols.figure(pen, Figure("2.7 kn" if is_flood else "0.3 kn", (42, 14), 0, 8.5))
    return draw


def current(pen: Graphics) -> None:
    line = level(18, 66, 27, 40)
    symbols.current_arrow(pen, line, 1.25)
    symbols.figure(pen, Figure("0.4 kn", (42, 17), 0, 8.5))


def track(pen: Graphics) -> None:
    symbols.track(pen, np.array([(2, 31), (52, 26), (82, 9)]))
    words(pen, "095°—275°", 6, 23, 8.5, symbols.MAGENTA, 400, "left", ENGRAVED)
    words(pen, "least 31 m", 8, 40, 8.5, symbols.MAGENTA, 400, "left", ENGRAVED)


def leading(pen: Graphics) -> None:
    symbols.leading_line(pen, Lead(np.array([20.0, 31.0]), np.array([8.0, 35.5]), np.array([44.0, 22.0]), np.array([82.0, 7.75]), 1.0))
    symbols.anchor(pen, 44, 22, 0.9)


def clearing(pen: Graphics) -> None:
    symbols.clearing_line(pen, np.array([8.0, 10.0]), np.array([80.0, 26.0]))
    symbols.danger(pen, [np.column_stack([54 + 8 * np.cos(np.linspace(0, tau, 24)[:-1]), 33 + 8 * np.sin(np.linspace(0, tau, 24)[:-1])])])
    symbols.rock(pen, Rock((54, 33), -1.2))


def light(pen: Graphics) -> None:
    x, y = 45.0, 22.0
    filled(pen, LAND)
    pen.rect(x, 0, WIDE - x, HIGH)
    stroked(pen, SHORE, 1.4)
    pen.line(x, 0, x, HIGH)
    for colour, start, end, wide in ((symbols.FLARE, 0.25, 0.37, 1.7), (symbols.RED_SECTOR, 0.37, 0.47, 2.2), (symbols.FLARE, 0.47, 0.75, 1.7), (symbols.FLARE, 0.75, 1.25, 0.75)):
        turns = tau * np.linspace(start, end, 24)
        stroked(pen, colour, wide, cap="butt")
        pen.polygon(np.column_stack([x + 16 * np.cos(turns), y + 16 * np.sin(turns)]), closed=False)
    stroked(pen, SHORE, 0.5, (2.4, 2.0), "butt")
    for turn in (0.37, 0.47):
        pen.line(x + 6 * np.cos(tau * turn), y + 6 * np.sin(tau * turn), x + 16 * np.cos(tau * turn), y + 16 * np.sin(tau * turn))
    words(pen, "044°", 28, 42, 6.5, SHORE, 400, "right", ENGRAVED)
    words(pen, "080°", 26, 25, 6.5, SHORE, 400, "right", ENGRAVED)
    symbols.light(pen, x, y, -2.5)


def bank(pen: Graphics) -> None:
    turn = np.linspace(0, tau, 40)[:-1]
    ring = np.column_stack([34 + 14 * np.cos(turn), 28 + 12 * np.sin(turn)])
    filled(pen, DRIES)
    pen.polygon((ring - (34, 28)) * 0.55 + (34, 28))
    symbols.danger(pen, [ring])
    symbols.danger_mark(pen, 34, 28)
    symbols.sounding(pen, Sounding((66, 26), -1.6, is_aside=True), 11, SHORE)


def passage(pen: Graphics) -> None:
    for down, turn in ((0, 1), (HIGH, -1)):
        coast = np.column_stack([np.linspace(0, WIDE, 40), down + turn * (5 + 7 * np.exp(-((np.linspace(0, WIDE, 40) - 38) / 12) ** 2))])
        filled(pen, LAND)
        pen.polygon([(0, down), *coast, (WIDE, down)])
        stroked(pen, SHORE, 1.4)
        pen.polygon(coast, closed=False)
    symbols.sounding(pen, Sounding((38, 22), 6.4), 12)


def covered(pen: Graphics) -> None:
    drying(pen)
    stroked(pen, COVERED, 0.75, cap="butt")
    pen.lines(np.array([(0, down, WIDE, down) for down in (20.4, 23.0, 25.6, 28.2)]))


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
    least = survey.way_through()[2]
    return [
        ("The water", [
            (stream, PAPER, "The steady stream", "The way it goes with the tide taken out. The spacing is even, the width is the speed, and a head here and there points with it.", len(survey.streams())),
            (floats, PAPER, "A float", "Where it has been in the last three tides, a loop for each: the tide pushes it over the lines. Press on the water to let one go.", FLOATS),
            (tidal(True), PAPER, "Flood", "Where the tide turns the stream about: the way three hours before high water, feathered, with the most it runs at springs, and in a strait the most in all its breadth.", len(made.turnings)),
            (tidal(False), PAPER, "Ebb", "The way three hours after high water at the same place, plain, with the most it runs that way.", len(made.turnings)),
            (current, PAPER, "A stream that never turns", "Where the water goes the same way through the whole round of a tide, and the most it runs at springs.", len(made.currents)),
            (overfalls, SHOAL, "Overfalls", "Where speed times the rise of the bed under it is in the worst hundredth and a half.", sum(len(each) for each in made.overfalls)),
            (eddies, PAPER, "An eddy", "Where the stream's number has a top or a pit, wound the way the water goes round.", len(made.eddies)),
            (parting, PAPER, "Where streams part", "Where the number is a pass there is no steady stream, only the tide. Water on either side of a line goes another way.", 1),
        ]),
        ("The bed", [
            (depth_lines, PAPER, "Lines of depth", "Level lines of the bed, in metres. Each is told by its dots and dashes, and by a figure that breaks it where there is room for one.", len(made.numbers)),
            (hollow, PAPER, "A hollow", "A closed line with deeper water inside: the short strokes point down.", ""),
            (soundings, PAPER, "Soundings", "As many as there is room for, the shoalest first. What is over a tenth is cut off, so that there is never less water than it says.", len(made.soundings)),
            (bottoms, PAPER, "The bottom", "Mud, fine sand, sand, gravel, rock: what the fastest water of a tide leaves lying.", letters),
            (rocks, SHOAL, "A rock", "Where eight octaves stand over the bed of five. A star covers and uncovers, a cross is under less than two metres, and a figure is its depth.", len(made.rocks)),
            (danger, SHOAL, "The line of danger", "A line of dots round a rock or a bank that dries, and one round two that are near.", len(survey.danger_lines())),
            (bank, SHOAL, "A bank that dries, by itself", "A black and red mark with two balls stands on it, for there is water on every side. Its height is rounded up, and stands beside it in brackets.", sum(each.is_alone for each in survey.shoals())),
        ]),
        ("The way for a ship", [
            (track, PAPER, "The way through", f"The deepest from west to east: never less than {safe(least, 'depth'):.0f} metres, and there it says so.", len(survey.way_through()[0]) - 1),
            (leading, PAPER, "Beacons in line", "The way in that passes the most danger, with ground behind it for two marks. It is steered where it is whole: from a mile outside the last danger to the anchor.", 1),
            (clearing, SHOAL, "A clearing bearing", "From a light, just past a rock, and cut to the safe side. Keep to the side it says and the rock is missed.", 1),
            (light, SHOAL, "A light", "Where a coast sees the most water, its flare to the widest of it. The ring is what is seen of it: red on a rock, thin over land, none where land is in the way. Bearings are from seaward.", len(made.lights)),
            (numbered_diamond, PAPER, "A tidal diamond", "A place with a column of its own in the table: the narrows, the open stream, an eddy, and where streams part.", 4),
            (buoys, PAPER, "A buoy", "Where the way goes within two miles of ten metres: its cones and bands say on which side to pass.", len(made.buoys)),
            (passage, SHOAL, "What a strait will carry", "The deepest that a ship may be and go through it at low water, where it is shoalest on her way.", len(made.passages)),
            (anchorage, SHOAL, "An anchorage", "6 to 20 metres, never eight tenths of a knot, and the most land round it.", len(survey.anchorages())),
        ]),
        ("The land", [
            (slopes, LAND, "Slopes", "A stroke runs down from one level to the next. It is thicker where the ground is steeper, and away from the north west.", f"{len(hachures(here.grid, here.height)):,}"),
            (dries, SHOAL, "Ground that dries", "Between the lines of low and high water. A figure with a line under it is a height over the datum, rounded up.", len(made.drying)),
            (covered, SHOAL, "The tide over it", "Lines on the ground that is under water at this moment. They come in and go out with the clock.", ""),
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
