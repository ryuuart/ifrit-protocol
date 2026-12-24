"""A moving circle and a greeting: a first sketch to edit and save.

EDIT THESE FIRST
  COLOR — the circle's fill.
  SPEED — how quickly it moves; zero holds it still.
  The text inside draw() — your greeting.
"""

from math import sin

from sigil import kit, sketch

COLOR = "#efb87e"
SPEED = 1.2


@sketch(size=(640, 420), capture_at=1.0)
class Hello:
    def draw(self):
        canvas = self.context.canvas
        canvas.clear(kit.PALETTE.background)
        canvas.no_stroke()
        canvas.fill(kit.PALETTE.foreground)
        canvas.text_font(kit.SANS, 30)
        canvas.text_style(font_weight=600, letter_spacing=-0.4)
        canvas.text("Hello, Python.", 40, 82)

        canvas.fill(kit.PALETTE.ash)
        canvas.text_font(kit.SANS, 13)
        canvas.text_style(font_weight=400, letter_spacing=0)
        canvas.text("A little code. Something moving.", 42, 114)

        canvas.fill(COLOR)
        canvas.circle(canvas.width / 2 + 140 * sin(self.context.clock.time * SPEED), 245, 76)

        canvas.fill(kit.PALETTE.ash)
        canvas.text_size(11)
        canvas.text("Edit COLOR or SPEED, then save.", 42, 380)
