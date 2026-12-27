"""What a workshop does to an outline, in the words of sigil.paths, and what it asks of one.

Everything is in millimetres, x to the right and y down. An outline here is always the edge of an area.
"""

from collections.abc import Callable, Iterable
from functools import reduce

import numpy as np

from sigil import Path, Transform, paths
from sigil.text import layout


def grown(outline: Path, distance: float) -> Path:
    """An area with its edge moved out all round, or in below 0: its holes go the other way."""
    return paths.offset(outline, distance, linejoin="round") if distance else outline


def opening(outline: Path, radius: float) -> Path:
    """What a round tool of that radius can reach from inside: shrunk, then grown. Spikes and necks that are thinner are gone."""
    return grown(grown(outline, -radius), radius)


def closing(outline: Path, radius: float) -> Path:
    """Grown, then shrunk: slots that are narrower are filled, and a hollow corner is left with that radius in it."""
    return grown(grown(outline, radius), -radius)


def thinner(outline: Path, width: float) -> Path:
    """Where an area is thinner than a width, by a hair, since what is exactly as wide closes to a line."""
    return kept_above(paths.subtract(outline, opening(outline, 0.499 * width)), 0.05 * width * width)


def apply(job: Iterable[Callable[[Path], Path]], outline: Path) -> Path:
    """What the last step of a job answers, where each is given what the one before it answered."""
    return reduce(lambda outline, step: step(outline), job, outline)


def placed(outline: Path, x: float = 0, y: float = 0, turn: float = 0, scale: float = 1) -> Path:
    return outline.transformed(Transform.translate(x, y) @ Transform.rotate(turn) @ Transform.scale(scale))


def lettered(words: str, size: float, **type) -> Path:
    """Words as one area whose middle is at 0, 0. United, so that what overlaps is one and every hole runs against its letter."""
    drawn = paths.union(layout(words, font_size=size, **type).outline())
    left, top, width, height = drawn.bounds()
    return placed(drawn, -left - width / 2, -top - height / 2)


def together(outlines: Iterable[Path]) -> Path:
    """Several outlines in one path as they are, for what lies apart: nothing is worked out."""
    whole = Path()
    for outline in outlines:
        whole.extend(outline)
    return whole


def pieces(outline: Path) -> list[Path]:
    """The parts that an area falls into, each with its holes, the largest first.

    A subpath is a contour, and a hole is one as a piece is. So the contours are parted by the way they run, and each hole
    goes to the smallest piece it lies in.
    """
    contours = outline.subpaths()
    solid = sorted((contour for contour in contours if contour.area() > 0), key=Path.area)
    held: list[Path] = [together([each]) for each in solid]
    for hole in contours:
        if hole.area() < 0:
            x, y, _ = hole.point_at_length(0)
            for each, whole in zip(solid, held):
                if each.contains(x, y):
                    whole.extend(hole)
                    break
    return held[::-1]


def holes(outline: Path) -> int:
    return sum(contour.area() < 0 for contour in outline.subpaths())


def kept_above(outline: Path, area: float) -> Path:
    """An area without its crumbs: the pieces that are no smaller than another area."""
    return together(piece for piece in pieces(outline) if piece.area() >= area)


def origins(outline: Path, sources: list[Path]) -> list[Path]:
    """An outline in as many lines as it was made from: of each source, the stretches of it that are still edge.

    An answer does not say where its edges came from, so each of its segments is asked at its middle which source it lies on.
    An edge that two of them share is given to the first.
    """
    found = [Path() for _ in sources]
    for contour in outline.subpaths():
        at = start = None
        for command, numbers in contour.segments():
            if command == "M":
                at = start = numbers
                continue
            end = numbers[-2:] if numbers else start
            piece = Path()
            piece.move_to(*at)
            if command == "C":
                piece.bezier_curve_to(*numbers)
            elif command == "Q":
                piece.quadratic_curve_to(*numbers)
            else:
                piece.line_to(*end)
            at = end
            if piece.length() > 1e-9:
                x, y, _ = piece.point_at_length(piece.length() / 2)
                gaps = [source.nearest(x, y)[3] for source in sources]
                found[next(place for place, gap in enumerate(gaps) if gap <= min(gaps) + 1e-3)].extend(piece)
    return found


def widened(line: Path, width: float) -> Path:
    """The area that a round tool of a width clears along an open line: the line moved to both its sides, and a disc at each end."""
    ends = [line.point_at_length(at)[:2] for at in (0, line.length())]
    sides = [paths.displace(line, way * width / 2).points(0.02) for way in (1, -1)]
    return paths.union(Path.polygon([*sides[0], *reversed(sides[1])]), *(Path.circle(x, y, width / 2) for x, y in ends))


def stretch(line: Path, start: float, end: float, step: float = 1) -> Path:
    """The part of a line from one distance along it to another, in straight lines."""
    along = np.linspace(start, end, max(2, round(abs(end - start) / step) + 1))
    return Path.polygon([line.point_at_length(place)[:2] for place in along], closed=False)
