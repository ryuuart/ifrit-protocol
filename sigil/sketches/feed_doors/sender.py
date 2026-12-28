"""The other program: what a receiver on the roof of the terminal hears of the sky, and one flight of it sent every way there is.

    cd sketches
    python -m feed_doors.sender --roof udp://127.0.0.1:27020

goes by its own clock until it is interrupted, a second of its own for every twenty of the sky. A sketch starts it with `--told`, and
then it goes by the sketch's: it reads a time of the sky from each line it is given, sends what is due by then, and answers with a line
once that is taken. What is sent is a function of the time alone, so every run sends the same. Nothing but Python's own library is
needed.
"""

import json
import socket
import sys
import time
from argparse import ArgumentParser
from collections.abc import Callable, Iterator
from contextlib import suppress
from functools import cache
from heapq import merge
from itertools import count
from multiprocessing.connection import Client
from operator import itemgetter
from pathlib import Path
from random import Random
from urllib.parse import urlsplit

from feed_doors import frames, writing
from feed_doors.country import heard
from feed_doors.flights import FLIGHTS, LAP, state
from feed_doors.region import Region

TAKEN = 0.004                           # how long the threads that listen have to take what was sent, before the answer
MANY = 200                              # packets after which it waits, since a port that is given more than it has room for loses them
PACE = 20                               # seconds of the sky to one, by its own clock
NOISE = 0.025                           # the share of frames in which a bit or two is turned over on the way
SHOWN = 0x4CC2B6                        # the flight that goes by every door
FIRST, LAST, EACH = 30, 330, 5          # when its reports begin and end, and the seconds from one to the next: once round its hold
TWICE = 0x4B1A03                        # the flight that a second mast hears too, which stands on the other side of the hills
SELDOM, LATE = 8, 4                     # the seconds from one report of that mast to the next, and those that each is on its way

Due = Iterator[tuple[float, Callable[[], object]]]


@cache
def reaches(address: int, second: int) -> bool:
    """Whether the mast hears a flight in a second."""
    now = state(address, second)
    return now is not None and heard(now.x, now.y, now.feet)


def calls(address: int, name: str) -> Iterator[tuple[float, bytes]]:
    """All that is heard of a flight on the roof: its place and its speed twice a second each, its name every five, and what it is
    fitted with. The halves of a place go by turns, and noise turns a bit over here and there."""
    chance = Random(address)
    starts = address % 97 / 200
    for step in range(int(4 * LAP)):
        at = starts + step / 4
        turn, noisy, first, second = step % 4, chance.random() < NOISE, chance.randrange(112), chance.randrange(112)
        if not reaches(address, int(at)) or (now := state(address, at)) is None:
            continue
        even, odd, speed, named = writing.called(address, name, now)
        sent = [(at, (even, speed, odd, speed)[turn])]
        if step % 20 == 7:
            sent.append((at + 0.1, named))
        if step % 10 == 3:
            sent.append((at + 0.12, frames.standing_frame(address)))
        for when, frame in sent:
            if noisy:
                fault = 1 << first | (1 << second if first % 3 == 0 else 0)
                frame = (int.from_bytes(frame) ^ fault).to_bytes(frames.BYTES)
            yield when, frame


def roof(put: Callable[[bytes], object]) -> Due:
    """Every frame that is heard, with when it was."""
    def one(lap: int, address: int, name: str) -> Due:
        for at, frame in calls(address, name):
            yield lap * LAP + at, lambda at=at, frame=frame: put(writing.STAMP.pack(round(1000 * at)) + frame)
    for lap in count():
        yield from merge(*(one(lap, flight.address, flight.name) for flight in FLIGHTS), key=itemgetter(0))


def shown() -> list[writing.Report]:
    name = next(flight.name for flight in FLIGHTS if flight.address == SHOWN)
    return [report for at in range(FIRST, LAST + 1, EACH) if (report := writing.reported(SHOWN, name, at))]


def one_flight(encoding: str, put: Callable[[bytes], object], begin: Callable[[], object]) -> Due:
    """The reports of one flight in one of the ways to write them. What comes in several frames goes a second apart, as on the air."""
    write = writing.ENCODINGS[encoding]
    for lap in count():
        yield lap * LAP, begin
        for report in shown():
            for later, message in enumerate(write(report)):
                spaced = later if write is writing.from_air else 0
                yield lap * LAP + report.at + spaced, lambda message=message: put(writing.whole(message))


def second_mast(put: Callable[[bytes], object]) -> Due:
    """What another mast has of one flight, as JSON. It is seldom and late, and there are no hills between."""
    name = next(flight.name for flight in FLIGHTS if flight.address == TWICE)
    for lap in count():
        for at in range(SELDOM, int(LAP) - LATE, SELDOM):
            if report := writing.reported(TWICE, name, at):
                yield lap * LAP + at + LATE, lambda report=report: put(writing.whole(writing.as_json(report)[0]))


def recording(path: Path) -> None:
    """The same flight as a file that is there from the first: a line of JSON for each report."""
    path.write_text("".join(writing.whole(writing.as_json(report)[0]).decode() + "\n" for report in shown()), encoding="utf-8")


def schedule(path: Path, editions: dict[str, str]) -> Due:
    """The schedule, saved again at the times it is edited at: each time the whole of it."""
    for lap in count():
        for at, content in editions.items():
            yield lap * LAP + float(at), lambda content=content: path.write_text(content, encoding="utf-8")


# The doors. Each is opened for one encoding and answers what puts a message through it, and what is done as the sky begins again.

def port(address: str) -> tuple[Callable[[bytes], object], Callable[[], None]]:
    line, parts, sent = socket.socket(socket.AF_INET, socket.SOCK_DGRAM), urlsplit(address), count(1)

    def put(message: bytes) -> None:
        line.sendto(message, (parts.hostname, parts.port))
        if next(sent) % MANY == 0:
            time.sleep(0.001)

    return put, lambda: None


def pipe(address: str) -> tuple[Callable[[bytes], object], Callable[[], None]]:
    """A line to a program of the same machine, that waits for it to call."""
    line = Client(address)

    def put(message: bytes) -> None:
        with suppress(OSError):         # nobody listens there any more
            line.send_bytes(message)

    return put, lambda: None


def lines(path: str, *, written: Callable[[bytes], bytes] = bytes) -> tuple[Callable[[bytes], None], Callable[[], None]]:
    """A file with a message to a line, as text or as whatever bytes the message has."""
    def put(message: bytes) -> None:
        with Path(path).open("ab") as file:
            file.write(written(message) + b"\n")
    return put, lambda: Path(path).write_bytes(b"") and None


class Server:
    """A server on a port the system picks, that sends each message to the one who calls: after how long it is, or as a line."""

    def __init__(self, *, by_line: bool = False) -> None:
        self.by_line = by_line
        self.listening, self.line = socket.create_server(("127.0.0.1", 0)), None
        self.listening.settimeout(5)

    def put(self, message: bytes) -> None:
        if self.line is None:
            self.line, _ = self.listening.accept()
        self.line.sendall(message + b"\n" if self.by_line else len(message).to_bytes(2) + message)


def by_the_clock() -> Callable[[float], None]:
    """What waits until a time of the sky."""
    started = time.monotonic()
    return lambda at: time.sleep(max(0, started + at / PACE - time.monotonic()))


def by_what_is_told() -> Callable[[float], None]:
    """The same by the times on standard input, each of which is answered as it is over."""
    told = map(float, sys.stdin)
    now = next(told)

    def wait(at: float) -> None:
        nonlocal now
        if at > now:
            time.sleep(TAKEN)
        while at > now:
            print(flush=True)
            now = next(told)

    return wait


def main() -> None:
    parser = ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--roof", required=True, help="the port that all of the sky is sent to, as udp://host:port")
    parser.add_argument("--doors", default="{}", help="where one flight is sent, as JSON: for each kind of door an address for each encoding, and what else there is to send")
    parser.add_argument("--told", action="store_true", help="go by the times on standard input")
    given = parser.parse_args()
    doors = {"port": {}, "region": {}, "file": {}, "pipe": {}, "server": [], "hex": {}} | json.loads(given.doors)

    regions = {encoding: Region(name, make=True) for encoding, name in doors["region"].items()}
    servers = {encoding: Server() for encoding in doors["server"]}
    due = [roof(port(given.roof)[0])]
    ports = {encoding: server.listening.getsockname()[1] for encoding, server in servers.items()}
    if "second mast" in doors:
        across = Server(by_line=True)
        due.append(second_mast(across.put))
        ports["second mast"] = across.listening.getsockname()[1]
    print(json.dumps(ports), flush=True)
    for opened, open_ in (("port", port), ("pipe", pipe), ("file", lines), ("hex", lambda path: lines(path, written=lambda raw: raw.hex().encode()))):
        due += [one_flight(encoding, *open_(address)) for encoding, address in doors[opened].items()]
    due += [one_flight(encoding, region.write, lambda: None) for encoding, region in regions.items()]
    due += [one_flight(encoding, server.put, lambda: None) for encoding, server in servers.items()]
    if "recording" in doors:
        recording(Path(doors["recording"]))
    if "schedule" in doors:
        due.append(schedule(Path(doors["schedule"]["path"]), doors["schedule"]["editions"]))
    try:
        wait = by_what_is_told() if given.told else by_the_clock()
        for at, send in merge(*due, key=itemgetter(0)):
            wait(at)
            send()
    except (KeyboardInterrupt, StopIteration):
        pass            # interrupted, or nobody tells the time any more
    finally:
        for region in regions.values():
            region.close()


if __name__ == "__main__":
    main()
