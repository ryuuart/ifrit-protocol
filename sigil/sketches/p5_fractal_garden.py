"""Six trunks that fork seven times round one centre, breathing, in ink that runs from blue to coral.

Every limb ends in two shorter ones, and how far those part and lean
follows the clock and where in the tree they stand. The ink is one
current that crosses the frame, so a limb is a window onto it. The tips
are lit in the same ink and add up where they overlap, and a small round
light sits where the trunks meet.

EDIT THESE FIRST
  TRUNKS, FORKS — how many trunks there are, and how many times each forks.
  FIRST, SHORTER — how long a trunk is, and each limb as a share of the one it grows from.
  INK — the current's two colours, and how it runs.
"""

from math import pi, sin, tau

import numpy as np

from sigil import Gradient, Graphics, Path, sketch
from sigil.compositor import shader
from sigil.fills import turbulence

TRUNKS = 6
FORKS = 7
FIRST, SHORTER = 108, 0.725

GROUND = (0.025, 0.032, 0.065)
FIBRE = turbulence("#333", "#ccc", type="fractalNoise", base_frequency=(0.0055, 0.0264), num_octaves=4)
TOOTH = turbulence("black", "white", type="fractalNoise", base_frequency=0.0576, num_octaves=3)

INK = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let current = 0.5 + 0.5 * sin(13.0 * uv.x - 9.0 * uv.y - params.time * 1.4);
    let color = mix(vec3<f32>(0.15, 0.52, 0.72), vec3<f32>(1.00, 0.48, 0.30), current);
    return vec4<f32>(min(color * (0.76 + 0.34 * sample(input0, uv).r), vec3<f32>(0.94)), 0.94);
}
"""

#: The ink once for every tip that covers a place. Each tip lets ``THROUGH`` of what is beneath it
#: show, so how much is still seen through them all says how many they are.
THROUGH = 0.75
SUMMED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return sample(input0, uv) * log(max(1.0 - sample(input1, uv).a, 0.004)) / log(params.through);
}
"""

BUD = [(0, (1.00, 0.98, 0.82)), (0.30, (1.00, 0.62, 0.30)),
       (0.72, (0.42, 0.30, 0.90, 0.92)), (1, (0.03, 0.05, 0.16, 0.12))]


def grow(center, time):
    """Each generation of limbs, the trunks first: where they start and where they end, as complex numbers."""
    lineage = np.arange(TRUNKS) + 1
    start, length = np.full(TRUNKS, center), FIRST
    angle = np.arange(TRUNKS) * tau / TRUNKS - pi / 2 + time * 0.075
    for forks in range(FORKS, -1, -1):
        end = start + length * np.exp(1j * angle)
        yield start, end
        spread = 0.40 + 0.055 * np.sin(time * 0.55 + lineage * 0.71)
        angle = angle + 0.035 * np.sin(time * 0.8 + forks * 0.9 + lineage)
        angle = np.concatenate([angle - spread, angle + spread])
        lineage = np.concatenate([lineage * 2 + 1, lineage * 2 + 2])
        start, length = np.tile(end, 2), length * SHORTER


def strokes(start, end):
    """One path of separate lines."""
    ends = np.stack([start.real, start.imag, end.real, end.imag], axis=1)
    return Path.from_svg("M%.2f %.2fL%.2f %.2f" * len(ends) % tuple(ends.ravel().tolist()))


@sketch(size=(900, 900), capture_at=0.05, tags=("Drawing/Generative",))
class P5FractalGarden:
    def setup(self):
        self.tips = Graphics(*self.context.size)

    def draw(self):
        canvas, time = self.context.canvas, self.context.clock.time
        x, y = canvas.width / 2, canvas.height / 2
        canvas.clear(GROUND)
        with canvas.layer(blend="soft-light", opacity=0.22):
            canvas.image(FIBRE, 0, 0, canvas.width, canvas.height)

        ink = shader(INK, TOOTH, time=time)
        canvas.no_fill()
        canvas.stroke(ink)
        canvas.stroke_cap("round")
        for generation, (start, end) in enumerate(grow(complex(x, y), time)):
            canvas.stroke_weight(1.35 + 0.52 * (FORKS - generation))
            canvas.path(strokes(start, end))

        self.tips.clear()
        self.tips.no_stroke()
        self.tips.fill((1, 1, 1, 1 - THROUGH))
        self.tips.instances(Path.circle(0, 0, 4 + 0.5 * sin(time * 2.1)), np.stack([end.real, end.imag], axis=1))
        with canvas.layer(blend="add"):
            canvas.image(shader(SUMMED, ink, self.tips, through=THROUGH), 0, 0, canvas.width, canvas.height)

        bud = 42 + 5 * sin(time * 1.3)
        canvas.no_stroke()
        canvas.fill(Gradient.radial(x - 0.14 * bud, y - 0.20 * bud, 0.46 * bud, BUD))
        canvas.circle(x, y, bud)
