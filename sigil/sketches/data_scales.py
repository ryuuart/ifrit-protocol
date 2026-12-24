"""Eleven ways a scale carries a value, each drawn as its own curve, bands or dots.

A scale of numbers is a curve: what goes in runs along the bottom, on an
even axis, and what comes out runs upward from 0 to 1. A scale of
categories has nothing along the bottom but the categories, so it is
drawn as where it puts them: a band where each has a width, a dot where
it has only a place.

EDIT THESE FIRST
  CONTINUOUS, CATEGORIES — the scales, each with its title and its remark.
  CUTS — where the threshold scale goes up a level.
"""

from bisect import bisect

from sigil import kit, scales, sketch
from sigil.elements import Tree, rule
from sigil.plot import bars, dots, label, line, plot, rules

COLORS = kit.PALETTE
HUNDRED = scales.linear((0, 100))
CUTS = (15, 40, 80)


def quantize(value: float) -> float:
    """The five levels of equal bands of 0 to 100."""
    return min(value // 20, 4) / 4


def threshold(value: float) -> float:
    """The level a value has reached: how many of the cuts it is at or past."""
    return bisect(CUTS, value) / len(CUTS)


# What each is called, what it does, the axis its values run along, and the scale: value in, 0 to 1 out.
CONTINUOUS = [
    ("Linear", "Equal changes travel equal distances.", HUNDRED, HUNDRED),
    ("Log", "Multiplication becomes equal spacing.", scales.linear((1, 1000)), scales.log((1, 1000))),
    ("Power", "An exponent reshapes the response.", HUNDRED, scales.power((0, 100), exponent=2)),
    ("Square root", "Use radius to represent an area.", HUNDRED, scales.power((0, 100), exponent=0.5)),
    ("Symmetric log", "A logarithmic response through zero.", scales.linear((-100, 100)),
     scales.symlog((-100, 100), constant=5)),
    ("Time", "Seconds map onto readable clock ticks.", scales.time((0, 120)), scales.time((0, 120))),
    ("Quantize", "Equal input bands select five levels.", HUNDRED, quantize),
    ("Threshold", "Explicit boundaries select four levels.", HUNDRED, threshold),
]

# What each is called, what it does, the scale of the five, and what stands at each.
CATEGORIES = [
    ("Ordinal", "First and last marks pin the endpoints.", scales.point(range(5), padding=0),
     dots([0.5] * 5, radius=7, fill=COLORS.figure)),
    ("Band", "Each category owns space and a gap.", scales.band(range(5), padding_inner=0.18, padding_outer=0.2),
     bars([0.74] * 5, base=0.28, fill=COLORS.figure)),
    ("Point", "Categories own positions, without width.", scales.point(range(5), padding=0.5),
     dots([0.5] * 5, radius=7, fill=COLORS.figure)),
]


def mapping(title, remark, along, drawn):
    """One scale over its rules, the numbers hung under the field so every field is the same size."""
    return kit.figure(
        kit.well(plot(
            rules(y=(0, 0.25, 0.5, 0.75, 1), stroke=COLORS.rule),
            (label(f"{tick:g}", tick, 0, text_baseline="top", offset=(0, 3), color=COLORS.ash)
             for tick in along.ticks(5)),
            drawn,
            x=along, y=(0, 1), height=114, font_size=11, letter_spacing=0.5,
        ), width=336, height=158, padding=(16, 24)),
        label=title, caption=remark, gap=7,
    )


@sketch(size=(1100, 980), capture_at=0.05, tags=("Data/Scales",))
class DataScales:
    def setup(self):
        curves = [(title, remark, along, line(scale, stroke=COLORS.figure, stroke_width=2.5, samples=256))
                  for title, remark, along, scale in CONTINUOUS]
        self.tree = Tree(*self.context.size, stylesheet=[
            kit.stylesheet(spacious=False, plain=True), rule(".header", margin_bottom=18),
            rule(".footer", margin_top=18)])
        self.sheet = kit.stage(
            kit.comparison(
                (mapping(*each) for each in [*curves, *CATEGORIES]),
                grid_auto_flow="row", grid_template_columns="repeat(3, 1fr)", gap=16,
            ),
            title="DATA INTO MOTION AND MARKS",
            subtitle="One mapping value · eleven transforms · reusable properties",
            footer="Curves: input along the bottom, normalized output upward. Category labels are indices.",
        )

    def draw(self):
        self.tree.render(self.sheet)
        return self.tree
