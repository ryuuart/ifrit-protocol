"""The island the field is on, as a height for every place, and what its mast can hear past the hills and the horizon.

Places are nautical miles east and north of the middle of the runway and heights are feet. No such island is there.
"""

from functools import cache
from math import atan2, cos, exp, hypot, radians, sin, sqrt

LATITUDE, LONGITUDE = 47.0, -28.0       # where the middle of the runway is
FEET = 6076.12                          # in a nautical mile
MAST = (-1.6, 2.2, 90.0)                # where the mast stands, and how high above the ground
HALF, CELLS = 30.0, 150                 # the square the heights are kept over, half as wide as this, in so many cells a side
PEAKS = ((-11.5, 11.0, 5.4, 8600), (-5.5, 15.5, 3.6, 5600), (-16.5, 6.0, 3.6, 4300), (12.5, 13.5, 4.4, 5600), (17.5, 9.0, 3.0, 2600))


def located(x: float, y: float) -> tuple[float, float]:
    """The latitude and the longitude of a place."""
    return LATITUDE + y / 60, LONGITUDE + x / (60 * cos(radians(LATITUDE)))


def mapped(latitude: float, longitude: float) -> tuple[float, float]:
    """The place of a latitude and a longitude."""
    return (longitude - LONGITUDE) * 60 * cos(radians(LATITUDE)), (latitude - LATITUDE) * 60


def height(x: float, y: float) -> float:
    """How high the ground is, below 0 for the sea."""
    x, y = x + 0.9 * sin(0.31 * y + 1.0) + 0.35 * sin(0.9 * y), y + 0.8 * sin(0.27 * x) + 0.35 * sin(0.83 * x + 2)
    around, out = atan2(y - 4, x), hypot(x, (y - 4) * 1.22)
    shore = 21 + 3.4 * sin(2 * around + 0.5) + 3.4 * sin(3 * around + 2.6) + 2.2 * sin(5 * around + 1) + 0.9 * sin(9 * around)
    inside = shore - out
    raised = 0.0
    for east, north, wide, high in PEAKS:
        dx, dy = x - east, y - north
        spur = 1 + 0.30 * sin(5 * atan2(dy, dx) + 0.35 * hypot(dx, dy) + east)
        raised += high * exp(-(dx * dx + dy * dy) / (2 * (wide * spur) ** 2))
    level = 1 - exp(-(x * x / 110 + (y + 0.5) ** 2 / 12))          # the plain the runway lies on
    rolling = 210 * (1 + sin(0.33 * x + 1.3 * sin(0.2 * y)) * sin(0.3 * y + 0.8))
    return 120 * inside if inside < 0 else min(620 * inside, 330 + level * (raised + rolling))


@cache
def heights() -> list[list[float]]:
    """The height at every corner of the cells, a row for each step north."""
    steps = [HALF * (2 * index / CELLS - 1) for index in range(CELLS + 1)]
    return [[height(x, y + 4) for x in steps] for y in steps]


def ground(x: float, y: float) -> float:
    """The height of a place read from what is kept, 0 over the sea."""
    column, row = ((value / HALF + 1) * CELLS / 2 for value in (x, y - 4))
    if not (0 <= column < CELLS and 0 <= row < CELLS):
        return 0.0
    left, low = int(column), int(row)
    past, up = column - left, row - low
    kept = heights()
    return max(0.0, (kept[low][left] * (1 - past) + kept[low][left + 1] * past) * (1 - up)
               + (kept[low + 1][left] * (1 - past) + kept[low + 1][left + 1] * past) * up)


def horizon(feet: float) -> float:
    """How far off, in miles, an aircraft so high is lost below the edge of the world: a wave that short goes nearly straight."""
    return 1.23 * (sqrt(MAST[2] + ground(*MAST[:2])) + sqrt(max(0, feet)))


def heard(x: float, y: float, feet: float) -> bool:
    """Whether the mast hears an aircraft: it is over the horizon, and no hill stands in the way."""
    away = hypot(x - MAST[0], y - MAST[1])
    if away > horizon(feet):
        return False
    foot = MAST[2] + ground(*MAST[:2])
    for step in range(1, 40):
        share = step / 40
        if ground(MAST[0] + share * (x - MAST[0]), MAST[1] + share * (y - MAST[1])) > foot + share * (feet - foot):
            return False
    return True
