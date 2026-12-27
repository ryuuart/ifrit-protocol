"""The tide that every window tells of: two bodies that pull, one twice in 12.42 hours and one twice in 12, and where it stands still."""

from math import cos, tau

import numpy as np

MOON, SUN = (1.86, 12.42, 4.1), (0.58, 12.0, 5.0)       # how high, how long between two, and when it was highest: metres and hours
HOURS = np.linspace(0, 24, 289)


def height(hour):
    """How high the water stands, in metres over its mean."""
    return sum(high * np.cos(tau * (hour - first) / long) for high, long, first in (MOON, SUN))


def slack() -> list[tuple[float, float]]:
    """The hours of the day at which it turns, and how high it is then."""
    fine = np.linspace(0, 24, 5761)
    rise = np.diff(height(fine))
    turns = fine[1:-1][np.sign(rise[1:]) != np.sign(rise[:-1])]
    return [(float(hour), float(height(hour))) for hour in turns]


def clock(hour: float) -> str:
    minutes = round(hour * 60) % 1440
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def pressure(hour: float) -> float:
    """The glass, in hectopascals: it falls slowly through the day, with the small tide of the air on it."""
    return 1019.5 - 0.42 * hour + 1.1 * cos(tau * (hour - 10) / 12)
