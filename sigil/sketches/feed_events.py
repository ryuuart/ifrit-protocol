"""A sky of bands carried by a wind, and a gust that crosses it as a wash of light: state, and an event.

JSON messages arrive on a port and the kind of each says what it is for. A
`Wind` and a `Palette` are state: what they say stays so until another says
otherwise. A `Gust` is an event, over as it arrives, and what it leaves
behind is a wash that crosses the sky and fades by itself. Every kind is
counted beside the picture, the kinds nothing here reads as well. Until
something arrives on the port the sketch plays a recording by the clock;
`feed_events/events.py` sends the same messages to the port.

EDIT THESE FIRST
  ADDRESS — the port the messages arrive on.
  BANDS — each band's height, its own speed and how far it bobs.
  GUSTS — how many gusts may be crossing at once.
  feed_events/events.jsonl — the recording: a time and a message on each line.
"""

import json
from collections import Counter, deque
from math import sin
from pathlib import Path
from typing import NamedTuple

from sigil import kit, sketch
from sigil.color import with_alpha
from sigil.elements import canvas, row, rule, text
from sigil.feed import Feed
from sigil.motion import tween

ADDRESS = "udp://:27072"
RECORDING = Path(__file__).with_suffix("") / "events.jsonl"
LOOP = 8  # seconds before the recording begins again

SKY = 1280, 720
NIGHT = (0.04, 0.04, 0.09)
OPENING = [(0.44, 0.60, 0.90, 0.82), (0.54, 0.50, 0.86, 0.82), (0.38, 0.72, 0.84, 0.82)]
BANDS = [(50, -16, 15), (32, 22, 10), (62, -10, 19), (38, 17, 12), (54, -24, 17), (28, 12, 8)]
TOP, SPACING = 72, 84
RIBBON, GAP = 260, 70
GUSTS = 4
WASH, WASH_STEPS, WASH_ALPHA = 300, 16, 0.115

FACE = f"system-ui, {kit.SANS}"
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family=FACE, font_size=11),
    rule(".title", letter_spacing=-0.75, font_variation_settings="'opsz' 17"),
    rule(".header.ruled", margin=(1, 0, 12), gap=8),
    rule(".footer.ruled", padding_top=12),
    rule(".heading", font_family="Menlo"),
    rule(".section, .figure", gap=14),
    rule(".thumbnail", outline=(1, "solid", kit.PALETTE.rule), outline_offset=-1, background=NIGHT),
    rule(".panel", border_width=0, padding=18, gap=5, font_family=FACE),
    rule(".reading", justify_content="flex-start"),
    rule(".output", font_family=FACE, letter_spacing=0.5, font_feature_settings="normal"),
]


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
    pen.fill(with_alpha(kit.PALETTE.figure, strength * (1 - across) * WASH_ALPHA))
    for step in range(WASH_STEPS):
        width = WASH * (1 - step / WASH_STEPS)
        pen.rect(front - width, 0, width, pen.height)


@sketch(size=(1280, 720), capture_at=3)
class FeedEvents:
    def setup(self):
        self.feed = Feed(ADDRESS, decode=self.decode)
        self.recording = [json.loads(line) for line in RECORDING.read_text().splitlines()]
        self.live = False  # whether anything has arrived on the port, which ends the recording
        self.undecodable = 0
        self.kinds = Counter()
        self.palette = list(OPENING)
        self.wind = Move(0, 0, 0, 0)
        self.drift = 0.0
        self.gusts = deque(maxlen=GUSTS)

    def decode(self, raw):
        try:
            yield json.loads(raw)
        except ValueError:
            self.undecodable += 1

    def recorded(self):
        """The messages whose time in the recording this step has come to."""
        clock = self.context.clock
        return [entry["message"] for entry in self.recording if (clock.time - entry["time"]) % LOOP < clock.delta]

    def update(self):
        clock = self.context.clock
        arrived = [message.data for message in self.feed.read()]
        self.live = self.live or bool(arrived)
        for message in arrived if self.live else self.recorded():
            self.receive(message, clock.time)
        self.drift += self.wind.at(clock.time) * clock.delta

    def receive(self, message, time):
        match message:
            case {"kind": "Wind", "value": speed}:
                self.wind = Move(self.wind.at(time), speed, 0.5, time)
            case {"kind": "Palette", "colors": colors}:
                self.palette[:len(colors)] = map(tuple, colors[:len(self.palette)])
            case {"kind": "Gust", "strength": strength}:
                self.gusts.append((Move(0, 1, message.get("seconds", 1), time), strength))
        self.kinds[str(message.get("kind", "(unnamed)")) if isinstance(message, dict) else "(unnamed)"] += 1

    def draw_sky(self, pen):
        time = self.context.clock.time
        pen.no_stroke()
        draw_bands(pen, time, self.drift, self.palette)
        for crossing, strength in self.gusts:
            if (across := crossing.at(time)) < 1:
                draw_gust(pen, across, strength)

    def readings(self):
        """What the port answers, then every kind that has arrived, in the order they first did."""
        yield "door", self.feed.url, None
        yield "state", "open" if self.feed.open else "closed", None
        yield "revision", self.kinds.total(), None
        yield "undecodable", self.undecodable, None
        if self.feed.error:
            yield "error", self.feed.error, None
        else:
            yield "sender", self.feed.latest.origin if self.feed.latest else "-", None
        for kind, count in self.kinds.items():
            yield kind, count, None if kind in ("Wind", "Gust", "Palette") else "no reader"

    def draw(self):
        return kit.stage(
            kit.instrument(
                kit.figure(
                    kit.thumbnail(canvas(lambda pen: self.draw_sky(pen), flex_grow=1), size=SKY, width=816),
                    caption="State sets the wind and palette. Events send a crest across the field.",
                ),
                *(row(text(name), text(str(value), classes="output"), note and text(note), classes="reading")
                  for name, value, note in self.readings()),
                picture_label="OUTPUT", readings_label="CONNECTION",
            ),
            title="State meets an event.",
            subtitle="UDP / EVENTS  /  A steady signal, with a moment that travels through it.",
            footer="Run feed_events/events.py to send data  ·  Captures replay the local recording",
            ruled=True, stylesheet=STYLESHEET,
        )

    def finish(self):
        self.feed.close()
