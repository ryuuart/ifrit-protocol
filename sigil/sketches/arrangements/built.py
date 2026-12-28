"""What is built on places that are there already: a mark on each, a name beside some, a band, and a line round the ones that are chosen."""

import math
from collections.abc import Callable, Iterable, Sequence
from random import Random

from sigil import Graphics, Path, kit, paths, shapes
from sigil.arrange import Placement, contain
from sigil.elements import Element, Stroke, box, canvas, text

from arrangements import house
from arrangements.house import Seat
from arrangements.pen import ASH, INK, MID, PAPER, ROSE, WARM, Map, chairs, filled, stroked, words

HIGH = 290
THIRD, QUARTER = 440, 325                       # how wide a field is, three in a row and four
STALLS = [seat for seat in house.seats().values() if seat.row in house.LETTERS]
CHOSEN = [seat for seat in STALLS if house.price(seat) == 2]
NAME = (84, 20)
HOUSE, SMALL = Map(THIRD / 2, 16, 8.5), Map(QUARTER / 2, 46, 6.4)


def cut_out(seats: Sequence[Seat], of: Sequence[Seat] = STALLS, wide: float = QUARTER) -> list[Placement]:
    """Some seats where they lie among others, once those are fitted to a field. ``contain`` moves points, so the angles are put back."""
    points = contain([seat.place[:2] for seat in seats], 0, 0, wide, HIGH, padding=22, of=[seat.place[:2] for seat in of])
    return [Placement(float(x), float(y), seat.place.angle) for (x, y), seat in zip(points, seats)]


#: The stalls cut out, and how many units of the page a metre is there.
CUT = dict(zip(STALLS, cut_out(STALLS)))
UNIT = math.dist(CUT[STALLS[0]][:2], CUT[STALLS[-1]][:2]) / math.dist(STALLS[0].place[:2], STALLS[-1].place[:2])


def round_corners(points: Iterable[tuple[float, float]]) -> list[tuple[float, float]]:
    """The points that a string round all of them would touch. The library has no word for it, and this is the whole of it."""
    points = sorted(set(points))

    def half(points: Iterable[tuple[float, float]]) -> list[tuple[float, float]]:
        kept: list[tuple[float, float]] = []
        for x, y in points:
            while len(kept) > 1 and (kept[-1][0] - kept[-2][0]) * (y - kept[-2][1]) <= (kept[-1][1] - kept[-2][1]) * (x - kept[-2][0]):
                kept.pop()
            kept.append((x, y))
        return kept[:-1]

    return half(points) + half(points[::-1])


def close_round(points: Iterable[tuple[float, float]], reach: float, shut: float) -> Path:
    """A line that keeps to the points: a disc on each, the gaps between them closed by growing the whole and drawing it in again."""
    discs = paths.union(*(Path.circle(x, y, reach) for x, y in points))
    return paths.offset(paths.offset(discs, shut, linejoin="round"), -shut, linejoin="round")


# What adds, each a function of places.


def _stamps(pen: Graphics) -> None:
    """The middle of the first six rows as large as the field has room for."""
    middle = [seat for seat in STALLS if seat.block == "front centre"]
    places = cut_out(middle, middle, THIRD)
    unit = math.dist(places[0][:2], places[1][:2]) / house.CHAIR
    chairs(pen, places, 0.52 * unit)
    for seat, place in zip(middle, places):
        words(pen, seat.name, *place.transform.apply(0.04 * unit, 0), 9.5, PAPER, 700, "center", "middle")


def pinned(on: Map, wide: float, size: tuple[float, float] = NAME) -> list[Element]:
    """The name of each door, hung outward from it, or inward where it would leave the field. The place that is refused is dashed."""
    width, height = size
    found = []
    for door in house.doors():
        x, y = on.at(*door.place[:2])
        outward, inward = (x + 9, x - 9 - width) if door.place.x > 0 else (x - 9 - width, x + 9)
        is_out = outward < 0 or outward + width > wide
        # A translation keeps the fraction of a unit that layout rounds away.
        stands = dict(left=0, top=0, width=width, height=height, translate_y=y - height / 2)
        if is_out:
            found.append(box(classes="refused", translate_x=outward, **stands))
        found.append(box((text(f"Door {door.name}"), text(f"{door.width:.2f} m", color=ASH, font_weight=400)) if size == NAME else text(door.name), classes="pinned", translate_x=inward if is_out else outward, **stands))
    return found


def _shell(on: Map) -> Callable[[Graphics], None]:
    """The wall of the house and its doors, and the front of the stage."""
    def draw(pen: Graphics) -> None:
        wall = on.path(house.WALL)
        left, right = wall.point_at_length(0)[:2], wall.point_at_length(wall.length())[:2]
        stroked(pen, INK, 2.5)
        pen.path(wall)
        pen.polygon([left, (left[0], on.y), (right[0], on.y), right], closed=False)
        filled(pen, INK)
        for door in house.doors():
            pen.circle(*on.at(*door.place[:2]), 4)

    return draw


def banded(on: Map) -> list[Element]:
    """A band where the boxes stand, inside the edge of the ellipse that runs behind them. The edge itself paints it, from the first of a run of boxes to the last."""
    x, y, across, down = house.HALL
    edge = on.path(Path.ellipse(x, y, across + 1, down + 1))
    part, stand = 1 / house.BOXES, {number for number, _ in house.box_places()}
    # The path begins in the middle of a box. A run that this box stands in ends past the end of the path, and the stroke goes on from its beginning.
    begins = [number for number in sorted(stand) if (number - 1) % house.BOXES not in stand]
    long = [next(count for count in range(1, house.BOXES) if (first + count) % house.BOXES not in stand) for first in begins]
    return [box(position="absolute", inset=0, border_shape=lambda width, height: edge, stroke=Stroke(ROSE, 2.1 * on.scale, align="inside"),
                stroke_start=(first - 0.5) * part, stroke_end=(first + count - 0.5) * part) for first, count in zip(begins, long)]


def _boxes(on: Map) -> Callable[[Graphics], None]:
    return lambda pen: chairs(pen, [on.place(seat.place) for seat in house.seats().values() if seat.block.startswith("boxes")], 0.6 * on.scale)


def _over(draw: Callable) -> Element:
    return canvas(draw, position="absolute", inset=0)


def section() -> list[Element]:
    chosen = [CUT[seat][:2] for seat in CHOSEN]
    others = [seat for seat in STALLS if seat not in set(CHOSEN)]
    string = paths.offset(shapes.polygon(round_corners(chosen)), 0.42 * UNIT, linejoin="round")
    close = close_round(chosen, 0.42 * UNIT, 0.45 * UNIT)
    joined = shapes.polygon(Random(3).sample(chosen, len(chosen)))
    taken = [seat for seat in others if string.contains(*CUT[seat][:2])]

    def seated(pen: Graphics, places: Callable[[Seat], Placement], size: float) -> None:
        chairs(pen, [places(seat) for seat in others], size, MID)
        chairs(pen, [places(seat) for seat in CHOSEN], size, INK)

    def outlined(line: Path, also: Sequence[Seat] = ()) -> Callable[[Graphics], None]:
        def draw(pen: Graphics) -> None:
            filled(pen, ROSE)
            pen.path(line)
            stroked(pen, WARM, 1.5)
            pen.path(line)
            seated(pen, CUT.__getitem__, 0.52 * UNIT)
            chairs(pen, [CUT[seat] for seat in also], 0.52 * UNIT, WARM)

        return draw

    def muddle(pen: Graphics) -> None:
        stroked(pen, WARM, 0.75)
        pen.path(joined)
        seated(pen, CUT.__getitem__, 0.52 * UNIT)

    def on_the_house(pen: Graphics) -> None:
        there = STALLS[0]
        moved = close.transformed(lambda x, y: SMALL.at(there.place.x + (x - CUT[there].x) / UNIT, there.place.y + (y - CUT[there].y) / UNIT))
        filled(pen, ROSE)
        pen.path(moved)
        stroked(pen, WARM, 1)
        pen.path(moved)
        seated(pen, lambda seat: SMALL.place(seat.place), 0.52 * SMALL.scale)

    def well(*content: object) -> Element:
        return kit.well(*content, position="relative", height=HIGH)

    return [
        kit.comparison(
            kit.figure(well(_over(_stamps)), label="A mark on each", code="contain(points, 0, 0, 440, 290, padding=22, of=whole)", caption="The middle of rows A to F, cut out and as large as there is room for."),
            kit.figure(well(_over(_shell(HOUSE)), pinned(HOUSE, THIRD)), label="A name beside some", code="left = inward if is_out else outward",
                       caption="A door's name hangs outward, and inward where it would leave the field. What is refused is dashed."),
            kit.figure(well(_over(_shell(HOUSE)), banded(HOUSE), _over(_boxes(HOUSE))), label="A band within an edge", code='stroke=Stroke(ROSE, 18, align="inside"), stroke_start=0.32',
                       caption="Painted by the ellipse behind the boxes, inside its edge, from the first of a run of them to the last.")),
        kit.comparison(
            kit.figure(well(_over(outlined(string, taken))), label=f"A string round {len(CHOSEN)} of the second price", code="offset(polygon(corners(points)), 5)",
                       caption=f"13.2 to 17.6 m off, with 95% of the stage or more in sight. It takes in {len(taken)} of another price, in red."),
            kit.figure(well(_over(outlined(close))), label="A line that keeps to them", code="offset(offset(union(*discs), 5), -5)", caption="A disc on each, grown together and drawn in again. No other is within."),
            kit.figure(well(_over(muddle)), label="Joined as they come", code="polygon(points)", caption="The points of a ring in their order are their own string. These come by when they were sold."),
            kit.figure(well(_over(_shell(SMALL)), banded(SMALL), _over(_boxes(SMALL)), _over(on_the_house), pinned(SMALL, QUARTER, (17, 17))), label="All of it on one house", code="box(shell, band, boxes, seats, names)",
                       caption="Each reads the same places, and none asks how they were dealt. A shorter name has room outside.")),
    ]
