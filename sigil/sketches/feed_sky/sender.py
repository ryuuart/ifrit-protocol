"""The other program: it sends a sky to a port and to a region of shared memory, and a pulse of short messages to a second port.

    python sender.py udp://127.0.0.1:27020 sky udp://127.0.0.1:27021

goes by its own clock until it is interrupted. With `--told` it goes by
another's: it reads a time from each line it is given, sends what is due by
then, and answers with an empty line once that is taken.

What is sent is a function of its time alone, so every run sends the same.
Nothing but Python's own library is needed.
"""

import socket
import sys
import time
from argparse import ArgumentParser
from collections.abc import Callable, Iterator
from colorsys import hsv_to_rgb
from heapq import merge
from itertools import accumulate, chain, count, cycle, dropwhile
from json import dumps
from math import cos, sin
from operator import itemgetter
from struct import pack
from urllib.parse import urlsplit

from region import create, remove, write

TAKEN = 0.004               # how long the threads that listen have to take what was sent, before the answer
RATE = 4                    # skies a second
TROUBLED = (12, 7)          # of every twelve skies the one in this place is sent without its palette
BANDS, COLORS = 5, 3
HEIGHT, SPEED, WOBBLE, WIND = (90, 190), 26, (10, 32), 30
HUES = {"port": (0.52, 0.11, 0.55), "region": (0.97, 0.06, 0.5)}   # the first hue, the step to the next, the saturation
# The seconds from each pulse to the next: a burst, a silence, a shorter burst, and so on, over and over.
RHYTHM = [*[0.037] * 5, 0.61, *[0.046] * 3, 0.93, *[0.029] * 6, 0.44, *[0.13] * 3, 0.71]


def sky(at: float, door: str) -> dict:
    """The sky at a time, in the colours of one door."""
    def band(index: int) -> dict:
        phase = 0.31 * at + 1.17 * index
        return {
            "height": round(HEIGHT[0] + (HEIGHT[1] - HEIGHT[0]) * (0.5 + 0.5 * sin(phase))),
            "speed": round((SPEED if index % 2 else -SPEED) * sin(0.7 * phase + 0.4), 1),
            "wobble": round(WOBBLE[0] + (WOBBLE[1] - WOBBLE[0]) * (0.5 + 0.5 * cos(1.3 * phase))),
        }

    def color(index: int) -> dict:
        first, step, saturation = HUES[door]
        red, green, blue = hsv_to_rgb((first + step * index + 0.035 * at) % 1, saturation, 1)
        return {"r": round(red, 2), "g": round(green, 2), "b": round(blue, 2), "a": round(0.58 - 0.05 * index, 2)}

    return {
        "bands": [band(index) for index in range(BANDS)],
        "wind": {"x": round(WIND * sin(0.17 * at), 1), "y": 0},
        "palette": [color(index) for index in range(COLORS)],
    }


def skies(to_port: Callable, to_region: Callable) -> Iterator[tuple[float, Callable]]:
    """Each sky with the time it is due. The same fault is in both doors' at once."""
    def send(number: int, at: float) -> None:
        for door, put in (("port", to_port), ("region", to_region)):
            said = sky(at, door)
            if number % TROUBLED[0] == TROUBLED[1]:
                del said["palette"]
            put(dumps(said, separators=(",", ":")).encode())

    for number in count():
        at = (number + 0.5) / RATE
        yield at, lambda number=number, at=at: send(number, at)


def pulses(to_port: Callable) -> Iterator[tuple[float, Callable]]:
    """Each pulse with the time it is due: sixteen bytes, of a mark, a count, how far into its second it is, and a level."""
    for number, at in enumerate(accumulate(chain([0.07], cycle(RHYTHM)))):
        yield at, lambda number=number, at=at: to_port(pack("<4sIff", b"PULS", number, at % 1, 0.5 + 0.5 * sin(1.7 * at)))


def port(address: str) -> Callable[[bytes], object]:
    line, parts = socket.socket(socket.AF_INET, socket.SOCK_DGRAM), urlsplit(address)
    return lambda message: line.sendto(message, (parts.hostname, parts.port))


def by_the_clock() -> tuple[float, Callable[[float], None]]:
    """The time it is, and what waits until a later one."""
    started = time.monotonic()
    return 0, lambda at: time.sleep(max(0, started + at - time.monotonic()))


def by_what_is_told() -> tuple[float, Callable[[float], None]]:
    """The same by the times on standard input, each of which is answered as it is over."""
    told = map(float, sys.stdin)
    first = now = next(told)

    def wait(at: float) -> None:
        nonlocal now
        if at > now:
            time.sleep(TAKEN)
        while at > now:
            print(flush=True)
            now = next(told)

    return first, wait


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("sky", help="the port the sky is sent to, as udp://host:port")
    parser.add_argument("region", help="the name of the shared memory it is written into")
    parser.add_argument("pulse", help="the port the pulse is sent to")
    parser.add_argument("--told", action="store_true", help="go by the times on standard input")
    given = parser.parse_args()

    shared, written = create(given.region), count(1)
    try:
        first, wait = by_what_is_told() if given.told else by_the_clock()
        due = merge(skies(port(given.sky), lambda message: write(shared, next(written), message)),
                    pulses(port(given.pulse)), key=itemgetter(0))
        for at, send in dropwhile(lambda each: each[0] < first, due):
            wait(at)
            send()
    except (KeyboardInterrupt, StopIteration):
        pass            # interrupted, or nobody tells the time any more
    finally:
        remove(shared)


if __name__ == "__main__":
    main()
