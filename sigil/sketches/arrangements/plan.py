"""The head of the sheet: the plan of the house at thirty units to the metre, with its ways out and one ticket after another."""

import math
from collections import Counter
from collections.abc import Callable
from itertools import groupby

from sigil import Graphics, Path, kit, paths
from sigil.arrange import along, on_path, on_ring
from sigil.elements import Element, box, canvas, text
from sigil.events import PointerEvent
from sigil.signals import computed, signal

from arrangements import house
from arrangements.house import CENTER, CHAIR, DEPTH, FOCUS, OPENING, Seat
from arrangements.pen import (
    ASH, CELL, INK, MID, PALE, PAPER, ROSE, RULE, WARM, Map, arrow, chairs, crossed, filled, stroked, tagged, words,
)

WIDE, HIGH, METRE = 1360, 1186, 30
SHEET = Map(WIDE / 2, 8.5 * METRE, METRE)
#: The tickets that are looked up while nobody points, and the seconds for each.
TICKETS, HELD = ("Box 7.1", "X31", "F14", "T4.2", "C38", "K20"), 2.0


def tone(seat: Seat) -> str:
    return INK if seat.seen >= 0.95 else MID if seat.seen >= 0.6 else PALE


def wall_pieces() -> list[float]:
    """The wall as dashes, with a door between each and the next, as wide as the door is."""
    dashes, reached = [], 0.0
    for middle, width in sorted((house.WALL.nearest(*door.place[:2])[2], door.width) for door in house.doors() if door.name in "3456"):
        dashes += [middle - width / 2 - reached, width]
        reached = middle + width / 2
    return [*dashes, house.WALL.length() - reached, 1e-3]


def door_leaf(pen: Graphics, door: house.Door) -> None:
    """The two leaves of a door, open outward, and the arcs they swing through."""
    half = door.width / 2
    with pen.state():
        pen.apply(door.place.transform)
        for side in (-1, 1):
            stroked(pen, INK, 0.05)
            pen.line(0, side * half, half, side * half)
            stroked(pen, ASH, 0.03)
            pen.arc(0, side * half, half, half, *((-math.pi / 2, 0) if side > 0 else (0, math.pi / 2)))


def stage_house(pen: Graphics) -> None:
    filled(pen, CELL)
    pen.path(house.STAGE)
    stroked(pen, RULE, 0.03)
    for step in range(1, 11):
        pen.line(step - OPENING / 2, -DEPTH, step - OPENING / 2, 0)
    # The boards lie across the stage, and the walls are cut: what is cut is solid.
    filled(pen, INK)
    wall = house.WALL.point_at_length(0)
    for side in (-1, 1):
        pen.rect(side * OPENING / 2 if side > 0 else -21.0, -0.3, 21.0 - OPENING / 2, 0.3)
        pen.rect(side * 6.4 - 0.12, -DEPTH - 0.4, 0.24, DEPTH + 0.2)
        for top, bottom in ((0, 1.3 - 1.05 / 2), (1.3 + 1.05 / 2, wall[1] + 0.01)):
            pen.rect(-side * wall[0] - 0.15, top, 0.3, bottom - top)
    pen.rect(-6.4, -DEPTH - 0.4, 12.8, 0.24)


def box_walls(pen: Graphics) -> None:
    """Each box between two partitions, half way to its neighbours, with a rail in front and a wall behind."""
    x, y, across, down = house.HALL
    hall = Path.ellipse(x, y, across, down)
    part = hall.length() / house.BOXES
    front, back = Path.ellipse(x, y, across - 1.05, down - 1.05), Path.ellipse(x, y, across + 1.0, down + 1.0)
    for number, _ in house.box_places():
        edges = [on_path(hall, part * (number + side / 2)) for side in (-1, 1)]
        room = []
        for line, way in ((front, 1), (back, -1)):
            start, end = (line.nearest(edge.x, edge.y)[2] for edge in edges)
            # The path begins somewhere, and a box that stands across that place ends before it starts.
            room += [place[:2] for place in along(line, 7, start=start, end=start + (end - start) % line.length())][::way]
        filled(pen, PAPER)
        pen.polygon(room)
        stroked(pen, INK, 0.05)
        pen.polygon(room)
        stroked(pen, INK, 0.13)
        pen.polygon(room[7:], closed=False)


def balcony_floor(pen: Graphics) -> None:
    rail, back = paths.displace(house.BALCONY, 0.62), paths.displace(house.BALCONY, -1.5)
    for _, low, high in house.balcony_runs():
        floor = [place[:2] for line, start, end in ((rail, low, high), (back, high, low))
                 for place in along(line, 40, start=f"{100 * start}%", end=f"{100 * end}%")]
        filled(pen, "#ebe7dd")
        pen.polygon(floor)
    # What lies above the floor that is cut is dashed.
    stroked(pen, INK, 0.05, (0.36, 0.2))
    pen.path(rail)
    for place in house.stairs():
        with pen.state():
            pen.apply(place.transform)
            stroked(pen, ASH, 0.035)
            for tread in range(7):
                pen.line(-house.STAIRS / 2 + 0.1, 0.05 - 0.24 * tread, house.STAIRS / 2 - 0.1, 0.05 - 0.24 * tread)


def ways_out(pen: Graphics) -> None:
    """Every way as wide as the people it carries, five millimetres for each. One layer is faded, so that where two meet none is darker."""
    with pen.layer(opacity=0.26):
        for line, people in house.runs(house.ways()):
            stroked(pen, INK, house.needed(people), cap="round")
            pen.path(line)


def ways_said(pen: Graphics) -> None:
    """The line of each way, a dot and a number where people gather, and a number beside each leg that is of more than one of them."""
    for line, _ in house.runs(house.ways()):
        stroked(pen, INK, 1)
        pen.path(SHEET.path(line))
    for door in house.doors():
        tip = door.place.transform.apply(-0.55, 0), door.place.transform.apply(0.75, 0)
        arrow(pen, Path.line(*SHEET.at(*tip[0]), *SHEET.at(*tip[1])), size=11)
    gathered: Counter = Counter()
    for way in house.ways():
        gathered[way.stops[0]] += way.people
    for node, people in gathered.items():
        x, y = SHEET.at(*house.NODES[node])
        filled(pen, INK)
        pen.circle(x, y, 2.5)
        # Over the dot, or beside it where a line goes up from there or a wall is near.
        way = {"tables": 1, "stair": 1, "corridor middle": -1, "corridor front": -1}.get(node.rsplit(" ", 1)[0], 0)
        words(pen, people, x + math.copysign(16, x - SHEET.x) * way, y + (0 if way else -11), 10, INK, 700, "center", "middle")
    for leg, people in house.carried(house.ways()):
        if leg.start.startswith(("rear end", "stair", "cross end")) and people > max(gathered[leg.start], 60):
            place = on_path(leg.line, "50%")
            aside = house.needed(people) / 2 + 0.42
            beside = min((place.transform.apply(0, way * aside) for way in (-1, 1)), key=lambda at: at[1])
            words(pen, people, *SHEET.at(*beside), 10, INK, 700, "center", "middle")


def rows_said(pen: Graphics) -> None:
    """The letter of a row at both of its ends, and in every fifth chair and each beside an aisle its number."""
    by_row = groupby((seat for seat in house.seats().values() if seat.row in house.LETTERS or seat.row in "XY"), key=lambda seat: seat.row)
    for letter, seats in by_row:
        seats = list(seats)
        for seat, side in ((seats[0], -1), (seats[-1], 1)):
            if letter in "XY":
                place = on_path(paths.displace(house.BALCONY, -0.95 if letter == "Y" else 0), 0 if side < 0 else "100%")
                x, y = SHEET.at(place.x, place.y - 0.3)
            else:
                radius = math.dist(CENTER, seat.place[:2])
                angle = math.atan2(seat.place.y - CENTER[1], seat.place.x - CENTER[0]) - side * 0.62 / radius
                x, y = SHEET.at(*on_ring(*CENTER, radius, angle)[:2])
            words(pen, letter, x, y, 10, INK, 700, "center", "middle")
        ends = {seat.name for before, seat in zip([None, *seats], seats) if before is None or before.number != seat.number - 1 or before.block != seat.block}
        ends |= {before.name for before, seat in zip(seats, [*seats[1:], None]) if seat is None or before.number != seat.number - 1 or before.block != seat.block}
        for seat in seats:
            if seat.name in ends or seat.number % 5 == 0:
                x, y = SHEET.at(*seat.place.transform.apply(0.04, 0))
                words(pen, seat.number, x, y, 6.6, PAPER, 700, "center", "middle")


def plan(pen: Graphics) -> None:
    seats, worst = house.seats(), house.worst()
    with pen.state():
        pen.apply(SHEET.transform)
        stage_house(pen)
        filled(pen, ROSE)
        pen.path(house.seen_from(worst.place))
        stroked(pen, INK, 0.05, (0.2, 0.12))
        pen.line(-OPENING / 2, -0.62, OPENING / 2, -0.62)
        balcony_floor(pen)
        stroked(pen, INK, 0.3, wall_pieces())
        pen.path(house.WALL)
        for door in house.doors():
            door_leaf(pen, door)
        box_walls(pen)
        for cell in house.tables():
            stroked(pen, INK, 0.05)
            pen.circle(cell.center.x, cell.center.y - 0.1, 0.5)
        # The desk where three rows leave their numbers unused.
        gone = [on_ring(*CENTER, house.radius_of(row), "90deg") for row in (7, 8)]
        stroked(pen, INK, 0.05)
        pen.rect(-1.35, gone[0].y - 0.42, 2.7, gone[1].y - gone[0].y + 0.84)
        ways_out(pen)
    for color in (PALE, MID, INK):
        chairs(pen, [SHEET.place(seat.place) for seat in seats.values() if tone(seat) == color], 0.52 * METRE, color)
    ways_said(pen)
    rows_said(pen)
    said(pen, worst)


def said(pen: Graphics, worst: Seat) -> None:
    x, y = SHEET.at(*worst.place[:2])
    stroked(pen, WARM, 1)
    for side in (-1, 1):
        edge = SHEET.at(side * OPENING / 2, 0)
        far = (house.DEPTH + worst.place.y) / worst.place.y
        end = SHEET.at(worst.place.x + (side * OPENING / 2 - worst.place.x) * far, -house.DEPTH) if side < 0 else edge
        pen.line(x, y, *(end if side > 0 else edge))
        if side < 0:
            pen.line(*edge, *SHEET.at(OPENING / 2, worst.place.y * (1 - (OPENING / 2 - worst.place.x) / (-OPENING / 2 - worst.place.x))))
    chairs(pen, [SHEET.place(worst.place)], 0.52 * METRE, WARM)
    stroked(pen, WARM, 1.5)
    pen.circle(x, y, 13)
    words(pen, worst.name, x - 17, y + 4, 11, WARM, 700, "right")
    for (across, down), what in ((CENTER, "the rows are struck from here"), (FOCUS, "every chair is turned to this point")):
        px, py = SHEET.at(across, down)
        crossed(pen, px, py)
        words(pen, what, px - 10, py + 3.5, 10.5, INK, align="right")
    words(pen, "STAGE", *SHEET.at(-5.2, -6.45), 10.5, INK, 700)
    words(pen, "iron", *SHEET.at(5.3, -0.75), 9.5, ASH, align="right")
    words(pen, "the balcony lies above: what is over the cut is dashed", *SHEET.at(0, 29.15), 9.5, ASH, align="center")
    words(pen, "sound", *SHEET.at(0, 18.35), 9.5, ASH, align="center")
    for door in house.doors():
        px, py = SHEET.at(*door.place.transform.apply(1.12, 0))
        tagged(pen, door.name, px, py - 1)
        words(pen, f"{door.width:.2f} m", px, py + 17, 9.5, ASH, align="center")
    # A length to measure by.
    left, top = SHEET.at(17.6, 29.4)
    stroked(pen, INK, 1)
    pen.line(left, top, left + 5 * METRE, top)
    for step in range(6):
        pen.line(left + step * METRE, top - (5 if step % 5 == 0 else 3), left + step * METRE, top)
    words(pen, "0", left, top + 13, 9.5, ASH, align="center")
    words(pen, "5 m", left + 5 * METRE, top + 13, 9.5, ASH, align="center")


def figures() -> Element:
    """The parts of the house, counted and measured seat by seat."""
    parts = {"Stalls": ("front", "rear"), "Tables": ("tables",), "Boxes": ("boxes",), "Balcony": ("balcony",)}
    rows, everyone = [], [*house.seats().values()]
    for name, begins in (*parts.items(), ("All", ("",))):
        held = [seat for seat in everyone if seat.block.startswith(begins)]
        rows.append((name, len(held), f"{min(seat.seen for seat in held):.0%}", f"{max(seat.far for seat in held):.1f}",
                     f"{max(house.way_of(seat)[1] for seat in held):.1f}"))
    return kit.table(rows, heads=("", "seats", "worst seen", "furthest from the stage, m", "way to a door, m"), grid_template_columns="1fr 44px 58px 88px 72px")


def head(time: Callable[[], float]) -> Element:
    """The plan with what is laid over it: a ticket, looked up by its name, or the chair under the pointer."""
    seats = house.seats()
    pointed = signal("")

    def asked() -> Seat:
        return seats[pointed() or TICKETS[int(time() / HELD) % len(TICKETS)]]

    shown = computed(lambda: asked().name)

    def found(pen: Graphics) -> None:
        seat = seats[shown()]
        line, _ = house.way_of(seat)
        place = SHEET.place(seat.place)
        for sub in SHEET.path(line).subpaths():
            stroked(pen, PAPER, 5, cap="round")
            pen.path(sub)
        for sub in SHEET.path(line).subpaths():
            stroked(pen, WARM, 2.2, cap="round")
            pen.path(sub)
        chairs(pen, [place], 0.52 * METRE, WARM)
        stroked(pen, WARM, 2)
        pen.circle(place.x, place.y, 11)

    over = canvas(found, position="absolute", inset=0)
    ground = canvas(plan, position="absolute", inset=0)

    def nearest(event: PointerEvent) -> None:
        x, y = whole.to_local(event.x, event.y)
        x, y = (x - SHEET.x) / METRE, (y - SHEET.y) / METRE
        seat = min(seats.values(), key=lambda seat: math.hypot(seat.place.x - x, seat.place.y - y))
        pointed.set(seat.name if math.hypot(seat.place.x - x, seat.place.y - y) < CHAIR else "")

    def ticket(line: Callable[[Seat], str], **declared: object) -> Element:
        return text(computed(lambda: line(seats[shown()])), **declared)

    worst = house.worst()
    card = box(
        text("A ticket, looked up by its name", classes="eyebrow"),
        ticket(lambda seat: seat.name, font_size=46, font_weight=700, letter_spacing="-0.03em", line_height=1, color=WARM),
        ticket(lambda seat: f"sees {seat.seen:.0%} of the stage from {seat.far:.1f} m"),
        ticket(lambda seat: f"{house.way_of(seat)[1]:.1f} m to the door"),
        text("Point at any chair for its own.", classes="caption"),
        position="absolute", left=0, bottom=-8, width=210, gap=4, border_width=(1, 0, 0, 0), border_color=INK, padding=(8, 0, 0, 0))
    whole = box(
        ground, over,
        box(kit.numeral(f"{worst.seen:.0%}", caption=f"of the stage is all that {worst.name} sees, the worst of {len(seats)} seats", font_size=150), position="absolute", left=0, top=0, width=390),
        box(figures(), position="absolute", right=0, top=0, width=400),
        card,
        kit.legend([(INK, "sees 95% of the stage or more"), (MID, "60% or more"), (PALE, "less")], position="absolute", right=0, bottom=74),
        on_pointer_move=nearest, on_pointer_leave=lambda: pointed.set(""),
        position="relative", width=WIDE, height=HIGH, flex_shrink=0)
    return whole
