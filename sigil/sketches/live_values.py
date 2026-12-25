"""Live values: a sheet described once, whose elements follow signals that update() writes.

setup() returns the description and there is no draw(). In every frame
update() writes three levels from the clock, and of the dials and the line
that names the loudest only what follows a level that moved is changed: an
arc, the figure inside it, the class that turns its field warm. Under each
dial stands its level through one round, and below that a mark for every
frame in which its arc, its figure or its class came out other than it was.

The clock, for the dots on the curves, and those marks are signals of their
own, which update() writes too, and are not counted among the changes.

EDIT THESE FIRST
  CHANNELS — each dial's name, and how many seconds its level takes to rise and fall.
  LOUD — the level a dial turns warm at.
  channel() — one dial, a function that runs once.
"""

from math import asin, pi, radians

from sigil import kit, motion, sketch
from sigil.elements import PAINT, Element, Kind, box, rule, text, var
from sigil.plot import area
from sigil.signals import computed, signal

CHANNELS = {"Low": 7.0, "Middle": 3.1, "High": 2.6}
LOUD = 0.75
LATELY = 60  # how many frames there is a mark for

INK, HAIR = kit.PALETTE.figure, kit.PALETTE.rule
WARM = 0.5 - asin(2 * LOUD - 1) / pi  # the share of a round a level is at LOUD or over


def level_at(name, time):
    return motion.sine(time, 0, 1, period=CHANNELS[name])



STYLESHEET = [
    kit.STYLESHEET,
    rule(".channel", height=286, padding_top=10, variables=dict(lit=INK), transition="background 200ms"),
    rule(".channel.loud", background=kit.PALETTE.rose, variables=dict(lit=kit.PALETTE.warm)),
    rule(".ring", width=250, height=250, align_items="center", justify_content="center", color=var("lit")),
    rule(".percent", font_size=64, font_weight=700, letter_spacing="-0.03em", font_variant_numeric="tabular-nums", color=INK),
    rule(".title", font_size=72),
    rule(".line", font_size=32, font_weight=700, letter_spacing="-0.02em"),
    rule(".standing", position="absolute", top=-20, translate_x="-50%"),
    rule(".standing.loudest", z_index=1, variables={"kit-foreground": kit.PALETTE.warm}),
    rule(".frames", position="absolute", right=0, top=10, font_size=12, font_weight=700, font_variant_numeric="tabular-nums"),
    rule(".together", border_top=(1, "solid", kit.PALETTE.sky), position="relative"),
    rule(".most", position="absolute", left="100%", top=-7, padding_left=5, font_size=10, color=kit.PALETTE.ash),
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
    # A point for every hundredth of a round, worked out here once: the curve stands still, and the dot moves on it.
    round_of = [(period * step / 100, level_at(name, period * step / 100)) for step in range(101)]

    return kit.figure(
        kit.well(Element(DIAL, text(reading, classes="percent"), level=level, classes="ring"),
                 classes=["channel", {"loud": loud}]),
        kit.chart(round_of, area([(at, max(LOUD, level)) for at, level in round_of], base=LOUD, fill=kit.PALETTE.warm),
                  x=(0, period), y=(0, 1), x_ticks={0: "0 s", period: f"{period} s"}, y_ticks=(0, LOUD, 1), y_tick_format=".0%",
                  at=computed(lambda: time() % period), height=100),
        index=index, label=name)


class Changes:
    """In which frames each of some live values came out other than it was: how often in all, and in which of the last."""

    def __init__(self, values):
        self.values, self.were = values, [value() for value in values]
        self.counts, self.lately = signal((0,) * len(values)), signal(((False,) * len(values),) * LATELY)
        self.frames = signal(0)

    def look(self):
        """Compare every value with what it was a frame ago."""
        now = [value() for value in self.values]
        changed = tuple(new != old for new, old in zip(now, self.were))
        self.were = now
        self.counts.set(tuple(map(sum, zip(self.counts(), changed))))
        self.lately.set((*self.lately()[1:], changed))
        self.frames.set(self.frames() + 1)

    def row(self, name, value, pitch=3):
        """A name, a mark for each of the last frames in which its value changed, over a line where it did not, and how often it did."""
        place = self.values.index(value)
        marks = computed(lambda: [INK if frame[place] else (HAIR, 1 / 14) for frame in self.lately()])
        return name, kit.strip(marks, width=pitch * LATELY, height=14), computed(lambda: f"{self.counts()[place]:,}")

    def together(self, pitch, height=40):
        """How many of them all changed in each of the last frames, under a line as high as all of them would be."""
        whole = len(self.values)
        bars = kit.strip(computed(lambda: [(INK, sum(frame) / whole) for frame in self.lately()]), height=height)
        return box(bars, text(f"{whole}", classes="most"), width=pitch * LATELY, classes="together")


@sketch(size=(1440, 892), capture_at=1.4)
class LiveValues:
    def setup(self):
        # As they are at the start, so that the first picture is of the first frame.
        self.levels = {name: signal(level_at(name, 0)) for name in CHANNELS}
        self.time = signal(0.0)
        loudest = computed(lambda: max(self.levels, key=lambda name: self.levels[name]()))
        dials = {name: self.shown(level) for name, level in self.levels.items()}
        self.changes = Changes([loudest, *(value for parts in dials.values() for value in parts.values())])
        return kit.stage(
            kit.columns(
                kit.section("Three dials", kit.comparison(
                    channel(index, name, self.time, *parts.values()) for index, (name, parts) in enumerate(dials.items(), 1)),
                    note=f"Warm from {LOUD:.0%} up, the heavy tick.", code="channel(index, name, …)"),
                self.loudest(loudest, [parts["Figure"] for parts in dials.values()]),
                spans=(8, 4)),
            kit.columns(
                kit.section("How often each changed", kit.comparison(
                    kit.table((self.changes.row(part, value) for part, value in parts.items()),
                              grid_template_columns="1fr 194px 50px")
                    for parts in dials.values()),
                    text(computed(lambda: f"{self.changes.frames():,}"), " frames", classes="frames"),
                    note=f"A black mark is a frame in which it did, of the last {LATELY}. The marks themselves are not counted.",
                    position="relative"),
                self.together(loudest),
                spans=(8, 4)),
            kit.columns(
                kit.section("Runs once for each dial", kit.listing(
                    "Element(DIAL, …, level=level)", 'classes=["channel", {"loud": loud}]', marked=("level=level", '"loud": loud')),
                    text("It is given the signal, not what that holds.", classes="caption")),
                kit.section("Runs in every frame", kit.listing(
                    "for name, level in self.levels.items():", "    level.set(level_at(name, time))", marked="set"),
                    text("A write marks what depends on it, and works nothing out.", classes="caption")),
                kit.section("Worked out when it is read", kit.listing(
                    'reading = computed(lambda: f"{level():.0%}")', "loud = computed(lambda: level() >= LOUD)", marked="computed"),
                    text("A value that comes out the same changes nothing.", classes="caption"))),
            title="Described once",
            subtitle="setup() returns this sheet and there is no draw(). update() writes a level "
                     "for each dial, and of a dial only what comes out different is changed.",
            stylesheet=STYLESHEET,
        )

    def loudest(self, name, readings):
        """The level of the loudest at its largest, its name, where all three stand, and its row among them."""
        level, place = computed(lambda: self.levels[name()]()), computed(lambda: [*CHANNELS].index(name()))
        # Each stands on the ruler by its number, and the loudest over the others where two meet.
        standing = [kit.tag(index, classes=["standing", {"loudest": computed(lambda index=index: place() == index - 1)}],
                            left=computed(lambda each=each: f"{100 * each():.2f}%"))
                    for index, each in enumerate(self.levels.values(), 1)]
        return kit.section(
            "The loudest", kit.numeral(computed(lambda: f"{level():.0%}"), font_size=178),
            text(name, " is the loudest.", classes="line"),
            box(kit.timeline([(0, "0%"), (0.25, "25%"), (0.5, "50%"), (LOUD, f"{LOUD:.0%}, warm"), (1, "100%")]), standing,
                position="relative", margin=("auto", 0), top=6),
            kit.table([(kit.tag(index, name), reading, f"{period} s", f"{WARM * period:.1f} s")
                       for index, ((name, period), reading) in enumerate(zip(CHANNELS.items(), readings), 1)],
                      heads=("All three", "level", "up and down", "warm for"), marked=place),
            code="max(self.levels, key=…)", flex_grow=1)

    def together(self, line):
        """In which frames the line changed, and how many of all that is followed did in each."""
        changes, whole = self.changes, len(self.changes.values)
        every, possible = computed(lambda: sum(changes.counts())), computed(lambda: whole * changes.frames())
        return kit.section(
            "The line, and all together", kit.table([
                changes.row("Line", line, 5), (f"All {whole}", changes.together(5), computed(lambda: f"{every():,}")),
            ], grid_template_columns="43px 314px 1fr"),
            note=computed(lambda: f"{every() / max(1, possible()):.0%} of the {possible():,} that are possible."))

    def shown(self, level):
        """What a dial shows of its level."""
        reading = computed(lambda: f"{level():.0%}")
        loud = computed(lambda: level() >= LOUD)
        return {"Arc": level, "Figure": reading, "Class": loud}

    def update(self):
        time = self.context.clock.time
        for name, level in self.levels.items():
            level.set(level_at(name, time))
        self.time.set(time)
        self.changes.look()
