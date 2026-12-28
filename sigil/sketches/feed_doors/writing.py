"""One report of an aircraft written four ways: as the air has it, as JSON, as OSC and as a FlatBuffer.

What is written comes in parts, each some bytes with what they are for, so that a message can be drawn with its fields boxed. All that
is sent is those parts put together. Nothing but Python's own library is needed. `feed_doors.reading` reads them.
"""

import json
import struct
from collections.abc import Callable
from math import cos, radians, sin
from typing import NamedTuple

from feed_doors import frames
from feed_doors.country import located
from feed_doors.flights import State, state


class Report(NamedTuple):
    """What is so of an aircraft at a time."""
    at: float                           # seconds of the sky since two o'clock
    address: int
    flight: str
    lat: float
    lon: float
    altitude: float                     # feet
    speed: float                        # knots
    heading: float                      # degrees from north
    climb: float                        # feet a minute


FACTS = Report._fields


class Part(NamedTuple):
    written: bytes
    use: str                            # "value", "name", "form" for what holds it together, or "padding"
    facts: tuple[str, ...] = ()


Message = list[Part]


def whole(message: Message) -> bytes:
    return b"".join(part.written for part in message)


def reported(address: int, name: str, time: float) -> Report | None:
    """The report of a flight at a time, its numbers no longer than they are worth."""
    if (now := state(address, time)) is None:
        return None
    lat, lon = located(now.x, now.y)
    return Report(round(float(time), 1), address, name, round(lat, 5), round(lon, 5), round(now.feet), round(now.knots, 1), round(now.heading, 1), round(now.climb))


# From the air: two halves of a place, a speed and a name, each a frame of its own. The receiver writes when it heard each before it.

STAMP = struct.Struct(">I")             # thousandths of a second


def called(address: int, name: str, now: State) -> tuple[bytes, ...]:
    """What an aircraft calls out by turns: an even and an odd frame of where it is, one of its speed and one of its name."""
    lat, lon = located(now.x, now.y)
    way = radians(now.heading)
    return (*(frames.position_frame(address, lat, lon, now.feet, odd) for odd in (0, 1)),
            frames.speed_frame(address, now.knots * sin(way), now.knots * cos(way), now.climb), frames.name_frame(address, name))


SAID = ("lat", "lon", "altitude"), ("lat", "lon", "altitude"), ("speed", "heading", "climb"), ("flight",)


def from_air(report: Report) -> list[Message]:
    """The four frames, each with the time it was heard: a second lies between one and the next."""
    messages = []
    for later, said in enumerate(SAID):
        now = state(report.address, report.at + later) or state(report.address, report.at)
        frame = called(report.address, report.flight, now)[later]
        messages.append([Part(STAMP.pack(round(1000 * (report.at + later))), "value", ("at",)), Part(frame[:1], "form"),
                         Part(frame[1:4], "value", ("address",)), Part(frame[4:11], "value", said), Part(frame[11:], "form")])
    return messages


# As text, with every name written out.

def as_json(report: Report) -> list[Message]:
    parts = [Part(b"{", "form")]
    for fact, value in report._asdict().items():
        written = f'"{value:06X}"' if fact == "address" else json.dumps(value, ensure_ascii=False)
        parts += [Part(b"" if fact == FACTS[0] else b",", "form"), Part(f'"{fact}"'.encode(), "name", (fact,)), Part(b":", "form"),
                  Part(written.encode(), "value", (fact,))]
    return [[*parts, Part(b"}", "form")]]


# As OSC, a value to an address that names it. Everything is filled up to four bytes.

def padded(words: str, use: str, *facts: str) -> Message:
    written = words.encode()
    return [Part(written, use, facts), Part(b"\0" * (4 - len(written) % 4), "padding")]


def as_osc(report: Report) -> list[Message]:
    """A message for each fact, and last of all when they were so, by which a reader knows that it has them all."""
    messages = []
    for fact in (*FACTS[2:], "at"):
        value = getattr(report, fact)
        told = padded(value, "value", fact) if isinstance(value, str) else [Part(struct.pack(">f", value), "value", (fact,))]
        kind = padded(",s" if isinstance(value, str) else ",f", "form")
        messages.append([*addressed(report, fact), *kind, *told])
    return messages


def addressed(report: Report, fact: str) -> Message:
    written = f"/{report.address:06X}/{fact}"
    return [Part(b"/", "form"), Part(written[1:7].encode(), "value", ("address",)), Part(written[7:].encode(), "name", (fact,)),
            Part(b"\0" * (4 - len(written) % 4), "padding")]


def as_bundle(report: Report) -> list[Message]:
    """The same messages in one packet, each with its length before it."""
    parts = [Part(b"#bundle\0", "form"), Part(struct.pack(">Q", 1), "form")]
    for message in as_osc(report):
        parts += [Part(struct.pack(">I", len(whole(message))), "form"), *message]
    return [parts]


# As a FlatBuffer by the schema aircraft.fbs: numbers where a list of offsets says they are, and no name anywhere.

def as_flatbuffer(report: Report, squawk: int | None = None) -> list[Message]:
    """The table of an aircraft. With a `squawk` it has a field more than the schema that most readers were made by."""
    fields = [("f", report.at), ("I", report.address), ("I", 0), *(("f", value) for value in report[3:])]
    if squawk is not None:
        fields.append(("I", squawk))
    head = struct.pack(f"<{2 + len(fields)}H", 4 + 2 * len(fields), 4 + 4 * len(fields), *(4 + 4 * place for place in range(len(fields))))
    gap = b"\0" * (-len(head) % 4)
    name = report.flight.encode()
    parts = [Part(struct.pack("<I", 4 + len(gap) + len(head)), "form"), Part(gap, "padding"), Part(head, "form"), Part(struct.pack("<i", len(head)), "form")]
    for place, (form, value) in enumerate(fields):
        fact = FACTS[place] if place < len(FACTS) else "squawk"
        if fact == "flight":            # the distance from here to where its letters are
            parts.append(Part(struct.pack("<I", 4 * (len(fields) - place)), "form"))
        else:
            parts.append(Part(struct.pack(f"<{form}", value), "value", (fact,)))
    return [[*parts, Part(struct.pack("<I", len(name)), "form"), Part(name, "value", ("flight",)), Part(b"\0" * (4 - len(name) % 4), "padding")]]


ENCODINGS: dict[str, Callable[[Report], list[Message]]] = {
    "From the air": from_air, "JSON": as_json, "OSC": as_osc, "FlatBuffer": as_flatbuffer, "OSC bundle": as_bundle}
