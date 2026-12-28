"""The head of the sheet: the plan of the house at thirty units to the metre, with its ways out and one ticket after another."""

import math
from collections.abc import Callable
from itertools import groupby

from sigil import Graphics, Path, kit, paths
from sigil.arrange import along, on_path, on_ring
from sigil.elements import Element, box, canvas, text
from sigil.events import PointerEvent
from sigil.signals import computed, signal

from arrangements import house
from arrangements.house import A_PERSON, CENTER, CHAIR, DEPTH, FOCUS, FURTHEST, OPENING, Seat
from arrangements.pen import (
    ASH, CELL, CLEAR, FLOW, INK, MID, PALE, PAPER, ROSE, RULE, WARM, Map, arrow, chairs, crossed, filled, stroked, tagged, words,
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
    pen.path(house.FRONT)
    stroked(pen, INK, 0.05)
    pen.path(house.FRONT)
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
        # The wall behind is in two pieces, with the door of the box between them.
        behind = Path.polygon(room[7:], closed=False)
        stroked(pen, INK, 0.13, ((behind.length() - 0.8) / 2, 0.8))
        pen.path(behind)
    for _, place in house.box_places():
        with pen.state():
            pen.apply(house.box_door(place).transform)
            stroked(pen, INK, 0.05)
            pen.line(0, -0.4, 0.8, -0.4)
            stroked(pen, ASH, 0.03)
            pen.arc(0, -0.4, 0.8, 0.8, 0, math.pi / 2)


def balcony_floor(pen: Graphics) -> None:
    """The floor over whatever goes by under it, which is seen through it, and a stair at each of its two gaps."""
    rail, back = paths.displace(house.BALCONY, 0.62), paths.displace(house.BALCONY, -1.5)
    with pen.layer(opacity=0.72):
        for _, low, high in house.balcony_runs():
            filled(pen, "#ebe7dd")
            pen.polygon([place[:2] for line, start, end in ((rail, low, high), (back, high, low)) for place in along(line, 40, start=f"{100 * start}%", end=f"{100 * end}%")])
    # What lies above the floor that is cut is dashed.
    stroked(pen, INK, 0.05, (0.36, 0.2))
    pen.path(rail)
    for place in house.stairs():
        with pen.state():
            pen.apply(place.transform)
            stroked(pen, ASH, 0.035)
            for tread in range(7):
                pen.line(-house.STAIRS / 2 + 0.05, 0.24 * tread, house.STAIRS / 2 - 0.05, 0.24 * tread)


def ways_out(pen: Graphics, shut: str = "", clear: str = CLEAR, flow: str = FLOW, least: float = 0.0) -> None:
    """Every way as wide as it has to be, and within that what goes along it, five millimetres for each."""
    lines = house.runs(shut)
    for color, wide in ((clear, house.needed), (flow, lambda people: max(least, people * A_PERSON))):
        for line, people in lines:
            stroked(pen, color, wide(people), cap="round")
            pen.path(line)


#: The legs that have their people said, by the node they begin at: how far along each, and how far to one side in metres. What is wide has it within.
FIGURES = {"outer {} E": (0.4, 0.36), "cross inner {}": (0.5, -0.41), "cross outer {}": (0.33, 0.8), "rear inner {}": (0.5, -0.36), "rear outer {}": (0.35, 0.4),
           "stair {} Y": (0.2, 0.0), "corner {}": (0.4, 0.34), "before {}": (0.5, 0.33)}


def ways_said(pen: Graphics) -> None:
    """How many go by a leg, within what is kept clear for them, and an arrow through each door."""
    for door in house.doors():
        tip = door.place.transform.apply(-0.55, 0), door.place.transform.apply(0.75, 0)
        arrow(pen, Path.line(*SHEET.at(*tip[0]), *SHEET.at(*tip[1])), size=11)
    flows = house.flows()
    for name, (share, aside) in FIGURES.items():
        for side, way in house.MIRRORED.items():
            node = name.format(side)
            if node in flows:
                people, line = flows[node].people, house.leg_line(node, flows[node].end)
                place = on_path(line, share * line.length())
                words(pen, people, *SHEET.at(*place.transform.apply(0, way * aside)), 10, INK if aside else PAPER, 700, "center", "middle")


def rows_said(pen: Graphics) -> None:
    """The name of each chair beside a gangway, and in every fifth of the others its number."""
    by_row = groupby((seat for seat in house.seats().values() if seat.row in house.LETTERS or seat.row in "XY"), key=lambda seat: seat.row)
    for _, seats in by_row:
        seats = list(seats)
        for before, seat, after in zip([None, *seats], seats, [*seats[1:], None]):
            is_end = any(next_to is None or abs(next_to.number - seat.number) != 1 or next_to.block != seat.block for next_to in (before, after))
            if is_end or seat.number % 5 == 0:
                x, y = SHEET.at(*seat.place.transform.apply(0.04, 0))
                said = seat.name if is_end else seat.number
                words(pen, said, x, y, 6.6 if len(str(said)) < 4 else 5.4, INK if tone(seat) == PALE else PAPER, 700, "center", "middle")


def places_for_wheelchairs(pen: Graphics) -> None:
    wide, deep = house.WHEELCHAIR
    for place in house.wheelchairs():
        with pen.state():
            pen.apply(place.transform)
            filled(pen, PAPER)
            pen.rect(-deep / 2, -wide / 2, deep, wide)
            stroked(pen, INK, 0.06)
            pen.rect(-deep / 2, -wide / 2, deep, wide)
            # A wheelchair from above: a seat and its back between two wheels.
            pen.rect(-0.2, -0.22, 0.44, 0.44)
            stroked(pen, INK, 0.1)
            pen.line(-0.27, -0.24, -0.27, 0.24)
            for side in (-1, 1):
                pen.line(-0.36, 0.33 * side, 0.26, 0.33 * side)


def plan(pen: Graphics) -> None:
    seats, worst = house.seats(), house.worst()

    def seated(is_above: bool) -> None:
        for color in (PALE, MID, INK):
            chairs(pen, [SHEET.place(seat.place) for seat in seats.values() if tone(seat) == color and seat.row != "W" and (seat.row in "XY") == is_above], 0.52 * METRE, color)

    with pen.state():
        pen.apply(SHEET.transform)
        stage_house(pen)
        filled(pen, ROSE)
        pen.path(house.seen_from(worst.place))
        stroked(pen, INK, 0.05, (0.2, 0.12))
        pen.line(-OPENING / 2, -0.62, OPENING / 2, -0.62)
        ways_out(pen, least=1 / METRE)
        stroked(pen, INK, 0.3, wall_pieces())
        pen.path(house.WALL)
        for door in house.doors():
            door_leaf(pen, door)
        box_walls(pen)
        places_for_wheelchairs(pen)
        for cell in house.tables():
            stroked(pen, INK, 0.05)
            pen.circle(*house.table_in(cell), 0.5)
        # The desk where three rows leave their numbers unused.
        gone = [on_ring(*CENTER, house.radius_of(row), "90deg") for row in (7, 8)]
        stroked(pen, INK, 0.05)
        pen.rect(-house.DESK / 2, gone[0].y - 0.42, house.DESK, gone[1].y - gone[0].y + 0.84)
    seated(False)
    with pen.state():
        pen.apply(SHEET.transform)
        balcony_floor(pen)
    seated(True)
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
    words(pen, "the balcony lies above: what is over the cut is dashed", *SHEET.at(0, 30.8), 9.5, ASH, align="center")
    words(pen, "sound", *SHEET.at(0, 18.35), 9.5, ASH, align="center")
    first, second = (SHEET.place(place) for place in house.wheelchairs())
    with pen.state():
        # Along the back of the two, as they stand.
        pen.translate((first.x + second.x) / 2, (first.y + second.y) / 2)
        pen.rotate(first.angle + math.pi / 2)
        words(pen, "wheelchairs", 0, 31, 9, INK, align="center")
    people = house.at_door()
    for door in house.doors():
        px, py = SHEET.at(*door.place.transform.apply(1.12, 0))
        tagged(pen, door.name, px, py - 1)
        words(pen, people[door.name], px, py + 19, 11, INK, 700, align="center")
        words(pen, f"{door.width:.2f} m", px, py + 31, 9.5, ASH, align="center")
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
                     f"{max(house.how_far(seat) for seat in held):.1f}"))
    return box(kit.table(rows, heads=("", "places", "worst seen", "furthest from the stage, m", "longest way to a door, m"), grid_template_columns="1fr 44px 58px 88px 78px"),
               text(f"A way is measured from the chair. No more than {FURTHEST:.0f} m is allowed here.", classes="caption"), gap=8)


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
        for color, width in ((PAPER, 5), (WARM, 2.2)):
            stroked(pen, color, width, cap="round")
            pen.path(SHEET.path(line))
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
        ticket(lambda seat: f"{house.how_far(seat):.1f} m to door {house.way_of(seat)[1]}"),
        text("Point at any chair for its own.", classes="caption"),
        position="absolute", left=0, bottom=-8, width=190, gap=4, white_space="nowrap", border_width=(1, 0, 0, 0), border_color=INK, padding=(8, 0, 0, 0))
    whole = box(
        ground, over,
        box(kit.numeral(f"{worst.seen:.0%}", caption=f"of the stage is all that {worst.name} sees, the worst of {len(seats)} places", font_size=150), position="absolute", left=0, top=0, width=390),
        box(figures(), position="absolute", right=0, top=0, width=400),
        card,
        kit.legend([(INK, "sees 95% of the stage or more"), (MID, "60% or more"), (PALE, "less"), (FLOW, "on their way, 5 mm each"), (CLEAR, f"kept clear, {house.LEAST} m or more")],
                   position="absolute", left=1166, bottom=62),
        on_pointer_move=nearest, on_pointer_leave=lambda: pointed.set(""),
        position="relative", width=WIDE, height=HIGH, flex_shrink=0)
    return whole
