"""The man who measures the floor: where he sets up his instrument, what it tells him, and where that leads his line.

He goes along one row, straight, for ever. An instrument that errs by chance errs again at every station, and an error in one
angle turns all that comes after, so the line that he plots leaves the row that he walks. A way that comes back to its first
station would show him by how much he is out. His never does.
"""

from functools import cache, cached_property
from math import cos, hypot, radians, sin

import numpy as np

DOORWAY, BY_THE_WELL = 1.36, 1.30                            # metres from the middle of a room to his stations
CORNERS = 3                                                  # stations to a room: a chain cannot be laid across a well
LENGTH_ERRS = 0.002                                          # metres


def stations(rooms, turn_by):
    """The places he sets up in, three to a room: inside the door he came by, beside the well, and before the next door."""
    placed = []
    for x, y, heading in rooms:
        inward, out = (np.array([cos(way), sin(way)]) for way in (heading, heading + turn_by))
        side = out - inward if turn_by else np.array([-sin(heading), cos(heading)])
        placed += [(x, y) - inward * DOORWAY, (x, y) + side / hypot(*side) * BY_THE_WELL, (x, y) + out * DOORWAY]
    return np.array(placed)


def measured(places, reads, seeds):
    """The same stations as an instrument that errs gives them, once for every seed. Each angle is out by chance by the ``reads``
    seconds of arc that its circle can be read to, and each length by two millimetres."""
    legs = np.diff(places, axis=0)
    chance = [np.random.default_rng(seed) for seed in seeds]
    headings = np.arctan2(legs[:, 1], legs[:, 0]) + np.cumsum([each.normal(0, radians(reads / 3600), len(legs)) for each in chance], 1)
    lengths = np.hypot(*legs.T) + [each.normal(0, LENGTH_ERRS, len(legs)) for each in chance]
    gone = np.cumsum(np.stack([np.cos(headings), np.sin(headings)], -1) * lengths[..., None], 1)
    return places[0] + np.concatenate([np.zeros((len(chance), 1, 2)), gone], 1), lengths


def closing_error(rooms, turn_by, reads, times=400):
    """How far from his first station he comes out on the average, when he is back at it, in metres."""
    places = stations(rooms, turn_by)
    there, _ = measured(np.vstack([places, places[:1]]), reads, range(times))
    return float(np.hypot(*(there[:, -1] - places[0]).T).mean())


class Survey:
    """One print's worth of his line. He has a single print and the rooms are all alike, so when he comes to its right edge he goes
    on from its left: a walk is as many rooms as the print is broad. ``rows_out`` is how many rows from his own his figures have
    him when he stops."""

    def __init__(self, library, beside, reads, across, rows_out):
        self.pitch, self.beside, self.reads, self.across, self.rows_out = library.pitch, beside, reads, across, rows_out

    @cached_property
    def straight(self):
        rooms = [(room * self.pitch, 0.0, 0.0) for room in range(130 * self.across)]
        return stations(rooms, 0.0)

    def strays(self, seed):
        """How many rows off his own he is by his figures at the end of every walk."""
        there, _ = measured(self.straight, self.reads, [seed])
        return there[0, CORNERS * self.across - 1::CORNERS * self.across, 1] / self.beside

    def stops(self, seed):
        """After how many walks his figures have him that many rows out, or ``None`` if they do not in time or lead him over the edge
        of the print first."""
        rows = self.strays(seed)
        there = np.flatnonzero(rows > self.rows_out - 0.03)
        if not len(there) or there[0] < 60 or rows[:there[0]].min() < -0.05 or np.diff(rows[40:there[0]]).min() < 0:
            return None
        return int(there[0]) + 1

    def print_of(self, number, first=0):
        """The survey on the print of a number, from 0. Which errors chance deals him nobody can say; of all it could, these are the
        ones that keep him on the print till he has come so far."""
        seed, found = first, -1
        while found < number:
            if seed - first > 3000 * (number + 1):
                raise ValueError(f"with READS of {self.reads} his line does not come {self.rows_out} rows out of his own on one print: "
                                 "take a coarser circle, or fewer ROWS_OUT")
            walks = self.stops(seed)
            found += walks is not None
            seed += 1
        return Print(self, seed - 1, walks)

    @cache
    def lost_after(self):
        """After how many rooms he is as likely as not in another row than his own by his figures: where half of all errors, which
        add up as the squares do, put him farther out than half way to the next."""
        turning, leg, left = radians(self.reads / 3600), self.pitch / CORNERS, 0.0
        for rooms in range(1, 100000):
            left += sum((leg * (CORNERS * rooms - back)) ** 2 for back in range(CORNERS))
            if 0.6745 * turning * left**0.5 > self.beside / 2:
                return rooms


class Print:
    """What he plots on one print: every station as his figures have it, and where he truly stands."""

    def __init__(self, survey, seed, walks):
        self.walks, self.across, self.pitch = walks, survey.across, survey.pitch
        there, lengths = measured(survey.straight, survey.reads, [seed])
        self.there, self.lengths, self.straight = there[0], lengths[0], survey.straight
        self.rooms = walks * self.across

    def walk(self, number):
        """The line of a walk, counted from 0, as it is plotted on the print: its stations and the first of the next walk."""
        first = number * CORNERS * self.across
        start = max(first - 1, 0)
        return self.there[start:first + CORNERS * self.across + 1] - (number * self.across * self.pitch, 0)

    def out(self):
        """How far from where he stands his figures put him at the end, in metres."""
        last = self.rooms * CORNERS - 1
        return float(np.hypot(*(self.there[last] - self.straight[last])))
