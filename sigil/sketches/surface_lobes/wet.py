"""A pebble, dry and wet: a coat says that water shines, and nothing says that a stone darkens under it."""

from dataclasses import replace
from math import pi, tau

import numpy as np

from sigil import curves, kit
from sigil.compositor import shader
from sigil.elements import box, row, text
from sigil.surface import normal
from sigil.world import camera, cuboid, group, material, model, plane, texture

from surface_lobes.things import skin, turned

STONE = """
fn stone(uv: vec2<f32>) -> vec3<f32> {
    let at = vec2(uv.x * 7.0, uv.y * 11.0);
    let cloud = 0.6 * noise(at) + 0.3 * noise(at * 2.7 + 4.0) + 0.1 * noise(at * 9.0);
    let askew = mat2x2<f32>(0.80, 0.60, -0.60, 0.80) * (uv * vec2(1.6, 1.9));
    let grain = 0.5 + 1.1 * (0.6 * noise(askew * 190.0) + 0.4 * noise(askew.yx * 330.0 + 9.0) - 0.5);
    let vein = smoothstep(0.032, 0.008, abs(uv.y - 0.33 - 0.26 * uv.x - 0.03 * noise(at * 3.0)));
    let green = mix(vec3(0.42, 0.44, 0.40), vec3(0.60, 0.58, 0.52), cloud);
    let speckled = green + 0.16 * (smoothstep(0.66, 0.8, grain) - smoothstep(0.34, 0.2, grain));
    return mix(speckled, vec3(0.86, 0.84, 0.78), 0.8 * vein);
}
"""
# Water lets light in and mirrors most of it back down on its way out, so it meets the stone again and again, and each time some is lost.
SOAKED = """
fn soaked(dry: vec3<f32>) -> vec3<f32> {
    let light = pow(dry, vec3(2.2));
    let kept = 0.66;
    return pow(light * (1.0 - kept) / (1.0 - kept * light), vec3(1.0 / 2.2)) * vec3(0.98, 1.0, 0.99);
}
"""
# A line that is level on the stone, as water leaves it.
TIDE = """
fn under(uv: vec2<f32>) -> f32 {
    let high = sin(3.1415927 * uv.x) * sin(6.2831853 * (0.5 - uv.y));
    return smoothstep(0.012, -0.012, high - params.line - 0.03 * (noise(vec2(uv.x * 46.0, 2.0)) - 0.5));
}
"""
LINE, WATER = 0.60, 0.24                        # how high the last pebble was dipped, of its half height, and how high the water stands now
SIZE = (2048, 1024)
DRY = shader(STONE + "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(stone(uv), 1.0); }")
WET = shader(STONE + SOAKED + "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(soaked(stone(uv)), 1.0); }")
DIPPED = shader(STONE + SOAKED + TIDE + """
fn shade(uv: vec2<f32>) -> vec4<f32> { let dry = stone(uv); return vec4(mix(dry, soaked(dry), under(uv)), 1.0); }""", line=LINE)
UNDER = shader(TIDE + "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(under(uv)), 1.0); }", line=LINE)

PEBBLE = material(color_texture=texture(DRY, *SIZE), roughness=0.85)
STONES = [
    ("Dry", "roughness=0.85", PEBBLE),
    ("A coat", "clearcoat=1", replace(PEBBLE, clearcoat=1, clearcoat_roughness=0.04)),
    ("A coat, and darker", "clearcoat=1\ncolor_texture=WET",
     replace(PEBBLE, clearcoat=1, clearcoat_roughness=0.04, color_texture=texture(WET, *SIZE))),
    ("Half dipped", "clearcoat_texture=UNDER\ncolor_texture=DIPPED",
     replace(PEBBLE, clearcoat=1, clearcoat_roughness=0.04, clearcoat_texture=texture(UNDER, *SIZE),
             color_texture=texture(DIPPED, *SIZE))),
]


def pebble(u, v):
    """A flat egg, a little uneven. Its texture runs from one end to the other, and is wrapped round it with the seam behind."""
    along, turn = pi * np.asarray(u, float), tau * (np.asarray(v, float) - 0.5)
    x, y, z = -np.cos(along), -np.sin(along) * np.sin(turn), np.sin(along) * np.cos(turn)
    worn = 1 + 0.04 * np.sin(2.1 * x + 1.3 * y + 0.6) + 0.02 * np.sin(2.7 * y - 2.2 * z + 1)
    return 0.92 * worn * x, 0.56 * worn * y + 0.05 * x, 0.70 * worn * z


PLACED = dict(position=(0, 0.55, 0), rotation=(0, -0.35, 0.04))


def shoreline() -> np.ndarray:
    """Where the last pebble goes through the water, once round it."""
    u, v = np.meshgrid(np.linspace(0.02, 0.98, 90), np.linspace(-0.25, 0.75, 801), indexing="ij")
    points = turned(np.stack(pebble(u, v), axis=-1), PLACED["rotation"]) + PLACED["position"]
    down = np.abs(points[..., 1] - WATER)
    front, behind = (np.take_along_axis(points[:, half], np.argmin(down[:, half], axis=1)[:, None, None], axis=1)[:, 0]
                     for half in (slice(400, None), slice(0, 401)))
    met = [side[np.abs(side[:, 1] - WATER) < 0.01] for side in (front, behind)]
    return np.concatenate([met[0], met[1][::-1]])


RIPPLED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let away = length((uv - 0.5) * vec2(1.0, 1.25)) - 0.40;
    return vec4(vec3(0.5 + 0.5 * cos(84.0 * away) * exp(-8.0 * abs(away)) + 0.12 * (noise(uv * 7.0) - 0.5)), 1.0);
}
""")


def dish():
    """A black dish of water, level with where it meets the stone. The skin of the water climbs the stone a little, and shines there."""
    wide, deep, rim, high = 2.12, 1.9, 0.03, WATER + 0.04
    black = material("#0c0c0b", roughness=0.4)
    water = material("#04070a", roughness=0.03, ior=1.33, normal_texture=texture(normal(RIPPLED, depth=3), 1024, 1024))
    edge = curves.curve(shoreline()[::3].tolist(), closed=True)
    return (plane(wide, deep, position=(0, WATER, 0), rotation=(-pi / 2, 0, 0), material=water),
            *(cuboid(wide + 2 * rim, high, rim, position=(0, high / 2, side * (deep + rim) / 2), material=black) for side in (-1, 1)),
            *(cuboid(rim, high, deep, position=(side * (wide + rim) / 2, high / 2, 0), material=black) for side in (-1, 1)),

            model(curves.tube(edge, 0.011, radial_segments=10), material=material("#dfe6ea", metallic=1, roughness=0.12)))


def wet(environment, lamps, wide: float = 1360, high: float = 268):
    form = skin(pebble, 160, 100)
    apart = 2.55
    unit = wide / len(STONES) / apart
    stones = [group(group(model(form, material=made), **PLACED), *(dish() if made is STONES[-1][-1] else ()),
                    position=(apart * (place - (len(STONES) - 1) / 2), 0, 0))
              for place, (*_, made) in enumerate(STONES)]
    return box(
        kit.studio(*stones, plane(30, 30, position=(0, 0, 0), rotation=(-pi / 2, 0, 0), material=material("#b9b6ae", roughness=0.9)),
                   camera((0, 9.5, 24), (0, 0.50, 0), orthographic=high / unit),
                   environment=environment, lamps=lamps, width=wide, height=high, flex_shrink=0),
        row(*(box(text(name, font_size=13, font_weight=700), text(code, font_family=kit.MONO, font_size=10.5, line_height=1.35),
                  width=wide / len(STONES), gap=3)
              for name, code, _ in STONES)), gap=10)
