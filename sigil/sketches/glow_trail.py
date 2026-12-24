"""A comet of beads that rides a loop over a ring of posts and drags its own glow behind it.

Six hundred flakes run a loop that stands high and low by turns, red at
the comet's head and gold at its tail. They are drawn by a world of
their own, so what is done to them is done to nothing else: they are
graded until they burn, and blurred into embers. The embers are laid over
what is left of the embers of the frames before, so the long tail is in
no single frame.

EDIT THESE FIRST
  KEPT — how much of the tail each frame leaves to the next.
  HOT, EMBER — the grade of the beads where they stand, and of the glow they shed: a gain on each of red,
  green and blue, then what is added.
  GLOW — the blur that makes a glow of the beads, in units.
  FLAKES, SPAN, SPREAD — how many flakes, over how much of the loop, how far out from it.
"""

from math import cos, radians, sin, tau

import numpy as np

from sigil import curves, filters, sketch, solids
from sigil.compositor import previous, shader
from sigil.world import World, camera, instances, material, scene, shape, sheet, sun

KEPT = 0.88
HOT = dict(gain=(1.90, 1.63, 1.25), lift=(0.060, 0.052, 0.040))
EMBER = dict(gain=(0.42, 0.336, 0.218), lift=(0, 0, 0))
GLOW = 11

STATIONS = [(200, 70), (120, -50)] * 3  # By turns far out and high, and close in and low.
LOOP = curves.curve([(radius * cos(turn), height, radius * sin(turn)) for turn, (radius, height)
                     in zip(np.linspace(0, tau, len(STATIONS), endpoint=False), STATIONS)], closed=True)

FLAKE = sheet(8.9, 8.9)
FLAKES, SPAN, SPREAD = 600, 0.22, 7
TAIL, HEAD = np.array([1, 0.562, 0.129]), np.array([1, 0.302, 0.054])
LAP = 1 / 0.42  # Seconds round the loop.

POST = solids.superellipsoid((8, 40, 8), 6, columns=10, rows=6)
SET = [
    sheet(760, 760, at=(0, -120, 0), rotate=(radians(-90), 0, 0), material=material((0.09, 0.10, 0.13))),
    [shape(POST, at=(190 * cos(turn), -84, 190 * sin(turn)), rotate=(0, turn, 0), material=material((0.34, 0.37, 0.46)))
     for turn in np.linspace(0, tau, 16, endpoint=False)],
]

EYE = (0, 250, 560)
VIEW = [camera(EYE, (0, -30, 0), fov=radians(42)), sun((-0.4, -0.85, -0.35), color=(0.95, 0.96, 1), illuminance=2.3)]
# At this exposure a light that delivers 1 shows a white matte surface at one part in pi of white.
SEEN = dict(ambient=0.07, exposure=998, tonemap="reinhard-luminance")

# A world's picture holds colours as a screen shows them, and glows add up as light. These go from one to the
# other and back, through the same curve as the tonemap the worlds are seen by.
LIGHT = """
const LUMINANCE = vec3<f32>(0.2126, 0.7152, 0.0722);

fn light(shown: vec3<f32>) -> vec3<f32> {
    let linear = select(pow((shown + 0.055) / 1.055, vec3<f32>(2.4)), shown / 12.92, shown <= vec3<f32>(0.04045));
    return linear / (1.0 - min(dot(linear, LUMINANCE), 0.9999));
}

fn shown(light: vec3<f32>) -> vec3<f32> {
    let linear = light / (1.0 + dot(light, LUMINANCE));
    return select(1.055 * pow(linear, vec3<f32>(1.0 / 2.4)) - 0.055, linear * 12.92, linear <= vec3<f32>(0.0031308));
}

fn graded(beads: vec4<f32>) -> vec3<f32> {
    let color = beads.rgb / max(beads.a, 0.0001);
    return light(clamp(color * params.gain + params.lift, vec3<f32>(0.0), vec3<f32>(1.0)));
}
"""

# The tail loses a level a frame at the least, or its last few would be rounded back and never fade.
TRAIL = LIGHT + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let glow = sample(input0, uv);
    let before = sample(input1, uv).rgb;
    let left = max(min(shown(light(before) * params.kept), before - 1.0 / 255.0), vec3<f32>(0.0));
    return vec4<f32>(shown(light(left) + graded(glow) * glow.a), 1.0);
}
"""

PICTURE = LIGHT + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let beads = sample(input1, uv);
    let lit = mix(light(sample(input0, uv).rgb), graded(beads), beads.a);
    return vec4<f32>(shown(lit + light(sample(input2, uv).rgb)), 1.0);
}
"""


@sketch(size=(640, 440), capture_at=1.3)
class GlowTrail:
    def setup(self):
        # Seen from the eye no post stands before the loop, so the beads are drawn apart and laid over the posts.
        self.posts, self.beads = World(*self.context.size), World(*self.context.size)
        self.posts.render(scene(SET, VIEW, background=(0.03, 0.035, 0.05), **SEEN))
        # Each flake keeps its place about the loop, its size and its colour all the way round.
        chance = np.random.default_rng(1)
        angle, out = chance.uniform(0, tau, FLAKES), SPREAD * np.sqrt(chance.uniform(0, 1, FLAKES))
        self.upward, self.sideways = (out * np.sin(angle))[:, None], (out * np.cos(angle))[:, None]
        self.sizes = chance.uniform(0.4, 1.6, FLAKES)
        self.colors = TAIL + (HEAD - TAIL) * np.linspace(0, 1, FLAKES)[:, None]

    def comet(self, time: float):
        """The flakes on the stretch of the loop the comet has reached, each facing the eye."""
        head = time / LAP % 1 * LOOP.length()
        places = curves.along(LOOP, FLAKES, start=head - SPAN * LOOP.length(), end=head)
        at, up, side = (np.array([getattr(place, name) for place in places]) for name in ("at", "up", "side"))
        at += self.upward * up + self.sideways * side
        # A flake faces along its own z: these turns about x and about y point that at the eye.
        x, y, z = (np.array(EYE) - at).T
        facing = np.column_stack([-np.arctan2(y, np.hypot(x, z)), np.arctan2(x, z), np.zeros(FLAKES)])
        return instances(FLAKE, at, rotate=facing, scale=self.sizes, color=self.colors)

    def draw(self):
        self.beads.render(scene(self.comet(self.context.clock.time), VIEW, **SEEN))
        # Made on the canvas, the trail is a picture of its own, and what it finds of the frame before is itself.
        trail = self.context.canvas
        trail.image(shader(TRAIL, filters.blur(self.beads, GLOW), previous(), kept=KEPT, **EMBER),
                    0, 0, trail.width, trail.height)
        return shader(PICTURE, self.posts, self.beads, trail, **HOT)
