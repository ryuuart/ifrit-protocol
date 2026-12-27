"""One day's light on the earth, worked out from the date: where the sun stands overhead, how high it is seen, when it rises.

Hours are of Greenwich and run from 0 to 24, latitudes and longitudes are in
degrees, north and east. A minute or two of a sunrise and a hundredth or two
of a degree of the sun are all that is lost to the short formulas.
"""

from datetime import date, datetime, time
from math import acos, asin, atan2, cos, degrees, pi, radians, sin, tau
from typing import NamedTuple
from zoneinfo import ZoneInfo

import numpy as np


class City(NamedTuple):
    name: str
    latitude: float
    longitude: float
    zone: str                                   # what its clocks go by, summer time included


CITIES = [
    City("Tromsø", 69.65, 18.96, "Europe/Oslo"), City("Reykjavík", 64.15, -21.94, "Atlantic/Reykjavik"),
    City("London", 51.51, -0.13, "Europe/London"),
    City("Zürich", 47.37, 8.54, "Europe/Zurich"), City("New York", 40.71, -74.01, "America/New_York"),
    City("Tokyo", 35.68, 139.69, "Asia/Tokyo"), City("Delhi", 28.61, 77.21, "Asia/Kolkata"),
    City("Singapore", 1.35, 103.82, "Asia/Singapore"), City("Nairobi", -1.29, 36.82, "Africa/Nairobi"),
    City("São Paulo", -23.55, -46.63, "America/Sao_Paulo"), City("Cape Town", -33.92, 18.42, "Africa/Johannesburg"),
    City("Ushuaia", -54.80, -68.30, "America/Argentina/Ushuaia"),
]
HORIZON = -0.833                                # where the sun's middle is as its upper edge comes up, bent light included


class Day:
    """A date's sun. ``north`` is the latitude it stands over, and ``late`` how many hours after 12 it is highest at Greenwich."""

    def __init__(self, on: date) -> None:
        self.date = on
        days = (on - date(2000, 1, 1)).days     # noon to noon
        # The earth goes faster where it is nearer the sun, so the sun runs ahead of and behind its mean place along the tilted path.
        mean, nearest, tilt = radians(280.460 + 0.9856474 * days), radians(357.528 + 0.9856003 * days), radians(23.439)
        along = mean + radians(1.915) * sin(nearest) + radians(0.020) * sin(2 * nearest)
        self.north = degrees(asin(sin(tilt) * sin(along)))
        east = atan2(cos(tilt) * sin(along), cos(along))
        self.late = ((east - mean + pi) % tau - pi) * 12 / pi

    @property
    def title(self) -> str:
        """What a day like it is called north of the equator, by where the sun stands over the earth."""
        far = abs(self.north)
        return "Day equals night" if far < 0.35 else "A day of the year" if far < 23.42 else "The longest day" if self.north > 0 else "The shortest day"

    def ahead(self, city: City) -> float:
        """How many hours the clocks of a city are ahead of Greenwich at noon of the day."""
        return datetime.combine(self.date, time(12), ZoneInfo(city.zone)).utcoffset().total_seconds() / 3600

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

    def times(self, city: City) -> tuple[str, str]:
        """When the sun comes up and when it goes down by the clocks of a city, or a dash for each where it does neither."""
        if not 0 < self.length(city) < 24:
            return "—", "—"
        up = self.rises(city) + self.ahead(city)
        return clock(up), clock(up + self.length(city))

    def lasts(self, city: City) -> str:
        """The length of a city's day in words."""
        length = self.length(city)
        return "none" if not length else "all day" if length == 24 else span(length)

    def is_up(self, city: City, hour: float) -> bool:
        return bool(self.height(city.latitude, city.longitude, hour) > HORIZON)


def clock(hours: float) -> str:
    """Hours as a clock shows them, over midnight either way."""
    minutes = round(60 * hours) % 1440
    return f"{minutes // 60:02}:{minutes % 60:02}"


def span(hours: float) -> str:
    """A length of time, in hours and minutes."""
    return f"{round(60 * hours) // 60} h {round(60 * hours) % 60:02}"
