"""The things that are cut: two warded bits, a bracket, a gasket, a stencil and a dovetail, each a few outlines united and taken away."""

from math import dist, pi

from path_booleans.workshop import pieces, placed
from sigil import Path, paths, shapes

# Two bits, as their keyholes see them: a barrel, a flag out to one side and a foot to the other, and a slot for each ward. A slot
# that goes into the barrel leaves 4 of its 6, and the two lie apart along it, so that what the bits have in common holds together.

_BARREL = paths.union(Path.circle(0, 0, 8), Path.rect(0, -3, 36, 6))
FIRST_BIT = paths.subtract(paths.union(_BARREL, Path.rect(16, -3, 20, 14), Path.rect(29, -9, 7, 9)),
                           Path.rect(24.4, 1, 2.6, 12), Path.rect(32, -6.4, 5, 2.4))
SECOND_BIT = paths.subtract(paths.union(_BARREL, Path.rect(14, -11, 22, 12), Path.rect(29, 0, 7, 8)),
                            Path.rect(18.6, -12, 2.6, 11), Path.rect(32, 3.8, 5, 2.4))


def in_one(outline: Path, name: str) -> Path:
    """An outline that has to be one piece, and is refused by its name if it is not."""
    if len(pieces(outline)) != 1:
        areas = ", ".join(f"{piece.area():.1f}" for piece in pieces(outline))
        raise ValueError(f"the {name} is not one piece but {len(pieces(outline))}, of {areas} mm²: move or shorten a slot")
    return outline


# A bracket for a shaft, as it comes out of its mould: with a fin where the halves of the mould met, the neck that the metal came in by
# and the runner that fed it. A crack goes in at one side, and a bubble has left a hole.

BRACKET = paths.subtract(
    paths.union(Path.circle(30, 0, 13), Path.polygon([(17.37, -3.08), (42.63, -3.08), (50, 27), (10, 27)]), Path.rect(0, 25, 60, 9)),
    Path.circle(30, 0, 6.5), Path.polygon([(24, 26), (36, 26), (34, 17), (26, 17)]))
FLASH = [Path.polygon([(29.3, -12), (30, -20), (30.7, -12)]), Path.polygon([(1, 29), (-6, 29.6), (1, 30.4)])]
GATE = [Path.rect(59, 28, 11, 2.8), Path.rounded_rect(69, 12, 11, 34, 2)]
FLAWS = [Path.polygon([(10, 23), (22, 14.6), (10, 20.8)]), Path.circle(41.6, 21, 1.1)]
CASTING = paths.subtract(paths.union(BRACKET, *FLASH, *GATE), *FLAWS)

# A head gasket for two cylinders. What is a hole is listed, and what stands round a hole comes of it.

BORES = [Path.circle(x, 0, 20) for x in (-22.5, 22.5)]
BOLTS = [Path.circle(x, y, 2.6) for x in (-46, 0, 46) for y in (-24, 24)]
WATER = [shapes.xywh(x - 3.2, y - 1.6, 6.4, 3.2, corner_radius=1.6) for x in (-13, 13) for y in (-27, 27)]


def stencil(letters: Path, margin: float) -> Path:
    """A plate with letters taken out of it."""
    left, top, width, height = letters.bounds()
    return paths.subtract(Path.rounded_rect(left - margin, top - margin, width + 2 * margin, height + 2 * margin, 2), letters)


def bridged(letters: Path, width: float) -> Path:
    """Letters with a bar left in the plate, from top to bottom, across every hole they have."""
    bars = []
    for contour in letters.subpaths():
        if contour.area() < 0:
            left, top, wide, high = contour.bounds()
            letter = next(piece for piece in pieces(letters) if piece.contains(left - 0.01, top + high / 2))
            bars.append(Path.rect(left + wide / 2 - width / 2, letter.bounds()[1] - 1, width, letter.bounds()[3] + 2))
    return paths.subtract(letters, *bars)


def hollows(letter: Path, apart: float) -> list[tuple[float, float, float, float]]:
    """The hollow corners of a letter: where each is, which way its middle goes into the ink, and how wide it stands open.

    A corner whose point is cut off is two corners with a short edge between, and those that lie closer than ``apart`` are one,
    that turns as far as they do together.
    """
    found: list[list[paths.Corner]] = []
    for corner in paths.corners(letter):
        if corner.turn < 0:
            near = next((each for each in found if dist(corner.point, each[0].point) <= apart), None)
            found.append([corner]) if near is None else near.append(corner)
    each = []
    for corners in found:
        turn = sum(corner.turn for corner in corners)
        x, y = (sum(corner.point[axis] for corner in corners) / len(corners) for axis in (0, 1))
        each.append((x, y, corners[0].before + turn / 2 + pi / 2, pi + turn))
    return each


def traps(letter: Path, deep: float, wide: float, before: float) -> list[Path]:
    """A narrow wedge for each hollow corner of a letter, along the middle of it: as wide as it says somewhat before the corner, to a point in the ink."""
    wedge = Path.polygon([(-before, -wide / 2), (deep, 0), (-before, wide / 2)])
    return [placed(wedge, x, y, inward) for x, y, inward, _ in hollows(letter, wide / 2)]


# A dovetail in the end of a rail, and the block that it goes into.

TAIL = Path.polygon([(-9, 0), (-14, -16), (14, -16), (9, 0), (19, 0), (19, 16), (-19, 16), (-19, 0)])
BLOCK = Path.rect(-24, -24, 48, 23.99)


def socket(fit: float, linejoin: str = "miter") -> Path:
    """The block with room in it for the tail, and as much more all round as the fit."""
    return paths.subtract(BLOCK, paths.offset(TAIL, fit, linejoin=linejoin) if fit else TAIL)
