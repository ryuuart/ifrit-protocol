"""A pale dart rides a winding rail past nine five-sided brass gates, over a grey floor, while the camera goes round.

There is one curve here. It is swept into the rail, the gates stand along
it at even distances, each rolled a little further than the last, and the
dart is at a distance that grows with time. Whatever rides it is turned by
the curve's own frame: the dart stands upright on the rail and leans as it bends,
and each gate has the rail in its own plane.

EDIT THESE FIRST
  WRAPS, TURNS — how often the rail climbs and dives in a lap, and how often it goes round.
  GATES, ROLL — how many gates stand on it, and how much further each is rolled.
  LAPS_PER_SECOND — how fast the dart flies.
"""

from math import cos, radians, sin, tau

from sigil import curves, kit, shapes, sketch, solids
from sigil.world import World, group, lumens, material, model, plane, point_light, scene

WRAPS, TURNS = 3, 2  # With no factor in common no wrap goes over an earlier one.
GATES, ROLL = 9, radians(11)
LAPS_PER_SECOND = 0.11

KNOTS = 72
EXTENT = 220  # How far across the set is lit: the lamps, the floor and its depth are stated in it.
KEY = 32  # Degrees the key lamp stands above the middle.


def winding(share: float) -> tuple:
    """The point a share of a lap along the rail, on a shell 460 wide, 240 high and 380 deep."""
    latitude, around = sin(tau * WRAPS * share), tau * TURNS * share
    return 230 * cos(latitude) * cos(around), 120 * sin(latitude), -190 * cos(latitude) * sin(around)


def light(bearing: float, elevation: float, strength: float):
    """A lamp that delivers ``strength`` at the middle of the scene from ``bearing`` degrees round it.

    Three of them make a key, a fill and a light from behind.
    ``kit.three_point`` makes those of suns, which light the floor
    evenly; a lamp falls off with distance and leaves a pool on it.
    """
    distance, around, raised = 2.2 * EXTENT, radians(bearing), radians(elevation)
    return point_light((distance * cos(raised) * sin(around), distance * sin(raised),
                        distance * cos(raised) * cos(around)),
                       intensity=lumens(strength, distance))


LOOP = curves.curve([winding(knot / KNOTS) for knot in range(KNOTS)], closed=True)
RAIL = model(curves.tube(LOOP, 3.4, radial_segments=12, segments=4),
             material=material((0.38, 0.44, 0.60), roughness=0.5))
DART = model(solids.lathe([(0, -30), (9, -26), (17, -9), (12, 18), (0, 52)], segments=20, crease_angle="180deg"),
             material=material((0.90, 0.93, 1.0), roughness=0.12))
# world.torus is always round, so a gate is a circle turned about the axis in five steps, which leaves
# five sides; the wide crease has them shaded as one round.
GATE = model(solids.lathe(shapes.circle(x=26, radius=3), segments=5, start=0, end="360deg", crease_angle="180deg"),
             material=material((0.86, 0.62, 0.28), roughness=0.35))
SET = [
    RAIL,
    [group(group(GATE, rotation=(0, -ROLL * index, 0)), position=place.position, rotation=place.rotation)
     for index, place in enumerate(curves.along(LOOP, GATES))],
    plane(4 * EXTENT, 4 * EXTENT, position=(0, -0.85 * EXTENT, 0), rotation=(radians(-90), 0, 0),
          material=material((0.18, 0.18, 0.19), roughness=0.5)),
    light(-30, KEY, 2.8), light(60, 0.4 * KEY, 0.95), light(150, 1.6 * KEY, 1.5),
]


@sketch(size=(880, 600), capture_at=1.5)
class DartFlight:
    def setup(self):
        self.world = World(*self.context.size)

    def draw(self):
        time = self.context.clock.time
        place = curves.on_curve(LOOP, LAPS_PER_SECOND * time * LOOP.length())
        # At this exposure a light that delivers 1 shows a white matte surface at one part in pi of white.
        self.world.render(scene(
            SET, group(DART, position=place.position, rotation=place.rotation),
            kit.orbit_camera(time, 700, 300, period=-18, azimuth="90deg", fov=radians(42)),
            background=(0.028, 0.032, 0.046), ambient_intensity=0.05, exposure=998, tonemap="reinhard-luminance",
        ))
        return self.world
