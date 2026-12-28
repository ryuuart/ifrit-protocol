"""The tide of the chart: how high the water stands over the datum, when it is high, and what the stream at a place does by the hour."""

from math import cos, tau

import numpy as np

from .field import HOURS, MILE, NEAPS, RANGE
from .sea import sea

HIGH_WATER = HOURS / 4                          # the hour of the round at which the water is highest: it has risen all the time that the tide ran east
LEVELS = (("High water, springs", RANGE), ("High water, neaps", RANGE * (0.5 + NEAPS / 2)), ("Mean level", RANGE / 2), ("Low water, neaps", RANGE * (0.5 - NEAPS / 2)), ("Low water, springs", 0.0))


def rise(hour: float, share: float = 1.0) -> float:
    """How many metres the water stands over the datum at an hour, at springs or at a share of them."""
    return RANGE / 2 * (1 + share * cos(tau * (hour - HIGH_WATER) / HOURS))


def from_high_water(hour: float) -> float:
    """How many hours after high water it is, below nothing before it."""
    return (hour - HIGH_WATER + HOURS / 2) % HOURS - HOURS / 2


def told(hour: float) -> str:
    """An hour as a tide table says it."""
    after = from_high_water(hour)
    hours, minutes = divmod(round(abs(after) * 60), 60)
    return "High water" if hours == 0 and minutes < 8 else f"{hours} h {minutes:02d} {'after' if after > 0 else 'before'} high water"


def stream(places: np.ndarray, hour: float, share: float = 1.0) -> np.ndarray:
    """How fast the water goes at some places, in knots across and down, the tide's part of it at a share of springs."""
    here = sea()
    steady, *turned = here.ways
    _, *much = here.turned(hour)
    return (here.grid.at(steady, places) + share * sum(each * here.grid.at(way, places) for each, way in zip(much, turned))) / MILE


def bearing(way: np.ndarray) -> np.ndarray:
    """A way over the page, across and down, as degrees clockwise from north."""
    return np.degrees(np.arctan2(way[..., 0], -way[..., 1])) % 360


def set_and_rate(place: tuple[float, float]) -> list[tuple[int, float, float, float]]:
    """What a tidal diamond's table says: for each hour from six before high water to six after, where the stream goes, and how fast at springs and at neaps."""
    rows = []
    for after in range(-6, 7):
        springs, neaps = (stream(np.array([place]), HIGH_WATER + after, share)[0] for share in (1.0, NEAPS))
        rows.append((after, float(bearing(springs)), float(np.hypot(*springs)), float(np.hypot(*neaps))))
    return rows
