"""A flock, a fountain and a hanging cloth: one body of points under three sets of forces.

Each is points a sketch holds and moves on in ``update``, on a step of
their own, so a still at a moment is the same picture at any frame rate.
The birds and the threads are each drawn as one path, and the drops as
one for each colour.

EDIT THESE FIRST
  FLOCK — how the birds weigh keeping apart, heading alike and staying together.
  MOUTH — where the drops are born, how many a second, how fast and for how long.
  WIND — how hard the cloth is blown, and how large the gusts are.
"""

import math

import numpy as np

from sigil import Path, kit, physics, sketch
from sigil.elements import Tree

PALETTE = kit.PALETTE
WIDTH, HEIGHT = 360, 420  # each panel's size, in units

FLOCK = physics.flock(separation=1.5, alignment=1, cohesion=0.8, radius=50)
MOUTH = physics.Emitter(at=((174, 186), 400), rate=500, angle=(-1.75, -1.39), speed=(480, 740), life=(1, 2))
WIND = physics.wind(150, frequency=0.004)


def lines(ends: np.ndarray) -> Path:
    """One path of separate lines from an array of ``(x0, y0, x1, y1)``."""
    return Path.from_svg("M%.2f %.2fL%.2f %.2f" * len(ends) % tuple(ends.ravel().tolist()))


@sketch(size=(1200, 700), capture_at=6.0)
class Flock:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=kit.SHEET)
        self.birds = physics.Points()
        self.birds.emit(physics.Emitter(at=((0, WIDTH), (0, HEIGHT)), speed=120, life=math.inf), 240)
        self.drops = physics.Points()
        self.cloth = physics.cloth(60, 50, 240, 260, columns=25, rows=27, pins=(0, 8, 16, 24))

    def update(self):
        delta = self.context.clock.delta
        self.birds.advance(delta, FLOCK)
        self.birds.positions %= (WIDTH, HEIGHT)  # out at one side and in at the other
        self.drops.advance(delta, physics.gravity(620), physics.drag(0.3), emitters=[MOUTH])
        self.cloth.advance(delta, physics.gravity(400), physics.drag(1), self.gust)

    def gust(self, positions, velocities):
        """The wind, drifting to the right."""
        return WIND(positions - (120 * self.cloth.time, 0), velocities)

    def flock(self, graphics):
        graphics.no_stroke()
        graphics.fill(PALETTE.cool)
        way = self.birds.velocities / np.linalg.norm(self.birds.velocities, axis=1, keepdims=True)
        side = way[:, ::-1] * (-1, 1)
        corners = np.concatenate([self.birds.positions + ahead * way + across * side
                                  for ahead, across in ((7, 0), (-5, 3.5), (-5, -3.5))], axis=1)
        graphics.path(Path.from_svg("M%.2f %.2fL%.2f %.2fL%.2f %.2fZ" * len(way) % tuple(corners.ravel().tolist())))

    def fountain(self, graphics):
        graphics.no_fill()
        graphics.stroke_cap("round")
        # A drop is a line as long as it moves in a fiftieth of a second.
        ends = np.concatenate([self.drops.positions, self.drops.positions - self.drops.velocities / 50], axis=1)
        for index, color in enumerate((PALETTE.figure, PALETTE.warm, PALETTE.rose)):
            of_age = (self.drops.progress * 3).astype(int) == index
            graphics.stroke(color)
            graphics.stroke_weight(2.5 - 0.6 * index)
            graphics.path(lines(ends[of_age]))

    def hanging(self, graphics):
        graphics.no_fill()
        graphics.stroke(PALETTE.sky)
        graphics.path(lines(self.cloth.positions[self.cloth.links]))
        graphics.no_stroke()
        graphics.fill(PALETTE.ink)
        for x, y in self.cloth.positions[self.cloth.pinned]:
            graphics.circle(x, y, 7)

    def draw(self):
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(kit.well(self.flock, height=HEIGHT), label="A flock", code="flock(separation=1.5, ...)",
                           caption=f"{len(self.birds)} birds, each looking 50 units about it."),
                kit.figure(kit.well(self.fountain, height=HEIGHT), label="A fountain", code="Emitter(rate=500, ...)",
                           caption=f"{len(self.drops)} drops alive, coloured by how much of their life is gone."),
                kit.figure(kit.well(self.hanging, height=HEIGHT), label="A cloth", code="cloth(columns=25, rows=27)",
                           caption=f"{len(self.cloth.links)} links, held at four points in a wind that drifts."),
            ),
            title="Points under forces",
            subtitle="One body of points, stepped on a fixed step from a seed",
            footer="physics.Points, flock, wind, gravity, drag, Emitter and cloth",
        ))
        return self.tree
