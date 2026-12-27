"""A lobe as the solid that it is, worked out, and under it the same lobe read off the renderer in every direction at once."""

from math import cos, pi, radians, sin, tau

import numpy as np

from sigil import curves, io, kit
from sigil.compositor import shader
from sigil.elements import Tree, box, row, text
from sigil.signals import computed
from sigil.world import (Material, Mesh, camera, cylinder, directional_light, group, material, model, plane, scene, sphere, torus)

from surface_lobes.dial import DECADES, far_out
from surface_lobes.optics import in_plane, lobe, shown, unit

LEANS = radians(-45)                            # where the lamp stands over the solids, which stand still
TEN = 0.31                                      # how much farther out ten times the light is, from a thousandth of it in the middle
REACH = TEN * (DECADES[1] - DECADES[0])
TURNED = 0.5                                    # how far each is turned, to be seen a little from the side


def standing(way) -> np.ndarray:
    """A direction or a place of the surface as it lies on its disc in the scene: its right to the right, its top away."""
    way = np.asarray(way, float)
    return np.stack([way[..., 0], way[..., 2], -way[..., 1]], axis=-1)


def solid(made: Material, lamp: np.ndarray):
    """A lobe as a body: as far out in each direction as a dial draws it, in the colour the surface has from there.

    Its lines go round the direction that mirrors the lamp and stand close together there, where a needle is.
    """
    rows, around = 110, 144
    middle = lamp * (-1, -1, 1)
    side = unit(np.cross(middle, (0, 1, 0)))
    far, turn = np.meshgrid(pi * np.linspace(0, 1, rows) ** 2.4, np.linspace(0, tau, around + 1), indexing="ij")
    ways = np.cos(far)[..., None] * middle + np.sin(far)[..., None] * (
        np.cos(turn)[..., None] * side + np.sin(turn)[..., None] * np.cross(middle, side))
    sent = lobe(made, lamp, ways)
    points = standing(ways * far_out(sent, REACH)[..., None])
    corner = np.arange(rows - 1)[:, None] * (around + 1) + np.arange(around)
    below = corner + around + 1
    faces = np.stack([corner, corner + 1, below, corner + 1, below + 1, below], axis=-1)
    places = np.stack([turn / tau, np.linspace(0, 1, rows)[:, None] + 0 * turn], axis=-1)
    mesh = Mesh.triangles(points.reshape(-1, 3).tolist(), faces.ravel().tolist(), None, places.reshape(-1, 2).tolist())
    # Seen from under the surface a finish has no colour, and there the solid has come down to nothing.
    colors = np.concatenate([0.86 * shown(sent, ways) / 255, np.ones((*ways.shape[:2], 1))], axis=-1)
    return model(mesh, material=material(color_texture=io.image(colors), roughness=0.55, double_sided=True), cast_shadow=False)


def cut(made: Material, lamp: np.ndarray):
    """The line that a dial would draw of it: the cut in the plane of the lamp."""
    ways = in_plane(np.linspace(-pi / 2, pi / 2, 241))
    edge = standing(ways * (far_out(lobe(made, lamp, ways), REACH) + 0.008)[:, None])
    return model(curves.tube(curves.curve(edge[::2].tolist()), 0.007, radial_segments=6), cast_shadow=False,
                 material=material("#0c0c0b", unlit=True))


def solids_of(finishes, wide: float, high: float):
    """All of them on their discs under one lamp, whose ray is red."""
    lamp, apart = in_plane(LEANS), 2.75
    unit_wide = wide / len(finishes) / apart
    ray = standing(lamp)
    bodies = []
    for place, (_, made, _) in enumerate(finishes):
        bodies.append(group(
            solid(made, lamp), cut(made, lamp),
            cylinder(1.08, 0.06, position=(0, -0.032, 0), material=material("#4a4843", roughness=0.9)),
            *(torus(TEN * ring, 0.005, position=(0, 0.001, 0), material=material("#8d897f", unlit=True), cast_shadow=False)
              for ring in (1, 2, 3)),
            model(curves.tube(curves.curve([(0, 0, 0), tuple((1.45 * ray).tolist())]), 0.013), cast_shadow=False,
                  material=material(kit.DARK.warm, unlit=True)),
            sphere(0.05, position=tuple((1.45 * ray).tolist()), material=material(kit.DARK.warm, unlit=True), cast_shadow=False),
            position=(apart * (place - (len(finishes) - 1) / 2), 0, 0), rotation=(0, TURNED, 0)))
    return scene(*bodies, directional_light((0.6, -0.8, -0.5), intensity=2300), directional_light((-0.8, 0.1, -0.5), intensity=500),
                 camera((0, 20, 40), (0, 0.52, 0), orthographic=high / unit_wide), ambient_intensity=260, tonemap="none", width=wide, height=high,
                 flex_shrink=0)


# A flat sheet seen by a very wide eye from close to is seen from another side at each point, so one picture of it holds every
# direction there is. The eye's view is then unrolled into a disc: straight above in the middle, and along the surface at the rim.
WIDEST = radians(83)
LIKE = {"Metal": "a finger", "Brushed upright": "a fan in the plane of the lamp", "Brushed round": "a fan across it",
        "Velvet": "a bowl, highest toward the lamp", "Film": "a finger whose hue turns", "Coat": "a needle on a bun"}
UNROLLED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = (uv - 0.5) * 2.0;
    let out = length(at);
    let edge = 2.0 / frame.resolution.x;
    if (out > 1.0) { return vec4(0.0); }
    let place = 0.5 - 0.5 * vec2(at.x, -at.y) / max(out, 0.0001) * tan(out * params.widest) / tan(params.widest);
    let level = sample(input0, place).rgb;
    let curved = select(pow((level + 0.055) / 1.055, vec3(2.4)), level / 12.92, level <= vec3(0.04045));
    let light = curved / max(vec3(1.0) - curved, vec3(0.0001));
    let tens = log2(max(dot(light, vec3(0.2126, 0.7152, 0.0722)), 0.00001)) / 3.321928 + 3.0;
    let hue = light / max(max(light.r, max(light.g, light.b)), 0.00001);
    let line = 1.0 - smoothstep(0.0, 1.2, abs(fract(tens + 0.5) - 0.5) / max(fwidth(tens), 0.0001));
    let lamp = 1.0 - smoothstep(0.030, 0.030 + 2.0 * edge, distance(at, params.lamp));
    let drawn = mix(hue * clamp(tens / 4.5, 0.0, 1.0), vec3(0.0), 0.75 * line * step(0.2, tens));
    return vec4(mix(drawn, params.red.rgb, lamp), 1.0) * (1.0 - smoothstep(1.0 - 2.0 * edge, 1.0, out));
}
"""


def disc(made: Material, lamp, size: int):
    """What a finish sends each way under a lamp that leans by ``lamp``, as the renderer has it, with a line at each ten times the light."""
    seen = Tree(size, size)
    # The curve of reinhard brings any light under white and can be taken back, which gives the program the light itself.
    seen.render(scene(
        plane(90, 90, material=made), camera((0, 0, 1), (0, 0, 0), fov=2 * WIDEST, near=0.01),
        directional_light(computed(lambda: (-sin(lamp()), 0, -cos(lamp()))), intensity=1),
        ambient_intensity=0, exposure=998, tonemap="reinhard", background="black", width=size, height=size))
    return box(width=size, height=size, background=computed(lambda: shader(
        UNROLLED, seen, widest=WIDEST, lamp=(lamp() / WIDEST, 0), red=kit.DARK.warm)))


def whole(finishes, lamp):
    """The six solids and the six discs."""
    wide, high, size = 1360, 236, 184
    return box(
        solids_of(finishes, wide, high),
        row(*(box(text(name, font_size=13, font_weight=700), text(LIKE[name], font_size=11, color=kit.DARK.ash), disc(made, lamp, size),
                  width=wide / len(finishes), align_items="center", gap=6)
              for name, made, _ in finishes)),
        background=kit.DARK.background, color=kit.DARK.foreground, padding_bottom=18, gap=4)
