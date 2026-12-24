"""A Gray-Scott reaction: two squares of one substance spread through another and fold into thick black outlines.

Both substances spread over a square grid. The first is fed in
everywhere; the second turns it into more of itself and is taken out. A
cell is as light as the first outweighs the second, so the reaction is
black on white, and the grid is enlarged smoothly to the frame.

EDIT THESE FIRST
  FEED, KILL — how fast the first substance is fed in and the second taken out: they decide the pattern.
  SEEDS — the squares the second substance starts in, as left, top and side, in cells.
  STEPS_PER_SECOND — how fast the reaction runs on the sketch's clock.
"""

import numpy as np

from sigil import io, sketch

CELLS = 144
SEEDS = [(56, 56, 32), (94, 30, 12)]
FEED, KILL = 0.055, 0.062
STEPS_PER_SECOND = 300


def laplacian(field):
    """How far the cells round each inner cell stand above it, those at its corners counting a quarter."""
    sides = field[1:-1, :-2] + field[1:-1, 2:] + field[:-2, 1:-1] + field[2:, 1:-1]
    corners = field[:-2, :-2] + field[:-2, 2:] + field[2:, :-2] + field[2:, 2:]
    return 0.2 * sides + 0.05 * corners - field[1:-1, 1:-1]


@sketch(size=(720, 720), capture_at=5, time_step=1 / STEPS_PER_SECOND)
class ObservableReactionDiffusion:
    def setup(self):
        self.first = np.ones((CELLS, CELLS), dtype=np.float32)
        self.second = np.zeros_like(self.first)
        for left, top, side in SEEDS:
            self.second[top:top + side, left:left + side] = 1

    def update(self):
        """One step of the reaction. The outermost cells hold what they began with."""
        first, second = self.first[1:-1, 1:-1], self.second[1:-1, 1:-1]
        eaten = first * second**2
        fed = laplacian(self.first) - eaten + FEED * (1 - first)
        grown = 0.5 * laplacian(self.second) + eaten - (FEED + KILL) * second
        first[:] = np.clip(first + fed, 0, 1)
        second[:] = np.clip(second + grown, 0, 1)

    def draw(self):
        self.context.canvas.image(io.image(self.first - self.second), 0, 0, *self.context.size)
