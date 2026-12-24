"""A show's desk: its name sliding past, a meter for every channel, and a bar of beats flagged where its parts begin.

One message is a whole cue: the name of the show, a level for each channel,
the colour all of it is lit in, the markers on the bar and the beat the show
stands on. A cue may come through any of three doors, as JSON text, as OSC
messages of one value each, or as a FlatBuffer, and the desk shows the newest
one and tells which door it came through.

Until something arrives the desk plays a recording of six seconds, once, by
its own clock, and that is what a still shows. A still listens at the doors
too, so whatever is sent meanwhile takes the place of the recording.
`cue_deck/sender.py` sends cues to any of the doors.

EDIT THESE FIRST
  DOORS — where each kind of message arrives.
  SPEED — how many units a second the show's name slides.
  METER — how wide and how tall a meter is.
  BAR — how many beats the bar spans.
  cue_deck/cues.jsonl — the recording: a time and a cue on each line.
"""

import json
import struct
from collections import deque
from dataclasses import dataclass, field
from math import isfinite
from pathlib import Path

from sigil import color, kit, sketch
from sigil.elements import box, row, rule, text
from sigil.feed import Feed, osc
from sigil.motion import clamp

DOORS = {"JSON": "udp://:27025", "OSC": "udp://:27026", "FLATBUFFER": "udp://:27027"}
RECORDING = Path(__file__).with_suffix("") / "cues.jsonl"

SPEED = 90
METER = 64, 250
BAR = 16
WIDTH, SIDE, PADDING = 1184, 300, 24
BEAT = (WIDTH - 2 * PADDING) / BAR  # how wide one beat of the bar is

WAITING, LIVE, TROUBLE = "#e2bb74", "#87cfb5", "#d09476"
NAMELESS = "A SHOW WITH NO NAME"

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family=f"SF Pro Text, {kit.SANS}", font_size=11, line_height=1.18),
    rule(".header.ruled", gap=8, margin_bottom=12),
    rule(".title", letter_spacing=-0.4),
    rule(".subtitle", line_height=1.2),
    rule(".footer.ruled", padding_top=12),
    rule(".well", border_radius=6, padding=PADDING),
    rule(".output", font_family=f"SF Pro Text, {kit.SANS}", letter_spacing=0.5),
    rule(".code", font_family="Menlo, monospace"),
    rule(".show", font_size=54, letter_spacing=4),
    rule(".flag", letter_spacing=1.5),
]


# What a cue is, and how each door reads one.


@dataclass
class Cue:
    show: str = NAMELESS
    levels: dict[str, float] = field(default_factory=dict)
    color: tuple[float, ...] = (1, 1, 1)
    markers: dict[str, float] = field(default_factory=dict)
    beat: float = 0


def number(written):
    """A number a message holds. What is none, or has no end, makes the message no cue."""
    if not isfinite(value := float(written)):
        raise ValueError(f"{written} is not a number to draw by")
    return value


def from_values(values):
    """A cue from the values its JSON holds."""
    lit = values.get("color", {})
    return Cue(
        show=str(values.get("show", NAMELESS)),
        levels={str(each["name"]): number(each["level"]) for each in values.get("channels", ())},
        color=tuple(number(lit.get(channel, 1)) for channel in "rgb"),
        markers={str(each["name"]): number(each["beat"]) for each in values.get("markers", ())},
        beat=number(values.get("beat", 0)),
    )


class Gathered:
    """The cue that OSC messages add up to, each with one value under the address that names it."""

    def __init__(self):
        self.cue = Cue()

    def __call__(self, raw):
        for address, arguments in osc(raw):
            match address.split("/")[1:], arguments:
                case ["cue", "show"], (show,):
                    self.cue.show = str(show)
                case ["cue", "level", name], (level,):
                    self.cue.levels[name] = number(level)
                case ["cue", "color", "r" | "g" | "b" as channel], (value,):
                    lit = dict(zip("rgb", self.cue.color)) | {channel: number(value)}
                    self.cue.color = tuple(lit.values())
                case ["cue", "marker"], (name, beat):
                    self.cue.markers[str(name)] = number(beat)
                case ["cue", "beat"], (beat,):
                    self.cue.beat = number(beat)
        return self.cue


class Table:
    """A table in a FlatBuffer, whose fields are asked for by their place in the schema."""

    def __init__(self, raw, at):
        self.raw, self.at = raw, at

    def unpack(self, form, at):
        return struct.unpack_from(f"<{form}", self.raw, at)

    def follow(self, at):
        return at + self.unpack("I", at)[0]

    def find(self, index):
        """Where a field stands, or `None` for one that was left out."""
        offsets = self.at - self.unpack("i", self.at)[0]
        size, slot = self.unpack("H", offsets)[0], 4 + 2 * index
        offset = self.unpack("H", offsets + slot)[0] if slot < size else 0
        return self.at + offset if offset else None

    def numbers(self, index, otherwise=(0,)):
        at = self.find(index)
        return otherwise if at is None else tuple(map(number, self.unpack(f"{len(otherwise)}f", at)))

    def text(self, index, otherwise=""):
        if (at := self.find(index)) is None:
            return otherwise
        start = self.follow(at) + 4
        return self.raw[start:start + self.unpack("I", start - 4)[0]].decode()

    def tables(self, index):
        if (at := self.find(index)) is not None:
            start = self.follow(at) + 4
            for place in range(self.unpack("I", start - 4)[0]):
                yield Table(self.raw, self.follow(start + 4 * place))

    def pairs(self, index):
        """A list of tables that are each a name and a number."""
        return {each.text(0): each.numbers(1)[0] for each in self.tables(index)}


def from_buffer(raw):
    """A cue from the bytes of a FlatBuffer, whose fields `cue_deck/cue.fbs` gives in order."""
    cue = Table(raw, struct.unpack_from("<I", raw)[0])
    return Cue(cue.text(0, NAMELESS), cue.pairs(1), cue.numbers(2, (1, 1, 1)), cue.pairs(3), cue.numbers(4)[0])


class Door:
    """A feed of cues, with a count of those that came and of what came and was none."""

    def __init__(self, url, read):
        self.read = read
        self.revision = self.undecodable = 0
        self.feed = Feed(url, decode=self.decode)

    def decode(self, raw):
        try:
            yield self.read(raw)
        except (AttributeError, KeyError, TypeError, ValueError, struct.error):
            self.undecodable += 1

    @property
    def ink(self):
        return TROUBLE if self.feed.error else LIVE if self.revision else WAITING


# What is shown.


def show_name(show, lit, time):
    """The show's name and a dot, sliding to the left without end."""
    return kit.well(
        kit.ticker(text(show, classes="show"), box(width=10, height=10, border_radius=5, background=lit),
                   scrolled=SPEED * time, gap=48, flex_grow=1),
        height=91, padding=0, color=lit,
    )


def meter(name, level, lit):
    width, height = METER
    level = clamp(level)
    return box(
        text(f"{level:.0%}", classes="output", font_size=24),
        box(box(height=height * level, background=lit), width=width, height=height, border_radius=8, overflow="hidden",
            background=kit.PALETTE.rule, justify_content="flex-end"),
        text(name, classes="label"),
        flex_grow=1, flex_basis=0, gap=12, align_items="center",
    )


def beats(markers, beat, lit):
    """A tick for every beat, longer where a bar of four begins, a flag at every marker and the beat the show is at."""
    return box(
        (box(position="absolute", left=index * BEAT, top=30 if index % 4 else 22, width=1,
             height=18 if index % 4 else 26, background=kit.PALETTE.rule) for index in range(BAR + 1)),
        (box(text(name, classes="flag"), box(width=2, height=44, background="currentcolor"),
             position="absolute", left=at % BAR * BEAT, gap=4, color=lit) for name, at in markers.items()),
        box(position="absolute", left=beat % BAR * BEAT - 1, top=14, width=3, height=50, border_radius=1.5,
            background=kit.PALETTE.figure),
        height=64, position="relative",
    )


def readings(ink=None, **values):
    """Names and values in a list, all in one ink where there is one."""
    lit = [rule(".reading, .output", color=ink)] if ink else None
    return kit.output(values, gap=8, stylesheet=lit)


@sketch(size=(1280, 800), capture_at=3)
class CueDeck:
    def setup(self):
        reads = [lambda raw: from_values(json.loads(raw)), Gathered(), from_buffer]
        self.doors = {name: Door(url, read) for (name, url), read in zip(DOORS.items(), reads, strict=True)}
        self.recording = deque(json.loads(line) for line in RECORDING.read_text().splitlines())
        self.live = False  # whether anything has arrived, which ends the recording
        self.cue = None
        self.newest = "JSON"  # the door the cue came through
        self.origin = ""

    def update(self):
        arrived = [(message, name) for name, door in self.doors.items() for message in door.feed.read()]
        if arrived and not self.live:
            self.live = True
            self.doors["JSON"].revision = 0
        for message, name in sorted(arrived, key=lambda each: each[0].time_stamp):
            self.take(message.data, name, message.origin)
        while not self.live and self.recording and self.recording[0]["time"] <= self.context.clock.time:
            self.take(from_values(self.recording.popleft()["cue"]), "JSON")

    def take(self, cue, name, origin=""):
        self.cue, self.newest, self.origin = cue, name, origin
        self.doors[name].revision += 1

    def draw(self):
        cue = self.cue or Cue("WAITING FOR A CUE")
        lit = color.css([clamp(channel) for channel in cue.color])[:7]  # with no word of how opaque it is
        return kit.stage(
            box(
                show_name(cue.show, lit, self.context.clock.time),
                row(
                    kit.well(
                        *(meter(name, level, lit) for name, level in cue.levels.items()),
                        None if cue.levels else text("The meters stand here once a cue arrives.", classes="caption"),
                        flex_direction="row", align_items="flex-end", flex_grow=1,
                    ),
                    self.door_panel(lit),
                    height=359, gap=18,
                ),
                kit.well(
                    row(text("THE BAR", classes="label"), text(f"BEAT {cue.beat:04.1f} / {BAR}", classes="code"),
                        justify_content="space-between"),
                    beats(cue.markers, cue.beat, lit),
                    height=135,
                ),
                width=WIDTH, gap=18,
            ),
            title="The cue deck.",
            subtitle="A show's cues from a TouchDesigner patch, as JSON, OSC or a FlatBuffer over UDP",
            footer="JSON udp 27025 · OSC 27026 · FlatBuffer udp 27027 · sender.py · touchdesigner/scripts/cue_deck.py",
            ruled=True, stylesheet=STYLESHEET,
        )

    def door_panel(self, lit):
        """What the door of the newest cue answers, then the other doors, and the colour the cue is lit in."""
        door = self.doors[self.newest]
        status, ink, remark = self.status()
        return kit.well(
            text("THE DOORS", classes="label"),
            box(
                readings(
                    door=door.feed.url if self.live else self.newest,
                    state="open" if door.feed.open else "closed",
                    revision=door.revision,
                    dropped="-",  # a feed does not tell how many it let go
                    undecodable=door.undecodable,
                    sender=self.origin or "-",
                ),
                (readings(other.ink, **{name.lower(): other.revision})
                 for name, other in self.doors.items() if other is not door),
                readings(ink, status=status),
                gap=8,
            ),
            row(box(width=18, height=18, border_radius=4, background=lit), text(lit.upper(), classes="code"),
                gap=10, align_items="center"),
            text(remark, classes="caption"),
            width=SIDE, gap=14,
        )

    def status(self):
        """How the doors stand in a word, the ink it is written in and a line about it."""
        if errors := [door.feed.error for door in self.doors.values() if door.feed.error]:
            return "UNAVAILABLE", TROUBLE, errors[0]
        if self.cue is None:
            return "WAITING", WAITING, "Waiting on all three doors: nothing has arrived."
        remark = f"The newest cue came through the {self.newest} door, {DOORS[self.newest]}."
        return "LISTENING" if self.live else "REPLAY", LIVE, remark

    def finish(self):
        for door in self.doors.values():
            door.feed.close()
