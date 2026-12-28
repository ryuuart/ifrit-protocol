"""The frames an aircraft calls out, 112 bits each, made and read: what it is called, where it is, how fast it goes.

A frame is 5 bits of downlink format, 3 of capability, 24 of the aircraft's address, 56 of what is said and 24 of parity. Every
aircraft sends these many times a minute to whoever listens: they are Mode S extended squitters, and the whole of it is called ADS-B. Nothing but Python's own library is needed.
"""

from collections.abc import Iterator
from math import acos, cos, floor, pi, radians
from typing import NamedTuple

BITS, BYTES = 112, 14
GENERATOR = 0x1FFF409                   # what a frame is divided by. The rest is 0 where every bit is as it was sent
LETTERS = "#ABCDEFGHIJKLMNOPQRSTUVWXYZ##### ###############0123456789######"
ZONES = 60                              # of latitude from the equator round to the equator, in an even frame. An odd one has 59
PLACES = 1 << 17                        # how many places a zone is told apart in
APART = 10.0                            # seconds between an even and an odd frame past which the two are no pair

# The fields of a frame that says a position, each as its name, its first bit and how many it has.
FORMAT, CAPABILITY, ADDRESS, SAID, PARITY = ("downlink format", 0, 5), ("capability", 5, 3), ("address", 8, 24), ("said", 32, 56), ("parity", 88, 24)
TYPE, ALTITUDE, ODD, LATITUDE, LONGITUDE = ("type code", 32, 5), ("altitude", 40, 12), ("CPR format", 53, 1), ("latitude", 54, 17), ("longitude", 71, 17)
POSITION = (FORMAT, CAPABILITY, ADDRESS, TYPE, ("surveillance status", 37, 2), ("antenna", 39, 1), ALTITUDE, ("time sync", 52, 1), ODD, LATITUDE, LONGITUDE, PARITY)

_STEPS = []
for _byte in range(256):
    _rest = _byte << 16
    for _ in range(8):
        _rest = _rest << 1 ^ (GENERATOR if _rest & 0x800000 else 0)
    _STEPS.append(_rest & 0xFFFFFF)


def remainder(frame: bytes) -> int:
    """What is left of a frame divided by the generator: 0 for one that came as it was sent."""
    rest = 0
    for byte in frame[:-3]:
        rest = (rest << 8 & 0xFFFFFF) ^ _STEPS[rest >> 16 ^ byte]
    return rest ^ int.from_bytes(frame[-3:])


def bits(frame: bytes, field: tuple[str, int, int]) -> int:
    """The number that a field of a frame holds."""
    _, first, count = field
    return int.from_bytes(frame) >> (len(frame) * 8 - first - count) & ((1 << count) - 1)


def framed(address: int, said: int) -> bytes:
    """A whole frame round 56 bits, with its parity."""
    body = (17 << 83 | 5 << 80 | address << 56 | said).to_bytes(11)
    return body + remainder(body + b"\0\0\0").to_bytes(3)


def zones_of_longitude(latitude: float) -> int:
    """How many zones there are round the world at a latitude, fewer toward the poles, so that they stay about as wide."""
    if abs(latitude) >= 87:
        return 2 if abs(latitude) == 87 else 1
    return floor(2 * pi / acos(1 - (1 - cos(pi / (2 * 15))) / cos(radians(latitude)) ** 2))


# What an aircraft says.

def name_frame(address: int, name: str) -> bytes:
    said = 4 << 51 | 3 << 48
    for place, letter in enumerate(f"{name:8.8}"):
        said |= LETTERS.index(letter) << 42 - 6 * place
    return framed(address, said)


def zoned(latitude: float, longitude: float, odd: int) -> tuple[int, int]:
    """Where in its zone a place is, as the two numbers a frame has room for."""
    high = 360 / (ZONES - odd)
    up = floor(PLACES * (latitude % high) / high + 0.5)
    wide = 360 / max(1, zones_of_longitude(high * (up / PLACES + latitude // high)) - odd)
    return up % PLACES, floor(PLACES * (longitude % wide) / wide + 0.5) % PLACES


def position_frame(address: int, latitude: float, longitude: float, altitude: float | None, odd: int) -> bytes:
    """A place inside its zone and a height in steps of 25 feet, or 0 for a height that is not known."""
    step = 0 if altitude is None else round((altitude + 1000) / 25)
    height = step >> 4 << 5 | 1 << 4 | step & 15 if step else 0
    up, along = zoned(latitude, longitude, odd)
    return framed(address, 11 << 51 | height << 36 | odd << 34 | up << 17 | along)


def speed_frame(address: int, east: float, north: float, climb: float) -> bytes:
    """How many knots it goes east and north, and how many feet it climbs in a minute."""
    def signed(value: float, room: int) -> int:
        return (value < 0) << room | min((1 << room) - 1, round(abs(value)) + 1)
    return framed(address, 19 << 51 | 1 << 48 | signed(east, 10) << 32 | signed(north, 10) << 21 | signed(climb / 64, 9) << 10)


def standing_frame(address: int) -> bytes:
    """What it is fitted with, which nothing here reads."""
    return framed(address, 31 << 51 | 0x30_2000_0000)


# What a frame says.

class Name(NamedTuple):
    address: int
    name: str


class Position(NamedTuple):
    address: int
    altitude: int | None
    odd: int
    up: int
    along: int


class Speed(NamedTuple):
    address: int
    east: int
    north: int
    climb: int


def read(frame: bytes) -> Name | Position | Speed | None:
    """What a frame says, or `None` for a kind that is not read here. One that did not come as it was sent is refused."""
    if len(frame) != BYTES:
        raise ValueError(f"{len(frame)} bytes are no frame of {BYTES}")
    if rest := remainder(frame):
        raise ValueError(f"parity leaves {rest:06X}")
    address, said, kind = bits(frame, ADDRESS), bits(frame, SAID), bits(frame, TYPE)
    if 1 <= kind <= 4:
        return Name(address, "".join(LETTERS[said >> 42 - 6 * place & 63] for place in range(8)).strip())
    if 9 <= kind <= 18:
        height = bits(frame, ALTITUDE)
        return Position(address, 25 * (height >> 5 << 4 | height & 15) - 1000 if height & 16 else None,
                        bits(frame, ODD), bits(frame, LATITUDE), bits(frame, LONGITUDE))
    if kind == 19:
        def signed(first: int, room: int) -> int:
            value = said >> first & (1 << room) - 1
            return (1 - value if said >> first + room & 1 else value - 1)
        return Speed(address, signed(32, 10), signed(21, 10), 64 * signed(10, 9))
    return None


def latitudes(position: Position) -> Iterator[float]:
    """Every latitude that one frame may mean: one in each zone."""
    high = 360 / (ZONES - position.odd)
    for zone in range(-15, 15):
        yield high * (zone + position.up / PLACES)


def placed(even: Position, odd: Position, newest: int) -> tuple[float, float] | None:
    """The one place an even and an odd frame agree on, or `None` where the two lie in different zones of longitude."""
    both = [even, odd]
    zone = floor((59 * even.up - 60 * odd.up) / PLACES + 0.5)
    ups = [360 / (ZONES - each.odd) * (zone % (ZONES - each.odd) + each.up / PLACES) for each in both]
    ups = [up - 360 if up >= 270 else up for up in ups]
    around = zones_of_longitude(ups[0])
    if around != zones_of_longitude(ups[1]):
        return None
    turn = floor((even.along * (around - 1) - odd.along * around) / PLACES + 0.5)
    count = max(1, around - newest)
    along = 360 / count * (turn % count + both[newest].along / PLACES)
    return ups[newest], along - 360 if along >= 180 else along
