"""An OSC desk, a MIDI pad controller and lighting consoles steer one stage, and each is told what became of it.

A control surface is a second place where a value stands. A fader, a ring of
lights, a pad and a lamp each hold what they were last told, so what is hard
about them is that one value has two holders, or five.

The stage is a lighting designer's model box: six silks in a wind, a wash with
a strobe, eight footlights, a spot that follows whoever stands there. What each
of these is moved by is one word of `steered`: the box is given values, and
never knows by which wire they came. Before the box stand the devices, drawn as
they say they stand, and beside it three lamps that hold what they were
answered.

Below are the ways a message is taken, what becomes of a value that two hands
move, each wire with all that came on it and what goes back, one pad on four
wires of which three fail, any value by any control, and the box again with one
word of `steered` changed.

The devices are another program, `control_surfaces/devices.py`, which the
sketch starts. It has no clock of its own: every frame tells it the time and
waits until what it sent has come, and the next frame hears it.

EDIT THESE FIRST
  steered: what moves each value, `wind=control(74)`, and how it is taken: state, event, gate, level or latched, and how fast.
  DESK, PADS, LIGHTS, LAMPS, STAND_INS: for a device of your own, take its name out of STAND_INS and say where it is:
    "udp://:27070" for a desk, "midi:Launchpad" for a controller, "udp://:6454" for consoles and LAMPS for the lamps they light.
  PAGES: which values the eight faders of a desk have, page by page.
  LIT_AT, TINTS: when a pad is told that its footlight is lit, and the number of its colour.
  TOLD_AGAIN: the seconds after which the lamps are told again what they hold.
"""

import json
import sys
from collections import defaultdict, deque
from collections.abc import Callable
from functools import partial
from inspect import signature
from itertools import cycle
from pathlib import Path
from subprocess import PIPE, Popen
from typing import NamedTuple

import numpy as np

from sigil import Frame, Graphics, kit, on_cleanup, on_mount, sketch, use_frame, use_time
from sigil.color import rgba, with_alpha
from sigil.elements import Element, box, canvas, rule, text
from sigil.feed import Feed, osc
from sigil.motion import clamp, remap
from sigil.signals import Readable, computed, signal, untrack, when
from sigil.world import camera, group
from control_surfaces import rig
from control_surfaces.taking import (
    TAKEN, Ears, Source, Value, control, dimmer, event, fader, gate, hear, latched, level, merged, note, paired, placed, state, turned,
)
from control_surfaces.wires import BAUD, PULSING, STEADY, Said, artnet, artnet_packet, control_packet, light_packet, midi, osc_packet, port, said_by

DESK = PADS = LIGHTS = "udp://127.0.0.1:0"      # port 0 is one that the system picks, and the stand-ins are told which
LAMPS = ""                                      # where the lamps listen; the stand-in's say so themselves
STAND_INS = ["desk", "pads", "lighting", "trials"]

NOTES = range(36, 44)
SPOT = 44                           # the pad that lights the follow spot
GUST, PALETTE = placed("/gust", 1), [placed("/palette", 1, at=part) for part in range(3)]
CHASE = [dimmer(6), dimmer(7), dimmer(8)] * 3
PAGE = Source(("/1", "/2"), lambda: lambda said, value: float(said.address == "/2"))
PAGES = {
    1: ["wind", "gust", "red", "green", "blue", "strobe", "follow", "master"],
    2: [f"foot {place + 1}" for place in range(len(NOTES))],
}

LIT_AT = 0.35
TINTS = [9, 37, 45]                 # the numbers a pad knows its colours by, one after another, as the footlights have theirs
DARK, WHITE = rig.IDLE, 3
OPEN, FLASHES = 0.36, (2, 14)       # the part of a round that the strobe is open, and the rounds a second from its foot to its top
WARM = 0.0, 0.18, 0.74              # the wash until somebody says one, as light
MOST, TOLD_AGAIN = 40, 0.8          # packets a second to the lamps: DMX behind them takes 44, and what stands still is said again

SPAN, LOOP = 12, 14                 # the seconds that a lane goes back, and those after which the devices begin again
DRAWN = 12                          # times a second that the lanes are drawn
INK, GREY, RED, PALE, HAIR, ASH = (getattr(kit.PALETTE, name) for name in ("figure", "sky", "warm", "rose", "rule", "ash"))


class Show(NamedTuple):
    """Every value of the stage, each with who moved it last."""
    wind: Value
    gust: Value
    wash: list[Value]
    strobe: Value
    feet: list[Value]
    follow: Value
    followed: Value
    master: Value

    def named(self, name: str) -> Value:
        if name.startswith("foot "):
            return self.feet[int(name[5:]) - 1]
        return dict(zip(("red", "green", "blue"), self.wash)).get(name) or getattr(self, name)


def steered(
    ears,
    wind=(fader(1), turned(16)),
    gust=GUST,
    wash=[dimmer(1), dimmer(2), dimmer(3)],
    strobe=dimmer(5),
    feet=[note(number) for number in NOTES],
    follow=paired(1),
    followed=note(SPOT),
    master=turned(23),
):
    return Show(
        state(ears, wind, 0.5, ease=0.3),
        event(ears, gust, rise=0.15, fall=1.2),
        [state(ears, *part, ease=0.1) for part in zip(wash, WARM)],
        level(ears, strobe),
        [gate(ears, foot, rise=0.05, fall=0.35) for foot in feet],
        state(ears, follow, 0.22, ease=0.04),
        latched(ears, followed),
        state(ears, master, 0.8, ease=0.1),
    )


WIRED = {name: given.default for name, given in signature(steered).parameters.items() if name != "ears"}


def moving(show: Show) -> rig.Stage:
    """The values as the box takes them. The wave in the silks and the round of the strobe are added up frame by frame, so
    that another speed leaves alone how far they have come."""
    gone, turns = signal(0.0), signal(0.0)

    def wind() -> float:
        return remap(show.wind(), 0, 1, -1, 1)

    @use_frame
    def carry(frame: Frame):
        gone.set(gone() + 5 * abs(rig.blown(wind(), show.gust())) * frame.delta)
        turns.set(turns() + remap(show.strobe(), 0, 1, *FLASHES) * frame.delta if show.strobe() else 0.0)

    return rig.Stage(wind, show.gust, gone, show.wash, lambda: turns() % 1 < OPEN, show.feet, show.follow, show.followed, show.master)


class Wire:
    """A port, the feed that hears it, and what every device that called it holds by now.

    What a device was told outlives the frame it was told in. So that is kept here by who it is and by what, and
    a packet goes only where it would be news.
    """

    def __init__(self, address: str, read: Callable):
        self.time, self.raw = use_time(), b""
        self.port = port(address)
        self.feed = Feed(self.port.open, decode=said_by(read, self.keep), capacity=4096)
        self.lanes = defaultdict(lambda: deque(maxlen=1500))
        self.told, self.answers, self.last, self.count = {}, deque(maxlen=4000), (b"", ""), 0

    def keep(self, raw: bytes):
        self.raw = raw

    def remember(self, said: Said):
        for place, number in enumerate(said.arguments or (1,)):
            if isinstance(number, int | float):
                self.lanes[said.address, place].append((self.time(), number))

    def hold(self, to: str, what: object, said: object, packet: Callable[[], bytes], again: float = 1e9):
        """Tells a device something it does not hold yet, or that it was told so many seconds ago."""
        before, at = self.told.get((to, what), (None, -1e9))
        if to and (before != said or self.time() - at >= again):
            raw = packet()
            self.port.send(raw, to)
            self.told[to, what] = said, self.time()
            self.answers.append((self.time(), to))
            self.last, self.count = (raw, to), self.count + 1

    def forget(self, to: str):
        self.told = {key: said for key, said in self.told.items() if key[0] != to}


# The lanes and the lines.

def seconds(pen: Graphics, now: float, left: float, right: float, every: int = 2) -> Callable:
    """Where each moment of the last seconds stands, with a hairline at every other one, now at the right."""
    def across(at):
        return right - (right - left) * (now - at) / SPAN

    pen.no_stroke()
    pen.text_style(kit.SANS, 10)
    for second in range(max(0, int(now - SPAN) + 1), int(now) + 1):
        if second % every == 0:
            pen.fill(HAIR)
            pen.rect(across(second), 0, 1, pen.height)
            if across(second) < right - 22:
                pen.fill(ASH)
                pen.text(f"{second} s", across(second) + 4, pen.height - 2)
    return across


def stepped(told, now: float, across: Callable, up: Callable, left: float) -> list[tuple[float, float]]:
    """The outline of what was told, each as long as it stood."""
    points = []
    for (at, number), until in zip(told, [*(at for at, _ in list(told)[1:]), now]):
        if across(until) > left:
            points += [(max(left, across(at)), up(number)), (across(until), up(number))]
    return points


class Lane(NamedTuple):
    name: str
    told: Callable[[], list[tuple[float, float]]]
    moves: str = ""
    high: float = 1
    ticks: bool = True              # a line at every message
    ink: str = INK
    said: Callable[[float], str] = "{:.0f}".format
    under: tuple = ()               # what others said of the same, each with its colour


def lanes(tick: Readable[int], now: Readable[float], rows: list[Lane], answered: dict[str, Callable[[], list[float]]], lane: float = 21) -> Element:
    """A lane for every number on a wire: what it was told, for as long as that stood, and what it moves. In red, when it was answered."""
    left, right = 92, 96

    def draw(pen: Graphics):
        tick()
        end, time = pen.width - right, untrack(now)
        across, ground = seconds(pen, time, left, end), 0
        for row in rows:
            ground += lane
            told = [each for each in row.told() if each[0] > time - SPAN - 1]
            ink = row.ink if row.moves else GREY
            pen.fill(HAIR)
            pen.rect(0, ground, pen.width, 0.5)
            def up(number: float) -> float:
                return ground - max(0.8, (lane - 6) * clamp(number / row.high))

            for others, color in row.under:
                outline = stepped([each for each in others() if each[0] > time - SPAN - 1], time, across, up, left)
                if outline:
                    pen.fill(color)
                    pen.polygon([(outline[0][0], ground), *outline, (outline[-1][0], ground)])
            if told:
                outline = stepped(told, time, across, up, left)
                if outline and row.under:
                    pen.no_fill()
                    pen.stroke(ink)
                    pen.stroke_width(1.25)
                    pen.polygon(outline, closed=False)
                    pen.no_stroke()
                elif outline:
                    pen.fill(with_alpha(ink, 0.22))
                    pen.polygon([(outline[0][0], ground), *outline, (outline[-1][0], ground)])
                    if row.ticks:
                        pen.fill(ink)
                        for at, number in told:
                            if across(at) >= left:
                                high = max(1, (lane - 6) * clamp(number / row.high))
                                pen.rect(across(at), ground - high, 1, high)
            pen.fill(kit.PALETTE.foreground if row.moves else ASH)
            pen.text_style(kit.MONO, 10)
            pen.text(row.name, 0, ground - 5)
            pen.text(row.said(told[-1][1]).replace("-", "\N{MINUS SIGN}") if told else "", end + 8, ground - 5)
            pen.text_style(kit.SANS, 11)
            pen.text(row.moves or "nobody", pen.width - 50, ground - 5)
        pen.fill(RED)
        pen.text_style(kit.SANS, 11)
        for name, times in answered.items():
            ground += lane
            times = [at for at in times() if across(at) >= left]
            pen.text(name, 0, ground - 5)
            pen.text(f"{len(times)}", end + 8, ground - 5)
            for at in times:
                pen.rect(across(at), ground - lane + 6, 1, lane - 8)

    return canvas(draw, height=lane * (len(rows) + len(answered)) + 16)


def trace(tick: Readable[int], now: Readable[float], value: Callable[[], float], height: float) -> Element:
    """What a value has been, over the time that a lane goes back."""
    shown = deque(maxlen=SPAN * 30)

    @use_frame(time_step=1 / 30)
    def follow(frame: Frame):
        shown.append((frame.time, value()))

    def draw(pen: Graphics):
        tick()
        time = untrack(now)
        if shown:
            points = np.array(shown)
            points = points[points[:, 0] > time - SPAN]
            pen.fill(HAIR)
            pen.no_stroke()
            pen.rect(0, pen.height - 1, pen.width, 0.5)
            pen.no_fill()
            pen.stroke(INK)
            pen.stroke_width(1.25)
            pen.polygon(np.stack([pen.width * (1 - (time - points[:, 0]) / SPAN), (pen.height - 2) * (1 - points[:, 1]) + 1], 1), closed=False)

    return canvas(draw, height=height)


class Way(NamedTuple):
    """A way of taking a message, and the part of the devices' round that shows it."""
    label: str
    taken: Callable[[], Value]
    source: Source
    span: tuple[float, float]
    caption: str
    ghost: Callable[[], Value] | None = None        # what another way would make of the same
    between: tuple[float, float] = (0, 1)
    torn: bool = False


def way(tick: Readable[int], ears: Ears, given: Way) -> Element:
    """A dot for each message, and the line that the value made of them. It stands still until the devices come to that part again."""
    now, value, ghost = use_time(), given.taken(), given.ghost and given.ghost()
    said, shown, torn = deque(maxlen=600), deque(maxlen=1500), deque(maxlen=200)
    hear(ears, given.source, lambda share, _: said.append((now(), share)), value)
    if given.torn:
        halves = {}

        def half(message: Said):
            """What stands between the two halves: the new coarse one, with the fine one of before."""
            halves[message.address] = message.arguments[0]
            if message.address == given.source.addresses[0] and len(halves) == 2:
                torn.append((now(), (128 * message.arguments[0] + halves[given.source.addresses[1]]) / 16383))
        for address in given.source.addresses:
            ears.listen(address, half)

    @use_frame
    def follow(frame: Frame):
        shown.append((frame.time, value(), ghost() if ghost else 0))

    def draw(pen: Graphics):
        tick()
        start, end = given.span
        start += LOOP * max(0, (untrack(now) - start) // LOOP)
        end += start - given.span[0]
        low, high = given.between

        def across(at):
            return pen.width * (at - start) / (end - start)

        def up(share):
            return pen.height - 18 - (pen.height - 26) * (clamp(share, low, high) - low) / (high - low)

        def within(points) -> np.ndarray:
            return np.array([each for each in points if start <= each[0] <= end] or [(start, low, low)])

        pen.no_stroke()
        pen.text_style(kit.SANS, 10)
        step = 0.2 if end - start < 1 else 0.5 if end - start < 3 else 1 if end - start < 7 else 2
        for index in range(int((end - start) / step) + 1):
            at = (int(start / step) + 1 + index) * step
            if at < end:
                pen.fill(HAIR)
                pen.rect(across(at), 0, 1, pen.height)
                if across(at) < pen.width - 24:
                    pen.fill(ASH)
                    pen.text(f"{at:g} s", across(at) + 4, pen.height - 2)
        pen.fill(HAIR)
        pen.rect(0, up(low), pen.width, 1)
        points = within(shown)
        pen.no_fill()
        if ghost:
            pen.stroke(GREY)
            pen.stroke_width(1.25)
            pen.polygon(np.stack([across(points[:, 0]), [up(share) for share in points[:, 2]]], 1), closed=False)
        pen.stroke(INK)
        pen.stroke_width(2)
        pen.polygon(np.stack([across(points[:, 0]), [up(share) for share in points[:, 1]]], 1), closed=False)
        pen.no_stroke()
        pen.fill(GREY)
        for at, share in said:
            if start <= at <= end:
                pen.circle(across(at), up(share), 2.5 if not given.torn else 1.8)
        pen.fill(RED)
        for at, share in torn:
            if start <= at <= end:
                pen.rect(across(at) - 0.75, up(share) - 4, 1.5, 8)

    return kit.figure(canvas(draw, height=124), label=given.label, code=kit.source(given.taken), caption=given.caption)


# Two hands on one value.

FRAMES = 60
FIRST_HAND = [(0.4, 0.3), (1.5, 0.75)]                      # one hand brings the value from here to there
SECOND_HAND = [(2.4, None), (3.7, 0.95), (5.2, 0.45)]       # and another sets out from where its own control stands
STOOD = 0.2                                                 # where a fader was left that has no motor
KINDS = {"A fader": "It stands where it was left.", "A motor fader": "It was brought to the value while no finger was on it.",
         "An endless encoder": "It has no place to be wrong."}
RULES = {"jump": "The value goes to the hand.", "pickup": "The hand has no hold until it has been where the value stands.",
         "scaled": "Each goes as much of the way it has left."}


def on_the_way(points: list[tuple[float, float]], at: float) -> float:
    for (before, start), (after, end) in zip(points, points[1:]):
        if at < after:
            return remap(clamp(at, before, after), before, after, start, end)
    return points[-1][1]


def two_hands(taken: str, kind: str) -> dict:
    """The same two hands on one value, a frame at a time, by the very rule that `state` takes a message by."""
    value, stood, rows = FIRST_HAND[0][1], STOOD, []
    for frame in range(6 * FRAMES):
        at, before = frame / FRAMES, value
        moved = False
        if at < 2:
            value = on_the_way(FIRST_HAND, at)
        elif at >= SECOND_HAND[0][0]:
            if at - SECOND_HAND[0][0] < 1 / FRAMES:
                stood = STOOD if kind == "A fader" else value
                hand = [(SECOND_HAND[0][0], stood), *SECOND_HAND[1:]]
            place = on_the_way(hand, at)
            moved = place != stood
            if moved:
                share = place if kind == "An endless encoder" else TAKEN[taken](value, stood, place)
                value = value if share is None else share
            stood = place
        elif kind != "A fader":
            stood = value
        rows.append((at, value, stood, moved and value == before, abs(value - before)))
    return {"rows": np.array(rows, dtype=float), "step": max(row[4] for row in rows[2 * FRAMES:]), "dead": sum(row[3] for row in rows) / FRAMES}


def hands(taken: str, kind: str) -> Element:
    came = two_hands(taken, kind)
    rows = came["rows"]

    def draw(pen: Graphics):
        def at(times, shares):
            return np.stack([pen.width * times / 6, 4 + (pen.height - 8) * (1 - shares)], 1)

        pen.no_stroke()
        pen.fill(PALE)
        for time, *_, dead, _ in rows:
            if dead:
                pen.rect(pen.width * time / 6, 0, pen.width / len(rows) + 0.5, pen.height)
        pen.fill(HAIR)
        pen.rect(0, pen.height - 4, pen.width, 0.5)
        pen.no_fill()
        pen.stroke(GREY)
        pen.stroke_width(1.25)
        shown = rows if kind != "An endless encoder" else rows[:0]
        pen.stroke_dasharray([3, 3])
        if len(shown):
            pen.polygon(at(shown[:, 0], shown[:, 2]), closed=False)
        pen.stroke_dasharray([])
        pen.stroke(INK)
        pen.stroke_width(2)
        pen.polygon(at(rows[:, 0], rows[:, 1]), closed=False)

    return box(canvas(draw, height=74), kit.output({"greatest step in a frame": f"{100 * came['step']:.0f} in 100",
                                                    "the hand moved and nothing did": f"{came['dead']:.2f} s"}), gap=6)


# A wire that fails.

FAILS = {"sent": ("As it was sent", "Out of step for as long as a message and its answer take."),
         "lost": ("One in five is lost", "The fader is right again with its next message. A lost release is a light that stays."),
         "late": ("Up to 120 ms late, and out of order", "The fader steps back. What came last is not what was said last."),
         "again": ("One in five is lost, and all is said twice a second", "What was lost stands wrong until it is said again, and no longer.")}
ROUND = 5.5, 6


def trial(tick: Readable[int], ears: Ears, wire: Wire, name: str, held: Readable[dict]) -> tuple[Element, Readable[float]]:
    """One pad and one fader on a wire of their own: what the hand does, what the picture has, and what the light in the pad has."""
    now, away = use_time(), signal(0.0)
    pad, slid = level(ears, placed(f"/{name}/pad", 1)), level(ears, placed(f"/{name}/fader", 1))
    rows = deque(maxlen=60 * ROUND[1])

    @use_frame
    def follow(frame: Frame):
        wire.hold(pad.by(), "lamp", pad(), lambda: osc_packet(f"/{name}/lamp", pad()), again=0.5 if name == "again" else 1e9)
        device = held().get(name)
        if device and slid.by() and ROUND[0] <= frame.time % LOOP < sum(ROUND):
            rows.append((frame.time % LOOP - ROUND[0], device["fader"], slid(), device["down"], pad(), device["lamp"]))
            away.set(sum(row[3] != row[5] for row in rows) / 60)

    def draw(pen: Graphics):
        tick()
        now.peek()
        came, left = np.array(rows or [(0,) * 6], dtype=float), 74
        came = came[np.argsort(came[:, 0])]
        across = left + (pen.width - left) * came[:, 0] / ROUND[1]
        wide = (pen.width - left) / (60 * ROUND[1]) + 0.4
        pen.no_stroke()
        pen.text_style(kit.SANS, 11)
        for second in range(ROUND[1] + 1):
            pen.fill(HAIR)
            pen.rect(min(pen.width - 1, left + (pen.width - left) * second / ROUND[1]), 0, 1, 118)
        for column, color in ((1, GREY), (2, INK)):
            pen.no_fill()
            pen.stroke(color)
            pen.stroke_width(1.25 if column == 1 else 1.75)
            pen.polygon(np.stack([across, 6 + 48 * (1 - came[:, column])], 1), closed=False)
        pen.no_stroke()
        pen.fill(kit.PALETTE.foreground)
        for place, name in ((26, "fader"), (71, "finger"), (85, "picture"), (99, "light")):
            pen.text(name, 0, place)
        for column, y in ((3, 63), (4, 77), (5, 91)):
            pen.fill(INK)
            for x in across[came[:, column] > 0]:
                pen.rect(x, y, wide, 9)
        pen.fill(RED)
        pen.text("out of step", 0, 115)
        for x in across[came[:, 3] != came[:, 5]]:
            pen.rect(x, 107, wide, 9)

    label, caption = FAILS[name]
    return kit.figure(canvas(draw, height=120), label=label, caption=caption), away


# The devices, and what they hold.

def stand_ins(wires: dict[str, Wire]) -> Callable[[float], dict]:
    """Starts the program that plays the devices, and answers what tells it the time, waits for what it sent, and is told what each holds."""
    if not STAND_INS:
        return lambda time: {}
    given = [f"--{name}={wire.port.url}" for name, wire in wires.items() if name in STAND_INS]
    lamps = [f"--lamps={LAMPS}"] if LAMPS and "lighting" in STAND_INS else []
    devices = Popen([sys.executable, Path(__file__).with_suffix("") / "devices.py", "--told", *given, *lamps],
                    stdin=PIPE, stdout=PIPE, text=True, bufsize=1, encoding="utf-8")
    on_cleanup(devices.communicate)

    def tell(time: float) -> dict:
        devices.stdin.write(f"{time}\n")
        said = json.loads(devices.stdout.readline())
        for wire in wires.values():
            wire.port.wait(said["sent"].get(wire.port.url, 0))
        return said["holds"]

    return tell


def tagged(stage: Element, tags: list[tuple[tuple, str, Readable[str]]]) -> list[Element]:
    """A name over what stands at a place of the scene, with a word that is live."""
    made = [box(text(name, classes="named"), text(said, classes="said"), classes="over") for _, name, said in tags]

    @on_mount
    def put():
        for (place, *_), tag in zip(tags, made):
            tag.left, tag.top, _ = stage.project(place)
    return made


class Trip:
    """How long the last word of a ride takes until the motor stands: through the wire, the wait for a frame, the easing and the answer."""

    def __init__(self, show: Show, ears: Ears, held: Readable[dict]):
        self.show, self.held, self.time = show, held, use_time()
        self.legs, self.going, self.heard, self.place = signal({}), None, 0.0, None
        ears.listen("/1/fader1", self.hear)
        use_frame(self.follow)

    def hear(self, said: Said):
        self.heard, self.going = self.time(), {"from": self.show.wind(), "to": said.arguments[0], "heard": self.time()}

    def follow(self, frame: Frame):
        device, going = self.held().get("desk"), self.going
        if not device or going is None:
            return
        value, near = self.show.wind(), 0.1 * abs(going["to"] - going["from"])
        if "near" not in going and abs(value - going["to"]) <= near:
            going["near"] = frame.time
        if "rest" not in going and value == going["to"]:
            going["rest"] = frame.time
        if device["finger"] is None and "rest" in going and abs(device["places"][0] - value) < 6e-4:
            self.legs.set({name: going[name] - self.heard for name in ("near", "rest")} | {"motor": frame.time - self.heard})
            self.going = None


@sketch(size=(1440, 5030), capture_at=11.8667, pixel_ratio=2)
def control_surfaces():
    now, held, tick = use_time(), signal({}), signal(0)
    desk, pads, lighting, trials = Wire(DESK, osc), Wire(PADS, midi), Wire(LIGHTS, artnet), Wire("udp://127.0.0.1:0", osc)
    ears = Ears(desk.feed, pads.feed, lighting.feed, trials.feed)
    merged(ears, 0)
    use_frame(time_step=1 / DRAWN)(lambda frame: tick.set(tick() + 1))

    show = steered(ears)
    stage = moving(show)
    values = {page: [show.named(name) for name in names] for page, names in PAGES.items()}

    # Who is there, and what of theirs is not to be moved: what a finger is on.
    pages, touched, controllers = {}, set(), {}

    def turned_to(page: int, said: Said):
        pages[said.by] = page
        desk.forget(said.by)

    def fingered(place: int, said: Said):
        (touched.add if said.arguments[0] else touched.discard)((said.by, place))
        desk.told.pop((said.by, f"/1/fader{place}"), None)

    for page in PAGES:
        ears.listen(f"/{page}", partial(turned_to, page))
        for place in range(1, 9):
            ears.listen(f"/{page}/fader{place}/z", partial(fingered, place))

    @use_frame
    def motors(frame: Frame):
        for who, page in pages.items():
            for place, value in enumerate(values[page], 1):
                name, stands = PAGES[page][place - 1], round(value(), 3)
                label, fader = f"/{page}/label{place}", f"/{page}/fader{place}"
                desk.hold(who, label, name, lambda: osc_packet(label, name))
                if (who, place) not in touched:
                    desk.hold(who, fader, stands, lambda: osc_packet(fader, stands))

    ears.listen("*", lambda said: controllers.setdefault(said.by) if said.address.startswith(("/note", "/control")) else None)
    ears.listen("/exclusive", lambda said: pads.forget(said.by))

    @use_frame
    def lights(frame: Frame):
        told = {pad: (tint if foot() >= LIT_AT else DARK, STEADY)
                for pad, tint, foot in zip(NOTES, cycle(TINTS), show.feet)}
        told[SPOT] = (WHITE, PULSING) if show.followed() else (DARK, STEADY)
        rings = {place: round(127 * value()) for place, value in enumerate(values[1], 48)}
        for who in controllers:
            for pad, color in told.items():
                pads.hold(who, pad, color, lambda: light_packet(pad, *color))
            for ring, share in rings.items():
                pads.hold(who, f"ring {ring}", share, lambda: control_packet(ring, share))

    def levels() -> list[int]:
        """Three lamps, each with what a third of the stage gives: the wash of its head, and the footlights under it."""
        wash = [part() * stage.open() for part in show.wash]
        feet = [[foot() * part ** 2.2 for part in rgba(rig.GEL[place % 3])[:3]] for place, foot in enumerate(show.feet)]
        thirds = (feet[:3], feet[3:5], feet[5:])
        return [round(255 * min(1, show.master() * (share * wash[part] + 0.6 * sum(foot[part] for foot in under))))
                for share, under in zip((1, 0.8, 1), thirds) for part in range(3)]

    sequence = cycle(range(1, 256))

    @use_frame(time_step=1 / MOST)
    def lamps(frame: Frame):
        to, told = LAMPS or held().get("lamps", {}).get("at"), levels()
        packet = partial(artnet_packet, 1, next(sequence), told)
        lighting.hold(to, 1, told, packet, again=TOLD_AGAIN)

    for wire, starts in ((desk, ("/1", "/2", "/gust", "/palette")), (pads, ("/note", "/control", "/exclusive")),
                         (lighting, ("/universe", "/artnet"))):
        ears.listen("*", lambda said, wire=wire, starts=starts: wire.remember(said) if said.address.startswith(starts) else None)
    consoles = defaultdict(lambda: deque(maxlen=1500))
    ears.listen("/artnet/0", lambda said: consoles[said.by].append((now(), said.arguments)))

    trip = Trip(show, ears, held)
    failing = {name: trial(tick, ears, trials, name, held) for name in FAILS}
    tell = stand_ins({"desk": desk, "pads": pads, "lighting": lighting, "trials": trials})

    @use_frame
    def play(frame: Frame):
        held.set(tell(frame.time))

    def of(name: str) -> Readable[dict]:
        return computed(lambda: held().get(name, {}))

    def told(function: Callable[[], object]) -> Readable:
        """What is worked out as often as the lanes are drawn."""
        def ask():
            tick()
            return untrack(function)
        return computed(ask)

    def who(by: str) -> str:
        """What the page calls whoever sends from an address."""
        return next((name for name, device in held().items() if device.get("at") == by), by or "nobody yet")

    def since(made: Wire, to: str) -> Callable[[], list[float]]:
        return lambda: [at for at, whom in made.answers if whom == held().get(to, {}).get("at")]

    def heard_on(made: Wire, address: str, place: int = 0, share: Callable[[float], float] | None = None) -> Callable:
        return lambda: [(at, share(number) if share else number) for at, number in made.lanes[address, place]]

    def of_console(name: str, channel: int) -> Callable:
        return lambda: [(at, said[channel]) for at, said in consoles[held().get(name, {}).get("at")]]

    def moved_by(value: Value) -> Readable[str]:
        return told(lambda: who(value.by()))

    shutter = deque(maxlen=SPAN * 70)
    use_frame(lambda frame: shutter.append((frame.time, float(stage.open() and show.strobe() > 0 or not show.strobe()))))

    hero = rig.studio(
        *rig.box_of(stage), *rig.tubes(computed(lambda: of("lamps")().get("levels", [0] * 9))),
        group(*rig.motor_desk(of("desk")), position=(-1.75, 0, 1.18), rotation=(0, 0.06, 0)),
        group(*rig.pad_controller(of("pads"), now), position=(0.12, 0, 1.18)),
        group(*rig.lighting_desk(of("console 2")), position=(1.85, 0, 1.18), rotation=(0, -0.06, 0)),
        camera(rig.EYE, (0, 1.06, 0), fov="29.5deg"), position="absolute", inset=0)

    def percent(value: Callable[[], float]) -> str:
        return f"{100 * value():.0f}"

    over = tagged(hero, [
        ((-2.1, 1.02, -1.2), "wind", computed(lambda: signed(100 * stage.wind()))),
        ((-1.35, 1.02, -1.2), "wash", computed(lambda: " ".join(percent(part) for part in show.wash))),
        ((0.2, 1.02, -1.2), "follow", computed(lambda: f"{100 * show.follow():.2f}")),
        ((0.95, 1.02, -1.2), "strobe", computed(lambda: f"{remap(show.strobe(), 0, 1, *FLASHES):.1f} a second" if show.strobe() else "open")),
        ((1.75, 1.02, -1.2), "footlights", computed(
            lambda: " ".join(str(place) for place, foot in enumerate(show.feet, 1) if foot() > LIT_AT) or "none")),
        ((-3.8, 2.12, -0.1), "answered", computed(lambda: " ".join(map(str, of("lamps")().get("levels", [])[:3])))),
        ((3.0, 2.12, -0.1), "answered", computed(lambda: " ".join(map(str, of("lamps")().get("levels", [])[6:])))),
    ])

    def bar(value: Callable[[], float]) -> Element:
        return kit.meter(told(lambda: clamp(value())), bar=INK, width=150, padding_top=5)

    def row_of(name: str, word: str, value: Value, place: int | None = None, reading: Callable[[], str] | None = None) -> tuple:
        wired = WIRED[word] if place is None else WIRED[word][place]
        heard = " ".join(address for source in ((wired,) if isinstance(wired, Source) else wired) for address in source.addresses)
        return name, text(heard, classes="code"), bar(value), told(reading or (lambda: percent(value))), moved_by(value)

    values_now = kit.table([
        row_of("wind", "wind", show.wind, reading=lambda: signed(100 * stage.wind())), row_of("gust", "gust", show.gust),
        *(row_of(f"wash, {name}", "wash", part, place) for place, (name, part) in enumerate(zip(("red", "green", "blue"), show.wash))),
        row_of("strobe", "strobe", show.strobe),
        row_of("footlight 3", "feet", show.feet[2], 2), row_of("footlight 7", "feet", show.feet[6], 6),
        row_of("follow", "follow", show.follow, reading=lambda: f"{100 * show.follow():.2f}"), row_of("master", "master", show.master),
    ], heads=("", "hears", "", "now", "moved last by"), left=(1, 2, 4), grid_template_columns="96px minmax(0px, 1fr) auto 60px 100px")

    def leg(name: str) -> Callable[[], float]:
        return lambda: trip.legs().get(name, 0)

    longest = 0.8
    journey = kit.timeline([
        (0, "hand"), (1 / FRAMES / longest, ""), (computed(lambda: leg("near")() / longest), "nine tenths there"),
        (computed(lambda: leg("rest")() / longest), "at rest"), (1, f"{1000 * longest:.0f} ms"),
    ], at=computed(lambda: leg("motor")() / longest))

    wind = WIRED["wind"][0]
    ways = [
        Way("A state", lambda: state(ears, wind, 0.5, ease=0.3), wind, (0, 3.6),
            "It holds until another is said. On the way it keeps the speed it has, so that a message does not start it anew."),
        Way("An event", lambda: event(ears, GUST, rise=0.15, fall=1.2), GUST, (2.8, 5.2),
            "One message. It rises and dies by itself, and nothing has to come for it to end."),
        Way("A gate", lambda: gate(ears, note(40), rise=0.05, fall=0.35), note(40), (3.8, 5.0),
            "Up while it is held. This pad was let go 8 ms after it was struck, both in one frame, and it rises all the same."),
        Way("A level", lambda: level(ears, dimmer(5)), dimmer(5), (10.2, 11.6),
            "Taken as it comes. A rate that is eased, in grey, goes through every rate between.",
            ghost=lambda: state(ears, dimmer(5), 0, ease=0.3), between=(0, 0.5)),
        Way("Latched", lambda: latched(ears, note(SPOT)), note(SPOT), (6.6, 8.6),
            "On at one strike, off at the next. The finger, in grey, has long gone.",
            ghost=lambda: gate(ears, note(SPOT), rise=0.01, fall=0.01)),
        Way("Turned", lambda: state(ears, turned(23), 0.8, ease=0.1), turned(23), (0.8, 2.8),
            "It says steps and no place. Turned past the end it stays there, and the first step back is seen.", between=(0.5, 1.02)),
        Way("In two parts", lambda: state(ears, paired(1), 0.22, ease=0.04), paired(1), (8.88, 9.6),
            "Two messages are one number, so that a spot does not climb stairs. In grey the first alone, in red what stands between the two.",
            ghost=lambda: state(ears, control(1), 0.22, ease=0.001), between=(0.375, 0.425), torn=True),
        Way("One of several", lambda: level(ears, PAGE), PAGE, (5.6, 11.4),
            "Page 1 is out as page 2 comes on, and comes back as that goes."),
    ]

    def close(*bodies, fov: str = "32deg", height: int = 330) -> Element:
        return rig.studio(*bodies, camera((0, 2.55, 1.18 + 1.5), (0, 0.06, 1.2), fov=fov), height=height)

    def signs(step: float) -> float:
        return 1 if step < 64 else 0.45

    def aside(name: str) -> Callable[[float], str]:
        return lambda number: name

    lane_sets = {
        "desk": lanes(tick, now, [
            Lane("/1/fader1", heard_on(desk, "/1/fader1"), "wind", said="{:.3f}".format),
            Lane("/1/fader1/z", heard_on(desk, "/1/fader1/z"), "touch"),
            Lane("/gust", heard_on(desk, "/gust"), "gust", said="{:.2f}".format, ticks=True),
            Lane("/1", heard_on(desk, "/1"), "page", said=aside("")), Lane("/2", heard_on(desk, "/2"), "page", said=aside("")),
            Lane("/palette 3", heard_on(desk, "/palette", 2), said="{:.2f}".format),
        ], {"the desk": since(desk, "desk"), "the tablet": since(desk, "tablet")}, lane=30),
        "pads": lanes(tick, now, [
            *(Lane(f"/note/{number}", heard_on(pads, f"/note/{number}"), f"foot {place + 1}", high=127) for place, number in enumerate(NOTES)),
            Lane(f"/note/{SPOT}", heard_on(pads, f"/note/{SPOT}"), "spot", high=127),
            Lane("/control/16", heard_on(pads, "/control/16", share=signs), "wind", said=aside("steps")),
            Lane("/control/23", heard_on(pads, "/control/23", share=signs), "master", said=aside("steps")),
            Lane("/control/1", heard_on(pads, "/control/1"), "follow", high=127),
            Lane("/control/33", heard_on(pads, "/control/33"), "follow", high=127),
            Lane("/exclusive", heard_on(pads, "/exclusive"), "back", said=aside("")),
        ], {"answered": since(pads, "pads")}, lane=20),
        "lighting": lanes(tick, now, [
            *(Lane(f"/universe/0 {channel}", heard_on(lighting, "/universe/0", channel - 1), moves, high=255, ticks=False,
                   under=((of_console("console 1", channel), "#c9c4b8"), (of_console("console 2", channel), "rgb(143 137 123 / 0.75)")))
              for channel, moves in enumerate(("red", "green", "blue", "", "strobe", "", "", ""), 1)),
            Lane("the shutter", lambda: shutter, "strobe", ticks=False, said=lambda is_open: "open" if is_open else "shut"),
        ], {"the lamps": since(lighting, "lamps")}, lane=28),
    }

    def door(index: int, heading: str, note: str, made: Wire, opened: Callable, name: str, answer: Callable, seen: Element, caption: str,
             said: dict[str, Readable], beside: Element | None = None) -> Element:
        """A wire: how it was opened and what it says of itself, all that came on it, and what goes back."""
        feed = made.feed
        return kit.section(heading, kit.columns(
            box(
                kit.listing(kit.source(opened), font_size=11, line_height=1.4),
                kit.output({
                    "listens at": made.port.url, "came": told(feed.received), "could not be read": told(feed.undecodable),
                    "let go of unheard": told(feed.dropped), **said,
                }),
                when(feed.error, lambda: text(feed.error, classes="caption", color=RED)),
                box(text("the last that came", classes="caption"), text(told(lambda: made.raw[:44].hex(" ")), classes="code"), gap=3),
                beside, gap=14,
            ),
            box(lane_sets[name], kit.listing(kit.source(answer), font_size=10.5, line_height=1.4, marked=("hold",)), gap=16),
            box(
                kit.figure(seen, caption=caption),
                box(text(told(lambda: f"{made.count} went back, the last to {who(made.last[1])}"), classes="caption"),
                    text(told(lambda: made.last[0][:44].hex(" ")), classes="code"), gap=3), gap=14,
            ),
            spans=(3, 5, 4),
        ), index=index, note=note)

    def off_by() -> str:
        return f"{100 * abs((of('desk')().get('places') or [0])[0] - show.wind()):.1f}" if of("desk")().get("page") == 1 else "on page 2"

    example = bytes((0x90, 36, 104, 0xF8, 38, 120, 36, 0))
    def both(told_to: list[int]) -> str:
        """Three levels as they are sent, and the numbers a screen has for as much light."""
        shown = rgba(rig.light(*(each / 255 for each in told_to)))[:3]
        return "   ".join(" ".join(f"{number:3.0f}" for number in row) for row in (told_to, [255 * part for part in shown]))

    numbers = text(computed(lambda: "\n".join(both(of("lamps")().get("levels", [0] * 9)[place:place + 3]) for place in (0, 3, 6))),
                   classes="code", white_space="pre")

    others = [
        ("The wind by a console", lambda ears: steered(ears, wind=dimmer(4))),
        ("The wash by the desk", lambda ears: steered(ears, wash=PALETTE)),
        ("The wash by three pads", lambda ears: steered(ears, wash=[note(42), note(38), note(39)])),
        ("The footlights by a chase", lambda ears: steered(ears, feet=CHASE)),
    ]

    def changed(label: str, call: Callable) -> Element:
        other = moving(call(ears))
        seen = rig.studio(*rig.box_of(other), camera((0, 2.5, 7.4), (0, 1.38, 0), fov="23deg"), height=196)
        return kit.figure(seen, label=label, code=kit.source(call), caption=told(lambda: (
            f"The first silk leans {abs(rig.lean(other)):.0f}\N{DEGREE SIGN} to the {'right' if rig.lean(other) > 0 else 'left'}.")))

    controls = "a fader", "an encoder", "a pad", "a dimmer"
    calls = {"fader(1)": fader(1), "turned(23, steps=40)": turned(23, steps=40), "note(41)": note(41), "dimmer(4)": dimmer(4)}
    asked = [
        ("wind", "a state", lambda source: {"wind": source}, lambda other: other.wind, "wind={}"),
        ("gust", "an event", lambda source: {"gust": source}, lambda other: other.gust, "gust={}"),
        ("wash", "a state, quicker", lambda source: {"wash": [source] * 3}, lambda other: other.wash[0], "wash=[{}] * 3"),
        ("strobe", "a level", lambda source: {"strobe": source}, lambda other: other.strobe, "strobe={}"),
        ("footlights", "a gate", lambda source: {"feet": [source] * 8}, lambda other: other.feet[0], "feet=[{}] * 8"),
        ("follow, lit", "latched", lambda source: {"followed": source}, lambda other: other.followed, "followed={}"),
    ]
    crossing = box(
        text(""), *(text(name, classes="label") for name in controls),
        *(part for name, how, words, picked, call in asked for part in (
            box(text(name, classes="label"), text(how, classes="caption"), gap=2),
            *(box(trace(tick, now, picked(steered(ears, **words(source))), 44), text(call.format(spelled), classes="code"), gap=3)
              for spelled, source in calls.items()))),
        classes="crossing", grid_template_columns="110px repeat(4, minmax(0px, 1fr))")

    taking = box(
        text(""), *(box(text(kind, classes="label"), text(said, classes="caption"), gap=2) for kind, said in KINDS.items()),
        *(part for rule_of, said in RULES.items() for part in (
            box(text(f'taken="{rule_of}"', classes="code", color=kit.PALETTE.foreground), text(said, classes="caption"), gap=4),
            *(hands(rule_of, kind) for kind in KINDS))),
        classes="crossing", grid_template_columns="190px repeat(3, minmax(0px, 1fr))")

    figures, away = {name: made[0] for name, made in failing.items()}, {name: made[1] for name, made in failing.items()}

    return kit.stage(
        box(hero, *over, classes="room", height=700),
        kit.columns(
            kit.listing(kit.source(steered), font_size=11, line_height=1.42, marked=("state", "event", "gate", "level", "latched")),
            box(values_now, box(
                text("From the hand to the motor", classes="label"), journey,
                text(told(lambda: f"The last word of a ride on the wind's fader. It is heard in the next frame, {1000 / FRAMES:.0f} ms after. "
                                  f"The motor, in red, stands at {1000 * leg('motor')():.0f} ms: it was let go of on the way, and is told "
                                  "of every step until the value is at rest."),
                     classes="caption"), gap=8), gap=22),
            spans=(6, 6)),
        kit.section("Eight ways to take a message", kit.comparison(*(way(tick, ears, each) for each in ways), columns=4, row_gap=24),
                    index=1, note="A dot for each message, and the line that the value made of them. Each is a piece of what the devices play."),
        kit.section("Two hands on one value", taking, index=2,
                    note="In black the value, dashed the second hand's control. One hand brings the value up. Then another takes "
                         "a control, goes up, and comes down."),
        door(3, "Answered to everybody but the hand",
             "Open Sound Control. Each desk is told where every value of its page stands until that rests, but not the fader a finger is on.",
             desk, lambda: Wire(DESK, osc), "desk", motors, close(group(*rig.motor_desk(of("desk")), position=(0, 0, 1.18))),
             "A cap stands where its motor says it stands. Framed in red, the one that a finger is on.",
             {"the desk's page": told(lambda: of("desk")().get("page", 1)), "its first fader is off by": told(off_by)}),
        door(4, "Answered to the device",
             "MIDI. A pad is told its colour by the force of a note and by its channel whether it pulses. What was unplugged is told all of it again.",
             pads, lambda: Wire(PADS, midi), "pads", lights, close(group(*rig.pad_controller(of("pads"), now), position=(0, 0, 1.18))),
             "The lights the pads say they have. A finger is on those that are pressed in.",
             {"told anew, at a cable's pace": f"{(len(NOTES) + 1 + 8) * 30000 / BAUD:.0f} ms"},
             box(text("a status is said once, a clock stands anywhere", classes="caption"), text(example.hex(" "), classes="code"),
                 text("\n".join(f"{each.address} {each.arguments[0] if each.arguments else ''}" for each in midi(example)), classes="code"), gap=3)),
        door(5, "Answered to an address",
             "Art-Net. Two consoles say one universe, and each dimmer is as high as the higher has it. The lamps are told what the stage gives, as light.",
             lighting, lambda: Wire(LIGHTS, artnet), "lighting", lamps,
             close(group(*rig.lighting_desk(of("console 1")), position=(-0.89, 0, 1.18)),
                   group(*rig.lighting_desk(of("console 2")), position=(0.89, 0, 1.18)), fov="42deg", height=250),
             "Console 1 has fallen silent. What it said last is counted for ten seconds more.",
             {"console 1": told(lambda: "says its levels" if of("console 1")().get("on") else "silent"),
              "console 2": told(lambda: "says its levels" if of("console 2")().get("on") else "silent")},
             box(text("each lamp, as light and as a screen has it", classes="caption"), numbers, gap=3)),
        kit.section("When the wire fails", kit.columns(
            box(kit.numeral(told(lambda: f"{away['lost']():.1f}"), "s", caption="of six in which the light in the pad was not what the finger did, on a wire "
                            "that loses one message in five and one answer in five."),
                kit.output({FAILS[name][0].split(",")[0]: told(lambda name=name: f"{away[name]():.2f} s") for name in ("sent", "late")}
                           | {"lost, and said again": told(lambda: f"{away['again']():.2f} s")}), gap=16),
            kit.comparison(*(figures[name] for name in FAILS), columns=2, row_gap=20), spans=(3, 9)),
            index=6, note="The same six seconds four times, over four wires of this machine. What is lost is drawn from a seed."),
        kit.section("Any value by any control", crossing, index=7,
                    note="Each control is read for each value, from the same twelve seconds. What is latched takes every message for a strike, "
                         "so a fader makes it flicker. A step of an encoder is no blow, and strikes nothing."),
        kit.section("One word changed", kit.comparison(*(changed(*each) for each in others)), index=8,
                    note="The same messages at the same time. The box is not told."),
        title="Three doors that answer back",
        subtitle="An OSC desk, a pad controller and lighting consoles steer one stage, and each of them hears what became of it.",
        footer="A program that the sketch starts plays the devices, and what is drawn of each is what it says it holds. Its pads send their MIDI "
               "over UDP. PADS = \"midi:Launchpad\" opens a controller.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".room", position="relative", flex_shrink=0, overflow="hidden"),
            rule(".crossing", display="grid", gap=(14, 20)),
            rule(".code", font_size=10),
            rule(".over", position="absolute", gap=1),
            rule(".named", font_size=11, font_weight=700, color="#f4f2ed"),
            rule(".said", font_size=11, color="#a19d92", font_variant_numeric="tabular-nums"),
        ],
    )


def signed(number: float) -> str:
    return f"{number:+.0f}".replace("-", "\N{MINUS SIGN}")
