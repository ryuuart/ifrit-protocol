"""What of an outline is as it was at another size, and what is not. It is measured, and nothing says so beforehand."""

from collections.abc import Iterator
from math import dist
from typing import NamedTuple

from sigil import Path

NEAR = 0.005                                    # mm, within which two pieces are one: what a count takes up is some hundredths, and is seen


class Piece(NamedTuple):
    """One side or curve of an outline: where it starts, and its other places counted from there."""

    start: tuple[float, float]
    places: tuple[tuple[float, float], ...]

    def like(self, other: "Piece") -> bool:
        return len(self.places) == len(other.places) and all(dist(one, two) < NEAR for one, two in zip(self.places, other.places))

    def path(self) -> Path:
        x, y = self.start
        made = Path()
        made.move_to(x, y)
        way = {1: made.line_to, 2: made.quadratic_curve_to, 3: made.bezier_curve_to}[len(self.places)]
        way(*(part for across, down in self.places for part in (x + across, y + down)))
        return made


def pieces(outline: Path) -> Iterator[Piece]:
    here = begun = (0.0, 0.0)
    for command, numbers in outline.segments():
        if command == "M":
            here = begun = numbers
            continue
        if command == "Z":
            numbers = begun
        x, y = here
        places = tuple((numbers[at] - x, numbers[at + 1] - y) for at in range(0, len(numbers), 2))
        if any(dist((0, 0), place) > 1e-6 for place in places):
            yield Piece(here, places)
        here = numbers[-2:]


class Parted(NamedTuple):
    """The pieces of an outline that another size of it has too, and those that it has not."""

    keeps: Path
    gives: Path

    @property
    def share(self) -> float:
        """How much of the length keeps."""
        kept, given = self.keeps.length(), self.gives.length()
        return max(0.0, kept / (kept + given))


def parted(outline: Path, first: Path) -> Parted:
    known = [*pieces(first)]
    answer = Parted(Path(), Path())
    for piece in pieces(outline):
        (answer.keeps if any(piece.like(other) for other in known) else answer.gives).extend(piece.path())
    return answer


def parted_by_place(outline: Path, width: float, height: float, across: float, down: float, whole: bool = True) -> Parted:
    """The same of an outline that was cut into nine, for a rule leaves short lines and no curve to compare. What lies in a corner keeps,
    if the corners are ``whole``: where two did not fit a side they were made smaller, and nothing has kept."""
    answer = Parted(Path(), Path())
    for piece in pieces(outline):
        x, y = piece.start[0] + piece.places[-1][0] / 2, piece.start[1] + piece.places[-1][1] / 2
        inside = whole and min(x, width - x) < across and min(y, height - y) < down
        (answer.keeps if inside else answer.gives).extend(piece.path())
    return answer
