"""The die: a pomegranate drawn by rule, cut once, and the net of ogees it stands in when it is repeated.

It has what a printer asks of a die that is to be tried: a solid, an outline, a
hairline, a counter with a hairline in it, and a net of small points.
"""

from functools import lru_cache
from math import cos, radians, sin

from sigil import Graphics, Path, paths

LEAVES = 6              # to each side of the crown
STEP, FIRST = 19.4, 37  # degrees from one leaf to the next, and from the upright to the first


def pointed(long: float, wide: float) -> Path:
    """A leaf from nothing along x, widest a little before its middle, with a point at either end."""
    leaf = Path()
    leaf.move_to(0, 0)
    leaf.bezier_curve_to(0.22 * long, 0.62 * wide, 0.66 * long, 0.56 * wide, long, 0)
    leaf.bezier_curve_to(0.66 * long, -0.56 * wide, 0.22 * long, -0.62 * wide, 0, 0)
    leaf.close()
    return leaf


def turned(path: Path, x: float, y: float, degrees: float) -> Path:
    """A path that ran along x from nothing, stood at a place and run so many degrees clockwise from the upright."""
    c, s = cos(radians(degrees - 90)), sin(radians(degrees - 90))
    return path.transformed((c, s, -s, c, x, y))


@lru_cache(maxsize=4)
def cut(solid: bool = False) -> Path:
    """The die one unit in radius about its middle. With ``solid`` it has a heart, for what wants a face to lie on."""
    parts = []
    for side in (-1, 1):
        for place in range(LEAVES):
            way = side * (FIRST + STEP * place)
            from_heart = lambda far: (far * sin(radians(way)), 0.04 - far * cos(radians(way)))
            long = 0.46 if place % 2 == 0 else 0.40
            parts.append(paths.subtract(turned(pointed(long, 0.235), *from_heart(0.555), way), turned(pointed(0.70 * long, 0.13), *from_heart(0.605), way)))
            parts.append(turned(Path.rect(0, -0.005, 0.40 * long, 0.010), *from_heart(0.645), way))
        parts.append(turned(pointed(0.36, 0.105), side * 0.015, 0.66, side * 142))
    body = Path.ellipse(0, 0.04, 0.445, 0.475)
    parts.append(paths.subtract(body, Path.ellipse(0, 0.04, 0.395, 0.425)))
    parts.append(paths.subtract(Path.ellipse(0, 0.04, 0.372, 0.402), Path.ellipse(0, 0.04, 0.362, 0.392)))
    for sepal in range(-2, 3):
        parts.append(turned(pointed(0.52 - 0.035 * abs(sepal), 0.125), 0.045 * sepal, -0.40, 17 * sepal))
    parts.append(Path.rect(-0.022, 0.505, 0.044, 0.42))
    for row in range(-5, 6):
        for column in range(-5, 6):
            x, y = 0.098 * (column + (row % 2) / 2), 0.04 + 0.078 * row
            if (x / 0.338) ** 2 + ((y - 0.04) / 0.36) ** 2 < 1 and not (solid and (x / 0.205) ** 2 + ((y - 0.04) / 0.232) ** 2 < 1):
                parts.append(turned(pointed(0.068, 0.056), x, y + 0.034, 0))
    if solid:
        parts.append(Path.ellipse(0, 0.04, 0.165, 0.19))
    return paths.union(*parts)


def pomegranate(x: float, y: float, radius: float, solid: bool = False) -> Path:
    return cut(solid).transformed((radius, 0, 0, radius, x, y))


def heart(x: float, y: float, radius: float) -> Path:
    """The solid in the middle of the die by itself."""
    return Path.ellipse(x, y + 0.04 * radius, 0.165 * radius, 0.19 * radius)


def bough(x: float, y: float, to_x: float, to_y: float, aside: float = 0.0) -> Path:
    """One side of an ogee, upright where it leaves and where it arrives, bowed aside by so much between."""
    path = Path()
    path.move_to(x, y)
    path.bezier_curve_to(x + aside, y + 0.60 * (to_y - y), to_x + aside, to_y - 0.60 * (to_y - y), to_x, to_y)
    return path


def net(pen: Graphics, color: str, left: float, top: float, width: float, height: float, columns: int, rows: int, fruit: float = 0.355,
        clear=lambda x, y: False) -> None:
    """Ogees by the half drop over a rectangle, each round a fruit, in the color of one finish. ``clear`` says which fruits are left out."""
    wide, high = width / columns, height / rows
    fine = wide / 165                       # what a line of one unit is where a cell is 165 wide
    with pen.layer(clip=Path.rect(left, top, width, height)):
        for across in range(-1, 2 * columns + 2):
            for down in range(-1, rows + 2):
                x, y = left + across * wide / 2, top + (down + (across % 2) / 2) * high
                pen.no_fill()
                pen.stroke(color)
                for side in (-1, 1):
                    for aside, thick in ((0, 3.0), (-12, 1.2), (12, 1.2)):
                        pen.stroke_width(thick * fine)
                        pen.path(bough(x, y - high / 2, x + side * wide / 2, y, aside * fine))
                pen.no_stroke()
                pen.fill(color)
                pen.path(turned(pointed(26 * fine, 13 * fine), x, y - high / 2 + 13 * fine, 0))
                if not clear(x, y):
                    pen.path(pomegranate(x, y - 0.012 * high, fruit * wide))
