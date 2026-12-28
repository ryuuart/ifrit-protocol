"""Everything that is marked on the chart and what each mark is found by. Nothing here is drawn, and no place is given by hand."""

from dataclasses import dataclass
from functools import cache
from heapq import heappop, heappush
from math import atan2, cos, degrees, sin, sqrt, tau

import numpy as np

from .contour import along, area, contours
from .field import HEIGHT, HOURS, ISLANDS, MILE, RANGE, RELIEF, WIDTH, Grid, number, patches
from .sea import Gap, gap, sea, uncut_bed
from .streams import streamlines
from .tides import bearing, stream

FRAME = 30.0                                    # units: the border of the chart
STRAITS = ((2, 0), (4, 3), (6, 7), (1, 7))      # pairs of islands, the largest being 0
STANDS = 0.8                                    # metres that a rock stands over the bed round it, at the least
SHOAL = 6.0                                     # metres under the datum: a rock with more water than this on it is left to the soundings
SEEN = 10.0                                     # miles: how far off two beacons can be told apart by day
BOTTOMS = ((0.25, "M"), (0.6, "fS"), (1.2, "S"), (2.2, "G"), (np.inf, "R"))    # knots, and what the fastest water of a tide leaves lying where it is no faster


def within(x, y, margin: float = 0.0):
    """Whether a place is inside the border, and so far in."""
    return (x > FRAME + margin) & (x < WIDTH - FRAME - margin) & (y > FRAME + margin) & (y < HEIGHT - FRAME - margin)


def lettered(island: int) -> str:
    return "ABCDEFGHIJKLMN"[island]


@cache
def low_water() -> list[np.ndarray]:
    """The lines of the datum: where the ground is as high as the sea is at its lowest."""
    return contours(sea().grid, sea().height, 0, least=100)


@cache
def high_water() -> list[np.ndarray]:
    """The coast as it is drawn: where the ground is as high as the sea is at its highest."""
    return contours(sea().grid, sea().height, RANGE, least=60)


def whose(outline: np.ndarray) -> int:
    """Which of the islands of the sea a line of the coast is on: the one that comes nearest to it."""
    return int(np.argmin([np.hypot(*(island - outline[0]).T).min() for island in sea().islands]))


@cache
def straits() -> list[Gap]:
    return [gap(sea(), *each) for each in STRAITS]


@cache
def streams(apart: float = 17.0) -> list[np.ndarray]:
    """Lines of the steady stream, evenly apart, but for one that only goes round a pool."""
    found = streamlines(sea().grid, sea().ways[0], apart, slowest=0.02, shortest=60)
    return [line for line in found if np.ptp(line, axis=0).max() > 40]


@cache
def fastest() -> np.ndarray:
    """The fastest that the water goes at every crossing in the whole of a tide, in knots."""
    here = sea()
    found = np.zeros_like(here.height)
    for hour in range(13):
        way = sum(share * each for share, each in zip(here.turned(hour), here.ways))
        found = np.maximum(found, np.hypot(way[..., 0], way[..., 1]) / MILE)
    return found


@cache
def from_land() -> np.ndarray:
    """How far every crossing of the water is from the line of the datum, in units, as far as 60 of them."""
    near = sea().height > 0
    away = np.where(near, 0.0, 60.0)
    corner = 1.4142 * sea().grid.cell
    for _ in range(15):
        away = np.minimum.reduce([away, *(np.roll(away, way, axis) + sea().grid.cell for axis in (0, 1) for way in (1, -1)),
                                  *(np.roll(away, (one, other), (0, 1)) + corner for one in (1, -1) for other in (1, -1))])
    return away


def peaks_of(values: np.ndarray, reach: int) -> np.ndarray:
    """The crossings that no other within so many of them stands over."""
    found = np.ones_like(values, dtype=bool)
    for down in range(-reach, reach + 1):
        for across in range(-reach, reach + 1):
            if down or across:
                found &= values >= np.roll(values, (down, across), (0, 1))
    return found


def far_enough(places: np.ndarray, apart: float, room: int = 10_000) -> list[int]:
    """Which of some places to keep, from the first on, so that no two are nearer than so much."""
    kept: list[int] = []
    for index, place in enumerate(places):
        if len(kept) < room and all(np.hypot(*(place - places[other])) >= apart for other in kept):
            kept.append(index)
    return kept


# What will sink a ship.


@dataclass(frozen=True)
class Rock:
    at: tuple[float, float]
    height: float                               # metres over the datum, below nothing where there is water on it always

    @property
    def kind(self) -> str:
        return "dry" if self.height > RANGE else "awash" if abs(self.height) < 0.3 else "covers" if self.height > 0 else "sunk" if self.height > -2 else "deep"


@cache
def rocks() -> list[Rock]:
    """What smoothing the bed has lost: where the number with eight octaves stands over the bed that is drawn with five, near enough to the surface to matter, and every islet too small to draw."""
    here = sea()
    x, y = here.grid.places
    finer = (number(x, y, octaves=8) - ISLANDS) * RELIEF
    is_rock = peaks_of(finer, 1) & (here.height < -1.0) & (finer - here.height > STANDS) & (finer > -SHOAL) & (from_land() > 8) & within(x, y, 12)
    rough = uncut_bed(here.grid)
    for patch in patches((rough > 0) & (here.height < 0) & within(x, y, 12)):
        top = np.unravel_index(int(np.where(patch, rough, -99).argmax()), patch.shape)
        is_rock[top], finer[top] = True, rough[top]
    places, high = np.column_stack([x[is_rock], y[is_rock]]), finer[is_rock]
    order = np.argsort(-high)
    kept = far_enough(places[order], 9)
    return [Rock(tuple(places[order][index].tolist()), float(high[order][index])) for index in kept]


@dataclass(frozen=True)
class Shoal:
    """Ground in open water that the tide covers and leaves: every place of it, the highest and how high that is, and whether ships go by on all sides."""

    places: np.ndarray
    top: tuple[float, float]
    height: float
    is_alone: bool


@cache
def shoals() -> list[Shoal]:
    """The parts of the bed over the datum with nothing in them that high water leaves dry. One is alone where a mile and a half off there are five metres on every side."""
    here = sea()
    x, y = here.grid.places
    turns = np.linspace(0, tau, 60)
    found = []
    for patch in patches(here.height > 0):
        places, high = np.column_stack([x[patch], y[patch]]), here.height[patch]
        top = places[int(high.argmax())]
        if high.max() <= RANGE and within(*top, 12):
            ring = top + 1.5 * MILE * np.column_stack([np.cos(turns), np.sin(turns)])
            found.append(Shoal(places, tuple(top.tolist()), float(high.max()), bool(here.depth(ring).min() > 5)))
    return found


@cache
def danger_lines() -> list[np.ndarray]:
    """A line round every rock and every shoal that dries, one line round those that stand near each other."""
    fine = Grid(cell=2.0)
    x, y = fine.places
    away = np.full(x.shape, 99.0)
    for rock in rocks():
        away = np.minimum(away, np.hypot(x - rock.at[0], y - rock.at[1]))
    for shoal in shoals():
        for place in shoal.places:
            away = np.minimum(away, np.hypot(x - place[0], y - place[1]))
    return contours(fine, -away, -7.0, least=20)


@cache
def tears() -> np.ndarray:
    """How hard the stream is driven up the bed at its hardest in a tide: its speed times how fast the bed rises under it."""
    here = sea()
    rises, found = here.grid.slope(here.height), np.zeros_like(here.height)
    for hour in range(13):
        way = sum(share * each for share, each in zip(here.turned(hour), here.ways)) / MILE
        found = np.maximum(found, (way * rises).sum(-1) * np.hypot(way[..., 0], way[..., 1]))
    x, y = here.grid.places
    return np.where((here.height < -2) & within(x, y, 8), found, 0)


@cache
def overfalls() -> list[np.ndarray]:
    """The patches of the worst hundredth and a half of the water, each as places in rows, with the way the stream goes there as ``(x, y, across, down)``."""
    here = sea()
    x, y = here.grid.places
    worst = tears() > np.percentile(tears()[(here.height < 0) & within(x, y)], 98.5)
    found = []
    for patch in patches(worst):
        if patch.sum() < 10:
            break
        places = np.column_stack([x[patch], y[patch]])[np.argsort(-tears()[patch])]
        places = places[far_enough(places, 8.0, 16)]
        found.append(np.column_stack([places, stream(places, 0.0)]))
    return found


# What the water does.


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
def dead_points() -> list[tuple[float, float]]:
    """Where the stream's number is level in open water and is a pass, so that four streams meet and none goes through. The stillest first."""
    here = sea()
    x, y = here.grid.places
    slope = here.grid.slope(here.steps[0])
    bend = np.stack([here.grid.slope(slope[..., 0]), here.grid.slope(slope[..., 1])], axis=-2)
    still = np.hypot(*np.moveaxis(slope, -1, 0)) + 9 * ((np.linalg.det(bend) >= 0) | (here.height > -20) | ~within(x, y, 24))
    is_least = peaks_of(-still, 3) & (still < 4e-3)
    places = np.column_stack([x[is_least], y[is_least]])[np.argsort(still[is_least])]
    return [tuple(places[index].tolist()) for index in far_enough(places, 90)]


@cache
def parting() -> tuple[float, float]:
    """The dead point nearest the middle of the north of the chart."""
    return min(dead_points(), key=lambda at: np.hypot(at[0] - 660, at[1] - 190))


@cache
def eddies() -> list[tuple[float, float, float]]:
    """Where the steady stream goes round on itself in the lee of a coast: an end of its number in water that is not far from land. The last is which way round, 1 for clockwise."""
    here = sea()
    x, y = here.grid.places
    found = []
    for way in (1.0, -1.0):
        ends = peaks_of(way * here.steps[0], 4) & (here.height < -8) & within(x, y, 26)
        found += [(a, b, way) for a, b in zip(x[ends].tolist(), y[ends].tolist())]
    return found


@dataclass(frozen=True)
class Turning:
    """A stretch of a stream that a tide turns about: its line, the way the flood goes, and the most that the flood and the ebb come to at springs."""

    line: np.ndarray
    flood: float
    ebb: float


def greatest(places: np.ndarray, way: np.ndarray) -> float:
    """The fastest that the water goes at any of some places in a round of the tide at springs, in the hours in which it goes that way and not back."""
    most = 0.0
    for hour in np.linspace(0, HOURS, 49):
        went = stream(places, hour)
        most = max(most, float(np.where(went @ way > 0, np.hypot(*went.T), 0).max()))
    return most


def carried_line(place: np.ndarray, half: int = 8) -> np.ndarray:
    """A line of the flood through a place, two units to a step."""
    line = [place]
    for way in (1, -1):
        at = place
        for _ in range(half):
            step = stream(at[None], 0.0)[0]
            at = at + way * 2.0 * step / max(float(np.hypot(*step)), 1e-6)
            line.insert(0, at) if way == -1 else line.append(at)
    return np.array(line)


@dataclass(frozen=True)
class Passage:
    """What a ship has to know of a strait: how fast it runs at the most and which way, on lines that might bear the arrow, and the least water on the deepest way through."""

    lines: list[np.ndarray]
    flood: float
    ebb: float                                  # nothing where the stream never turns back
    at: tuple[float, float]
    depth: float


@cache
def passages() -> list[Passage]:
    here, found = sea(), []
    x, y = here.grid.places
    crossings = np.stack([x, y], axis=-1)
    for each in straits():
        middle, over = each.ends.mean(0), each.ends[1] - each.ends[0]
        wide = float(np.hypot(*over))
        over = over / wide
        through = np.array([-over[1], over[0]])
        line = here.across(each)[0]
        flood = stream(line, 0.0)
        fast = line[int(np.where(here.depth(line) > 1.5, np.hypot(*flood.T), 0).argmax())]
        way = stream(fast[None], 0.0)[0]
        lines = [carried_line(start + move * through, 6) for move in (0, 16, -16, 20, -20, 24, -24, 28, -28, 32, -32, 38, -38, 44, -44, 50, -50, 56, -56, 62, -62) for aside in (0, 5, -5, 10, -10) for start in (fast + aside * over, middle + aside * over)]

        # How deep a ship may be: the most that a level can be with the water under it still in one piece from this side to that.
        far = (crossings - middle) @ through
        near = (np.abs(far) < 46) & (np.abs((crossings - middle) @ over) < 0.5 * wide + 26)
        low, high = 0.0, 60.0
        while high - low > 0.05:
            least = (low + high) / 2
            joined = any((far[part] > 38).any() and (far[part] < -38).any() for part in patches(near & (here.height < -least)))
            low, high = (least, high) if joined else (low, least)
        tight = near & (np.abs(-here.height - low) < 0.3)
        at = crossings[tight][np.hypot(*(crossings[tight] - middle).T).argmin()] if tight.any() else middle
        found.append(Passage(lines, greatest(line, way), greatest(line, -way), tuple(at.tolist()), low))
    return found


@cache
def turnings() -> list[Turning]:
    """Where the flood and the ebb go against each other and neither is less than a tenth of a knot, the fastest first: more places than there will be room for. The steady stream has not the strength to hold its way there."""
    here = sea()
    x, y = here.grid.places
    crossings = np.stack([x, y], axis=-1)
    flood, ebb = stream(crossings, 0.0), stream(crossings, HOURS / 2)
    fast = np.minimum(np.hypot(*np.moveaxis(flood, -1, 0)), np.hypot(*np.moveaxis(ebb, -1, 0)))
    against = (flood * ebb).sum(-1) / np.maximum(np.hypot(*np.moveaxis(flood, -1, 0)) * np.hypot(*np.moveaxis(ebb, -1, 0)), 1e-9)
    is_turned = (against < -0.75) & (fast > 0.1) & (here.height < -5) & within(x, y, 30)
    places = crossings[is_turned][np.argsort(-fast[is_turned])]
    found = []
    for index in far_enough(places, 12, 160):
        here, way = places[index][None], stream(places[index][None], 0.0)[0]
        found.append(Turning(carried_line(places[index]), greatest(here, way), greatest(here, -way)))
    return found


@cache
def diamonds() -> list[tuple[float, float]]:
    """The places a tide is told for: in the narrows, where the open stream is fastest, in an eddy and at a dead point."""
    here = sea()
    x, y = here.grid.places
    steady = np.where((here.height < -20) & (from_land() > 45) & within(x, y, 120), np.hypot(*np.moveaxis(here.ways[0], -1, 0)), 0)
    row, column = np.unravel_index(int(steady.argmax()), steady.shape)
    ring = min((each for each in eddies() if within(each[0], each[1], 60)), key=lambda each: np.hypot(each[0] - 330, each[1] - 640))
    return [tuple(straits()[0].ends.mean(0).tolist()), (float(x[row, column]), float(y[row, column])), (ring[0], ring[1]), parting()]


# Where a ship is, and how she goes.


@cache
def way_through() -> tuple[np.ndarray, tuple[float, float], float]:
    """The deepest way from the west of the chart to the east, as the corners of a line, and the place on it with the least depth, which is that.

    How deep it can be is found first: the most that a level can be with the water under it still in one piece from side to side.
    The way is then the shortest there is with nowhere less than that under it, and a corner is cut only where that still holds.
    """
    here, side = sea(), int(FRAME / 4) + 3
    depth = -here.height[side:-side, side:-side]
    low, high = 5.0, 80.0
    while high - low > 0.02:
        level = (low + high) / 2
        low, high = (level, high) if any(part[:, 0].any() and part[:, -1].any() for part in patches(depth >= level)) else (low, level)
    rows, columns = depth.shape
    is_open, cost = depth >= low, (1 + (0.9 * low / np.maximum(depth, 1)) ** 3).tolist()
    best, came = {}, {}
    ahead = [(0.0, row, 0, -1, -1) for row in range(rows) if is_open[row, 0]]
    while ahead:
        far, row, column, *before = heappop(ahead)
        if (row, column) in came:
            continue
        came[row, column] = before
        if column == columns - 1:
            break
        for down, across in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            near = row + down, column + across
            if 0 <= near[0] < rows and 0 <= near[1] < columns and is_open[near] and near not in came:
                length = far + sqrt(down * down + across * across) * cost[near[0]][near[1]]
                if length < best.get(near, np.inf):
                    best[near] = length
                    heappush(ahead, (length, *near, row, column))
    line = [(row, column)]
    while came[line[-1]][0] >= 0:
        line.append(tuple(came[line[-1]]))
    line = np.array(line[::-1])
    line = np.column_stack([here.grid.x[side] + 4 * line[:, 1], here.grid.y[side] + 4 * line[:, 0]])
    corners, start = [0], 0
    while start < len(line) - 1:
        for end in range(len(line) - 1, start, -1):
            straight = line[start] + np.linspace(0, 1, 80)[:, None] * (line[end] - line[start])
            if end == start + 1 or here.depth(straight).min() > low - 0.1 and np.hypot(*(line[end] - line[start])) < 420:
                break
        corners.append(end)
        start = end
    line = line[corners]
    closely = along(line, 2, closed=False)
    under = here.depth(closely)
    return line, tuple(closely[int(under.argmin())].tolist()), float(under.min())


@dataclass(frozen=True)
class Anchorage:
    at: tuple[float, float]
    depth: float
    shut: float                                 # the share of the horizon that land lies in, near by


@cache
def anchorages() -> list[Anchorage]:
    """Where the depth is from 6 to 20 metres and the stream never over 0.8 of a knot: of those, the places most shut in by land."""
    here = sea()
    x, y = here.grid.places
    shut, depth = np.zeros_like(x), -here.height
    for turn in np.arange(16) * tau / 16:
        meets = np.zeros_like(x, dtype=bool)
        for reach in range(8, 121, 8):
            meets |= here.grid.at(here.height, np.stack([x + reach * cos(turn), y + reach * sin(turn)], axis=-1)) > 0
        shut += meets / 16
    fit = np.where((depth > 6) & (depth < 20) & (fastest() < 0.8) & (from_land() > 11) & within(x, y, 24), shut, 0)
    for rock in rocks():
        fit[np.hypot(x - rock.at[0], y - rock.at[1]) < 17] = 0
    found = []
    for _ in range(4):
        row, column = np.unravel_index(int(fit.argmax()), fit.shape)
        if fit[row, column] < 0.35:
            break
        found.append(Anchorage((float(x[row, column]), float(y[row, column])), float(depth[row, column]), float(fit[row, column])))
        fit[np.hypot(x - x[row, column], y - y[row, column]) < 170] = 0
    return found


@dataclass(frozen=True)
class Light:
    """A light: where it stands, its island, what it shows, how high it is, how far it is seen, and what is seen of it at every degree of the compass."""

    at: tuple[float, float]
    island: int
    flashes: tuple[int, float]                  # how many together, and the seconds from one lot to the next
    height: float
    miles: float
    seen: np.ndarray                            # for each degree: "W", "R" where there is a rock that way, or "" where land hides it
    faces: float                                # which way it looks on the page, in radians: over the widest open water


NARROWEST = 8                                   # degrees: a white sector is no narrower
CHARACTERS = ((2, 10.0), (1, 5.0), (3, 15.0), (1, 10.0), (4, 20.0))


@cache
def lights(count: int = 5) -> list[Light]:
    """On each island, the place on its coast that sees the most water, and of the islands those that see the most.

    A sight goes out from the lantern to as far as it is seen, and is stopped where the land stands over it. A sector is red where
    there is a rock in it within six miles. A sector too narrow to be told from its neighbours is given to them, to the red one or
    the dark one before the white.
    """
    here, found, lit = sea(), [], set()
    turns = np.radians(np.arange(360))
    out = np.arange(5.0, 9 * MILE, 4.0)
    rays = out[None, :, None] * np.stack([np.sin(turns), -np.cos(turns)], axis=-1)[:, None]
    for outline in sorted(high_water(), key=lambda each: -abs(area(each))):
        island = whose(outline)
        if abs(area(outline)) < 1500 or island in lit:
            continue
        lit.add(island)
        shore = along(outline, 14)
        shore = shore[within(*shore.T, 24)]
        if not len(shore):
            continue
        ground = here.grid.at(here.height, shore) - RANGE
        best = None
        for place, stands in zip(shore, ground):
            high = stands + 14
            ground_there = here.grid.at(here.height, place + rays)
            stopped = ground_there - RANGE > high * (1 - out / (9 * MILE))
            on_water = np.where(stopped.any(1), out[stopped.argmax(1)], out[-1])
            ashore = (ground_there > 0) & (out > 14)
            open_to = np.where(ashore.any(1), out[ashore.argmax(1)], out[-1])
            share = float((on_water > 70).mean())
            if best is None or share > best[0]:
                best = share, place, high, on_water, open_to
        found.append((best, island))
    found = sorted(found, key=lambda each: -each[0][0])[:count]
    answer = []
    for (share, place, high, reach, open_to), island in found:
        seen = np.where(reach > 70, "W", "").astype("<U1")
        for rock in rocks():
            off = np.array(rock.at) - place
            far = float(np.hypot(*off))
            if 14 < far < 6 * MILE:
                half = degrees(np.arcsin(min(1, 8 / far)))
                turned = (np.arange(360) - float(bearing(off)) + 180) % 360 - 180
                seen[(np.abs(turned) <= max(half, 4)) & (seen == "W")] = "R"
        for colour, start, end in runs_of(seen):
            if colour == "W" and end - start < NARROWEST:
                seen[np.arange(start, end) % 360] = "R" if "R" in (seen[start - 1], seen[end % 360]) else ""
        wide = np.convolve(np.tile(open_to, 3), np.ones(91) / 91, "same")[360:720]
        faces = atan2(-cos(turns[wide.argmax()]), sin(turns[wide.argmax()]))
        answer.append(Light(tuple(place.tolist()), island, CHARACTERS[len(answer) % len(CHARACTERS)], float(high), 2.08 * (sqrt(high) + sqrt(5)), seen, faces))
    return answer


def sectors(light: Light) -> list[tuple[str, int, int]]:
    """The runs of one colour round a light, clockwise, each from one degree to another."""
    return runs_of(light.seen)


def runs_of(turned: np.ndarray) -> list[tuple[str, int, int]]:
    starts = [each for each in range(360) if turned[each] != turned[each - 1]]
    if not starts:
        return [(str(turned[0]), 0, 360)]
    return [(str(turned[start]), start, (end if end > start else end + 360)) for start, end in zip(starts, starts[1:] + starts[:1])]


@dataclass(frozen=True)
class Lead:
    """Two marks ashore that stand in one line from the sea: the nearer, the farther, the anchorage that the line leads to, and where it is taken up from seaward."""

    front: np.ndarray
    rear: np.ndarray
    anchorage: np.ndarray
    sea_end: np.ndarray
    danger: float                               # miles of it with five metres or less, or a rock, within a mile


@cache
def lead() -> Lead:
    """The straight way in to an anchorage that leads past most danger, with land behind it for two marks, the farther on higher ground.

    It keeps five metres of water and is clear of every rock, and it begins a mile outside the last danger, while the marks can still be told apart.
    """
    here, best = sea(), None
    dangers = np.array([rock.at for rock in rocks()])
    from_rock = lambda places: np.hypot(places[:, None, 0] - dangers[None, :, 0], places[:, None, 1] - dangers[None, :, 1]).min(1)
    for anchorage in anchorages():
        at = np.array(anchorage.at)
        for turn in np.radians(np.arange(0, 360, 1.0)):
            way = np.array([cos(turn), sin(turn)])
            out = at + np.arange(0, SEEN * MILE, 2.0)[:, None] * way
            is_deep = (here.depth(out) > 5) & within(*out.T, 14) & (from_rock(out) > 10)
            clear = len(out) if is_deep.all() else int(is_deep.argmin())
            back = at - np.arange(0, 130, 2.0)[:, None] * way
            ground = np.where(within(*back.T, 8), here.grid.at(here.height, back), -99)
            ashore = np.flatnonzero(ground > RANGE + 0.5)
            if not len(ashore):
                continue
            front = int(ashore[0])
            behind = ground[front + 9:front + 24]
            if not len(behind) or behind.min() < RANGE or behind.max() < ground[front] + 6:
                continue
            is_near = from_rock(out) < MILE
            for off in (-1, -0.6, 0.6, 1):
                is_near |= here.depth(out + off * MILE * np.array([-way[1], way[0]])) < 5
            passed = np.flatnonzero(is_near[:clear])
            if not len(passed) or passed[-1] + MILE / 2 >= clear or front * 2 + passed[-1] * 2 + MILE > SEEN * MILE:
                continue
            danger = len(passed) * 2 / MILE
            if best is None or danger > best.danger:
                best = Lead(back[front], back[front + 9 + int(behind.argmax())], at, out[passed[-1] + int(MILE / 2)], danger)
    return best


@cache
def clearing() -> tuple[np.ndarray, np.ndarray, float, bool]:
    """A line from a light that passes just clear of a rock it can see, on the side where the water is deeper.

    It is the light, the far end of the line, the bearing of the light from the sea, and whether a ship is safe with the light bearing no less than that.
    """
    here, best = sea(), None
    for light in lights():
        start = np.array(light.at)
        for rock in rocks():
            off = np.array(rock.at) - start
            far = float(np.hypot(*off))
            if not 45 < far < 170 or light.seen[int(bearing(off)) % 360] == "":
                continue
            for side in (1, -1):
                turn = atan2(off[1], off[0]) + side * np.arcsin(11 / far)
                line = start + np.arange(8, far + 60, 3.0)[:, None] * np.array([cos(turn), sin(turn)])
                if not within(*line[-1], 20):
                    continue
                least = float(here.depth(line[4:]).min())
                clear = min(float(np.min(np.hypot(*(line - np.array(other.at)).T))) for other in rocks())
                if clear > 8 and (best is None or least > best[0]):
                    # On the page a turn is clockwise, so the safe side of the line is where the bearing from the light grows if the side is 1.
                    best = least, (start, line[-1], float((bearing(line[-1] - start) + 180) % 360), side == 1)
    return best[1]


# What lies on the ground, and what stands on it.


def bottom(places: np.ndarray) -> list[str]:
    """What lies on the bed: the fastest water of a tide carries off all that is finer."""
    fast = sea().grid.at(fastest(), places)
    return [next(letter for limit, letter in BOTTOMS if each <= limit) for each in fast.tolist()]


@cache
def summits() -> list[tuple[float, float, int]]:
    """The tops of the land, each with its height over high water."""
    here = sea()
    x, y = here.grid.places
    tops = peaks_of(here.height, 5) & (here.height > 14) & within(x, y, 10)
    order = np.argsort(-here.height[tops])
    places, high = np.column_stack([x[tops], y[tops]])[order], here.height[tops][order]
    return [(*places[index].tolist(), int(high[index] - RANGE)) for index in far_enough(places, 34)]


@cache
def cliffs() -> list[np.ndarray]:
    """The parts of the coast where the ground behind it is of the steepest tenth."""
    here = sea()
    steep = np.hypot(*np.moveaxis(here.grid.slope(here.height), -1, 0))
    lines = [along(outline, 3.0) for outline in high_water()]
    each = [here.grid.at(steep, line) for line in lines]
    every = np.concatenate([values[within(*line.T)] for line, values in zip(lines, each)])
    limit, found = np.percentile(every, 88), []
    for line, values in zip(lines, each):
        values = np.convolve(np.pad(values, 3, mode="wrap"), np.ones(7) / 7, "valid")
        over = np.flatnonzero((values > limit) & within(*line.T))
        for run in np.split(over, np.flatnonzero(np.diff(over) > 1) + 1):
            if len(run) > 7:
                found.append(line[run])
    return found
