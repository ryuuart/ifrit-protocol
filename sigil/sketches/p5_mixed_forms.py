"""Balls adrift on a noise field, over a ground that is never cleared, with a line of type and a card.

Each frame lays a little of the ground over the frame before, so every
ball drags a trail. The balls and the line are the pen's, and the card is
an element beside them that counts the frames. The tree says what type
the line and the card are set in, and the card says only its sizes.

EDIT THESE FIRST
  COUNT — how many balls drift on the noise field.
  DRIFT — how fast the field moves them.
  TYPE — what the line and the card are set in.
"""

import numpy as np

from sigil import Gradient, Path, sketch
from sigil.compositor import previous, solid, stack
from sigil.elements import Tree, box, canvas, text

COUNT = 24
DRIFT = 0.35
TYPE = {"font_family": "Helvetica, sans-serif", "font_size": 26, "letter_spacing": 1.5}

GROUND = "rgb(12 14 24)"
# Lit from above and to the left of each ball's middle.
SHADE = Gradient.radial(-6, -6, 26, [((1.0, 0.85, 0.6), 0), ((0.75, 0.25, 0.35), 1)])


def corner(x, y):
    """A number from 0 to 1 by chance for each whole place of two arrays, always the same one."""
    mixed = (x.astype(np.int64) * 374761393 + y.astype(np.int64) * 668265263).astype(np.uint32)
    mixed = (mixed ^ (mixed >> 13)) * np.uint32(1274126177)
    return ((mixed ^ (mixed >> 16)) & 0xFFFFFF) / 2**24


def noise(x, y):
    """Smooth noise in the plane, from 0 to 1 and mostly near the middle: four octaves, each half the last."""
    x, y = np.broadcast_arrays(x, y)
    total = 0
    for octave in range(4):
        across, down = x * 2**octave, y * 2**octave
        column, row = np.floor(across), np.floor(down)
        right, below = (0.5 - 0.5 * np.cos(np.pi * part) for part in (across - column, down - row))
        upper = corner(column, row) * (1 - right) + corner(column + 1, row) * right
        lower = corner(column, row + 1) * (1 - right) + corner(column + 1, row + 1) * right
        total += (upper * (1 - below) + lower * below) / 2 ** (octave + 1)
    return total


@sketch(size=(720, 480), capture_at=2.5, tags=("Drawing/Primitives",))
class P5MixedForms:
    def setup(self):
        self.tree = Tree(*self.context.size, color="white", **TYPE)

    def loop(self, graphics):
        time = self.context.clock.time * DRIFT
        index = np.arange(COUNT)
        places = np.stack([noise(index * 0.37, time) * graphics.width,
                           noise(time, index * 0.53 + 9) * graphics.height], axis=1)
        graphics.no_stroke()
        graphics.fill(SHADE)
        graphics.instances(Path.circle(0, 0, 22), places)
        graphics.fill("white")
        graphics.text_align("center", "middle")
        graphics.text("set by the tree, drawn by a pen", graphics.width / 2, 60)

    def draw(self):
        self.tree.render([
            canvas(self.loop, position="absolute", inset=0),
            box(text("a card the tree keeps"),
                text(f"frame {self.context.clock.frame_count + 1}", font_size=12),
                position="absolute", left=210, top=360, width=300, height=80, padding=14, gap=4,
                border_radius=12, background=(0.16, 0.20, 0.34, 0.92), font_size=15),
        ])
        return stack(solid(GROUND), previous().faded(40 / 255, GROUND), self.tree)
