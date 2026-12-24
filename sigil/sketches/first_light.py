"""A lit scene with one of everything a scene can hold: a body, a swarm, a ground, a sun, a lamp and a camera.

A tube stands on a closed loop that rises and falls, and a comet of twelve
hundred flakes runs along the same loop, orange at its tail and teal at its
head. The camera goes round them once in sixteen and a half seconds, and
every flake turns to face it.

EDIT THESE FIRST
  STATIONS — what the loop goes through, evenly dealt round the middle, each a radius and a height.
  FLAKES, SPAN, SPREAD — how many flakes, over how much of the loop, how far out from it.
  TAIL, HEAD — the comet's colour at either end.
"""

from math import cos, radians, sin, tau

import numpy as np

from sigil import curves, kit, sketch
from sigil.world import World, directional_light, instances, lumens, material, model, plane, point_light, scene

WIDTH, HEIGHT = 900, 640

STATIONS = [(210, 80), (130, -60)] * 3  # By turns far out and high, and close in and low.
LOOP = curves.curve([(radius * cos(turn), height, radius * sin(turn)) for turn, (radius, height)
                     in zip(np.linspace(0, tau, len(STATIONS), endpoint=False), STATIONS)], closed=True)

FLAKE = plane(7, 7)
FLAKES, SPAN, SPREAD = 1200, 0.28, 13
TAIL, HEAD = np.array([0.95, 0.54, 0.147]), np.array([0.2375, 0.4125, 0.42])
LAP, TURN = 1 / 0.35, 16.5  # Seconds the comet takes round the loop, and the camera round the middle.

SET = [
    model(curves.tube(LOOP, 9, segments=36), material=material((0.62, 0.66, 0.74))),
    plane(900, 900, position=(0, -150, 0), rotation=(radians(-90), 0, 0), material=material((0.10, 0.11, 0.14))),
    directional_light((-0.45, -0.8, -0.4), color=(1, 0.96, 0.9), intensity=2.4, shadows=True),
    point_light((180, 150, 220), color=(0.45, 0.6, 1), intensity=lumens(1.8, 320), range=900),
]


@sketch(size=(WIDTH, HEIGHT), capture_at=1.4)
class FirstLight:
    def setup(self):
        self.world = World(WIDTH, HEIGHT)
        # Each flake keeps its place about the loop, its size and its colour all the way round.
        chance = np.random.default_rng(1)
        angle, out = chance.uniform(0, tau, FLAKES), SPREAD * np.sqrt(chance.uniform(0, 1, FLAKES))
        self.upward, self.sideways = (out * np.sin(angle))[:, None], (out * np.cos(angle))[:, None]
        self.sizes = chance.uniform(0.5, 1.5, FLAKES)
        self.colors = TAIL + (HEAD - TAIL) * np.linspace(0, 1, FLAKES)[:, None]

    def comet(self, time: float, eye):
        """The flakes on the stretch of the loop the comet has reached, each facing the ``eye``."""
        head = time / LAP % 1 * LOOP.length()
        places = curves.along(LOOP, FLAKES, start=head - SPAN * LOOP.length(), end=head)
        at, up, right = (np.array([getattr(place, name) for place in places]) for name in ("position", "up", "right"))
        at += self.upward * up + self.sideways * right
        # A flake faces along its own z: these turns about x and about y point that at the eye.
        x, y, z = (np.array(eye) - at).T
        facing = np.column_stack([-np.arctan2(y, np.hypot(x, z)), np.arctan2(x, z), np.zeros(FLAKES)])
        return instances(FLAKE, at, rotation=facing, scale=self.sizes, color=self.colors)

    def draw(self):
        time = self.context.clock.time
        view = kit.orbit_camera(time, 470, 190, period=-TURN, azimuth="90deg", fov=radians(42))
        # At this exposure a light that delivers 1 shows a white matte surface at one part in pi of white.
        self.world.render(scene(SET, self.comet(time, view.position), view, background=(0.035, 0.04, 0.055),
                                ambient_intensity=0.07, exposure=998, tonemap="reinhard-luminance"))
        return self.world
