"""Live values: a sheet described once, whose elements follow signals that update() writes.

setup() returns the description and there is no draw(). Each frame update()
writes three levels from the clock, and only what shows one is stated again:
an arc, the figure inside it, a class, the line at the foot.

EDIT THESE FIRST
  CHANNELS — each dial's name, and how long its level takes to rise and fall.
  LOUD — the level a dial turns warm at.
  channel() — one dial, a function that runs once.
"""

from math import radians

from sigil import kit, motion, sketch
from sigil.elements import PAINT, Element, Kind, box, row, rule, text, var
from sigil.signals import computed, signal

CHANNELS = {"Low": "7s", "Middle": "3.1s", "High": "2.6s"}
LOUD = 0.75

STYLESHEET = [
    rule(":root", background=kit.PALETTE.background, color=kit.PALETTE.foreground, font_family=kit.SANS,
         padding=(36, 44), gap=26),
    rule(".channel", flex_grow=1, flex_basis=0, padding=24, gap=16, border_radius=16, background=kit.PALETTE.cell,
         align_items="center", variables=dict(lit=kit.PALETTE.cool), transition="background 200ms"),
    rule(".channel.loud", background="#3a2a20", variables=dict(lit=kit.PALETTE.warm)),
    rule(".dial", width=150, height=150, align_items="center", justify_content="center", color=var("lit")),
    rule(".name", font_size=13, color=kit.PALETTE.ash),
    rule(".figure", font_size=30, font_weight=600, color=kit.PALETTE.foreground),
]


class Dial(Kind):
    """A ring open at the foot, lit as far round as its level, from 0 to 1, in the element's colour."""

    name = "dial"
    declares = PAINT | {"level"}

    def paint(self, graphics, placed):
        x, y, width, height = placed.inner
        radius = min(width, height) / 2 - 6
        graphics.no_fill()
        graphics.stroke_width(12)
        graphics.stroke_linecap("round")
        for level, ink in ((1, kit.PALETTE.rule), (placed.own["level"], placed.color)):
            graphics.stroke(ink)
            graphics.arc(x + width / 2, y + height / 2, radius, radius, radians(135), radians(135 + 270 * level))


DIAL = Dial()


def channel(name, level) -> Element:
    """A dial that follows a level, with its figure inside it and its name under it, warm while the level is loud."""
    return box(
        Element(DIAL, text(computed(lambda: f"{level():.0%}"), classes="figure"), level=level, classes="dial"),
        text(name, classes="name"),
        classes=["channel", computed(lambda: "loud" if level() >= LOUD else None)],
    )


@sketch(size=(900, 400), capture_at=1.4)
class LiveValues:
    def setup(self):
        self.levels = {name: signal(0.0) for name in CHANNELS}
        loudest = computed(lambda: max(self.levels, key=lambda name: self.levels[name]()))
        return box(
            text("Described once", font_size=30, font_weight=600, letter_spacing=-0.4),
            row((channel(name, level) for name, level in self.levels.items()), gap=18),
            text(loudest, " is the loudest.", classes="name"),
            stylesheet=STYLESHEET,
        )

    def update(self):
        for name, period in CHANNELS.items():
            self.levels[name].set(motion.sine(self.context.clock.time, 0, 1, period=period))
