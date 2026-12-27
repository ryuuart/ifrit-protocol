"""One day's light on the earth, worked out from the date: where the sun stands overhead, how high it is seen, when it rises.

Hours are of Greenwich and run from 0 to 24, latitudes and longitudes are in
degrees, north and east. A few minutes of a sunrise and a few tenths of a
degree of the sun are all that is lost to the short formulas.
"""

from datetime import date
from math import acos, asin, cos, degrees, pi, radians, sin, tau
from typing import NamedTuple

import numpy as np


class City(NamedTuple):
    name: str
    latitude: float
    longitude: float
    ahead: float                                # how many hours its clocks are ahead of Greenwich on this day


CITIES = [
    City("Tromsø", 69.65, 18.96, 1), City("Reykjavík", 64.15, -21.94, 0), City("London", 51.51, -0.13, 0),
    City("Zürich", 47.37, 8.54, 1), City("New York", 40.71, -74.01, -5), City("Tokyo", 35.68, 139.69, 9),
    City("Delhi", 28.61, 77.21, 5.5), City("Singapore", 1.35, 103.82, 8), City("Nairobi", -1.29, 36.82, 3),
    City("São Paulo", -23.55, -46.63, -3), City("Cape Town", -33.92, 18.42, 2), City("Ushuaia", -54.80, -68.30, -3),
]
HORIZON = -0.833                                # where the sun's middle is as its upper edge comes up, bent light included


class Day:
    """A date's sun. ``north`` is the latitude it stands over, and ``late`` how many hours after 12 it is highest at Greenwich."""

    def __init__(self, on: date) -> None:
        self.date = on
        year = tau * (on.timetuple().tm_yday - 81) / 365.24
        since = tau * ((on - date(on.year - 1, 12, 21)).days % 365.24) / 365.24
        self.north = -degrees(asin(sin(radians(23.44)) * cos(since)))
        self.late = -(9.87 * sin(2 * year) - 7.53 * cos(year) - 1.5 * sin(year)) / 60

    def overhead(self, hour: float) -> float:
        """The longitude that has the sun due north or south at an hour."""
        return (-15 * (hour - 12 - self.late) + 180) % 360 - 180

    def height(self, latitude, longitude, hour):
        """How many degrees the sun stands over the horizon somewhere, for numbers or for arrays of them."""
        away = np.radians(np.asarray(longitude) - (-15 * (np.asarray(hour) - 12 - self.late)))
        here, sun = np.radians(latitude), radians(self.north)
        return np.degrees(np.arcsin(np.sin(here) * sin(sun) + np.cos(here) * cos(sun) * np.cos(away)))

    def length(self, city: City) -> float:
        """How many hours of a city's day the sun is up."""
        here, sun = radians(city.latitude), radians(self.north)
        turn = (sin(radians(HORIZON)) - sin(here) * sin(sun)) / (cos(here) * cos(sun))
        return 0.0 if turn > 1 else 24.0 if turn < -1 else 24 * acos(turn) / pi

    def rises(self, city: City) -> float:
        """The hour of Greenwich at which the sun comes up somewhere, and :meth:`length` later it goes down."""
        return 12 + self.late - city.longitude / 15 - self.length(city) / 2

    def is_up(self, city: City, hour: float) -> bool:
        return bool(self.height(city.latitude, city.longitude, hour) > HORIZON)


def clock(hours: float) -> str:
    """Hours as a clock shows them, over midnight either way."""
    minutes = round(60 * hours) % 1440
    return f"{minutes // 60:02}:{minutes % 60:02}"


def span(hours: float) -> str:
    """A length of time, in hours and minutes."""
    return f"{round(60 * hours) // 60} h {round(60 * hours) % 60:02}"
