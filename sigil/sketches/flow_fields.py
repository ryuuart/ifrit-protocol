"""One angle field read four ways: a flow is a number at every place, taken as a heading.

Every panel reads the same field over the same rectangle. The first draws
a short line at each point of a grid, pointing where the field points,
and the second the same at thousands of places given by chance. The third
walks from a drifting grid of seeds, always along the heading, in an ink
whose colours move while the paths hold. In the fourth the field is a wind
that carries bundles of particles, and each step they take is laid like
wet pigment on a paper that is never cleared.

EDIT THESE FIRST
  FREQUENCY, SEED — the field: the size of its eddies, and which field it is.
  SAMPLES — how many lines the second panel draws.
  RIBBONS, BRISTLES — how many brush strokes enter the last panel, and how many particles travel in each.
"""

import math

import numpy as np

from sigil import Gradient, Graphics, color, kit, motion, physics, sketch
from sigil.compositor import layer, previous, shader, stack
from sigil.elements import Tree, image, rule
from sigil.fills import turbulence

WIDTH, HEIGHT = 560, 300  # each panel's size, and the rectangle the field is read over
FREQUENCY, SEED = 0.0024, 809
SAMPLES = 5200
RIBBONS, BRISTLES = 11, 9
ACROSS, DOWN = 9, 5  # the streamlines' seeds

PIGMENTS = ["#142e30", "#1f5963", "#c23324", "#d67a1a", "#5c294a"]
PAPER = turbulence("rgb(238 232 215)", "rgb(250 244 227)", type="fractalNoise", base_frequency=0.05, num_octaves=2)

#: Cyan to violet in bands that move with the clock, warmed to amber where the noise in ``input0`` runs high.
INK = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let level = sample(input0, uv).r;
    let band = 0.5 + 0.5 * sin(8.0 * uv.x + 11.0 * uv.y - params.time * 1.7);
    let cold = mix(vec3<f32>(0.18, 0.90, 0.94), vec3<f32>(0.72, 0.28, 1.0), band);
    return vec4<f32>(mix(cold, vec3<f32>(1.0, 0.68, 0.20), smoothstep(0.62, 0.92, level) * 0.62), 1.0);
}
"""

PALETTE = kit.PALETTE
STYLESHEET = [
    kit.STYLESHEET,
    rule(":root", line_height=1.2),
    rule(".title", font_weight=400),
    rule(".subtitle", font_size=12),
    rule(".header", margin_bottom=13, padding_bottom=12, border_bottom_width=1, border_color=PALETTE.rule),
    rule(".footer", margin_top=0, padding_top=12, border_top_width=1, border_color=PALETTE.rule),
    rule(".content", gap=34),
    rule(".heading", font_size=11.5, font_weight=400, font_family=kit.MONO, letter_spacing=1.4),
    rule(".comparison", gap=40),
    rule(".well", border_radius=0),
]


def simplex(x, y, seed):
    """Simplex noise at every place of two arrays, in about -1 to 1."""
    skewed = (x + y) * (math.sqrt(3) - 1) / 2
    column, row = np.floor(x + skewed), np.floor(y + skewed)
    unskew = (3 - math.sqrt(3)) / 6
    x, y = x - column + (column + row) * unskew, y - row + (column + row) * unskew
    total, first = 0, (x > y).astype(int)
    for right, down in ((0, 0), (first, 1 - first), (1, 1)):  # the three corners of the triangle a place is in
        mixed = ((column + right).astype(np.int64) * 374761393 + (row + down).astype(np.int64) * 668265263 + seed
                 ).astype(np.uint32)
        mixed = (mixed ^ (mixed >> 13)) * np.uint32(1274126177)
        pull = ((mixed ^ (mixed >> 16)) & 7) * (math.tau / 8)
        across, along = x - right + (right + down) * unskew, y - down + (right + down) * unskew
        total += np.maximum(0.5 - across**2 - along**2, 0) ** 4 * (np.cos(pull) * across + np.sin(pull) * along)
    return 99.2 * total


def flow(places):
    """The field: the way to go at each place, as rows ``(x, y)`` of length 1."""
    x, y = places.T * FREQUENCY
    heading = (simplex(x, y, SEED) + simplex(2 * x, 2 * y, SEED + 0x9E3779B9) / 2) / 1.5 * math.tau
    return np.column_stack([np.cos(heading), np.sin(heading)])


def samples(places, length, weight, ink):
    """A drawing of one line at each place, as long as ``length`` and pointing where the field points."""
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.clear("black")
    graphics.stroke(ink)
    graphics.stroke_width(weight)
    for start, end in zip(places, places + flow(places) * length):
        graphics.line(*start, *end)
    return graphics


def streamlines(graphics, time):
    """A line from each seed of a drifting grid, walked along the field, every eighth ending in a spark."""
    seed = np.arange(ACROSS * DOWN)
    x = (seed % ACROSS + 0.5 + motion.random(seed, -0.31, 0.31, seed="x")) * WIDTH / ACROSS
    y = (seed // ACROSS + 0.5 + motion.random(seed, -0.31, 0.31, seed="y")) * HEIGHT / DOWN
    walk = [np.column_stack([x + 11 * np.sin(time * 0.31 + seed * 0.73), y + 8 * np.cos(time * 0.27 + seed * 0.51)])]
    for _ in range(36):
        walk.append(walk[-1] + 5 * flow(walk[-1]))

    graphics.clear("rgb(4 7 17)")
    graphics.no_fill()
    noise = turbulence(type="fractalNoise", base_frequency=0.01375, num_octaves=4, seed=23, x=-16.4 * time)
    graphics.stroke(shader(INK, noise, time=time))
    graphics.stroke_width(3)
    graphics.stroke_linecap("round")
    graphics.stroke_linejoin("round")
    for line in np.stack(walk[:-1], axis=1):
        with graphics.layer(blend_mode="plus-lighter"):  # light over light: lines are brighter where they cross
            graphics.polygon(line.tolist(), closed=False)

    graphics.no_stroke()
    for index in seed[::8].tolist():
        size = 12 + 3 * math.sin(time * 1.6 + index)
        with graphics.state(), graphics.layer(blend_mode="plus-lighter"):
            graphics.translate(*walk[-1][index])
            graphics.fill(Gradient.radial(-0.16 * size, -0.2 * size, 0.46 * size, [
                (0, "rgb(255 255 224)"), (0.32, "rgb(77 240 255 / 0.96)"), (1, "rgb(46 20 107 / 0)")]))
            graphics.circle(0, 0, size)


class Deposit:
    """Bundles of particles in the field's wind, and the paper their steps are laid on."""

    def __init__(self):
        self.chance = np.random.default_rng(7)
        self.particles = physics.Points(np.zeros((RIBBONS * BRISTLES, 2)), time_step=1 / 60)
        self.marks = []  # the steps taken since the last frame shown
        self.wet = Graphics(WIDTH, HEIGHT)
        for ribbon in range(RIBBONS):
            self.enter(ribbon, self.chance.uniform(0, WIDTH))

    def enter(self, ribbon, x):
        """Sets a ribbon's particles side by side at ``x``, heading right."""
        chance, bristles = self.chance, slice(ribbon * BRISTLES, (ribbon + 1) * BRISTLES)
        beside = (np.arange(BRISTLES) - (BRISTLES - 1) / 2) * chance.uniform(0.9, 1.9)
        self.particles.positions[bristles] = np.column_stack(
            [x + chance.uniform(-3, 3, BRISTLES), chance.uniform(20, HEIGHT - 20) + beside])
        self.particles.velocities[bristles] = np.column_stack([chance.uniform(70, 100, BRISTLES), np.zeros(BRISTLES)])

    def advance(self, seconds):
        before = self.particles.positions.copy()
        self.particles.advance(seconds, lambda positions, velocities: 80 * flow(positions),
                               physics.gravity(0, x=70), physics.drag(1))
        # A hair is missing now and then, which is what makes a bundle a brush.
        for index in np.flatnonzero(self.chance.random(len(before)) > 0.055).tolist():
            self.marks.append((index, *before[index], *self.particles.positions[index]))
        x, y = self.particles.positions.reshape(RIBBONS, BRISTLES, 2).transpose(2, 0, 1)
        gone = (x > WIDTH + 20) | (x < -60) | (y < -40) | (y > HEIGHT + 40)
        for ribbon in np.flatnonzero(gone.all(axis=1)):
            self.enter(ribbon, -10)

    def picture(self):
        """The paper as it was with the new steps on it: a wide wet pass, and a narrow dry one over it."""
        self.wet.clear()
        self.wet.stroke_linecap("round")
        for wider, opacity in ((4.6, 0.05), (1, 0.42)):
            for index, *ends in self.marks:
                ribbon, bristle = divmod(index, BRISTLES)
                self.wet.stroke(color.with_alpha(PIGMENTS[ribbon % len(PIGMENTS)], opacity))
                self.wet.stroke_width((0.6, 1.2)[bristle % 2] * wider)
                self.wet.line(*ends)
        self.marks.clear()
        return stack(PAPER, previous(), layer(self.wet, blend_mode="multiply"))


@sketch(size=(1240, 1060), capture_at=5.2)
class FlowFields:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        grid = np.stack(np.meshgrid(np.arange(7, WIDTH, 14), np.arange(7, HEIGHT, 14)), axis=-1).reshape(-1, 2)
        self.grid = samples(grid, 14, 1, "white")
        index = np.arange(SAMPLES)
        places = np.column_stack([motion.random(index, 0, WIDTH, seed="x"), motion.random(index, 0, HEIGHT, seed="y")])
        self.scattered = samples(places, 18, 0.55, "rgb(255 255 255 / 0.745)")
        self.deposit = Deposit()

    def update(self):
        self.deposit.advance(self.context.clock.delta)

    def draw(self):
        def panel(shown, label, code, caption):
            return kit.figure(kit.well(shown, height=HEIGHT), label=label, code=code, caption=caption)

        self.tree.render(kit.stage(
            kit.section("SAMPLED", kit.comparison(
                panel(image(self.grid), "GRID SAMPLES", "graphics.line() · one a grid point",
                      "The field read where a lattice says: even, and blind between its points."),
                panel(image(self.scattered), "RANDOM SAMPLES", "motion.random(index) · five thousand places",
                      "Seeded places, so the feathering is the field's and the picture rerolls only with the seed."),
            ), note="The heading drawn where it is read"),
            kit.section("FOLLOWED", kit.comparison(
                panel(lambda graphics: streamlines(graphics, self.context.clock.time),
                      "STREAMLINES", "graphics.polygon() · stroke(shader(INK, noise))",
                      "Each line keeps stepping along the heading; the ink's noise child and clock move the colour, "
                      "not the paths."),
                panel(image(self.deposit.picture(), width=WIDTH, height=HEIGHT),
                      "PARTICLES ON A KEPT CANVAS", "physics.Points.advance() · previous()",
                      "Bundles of particles pushed by the same field, stepped at a fixed rate, each step laid on a "
                      "canvas that is never cleared."),
            ), note="The heading taken as the way to go next"),
            title="One angle field, four readings",
            subtitle="Every panel reads the same noise field over the same rectangle",
            footer="The field is one function of the places: the lines are drawn along what it answers, and the particles pushed by it.",
        ))
        # The paper keeps every frame's steps, so a still has to draw the frames before it: it does when the whole
        # frame reads the last one.
        return stack(self.tree, layer(previous(), opacity=0))
