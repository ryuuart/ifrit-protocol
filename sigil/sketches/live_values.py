"""Live values: a sheet described once, whose elements follow signals that update() writes.

setup() returns the description and there is no draw(). In every frame
update() writes three levels from the clock, and of the dials and the line
that names the loudest only what follows a level that moved is changed: an
arc, the figure inside it, the class that turns its field warm.

EDIT THESE FIRST
  CHANNELS — each dial's name, and how many seconds its level takes to rise and fall.
  LOUD — the level a dial turns warm at.
  dial() — one dial, a function that runs once.
"""

from math import asin, pi, radians

from sigil import kit, motion, sketch
from sigil.elements import PAINT, Element, Kind, rule, text, var
from sigil.plot import area
from sigil.signals import computed, signal

CHANNELS = {"Low": 7.0, "Middle": 3.1, "High": 2.6}
LOUD = 0.75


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
        for level, ink in ((1, kit.PALETTE.rule), (placed.own["level"], placed.color)):
            graphics.stroke(ink)
            graphics.arc(0, 0, radius, radius, radians(135), radians(135 + 270 * level))
        graphics.stroke(kit.PALETTE.figure)
        ticks = [(tick / 20, 1, 11, 15 if tick % 5 else 18) for tick in range(21)]
        for share, thick, start, end in (*ticks, (LOUD, 3, -7, 18)):
            with graphics.state():
                graphics.rotate(radians(135 + 270 * share))
                graphics.stroke_width(thick)
                graphics.line(radius + start, 0, radius + end, 0)


DIAL = Dial()


def level_at(name, time):
    return motion.sine(time, 0, 1, period=CHANNELS[name])


def dial(level):
    """A dial that follows a level, with its figure inside it, warm while the level is loud."""
    reading = computed(lambda: f"{level():.0%}")
    loud = computed(lambda: level() >= LOUD)
    return kit.well(Element(DIAL, text(reading, classes="percent"), level=level, classes="ring"),
                    classes=["channel", {"loud": loud}])


@sketch(size=(1440, 776), capture_at=1.4)
class LiveValues:
    def setup(self):
        # As they are at the start, so that the first picture is of the first frame.
        self.time = signal(0.0)
        self.levels = {name: signal(level_at(name, 0)) for name in CHANNELS}
        self.loudest = computed(lambda: max(self.levels, key=lambda name: self.levels[name]()))
        return self.sheet()

    def update(self):
        time = self.context.clock.time
        self.time.set(time)
        for name, level in self.levels.items():
            level.set(level_at(name, time))

    # The sheet.

    def sheet(self):
        return kit.stage(
            kit.columns(
                kit.section("Three dials", kit.comparison(
                    kit.figure(dial(level), self.round_of(name), index=index, label=name)
                    for index, (name, level) in enumerate(self.levels.items(), 1)),
                    note=f"Warm from {LOUD:.0%} up, the heavy tick.", code="dial(level)"),
                self.compared(),
                spans=(8, 4)),
            kit.columns(
                kit.section("Runs once for each dial", kit.listing(kit.source(dial), marked=("level=level", '"loud": loud'), font_size=12),
                            note="It is given the signal, not what that holds. A computed that comes out the same changes nothing."),
                kit.section("Runs in every frame", kit.listing(kit.source(LiveValues.update), marked="set", font_size=12),
                            note="A write marks what depends on it."),
                spans=(8, 4)),
            title="Described once",
            subtitle="setup() returns this sheet and there is no draw(). update() writes a level "
                     "for each dial, and of a dial only what comes out different is changed.",
            stylesheet=[
                kit.STYLESHEET,
                rule(".channel", height=286, padding_top=10, variables=dict(lit=kit.PALETTE.figure), transition="background 200ms"),
                rule(".channel.loud", background=kit.PALETTE.rose, variables=dict(lit=kit.PALETTE.warm)),
                rule(".ring", width=250, height=250, align_items="center", justify_content="center", color=var("lit")),
                rule(".percent", font_size=64, font_weight=700, letter_spacing="-0.03em", font_variant_numeric="tabular-nums",
                     color=kit.PALETTE.figure),
                rule(".line", font_size=32, font_weight=700, letter_spacing="-0.02em"),
                rule(".title", font_size=72),
            ])

    def round_of(self, name):
        """The level of a channel through one round, with a dot where it stands now."""
        period = CHANNELS[name]
        points = [(period * step / 100, level_at(name, period * step / 100)) for step in range(101)]
        return kit.chart(points, area([(at, max(LOUD, level)) for at, level in points], base=LOUD, fill=kit.PALETTE.warm),
                         x=(0, period), y=(0, 1), x_ticks={0: "0 s", period: f"{period} s"}, y_ticks=(0, LOUD, 1), y_tick_format=".0%",
                         at=computed(lambda: self.time() % period), height=100)

    def compared(self):
        """The level of the loudest at its largest, its name, and its row among all three."""
        level = computed(lambda: self.levels[self.loudest()]())
        warm = 0.5 - asin(2 * LOUD - 1) / pi  # the share of a round a level is at LOUD or over
        return kit.section(
            "The loudest", kit.numeral(computed(lambda: f"{level():.0%}"), font_size=178),
            text(self.loudest, " is the loudest.", classes="line"),
            kit.timeline([(0, "0%"), (0.25, "25%"), (0.5, "50%"), (LOUD, f"{LOUD:.0%}, warm"), (1, "100%")], at=level, margin=("auto", 0)),
            kit.table([(kit.tag(index, name), computed(lambda level=level: f"{level():.0%}"), f"{CHANNELS[name]} s",
                        f"{warm * CHANNELS[name]:.1f} s") for index, (name, level) in enumerate(self.levels.items(), 1)],
                      heads=("All three", "level", "up and down", "warm for"),
                      marked=computed(lambda: [*CHANNELS].index(self.loudest()))),
            code="max(self.levels, key=…)", flex_grow=1)
