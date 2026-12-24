"""A comet that leaves light behind it: the compositor's blur, shader and feedback.

The canvas holds only the comet's head. Everything else is composition:
the frame before is faded and laid back down, the head is blurred and
added as a glow, and a shader bends the whole frame a little.

EDIT THESE FIRST
  FADE — how much of the last frame survives into this one.
  GLOW — the blur of the halo, in units.
  BEND — how far the shader pushes the picture.
"""

from math import cos, sin

from sigil import sketch
from sigil.compositor import layer, previous, shader, solid, stack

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
    def draw(self):
        head = self.context.canvas
        time = self.context.clock.time
        x = head.width / 2 + 220 * cos(time * 1.7)
        y = head.height / 2 + 110 * sin(time * 2.3)
        head.no_stroke()
        head.fill("#ffd9a0")
        head.circle(x, y, 22)
        head.fill("#8bd0bd")
        head.circle(head.width - x, head.height - y, 12)

        trail = stack(
            solid("#0b0e14"),
            layer(previous(), opacity=FADE),
            layer(head, blur=GLOW, blend_mode="plus-lighter", opacity=0.8),
            head,
        )
        return shader(LENS, trail, bend=BEND)
