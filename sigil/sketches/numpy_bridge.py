"""The NumPy bridge: arrays computed in NumPy and handed to the drawing whole.

Left, a sine-composed angle field read at 14,000 seeded samples: NumPy
turns the field into one array of line segments, the array is written out
as one string of path data, and a graphics strokes the whole batch as a
single path. Right, a Gray-Scott reaction stepped in NumPy once for every
step of the sketch's clock, its shade written into an RGBA array, each cell
repeated into a block of pixels so it stays a cell, and drawn as one image.

EDIT THESE FIRST
  SAMPLES, REACH — how many segments the field is read at, and how long each is.
  FEED, KILL — the reaction's two rates.
  STEPS_PER_SECOND — how fast the reaction runs on the sketch's clock: the sketch's step.
"""

from math import tau

import numpy as np

from sigil import Graphics, Path, io, kit, sketch
from sigil.page import Element, Page, canvas, column, row, text
from sigil.compositor import solid, stack

WIDTH, HEIGHT = 1280, 720
FIELD = 520  # each panel's side, in units
GROUND = "#0b0d10"
INK = "#e9ecef"
QUIET = "#88909a"

# The flow field: how many samples, and how far each segment reaches.
SAMPLES = 14_000
REACH = 20

# The reaction: a grid of cells a quarter of the panel's side, the feed and
# kill rates, and how many steps the clock takes each second, so a still at
# a moment is the same picture at any frame rate.
BLOCK = 4
CELLS = FIELD // BLOCK
FEED = np.float32(0.055)
KILL = np.float32(0.117)
STEPS_PER_SECOND = 240


def laplace(field: np.ndarray) -> np.ndarray:
    """The nine-point Laplacian of a field's interior."""
    return (
        -field[1:-1, 1:-1]
        + np.float32(0.2) * (field[1:-1, :-2] + field[1:-1, 2:] + field[:-2, 1:-1] + field[2:, 1:-1])
        + np.float32(0.05) * (field[:-2, :-2] + field[:-2, 2:] + field[2:, :-2] + field[2:, 2:])
    )


def strokes(segments: np.ndarray) -> Path:
    """One path of separate strokes from an array whose rows are x0, y0, x1, y1."""
    return Path.from_svg(("M%.2f %.2fL%.2f %.2f" * len(segments)) % tuple(segments.ravel().tolist()))


def label(content: str, size: float = 12, color: str = QUIET) -> Element:
    return text(content, font_family=kit.MONO, font_size=size, color=color, letter_spacing=1.5)


def panel(title: str, detail: str, leaf: Element) -> Element:
    return column(label(title, 12, INK), leaf, label(detail, 11), gap=10)


@sketch(size=(WIDTH, HEIGHT), capture_at=5.0, time_step=1 / STEPS_PER_SECOND)
class NumpyBridge:
    def setup(self) -> None:
        self.page = Page(WIDTH, HEIGHT)
        # The flow field's samples, seeded so every run places them alike,
        # and the segment array the field writes into: a sample, then where
        # its segment ends.
        self.samples = np.random.default_rng(0x6BCECD).random((SAMPLES, 2)) * FIELD
        self.segments = np.empty((SAMPLES, 4), dtype=np.float32)
        self.segments[:, :2] = self.samples

        # The reaction: two concentrations, two seeded squares of the second,
        # and the RGBA array the shade is written into.
        self.first = np.ones((CELLS, CELLS), dtype=np.float32)
        self.second = np.zeros_like(self.first)
        self.second[50:80, 50:80] = 1
        self.second[27:38, 85:96] = 1
        self.pixels = np.full((CELLS, CELLS, 4), 255, dtype=np.uint8)

    def update(self) -> None:
        """One step of the reaction."""
        first, second = self.first[1:-1, 1:-1], self.second[1:-1, 1:-1]
        reaction = first * second * second
        next_first = np.clip(first + laplace(self.first) - reaction + FEED * (1 - first), 0, 1)
        next_second = np.clip(second + np.float32(0.5) * laplace(self.second) + reaction - KILL * second, 0, 1)
        first[:] = next_first
        second[:] = next_second

    def draw(self):
        self.page.render(column(
            text("NUMPY IN, NATIVE OUT", font_size=30, color=INK, letter_spacing=5),
            row(
                panel(f"LINES · {SAMPLES:,} SEGMENTS · ONE PATH",
                      "an angle field evaluated as arrays every frame",
                      canvas(self.flow, width=FIELD, height=FIELD)),
                panel(f"PIXELS · {CELLS} × {CELLS} CELLS · ONE IMAGE",
                      f"Gray-Scott at {STEPS_PER_SECOND} steps a second, a block of pixels a cell",
                      canvas(self.reaction, width=FIELD, height=FIELD)),
                gap=48,
            ),
            width=WIDTH, height=HEIGHT, padding=(36, 96), gap=24, font_family=kit.SANS,
        ))
        return stack(solid(GROUND), self.page)

    def flow(self, graphics: Graphics) -> None:
        graphics.clear("#000000")
        time = self.context.clock.time
        x, y = self.samples.T
        angle = (np.sin(x * 0.01 + time * 0.22) + np.sin(y * 0.01 - time * 0.19)) * tau
        self.segments[:, 2] = x + np.cos(angle) * REACH
        self.segments[:, 3] = y + np.sin(angle) * REACH
        graphics.no_fill()
        graphics.stroke((1.0, 1.0, 1.0, 190 / 255))
        graphics.stroke_width(0.55)
        graphics.stroke_linecap("square")
        # A segment that begins inside the panel can end outside it.
        with graphics.layer(clip=Path.rect(0, 0, graphics.width, graphics.height)):
            graphics.path(strokes(self.segments))

    def reaction(self, graphics: Graphics) -> None:
        shade = np.clip((self.first - self.second) * np.float32(255), 0, 255).astype(np.uint8)
        self.pixels[:, :, :3] = shade[:, :, None]
        blocks = self.pixels.repeat(BLOCK, axis=0).repeat(BLOCK, axis=1)
        graphics.image(io.image(blocks), 0, 0, graphics.width, graphics.height)
