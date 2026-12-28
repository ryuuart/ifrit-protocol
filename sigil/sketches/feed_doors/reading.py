"""What each of the ways an aircraft is told of is read by, and what is so of the sky by all that was heard."""

import json
import struct
from collections.abc import Iterator
from math import atan2, degrees, hypot
from typing import Any

from sigil.feed import osc

from feed_doors import frames
from feed_doors.frames import APART, Name, Position, Speed, placed
from feed_doors.writing import FACTS, STAMP, Report

MOTION = "speed", "heading", "climb"


def unstamped(raw: bytes) -> tuple[float, bytes]:
    """When a frame was heard, and the frame."""
    return STAMP.unpack_from(raw)[0] / 1000, raw[STAMP.size:]


Place = tuple[float, float] | None      # a latitude and a longitude, where they are known


class Pairs:
    """The halves of its place that each aircraft sent last, and the place that two of them agree on."""

    def __init__(self) -> None:
        self.halves: dict[tuple[int, int], tuple[float, Position]] = {}

    def __call__(self, at: float, half: Position) -> Place:
        self.halves[half.address, half.odd] = at, half
        other = half.address, 1 - half.odd
        before, last = self.halves.get(other, (at, None))
        if last is None or abs(at - before) > APART:
            return None
        pair = (last, half) if half.odd else (half, last)
        return placed(*pair, half.odd)


class Frames:
    """A report from frames that each hold a part of it, whenever two of them say where the aircraft is."""

    def __init__(self) -> None:
        self.pairs, self.known = Pairs(), dict.fromkeys(MOTION, 0) | {"flight": ""}

    def __call__(self, raw: bytes) -> Iterator[Report]:
        at, frame = unstamped(raw)
        match frames.read(frame):
            case Name() as said:
                self.known["flight"] = said.name
            case Speed() as said:
                self.known |= motion(said)
            case Position() as said:
                if where := self.pairs(at, said):
                    yield self.report(at, said, where)

    def report(self, at: float, said: Position, where: tuple[float, float]) -> Report:
        return Report(at, said.address, self.known["flight"], *where, said.altitude, *(self.known[fact] for fact in MOTION))


def motion(said: Speed) -> dict[str, float]:
    return {"speed": hypot(said.east, said.north), "heading": degrees(atan2(said.east, said.north)) % 360, "climb": said.climb}


def from_json(raw: bytes) -> Report:
    said = json.loads(raw)
    said["address"] = int(said["address"], 16)
    trail = said.get("trail", ())
    said["trail"] = tuple(map(tuple, trail))
    return Report(**said)


class Gathered:
    """A report from OSC messages that each hold one fact. It is whole as the time comes, which is sent last."""

    def __init__(self) -> None:
        self.known: dict[str, Any] = {}

    def __call__(self, raw: bytes) -> Iterator[Report]:
        for address, arguments in osc(raw):
            _, aircraft, name = address.split("/")
            self.known["address"] = int(aircraft, 16)
            match name, arguments:
                case "place", (lat, lon):
                    self.known |= {"lat": lat, "lon": lon}
                case "trail", places:
                    self.known["trail"] = places
                case fact, (value,) if fact in FACTS:
                    self.known[fact] = value
            if name == "at":        # the last of a report
                yield Report(**self.known)


class Table:
    """A table in a FlatBuffer, whose fields are asked for by their place in the schema.

    It is read offset by offset, since `sigil.feed` reads JSON and OSC and nothing by a schema.
    """

    def __init__(self, raw: bytes, at: int | None = None) -> None:
        self.raw, self.at = raw, self.follow(raw, 0) if at is None else at
        self.offsets = self.at - struct.unpack_from("<i", raw, self.at)[0]

    @staticmethod
    def follow(raw: bytes, at: int) -> int:
        """Where that is which a distance kept at a place leads to."""
        return at + struct.unpack_from("<I", raw, at)[0]

    def short(self, at: int) -> int:
        return struct.unpack_from("<H", self.raw, at)[0]

    def find(self, place: int) -> int | None:
        """Where a field stands, or `None` for one that whoever wrote it left out or had never heard of."""
        slot = 4 + 2 * place
        if slot >= self.short(self.offsets):
            return None     # it knew of no such field
        far = self.short(self.offsets + slot)
        return self.at + far if far else None

    def number(self, place: int, form: str = "f") -> Any:
        return None if (at := self.find(place)) is None else struct.unpack_from(f"<{form}", self.raw, at)[0]

    def text(self, place: int) -> str:
        start = self.follow(self.raw, self.find(place)) + 4
        size = self.long(start - 4)
        if start + size > len(self.raw):
            raise ValueError("the text is cut short")
        return self.raw[start:start + size].decode()

    def long(self, at: int) -> int:
        return struct.unpack_from("<I", self.raw, at)[0]

    def tables(self, place: int) -> "Iterator[Table]":
        """A list of tables, or none where it was left out."""
        if (at := self.find(place)) is not None:
            start = self.follow(self.raw, at) + 4
            for item in range(self.long(start - 4)):
                yield Table(self.raw, self.follow(self.raw, start + 4 * item))


def from_buffer(raw: bytes, table=Table) -> Report:
    said = table(raw)
    at, address = said.number(0), said.number(1, "I")
    rest = map(said.number, range(3, 9))
    trail = tuple((place.number(0), place.number(1))
                  for place in said.tables(9))
    name = said.text(2)
    return Report(at, address, name, *rest, trail)
