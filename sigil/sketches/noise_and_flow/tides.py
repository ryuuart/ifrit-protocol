"""The tide of the chart: how high the water stands over the datum, when it is high, and what the stream at a place does by the hour."""

from math import ceil, cos, floor, tau

import numpy as np

from .field import HOURS, MILE, NEAPS, RANGE
from .sea import sea

HIGH_WATER = HOURS / 4                          # the hour of the round at which the water is highest: it has risen all the time that the tide ran east
#: Which way a figure of each kind is cut, 1 for up and -1 for down: to the side on which a ship that believes it is safe.
SAFE = {"depth": -1, "dries": 1, "rate": 1, "range": -1, "no less": 1, "no more": -1}
SLACK = 0.05                                    # knots: a stream under this is told as none
LEVELS = (("High water, springs", RANGE), ("High water, neaps", RANGE * (0.5 + NEAPS / 2)), ("Mean level", RANGE / 2), ("Low water, neaps", RANGE * (0.5 - NEAPS / 2)), ("Low water, springs", 0.0))


def safe(value: float, kind: str, step: float = 1.0) -> float:
    """A measure cut to whole steps on the safe side for what it is: less water than there is, more ground, a faster stream, a nearer light."""
    return (ceil(value / step - 1e-6) if SAFE[kind] > 0 else floor(value / step + 1e-6)) * step


def knots(fast: float) -> str:
    return f"{safe(fast, 'rate', 0.1):.1f}"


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


def is_another(springs: np.ndarray, neaps: np.ndarray) -> bool:
    """Whether a stream goes more than twenty degrees another way at neaps than at springs, so that nothing between the two can be told from them."""
    apart = (float(bearing(springs)) - float(bearing(neaps)) + 180) % 360 - 180
    return abs(apart) > 20 and min(np.hypot(*springs), np.hypot(*neaps)) > SLACK


def set_and_rate(place: tuple[float, float]) -> list[tuple[int, np.ndarray, np.ndarray]]:
    """What a tidal diamond's table is made from: for each hour from six before high water to six after, the stream at springs and at neaps, in knots across and down."""
    return [(after, *(stream(np.array([place]), HIGH_WATER + after, share)[0] for share in (1.0, NEAPS))) for after in range(-6, 7)]
