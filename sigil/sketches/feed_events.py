"""A sky of bands carried by a wind, and a gust that crosses it as a wash of light: state, and an event.

JSON messages arrive on a port and the kind of each says what it is for. A
`Wind` and a `Palette` are state: what they say stays so until another says
otherwise. A `Gust` is an event, over as it arrives, and what it leaves
behind is a wash that crosses the sky and fades by itself. Every kind is
counted beside the picture, the kinds nothing here reads as well.

Until something arrives on the port the sketch plays a recording of eight
seconds, once, by its own clock, and that is what a still shows. A still
listens on the port too: whatever is sent to it meanwhile takes the place of
the recording, and a port another program holds is told of beside the picture.
`feed_events/events.py` sends the messages of the recording to the port.

EDIT THESE FIRST
  ADDRESS — the port the messages arrive on.
  BANDS — each band's height, its own speed and how far it bobs.
  GUSTS — how many gusts may be crossing at once.
  feed_events/events.jsonl — the recording: a time and a message on each line.
"""

import json
from collections import Counter, deque
from itertools import zip_longest
from math import sin
from pathlib import Path
from typing import NamedTuple

from sigil import kit, sketch
from sigil.color import with_alpha
from sigil.elements import canvas, rule, text
from sigil.feed import Feed
from sigil.motion import clamp, tween

ADDRESS = "udp://:27072"
RECORDING = Path(__file__).with_suffix("") / "events.jsonl"

SKY = 1280, 720
NIGHT = (0.04, 0.04, 0.09)
CREST = "#c6c68a"  # the wash a gust leaves
OPENING = [(0.44, 0.60, 0.90), (0.54, 0.50, 0.86), (0.38, 0.72, 0.84)]
BANDS = [(50, -16, 15), (32, 22, 10), (62, -10, 19), (38, 17, 12), (54, -24, 17), (28, 12, 8)]
TOP, SPACING = 72, 84
RIBBON, GAP = 260, 70
GUSTS = 4
BAND_ALPHA = 0.82  # of a colour that is given none
WASH, WASH_STEPS, WASH_ALPHA = 300, 16, 0.115

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family=f"SF Pro Text, {kit.SANS}"),
    rule(".header.ruled", margin=(1, 0, 12), gap=8),
    rule(".footer", line_height=1.1),
    rule(".title", letter_spacing=-0.4),
    rule(".section, .figure", gap=14),
    rule(".thumbnail", outline=(1, "solid", kit.PALETTE.rule), outline_offset=-1, background=NIGHT),
    rule(".panel", border_width=0, padding=18, gap=11, font_size=12, color=kit.PALETTE.foreground),
]


def number(written, otherwise=0.0):
    """A number out of a message, which may hold anything in the place of one, or one too large to draw by."""
    return written if isinstance(written, int | float) and abs(written) < 1e9 else otherwise


def color(written):
    """A colour out of a message, from three numbers or four."""
    parts = written[:4] if isinstance(written, list) else ()
    return tuple(clamp(number(part, otherwise)) for part, otherwise in zip_longest(parts, (0, 0, 0, BAND_ALPHA)))


class Move(NamedTuple):
    """A number on its way from one value to another, slowing as it arrives."""

    start: float
    end: float
    duration: float
    since: float

    def at(self, time):
        return tween(time, self.start, self.end, self.duration, delay=self.since, easing="quad-out")


def draw_bands(pen, time, drift, palette):
    """The state: each band goes at its own speed on top of how far the wind has carried them all."""
    period = RIBBON + GAP
    for index, (height, speed, bob) in enumerate(BANDS):
        pen.fill(palette[index % len(palette)])
        x = (drift + speed * time) % period - period
        y = TOP + SPACING * index + bob * sin(0.7 * time + index)
        while x < pen.width:
            pen.rect(x, y, RIBBON, height, height / 2)
            x += period


def draw_gust(pen, across, strength):
    """The event: washes that begin one after another and all end at the front, so they build up towards it."""
    front = across * (pen.width + WASH)
    pen.fill(with_alpha(CREST, clamp(strength * (1 - across) * WASH_ALPHA)))
    for step in range(WASH_STEPS):
        width = WASH * (1 - step / WASH_STEPS)
        pen.rect(front - width, 0, width, pen.height)


@sketch(size=(1280, 720), capture_at=3)
class FeedEvents:
    def setup(self):
        self.feed = Feed(ADDRESS, decode=self.decode)
        self.recording = deque(json.loads(line) for line in RECORDING.read_text(encoding="utf-8").splitlines())
        self.live = False  # whether anything has arrived on the port, which ends the recording
        self.undecodable = 0
        self.kinds = Counter()
        self.palette = [color([*opening]) for opening in OPENING]
        self.wind = Move(0, 0, 0, 0)
        self.drift = 0.0
        self.gusts = deque(maxlen=GUSTS)

    def decode(self, raw):
        try:
            yield json.loads(raw)
        except ValueError:
            self.undecodable += 1

    def recorded(self):
        """The messages of the recording whose time has come."""
        while self.recording and self.recording[0]["time"] <= self.context.clock.time:
            yield self.recording.popleft()["message"]

    def update(self):
        clock = self.context.clock
        arrived = [message.data for message in self.feed.read()]
        self.live = self.live or bool(arrived)
        for message in arrived if self.live else self.recorded():
            self.receive(message if isinstance(message, dict) else {})
        self.drift += self.wind.at(clock.time) * clock.delta

    def receive(self, message):
        kind = message.get("kind")
        kind = kind if isinstance(kind, str) else "(unnamed)"
        self.kinds[kind] += 1
        if kind in self.readers():
            self.readers()[kind](message, self.context.clock.time)

    def readers(self):
        """What each kind that is read here does."""
        return {"Wind": self.blow, "Palette": self.tint, "Gust": self.gust}

    def blow(self, message, time):
        self.wind = Move(self.wind.at(time), number(message.get("value")), 0.5, time)

    def tint(self, message, time):
        written = message.get("colors")
        colors = [color(each) for each in written[:len(self.palette)]] if isinstance(written, list) else []
        self.palette[:len(colors)] = colors

    def gust(self, message, time):
        crossing = Move(0, 1, max(number(message.get("seconds"), 1), 0), time)
        self.gusts.append((crossing, number(message.get("strength"))))

    def draw_sky(self, pen):
        time = self.context.clock.time
        pen.no_stroke()
        draw_bands(pen, time, self.drift, self.palette)
        for crossing, strength in self.gusts:
            if (across := crossing.at(time)) < 1:
                draw_gust(pen, across, strength)

    def readings(self):
        """What the port answers, with every kind that has arrived, in the order they first did."""
        yield "door", self.feed.url
        yield "generation", self.kinds.total()
        yield "undecodable", self.undecodable
        if not self.kinds:
            yield "kinds", "nothing has arrived"
        for kind, count in self.kinds.items():
            yield kind, count if kind in self.readers() else f"{count}   · no reader for this kind"
        if self.feed.error:
            yield "error", self.feed.error
        else:
            yield "address", self.feed.latest.origin if self.feed.latest else "-"

    def draw(self):
        return kit.stage(
            kit.instrument(
                kit.figure(
                    kit.thumbnail(canvas(lambda pen: self.draw_sky(pen), flex_grow=1), size=SKY, width=816),
                    caption="State sets the wind and palette. Events send a crest across the field.",
                ),
                *(text(f"{name:<11} {value}") for name, value in self.readings()),
                picture_label="OUTPUT", readings_label="CONNECTION",
            ),
            title="State meets an event.",
            subtitle="UDP / EVENTS  /  A steady signal, with a moment that travels through it.",
            footer="Run events.py beside this sketch to send data  ·  Captures replay the local recording",
            ruled=True, stylesheet=STYLESHEET,
        )

    def finish(self):
        self.feed.close()
