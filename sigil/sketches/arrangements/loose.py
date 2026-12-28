"""Where a thing stands once it has been moved off the place it was dealt: pushed together, shaken, cut to a lattice, dropped to a rhythm, raised on a slope."""

import math
from collections.abc import Callable
from random import Random

from sigil import Graphics, Path, kit
from sigil import text as typesetting
from sigil.arrange import cells, on_path
from sigil.elements import Element

from arrangements import house
from arrangements.pen import ASH, INK, MID, PAPER, SKY, WARM, chairs, filled, stroked, words

HIGH = 262
SHAKE, SEED = 0.34, 11                          # how far a chair strays at most, as a share of its cell, and which shaking it is
STEP = 34                                       # the rhythm the lines of the bill stand on
CLEAR = 0.12                                    # metres that a line of sight passes over the head in front: chosen for this house
EYE, BOARDS = 1.2, 1.0                          # how high an eye is over its floor, and the stage over the floor of the house


def pushed(pen: Graphics) -> None:
    """Four tables of 1.8 m by 0.8, 0.9 m apart, and two of them in each row pushed together."""
    unit = 37
    rooms = cells(37, 66, 9.9 * unit, 4.1 * unit, columns=4, rows=2, column_gap=0.9 * unit, row_gap=2.5 * unit)
    joined = rooms[1].union(rooms[2]), rooms[6].union(rooms[7])
    lone = [rooms[index] for index in (0, 3, 4, 5)]
    for room in [*lone, *joined]:
        is_joined = room in joined
        filled(pen, INK)
        pen.rect(*room)
        seats = int(room.width / unit / 0.6 + 1e-6)
        for side in (-1, 1):
            row = cells(room.x, room.center.y + side * (room.height / 2 + 13), room.width, 0, columns=seats)
            chairs(pen, [house.facing(place.center, (place.center.x, room.center.y)) for place in row], 17, INK)
        words(pen, f"{room.width / unit:.1f}", room.center.x, room.center.y, 13 if is_joined else 11, PAPER, 700, "center", "middle")
    for left, right in ((rooms[1], rooms[2]), (rooms[6], rooms[7])):
        stroked(pen, WARM, 1)
        pen.rect(left.x + left.width, left.y, right.x - left.x - left.width, left.height)
        words(pen, f"+{(right.x - left.x - left.width) / unit:.1f}", (left.x + left.width + right.x) / 2, left.y - 32, 13, WARM, 700, "center")


def shaken(pen: Graphics) -> None:
    """Thirty-five chairs, each tied to where it belongs. The seed says which way they lie, so it is the same way every time."""
    lot = Random(SEED)
    unit = 50
    rooms = cells(45, 16, 350, 230, columns=7, rows=5)
    belongs = [room.center for room in rooms]
    stands = [place._replace(x=place.x + lot.uniform(-SHAKE, SHAKE) * rooms[0].width, y=place.y + lot.uniform(-SHAKE, SHAKE) * rooms[0].height,
                             angle=-math.pi / 2 + lot.uniform(-0.7, 0.7)) for place in belongs]
    far = [math.dist(a[:2], b[:2]) for a, b in zip(belongs, stands)]
    worst = far.index(max(far))
    for room in rooms:
        stroked(pen, SKY, 1)
        x, y, _ = room.center
        pen.rect(x - 11, y - 11, 22, 22)
    chairs(pen, [place for index, place in enumerate(stands) if index != worst], 22)
    chairs(pen, [stands[worst]], 22, WARM)
    for index, (a, b) in enumerate(zip(belongs, stands)):
        stroked(pen, WARM if index == worst else PAPER, 2 if index == worst else 1)
        pen.line(a.x, a.y, b.x, b.y)
    words(pen, f"{100 * far[worst] / unit:.0f} cm", stands[worst].x + 16, stands[worst].y + 4, 14, WARM, 700)


def stepped(pen: Graphics) -> None:
    """The bowed front of a stage, built of platforms half a metre wide that come only in half metres."""
    unit, step, left, top = 36, 0.5, 40, 34
    wide = 10.0

    def bow(x: float) -> float:
        """How far the front should stand out, x metres from the left."""
        return 0.6 + 4.2 * math.sqrt(max(0.0, 1 - ((x - wide / 2) / (wide / 2 + 0.3)) ** 2))

    middles = [step * (index + 0.5) for index in range(int(wide / step))]
    # Half goes up, always. ``round`` takes a half to the even number, and two platforms as far out would come to different steps.
    built = [step * math.floor(bow(x) / step + 0.5) for x in middles]
    misses = [abs(bow(x) - depth) for x, depth in zip(middles, built)]
    for x, depth in zip(middles, built):
        filled(pen, MID)
        for number in range(round(depth / step)):
            pen.rect(left + (x - step / 2) * unit + 0.5, top + number * step * unit + 0.5, step * unit - 1, step * unit - 1)
    stroked(pen, INK, 2)
    pen.path(Path.polygon([(left + x / 20 * unit, top + bow(x / 20) * unit) for x in range(int(wide * 20) + 1)], closed=False))
    worst = misses.index(max(misses))
    x = left + middles[worst] * unit
    ends = sorted((top + bow(middles[worst]) * unit, top + built[worst] * unit))
    filled(pen, WARM)
    pen.rect(x - step * unit / 2, ends[0], step * unit, ends[1] - ends[0])
    words(pen, f"{100 * misses[worst]:.0f} cm", x, ends[1] + 17, 14, WARM, 700, "center")
    stroked(pen, INK, 3)
    pen.line(left - 14, top, left + wide * unit + 14, top)
    words(pen, "setting line", left - 14, top - 9, 10.5, ASH)


def bill(pen: Graphics) -> None:
    """A line in either size drops from where the one before leaves it until its baseline is on the next line of the rhythm."""
    left, top = 58, 18
    said = (("The Winter", 44, INK), ("in five acts, with one interval", 17, INK), ("Guest", 44, INK), ("doors at a quarter to seven", 17, INK))
    used, flow, dropped = [], 0.0, []
    for line, size, _ in said:
        measured = typesetting.layout(line, font_family=kit.SANS, font_size=size, font_weight=700 if size > 20 else 400)
        used.append(STEP * math.ceil((flow + measured.baseline) / STEP))
        dropped.append((flow + measured.baseline, used[-1]))
        flow = used[-1] - measured.baseline + measured.height
    for index in range(1, 7):
        y = index * STEP
        stroked(pen, WARM if y in used else SKY, 1.5 if y in used else 1)
        pen.line(left, top + y, pen.width - 24, top + y)
        words(pen, y, left - 12, top + y + 4, 11, WARM if y in used else ASH, 700 if y in used else 400, "right")
    for (line, size, color), baseline, (before, after) in zip(said, used, dropped):
        words(pen, line, left, top + baseline, size, color, 700 if size > 20 else 400)
        x = pen.width - 40
        filled(pen, WARM)
        pen.rect(x, top + before, 3, after - before)
        words(pen, f"{after - before:.0f}", x - 6, top + after - 4, 11, WARM, 700, "right")


# The floor of the stalls, from the side.


def rake() -> tuple[list[float], list[float], list[float]]:
    """How far each row is from the edge of the stage, how high its eyes are over the boards, and how high on one even slope.

    A line from the edge of the stage to an eye passes over the head in front by the same height for every row.
    """
    far = [house.radius_of(row) + house.CENTER[1] for row in range(len(house.LETTERS))]
    high = [EYE - BOARDS]
    for near, next_far in zip(far, far[1:]):
        high.append((high[-1] + CLEAR) * next_far / near)
    slope = Path.line(far[0], -high[0], far[-1], -high[-1])
    return far, high, [-on_path(slope, slope.length() * (each - far[0]) / (far[-1] - far[0])).y for each in far]


def section(pen: Graphics) -> None:
    unit, x0, y0 = 42, 26, 156
    far, high, even = rake()

    def at(distance: float, height: float) -> tuple[float, float]:
        return x0 + distance * unit, y0 - height * unit

    over = [None] + [height * near / distance - before for near, distance, before, height in zip(far, far[1:], even, even[1:])]
    filled(pen, INK)
    pen.rect(0, at(0, 0)[1], x0, BOARDS * unit)
    stroked(pen, INK, 2)
    pen.line(0, at(0, -BOARDS)[1], at(far[0] - 0.5, 0)[0], at(0, -BOARDS)[1])
    for index, (distance, height) in enumerate(zip(far, high)):
        x, y = at(distance, height)
        stroked(pen, WARM if index == 9 else SKY, 1)
        pen.line(*at(0, 0), x, y)
    for index, (distance, height) in enumerate(zip(far, high)):
        x, y = at(distance, height)
        floor = y + EYE * unit
        begin = at(distance - 0.5, 0)[0]
        end = at(far[index + 1] - 0.5, 0)[0] if index + 1 < len(far) else x + 0.6 * unit
        filled(pen, INK)
        pen.rect(begin, floor, end - begin, 3)
        if index:
            pen.rect(begin, floor, 3, (height - high[index - 1]) * unit + 3)
        stroked(pen, INK, 1.5)
        pen.line(x, y, x, floor)
        filled(pen, WARM if index == 9 else INK)
        pen.circle(x, y, 9)
        words(pen, house.LETTERS[index], x, y + 0.5, 10, PAPER, 700, "center", "middle")
        ghost = at(distance, even[index])
        if 0 < index < len(far) - 1:
            stroked(pen, MID, 1.2, (2, 2))
            pen.circle(*ghost, 9)
    names = pen.height - 34
    words(pen, "step up to it, cm", 26, names, 10.5, ASH)
    words(pen, "over the head in front on an even slope, cm", 26, names + 18, 10.5, ASH)
    for index, distance in enumerate(far):
        if index:
            x = at(distance, 0)[0]
            words(pen, f"{100 * (high[index] - high[index - 1]):.0f}", x, names, 11.5, INK, 700, "center")
            short = over[index] < CLEAR - 0.005
            words(pen, f"{100 * over[index]:.0f}", x, names + 18, 11.5, WARM if short else ASH, 700 if short else 400, "center")


def section_figures() -> list[Element]:
    def figure(label: str, code: str, caption: str, draw: Callable[[Graphics], None], high: float = HIGH) -> Element:
        return kit.figure(kit.well(draw, height=high), label=label, code=code, caption=caption)

    far, high, _ = rake()
    return [
        kit.comparison(
            figure("Pushed together", "cells[1].union(cells[2])", "Two tables take what lay between them too: 1.8 and 1.8 make 4.5, with seven chairs a side where each had three.", pushed),
            figure("Shaken", "place.x + Random(11).uniform(-0.34, 0.34) * cell.width", "Chairs after the interval, each tied to where it belongs. In red, the one that strayed the furthest.", shaken),
            figure("Cut to a lattice", "0.5 * floor(depth / 0.5 + 0.5)", "A bowed stage front built of platforms of half a metre. In red, where it misses the line by the most.", stepped)),
        kit.columns(
            figure("Dropped to a rhythm", "34 * ceil((flow + line.baseline) / 34)", "Each line goes down to the next step that it reaches. In red, how far it was dropped.", bill, 300),
            figure("Raised on a slope", "eye[n + 1] = (eye[n] + 0.12) * far[n + 1] / far[n]",
                   f"Each eye is 12 cm over the line of the head in front, a height chosen for this house. "
                   f"The steps grow, and row K is {high[-1] - high[0]:.1f} m above row A. Dashed: the same rows on one even slope.",
                   section, 300), spans=(4, 8)),
    ]
