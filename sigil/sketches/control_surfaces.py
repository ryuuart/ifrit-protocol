"""An OSC desk, a MIDI pad controller and a lighting desk steer one picture, and each is answered as its kind expects.

A wind carries six bands and a gust pushes them, eight pads light eight
cells, and a wash with a strobe is the light it is all seen in. What each of
these is moved by is one word of `steered`: the picture is given values, and
never knows by which wire they came. Below it are the four ways a message is
taken, each wire with all that came on it and what goes back, and the same
picture with one word of `steered` changed.

An answer is sent when it is another than the last, since a motor, a light and
a lamp all hold what they were told. The desk is answered as the sender of the
message, the pads as the device that struck, and the lamps at an address of
their own. What they are drawn as is what the devices say they hold.

The devices are another program, `control_surfaces/devices.py`, which the
sketch starts. It has no clock of its own: every frame tells it the time and
waits until it has sent what is due, and the next frame hears it.

EDIT THESE FIRST
  steered: what moves each value, `wind=control(74)`, and how: state, event, gate or level, and how fast.
  DESK, PADS, LIGHTS, LAMPS, STAND_INS: for a device of your own, take its name out of STAND_INS and say where it is:
    "udp://:27070" for a desk, "midi:Launchpad" for a controller, "udp://:6454" and LAMPS for lights.
  NOTES, PATCH: the notes of the pads, and the first dimmer of the wash. The strobe is the fifth from there.
  GUST_PUSH, SPACING, BANDS, TINTS, LIT_AT: the picture, and how bright a cell is whose pad is lit.
"""

import json
import sys
from collections import defaultdict, deque
from collections.abc import Callable
from functools import partial
from inspect import signature
from itertools import cycle
from math import sin
from pathlib import Path
from subprocess import PIPE, Popen
from typing import NamedTuple

from sigil import Frame, Gradient, Graphics, effect, kit, on_cleanup, sketch, use_frame, use_time
from sigil.color import with_alpha
from sigil.elements import Element, box, canvas, linear_gradient, text
from sigil.feed import Feed, Message, OscMessage, osc
from sigil.motion import clamp, remap, tween
from sigil.signals import Readable, computed, signal, when
from control_surfaces.wires import FULL, artnet, artnet_packet, midi, note_packet, osc_packet, port, send

DESK = PADS = LIGHTS = "udp://127.0.0.1:0"      # port 0 is one that the system picks, and the stand-ins are told which
LAMPS = ""                                      # where the lights listen; the stand-in's say so themselves
STAND_INS = ["desk", "pads", "lighting"]

NOTES = range(36, 44)
PATCH = 1
WASH, STROBE = range(PATCH, PATCH + 3), PATCH + 4

LIT_AT = 0.35
GUST_PUSH = 240                     # units a second that a full gust adds
SPAN = 34                           # the wind of a fader pushed all the way
FLASHES = 1, 14                     # a second, at the bottom of the strobe's fader and at its top
UNLIT = 0.46, 0.64, 0.92            # the wash until a desk says one

WIDTH, HEIGHT = 1280, 720
TOP, SPACING, SEGMENT, GAP = 64, 108, 270, 66
BANDS = [(56, -18, 16, 1), (34, 24, 11, 0.62), (68, -11, 20, 0.86), (40, 19, 13, 0.48), (58, -26, 18, 0.74), (30, 13, 9, 0.36)]
TINTS = [(0.42, 0.78, 0.94), (0.96, 0.58, 0.42), (0.68, 0.52, 0.95)]
UNLIT_CELL = (0.16, 0.17, 0.25, 0.8)
NIGHT = linear_gradient("to bottom", "#05060f", "#120f24")

WINDOW = 5                          # the seconds that are kept of what came


class Heard(NamedTuple):
    """One number of the messages for an address, as a share of the way from `low` to `high`."""
    address: str
    low: float = 0
    high: float = 1
    place: int = 0
    lasting: int | None = None      # the place of the seconds it lasts, where a message says them

    def share(self, number: float) -> float:
        return clamp(remap(number, self.low, self.high, 0, 1))


fader = Heard


def control(number: int) -> Heard:
    return Heard(f"/control/{number}", high=FULL["control"])


def note(number: int) -> Heard:
    return Heard(f"/note/{number}", high=FULL["note"])


def dimmer(channel: int, universe: int = 0) -> Heard:
    return Heard(f"/universe/{universe}", high=FULL["universe"], place=channel - 1)


COLORS = [fader("/sky/palette", place=place) for place in range(3)]
CHASE = [dimmer(6), dimmer(7), dimmer(8)]


def numbers(message: Message) -> list[float]:
    """The arguments of a message, in which a word counts as 0."""
    return [each if isinstance(each, int | float) else 0 for each in message.data.arguments]


def hear(wires: list[Feed], heard: Heard, function: Callable) -> None:
    """Calls a function with the share a message says, and with the seconds it is to last."""
    def arrived(message: Message):
        address, said = message.data.address, numbers(message)
        if address == heard.address and len(said) > heard.place:
            timed = heard.lasting is not None and len(said) > heard.lasting
            function(heard.share(said[heard.place]), said[heard.lasting] if timed else None)

    for wire in wires:
        wire.listen(arrived)


def eased(wires: list[Feed], heard: Heard, start: float, way: Callable[[float], tuple[float, str]]) -> Readable[float]:
    """A value that sets out for what it is told from wherever it is."""
    time, move = use_time(), signal((start, start, 0, 0, "linear"))

    @computed
    def value() -> float:
        before, to, since, duration, easing = move()
        return tween(time(), before, to, duration, delay=since, easing=easing) if duration else to

    hear(wires, heard, lambda share, _: move.set((value(), share, time(), *way(share))))
    return value


def state(wires: list[Feed], heard: Heard, start: float, ease: float) -> Readable[float]:
    """What was said last holds until another is said, and is eased to."""
    return eased(wires, heard, start, lambda share: (ease, "quad-out"))


def gate(wires: list[Feed], heard: Heard, rise: float, fall: float) -> Readable[float]:
    """Up while it is held, as high as it was struck, and down once it is let go."""
    return eased(wires, heard, 0, lambda share: (rise, "quad-out") if share else (fall, "quad-in"))


def event(wires: list[Feed], heard: Heard, rise: float, fall: float) -> Readable[float]:
    """It rises and dies by itself, and nothing has to come for it to end."""
    time, thrown = use_time(), signal((0, 0, fall))

    def throw(share: float, seconds: float | None):
        if share:
            thrown.set((share, time(), seconds or fall))

    @computed
    def value() -> float:
        strength, since, falling = thrown()
        return strength * (tween(time(), 0, 1, rise, delay=since, easing="quad-out")
                           - tween(time(), 0, 1, falling, delay=since + rise, easing="quad-in"))

    hear(wires, heard, throw)
    return value


def level(wires: list[Feed], heard: Heard) -> Readable[float]:
    """Taken as it comes."""
    value = signal(0.0)
    hear(wires, heard, lambda share, _: value.set(share))
    return value


class Sky(NamedTuple):
    """Everything the picture is given, each a share."""
    wind: Readable[float]
    gust: Readable[float]
    cells: list[Readable[float]]
    wash: list[Readable[float]]
    strobe: Readable[float]

    def speed(self) -> float:
        return remap(self.wind(), 0, 1, -SPAN, SPAN)

    def rate(self) -> float:
        return remap(self.strobe(), 0, 1, *FLASHES) if self.strobe() else 0

    def lights(self, time: float) -> list[tuple[float, float, float]]:
        """What each band is lit in. A strobe shuts, and does not darken."""
        flash = 1 if time * self.rate() % 1 < 0.36 or not self.rate() else 0.14
        return [tuple(part() * weight * flash for part in self.wash) for *_, weight in BANDS]


def steered(
    wires,
    wind=fader("/sky/wind", -SPAN, SPAN),
    gust=fader("/sky/gust", lasting=1),
    cells=[note(number) for number in NOTES],
    wash=[dimmer(channel) for channel in WASH],
    strobe=dimmer(STROBE),
):
    return Sky(
        state(wires, wind, 0.5, ease=0.45),
        event(wires, gust, rise=0.18, fall=1),
        [gate(wires, pad, rise=0.05, fall=0.32) for pad in cells],
        [state(wires, *one, ease=0.12) for one in zip(wash, UNLIT)],
        level(wires, strobe),
    )


WIRED = {name: given.default for name, given in signature(steered).parameters.items() if name != "wires"}


def reader(address: str, place: int) -> tuple[str, Heard] | None:
    """Which value of the picture a number of a message moves, if any, and as what it is read for that."""
    for name, heard in WIRED.items():
        for each in heard if isinstance(heard, list) else [heard]:
            if (each.address, each.place) == (address, place):
                return name, each
    return None


def carried(sky: Sky) -> Readable[float]:
    """How far the bands have gone. It is added up frame by frame, so another speed leaves alone where they have been."""
    gone = signal(0.0)

    @use_frame
    def carry(frame: Frame):
        gone.set(gone() + (sky.speed() + GUST_PUSH * sky.gust()) * frame.delta)

    return gone


def picture(sky: Sky, gone: Readable[float], height: float) -> Element:
    time = use_time()

    def bands(pen: Graphics):
        for index, ((high, speed, wobble, _), light) in enumerate(zip(BANDS, sky.lights(time()))):
            y = TOP + SPACING * index + wobble * sin(0.7 * time() + index)
            pen.fill(Gradient.linear(0, y, 0, y + high, [(with_alpha(light, 0.95), 0), (with_alpha(light, 0.6), 1)]))
            x = (gone() + speed * time()) % (SEGMENT + GAP)
            for place in range(-1, WIDTH // (SEGMENT + GAP) + 1):
                pen.rect(x + place * (SEGMENT + GAP), y, SEGMENT, high, high / 2)

    def cells(pen: Graphics):
        across, wide, tall, gap, corner = 4, 112, 80, 18, 12
        rows = -(-len(sky.cells) // across)
        left = (WIDTH + gap - min(across, len(sky.cells)) * (wide + gap)) / 2
        top = (HEIGHT + gap - rows * (tall + gap)) / 2
        for index, cell in enumerate(sky.cells):
            x, y = left + index % across * (wide + gap), top + index // across * (tall + gap)
            pen.fill(UNLIT_CELL)
            pen.rect(x, y, wide, tall, corner)
            for out in range(48, 0, -8):
                pen.fill(with_alpha(TINTS[index % 3], 0.055 * cell()))
                pen.rect(x - out, y - out, wide + 2 * out, tall + 2 * out, corner + out)
            pen.fill(with_alpha(TINTS[index % 3], cell()))
            pen.rect(x, y, wide, tall, corner)

    def draw(pen: Graphics):
        pen.scale(pen.width / WIDTH)
        pen.no_stroke()
        bands(pen)
        cells(pen)

    return kit.well(draw, height=height, padding=0, background=NIGHT)


class Wire:
    """A feed with the last bytes of either way, what came on it of late and when it was answered, for the page to show."""

    def __init__(self, opened: Callable[[Callable], Feed]):
        self.time, self.raw, self.sent = use_time(), signal(b""), signal((0, "", b""))
        self.lanes, self.answers = defaultdict(lambda: deque(maxlen=200)), deque(maxlen=1000)
        self.call, self.feed = kit.source(opened), opened(self.kept)
        self.feed.listen(self.remember)

    def kept(self, decode: Callable) -> Callable:
        """Reads as `decode` does, and keeps the bytes."""
        def read(raw: bytes):
            self.raw.set(raw)
            return decode(raw)

        return read

    def remember(self, message: Message):
        address, said = message.data.address, numbers(message) or [0]
        for place in range(len(said)) if address.startswith("/universe") else [0]:
            self.lanes[address, place].append((self.time(), said))

    def answer(self, raw: bytes, to: str):
        if to:
            send(raw, to)
            self.sent.set((self.sent()[0] + 1, to, raw))
            self.answers.append(self.time())


def seconds(pen: Graphics, time: float, left: float, right: float) -> Callable[[float], float]:
    """Where each moment of the last seconds stands, with a hairline at every whole one, now at the right."""
    def across(at: float) -> float:
        return right - (right - left) * (time - at) / WINDOW

    pen.no_stroke()
    pen.text_style(kit.SANS, 10)
    for second in range(max(0, int(time - WINDOW) + 1), int(time) + 1):
        pen.fill(kit.PALETTE.rule)
        pen.rect(across(second), 0, 1, pen.height)
        if across(second) < right - 18:
            pen.fill(kit.PALETTE.ash)
            pen.text(f"{second} s", across(second) + 4, pen.height - 1)
    return across


def unread(address: str, numbers: list[float]) -> Heard:
    """What nobody reads, by the greatest number its wire carries, or by the least and the greatest that came."""
    full = FULL.get(address.split("/")[1])
    return Heard(address, high=full) if full else Heard(address, min(0, *numbers), max(1, *numbers))


def came(wire: Wire, lanes: int) -> Element:
    """A lane for every number on the wire: what it was told, for as long as that stood, and what it moves. In red, the answers."""
    left, right, foot = 98, 126, 40

    def draw(pen: Graphics):
        end, now = pen.width - right, wire.time()
        across, lane = seconds(pen, now, left, end), (pen.height - foot) / max(lanes, len(wire.lanes))
        for row, ((address, place), told) in enumerate(sorted(wire.lanes.items())):
            ground, said = lane * (row + 1) - 3, told[-1][1]
            moved, heard = reader(address, place) or (None, unread(address, [numbers[place] for _, numbers in told]))
            ink = kit.PALETTE.figure if moved else kit.PALETTE.sky
            pen.fill(kit.PALETTE.rule)
            pen.rect(0, ground + 2, pen.width, 0.5)
            until = now
            for at, numbers in reversed(told):
                high = max(1, (lane - 6) * heard.share(numbers[place]))
                start = max(left, across(at))
                pen.fill(with_alpha(ink, 0.2))
                pen.rect(start, ground - high, max(0, across(until) - start), high)
                if across(at) >= left:
                    pen.fill(ink)
                    pen.rect(across(at), ground - high, 1.5, high)
                until = at
            of_many = address.startswith("/universe")
            pen.fill(kit.PALETTE.foreground if moved else kit.PALETTE.ash)
            pen.text_style(kit.MONO, 10)
            pen.text(f"{address} {place + 1}" if of_many else address, 0, ground - 4)
            pen.text(" ".join(f"{number:.3g}" for number in (said[place:place + 1] if of_many else said[:2])), end + 10, ground - 4)
            pen.text_style(kit.SANS, 11)
            pen.text(moved or "nobody", pen.width - 38, ground - 4)
        pen.fill(kit.PALETTE.warm)
        for at in wire.answers:
            if across(at) >= left:
                pen.rect(across(at), pen.height - foot + 6, 1.5, 16)
        pen.text_style(kit.SANS, 11)
        pen.text("answered", 0, pen.height - foot + 18)
        pen.text(f"{wire.sent()[0]}", end + 10, pen.height - foot + 18)

    return canvas(draw, height=262)


def said(message: OscMessage) -> str:
    return " ".join([message.address, *(f"{each:.4g}" if isinstance(each, int | float) else f"{each}" for each in message.arguments)])


def small(words: Readable[str]) -> Element:
    return text(words, classes="code", font_size=10, line_height=1.4)


def desk_drawn(pen: Graphics, wire: Wire, holds: dict):
    """The fader where the hand has it, in outline, and where its motor stands."""
    left, right, y = 24, pen.width - 24, 50
    wire.raw()      # the lanes are plain data: this is what draws the hand again as it moves
    told = wire.lanes.get(("/sky/wind", 0))
    pen.no_stroke()
    pen.fill(kit.DARK.rule)
    pen.rect(left, y - 2, right - left, 4, 2)
    pen.text_style(kit.SANS, 10)
    pen.text_align("center")
    for share, name in ((0, -SPAN), (0.25, ""), (0.5, 0), (0.75, ""), (1, SPAN)):
        x = left + (right - left) * share
        pen.fill(kit.DARK.ash)
        pen.rect(x - 0.5, y + 20, 1, 5)
        pen.text(f"{name}".replace("-", "\N{MINUS SIGN}"), x, y + 38)
    if told:
        x = remap(told[-1][1][0], -SPAN, SPAN, left, right)
        pen.no_fill()
        pen.stroke(kit.DARK.ash)
        pen.rect(x - 8, y - 15, 16, 30, 3)
        pen.no_stroke()
        pen.fill(kit.DARK.ash)
        pen.text("hand", x, y - 22)
    if "/sky/state" in holds:
        x = remap(holds["/sky/state"][0], -SPAN, SPAN, left, right)
        pen.fill(kit.DARK.figure)
        pen.rect(x - 8, y - 15, 16, 30, 3)
        pen.fill(kit.DARK.warm)
        pen.rect(x - 0.75, y - 15, 1.5, 30)


def pads_drawn(pen: Graphics, wire: Wire, holds: dict):
    pen.no_stroke()
    wide, tall = (pen.width - 24 - 3 * 8) / 4, (pen.height - 24 - 8) / 2
    pen.text_style(kit.MONO, 10)
    for index, number in enumerate(NOTES):
        x, y = 12 + index % 4 * (wide + 8), 12 + index // 4 * (tall + 8)
        lit = holds.get(f"/note/{number}", [0])[0] > 0
        pen.fill(kit.DARK.figure if lit else kit.DARK.rule)
        pen.rect(x, y, wide, tall, 3)
        pen.fill(kit.DARK.background if lit else kit.DARK.ash)
        pen.text(f"{number}", x + 7, y + 15)


def lamps_drawn(pen: Graphics, wire: Wire, holds: dict):
    levels = holds.get("/universe/1", [0] * 9)
    pen.no_stroke()
    pen.text_style(kit.MONO, 10)
    pen.text_align("center")
    for lamp in range(3):
        x, y, color = pen.width * (lamp + 0.5) / 3, 44, tuple(level / 255 for level in levels[3 * lamp:3 * lamp + 3])
        pen.fill(Gradient.radial(x, y, 44, [(with_alpha(color, 0.5), 0.5), (with_alpha(color, 0), 1)]))
        pen.circle(x, y, 44)
        pen.fill(color)
        pen.circle(x, y, 24)
        pen.fill(kit.DARK.ash)
        pen.text(" ".join(map(str, levels[3 * lamp:3 * lamp + 3])), x, pen.height - 10)


def door(index: int, heading: str, note: str, wire: Wire, lanes: int, answer: Callable, drawn: Callable, caption: str,
         holds: Readable[dict]) -> Element:
    """A wire: how it was opened and what it says of itself, all that came on it, and what goes back."""
    feed = wire.feed
    return kit.section(heading, kit.columns(
        box(
            kit.listing(wire.call, font_size=11, line_height=1.4),
            kit.output({
                "listens at": feed.url,
                "came": feed.received,
                "could not be read": feed.undecodable,
                "let go of unheard": feed.dropped,
                "came last from": computed(lambda: feed.latest().origin if feed.latest() else "nobody yet"),
            }),
            when(feed.error, lambda: text(feed.error, classes="caption", color=kit.PALETTE.warm)),
            small(computed(lambda: wire.raw().hex(" "))),
            small(computed(lambda: said(feed.latest().data) if feed.latest() else "")),
            gap=12,
        ),
        came(wire, lanes),
        box(
            kit.listing(kit.source(answer), font_size=11, line_height=1.4, marked="to"),
            kit.output({
                "went back": computed(lambda: wire.sent()[0]),
                "to": computed(lambda: wire.sent()[1] or "nobody yet"),
                "the device says it had": computed(lambda: holds().get("heard", "nothing")),
            }),
            small(computed(lambda: wire.sent()[2].hex(" "))),
            kit.figure(kit.well(lambda pen: drawn(pen, wire, holds().get("holds", {})), dark=True, height=104, padding=0), caption=caption),
            gap=12,
        ),
        spans=(3, 5, 4),
    ), index=index, note=note)


def way(name: str, taken: Callable[[], Readable[float]], wires: list[Feed], heard: Heard, caption: str) -> Element:
    """What was said, a dot for each message, and what the value made of it."""
    value, time, said, shown = taken(), use_time(), deque(maxlen=200), deque(maxlen=1000)
    hear(wires, heard, lambda share, _: said.append((time(), share)))

    @use_frame
    def follow(frame: Frame):
        shown.append((frame.time, value()))

    def draw(pen: Graphics):
        across = seconds(pen, time(), 0, pen.width - 4)

        def up(share: float) -> float:
            return remap(share, 0, 1, pen.height - 18, 6)

        pen.fill(kit.PALETTE.rule)
        pen.rect(0, up(0), pen.width, 1)
        pen.no_fill()
        pen.stroke(kit.PALETTE.figure)
        pen.stroke_width(2)
        pen.polygon([(across(at), up(share)) for at, share in shown if across(at) >= 0], closed=False)
        pen.no_stroke()
        pen.fill(kit.PALETTE.sky)
        for at, share in said:
            if across(at) >= 0:
                pen.circle(across(at), up(share), 2.5)

    return kit.figure(canvas(draw, height=120), label=name, code=kit.source(taken), caption=caption)


def signed(number: float) -> str:
    return f"{number:+.0f}".replace("-", "\N{MINUS SIGN}")


def changed(wires: list[Feed], label: str, call: Callable[[list[Feed]], Sky]) -> Element:
    """The picture with one word of `steered` another."""
    sky = call(wires)
    gone = carried(sky)
    return kit.figure(picture(sky, gone, 149), label=label, code=kit.source(call),
                      caption=computed(lambda: f"The bands have gone {signed(gone())}."))


def stand_ins(**addresses: str) -> Callable[[float], dict]:
    """Starts the program that plays the devices, and answers what tells it the time and is told what each of them holds."""
    if not STAND_INS:
        return lambda time: {}
    given = [f"--{name}={address}" for name, address in addresses.items() if name in STAND_INS]
    lamps = [f"--lamps={LAMPS}"] if LAMPS and "lighting" in STAND_INS else []
    devices = Popen([sys.executable, Path(__file__).with_suffix("") / "devices.py", "--told", *given, *lamps],
                    stdin=PIPE, stdout=PIPE, text=True, encoding="utf-8", bufsize=1)
    on_cleanup(devices.communicate)

    def tell(time: float) -> dict:
        devices.stdin.write(f"{time}\n")
        return json.loads(devices.stdout.readline())

    return tell


@sketch(size=(1200, 2150), capture_at=4.75)
def control_surfaces():
    time, held = use_time(), signal({})
    desk = Wire(lambda kept: Feed(port(DESK), decode=kept(osc)))
    pads = Wire(lambda kept: Feed(port(PADS), decode=kept(midi)))
    lighting = Wire(lambda kept: Feed(port(LIGHTS), decode=kept(artnet)))
    wires = [desk.feed, pads.feed, lighting.feed]

    sky = steered(wires)
    gone = carried(sky)

    def reply(message: Message):
        if message.data.address == WIRED["wind"].address:
            wind = osc_packet("/sky/state", sky.speed())
            desk.answer(wind, to=message.origin)

    desk.feed.listen(reply)

    def light(pad: int, lit: bool):
        if struck := pads.feed.latest():
            packet = note_packet(NOTES[pad], 127 * lit)
            pads.answer(packet, to=struck.origin)

    for pad, cell in enumerate(sky.cells):
        effect(computed(lambda cell=cell: cell() >= LIT_AT), partial(light, pad), defer=True)

    @computed
    def brightest() -> list[int]:
        """The three brightest bands, as the levels of three lamps."""
        lights = sorted(sky.lights(time()), key=lambda light: 0.2126 * light[0] + 0.7152 * light[1] + 0.0722 * light[2])
        return [round(255 * part) for light in lights[:-4:-1] for part in light]

    sequence = cycle(range(1, 256))
    lamps = computed(lambda: LAMPS or held().get("lighting", {}).get("at", ""))

    def universe(levels: list[int]):
        packet = artnet_packet(1, next(sequence), levels)
        lighting.answer(packet, to=lamps())

    effect(brightest, universe)

    tell = stand_ins(desk=desk.feed.url, pads=pads.feed.url, lighting=lighting.feed.url)

    @use_frame
    def play(frame: Frame):
        held.set(tell(frame.time))

    def holds(name: str) -> Readable[dict]:
        return computed(lambda: held().get(name, {}))

    wind, gust, (pad, *_), _, strobe = WIRED.values()

    return kit.stage(
        kit.columns(
            picture(sky, gone, 363),
            box(
                kit.listing(kit.source(steered), font_size=11, line_height=1.4, marked=("state", "event", "gate", "level")),
                kit.timeline([(0, f"\N{MINUS SIGN}{SPAN}"), (0.5, "wind"), (1, f"+{SPAN}")], at=sky.wind),
                kit.comparison(
                    kit.meter(sky.gust, "gust", computed(lambda: f"{sky.gust():.2f}"), bar=kit.PALETTE.figure),
                    kit.meter(sky.strobe, "strobe", computed(lambda: f"{sky.rate():.1f} a second"), bar=kit.PALETTE.figure),
                    kit.output({"the bands have gone": computed(lambda: signed(gone()))}),
                    kit.output({"cells lit": computed(lambda: " ".join(
                        str(number) for number, cell in zip(NOTES, sky.cells) if cell() >= LIT_AT) or "none")}),
                    columns=2,
                ),
                gap=12,
            ),
            spans=(7, 5),
        ),
        kit.section("Four ways to take a message", kit.comparison(
            way("A state", lambda: state(wires, wind, 0.5, ease=0.45), wires, wind,
                "It holds until another is said, and is eased to."),
            way("An event", lambda: event(wires, gust, rise=0.18, fall=1), wires, gust,
                "One message. It rises and dies by itself."),
            way("A gate", lambda: gate(wires, pad, rise=0.05, fall=0.32), wires, pad,
                "Up while the pad is held, as high as it was struck."),
            way("A level", lambda: level(wires, strobe), wires, strobe,
                "Taken as it comes. A rate is no place to ease to."),
        ), index=1, note="A dot for each message, and the line that the value made of them."),
        door(2, "Answered to the sender", "Open Sound Control. The wind goes back to whoever moved the fader, for its motor to follow.",
             desk, 3, reply, desk_drawn, "In outline where the hand has the fader, and solid where its motor stands.", holds("desk")),
        door(3, "Answered to the device",
             "MIDI. A note goes back for each cell that lights or goes dark, and the pad under the finger does so too.",
             pads, 9, light, pads_drawn, "The lights in the pads.", holds("pads")),
        door(4, "Answered to an address",
             "Art-Net. The three brightest bands go out as a universe of nine dimmers, when a level is another.",
             lighting, 8, universe, lamps_drawn, "The lamps, with their levels of red, green and blue.", holds("lighting")),
        kit.section("One word changed", kit.comparison(
            changed(wires, "The wind by a knob", lambda wires: steered(wires, wind=control(74))),
            changed(wires, "The wind by the lighting desk", lambda wires: steered(wires, wind=dimmer(4))),
            changed(wires, "The wash by the OSC desk", lambda wires: steered(wires, wash=COLORS)),
            changed(wires, "Three cells by three dimmers", lambda wires: steered(wires, cells=CHASE)),
        ), index=5, note="The same messages at the same time. The drawing is not told."),
        title="Three doors that answer back",
        subtitle="An OSC desk, a pad controller and a lighting desk steer one picture, and each hears what became of it.",
        footer="A program that the sketch starts plays the three devices, and what is drawn of each is what it says it holds. "
               "Its pads send their MIDI messages to a UDP port. PADS = \"midi:Launchpad\" opens a controller.",
        stylesheet=kit.STYLESHEET,
    )
