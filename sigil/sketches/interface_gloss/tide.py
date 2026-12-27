"""The tide that every window tells of: two bodies that pull, one twice in 12.42 hours and one twice in 12, and where it stands still."""

from math import cos, tau

import numpy as np

MONTH = 29.53                                           # the days from one new moon to the next
MOON, SUN = (1.86, 12.42, 4.1), (0.58, 12.0, 5.0)       # how high, how long between two, and when it was highest: metres and hours


def height(hour):
    """How high the water stands, in metres over its mean."""
    return sum(high * np.cos(tau * (hour - first) / long) for high, long, first in (MOON, SUN))


def slack(hours: float = 24, first: float = 0) -> list[tuple[float, float]]:
    """The hours at which it turns, of so many from the ``first`` on, and how high it is at each."""
    fine = np.linspace(first, first + hours, round(240 * hours) + 1)
    rise = np.diff(height(fine))
    turns = fine[1:-1][np.sign(rise[1:]) != np.sign(rise[:-1])]
    return [(float(hour), float(height(hour))) for hour in turns]


def springs(day: float) -> bool:
    """Whether the two bodies pull together on a day, so that the tide goes far, or against one another."""
    high = max(abs(level) for _, level in slack(30, 24 * day))
    return high > MOON[0]


def neap() -> int:
    """The day of the month on which the tide goes least far."""
    return min(range(28), key=lambda day: max(abs(level) for _, level in slack(30, 24 * day)))


def clock(hour: float) -> str:
    minutes = round(hour * 60) % 1440
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def pressure(hour: float) -> float:
    """The glass, in millibars: it falls all day, as before a gale, with the small tide of the air on it."""
    return 1026.0 - 1.05 * hour + 1.1 * cos(tau * (hour - 10) / 12)


def wind(hour: float) -> float:
    """The wind, in knots: it freshens as the glass falls, and more by day."""
    return 9 + 0.7 * hour - 5 * cos(tau * (hour - 3) / 24)


def swell(hour: float) -> float:
    """The swell, in metres, which comes some hours after the wind that raised it."""
    return 0.5 + 0.11 * wind(max(hour - 5, 0))
