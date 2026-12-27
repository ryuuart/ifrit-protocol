"""The things on the table that are not a form in coats: a worn tray, a cased tumbler, a leaf, a jade disc, a candle, a lantern."""

from collections.abc import Callable
from dataclasses import replace
from math import cos, pi, radians, sin, sqrt, tau

import numpy as np

from sigil import Gradient, Graphics, paths, shapes, solids
from sigil.compositor import shader, stack
from sigil.signals import computed
from sigil.surface import normal
from sigil.world import cuboid, cylinder, group, lumens, material, model, plane, point_light, torus

from surface_layers.coats import clouds, velvet, worn
from surface_layers.forms import Form, skin, through, turned
from surface_layers.light import shade

BLACK = "#0d0b0a"


def ink(color: str = "#1b1a19"):
    return material(color, roughness=0.6)


# The tray. Vermilion was laid over black, and hands have taken it off where they rub.

DISH = through([(0.0, 0.04), (0.2, 0.04), (0.42, 0.04), (0.455, 0.05), (0.54, 0.115), (0.625, 0.15), (0.645, 0.15), (0.645, 0.135),
                (0.6, 0.095), (0.48, 0.0), (0.44, 0.0), (0.43, 0.015), (0.2, 0.02), (0.0, 0.02)], 256)
FLOOR, LIP = (np.argmin(np.linalg.norm(DISH - np.array(point), axis=1)) / 255 for point in ((0.445, 0.045), (0.637, 0.153)))
PETALS = 8


def dish(u, v):
    radius, height = (np.interp(v * 255, np.arange(256), DISH[:, axis]) for axis in (0, 1))
    around = tau * (u - 0.5)
    folded = 0.055 * (1 - np.abs(np.sin(around * PETALS / 2))) ** 3 * np.clip((radius - 0.44) / 0.16, 0, 1)
    return radius * (1 - folded) * np.sin(around), height + 0.25 * folded, radius * (1 - folded) * np.cos(around)


TRAY = Form(dish, fine=(200, 320))

RUBBED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let place = uv.y * 63.0;
    let low = u32(place);
    let radius = mix(params.radii[low].x, params.radii[min(low + 1u, 63u)].x, fract(place));
    let around = 6.2831853 * (uv.x - 0.5);
    let at = radius * vec2(sin(around), cos(around));
    let wiped = vec2(at.x * 0.96 + at.y * 0.28, at.y * 0.96 - at.x * 0.28);     // a cloth goes one way
    let streak = 0.55 * noise(wiped * vec2(9.0, 62.0) + 40.0) + 0.45 * noise(wiped * vec2(26.0, 190.0) + 9.0);
    let patches = noise(wiped * vec2(5.0, 11.0) + 3.0);
    let inside = 1.0 - smoothstep(params.floor - 0.02, params.floor + 0.02, uv.y);
    let ring = exp(-pow((uv.y - params.floor + 0.022) / 0.016, 2.0)) * smoothstep(0.40, 0.62, noise(vec2(around * 3.2, 7.0)));
    let edge = exp(-pow((uv.y - params.lip) / 0.013, 2.0)) * (0.75 + 0.5 * noise(vec2(around * 9.0, 2.0)));
    let fold = pow(1.0 - abs(sin(around * params.petals * 0.5)), 14.0) * smoothstep(params.floor, params.lip, uv.y);
    let rubbed = inside * (0.50 * streak + 0.42 * patches) + 0.9 * ring * (0.6 + 0.6 * streak) + 1.1 * edge + 0.75 * fold;
    return vec4(vec3(smoothstep(0.545, 0.60, rubbed) * step(uv.y, params.lip + 0.05)), 1.0);
}
""", radii=[(float(radius),) for radius in np.interp(np.linspace(0, 255, 64), np.arange(256), DISH[:, 0])], floor=float(FLOOR), lip=float(LIP),
                petals=PETALS)
LEFT = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let kept = 1.0 - sample(input0, uv).r;
    let red = mix(vec3(0.74, 0.150, 0.060), vec3(0.58, 0.090, 0.040), sample(input1, uv).r);
    return vec4(red * kept, kept);
}
""", RUBBED, clouds(frequency=(0.004, 0.02), octaves=5, seed=6))
POLISHED = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(mix(0.42, 0.16, sample(input0, uv).r)), 1.0); }", RUBBED.blurred(9))


def tray():
    """A black tray in a skin of red that is cut away where it is rubbed, and smoother round about there."""
    fine = 4096, 2048
    red = material(color_texture=worn(LEFT, fine), alpha_mode="mask", roughness_texture=worn(POLISHED),
                   normal_texture=worn(normal(RUBBED.blurred(1.5), depth=-3), (2048, 1024)))
    black = material(BLACK, roughness=0.3, clearcoat=1, clearcoat_roughness=0.08)
    return group(model(skin(TRAY, 0, 1), material=black), model(skin(TRAY, 0, 1, 0.003), material=red))


def stood_tray(**placed):
    """The tray tipped to the camera on a black easel."""
    tip = radians(54)
    return group(group(tray(), position=(0, 0.645 * sin(tip) + 0.045, 0), rotation=(tip, 0, 0)),
                 *(cuboid(0.03, 1.1, 0.03, radius=0.008, position=(x, 0.46, -0.42), rotation=(-0.5, 0, 0), material=ink()) for x in (-0.24, 0.24)),
                 *(cuboid(0.035, 0.03, 0.5, radius=0.008, position=(x, 0.02, 0.05), material=ink()) for x in (-0.24, 0.24)),
                 *(cuboid(0.035, 0.10, 0.03, radius=0.008, position=(x, 0.06, 0.30), material=ink()) for x in (-0.24, 0.24)), **placed)


def cloth(**placed):
    """A length of velvet, thrown down in soft folds that cross each other, with no straight edge left in it."""
    def folded(u, v):
        x, z = 0.98 * (2 * u - 1), 0.60 * (2 * v - 1)
        one, other = x + 0.9 * z + 0.12 * np.sin(4 * z + 1), 1.3 * x - 0.5 * z + 0.25 * np.sin(3 * x + 2 * z)
        high = 0.10 * (0.5 + 0.5 * np.sin(5.2 * one)) ** 2.2 + 0.05 * (0.5 + 0.5 * np.sin(7.5 * other + 1)) ** 2
        level = np.clip(np.hypot(x / 0.42, (z + 0.02) / 0.34) - 0.7, 0, 1)                      # pressed flat under what stands on it
        return (x + 0.10 * np.sin(4 * z + x) + 0.05 * np.sin(9 * z), 0.012 + high * level,
                z + 0.09 * np.sin(4 * x + 0.6) + 0.04 * np.sin(9 * x))
    return model(skin(Form(folded, fine=(120, 240)), 0, 1), material=velvet(), **placed)


# The tumbler. A skin of ruby lies over clear glass, and is ground away wherever a wheel went in.

WALL = [(0.02, 0.19), (0.22, 0.20), (0.285, 0.27), (0.315, 0.55), (0.375, 1.02), (0.40, 1.14), (0.413, 1.152), (0.426, 1.14), (0.405, 1.02),
        (0.345, 0.55), (0.325, 0.2), (0.335, 0.05), (0.31, 0.0), (0.02, 0.0)]
GLASS = turned(WALL, inside=7, under=2, fine=(220, 240))
# The far wall as it is seen from inside. A body of glass shows no other part of itself, so this is one more.
FAR = replace(GLASS, at=lambda u, v: GLASS.at(1 - u, v), side=(-0.25, 0.25))
CUT = shader("""
fn lens(at: vec2<f32>, count: f32, shift: f32, middle: f32, size: vec2<f32>) -> f32 {
    let across = (fract(at.x * count + shift) - 0.5) / count * params.round;
    return 1.0 - length(vec2(across, at.y - middle) / size);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = vec2(uv.x, (uv.y - params.outside) / params.span);
    var deep = lens(at, 10.0, 0.0, 0.235, vec2(0.106, 0.135));
    deep = max(deep, lens(at, 10.0, 0.5, 0.455, vec2(0.066, 0.075)));
    deep = max(deep, 0.35 * lens(at, 20.0, 0.25, 0.745, vec2(0.036, 0.185)));
    return vec4(vec3(select(0.0, sqrt(max(deep, 0.0)), at.y > 0.0 && at.y < 1.0)), 1.0);
}
""", outside=-GLASS.body[0] / (GLASS.body[1] - GLASS.body[0]), span=1 / (GLASS.body[1] - GLASS.body[0]), round=2.2)
RUBY = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let clear = max(smoothstep(0.02, 0.16, sample(input0, uv).r), 1.0 - step(params.outside + 0.012, uv.y));
    return vec4(mix(vec3(0.62, 0.010, 0.030), vec3(1.0), clear), 1.0);
}
""", CUT, outside=-GLASS.body[0] / (GLASS.body[1] - GLASS.body[0]))


def tumbler(**placed):
    fine = 2048, 2048
    made = material(transmission=1, roughness=0, thickness=0.3, color_texture=worn(RUBY, fine),
                    normal_texture=worn(normal(CUT.blurred(1.2), depth=-70), fine))
    behind = material(transmission=1, roughness=0, specular=0.4, color_texture=worn(RUBY, fine))
    return group(model(skin(FAR, 0, 1), material=behind, cast_shadow=False),
                 model(skin(GLASS, *GLASS.body), material=made, cast_shadow=False), **placed)


def carded(wide: float, high: float, apart: float, **placed):
    """A ruled card on a foot, with the shade it stands in, for glass to stand before."""
    drawn = ruled(round(200 * wide), round(200 * high), 200 * apart)
    return group(plane(wide, high, position=(0, 0.04 + high / 2, 0.012), material=material(color_texture=drawn, roughness=1)),
                 cuboid(wide, high, 0.02, position=(0, 0.04 + high / 2, 0), material=ink()),
                 cuboid(wide + 0.08, 0.045, 0.14, radius=0.012, position=(0, 0.0225, 0.01), material=ink()), shade(1.35 * wide, 0.5), **placed)


def stained(turn: Callable, **placed):
    """The light that has come through the tumbler, red on the ground away from the key, which goes round as the studio is turned by ``turn``."""
    pen = Graphics(256, 128)
    pen.no_stroke()
    with pen.state():
        pen.scale(1, 0.5)
        pen.fill(Gradient.radial(128, 128, 128, [("rgb(120 6 14 / 0.72)", 0), ("rgb(120 6 14 / 0.60)", 0.55), ("rgb(120 6 14 / 0)", 1)]))
        pen.circle(128, 128, 128)
    light = plane(1.75, 0.72, position=(0.80, 0.006, 0), rotation=(-pi / 2, 0, 0), cast_shadow=False,
                  material=material(color_texture=pen, unlit=True, alpha_mode="blend"))
    return group(group(light, rotation=(0, computed(lambda: radians(40) + turn()), 0)), **placed)


def ruled(wide: float, high: float, apart: float) -> Graphics:
    """White card with thin lines down it, one of them red, for glass to bend."""
    pen = Graphics(wide, high)
    pen.clear("#dedbd4")
    pen.no_stroke()
    lines = round(wide / apart)
    for line in range(lines):
        pen.fill("#e4002b" if line == lines // 2 else "#2a2a2a")
        pen.rect((line + 0.5) * apart - 0.06 * apart, 0, 0.12 * apart, high)
    return pen


# The leaf. Its blade lets light through and its veins, which are thicker, do not: two sheets, one before the other.

EDGE = through([(0, 1.0), (0.04, 0.90), (0.12, 0.77), (0.3, 0.63), (0.5, 0.585), (0.68, 0.60), (0.82, 0.65), (0.91, 0.62), (0.965, 0.42), (1.0, 0.13)], 200)


def blade_at(u, v):
    turn = 2 * u - 1
    reach = np.interp(np.abs(turn), EDGE[:, 0], EDGE[:, 1]) * v
    x, y = reach * np.sin(pi * turn), -reach * np.cos(pi * turn)
    return x, y, 0.5 * x * x - 0.16 * (y - 0.1) ** 2 + 0.014 * np.sin(9 * pi * turn) * v ** 3


BLADE = Form(blade_at, fine=(60, 260))
LEAF = 2048, 2048
PLAIN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let place = abs(2.0 * uv.x - 1.0) * 63.0;
    let low = u32(place);
    let reach = uv.y * mix(params.edge[low].x, params.edge[min(low + 1u, 63u)].x, fract(place));
    let turn = 3.14159265 * (2.0 * uv.x - 1.0);
    return sample(input0, vec2(0.5, 0.44) + 0.5 * reach * vec2(sin(turn), cos(turn)));
}
"""


def rib(pen: Graphics, line, wide: float, end: float = 0.12):
    """A stroke that thins from its root to its end."""
    line = np.array(line, float)
    way = np.gradient(line, axis=0)
    aside = np.stack([-way[:, 1], way[:, 0]], 1) / np.linalg.norm(way, axis=1)[:, None]
    half = (wide / 2 * np.linspace(1, end, len(line)))[:, None]
    pen.polygon([tuple(point) for point in np.vstack([line + aside * half, (line - aside * half)[::-1]])])


def veins() -> Graphics:
    """Three ribs from where the stalk is, ribs that leave those in pairs and curve toward the tip, and finer ones between."""
    size = LEAF[0]
    pen = Graphics(size, size)
    pen.clear("black")
    pen.no_stroke()
    root = np.array([0.0, 0.0])

    def drawn(line):
        return [(size * (0.5 + 0.5 * x), size * (0.44 + 0.5 * y)) for x, y in line]

    def bent(start, toward, bend, count=24):
        start, toward, bend = (np.array(each, float) for each in (start, toward, bend))
        steps = np.linspace(0, 1, count)[:, None]
        return start + toward * steps + bend * steps ** 2

    main = [(root, np.array([0, 0.92]), 7, 0.05)] + [(root, np.array([0.40 * side, -0.52]), 4, 0.09) for side in (-1, 1)]
    ribs = []
    for start, toward, count, first in main:
        ribs.append((bent(start, toward, (0, 0)), 34))
        long = np.linalg.norm(toward)
        ahead = toward / long
        for index in range(count):
            share = first + (0.88 - first) * index / count
            for side in (-1, 1):
                out = np.array([-ahead[1], ahead[0]]) * side
                reach = (0.66 if long > 0.7 else 0.42) * (1 - 0.72 * share)
                ribs.append((bent(start + toward * share, reach * (0.86 * out + 0.42 * ahead), 0.20 * reach * ahead), 17))
    pen.fill("rgb(120 120 120)")
    for line, wide in ribs:
        if wide == 34:
            continue
        for at in (int(finer * 23 / 8) for finer in range(1, 8)):
            go = line[at + 1] - line[at]
            go = go / np.linalg.norm(go)
            for side in (-1, 1):
                away = np.array([-go[1], go[0]]) * side
                rib(pen, drawn(bent(line[at], 0.075 * (0.8 * away + 0.6 * go), 0.03 * go, 10)), 5, 0.4)
    pen.fill("white")
    for line, wide in ribs:
        rib(pen, drawn(line), wide)
    pen.circle(size * 0.5, size * 0.44, 40)
    return pen


def on_leaf(drawing):
    return shader(PLAIN, drawing, edge=[(float(reach),) for reach in np.interp(np.linspace(0, 1, 64), EDGE[:, 0], EDGE[:, 1])])


VEINS = on_leaf(stack(veins()))
GREEN = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let mottled = sample(input1, uv).r;
    let fine = sample(input0, uv).r;
    return vec4(mix(mix(vec3(0.33, 0.52, 0.10), vec3(0.45, 0.62, 0.15), mottled), vec3(0.20, 0.34, 0.09), 0.7 * fine), 1.0);
}
""", VEINS, clouds(frequency=0.02, octaves=4, seed=4))
RIBS = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let thick = smoothstep(0.68, 0.80, sample(input0, uv).r);
    return vec4(vec3(0.47, 0.44, 0.27) * thick, thick);
}
""", VEINS)


def leaf(**placed):
    blade = material(color_texture=worn(GREEN, LEAF), roughness=0.42, double_sided=True, diffuse_transmission=0.8,
                     normal_texture=worn(normal(VEINS.blurred(7), depth=5), LEAF))
    ribs = material(color_texture=worn(RIBS, LEAF), alpha_mode="mask", roughness=0.5, double_sided=True,
                    normal_texture=worn(normal(VEINS.blurred(3), depth=8), LEAF))
    return group(model(skin(BLADE, 0.002, 1), material=blade), model(skin(BLADE, 0.002, 1, 0.004), material=ribs, cast_shadow=False), **placed)


# The jade: a disc with a hole, carved all over in grain. It is lightest where it is thinnest, which here is drawn.

DISC, HOLE = 0.5, 0.115


def grain() -> Graphics:
    pen = Graphics(1024, 1024)
    pen.clear("black")
    pen.no_stroke()
    pen.fill("white")
    pen.circle(512, 512, 512)
    pen.fill("black")
    pen.circle(512, 512, 478)
    pen.fill("white")
    pen.circle(512, 512, 512 * (HOLE / DISC) + 34)
    pen.fill("rgb(190 190 190)")
    for line in range(-9, 10):
        for place in range(-9, 10):
            x, y = 52 * (place + 0.5 * (line % 2)), 45 * line
            if 512 * HOLE / DISC + 58 < sqrt(x * x + y * y) < 452:
                pen.circle(512 + x, 512 + y, 15)
    return pen


GRAIN = stack(grain()).blurred(5)
DEPTH = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let deep = params.least + params.more * sample(input0, uv).r + 0.9 * (sample(input1, uv).r - 0.5);
    return vec4(pow(params.color.rgb, vec3(max(deep, 0.05))), 1.0);
}
"""
JADE = shader(DEPTH, GRAIN, clouds(("black", 0.3), ("white", 0.7), frequency=0.006, octaves=5, seed=14), color="#b4d3a0", least=0.7, more=1.7)


def jade(**placed):
    ring = paths.subtract(shapes.circle(radius=DISC), shapes.circle(radius=HOLE))
    made = material(color_texture=worn(JADE, (1024, 1024)), normal_texture=worn(normal(GRAIN, depth=8), (1024, 1024)), roughness=0.3,
                    diffuse_transmission=0.85, clearcoat=0.7, clearcoat_roughness=0.06)
    return model(solids.extrude(ring, 0.07, bevel_size=0.012, bevel_segments=4), material=made, cast_shadow=False, **placed)


def stood_jade(**placed):
    foot = cuboid(0.62, 0.05, 0.26, radius=0.015, position=(0, 0.025, 0), material=ink())
    prongs = [cuboid(0.05, 0.3, 0.05, radius=0.012, position=(0.27 * side, 0.17, 0), rotation=(0, 0, -0.32 * side), material=ink())
              for side in (-1, 1)]
    return group(foot, *prongs, jade(position=(0, DISC + 0.09, 0)), **placed)


# Wax, and paper.

RISE = 0.92
STUMP = turned([(0.02, 0.84), (0.12, 0.845), (0.19, 0.87), (0.222, 0.91), (0.242, 0.92), (0.256, 0.90), (0.26, 0.8), (0.262, 0.4), (0.268, 0.03),
                (0.25, 0.0), (0.02, 0.0)], fine=(120, 120))


def runs(u, v):
    """The stump with one run of wax down its side, a little to the left of the front."""
    x, y, z = STUMP.at(u, v)
    aside = (u - 0.42) / 0.024
    swollen = 0.05 * np.exp(-aside ** 2) * np.clip((y - 0.32) / 0.1, 0, 1) * np.clip((0.95 - y) / 0.06, 0, 1) * (1 + 0.8 * np.exp(-((y - 0.40) / 0.05) ** 2))
    around = tau * (u - 0.5)
    return x + swollen * np.sin(around), y, z + swollen * np.cos(around)


# How much wax a level look goes through, front to back: a whole chord of the stump below the pool, and two thin walls at the lip.
WAX = shader("""
fn chord(radius: f32, aside: f32) -> f32 { return sqrt(max(radius * radius - aside * aside, 0.0)); }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let place = uv.y * 63.0;
    let low = u32(place);
    let at = mix(params.line[low].xy, params.line[min(low + 1u, 63u)].xy, fract(place));
    let aside = at.x * sin(6.2831853 * (uv.x - 0.5));
    let hollow = 0.235 * smoothstep(0.76, 0.88, at.y);
    let deep = (chord(at.x, aside) - chord(hollow, aside)) / 0.262;
    return vec4(pow(params.color.rgb, vec3(0.55 + 2.6 * max(deep, 0.0))), 1.0);
}
""", line=[(float(np.hypot(x, z)), float(y)) for x, y, z in (STUMP.at(np.array(0.5), np.array(at)) for at in np.linspace(0, 1, 64))], color="#f0dcbd")


def wax():
    return material(color_texture=worn(WAX), roughness=0.42, diffuse_transmission=0.8, clearcoat=0.25, clearcoat_roughness=0.3)


def stump(**placed):
    return model(skin(Form(runs, fine=(140, 220)), 0, 1), material=wax(), cast_shadow=False, **placed)


FLAME = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let hot = mix(vec3(1.0, 0.62, 0.20), vec3(1.0, 0.93, 0.70), smoothstep(0.0, 0.42, uv.y));
    return vec4(mix(hot, vec3(0.42, 0.36, 0.55), smoothstep(0.72, 1.0, uv.y)), 1.0);
}
""")


def candle(**placed):
    """Lit: a flame over the pool, and in the wax beneath it a second lamp for the light that the wax hands down."""
    flame = turned([(0.0, 1.17), (0.012, 1.12), (0.03, 1.05), (0.036, 1.0), (0.024, 0.955), (0.0, 0.94)], fine=(40, 24))
    return group(
        stump(), cylinder(0.008, 0.12, position=(0, 0.9, 0), material=ink()),
        model(skin(flame, 0, 1), material=material(color_texture=worn(FLAME, (16, 256)), unlit=True), cast_shadow=False),
        point_light((0, 0.70, 0), color="#ff9a45", intensity=lumens(5200, 0.3), range=1.6, radius=0.03),
        point_light((0, 1.06, 0), color="#ffb765", intensity=lumens(900, 1), range=4, radius=0.04), **placed)


def sprig(**placed):
    """A stem with seven leaves on a foot."""
    dark = ink()
    one = solids.extrude(shapes.ellipse(radius_x=0.075, radius_y=0.19), 0.01)
    leaves = [(0, 0.48, 0), *((side * 0.15, y, side) for y in (-0.27, 0.03, 0.28) for side in (-1, 1))]
    return group(cuboid(0.025, 1.1, 0.01, position=(0, -0.07, 0), material=dark),
                 *(model(one, position=(x, y, 0), rotation=(0, 0, radians(-55 * side)), material=dark) for x, y, side in leaves), **placed)


GORES = 12
OVERLAPS = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let half = 0.055 / max(sin(3.14159265 * uv.y), 0.12);
    let lapped = smoothstep(half, half - 0.006, abs(fract(uv.x * params.gores + 0.5) - 0.5));
    let fibre = 0.24 * (sample(input0, uv).r - 0.5);
    return vec4(pow(params.color.rgb, vec3(1.0 + fibre)) * mix(vec3(1.0), params.second.rgb, lapped), 1.0);
}
""", clouds(frequency=(0.03, 0.05), octaves=5, seed=5), color="#e6d3ab", second="#c4baa2", gores=GORES)     # half of what comes through one


def globe(u, v):
    down, around = pi * (0.06 + 0.88 * v), tau * (u - 0.5)
    wide = 0.5 * np.sin(down)
    return wide * np.sin(around), 0.5 * np.cos(down), wide * np.cos(around)


def lantern(**placed):
    """A globe pasted together of gores of paper, each a little over the next, on rings of wire."""
    paper = material(color_texture=worn(OVERLAPS, (2048, 1024)), roughness=0.9, diffuse_transmission=0.85)
    heights = [0.5 * cos(pi * (0.06 + 0.88 * at / 8)) for at in range(9)]
    rings = [torus(sqrt(0.25 - y * y) - 0.006, 0.0045, position=(0, y, 0), material=ink()) for y in heights]
    return group(model(skin(Form(globe, fine=(80, 120)), 0, 1), material=paper, cast_shadow=False), *rings, **placed)
