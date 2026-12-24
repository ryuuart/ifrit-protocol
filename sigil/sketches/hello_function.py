"""A moving circle and a greeting, as a function: its body runs once, and only the circle is drawn in every frame.

EDIT THESE FIRST
  COLOR — the circle's fill.
  SPEED — how quickly it moves; zero holds it still.
  The texts hello() returns — your greeting.
"""

from math import sin

from sigil import Graphics, kit, sketch, use_time
from sigil.elements import box, canvas, text

COLOR = "#efb87e"
SPEED = 1.2


@sketch(size=(640, 420), capture_at=1.0)
def hello():
    time = use_time()

    def swing(pen: Graphics):
        pen.no_stroke()
        pen.fill(COLOR)
        pen.circle(pen.width / 2 + 140 * sin(time() * SPEED), pen.height / 2, 38)

    return box(
        text("Hello, Python.", font_size=30, font_weight=600, letter_spacing=-0.4),
        text("A little code. Something moving.", font_size=13, color=kit.PALETTE.ash),
        canvas(swing, flex_grow=1),
        text("Edit COLOR or SPEED, then save.", font_size=11, color=kit.PALETTE.ash),
        background=kit.PALETTE.background, color=kit.PALETTE.foreground, font_family=kit.SANS,
        padding=40, gap=8,
    )
