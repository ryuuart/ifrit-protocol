"""Two rows of slabs dropping onto a dark floor, each row a cascade of its own.

The near row lands one slab after another from the left. The far row begins
at both its ends and meets in the middle, so at any one moment the two rows
hold different shapes of the same ladder of delays. The far row is also
drawn alone, softened, and its light added back over the picture.

EDIT THESE FIRST
  EACH, LASTS — seconds between one slab and the next, and one slab's own fall.
  COUNT — how many slabs stand in a row.
  capture_at — the moment of the still, which is how far the cascade got.
"""

from math import cos, copysign, pi, radians, sin, sqrt

from sigil import motion, sketch
from sigil.compositor import shader, solid, stack
from sigil.world import Mesh, World, camera, instances, lamp, scene, shape

WIDTH, HEIGHT = 900, 460
COUNT, PITCH = 7, 62
EACH, LASTS, RISE = 0.15, 0.62, 120

VIEW = camera((0, 190, 430), (0, 26, -10), fov=radians(40), near=4, far=4000)

# The worlds are lit at half, so that no highlight is cut off; the exposure
# brings the light back up before the curve that fits it to the screen.
EXPOSURE = 2.0
LUX = 998.0 / EXPOSURE  # Under this much, once brought back up, a white matte surface shows one part in pi of white.
DEVELOPED = """
fn light(shown: vec4<f32>) -> vec4<f32> {
    let color = shown.rgb / max(shown.a, 0.001);
    let linear = select(pow((color + 0.055) / 1.055, vec3(2.4)), color / 12.92, color <= vec3(0.04045));
    return vec4(linear, 1.0) * shown.a;
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let sum = light(sample(input0, uv)) + params.glow * light(sample(input1, uv));
    let alpha = min(sum.a, 1.0);
    var lit = params.exposure * sum.rgb / max(alpha, 0.001);
    lit /= 1.0 + dot(lit, vec3(0.2126, 0.7152, 0.0722));
    let color = select(1.055 * pow(lit, vec3(1.0 / 2.4)) - 0.055, lit * 12.92, lit <= vec3(0.0031308));
    return vec4(color, 1.0) * alpha;
}
"""


def superellipsoid(radii, exponent: float, columns: int, rows: int) -> Mesh:
    """A rounded box: the points whose shares of the three radii, each to the exponent, add up to one."""
    def raised(value: float, power: float) -> float:
        return copysign(abs(value) ** power, value)

    points, normals = [], []
    for row in range(rows + 1):
        down = pi * row / rows
        around = [2 * pi * column / columns - pi for column in range(columns + 1)]
        shares = [[raised(part, 2 / exponent) for part in (sin(down) * cos(turn), cos(down), -sin(down) * sin(turn))]
                  for turn in around]
        points.append([tuple(radius * share for radius, share in zip(radii, place)) for place in shares])
        normals.append([tuple(raised(share, exponent - 1) / radius for radius, share in zip(radii, place))
                        for place in shares])
    return Mesh.grid(points, normals)


def light(bearing: float, elevation: float, strength: float):
    """A lamp standing round the middle of the floor, by its bearing and height in degrees and its strength there."""
    away, flat = 418.0, 418.0 * cos(radians(elevation))
    place = (flat * sin(radians(bearing)), away * sin(radians(elevation)), flat * cos(radians(bearing)))
    # Lumens go out over a whole ball: 4 pi of them deliver one lux a unit away.
    return lamp(place, intensity=strength * LUX * 4 * pi * away ** 2, range=40_000)


LIGHTS = [light(-34, 34, 2.6), light(56, 13.6, 0.9), light(146, 54.4, 1.4)]
FLOOR = shape(superellipsoid((420, 10, 300), 8, 12, 8), at=(0, -12, 0), color=(0.20, 0.21, 0.24), roughness=0.7)
SLAB = superellipsoid((22, 30, 22), 3, 18, 12)
COOL = shape(SLAB, color=(0.62, 0.68, 0.78), roughness=0.45)
WARM = shape(SLAB, color=(0.86, 0.62, 0.34), roughness=0.38)


def row(body, z: float, turns, time: float):
    """A row of one body, each falling and growing into place when its turn comes."""
    delays = [motion.stagger(turn, EACH) for turn in turns]
    return instances(
        body,
        [((index - (COUNT - 1) / 2) * PITCH, motion.tween(time, RISE, 0, LASTS, delay, "quad-out"), z)
         for index, delay in enumerate(delays)],
        scale=[motion.tween(time, 0.35, 1, LASTS, delay, "quad-out") for delay in delays],
    )


@sketch(size=(WIDTH, HEIGHT), capture_at=0.62)
class SetStagger:
    def setup(self):
        self.picture, self.far_alone = World(WIDTH, HEIGHT), World(WIDTH, HEIGHT)

    def draw(self):
        time = self.context.clock.time
        near = row(COOL, 60, range(COUNT), time)
        far = row(WARM, -80, [2 * min(index, COUNT - 1 - index) for index in range(COUNT)], time)
        # A pale surface shows about half of the ambient light it is given.
        lit = dict(ambient=2 * 0.06 * LUX, tonemap="none")
        self.picture.render(scene(FLOOR, near, far, LIGHTS, VIEW, **lit))
        self.far_alone.render(scene(far, LIGHTS, VIEW, **lit))
        glow = stack(self.far_alone).blurred(9)
        return stack(solid((0.045, 0.05, 0.062)), shader(DEVELOPED, self.picture, glow, exposure=EXPOSURE, glow=0.75))
