"""The way out alone, once with each door shut, and what that asks of the doors that are left."""

from collections import Counter
from collections.abc import Callable

from sigil import Graphics, Path, kit
from sigil.elements import Element, canvas, row, text

from arrangements import house
from arrangements.pen import ASH, CELL, INK, PAPER, WARM, Map, filled, stroked, words
from arrangements.plan import ways_out

SHEET = Map(220, 13, 9.3)
CLEAR = 0.45                                    # metres that are left between two rows: 0.95 less the depth of a chair whose seat is up
ALLOWED = 22                                    # how many may sit in a row with a gangway at both its ends where that is 0.4 m or more


def plan(shut: str) -> Callable[[Graphics], None]:
    at_door = house.at_door(shut)

    def draw(pen: Graphics) -> None:
        with pen.state():
            pen.apply(SHEET.transform)
            filled(pen, "#cfc9ba")
            pen.instances(Path.circle(0, 0, 0.17), [seat.place[:2] for seat in house.seats().values()])
            stroked(pen, INK, 0.3)
            wall = house.WALL
            left, right = (wall.point_at_length(length)[:2] for length in (0, wall.length()))
            pen.path(wall)
            pen.polygon([left, (left[0], -0.15), (-house.OPENING / 2, -0.15)], closed=False)
            pen.polygon([right, (right[0], -0.15), (house.OPENING / 2, -0.15)], closed=False)
            pen.path(house.FRONT)
            ways_out(pen, shut, "#beb7a5", INK, least=0.1)
        for door in house.doors():
            people = at_door[door.name]
            narrow = house.needed(people) > door.width
            x, y = SHEET.at(*door.place[:2])
            if door.name == shut:
                filled(pen, CELL)
                pen.circle(x, y, 11)
                stroked(pen, WARM, 3.5)
                pen.line(x - 7, y - 7, x + 7, y + 7)
                pen.line(x - 7, y + 7, x + 7, y - 7)
                continue
            filled(pen, WARM if narrow else INK)
            pen.circle(x, y, 9)
            words(pen, door.name, x, y + 0.5, 10, PAPER, 700, "center", "middle")
            color, needs = WARM if narrow else INK, (f"needs {house.needed(people):.2f}", f"has {door.width:.2f} m") if narrow else ()
            if door.name in "56":
                # Outside the wall, and below the door.
                align, x = ("right", x - 14) if x < SHEET.x else ("left", x + 14)
                lines = [(people, y + 9), *zip(needs, (y + 23, y + 36))]
            else:
                align, x = ("left", x + 14) if x < SHEET.x else ("right", x - 14)
                first = y + 18 if door.name in "12" else y - 9
                lines = [*zip(needs, (first - 13, first)), (people, first - 27 if narrow else first)]
            for said, at in lines:
                words(pen, said, x, at, 12 if said == people else 10, color, 700, align)

    return draw


def _narrow(shut: str) -> list[str]:
    found = house.at_door(shut)
    return [door.name for door in house.doors() if house.needed(found[door.name]) > door.width]


def plans() -> Element:
    def said(shut: str) -> str:
        narrow, far = _narrow(shut), [house.how_far(seat, shut) for seat in house.seats().values()]
        beyond = sum(each > house.FURTHEST for each in far)
        return (f"Door {narrow[0]} is too narrow for what comes to it. " if narrow else "The doors that are left are wide enough. ") + \
            f"The longest way is {max(far):.1f} m, " + (f"and {beyond} people have more than {house.FURTHEST:.0f}." if beyond else f"within {house.FURTHEST:.0f}.")

    return kit.comparison(*(kit.figure(kit.well(plan(door.name), height=304), label=f"Door {door.name} is shut", caption=said(door.name)) for door in house.doors()), columns=3, row_gap=18)


def _bar(built: float, most: float) -> Element:
    """What a door is asked for at most, and a tick where its own width ends."""
    def draw(pen: Graphics) -> None:
        across = pen.width / 1.8
        filled(pen, INK)
        pen.rect(0, 5, min(built, most) * across, 6)
        filled(pen, WARM)
        pen.rect(built * across, 5, max(0.0, most - built) * across, 6)
        filled(pen, INK)
        pen.rect(built * across - 0.75, 0, 1.5, 16)

    return canvas(draw, height=16, flex_grow=1)


def table() -> Element:
    everyday, rows, spare = house.at_door(), [], []
    for door in house.doors():
        most, when = max((house.at_door(other.name)[door.name], other.name) for other in house.doors() if other is not door)
        name = row(text(f"Door {door.name}", width=48), _bar(door.width, house.needed(most)), gap=10, align_items="center")
        spare.append(door.width - house.needed(most))
        people = everyday[door.name]
        rows.append((name, f"{door.width:.2f}", people, f"{house.needed(people):.2f}", most, when, f"{house.needed(most):.2f}", f"{spare[-1]:+.2f}"))
    return kit.table(rows, heads=("", "built, m", "people", "asks for, m", "at most", "with door … shut", "asks for, m", "to spare, m"), marked=spare.index(min(spare)))


def longest_row() -> int:
    """The most that sit side by side between two gangways."""
    return max(Counter((seat.row, seat.block) for seat in house.seats().values() if seat.row in house.LETTERS).values())


def seatway() -> Element:
    longest = longest_row()

    def draw(pen: Graphics) -> None:
        unit, x, y = 150, 44, 134
        stroked(pen, INK, 2)
        pen.line(0, y, pen.width, y)
        filled(pen, INK)
        for step in range(3):
            # A chair from the side, looking to the left: its back leans away, and its seat is tipped up against it.
            hinge = x + step * house.PITCH * unit
            pen.polygon([(hinge - 2, y - 66), (hinge + 7, y - 66), (hinge + 43, y - 126), (hinge + 34, y - 126)])
            pen.polygon([(hinge - 14, y - 64), (hinge - 4, y - 64), (hinge - 6, y - 110), (hinge - 16, y - 110)])
            pen.rect(hinge - 32, y - 92, 52, 5)
            pen.rect(hinge - 3, y - 66, 6, 66)
            pen.rect(hinge - 16, y - 4, 34, 4)
        first, second = x + 43, x + 43 + CLEAR * unit
        for step in range(2):
            a, b = first + step * house.PITCH * unit, second + step * house.PITCH * unit
            stroked(pen, WARM, 1)
            pen.line(a, y - 40, b, y - 40)
            for edge in (a, b):
                pen.line(edge, y - 126, edge, y - 34)
            words(pen, f"{CLEAR:.2f}", (a + b) / 2, y - 47, 11, WARM, 700, "center")
        stroked(pen, ASH, 1)
        pen.line(x, y + 12, x + house.PITCH * unit, y + 12)
        for edge in (x, x + house.PITCH * unit):
            pen.line(edge, y + 7, edge, y + 17)
        words(pen, f"{house.PITCH:.2f} m from row to row", x + house.PITCH * unit + 10, y + 16, 11, ASH)

    return kit.figure(kit.well(canvas(draw, flex_grow=1, align_self="stretch"), height=168), label="The way along a row",
                      caption=f"What is left between two rows says how many may sit between gangways. {CLEAR:.2f} m allows {ALLOWED}, and the longest here is {longest}.")
