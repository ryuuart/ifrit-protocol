"""A comet that leaves light behind it: the compositor's blur, shader and feedback.

The pen draws only the comet's head. Everything else is composition: the
frame before is faded and laid back down, the head is blurred and added
as a glow, and a shader bends the whole frame a little.

EDIT THESE FIRST
  FADE — how much of the last frame survives into this one.
  GLOW — the blur of the halo, in units.
  BEND — how far the shader pushes the picture.
"""

from math import cos, sin

from sigil import Pen, sketch
from sigil.compositor import layer, previous, shader, solid, source, stack

FADE = 0.93
GLOW = 14
BEND = 0.004

LENS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let centred = uv - vec2<f32>(0.5, 0.5);
    let pushed = uv + centred * dot(centred, centred) * params.bend * 40.0;
    return sample(input0, pushed);
}
"""


@sketch(size=(640, 360), capture_at=2.0)
class Afterglow:
    def draw(self, pen: Pen) -> None:
        t = pen.time
        x = pen.width / 2 + 220 * cos(t * 1.7)
        y = pen.height / 2 + 110 * sin(t * 2.3)
        pen.no_stroke()
        pen.fill("#ffd9a0")
        pen.circle(x, y, 22)
        pen.fill("#8bd0bd")
        pen.circle(pen.width - x, pen.height - y, 12)

    def compose(self, ctx):
        head = source("canvas")
        trail = stack(
            solid("#0b0e14"),
            layer(previous(), opacity=FADE),
            layer(head.blurred(GLOW), blend="add", opacity=0.8),
            head,
        )
        return shader(LENS, trail, bend=BEND)
