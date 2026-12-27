"""Eight things that a maker would name, each with a layer on part of it and without that layer beside it.

A thing is made round its own middle, faces the viewer and stands on a rail
``FOOT`` under that middle. It says what it is made of as two materials, one a
layer apart, and at which spot of it the two are read.
"""

from collections.abc import Callable
from dataclasses import dataclass, field, fields, replace
from math import acos, atan2, cos, degrees, pi, radians, sin, tau

import numpy as np

from sigil import Graphics, shapes, solids
from sigil.compositor import Node, shader
from sigil.kit import MONO, SANS
from sigil.surface import normal
from sigil.world import Material, Mesh, cuboid, cylinder, group, material, model, plane, sphere, texture, torus

from surface_lobes.optics import unit

FOOT = -1.3
LAMP = (0.45, 0.8)                              # how far up and how far toward the viewer the lamp stands, as it goes from side to side
BACK = atan2(*LAMP)                             # how far a face leans back that the lamp passes straight over
BLACKENED = material("#1a1a18", metallic=0.7, roughness=0.4)
CHROME = material("#d9dade", metallic=1, roughness=0.07)


@dataclass(frozen=True)
class Spot:
    """A place on a thing: where it is, which way its surface faces there, which way its texture runs, and where on its drawings it is."""

    at: np.ndarray
    out: np.ndarray
    along: np.ndarray
    place: tuple[float, float]


@dataclass(frozen=True, eq=False)
class Thing:
    name: str
    said: str
    build: Callable
    made: Material                              # what it is made of, in numbers, with the layer
    bare: Material                              # and without it
    spot: Spot
    cut: str                                    # what its surface is seen to be, cut through
    drawn: dict[str, Node] = field(default_factory=dict)        # the drawings that some of the numbers are read off, at the ringed spot
    beside: tuple[float, float] | None = None   # where on them the bare surface is read, where that is not at the ring too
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
    return Spot(points[best] + place, facing[best], along[best], (float(across.flat[best]), float(down.flat[best])))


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
TAPED = 0.42                                    # how far across the door the coat comes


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
    return vec4(vec3(mix(select(params.level, 0.75, out < 0.34), loud, ring.z)), 1.0);
}
""", level=0.07, **LANDS)                       # bare vinyl is glossy, a loud passage is cut wider than a soft one, and the label is paper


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


LEVEL = material("#070707", roughness=1)         # as rough as WORN says at each place
CUT = replace(LEVEL, anisotropy=0.93)


# A pan, spun on a lathe and brushed as it turned. Its boss and its rim are polished.

SPUN_FROM = material("#c9cbcf", metallic=1, roughness=0.28)
SPUN = replace(SPUN_FROM, anisotropy=0.9, anisotropy_rotation="90deg")
FACES = unit((-0.36, *LAMP))                     # its base looks where the lamp passes straight over, a little to the left of the middle
PAN_TURN = (acos(FACES[1]), atan2(FACES[0], FACES[2]), 0)
PAN_AT = (0.05, 0.22, 0.1)


def pan():
    polished = replace(SPUN_FROM, roughness=0.09)
    curve = [(1.0 - 0.09 + 0.09 * sin(turn), -0.09 + 0.09 * cos(turn)) for turn in np.linspace(0, radians(78), 9)]
    wall = [(1.0 + 0.10 * part, -0.09 - 0.52 * part) for part in np.linspace(0.05, 1, 8)]
    handle = shapes.polygon([(-0.17, 0.98), (0.17, 0.98), (0.11, 1.36), (0.13, 1.6), (-0.13, 1.6), (-0.11, 1.36)], corner_radius=0.05)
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


# A satin ribbon, laid over a rod, whose two ends fall in curls. Its long threads lie side by side on the one side, and are
# tied down short on the other, so each turn of a curl shows the face before and the back behind it.

SATIN_BACK = material("#c98088", roughness=0.95, specular=0.3)
SATIN = material("#7d0c20", roughness=0.28, ior=2.1, specular_color="#ffd5da", anisotropy=0.8, anisotropy_rotation="90deg")
THREADS = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let thread = uv.y * params.threads;
    let one = floor(thread);
    let round = 1.0 - abs(2.0 * fract(thread) - 1.0);
    let long = noise(vec2(uv.x * 26.0 + 40.0 * chance(vec2(one, 3.0)), one * 7.0));
    return vec4(vec3((0.60 + 0.40 * smoothstep(0.0, 0.5, round)) * (0.74 + 0.26 * long)), 1.0);
}
""", threads=30)
TIED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(vec3(0.86 + 0.14 * noise(uv * vec2(900.0, 60.0))), 1.0);
}
""")
ROD, BROAD, CURL, ENDS = 0.10, 0.50, 0.36, 4.6                      # the rod, how wide the ribbon is, how wide a curl, how long each end
ROD_AT = (0.0, 0.98, -0.42)
_LONG = np.linspace(0, ENDS, 1201)
_LEVEL = radians(24) + (pi / 2 - radians(24)) * (1 - smooth(0.05, 0.75, _LONG)) + radians(16) * smooth(3.9, 4.9, _LONG)
_FALLEN = np.concatenate([[0], np.cumsum(np.sin(_LEVEL[1:]) * np.diff(_LONG))])         # how far down its curl each length is
_ROUND = np.concatenate([[0], np.cumsum(np.cos(_LEVEL[1:]) * np.diff(_LONG))]) / CURL   # and how far round it


def ribbon_side(lifted: float, back: bool = False):
    """One side of it. Each end is laid round a slanting post that is not there, on which it lies flat however it runs."""
    def at(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        u = 1 - u if back else u
        across = BROAD * (v - 0.5)
        over = ROD * pi / 2
        length = 2 * (ENDS + over) * (u - 0.5)
        length = length * (1 - 0.05 * (1 - np.abs(v - 0.5) * 2))            # each end is cut to a swallow's tail
        side = np.sign(length)
        turn = np.clip(length / ROD, -pi / 2, pi / 2)
        gone = np.maximum(np.abs(length) - over, 0)
        level, fallen, round_it = (np.interp(gone, _LONG, each) for each in (_LEVEL, _FALLEN, _ROUND))
        # On the post's face, unrolled: how far round it a thread is, and how far down.
        round_it = round_it - side * across * np.sin(level) / CURL
        down = fallen + side * across * np.cos(level)
        apart = CURL + side * -lifted
        # The end that falls before the rod starts on the front of its post, and the other on the back.
        # It leaves the rod flat, and is bowed as soon as it is clear of it.
        bowed = smooth(0, 0.4, gone)
        x = across + bowed * (-side * apart * np.sin(round_it) - across)
        z = -side * (bowed * (apart * np.cos(round_it) - CURL) + (1 - bowed) * side * -lifted)
        lean = BACK * smooth(0, 0.7, gone)                                  # so far forward that the lamp passes straight over a turn
        hung = np.stack([side * 0.30 * smooth(0, 0.8, gone) + x, -down * np.cos(lean) + z * np.sin(lean),
                         down * np.sin(lean) + z * np.cos(lean) - side * ROD], axis=-1)
        laid = np.stack([across, (ROD + lifted) * np.cos(turn), -(ROD + lifted) * np.sin(turn)], axis=-1)
        return np.moveaxis(np.where((gone > 0)[..., None], hung, laid) + ROD_AT, -1, 0)
    return at


def ribbon():
    face = replace(SATIN, color="white", color_texture=texture(shader(
        "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(params.dye.rgb * sample(input0, uv).r, 1.0); }", THREADS, dye=SATIN.color), 4096, 256))
    behind = replace(SATIN_BACK, color="white", color_texture=texture(shader(
        "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(params.dye.rgb * sample(input0, uv).r, 1.0); }", TIED, dye=SATIN_BACK.color), 4096, 256))
    return group(
        model(skin(ribbon_side(0.004), 900, 16), material=face),
        model(skin(ribbon_side(-0.004, back=True), 900, 16), material=behind),
        cylinder(ROD - 0.02, 2.5, position=ROD_AT, rotation=(0, 0, pi / 2), material=BLACKENED),
        *post(ROD_AT[1], -1.14, ROD_AT[2]), *post(ROD_AT[1], 1.14, ROD_AT[2]))


# A curtain of velvet, which runs out over the rail. Its pile is shaved to the ground in stripes, and is left standing between.

PILE = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let stripe = abs(fract(uv.x * params.stripes) - 0.5);
    return vec4(vec3(smoothstep(0.17, 0.20, stripe)), 1.0);
}
""", stripes=11)
SHAVED = material("#1b0a26", roughness=0.9)
VELVET = replace(SHAVED, color="#3c0f5c", roughness=1.0, sheen_color="#d9b8ff", sheen_roughness=0.5)


HUNG, BEND_OUT = 1.88, 0.40                     # how far it hangs straight, and how wide it bends out to lie on the rail


def curtain_folds(u, v):
    u, v = np.asarray(u, float), np.asarray(v, float)
    fold = tau * 3.5 * u + 0.7 * np.sin(5 * u + 0.6) + 0.5 * v * np.sin(8 * u + 1) + 0.4
    deep = (0.11 + 0.05 * v) * (1 + 0.25 * np.sin(6 * u + 2))
    gone = 2.90 * v
    bend = np.clip((gone - HUNG) / BEND_OUT, 0, pi / 2)
    high = 1.0 - np.minimum(gone, HUNG) - BEND_OUT * np.sin(bend)
    near = BEND_OUT * (1 - np.cos(bend)) + np.maximum(gone - HUNG - BEND_OUT * pi / 2, 0)
    # A fold stands out from the cloth, and where that lies on the rail it can only stand up.
    stands = deep * (np.sin(fold) + bend / (pi / 2)) + 0.02 * np.sin(2.3 * fold + 4 * v)
    return (2.28 * (u - 0.5) * (0.96 + 0.10 * v) - 0.05 * np.sin(2 * fold), high + stands * np.sin(bend) + 0.01,
            near + stands * np.cos(bend) - 0.12)


def curtain():
    from_shaved = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return mix(params.shaved, params.pile, sample(input0, uv).r); }",
                         PILE, shaved=SHAVED.color, pile=VELVET.color)
    sheen = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(params.sheen.rgb * sample(input0, uv).r, 1.0); }", PILE, sheen=VELVET.sheen_color)
    cloth = replace(VELVET, color="white", color_texture=texture(from_shaved, 1536, 1024), sheen_color="white",
                    sheen_color_texture=texture(sheen, 1536, 1024), normal_texture=texture(normal(PILE.blurred(3), depth=0.5), 1536, 1024),
                    double_sided=True)
    brass = material("#c9a35a", metallic=1, roughness=0.22)
    rings = [np.array(curtain_folds(u, 0)) for u in np.linspace(0.055, 0.945, 9)]
    return group(
        model(skin(curtain_folds, 260, 120), material=cloth),
        cylinder(0.045, 2.7, position=(0, 1.1, 0), rotation=(0, 0, pi / 2), material=brass),
        *(sphere(0.085, position=(x, 1.1, 0), material=brass) for x in (-1.37, 1.37)),
        *(torus(0.068, 0.014, position=(float(x), 1.075, 0), rotation=(0, 0.3, pi / 2), material=brass) for x, _, _ in rings),
        *post(1.1, -1.3), *post(1.1, 1.3))


# A nectarine and a peach: one gene apart, and that one is for the fuzz.

BLUSH = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let around = vec2(uv.x * 5.0, uv.y * 3.0);
    let cloud = 0.7 * noise(around + 3.0) + 0.3 * noise(around * 2.3 + 7.0) - 0.5;
    let streak = 0.10 * (noise(vec2(uv.x * 90.0, uv.y * 4.0)) - 0.5);
    let cheek = distance(vec2(uv.x * 1.9, uv.y), vec2(0.65 * 1.9, 0.38));
    let other = distance(vec2(uv.x * 1.9, uv.y), vec2(0.31 * 1.9, 0.52)) + 0.10;
    let red = smoothstep(0.52, 0.04, min(cheek, other) + 0.24 * cloud + 0.5 * streak);
    let freckle = 0.05 * smoothstep(0.80, 0.92, noise(uv * vec2(260.0, 150.0)));
    let ground = mix(vec3(0.98, 0.76, 0.36), vec3(0.96, 0.62, 0.27), noise(around * 1.7));
    let ripe = mix(mix(ground, vec3(0.94, 0.42, 0.24), smoothstep(0.0, 0.6, red)), vec3(0.76, 0.15, 0.17), smoothstep(0.4, 1.0, red));
    let hollow = smoothstep(0.09, 0.03, uv.y);
    return vec4(mix(ripe, vec3(0.62, 0.30, 0.12), 0.8 * hollow) + freckle, 1.0);
}
""")
FUZZ = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cleft = 1.0 - 0.8 * exp(-pow((uv.x - 0.5) / 0.022, 2.0)) * smoothstep(0.95, 0.7, uv.y);
    return vec4(vec3(cleft * smoothstep(0.02, 0.14, uv.y)), 1.0);
}
""")                                            # it is rubbed off in the cleft and in the hollow
NECTARINE = material("white", roughness=0.33)
PEACH = replace(NECTARINE, roughness=0.8, sheen_color="#ffe6cc", sheen_roughness=0.45)
FRUIT = (-0.71, 0.20, 0), (0.71, 0.20, 0)
FRUIT_TURN = (0.30, 0.42, 0)


def fruit_skin(u, v):
    """A stone fruit: a hollow at its stalk, a cleft from there toward its tip, and one cheek fuller than the other."""
    down, round_it = pi * np.asarray(v, float), tau * (np.asarray(u, float) - 0.5)
    cleft = np.exp(-np.abs(round_it / 0.24) ** 1.3) * np.abs(np.sin(down)) ** 0.5 * (1 - smooth(0.72, 0.96, down / pi))
    cheek = np.exp(-((round_it - 0.75) / 0.6) ** 2) * np.sin(down)
    out = 0.68 * (1 - 0.15 * cleft + 0.035 * cheek - 0.16 * np.exp(-(down / 0.26) ** 2) + 0.05 * np.exp(-((pi - down) / 0.13) ** 2))
    return out * np.sin(down) * np.sin(round_it), 0.92 * out * np.cos(down), out * np.sin(down) * np.cos(round_it)


def fruits():
    form, blush = skin(fruit_skin, 160, 120), texture(BLUSH, 1536, 1024)

    def leaf(u, v):
        long, across = np.asarray(u, float), np.asarray(v, float) - 0.5
        wide = 0.15 * np.abs(np.sin(pi * np.clip(long, 0, 1) ** 0.8)) ** 0.9
        return (0.62 * long, 0.18 * np.sin(2.6 * long) - 0.10 * long + 0.5 * np.abs(across) * wide + 0.008 * np.sin(60 * long) * np.abs(across),
                2 * across * wide)

    blade = material("#3d6b22", roughness=0.45, double_sided=True)
    china = material("#e9e6df", roughness=0.25)
    # The fruit sits in a cup whose lip is round and goes about it just clear of the skin.
    lip = [(0.335 + 0.03 * cos(turn), -0.565 + 0.03 * sin(turn)) for turn in np.linspace(radians(-60), radians(200), 16)]
    cup = [(0, -0.72), (0.12, -0.72), (0.22, -0.69), (0.31, -0.62), *lip, (0.27, -0.61), (0.16, -0.67), (0, -0.69)]

    def one(kind: Material, place, leafed: bool):
        return group(
            group(model(form, material=replace(kind, color_texture=blush, **(dict(sheen_color="white", sheen_color_texture=texture(shader(
                      "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(params.sheen.rgb * sample(input0, uv).r, 1.0); }",
                      FUZZ, sheen=PEACH.sheen_color), 768, 512)) if kind.sheen_color != "black" else {}))),
                  *((model(skin(leaf, 48, 12), position=(-0.02, 0.50, 0), rotation=(0.5, 0.2, 0.1), material=blade),) if leafed else ()),
                  rotation=FRUIT_TURN),
            model(solids.lathe(cup, segments=128, crease_angle="50deg"), material=china), position=place)

    return group(one(NECTARINE, FRUIT[0], False), one(PEACH, FRUIT[1], True), *post(-0.51, FRUIT[0][0]), *post(-0.51, FRUIT[1][0]))


# A soap bubble that has drained: thick at its foot, and at its crown so far under a quarter of a wave that it is black.

BUBBLE_AT, BUBBLE, THICKEST = (0, 0.24, 0), 0.92, 900
DRAINED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let swirl = 0.05 * (noise(uv * vec2(10.0, 5.0)) - 0.5) + 0.02 * (noise(uv * vec2(31.0, 13.0)) - 0.5) + 0.018 * sin(uv.x * 25.13);
    let down = clamp(uv.y + swirl * smoothstep(0.12, 0.5, uv.y), 0.0, 1.0);
    return vec4(vec3(params.crown + (1.0 - params.crown) * pow(down, 1.5)), 1.0);
}
""", crown=0.028)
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


# An exhaust pipe, bent by cutting it in slices and welding them on again askew. Where it was welded the skin of oxide is thickest.

BEND, TUBE, LEG, HOTTEST, SLICES = 0.70, 0.25, 1.40, 95, 5
_CUT_AT = pi * np.arange(SLICES + 1) / SLICES                               # how far round the bend each cut is
_CORNERS = np.array([(-BEND, 0.22 - LEG), *((-BEND * cos(turn), 0.22 + BEND * sin(turn)) for turn in _CUT_AT), (BEND, 0.22 - LEG)])
_ASKEW = np.array([0, pi / SLICES / 4, *_CUT_AT[1:-1], pi - pi / SLICES / 4, pi])        # which way each cut lies
_HALF = np.array([0, pi / SLICES / 4, *[pi / SLICES / 2] * (SLICES - 1), pi / SLICES / 4, 0])
_ALONG = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_CORNERS, axis=0), axis=1))])
_ALONG /= _ALONG[-1]                                                        # how far along the pipe each is
STEEL = material("#b9b4ae", metallic=1, roughness=0.2)
OXIDE = replace(STEEL, iridescence=1.0, iridescence_ior=2.2, iridescence_thickness=HOTTEST)
HEATED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    var along = 1.0;
    for (var index = 0u; index < params.welds_count; index++) { along = min(along, abs(uv.x - params.welds[index].x)); }
    let away = along + 0.010 * (noise(uv * vec2(24.0, 9.0)) - 0.5) + 0.004 * sin(uv.y * 6.2831853);
    return vec4(vec3(smoothstep(0.064, 0.004, away)), 1.0);
}
""", welds=[(float(at),) for at in _ALONG[1:-1]])
SCUFFED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(vec3(0.17 + 0.10 * noise(uv * vec2(14.0, 6.0)) + 0.05 * noise(vec2(uv.x * 900.0, uv.y * 12.0))), 1.0);
}
""")


def pipe_skin(u, v):
    """Straight pieces, each from one slanting cut to the next."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    piece = np.clip(np.searchsorted(_ALONG, u, side="right") - 1, 0, len(_ALONG) - 2)
    part = (u - _ALONG[piece]) / (_ALONG[piece + 1] - _ALONG[piece])
    out = TUBE * np.cos(tau * v)

    def at(corner):
        slant, far = _ASKEW[corner], out / np.cos(_HALF[corner])            # a slanting cut through a round pipe is longer than round
        return _CORNERS[corner, 0] - far * np.cos(slant), _CORNERS[corner, 1] + far * np.sin(slant)
    (x, y), (to_x, to_y) = at(piece), at(piece + 1)
    return x + part * (to_x - x), y + part * (to_y - y), TUBE * np.sin(tau * v)


def weld(corner: int):
    """A bead of small scales, each laid half over the one before."""
    def bead(u, v):
        round_it, over = tau * np.asarray(u, float), -tau * np.asarray(v, float)
        scale = (round_it * 46 / tau) % 1
        thick = 0.022 + 0.010 * np.sqrt(np.maximum(1 - (2 * scale - 1) ** 2, 0))
        out = TUBE + thick * np.cos(over)
        return out * np.sin(round_it) / cos(_HALF[corner]), thick * np.sin(over) * 1.3, out * np.cos(round_it)
    return model(skin(bead, 460, 14), position=(*_CORNERS[corner].tolist(), 0), rotation=(0, 0, -float(_ASKEW[corner])),
                 material=material("#6d6a72", metallic=1, roughness=0.34))


def pipe():
    flange = shapes.xywh(-0.42, -0.36, 0.84, 0.72, corner_radius=0.12)
    ends = (-BEND, BEND)
    return group(
        model(skin(pipe_skin, 420, 72), material=replace(OXIDE, iridescence_thickness_texture=texture(HEATED, 1536, 256),
                                                          roughness_texture=texture(SCUFFED, 1536, 256), roughness=1.0)),
        *(weld(corner) for corner in range(1, len(_CORNERS) - 1)),
        *(model(solids.extrude(flange, 0.10, bevel_size=0.02), position=(x, FOOT + 0.05, 0), rotation=(-pi / 2, 0, 0), material=replace(STEEL, roughness=0.34))
          for x in ends),
        *(cylinder(0.055, 0.07, position=(x + side, FOOT + 0.13, front), material=CHROME)
          for x in ends for side in (-0.33, 0.33) for front in (-0.26, 0.26)))


PIPE_RINGED = float(0.8 * _ALONG[3] + 0.2 * _ALONG[4])                      # on the slice at the top, near one of its welds
UPPER = [
    Thing("Car door", "Flakes lie nearly flat in blue resin. A clear coat over them ends at the tape.", door, COATED, PAINT,
          passed_over(door_skin, (0.24, 0.32), (0, 1), (0, 0.02, 0.15), (radians(-6), 0, 0)), "flakes"),
    Thing("Record", "The walls of a groove face every way across it and none along it. The gaps between tracks have none.", record, CUT, LEVEL,
          Spot(turned((0.72 * RADIUS, 0, 0.0175), LEANS), turned((0, 0, 1), LEANS), turned((1, 0, 0), LEANS), (0.86, 0.5)), "grooves",
          drawn={"roughness": WORN}, beside=(0.5 + 0.86 / 2, 0.5), words=("anisotropy=0.93", "anisotropy_texture=ACROSS")),
    Thing("Spun pan", "Rings on the base and on the side, from one lathe. The boss and the rim are polished.", pan, SPUN, SPUN_FROM,
          passed_over(pan_base, (0.75, 0.75), (0.66, 0.66), PAN_AT, PAN_TURN), "scratches"),
    Thing("Satin ribbon", "Long threads lie side by side on its face. Its back is dull and paler.", ribbon,
          SATIN, SATIN_BACK, passed_over(ribbon_side(0.004), (0.1, 0.36), (0.5, 0.5)), "floats",
          words=("roughness=0.28", "ior=2.1", 'specular_color="#ffd5da"', "anisotropy=0.8", 'anisotropy_rotation="90deg"')),
]
LOWER = [
    Thing("Velvet curtain", "Fibres that stand up are lit where they are met side on. In the stripes the pile is shaved away.", curtain,
          VELVET, SHAVED, passed_over(curtain_folds, (0.3, 0.7), (0.6, 0.95)), "pile", even=0.08),
    Thing("Nectarine, peach", "One fruit but for one gene, which gives the right one its fuzz.", fruits, PEACH, NECTARINE,
          passed_over(fruit_skin, (0, 1), (0.1, 0.9), FRUIT[1], FRUIT_TURN), "fuzz", drawn={"color": BLUSH}, even=0.4),
    Thing("Soap bubble", "Thick at its foot, for it drains. At the crown it is far under a quarter of a wave, and black. Dashed: its rim, which the renderer loses there.", bubble,
          SOAP, AIR, passed_over(bubble_skin, (0.3, 0.7), (0.1, 0.9), BUBBLE_AT), "film", drawn={"iridescence_thickness": DRAINED},
          words=("iridescence_ior=1.33", "iridescence_thickness=900", "…_texture=DRAINED")),
    Thing("Exhaust pipe", "Heat grew a skin of oxide on it, straw, then brown, then blue toward each weld.", pipe,
          OXIDE, STEEL, passed_over(pipe_skin, (PIPE_RINGED, PIPE_RINGED), (0, 1)), "oxide", drawn={"iridescence_thickness": HEATED},
          words=("iridescence_ior=2.2", "iridescence_thickness=95", "…_texture=HEATED")),
]
