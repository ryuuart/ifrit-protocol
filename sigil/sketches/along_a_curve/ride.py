"""What rides the line: how fast it goes there, which way it is pushed, and from that which way is up."""

from dataclasses import dataclass
from functools import cached_property

import numpy as np

from sigil import curves
from sigil.curves import Frame

from along_a_curve.layout import ELEMENTS, smooth

GRAVITY = 9.81
CHAIN, CREST = 4.0, 3.0                 # metres a second on the lift, and over its top
RUBBING = 0.018                         # metres of height that a metre of track takes
EASE = 2.6                              # metres of line over which a roll is spread
COUNT = 720


def unit(ways):
    return ways / np.linalg.norm(ways, axis=-1, keepdims=True)


def change(values, step):
    """How much a run of values round the closed line changes for each metre."""
    return (np.roll(values, -1, 0) - np.roll(values, 1, 0)) / (2 * step)


def spread(values, step, wide):
    """A run of values round the closed line, each mixed with its neighbours for ``wide`` metres about."""
    waves = np.fft.rfft(values, axis=0)
    turns = np.arange(len(waves)) / (len(values) * step)
    return np.fft.irfft((waves.T * np.exp(-2 * (np.pi * turns * wide) ** 2)).T, len(values), axis=0)


def dot(one, other):
    return (one * other).sum(-1, keepdims=True)


PLACES = smooth([place for element in ELEMENTS for place in element.places], COUNT)
POINTS = [tuple(place) for place in PLACES.tolist()]
CARRIED, UPRIGHT = curves.curve(POINTS, closed=True), curves.curve(POINTS, closed=True, upright=True)
LENGTH = CARRIED.length()
STEP = LENGTH / COUNT
AT = np.arange(COUNT) * STEP            # the distance of each place

AHEAD = unit(change(PLACES, STEP))
BEND = spread(change(AHEAD, STEP), STEP, .8)
LEVEL = unit(np.array([0., 1, 0]) - AHEAD * AHEAD[:, 1:2])      # as near to the vertical as is square to the line
SIDE = np.cross(AHEAD, LEVEL)

# Where each element begins, as the distance of the place nearest its first.
STARTS = {element.name: float(AT[np.linalg.norm(PLACES - element.places[0], axis=1).argmin()]) for element in ELEMENTS}
STARTS["Station"] = 0.0
ENDS = dict(zip(STARTS, [*list(STARTS.values())[1:], LENGTH]))
TOP = int(PLACES[:, 1].argmax())

SPEED = np.sqrt(2 * GRAVITY * np.maximum(PLACES[TOP, 1] - PLACES[:, 1] - RUBBING * ((AT - AT[TOP]) % LENGTH), 0) + CREST ** 2)
SPEED[:TOP] = CHAIN
TIMES = np.concatenate([[0], np.cumsum(STEP / SPEED)])          # when each place is passed, and the lap at the end

# What a rider is pushed by, in g: the seat holds him up, and turns him where the line turns. It is square to the line.
PUSH = SPEED[:, None] ** 2 * BEND / GRAVITY + np.array([0., 1, 0])
PUSH -= dot(PUSH, AHEAD) * AHEAD


def _banked():
    """How far the track is rolled about the line at each place, in radians from the frame that is carried along it.

    ``curves.curve`` takes no such number, so the roll is worked out here, and what follows it is made in ``track`` by places.
    Rolled from the carried frame it runs on through a loop, where the vertical has no answer.
    """
    wanted = LEVEL.copy()
    for element in ELEMENTS:
        within = (AT >= STARTS[element.name]) & (AT < ENDS[element.name])
        if element.bank == "pushed":
            wanted[within] = unit(PUSH[within])
        elif element.bank == "banked":
            # A crest that is crossed faster than a thing falls pushes down, and to lean to that would turn the train over.
            wanted[within] = unit((dot(PUSH, SIDE) * SIDE + np.maximum(dot(PUSH, LEVEL), .7) * LEVEL)[within])
    places = curves.along(CARRIED, COUNT)
    up, right = np.array([place.up for place in places]), np.array([place.right for place in places])
    roll = np.unwrap(np.arctan2(dot(wanted, right), dot(wanted, up))[:, 0])
    whole = np.round((roll[-1] - roll[0]) / (2 * np.pi)) * 2 * np.pi * np.arange(COUNT) / COUNT
    return spread(roll - whole, STEP, EASE) + whole


ROLL = _banked()


def _stood(curve, roll=None):
    """Which way is up at each place, as a curve has it, rolled about the line where a roll is given."""
    places = curves.along(curve, COUNT)
    up, right = np.array([place.up for place in places]), np.array([place.right for place in places])
    return up if roll is None else np.cos(roll)[:, None] * up + np.sin(roll)[:, None] * right


@dataclass(frozen=True, eq=False)
class Run:
    """A line with an up of its own at each of its points, which lie at even distances: what a curve has no word for."""

    points: np.ndarray
    ups: np.ndarray
    closed: bool = False

    @cached_property
    def curve(self) -> curves.Curve:
        return curves.curve(self.points.tolist(), closed=self.closed)

    @property
    def length(self) -> float:
        return self.curve.length()

    @cached_property
    def sides(self):
        """Which way is right at each point."""
        points = self.points
        ahead = np.roll(points, -1, 0) - np.roll(points, 1, 0) if self.closed else np.gradient(points, axis=0)
        return unit(np.cross(ahead, self.ups))

    def place(self, distance) -> Frame:
        """The place so many metres along, standing as the ups have it."""
        on = curves.on_curve(self.curve, float(distance))
        many = len(self.points)
        at = distance % self.length / self.length * many if self.closed else np.clip(distance / self.length, 0, 1) * (many - 1)
        before, share = int(at) % many, at % 1
        up = self.ups[before] * (1 - share) + self.ups[(before + 1) % many] * share
        ahead = np.array(on.forward)
        up = unit(up - up @ ahead * ahead)
        return Frame(on.position, on.forward, tuple(up.tolist()), tuple(np.cross(ahead, up).tolist()))

    def places(self, count, start=0.0, end=None):
        """So many places at even distances, from one distance to another."""
        end = self.length if end is None else end
        return [self.place(distance) for distance in np.linspace(start, end, count, endpoint=not (self.closed and end - start >= self.length))]


#: The line with its up settled by each of the two words a curve has, and by the push.
RUNS = {"Carried": Run(PLACES, _stood(CARRIED), True), "Upright": Run(PLACES, _stood(UPRIGHT), True),
        "Banked": Run(PLACES, _stood(CARRIED, ROLL), True)}
RIDE = RUNS["Banked"]


def beside(place: Frame, right=0.0, up=0.0, ahead=0.0):
    """The point so far to the right of a place, over it and ahead of it."""
    return tuple(at + right * r + up * u + ahead * f for at, r, u, f in zip(place.position, place.right, place.up, place.forward))


def distance_at(time) -> float:
    """How far the lead car has gone so many seconds after it left the station."""
    laps, time = divmod(time, TIMES[-1])
    return float(np.interp(time, TIMES, np.arange(COUNT + 1) * STEP))


def reading(values, distance) -> float:
    """What a run of values round the line comes to at a distance."""
    return float(np.interp(distance % LENGTH, np.append(AT, LENGTH), np.append(values, values[0])))


def lean(ups):
    """How far each place leans from the vertical to its right, in degrees."""
    return np.degrees(np.arctan2(dot(ups, SIDE), dot(ups, LEVEL))[:, 0])


def felt(ups):
    """What a rider is pushed by at each place, in g: through the seat, and to the right."""
    return dot(PUSH, ups)[:, 0], dot(PUSH, np.cross(AHEAD, ups))[:, 0]


def rolled(ups):
    """How many degrees a metre each place is rolled past the next, over what the line's own bend asks for."""
    following = np.roll(ups, -1, 0)
    ahead = np.roll(AHEAD, -1, 0)
    kept = unit(ups - dot(ups, ahead) * ahead)
    return np.degrees(np.arctan2(dot(np.cross(kept, following), ahead), dot(kept, following))[:, 0]) / STEP
