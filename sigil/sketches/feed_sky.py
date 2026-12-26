"""One sky by three doors, a port, a region of shared memory and a file, and a fourth door whose bytes nobody reads.

A sky is a message: how high each of its bands is, how fast it goes and how
far it bobs, the wind that carries them all, and the colours they take in
turn. What is drawn of a door is the newest message that came through it.
Beside the picture stand the call that opened the door, what the door says of
itself, and the numbers of the message, each on the line where its band hangs.

The messages are sent by another program, `feed_sky/sender.py`, which the
sketch starts. It has no clock of its own: every frame tells it the time and
waits until it has sent what is due, and the next frame hears it.

Of every twelve skies one is sent without its palette, to the port and to the
region at once. The port's is read into a type, so that message is refused and
the sky before it goes on; the region's is taken as it comes and is drawn
white until the next.

EDIT THESE FIRST
  feed_sky/sky.jsonl: the sky of the third door, which is another as soon as the file is saved.
  strict, lenient: how a message is read. What `strict` raises on is counted, and never drawn.
  SKIES, REGION, PULSES: where the other program sends to. Port 0 is one that the system picks. With ports and a name of
    your own, and without the call of start_sender and what tells it the time, run it yourself:
    python feed_sky/sender.py udp://127.0.0.1:27020 sky udp://127.0.0.1:27021
  WINDOW: how many seconds of arrivals are kept under a picture.
"""

import json
import sys
from collections import defaultdict, deque
from collections.abc import Callable
from math import ceil, sin
from os import getpid
from pathlib import Path
from struct import unpack
from subprocess import PIPE, Popen
from typing import Any, NamedTuple

from sigil import Frame, Gradient, Graphics, kit, on_cleanup, sketch, use_frame, use_time
from sigil.color import with_alpha
from sigil.elements import Element, box, canvas, linear_gradient, row, rule, text
from sigil.feed import Feed, Message
from sigil.plot import Field
from sigil.signals import Readable, computed, signal, when
from feed_sky.region import region

HERE = Path(__file__).with_suffix("")
SKIES = PULSES = "udp://127.0.0.1:0"
REGION = f"sky-{getpid()}"   # the same over a save, so that the thread that looks there goes on
FILE = f"file:{HERE / 'sky.jsonl'}"
WINDOW = 5

# In a sky's own units, which its heights and speeds are written in: how wide it is, and where its bands hang.
WIDTH, TOP, SPACING, SEGMENT, GAP = 1280, 80, 104, 260, 70
WHITE = (1, 1, 1, 0.47)     # what a band is that has no colour
NIGHT = linear_gradient("to bottom", "#05060f", "#120f24")

SHOWN, LANE = 256, 42       # how high a picture is, and what came under it
ROWS, ROW = 12, 19.5        # of the bytes

# The numbers of a band stand level with it: the table's rows are as far apart as the bands, and begin where they do.
LEVEL = [rule(".cell", padding_top=10, padding_bottom=10), rule(".cell.heads", padding_top=0, padding_bottom=12)]


class Band(NamedTuple):
    height: float
    speed: float
    wobble: float


class Color(NamedTuple):
    r: float
    g: float
    b: float
    a: float


class Sky(NamedTuple):
    bands: list[Band]
    wind: float
    palette: list[Color]

    def color(self, index: int) -> tuple:
        return self.palette[index % len(self.palette)] if self.palette else WHITE


def fit(kind: type, said: dict) -> Any:
    """What a message says, as a type whose every field is a number: one too many, one too few and a word are refused."""
    return kind(**{name: float(value) for name, value in said.items()})


def sky_of(said: dict) -> Sky:
    return Sky(
        [fit(Band, one) for one in said["bands"]],
        float(said["wind"]["x"]),
        [fit(Color, one) for one in said["palette"]],
    )


def strict(raw: bytes) -> Sky:
    return sky_of(json.loads(raw))


def lenient(raw: bytes) -> Sky:
    empty = {"bands": [], "wind": {"x": 0},
             "palette": []}
    return sky_of(empty | json.loads(raw))


def meaning(raw: bytes) -> tuple:
    return unpack("<4sIff", raw)


def picture(sky: Readable[Sky]) -> Element:
    """Each band a run of rounded pieces, carried by the wind and its own speed, bobbing about the line it hangs from."""
    time, drift = use_time(), defaultdict(float)

    @use_frame
    def carry(frame: Frame):
        for index, band in enumerate(sky().bands):
            drift[index] = (drift[index] + (sky().wind + band.speed) * frame.delta) % (SEGMENT + GAP)

    def draw(pen: Graphics):
        pen.scale(pen.width / WIDTH)
        pen.no_stroke()
        if not sky().bands:
            pen.fill(kit.DARK.ash)
            pen.text_style(kit.SANS, 32)
            pen.text("Nothing has come yet", 60, 100)
        for index, band in enumerate(sky().bands):
            line, color = TOP + SPACING * index, sky().color(index)
            pen.fill(with_alpha(kit.DARK.figure, 0.2))
            pen.rect(0, line, WIDTH, 2)
            y = line + band.wobble * sin(0.7 * time() + index)
            lit, dim = with_alpha(color, 1.4 * color[3]), with_alpha(color, 0.6 * color[3])
            pen.fill(Gradient.linear(0, y, 0, y + band.height, [(lit, 0), (dim, 1)]))
            for place in range(-1, WIDTH // (SEGMENT + GAP) + 1):
                pen.rect(drift[index] + place * (SEGMENT + GAP), y, SEGMENT, band.height, band.height / 2)

    return kit.well(draw, height=SHOWN, padding=0, background=NIGHT)


def numbers(sky: Readable[Sky]) -> Element:
    """What the message says, a band to a row."""
    def cell(index: int, name: str, form: str) -> Readable[str]:
        return computed(lambda: format(getattr(sky().bands[index], name), form) if index < len(sky().bands) else "")

    def swatch(index: int) -> Element:
        return row(box(classes="swatch", outline=(1, "solid", kit.PALETTE.rule),
                       background=computed(lambda: with_alpha(sky().color(index), 1))),
                   str(index + 1), align_items="center", gap=8)

    return kit.table(
        [*((swatch(index), cell(index, "height", "g"), cell(index, "speed", "+.1f"), cell(index, "wobble", "g"))
           for index in range(5)),
         ("wind", "", computed(lambda: f"{sky().wind:+.1f}"), "")],
        heads=("band", "height", "speed", "wobble"), stylesheet=LEVEL)


def lane(feed: Feed, heard: deque[float]) -> Element:
    """A mark for every message of the last seconds, now at the right, and one in the accent for each that could not be read."""
    time, refused, counted = use_time(), deque(maxlen=200), 0

    @use_frame
    def count(frame: Frame):
        nonlocal counted
        if frame.delta:         # what the first frame finds was refused before this began to look
            refused.extend([frame.time] * (feed.undecodable() - counted))
        counted = feed.undecodable()

    def draw(pen: Graphics):
        def across(at: float) -> float:
            return pen.width - 2 - (pen.width - 2) * (time() - at) / WINDOW

        pen.no_stroke()
        pen.text_style(kit.SANS, 10)
        for second in range(max(0, ceil(time() - WINDOW)), int(time()) + 1):
            pen.fill(kit.PALETTE.rule)
            pen.rect(across(second), 0, 1, pen.height)
            if across(second) < pen.width - 20:
                pen.fill(kit.PALETTE.ash)
                pen.text(f"{second} s", across(second) + 5, pen.height - 2)
        for color, times in ((kit.PALETTE.figure, heard), (kit.PALETTE.warm, refused)):
            pen.fill(color)
            for at in times:
                if across(at) >= 0:
                    pen.rect(across(at), 4, 2, pen.height - 20)

    return canvas(draw, height=LANE)


def door(index: int, heading: str, note: str, opened: Callable, hear: Callable[[Message], object], shown: Element,
         said: Any, *beside: Any, at: str | None = None) -> tuple[Feed, Element]:
    """A door that is opened, and all that is told of it."""
    time, heard = use_time(), deque(maxlen=200)

    def arrived(message: Message):
        heard.append(time())
        hear(message)

    feed = opened(arrived)
    return feed, kit.section(heading, kit.columns(
        box(
            kit.listing(kit.source(opened), font_size=11, line_height=1.4, marked=("strict", "lenient", "bytes")),
            beside,
            kit.output({
                "listens at": at or feed.url,
                "came": feed.received,
                "could not be read": feed.undecodable,
                "let go of unheard": feed.dropped,
            }),
            when(feed.error, lambda: text(feed.error, classes="caption", color=kit.PALETTE.warm)),
            gap=12,
        ),
        box(shown, lane(feed, heard), gap=6),
        box(said, gap=16),
        spans=(4, 5, 3),
    ), index=index, note=note)


def sky_door(index: int, heading: str, note: str, opened: Callable, *beside: Any, at: str | None = None) -> tuple[Feed, Element]:
    sky = signal(Sky([], 0, []))
    return door(index, heading, note, opened, lambda message: sky.set(message.data), picture(sky), numbers(sky), *beside, at=at)


def code(*functions: Callable) -> Element:
    return kit.listing("\n\n".join(kit.source(each) for each in functions), font_size=11, line_height=1.4)


def bytes_drawn(pulses: Readable[tuple]) -> Element:
    """The newest messages, the newest first, sixteen bytes to a row, each as dark as it is high."""
    def draw(pen: Graphics):
        def left(column: int) -> float:
            return 34 + 25.9 * column + 2 * (column // 4)

        pen.no_stroke()
        pen.text_style(kit.MONO, 10)
        pen.fill(kit.PALETTE.ash)
        for column in range(16):
            pen.text(f"{column}", left(column) + 6, 10)
        for place, (at, raw) in enumerate(pulses()[:ROWS]):
            y = 20 + ROW * place
            pen.fill(kit.PALETTE.ash if place else kit.PALETTE.warm)
            pen.text(f"{at:.2f}", 0, y + 13)
            for column, byte in enumerate(raw[:16]):
                pen.fill(kit.PALETTE.cell)
                pen.rect(left(column), y, 25, ROW - 1)
                pen.fill(with_alpha(kit.PALETTE.figure, byte / 255))
                pen.rect(left(column), y, 25, ROW - 1)
                pen.fill(kit.PALETTE.figure if byte < 120 else kit.PALETTE.background)
                pen.text(f"{byte:02x}", left(column) + 6, y + 13)

    return canvas(draw, height=SHOWN)


def unpacked(pulses: Readable[tuple]) -> list[Element]:
    """What the newest message means to one who knows how it was packed, and the levels of those before it."""
    def field(place: int, form: str) -> Readable[str]:
        return computed(lambda: format(meaning(pulses()[0][1])[place], form) if pulses() else "")

    levels = computed(lambda: [(at, meaning(raw)[3]) for at, raw in pulses()])

    def marks(pen: Graphics, field: Field):
        for at, level in levels():
            pen.circle(field.x(at), field.y(level), 2)

    return [
        kit.table([("mark", "0 to 3", computed(lambda: meaning(pulses()[0][1])[0].decode("latin-1") if pulses() else "")),
                   ("count", "4 to 7", field(1, "")),
                   ("phase", "8 to 11", field(2, ".3f")),
                   ("level", "12 to 15", field(3, ".3f"))],
                  heads=("what it means", "bytes", "")),
        kit.figure(kit.chart(levels, marks, y=(0, 1), y_ticks=(0, 1), height=88),
                   caption="The level of each, at the second it came."),
    ]


def start_sender(*doors: str) -> Callable[[float], None]:
    """Starts the other program, and answers what tells it the time and waits until it has sent what is due."""
    sender = Popen([sys.executable, HERE / "sender.py", "--told", *doors], stdin=PIPE, stdout=PIPE, text=True, encoding="utf-8", bufsize=1)
    on_cleanup(sender.communicate)

    def tell(time: float):
        sender.stdin.write(f"{time}\n")
        sender.stdout.readline()

    return tell


@sketch(size=(1200, 1660), capture_at=5)
def feed_sky():
    time, pulses = use_time(), signal(())

    def pulsed(message: Message):
        if len(message.data) == 16:     # any other is counted, and is none that `meaning` can tell
            pulses.set(((time(), message.data), *pulses())[:40])

    port, by_port = sky_door(
        1, "A UDP port", "Each datagram is a message. One that does not fit the type is counted, and the sky before it stays.",
        lambda hear: Feed(SKIES, decode=strict, on_message=hear),
        code(strict, sky_of))
    _, by_region = sky_door(
        2, "A region of shared memory",
        "Another program writes there and a thread looks. What a sky leaves out is filled in: with no palette it is white.",
        lambda hear: Feed(region(REGION), decode=lenient, on_message=hear),
        code(lenient), at=REGION)
    in_file = Feed(FILE, decode=bytes.decode)
    _, by_file = sky_door(
        3, "A file", "Each line is a message. Save another sky there and it is drawn.",
        lambda hear: Feed(FILE, decode=strict, on_message=hear),
        text(computed(lambda: in_file.latest().data if in_file.latest() else ""), classes="code"), at="feed_sky/sky.jsonl")
    pulse, by_pulse = door(
        4, "A UDP port, read as bytes",
        "Short messages in bursts. What they mean is between the one who sends and the one who reads.",
        lambda hear: Feed(PULSES, decode=bytes, on_message=hear), pulsed, bytes_drawn(pulses), unpacked(pulses),
        code(meaning))

    tell = start_sender(port.url, REGION, pulse.url)

    @use_frame
    def send(frame: Frame):
        tell(frame.time)

    return kit.stage(
        by_port, by_region, by_file, by_pulse,
        title="A sky, received four ways",
        subtitle="Another program sends it, to a port and to shared memory. What is drawn of each door is its newest message.",
        footer="A mark for each message, in red where it could not be read. One sky in twelve is sent without its palette.",
        stylesheet=kit.STYLESHEET,
    )
