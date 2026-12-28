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
    trail: tuple[tuple[float, float], ...] = ()     # the latitudes and longitudes it was at before, the newest first


FACTS = Report._fields
APART = 10                              # seconds from one place of a trail to the next


class Part(NamedTuple):
    written: bytes
    use: str                            # "value", "name", "form" for what holds it together, or "padding"
    facts: tuple[str, ...] = ()


Message = list[Part]


def whole(message: Message) -> bytes:
    return b"".join(part.written for part in message)


def reported(address: int, name: str, time: float, trail: int = 0) -> Report | None:
    """The report of a flight at a time, its numbers no longer than they are worth, with as many of the places before as are asked for."""
    if (now := state(address, time)) is None:
        return None

    def rounded(at: State) -> tuple[float, float]:
        lat, lon = located(at.x, at.y)
        return round(lat, 5), round(lon, 5)

    before = [state(address, time - APART * step) for step in range(1, trail + 1)]
    return Report(round(float(time), 1), address, name, *rounded(now), round(now.feet), round(now.knots, 1), round(now.heading, 1), round(now.climb),
                  tuple(rounded(at) for at in before if at))


# From the air: two halves of a place, a speed and a name, each a frame of its own. The receiver writes when it heard each before it.

STAMP = struct.Struct(">I")             # thousandths of a second


def called(address: int, name: str, now: State) -> tuple[bytes, ...]:
    """What an aircraft calls out by turns: an even and an odd frame of where it is, one of its speed and one of its name."""
    lat, lon = located(now.x, now.y)
    way = radians(now.heading)
    return (*(frames.position_frame(address, lat, lon, now.feet, odd) for odd in (0, 1)),
            frames.speed_frame(address, now.knots * sin(way), now.knots * cos(way), now.climb), frames.name_frame(address, name))


ON_AIR = ((3, ("flight",)), (2, ("speed", "heading", "climb")), (0, ("lat", "lon", "altitude")), (1, ("lat", "lon", "altitude")))    # by the place in `called`


def from_air(report: Report, apart: float = 1.0) -> list[Message]:
    """The four frames, each with the time it was heard, as many seconds apart as is said. None of them says where the flight was before."""
    messages = []
    for step, (which, said) in enumerate(ON_AIR):
        at = report.at + step * apart
        frame = called(report.address, report.flight, state(report.address, at) or state(report.address, report.at))[which]
        messages.append([Part(STAMP.pack(round(1000 * at)), "value", ("at",)), Part(frame[:1], "form"),
                         Part(frame[1:4], "value", ("address",)), Part(frame[4:11], "value", said), Part(frame[11:], "form")])
    return messages


# As text, with every name written out.

def as_json(report: Report) -> list[Message]:
    parts = [Part(b"{", "form")]
    for fact, value in report._asdict().items():
        if value == ():
            continue
        written = f'"{value:06X}"' if fact == "address" else json.dumps(value, ensure_ascii=False)
        parts += [Part(b"" if fact == FACTS[0] else b",", "form"), Part(f'"{fact}"'.encode(), "name", (fact,)), Part(b":", "form"),
                  Part(written.encode(), "value", (fact,))]
    return [[*parts, Part(b"}", "form")]]


# As OSC, a value to an address that names it. Everything is filled up to four bytes.

def padded(words: str, use: str, *facts: str) -> Message:
    written = words.encode()
    return [Part(written, use, facts), Part(b"\0" * (4 - len(written) % 4), "padding")]


def as_osc(report: Report) -> list[Message]:
    """A message for each fact, and last of all when they were so, by which a reader knows that it has them all.

    A place is one message of two numbers, so that no reader has the new latitude with the old longitude, and a trail one of as many
    pairs as it has places, each between brackets.
    """
    said = [("flight", ",s", [report.flight], [("flight",)]), ("place", ",ff", [report.lat, report.lon], [("lat",), ("lon",)])]
    said += [(fact, ",f", [getattr(report, fact)], [(fact,)]) for fact in ("altitude", "speed", "heading", "climb")]
    if report.trail:
        said.append(("trail", "," + "[ff]" * len(report.trail), [value for place in report.trail for value in place], [("trail",)] * 2 * len(report.trail)))
    said.append(("at", ",f", [report.at], [("at",)]))
    messages = []
    for name, kinds, values, facts in said:
        told = padded(values[0], "value", *facts[0]) if kinds == ",s" else [Part(struct.pack(">f", value), "value", fact) for value, fact in zip(values, facts)]
        messages.append([*addressed(report, name), *padded(kinds, "form"), *told])
    return messages


def addressed(report: Report, name: str) -> Message:
    written = f"/{report.address:06X}/{name}"
    return [Part(b"/", "form"), Part(written[1:7].encode(), "value", ("address",)), Part(written[7:].encode(), "name", (name,)),
            Part(b"\0" * (4 - len(written) % 4), "padding")]


def as_bundle(report: Report) -> list[Message]:
    """The same messages in one packet, each with its length before it."""
    parts = [Part(b"#bundle\0", "form"), Part(struct.pack(">Q", 1), "form")]
    for message in as_osc(report):
        parts += [Part(struct.pack(">I", len(whole(message))), "form"), *message]
    return [parts]


# As a FlatBuffer by the schema aircraft.fbs: numbers where a list of offsets says they are, and no name anywhere.

def headed(forms: list[str], left_out: set[int] = frozenset()) -> tuple[bytes, list[int]]:
    """The list that says how far into its table each field stands, 0 for one that is left out, and those distances."""
    at, offsets = 4, []
    for place, form in enumerate(forms):
        offsets.append(0 if place in left_out else at)
        at += 0 if place in left_out else struct.calcsize(form)
    head = struct.pack(f"<{2 + len(forms)}H", 4 + 2 * len(forms), at, *offsets)
    return head, offsets


def as_flatbuffer(report: Report, squawk: int | None = None) -> list[Message]:
    """The table of an aircraft, then its name, then the list of its trail, whose places are each a table of their own.

    With a `squawk` it has a field more than the schema that most readers were made by.
    """
    fields = [("f", report.at), ("I", report.address), ("I", "flight"), *(("f", value) for value in report[3:9]), ("I", "trail")]
    if squawk is not None:
        fields.append(("I", squawk))
    absent = set() if report.trail else {FACTS.index("trail")}
    head, offsets = headed([form for form, _ in fields], absent)
    gap = b"\0" * (-len(head) % 4)
    name = report.flight.encode()
    letters = [Part(struct.pack("<I", len(name)), "form"), Part(name, "value", ("flight",)), Part(b"\0" * (4 - len(name) % 4), "padding")]
    size = 4 + 4 * (len(fields) - len(absent))
    follows = {"flight": size, "trail": size + len(whole(letters))}         # how far from the table each thing stands that it only refers to

    parts = [Part(struct.pack("<I", 4 + len(gap) + len(head)), "form"), Part(gap, "padding"), Part(head, "form"), Part(struct.pack("<i", len(head)), "form")]
    for place, (form, value) in enumerate(fields):
        if place in absent:
            continue
        if isinstance(value, str):      # the distance from here to where it is
            parts.append(Part(struct.pack("<I", follows[value] - offsets[place]), "form"))
        else:
            parts.append(Part(struct.pack(f"<{form}", value), "value", (FACTS[place] if place < len(FACTS) else "squawk",)))
    return [[*parts, *letters, *(listed(report.trail) if report.trail else [])]]


def listed(trail: tuple[tuple[float, float], ...]) -> Message:
    """A list of tables: how many there are, how far off each is, the one head that they share, and then the tables."""
    head, _ = headed(["f", "f"])
    first = 4 * len(trail) + len(head)                      # from the first of the distances to the first table
    parts = [Part(struct.pack("<I", len(trail)), "form")]
    parts += [Part(struct.pack("<I", first + 12 * place - 4 * place), "form") for place in range(len(trail))]
    parts.append(Part(head, "form"))
    for place, where in enumerate(trail):
        parts.append(Part(struct.pack("<i", len(head) + 12 * place), "form"))
        parts += [Part(struct.pack("<f", value), "value", ("trail",)) for value in where]
    return parts


ENCODINGS: dict[str, Callable[[Report], list[Message]]] = {
    "From the air": from_air, "JSON": as_json, "OSC": as_osc, "FlatBuffer": as_flatbuffer, "OSC bundle": as_bundle}
