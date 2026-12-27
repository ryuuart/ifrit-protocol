"""Eight things that a maker would name, each with a layer on part of it and without that layer beside it.

A thing is made round its own middle, faces the viewer and stands on a rail
``FOOT`` under that middle. It says what it is made of as two materials, one a
layer apart, and at which spot of it the two are read.
"""

from collections.abc import Callable
from dataclasses import dataclass, fields, replace
from math import atan2, cos, degrees, pi, radians, sin, tau

import numpy as np

from sigil import Graphics, shapes, solids
from sigil.compositor import Node, shader
from sigil.kit import MONO, SANS
from sigil.surface import normal
from sigil.world import Material, Mesh, cuboid, cylinder, group, lathe, material, model, plane, sphere, texture, torus

from surface_lobes.optics import unit

FOOT = -1.3
LAMP = (0.45, 0.8)                              # how far up and how far toward the viewer the lamp stands, as it goes from side to side
BACK = atan2(*LAMP)                             # how far a face leans back that the lamp passes straight over
BLACKENED = material("#1a1a18", metallic=0.7, roughness=0.4)
CHROME = material("#d9dade", metallic=1, roughness=0.07)


@dataclass(frozen=True)
class Spot:
    """A place on a thing: where it is, which way its surface faces there and which way its texture runs."""

    at: np.ndarray
    out: np.ndarray
    along: np.ndarray


@dataclass(frozen=True, eq=False)
class Thing:
    name: str
    said: str
    build: Callable
    made: Material                              # what the ringed spot is made of, in numbers, with the layer
    bare: Material                              # and without it
    spot: Spot
    cut: str                                    # what its surface is seen to be, cut through
    even: float | None = None                   # how much light the outermost ring of its dial stands for, where its rings are even steps
    words: tuple[str, ...] = ()                 # what is added, where it is more than the two materials say


def added(made: Material, bare: Material) -> list[str]:
    """What one material says that another does not, as it is written."""
    def written(name: str, value) -> str:
        if name.endswith("rotation"):
            return f'"{degrees(value):g}deg"'
        return f"{value:g}" if isinstance(value, float) else f"{value!r}".replace("'", '"')

    return [f"{each.name}={written(each.name, getattr(made, each.name))}" for each in fields(Material)
            if getattr(made, each.name) != getattr(bare, each.name)]


# Forms.

def surveyed(at: Callable, u, v) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Where a surface is at a sheet of places, which way it faces there and which way its texture runs."""
    def points(across, down):
        return np.stack(np.broadcast_arrays(*at(u + across, v + down)), axis=-1).astype(float)

    step = 1e-4
    along, down = points(step, 0) - points(-step, 0), points(0, step) - points(0, -step)
    return points(0, 0), unit(np.cross(down, along)), unit(along)


def skin(at: Callable, columns: int, rows: int) -> Mesh:
    """A surface through ``at(u, v)``, which takes a whole sheet of places at once; its front is where u goes right as v goes down."""
    v, u = np.meshgrid(np.linspace(0, 1, rows + 1), np.linspace(0, 1, columns + 1), indexing="ij")
    points, facing, _ = surveyed(at, u, v)
    corner = np.arange(rows)[:, None] * (columns + 1) + np.arange(columns)
    below = corner + columns + 1
    faces = np.stack([corner, below, corner + 1, corner + 1, below, below + 1], axis=-1)
    return Mesh.triangles(points.reshape(-1, 3).tolist(), faces.ravel().tolist(), facing.reshape(-1, 3).tolist(),
                          np.stack([u, v], axis=-1).reshape(-1, 2).tolist())


def turned(points, rotation) -> np.ndarray:
    """Points turned about x, then y, then z, as a scene turns a body."""
    points = np.array(points, float)
    for (one, two), angle in zip(((1, 2), (2, 0), (0, 1)), rotation):
        first, second = points[..., one].copy(), points[..., two].copy()
        points[..., one], points[..., two] = first * cos(angle) - second * sin(angle), first * sin(angle) + second * cos(angle)
    return points


def passed_over(at: Callable, u, v, place=(0, 0, 0), rotation=(0, 0, 0)) -> Spot:
    """The spot of a surface, between two of ``u`` and two of ``v``, that the lamp passes straight over in the middle of its swing."""
    down, across = np.meshgrid(np.linspace(*v, 81), np.linspace(*u, 81), indexing="ij")
    points, facing, along = (turned(each.reshape(-1, 3), rotation) for each in surveyed(at, across, down))
    best = int(np.argmax(facing @ unit((0, *LAMP))))
    return Spot(points[best] + place, facing[best], along[best])


def post(top: float, x: float = 0, z: float = 0):
    """What a thing stands on: a rod with a foot on the rail."""
    return (cylinder(0.05, top - FOOT, position=(x, (top + FOOT) / 2, z), material=BLACKENED),
            cylinder(0.17, 0.07, position=(x, FOOT + 0.035, z), material=BLACKENED))


def smooth(low: float, high: float, at):
    share = np.clip((np.asarray(at, float) - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


# A car door. Flakes of aluminium lie in its paint, each tilted by a little, and a clear coat over that ends at a strip of tape.

FLAKES = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cell = floor(uv * params.flakes);
    let tilt = params.tilt * chance(cell + 31.0) * chance(cell + 7.0);
    let way = 6.2831853 * chance(cell);
    return vec4(0.5 + 0.5 * tilt * vec2(cos(way), sin(way)), 0.5 + 0.5 * sqrt(1.0 - tilt * tilt), 1.0);
}
""", flakes=(420, 300), tilt=0.55)
PEEL = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.waves;
    let slope = vec2(noise(at + vec2(0.1, 0.0)) - noise(at - vec2(0.1, 0.0)), noise(at + vec2(0.0, 0.1)) - noise(at - vec2(0.0, 0.1)));
    return vec4(0.5 + params.deep * slope, 1.0, 1.0);
}
""", waves=(58, 42), deep=0.06)                 # the skin of an orange, which a sprayed coat dries with
TAPED = 0.62                                    # how far across the door the coat comes


def door_skin(u, v):
    x, y = 2.6 * (u - 0.5), 1.0 - 2.1 * v
    crease = 0.07 * np.tanh(16 * (y - 0.30 - 0.05 * x))         # the line along a door that stiffens it
    return x, y, 0.14 - 0.09 * x ** 2 - 0.30 * (y + 0.25) ** 2 + crease - 0.10 * smooth(-0.45, -1.05, y)


def pressed() -> Graphics:
    """The outline of a door as it is pressed, blue on nothing: the wheel's arch behind, the shut line before, a hole for the lock."""
    pen = Graphics(1300, 1050)
    pen.no_stroke()
    pen.fill("#0e3f9e")
    outline = shapes.polygon([(70, 26), (1180, 26), (1262, 330), (1240, 560), (1090, 700), (985, 880), (960, 1024), (96, 1024), (40, 700)],
                             corner_radius=60)
    pen.path(outline)
    return pen


def door():
    sheet = replace(COATED, color="white", color_texture=pressed(), alpha_mode="mask", clearcoat_normal_texture=texture(PEEL, 1300, 1050),
                    normal_texture=texture(FLAKES, 2600, 2100),
                    clearcoat_texture=texture(shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(step(uv.x, params.end)), 1.0); }",
                                                     end=TAPED), 1300, 64))

    def tape(u, v):
        x, y, z = door_skin(TAPED - 0.004 + 0.042 * u, 0.028 + 0.944 * v)
        return x, y, z + 0.006

    crepe = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(0.5 + 0.5 * noise(uv * vec2(3.0, 190.0))), 1.0); }")
    x, y, z = door_skin(0.17, 0.235)
    lean = (radians(-6), 0, 0)
    return group(
        group(
            model(skin(door_skin, 150, 150), material=sheet),
            model(skin(tape, 4, 80), material=material("#dcc78e", roughness=0.85, normal_texture=texture(normal(crepe, depth=2), 80, 1000))),
            cuboid(0.46, 0.085, 0.07, radius=0.034, position=(x, y, z + 0.085), material=COATED),
            *(cuboid(0.05, 0.06, 0.1, position=(x + side, y, z + 0.03), material=BLACKENED) for side in (-0.16, 0.16)),
            position=(0, 0.02, 0.15), rotation=lean),
        *post(-0.9, -0.5, -0.05), *post(-0.9, 0.5, -0.05))


PAINT = material("#0e3f9e", metallic=0.9, roughness=0.42)
COATED = replace(PAINT, clearcoat=1.0, clearcoat_roughness=0.03)


# A record. Every number of it is read off one drawing, of where it is cut.

SIDE = 1200                                     # how large its drawings are
RINGED = """
fn ringed(uv: vec2<f32>) -> vec3<f32> {
    let at = uv * 2.0 - 1.0;
    let out = length(at);
    var cut = step(0.375, out) * step(out, 0.965);
    for (var index = 0u; index < params.lands_count; index++) {
        cut *= step(params.lands[index].y, abs(out - params.lands[index].x));
    }
    return vec3(at / max(out, 0.0001), cut);
}
"""
LANDS = dict(lands=[(0.86, 0.007), (0.745, 0.007), (0.66, 0.007), (0.565, 0.007), (0.47, 0.007)])   # how far out each gap is, and half its width
GROOVE = shader(RINGED + "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(ringed(uv).z), 1.0); }", **LANDS)
ACROSS = shader(RINGED + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let ring = ringed(uv);
    return vec4(0.5 + 0.5 * vec2(ring.x, -ring.y), ring.z, 1.0);
}
""", **LANDS)                                   # out from the middle, which is the way a groove throws light, and in blue how far
WORN = shader(RINGED + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let ring = ringed(uv);
    let out = length(uv * 2.0 - 1.0);
    let loud = 0.13 + 0.16 * noise(vec2(out * 160.0, 3.0)) * noise(vec2(out * 31.0, 8.0));
    return vec4(vec3(mix(select(0.07, 0.75, out < 0.34), loud, ring.z)), 1.0);
}
""", **LANDS)                                   # bare vinyl is glossy, a loud passage is cut wider than a soft one, and the label is paper


def pressing() -> Graphics:
    """The record in its colours: black, with a printed label."""
    pen = Graphics(SIDE, SIDE)
    middle = SIDE / 2
    pen.clear("#070707")
    pen.no_stroke()
    pen.fill("#c3122f")
    pen.circle(middle, middle, 0.34 * middle)
    pen.fill("#f2ede0")
    pen.rect(middle - 150, middle - 62, 300, 5)
    pen.text_align("center")
    for words, down, size, weight, family in (("LOBES", -82, 74, 800, SANS), ("SIDE A   33 1/3", 116, 25, 700, SANS),
                                              ("SIX TRACKS, FIVE GAPS", 148, 14, 400, MONO)):
        pen.text_style(font_family=family, font_size=size, font_weight=weight)
        pen.text(words, middle, middle + down)
    pen.fill("#070707")
    pen.circle(middle, middle, 14)
    return pen


def vinyl(cut: Node | None) -> Material:
    return material(color_texture=pressing(), roughness_texture=texture(WORN, SIDE, SIDE), anisotropy=0.93 if cut else 0,
                    anisotropy_texture=texture(cut, SIDE, SIDE) if cut else None)


RADIUS, LEANS = 1.17, (-BACK, 0, 0)             # so far back that the lamp passes straight over it


def disc(made: Material):
    round_it = shapes.circle(radius=RADIUS)
    return group(model(solids.extrude(round_it, 0.035, parts="front", tolerance=0.0005), material=made),
                 model(solids.extrude(round_it, 0.035, bevel_size=0.01, parts=("sides", "back"), tolerance=0.0005),
                       position=(0, 0, -0.001), material=material("#070707", roughness=0.2)))


def record():
    return group(
        group(disc(vinyl(ACROSS)), cylinder(0.02, 0.18, position=(0, 0, 0.05), rotation=(pi / 2, 0, 0), material=CHROME),
              cylinder(0.3, 0.05, position=(0, 0, -0.045), rotation=(pi / 2, 0, 0), material=BLACKENED), rotation=LEANS),
        *post(-0.05, z=-0.12))


CUT_VINYL = material("#070707", roughness=0.26)


# A pan, spun on a lathe and brushed as it turned. Its boss and its rim are polished.

SPUN_FROM = material("#c9cbcf", metallic=1, roughness=0.28)
SPUN = replace(SPUN_FROM, anisotropy=0.9, anisotropy_rotation="90deg")
PAN_TURN = (pi / 2 - BACK, radians(-24), 0)     # its base looks where the lamp passes over, a little to the left
PAN_AT = (0.05, 0.22, 0.1)


def pan():
    polished = replace(SPUN_FROM, roughness=0.09)
    curve = [(1.0 - 0.09 + 0.09 * sin(turn), -0.09 + 0.09 * cos(turn)) for turn in np.linspace(0, radians(78), 9)]
    wall = [(1.0 + 0.10 * part, -0.09 - 0.52 * part) for part in np.linspace(0.05, 1, 8)]
    handle = shapes.polygon([(-0.17, 0.98), (0.17, 0.98), (0.11, 1.4), (0.13, 1.74), (-0.13, 1.74), (-0.11, 1.4)], corner_radius=0.05)
    return group(
        model(solids.lathe([(0.17, 0), *curve, *wall], segments=200, crease_angle="50deg"), material=SPUN),
        model(solids.lathe([(0, 0.012), (0.155, 0.012), (0.17, 0)], segments=96), material=polished),
        model(solids.lathe(shapes.circle(x=1.12, y=0.62, radius=0.032), segments=200, tolerance=0.001), material=polished),
        model(solids.extrude(handle, 0.07, bevel_size=0.025), rotation=(-pi / 2 - 0.12, 0, 0), position=(0, -0.36, 0.05), material=polished),
        position=PAN_AT, rotation=PAN_TURN)


def pan_base(u, v):
    """Its base, round from the back and out from the middle."""
    turn, out = tau * (np.asarray(u) - 0.5), np.asarray(v)
    return out * np.sin(turn), 0 * turn, out * np.cos(turn)


# A satin ribbon, laid over a rod and twisted. On its face long threads lie side by side; on its back they are tied down short.

SATIN_BACK = material("#8e142b", roughness=0.8)
SATIN = replace(SATIN_BACK, roughness=0.32, ior=2.1, specular_color="#ffc9cf", anisotropy=0.8, anisotropy_rotation="90deg")
ROD, HANGS = 0.09, 2.25


def ribbon_path(length):
    """Where the middle of the ribbon is, so far from the top of the rod: down before it to the left, and behind it to the right."""
    over = np.clip(length / ROD, -pi / 2, pi / 2)
    down = np.maximum(np.abs(length) - ROD * pi / 2, 0)
    side = np.sign(length)
    return np.stack([side * (0.13 * np.abs(over) / (pi / 2) + 0.30 * down + 0.07 * np.sin(2.0 * down)),
                     1.03 + ROD * np.cos(over) - 0.93 * down,
                     -ROD * np.sin(over) + 0.10 * np.sin(5.2 * down) * smooth(0, 0.5, down) + side * -0.02], axis=-1)


def ribbon_side(lifted: float, back: bool = False):
    def at(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        u = 1 - u if back else u
        across = 0.54 * (v - 0.5)
        length = 2 * HANGS * (u - 0.5)
        length = length * (1 - 0.055 * (1 - np.abs(v - 0.5) * 2))           # each end is cut to a swallow's tail
        path = ribbon_path(length)
        ahead = unit(ribbon_path(length + 1e-3) - ribbon_path(length - 1e-3))
        level = unit(np.array([1.0, 0, 0]) - ahead * ahead[..., :1])
        out = np.cross(ahead, level)
        down = np.abs(length)
        twist = pi * (1.03 * smooth(0.22, 1.35, down) + 0.80 * smooth(1.15, 2.3, down)) * np.sign(length)
        wide = level * np.cos(twist)[..., None] + out * np.sin(twist)[..., None]
        facing = np.cross(ahead, wide)
        point = path + across[..., None] * wide + (lifted + 0.05 * (2 * v - 1) ** 2)[..., None] * facing
        return np.moveaxis(point, -1, 0)
    return at


def ribbon():
    return group(
        model(skin(ribbon_side(0.004), 420, 16), material=SATIN),
        model(skin(ribbon_side(-0.004, back=True), 420, 16), material=SATIN_BACK),
        cylinder(ROD - 0.02, 2.5, position=(0, 1.03, 0), rotation=(0, 0, pi / 2), material=BLACKENED),
        *post(1.03, -1.14), *post(1.03, 1.14))


# A curtain of velvet. Its pile is shaved away to the ground in a net, and is left standing between.

PILE = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.repeats * 6.2831853;
    let net = abs(cos(at.x) + cos(at.y));
    let bud = cos(at.x) * cos(at.y);
    return vec4(vec3(max(smoothstep(0.17, 0.25, net) * (1.0 - smoothstep(0.83, 0.87, abs(bud))), smoothstep(0.955, 0.97, abs(bud)))), 1.0);
}
""", repeats=(13, 8))
SHAVED = material("#3b1747", roughness=0.9)
VELVET = replace(SHAVED, color="#1d0526", roughness=1.0, sheen_color="#e6ccff", sheen_roughness=0.42)


def curtain_folds(u, v):
    u, v = np.asarray(u, float), np.asarray(v, float)
    fold = tau * 3.5 * u + 0.7 * np.sin(5 * u + 0.6) + 0.5 * v * np.sin(8 * u + 1) + 0.4
    deep = (0.13 + 0.10 * v) * (1 + 0.25 * np.sin(6 * u + 2))
    return (2.28 * (u - 0.5) * (0.96 + 0.06 * v) - 0.05 * np.sin(2 * fold), 1.0 - 2.27 * v,
            deep * np.sin(fold) + 0.03 * np.sin(2.3 * fold + 4 * v) + 0.10 * v ** 2)


def curtain():
    from_shaved = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return mix(params.shaved, params.pile, sample(input0, uv).r); }",
                         PILE, shaved=SHAVED.color, pile=VELVET.color)
    sheen = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(params.sheen.rgb * sample(input0, uv).r, 1.0); }", PILE, sheen=VELVET.sheen_color)
    cloth = replace(VELVET, color="white", color_texture=texture(from_shaved, 1536, 1024), sheen_color="white",
                    sheen_color_texture=texture(sheen, 1536, 1024), normal_texture=texture(normal(PILE.blurred(2), depth=0.6), 1536, 1024),
                    double_sided=True)
    brass = material("#c9a35a", metallic=1, roughness=0.22)
    rings = [np.array(curtain_folds(u, 0)) for u in np.linspace(0.055, 0.945, 9)]
    return group(
        model(skin(curtain_folds, 260, 70), material=cloth),
        cylinder(0.045, 2.7, position=(0, 1.1, 0), rotation=(0, 0, pi / 2), material=brass),
        *(sphere(0.085, position=(x, 1.1, 0), material=brass) for x in (-1.37, 1.37)),
        *(torus(0.068, 0.014, position=(float(x), 1.075, 0), rotation=(0, 0.3, pi / 2), material=brass) for x, _, _ in rings),
        *post(1.1, -1.3), *post(1.1, 1.3))


# A nectarine and a peach: one gene apart, and that one is for the fuzz.

BLUSH = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let around = vec2(uv.x * 9.0, uv.y * 5.0);
    let cloud = 0.62 * noise(around) + 0.26 * noise(around * 3.1 + 7.0) + 0.12 * noise(around * 11.0);
    let streak = 0.12 * (noise(vec2(uv.x * 170.0, uv.y * 5.0)) - 0.5) * smoothstep(0.75, 0.2, uv.y);
    let red = smoothstep(0.30, 0.66, cloud + streak + 0.30 * (uv.x - 0.42) + 0.10 * (1.0 - uv.y));
    let freckle = 0.10 * smoothstep(0.80, 0.90, noise(uv * vec2(210.0, 120.0)));
    let green = smoothstep(0.16, 0.02, uv.y);
    let ripe = mix(mix(vec3(0.95, 0.66, 0.24), vec3(0.88, 0.33, 0.13), smoothstep(0.0, 0.5, red)), vec3(0.56, 0.06, 0.08), smoothstep(0.4, 1.0, red));
    return vec4(mix(ripe, vec3(0.74, 0.62, 0.24), 0.6 * green) + freckle, 1.0);
}
""")
NECTARINE = material("#e08a3c", roughness=0.33)
PEACH = replace(NECTARINE, roughness=0.8, sheen_color="#ffe6cc", sheen_roughness=0.45)
FRUIT = (-0.62, 0.2, 0), (0.62, 0.2, 0)
FRUIT_TURN = (0.24, -0.35, 0)


def fruit_skin(u, v):
    """A stone fruit: a hollow at its stalk, and a cleft that runs from there to its tip."""
    down, round_it = pi * np.asarray(v, float), tau * (np.asarray(u, float) - 0.5)
    cleft = np.exp(-(round_it / 0.20) ** 2) * np.abs(np.sin(down)) ** 0.7
    out = 0.60 * (1 - 0.11 * cleft - 0.25 * np.exp(-(down / 0.36) ** 2) + 0.045 * np.exp(-((pi - down) / 0.16) ** 2) + 0.02 * np.cos(round_it))
    return out * np.sin(down) * np.sin(round_it), 0.94 * out * np.cos(down), out * np.sin(down) * np.cos(round_it)


def fruits():
    form, blush = skin(fruit_skin, 160, 120), texture(BLUSH, 1536, 1024)

    def leaf(u, v):
        long, across = np.asarray(u, float), np.asarray(v, float) - 0.5
        wide = 0.17 * np.abs(np.sin(pi * np.clip(long, 0, 1) ** 0.8)) ** 0.9
        return (0.62 * long, 0.18 * np.sin(2.6 * long) - 0.10 * long + 0.5 * np.abs(across) * wide + 0.008 * np.sin(60 * long) * np.abs(across),
                2 * across * wide)

    blade = material("#3d6b22", roughness=0.45, double_sided=True)
    stalk = material("#5a4224", roughness=0.8)

    def one(kind: Material, place, leafed: bool):
        return group(
            group(model(form, material=replace(kind, color="white", color_texture=blush)),
                  cylinder(0.022, 0.24, position=(0, 0.46, 0), rotation=(0.1, 0, 0.14), material=stalk),
                  *((model(skin(leaf, 48, 12), position=(-0.02, 0.54, 0), rotation=(0.5, 0.2, 0.1), material=blade),) if leafed else ()),
                  rotation=FRUIT_TURN),
            lathe([(0, -0.62), (0.15, -0.62), (0.20, -0.60), (0.33, -0.47), (0.345, -0.475), (0.22, -0.63), (0.1, -0.68), (0.06, -0.78)], segments=96,
                  material=material("#e9e6df", roughness=0.25)),
            position=place)

    return group(one(NECTARINE, FRUIT[0], False), one(PEACH, FRUIT[1], True), *post(-0.55, -0.62), *post(-0.55, 0.62))


# A soap bubble that has drained: thick at its foot, and at its crown so thin that it mirrors nothing.

BUBBLE_AT, BUBBLE, THICKEST = (0, 0.24, 0), 0.92, 900
DRAINED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let swirl = 0.05 * (noise(uv * vec2(10.0, 5.0)) - 0.5) + 0.02 * (noise(uv * vec2(31.0, 13.0)) - 0.5) + 0.018 * sin(uv.x * 25.13);
    let down = clamp(uv.y + swirl * smoothstep(0.12, 0.5, uv.y), 0.0, 1.0);
    return vec4(vec3(0.99 * pow(down, 1.5) + 0.008), 1.0);
}
""")
AIR = material(roughness=0, transmission=1, ior=1.0)
SOAP = replace(AIR, iridescence=1.0, iridescence_ior=1.33, iridescence_thickness=THICKEST)


def bubble_skin(u, v):
    down, round_it = pi * np.asarray(v, float), tau * (np.asarray(u, float) - 0.5)
    return BUBBLE * np.sin(down) * np.sin(round_it), BUBBLE * np.cos(down), BUBBLE * np.sin(down) * np.cos(round_it)


def bubble():
    """The bubble on its wire. A clear body is drawn as casting a whole shadow, which this one is told not to."""
    wire = -0.78
    round_it = (BUBBLE ** 2 - wire ** 2) ** 0.5
    return group(
        model(skin(bubble_skin, 160, 120), position=BUBBLE_AT, cast_shadow=False,
              material=replace(SOAP, iridescence_thickness_texture=texture(DRAINED, 1536, 1024))),
        torus(round_it + 0.012, 0.018, position=(0, BUBBLE_AT[1] + wire, 0), material=CHROME),
        *post(BUBBLE_AT[1] + wire - 0.02, z=-round_it), cylinder(0.018, 0.04, position=(0, BUBBLE_AT[1] + wire, -round_it - 0.02), material=CHROME),
        plane(2.3, 2.62, position=(0, 0.01, -0.8), material=material("#0a0a0b", roughness=0.95, specular=0.3)))


# An exhaust pipe, which has been hot. Where it was welded the skin of oxide is thickest.

BEND, TUBE, LEG, HOTTEST = 0.70, 0.25, 1.40, 95
LONG = 2 * LEG + pi * BEND
JOINED = LEG / LONG                             # how far along the pipe the first weld is
STEEL = material("#b9b4ae", metallic=1, roughness=0.2)
OXIDE = replace(STEEL, iridescence=1.0, iridescence_ior=2.2, iridescence_thickness=HOTTEST)
HEATED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = min(abs(uv.x - params.joined), abs(uv.x - 1.0 + params.joined));
    let away = along + 0.012 * (noise(uv * vec2(24.0, 9.0)) - 0.5) + 0.01 * sin(uv.y * 6.2831853);
    return vec4(vec3(smoothstep(0.135, 0.008, away)), 1.0);
}
""", joined=JOINED)
SCUFFED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(vec3(0.17 + 0.10 * noise(uv * vec2(14.0, 6.0)) + 0.05 * noise(vec2(uv.x * 900.0, uv.y * 12.0))), 1.0);
}
""")


def pipe_middle(u):
    along = np.asarray(u, float) * LONG
    turn = np.clip((along - LEG) / BEND, 0, pi)
    leg = np.minimum(along - LEG, 0) + np.minimum(LONG - LEG - along, 0)
    return -BEND * np.cos(turn), 0.22 + BEND * np.sin(turn) + leg, turn


def pipe_skin(u, v):
    x, y, turn = pipe_middle(u)
    round_it = tau * np.asarray(v, float)
    out = TUBE * np.cos(round_it)
    return x - out * np.cos(turn), y + out * np.sin(turn), TUBE * np.sin(round_it)


def weld(at: float):
    """A bead of small scales, each laid half over the one before."""
    def bead(u, v):
        round_it, over = tau * np.asarray(u, float), -tau * np.asarray(v, float)
        scale = (round_it * 46 / tau) % 1
        thick = 0.030 + 0.012 * np.sqrt(np.maximum(1 - (2 * scale - 1) ** 2, 0))
        out = TUBE + thick * np.cos(over)
        return out * np.sin(round_it), thick * np.sin(over) * 1.4, out * np.cos(round_it)
    x, y, _ = pipe_middle(at)
    return model(skin(bead, 460, 14), position=(float(x), float(y), 0), material=material("#6d6a72", metallic=1, roughness=0.34))


def pipe():
    flange = shapes.xywh(-0.42, -0.36, 0.84, 0.72, corner_radius=0.12)
    ends = [(float(pipe_middle(at)[0]), float(pipe_middle(at)[1])) for at in (0.0, 1.0)]
    return group(
        model(skin(pipe_skin, 300, 72), material=replace(OXIDE, iridescence_thickness_texture=texture(HEATED, 1536, 256),
                                                          roughness_texture=texture(SCUFFED, 1536, 256), roughness=1.0)),
        weld(JOINED), weld(1 - JOINED),
        *(model(solids.extrude(flange, 0.10, bevel_size=0.02), position=(x, FOOT + 0.05, 0), rotation=(-pi / 2, 0, 0), material=replace(STEEL, roughness=0.34))
          for x, _ in ends),
        *(cylinder(0.055, 0.07, position=(x + side, FOOT + 0.13, front), material=CHROME)
          for x, _ in ends for side in (-0.33, 0.33) for front in (-0.26, 0.26)))


UPPER = [
    Thing("Car door", "Flakes lie nearly flat in blue resin. A clear coat over them ends at the tape.", door, COATED, PAINT,
          passed_over(door_skin, (0.42, 0.5), (0, 1), (0, 0.02, 0.15), (radians(-6), 0, 0)), "flakes"),
    Thing("Record", "The walls of a groove face every way across it and none along it. The gaps between tracks have none.", record,
          replace(CUT_VINYL, anisotropy=0.93, anisotropy_rotation="0deg"), CUT_VINYL,
          Spot(turned((0.72 * RADIUS, 0, 0.0175), LEANS), turned((0, 0, 1), LEANS), turned((1, 0, 0), LEANS)), "grooves",
          words=("anisotropy=0.93", "anisotropy_texture=ACROSS")),
    Thing("Spun pan", "Rings on the base and on the side, from one lathe. The boss and the rim are polished.", pan, SPUN, SPUN_FROM,
          passed_over(pan_base, (0.75, 0.75), (0.66, 0.66), PAN_AT, PAN_TURN), "scratches"),
    Thing("Satin ribbon", "Its face is long threads side by side, its back the same tied down short.", ribbon,
          SATIN, SATIN_BACK, passed_over(ribbon_side(0.004), (0.06, 0.44), (0.4, 0.6)), "floats"),
]
LOWER = [
    Thing("Velvet curtain", "Fibres that stand up are lit where they are met side on. In the net the pile is shaved away.", curtain,
          VELVET, SHAVED, passed_over(curtain_folds, (0.42, 0.62), (0.3, 0.6)), "pile", even=0.08),
    Thing("Nectarine, peach", "One fruit but for one gene, which gives the right one its fuzz.", fruits, PEACH, NECTARINE,
          passed_over(fruit_skin, (0, 1), (0.1, 0.9), FRUIT[1], FRUIT_TURN), "fuzz", even=0.4),
    Thing("Soap bubble", "Thick at its foot, for it drains. At the crown the film is thinner than a wave and mirrors nothing.", bubble,
          replace(SOAP, iridescence_thickness=205), AIR, passed_over(bubble_skin, (0.3, 0.7), (0.1, 0.9), BUBBLE_AT), "film",
          words=("iridescence_ior=1.33", "iridescence_thickness=900", "…_texture=DRAINED")),
    Thing("Exhaust pipe", "Heat grew a skin of oxide on it, straw, then brown, then blue toward the welds.", pipe,
          replace(OXIDE, iridescence_thickness=60), STEEL, passed_over(pipe_skin, (0.3, 0.7), (0, 1)), "oxide",
          words=("iridescence_ior=2.2", "iridescence_thickness=95", "…_texture=HEATED")),
]
