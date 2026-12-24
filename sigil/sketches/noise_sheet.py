"""Coherent noise against chance: a curve, a map and a walk.

Both are seeded numbers, and the difference between them is what
neighbours do. A random draw owes nothing to the draw beside it; noise is
built so that near places answer near numbers, which is what makes it
read as terrain or cloud and not as static. The curve drifts across a
line of random heights that are drawn again three times a second, the map
is one fill, and the walk grows a step at a time until it begins again.

EDIT THESE FIRST
  STEP — how far one step of the walk goes.
  MAP  — the noise over a plane.
"""

import math

import numpy

from sigil import fills, kit, motion, sketch
from sigil.color import mix
from sigil.elements import Tree, rule

WIDTH, HEIGHT = 360, 340
STEP = 10
STEPS = 660
WAYS = [(STEP, 0), (-STEP, 0), (0, STEP), (0, -STEP)]
MAP = fills.turbulence("black", "white", type="fractalNoise", base_frequency=0.012, num_octaves=4)

GROUND, NOISE, CHANCE = "#0a0b0f", kit.PALETTE.figure, "#5a8ce6"
NEAR, FAR = kit.PALETTE.figure, "#5a5046"

STYLESHEET = [
    kit.STYLESHEET,
    rule(":root", line_height=1.2),
    rule(".header", padding_bottom=12, margin_bottom=13, border_width=(0, 0, 1, 0), border_color=kit.PALETTE.rule),
    rule(".footer", padding_top=12, margin_top=13, border_width=(1, 0, 0, 0), border_color=kit.PALETTE.rule),
    rule(".title", font_weight=400),
    rule(".subtitle", font_size=12),
    rule(".comparison", width=1160, gap=40),
    rule(".well", height=HEIGHT, background=GROUND, border_radius=0),
]


def walk():
    """Every step of the walk: where it stands, held inside the panel, and its colour by how near the centre that is."""
    x, y = WIDTH / 2, HEIGHT / 2
    for step in range(STEPS):
        across, down = motion.random_item(step, WAYS, seed=8)
        x = motion.clamp(x + across, STEP, WIDTH - STEP)
        y = motion.clamp(y + down, STEP, HEIGHT - STEP)
        away = math.dist((x, y), (WIDTH / 2, HEIGHT / 2)) / (HEIGHT / 2)
        yield x, y, mix(NEAR, FAR, min(away, 1), "srgb")


@sketch(size=(1240, 600), capture_at=6)
class NoiseSheet:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.walk = list(walk())

    def draw_curve(self, graphics):
        time, low, high = self.context.clock.time, 0.1 * HEIGHT, 0.9 * HEIGHT
        graphics.no_fill()
        graphics.stroke_linejoin("round")
        graphics.stroke(CHANCE)
        graphics.stroke_width(2)
        x = numpy.arange(0, WIDTH + 25, 24)
        graphics.polygon(zip(x, motion.random(x, low, high, seed=int(time * 3))), closed=False)
        graphics.stroke(NOISE)
        graphics.stroke_width(3)
        x = numpy.arange(WIDTH + 1)
        graphics.polygon(zip(x, motion.noise(x / WIDTH * 4 + time * 0.15, low, high, num_octaves=4)), closed=False)

    def draw_walk(self, graphics):
        graphics.stroke(GROUND)
        graphics.stroke_width(1)
        for x, y, color in self.walk[:60 + int(self.context.clock.time * 60 % 600)]:
            graphics.fill(color)
            graphics.circle(x, y, STEP / 2)

    def draw(self):
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(kit.well(self.draw_curve), label="A CURVE", code="motion.noise(x) · motion.random(x)",
                           caption="The noise curve drifts as one line; the random one jumps at every vertex and "
                                   "rerolls three times a second."),
                kit.figure(kit.well(background=MAP), label="A MAP",
                           code="fills.turbulence(…, num_octaves=4) · one fill",
                           caption="The same idea over a plane, evaluated per pixel by one material rather than a "
                                   "rect per cell."),
                kit.figure(kit.well(self.draw_walk), label="A WALK",
                           code="motion.random_item(step, WAYS) · one of four ways",
                           caption="Chance accumulated: no step knows the last, yet the path wanders as a whole."),
            ),
            title="Noise against chance",
            subtitle="Both are seeded numbers; what differs is what neighbours answer",
            footer="motion.noise() and fills.turbulence() are coherent; motion.random() draws are not.",
        ))
        return self.tree
