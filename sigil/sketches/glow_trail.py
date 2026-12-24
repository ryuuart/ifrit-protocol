"""A comet of beads that rides a loop over a ring of posts and drags its own glow behind it.

Six hundred flakes run a loop that stands high and low by turns, red at
the comet's head and gold at its tail. They are drawn by a world of
their own, so what is done to them is done to nothing else: they are
graded until they burn, and blurred into embers. The embers are laid over
what is left of the embers of the frames before, so the long tail is in
no single frame, and its last few levels, too low to fall any further, stay
as the ghost of the whole loop.

EDIT THESE FIRST
  KEPT — how much of the tail each frame leaves to the next.
  HOT — the grade of the beads where they stand: a gain on each of red, green and blue, then what is added.
  EMBER — how much of the red, the green and the blue of a blurred bead each frame adds to the tail.
  GLOW — the blur that makes a glow of the beads, in units.
  FLAKES, SPAN, SPREAD — how many flakes, over how much of the loop, how far out from it.
"""

from math import cos, radians, sin, tau

import numpy as np

from sigil import curves, sketch, solids
from sigil.color import mix
from sigil.compositor import previous, shader
from sigil.world import World, camera, directional_light, instances, material, model, plane, scene

KEPT = 0.88
HOT = dict(gain=(1.90, 1.63, 1.25), lift=(0.060, 0.052, 0.040))
EMBER = (0.42, 0.336, 0.218)
GLOW = 11


def around(radius, height, turns):
    """A place so far out from the middle of the ring and so high, that many turns about it."""
    return radius * cos(tau * turns), height, radius * sin(tau * turns)


# By turns far out and high, and close in and low.
LOOP = curves.curve([
    around(200, 70, 0), around(120, -50, 1 / 6), around(200, 70, 2 / 6),
    around(120, -50, 3 / 6), around(200, 70, 4 / 6), around(120, -50, 5 / 6),
], closed=True)

FLAKES, SPAN, SPREAD = 600, 0.22, 7
FLAKE = plane(8.9, 8.9, material=material(roughness=1, specular=0))
TAIL, HEAD = "color(srgb-linear 1 0.562 0.129)", "color(srgb-linear 1 0.302 0.054)"
LAP = 1 / 0.42  # Seconds round the loop.

# A sheen lightens the ground towards the back and the posts at their edges, where they are seen along the surface.
DULL = dict(roughness=1, specular=0, sheen_color="#808080", sheen_roughness=0.6)
STONE = material("color(srgb-linear 0.34 0.37 0.46)", **DULL)
GROUND = material("color(srgb-linear 0.09 0.10 0.13)", **DULL)
POST = solids.superellipsoid((8, 40, 8), 6, width_segments=10, height_segments=6)
SET = [
    plane(760, 760, position=(0, -120, 0), rotation=(radians(-90), 0, 0), material=GROUND),
    [model(POST, position=around(190, -84, index / 16), rotation=(0, tau * index / 16, 0), material=STONE)
     for index in range(16)],
]

EYE = (0, 250, 560)
VIEW = [
    camera(EYE, (0, -30, 0), fov=radians(42)),
    directional_light((-0.4, -0.85, -0.35), color="color(srgb-linear 0.95 0.96 1)", intensity=2.83),
]
SEEN = dict(
    exposure=998,  # Lights are then stated near 1: one of pi shows a white matte surface that faces it at 1.
    ambient_intensity=0.15, ambient_color="color(srgb-linear 0.8 0.8 1)", tonemap="reinhard-luminance",
)

# A world hands on its picture encoded for a screen. This takes the encoding off and keeps the numbers, so that
# what follows grades, blurs and adds the light itself, and the screen is given that light as it stands: deep
# shadows, and glows that add up until they clip.
LIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let seen = sample(input0, uv);
    let shown = seen.rgb / max(seen.a, 0.0001);
    let light = select(pow((shown + 0.055) / 1.055, vec3<f32>(2.4)), shown / 12.92, shown <= vec3<f32>(0.04045));
    return vec4<f32>(light * seen.a, seen.a);
}
"""

TRAIL = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4<f32>(sample(input0, uv).rgb * params.ember + sample(input1, uv).rgb * params.kept, 1.0);
}
"""

PICTURE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let beads = sample(input1, uv);
    let hot = clamp(beads.rgb * params.gain + params.lift * beads.a, vec3<f32>(0.0), vec3<f32>(beads.a));
    return vec4<f32>(sample(input0, uv).rgb * (1.0 - beads.a) + hot + sample(input2, uv).rgb, 1.0);
}
"""


@sketch(size=(640, 440), capture_at=1.3)
class GlowTrail:
    def setup(self):
        # Seen from the eye no post stands before the loop, so the beads are drawn apart and laid over the posts.
        self.posts, self.beads = World(*self.context.size), World(*self.context.size)
        self.posts.render(scene(SET, VIEW, background="color(srgb-linear 0.03 0.035 0.05)", **SEEN))
        # Each flake keeps its place about the loop, its size and its colour all the way round.
        chance = np.random.default_rng(1)
        angle, out = chance.uniform(0, tau, FLAKES), SPREAD * np.sqrt(chance.uniform(0, 1, FLAKES))
        self.upward, self.sideways = (out * np.sin(angle))[:, None], (out * np.cos(angle))[:, None]
        self.sizes = chance.uniform(0.4, 1.6, FLAKES)
        self.colors = [mix(TAIL, HEAD, share, space="srgb-linear") for share in np.linspace(0, 1, FLAKES)]

    def comet(self, time: float):
        """The flakes on the stretch of the loop the comet has reached, each facing the eye."""
        head = time / LAP % 1 * LOOP.length()
        places = curves.along(LOOP, FLAKES, start=head - SPAN * LOOP.length(), end=head)
        at, up, right = (np.array([getattr(place, name) for place in places]) for name in ("position", "up", "right"))
        at += self.upward * up + self.sideways * right
        # A flake faces along its own z: these turns about x and about y point that at the eye.
        x, y, z = (np.array(EYE) - at).T
        facing = np.column_stack([-np.arctan2(y, np.hypot(x, z)), np.arctan2(x, z), np.zeros(FLAKES)])
        return instances(FLAKE, at, rotation=facing, scale=self.sizes, color=self.colors)

    def draw(self):
        self.beads.render(scene(self.comet(self.context.clock.time), VIEW, **SEEN))
        beads = shader(LIGHT, self.beads)
        # Made on the canvas, the trail is a picture of its own, and what it finds of the frame before is itself.
        trail = self.context.canvas
        trail.image(shader(TRAIL, beads.blurred(GLOW), previous(), kept=KEPT, ember=EMBER),
                    0, 0, trail.width, trail.height)
        return shader(PICTURE, shader(LIGHT, self.posts), beads, trail, **HOT)
