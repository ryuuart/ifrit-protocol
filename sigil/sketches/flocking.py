"""One flock at three balances: separation, alignment and cohesion as one force.

A bird steers away from the birds too close to it, along with those
nearby and towards the middle of them. The three weights are ratios, and
the shape of a flock is those ratios: each panel flies the same birds
from the same places under a different balance. A bird also cruises,
pushed along its own heading against a drag, which holds it near one
speed. The trails are each panel's last frame under a thin wash of its
ground.

EDIT THESE FIRST
  BIRDS — how many birds each panel flies.
  REACH — how far a bird looks for others, in units.
  CRUISE — the push along the heading; the speed is CRUISE / DRAG.
  STEERING — how hard the three steerings pull together.
  BALANCES — each panel's three weights.
"""

import math

import numpy as np

from sigil import Graphics, kit, physics, sketch
from sigil.compositor import layer, previous, shader, stack
from sigil.elements import Tree, image

WIDTH, HEIGHT = 360, 340  # each panel's size, in units
BIRDS, REACH, CRUISE, STEERING, DRAG = 60, 46, 90, 4, 1.2
MARGIN = 12  # how far past an edge a bird flies before it comes in at the opposite one
GROUND = "rgb(8 9 14)"
WASH = 14 / 255  # how much of the ground is laid over the trails each frame

#: Each channel goes a share of the way to the ground, and by one 8-bit step at least, so no trail stops short of it.
FADE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let last = sample(input0, uv);
    return max(min(mix(last, params.ground, params.wash), last - 1.0 / 255.0), params.ground);
}
"""

BALANCES = [
    ("SEPARATION LEADS", (3, 0.4, 0.2), "hsl(196 100% 69%)",
     "Birds keep their distance and drift as a loose, even scatter."),
    ("ALIGNMENT LEADS", (2, 1.6, 0.6), "hsl(38 100% 69%)",
     "Neighbours agree on a heading, and the panel fills with parallel streams."),
    ("COHESION LEADS", (0.6, 1.0, 2.4), "hsl(340 100% 69%)", "Birds gather into knots that wheel and merge."),
]


def boids(weights, reach, strength):
    """The three steerings as one push, each a distance and a mean over the birds within reach."""
    separation, alignment, cohesion = weights

    def steer(positions, velocities):
        bird, other = physics.neighbors(positions, reach)
        share = 1 / np.maximum(np.bincount(bird, minlength=len(positions)), 1)[:, None]

        def mean(rows):
            return share * np.column_stack([np.bincount(bird, axis, len(positions)) for axis in rows.T])

        offset = positions[other] - positions[bird]
        distance = np.maximum(np.linalg.norm(offset, axis=1, keepdims=True), 1e-6)
        away = mean(-offset * (reach - distance) * reach / distance**2)
        turn = mean(velocities[other] - velocities[bird])
        pace = np.maximum(np.linalg.norm(velocities, axis=1), np.linalg.norm(velocities + turn, axis=1))
        along = turn * reach / np.maximum(pace, 1e-6)[:, None]
        return strength * (separation * away + alignment * along + cohesion * mean(offset))

    return steer


def cruise(positions, velocities):
    """A push along each bird's own heading."""
    return CRUISE * velocities / np.maximum(np.linalg.norm(velocities, axis=1, keepdims=True), 1e-6)


class Flight:
    """One panel's birds, and the drawing of them."""

    def __init__(self, weights, color):
        self.birds = physics.Points(time_step=1 / 60)
        self.birds.emit(physics.Emitter(at=((0, WIDTH), (0, HEIGHT)), speed=60, life=math.inf), BIRDS)
        self.force = boids(weights, REACH, STEERING)
        self.color = color
        self.darts = Graphics(WIDTH, HEIGHT)

    def advance(self, seconds):
        self.birds.advance(seconds, self.force, cruise, physics.drag(DRAG))
        self.birds.positions = (self.birds.positions + MARGIN) % (WIDTH + 2 * MARGIN, HEIGHT + 2 * MARGIN) - MARGIN

    def picture(self):
        darts = self.darts
        darts.clear()
        darts.no_stroke()
        darts.fill(self.color)
        for (x, y), (across, down) in zip(self.birds.positions, self.birds.velocities):
            with darts.state():
                darts.translate(x, y)
                darts.rotate(math.atan2(down, across))
                darts.triangle(7, 0, -5, -3.5, -5, 3.5)
        return stack(shader(FADE, previous(), ground=GROUND, wash=WASH), darts).keyed(self.color)


@sketch(size=(1240, 620), capture_at=6.0)
class Flocking:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)
        self.flights = [Flight(weights, color) for _, weights, color, _ in BALANCES]

    def update(self):
        for flight in self.flights:
            flight.advance(self.context.clock.delta)

    def draw(self):
        self.tree.render(kit.stage(
            kit.comparison(
                (kit.figure(image(flight.picture(), width=WIDTH, height=HEIGHT), label=label,
                            code="{%s, %s, %s}" % weights, caption=caption)
                 for flight, (label, weights, _, caption) in zip(self.flights, BALANCES)),
                width=3 * WIDTH + 2 * 40, gap=40,
            ),
            title="Flocking",
            subtitle="Separation, alignment and cohesion as one force over one neighbourhood",
            footer="boids(weights, reach, strength) · a cruise against physics.drag() · "
                   "stepped by physics.Points at a fixed rate",
        ))
        # A still draws the frames before it only when the composition of the whole frame reads the last one,
        # and the trails, read inside the tree, need every one of them.
        return stack(self.tree, layer(previous(), opacity=0))
