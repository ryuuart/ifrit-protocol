"""Fourteen flights over the island and round it, each flown once by a rule and then a function of the time alone.

An aircraft turns toward its next place by no more than so many degrees a second, and climbs and slows evenly to be there as it is
told to be. Times are seconds of the sky since two o'clock.
"""

from functools import cache
from math import atan2, cos, degrees, hypot, radians, sin, tan
from typing import NamedTuple

LAP = 1200.0                            # how long the sky goes on before it begins again
TURNS = 2.2                             # degrees a second


class State(NamedTuple):
    x: float
    y: float
    feet: float
    knots: float
    heading: float                      # degrees from north, clockwise
    climb: float                        # feet a minute


class Flight(NamedTuple):
    address: int
    name: str
    begins: float                       # when it is at the first of its places, or with `lands` when it is at the last
    places: tuple                       # miles east and north, feet, knots
    lands: bool = False


# One that waits goes round these as holds are flown: a minute straight, half a turn to the right, and the same back.
HOLD = [(-21.7, -26.1), (-28.6, -26.1), (-28.6, -22.8), (-21.7, -22.8)]
FLIGHTS = (
    Flight(0x4B17F2, "LQA327", 722, ((30, -62, 15000, 330), (23, -34, 8600, 280), (20, -12, 5600, 230), (15.6, 0, 4500, 180), (7, 0, 2500, 150), (0.6, 0, 340, 135)), True),
    Flight(0x3C4A91, "NOV118", 330, ((-34, -40, 11000, 300), (-4, -23, 6000, 240), (13, -13, 4200, 200), (12.4, 0, 3900, 170), (0.6, 0, 340, 135)), True),
    Flight(0x4CA8E5, "KTA904", 1021, ((-20, -66, 17000, 380), (10, -34, 10000, 290), (26, -17, 6500, 230), (17, 0, 4600, 180), (0.6, 0, 340, 135)), True),
    Flight(0x4B1A03, "LQA551", 1270, ((-66, 34, 13000, 330), (-34, 20, 8600, 280), (-14, 27, 8000, 250), (16, 27, 7000, 230), (28, 10, 5400, 200), (17, 0, 4600, 180), (0.6, 0, 340, 135)), True),
    Flight(0x3995C0, "BRV230", 1289, ((74, -34, 20000, 400), (44, -16, 12000, 310), (28, -6, 7000, 230), (18, 0, 4700, 180), (0.6, 0, 340, 135)), True),
    Flight(0x4784D7, "NOV642", 1720, ((40, 84, 23000, 420), (36, 42, 15000, 330), (30, 12, 7600, 250), (18, 0, 4700, 180), (0.6, 0, 340, 135)), True),
    Flight(0x4CC2B6, "KTA377", -355, ((-34, -47, 13000, 290), (-21, -33, 9500, 230), *((*HOLD[corner % 4], 9005 - 45 * corner, 220) for corner in range(30)))),
    Flight(0x502D1C, "LQA812", 410, ((-90, -8, 24000, 420), (-44, -14, 13000, 320), (-6, -24, 8000, 250), (20, -14, 5400, 210), (17, 0, 4600, 180), (0.6, 0, 340, 135))),
    Flight(0x406E7A, "NOV205", 60, ((-1.5, 0, 340, 150), (-9, -0.5, 3200, 210), (-22, -9, 8500, 290), (-60, -34, 21000, 420), (-120, -70, 29000, 440))),
    Flight(0x4B1C48, "LQA640", 180, ((-1.5, 0, 340, 150), (-8, -0.6, 3000, 210), (-13, -9, 6500, 270), (2, -24, 13000, 340), (36, -56, 24000, 430), (90, -110, 31000, 450))),
    Flight(0x3950D3, "BRV017", 318, ((-1.5, 0, 340, 150), (-9, -0.4, 3400, 210), (-15, -5, 5600, 250), (-33, 6, 12500, 330), (-62, 40, 25000, 430), (-110, 90, 31000, 450))),
    Flight(0xA3E1F0, "TRN71", -300, ((-80, 52, 23000, 440), (0, 33, 23000, 440), (120, 6, 23000, 440))),
    Flight(0x71BE24, "SVA408", -160, ((60, 70, 21000, 430), (22, 23, 21000, 430), (-60, -80, 21000, 430))),
    Flight(0x8963A9, "QEL9", -127, ((-60, -281.58, 41000, 470), (60, -281.58, 41000, 470))),
)


def turned(heading: float, toward: float) -> float:
    """How many degrees, and which way, it is from one heading to another."""
    return (toward - heading + 180) % 360 - 180


@cache
def flown(address: int) -> tuple[float, tuple[State, ...]]:
    """When a flight begins, and where it is at every second from then on."""
    flight = next(each for each in FLIGHTS if each.address == address)
    x, y, feet, knots = flight.places[0]
    heading = degrees(atan2(flight.places[1][0] - x, flight.places[1][1] - y))
    states, place = [State(x, y, feet, knots, heading % 360, 0)], 1
    while place < len(flight.places) and len(states) < 2 * LAP:
        to_x, to_y, to_feet, to_knots = flight.places[place]
        away, bearing = hypot(to_x - x, to_y - y), degrees(atan2(to_x - x, to_y - y))
        if place + 1 < len(flight.places):          # it turns ahead of a corner, as far off as the turn is wide
            after_x, after_y, *_ = flight.places[place + 1]
            corner = abs(turned(bearing, degrees(atan2(after_x - to_x, after_y - to_y))))
            lead = knots / 3600 / radians(TURNS) * tan(radians(min(corner, 150) / 2))
        else:
            lead = knots / 3600
        if away <= max(lead, knots / 3600):
            place += 1
            continue
        heading += max(-TURNS, min(TURNS, turned(heading, bearing)))
        seconds = max(1.0, (away - lead) / knots * 3600)
        climb, knots = (to_feet - feet) / seconds, knots + (to_knots - knots) / seconds
        feet += climb
        x, y = x + knots / 3600 * sin(radians(heading)), y + knots / 3600 * cos(radians(heading))
        states.append(State(x, y, feet, knots, heading % 360, 60 * climb))
    begins = flight.begins - (len(states) - 1 if flight.lands else 0)
    return begins, tuple(states)


def state(address: int, time: float) -> State | None:
    """Where a flight is at a time, or `None` before it is there and after it has landed or is far away."""
    begins, states = flown(address)
    at = time - begins
    if not 0 <= at < len(states) - 1:
        return None
    here, there, past = states[int(at)], states[int(at) + 1], at % 1
    mixed = [a + past * (b - a) for a, b in zip(here, there)]
    return State(*mixed[:4], (here.heading + past * turned(here.heading, there.heading)) % 360, mixed[5])
