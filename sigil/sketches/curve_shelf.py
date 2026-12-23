"""Ten parametric curves, one to a cell, grouped by the rule that makes them.

Each is a curve traced by a parameter, in a unit frame centred on its
cell, x and y from -1 to 1, and scaled onto the cell's room, so an
amplitude means the same thing in every one. Read the pairs. A rose of an
odd k has k petals and of an even k has 2k. The spirals differ in whether
the spacing or the angle is constant, and the trochoids in whether the
circle rolls outside the fixed one or inside it. Nothing moves.

EDIT THESE FIRST
  The numbers in each cell — a and b of the Lissajous figures and the
  harmonograph, k of the roses, the radii of the trochoids.
  WEIGHT — the width every curve is drawn at.
"""

from cmath import rect
from math import cos, exp, radians, sin, tau

from sigil import Path, kit, sketch
from sigil.elements import Tree, row, rule, text
from sigil.shapes import spiral

WEIGHT = 1.5

PALETTE = kit.PALETTE
SHEET = [
    kit.PLAIN_SHEET,
    rule(".header", gap=8),
    rule(".content", gap=24),
    rule(".figure", gap=7),
    rule(".well", height=190),
]


def traced(at, turns=1, samples=1440) -> Path:
    """The line through ``at(t)``, a point of the unit frame as a complex number, for ``turns`` of t."""
    points = [at(tau * turns * index / samples) for index in range(samples + 1)]
    return Path.polygon([(point.real, point.imag) for point in points], closed=False)


def lissajous(a, b, phase) -> Path:
    return traced(lambda t: complex(sin(a * t + radians(phase)), sin(b * t)))


def harmonograph(a, b, damping, precession, turns) -> Path:
    """Two pendulums dying away over a table that turns."""
    return traced(lambda t: rect(exp(-damping * t), precession * t) * complex(sin(a * t), sin(b * t)), turns, 2000)


def rose(k) -> Path:
    """The petals once over: an odd k has drawn them all by half a turn."""
    return traced(lambda t: rect(cos(k * t), t), turns=0.5 if k % 2 else 1)


def trochoid(fixed, rolling, pen, turns, inside=False) -> Path:
    """The path of a pen on a circle that rolls round a fixed one, scaled to fill the frame."""
    way = -1 if inside else 1
    reach = fixed + way * rolling
    return traced(lambda t: (rect(reach, t) - way * rect(pen, way * reach / rolling * t)) / (reach + pen), turns)


def cell(label, code, caption, curve, inset=12):
    """A curve scaled from the unit frame onto its well, under its name and over the rule it shows."""
    def draw(graphics):
        across, down = graphics.width / 2, graphics.height / 2
        graphics.no_fill()
        graphics.stroke(PALETTE.figure)
        graphics.stroke_weight(WEIGHT)
        graphics.path(curve.transformed([across, 0, 0, down, across, down]))

    return kit.figure(kit.well(draw, padding=inset), label=label, code=code, caption=caption)


@sketch(size=(1100, 1150), capture_at=0.05, tags=("Geometry/Paths",))
class CurveShelf:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)
        self.sheet = kit.stage(
            kit.section("01  COUPLE OSCILLATORS", kit.comparison(
                cell("SUM TWO ORBITS", 'parametric("epicycle", f)',
                     "the KEYED escape hatch — your callable, comparable by name",
                     traced(lambda t: rect(0.62, t) + rect(0.34, 7 * t))),
                cell("FREQUENCY 3 : 2", "lissajous(3, 2, 90)", "x = sin(a·t + δ), y = sin(b·t)", lissajous(3, 2, 90)),
                cell("FREQUENCY 5 : 4", "lissajous(5, 4, 45)", "the ratio picks the family, δ the phase",
                     lissajous(5, 4, 45)),
                cell("ADD DAMPING", "harmonograph(3,2,0,.06,5)",
                     "amplitudes DECAY, so a real pendulum figure spirals in",
                     harmonograph(3, 2, damping=0.06, precession=5, turns=9), inset=32),
            ), note="Frequency and phase describe the path"),
            row(
                kit.section("02  COUNT THE PETALS", kit.comparison(
                    cell("ODD FREQUENCY", "rose(5)", "r = cos(k·θ) · odd k gives k petals", rose(5)),
                    cell("EVEN FREQUENCY", "rose(4)", "…and EVEN k gives 2k, which is the rule about this family",
                         rose(4)),
                ), width=500),
                kit.section("03  GROW THE RADIUS", kit.comparison(
                    cell("EVEN SPACING", "spiral(4)", "Archimedean — even spacing: a clock spring",
                         spiral(4, start=0)),
                    cell("CONSTANT ANGLE", "spiral(4, true, 0.34)", "logarithmic — a constant angle: a nautilus",
                         spiral(4, start=0, growth=exp(0.34 * tau))),
                ), width=500),
                gap=20,
            ),
            row(
                kit.section("04  ROLL A CIRCLE", kit.comparison(
                    cell("OUTSIDE", "trochoid(5, 3, 5, false, 3)",
                         "an EPItrochoid: the rolling circle runs outside the fixed one", trochoid(5, 3, 5, turns=3)),
                    cell("INSIDE", "trochoid(5, 3, 5, true, 3)",
                         "…and the same three numbers with it running inside", trochoid(5, 3, 5, turns=3, inside=True)),
                ), width=500),
                kit.section(
                    "ONE UNIT FRAME",
                    text("Every drawing is evaluated in its own unit frame. Its display box changes the scale, "
                         "not the mathematical curve.", classes="caption"),
                    text("Compare the two roses, the two spirals and the two trochoids within their pairs: "
                         "each pair changes one defining rule.", classes="caption"),
                    width=360, gap=18,
                ),
                gap=20,
            ),
            title="A small atlas of curves",
            subtitle="Ten constructions, grouped by the rule that makes them.",
            footer="The same stroke and the same display extent keep the differences in geometry visible.",
            ruled=True,
        )

    def draw(self):
        self.tree.render(self.sheet)
        return self.tree
