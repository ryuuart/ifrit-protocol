"""Pale bodies on a dark plinth, lit by four coloured lanterns, a spot overhead and a faint sun.

Each lantern is a shell that glows in its own colour with a lamp of that
colour at the same place, so a body takes warm light from one side and
cold from another. The four bob, the amber one gutters like a flame, and
the camera goes round the room.

EDIT THESE FIRST
  LANTERNS — each lantern's bearing round the cluster, its height and its colour.
  BODIES — where each body stands, its radii and how square it is.
"""

from math import cos, radians, sin, tau

from sigil import sketch
from sigil.compositor import layer, previous, stack
from sigil.solids import superellipsoid
from sigil.world import World, camera, lamp, lumens, scene, shape, spot, sun

FLOOR, RING = -0.96, 2.6
LUX = 998  # Under this much a white matte surface shows one part in pi of white.

# A bearing is measured from the z axis toward the x axis.
LANTERNS = [
    (20, 1.3, (1.00, 0.58, 0.20)),
    (110, 1.9, (0.22, 0.78, 1.00)),
    (200, 1.5, (1.00, 0.28, 0.50)),
    (290, 2.1, (0.44, 0.95, 0.40)),
]
BODIES = [
    ((0, 0.84, 0), (0.46, 0.96, 0.46), 3.2),
    ((-0.98, 0.46, 0.34), (0.38, 0.58, 0.38), 1.6),
    ((0.92, 0.54, -0.28), (0.42, 0.66, 0.42), 5.0),
    ((0.18, 0.34, 1.04), (0.34, 0.46, 0.34), 2.0),
    ((-0.42, 0.30, -1.08), (0.30, 0.42, 0.30), 1.2),
]

SHELL = superellipsoid((0.19, 0.26, 0.19), 1.4, columns=24, rows=16)
ROOM = [
    shape(superellipsoid((2.8, 0.16, 2.8), 8, columns=48, rows=16), at=(0, FLOOR, 0), color=(0.13, 0.13, 0.16),
          roughness=0.8),
    [shape(superellipsoid(radii, exponent, columns=40, rows=26), at=(x, FLOOR + y, z), color=(0.52, 0.53, 0.57),
           roughness=0.5) for (x, y, z), radii, exponent in BODIES],
    sun((-0.35, -0.85, -0.4), color=(0.52, 0.60, 0.86), illuminance=0.55 * LUX),
    spot((0, 5.2, 0), (0, 0, 0), color=(1, 0.96, 0.88), intensity=lumens(1.4 * LUX, 6), range=9, angle=radians(22)),
]


def glow(color: tuple) -> dict:
    """The material that shows ``color`` itself once the scene's tone curve, which darkens by luminance, is over it."""
    red, green, blue = (((part + 0.055) / 1.055) ** 2.4 for part in color)
    return dict(color="black", roughness=1, emissive=color,
                emissive_strength=1 / (1 - 0.2126 * red - 0.7152 * green - 0.0722 * blue))


def lantern(time: float, bearing: float, height: float, color: tuple, strength: float = 2.0, light=None) -> list:
    """A shell and the lamp inside it, whose light is the shell's colour unless it is given its own."""
    around = radians(bearing)
    at = (RING * sin(around), FLOOR + height + 0.42 * sin(0.75 * time + 0.03 * bearing), RING * cos(around))
    return [shape(SHELL, at=at, **glow(color)),
            lamp(at, color=light or color, intensity=lumens(strength * LUX, RING), range=6.2, shadows=True)]


@sketch(size=(900, 600), capture_at=1.6)
class LanternRoom:
    def setup(self):
        self.world = World(*self.context.size)

    def draw(self):
        time = self.context.clock.time
        # Two unrelated rates, so that the flame gutters rather than pulses.
        gutter = 0.5 + 0.25 * sin(7.3 * time) + 0.25 * sin(2.9 * time + 1.1)
        flame = dict(strength=0.9 + 2.7 * gutter, light=(1, 0.42 + 0.22 * gutter, 0.08 + 0.16 * gutter))
        amber, *others = LANTERNS
        turned = tau * time / 24
        self.world.render(scene(
            ROOM, lantern(time, *amber, **flame), [lantern(time, *other) for other in others],
            camera((7.6 * cos(turned), 2.6, 7.6 * sin(turned)), fov=radians(44)),
            background=(0.010, 0.012, 0.020), ambient=0, tonemap="reinhard-luminance",
        ))
        # workaround: the lamps and the spot light nothing in the first two frames a
        # world draws, and a still draws only its own frame unless one reads the last.
        return stack(layer(previous(), opacity=0), self.world)
