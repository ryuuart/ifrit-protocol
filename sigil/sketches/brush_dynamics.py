"""Stylus dynamics: one wave drawn four times, each time by another thing a stylus feels.

Pressure widens a stroke, tilt leans and flattens its tip, the turn of the
barrel spins a thin one, and speed thins a spray. Every lane follows the
same line, so what is seen is the hand.

EDIT THESE FIRST
  wave — the line every lane follows.
  pressure, tilt, barrel, speed — a lane each: what the hand did, and what it is drawn with.
"""

from math import pi, tau

import numpy as np

from sigil import Graphics, Path, brush, shapes, sketch
from sigil.brush import Brush, Drive

PAPER, TITLE, LABEL = "rgb(248 241 224)", "rgb(37 34 30 / 88%)", "rgb(42 39 34 / 86%)"
BLUE, RED, GREEN, BROWN = (0.10, 0.28, 0.38), (0.77, 0.20, 0.14), (0.16, 0.46, 0.33), (0.55, 0.31, 0.12)

HAND = np.linspace(0, 1, 80)
SWELL = np.sin(HAND * pi)
UNEVEN = Drive("random", (0.9, 1.1))


def wave(y, along=HAND):
    return np.column_stack([180 + along * 740, y + np.sin(along * tau * 1.5) * 12])


def dots(graphics, at, size, ink, opacity):
    """A round dab of its own size and opacity at every place."""
    graphics.instances(Path.circle(0, 0, 0.5), at, scale=size,
                       fill=np.column_stack([np.tile(ink, (len(at), 1)), opacity]))


def pressure(graphics, y, chance):
    # The dabs stay two units apart however lightly the pen is pressed.
    along = np.linspace(0, 1, 372)
    pressed = 0.12 + 0.98 * np.sin(along * pi)
    at = wave(y, along) + np.column_stack([np.zeros(372), chance.uniform(-0.4, 0.4, 372)])
    dots(graphics, at, 28 * pressed * chance.uniform(0.9, 1.1, 372), BLUE,
         0.58 * (0.9 + 0.1 * pressed) * chance.uniform(0.9, 1.1, 372))


def tilt(graphics, y, chance):
    lean, toward = 0.15 + 0.85 * SWELL, (HAND - 0.5) * pi
    # A leaning pen touches the paper to the side of where it is held.
    touched = wave(y) + 15.6 * lean[:, None] * np.column_stack([np.cos(toward), np.sin(toward)])
    tip = Brush(size=24, spacing="5px", scatter=0.02, flow=0.5, roundness=0.18, follow=False, size_by=UNEVEN,
                flow_by=UNEVEN, roundness_by=Drive("tilt", (1, 2.8)),
                rotate_by=Drive("azimuth", (-pi / 2, pi / 2), over=(-pi / 2, pi / 2)))
    brush.paint(graphics, shapes.curve(touched), tip, color=RED, tilt=lean, azimuth=toward)


def barrel(graphics, y, chance):
    tip = Brush(size=25, spacing="6px", scatter=0.02, flow=0.52, roundness=0.12, follow=False, size_by=UNEVEN,
                flow_by=UNEVEN, rotate_by=Drive("twist", (0, 2 * tau), over=(0, 2 * tau)))
    brush.paint(graphics, shapes.curve(wave(y)), tip, color=GREEN, twist=(0, 2 * tau))


def speed(graphics, y, chance):
    # Quick at both ends and slow in the middle, and felt a little late.
    taken = 0.003 + 0.045 * SWELL[1:] ** 2
    felt = [0.0]
    for moved, seconds in zip(np.hypot(*np.diff(wave(y), axis=0).T), taken):
        kept = np.exp(-seconds / 0.04)
        felt.append(kept * felt[-1] + (1 - kept) * moved / seconds)
    along = np.repeat(np.linspace(0, 1, 249), 10)
    felt = np.interp(along, HAND, felt)
    haste = felt / (520 + felt)
    # The root spreads the drops evenly over the round of the spray.
    reach, bearing = 25 * np.sqrt(chance.random(2490)), chance.uniform(0, tau, 2490)
    at = wave(y, along) + reach[:, None] * np.column_stack([np.cos(bearing), np.sin(bearing)])
    dots(graphics, at, 3 * (1 - 0.82 * haste) * chance.uniform(0.72, 1.18, 2490), BROWN,
         0.32 * (1 - 0.74 * haste) * chance.uniform(0.45, 1, 2490))


@sketch(size=(1000, 760), capture_at=0.25, tags=("Drawing/Brushes",))
class BrushDynamics:
    def setup(self):
        self.sheet = graphics = Graphics(*self.context.size)
        graphics.clear(PAPER)
        graphics.no_stroke()
        graphics.text_style("Helvetica", 21)
        graphics.text_align("right", "middle")
        chance = np.random.default_rng(5)
        for y, lane in zip((170, 320, 470, 620), (pressure, tilt, barrel, speed)):
            lane(graphics, y, chance)
            graphics.fill(LABEL)
            graphics.text(lane.__name__.upper(), 145, y)
        graphics.fill(TITLE)
        graphics.text_align("center", "middle")
        graphics.text_style(font_size=30)
        graphics.text("STYLUS DYNAMICS", 500, 65)

    def draw(self):
        return self.sheet
