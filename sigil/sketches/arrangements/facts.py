"""Placed by the order of a list, or by the number that is on a seat: one row of the house laid out straight, and the ways to number it.

And what an angle is counted from, which is no part of a place: the stage's zero, the drawing office's, and a revolve on a revolve.
"""

import math
import random
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace

from sigil import Graphics, kit, motion
from sigil.arrange import Placement, on_ring, ring
from sigil.elements import Element, box, canvas, row, text
from sigil.signals import computed

from arrangements import house
from arrangements.pen import ASH, INK, PAPER, SKY, WARM, chairs, stroked, words

ROW = "H"
HIGH, METRE, MIDDLE = 46, 55, 680
UP = -math.pi / 2


def _slots() -> list[float]:
    """Where every number of the row stands, from the middle of the house, in metres: the row as it is dealt, laid out straight."""
    found = []
    for _, letter, _, _, place in house._stalls():
        if letter == ROW:
            across, down = place.x - house.CENTER[0], place.y - house.CENTER[1]
            found.append(math.hypot(across, down) * math.atan2(across, down))
    return found


SLOTS = _slots()
LAST = len(SLOTS)
#: The seats of the row that are there, in the order somebody wrote them down.
WRITTEN = random.Random(5).sample([seat.number for seat in house.seats().values() if seat.row == ROW], LAST - len(house.gone()[ROW]))


def at(slot: int) -> Placement:
    return Placement(MIDDLE + SLOTS[slot] * METRE, HIGH / 2, UP)


def by_order(numbers: list[int]) -> dict[int, Placement]:
    """The first stands first, whatever its number is."""
    return {number: at(order) for order, number in enumerate(numbers)}


def by_number(numbers: list[int]) -> dict[int, Placement]:
    """Each stands where its number says, in whatever order they come."""
    return {number: at(number - 1) for number in numbers}


def from_the_right(numbers: list[int]) -> dict[int, Placement]:
    return {number: at(LAST - number) for number in numbers}


def odd_and_even(numbers: list[int]) -> dict[int, Placement]:
    """One stands at the middle, the odd numbers go on to the left of it and the even ones to the right."""
    half = LAST // 2
    return {number: at(half - 1 - number // 2 if number % 2 else half - 1 + number // 2) for number in numbers}


def _slots_drawn(pen: Graphics, top: float = 0) -> None:
    stroked(pen, SKY, 1)
    for slot in range(LAST):
        pen.rect(at(slot).x - 12.5, top + HIGH / 2 - 12.5, 25, 25)


def _seated(pen: Graphics, places: Mapping[int, Placement], color: str = INK, top: float = 0) -> None:
    chairs(pen, [place._replace(y=place.y + top) for place in places.values()], 28, color)
    for number, place in places.items():
        words(pen, number, place.x, place.y + top - 2, 10, PAPER, 700, "center", "middle")


def _strip(places: Mapping[int, Placement]) -> Callable[[Graphics], None]:
    def draw(pen: Graphics) -> None:
        _slots_drawn(pen)
        _seated(pen, places)

    return draw


def _said(label: str, caption: str, code: str, marked: str) -> Element:
    return row(text(label, classes="label"), text(caption, classes="caption", flex_grow=1), kit.listing(code, marked=marked, classes="call"), gap=10, align_items="baseline")


def strips(time: Callable[[], float]) -> list[Element]:
    right, in_order = by_number(WRITTEN), by_order(sorted(WRITTEN))
    wrong = {number: place for number, place in in_order.items() if place != right[number]}
    muddled = sum(place != right[number] for number, place in by_order(WRITTEN).items())
    apart = 86

    def closed_and_open(pen: Graphics) -> None:
        """Both rows, and from each chair that is not where its number belongs a line to the one that is."""
        for top in (0, apart):
            _slots_drawn(pen, top)
        _seated(pen, {number: place for number, place in in_order.items() if number not in wrong})
        _seated(pen, wrong, WARM)
        _seated(pen, right, top=apart)
        stroked(pen, WARM, 1)
        for number, place in wrong.items():
            pen.line(place.x, HIGH / 2 + 16, right[number].x, apart + HIGH / 2 - 15)

    def is_there(number: int) -> float:
        """How much of a seat is there now: each leaves for a while and comes back, at a time of its own."""
        if number % 3 != 1:
            return 1.0
        turn = (time() / 6 + motion.random(number, 0, 1, seed="leave")) % 1
        return motion.smoothstep(0.02, 0.1, turn) if turn < 0.6 else 1 - motion.smoothstep(0.6, 0.68, turn)

    def coming(pen: Graphics) -> None:
        _slots_drawn(pen)
        for number, place in right.items():
            amount = is_there(number)
            if amount > 0:
                with pen.layer(opacity=amount):
                    _seated(pen, {number: place})

    return [
        text("Row ", ROW, " as somebody wrote it down:  ", "  ".join(map(str, WRITTEN)), classes="caption", font_size=12.5, font_variant_numeric="tabular-nums"),
        box(_said("Sorted, and placed by their order", f"The gap for the sound desk closes, and {len(wrong)} of {len(WRITTEN)} tickets lead to another chair. As they were written it would be {muddled}.",
                  "at(order) for order, number in enumerate(sorted(numbers))", "order"),
            canvas(closed_and_open, height=apart + HIGH),
            _said("Placed by their number", "The gap stays, in whatever order the list is.", "at(number - 1) for number in numbers", "number"), gap=2),
        box(_said("Numbered from the other side", "What is missing is missing there too.", "at(last - number)", "last - number"), canvas(_strip(from_the_right(WRITTEN)), height=HIGH), gap=2),
        box(_said("Odd and even, from the middle", "Two seats side by side are two numbers apart.", "at(half - 1 - number // 2 if number % 2 else half - 1 + number // 2)", "number % 2"),
            canvas(_strip(odd_and_even(WRITTEN)), height=HIGH), gap=2),
        box(_said("Some leave, and come back", "Nobody else moves: a place by its number asks nothing of the others.", "at(number - 1) for number in numbers", "number"), canvas(coming, height=HIGH), gap=2),
    ]


# What an angle is counted from.


@dataclass(frozen=True)
class Frame:
    """A centre, what counts as one from it, where the zero points and which way the angles grow. The library has the first two in every call and no word for the others."""

    x: float
    y: float
    radius: float
    zero: float = 90
    sense: int = 1

    def at(self, degrees: float, share: float = 1) -> Placement:
        return on_ring(self.x, self.y, share * self.radius, f"{self.zero + self.sense * degrees}deg", offset_rotate="auto -90deg")

    def read(self, place: tuple) -> float:
        """The angle that a place is at in this frame."""
        return self.sense * (math.degrees(math.atan2(place[1] - self.y, place[0] - self.x)) - self.zero) % 360


HOUSE = Frame(162, 104, 80)
READINGS = (0, 126)


def _dial(pen: Graphics, frame: Frame) -> None:
    """The circle in tens of degrees, and where the people sit: the stage is at the top of this sheet, and they are at its foot."""
    stroked(pen, SKY, 1)
    pen.circle(frame.x, frame.y, frame.radius)
    for degrees in range(0, 360, 10):
        inner, outer = frame.at(degrees, 0.95 if degrees % 30 else 0.9), frame.at(degrees)
        pen.line(inner.x, inner.y, outer.x, outer.y)
    for degrees in range(0, 360, 90):
        words(pen, degrees, *frame.at(degrees, 1.14)[:2], 9.5, ASH, align="center", baseline="middle")
    row = [house.facing(place, (frame.x, frame.y)) for place in ring(frame.x, frame.y, 113, 9, start="62deg", end="118deg")]
    chairs(pen, row, 12, ASH)
    words(pen, "the house", frame.x + 66, frame.y + 110, 9.5, ASH)


def frames(time: Callable[[], float]) -> Element:
    def readings(frame: Frame) -> Callable[[Graphics], None]:
        def draw(pen: Graphics) -> None:
            _dial(pen, frame)
            for degrees, color in zip(READINGS, (INK, WARM)):
                place = frame.at(degrees, 0.76)
                stroked(pen, color, 1.5)
                pen.line(frame.x, frame.y, place.x, place.y)
                chairs(pen, [place], 18, color)
                words(pen, f"{degrees}°", *frame.at(degrees + 24 * frame.sense, 0.42)[:2], 12, color, 700, "center", "middle")
        return draw

    turned = computed(lambda: (210 + 9 * time()) % 360), computed(lambda: (126 - 31 * time()) % 360)

    def standing() -> tuple[Frame, Placement]:
        # The small revolve is carried round by the large one, so its zero is turned as far as that is.
        large = replace(HOUSE, zero=90 + turned[0]())
        middle = large.at(0, 0.56)
        small = Frame(middle.x, middle.y, 31, zero=90 + turned[0]())
        return small, small.at(turned[1](), 0.62)

    def riding(pen: Graphics) -> None:
        small, chair = standing()
        _dial(pen, HOUSE)
        stroked(pen, SKY, 1)
        pen.circle(small.x, small.y, small.radius)
        zero = small.at(0, 1)
        stroked(pen, INK, 1.5)
        pen.line(HOUSE.x, HOUSE.y, small.x, small.y)
        pen.line(small.x, small.y, zero.x, zero.y)
        stroked(pen, WARM, 1.5)
        pen.line(small.x, small.y, chair.x, chair.y)
        chairs(pen, [chair], 18, WARM)

    def angle(of: str) -> object:
        def read() -> str:
            small, chair = standing()
            return f"{small.read(chair) if of == 'small' else replace(HOUSE, zero=90 + turned[0]()).read(chair) if of == 'large' else HOUSE.read(chair):.0f}°"
        return computed(read)

    def spans(pen: Graphics) -> None:
        arc = {"start": "-225deg", "end": "45deg"}
        for radius, places, color in ((82, ring(162, 124, 82, 7, **arc), INK), (50, ring(162, 124, 50, 8, **arc)[:-1], WARM)):
            stroked(pen, SKY, 1)
            pen.arc(162, 124, radius, radius, math.radians(-225), math.radians(45))
            chairs(pen, places, 17, color)
        words(pen, f"{270 / 6:.1f}° a step", 162, 116, 11, INK, 700, "center")
        words(pen, f"{270 / 7:.1f}° a step", 162, 133, 11, WARM, 700, "center")

    high = 232
    return kit.comparison(
        kit.figure(kit.well(readings(HOUSE), height=high), kit.listing("zero=90, sense=1", classes="call"), label="As the stage counts", caption="Zero is down the middle line, towards the house, and the angle grows clockwise."),
        kit.figure(kit.well(readings(replace(HOUSE, zero=0, sense=-1)), height=high), kit.listing("zero=0, sense=-1", classes="call"), label="As the drawing office counts",
                   caption="The same 0° and 126°. Zero is east, and they grow the other way."),
        kit.figure(kit.well(canvas(riding, flex_grow=1, align_self="stretch"), height=high),
                   kit.table([("on the small revolve", angle("small")), ("on the large one", angle("large")), ("in the house", angle("house"))]), label="One chair on a revolve on a revolve"),
        kit.figure(kit.well(spans, height=high), kit.listing("ring(x, y, 82, 7, start=a, end=b)", "ring(x, y, 50, 8, start=a, end=b)[:-1]", marked="[:-1]", classes="call"),
                   label="Seven over 270°", caption="With one at each end, and with the last a step short."))
