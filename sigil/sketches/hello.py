"""A moving circle and a greeting: a first sketch to edit and save.

EDIT THESE FIRST
  COLOR — the circle's fill.
  SPEED — how quickly it moves; zero holds it still.
  The text inside draw() — your greeting.
"""

from math import sin

from sigil import Pen, kit, sketch

COLOR = "#efb87e"
SPEED = 1.2


@sketch(size=(640, 420), capture_at=1.0, background=kit.PALETTE.ground)
def hello(pen: Pen) -> None:
    pen.no_stroke()
    pen.fill(kit.PALETTE.ink)
    pen.text_font(kit.SANS, 30)
    pen.text_style(weight=600, letter_spacing=-0.4)
    pen.text("Hello, Python.", 40, 82)

    pen.fill(kit.PALETTE.ash)
    pen.text_font(kit.SANS, 13)
    pen.text_style(weight=400, letter_spacing=0)
    pen.text("A little code. Something moving.", 42, 114)

    pen.fill(COLOR)
    pen.circle(pen.width / 2 + 140 * sin(pen.time * SPEED), 245, 76)

    pen.fill(kit.PALETTE.ash)
    pen.text_size(11)
    pen.text("Edit COLOR or SPEED, then save.", 42, 380)
