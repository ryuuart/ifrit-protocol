"""Live values: a sheet described once, whose elements follow signals that update() writes.

setup() returns the description and there is no draw(). In every frame
update() writes three levels from the clock, and only what shows one is
stated again: an arc, the figure inside it, the class that turns its field
warm, the line that names the loudest. Under each dial stands its level
through one round, and below that a mark for every frame in which its arc,
its figure or its class came out other than it was, counted.

EDIT THESE FIRST
  CHANNELS — each dial's name, and how many seconds its level takes to rise and fall.
  LOUD — the level a dial turns warm at.
  channel() — one dial, a function that runs once.
"""

from math import asin, pi, radians

from sigil import kit, motion, sketch
from sigil.elements import PAINT, Element, Kind, rule, text, var
from sigil.plot import area
from sigil.signals import computed, signal

CHANNELS = {"Low": 7.0, "Middle": 3.1, "High": 2.6}
LOUD = 0.75
LATELY = 60  # how many frames there is a mark for

INK, HAIR = kit.PALETTE.figure, kit.PALETTE.rule
WARM = 0.5 - asin(2 * LOUD - 1) / pi  # the share of a round a level is at LOUD or over

STYLESHEET = [
    kit.STYLESHEET,
    rule(".channel", height=286, padding_top=10, variables=dict(lit=INK), transition="background 200ms"),
    rule(".channel.loud", background=kit.PALETTE.rose, variables=dict(lit=kit.PALETTE.warm)),
    rule(".ring", width=250, height=250, align_items="center", justify_content="center", color=var("lit")),
    rule(".percent", font_size=64, font_weight=700, letter_spacing="-0.03em", font_variant_numeric="tabular-nums", color=INK),
    rule(".title", font_size=72),
    rule(".loudest", font_size=27, font_weight=700, letter_spacing="-0.02em"),
]


class Dial(Kind):
    """A ring open at the foot, lit as far round as its level, from 0 to 1, in the element's colour, in a round of ticks."""

    name = "dial"
    declares = PAINT | {"level"}

    def paint(self, graphics, placed):
        x, y, width, height = placed.inner
        radius = min(width, height) / 2 - 22
        graphics.translate(x + width / 2, y + height / 2)
        graphics.no_fill()
        graphics.stroke_width(14)
        for level, ink in ((1, HAIR), (placed.own["level"], placed.color)):
            graphics.stroke(ink)
            graphics.arc(0, 0, radius, radius, radians(135), radians(135 + 270 * level))
        graphics.text_style(kit.SANS, 10.5)
        graphics.text_align("center", "top")
        graphics.no_stroke()
        graphics.fill(INK)
        for side, words in ((-1, "0"), (1, "100")):
            graphics.text(words, side * 0.7071 * (radius + 18), 0.7071 * (radius + 18) + 4)
        graphics.no_fill()
        graphics.stroke(INK)
        ticks = [(tick / 20, 1, 11, 15 if tick % 5 else 18) for tick in range(21)]
        for share, thick, start, end in (*ticks, (LOUD, 3, -7, 18)):
            with graphics.state():
                graphics.rotate(radians(135 + 270 * share))
                graphics.stroke_width(thick)
                graphics.line(radius + start, 0, radius + end, 0)


DIAL = Dial()


def channel(index, name, time, level, reading, loud) -> Element:
    """A dial that follows a level, with its figure inside it, warm while the level is loud, over one round of that level."""
    period = CHANNELS[name]

    def round_of(seconds):
        return motion.sine(seconds, 0, 1, period=period)

    return kit.figure(
        kit.well(Element(DIAL, text(reading, classes="percent"), level=level, classes="ring"),
                 classes=["channel", {"loud": loud}]),
        kit.chart(round_of, area(lambda seconds: max(LOUD, round_of(seconds)), base=LOUD, fill=kit.PALETTE.warm),
                  x=(0, period), y=(0, 1), x_ticks={0: "0 s", period: f"{period} s"}, y_ticks=(0, LOUD, 1), y_tick_format=".0%",
                  at=computed(lambda: time() % period), height=100),
        index=index, label=name)


def lately(shares, height, pitch=3) -> Element:
    """A mark for each of the last frames, as high as its share, over a line where that is none."""
    return kit.strip(computed(lambda: [(INK, share) if share else (HAIR, 1 / height) for share in shares()]),
                     width=pitch * LATELY, height=height)


class Followed:
    """A live value, and in which frames it came out other than it was: how many, and which of the last ones."""

    def __init__(self, value):
        self.value, self.was = value, value()
        self.count, self.lately = signal(0), signal((False,) * LATELY)

    def look(self):
        now = self.value()
        self.lately.set((*self.lately()[1:], now != self.was))
        self.count.set(self.count() + (now != self.was))
        self.was = now

    def row(self, name, pitch=3):
        return name, lately(self.lately, 14, pitch), computed(lambda: f"{self.count():,}")


@sketch(size=(1440, 892), capture_at=1.4)
class LiveValues:
    def setup(self):
        self.levels = {name: signal(0.0) for name in CHANNELS}
        self.time, self.frames = signal(0.0), signal(0)
        loudest = computed(lambda: max(self.levels, key=lambda name: self.levels[name]()))
        dials = {name: self.follow(level) for name, level in self.levels.items()}
        line = Followed(loudest)
        self.followed = [line, *(one for parts in dials.values() for one in parts.values())]
        return kit.stage(
            kit.columns(
                kit.section("Three dials", kit.comparison(
                    channel(index, name, self.time, *(one.value for one in parts.values()))
                    for index, (name, parts) in enumerate(dials.items(), 1)),
                    note=f"Warm from {LOUD:.0%} up, the heavy tick.", code="channel(index, name, …)"),
                self.loudest(loudest, [parts["Figure"].value for parts in dials.values()]),
                spans=(8, 4)),
            kit.columns(
                kit.section("How often each was stated again", kit.comparison(
                    kit.table((one.row(part) for part, one in parts.items()), grid_template_columns="1fr 194px 50px")
                    for parts in dials.values()),
                    note=f"A black mark is a frame in which it changed, of the last {LATELY}.",
                    code=computed(lambda: f"{self.frames():,} frames")),
                self.together(line),
                spans=(8, 4)),
            kit.columns(
                kit.section("Runs once for each dial", kit.listing(
                    "Element(DIAL, …, level=level)", 'classes=["channel", {"loud": loud}]', marked=("level=level", '"loud": loud')),
                    text("It is given the signal, not what that holds.", classes="caption")),
                kit.section("Runs in every frame", kit.listing(
                    "self.levels[name].set(", "    motion.sine(time, 0, 1, period=period))", marked="set"),
                    text("A write marks what depends on it, and works nothing out.", classes="caption")),
                kit.section("Worked out when it is read", kit.listing(
                    'reading = computed(lambda: f"{level():.0%}")', "loud = computed(lambda: level() >= LOUD)", marked="computed"),
                    text("What comes out as it was states nothing again.", classes="caption"))),
            title="Described once",
            subtitle="setup() returns this sheet and there is no draw(). update() writes three levels, "
                     "and only what follows one is stated again.",
            stylesheet=STYLESHEET,
        )

    def loudest(self, name, readings):
        """The level of the loudest at its largest, its name, where it stands, and its row among them all."""
        level = computed(lambda: self.levels[name()]())
        return kit.section(
            "The loudest", kit.numeral(computed(lambda: f"{level():.0%}"), font_size=178),
            text(name, " is the loudest.", classes="loudest"),
            kit.timeline([(0, "0%"), (0.25, "25%"), (0.5, "50%"), (LOUD, f"{LOUD:.0%}, warm"), (1, "100%")],
                         at=level, margin_top="auto"),
            kit.table([(kit.tag(index, name), reading, f"{period} s", f"{WARM * period:.1f} s")
                       for index, ((name, period), reading) in enumerate(zip(CHANNELS.items(), readings), 1)],
                      heads=("", "level", "up and down", "warm for"),
                      marked=computed(lambda: [*CHANNELS].index(name())), margin_top="auto"),
            code="max(self.levels, key=…)", flex_grow=1)

    def together(self, line):
        """In which frames the line changed, and how many of all that is followed did in each."""
        every = self.followed
        return kit.section(
            "The line, and all together", kit.table([
                line.row("Line", 5),
                (f"All {len(every)}", lately(lambda: [sum(frame) / len(every) for frame in zip(*(one.lately() for one in every))], 41, 5),
                 computed(lambda: f"{sum(one.count() for one in every):,}")),
            ], grid_template_columns="1fr 314px 50px"),
            note=computed(lambda: f"Each in every frame would be {len(every) * self.frames():,}."))

    def follow(self, level):
        """What a dial shows of its level."""
        reading = computed(lambda: f"{level():.0%}")
        loud = computed(lambda: level() >= LOUD)
        return {"Arc": Followed(level), "Figure": Followed(reading), "Class": Followed(loud)}

    def update(self):
        time = self.context.clock.time
        self.time.set(time)
        for name, period in CHANNELS.items():
            self.levels[name].set(motion.sine(time, 0, 1, period=period))
        self.frames.set(self.frames() + 1)
        for one in self.followed:
            one.look()
