"""Hands that are not there: what twenty-six phones say in one evening of twelve seconds, and the wires it comes over.

Each says what the page would say, by its own clock, and each goes its own way:
most fly gently, three come late, one is taken outside and comes back, one leaves
for good, one falls asleep in a pocket, one is held up on its line and then heard
all at once, one is far from the access point, two sit behind one router, and two
send what cannot be read. Number 12 does not use the page at all: it is a program
somebody wrote on the way in, and says twice as much a second as the page allows
itself. All of it is drawn by chance from a seed, so it is the same at every run.

    python sketches/phone_sky/audience.py                   # the same hands as so many real connections, to a door on this machine
    python sketches/phone_sky/audience.py --hands 6
"""

import json
from functools import cached_property
from math import cos, pi, sin
from random import Random
from typing import NamedTuple

SAID_EVERY, HERE_EVERY, ASKED_AGAIN = 1 / 30, 0.5, 0.4     # seconds: of a drag, of a phone that only is here, of an event with no answer
TRIES = 8                                                  # how many times an event is said before it is let go of
SECONDS = 12


class Arrived(NamedTuple):
    at: float
    sent: float
    token: str
    raw: bytes
    address: str


class Wire:
    """What becomes of a message: how late it comes, by how much that differs, and how many never do.

    Each of three spans has a beginning and an end. In a ``stall`` nothing comes,
    and all of it comes as it ends. In a ``gap`` nothing comes, ever. ``asleep`` is the
    page's own doing, which says nothing then.
    """

    def __init__(self, late: float, spread: float, lost: float = 0, stall: tuple[float, float] = (0, 0), gap: tuple[float, float] = (0, 0),
                 asleep: tuple[float, float] = (0, 0), seed: int = 1) -> None:
        self.late, self.spread, self.lost, self.chance = late, spread, lost, Random(seed)
        self.stall, self.gap, self.asleep = stall, gap, asleep

    def carry(self, sent: float) -> float | None:
        """When what is sent now comes, or None where it never does."""
        late, lost = self.late + self.spread * self.chance.uniform(-1, 1), self.chance.random() < self.lost
        if self.stall[0] <= sent < self.stall[1]:
            return self.stall[1] + 0.2 * late
        if self.gap[0] <= sent < self.gap[1]:
            return None
        return None if lost else sent + late

    def until_answered(self, sent: float, tries: int = TRIES) -> list[float]:
        """When each saying of an event comes, that is said again for as long as no answer has."""
        came, answered = [], float("inf")
        for turn in range(tries):
            at = sent + turn * ASKED_AGAIN
            if at >= answered:
                break
            if (there := self.carry(at)) is not None:
                came.append(there)
                if (back := self.carry(there)) is not None:
                    answered = min(answered, back)
        return came


class Phone:
    """One page in one hand. What it says is written down with the time it is sent at, and carried over its wire."""

    def __init__(self, place: int, wire: Wire, address: str) -> None:
        self.chance = Random(100 + place)
        self.token = f"{self.chance.getrandbits(32):08x}"
        self.wire, self.address, self.clock = wire, address, self.chance.uniform(2, 900)       # its clock is its own
        self.plans: list[tuple[float, bytes | dict, bool, Wire]] = []

    def says(self, at: float, kind: str, again: bool = False, **what) -> None:
        """``again`` is of what is said once and may not be lost, an event or a choice: it is said until it is answered."""
        self.plans.append((at, {"kind": kind, **what}, again, self.wire))

    def raw(self, at: float, raw: bytes) -> None:
        self.plans.append((at, raw, False, self.wire))

    @cached_property
    def said(self) -> list[Arrived]:
        """All that comes of what it says. A page counts as it speaks, so the numbers are given in the order of the clock."""
        came, down = [], False
        for count, (at, what, again, wire) in enumerate(sorted(self.plans, key=lambda plan: plan[0]), 1):
            if isinstance(what, dict):                              # every sign of life says whether the finger is down
                down = what.get("down", down)
                what = {**what, "down": down} if what["kind"] == "Here" else what
            raw = what if isinstance(what, bytes) else json.dumps(
                {"kind": what["kind"], "n": count, "at": round(1000 * (at + self.clock)), **what}).encode()
            there = wire.until_answered(at) if again else [wire.carry(at)]
            came += [Arrived(each, at, self.token, raw, self.address) for each in there if each is not None]
        return came

    def flies(self, start: float, end: float, every: float = SAID_EVERY, reach: float = 0.8, slow: float = 1) -> None:
        """A drag: the finger goes down, along a curve, and up."""
        a, b, c = (self.chance.uniform(0, 2 * pi) for _ in range(3))
        for step in range(round((end - start) / every) + 1):
            at = start + step * every
            x = reach * (0.7 * sin(slow * 1.1 * at + a) + 0.3 * sin(slow * 2.3 * at + b))
            y = reach * (0.8 * cos(slow * 0.9 * at + c))
            self.says(at, "Pull", x=round(x, 3), y=round(y, 3), down=True)
        self.says(end + every, "Pull", x=round(x, 3), y=round(y, 3), down=False)

    def leans(self, start: float, end: float, middle: float, every: float = 0.25) -> None:
        phase = self.chance.uniform(0, 6)
        for step in range(round((end - start) / every)):
            at = start + step * every
            self.says(at, "Lean", lean=round(max(-1, min(1, middle + 0.25 * sin(0.8 * at + phase))), 3))

    def stays(self, start: float, end: float) -> None:
        """The page is opened, which the wall hears of by the connection itself, and says that it is there until it is not."""
        wire, self.wire = self.wire, Wire(0.05, 0)
        self.says(start, "Here")
        self.wire = wire
        for step in range(1, round((end - start) / HERE_EVERY) + 1):
            self.says(start + step * HERE_EVERY, "Here")


SEVENTH, LOUD, BACK, LEFT, ASLEEP, STALLED, FAR = 7, 12, 5, 16, 8, 15, 20         # whose numbers these are
LATE = {24: 2.1, 25: 5.0, 26: 10.2}                          # who comes when
ONE_ROUTER = 3, 14
STALL = 5.3, 7.05


def hands(seconds: float = SECONDS) -> list[Phone]:
    """Everybody of the evening, in the order they come."""
    phones = []
    for place in range(1, 27):
        chance = Random(place)
        start = LATE.get(place, 0.075 * place)
        end = {LEFT: 4.0, ASLEEP: 7.4}.get(place, seconds)
        wire = Wire(0.110, 0.090, seed=place) if place == FAR else Wire(0.045, 0.03, lost=0.1 if place == SEVENTH else 0.02, seed=place,
                                                                        stall=STALL if place == STALLED else (0, 0))
        phone = Phone(place, wire, "10.0.0.31" if place in ONE_ROUTER else f"10.0.0.{40 + place}")
        phones.append(phone)
        spans = [(start, 2.0), (9.2, end)] if place == BACK else [(start, end)]
        for since, until in spans:
            phone.stays(since, until)
            if place == LOUD:
                phone.flies(since + 0.2, until, every=1 / 60, reach=1, slow=2.4)
                phone.leans(since + 0.2, until, -0.9, every=1 / 60)
                for press in range(int((until - since) * 2.5)):
                    phone.says(since + 0.3 + press * 0.4, "Gust", again=True)
                continue
            phone.leans(since + 0.1, until, chance.uniform(-0.15, 0.75))
            at = since + chance.uniform(0.2, 0.9)
            if place == FAR:
                phone.flies(at, until, slow=1.6)
            while place not in (SEVENTH, FAR) and at < until - 0.4:
                on = min(at + chance.uniform(1.4, 3.2), until - 0.1)
                phone.flies(at, on)
                at = on + chance.uniform(0.3, 1.4)
            at = since + chance.uniform(1.0, 5.0)
            while place != SEVENTH and at < until:
                phone.says(at, "Gust", again=True)
                at += chance.uniform(5, 11)
        if place == SEVENTH:
            for since, until in ((0.7, 3.1), (4.3, 7.0), (8.3, 11.6)):
                phone.flies(since, until)
            for at in (1.4, 3.5, 3.72, 3.94, 4.12, 7.4, 10.1, 10.25, 10.4, 10.6):
                phone.says(at, "Gust", again=True)
            phone.says(2.3, "Palette", again=True, evening="tide")
            phone.says(10.05, "Find", again=True)
        if place == 18:
            phone.says(4.9, "Palette", again=True, evening="ember")
        if place == 3:
            phone.says(7.8, "Palette", again=True, evening="dusk")
        if place == 9:      # a number with no end, and a message that was cut short
            phone.raw(3.3, b'{"kind":"Here","n":1e999,"at":0}')
        if place == 21:
            phone.raw(6.6, b'{"kind":"Lean","n":88,"at":7')
    return phones


def evening(phones: list[Phone]) -> list[Arrived]:
    """All that comes, in the order it does."""
    return sorted((said for phone in phones for said in phone.said), key=lambda said: said.at)


def main() -> None:
    import argparse
    import time
    from http.client import HTTPConnection
    from threading import Thread

    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--hands", type=int, default=24)
    parser.add_argument("--port", type=int, default=8848)
    parser.add_argument("--path", default="/sky/")
    given = parser.parse_args()
    began, tallies = time.monotonic(), []

    def play(phone: Phone) -> None:
        """One connection that is kept, as a browser keeps one, and one more that is told."""
        line, heard, slowest = HTTPConnection("127.0.0.1", given.port, timeout=5), 0, 0.0
        for said in sorted(phone.said, key=lambda said: said.sent):
            time.sleep(max(0.0, began + said.sent - time.monotonic()))
            asked = time.monotonic()
            line.request("POST", f"{given.path}?hand={phone.token}", body=said.raw)
            answer = line.getresponse().read()
            slowest, heard = max(slowest, time.monotonic() - asked), heard + (b"heard" in answer or b"refused" in answer)
        tallies.append((heard, len(phone.said), slowest))

    threads = [Thread(target=play, args=(phone,)) for phone in hands()[:given.hands]]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if len(tallies) < len(threads):
        raise SystemExit(f"nobody answers at 127.0.0.1:{given.port}{given.path}")
    print(f"{len(tallies)} hands, {sum(heard for heard, _, _ in tallies)} of {sum(said for _, said, _ in tallies)} messages answered, "
          f"the slowest after {1000 * max(slowest for _, _, slowest in tallies):.0f} ms")


if __name__ == "__main__":
    main()
