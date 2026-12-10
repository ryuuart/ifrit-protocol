"""A mark on nothing, for whoever composites it: a turning ring over a transparent frame.

The sketch draws no ground, so the pixels it does not draw on carry
no colour and no coverage. Another program can lay the whole frame over
its own scene and see that scene through it; a still of it is a 640 by
360 picture with an alpha channel.

EDIT THESE FIRST
  INK — what the mark is drawn in.
  TURN — seconds for one turn of the ring.
  TICKS — how many marks go round it.
"""

from math import tau

from sigil import sketch

INK = "#f5d66e"
TURN = 6.0
TICKS = 24
RADIUS = 84


@sketch(size=(640, 360), capture_at=1.5)
class AlphaGround:
    def draw(self):
        canvas = self.context.canvas
        time = self.context.clock.time
        cx = canvas.width / 2
        cy = canvas.height / 2

        canvas.no_stroke()
        canvas.fill(INK)
        canvas.circle(cx, cy, 26)

        canvas.no_fill()
        canvas.stroke(INK)
        canvas.stroke_weight(2)
        with canvas.state():
            canvas.translate(cx, cy)
            canvas.rotate(time / TURN * tau)
            for tick in range(TICKS):
                # A long mark every sixth, so the turn reads at a glance.
                length = 18 if tick % 6 == 0 else 8
                canvas.line(RADIUS - length, 0, RADIUS, 0)
                canvas.rotate(tau / TICKS)

        canvas.stroke_weight(1)
        canvas.line(cx - RADIUS, cy + RADIUS + 24, cx + RADIUS, cy + RADIUS + 24)
