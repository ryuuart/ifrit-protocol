"""A brooch, 46 across: silver, parcel gilt, with a plait in niello, filigree and four cells of glass."""

from math import cos, pi, sin, sqrt, tau

import numpy as np

from sigil import Graphics, Path, paths, solids
from sigil.compositor import shader, stack
from sigil.surface import normal
from sigil.world import group, lathe, material, model, texture

from metal_linework.light import FLAT
from metal_linework.lines import beaded, grains, swept, twisted
from metal_linework.platings import plain

ROUND = 23


def dome(x, y):
    return 3 * (1 - (np.asarray(x) ** 2 + np.asarray(y) ** 2) / ROUND ** 2)


def turned(points, turn: float, x=0.0, y=0.0) -> np.ndarray:
    points = np.asarray(points, float)
    return np.stack([points[:, 0] * cos(turn) - points[:, 1] * sin(turn) + x, points[:, 0] * sin(turn) + points[:, 1] * cos(turn) + y], 1)


def ess(size: float, hand=1) -> np.ndarray:
    """Two scrolls that part from the middle of an S."""
    along = np.linspace(0, 1, 60)
    turn, radius = tau * 1.45 * along, size * (1 - 0.8 * along)
    one = np.stack([hand * (radius * np.cos(turn) - size), -radius * np.sin(turn)], 1)
    return np.vstack([one[::-1], -one[1:]])


def niello(inner: float, outer: float, loops=36):
    """A band ground level, with a plait of silver left in black sulphide, which is half a metal."""
    long, high = pi * (inner + outer), outer - inner
    x = np.linspace(0, long, 40 * loops)
    plait = [Path.polygon(np.stack([x, high / 2 + side * 0.31 * high * np.sin(pi * loops * x / long)], 1), closed=False) for side in (1, -1)]

    def drawn(silver: str, black: str) -> Graphics:
        pen = Graphics(long, high)
        pen.clear(black)
        paths.weave(pen, plait, [(silver, 0.72), (black, 1.1)])
        pen.no_stroke()
        pen.fill(silver)
        for y in (0, high - 0.3):
            pen.rect(0, y, long, 0.3)
        for at in range(loops):
            pen.circle((at + 0.5) * long / loops, high / 2, 0.22)
        return pen

    worn = lambda drawing: texture(drawing, long, high, density=12)
    return lathe([(each, float(dome(each, 0)) + 0.05) for each in (inner, outer)], segments=160, material=material(
        color_texture=worn(drawn("#e9e6de", "#23262c")), metallic_texture=worn(drawn("white", "#5a5a5a")),
        roughness_texture=worn(drawn("#3a3a3a", "#5c5c5c")), normal_texture=worn(normal(drawn("white", "#999999"), depth=0.05))))


PUNCHED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let radius = mix(params.inner, params.outer, uv.y);
    let row = floor(radius / 0.62);
    let count = floor(6.2832 * (row + 0.5));
    let turn = uv.x * count + 0.5 * (row % 2.0);
    let away = length(vec2(fract(turn) - 0.5, fract(radius / 0.62) - 0.5) + 0.12 * (vec2(chance(vec2(floor(turn), row)),
                      chance(vec2(floor(turn), row + 50.0))) - 0.5)) * 0.62;
    let cut = smoothstep(0.09, 0.02, abs(away - 0.17));    // a ring for each blow of a hollow punch
    return vec4(mix(params.high.rgb, params.low.rgb, cut), 1.0);
}
"""
FOILED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * vec2(params.wide, params.deep);
    let waffle = abs(fract(vec2(at.x + at.y, at.x - at.y) * 0.85) - 0.5) * 2.0;
    let foil = smoothstep(0.72, 0.98, max(waffle.x, waffle.y));
    let depth = sample(input0, uv).r;           // the glass is thickest where it is drawn up against a wall, and darkest there
    return vec4(params.glass.rgb * mix(1.0, 2.6, foil) * mix(1.25, 0.3, smoothstep(0.02, 0.5, depth)) + 0.035 * foil, 1.0);
}
"""


def cell(outline: Path, glass: str, base: float, high=0.8):
    """A cloison, a strip stood on its edge and bent round, and glass over a stamped foil, drawn up its sides as it cooled."""
    wall = [(0.08, 0), (0.08, high), (-0.08, high), (-0.08, 0)]
    inner = paths.offset(outline, -0.08)
    x, y, wide, deep = inner.bounds()
    low = Graphics(160, 160)
    low.clear("white")
    low.no_stroke()
    low.fill("black")
    low.path(inner.transformed((160 / wide, 0, 0, 160 / deep, -x * 160 / wide, -y * 160 / deep)))
    low = stack(low).blurred(11)
    drawn_up = normal(low, depth=16)
    pool = solids.extrude(inner.transformed((1, 0, 0, 1, -x - wide / 2, -y - deep / 2)), high - 0.25)
    return group(model(swept(outline, wall), material=plain("Gold", 0.16)),
                 model(pool, position=(x + wide / 2, (high - 0.25) / 2, y + deep / 2), rotation=FLAT, material=material(
                     color_texture=texture(shader(FOILED, low, glass=glass, wide=wide, deep=deep), wide, deep, density=24), metallic=0.4,
                     roughness=0.4, normal_texture=drawn_up, clearcoat=1, clearcoat_roughness=0.03, clearcoat_normal_texture=drawn_up)),
                 position=(0, base, 0))


def brooch():
    silver, gold = plain("Silver", 0.2), plain("Gold", 0.2)
    ring = lambda radius: Path.circle(0, 0, radius)
    plate = [*((radius, float(dome(radius, 0))) for radius in np.linspace(0, ROUND, 24)), (ROUND + 0.15, -0.5), (ROUND - 0.3, -0.9)]
    ground = lambda high, low: texture(shader(PUNCHED, inner=5, outer=14.6, high=high, low=low), 62, 9.6, density=16)
    bodies, dots = [lathe(plate, segments=128, material=material("#8d857b", metallic=1, roughness=0.42)), lathe(
        [(radius, float(dome(radius, 0)) + 0.03) for radius in np.linspace(5, 14.6, 12)], segments=128, material=material(
            metallic=1, color_texture=ground("#d9d4ca", "#3c3431"), roughness_texture=ground("#404040", "#a0a0a0"),
            normal_texture=texture(normal(shader(PUNCHED, inner=5, outer=14.6, high="white", low="black"), depth=0.07), 62, 9.6, density=16)))], []
    for radius, width, strand, made in ((22.4, 1.15, beaded, silver), (21.1, 1.35, twisted, gold), (19.85, 1, beaded, silver),
                                        (14.3, 1, twisted, gold), (5.6, 1, beaded, silver), (4.75, 0.8, twisted, gold)):
        bodies.append(strand(ring(radius), width, made, dome))
    for quarter in range(4):
        side = turned([(-3.1, -13.1), (3.1, -13.1), (1, -6.9), (-1, -6.9)], quarter * pi / 2)
        bodies.append(cell(Path.polygon(side), ("#7a0c18", "#123c8c")[quarter % 2], float(dome(*side.mean(0))) - 0.15))
        between = quarter * pi / 2 + pi / 4
        for hand in (1, -1):
            bodies.append(twisted(Path.polygon(turned(ess(1.75, hand) + (2.35 * hand, -10.6), between), closed=False), 0.62, gold, dome))
        dots += [*turned([(0.6, -10.6), (4.1, -10.6), (-0.6, -10.6), (-4.1, -10.6), (0, -7.3), (-0.55, -8.2), (0.55, -8.2), (0, -13.2),
                          (-0.9, -13.3), (0.9, -13.3), (-4.9, -12.4), (4.9, -12.4)], between)]
    dots = np.array(dots)
    boss = [(radius, 2.7 + 2.1 * sqrt(max(0, 1 - (radius / 4.3) ** 2))) for radius in np.linspace(0, 4.3, 24)]
    return group(*bodies, niello(14.9, 19.2), grains(np.stack([dots[:, 0], dome(*dots.T) + 0.42, dots[:, 1]], 1), 0.5, silver),
                 lathe(boss, segments=96, material=plain("Silver", 0.09)))
