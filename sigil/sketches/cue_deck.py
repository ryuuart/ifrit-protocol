"""A show's desk: its name sliding past, a meter for every channel, and a bar of beats flagged where its parts begin.

One message is a whole cue: the name of the show, a level for each channel,
the colour all of it is lit in, the markers on the bar and the beat the show
stands on. What the cue lights stands in one dark field, with the cues shown
before it as thin lines beside each meter, and the beat, the parts of the bar
and the colour are read beside that. A cue may come through any of three
doors, as JSON text, as OSC messages of one value each, or as a FlatBuffer,
and the desk shows the newest one. Under the field stands how the cue shown is
written for each door, and what has come through it. Until there is a cue the
desk stands dark, with everything where it will be.

Until something arrives the desk plays a recording of six seconds, once, by
its own clock, and that is what a still shows. A still listens at the doors
too, so whatever is sent meanwhile takes the place of the recording.
`cue_deck/sender.py` sends cues to any of the doors.

EDIT THESE FIRST
  DOORS — where each kind of message arrives.
  SPEED — how many units a second the show's name slides.
  BEFORE — how many of the cues shown before stand beside a meter.
  BAR — how many beats the bar spans.
  cue_deck/cues.jsonl — the recording: a time and a cue on each line.
"""

import json
import struct
from collections import deque
from copy import deepcopy
from dataclasses import dataclass, field
from functools import cached_property
from math import isfinite
from pathlib import Path

from sigil import color, kit, sketch
from sigil.elements import box, canvas, row, rule, text
from sigil.feed import Feed, osc
from sigil.motion import clamp

DOORS = {"JSON": "udp://:27025", "OSC": "udp://:27026", "FlatBuffer": "udp://:27027"}
RECORDING = Path(__file__).with_suffix("") / "cues.jsonl"

SPEED = 90
BEFORE = 24
BAR = 16
SCALE = (0, 25, 50, 75, 100)  # where the meters are ruled, in percent
PARTS = 4  # how many parts of the bar there is always room for
HIGH = 250  # how tall a meter is
NAMELESS = "A SHOW WITH NO NAME"
RED, DARK = kit.PALETTE.warm, kit.DARK

STYLESHEET = [
    kit.STYLESHEET,
    rule(".show", font_size=56, font_weight=700, letter_spacing="-0.03em", line_height=1),
    rule(".part", border_top=(1, "solid", DARK.rule), padding=(16, 20)),
    rule(".now", top=-26, height=34),  # through the parts over the ruler
    rule(".said", color=kit.PALETTE.foreground, line_height="15px", padding_top=1),  # on the line of the words beside it
]

# A column for what is said and one for each door, and in each door's what it is told and has let in, under its name.
DOOR_COLUMNS = {
    "column_gap": 20, "grid_template_columns": "repeat(4, minmax(0px, 1fr))",
    "stylesheet": [
        rule(".cell", overflow="hidden", white_space="nowrap"),  # a long name is cut, and the page keeps its height
        rule(".cell.measured", padding_left=0, text_align="start"), rule(".cell.heads.measured", padding_left=0),
    ],
}


# What a cue is, and how each door reads one.


@dataclass
class Cue:
    show: str = NAMELESS
    levels: dict[str, float] = field(default_factory=dict)
    color: tuple[float, ...] = (1, 1, 1)
    markers: dict[str, float] = field(default_factory=dict)
    beat: float = 0

    @cached_property
    def lit(self):
        """The colour as CSS text."""
        return color.css([clamp(channel) for channel in self.color])[:7]  # with no word of how opaque it is

    @cached_property
    def parts(self):
        """The parts of the bar in order: the name of each, the beats it begins and ends at, and how much of it is played."""
        begun = sorted((at % BAR, name) for name, at in self.markers.items())
        ends = [*(start for start, _ in begun[1:]), BAR]
        return [(name, start, end, clamp((self.beat % BAR - start) / max(end - start, 1e-6)))
                for (start, name), end in zip(begun, ends)]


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
    """The cue that OSC messages add up to, each with one value under the address that names it.

    Every packet is answered with the cue as it then is, which later ones leave alone.
    """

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
        return deepcopy(self.cue)


# The fields of the tables in `cue_deck/cue.fbs`, in the order it declares them, which is all their bytes tell them by.
SHOW, CHANNELS, COLOR, MARKERS, BEATS = range(5)  # of a Cue
NAME, VALUE = range(2)  # of a Channel, whose value is a level, and of a Marker, whose value is a beat


class Table:
    """A table in a FlatBuffer, whose fields are asked for by their place in the schema.

    It is read here offset by offset, since `sigil.feed` decodes JSON and OSC and nothing by a schema.
    """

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
        return {each.text(NAME): each.numbers(VALUE)[0] for each in self.tables(index)}


def from_buffer(raw):
    """A cue from the bytes of a FlatBuffer that `cue_deck/cue.fbs` describes."""
    cue = Table(raw, struct.unpack_from("<I", raw)[0])
    return Cue(show=cue.text(SHOW, NAMELESS), levels=cue.pairs(CHANNELS), color=cue.numbers(COLOR, (1, 1, 1)),
               markers=cue.pairs(MARKERS), beat=cue.numbers(BEATS)[0])


class Door:
    """A feed of cues that counts them as it reads them, and counts apart what came and was none."""

    def __init__(self, url, read):
        self.read = read
        self.revision = self.shown = self.undecodable = 0
        self.feed = Feed(url, decode=self.decode)

    def decode(self, raw):
        try:
            cue = self.read(raw)
        except (AttributeError, KeyError, TypeError, ValueError, struct.error):
            self.undecodable += 1
        else:
            self.revision += 1
            yield cue


# What the cue lights.


def show_name(cue, time):
    """The show's name and a dot, sliding to the left without end."""
    return kit.ticker(text(cue.show, classes="show"), box(width=14, height=14, border_radius=7, background=cue.lit),
                      scrolled=SPEED * time, gap=48, height=92, color=cue.lit)


def meter(name, shown):
    """The level of a channel as a bar, after a line for each cue shown before, in the colour of that cue."""
    *before, (level, lit) = [(clamp(cue.levels[name]), cue.lit) for cue in shown if name in cue.levels]

    def draw(pen):
        # A line is laid on whole units with one clear before the next, and the bar takes the width they leave.
        step = max(1, int(0.7 * pen.width / BEFORE))
        broad = pen.width - step * BEFORE - 4
        pen.no_stroke()
        pen.fill(DARK.rule)
        pen.rect(pen.width - broad, 0, broad, pen.height)
        for percent in SCALE:
            pen.rect(0, (pen.height - 1) * (1 - percent / 100), pen.width, 1)
        for place, (level_then, lit_then) in enumerate(reversed(before), 1):
            pen.fill(lit_then)
            pen.rect((BEFORE - place) * step, pen.height, max(1, step - 1), -pen.height * level_then)
        pen.fill(lit)
        pen.rect(pen.width - broad, pen.height, broad, -pen.height * level)

    met = [level, *(level_then for level_then, _ in before)]
    return box(
        # Many channels leave each of them little room.
        kit.numeral(f"{level:.0%}", minor=True, font_size=min(34, 240 / len(shown[-1].levels)),
                    height=34, justify_content="flex-end", align_items="flex-end"),
        canvas(draw, height=HIGH),
        row(text(name, classes="label"), text(f"{100 * min(met):.0f}–{100 * max(met):.0f}", classes="caption"),
            justify_content="space-between", align_items="baseline"),
        flex_grow=1, flex_basis=0, min_width=0, gap=10,
    )


def beats(cue):
    """A flag where each part begins over how much of it is played, and a ruler of beats with the one the show is at."""
    return box(
        box((box(text(name, classes="label", padding_left=7),
                 box(box(width=f"{played:.2%}", height="100%", background=cue.lit), height=10, background=DARK.rule),
                 border_left=(2, "solid", cue.lit), position="absolute", left=f"{start / BAR:.2%}",
                 width=f"{(end - start) / BAR:.2%}", padding_right=2, gap=6, color=cue.lit)
             for name, start, end, played in cue.parts), position="relative", height=36),
        kit.timeline([(index / BAR, f"{index}") for index in range(BAR + 1)], at=cue.beat % BAR / BAR),
        gap=10,
    )


# The page.


def spelled(cue):
    """What a cue holds, line by line: what it is, and how each of the doors is told it, with the first of what is several."""
    fields = "show: string", "channels: [Channel]", "color: Color", "markers: [Marker]", "beat: float"
    if cue is None:
        return [(what, "–", "–", held) for what, held in zip(
            ("The name of the show", "A level for each channel", "The colour it is lit in", "Where each part begins", "The beat"), fields)]

    def written(**values):
        return json.dumps(values, ensure_ascii=False)

    def more(count):
        return ", …" if count > 1 else ""

    level, marker = ('"channels": []', "–"), ('"markers": []', "–")
    for name, value in [*cue.levels.items()][:1]:
        level = (f'"channels": [{written(name=name)[:-1]}, …}}{more(len(cue.levels))}]',
                 f"/cue/level/{name} {round(value, 3)}{more(len(cue.levels))}")
    for name, at in [*cue.markers.items()][:1]:
        marker = (f'"markers": [{written(name=name)[:-1]}, …}}{more(len(cue.markers))}]',
                  f'/cue/marker "{name}" {round(at, 3)}{more(len(cue.markers))}')
    red, green, blue = (round(channel, 3) for channel in cue.color)
    told = [
        ("The name of the show", written(show=cue.show)[1:-1], f'/cue/show "{cue.show}"'),
        (f"A level for each of {len(cue.levels)} channels", *level),
        ("The colour it is lit in", f'"color": {written(r=red, g=green, b=blue)}', f"/cue/color/r {red}, …"),
        (f"Where each of {len(cue.markers)} parts begins", *marker),
        ("The beat", written(beat=round(cue.beat, 3))[1:-1], f"/cue/beat {round(cue.beat, 3)}"),
    ]
    return [(*line, held) for line, held in zip(told, fields)]


@sketch(size=(1280, 1188), capture_at=3)
class CueDeck:
    def setup(self):
        reads = [lambda raw: from_values(json.loads(raw)), Gathered(), from_buffer]
        self.doors = {name: Door(url, read) for (name, url), read in zip(DOORS.items(), reads, strict=True)}
        self.recording = deque(json.loads(line) for line in RECORDING.read_text(encoding="utf-8").splitlines())
        self.replayed = 0  # how many cues of the recording were shown
        self.replaying = True  # until something arrives
        self.shown = deque(maxlen=BEFORE + 1)  # the cues shown last, the newest at the end
        self.newest = None  # the door the newest cue came through
        self.origin = ""

    def update(self):
        arrived = [(message, name) for name, door in self.doors.items() for message in door.feed.read()]
        if arrived:
            self.replaying = False
            message, self.newest = sorted(arrived, key=lambda each: each[0].time_stamp)[-1]
            self.doors[self.newest].shown += 1
            self.shown.append(message.data)
            self.origin = message.origin
        while self.replaying and self.recording and self.recording[0]["time"] <= self.context.clock.time:
            self.shown.append(from_values(self.recording.popleft()["cue"]))
            self.replayed += 1

    def draw(self):
        cue = self.shown[-1] if self.shown else None
        return kit.stage(
            kit.columns(
                kit.section("The desk", kit.figure(
                    self.field(cue or Cue("WAITING FOR A CUE")),
                    caption=f"A thin line is one of the {BEFORE} cues shown before, as high as it was and in its own colour. "
                            "Under each meter is how low and how high it went in them."),
                    note=self.status(), code="kit.ticker(…, scrolled=SPEED * time)"),
                box(self.beat(cue), self.colour(cue), gap=20),
                spans=(8, 4)),
            kit.section("One cue, and three doors it may come through", self.door_table(cue),
                        note="How the cue shown is written there, … where more of the kind follow; for a FlatBuffer, "
                             "the field of cue.fbs it stands in.", code="door.feed.read()"),
            title="The cue deck",
            subtitle="One message is a whole cue: the name of the show, the levels, a colour, the parts of the bar and "
                     "the beat.",
            footer="cue_deck/sender.py sends cues to any of the doors, and touchdesigner/scripts/cue_deck.py sends them "
                   "from a patch",
            stylesheet=STYLESHEET,
        )

    def field(self, cue):
        """All that is lit in the colour of the cue."""
        def scale(pen):
            pen.text_align("right", "middle")
            pen.text_style(font_size=10.5)
            pen.no_stroke()
            pen.fill(DARK.ash)
            for percent in SCALE:
                pen.text(f"{percent}", 20, (pen.height - 1) * (1 - percent / 100))

        def ruled(pen):
            pen.no_stroke()
            pen.fill(DARK.rule)
            for percent in SCALE:
                pen.rect(0, (pen.height - 1) * (1 - percent / 100), pen.width, 1)

        return kit.well(
            show_name(cue, self.context.clock.time),
            row(canvas(scale, width=20, height=HIGH, margin_top=44),
                [meter(name, self.shown) for name in cue.levels] or canvas(ruled, flex_grow=1, height=HIGH, margin_top=44),
                classes="part", gap=16, height=HIGH + 102),
            box(beats(cue), classes="part"),
            dark=True, place="start stretch", gap=0,
        )

    def beat(self, cue):
        """The beat the show is at, and the parts of the bar with the one it is in marked."""
        said, heads = f"of the {BAR} the bar spans", ("Part", "from", "to", "played")
        if cue is None:
            return kit.section("The beat", kit.numeral("––.–", caption=said, color=kit.PALETTE.rule, letter_spacing="0.08em"),
                               kit.table((), heads=heads, min_rows=PARTS), code="cue.beat % BAR", gap=14)
        beat = cue.beat % BAR
        now = next((place for place, (_, start, end, _) in enumerate(cue.parts) if start <= beat < end), None)
        if now is not None:
            following = cue.parts[now + 1][0] if now + 1 < len(cue.parts) else "it begins again"
            said += f", and {cue.parts[now][2] - beat:.1f} before {following}"
        return kit.section(
            "The beat",
            kit.numeral(f"{beat:04.1f}", caption=said),
            kit.table([(name, f"{start:g}", f"{end:g}", f"{played:.0%}") for name, start, end, played in cue.parts],
                      heads=heads, marked=now, min_rows=PARTS),
            code="cue.beat % BAR", gap=14)

    def colour(self, cue):
        """The colour all of it is lit in, after those of the cues before."""
        return kit.section(
            "The colour",
            kit.well(row(kit.strip([each.lit for each in list(self.shown)[:-1]], width="62%", height="100%"),
                         box(background=cue.lit if cue else None, flex_grow=1), width="100%", height=64, gap=1),
                     dark=True, padding=12),
            text("The colours of the cues before run up to it.", classes="caption"),
            row(*(kit.numeral(f"{channel:.2f}" if cue else "–", minor=True, caption=name, flex_grow=1, flex_basis=0)
                  for name, channel in zip(("red", "green", "blue"), cue.color if cue else (None,) * 3))),
            note=cue.lit.upper() if cue else None, code="cue.color")

    def door_table(self, cue):
        """What the cue shown is for each door, and what each has let in."""
        def answers(what, answer):
            return what, *(answer(name, door) for name, door in self.doors.items())

        def stands(name, door):
            return text(door.feed.error, color=RED) if door.feed.error else "open" if door.feed.open else "closed"

        heads = ["What a cue holds", *(
            box(text(f"{place}", classes="index", background=RED if name == self.newest else None),
                text(name, classes="label said"), text(url, classes="code far"), classes="head")
            for place, (name, url) in enumerate(DOORS.items(), 1))]
        messages = "–" if cue is None else 1 + len(cue.levels) + 3 + len(cue.markers) + 1
        return [
            kit.table([(what, *(text(words, classes="code said") for words in told)) for what, *told in spelled(cue)],
                      heads=heads, **DOOR_COLUMNS),
            kit.section("What has come through them", kit.table([
                answers("The door", stands),
                ("Messages to a cue", 1, messages, 1),
                answers("Messages read", lambda name, door: door.revision),
                answers("Messages that were no cue", lambda name, door: door.undecodable),
                answers("Cues shown", lambda name, door: text(f"{door.shown}", **(
                    dict(color=RED, font_weight=700) if name == self.newest else {}))),
            ], **DOOR_COLUMNS), note=self.recorded(), minor=True),
        ]

    def recorded(self):
        whole = self.replayed + len(self.recording)
        return f"{self.replayed} of the {whole} cues recorded in cues.jsonl {'have been' if self.replaying else 'were'} shown."

    def status(self):
        """How the doors stand, in a word, and what is shown."""
        if errors := [door.feed.error for door in self.doors.values() if door.feed.error]:
            return f"Unavailable: {errors[0]}"
        if self.replaying:
            return (f"Replay: cue {self.replayed} of the {self.replayed + len(self.recording)} recorded, until one arrives."
                    if self.shown else "Waiting on all three doors: nothing has arrived.")
        listening = any(door.feed.open for door in self.doors.values())
        return f"{'Listening' if listening else 'Closed'}: the newest cue came as {self.newest} from {self.origin}."

    def finish(self):
        for door in self.doors.values():
            door.feed.close()
