"""Every device of the sketch, that nobody has to own, played by a program that says what each of them holds.

    python control_surfaces/devices.py --desk udp://127.0.0.1:27070 --lighting udp://127.0.0.1:6454

plays by its own clock those that are given an address, until it is
interrupted, and prints what they come to hold. With `--told` it goes by
another's: it reads a time from each line, does what is due by then, and
answers with a line of JSON. What is played depends on those times alone.

An OSC desk with motor faders and a tablet that is only told; a pad controller
with encoders; two lighting consoles that say one universe, and three lamps;
and, where `--trials` is said, one pad and one fader four times over, each on a
wire that fails in its own way.

EDIT THESE FIRST
  RIDES, GUSTS, PAGES, PALETTE: what the hand on the desk does, and when.
  STRIKES, TURNS, PAN, UNPLUGGED: the pads and the encoders.
  FIRST, SECOND: the consoles, and when each is heard. HUES, STROBE: what they do then.
  TRIALS: how a wire fails: the share that is lost, how late it may be, and how often all is said again.
"""

import json
import sys
import time
from argparse import ArgumentParser
from collections.abc import Callable
from colorsys import hsv_to_rgb
from heapq import heappop, heappush
from itertools import count, pairwise
from math import cos, pi, sin, tau
from operator import itemgetter
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).parent.parent))   # as a program of its own this knows its folder alone
from control_surfaces.wires import (  # noqa: E402
    CONTROL, NOTE_OFF, NOTE_ON, PLUGGED, artnet, artnet_packet, bound, host_and_port, midi, osc_packet,
)
from sigil.feed import osc  # noqa: E402

LOOP = 14                   # seconds, after which every hand begins again
MOTOR = 5                   # how many times its whole way a motor goes in a second
RATE = 30                   # messages a second of a fader or a knob that moves

# When a finger comes down on the first fader and lifts, and where it goes between. It sets out from where the fader stands.
RIDES = [(0.4, 2.8, [(1.35, 0.93), (1.7, 0.93), (2.5, 0.70)]), (10.0, 12.1, [(11.1, 0.06)])]
GUSTS = [(3.2, 0.85, 1.6), (7.3, 0.6, 1.2), (11.0, 0.9, 1.7)]
PAGES = [(0.1, 1), (6.5, 2), (9.6, 1)]
PALETTE = 8.6, 0.0, 0.42, 1.0                                           # a cue of three amounts of light

STRIKES = [(1.00, 36, 0.42, 104), (1.45, 38, 0.30, 84), (1.80, 41, 0.55, 118), (2.30, 43, 0.62, 96), (2.75, 37, 0.30, 72),
           (2.75, 42, 0.95, 112), (3.35, 39, 0.35, 124), (4.10, 40, 0.008, 127), (4.55, 36, 0.80, 88), (4.55, 39, 0.80, 88),
           (4.75, 40, 0.70, 96),
           (5.30, 41, 0.50, 108), (5.75, 38, 0.70, 120), (7.00, 44, 0.12, 100), (7.45, 43, 1.50, 116), (9.20, 37, 0.60, 80),
           (9.90, 40, 0.75, 104), (10.55, 36, 0.40, 92), (11.05, 38, 1.40, 122), (11.30, 42, 1.10, 100), (13.40, 44, 0.12, 100)]
TURNS = [(23, 0.9, 2.3, 1), (23, 2.4, 2.8, -1), (16, 4.0, 6.0, -1)]     # an encoder, from when to when, and by which step
PAN = 7.5, 9.4, 0.22, 0.42                                              # the fourteen bits: from when, to when, from where, to where
UNPLUGGED = 8.0, 8.8

FIRST, SECOND = (0, 10), (5, LOOP)
HUES = [(0, 0.985), (2.2, 0.985), (3.4, 0.945), (6.8, 0.945), (8.2, 0.905)]     # the first console's wash, that goes from cue to cue and rests
STROBE = [(10.4, 0.22), (10.95, 0.85), (11.5, 0.42), (13.0, 0)]          # the second console's, struck from one rate to the next
SHOWN_AT = 20               # packets a second

TRIAL = 5.5, 6              # when the trials begin, and for how long each is
TAPS = [(0.20, 0.50), (1.10, 0.30), (1.90, 0.50), (2.95, 0.25), (3.70, 0.45), (4.65, 0.40), (5.40, 0.30)]
TRIALS = {"sent": (0, 0, 0), "lost": (0.2, 0, 0), "late": (0, 0.12, 0), "again": (0.2, 0, 0.5)}
SEED = 313

Score = list[tuple[float, Callable[[], bytes | None]]]


def times(start: float, end: float, rate: float) -> list[float]:
    return [start + index / rate for index in range(int((end - start) * rate) + 1)]


def eased(points: list[tuple[float, float]], at: float) -> float:
    """Where a hand is that goes from point to point, slow at each."""
    for (before, start), (after, end) in pairwise(points):
        if at < after:
            return start + (end - start) * (0.5 - 0.5 * cos(pi * max(0, at - before) / (after - before)))
    return points[-1][1]


class Device:
    """A line of its own, by which it sends and is answered, and a score that it plays over and over."""

    def __init__(self, to: str, read: Callable, at: str = "udp://127.0.0.1:0"):
        self.line, self.to, self.read = bound(at), to, read
        self.line.setblocking(False)
        host, port = self.line.getsockname()
        self.at, self.now, self.heard, self.sent = f"udp://{'127.0.0.1' if host == '0.0.0.0' else host}:{port}", 0.0, 0, 0
        self.score, self.turn, self.place, self.done_at = sorted(self.played(), key=itemgetter(0)), 0, 0, 0.0

    def played(self) -> Score:
        return []

    def send(self, raw: bytes) -> None:
        self.line.sendto(raw, host_and_port(self.to))
        self.sent += 1

    def answers(self) -> list[bytes]:
        came = []
        while True:
            try:
                came.append(self.line.recv(65536))
            except BlockingIOError:
                return came
            except OSError:                 # who was sent to has gone, which Windows says here
                continue

    def told(self, address: str, *said) -> None:
        """What an answer has it do."""

    def move(self, passed: float) -> None:
        """What goes on by itself."""

    def step(self, now: float) -> dict:
        """Hears what it was answered, moves, does what is due, and says what it holds."""
        for raw in self.answers():
            self.heard += 1
            for message in self.read(raw):
                self.told(message.address, *message.arguments)
        self.move(now - self.now)
        self.now = now
        while self.score and (due := self.turn * LOOP + self.score[self.place][0]) <= now:
            self.done_at = due
            raw = self.score[self.place][1]()
            if raw is not None:
                self.send(raw)
            self.place += 1
            if self.place == len(self.score):
                self.turn, self.place = self.turn + 1, 0
        return {"at": self.at, "heard": self.heard, **self.holds()}

    def holds(self) -> dict:
        return {}


class Desk(Device):
    """Eight faders with a motor each and a strip of names over them. A finger holds a motor still, and is told of as `/1/fader1/z`."""

    def __init__(self, to: str):
        self.page, self.places, self.targets, self.names, self.finger = 1, [0.5] * 8, [0.5] * 8, [""] * 8, None
        self.said_at = 0.0
        super().__init__(to, osc)

    def played(self) -> Score:
        score = [(at, lambda page=page: self.turned(page)) for at, page in PAGES]
        score += [(at, lambda said=said: osc_packet("/gust", *said)) for at, *said in GUSTS]
        score.append((PALETTE[0], lambda: osc_packet("/palette", *PALETTE[1:])))
        for down, up, path in RIDES:
            points = []
            score.append((down, lambda points=points, down=down, path=path: self.touched(points, down, path)))
            score += [(at, lambda points=points, at=at: self.moved(eased(points, at))) for at in times(down + 0.05, path[-1][0], RATE)]
            score.append((up, self.lifted))
        return score

    def turned(self, page: int) -> bytes:
        self.page = page
        return osc_packet(f"/{page}")

    def touched(self, points: list, down: float, path: list) -> bytes:
        self.finger, points[:] = 0, [(down, self.places[0]), *path]
        return osc_packet(f"/{self.page}/fader1/z", 1)

    def lifted(self) -> bytes:
        self.finger = None
        return osc_packet(f"/{self.page}/fader1/z", 0)

    def moved(self, place: float) -> bytes | None:
        if abs(place - self.places[0]) < 5e-4:
            return None
        self.places[0], self.said_at = place, self.done_at
        return osc_packet(f"/{self.page}/fader1", round(place, 4))

    def told(self, address: str, *said) -> None:
        page, _, control = address.strip("/").partition("/")
        if page == str(self.page) and said:
            holds, number = (self.names, control[5:]) if control.startswith("label") else (self.targets, control[5:])
            holds[int(number) - 1] = said[0]

    def move(self, passed: float) -> None:
        for place, target in enumerate(self.targets):
            if place != self.finger:
                away = target - self.places[place]
                self.places[place] += max(-MOTOR * passed, min(MOTOR * passed, away))

    def holds(self) -> dict:
        return {"page": self.page, "places": self.places, "names": self.names, "finger": self.finger, "said_at": self.said_at}


class Tablet(Device):
    """It says once that it is there, and is told what the desk is told."""

    def __init__(self, to: str):
        super().__init__(to, osc)

    def played(self) -> Score:
        return [(0.2, lambda: osc_packet("/1"))]


class Pads(Device):
    """Pads and encoders with lights that are told to them. Unplugged it forgets them all, and it comes back dark."""

    def __init__(self, to: str):
        self.lights, self.rings, self.down, self.plugged = {}, {}, set(), True
        super().__init__(to, midi)

    def played(self) -> Score:
        score = [(UNPLUGGED[0], self.unplugged), (UNPLUGGED[1], self.back)]
        score += [(at, lambda at=at: self.struck(at)) for at in sorted({at for at, *_ in STRIKES})]
        score += [(at + held, lambda note=note, place=place: self.released(note, place)) for place, (at, note, held, _) in enumerate(STRIKES)]
        for number, start, end, step in TURNS:
            score += [(at, lambda number=number, step=step: bytes((CONTROL, number, step % 128))) for at in times(start, end, 18)]
        start, end, *way = PAN
        # The coarse half and then the fine one, with one status for both.
        score += [(at, lambda at=at: bytes((CONTROL, 1, *halves(eased(list(zip((start, end), way)), at))))) for at in times(start, end, 24)
                  if not UNPLUGGED[0] < at <= UNPLUGGED[1]]
        return score

    def unplugged(self) -> None:
        self.plugged, self.lights, self.rings = False, {}, {}

    def back(self) -> bytes:
        self.plugged = True
        return PLUGGED

    def struck(self, at: float) -> bytes:
        """Two at once go out under one status."""
        said = [(note, force) for when, note, _, force in STRIKES if when == at]
        self.down |= {note for note, _ in said}
        return bytes((NOTE_ON, *(part for each in said for part in each)))

    def released(self, note: int, place: int) -> bytes:
        """A pad comes up in both ways a controller says so, in turn."""
        self.down.discard(note)
        return bytes((NOTE_ON if place % 2 else NOTE_OFF, note, 0))

    def told(self, address: str, *said) -> None:
        kind, _, number = address.strip("/").partition("/")
        if self.plugged and kind in ("note", "control"):
            (self.lights if kind == "note" else self.rings)[number] = said

    def holds(self) -> dict:
        return {"lights": self.lights, "rings": self.rings, "down": sorted(self.down), "plugged": self.plugged}


def halves(share: float) -> tuple[int, int, int]:
    number = round(16383 * share)
    return number >> 7, 33, number & 127


class Console(Device):
    """A lighting desk, that says all its levels over and over while it is on. The faders have no motors, so it is answered nothing."""

    def __init__(self, to: str, on: tuple[float, float], levels: Callable[[float], list[float]]):
        self.on, self.levels, self.counted = on, levels, count(1)
        super().__init__(to, artnet)

    def played(self) -> Score:
        return [(at, self.universe) for at in times(*self.on, SHOWN_AT)[:-1]]

    def said(self) -> list[int]:
        return [round(255 * level) for level in self.levels(self.now % LOOP)]

    def universe(self) -> bytes:
        return artnet_packet(0, next(self.counted) % 255 + 1, self.said())

    def holds(self) -> dict:
        return {"levels": self.said(), "on": self.on[0] <= self.now % LOOP < self.on[1]}


def first(at: float) -> list[float]:
    """A wash of three, as light; a fader for the wind; the strobe, shut; and a chase on three."""
    at = min(at, FIRST[1])
    red, green, blue = hsv_to_rgb(eased(HUES, at), 0.93, 1)
    return [red, green, blue, 0.5 + 0.5 * sin(tau * at / 9), 0, *(float(int(2.5 * at) % 3 == lamp) for lamp in range(3))]


def second(at: float) -> list[float]:
    """More blue than the other, and later the strobe."""
    up = min(1, max(0, at - SECOND[0]) / 1.5)
    strobe = next((rate for start, rate in reversed(STROBE) if at >= start), 0)
    return [0.10 * up, 0.03 * up, 0.75 * up, 0, strobe, 0, 0, 0]


class Lamps(Device):
    """Three lamps with a red, a green and a blue each, which hold what they were told last."""

    def __init__(self, at: str):
        self.levels = [0] * 9
        super().__init__("", artnet, at)

    def told(self, address: str, sequence: int = 0, *levels) -> None:
        if address == "/artnet/1":
            self.levels = list(levels[:9])

    def holds(self) -> dict:
        return {"levels": self.levels}


class Trial(Device):
    """One pad with its light and one fader, on a wire that fails both ways as it is told to."""

    def __init__(self, to: str, name: str):
        self.name, (self.loss, self.late, self.again) = name, TRIALS[name]
        self.chance, self.order, self.waiting = Random(f"{SEED} {name}"), count(), {"out": [], "in": []}
        self.down, self.fader, self.lamp, self.lost = 0, 0.5, 0, []
        super().__init__(to, osc)

    def played(self) -> Score:
        start, length = TRIAL
        score = [(start + at, lambda: self.pad(1)) for at, _ in TAPS] + [(start + at + held, lambda: self.pad(0)) for at, held in TAPS]
        score += [(at, lambda at=at - start: self.slid(0.5 - 0.42 * sin(tau * at / 4.4))) for at in times(start, start + length, 15)]
        if self.again:
            score += [(at, self.repeated) for at in times(start + self.again, start + length, 1 / self.again)]
        return score

    def pad(self, down: int) -> None:
        self.down = down
        self.put("out", osc_packet(f"/{self.name}/pad", down), "strike" if down else "release")

    def slid(self, place: float) -> None:
        self.fader = place
        self.put("out", osc_packet(f"/{self.name}/fader", place), "fader")

    def repeated(self) -> None:
        self.put("out", osc_packet(f"/{self.name}/pad", self.down), "repeat")

    def put(self, way: str, raw: bytes, what: str) -> None:
        """Onto the wire, which may lose it or hold it back."""
        if self.chance.random() >= self.loss:
            heappush(self.waiting[way], (self.now + self.chance.uniform(0, self.late), next(self.order), raw))
        else:
            self.lost = [*self.lost[-60:], (what, self.now)]

    def answers(self) -> list[bytes]:
        for raw in super().answers():
            self.put("in", raw, "answer")
        return self.due("in")

    def due(self, way: str) -> list[bytes]:
        came = []
        while self.waiting[way] and self.waiting[way][0][0] <= self.now:
            came.append(heappop(self.waiting[way])[2])
        return came

    def step(self, now: float) -> dict:
        said = super().step(now)
        for raw in self.due("out"):
            self.send(raw)
        return said

    def told(self, address: str, *said) -> None:
        self.lamp = said[0]

    def holds(self) -> dict:
        return {"down": self.down, "fader": self.fader, "lamp": self.lamp, "lost": self.lost}


def main() -> None:
    parser = ArgumentParser()
    for name in ("desk", "pads", "lighting", "trials"):
        parser.add_argument(f"--{name}", help="the address this one sends to")
    parser.add_argument("--lamps", default="udp://127.0.0.1:0", help="where the lamps listen that the consoles stand with")
    parser.add_argument("--told", action="store_true", help="go by the times on standard input")
    given = parser.parse_args()

    devices: dict[str, Device] = {}
    if given.desk:
        devices |= {"desk": Desk(given.desk), "tablet": Tablet(given.desk)}
    if given.pads:
        devices["pads"] = Pads(given.pads)
    if given.lighting:
        devices |= {"console 1": Console(given.lighting, FIRST, first), "console 2": Console(given.lighting, SECOND, second),
                    "lamps": Lamps(given.lamps)}
    if given.trials:
        devices |= {name: Trial(given.trials, name) for name in TRIALS}

    def step(now: float) -> dict:
        """What each device holds, and how many packets went out to each address."""
        said = {name: device.step(now) for name, device in devices.items()}
        sent = {to: sum(device.sent for device in devices.values() if device.to == to) for to in {each.to for each in devices.values()} if to}
        return {"holds": said, "sent": sent}

    try:
        if given.told:
            for line in sys.stdin:
                print(json.dumps(step(float(line))), flush=True)
            return
        started, before = time.monotonic(), None
        while True:
            now = step(time.monotonic() - started)["holds"]
            if now != before:
                before = now
                print(json.dumps(now), flush=True)
            time.sleep(1 / 60)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
