"""Three devices that nobody has to own: an OSC desk, a MIDI pad controller and a lighting desk, and what each was answered.

    python control_surfaces/devices.py --desk udp://127.0.0.1:27070 --lighting udp://127.0.0.1:6454 --lamps udp://127.0.0.1:6455

plays those that are given an address by its own clock, until it is
interrupted, and prints what comes back. With `--told` it goes by another's:
it reads a time from each line, sends what is due by then, and answers with a
line of JSON that says what every device holds.

The desk hears its answers on the line it sends by, as a desk does that is
answered as the sender, and so do the pads. The lamps listen at an address of
their own. A controller's MIDI messages go out one to a datagram, since Python
has no MIDI port. What is played depends on its time alone.

EDIT THESE FIRST
  STRIKES: when each pad is struck, which, for how long and how hard.
  SPAN, SWEEP, GUSTS, STROBE: what the hands on the two desks do.
"""

import json
import socket
import sys
import time
from argparse import ArgumentParser
from collections.abc import Callable, Iterator
from colorsys import hsv_to_rgb
from heapq import merge
from itertools import count
from math import sin, tau
from operator import itemgetter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))   # as a program of its own this knows its folder alone
from control_surfaces.wires import CONTROL, NOTE_OFF, NOTE_ON, artnet, artnet_packet, host_and_port, midi, osc_packet  # noqa: E402
from sigil.feed import osc  # noqa: E402

TAKEN = 0.004               # how long the threads that listen have to take what was sent, before the answer

SPAN, SWEEP = 34, 7         # how far the wind goes either way, and how long it takes to come round
GUSTS = 6, [(1.27, 0.85, 1.6), (4.43, 0.62, 1.1)]       # over and over: when, how hard, and for how long
PALETTES = 6, [(1.79, 0), (4.61, 1)]
KNOB, TURN = 74, 8
STRIKES = 8, [(0.35, 36, 0.90, 104), (0.80, 41, 0.55, 88), (1.30, 38, 2.30, 120), (1.75, 36, 0.45, 72), (2.20, 42, 1.55, 112),
              (2.30, 39, 0.30, 80), (2.85, 40, 1.05, 96), (3.40, 37, 0.90, 116), (4.10, 43, 0.70, 84), (4.55, 39, 1.00, 108),
              (5.20, 36, 0.50, 76), (5.70, 43, 1.40, 124), (6.30, 41, 0.80, 92), (6.85, 38, 0.60, 100), (7.20, 40, 0.55, 118)]
WASH = 5.3                  # how long the hue takes to come round
STROBE = 6, 3, 4            # its fader's round, how long it is shut in each, and how long it would then take to the top
CHASE = 2.5                 # lamps a second

Due = Iterator[tuple[float, bytes]]


def every(rate: float, make: Callable[[float], bytes]) -> Due:
    for index in count():
        at = (index + 0.5) / rate
        yield at, make(at)


def again(score: tuple[float, list[tuple]], make: Callable[..., bytes]) -> Due:
    length, notes = score
    for turn in count():
        for at, *said in notes:
            yield turn * length + at, make(*said)


def palette(turn: int) -> bytes:
    colors = [hsv_to_rgb((0.08 + 0.27 * turn + 0.13 * step) % 1, 0.42, 0.92) for step in range(3)]
    return osc_packet("/sky/palette", *(round(part, 3) for color in colors for part in color))


def released(place: int, note: int) -> bytes:
    """A pad comes up in both ways a controller says so, in turn."""
    return bytes((NOTE_ON if place % 2 else NOTE_OFF, note, 0))


def universe(at: float) -> bytes:
    """A wash of three, the wind's fader, the strobe, and a chase on three lamps that are somebody else's."""
    length, still, rise = STROBE
    strobe = min(1, max(0, at % length - still) / rise)
    chase = [int(at * CHASE) % 3 == lamp for lamp in range(3)]
    levels = [*hsv_to_rgb(at / WASH % 1, 0.55, 1), 0.5 + 0.5 * sin(tau * at / SWEEP), strobe, *chase]
    return artnet_packet(0, int(at * 12) % 255 + 1, [round(255 * level) for level in levels])


def desk() -> Due:
    return merge(every(8, lambda at: osc_packet("/sky/wind", SPAN * sin(tau * at / SWEEP))),
                 again(GUSTS, lambda strength, seconds: osc_packet("/sky/gust", strength, seconds)),
                 again(PALETTES, palette), key=itemgetter(0))


def pads() -> Due:
    length, strikes = STRIKES
    down = length, [(at, note, force) for at, note, _, force in strikes]
    up = length, sorted((at + held, place, note) for place, (at, note, held, _) in enumerate(strikes))
    turned = every(5, lambda at: bytes((CONTROL, KNOB, round(63.5 + 63.5 * sin(tau * (at - 2.9) / TURN)))))
    return merge(again(down, lambda note, force: bytes((NOTE_ON, note, force))), again(up, released), turned, key=itemgetter(0))


def lighting() -> Due:
    return every(12, universe)


class Line:
    """A device's own line, by which it sends and is answered, and what the answers have come to."""

    def __init__(self, read: Callable, at: str = "udp://127.0.0.1:0"):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.bind(host_and_port(at))
        self.socket.setblocking(False)
        self.read, self.held, self.heard = read, {}, 0

    def hear(self) -> dict:
        while True:
            try:
                raw = self.socket.recv(65536)
            except BlockingIOError:
                host, port = self.socket.getsockname()
                return {"at": f"udp://{host}:{port}", "heard": self.heard, "holds": self.held}
            for address, arguments in self.read(raw):
                self.held[address] = arguments
            self.heard += 1


def by_the_clock(state: Callable[[], dict]) -> Callable[[float], None]:
    started, said = time.monotonic(), None

    def wait(at: float) -> None:
        nonlocal said
        time.sleep(max(0, started + at - time.monotonic()))
        if (now := state()) != said:
            said = now
            print("  ".join(f"{name} holds {device['holds']}" for name, device in now.items()))

    return wait


def by_what_is_told(state: Callable[[], dict]) -> Callable[[float], None]:
    told, now = map(float, sys.stdin), None

    def wait(at: float) -> None:
        nonlocal now
        if now is None:
            now = next(told)
        elif at > now:
            time.sleep(TAKEN)
        while at > now:
            print(json.dumps(state()), flush=True)
            now = next(told)

    return wait


def main() -> None:
    parser = ArgumentParser()
    for name in ("desk", "pads", "lighting"):
        parser.add_argument(f"--{name}", help="the address this device sends to")
    parser.add_argument("--lamps", default="udp://127.0.0.1:0", help="where the lamps listen that the lighting desk stands with")
    parser.add_argument("--told", action="store_true", help="go by the times on standard input")
    given = parser.parse_args()

    lines = {"desk": Line(osc), "pads": Line(midi), "lighting": Line(artnet, given.lamps)}
    played = {name: play() for name, play in (("desk", desk), ("pads", pads), ("lighting", lighting)) if getattr(given, name)}

    def addressed(name: str, due: Due) -> Iterator[tuple[float, str, bytes]]:
        return ((at, name, raw) for at, raw in due)

    def state() -> dict:
        return {name: lines[name].hear() for name in played}

    wait = (by_what_is_told if given.told else by_the_clock)(state)
    try:
        for at, name, raw in merge(*(addressed(name, due) for name, due in played.items()), key=itemgetter(0)):
            wait(at)
            lines[name].socket.sendto(raw, host_and_port(getattr(given, name)))
    except (KeyboardInterrupt, StopIteration):
        pass            # interrupted, or nobody tells the time any more


if __name__ == "__main__":
    main()
