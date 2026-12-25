"""Forms on a ground before a back wall under three lights that cast.

A sun turns overhead, a spot circles the other way and a lamp stands
among the forms, so every shadow sweeps across the ground and up the
wall. The green slab casts no shadow of the spot, and the cube floating
at the left casts nothing at all.

A light casts of everything in its world, so what is left out of a light
is a world drawn apart, and the light they each show is added together:
the forms under the sun and the lamp, the forms under the spot with no
slab among them, the slab under the spot, and the cube. The slab, the
cube and the lamp's own bulb stand in front of everything near them, so
each is laid over the rest.

EDIT THESE FIRST
  STONES — the arc of seven stones, each turned a little more than the last.
  SLAB, FORMS — what stands still on the ground.
  sun_and_lamp(), circling() — the lights at a part of the loop.
"""

from math import cos, pi, radians, sin, tau

from sigil import sketch
from sigil.compositor import shader, solid, stack
from sigil.world import (
    World, camera, cuboid, directional_light, group, material, plane, point_light, scene, sphere, spot_light, torus,
)

WIDTH, HEIGHT = 1280, 720
LOOP = 8.0
LAMP = (0.7, 0.6, 1.5)
VIEW = camera((0, 4.3, 10.2), (0, 0.9, -0.4), fov=radians(36))

STONES = []
for index in range(7):
    angle, tall = pi * (0.15 + 0.7 * index / 6), 0.52 * (0.7 + 0.15 * (index % 3))
    STONES.append(cuboid(0.52, tall, 0.52, position=(3 * cos(angle), tall / 2, 1.8 - 1.26 * sin(angle)),
                      rotation=(0, angle, 0), material=material("#8a7f74", roughness=0.8)))

SLAB = cuboid(1.6, 2, 0.28, position=(3, 1, -2.6), rotation=(0, radians(-25), 0),
           material=material("#4e9a6a", roughness=0.8))
FORMS = [
    plane(18, 13, rotation=(-pi / 2, 0, 0), material=material("#b9b2a6", roughness=0.8)),
    plane(18, 7.6, position=(0, 3.8, -5.2), material=material("#9ea4ad", roughness=0.8)),
    cuboid(0.84, 2.8, 0.84, position=(-4.2, 1.4, -2), rotation=(0, radians(20), 0),
        material=material("#c75b3c", roughness=0.8)),
    sphere(0.7, position=(-2.5, 0.7, -1.1), material=material("#3d6fc4", roughness=0.45)),
    # Held in the air, so its shadow stands apart from it.
    torus(0.62, 0.16, position=(0.6, 2.5, -1.5), rotation=(radians(70), 0, 0),
          material=material("#e2b33a", roughness=0.4)),
    STONES,
]

# The worlds are lit at half, so that the light close to the lamp is not cut
# off. Here their light is added, brought back up, and taken through a curve
# that leaves a colour nearly as it is until it nears white.
EXPOSURE = 2.0
LUX = 998.0 / EXPOSURE  # Under this much a white matte surface shows one part in pi of white.
DEVELOPED = """
fn light(shown: vec4<f32>) -> vec3<f32> {
    let color = shown.rgb / max(shown.a, 0.001);
    return select(pow((color + 0.055) / 1.055, vec3(2.4)), color / 12.92, color <= vec3(0.04045));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let forms = sample(input0, uv);
    let cube = sample(input4, uv);
    let circling = mix(light(sample(input1, uv)), light(sample(input2, uv)), sample(input3, uv).a);
    var lit = params.exposure * mix(light(forms) + circling, light(cube), cube.a);
    let lowest = min(lit.r, min(lit.g, lit.b));
    lit -= select(0.04, lowest - 6.25 * lowest * lowest, lowest < 0.08);
    let peak = max(lit.r, max(lit.g, lit.b));
    if (peak > 0.76) {
        let held = 1.0 - 0.0576 / (peak - 0.52);
        lit = mix(vec3(held), lit * held / peak, 1.0 / (0.15 * (peak - held) + 1.0));
    }
    let color = select(1.055 * pow(lit, vec3(1.0 / 2.4)) - 0.055, lit * 12.92, lit <= vec3(0.0031308));
    return vec4(color, 1.0) * max(forms.a, cube.a);
}
"""


def sun_and_lamp(phase: float) -> list:
    return [
        directional_light((0.55 * cos(phase + 2.4), -0.8, 0.55 * sin(phase + 2.4) - 0.25), color=(1, 0.95, 0.86),
                          intensity=2.2 * LUX, shadows=True),
        # Lumens go out over a whole ball: 4 pi of them deliver one lux a unit away.
        point_light(LAMP, color=(1, 0.62, 0.32), intensity=2.6 * LUX * 4 * pi * 1.6 ** 2, range=9, shadows=True),
    ]


def circling(phase: float):
    return spot_light((5.2 * cos(0.6 - phase), 5.6, 2.6 + 2.6 * sin(0.6 - phase)), (0, 0, -0.6),
                      color=(0.62, 0.78, 1), intensity=2.4 * LUX * 4 * pi * 7 ** 2, range=100,
                      outer_cone_angle=radians(27), shadows=True)


@sketch(size=(WIDTH, HEIGHT), capture_at=1.0, duration=LOOP)
class ShadowPlay:
    def setup(self):
        self.forms, self.spotted, self.spotted_slab, self.slab, self.cube, self.bulb = (
            World(WIDTH, HEIGHT) for _ in range(6))
        self.slab.render(scene(SLAB, VIEW))
        bulb = sphere(0.1, position=LAMP, material=material((1, 0.8, 0.55), unlit=True))
        self.bulb.render(scene(bulb, VIEW, tonemap="none"))

    def draw(self):
        time = self.context.clock.time % LOOP
        steady, moving = sun_and_lamp(tau * time / LOOP), circling(tau * time / LOOP)
        # The cube turns about its own upright axis, which leans toward the viewer.
        cube = group(cuboid(0.68, 0.68, 0.68, rotation=(0, radians(30 + 30 * time), 0),
                         material=material("#d8d8de", roughness=0.3)),
                     position=(-3.6, 3.3, 1.2), rotation=(radians(25), 0, 0))
        ambient = 0.06 * LUX
        self.forms.render(scene(FORMS, SLAB, steady, VIEW, ambient_intensity=ambient, tonemap="none"))
        self.spotted.render(scene(FORMS, moving, VIEW, ambient_intensity=0, tonemap="none"))
        self.spotted_slab.render(scene(FORMS, SLAB, moving, VIEW, ambient_intensity=0, tonemap="none"))
        self.cube.render(scene(cube, steady, moving, VIEW, ambient_intensity=ambient, tonemap="none"))
        lit = shader(DEVELOPED, self.forms, self.spotted, self.spotted_slab, self.slab, self.cube, exposure=EXPOSURE)
        return stack(solid("#0b0c0f"), lit, self.bulb)
