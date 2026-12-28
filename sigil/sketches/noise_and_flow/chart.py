"""The head of the sheet: a chart of an archipelago that is one number, and floats that are let go on it by the clock."""

from functools import cache
from math import cos, floor, pi, sin, tau

import numpy as np

from sigil import Frame, Graphics, Path, kit, use_frame
from sigil.elements import Element, box, canvas
from sigil.events import PointerEvent
from sigil.signals import Readable, computed, signal

from .contour import along, area, contours, ways
from .field import FLOW, HEIGHT, HOURS, MILE, WIDTH
from .pen import ASH, DOT, ENGRAVED, FAINT, INK, RED, filled, lines, pictured, stroked, words
from .sea import Gap, Sea, gap, sea
from .streams import followed, streamlines, swelling

TURN = 14.0                                     # seconds that a tide takes to go round
FRAME = 30.0                                    # units: the border of the chart
APART = 14.0                                    # units between one stream and the next
FLOATS = 46
KEEPS = 4 * HOURS                               # hours of its way that a float shows
STRAITS = ((2, 0), (4, 3), (6, 7), (1, 7))      # pairs of islands, the largest being 0

LAND, SHORE, LAND_INK, FATHOM, WATER = "#efe0b6", "#1d1a14", "#5b4527", "#4d7480", "#22343b"
TINTS = ((None, "#ece7d8"), (-45.0, "#e0e4d8"), (-25.0, "#cfdad3"), (-10.0, "#b5cac7"))
FATHOMS = (-100.0, -80.0, -60.0, -45.0, -35.0, -25.0, -17.0, -10.0, -5.0)
SLOPES = (2.5, 8.0, 14.0, 21.0, 29.0, 38.0, 48.0, 59.0, 71.0)      # metres: where each row of hachures begins, but for the first, which ends there

ROSE = 47.0                                     # units: how far the compass reaches
LEVELLED = (-60.0, -45.0, -25.0, -10.0)         # the level lines that carry their number
TITLE = (1088.0, 46.0, 226.0, 108.0)            # units: where the title piece stands, and its size
DIAL = (1277.0, 116.0, 23.0)                    # the middle of the clock of the tide, and how far it reaches
BETWEEN = 105.0                                 # units from one arrow of the stream to the next, at the least


def thick(fast: np.ndarray | float) -> np.ndarray | float:
    """How wide a line of the stream is where it goes at so many knots: twice as wide where it is four times as fast."""
    return 2.1 * np.sqrt(fast)


def lettered(island: int) -> str:
    return "ABCDEFGHIJKLMN"[island]


@cache
def eye() -> tuple[float, float]:
    """The middle of the great eddy in the south east, where the stream's number is at its end and the compass stands."""
    here = sea()
    x, y = here.grid.places
    there = np.where((x > 1100) & (y > 560) & (here.height < -20), np.abs(here.steps[0]), 0)
    there[(x > WIDTH - 84) | (y > HEIGHT - 84)] = 0
    row, column = np.unravel_index(int(there.argmax()), there.shape)
    return float(x[row, column]), float(y[row, column])


@cache
def slack() -> tuple[float, float]:
    """A dead point in open water: where the number is level and is a pass, not a peak, so that four streams meet and none goes through."""
    here = sea()
    x, y = here.grid.places
    slope = here.grid.slope(here.steps[0])
    bend = np.stack([here.grid.slope(slope[..., 0]), here.grid.slope(slope[..., 1])], axis=-2)
    is_pass = np.linalg.det(bend) < 0
    there = np.hypot(*np.moveaxis(slope, -1, 0)) + 9 * (~is_pass | (here.height > -20)) + 1e-3 * np.hypot(x - 660, y - 190)
    row, column = np.unravel_index(int(there.argmin()), there.shape)
    return float(x[row, column]), float(y[row, column])


@cache
def straits() -> list[Gap]:
    return [gap(sea(), *each) for each in STRAITS]


@cache
def diamonds() -> list[tuple[float, float]]:
    """The three places the tide is told for: in the narrows, in the open stream and at the dead point."""
    return [tuple(straits()[0].ends.mean(0)), (415.0, 452.0), slack()]


# What stands still.


def hachures(sea: Sea) -> list[np.ndarray]:
    """Strokes down the slope of the land, row under row, each from one level to a little over the next, thicker on the side away from the light.

    The light comes from the north west, as it does on a map by custom.
    """
    slope, light = -sea.grid.slope(sea.height), np.array([0.62, 0.78])
    found = []
    for foot, top in zip(SLOPES, SLOPES[1:]):
        for line in contours(sea.grid, sea.height, top, least=30):
            starts = along(line, 2.7)
            place, trail, alive = starts, [starts], np.ones(len(starts), dtype=bool)
            for _ in range(14):
                way = sea.grid.at(slope, place)
                steep = np.maximum(np.hypot(*way.T), 1e-6)[:, None]
                alive &= sea.grid.at(sea.height, place) > foot + 0.24 * (top - foot)
                place = np.where(alive[:, None], place + 1.5 * way / steep, place)
                trail.append(place)
            trail = np.stack(trail, axis=1)
            facing = trail[:, -1] - trail[:, 0]
            long = np.hypot(*facing.T)
            shade = np.clip(0.5 + 0.5 * (facing @ light) / np.maximum(long, 1e-6), 0, 1)
            for each, dark in zip(trail[long > 2.5], shade[long > 2.5]):
                moved = np.concatenate([[True], np.hypot(*np.diff(each, axis=0).T) > 1e-6])
                each = each[moved]
                found.append(swelling(each, np.linspace(1, 0.35, len(each)) * (0.35 + 1.35 * dark ** 1.6)))
    return found


def soundings(sea: Sea) -> list[tuple[np.ndarray, int]]:
    """Places in the water far enough from one another, with how deep it is there."""
    chance, kept = np.random.default_rng(1), []
    tried = chance.uniform((FRAME + 14, FRAME + 12), (WIDTH - FRAME - 14, HEIGHT - FRAME - 12), (5000, 2))
    for place, deep in zip(tried, sea.depth(tried)):
        clear = [(*eye(), ROSE + 26), *((x, y, 34) for x, y in diamonds())]
        if deep > 3 and not in_title(place, 9) and all(np.hypot(place[0] - x, place[1] - y) > reach for x, y, reach in clear) and all((place[0] - at[0]) ** 2 + (place[1] - at[1]) ** 2 > 56 ** 2 for at, _ in kept):
            kept.append((place, round(float(deep))))
    return kept


def numbers_on(line: np.ndarray, taken: list[np.ndarray]) -> list[tuple[np.ndarray, float]]:
    """Places on a level line for its number, on its straighter parts and away from every other number, each with the way it lies."""
    line = along(line, 4.0)
    if len(line) < 60:
        return []
    way = ways(np.concatenate([line, line[:1]]))[:-1]
    bends = 1 - np.abs((way * np.roll(way, 6, 0)).sum(1))
    bends = bends + np.roll(bends, -6)
    found = []
    for place in np.argsort(bends):
        at = line[place]
        if not (60 < at[0] < WIDTH - 60 and 50 < at[1] < HEIGHT - 50) or bends[place] > 0.3 or in_title(at, 12):
            continue
        if any(np.hypot(*(at - other)) < 150 for other, _ in found) or any(np.hypot(*(at - other)) < 34 for other in taken):
            continue
        angle = float(np.arctan2(way[place, 1], way[place, 0]))
        found.append((at, (angle + pi / 2) % pi - pi / 2))
        taken.append(at)
        if len(found) == 5:
            break
    return found


def in_title(place: np.ndarray, round_it: float = 0.0) -> bool:
    """Whether a place is under the title piece, or so near it."""
    left, top, wide, high = TITLE
    return left - round_it < place[0] < left + wide + round_it and top - round_it < place[1] < top + high + round_it


def arrows(sea: Sea, streams: list[np.ndarray], taken: list[np.ndarray]) -> list[np.ndarray]:
    """Short stretches of the streams that are to bear an arrow, one to a line and no two near each other, each from its feathers to its point."""
    found, points = [], []
    for line in streams:
        bends = 1 - (ways(line)[8:] * ways(line)[:-8]).sum(1) if len(line) > 24 else np.empty(0)
        for start in np.argsort(bends):
            here, middle = line[start:start + 9], line[start + 4]
            if bends[start] > 0.12:
                break
            if not (58 < middle[0] < WIDTH - 58 and 52 < middle[1] < HEIGHT - 52) or in_title(middle, 18) or sea.depth(here).min() < 4:
                continue
            if np.hypot(*(middle - eye())) < ROSE + 26 or any(np.hypot(*(middle - at)) < 21 for at in taken) or any(np.hypot(*(middle - at)) < 46 for at in diamonds()) or any(np.hypot(*(middle - at)) < BETWEEN for at in points):
                continue
            found.append(here)
            points.append(middle)
            break
    return found


def arrow(pen: Graphics, line: np.ndarray, size: float = 1.0) -> None:
    """The point and the feathers of an arrow, laid on a stretch of a line."""
    (way, back), tip = (ways(line)[each] for each in (-1, 0)), line[-1]
    side, off = np.array([-way[1], way[0]]), np.array([-back[1], back[0]])
    stroked(pen, "#ece7d8", 1.6 * size)
    pen.polygon([tip + 2 * size * way, tip - 8 * size * way + 4.2 * size * side, tip - 6 * size * way, tip - 8 * size * way - 4.2 * size * side])
    filled(pen, INK)
    pen.polygon([tip + 2 * size * way, tip - 8 * size * way + 4.2 * size * side, tip - 6 * size * way, tip - 8 * size * way - 4.2 * size * side])
    stroked(pen, INK, 0.9 * size)
    for feather in (0.0, 2.6, 5.2):
        root = line[0] + feather * size * back
        for hand in (1, -1):
            pen.line(*root, *(root - 3.6 * size * back + hand * 3.6 * size * off))


def title(pen: Graphics) -> None:
    """The title piece: what the sheet is, what its numbers are in, a scale of miles and the face of the tide's clock."""
    left, top, wide, high = TITLE
    filled(pen, "#f1ecdf")
    pen.rect(left, top, wide, high)
    stroked(pen, INK, 0.7)
    pen.rect(left + 4, top + 4, wide - 8, high - 8)
    stroked(pen, INK, 1.5)
    pen.rect(left, top, wide, high)
    words(pen, "A SEA OF ONE NUMBER", left + 14, top + 25, 13.5, INK, 600, "left", ENGRAVED, letter_spacing=1.1)
    words(pen, "Soundings in metres", left + 14, top + 41, 11.5, INK, 400, "left", ENGRAVED, font_style="italic")
    words(pen, "Nautical miles", left + 14, top + 66, 10, INK, 400, "left", ENGRAVED, font_style="italic")
    foot, bar = top + 74, left + 16
    for part, (start, end) in enumerate(((0, 1), (1, 2), (2, 3), (3, 4), (4, 6))):
        stroked(pen, INK, 0.7, cap="butt")
        pen.fill(INK if part % 2 == 0 else "#f1ecdf")
        pen.rect(bar + start * MILE, foot, (end - start) * MILE, 4.5)
    for miles in (0, 2, 4, 6):
        words(pen, miles, bar + miles * MILE, foot + 16, 9.5, INK, 400, "center", ENGRAVED)
    x, y, reach = DIAL
    stroked(pen, INK, 1.0)
    pen.circle(x, y, reach)
    turns = np.arange(HOURS) * tau / HOURS - pi / 2
    pen.lines(np.column_stack([x + 0.84 * reach * np.cos(turns), y + 0.84 * reach * np.sin(turns), x + reach * np.cos(turns), y + reach * np.sin(turns)]))
    words(pen, "Tide", x, top + 25 + 18, 10, INK, 400, "center", ENGRAVED, font_style="italic")


def rose(pen: Graphics, x: float, y: float, reach: float) -> None:
    """A compass of thirty-two points, by four rules: a point is a kite, half of it dark, and each family is shorter and lies under the last."""
    with pen.state():
        pen.translate(x, y)
        stroked(pen, INK, 0.7)
        pen.circle(0, 0, reach)
        pen.circle(0, 0, reach * 0.9)
        pen.circle(0, 0, reach * 0.46)
        turns = np.arange(360) * tau / 360
        out = np.where(np.arange(360) % 10 == 0, 0.9, np.where(np.arange(360) % 5 == 0, 0.93, 0.96)) * reach
        stroked(pen, INK, 0.45)
        pen.lines(np.column_stack([out * np.cos(turns), out * np.sin(turns), reach * np.cos(turns), reach * np.sin(turns)]))
        for count, offset, long, wide in ((16, 0.5, 0.62, 0.05), (8, 0.5, 0.72, 0.085), (4, 0.5, 0.80, 0.12), (4, 0.0, 0.88, 0.15)):
            for point in range(count):
                with pen.state():
                    pen.rotate(tau * (point + offset) / count)
                    waist = wide * reach / sin(pi / 4)
                    tip, side = (long * reach, 0), waist * cos(pi / 4)
                    filled(pen, "#ece7d8")
                    pen.polygon([(0, 0), (side, -side * 0.72), tip, (side, side * 0.72)])
                    filled(pen, INK)
                    pen.polygon([(0, 0), (side, side * 0.72), tip])
                    stroked(pen, INK, 0.6)
                    pen.polygon([(0, 0), (side, -side * 0.72), tip, (side, side * 0.72)])
        filled(pen, "#ece7d8")
        pen.rect(-9, -reach - 17, 18, 15)
        words(pen, "N", 0, -reach - 4, 16, INK, 600, "center", ENGRAVED)


def border(pen: Graphics) -> None:
    """The neat line, its parts dark and light in turn, and the minutes of a latitude and a longitude of nowhere. A minute is a mile."""
    inner = Path.rect(FRAME, FRAME, WIDTH - 2 * FRAME, HEIGHT - 2 * FRAME)
    filled(pen, "#f1ecdf", "evenodd")
    pen.path(Path.polygons([[(0, 0), (WIDTH, 0), (WIDTH, HEIGHT), (0, HEIGHT)],
                            [(FRAME, FRAME), (WIDTH - FRAME, FRAME), (WIDTH - FRAME, HEIGHT - FRAME), (FRAME, HEIGHT - FRAME)]]))
    band, step = 5.0, 50.0                      # each dark part of the border, and each light one, is two miles and a half
    filled(pen, INK)
    for index in range(0, int((WIDTH - 2 * FRAME) / step), 2):
        for y in (FRAME - band, HEIGHT - FRAME):
            pen.rect(FRAME + index * step, y, step, band)
    for index in range(0, int((HEIGHT - 2 * FRAME) / step), 2):
        for x in (FRAME - band, WIDTH - FRAME):
            pen.rect(x, FRAME + index * step, band, step)
    for minutes in range(10, 65, 10):
        x = FRAME + minutes * MILE
        for y in (FRAME - band - 5, HEIGHT - FRAME + band + 11):
            words(pen, f"{minutes}′" if minutes < 60 else "8°", x, y, 9.5, INK, 400, "center", ENGRAVED)
    for minutes in range(10, 40, 10):
        for x in (FRAME - band - 5, WIDTH - FRAME + band + 12):
            with pen.state():
                pen.translate(x, HEIGHT - FRAME - minutes * MILE)
                pen.rotate(-pi / 2)
                words(pen, f"{minutes}′", 0, 0, 9.5, INK, 400, "center", ENGRAVED)
    stroked(pen, INK, 0.8, cap="butt")
    pen.path(inner)
    pen.rect(FRAME - band, FRAME - band, WIDTH - 2 * FRAME + 2 * band, HEIGHT - 2 * FRAME + 2 * band)
    stroked(pen, INK, 1.6)
    pen.rect(3, 3, WIDTH - 6, HEIGHT - 6)


@cache
def engraved() -> Graphics:
    """All of the chart that does not move: the tints, the level lines, the streams, the land and its lettering."""
    here = sea()
    pen = Graphics(WIDTH, HEIGHT)
    levels = {level: contours(here.grid, here.height, level, least=260) for level in FATHOMS}
    streams = streamlines(here.grid, here.ways[0], APART, slowest=0.02, shortest=60)
    bearing = arrows(here, streams, [at for at, _ in soundings(here)])
    x_rose, y_rose = eye()
    marks = soundings(here)
    taken = [*(at for at, _ in marks), *(each[4] for each in bearing)]
    with pen.layer(clip=Path.rect(FRAME, FRAME, WIDTH - 2 * FRAME, HEIGHT - 2 * FRAME)):
        for level, tint in TINTS:
            filled(pen, tint, "evenodd")
            if level is None:
                pen.rect(0, 0, WIDTH, HEIGHT)
            else:
                lines(pen, contours(here.grid, here.height, level, least=160), closed=True)

        # The level lines, each with its number set into it.
        said = [(at, angle, f"{-level:.0f}") for level in FATHOMS if level in LEVELLED for line in levels[level] for at, angle in numbers_on(line, taken)]
        with pen.layer():
            for level, found in levels.items():
                stroked(pen, FATHOM, 1.15 if level == -25 else 0.6)
                lines(pen, found, closed=True)
            with pen.layer(blend_mode="destination-out"):
                filled(pen, "black")
                pen.circle(x_rose, y_rose, ROSE + 8)
                for at, angle, name in said:
                    with pen.state():
                        pen.translate(*at)
                        pen.rotate(angle)
                        filled(pen, "black")
                        pen.rect(-3.2 * len(name) - 2, -4, 6.4 * len(name) + 4, 8)

        # The streams, wider where they are faster, broken round every number that stands among them.
        with pen.layer():
            outlines = []
            for line in streams:
                fast = np.hypot(*here.grid.at(here.ways[0], line).T) / MILE
                gone = np.arange(len(line)) * 2.5
                is_closed = np.hypot(*(line[0] - line[-1])) < 4
                ends = 1 if is_closed else np.minimum(1, np.minimum(gone, gone[-1] - gone) / 46 + 0.1)
                outlines.append(swelling(line, thick(fast) * ends))
            filled(pen, INK)
            pen.path(Path.polygons(outlines))
            with pen.layer(blend_mode="destination-out"):
                filled(pen, "black")
                for (x, y), deep in marks:
                    wide = 3.1 * len(str(deep)) + 2.4
                    pen.rect(x - wide, y - 6, 2 * wide, 11.5, 3)
                for at, angle, name in said:
                    with pen.state():
                        pen.translate(*at)
                        pen.rotate(angle)
                        pen.rect(-3.0 * len(name) - 2, -4.5, 6.0 * len(name) + 4, 9)
                pen.circle(x_rose, y_rose, ROSE + 8)
        for each in bearing:
            arrow(pen, each, 0.9)
        for at, angle, name in said:
            with pen.state():
                pen.translate(*at)
                pen.rotate(angle)
                words(pen, name, 0, 3.1, 9, FATHOM, 600, "center", ENGRAVED)
        for (x, y), deep in marks:
            words(pen, deep, x, y + 4, 12, WATER, 400, "center", ENGRAVED, font_style="italic")

        # The land, over the ends of everything that comes up to it.
        filled(pen, LAND, "evenodd")
        coasts = contours(here.grid, here.height, 0, least=150)
        lines(pen, coasts, closed=True)
        filled(pen, LAND_INK)
        pen.path(Path.polygons(hachures(here)))
        stroked(pen, SHORE, 1.7)
        lines(pen, coasts, closed=True)
        for island, outline in enumerate(here.islands):
            if abs(area(outline)) > 1800:
                x, y = crown(here, outline)
                filled(pen, LAND)
                pen.circle(x, y, 11.5)
                stroked(pen, LAND_INK, 0.7)
                pen.circle(x, y, 11.5)
                words(pen, lettered(island), x, y + 5.2, 16, SHORE, 600, "center", ENGRAVED)
        rose(pen, x_rose, y_rose, ROSE)
        words(pen, "slack", slack()[0] + 12, slack()[1] - 9, 11.5, WATER, 400, "left", ENGRAVED, font_style="italic")
    border(pen)
    return pen


def crown(sea: Sea, outline: np.ndarray) -> tuple[float, float]:
    """A place well inside an island and inside the chart: the one that is farthest from its coast."""
    x, y = sea.grid.places
    low, high = outline.min(0), outline.max(0)
    inside = (sea.height > 0) & (x > max(low[0], FRAME)) & (x < min(high[0], WIDTH - FRAME)) & (y > max(low[1], FRAME)) & (y < min(high[1], HEIGHT - FRAME))
    places = np.column_stack([x[inside], y[inside]])
    edge = np.concatenate([along(outline, 6), [(FRAME, step) for step in range(0, HEIGHT, 12)], [(step, FRAME) for step in range(0, WIDTH, 12)],
                           [(WIDTH - FRAME, step) for step in range(0, HEIGHT, 12)], [(step, HEIGHT - FRAME) for step in range(0, WIDTH, 12)]])
    away = np.hypot(places[:, None, 0] - edge[None, :, 0], places[:, None, 1] - edge[None, :, 1]).min(1)
    return tuple(places[int(away.argmax())])


# What moves.


class Floats:
    """Things that drift on the chart: where each is and the way it came, so many places to an hour."""

    EACH = 6                                    # places kept to an hour

    def __init__(self, places: np.ndarray, before: float = KEEPS):
        self.sea = sea()
        self.hour = 0.0
        self.trail = followed(self.sea.velocity, places, -before, 0.0, round(before * self.EACH))
        self.begun = np.zeros(len(places), dtype=int)       # the first of the kept places that is each one's own
        self.count = 0

    def step(self, hours: float) -> None:
        """Goes on by some hours in whole steps, and by what is left over from the last whole one."""
        self.hour += hours
        while self.count < floor(self.hour * self.EACH):
            start = self.count / self.EACH
            self.count += 1
            self.trail = np.concatenate([self.trail[1:], followed(self.sea.velocity, self.trail[-1], start, start + 1 / self.EACH, 1)[1:]])
            self.begun = np.maximum(self.begun - 1, 0)
            self.renew()

    def renew(self) -> None:
        """What has gone off the chart with all its way behind it, or has run aground, is let go again somewhere else."""
        x, y = self.trail[self.begun, np.arange(len(self.begun))].T
        now = self.trail[-1]
        off = lambda x, y: (x < 0) | (x > WIDTH) | (y < 0) | (y > HEIGHT)
        gone = off(x, y) & off(*now.T) & off(*self.trail[len(self.trail) // 2].T)
        for index in np.flatnonzero(gone | (self.sea.depth(now) < 0)):
            self.drop(index, afloat(1, seed=self.count * 100 + int(index))[0])

    def drop(self, index: int, place: np.ndarray) -> None:
        self.trail[:, index] = place
        self.begun[index] = len(self.trail) - 1

    def add(self, place: np.ndarray) -> None:
        self.trail = np.concatenate([self.trail, np.broadcast_to(place, (len(self.trail), 1, 2))], axis=1)
        self.begun = np.append(self.begun, len(self.trail) - 1)

    def now(self) -> np.ndarray:
        """Where each is at this moment, which is a part of a step past the last place kept."""
        return followed(self.sea.velocity, self.trail[-1], self.count / self.EACH, self.hour, 1)[-1]

    def outlines(self, now: np.ndarray) -> list[np.ndarray]:
        """The way each came, from nothing at its oldest to its thickest where the float is now."""
        found = []
        for index, begun in enumerate(self.begun):
            line = np.vstack([self.trail[begun:, index], now[index]])
            moved = np.concatenate([[True], np.hypot(*np.diff(line, axis=0).T) > 1e-3])
            line = line[moved]
            if len(line) > 3:
                young = np.linspace(max(0, 1 - len(line) / len(self.trail)), 1, len(line))
                found.append(swelling(line, 0.25 + 2.3 * young ** 1.5))
        return found


def afloat(count: int, seed: int = 5) -> np.ndarray:
    """Places in water of 15 metres or more, that chance picks, no two of them near."""
    chance, kept = np.random.default_rng(seed), []
    tried = chance.uniform((40, 40), (WIDTH - 40, HEIGHT - 40), (900, 2))
    for place in tried[sea().depth(tried) > 15]:
        if all(np.hypot(*(place - other)) > 70 for other in kept):
            kept.append(place)
        if len(kept) == count:
            break
    return np.array(kept)


def chart(hour: Readable[float]) -> Element:
    """The chart, with its floats going on by the clock. A press lets one more go where the pointer is.

    The upper drawing is passed over by the pointer: a box hears a press once for each thing in it that lies under the pointer.
    """
    floats, shown = Floats(afloat(FLOATS)), signal(0)

    @use_frame
    def go(frame: Frame) -> None:
        floats.step(frame.delta * HOURS / TURN)
        shown.set(shown.peek() + 1)

    def moving(pen: Graphics) -> None:
        shown()
        here, now = sea(), hour()
        with pen.layer(clip=Path.rect(FRAME, FRAME, WIDTH - 2 * FRAME, HEIGHT - 2 * FRAME)):
            at = floats.now()
            filled(pen, RED)
            pen.path(Path.polygons(floats.outlines(at)))
            pen.instances(DOT, at, scale=3.7)
            for number, (x, y) in enumerate(diamonds(), start=1):
                way = here.velocity(np.array([[x, y]]), now)[0]
                way *= 27 / max(float(np.hypot(*way)), 0.1)
                stroked(pen, "#ece7d8", 4.5)
                pen.line(x, y, *(np.array([x, y]) + way))
                stroked(pen, INK, 1.8)
                pen.line(x, y, *(np.array([x, y]) + way))
                filled(pen, INK)
                pen.polygon([(x - 9, y), (x, y - 9), (x + 9, y), (x, y + 9)])
                words(pen, number, x, y + 3.8, 10.5, "#ece7d8", 700, "center")
            title(pen)
            x, y, reach = DIAL
            turned = tau * now / HOURS - pi / 2
            stroked(pen, RED, 2)
            pen.line(x, y, x + 0.76 * reach * cos(turned), y + 0.76 * reach * sin(turned))
            filled(pen, RED)
            pen.circle(x, y, 2.4)

    def drop(event: PointerEvent) -> None:
        place = np.array(field.to_local(event.x, event.y), dtype=float)
        if sea().depth(place[None])[0] > 0 and not in_title(place):
            floats.add(place)

    field = box(canvas(lambda pen: pen.draw(engraved()), position="absolute", inset=0), canvas(moving, position="absolute", inset=0, pointer_events="none"),
                position="relative", width=WIDTH, height=HEIGHT, flex_shrink=0, overflow="hidden", on_pointer_down=drop)
    return field


def key() -> Element:
    """A sample of each thing the chart is drawn with, and what it says."""
    def streams(pen: Graphics) -> None:
        for place, fast in enumerate((0.1, 1.0, 5.0)):
            x = 4 + 104 * place
            line = np.column_stack([np.linspace(x, x + 58, 24), np.full(24, 14.0)])
            filled(pen, INK)
            pen.polygon(swelling(line, np.full(24, thick(fast))))
            arrow(pen, line[8:17])
            words(pen, f"{fast:g} kn", x + 64, 18, 10, ASH)

    def depths(pen: Graphics) -> None:
        for level, (left, right) in {25: (0, 66), 10: (84, 124)}.items():
            stroked(pen, FATHOM, 1.15 if level == 25 else 0.6)
            pen.line(left, 14, left + 24, 14)
            pen.line(right - 16, 14, right, 14)
            words(pen, level, (left + 24 + right - 16) / 2, 17.5, 10, FATHOM, 600, "center", ENGRAVED)
        for at, deep in ((160, 46), (190, 68), (220, 34)):
            words(pen, deep, at, 18.5, 12.5, WATER, 400, "center", ENGRAVED, font_style="italic")

    def slopes(pen: Graphics) -> None:
        filled(pen, LAND)
        pen.rect(0, 0, 150, 26)
        filled(pen, LAND_INK)
        pen.path(Path.polygons([swelling(np.column_stack([np.full(6, x), np.linspace(5, 21, 6)]), np.linspace(1, 0.35, 6) * (0.4 + 1.5 * (x / 150) ** 1.6)) for x in np.arange(6, 148, 3.0)]))

    def tracks(pen: Graphics) -> None:
        turn = np.linspace(0, 4 * tau, 220)
        way = np.column_stack([4 + 5.4 * turn - 7.5 * np.sin(turn), 14 + 6 * np.cos(turn)])
        filled(pen, RED)
        pen.polygon(swelling(way, 0.25 + 2.3 * np.linspace(0, 1, 220) ** 1.5))
        pen.circle(*way[-1], 3.7)

    said = ((streams, "A black line", "goes the way the stream goes when the tide is taken out, thicker where it is faster. No two of them ever cross, and the steady stream alone would carry nothing over one."),
            (depths, "A blue line and a number in it", "is where it is so many metres deep. The numbers among the lines are soundings, taken from the same bed."),
            (slopes, "A stroke on the land", "runs down the slope, from one level to the next, and is thicker on the side away from the north west."),
            (tracks, "A red line", "is the way a float has come in the last four tides, a loop or a cusp for each. It crosses the black lines because the tide pushes it over them. Press on the water to let one go."))
    return kit.comparison(*(kit.figure(canvas(draw, height=28, width="100%"), label=name, caption=f"{of[0].upper()}{of[1:]}", gap=4) for draw, name, of in said))


# What is read off it.


def fastest(hour: float) -> float:
    """The fastest water in the narrows between the two largest islands of the south, in knots."""
    here, narrows = sea(), straits()[0]
    line = here.across(narrows)[0]
    return float(np.hypot(*here.velocity(line, hour).T).max()) / MILE


def clocked(hours: float) -> str:
    return f"{int(hours)} h {int(hours % 1 * 60):02d}"


def through_the_straits(hour: float) -> list[tuple]:
    here, rows = sea(), []
    for each in straits():
        one, other = each.islands
        first, second = (here.island_number(island, hour) * FLOW for island in each.islands)
        wide = float(np.hypot(*(each.ends[1] - each.ends[0]))) / MILE
        measured = [abs(here.through(each, hour, bow)) for bow in (0.0, 0.5, -0.4)]
        rows.append((f"{lettered(one)} to {lettered(other)}", f"{wide:.1f}", f"{first:.0f}", f"{second:.0f}", f"{abs(first - second):.0f}", *(f"{found:.0f}" for found in measured)))
    return rows


def round_of(place: tuple[float, float], hour: Readable[float]) -> Element:
    """The tip of the stream's arrow at a place through one tide, with a dot at every hour, and the arrow as it is now."""
    here = sea()
    hours = np.linspace(0, HOURS, 97)
    tips = np.array([here.velocity(np.array([place]), each)[0] for each in hours]) / MILE
    reach = float(np.abs(tips).max())

    def draw(pen: Graphics) -> None:
        middle = np.array([pen.width / 2, pen.height / 2])
        size = 0.42 * pen.height / max(reach, 0.15)
        stroked(pen, FAINT, 0.7)
        for ring in (np.arange(1, 7) * (0.1 if reach < 1 else 2)):
            if ring <= 1.2 * max(reach, 0.15):
                pen.circle(*middle, ring * size)
        pen.line(middle[0], 0, middle[0], pen.height)
        pen.line(0, middle[1], pen.width, middle[1])
        stroked(pen, INK, 1.1)
        pen.polygon(middle + tips * size)
        filled(pen, INK)
        pen.instances(DOT, middle + np.array([here.velocity(np.array([place]), each)[0] for each in range(12)]) / MILE * size, scale=1.9)
        way = here.velocity(np.array([place]), hour())[0] / MILE * size
        stroked(pen, RED, 2)
        pen.line(*middle, *(middle + way))
        filled(pen, RED)
        pen.circle(*(middle + way), 3.6)
    return pictured(draw, 118)


def readings(hour: Readable[float]) -> Element:
    """The one very large figure, the numbers of the islands beside what is measured between them, and the tide at three places."""
    quarter = computed(lambda: floor(4 * hour()) / 4)
    peak = max(fastest(each) for each in np.linspace(0, HOURS, 49))
    least = min(fastest(each) for each in np.linspace(0, HOURS, 49))
    steady = float(np.hypot(*sea().grid.at(sea().ways[0], sea().across(straits()[0])[0]).T).max()) / MILE
    names = (("1", "In the narrows"), ("2", "In the open stream"), ("3", "At the dead point"))
    said = ("Along the strait or nothing. Here a ring is two knots.", "It never turns back. Dots are hours, rings a tenth of a knot.", "No stream at all, so the tide alone: its round is about nothing.")
    return kit.columns(
        kit.numeral(computed(lambda: f"{fastest(quarter()):.1f}"), unit="kn",
                    caption=computed(lambda: f"is the fastest water between C and A, by diamond 1, {clocked(quarter() % HOURS)} into a tide. The steady stream alone goes at {steady:.1f} there. With the tide it goes from {least:.1f} to {peak:.1f}.")),
        kit.figure(kit.table(computed(lambda: through_the_straits(quarter())), heads=("strait", "miles", "one has", "other has", "difference", "measured", "bowed", "other way"),
                             grid_template_columns="1fr repeat(7, auto)"),
                   label="What an island's number is for",
                   caption="Every coast is one level line of the stream's number, or water would run through the land. The difference between two islands' numbers is then all that passes between them, "
                           "in thousands of cubic metres a second. It is measured by adding up speed and depth along a line across, and along two bowed ones: "
                           "whichever way it is crossed, as much goes through. What is left over is the grid."),
        kit.figure(kit.comparison(*(kit.figure(round_of(place, hour), index=number, label=name, caption=words_of)
                                    for place, (number, name), words_of in zip(diamonds(), names, said)), gap=12),
                   ),
        spans=(3, 5, 4))
