"""Things that a die cuts out of paper, each an outline that is asked for again at every size.

Lengths are millimetres. A thing is a value that answers its outline for a width and a height, which is what an element takes as its
``border_shape``. Two made of the same values are equal, so what wears one is not painted anew. What each of its fields says is a tool,
and stays as large as it is at every size.
"""

from dataclasses import dataclass
from math import dist, sqrt

from sigil import Path, paths, shapes

ROUND = 4 / 3 * (sqrt(2) - 1)                   # how far the handles of a quarter circle reach, for a radius of 1


def steps(length: float, apart: float) -> int:
    """How many whole steps there are in a length, each about as long as it is said to be."""
    return max(1, round(length / apart))


@dataclass(frozen=True)
class Stamp:
    """Paper torn along rows of holes. The gauge is how many there are in 20 mm, and a hole stands on every corner."""

    gauge: float = 14
    pin: float = 1

    def teeth(self, width: float, height: float) -> tuple[int, int]:
        return steps(width, 20 / self.gauge), steps(height, 20 / self.gauge)

    def holes(self, width: float, height: float) -> list[tuple[float, float]]:
        across, down = self.teeth(width, height)
        return ([(width * at / across, y) for y in (0, height) for at in range(across + 1)]
                + [(x, height * at / down) for x in (0, width) for at in range(1, down)])

    def __call__(self, width: float, height: float) -> Path:
        across, down = self.teeth(width, height)
        corners, radius = [(0, 0), (width, 0), (width, height), (0, height)], self.pin / 2
        made, reach = Path(), radius * ROUND
        made.move_to(radius, 0)
        for side, (x, y) in enumerate(corners):
            to_x, to_y = corners[(side + 1) % 4]
            count, long = (down if side % 2 else across), dist((x, y), (to_x, to_y))
            ahead_x, ahead_y = (to_x - x) / long, (to_y - y) / long

            def at(along: float, inward: float) -> tuple[float, float]:
                return x + ahead_x * along - ahead_y * inward, y + ahead_y * along + ahead_x * inward
            for hole in range(1, count + 1):
                middle = long * hole / count
                made.line_to(*at(middle - long / count + radius, 0))
                made.line_to(*at(middle - radius, 0))
                made.bezier_curve_to(*at(middle - radius, reach), *at(middle - reach, radius), *at(middle, radius))
                if hole < count:
                    made.bezier_curve_to(*at(middle + reach, radius), *at(middle + radius, reach), *at(middle + radius, 0))
        made.close()
        return made


@dataclass(frozen=True)
class Ticket:
    """A card with a stub that is torn off between two bites. It stands at the right, and is as wide whatever the card is."""

    stub: float = 16
    bite: float = 2.5
    corner: float = 1.5
    cut: float = 2                              # from one cut of the tear line to the next

    def tears(self, width: float) -> float:
        """How far along the card the tear line stands. A stub never takes more than half."""
        return max(width - self.stub, width / 2)

    def cuts(self, width: float, height: float) -> list[tuple[float, float, float, float]]:
        """The cuts of the tear line from bite to bite: a whole number of them, with half a step of card at either end."""
        x, room = self.tears(width), height - 2 * self.bite
        count = steps(room, self.cut)
        step = room / count
        return [(x, self.bite + step * (at + 0.25), x, self.bite + step * (at + 0.75)) for at in range(count)] if room > 0 else []

    def __call__(self, width: float, height: float) -> Path:
        x = self.tears(width)
        return paths.subtract(shapes.inset(width, height, corner_radius=self.corner),
                              Path.circle(x, 0, self.bite), Path.circle(x, height, self.bite))


@dataclass(frozen=True)
class Torn:
    """One of the two pieces a ticket comes to when its stub is torn off, each with half of what held between the cuts."""

    ticket: Ticket
    stub: bool = False

    def __call__(self, width: float, height: float) -> Path:
        whole = width + self.ticket.stub if self.stub else width      # of the card that this was a piece of
        x, cuts = self.ticket.tears(whole), self.ticket.cuts(whole, height)
        ragged = [(x, 0)] + [(x + across, y) for _, top, _, bottom in cuts for across, y in ((0.35, top - 0.3), (-0.1, top), (-0.1, bottom))] + [(x, height)]
        far = whole if self.stub else 0
        piece = paths.intersect(self.ticket(whole, height), Path.polygon([(far, 0), *ragged, (far, height)]))
        return piece.transformed((1, 0, 0, 1, -x, 0)) if self.stub else piece


@dataclass(frozen=True)
class Tag:
    """A shipping tag: two corners cut off at the end it hangs by, and there an eyelet as large as its string asks for."""

    eyelet: float = 4.8
    stands: float = 11                          # from the end of the tag to the middle of the eyelet
    cut: float = 9
    right: bool = False                         # the end it hangs by

    def eye(self, width: float, height: float) -> tuple[float, float]:
        return width - self.stands if self.right else self.stands, height / 2

    def __call__(self, width: float, height: float) -> Path:
        ends = (0, self.cut) if self.right else (self.cut, 0)
        card = shapes.inset(width, height, corner_radius=(ends[0], ends[1], ends[1], ends[0]), corner_shape="bevel")
        return paths.subtract(card, Path.circle(*self.eye(width, height), self.eyelet / 2))


@dataclass(frozen=True)
class Balloon:
    """What somebody says. Its tip belongs to a mouth, which is counted from the corner of the balloon and may move by itself.

    The root of the tail keeps its width. It slides along the side that the mouth is beyond and stops short of a corner.
    """

    to: tuple[float, float] = (6, 34)
    root: float = 6
    corner: float = 7

    def rooted(self, width: float, height: float) -> tuple[tuple[float, float], tuple[float, float]]:
        """The two ends of the root, clockwise round the balloon."""
        x, y = self.to
        beyond = {"top": -y, "right": x - width, "bottom": y - height, "left": -x}
        side = max(beyond, key=beyond.__getitem__)
        long, wanted = (width, x) if side in ("top", "bottom") else (height, y)
        clear = min(self.corner, long / 2 - self.root / 2)
        middle = min(max(wanted, clear + self.root / 2), long - clear - self.root / 2) if clear > 0 else long / 2
        near, far = max(0, middle - self.root / 2), min(long, middle + self.root / 2)
        return {"top": ((near, 0), (far, 0)), "right": ((width, near), (width, far)),
                "bottom": ((far, height), (near, height)), "left": ((0, far), (0, near))}[side]

    def __call__(self, width: float, height: float) -> Path:
        body = shapes.inset(width, height, corner_radius=self.corner, corner_shape="squircle")
        x, y = self.to
        if 0 <= x <= width and 0 <= y <= height:
            return body
        (start_x, start_y), (end_x, end_y) = self.rooted(width, height)
        out_x, out_y = (start_y - end_y) / self.root * -1, (end_x - start_x) / self.root * -1
        reach = 0.42 * dist((x, y), ((start_x + end_x) / 2, (start_y + end_y) / 2))
        tail = Path()
        # The root begins a little inside the body, so that the two are one area.
        tail.move_to(start_x - out_x, start_y - out_y)
        tail.line_to(start_x, start_y)
        tail.quadratic_curve_to(start_x + out_x * reach, start_y + out_y * reach, x, y)
        tail.quadratic_curve_to(end_x + out_x * reach, end_y + out_y * reach, end_x, end_y)
        tail.line_to(end_x - out_x, end_y - out_y)
        tail.close()
        return paths.union(body, tail)


@dataclass(frozen=True)
class Plate:
    """A rectangle whose corners a tool cuts, all to one radius and one shape, or each to its own."""

    radius: object = 4
    corner_shape: object = "round"
    distance: float = 0                         # how far it stands in from its box

    def __call__(self, width: float, height: float) -> Path:
        return shapes.inset(width, height, self.distance, corner_radius=self.radius, corner_shape=self.corner_shape)


# An outline that somebody drew, at one size, with no rule in it.
HEART = Path.from_svg("M50 88 C 18 62 4 44 4 28 C 4 12 16 4 28 4 C 38 4 46 10 50 18 "
                      "C 54 10 62 4 72 4 C 84 4 96 12 96 28 C 96 44 82 62 50 88 Z")


# Laying one of them on a box.


def laid(shape, width: float, height: float) -> Path:
    """What an element of that size wears for its ``border_shape``: a function is asked, and a path is stretched by its bounds."""
    if not isinstance(shape, Path):
        return shape(width, height)
    left, top, wide, high = shape.bounds()
    return shape.transformed((width / wide, 0, 0, height / high, -left * width / wide, -top * height / high))


@dataclass(frozen=True)
class At:
    """A shape in millimetres as the shape of a box in units of the page."""

    shape: object
    unit: float

    def __call__(self, width: float, height: float) -> Path:
        return laid(self.shape, width / self.unit, height / self.unit).transformed((self.unit, 0, 0, self.unit, 0, 0))
