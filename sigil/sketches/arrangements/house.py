"""The house: its seats, its doors and the ways between, worked out by calls that answer places. Nothing is drawn here.

Lengths are metres and y runs down the page, away from the stage. The setting line, where the stage opens to the house, is y = 0. All of
it is invented; the figures that the sheet quotes are read from what is worked out here.
"""

import heapq
import math
from collections import Counter, defaultdict
from collections.abc import Iterable
from functools import cache
from typing import NamedTuple

from sigil import Path, paths, route
from sigil.arrange import Placement, along, cells, nearest, on_path, on_ring, ring

OPENING, DEPTH = 11.0, 7.0                      # how wide the stage opens, and how deep it is
FOCUS = (0.0, -2.0)                             # what every chair is turned to
CENTER = (0.0, -6.0)                            # what the rows of the stalls are struck from
LETTERS = "ABCDEFGHJK"                          # no row is called I
CHAIR = 0.55                                    # how wide a chair is, on every row
FIRST, PITCH, CROSSING = 16.0, 0.95, 1.2        # the first radius, from row to row, and what the cross aisle adds after F
AISLE, AISLE_ANGLE = 1.1, math.radians(11)      # how wide the two aisles are, and where they lie, each side of the middle
HALL = (0.0, 8.0, 16.5, 17.0)                   # the ellipse that the boxes stand on
BOXES = 40                                      # places round the whole of it; those at a door or beside the stage stay empty
GONE = {"H": range(18, 24), "J": range(18, 23), "F": (1, 2)}     # a sound desk, and two places for wheelchairs
A_PERSON = 0.005                                # metres of a way out for each person it carries

BALCONY = Path.from_svg("M -18 3.4 C -18.8 14, -16.5 27.2, 0 27.2 C 16.5 27.2, 18.8 14, 18 3.4")
STAIRS = 1.2                                    # how wide the gaps are that part the balcony into three
CORRIDOR, WALL = paths.displace(BALCONY, -2.0), paths.displace(BALCONY, -2.8)
STAGE = Path.rect(-OPENING / 2, -DEPTH, OPENING, DEPTH)


class Seat(NamedTuple):
    """A place to sit, as a ticket has it, and what is seen from there: the share of the floor of the stage."""

    name: str
    row: str
    number: int
    block: str
    place: Placement
    seen: float

    @property
    def far(self) -> float:
        """Metres from the middle of the setting line."""
        return math.hypot(self.place.x, self.place.y)


class Door(NamedTuple):
    name: str
    place: Placement
    width: float


def facing(place: tuple, to: tuple[float, float] = FOCUS) -> Placement:
    """The same place, turned to look at a point.

    ``offset_rotate`` turns a thing by the line it stands on or by a fixed angle, and by no point.
    """
    return Placement(place[0], place[1], math.atan2(to[1] - place[1], to[0] - place[0]))


def view(place: tuple) -> Path:
    """The wedge from a place past the two edges of the opening, as far as the back of the stage and beyond."""
    x, y = place[:2]
    past = (y + 3 * DEPTH) / y
    return Path.polygon([(side * OPENING / 2, 0) for side in (-1, 1)]
                        + [(x + (side * OPENING / 2 - x) * past, -3 * DEPTH) for side in (1, -1)])


def seen_from(place: tuple) -> Path:
    return paths.intersect(STAGE, view(place))


# The seats.


def radius_of(row: int) -> float:
    return FIRST + PITCH * row + (CROSSING if row >= 6 else 0.0)


def _outermost(radius: float) -> float:
    """How far round from the middle a row may go: to 11.8 m, or to a gangway's width of the boxes, whichever is nearer."""
    x, y, across, down = HALL
    angle = 0.0
    while True:
        place = on_ring(*CENTER, radius, math.pi / 2 - angle)
        if place.x > 11.8 or math.hypot((place.x - x) / (across - 2.3), (place.y - y) / (down - 2.3)) > 1:
            return angle
        angle += 0.002


def dealt(radius: float, start: float, end: float, hold: float) -> list[Placement]:
    """Chairs side by side on an arc round the centre, each in the middle of its own width.

    A run with two ends has a thing at both of them, so half a chair is taken off each. ``hold`` is where the run stands in what is left:
    0 against its start, 1 against its end, 0.5 in the middle.
    """
    part = CHAIR / radius
    count = int(abs(end - start) / part + 1e-6)
    way = math.copysign(1, end - start)
    first = start + way * ((abs(end - start) - count * part) * hold + part / 2)
    return ring(*CENTER, radius, count, start=first, end=first + way * part * (count - 1)) if count > 1 else []


def _stalls() -> Iterable[tuple[str, str, int, str, Placement]]:
    for index, letter in enumerate(LETTERS):
        radius, middle = radius_of(index), math.pi / 2
        half, last = AISLE / 2 / radius, _outermost(radius)
        aisles = middle + AISLE_ANGLE, middle - AISLE_ANGLE
        part = "front" if index < 6 else "rear"
        # From the left of one who looks at the stage to the right, and the numbers run on across the aisles.
        blocks = (("left", dealt(radius, middle + last, aisles[0] + half, 1)), ("centre", dealt(radius, aisles[0] - half, aisles[1] + half, 0.5)),
                  ("right", dealt(radius, aisles[1] - half, middle - last, 0)))
        number = 0
        for side, places in blocks:
            for place in places:
                number += 1
                yield f"{letter}{number}", letter, number, f"{part} {side}", place


def tables() -> list:
    """Two rows of five, each a cell that a table stands in the middle of."""
    return cells(-7.6, 2.2, 15.2, 5.0, columns=5, rows=2, gap=0.9)


def box_places() -> list[tuple[int, Placement]]:
    """The boxes from the left of the stage round to the right, each with the number of its place on the ellipse.

    They are dealt by distance, so they are of one width. None stands beside the stage or in a way to a door.
    """
    x, y, across, down = HALL
    ways = [Path.line(side * 12.1, 12.1, side * 20.9, 9.6) for side in (-1, 1)] + [Path.line(side * 11.8, 18.2, side * 12.8, 22.8) for side in (-1, 1)]
    stand = [(number, place) for number, place in enumerate(along(Path.ellipse(x, y, across, down), BOXES))
             if place.y > 3.2 and all(way.nearest(place.x, place.y)[3] > 1.4 for way in ways)]
    return sorted(stand, key=lambda each: math.atan2(each[1].x - x, each[1].y - y))


def balcony_runs() -> list[tuple[str, float, float]]:
    """The three runs of the balcony, as shares of its front, with a stair between each and the next."""
    gap = STAIRS / 2 / BALCONY.length()
    return [("left", 0.0, 0.3 - gap), ("centre", 0.3 + gap, 0.7 - gap), ("right", 0.7 + gap, 1.0)]


def _others() -> Iterable[tuple[str, str, int, str, Placement]]:
    for table, cell in enumerate(tables(), 1):
        x, y, _ = cell.center
        for chair, place in enumerate(ring(x, y - 0.1, 0.92, 5, start="180deg", end="0deg"), 1):
            yield f"T{table}.{chair}", f"T{table}", chair, "tables left" if x < -0.1 or abs(x) < 0.1 and table < 6 else "tables right", place
    for index, (_, place) in enumerate(box_places(), 1):
        stands, side = facing(place), "left" if place.x < 0 else "right"
        level = "front" if place.y < 10 else "rear" if place.y > 20 else "middle"
        for chair, (ahead, aside) in enumerate(((0.45, -0.55), (0.45, 0.55), (-0.45, -0.55), (-0.45, 0.55)), 1):
            yield f"Box {index}.{chair}", f"Box {index}", chair, f"boxes {level} {side}", Placement(*stands.transform.apply(ahead, aside))
    for letter, back in (("X", 0.0), ("Y", 1.0)):
        front, number = paths.displace(BALCONY, -PITCH * back), 0
        length = front.length()
        for side, low, high in balcony_runs():
            count = int((high - low) * length / CHAIR)
            rest = (high - low) * length - count * CHAIR
            for place in along(front, count, start=low * length + (rest + CHAIR) / 2, end=high * length - (rest + CHAIR) / 2):
                number += 1
                yield f"{letter}{number}", letter, number, f"balcony {side}", place


@cache
def seats() -> dict[str, Seat]:
    """Every seat by its name. One that is gone leaves its number unused."""
    whole = STAGE.area()
    found = {}
    for name, row, number, block, place in (*_stalls(), *_others()):
        if number not in GONE.get(row, ()):
            found[name] = Seat(name, row, number, block, facing(place), min(1.0, abs(seen_from(place).area() / whole)))
    return found


def worst() -> Seat:
    return min(seats().values(), key=lambda seat: seat.seen)


# The ways out.


@cache
def doors() -> tuple[Door, ...]:
    def by(name: str, x: float, y: float, width: float) -> Door:
        return Door(name, nearest(WALL, x, y, offset_rotate="auto 90deg"), width)

    front = 1.3
    x = WALL.point_at_length(0)[0]
    return (Door("1", Placement(x, front, math.pi), 1.05), Door("2", Placement(-x, front, 0.0), 1.05),
            by("3", -20.9, 9.6, 1.2), by("4", 20.9, 9.6, 1.2), by("5", -14.6, 24.9, 1.35), by("6", 14.6, 24.9, 1.35))


def _nodes() -> dict[str, tuple[float, float]]:
    """Where a way may turn, on the left of the house and mirrored on the right."""
    cross, rear = (radius_of(5) + radius_of(6)) / 2, radius_of(9) + 1.2
    aisle = math.pi / 2 + AISLE_ANGLE

    def at(radius: float, angle: float) -> tuple[float, float]:
        return on_ring(*CENTER, radius, angle)[:2]

    def beside(row: int) -> tuple[float, float]:
        radius = radius_of(row)
        return at(radius, math.pi / 2 + _outermost(radius) + 0.95 / radius)

    left = {
        "front corner": (-8.9, 1.3), "tables": (-8.9, 5.0), "row A": at(radius_of(0) - 0.9, aisle), "aisle front": at(radius_of(2), aisle),
        "cross": at(cross, aisle), "cross end": at(cross, math.pi / 2 + _outermost(cross) + 0.4 / cross), "aisle rear": at(radius_of(8), aisle), "rear": at(rear, aisle),
        "rear end": at(rear, math.pi / 2 + _outermost(radius_of(9)) + 0.2 / rear), "side front": beside(2), "side rear": beside(8),
    }
    length = CORRIDOR.length()
    corridor = {"corridor front": 0.1, "corridor middle": 0.25, "corridor rear": 0.42}
    for name, share in corridor.items():
        left[name] = CORRIDOR.point_at_length(share * length)[:2]
    left["stair"] = BALCONY.point_at_length(0.3 * BALCONY.length())[:2]
    nodes = {f"{name} left": place for name, place in left.items()} | {f"{name} right": (-x, y) for name, (x, y) in left.items()}
    return nodes | {f"door {door.name}": door.place[:2] for door in doors()}


NODES = _nodes()
#: The legs there are: straight, round the centre of the rows ("arc"), or down the corridor behind the balcony.
LEGS = [("tables", "front corner", ""), ("front corner", "door", ""), ("row A", "aisle front", ""), ("aisle front", "cross", ""), ("cross", "cross end", "arc"),
        ("cross", "aisle rear", ""), ("aisle rear", "rear", ""), ("rear", "rear end", "arc"), ("side front", "cross end", ""), ("side rear", "rear end", ""), ("cross end", "side rear", ""),
        ("cross end", "side door", ""), ("rear end", "stair", ""), ("stair", "rear door", ""), ("tables", "side front", ""),
        ("corridor front", "door", "corridor"), ("corridor front", "side door", "corridor"), ("side door", "corridor middle", "corridor"),
        ("corridor middle", "rear door", "corridor"), ("rear door", "corridor rear", "corridor")]
#: Where each block comes to first, as it leaves.
GATHERS = {"tables": "tables", "front": "side front", "rear": "side rear", "balcony": "stair"}


class Leg(NamedTuple):
    start: str
    end: str
    line: Path


@cache
def legs() -> tuple[Leg, ...]:
    found = []

    def along_corridor(place: tuple[float, float]) -> float:
        return CORRIDOR.nearest(*place)[2]

    for side, numbers in (("left", "135"), ("right", "246")):
        named = {"door": f"door {numbers[0]}", "side door": f"door {numbers[1]}", "rear door": f"door {numbers[2]}"}
        for start, end, kind in LEGS:
            start, end = named.get(start, f"{start} {side}"), named.get(end, f"{end} {side}")
            a, b = NODES[start], NODES[end]
            if kind == "corridor":
                run = [place[:2] for place in along(CORRIDOR, 9, start=along_corridor(a), end=along_corridor(b))]
                line = route.through([a, *run[1:-1], b])
            else:
                line = route.through([a, b], around=CENTER if kind else None)
            found.append(Leg(start, end, line))
    found.append(Leg("corridor rear left", "corridor rear right", route.through(
        [place[:2] for place in along(CORRIDOR, 9, start=along_corridor(NODES["corridor rear left"]), end=along_corridor(NODES["corridor rear right"]))])))
    found.append(Leg("cross left", "cross right", route.through([NODES["cross left"], NODES["cross right"]], around=CENTER)))
    found.append(Leg("rear left", "rear right", route.through([NODES["rear left"], NODES["rear right"]], around=CENTER)))
    return tuple(found)


class Way(NamedTuple):
    """How some people leave: from where they gather to their door, by the legs between."""

    block: str
    people: int
    stops: tuple[str, ...]
    door: str
    length: float


def _next_to() -> dict[str, list[tuple[float, str]]]:
    near = defaultdict(list)
    for leg in legs():
        near[leg.start].append((leg.line.length(), leg.end))
        near[leg.end].append((leg.line.length(), leg.start))
    return near


@cache
def shortest(start: str, open_doors: tuple[str, ...]) -> tuple[float, tuple[str, ...]]:
    """The shortest way from a node to any of some doors, and how long it is. No way leads through a door that is shut."""
    goals, near = {f"door {name}" for name in open_doors}, _next_to()
    ahead, done = [(0.0, (start,))], set()
    while ahead:
        length, stops = heapq.heappop(ahead)
        here = stops[-1]
        if here in goals:
            return length, stops
        if here not in done:
            done.add(here)
            for more, there in near[here]:
                heapq.heappush(ahead, (length + more, (*stops, there)))
    raise ValueError(f"no way leads from {start!r} to a door that is open")


def groups() -> dict[tuple[str, str], int]:
    """How many people come from each block to where they gather. The middle blocks part in two, by the aisle each half is nearer."""
    found: Counter = Counter()
    for seat in seats().values():
        part, side = seat.block.rsplit(" ", 1)
        if side == "centre":
            side = "left" if seat.place.x < 0 else "right"
            node = {"front": "aisle front", "rear": "aisle rear", "balcony": "stair"}[part]
        else:
            node = {"boxes front": "corridor front", "boxes middle": "corridor middle", "boxes rear": "corridor rear"}.get(part) or GATHERS[part]
        found[seat.block, f"{node} {side}"] += 1
    return dict(found)


@cache
def ways(shut: str = "") -> tuple[Way, ...]:
    """Every group by the shortest way to a door that is left."""
    found = []
    for (block, node), people in groups().items():
        length, stops = shortest(node, tuple(door.name for door in doors() if door.name != shut))
        found.append(Way(block, people, stops, stops[-1].removeprefix("door "), length))
    return tuple(found)


def carried(ways: Iterable[Way]) -> list[tuple[Leg, int]]:
    """The legs that anybody goes by, each with how many do. Where ways join, the leg after is of all of them."""
    found: Counter = Counter()
    for way in ways:
        for pair in zip(way.stops, way.stops[1:]):
            found[frozenset(pair)] += way.people
    return [(leg, found[frozenset((leg.start, leg.end))]) for leg in legs() if frozenset((leg.start, leg.end)) in found]


def runs(ways: Iterable[Way]) -> list[tuple[Path, int]]:
    """The same as whole lines: legs that carry the same people are one line, its turns rounded, up to where more join."""
    onward: dict[str, dict[str, int]] = defaultdict(Counter)
    into: Counter = Counter()
    for way in ways:
        for start, end in zip(way.stops, way.stops[1:]):
            into[end] += (end not in onward[start])
            onward[start][end] += way.people
    begins = [start for start, ends in onward.items() if into[start] != 1 or len(ends) != 1]
    # One that is passed through begins a line all the same where some people start there.
    begins += [node for node in {way.stops[0] for way in ways} if node not in begins]
    found = []
    for start in begins:
        for end, people in onward[start].items():
            stops = [start, end]
            while into[stops[-1]] == 1 and len(onward.get(stops[-1], ())) == 1 and stops[-1] not in begins:
                stops.append(next(iter(onward[stops[-1]])))
            if any("corridor" in stop for stop in stops):
                found.append((line_through(tuple(stops)), people))
            else:
                found.append((route.through([NODES[stop] for stop in stops], around=CENTER, corner_radius=0.6), people))
    return found


def line_through(stops: tuple[str, ...]) -> Path:
    """The legs between some nodes, one after another and each the way it is gone."""
    by_ends, line = {frozenset((leg.start, leg.end)): leg for leg in legs()}, Path()
    for pair in zip(stops, stops[1:]):
        leg = by_ends[frozenset(pair)]
        line.extend(leg.line if leg.start == pair[0] else leg.line.reversed())
    return line


def at_door(ways: Iterable[Way]) -> dict[str, int]:
    found = {door.name: 0 for door in doors()}
    for way in ways:
        found[way.door] += way.people
    return found


def needed(people: int) -> float:
    """The width that so many people ask of a door or a way."""
    return people * A_PERSON


@cache
def way_of(seat: Seat) -> tuple[Path, float]:
    """The way one person walks: along the row to where the block gathers, and out. What it is drawn by, and how many metres."""
    part, side = seat.block.rsplit(" ", 1)
    sided = "left" if seat.place.x < 0 else "right"
    here = seat.place[:2]
    first, row = [here], Path()
    if part in ("front", "rear"):
        radius, angle = math.dist(CENTER, here), math.atan2(here[1] - CENTER[1], here[0] - CENTER[0])
        if side == "centre":
            edge = math.pi / 2 + math.copysign(AISLE_ANGLE, -here[0])
        else:
            inner, outer = math.pi / 2 + math.copysign(AISLE_ANGLE, -here[0]), math.pi / 2 + math.copysign(_outermost(radius) + 0.65 / radius, -here[0])
            edge = min(inner, outer, key=lambda edge: abs(edge - angle))
            side = "centre" if edge == inner else side
        first.append(on_ring(*CENTER, radius, edge)[:2])
        # The gangway is a leg of its own: ``around`` takes two stops for ones on a circle where they are nearly as far from
        # the centre, and from the last rows the cross aisle is.
        row, first = route.through(first, around=CENTER), first[1:]
        node = ("cross" if part == "front" else "rear") + ("" if side == "centre" else " end")
    elif part == "balcony":
        node, front = "stair", paths.displace(BALCONY, 0.4 if seat.row == "X" else 0.4 - PITCH)
        first += [place[:2] for place in along(front, 14, start=front.nearest(*here)[2], end="30%" if sided == "left" else "70%")]
    elif part == "tables":
        node = "tables"
        first.append((here[0], tables()[0 if here[1] < 4.7 else 5].y + 2.5))
        first.append((NODES[f"tables {sided}"][0], first[-1][1]))
        node = "front corner"
    else:
        node = {"boxes front": "corridor front", "boxes middle": "corridor middle", "boxes rear": "corridor rear"}[part]
        first.append(CORRIDOR.nearest(*here)[:2])
    _, stops = shortest(f"{node} {sided}", tuple(door.name for door in doors()))
    line = row
    line.extend(route.through([*first, NODES[stops[0]]]))
    line.extend(line_through(stops))
    return line, line.length()


def stairs() -> list[Placement]:
    return [on_path(BALCONY, share) for share in ("30%", "70%")]
