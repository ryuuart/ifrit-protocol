"""A mark on nothing, for whoever composites it: a turning ring over a transparent frame.

The sketch names no background, so the pixels it does not draw on carry
no colour and no coverage. Another program can lay the whole frame over
its own scene and see that scene through it; a still of it is a 640 by
360 picture with an alpha channel.

EDIT THESE FIRST
  INK — what the mark is drawn in.
  TURN — seconds for one turn of the ring.
  TICKS — how many marks go round it.
"""

from math import tau

from sigil import Pen, sketch

INK = "#f5d66e"
TURN = 6.0
TICKS = 24
RADIUS = 84


@sketch(size=(640, 360), background=None, capture_at=1.5)
def alpha_ground(pen: Pen) -> None:
    cx = pen.width / 2
    cy = pen.height / 2

    pen.no_stroke()
    pen.fill(INK)
    pen.circle(cx, cy, 26)

    pen.no_fill()
    pen.stroke(INK)
    pen.stroke_weight(2)
    with pen.state():
        pen.translate(cx, cy)
        pen.rotate(pen.time / TURN * tau)
        for tick in range(TICKS):
            # A long mark every sixth, so the turn reads at a glance.
            length = 18 if tick % 6 == 0 else 8
            pen.line(RADIUS - length, 0, RADIUS, 0)
            pen.rotate(tau / TICKS)

    pen.stroke_weight(1)
    pen.line(cx - RADIUS, cy + RADIUS + 24, cx + RADIUS, cy + RADIUS + 24)
