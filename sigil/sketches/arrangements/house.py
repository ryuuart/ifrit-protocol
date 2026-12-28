"""The house: its seats, its doors and the ways between, worked out by calls that answer places. Nothing is drawn here.

Lengths are metres and y runs down the page, away from the stage. The setting line, where the stage opens to the house, is y = 0. All of
it is invented; the figures that the sheet quotes are read from what is worked out here.
"""

import heapq
import math
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from functools import cache
from itertools import pairwise
from typing import NamedTuple

from sigil import Path, paths, route
from sigil.arrange import Placement, Rectangle, along, cells, nearest, on_path, on_ring, ring

OPENING, DEPTH = 11.0, 7.0                      # how wide the stage opens, and how deep it is
FOCUS = (0.0, -2.0)                             # what every chair is turned to
CENTER = (0.0, -6.0)                            # what the rows of the stalls are struck from
LETTERS = "ABCDEFGHJK"                          # no row is called I
CHAIR = 0.55                                    # how wide a chair is, on every row
FIRST, PITCH, CROSSING = 16.0, 0.95, 1.2        # the first radius, from row to row, and what the cross aisle adds after F
AISLE, AISLE_ANGLE = 1.1, math.radians(11)      # how wide the two aisles are, and where they lie, each side of the middle
GANGWAY = 12.8, 1.6                             # how far to the side the two outer gangways lie, and how near they come to the middle of a box
HALL = (0.0, 8.0, 16.5, 17.0)                   # the ellipse that the boxes stand on
BOXES = 40                                      # places round the whole of it; those at a door or beside the stage stay empty
DESK, DESK_ROWS = 2.7, "HJ"                     # how wide the sound desk is, and the rows it stands in
WHEELCHAIR, GIVEN_UP = (0.9, 1.4), 4            # how wide a place for a wheelchair is and how deep, and how many seats of row F two of them take
BOW = 1.5                                       # how far the front of the stage stands out before the setting line, at the middle

BALCONY = Path.from_svg("M -18 3.4 C -18.8 14, -16.5 27.2, 0 27.2 C 16.5 27.2, 18.8 14, 18 3.4")
STAIRS = 1.2                                    # how wide the gaps are that part the balcony into three
CORRIDOR, WALL = paths.displace(BALCONY, -2.0), paths.displace(BALCONY, -2.8)
FRONT = route.wire((-OPENING / 2, 0, 0, 0), (OPENING / 2, 0, 0, 0), kind="arc", bend=-BOW / OPENING)
STAGE = Path.rect(-OPENING / 2, -DEPTH, OPENING, DEPTH)

# What is asked of a way out. All four are chosen for this house.
A_PERSON = 0.005                                # metres of its width for each person it carries
LEAST = 1.05                                    # and how wide it is for however few
FURTHEST = 32.0                                 # metres to a door, from the seat
SEATWAY = 0.47                                  # how far before the middle of a chair people walk along a row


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


def _reach(radius: float, side: float, keep: float) -> float:
    """How far round from the middle one may go before it is so far to the side, or so near to the middle of a box."""
    x, y, across, down = HALL
    angle = 0.0
    while True:
        place = on_ring(*CENTER, radius, math.pi / 2 - angle)
        if place.x > side or math.hypot((place.x - x) / (across - keep), (place.y - y) / (down - keep)) > 1:
            return angle
        angle += 0.002


def _outermost(row: int) -> float:
    """How far round from the middle a row goes. It leaves room for the gangway beside it, which goes on behind it."""
    return min(_reach(radius_of(row), GANGWAY[0] - 1.0, 0.0), _reach(radius_of(row) + SEATWAY, 99.0, GANGWAY[1] + 1.0))


def outer_gangway(radius: float) -> tuple[float, float]:
    """The middle of the gangway on the left, so far from the centre: straight down, and then along the fronts of the boxes."""
    return on_ring(*CENTER, radius, math.pi / 2 + _reach(radius, *GANGWAY))[:2]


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
        half, last = AISLE / 2 / radius, _outermost(index)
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


def tables() -> list[Rectangle]:
    """Two rows of five, each a cell that a table stands in the middle of."""
    return cells(-7.2, 2.0, 14.4, 5.0, columns=5, rows=2, gap=0.9)


@cache
def gone() -> dict[str, frozenset[int]]:
    """The numbers of each row that no seat has: those the desk stands on, and those given up for wheelchairs."""
    found = {"F": frozenset(range(1, GIVEN_UP + 1))}
    for letter in DESK_ROWS:
        found[letter] = frozenset(number for _, row, number, _, place in _stalls() if row == letter and abs(place.x) < (DESK + CHAIR) / 2 - 0.1)
    return found


def passes() -> list[Path]:
    """The four ways between the boxes: from each end of a cross aisle to the door behind."""
    ends = (outer_gangway(CROSS), "3"), (outer_gangway(REAR), "5")
    left = [Path.line(*start, *next(door.place for door in doors() if door.name == name)[:2]) for start, name in ends]
    return [*left, *(line.transformed(lambda x, y: (-x, y)) for line in left)]


def table_in(cell: Rectangle) -> tuple[float, float]:
    """The middle of the table of a cell: a little up from that of the cell, since nobody sits with their back to the stage."""
    return cell.center.x, cell.center.y - 0.1


def wheelchairs() -> list[Placement]:
    """Side by side at the outer end of row F, and as far back as the cross aisle can spare."""
    radius, wide = radius_of(5) + 0.05, WHEELCHAIR[0]
    first = next(seat for name, _, _, _, seat in _stalls() if name == f"F{GIVEN_UP + 1}")
    angle = math.atan2(first.y - CENTER[1], first.x - CENTER[0]) + (CHAIR / 2 + 0.1) / radius
    return [on_ring(*CENTER, radius, angle + wide * (index + 0.5) / radius, offset_rotate="auto 90deg") for index in (1, 0)]


def box_places() -> list[tuple[int, Placement]]:
    """The boxes from the left of the stage round to the right, each with the number of its place on the ellipse.

    They are dealt by distance, so they are of one width. None stands beside the stage or in a way to a door.
    """
    x, y, across, down = HALL
    stand = [(number, place) for number, place in enumerate(along(Path.ellipse(x, y, across, down), BOXES))
             if place.y > 3.2 and all(way.nearest(place.x, place.y)[3] > 1.75 for way in passes())]
    return sorted(stand, key=lambda each: math.atan2(each[1].x - x, each[1].y - y))


def box_door(place: Placement) -> Placement:
    """The door in the back wall of the box that stands at a place, looking out."""
    return Placement(*place.transform.apply(0, -1.0), place.angle - math.pi / 2)


def balcony_runs() -> list[tuple[str, float, float]]:
    """The three runs of the balcony, as shares of its front, with a stair between each and the next."""
    gap = STAIRS / 2 / BALCONY.length()
    return [("left", 0.0, 0.3 - gap), ("centre", 0.3 + gap, 0.7 - gap), ("right", 0.7 + gap, 1.0)]


def _others() -> Iterable[tuple[str, str, int, str, Placement]]:
    for table, cell in enumerate(tables(), 1):
        for chair, place in enumerate(ring(*table_in(cell), 0.92, 5, start="180deg", end="0deg"), 1):
            yield f"T{table}.{chair}", f"T{table}", chair, "tables", place
    for index, (_, place) in enumerate(box_places(), 1):
        # Two before and two behind, square to the walls of the box, and between them a way to its door.
        for chair, (aside, inward) in enumerate(((-0.6, 0.6), (0.6, 0.6), (-0.6, -0.3), (0.6, -0.3)), 1):
            yield f"Box {index}.{chair}", f"Box {index}", chair, "boxes", Placement(*place.transform.apply(aside, inward))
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
    """Every seat by its name. One that is gone leaves its number unused, and a wheelchair is a seat that is brought."""
    whole = STAGE.area()
    brought = ((f"W{number}", "W", number, "front left", place) for number, place in enumerate(wheelchairs(), 1))
    found = {}
    for name, row, number, block, place in (*_stalls(), *_others(), *brought):
        if number not in gone().get(row, ()):
            found[name] = Seat(name, row, number, block, facing(place), min(1.0, abs(seen_from(place).area() / whole)))
    return found


def price(seat: Seat) -> int:
    """The first price has the stage whole and near, the second has it whole, and the third is the rest."""
    return 3 if seat.seen < 0.95 or seat.far > 17.6 else 1 if seat.far < 13.2 else 2


def worst() -> Seat:
    return min(seats().values(), key=lambda seat: seat.seen)


# The ways out.


CROSS, REAR = radius_of(6) - 0.825, radius_of(9) + 1.2      # how far from the centre the two cross aisles go


@cache
def doors() -> tuple[Door, ...]:
    def by(name: str, x: float, y: float, width: float) -> Door:
        return Door(name, nearest(WALL, x, y, offset_rotate="auto 90deg"), width)

    front = 1.3
    x = WALL.point_at_length(0)[0]
    return (Door("1", Placement(x, front, math.pi), 1.05), Door("2", Placement(-x, front, 0.0), 1.05),
            by("3", -20.9, 9.6, 1.2), by("4", 20.9, 9.6, 1.2), by("5", -14.6, 24.9, 1.35), by("6", 14.6, 24.9, 1.35))


Point = tuple[float, float]
MIRRORED = {"left": 1, "right": -1}


class Leg(NamedTuple):
    start: str
    end: str
    line: Path


class Net(NamedTuple):
    """Where ways meet, each by its name, and the legs that join them."""

    nodes: dict[str, Point]
    legs: dict[frozenset, Leg]


def _strung(net: Net, named: Sequence[tuple[str, Point]], around: Point | None = None) -> None:
    """Some nodes, and a leg from each to the next: straight, or on the circle about a centre."""
    net.nodes.update(named)
    for (start, a), (end, b) in pairwise(named):
        net.legs[frozenset((start, end))] = Leg(start, end, route.through([a, b], around=around))


@cache
def net() -> Net:
    """Every way there is to walk: before row A and between the tables, down four gangways, over two cross aisles, and round behind the boxes."""
    found = Net({}, {})
    front = FIRST - 0.9

    def across(name: str, radius: float, more: Iterable[tuple[str, Point]] = ()) -> None:
        """A run round the centre of the rows, from one outer gangway to the other, through whatever else stands on it."""
        ends = [(f"{name} {gangway} {side}", found.nodes[f"{name} {gangway} {side}"]) for side in MIRRORED for gangway in ("outer", "inner")]
        _strung(found, sorted((*ends, *more), key=lambda each: each[1][0]), CENTER)

    for side, way in MIRRORED.items():
        for gangway in ("inner", "outer"):
            def beside(radius: float) -> Point:
                if gangway == "inner":
                    return on_ring(*CENTER, radius, math.pi / 2 + way * AISLE_ANGLE)[:2]
                x, y = outer_gangway(radius)
                return way * x, y

            down = [(f"{gangway} {side} {letter}", beside(radius_of(row) - SEATWAY)) for row, letter in enumerate(LETTERS)]
            _strung(found, [(f"front {gangway} {side}", beside(front)), *down[:6], (f"cross {gangway} {side}", beside(CROSS)),
                            *down[6:], (f"rear {gangway} {side}", beside(REAR))])
    # Between the tables, and before row A, everybody joins at the place that is straight before the chair.
    chairs = [(name, place, int(row[1:]) > 5) for name, row, _, block, place in _others() if block == "tables"]
    lane = tables()[0].y + 2.75
    before = [(f"before {side}", (-way * 8.7, math.sqrt(front ** 2 - 8.7 ** 2) + CENTER[1])) for side, way in MIRRORED.items()]
    across("front", front, [*before, *((name, (place.x, math.sqrt(front ** 2 - place.x ** 2) + CENTER[1])) for name, place, is_behind in chairs if is_behind)])
    across("cross", CROSS)
    across("rear", REAR)
    between = [(name, (place.x, lane)) for name, place, is_behind in chairs if not is_behind]
    _strung(found, [("lane left", (-8.7, lane)), *sorted(between, key=lambda each: each[1][0]), ("lane right", (8.7, lane))])
    # Round behind the boxes. A door is reached from the point of the corridor that is nearest to it.
    stops = {f"hall {door.name}": CORRIDOR.nearest(*door.place[:2]) for door in doors() if door.name in "3456"}
    stops |= {f"Box {index}": CORRIDOR.nearest(*box_door(place)[:2]) for index, (_, place) in enumerate(box_places(), 1)}
    stops |= {"corridor left": CORRIDOR.point_at_length(0), "corridor right": CORRIDOR.point_at_length(CORRIDOR.length())}
    ordered = sorted(stops.items(), key=lambda each: each[1][2] if len(each[1]) > 3 else 0 if each[0].endswith("left") else CORRIDOR.length())
    found.nodes.update((name, tuple(place[:2])) for name, place in ordered)
    for (start, _), (end, _) in pairwise(ordered):
        a, b = (CORRIDOR.nearest(*found.nodes[name])[2] for name in (start, end))
        run = along(CORRIDOR, 2 + int((b - a) / 0.6), start=a, end=b)
        found.legs[frozenset((start, end))] = Leg(start, end, route.through([place[:2] for place in run]))
    for (side, way), (first, second, third) in zip(MIRRORED.items(), ("135", "246")):
        place = {door.name: door.place[:2] for door in doors()}
        stair = stairs()[0 if side == "left" else 1]
        turn = found.nodes[f"corridor {side}"][0], place[first][1]
        _strung(found, [(f"before {side}", found.nodes[f"before {side}"]), (f"lane {side}", (-way * 8.7, lane)), (f"corner {side}", (-way * 8.7, place[first][1])),
                        (f"hall {first}", turn), (f"door {first}", place[first])])
        _strung(found, [(f"corridor {side}", found.nodes[f"corridor {side}"]), (f"hall {first}", turn)])
        for gangway, door in ((f"cross outer {side}", second), (f"rear outer {side}", third)):
            _strung(found, [(name, found.nodes[name]) for name in (gangway, f"hall {door}")] + [(f"door {door}", place[door])])
        _strung(found, [(f"stair {side} X", stair.transform.apply(0, -0.4)), (f"stair {side} Y", stair.transform.apply(0, PITCH - 0.4)), (f"hall {third}", found.nodes[f"hall {third}"])])
    return found


@cache
def onward(shut: str = "") -> dict[str, tuple[float, str]]:
    """How far it is from every node to the nearest door that is open, and the node that comes next. No way leads through a door that is shut."""
    near = defaultdict(list)
    for leg in net().legs.values():
        for start, end in ((leg.start, leg.end), (leg.end, leg.start)):
            near[end].append((leg.line.length(), start))
    ahead, found = [(0.0, f"door {door.name}", "") for door in doors() if door.name != shut], {}
    while ahead:
        length, here, following = heapq.heappop(ahead)
        if here not in found:
            found[here] = length, following
            for more, before in near[here]:
                heapq.heappush(ahead, (length + more, before, here))
    return found


@cache
def comes_by(seat: Seat) -> tuple[Path, str]:
    """How one person comes out of the row to the first node, and which that is: along the row to the nearer gangway or stair, or out of the box."""
    here, letter = seat.place[:2], seat.row
    side = "left" if seat.place.x < 0 else "right"
    if seat.block == "tables":
        return route.through([here, net().nodes[seat.name]]), seat.name
    if seat.block == "boxes":
        place = box_places()[int(letter.removeprefix("Box ")) - 1][1]
        inside = place.transform.apply(0, 0.6 if seat.number < 3 else -0.3)
        return route.through([here, inside, box_door(place)[:2], net().nodes[letter]], corner_radius=0.3), letter
    if seat.block.startswith("balcony"):
        node, front = f"stair {side} {letter}", paths.displace(BALCONY, 0.4 if letter == "X" else 0.4 - PITCH)
        start, end = (front.nearest(*place)[2] for place in (here, net().nodes[node]))
        return route.through([here, *(place[:2] for place in along(front, 24, start=start, end=end))]), node
    letter = "F" if letter == "W" else letter
    node = min((f"{gangway} {side} {letter}" for gangway in ("inner", "outer")), key=lambda name: math.dist(net().nodes[name], here))
    radius, angle = math.dist(CENTER, net().nodes[node]), math.atan2(here[1] - CENTER[1], here[0] - CENTER[0])
    before = on_ring(*CENTER, radius, angle)[:2]
    # The step out of the chair is a leg of its own: ``around`` takes two stops for ones on a circle where they are nearly as far from the centre.
    line = route.through([here, before])
    line.extend(route.through([before, net().nodes[node]], around=CENTER))
    return line, node


class Way(NamedTuple):
    """What goes on from a node: how many people, to which node, and whether some of them come to it from their seats."""

    end: str
    people: int
    begins: bool


@cache
def flows(shut: str = "") -> dict[str, Way]:
    """Every node that anybody comes by. It is added up from the ways of the seats themselves, so a gangway carries more after each row."""
    people: Counter = Counter()
    started = set()
    for seat in seats().values():
        node = comes_by(seat)[1]
        started.add(node)
        while node:
            people[node] += 1
            node = onward(shut)[node][1]
    return {node: Way(onward(shut)[node][1], count, node in started) for node, count in people.items()}


def leg_line(start: str, end: str) -> Path:
    """A leg the way it is gone."""
    leg = net().legs[frozenset((start, end))]
    return leg.line if leg.start == start else leg.line.reversed()


def joined(lines: Sequence[Path], radius: float = 0.6) -> Path:
    """Lines that go on from one another as one, each turn rounded. ``corner_radius`` rounds the turn between two straight runs, and none into an arc."""
    made = Path()
    made.move_to(*lines[0].point_at_length(0)[:2])
    for before, line, after in zip((None, *lines), lines, (*lines[1:], None)):
        length = line.length()
        cut = min(radius, length / 2)
        start, end = cut if before else 0.0, length - (cut if after else 0.0)
        run = along(line, 2 + int((end - start) / 0.4), start=start, end=end)
        if before:
            made.quadratic_curve_to(*line.point_at_length(0)[:2], *run[0][:2])
        for place in run[1:]:
            made.line_to(*place[:2])
    return made


@cache
def runs(shut: str = "") -> list[tuple[Path, int]]:
    """The ways as lines, each with the people it carries: a line goes on until others join it."""
    ways = {node: way for node, way in flows(shut).items() if way.end}
    into = Counter(way.end for way in ways.values())
    found = []
    for start in ways:
        if ways[start].begins or into[start] != 1:
            stops = [start, ways[start].end]
            while stops[-1] in ways and not ways[stops[-1]].begins and into[stops[-1]] == 1:
                stops.append(ways[stops[-1]].end)
            found.append((joined([leg_line(*pair) for pair in pairwise(stops)]), ways[start].people))
    return found


def at_door(shut: str = "") -> dict[str, int]:
    ways = flows(shut)
    return {door.name: ways[f"door {door.name}"].people if f"door {door.name}" in ways else 0 for door in doors()}


def needed(people: int) -> float:
    """The width that so many people ask of a door or a way: so much for each, and never less than what one can be left with. A part of a centimetre is another centimetre."""
    return max(LEAST, math.ceil(100 * people * A_PERSON - 1e-6) / 100) if people else 0.0


@cache
def how_far(seat: Seat, shut: str = "") -> float:
    """Metres from the seat to the nearest door that is open."""
    line, node = comes_by(seat)
    return line.length() + onward(shut)[node][0]


@cache
def way_of(seat: Seat) -> tuple[Path, str]:
    """The way that one person walks, and the door it leads to."""
    line, node = comes_by(seat)
    lines = [*line.subpaths()]
    while onward()[node][1]:
        lines.append(leg_line(node, onward()[node][1]))
        node = onward()[node][1]
    return joined(lines), node.removeprefix("door ")


def stairs() -> list[Placement]:
    return [on_path(BALCONY, share) for share in ("30%", "70%")]
