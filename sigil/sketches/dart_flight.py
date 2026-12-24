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
from sigil.world import World, group, lamp, lathe, lumens, material, scene, shape, sheet

WRAPS, TURNS = 3, 2  # With no factor in common no wrap goes over an earlier one.
GATES, ROLL = 9, radians(11)
LAPS_PER_SECOND = 0.11

KNOTS = 72


def winding(share: float) -> tuple:
    """The point a share of a lap along the rail, on a shell 460 wide, 240 high and 380 deep."""
    latitude, around = sin(tau * WRAPS * share), tau * TURNS * share
    return 230 * cos(latitude) * cos(around), 120 * sin(latitude), -190 * cos(latitude) * sin(around)


def light(bearing: float, elevation: float, strength: float, distance: float = 484):
    """A lamp that delivers ``strength`` at the middle of the scene from ``bearing`` degrees round it."""
    around, raised = radians(bearing), radians(elevation)
    return lamp((distance * cos(raised) * sin(around), distance * sin(raised), distance * cos(raised) * cos(around)),
                intensity=lumens(strength, distance))


LOOP = curves.curve([winding(knot / KNOTS) for knot in range(KNOTS)], closed=True)
RAIL = shape(curves.tube(LOOP, 3.4, radial_segments=12, segments=4),
             material=material((0.38, 0.44, 0.60), roughness=0.5))
DART = lathe([(0, -30), (9, -26), (17, -9), (12, 18), (0, 52)], segments=20,
             material=material((0.90, 0.93, 1.0), roughness=0.12))
# A ring turned in five steps has five sides; the wide crease has them shaded as one round.
GATE = shape(solids.lathe(shapes.circle(x=26, radius=3), segments=5, start=0, stop="360deg", crease_angle="180deg"),
             material=material((0.86, 0.62, 0.28), roughness=0.35))
SET = [
    RAIL,
    [group(group(GATE, rotate=(0, -ROLL * index, 0)), at=place.at, rotate=place.rotate)
     for index, place in enumerate(curves.along(LOOP, GATES))],
    sheet(880, 880, at=(0, -187, 0), rotate=(radians(-90), 0, 0), material=material((0.18, 0.18, 0.19), roughness=0.5)),
    light(-30, 32, 2.8), light(60, 12.8, 0.95), light(150, 51.2, 1.5),
]


@sketch(size=(880, 600), capture_at=1.5)
class DartFlight:
    def setup(self):
        self.world = World(*self.context.size)

    def draw(self):
        time = self.context.clock.time
        place = curves.on_curve(LOOP, LAPS_PER_SECOND * time * LOOP.length())
        self.world.render(scene(
            SET, group(DART, at=place.at, rotate=place.rotate),
            kit.turntable(time, 700, 300, period=-18, azimuth="90deg", fov=radians(42)),
            background=(0.028, 0.032, 0.046), ambient=0.05, exposure=998, tonemap="reinhard-luminance",
        ))
        return self.world
