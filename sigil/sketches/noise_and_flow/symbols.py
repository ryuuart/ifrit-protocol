"""The signs of the chart, one function each. The chart and its legend are drawn by the same ones."""

from collections.abc import Sequence
from math import cos, pi, radians, sin, tau

import numpy as np

from sigil import Graphics, Path, arrange, brush

from .contour import along, area, ways
from .field import RANGE
from .pen import DOT, ENGRAVED, filled, lines, stroked, words
from .plan import ARC, Buoy, Sounding
from .sea import sea
from .survey import Light, Rock, sectors

PAPER, LAND, DRIES, SHORE, LAND_INK, WATER_INK, LINE, STREAM, MAGENTA, FLARE = (
    "#ece7d8", "#efe0b6", "#c6cda2", "#1d1a14", "#5b4527", "#1d2b30", "#2f5a68", "#4b5c60", "#a3195b", "#f3c53c")
TINTS = ((-50.0, "#e3e5da"), (-20.0, "#d3ddd7"), (-10.0, "#bfd1ce"), (-5.0, "#a8c3c4"))
RED_SECTOR = "#cf1f3a"
UNDER = "#8fb4b8"                               # what the tide has covered of the ground that dries

ON = 0.01                                       # a dot, as a dash: a pen has no word for one, so it is a stroke of next to nothing with a round end
#: The line of each depth, by its own dots and dashes, and how wide: it is known without its figure.
PATTERNS = {-2.0: ((ON, 2.3), 0.9), -5.0: ((ON, 2.5) * 4 + (ON, 5.4), 1.2), -10.0: ((8, 2.6, ON, 2.6), 0.9), -20.0: ((8, 2.6, ON, 2.6, ON, 2.6), 1.0),
            -50.0: ((8, 2.6, *(ON, 2.6) * 5), 1.0), -100.0: ((14, 3), 1.0)}

CREST = Path.from_svg("M -4 1.6 C -2.6 1.6 -2.4 -1.8 -0.6 -1.6 C 0.6 -1.4 0.4 0.2 -0.5 0 M -0.4 1.6 C 1 1.6 1.2 -1.8 3 -1.6 C 4.2 -1.4 4 0.2 3.1 0")
CROSS = Path.lines(np.array([(-3.2, 0, 3.2, 0), (0, -3.2, 0, 3.2)]))
STAR = Path.lines(np.array([(-3.4 * cos(turn), -3.4 * sin(turn), 3.4 * cos(turn), 3.4 * sin(turn)) for turn in (0, pi / 3, 2 * pi / 3)]))
SPIRAL = Path.polygon([(0.42 * turn * cos(turn), 0.42 * turn * sin(turn)) for turn in np.linspace(0.6, 5.2 * pi, 60)], closed=False)
LANTERN = Path.polygon([(reach * cos(turn), reach * sin(turn)) for turn, reach in zip(np.arange(10) * tau / 10 - pi / 2, (4.6, 1.9) * 5)])


def depth_line(pen: Graphics, level: float, found: Sequence[np.ndarray], closed: bool = True) -> None:
    dash, width = PATTERNS[level]
    stroked(pen, LINE, width, dash)
    lines(pen, found, closed=closed)


def falls_inward(pen: Graphics, outlines: Sequence[np.ndarray], down: float = 1.0) -> None:
    """Short strokes on the low side of closed lines: what is inside them is deeper."""
    stroked(pen, LINE, 0.8)
    for outline in outlines:
        places = arrange.along(Path.polygon(outline), spacing=13)
        side = down * (1 if area(outline) > 0 else -1)
        pen.instances(Path.line(0, 0, 0, 3.6 * side), np.array([(each.x, each.y) for each in places]), rotate=np.array([each.angle for each in places]), stroke_scaling=False)


def ribbon(line: np.ndarray, widths: np.ndarray) -> Path:
    """A line that is as wide at each of its places as is said for it."""
    return brush.ribbon(Path.polygon(line, closed=False), np.asarray(widths).tolist())


def wide(fast: np.ndarray | float) -> np.ndarray | float:
    """How wide a line of the stream is where it goes at so many knots: twice as wide where it is four times as fast."""
    return 1.5 * np.sqrt(fast)


def sounding(pen: Graphics, each: Sounding, size: float = 10.0, color: object = WATER_INK) -> None:
    """A depth, its decimal small and lowered. Ground that dries has a line under its figure, which is then a height."""
    x, y = each.at
    tenth = each.tenth
    layout = 2.55 * len(str(each.whole)) * size / 10
    left = x - layout - (1.2 if tenth is not None else 0)
    long = words(pen, each.whole, left, y + 0.34 * size, size, color, 400, face=ENGRAVED, font_style="italic")
    if tenth is not None:
        long += words(pen, tenth, left + long - 0.4, y + 0.56 * size, 0.68 * size, color, 400, face=ENGRAVED, font_style="italic")
    if each.depth < 0:
        stroked(pen, color, 0.6)
        pen.line(left - 0.5, y + 0.34 * size + 1.9, left + long * 0.62, y + 0.34 * size + 1.9)
    if each.bottom:
        words(pen, each.bottom, x, y + 0.34 * size + 8.2, 0.64 * size, color, 400, "center", ENGRAVED, font_style="italic")


def rock(pen: Graphics, each: Rock) -> None:
    """A star for one that covers and uncovers, with its height; a cross in dots for one awash; a cross for one just under; and for one with more water on it, its depth."""
    x, y = each.at
    if each.kind in ("covers", "dry"):
        stroked(pen, SHORE, 0.9)
        with pen.state():
            pen.translate(x, y)
            pen.path(STAR)
        sounding(pen, Sounding((x + 11.5, y + 1.5), -each.height), 8.5)
    elif each.kind in ("sunk", "awash"):
        stroked(pen, SHORE, 0.9)
        with pen.state():
            pen.translate(x, y)
            pen.path(CROSS)
            if each.kind == "awash":
                filled(pen, SHORE)
                pen.instances(DOT, np.array([(2.4, 2.4), (-2.4, 2.4), (2.4, -2.4), (-2.4, -2.4)]), scale=0.6)
    else:
        sounding(pen, Sounding((x, y), -each.height), 8.0, SHORE)


def danger(pen: Graphics, found: Sequence[np.ndarray]) -> None:
    stroked(pen, SHORE, 1.15, (ON, 2.5))
    lines(pen, found, closed=True)


def overfalls(pen: Graphics, crests: np.ndarray, color: object = WATER_INK) -> None:
    """Rows of breaking crests, each lying across the stream."""
    stroked(pen, color, 0.8)
    pen.instances(CREST, crests[:, :2], rotate=np.arctan2(crests[:, 3], crests[:, 2]) + pi / 2, stroke_scaling=False)


def eddy(pen: Graphics, x: float, y: float, way: float, size: float = 1.0) -> None:
    stroked(pen, WATER_INK, 0.85)
    pen.instances(SPIRAL, np.array([(x, y)]), scale=np.array([(size, way * size)]), stroke_scaling=False)


def point(pen: Graphics, tip: np.ndarray, way: np.ndarray, size: float, color: object = WATER_INK) -> None:
    side = np.array([-way[1], way[0]])
    filled(pen, color)
    pen.polygon([tip + 1.5 * size * way, tip - 7 * size * way + 2.7 * size * side, tip - 5.4 * size * way, tip - 7 * size * way - 2.7 * size * side])


def tidal_arrow(pen: Graphics, line: np.ndarray, is_flood: bool, size: float = 1.0, color: object = WATER_INK, width: float = 0.9) -> None:
    """The way of a tide, bent as the water goes: the flood is feathered on one side of its tail and the ebb is plain."""
    way, back = ways(line)[-1], ways(line)[0]
    stroked(pen, color, width)
    lines(pen, [line])
    point(pen, line[-1], way, 0.8 * size, color)
    if is_flood:
        stroked(pen, color, width)
        off = np.array([back[1], -back[0]])
        for root in along(line, 2.6 * size, closed=False)[:4]:
            pen.line(*root, *(root - 2.6 * size * back + 4.2 * size * off))


def rate_beside(pen: Graphics, at: np.ndarray, way: np.ndarray, fast: float, size: float = 8.0, off: float = 6.5) -> None:
    """A rate in knots, along an arrow and over it."""
    turned = (float(np.arctan2(way[1], way[0])) + pi / 2) % pi - pi / 2
    with pen.state():
        pen.translate(*at.tolist())
        pen.rotate(turned)
        words(pen, f"{fast:.1f} kn", 0, -off + 3, size, WATER_INK, 400, "center", ENGRAVED, font_style="italic")


def current_arrow(pen: Graphics, line: np.ndarray, size: float = 1.0) -> None:
    """The way of a stream that never turns: a tail that swings from side to side, and an open point."""
    line = along(line, 0.7, closed=False)
    way, share = ways(line), np.linspace(0, 1, len(line))
    beside = np.column_stack([-way[:, 1], way[:, 0]]) * (2.0 * size * np.sin(4 * tau * share) * np.minimum(1, 4 * (1 - share)))[:, None]
    stroked(pen, WATER_INK, 0.9)
    lines(pen, [line + beside])
    tip, back = line[-1], way[-1]
    side = np.array([-back[1], back[0]])
    pen.polygon([tip - 5.5 * size * back + 3.4 * size * side, tip, tip - 5.5 * size * back - 3.4 * size * side], closed=False)


def diamond(pen: Graphics, x: float, y: float, name: str, reach: float = 8.0) -> None:
    filled(pen, PAPER)
    stroked(pen, MAGENTA, 1.2)
    pen.fill(PAPER)
    pen.polygon([(x - reach, y), (x, y - reach), (x + reach, y), (x, y + reach)])
    words(pen, name, x, y + 3.4, 9.5, MAGENTA, 700, "center", ENGRAVED)


def light(pen: Graphics, x: float, y: float, turned: float = -0.7) -> None:
    """A lantern, with a flare that points out of its way."""
    with pen.state():
        pen.translate(x, y)
        with pen.state():
            pen.rotate(turned)
            filled(pen, MAGENTA)
            pen.path(Path.from_svg("M 4 0 C 10 -4.6 16 -4.8 18.5 0 C 16 4.8 10 4.6 4 0 Z"))
        filled(pen, PAPER)
        pen.circle(0, 0, 5.4)
        filled(pen, SHORE)
        pen.path(LANTERN)
        filled(pen, PAPER)
        pen.circle(0, 0, 0.9)


def sector_arcs(pen: Graphics, each: Light, reach: float = ARC) -> None:
    """What is seen of a light from round it: an arc for each colour, a white one over the water alone and a red one lettered, and a broken line where one gives way to another."""
    x, y = each.at
    runs = sectors(each)
    for colour, start, end in runs:
        if not colour:
            continue
        turns = np.radians(np.linspace(start, end, max(3, end - start)))
        line = np.column_stack([x + reach * np.sin(turns), y - reach * np.cos(turns)])
        over_land = sea().depth(line) < -RANGE
        for run in np.split(np.arange(len(line)), np.flatnonzero(np.diff(over_land)) + 1):
            if (colour == "R" or not over_land[run[0]]) and len(run) > 1:
                stroked(pen, RED_SECTOR if colour == "R" else FLARE, 2.0 if colour == "R" else 1.5, cap="butt")
                lines(pen, [line[run]])
        if len(runs) > 1:
            stroked(pen, SHORE, 0.5, (2.4, 2.0), "butt")
            for turn in np.radians((start, end)):
                pen.line(x + 8 * sin(turn), y - 8 * cos(turn), x + reach * sin(turn), y - reach * cos(turn))
        if colour == "R":
            middle = radians((start + end) / 2)
            words(pen, "R", x + (reach + 5) * sin(middle), y - (reach + 5) * cos(middle) + 2.2, 6.5, RED_SECTOR, 600, "center", ENGRAVED)


def buoy(pen: Graphics, each: Buoy) -> None:
    """A pillar with two cones over it: both up for the north quarter and both down for the south, base to base for the east and point to point for the west."""
    with pen.state():
        pen.translate(*each.at)
        up, down = [(-2.6, 0), (2.6, 0), (0, -4.6)], [(-2.6, -4.6), (2.6, -4.6), (0, 0)]
        top, foot = {"N": (up, up), "S": (down, down), "E": (up, down), "W": (down, up)}[each.quarter]
        filled(pen, SHORE)
        for cone, high in ((foot, -10.5), (top, -15.8)):
            pen.polygon([(x, y + high) for x, y in cone])
        stroked(pen, SHORE, 0.8)
        pen.line(0, -10, 0, -3)
        filled(pen, FLARE)
        stroked(pen, SHORE, 0.8)
        pen.fill(FLARE)
        pen.polygon([(-2.4, 0), (-1.3, -6), (1.3, -6), (2.4, 0)])
        filled(pen, SHORE)
        pen.circle(0, 0, 1.0)


def anchor(pen: Graphics, x: float, y: float, size: float = 1.0) -> None:
    with pen.state():
        pen.translate(x, y)
        pen.scale(size)
        stroked(pen, MAGENTA, 1.3)
        pen.path(Path.from_svg("M 0 -3.6 L 0 6 M -3.2 -1.4 L 3.2 -1.4 M -5 2 C -4.6 5 -2.4 6.4 0 6.4 C 2.4 6.4 4.6 5 5 2"))
        pen.circle(0, -5.2, 1.5)


def beacon(pen: Graphics, at: np.ndarray) -> None:
    filled(pen, PAPER)
    pen.circle(*at, 3.2)
    stroked(pen, SHORE, 0.9)
    pen.circle(*at, 3.0)
    filled(pen, SHORE)
    pen.circle(*at, 1.0)


def track(pen: Graphics, line: np.ndarray) -> None:
    """A way that is told to a ship: a broken line, for no mark ashore holds her on it."""
    stroked(pen, MAGENTA, 1.1, (9, 3.6), "butt")
    lines(pen, [line])


def leading_line(pen: Graphics, front: np.ndarray, rear: np.ndarray, end: np.ndarray) -> None:
    """Whole where it is to be steered by, and broken on behind to the two marks."""
    stroked(pen, SHORE, 0.8)
    pen.line(*front, *end)
    stroked(pen, SHORE, 0.8, (3, 2.4))
    pen.line(*front, *rear)
    beacon(pen, front)
    beacon(pen, rear)


def clearing_line(pen: Graphics, start: np.ndarray, end: np.ndarray) -> None:
    """A line from a mark that just clears a danger."""
    stroked(pen, MAGENTA, 0.8, (5, 2.4, ON, 2.4))
    pen.line(*start, *end)


def cliff(pen: Graphics, line: np.ndarray, inland: float) -> None:
    """Teeth along a coast, on the side of the land."""
    way = ways(line)
    side = np.column_stack([-way[:, 1], way[:, 0]]) * inland
    long = 3.4 + 1.5 * np.sin(1.9 * np.arange(len(line)))
    foot, tip = line, line + side * long[:, None] * 1.25
    filled(pen, SHORE)
    pen.path(Path.polygons(np.stack([foot - 1.35 * way, tip, foot + 1.35 * way], axis=1)))


def parting(pen: Graphics, found: Sequence[np.ndarray]) -> None:
    """The one line of the stream that comes to a stop: water on either side of it goes another way."""
    stroked(pen, STREAM, 1.3, (6, 2.2, 1.6, 2.2), "butt")
    lines(pen, found)
