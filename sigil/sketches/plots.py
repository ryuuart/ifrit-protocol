"""Three plots: a line over its area, bars on a scale of names, and a scatter along a logarithmic axis.

Every plot is one element that fills the box it is given: the scales come
from the data or from a domain, the axes find room for their own words,
and the colours are the kit's. The numbers are invented for the sheet.

EDIT THESE FIRST
  LEVEL — the curve of the first plot, a function of time in seconds.
  HEIGHTS — the bars, by name.
  TRIALS — the scatter: a dose, a response and how many were counted.
"""

from math import cos, exp

from sigil import kit, motion, scales, sketch
from sigil.elements import Tree
from sigil.plot import area, axis, bars, dots, label, line, plot, rules

COLORS = kit.PALETTE
HEIGHTS = {"Maidenhair": 24, "Staghorn": 45, "Boston": 54, "Rabbit's foot": 29, "Holly": 41, "Autumn": 58, "Royal": 68}
TRIALS = [{"dose": 10 ** motion.random(index, 0, 4, seed="dose"), "count": motion.random(index, 5, 80, seed="count")}
          for index in range(60)]
for index, trial in enumerate(TRIALS):
    trial["response"] = trial["dose"] ** 0.4 * 2 + motion.random(index, -4, 12, seed="response")
RADIUS = scales.power((0, 80), (0, 9), exponent=0.5)


def LEVEL(seconds: float) -> float:
    return 1 - exp(-seconds / 12) * cos(seconds / 7)


def settling():
    return plot(
        axis("x", label="time since the step"),
        axis("y", grid=True, tick_format=".0%"),
        area(LEVEL, fill=COLORS.cool + "30"),
        line(LEVEL, stroke=COLORS.cool, stroke_width=2),
        rules(y=0.9, stroke=COLORS.warm, stroke_dasharray=(4, 4)),
        label("90%", 120, 0.9, text_align="right", text_baseline="top", offset=(-8, 6), color=COLORS.warm),
        x=scales.time((0, 120)), y=(0, 1.2), height=250,
    )


def heights():
    return plot(
        axis("y", grid=True, line=False, tick_size=0, label="height, cm"),
        bars(HEIGHTS, fill=lambda named: COLORS.figure if named[1] == max(HEIGHTS.values()) else COLORS.rule,
             corner_radius=2),
        axis("x", tick_size=0),
        (label(value, name, value, text_baseline="bottom", offset=(0, -4)) for name, value in HEIGHTS.items()),
        height=230,
    )


def trials():
    return plot(
        axis("x", grid=True, label="dose, µg"),
        axis("y", grid=True, label="response"),
        dots(TRIALS, x="dose", y="response", radius=lambda trial: RADIUS(trial["count"]), fill=COLORS.sky + "b0",
             stroke=COLORS.cell),
        x=scales.log((1, 10_000)), height=230,
    )


@sketch(size=(1080, 810))
class Plots:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)
        self.sheet = kit.stage(
            kit.figure(kit.well(settling(), padding=20, align_items="stretch"), label="A line over its area",
                       code="x=scales.time((0, 120)), y=(0, 1.2)"),
            kit.comparison(
                kit.figure(kit.well(heights(), padding=20, align_items="stretch"), label="Bars on a scale of names",
                           code="bars(HEIGHTS)"),
                kit.figure(kit.well(trials(), padding=20, align_items="stretch"),
                           label="A scatter along a logarithmic axis", code="x=scales.log((1, 10_000))"),
            ),
            title="Plots", font_size=11,
        )

    def draw(self):
        self.tree.render(self.sheet)
        return self.tree
