"""The guard of a sword, 56 by 54: iron, with gold laid on, silver let in, and a collar of copper round the slot of the blade."""

from math import atan2, cos, pi, radians, sin, tan, tau

import numpy as np

from sigil import Graphics, Path, paths, shapes, solids
from sigil.compositor import shader
from sigil.surface import normal
from sigil.world import cuboid, group, material, model, texture

from metal_linework.light import shade
from metal_linework.lines import bowed, swept
from metal_linework.platings import plain

IRON = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    let gold = sample(input0, uv).r;
    let silver = sample(input0, uv).g;
    let seam = sample(input0, uv).b;
    let cut = abs(fract(vec2(at.x + at.y, at.x - at.y) * 1.5) - 0.5) * 2.0;
    let tooth = min(cut.x, cut.y);
    let rust = noise(at * 0.5) * 0.5 + noise(at * 2.2) * 0.3 + noise(at * 6.0) * 0.2;
    let rubbed = smoothstep(0.62, 0.74, noise(at * 1.1 + 7.0) * 0.7 + 0.3 * tooth + 0.06);
    let leaf = gold * (1.0 - 0.8 * rubbed * (1.0 - tooth));
    %s
}
"""
IRON_WORDS = {
    "color": "let iron = mix(vec3(0.17, 0.125, 0.10), vec3(0.30, 0.18, 0.12), smoothstep(0.45, 0.75, rust)); "
             "return vec4(mix(mix(iron, vec3(0.88, 0.86, 0.82), silver), vec3(0.93, 0.72, 0.36), leaf), 1.0);",
    "metallic": "return vec4(vec3(max(max(silver, leaf), 0.55 - 0.4 * smoothstep(0.5, 0.75, rust))), 1.0);",
    "roughness": "return vec4(vec3(mix(0.62 + 0.2 * rust, 0.27, max(silver, leaf))), 1.0);",
}
IRON_RISES = "return vec4(vec3(0.45 + 0.16 * rust + 0.10 * tooth * (1.0 - silver) + 0.28 * gold - 0.3 * seam * (1.0 - silver)), 1.0);"


def lobed(size: float) -> Path:
    turn = np.linspace(0, tau, 181)[:-1]
    radius = size * (1 - 0.045 * np.cos(4 * turn))
    return Path.polygon(np.stack([28.1 * radius * np.cos(turn), 26.2 * radius * np.sin(turn)], 1))


def vine(pen: Graphics, waves=11, high=2.1):
    """A stem that runs once round the plate in waves, a scroll in the hollow of each and a leaf where it leaves the stem."""
    ground = lobed(0.725)
    long = ground.length()
    base = np.array([ground.point_at_length(far) for far in np.linspace(0, long, 40 * waves, endpoint=False)])
    out = np.stack([np.sin(base[:, 2]), -np.cos(base[:, 2])], 1)
    stem = base[:, :2] + out * high * np.sin(tau * waves * np.arange(len(base)) / len(base))[:, None]
    pen.no_fill()
    pen.stroke_width(0.6)
    pen.path(Path.polygon(stem))
    along = np.linspace(0, 1, 50)
    for half in range(2 * waves):
        side = 1 if half % 2 == 0 else -1       # the stem stands out of the ring here, and then into it
        middle, root = base[20 * half + 10], stem[20 * half + 2]
        heart = middle[:2] - out[20 * half + 10] * side * 0.25 * high
        away = root - heart
        turn = atan2(away[1], away[0]) + side * -1 * tau * 1.3 * along
        radius = np.hypot(*away) * (1 - 0.84 * along ** 0.8)
        scroll = heart + np.stack([radius * np.cos(turn), radius * np.sin(turn)], 1)
        pen.no_fill()
        pen.stroke_width(0.46)
        pen.path(Path.polygon(scroll, closed=False))
        pen.no_stroke()
        pen.fill("red")
        pen.circle(*scroll[-1], 0.42)
        way, leaf = (scroll[17] - scroll[13]) / np.hypot(*(scroll[17] - scroll[13])), scroll[15]
        apart = (leaf - heart) / np.hypot(*(leaf - heart))
        pen.path(shapes.curve([leaf + apart * far + way * on for far, on in ((0, -0.3), (0.7, 0.1), (1.5, 1.2), (0.5, 0.9))], closed=True))
        pen.stroke("red")


def guard():
    slot = shapes.curve([(0, -13.5), (3.3, -11.5), (3.9, 0), (3.1, 12.2), (0, 13.6), (-3.1, 12.2), (-3.9, 0), (-3.3, -11.5)], closed=True)
    knife = shapes.curve([(11, -7.5), (14.6, -5), (15.2, 0), (14.6, 5), (11, 7.5), (8.6, 4.5), (8, 0), (8.6, -4.5)], closed=True)
    plate = paths.subtract(lobed(1), slot, knife, knife.transformed((-1, 0, 0, 1, 0, 0)))
    x, y, wide, high = plate.bounds()
    laid = Graphics(wide, high)                 # gold in red, silver in green, and in blue the seam round what is let in
    laid.clear("black")
    laid.translate(-x, -y)
    laid.no_fill()
    for color, width in (("blue", 1.05), ("cyan", 0.8)):
        laid.stroke(color)
        laid.stroke_width(width)
        laid.path(lobed(0.885))
    laid.stroke("red")
    vine(laid)
    drawn = lambda read: shader(IRON % read, laid, size=(wide, high))
    worn = lambda drawing: texture(drawing, wide, high, density=12)
    face = material(**{f"{word}_texture": worn(drawn(read)) for word, read in IRON_WORDS.items()},
                    normal_texture=worn(normal(drawn(IRON_RISES), depth=0.32)))
    return group(
        model(solids.extrude(plate, 3.6, bevel_size=0.35, parts="front"), material=face),
        model(solids.extrude(plate, 3.6, bevel_size=0.35, parts=("sides", "back")), material=material("#3a2c25", metallic=0.5, roughness=0.6)),
        model(swept(lobed(0.965), bowed(3.4, 1.7)), rotation=(pi / 2, 0, 0), position=(0, 0, 1.7),
              material=material("#4a382e", metallic=0.75, roughness=0.42)),
        model(swept(slot, bowed(1.1, 0.55)), rotation=(pi / 2, 0, 0), position=(0, 0, 1.75), material=plain("Copper", 0.3)))


def leaning(lean=radians(52), low=25.2):
    """The guard on its rim, against a block of walnut."""
    walnut = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * vec2(70.0, 16.0);
    let ring = noise(vec2(at.x * 0.04, at.y * 0.8 + 1.5 * noise(at * vec2(0.03, 0.1))));
    let wood = mix(vec3(0.20, 0.115, 0.065), vec3(0.42, 0.26, 0.155), ring * 0.8 + 0.2 * noise(at * vec2(0.1, 4.0)));
    return vec4(wood * (1.0 - 0.45 * smoothstep(0.62, 0.8, noise(at * vec2(0.5, 9.0)))), 1.0);
}
""")
    behind = 13 * tan(lean) + 2.6
    return group(
        group(guard(), position=(0, low * cos(lean) + 1.2, -low * sin(lean)), rotation=(-lean, 0, 0)), shade(0, 0, 30, 7, corner=40),
        cuboid(60, 13, 14, radius=0.8, position=(0, 6.5, -behind - 7), material=material(
            color_texture=texture(walnut, 70, 16, density=10), roughness=0.55, clearcoat=0.3, clearcoat_roughness=0.3)),
        shade(0, -behind - 7, 62, 16))
