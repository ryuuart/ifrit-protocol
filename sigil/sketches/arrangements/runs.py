"""How a run is dealt: four calls by six words, an ellipse by angle and by distance, one extent taken up three ways, and one place at a time."""

import math
from collections.abc import Callable, Sequence
from itertools import pairwise

from sigil import Graphics, Path, kit
from sigil.arrange import Rectangle, along, cells, nearest, on_path, on_ring, ring
from sigil.elements import Element, box, canvas, text
from sigil.signals import computed

from arrangements.house import facing
from arrangements.pen import ASH, INK, PAPER, SKY, WARM, chairs, crossed, filled, stroked, words

MIDDLE_X = 95                                   # half the width of a field of the first part
ROUND = (MIDDLE_X, 74, 50)                      # a table of one radius
HALL = (MIDDLE_X, 74, (78, 46))                 # one with two
RAIL = Path.from_svg("M 14 22 C 14 150, 176 150, 176 22")
OVAL = Path.ellipse(MIDDLE_X, 74, 78, 46)
ROOM = (13, 26, 164, 98)
STAGE = (MIDDLE_X, 6)

# Each row is a call and each column a word of it. None is where the call has no such word, and what is said there instead.
WORDS = ("So many of them", "One every so far", "Over a part", "From another zero", "The other way round", "Turned")
CROSSING: list[tuple[str, Path, list[tuple[Callable | None, str]]]] = [
    ("Ring, of one radius", Path.circle(*ROUND), [
        (lambda: ring(*ROUND, 9), "9"),
        (None, "A ring takes no spacing. Along a circle there is one."),
        (lambda: ring(*ROUND, 6, start="180deg", end="360deg"), ("start", "end")),
        (lambda: ring(*ROUND, 9, start="0deg"), "start"),
        (lambda: ring(*ROUND, 9, end="-450deg"), "end"),
        (lambda: ring(*ROUND, 9, offset_rotate="auto 90deg"), "offset_rotate"),
    ]),
    ("Ring, of two", OVAL, [
        (lambda: ring(*HALL, 12), "12"),
        (None, "Equal angles are not equal distances here. That is what along is for."),
        (lambda: ring(*HALL, 7, start="180deg", end="0deg"), ("start", "end")),
        (lambda: ring(*HALL, 12, start="0deg"), "start"),
        (lambda: ring(*HALL, 12, end="-450deg"), "end"),
        (lambda: [facing(place, STAGE) for place in ring(*HALL, 12)], "facing"),
    ]),
    ("Along a path", RAIL, [
        (lambda: along(RAIL, 10), "10"),
        (lambda: along(RAIL, spacing=38), "spacing"),
        (lambda: along(RAIL, 6, start="25%", end="75%"), ("start", "end")),
        (lambda: along(OVAL, 12, start="25%", end="125%"), ("start", "end")),
        (lambda: along(RAIL, 10, start="100%", end="0%"), ("start", "end")),
        (lambda: along(RAIL, 10, offset_rotate="auto -90deg"), "offset_rotate"),
    ]),
    ("Cells of a room", Path(), [
        (lambda: cells(*ROOM, columns=4, rows=3, column_gap=8, row_gap=16), ("4", "3")),
        (None, "No word gives a cell a size of its own. It takes its share of the room, less the gaps."),
        (lambda: cells(*ROOM, columns=4, rows=3, column_gap=8, row_gap=16)[4:8], "[4:8]"),
        (None, "Always from the top left, row by row."),
        (lambda: cells(*ROOM, columns=4, rows=3, column_gap=8, row_gap=16)[::-1], "[::-1]"),
        (lambda: [facing(cell.center, STAGE) for cell in cells(*ROOM, columns=4, rows=3, column_gap=8, row_gap=16)], "facing"),
    ]),
]


def gaps(places: Sequence[tuple], closed: bool) -> list[float]:
    around = [*places, places[0]] if closed else places
    return [math.dist(a[:2], b[:2]) for a, b in pairwise(around)]


def _cell(guide: Path, call: Callable | None, marked: str | tuple[str, ...]) -> Element:
    if call is None:
        def none(pen: Graphics) -> None:
            stroked(pen, SKY, 1)
            pen.line(0, 0, pen.width, pen.height)
            pen.line(0, pen.height, pen.width, 0)

        return kit.figure(kit.well(none, height=148), caption=marked)
    answered = call()
    rooms = [each for each in answered if isinstance(each, Rectangle)]
    places = [each.center if isinstance(each, Rectangle) else each for each in answered]
    line = OVAL if "OVAL" in kit.source(call) else guide
    closed = line.is_closed() and len(places) > 7
    between = gaps(places, closed)
    grid = guide.length() == 0
    apart = f"{between[0]:.0f} apart" if max(between) - min(between) < 0.5 else f"{min(between):.0f} to {max(between):.0f} apart"
    left_over = line.length() - 38 * (len(places) - 1) if "spacing" in marked else 0
    if left_over:
        apart = f"38 along it, and {left_over:.0f} left over"
    if grid:
        # Every cell of the row by the same two measures: what is left between one and the next.
        dealt = cells(*ROOM, columns=4, rows=3, column_gap=8, row_gap=16)
        apart = f"{dealt[1].x - dealt[0].x - dealt[0].width:.0f} across" + ("" if len(places) == 4 else f", and {dealt[4].y - dealt[0].y - dealt[0].height:.0f} down")

    def draw(pen: Graphics) -> None:
        stroked(pen, SKY, 1)
        if grid:
            for room in rooms or dealt:
                pen.rect(*room)
        else:
            pen.path(line)
        if left_over:
            stroked(pen, WARM, 3)
            pen.path(Path.polygon([place[:2] for place in along(line, 12, start=line.length() - left_over)], closed=False))
        if "facing" in marked:
            crossed(pen, *STAGE, 5, WARM, 1.5)
        chairs(pen, places[1:], 17)
        chairs(pen, places[:1], 17, WARM)
        for number, place in enumerate(places[1:], 2):
            words(pen, number, *place.transform.apply(0.5, 0), 7.5, PAPER, 700, "center", "middle")
        words(pen, 1, *places[0].transform.apply(0.5, 0), 7.5, PAPER, 700, "center", "middle")

    return kit.figure(kit.well(draw, height=148), kit.listing(kit.source(call), marked=marked, classes="call"), caption=apart)


def crossing() -> Element:
    """The four calls down the side, and over them once the six words that each can be told."""
    heads = [box(), *(text(word, classes="label") for word in WORDS)]
    rows = [(text(name, classes="label"), *(_cell(guide, *each) for each in row)) for name, guide, row in CROSSING]
    return box(heads, rows, display="grid", grid_template_columns="100px repeat(6, minmax(0px, 1fr))", column_gap=20, row_gap=16, align_items="start")


# An ellipse of eighteen metres by ten.

ACROSS, DOWN, UNIT = 9.0, 5.0, 17.5
MIDDLE = (213, 118)


def _oval(call: Callable, said: str) -> Element:
    places = call()
    between = gaps(places, True)
    least, most = min(between), max(between)

    def draw(pen: Graphics) -> None:
        stroked(pen, SKY, 1)
        pen.ellipse(*MIDDLE, ACROSS * UNIT, DOWN * UNIT)
        turned = [facing(place, MIDDLE) for place in places]
        chairs(pen, turned, 20)
        for place, following, gap in zip(places, [*places[1:], places[0]], between):
            x, y = (place.x + following.x) / 2, (place.y + following.y) / 2
            out = facing((x, y), MIDDLE)
            red = gap in (least, most)
            words(pen, f"{gap / UNIT:.1f}", *out.transform.apply(17, 0), 10.5, WARM if red else ASH, 700 if red else 400, "center", "middle")
        words(pen, f"{least / UNIT:.1f} to {most / UNIT:.1f} m", *MIDDLE, 26, INK, 700, "center", "middle")

    return kit.figure(kit.well(draw, height=236), kit.listing(kit.source(call), classes="call"), label=said)


def _bearing() -> Element:
    """The angle a place is asked for, and the angle it is seen at from the middle."""
    place = on_ring(*MIDDLE, (ACROSS * UNIT, DOWN * UNIT), "-45deg")
    seen = math.degrees(math.atan2(MIDDLE[1] - place.y, place.x - MIDDLE[0]))

    def draw(pen: Graphics) -> None:
        stroked(pen, SKY, 1)
        pen.ellipse(*MIDDLE, ACROSS * UNIT, DOWN * UNIT)
        pen.circle(*MIDDLE, DOWN * UNIT)
        pen.line(MIDDLE[0], MIDDLE[1], MIDDLE[0] + ACROSS * UNIT, MIDDLE[1])
        stroked(pen, ASH, 1, (3, 3))
        on_circle = on_ring(*MIDDLE, DOWN * UNIT, "-45deg")
        pen.line(*MIDDLE, *Path.line(*MIDDLE, on_circle.x + 40, on_circle.y - 40).point_at_length(150)[:2])
        pen.line(on_circle.x, on_circle.y, place.x, place.y)
        stroked(pen, WARM, 2)
        pen.line(*MIDDLE, place.x, place.y)
        pen.arc(*MIDDLE, 58, 58, math.radians(-seen), 0)
        chairs(pen, [facing(place, MIDDLE)], 20, WARM)
        words(pen, f"{seen:.1f}°", MIDDLE[0] + 64, MIDDLE[1] - 11, 13, WARM, 700)
        words(pen, "45°", on_circle.x + 26, on_circle.y - 38, 11, ASH, align="right")

    return kit.figure(kit.well(draw, height=236), kit.listing('on_ring(*HALL, "-45deg")', classes="call"), label="Asked for at 45°, and where it is seen from the middle")


def ovals() -> Element:
    hall = (*MIDDLE, (ACROSS * UNIT, DOWN * UNIT))
    path = Path.ellipse(*MIDDLE, ACROSS * UNIT, DOWN * UNIT)
    return kit.comparison(
        _oval(lambda: ring(*hall, 12), "Twelve boxes by angle"),
        _oval(lambda: along(path, 12), "Twelve by distance"),
        _bearing())


# One extent, taken up three ways.

EXTENT = 5.5                                    # metres of a wall to stand along: ten chairs of 0.55


def extents() -> Element:
    """Ten chairs of 0.55 m against a room of 5.5 m, which holds exactly ten."""
    unit, left = 72, 22
    wide = EXTENT * unit
    row = Path.line(left, 0, left + wide, 0)
    ways = [
        ("A post at both ends", lambda: along(row, 10)),
        ("A step short of the end", lambda: along(row, 11)[:-1]),
        ("The middle of ten equal parts", lambda: [cell.center for cell in cells(left, 0, wide, 0, columns=10)]),
    ]

    def one(said: str, call: Callable) -> Element:
        places = call()
        size = 0.55 * unit
        over = [max(0.0, left - (place.x - size / 2)) + max(0.0, place.x + size / 2 - left - wide) for place in places]

        def draw(pen: Graphics) -> None:
            y = 52
            filled(pen, INK)
            for x in (left - 5, left + wide):
                pen.rect(x, 12, 5, 80)
            for index, place in enumerate(places):
                stroked(pen, WARM if over[index] > 0.5 else INK, 1.2)
                pen.rect(place.x - size / 2 + 1, y - 17, size - 2, 34)
                if over[index] > 0.5:
                    filled(pen, WARM)
                    pen.rect(left - size / 2 if place.x < left + 50 else left + wide, y - 17, over[index], 34)
                aside = 0 if over[index] < 0.5 else 9 if place.x < left + 50 else -9
                words(pen, index + 1, place.x + aside, y, 11, WARM if aside else INK, 700, "center", "middle")
            last = places[-1].x + size / 2
            stroked(pen, ASH, 1)
            step = (places[0].x, places[1].x)
            for x in step:
                pen.line(x, y + 24, x, y + 32)
            pen.line(step[0], y + 28, step[1], y + 28)
            words(pen, f"{(step[1] - step[0]) / unit:.2f}", step[1] + 7, y + 32, 10.5, ASH)
            if left + wide - last > 1:
                words(pen, f"{(left + wide - last) / unit + 1e-6:.2f} m over at this end", left + wide - 4, y + 32, 10.5, WARM, 700, "right")

        hangs = sum(over) / unit
        caption = f"{hangs + 1e-6:.2f} m of chair is in the walls." if hangs > 0.01 else "All ten stand between the walls."
        return kit.figure(kit.well(draw, height=104), kit.listing(kit.source(call), classes="call"), label=said, caption=caption)

    return kit.comparison(*(one(*way) for way in ways))


# One place at a time.


def one_place(time: Callable[[], float]) -> Element:
    way = Path.from_svg("M 30 120 L 30 60 C 30 20, 90 20, 150 34 S 260 90, 330 80 L 410 80")
    rows = [Path.polygon([place[:2] for place in ring(213, -120, 190 + 26 * row, 40, start="140deg", end="40deg")], closed=False) for row in range(3)]
    dropped = [(70, 96), (120, 56), (196, 104), (262, 118), (318, 62), (372, 40), (150, 124), (288, 82)]
    share = computed(lambda: (0.1 + 0.08 * time()) % 1)
    turned = computed(lambda: (126 + 12 * time()) % 360)

    def usher(pen: Graphics) -> None:
        stroked(pen, SKY, 1)
        pen.path(way)
        place = on_path(way, share() * way.length())
        stroked(pen, INK, 3)
        pen.path(Path.polygon([each[:2] for each in along(way, 60, end=share() * way.length())], closed=False))
        chairs(pen, [place], 22, WARM)
        words(pen, f"{share():.0%}", place.x, place.y - 20, 13, WARM, 700, "center")

    def revolve(pen: Graphics) -> None:
        x, y = 213, 75
        stroked(pen, SKY, 1)
        pen.circle(x, y, 58)
        for tick in ring(x, y, 58, 36, offset_rotate="auto -90deg"):
            pen.line(tick.x, tick.y, *tick.transform.apply(4, 0))
        place = on_ring(x, y, 42, f"{turned() + 90:.2f}deg", offset_rotate="auto -90deg")
        stroked(pen, INK, 2)
        pen.line(x, y, place.x, place.y)
        chairs(pen, [place], 22, WARM)
        words(pen, f"{turned():.0f}°", x + 72, y + 5, 15, WARM, 700)

    def programmes(pen: Graphics) -> None:
        stroked(pen, SKY, 1)
        for row in rows:
            pen.path(row)
        for x, y in dropped:
            found = min((nearest(row, x, y) for row in rows), key=lambda place: math.dist(place[:2], (x, y)))
            stroked(pen, WARM, 1.5)
            pen.line(x, y, found.x, found.y)
            filled(pen, WARM)
            pen.circle(found.x, found.y, 3)
            filled(pen, INK)
            pen.rect(x - 3.5, y - 5, 7, 10)

    return kit.comparison(
        kit.figure(kit.well(canvas(usher, flex_grow=1, align_self="stretch"), height=150), kit.listing('on_path(way, share * way.length())', marked="on_path", classes="call"),
                   label="How far along a way", caption="An usher on her round."),
        kit.figure(kit.well(canvas(revolve, flex_grow=1, align_self="stretch"), height=150), kit.listing('on_ring(x, y, 42, f"{angle + 90}deg")', marked="on_ring", classes="call"),
                   label="At an angle", caption="A chair on a revolve, whose zero points to the house."),
        kit.figure(kit.well(programmes, height=150), kit.listing("nearest(row, x, y)", marked="nearest", classes="call"), label="Nearest to a point", caption="Dropped programmes, and the row each lies by."))
