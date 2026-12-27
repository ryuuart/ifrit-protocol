"""The network that is watched, as a program of its own: twelve wards, five relays, a camera, a gatehouse and a console.

    python3 wardnet_live/network.py

plays it by its own clock, over and over, to the doors the wall keeps open for
others, which are two: what would go by line or file goes by datagram. With
`--told` it goes by another's clock and says first where it can be called for
lines: it reads a time from each line, sends what is due by then, and answers
with a line that says what it has sent so far and how much of it was answered.
It opens connections on this machine alone.

A message is made by one of them, goes through a relay and leaves for the wall
some thousandths of a second later, or two seconds later, or twice, or not at
all: all that goes wrong here is done on purpose, by `on_its_way`. Each says when
it was made and when it left, and is numbered among those of its kind and its
sender, so that the wall can tell what it was never sent. What is played depends
on its time alone. How long a door itself takes is another thing, and no part of
the play: as a message is handed to one it is given the `clock` of this machine,
which the wall reads too.

EDIT THESE FIRST
  ROUND, SEED: how long a night is, and which one.
  SILENCES: which ward stops, and when. Nothing is sent that says so.
  CUT, SPLIT: when relay/05 is cut off and hands over what it kept, and when it has two ways of unlike length.
  INTRUSION, FOLLOWED, CAMERA: when somebody is on the wall, what follows from it, and what a camera says meanwhile.
  TRIAL: the first seconds, in which one of each kind goes through each door, as at the start of any shift.
  OVERTAKEN: two alarms behind relay/05 whose end takes another way than they do, and arrives in the wrong place.
  RAISED, CLEARED, HANDS, ROWS, CARDS: the rest of the night.
  BROKEN: what cannot be read, each in its own way.
"""

import json
import socket
import sys
import time
from argparse import ArgumentParser
from collections import Counter
from collections.abc import Iterator
from itertools import count
from math import exp, sin, tau
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from typing import NamedTuple
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).parent.parent))   # as a program of its own this knows its folder alone
from wardnet_live.websocket import Caller  # noqa: E402

ROUND, SEED = 40, 7
DOORS = {"Datagrams": "trial/udp", "Lines": "trial/tcp", "Browser": "trial/web", "File": "trial/file"}       # and who tries each
TAKEN = 0.002                       # how long the threads that listen have to take what was sent, before the answer

WARDS = [f"ward/{number:02d}" for number in range(1, 13)]
RELAYS = {"relay/01": WARDS[0:2], "relay/02": WARDS[2:4], "relay/03": WARDS[4:7], "relay/04": WARDS[7:9], "relay/05": WARDS[9:12]}
RELAY = {ward: relay for relay, wards in RELAYS.items() for ward in wards}
SILENCES = {"ward/04": 5.0, "ward/09": 13.8}            # until the round is over
SPLIT = 3.0, 16.0                                       # relay/05 has a near way and a far one
CUT = 8.2, 10.0
WAYS = 0.018, 0.165
INTRUSION = 7.0
FOLLOWED = {"FENCE STRAIN": 52, "VIDEO LOST": 41, "DOOR CONTACT": 28, "LINK SLOW": 18}
CAMERA = 8.0, 9.2, 3000, 289                            # from, to, how many, and how many of them are lost

TRIAL = 0.1, 0.34                                       # when the first door is tried, and how long after it the next
TRIED = [(0.00, "beat", {"every": 1000}), (0.03, "row", {"tag": "INFO", "body": "trial of this door"}), (0.06, "gauge", {"name": "trial", "value": 1}),
         (0.09, "card", {"title": "TRIAL", "value": "heard"}), (0.12, "alarm", {"name": "TRIAL", "priority": 3}),
         (0.15, "shelve", {"seconds": 0.05, "by": "console 3"}), (0.24, "ack", {"by": "console 3"}),
         (0.27, "clear", {"name": "TRIAL"}), (0.29, "weather", {"cloud": 0.4})]
OVERTAKEN = [(12.60, "ward/10", "HATCH OPEN", True, "far"), (12.66, "ward/10", "HATCH OPEN", False, "near"),
             (14.30, "ward/12", "WICKET OPEN", True, "near"), (14.42, "ward/12", "WICKET OPEN", False, "far"),
             (14.50, "ward/12", "WICKET OPEN", True, "near")]

RAISED = [(3.4, "relay/05", "LINK SPLIT", 2), (INTRUSION, "ward/07", "INTRUSION", 1), (13.9, "ward/02", "OVERHEATING", 2),
          *((12.9 + 0.33 * turn, "ward/11", "DOOR CONTACT", 2) for turn in range(9)), (16.35, "ward/06", "BATTERY LOW", 3)]
CLEARED = [(15.5, "ward/02", "OVERHEATING"), *((13.05 + 0.33 * turn, "ward/11", "DOOR CONTACT") for turn in range(9)),
           (24.0, "relay/05", "LINK SPLIT"), (28.0, "ward/07", "INTRUSION"), (29.0, "ward/12", "WICKET OPEN"), (30.0, "ward/06", "BATTERY LOW")]
HANDS = [(5.9, "ack", {"of": "relay/05 LINK SPLIT", "by": "console 3"}), (11.0, "ack", {"of": "ward/07 INTRUSION", "by": "console 3"}),
         (16.2, "shelve", {"of": "ward/11 DOOR CONTACT", "seconds": 30, "by": "console 3"}),
         (22.0, "ack", {"of": "ward/04 SILENT", "by": "site lead"}), (23.0, "ack", {"of": "ward/09 SILENT", "by": "site lead"}),
         (23.5, "ack", {"of": "ward/02 OVERHEATING", "by": "console 3"}), (24.5, "ack", {"of": "ward/06 BATTERY LOW", "by": "console 3"}),
         (25.0, "ack", {"of": "ward/10 HATCH OPEN", "by": "console 3"}), (25.3, "ack", {"of": "ward/12 WICKET OPEN", "by": "console 3"})]
AGAIN = 0.4                                             # a hand that was not answered in time presses once more: here, the second

ROWS = [
    (0.31, "Lines", "gatehouse", "INFO", "shift begins · console 3 is signed in"),
    (0.92, "Datagrams", "ward/01", "INFO", "sweep done · nothing on the wall"),
    (1.74, "File", "clock", "INFO", "set against the mast · off by 3 ms"),
    (2.43, "Datagrams", "ward/08", "INFO", "lamp 8c is out · second lamp lit"),
    (3.06, "Datagrams", "relay/05", "WARN", "two ways to the mast · taking both"),
    (4.21, "Lines", "gatehouse", "INFO", "gate shut · key with post 1"),
    (5.35, "Datagrams", "ward/12", "INFO", "sweep done · one fox"),
    (6.52, "File", "backup", "INFO", "copy of last night begun"),
    (7.02, "Datagrams", "ward/07", "ALARM", "pressure on the parapet · 84 kg · moving east"),
    (7.61, "Datagrams", "ward/06", "WARN", "strain passes along the wall from 07"),
    (8.31, "Datagrams", "ward/10", "INFO", "sweep begins · east half"),
    (8.52, "Datagrams", "ward/11", "INFO", "sweep begins · east half"),
    (8.74, "Datagrams", "ward/12", "INFO", "sweep begins · east half"),
    (9.03, "Datagrams", "ward/10", "WARN", "steps on the glacis · going away"),
    (9.28, "Datagrams", "ward/11", "WARN", "steps on the glacis · going away"),
    (9.47, "Datagrams", "ward/12", "WARN", "steps on the glacis · lost"),
    (9.71, "Datagrams", "ward/10", "INFO", "sweep done · nothing on the wall"),
    (9.88, "Datagrams", "ward/11", "INFO", "sweep done · nothing on the wall"),
    (10.42, "Lines", "gatehouse", "INFO", "post 3 is on its way to 07"),
    (11.32, "Browser", "console/3", "INFO", "seen it · post 3 has the light"),
    (12.31, "Lines", "gatehouse", "INFO", "post 3 at 07 · somebody was here"),
    (13.44, "File", "backup", "INFO", "copy of last night done"),
    (14.52, "Lines", "gatehouse", "INFO", "post 3 walks the wall to 08"),
    (15.21, "Browser", "console/3", "INFO", "sent a man to look at the door of 11"),
    (16.02, "Datagrams", "ward/12", "INFO", "sweep done · nothing on the wall"),
    (19.4, "Lines", "gatehouse", "INFO", "post 3 at 08 · nobody"),
    (21.3, "Browser", "console/3", "INFO", "cable of 04 is cut · repair called"),
    (26.8, "Lines", "gatehouse", "INFO", "one person at the gate · held"),
    (33.0, "Datagrams", "ward/01", "INFO", "sweep done · nothing on the wall"),
]
THRICE = 16.02                                          # the row of this time is sent three times
CARDS = [(0.4, "Lines", "gatehouse", "GUARD", "post 3", "Okafor, until 06:00"), (0.6, "Lines", "gatehouse", "GATE", "shut", "key with post 1"),
         (0.7, "Datagrams", "ward/09", "BATTERY", "71 %", "ward/09"), (6.7, "Datagrams", "ward/09", "BATTERY", "70 %", "ward/09"),
         (12.7, "Datagrams", "ward/09", "BATTERY", "69 %", "ward/09"), (12.4, "Lines", "gatehouse", "GUARD", "at 07", "Okafor, until 06:00")]

BROKEN = [
    (4.6, "Lines", b'{"kind": "gauge", "from": "well", "name": "level", "value": NaN}'),
    (10.7, "Datagrams", b"\xff\xfe\x00relay\x05\x00"),
    (12.0, "File", b'{"kind": "card", "from": "backup", "title": "COPY", "val'),
    (15.0, "Browser", b'{"kind": "weather", "from": "console/3", "cloud": 0.4}'),
    (15.8, "Datagrams", b'{"kind": "gauge", "from": "ward/12", "name": "strain", "value": "high"}'),
    (16.5, "File", '{"kind": "row", "from": "guest", "tag": "INFO", "body": "\u202ellaw eht no gnihton\u202c"}'.encode()),
]


class Made(NamedTuple):
    """A message as whoever makes it has it."""

    time: float
    door: str
    sender: str
    kind: str
    fields: dict
    by: str | None = None           # which of the two ways of relay/05 it takes, where that is no matter of chance


class Sent(NamedTuple):
    """A message as it leaves for the wall, or as it does not."""

    left: float
    door: str
    kind: str
    raw: bytes | None               # None where it is lost on the way


def strain(chance: Random, place: int, at: float) -> float:
    """What a length of wall bears, from 0 to 100: the wind, whoever leans on it, and once a bird, for a tenth of a second."""
    wind = 7 + 3 * sin(tau * (at / 9 + place / 12)) + 14 * exp(-((at - 12.2 - 0.12 * place) / 0.7) ** 2)
    leaning = {5: (40, 7.7), 6: (86, 7.15), 7: (52, 8.0)}.get(place)
    pressed = leaning[0] * exp(-((at - leaning[1]) / 0.32) ** 2) if leaning else 0
    bird = 64 if place == 2 and round(at, 1) == 10.9 else 0
    return round(min(100, max(0, wind + pressed + bird + chance.gauss(0, 1.3))), 1)


def load(chance: Random, at: float) -> float:
    """How busy the wall's own node is, from 0 to 1. One spike of a sixtieth of a second is among them."""
    busy = 0.55 * exp(-((at - 8.5) / 0.9) ** 2)
    return round(0.98 if round(60 * at) == 862 else min(1, 0.31 + 0.04 * sin(tau * at / 5) + busy + chance.gauss(0, 0.012)), 3)


def made(chance: Random) -> Iterator[Made]:
    """All that is said in a round, in no order."""
    beats = {ward: 0.93 if RELAY[ward] == "relay/05" else 0.05 + 0.071 * place for place, ward in enumerate(WARDS)}
    for place, ward in enumerate(WARDS):
        ends = SILENCES.get(ward, ROUND)
        for beat in range(ROUND):
            if (at := beat + beats[ward] + chance.uniform(-0.01, 0.01)) < ends:
                yield Made(at, "Datagrams", ward, "beat", {"every": 1})
        for tenth in range(10 * ROUND):
            if (at := tenth / 10 + 0.003 * place) < ends:
                yield Made(at, "Datagrams", ward, "gauge", {"name": "strain", "value": strain(chance, place, at)})
    for sixtieth in range(60 * ROUND):
        yield Made(sixtieth / 60 + 0.001, "Datagrams", "node/07", "gauge", {"name": "load", "value": load(chance, sixtieth / 60)})

    begins, ends, many, _ = CAMERA
    for shot in range(many):
        yield Made(begins + (ends - begins) * shot / many, "Datagrams", "camera/07", "row",
                   {"tag": "DEBUG", "body": f"frame {shot:04d} · edge {chance.randrange(4096):04x} · no match"})
    names = [(name, f"{'fence' if name == 'FENCE STRAIN' else 'camera' if name == 'VIDEO LOST' else 'post'}/{number:02d}")
             for name, many in FOLLOWED.items() for number in range(1, many + 1)]
    chance.shuffle(names)
    for place, (name, sender) in enumerate(names):
        at = INTRUSION + 0.05 + 1.15 * place / len(names)
        yield Made(at, "Datagrams", sender, "alarm", {"name": name, "priority": 3})
        yield Made((11.6 if place % 12 else 27) + 2 * place / len(names), "Datagrams", sender, "clear", {"name": name})

    for at, sender, name, priority in RAISED:
        yield Made(at, "Lines" if sender == "relay/05" else "Datagrams", sender, "alarm", {"name": name, "priority": priority})
    for at, sender, name in CLEARED:
        yield Made(at, "Datagrams", sender, "clear", {"name": name})
    for at, sender, name, holds, way in OVERTAKEN:
        yield Made(at, "Datagrams", sender, "alarm" if holds else "clear", {"name": name, **({"priority": 2} if holds else {})}, way)
    for place, (door, sender) in enumerate(DOORS.items()):
        for after, kind, fields in TRIED:
            of = {"of": f"{sender} TRIAL"} if kind in ("ack", "shelve") else {}
            yield Made(TRIAL[0] + TRIAL[1] * place + after, door, sender, kind, {**of, **fields})
    for at, kind, fields in HANDS:
        yield Made(at, "Browser", "console/3", kind, fields)
    for at, door, sender, tag, body in ROWS:
        yield Made(at, door, sender, "row", {"tag": tag, "body": body})
    for at, door, sender, title, value, note in CARDS:
        yield Made(at, door, sender, "card", {"title": title, "value": value, "note": note})


def on_its_way(chance: Random, said: Made, lost: bool) -> list[float]:
    """When it leaves for the wall: once, later, more than once, or never."""
    relay, at = RELAY.get(said.sender, said.sender), said.time
    if said.door != "Datagrams":
        way = 0.009
    elif relay == "relay/05" and SPLIT[0] <= at < SPLIT[1]:
        way = WAYS[("near", "far").index(said.by)] if said.by else chance.choice(WAYS)
    else:
        way = WAYS[0]
    left = at + way + chance.uniform(0, 0.006)
    if relay == "relay/05" and CUT[0] <= at < CUT[1]:
        return [] if said.kind == "gauge" else [CUT[1]]         # it has room for what happened, and none for how it stood
    if lost:
        return []
    if said.kind == "ack" and at == INTRUSION + 4:
        return [left, left + AGAIN]
    if at == THRICE:
        return [left, left + 0.12, left + 0.31]
    return [left]


def night(turn: int, numbers: Counter) -> list[Sent]:
    """A round of the show, in the order it leaves."""
    chance, begins, sent = Random(SEED), turn * ROUND, []
    camera = {f"{shot:04d}" for shot in chance.sample(range(CAMERA[2] - 1), CAMERA[3])}
    for said in sorted(made(chance), key=lambda each: each.time):
        numbers[said.sender, said.kind] += 1
        number, lost = numbers[said.sender, said.kind], said.kind == "gauge" and chance.random() < 0.006
        lost |= said.fields.get("tag") == "DEBUG" and said.fields["body"].split()[1] in camera
        lost |= (said.sender, said.kind, int(said.time)) == ("ward/06", "beat", 12)
        ways = on_its_way(chance, said, lost)
        for left in ways:
            whole = {"kind": said.kind, "from": said.sender, "seq": number, "made": round(begins + said.time, 4),
                     "left": round(begins + left, 4), **said.fields}
            sent.append(Sent(begins + left, said.door, said.kind, json.dumps(whole, ensure_ascii=False).encode()))
        if not ways:
            sent.append(Sent(begins + said.time, said.door, said.kind, None))
    broken = [*BROKEN, *((TRIAL[0] + TRIAL[1] * place + 0.31, door, b'{"kind": "row", "from": "trial", "bo') for place, door in enumerate(DOORS))]
    sent += [Sent(begins + at, door, "broken", raw) for at, door, raw in broken]
    return sorted(sent, key=lambda each: each.left)


class Lines:
    """The end of each door that is not the wall's."""

    def __init__(self, datagrams: str, browser: str, lines: int, folder: Path) -> None:
        self.answered, where = Counter(), urlsplit(datagrams)
        self.datagrams, self.wall = socket.socket(socket.AF_INET, socket.SOCK_DGRAM), (where.hostname, where.port)
        self.datagrams.setblocking(False)
        self.browser = Caller(browser, lambda answer: self.answered.update(["Browser"]))
        self.server = socket.create_server(("127.0.0.1", lines))
        self.server.settimeout(5)
        self.called = None                      # who calls for lines
        self.file = open(folder / "wardnet.log", "wb", buffering=0)
        self.where = {"lines": f"tcp://127.0.0.1:{self.server.getsockname()[1]}", "file": f"file:{self.file.name}"}

    def send(self, door: str, raw: bytes, is_broken: bool) -> None:
        if not is_broken:
            raw = b'%s, "clock": %.6f}' % (raw[:-1], time.time())
        match door:
            case "Datagrams":
                self.datagrams.sendto(raw, self.wall)
            case "Browser":
                self.browser.say(raw)
            case "File":
                self.file.write(raw + b"\n")
            case "Lines":
                if self.called is None:
                    self.called, _ = self.server.accept()
                self.called.sendall(raw + b"\n")

    def hear(self) -> Counter:
        """How many answers have come, through each door that can carry one."""
        while True:
            try:
                self.datagrams.recv(65536)
            except (BlockingIOError, ConnectionRefusedError):
                return self.answered
            self.answered["Datagrams"] += 1


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("--datagrams", default="udp://127.0.0.1:27030", help="where the wall takes datagrams")
    parser.add_argument("--browser", default="ws://127.0.0.1:27031/wardnet", help="where the wall answers a browser")
    parser.add_argument("--lines", type=int, default=0, help="the port at which this answers whoever calls for lines, if it is told the time")
    parser.add_argument("--told", action="store_true", help="go by the times on standard input")
    given = parser.parse_args()

    numbers, sent, started = Counter(), Counter(), time.monotonic()
    with TemporaryDirectory() as folder:
        lines = Lines(given.datagrams, given.browser, given.lines, Path(folder))
        told = map(float, sys.stdin) if given.told else None
        if told:
            print(json.dumps(lines.where), flush=True)

        def answer() -> None:
            time.sleep(TAKEN)
            print(json.dumps({"sent": sent, "answered": lines.hear()}), flush=True)

        now = -1.0
        try:
            for turn in count():
                for one in night(turn, numbers):
                    while one.left > now:
                        if told:
                            if now >= 0:
                                answer()
                            now = next(told)
                        else:
                            time.sleep(max(0, started + one.left - time.monotonic()))
                            now = one.left
                    sent[one.door] += 1
                    if one.raw is not None:
                        lines.send(one.door if told or one.door == "Browser" else "Datagrams", one.raw, one.kind == "broken")
                        lines.hear()
        except (KeyboardInterrupt, StopIteration, ConnectionError):
            pass                        # interrupted, or the wall is gone


if __name__ == "__main__":
    main()
