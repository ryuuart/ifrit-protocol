"""What stands on the chart and where: each kind of mark given its room in turn, those that matter most first, and what finds none left out and counted."""

from dataclasses import dataclass, field
from functools import cache
from math import atan2, cos, degrees, pi, radians, sin

import numpy as np

from . import survey
from .contour import along, area, contours, ways
from .field import HOURS, MILE, RANGE
from .lettering import Box, Figure, Name, Room, eased, level, made_up, named, readable, rightward
from .sea import sea
from .survey import FRAME, Light, Rock, Turning, within
from .tides import SLACK, bearing, knots, safe, stream

ARC = 30.0                                      # units: how far out the sectors of a light are drawn
ROSE = 50.0                                     # units: how far the compass reaches
TITLE = (424.0, 40.0, 372.0, 208.0)             # the open water that the title is set in
GAUGE = (1150.0, 176.0, 160.0, 118.0)           # and that of the tide's table
LEVELS = (-2.0, -5.0, -10.0, -20.0, -50.0, -100.0)      # metres: the depths that have a line
FIGURES = {-2.0: 1, -5.0: 1, -10.0: 3, -20.0: 4, -50.0: 5, -100.0: 2}     # those whose line is broken for its own figure, and how often at the most


@dataclass(frozen=True)
class Sounding:
    at: tuple[float, float]
    depth: float                                # below nothing where the ground dries
    bottom: str = ""
    is_aside: bool = False                      # whether it stands beside the place it is of

    @property
    def tenths(self) -> int:
        """The measure cut to a tenth: a depth down and a height that dries up, for the other way would promise water."""
        return round(10 * safe(abs(self.depth), "dries" if self.depth < 0 else "depth", 0.1))

    @property
    def whole(self) -> int:
        return self.tenths // 10

    @property
    def tenth(self) -> int | None:
        """The small lowered figure, which is left off past 21 metres."""
        return self.tenths % 10 if self.tenths < 210 else None


@dataclass(frozen=True)
class Buoy:
    """A mark on the edge of a shoal beside the way through. It says on which side of it to pass, by the quarter of the compass that it stands in."""

    at: tuple[float, float]
    quarter: str


@dataclass
class Plan:
    soundings: list[Sounding] = field(default_factory=list)
    drying: list[Sounding] = field(default_factory=list)
    names: list[Name] = field(default_factory=list)
    numbers: list[tuple[np.ndarray, float, str]] = field(default_factory=list)
    lights: list[tuple[Light, str, Box | None]] = field(default_factory=list)
    rocks: list[tuple[Rock, Box | None]] = field(default_factory=list)
    summits: list[tuple[float, float, int, Box | None]] = field(default_factory=list)
    shoals: list[Sounding] = field(default_factory=list)
    passages: list[Sounding] = field(default_factory=list)
    turnings: list[tuple[Turning, Figure, Figure]] = field(default_factory=list)
    currents: list[tuple[np.ndarray, Figure]] = field(default_factory=list)
    heads: list[tuple[float, float, float, float]] = field(default_factory=list)        # on lines of the stream: where, which way and how fast
    limits: list[Figure] = field(default_factory=list)
    reds: list[Figure] = field(default_factory=list)
    partings: list[np.ndarray] = field(default_factory=list)
    overfalls: list[np.ndarray] = field(default_factory=list)
    eddies: list[tuple[float, float, float]] = field(default_factory=list)
    buoys: list[Buoy] = field(default_factory=list)
    letters: list[tuple[int, tuple[float, float]]] = field(default_factory=list)
    courses: list[Name] = field(default_factory=list)       # what is written along the lines that a ship goes by
    parting: Box | None = None
    refused: int = 0


def crown(outline: np.ndarray, least: float = RANGE) -> tuple[float, float, float]:
    """The place in an island and in the chart that is farthest from its coast, and how far that is."""
    here = sea()
    x, y = here.grid.places
    low, high = outline.min(0), outline.max(0)
    inside = (here.height > least) & (x > low[0]) & (x < high[0]) & (y > low[1]) & (y < high[1]) & within(x, y)
    places = np.column_stack([x[inside], y[inside]])
    away = np.hypot(places[:, None, 0] - along(outline, 5)[None, :, 0], places[:, None, 1] - along(outline, 5)[None, :, 1]).min(1)
    away = np.minimum.reduce([away, places[:, 0] - FRAME, 1360 - FRAME - places[:, 0], places[:, 1] - FRAME, 860 - FRAME - places[:, 1]])
    best = int(away.argmax())
    return (*places[best].tolist(), float(away[best]))


@cache
def islands() -> list[tuple[int, np.ndarray, tuple[float, float, float]]]:
    """The islands that stand over high water, the largest first: the letter of each, its coast and the middle of it."""
    found, seen = [], set()
    for outline in sorted(survey.high_water(), key=lambda each: -abs(area(each))):
        island = survey.whose(outline)
        if island not in seen and area(outline) * area(sea().islands[0]) > 0 and within(*outline.T).any():
            seen.add(island)
            found.append((island, outline, crown(outline)))
    return sorted(found, key=lambda each: each[0])


@cache
def called() -> dict[int, str]:
    """The name of every island, by its letter."""
    return {island: made_up(middle[:2], "island") for island, _, middle in islands()}


def capes() -> list[tuple[np.ndarray, np.ndarray, bool]]:
    """Where a coast turns most about the land behind it, with the way out to sea there and whether it is a cliff."""
    found, high = [], [place for cliff in survey.cliffs() for place in cliff]
    for _, outline, _ in islands():
        line = along(outline, 3.0)
        if len(line) < 40:
            continue
        ahead, behind = np.roll(line, -8, 0) - line, np.roll(line, 8, 0) - line
        out = -(ahead + behind)
        inside = sea().grid.at(sea().height, line - 6 * out / np.maximum(np.hypot(*out.T), 1e-6)[:, None]) > RANGE
        sharp = np.where(inside & within(*line.T, 26), np.hypot(*out.T), 0)
        for _ in range(3):
            best = int(sharp.argmax())
            if sharp[best] < 13:
                break
            found.append((float(sharp[best]), line[best], out[best] / np.hypot(*out[best]), min(np.hypot(*(line[best] - each)) for each in high) < 6))
            sharp[np.hypot(*(line - line[best]).T) < 60] = 0
    return [each[1:] for each in sorted(found, key=lambda each: -each[0])]


def banks() -> list[tuple[float, float, float]]:
    """Shoals that stand apart from any land that is never covered, each with the least water on it."""
    here, found = sea(), []
    x, y = here.grid.places
    for outline in contours(here.grid, here.height, -12.0, least=300):
        low, high = outline.min(0), outline.max(0)
        inside = (x > low[0]) & (x < high[0]) & (y > low[1]) & (y < high[1])
        if not within(*outline.mean(0), 20) or here.height[inside].max() > RANGE or here.depth(outline.mean(0)[None])[0] > 12:
            continue
        found.append((*outline.mean(0).tolist(), float(-here.height[inside].max())))
    return found


def numbers_on(line: np.ndarray, room: Room, name: str, most: int) -> list[tuple[np.ndarray, float, str]]:
    """Places on a level line for its number, on its straighter parts, each with the way it lies."""
    line = along(line, 4.0)
    if len(line) < 40:
        return []
    way = ways(np.concatenate([line, line[:1]]))[:-1]
    bends = 1 - np.abs((way * np.roll(way, 5, 0)).sum(1))
    bends = bends + np.roll(bends, -5)
    found = []
    for place in np.argsort(bends):
        at, angle = line[place], atan2(way[place, 1], way[place, 0])
        angle = (angle + pi / 2) % pi - pi / 2
        box = (at[0], at[1], 5.2 * len(name) + 4, 9.0, angle)
        if bends[place] > 0.35 or len(found) == most:
            break
        if within(*at, 14) and all(np.hypot(*(at - other)) > 170 for other, _, _ in found) and room.is_free([box]):
            room.take([box])
            found.append((at, angle, name))
    return found


def told(line: np.ndarray, rate: float, far: tuple[float, ...], places: tuple[int, ...], room: Room, top: float = -0.3) -> Figure | None:
    """The room for a rate along a line, so far to one side of it or the other, at one of some places on it."""
    way = ways(line)
    side, said = np.column_stack([-way[:, 1], way[:, 0]]), f"{knots(rate)} kn"
    return room.first((Figure(said, tuple((line[index] + off * side[index]).tolist()), readable(atan2(way[index, 1], way[index, 0])))
                       for off in far for index in np.clip(places, 0, len(line) - 1)), top=top)


def pair(each: Turning, room: Room, top: float = -0.3) -> tuple[Turning, Figure, Figure] | None:
    """The room for the arrows of a flood and an ebb side by side, with a rate on the outer side of each: all of it, or none."""
    line, way = each.line, ways(each.line)
    side = np.column_stack([-way[:, 1], way[:, 0]])
    arrows = [(*place, 5.0, 5.0, 0.0) for hand in (-3.4, 3.4) for place in (line + hand * side)[::2]] + [(*place, 6.0, 6.0, 0.0) for place in (line - 6 * side)[:5:2]]
    if not room.is_free(arrows, high=-1):
        return None
    before, middle = room.taken.copy(), len(line) // 2
    room.take(arrows)
    # The feathers are at the tail of the flood, so its rate stands nearer the head.
    flood = told(line, each.flood, (-9.8, -12.0, -14.5), (middle + 2, middle + 4, middle, middle + 7), room, top)
    ebb = flood and told(line, each.ebb, (9.8, 12.0, 14.5), (middle, middle + 3, middle - 3, middle + 6, middle - 6), room, top)
    if flood is None or ebb is None:
        room.taken = before
        return None
    return each, flood, ebb


def currents(room: Room) -> list[tuple[np.ndarray, Figure]]:
    """Stretches of the streams that are to bear an arrow, where the water never turns back in the whole round of the tide: the fastest first, and no two near each other."""
    tried, hours = [], np.linspace(0, HOURS, 25)
    for line in survey.streams():
        if len(line) > 24:
            way = ways(line)
            least = np.min([(stream(line, hour) * way).sum(1) for hour in hours], axis=0)
            least = np.lib.stride_tricks.sliding_window_view(least, 15).min(1)
            straight = (way[14:] * way[:-14]).sum(1)
            score = np.where((straight > 0.93) & (least > SLACK), np.minimum(np.hypot(*sea().grid.at(sea().ways[0], line[7:-7]).T) / MILE, 1.5), 0)
            best = int(score.argmax())
            tried.append((float(score[best]), line[best:best + 15]))
    found = []
    for score, line in sorted(tried, key=lambda each: -each[0]):
        boxes, middle = [(*place, 8.0, 8.0, 0.0) for place in line[::2]], line[7]
        if score > 0 and all(np.hypot(*(middle - other[7])) > 150 for other, _ in found) and room.is_free(boxes, high=-6):
            before = room.taken.copy()
            room.take(boxes)
            rate = told(line, survey.greatest(line[7:8], ways(line)[7]), (-9.0, 9.0, -11.0, 11.0), (7, 4, 10), room)
            if rate is None:
                room.taken = before
            else:
                found.append((line, rate))
    return found


def heads(room: Room) -> list[tuple[float, float, float, float]]:
    """Places on the lines of the stream for a small head that says which way it goes, where nothing is taken, none within four miles of another."""
    tried = np.vstack([np.column_stack([line, ways(line)])[8:-8:4] for line in survey.streams()])
    tried = tried[sea().depth(tried[:, :2]) > 4]
    tried = np.random.default_rng(6).permutation(tried)
    tried = np.array([each for each in tried if room.is_free([(each[0], each[1], 9.0, 9.0, 0.0)])])
    kept = tried[survey.far_enough(tried[:, :2], 4 * MILE)]
    room.take([(x, y, 9.0, 9.0, 0.0) for x, y in kept[:, :2]])
    fast = np.hypot(*sea().grid.at(sea().ways[0], kept[:, :2]).T) / MILE
    return [(x, y, atan2(down, across), speed) for (x, y, across, down), speed in zip(kept.tolist(), fast.tolist())]


def limits(room: Room) -> tuple[list[Figure], list[Figure]]:
    """The bearing of a light at each end of its sectors, from seaward, along the line where one gives way to the next, wherever there is water and room, and the letter of every red one."""
    found, reds = [], []
    for each in survey.lights():
        runs = survey.sectors(each)
        for colour, start, end in runs if len(runs) > 1 else ():
            turn, middle = radians(start), radians((start + end) / 2)
            out = lambda turn, far: tuple((np.array(each.at) + (ARC + far) * np.array([sin(turn), -cos(turn)])).tolist())
            reds += filter(None, [room.first((Figure("R", out(middle, far), 0.0, 6.5) for far in (6.5, -7.0)), top=-0.3)] if colour == "R" else [])
            found += filter(None, [room.first((Figure(f"{(start + 180) % 360:03d}°", out(turn, far), readable(turn - pi / 2), 6.5) for far in (11.5, 14.0, 17.0)), top=-0.3)])
    return found, reds


def open_lines(outlines: list[np.ndarray], middle: tuple[float, float], reach: float) -> list[np.ndarray]:
    """The parts of closed lines that lie within a round, each whole and by itself."""
    found = []
    for line in outlines:
        inside = np.hypot(*(line - middle).T) < reach
        if not inside.any():
            continue
        if not inside.all():
            line, inside = np.roll(line, -int(np.argmin(inside)), 0), np.roll(inside, -int(np.argmin(inside)))
        at = np.flatnonzero(inside)
        found += [line[run] for run in np.split(at, np.flatnonzero(np.diff(at) > 1) + 1) if len(run) > 6]
    return found


def buoys(room: Room) -> list[Buoy]:
    """Where the way through goes within two miles of less than ten metres of water: a mark at the edge of that, on the side of the way."""
    line, _, _ = survey.way_through()
    path, here, found = along(line, 3, closed=False), sea(), []
    for outline in contours(here.grid, here.height, -10.0, least=60):
        away = np.hypot(outline[:, None, 0] - path[None, :, 0], outline[:, None, 1] - path[None, :, 1])
        edge, near = np.unravel_index(int(away.argmin()), away.shape)
        if not 4 < away[edge, near] < 2.2 * MILE:
            continue
        for edge in np.argsort(away[:, near]):
            way = (path[near] - outline[edge]) / away[edge, near]
            at = outline[edge] + 5 * way
            box = (at[0], at[1] - 8, 9.0, 23.0, 0.0)
            if room.is_free([box]):
                found.append(Buoy(tuple(at.tolist()), "NESW"[round(float(bearing(way)) / 90) % 4]))
                room.take([box])
                break
    return found


def first_free(names, room: Room) -> list[Name]:
    """The first of some ways to set a name in the water that has the room for it."""
    for name in names:
        if name is not None and room.is_free(name.boxes, high=0.0):
            room.take(name.boxes)
            return [name]
    room.refused += 1
    return []


def strait_names(room: Room) -> list[Name]:
    """The name of a strait, along the level line that is halfway between the numbers of its two shores."""
    here, found = sea(), []
    for each in survey.straits():
        one, other = each.islands
        middle = each.ends.mean(0)
        half = (here.numbers[0][one] + here.numbers[0][other]) / 2
        lines = contours(here.grid, here.steps[0], half, least=0, rounded=1)
        line = min(lines, key=lambda line: np.hypot(*(line - middle).T).min())
        line = along(np.roll(line, len(line) // 2 - int(np.hypot(*(line - middle).T).argmin()), axis=0), 3, closed=False)
        at = int(np.hypot(*(line - middle).T).argmin())
        fast = float(np.hypot(*stream(line[at - 6:at + 7], 0.0).T).max())
        said = f"{made_up(tuple(middle))} {'Race' if fast > 3 else 'Sound' if fast > 1 else 'Passage'}"
        found += first_free((named(said, rightward(eased(line[max(0, at + move - 22):at + move + 22], 90)), size, True, 0.4, shift=shift)
                             for size in (12.0, 10.5) for move in (0, 6, -6, 12, -12, 18, -18, 24, -24) for shift in (-4, 5, -14, 12)), room)
    return found


def water_names(room: Room) -> list[Name]:
    """The names of the broad streams, over a deep, by a bank and beside an anchorage."""
    here, found = sea(), []

    # The broad streams have the largest letters, far apart, along a line of the stream that turns little.
    for low, high, said in ((300, 700, "Stream"), (900, 1320, "Drift")):
        runs = []
        for line in survey.streams():
            line = along(line, 6, closed=False)
            for start in range(0, len(line) - 50, 5):
                run = line[start:start + 50]
                if low < run[25, 0] < high and here.depth(run).min() > 18:
                    runs.append((float((ways(run)[0] * ways(run)[-1]).sum()) + 0.6 * float(np.abs(ways(run)[:, 0]).mean()), run))
        runs.sort(key=lambda each: -each[0])
        word = made_up((low, high)).upper()
        found += first_free((named(f"{word}  {said.upper()}", rightward(eased(run, 30)), 19, True, 7.5) for _, run in runs[:60]), room)

    # A deep: where the ground has an end, and it is far down.
    x, y = here.grid.places
    ends = survey.peaks_of(-here.height, 8) & (here.height < -84) & within(x, y, 50)
    places = np.column_stack([x[ends], y[ends]])[np.argsort(here.height[ends])]
    for index in survey.far_enough(places, 190, 4):
        found += first_free((level(f"{made_up(tuple(places[index]))} Deep", places[index] + (across, down), 13, is_water=True, spacing=1.6) for down in (0, 14, -14, 28, -28, 42, -42) for across in (0, 20, -20, 40, -40)), room)
    for a, b, least in banks():
        found += first_free((level(f"{made_up((a, b))} Bank", (a + across, b + down), 10.5, is_water=True, spacing=0.4) for down in (0, 15, -15, 24, -24, 34, -34) for across in (0, 24, -24, 44, -44)), room)
    for each in survey.anchorages():
        found += first_free((level(f"{made_up(each.at)} Road", (each.at[0] + across, each.at[1] + down), 10.0, is_water=True, spacing=0.3) for down in (13, -13, 0, 22, -22) for across in (0, 18, -18, 36, -36, 54, -54)), room)
    return found


def island_names(room: Room) -> tuple[list[Name], list[tuple[str, tuple[float, float, float]]]]:
    """The names of the islands, each over its land as large as that is and along its length, and those that found no room there."""
    found, left = [], []
    for island, outline, (x, y, reach) in islands():
        said, large = called()[island].upper(), float(np.clip(np.sqrt(abs(area(outline))) / 8.5, 8, 21))
        long = outline[within(*outline.T)] - outline[within(*outline.T)].mean(0)
        turned = atan2(*np.linalg.eigh(long.T @ long)[1][::-1, 1])
        turned = (turned + pi / 2) % pi - pi / 2
        turned = turned if abs(turned) < radians(58) else 0.0
        for size in (large, 0.85 * large, 0.7 * large, 9.0, 8.0):
            names = [level(said, (x + across, y + down), size, angle, spacing=0.14 * size, weight=600) for angle in (turned, 0.5 * turned, 0.0) for down in (0, -10, 10) for across in (0, -8, 8)]
            name = next((each for each in names if room.is_free(each.boxes, low=RANGE + 1)), None)
            if name is not None:
                room.take(name.boxes)
                found.append(name)
                break
        else:
            left.append((said, (x, y, reach)))
    return found, left


def shore_names(room: Room, left: list[tuple[str, tuple[float, float, float]]]) -> list[Name]:
    """The names that stand in the water beside what they are of: a small island's, and a cape's out to sea from it."""
    found = []
    for said, (x, y, reach) in left:
        box = room.beside((x, y), 7.4 * len(said), 11, reach + 5, top=0.0, farthest=reach + 40)
        if box:
            found.append(level(said, box[:2], 9.5, spacing=1.0, weight=600))
    for at, out, is_cliff in capes()[:16]:
        said = f"{made_up(tuple(at))} {'Hd.' if is_cliff else 'Pt.'}"
        wide = 4.9 * len(said)
        for reach in (6, 10, 15, 21, 28):
            place = at + out * reach + np.array([np.sign(out[0]) * wide / 2 * min(1, 1.6 * abs(out[0])), 0])
            name = level(said, place, 9.5, spacing=0.2)
            if room.is_free(name.boxes, high=RANGE - 0.4):
                room.take(name.boxes)
                found.append(name)
                break
        else:
            room.refused += 1
    return found


def soundings(room: Room) -> tuple[list[Sounding], list[Sounding]]:
    """How deep it is, at as many places as there is room for: the shoalest first, close together where it is shoal and farther apart where it is deep."""
    chance = np.random.default_rng(1)
    tried = chance.uniform((FRAME + 6, FRAME + 6), (1360 - FRAME - 6, 860 - FRAME - 6), (15000, 2))
    depth = sea().depth(tried)
    order = np.argsort(depth)
    kept, dries = [], []
    near: dict[tuple[int, int], list[tuple[float, float]]] = {}
    for place, deep in zip(tried[order], depth[order].tolist()):
        apart = 17 if deep < 0 else 19 if deep < 12 else 27 if deep < 30 else 40
        i, j = int(place[0] // 40), int(place[1] // 40)
        if deep < -RANGE + 0.3 or any((a - place[0]) ** 2 + (b - place[1]) ** 2 < apart * apart for down in (-1, 0, 1) for over in (-1, 0, 1) for a, b in near.get((i + down, j + over), ())):
            continue
        box = (*place, (10.0 if abs(deep) < 10 else 14.0) if deep < 21 else 13.0 if deep < 100 else 17.0, 10.0, 0.0)
        if room.is_free([box], *((-0.2, RANGE) if deep < 0 else (-500, -0.3))):
            room.take([box])
            near.setdefault((i, j), []).append(tuple(place))
            (dries if deep < 0 else kept).append(Sounding(tuple(place.tolist()), deep))
    letters = survey.bottom(np.array([each.at for each in kept]))
    for index, letter in enumerate(letters):
        under = (kept[index].at[0], kept[index].at[1] + 9.5, 5.0 * len(letter), 6.0, 0.0)
        if index % 4 == 0 and room.is_free([under], high=-0.3):
            room.take([under])
            kept[index] = Sounding(kept[index].at, kept[index].depth, letter)
    return kept, dries


def character(light: Light) -> str:
    """What a chart says of a light: its flashes, its colours, its round, how high it stands and how far it is seen."""
    count, period = light.flashes
    colours = "".join(each for each in "WR" if each in light.seen)
    return f"Fl{f'({count})' if count > 1 else ''} {colours} {period:.0f}s {int(light.height)}m {safe(light.miles, 'range'):.0f}M"


@cache
def plan() -> Plan:
    made, room = Plan(), Room()
    left, top, wide, high = TITLE
    room.take([(left + wide / 2, top + high / 2, wide, high, 0.0)])
    left, top, wide, high = GAUGE
    room.take([(left + wide / 2, top + high / 2, wide, high, 0.0)])
    x, y = survey.eye()
    room.taken[np.hypot(*(np.indices(room.taken.shape)[::-1] * 2.0 + 1 - np.array([x, y])[:, None, None])) < ROSE + 15] = True

    # What a ship must not miss: ground that dries in open water before all else.
    for each in survey.shoals():
        x, y = each.top
        room.take([(*place, 17.0, 17.0, 0.0) for place in each.places.tolist()] + ([(x, y - 10, 11.0, 22.0, 0.0)] if each.is_alone else []))
        box = room.beside(each.top, 17.0, 10.0, 12.0, top=-1.0)
        if box:
            room.take([(box[0], box[1] + 2, 19.0, 16.0, 0.0)])
        made.shoals.append(Sounding(box[:2] if box else each.top, -each.height, is_aside=box is not None))
    for rock in survey.rocks():
        room.take([(*rock.at, 15.0, 15.0, 0.0)] + ([(rock.at[0] + 12, rock.at[1] + 2, 12.0, 10.0, 0.0)] if rock.height > 0 else []))
    for x, y in survey.diamonds():
        room.take([(x, y, 25.0, 25.0, 0.0)])
    for each in survey.lights():
        arc = [(each.at[0] + ARC * sin(turn), each.at[1] - ARC * cos(turn)) for turn in np.radians(np.arange(0, 360, 3)) if each.seen[round(degrees(turn)) % 360]]
        flare = np.array(each.at) + 11 * np.array([cos(each.faces), sin(each.faces)])
        room.take([(*each.at, 13.0, 13.0, 0.0), (*flare, 13.0, 9.0, 0.0)] + [(*place, 3.0, 3.0, 0.0) for place in arc if sea().depth(np.array([place]))[0] > -RANGE])
    made.limits, made.reds = limits(room)
    for each in survey.anchorages():
        room.take([(*each.at, 13.0, 16.0, 0.0)])

    # The lines that a ship goes by, and those where the streams part.
    line, narrowest, least = survey.way_through()
    lead = survey.lead()
    start, end, true, is_least = survey.clearing()
    for one, other in [*zip(line, line[1:]), (lead.front, lead.sea_end), (start, end)]:
        long = float(np.hypot(*(other - one)))
        room.take([(*((one + other) / 2), long, 4.0, atan2(*(other - one)[::-1]))])
    middle = survey.parting()
    pass_height = float(sea().grid.at(sea().steps[0], np.array([middle]))[0])
    made.partings = open_lines(contours(sea().grid, sea().steps[0], pass_height, least=0), middle, 96)
    room.take([(*place, 4.0, 4.0, 0.0) for each in made.partings for place in along(each, 3, closed=False)])
    made.parting = room.beside(middle, 46.0, 9.0, 10.0, top=0.0)

    # Of a strait its arrows, for they are of the fastest water, and the least depth of the way through it, which stands where it is found, or else in the nearest room.
    # Where the water has no room for a figure it stands on the land beside it.
    for each in survey.passages():
        own = (*each.at, 11.0, 10.0, 0.0)
        is_own = room.is_free([own])
        room.take([own] if is_own else [])
        fits = next(filter(None, (pair(Turning(line, each.flood, each.ebb), room, top) for top in (-0.3, np.inf) for line in each.lines)), None)
        made.turnings += [fits] if fits else []
        box = own if is_own else next(filter(None, (room.beside(each.at, 17.0, 10.0, 4.0, low, top, 40.0) for low, top in ((-np.inf, -0.5), (0.5, np.inf)))), None)
        if box:
            made.passages.append(Sounding(box[:2], each.depth, is_aside=not is_own))
        room.refused += (box is None) + (fits is None)
    for each in survey.turnings():
        middle = each.line[len(each.line) // 2]
        if all(np.hypot(*(middle - other.line[len(other.line) // 2])) > 74 for other, _, _ in made.turnings):
            fits = pair(each, room)
            made.turnings += [fits] if fits else []
    for each in survey.eddies():
        if room.is_free([(each[0], each[1], 14.0, 14.0, 0.0)]):
            room.take([(each[0], each[1], 14.0, 14.0, 0.0)])
            made.eddies.append(each)
    made.names, left = island_names(room)
    made.names += strait_names(room)
    for patch in survey.overfalls():
        crests = [each for each in patch if room.is_free([(each[0], each[1], 8.0, 6.0, 0.0)])]
        if crests:
            room.take([(x, y, 8.0, 6.0, 0.0) for x, y, _, _ in crests])
            made.overfalls.append(np.array(crests))
    made.buoys = buoys(room)
    said = [(one, other, f"{float(bearing(other - one)):03.0f}°—{float(bearing(one - other)):03.0f}°", False) for one, other in zip(line, line[1:]) if np.hypot(*(other - one)) > 120]
    said += [(lead.anchorage, lead.sea_end, f"Beacons in line {float(bearing(lead.front - lead.sea_end)):03.0f}°", True),
             (start, end, f"not less than {safe(true, 'no less'):03.0f}°" if is_least else f"not more than {safe(true, 'no more'):03.0f}°", True)]
    leg = next((one, other) for one, other in zip(line, line[1:]) if np.hypot(*(np.array(narrowest) - one)) + np.hypot(*(np.array(narrowest) - other)) < np.hypot(*(other - one)) + 0.1)
    way = (leg[1] - leg[0]) / np.hypot(*(leg[1] - leg[0]))
    said.insert(0, (np.array(narrowest) - 40 * way, np.array(narrowest) + 40 * way, f"least {safe(least, 'depth'):.0f} m", False))
    for one, other, name, slopes in said:
        way = (other - one) / np.hypot(*(other - one))
        turned = (atan2(way[1], way[0]) + pi / 2) % pi - pi / 2
        up = np.array([sin(turned), -cos(turned)])
        for share, off in ((share, off) for off in ((-9.0, 9.0, -12.0, 12.0) if name.startswith("least") else (9.0, -9.0, 12.0, -12.0)) for share in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8)):
            course = level(name, one + share * (other - one) + off * up, 8.5, turned, spacing=0.3, is_water=slopes)
            if room.is_free(course.boxes, high=0):
                room.take(course.boxes)
                made.courses.append(course)
                break

    # The names that may stand here or there, and then the figures.
    made.names += [*water_names(room), *shore_names(room, left)]
    for each in survey.lights():
        said = character(each)
        made.lights.append((each, said, room.beside(each.at, 4.0 * len(said), 9.0, ARC + 3, top=0.0, farthest=74)))
    made.currents = currents(room)
    made.heads = heads(room)
    for each, many in FIGURES.items():
        for outline in contours(sea().grid, sea().height, each, least=700):
            made.numbers += numbers_on(outline, room, f"{-each:.0f}", many)
    for rock in survey.rocks():
        made.rocks.append((rock, None))
    for x, y, high in survey.summits():
        if room.is_free([(x, y, 4.0, 4.0, 0.0)]):
            room.take([(x, y, 4.0, 4.0, 0.0)])
            made.summits.append((x, y, high, room.beside((x, y), 5.0 * len(str(high)) + 1, 8.0, 3.0, low=RANGE)))
    for island, _, (x, y, reach) in islands():
        if reach > 14:
            box = room.beside((x, y), 11.0, 11.0, 6.0, low=RANGE, farthest=40)
            if box:
                made.letters.append((island, box[:2]))
    made.soundings, made.drying = soundings(room)
    made.refused = room.refused
    return made
