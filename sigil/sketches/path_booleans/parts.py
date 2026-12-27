"""The things that are cut: two warded bits, a gasket, a stencil and a dovetail, each a few outlines united and taken away."""

from math import cos, pi, sin

from path_booleans.workshop import pieces
from sigil import Path, paths, shapes

# Two bits, as their keyholes see them: a barrel, a flag out to the right, a foot at its end, and a slot for each ward.

_BARREL = paths.union(Path.circle(0, 0, 8), Path.rect(0, -3, 36, 6))
FIRST_BIT = paths.subtract(paths.union(_BARREL, Path.rect(16, -3, 20, 14), Path.rect(29, -9, 7, 9)),
                           Path.rect(21, 4, 2.6, 9), Path.rect(27, -1, 2.6, 5))
SECOND_BIT = paths.subtract(paths.union(_BARREL, Path.rect(14, -11, 22, 12), Path.rect(29, 0, 7, 8)),
                            Path.rect(19, -12, 2.6, 8), Path.rect(24.5, -3.4, 2.6, 5))

# A head gasket for two cylinders. What is a hole is listed, and what stands round a hole comes of it.

BORES = [Path.circle(x, 0, 20) for x in (-23.5, 23.5)]
BOLTS = [Path.circle(x, y, 2.6) for x in (-46, 0, 46) for y in (-24, 24)]
WATER = [shapes.xywh(x - 3.2, y - 1.6, 6.4, 3.2, corner_radius=1.6) for x in (-13, 13) for y in (-25.4, 25.4)]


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


def trapped(letter: Path, deep: float, wide: float) -> Path:
    """A letter with a notch in each of its hollow corners, along the middle of what is open there and into the ink."""
    notches = []
    for corner in paths.corners(letter):
        if corner.turn < 0:
            turned = corner.before + corner.turn / 2 + pi / 2
            (x, y), across, down = corner.point, cos(turned), sin(turned)
            notches.append(Path.polygon([(x - wide * down, y + wide * across), (x + deep * across, y + deep * down), (x + wide * down, y - wide * across)]))
    return paths.subtract(letter, *notches)


# A dovetail in the end of a rail, and the block that it goes into.

TAIL = Path.polygon([(-9, 0), (-14, -16), (14, -16), (9, 0), (19, 0), (19, 16), (-19, 16), (-19, 0)])
BLOCK = Path.rect(-24, -24, 48, 23.99)


def socket(fit: float, linejoin: str = "miter") -> Path:
    """The block with room in it for the tail, and as much more all round as the fit."""
    return paths.subtract(BLOCK, paths.offset(TAIL, fit, linejoin=linejoin) if fit else TAIL)
