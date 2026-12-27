"""A pebble, dry and wet: a coat says that water shines, and nothing says that a stone darkens under it."""

from dataclasses import replace
from math import pi, tau

import numpy as np

from sigil import kit
from sigil.compositor import shader
from sigil.elements import box, row, text
from sigil.world import camera, group, material, model, plane, texture

from surface_lobes.things import skin

STONE = """
fn stone(uv: vec2<f32>) -> vec3<f32> {
    let at = vec2(uv.x * 7.0, uv.y * 11.0);
    let cloud = 0.6 * noise(at) + 0.3 * noise(at * 2.7 + 4.0) + 0.1 * noise(at * 9.0);
    let grain = noise(uv * vec2(250.0, 330.0));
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
LINE = 0.455                                    # how far down the last pebble the water comes to
DRY = shader(STONE + "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(stone(uv), 1.0); }")
WET = shader(STONE + SOAKED + "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(soaked(stone(uv)), 1.0); }")
TIDE = "fn under(uv: vec2<f32>) -> f32 { return smoothstep(-0.006, 0.006, uv.y - params.line - 0.02 * (noise(vec2(uv.x * 40.0, 2.0)) - 0.5)); }"
DIPPED = shader(STONE + SOAKED + TIDE + """
fn shade(uv: vec2<f32>) -> vec4<f32> { let dry = stone(uv); return vec4(mix(dry, soaked(dry), under(uv)), 1.0); }""", line=LINE)
UNDER = shader(TIDE + "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(under(uv)), 1.0); }", line=LINE)

PEBBLE = material(color_texture=texture(DRY, 1024, 512), roughness=0.85)
STONES = [
    ("Dry", "roughness=0.85", PEBBLE),
    ("A coat", "clearcoat=1", replace(PEBBLE, clearcoat=1, clearcoat_roughness=0.04)),
    ("A coat, and darker", "clearcoat=1\ncolor_texture=WET",
     replace(PEBBLE, clearcoat=1, clearcoat_roughness=0.04, color_texture=texture(WET, 1024, 512))),
    ("Half dipped", "clearcoat_texture=UNDER\ncolor_texture=DIPPED",
     replace(PEBBLE, clearcoat=1, clearcoat_roughness=0.04, clearcoat_texture=texture(UNDER, 1024, 512),
             color_texture=texture(DIPPED, 1024, 512))),
]


def pebble(u, v):
    """A flat egg, a little uneven. Its texture runs from one end to the other, and is wrapped round it with the seam behind."""
    along, turn = pi * np.asarray(u, float), tau * (np.asarray(v, float) - 0.5)
    x, y, z = -np.cos(along), -np.sin(along) * np.sin(turn), np.sin(along) * np.cos(turn)
    worn = 1 + 0.04 * np.sin(2.1 * x + 1.3 * y + 0.6) + 0.02 * np.sin(2.7 * y - 2.2 * z + 1)
    return 0.92 * worn * x, 0.56 * worn * y + 0.05 * x, 0.70 * worn * z


def wet(environment, lamps, wide: float = 1360, high: float = 236):
    form = skin(pebble, 160, 100)
    apart = 2.35
    unit = wide / len(STONES) / apart
    stones = [group(model(form, material=made), position=(apart * (place - (len(STONES) - 1) / 2), 0.55, 0), rotation=(0, -0.35, 0.04))
              for place, (*_, made) in enumerate(STONES)]
    return box(
        kit.studio(*stones, plane(30, 30, position=(0, 0, 0), rotation=(-pi / 2, 0, 0), material=material("#b9b6ae", roughness=0.9)),
                   camera((0, 9.5, 24), (0, 0.60, 0), orthographic=high / unit),
                   environment=environment, lamps=lamps, width=wide, height=high, flex_shrink=0),
        row(*(box(text(name, font_size=13, font_weight=700), text(code, font_family=kit.MONO, font_size=10.5, line_height=1.35),
                  width=wide / len(STONES), gap=3)
              for name, code, _ in STONES)), gap=10)
