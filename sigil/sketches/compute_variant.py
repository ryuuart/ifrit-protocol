"""A maple loses its leaves over a moss garden, and any part of it is drawn in any surface, by a rule, and any body stands at any places.

A set is a list of parts, and a part is one mesh at a number of places. A place
has a cause: a twig, a fall in the wind, a walk, a surface to lie on. It says
more than where. It has a turn, a size and a tint, and two facts that a rule
may ask for, how large the thing there is and what it lies on.

A rule is asked of every place of every part, and of every triangle of a body
that has only one place, and so it reaches one leaf in nine thousand as it does
half of the ground. What it picks is drawn in another surface, over its own,
alone, as a hole or as nothing but a shadow. And the picture is asked in turn:
which places are seen in it is counted from one in which each has a number for
its colour.

A program on the graphics device moves the litter in a gust, each leaf by the
wind, the stones, the posts and every other leaf. What it answers comes back as
numbers, and a rule picks by them: what lies in a drift.

The large picture is live. A leaf lets go, falls and lies, and the posts of the
path are the tally, one for each five hundred leaves that are down. It is there
first, and the stills under it are made one after another while it goes on.

EDIT THESE FIRST, a word or a number each
  SELECT: a name in RULES. A rule is a function of a part and the eye that answers yes or no, for all of the part or place by place.
  SURFACE: a name in SURFACES. Each is told the surface a thing has, and answers with another, or with the words of that one that change.
  HOW: a name in HOWS, what is done with those that were picked.
  CLOSE: where the pictures of the crossing are taken from. SUNLIGHT, SKYLIGHT, SUN_WIDE: how much of each there is, and how wide the
    sun is, which makes a shadow soft and is most of what a frame of the large picture costs.
  In compute_variant/garden.py: EYE, where the large picture is taken from; LEAVES, how many are down before the first lets go; LOOSE,
    how many let go in a lap; WIND, how far it carries a leaf in a second, to the right and toward you; PER_POST, how many leaves a post
    stands for; WALK, where the path goes; SUN, the way its light goes; TIERS, where the crown is; REDS, LEAF, the tints and the sizes
    of a leaf; TUFTS, how much moss.
  In compute_variant/gust.py: BLOWS, WAY, how hard the gust is and which way it goes; REST, what wind a leaf lies still in.
"""

import gc
from collections.abc import Callable
from colorsys import hls_to_rgb
from dataclasses import replace
from functools import cache, lru_cache, partial
from typing import NamedTuple

import numpy as np

from compute_variant import gust
from compute_variant.garden import (
    AIR, EYE, FALLING, LAP, LEAVES, LOOSE, MOUNDS, PER_POST, REDS, SHAPE, SUN, TREE, TUFTS, UP, WALK, WALL, WIND, Eye, Flight, Lie, Part, after, azaleas,
    crown, down, earth, facing, garden, ground, half_pipe, landed, lying, maple_leaf, moss, over_mounds, picture, rim, settled, sky, stone_mesh,
    stone_parts, stones_along, tally, tree, turn, turned, unit, wall,
)
from sigil import Frame, Graphics, Path, Session, kit, sketch, solids, use_frame, use_time
from sigil.color import mix
from sigil.compositor import shader
from sigil.elements import box, image, row, rule, text
from sigil.signals import Readable, computed, each, signal, when
from sigil.text import layout
from sigil.world import Mesh, directional_light, environment, group, instances, material, model, scene, sphere, texture

INK, RED, GREY, PALE = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.background

CLOSE = Eye((2.35, 1.05, 2.9), (1.05, 0.02, 0.25), 25)      # the path under the crown
LOW = Eye((0.42, 0.74, 2.05), (0.88, 0.06, 0.86), 17)       # and one of its stones
ROOF = Eye((3.5, 2.85, -1.3), (3.0, 1.72, -3.5), 27)        # the tiles of the wall, which stand in the sun
WIDE, HIGH = 1360, 1360 / SHAPE
HELD = 9.2                                      # the moment of the lap at which every still is taken
SUNLIGHT, SKYLIGHT, SUN_WIDE = 11.0, 2.3, "0deg"


# A rule, and the surface.

RULES = {
    "Leaves": lambda part, eye: part.kind == "leaf",
    "On a stone": lambda part, eye: part.lies_on == "stone",
    "Large stones": lambda part, eye: (part.kind == "stone") & (part.size > 0.7),
    "Near the lens": lambda part, eye: part.away(eye.position) < 2.7,
    "Everything": lambda part, eye: True,
}
SURFACES = {
    "Ink": lambda own: material("#1d1d22", roughness=0.6, specular=0.3),
    "Snow": lambda own: material("#d5dade", roughness=1, specular=0.2, diffuse_transmission=0.5),
    "Gilt": lambda own: material("#f0ab3c", metallic=1, roughness=0.22),
    "Wet": lambda own: {"color": mix(own.color, "black", 0.68, "srgb-linear"), "roughness": 0.5 * own.roughness, "clearcoat": 0.5 - 0.5 * own.roughness},
}


CHANGES = {"Wet": "A change of its own surface: darker and smoother, under a coat. The small lights on a leaf outshine what its colour lost."}


def pick(parts: dict[str, list], asked: Callable, eye: Eye) -> tuple[list, list]:
    """The places that a rule picks, and the others, each as parts again: a part it divides comes out as two.

    A part may be one that moves. It is then asked at every moment."""
    picked, others = [], []
    for part in (part for held in parts.values() for part in held):
        if isinstance(part, Readable):
            yes = computed(lambda part=part: np.broadcast_to(asked(part(), eye), len(part())))
            picked.append(computed(lambda part=part, yes=yes: part().rows(yes())))
            others.append(computed(lambda part=part, yes=yes: part().rows(~yes())))
            continue
        apart, rows = (part.triangles(), part.of_triangles) if len(part) == 1 else (part, part.rows)
        yes = np.broadcast_to(asked(apart, eye), len(apart))
        if yes.all() or not yes.any():
            (picked if yes.all() else others).append(part)
        else:
            picked.append(rows(yes))
            others.append(rows(~yes))
    return picked, others


def stood(part: Part | Readable, surface: Callable | None = None, **said):
    """A part as a body of the scene, or as it is from moment to moment.

    Its places keep their tints while the surface is its own or a change of that. In another surface they have none."""
    live = isinstance(part, Readable)
    first = part.peek() if live else part
    own = first.surface()
    made = {} if surface is None else surface(own)
    tinted = first.color is not None and isinstance(made, dict)
    made = replace(own, **made) if isinstance(made, dict) else replace(made, double_sided=own.double_sided)
    position, rotation, scale, color = (computed(lambda name=name: getattr(part(), name)) if live else getattr(part, name)
                                        for name in ("position", "rotation", "scale", "color"))
    return instances(model(first.mesh, material=made), position, rotation=rotation, scale=scale, color=color if tinted else None, **said)


# What is done with those that were picked: how one part of them stands. The others stand as they are.

def moved(part: Part | Readable, move: Callable[[Part], Part]):
    return computed(lambda: move(part())) if isinstance(part, Readable) else move(part)


def lifted(part: Part) -> Part:
    """Off itself by a millimetre and a half, and larger by a little. Of two bodies in one plane the first drawn would be seen."""
    return replace(part, position=part.position + 0.0015 * turned(part.rotation, UP), scale=part.scale * 1.01)


def up_the_light(part: Part) -> Part:
    """Out of the picture, to where its shadow falls as it did if the sun has no size, and on whatever is between as well."""
    return replace(part, position=part.position - 14 * unit(np.array(SUN)))


def air(own):
    """No light falls on it and it has the colour of what is behind everything, so it is a hole in whatever it stands before."""
    return material(AIR, unlit=True)


HOWS = {
    "as it is": lambda part, surface: stood(part),
    "instead": lambda part, surface: stood(part, surface),
    "over": lambda part, surface: [stood(part), stood(moved(part, lifted), surface, cast_shadow=False)],
    "alone": lambda part, surface: stood(part, surface),
    "held out": lambda part, surface: stood(part, air),
    "shadow only": lambda part, surface: stood(moved(part, up_the_light)),
    "unshadowed": lambda part, surface: stood(part, cast_shadow=False),
}


def done(how: str, picked: list, others: list, surface: Callable | None) -> list:
    """The bodies of a scene in which this was done. Alone is what has no others beside it."""
    return [stood(part) for part in others if how != "alone"] + [HOWS[how](part, surface) for part in picked]


SELECT, SURFACE, HOW = "On a stone", "Gilt", "instead"


# The picture.

def daylight(*bodies, eye: Eye, sun=SUN, sun_wide=SUN_WIDE, **stated):
    """A scene in the light of the garden: a low sun behind the tree, and the sky it stands in."""
    return scene(*bodies, directional_light(sun, intensity=SUNLIGHT, color="#ffe0b8", shadows=True, angular_size=sun_wide), **{
        "environment": environment(sky(sun), intensity=SKYLIGHT), "exposure": 998, "tonemap": "neutral", "camera": eye.camera(),
        "background": AIR, **stated})


def taken(bodies: Callable[[], list], eye: Eye, wide: float, high: float, pixel_ratio: float = 2, **stated):
    """A still of what a call stands up, as an image: it can be shown, measured, and given to a program."""
    @sketch(size=(wide, high))
    def still():
        return daylight(*bodies(), eye=eye, **stated)

    session = Session(still)
    made = session.frame(0).draw("device", pixel_ratio=pixel_ratio).image()
    session.finish()
    gc.collect()                                # a body of a still that is over holds itself, and with it what it has on the device
    return made


def shot(parts: dict[str, list[Part]], eye: Eye, wide: float, high: float, select=SELECT, surface=SURFACE, how=HOW, **stated):
    picked, others = pick(parts, RULES[select], eye)
    return taken(lambda: done(how, picked, others, SURFACES.get(surface, surface)), eye, wide, high, **stated)


def pixels(made) -> np.ndarray:
    return np.frombuffer(made.rgba8(), np.uint8).reshape(made.height, made.width, 4)[..., :3].astype(int)


def light(made) -> np.ndarray:
    """How much light each pixel sends, where 1 is white."""
    share = pixels(made) / 255
    return np.where(share < 0.04045, share / 12.92, ((share + 0.055) / 1.055) ** 2.4) @ (0.2126, 0.7152, 0.0722)


def within(parts: dict[str, list[Part]], eye: Eye, shape: float) -> dict[str, list[Part]]:
    """The set with what little of its moss a picture has in it. All else stays, since it may throw a shadow into the picture."""
    tufts, *rest = parts["moss"]
    return {**parts, "moss": [tufts.rows(eye.frames(tufts.position, shape, room=0.05)), *rest]}


# Passes: the same places in surfaces that say something else than how they look. No light, one sample to a pixel and no curve.

EXACT = {"samples": 1, "tonemap": "none", "background": "black", "pixel_ratio": 1}
SCATTER = 2654435761                            # odd, so that it takes each number of 24 bits to another and back


def flat(parts: list[Part], colors: list) -> list:
    """Every place in a colour of its own, unlit."""
    return [instances(model(part.mesh, material=material(unlit=True, double_sided=True)), part.position, rotation=part.rotation,
                      scale=part.scale, color=np.broadcast_to(color, (len(part), 3))) for part, color in zip(parts, colors)]


def clay(own):
    return material("#b9b4a8", roughness=0.9, diffuse_transmission=0.5 * (own.diffuse_transmission > 0))


def matte(parts: list[Part], asked: Callable) -> list:
    """White where a rule says yes and black elsewhere."""
    return [np.broadcast_to(asked(part), len(part))[:, None] * np.ones(3) for part in parts]


def black_and_white(picked: list[Part], others: list[Part]) -> list:
    return flat([*picked, *others], [(1, 1, 1)] * len(picked) + [(0, 0, 0)] * len(others))


def numbered(parts: list[Part]) -> list[np.ndarray]:
    """A colour for each place that is its number, scattered so that neighbours are told apart."""
    ends = np.cumsum([1, *map(len, parts)])
    return [(np.arange(start, end) * SCATTER % 2**24)[:, None] // (65536, 256, 1) % 256 / 255 for start, end in zip(ends, ends[1:])]


def numbers(made) -> np.ndarray:
    """The number of the place at every pixel, 0 where there is none, and more than there are where an edge was mixed."""
    return pixels(made) @ (65536, 256, 1) * pow(SCATTER, -1, 2**24) % 2**24


def by_depth(parts: list[Part], eye: Eye, near: float, far: float) -> list:
    """White at the lens and black far off. A part of one place, such as the ground, is measured at every point of its mesh."""
    def share(points):
        return np.clip(1 - (eye.depth(points) - near) / (far - near), 0, 1)

    bodies, ramp = [], texture(shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(uv.x), 1.0); }"), 1024, 2)
    for part in parts:
        if len(part) > 1:
            bodies += flat([part], [share(part.position)[:, None]])
        else:
            points, _, _, corners = part.mesh.measures
            stands = turned(part.rotation, np.array(points) * part.scale) + part.position
            told = Mesh.triangles(stands.tolist(), corners, uvs=np.column_stack([share(stands), np.full(len(stands), 0.5)]).tolist())
            bodies.append(model(told, material=material(color_texture=ramp, unlit=True, double_sided=True)))
    return bodies


GROUPS = {"tree": "The tree", "crown": "Leaves on it", "fallen": "Leaves down", "stones": "Stones", "moss": "Moss", "mounds": "Mounds", "wall": "The wall",
          "hills": "Hills", "loose": "Loose leaves", "posts": "Posts, ropes"}


def named(parts: dict[str, list[Part]]) -> list[tuple]:
    """A colour for each part: the hue says of which group it is, and how light it is which of them."""
    return [hls_to_rgb(0.62 * at % 1, 0.80 - 0.60 * (which + 0.5) / len(held), 0.62) for at, held in enumerate(parts.values()) for which in range(len(held))]


# What is made of passes, with nothing in the set touched.

GINKGO = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let seen = sample(input0, uv).rgb;
    let light = max(seen.r, max(seen.g, seen.b));
    let turned = vec3(1.08, 0.80, 0.10) * light + vec3(0.9, 0.9, 0.7) * min(seen.g, seen.b);
    return vec4(mix(seen, turned, sample(input1, uv).r), 1.0);
}
"""
FOCUS = """
fn blur(depth: f32) -> f32 { return params.widest * smoothstep(0.03, 0.30, abs(depth - params.sharp)); }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let here = sample(input1, uv).r;
    var light = sample(input0, uv).rgb;
    var parts = 1.0;
    for (var at = 1; at < 140; at++) {
        let far = sqrt(f32(at) / 140.0) * params.widest;
        let way = f32(at) * 2.39996;
        let there = uv + far * vec2(cos(way), sin(way)) / params.size;
        let depth = sample(input1, there).r;
        let reach = select(min(blur(depth), blur(here)), blur(depth), depth > here);
        let share = smoothstep(far - 1.0, far + 1.0, reach);
        light += share * sample(input0, there).rgb;
        parts += share;
    }
    return vec4(light / parts, 1.0);
}
"""                                             # each point gathers from as far round it as it is out of focus, and from nothing sharp
LAID_IN = "fn shade(uv: vec2<f32>) -> vec4<f32> { return mix(sample(input0, uv), sample(input1, uv), sample(input2, uv).r); }"


def enamel(pen: Graphics):
    """A flat drawing, to be seen where a hole is."""
    pen.clear(RED)
    pen.fill(PALE)
    pen.no_stroke()
    drawn = layout("Any part", font_family=kit.SANS, font_weight=700, font_size=50).outline()
    left, top, wide, high = drawn.bounds()
    pen.translate(pen.width / 2 - left - wide / 2, pen.height * 0.42 - top - high / 2)
    pen.path(drawn)


# How a place is made.

PATCH = Eye((0.80, 0.55, 4.92), (0.80, 0.02, 3.98), 27)      # the fifth stone, and what is round it


def places(settle=False, spin=False, tip=0.0, sizes=False, tints=False) -> Part:
    """Two hundred leaves over one stone and the moss round it. Each word adds one thing that a place says."""
    chance, lie = np.random.default_rng(4), Lie(stones_along(WALK))
    x, z = PATCH.target[0] + chance.uniform(-0.5, 0.5, 200), PATCH.target[2] + chance.uniform(-0.5, 0.5, 200)
    at = np.column_stack([x, lie.height(x, z) + 0.008, z])
    normal = facing(lie.height, x, z) if settle else np.tile(UP, (200, 1))
    laid = lying(at, normal, chance, spin=spin, tip=tip)
    size = chance.uniform(0.030, 0.062, 200) if sizes else np.full(200, 0.046)
    tint = REDS[chance.integers(4, size=200)] * chance.uniform(0.6, 1.05, (200, 1)) if tints else np.tile(REDS[0], (200, 1))
    return Part("leaf", maple_leaf(), crown().surface, **laid, scale=size, color=tint.clip(0, 1))


SAYS = (("Where", {}, "All face one way, and lie level where the stone does not."),
        ("Spun", {"spin": True}, "Turned about its own up, so there is no pattern."),
        ("Tipped", {"tip": 0.2}, "A little, so that each takes the light otherwise."),
        ("Settled", {"settle": True}, "Each lies along what is under it."),
        ("A size", {"sizes": True}, "Three to six centimetres from stalk to point."),
        ("A tint", {"tints": True}, "Four reds, some in more shade than others."))


# Any places, as any body.

class Source(NamedTuple):
    """Points of a surface that come of one cause, which way it faces at each and how a thing there is turned, how large the thing may be,
    and the ground that they were worked out for."""

    at: np.ndarray
    faces: np.ndarray
    turns: np.ndarray
    size: float
    ground: list[Part]
    eye: Eye


def along_a_walk() -> Source:
    stones = stones_along(WALK)[4:]
    x, z = np.array([(stone.x, stone.z) for stone in stones]).T
    faces = facing(ground, x, z)
    return Source(np.column_stack([x, ground(x, z) + 0.012, z]), faces, after(settled(faces), turn(UP, [stone.turned for stone in stones])), 0.52,
                  [moss(TUFTS, Lie()), earth()], Eye((1.5, 3.3, 4.9), (1.35, 0, 0.55), 30))


def over_a_mound() -> Source:
    at, faces = (rows[:230] for rows in over_mounds(230))
    return Source(at, faces, lying(at, faces, np.random.default_rng(3), tip=0)["rotation"], 0.13, [moss(TUFTS, Lie()), earth(), azaleas()[1]],
                  Eye((3.0, 1.5, 2.2), (3.35, 0.24, -1.15), 26))


def by_a_fall() -> Source:
    chance = np.random.default_rng(8)
    x, z = landed(crown().position[chance.integers(5000, size=240)], WIND, chance)
    at, faces = np.column_stack([x, ground(x, z) + 0.012, z]), facing(ground, x, z)
    return Source(at, faces, lying(at, faces, chance, tip=0.1)["rotation"], 0.17, [moss(TUFTS, Lie()), earth(), tree()], Eye((0.5, 3.1, 2.7), (0.25, 0.0, -0.55), 34))


def on_a_roof() -> Source:
    tiles = next(part for part in wall() if part.kind == "tile" and len(part) > 1)
    front = tiles.rows(slice(0, len(tiles) // 2))
    faces = turned(front.rotation, UP)
    return Source(front.position - 0.014 * faces, faces, front.rotation, 0.17, [part for part in wall() if len(part) == 1], Eye((0.75, 2.95, -1.9), (0.22, 1.85, -3.42), 27))


@lru_cache
def letter(character="R") -> Mesh:
    """A letter one unit high, lying on its back with its top away from you."""
    drawn = layout(character, font_family=kit.SANS, font_weight=700, font_size=1.4).outline()
    left, top, width, height = drawn.bounds()
    points, normals, places, corners = solids.extrude(drawn.transformed((1, 0, 0, 1, -left - width / 2, -top - height / 2)), 0.2).measures
    return Mesh.triangles([(x, z, -y) for x, y, z in points], corners, uvs=places)


SOURCES = {"Along a walk": along_a_walk, "Over a mound": over_a_mound, "By a fall": by_a_fall, "On a roof": on_a_roof}
BODIES = {                                      # each about one unit across: its mesh, its surface, and how it is made one unit
    "Leaf": (maple_leaf, lambda: material(tuple(REDS[1]), roughness=0.55, specular=0.15, diffuse_transmission=0.75, double_sided=True), 0.5),
    "Stone": (partial(stone_mesh, 1), lambda: stone_parts(stones_along(WALK))[0].surface(), (0.44, 0.15, 0.44)),
    "Tile": (partial(half_pipe, 0.24, 1.0), lambda: material("#565a61", roughness=0.42, double_sided=True), 1.0),
    "Letter": (letter, lambda: material("#c9c4b8", roughness=0.7), 0.9),
}


def dressed(source: Source, body: str, wide: float, high: float):
    """A body at every place of a source, set down by its own foot on the ground that belongs to it."""
    mesh, surface, one_unit = BODIES[body]
    shape, size = mesh(), source.size * np.broadcast_to(one_unit, (1, 3))
    foot = 0.0 if body == "Stone" else size[0, 1] * min(y for _, y, _ in shape.measures[0])       # a stone goes on into the ground
    part = Part("any", shape, surface, source.at - foot * source.faces, source.turns, size)
    seen = within({"moss": source.ground}, source.eye, wide / high)["moss"] if len(source.ground[0]) > 1 else source.ground
    return taken(lambda: [stood(each_) for each_ in (part, *seen)], source.eye, wide, high)


def measured(source: Source) -> str:
    spans = [f"{span:.1f}" for span in np.ptp(source.at, axis=0)[[0, 2]] if span > 0.05]
    apart = np.linalg.norm(source.at[:, None] - source.at[None], axis=2)
    np.fill_diagonal(apart, np.inf)
    return f"{len(source.at)} places over {' by '.join(spans)} m. The two nearest are {100 * apart.min():.0f} cm apart."


# The litter in a gust, by a program that runs on the graphics device.

GUST = Eye((2.6, 2.5, 4.4), (1.72, 0, -0.62), 24)      # over the path to the mound
BLOWN, MANY = 6.0, 12                           # how long it blows, and how many leaves round one make a drift


def drifted(litter: Part, numbers: np.ndarray, lie: Lie) -> Part:
    """The same leaves where a program left them. One that has many round it lies on a drift, and higher."""
    chance, (x, z), many = np.random.default_rng(1), numbers[:, :2].T, numbers[:, 4]
    at = np.column_stack([x, lie.height(x, z) + 0.010 + 0.0045 * np.minimum(many, 40) * chance.random(len(x)), z])
    return replace(litter, position=at, rotation=lying(at, facing(lie.height, x, z), chance, tip=0.35)["rotation"], lies_on=np.where(many < MANY, litter.lies_on, "drift"))


def apart(numbers: np.ndarray, following: np.ndarray, stands: dict, start: float, clear: float) -> np.ndarray:
    """How far the program's leaves are from those of the same rule in NumPy, in millimetres, when both have gone on from one state."""
    for step in range(gust.IN_A_FRAME):
        numbers = gust.stepped(numbers, stands, start + step * gust.STEP, BLOWN, clear)
    return 1000 * np.linalg.norm(numbers[:, :2] - following[:, :2], axis=1)


# What a maker is caught out by. Each answers what stands in the picture on the left, and with the other word what stands in that on the right.

def letters_mirrored(double_sided: bool):
    made = material("#a83a35", roughness=0.6, double_sided=double_sided)
    return [instances(model(letter(), material=made), [(-0.62, 0, 0), (0.62, 0, 0)], rotation=np.tile(turn((1, 0, 0), np.pi * 0.36), (2, 1)),
                      scale=[(1, 1, 1), (-1, 1, 1)])]


def slab():
    return model(Mesh.grid([[(-4, 0, -4), (4, 0, -4)], [(-4, 0, 4), (4, 0, 4)]]), material=material("#5d5b55", roughness=1))


def glass():
    return material("white", transmission=1, roughness=0, thickness=0.3, ior=1.25)


def under_glass(alpha_mode: str):
    chance = np.random.default_rng(2)
    at = np.column_stack([chance.uniform(-0.55, 0.55, 60), np.full(60, 0.01), chance.uniform(-0.45, 0.45, 60)])
    leaves = Part("leaf", maple_leaf(), lambda: material(tuple(REDS[1]), roughness=0.6, double_sided=True, alpha_mode=alpha_mode),
                  **lying(at, np.tile(UP, (60, 1)), chance), scale=np.full(60, 0.075))
    return [stood(leaves), sphere(0.3, position=(0, 0.3, 0), material=glass(), cast_shadow=False), slab()]


def shadow_of_glass(cast_shadow: bool):
    return [sphere(0.3, position=(0.05, 0.3, 0), material=glass(), cast_shadow=cast_shadow), slab()]


def on_the_mound(first: str):
    """Leaves laid on a steep side. To settle comes last, since what turns after it turns about the world's up and no longer their own."""
    at, faces = (rows[:260] for rows in over_mounds(260))
    spin, settle = turn(UP, np.random.default_rng(5).uniform(0, 2 * np.pi, len(at))), settled(faces)
    turns = after(settle, spin) if first == "spin" else after(spin, settle)
    return [stood(part) for part in (Part("leaf", maple_leaf(), lambda: material(tuple(REDS[1]), roughness=0.55, specular=0.15, double_sided=True),
                                          at + 0.02 * faces, turns, np.array([0.07])), azaleas()[1])]


def enlarged(made, left: int, top: int, wide: int, high: int, times: int):
    """A few pixels, each as a square."""
    return picture(np.repeat(np.repeat(pixels(made)[top:top + high, left:left + wide] / 255, times, 0), times, 1))


# The sheet.

COUNTED = {"On the tree": lambda part: part.lies_on == "twig", "In the air": lambda part: part.lies_on == "air",
           "Down": lambda part: (part.kind == "leaf") & np.isin(part.lies_on, ("moss", "stone")),
           "Moss": lambda part: (part.kind == "moss") & (part.size > 0), "Posts": lambda part: part.kind == "post"}
FRONT = -0.80, -0.55, -0.38                     # a sun that stands behind the lens
UNDER = Eye((1.4, 1.35, 1.0), (0.9, 1.93, -0.1), 26)       # a few leaves, from under them
ACROSS = (-4.2, 1.5), (-2.4, 1.0), (-0.6, 0.7), (1.2, 0.75), (3.2, 0.5), (5.4, 0.7)


def broken(code: str) -> str:
    """Code that may go on to the next line wherever a bracket opens."""
    return code.replace("(", "(\u200b")


def crossing(columns: list, rows: list, width: int):
    return box(text(""), *columns, *(part for line in rows for part in line), classes="crossing",
               grid_template_columns=f"{width}px repeat({len(columns)}, minmax(0, 1fr))")


def heading(label: str, code: str, caption: str = ""):
    return box(text(label, classes="label"), text(broken(code), classes="code"), *([text(caption, classes="caption")] if caption else []), gap=3, padding_right=10)


@sketch(size=(1440, 6640), capture_at=HELD, pixel_ratio=2)
def compute_variant():
    time = use_time()
    lie = Lie(stones_along(WALK))
    flight = Flight(LOOSE, WIND, lie)

    # The large picture. All that moves in it is one part, which is asked where it is at every frame.
    def stands(parts: dict[str, list]) -> list:
        return done(HOW, *pick(parts, RULES[SELECT], EYE), SURFACES[SURFACE])

    loose = computed(lambda: flight.at(time()))
    lies = computed(lambda: loose().lies_on)
    set_ = garden(None)
    on_tree = len(crown()) - LOOSE                  # and those of the loose that hang there too
    on_stones = int((set_["fallen"][0].lies_on == "stone").sum())
    in_air = computed(lambda: int((lies() == "air").sum()))
    fell = computed(lambda: LEAVES + int(np.isin(lies(), ("moss", "stone")).sum()))
    posts = each(computed(lambda: [fell() // PER_POST]), lambda many: group(*stands({"posts": tally(many * PER_POST, PER_POST)})))
    space = daylight(*stands({**set_, "loose": [loose]}), posts, eye=EYE, position="absolute", inset=0)

    def name(place, *said, live=False):
        return text(*said, classes=["name", {"live": live}]), place

    names = [name((-2.9, 2.62, 0), "On the tree ", computed(lambda: f"{on_tree + int((lies() == 'twig').sum()):,}")),
             name((1.75, 1.45, 0.4), "In the air ", computed(in_air)),
             name((-2.35, 0.10, 0.2), "Down ", computed(lambda: f"{fell():,}")),
             name((1.95, 0.02, 0.75), "On a stone ", computed(lambda: f"{on_stones + int((lies() == 'stone').sum()):,}"), live=SELECT == "On a stone"),
             name((-1.20, 0.15, 1.70), "Posts ", computed(lambda: f"{fell() // PER_POST}"), f", one for {PER_POST} down")]

    @use_frame
    def follow(frame: Frame):
        for label, place in names:
            label.translate_x, label.translate_y = space.to_local(*space.project(place)[:2])

    # What is under it waits its turn, one still or one table to a frame.
    waiting, turn_of = [], signal(-1)

    @use_frame
    def go_on(frame: Frame):
        if turn_of() < len(waiting):
            if turn_of() >= 0:
                waiting[turn_of()]()
            turn_of.set(turn_of() + 1)

    def later(made: Callable, **room):
        """What a call makes, when its turn has come. Until then there is room for it."""
        number = len(waiting)
        waiting.append(lambda: None)
        return box(when(computed(lambda: turn_of() > number), made), **room)

    def words(made: Callable, until="\u2026") -> Readable:
        """What a call answers, when its turn has come."""
        slot = signal(until)
        waiting.append(lambda: slot.set(made()))
        return slot

    def still_of(made: Callable, high: float):
        return image(words(made, picture(np.full((1, 1, 3), 0.92))), width="100%", height=high)

    # What is asked of the picture, at the moment that every still is of.
    still = garden(HELD)
    everything = [part for held in still.values() for part in held]
    leaves_down = np.concatenate([part.position[np.isin(part.lies_on, ("moss", "stone"))] for part in (*still["fallen"], *still["loose"])])
    on_a_stone = np.concatenate([part.position[part.lies_on == "stone"] for part in (*still["fallen"], *still["loose"])])
    nearest = np.argmin([stone.across(on_a_stone[:, 0], on_a_stone[:, 2])[0] for stone in lie.stones], axis=0)
    on_each = np.bincount(nearest, minlength=len(lie.stones))
    thick = on_each / lie.areas()
    gusts = [(at / 4, int((flight.at(at / 4).lies_on == "air").sum())) for at in range(int(4 * LAP) + 1)]

    PASSES = {
        "Beauty": lambda parts: [stood(part) for part in parts],
        "Clay": lambda parts: [stood(part, clay) for part in parts],
        "Which part": lambda parts: flat(parts, named(still)),
        "Which place": lambda parts: flat(parts, numbered(parts)),
        "Matte of the leaves": lambda parts: flat(parts, matte(parts, lambda part: part.kind == "leaf")),
        "Depth": lambda parts: by_depth(parts, EYE, near=2.5, far=13.5),
    }

    @cache
    def passed(name: str):
        stated = {"Beauty": {"pixel_ratio": 1}, "Clay": {"pixel_ratio": 1}, "Matte of the leaves": {**EXACT, "samples": 4}}
        return taken(lambda: PASSES[name](everything), EYE, WIDE, HIGH, **stated.get(name, EXACT))

    def seen_in_it():
        """How many places a rule picks, how many of them come into the picture, and how many are seen in it."""
        seen = np.unique(numbers(passed("Which place")))
        starts, lines = np.cumsum([1, *map(len, everything)]), []
        for label, asked in COUNTED.items():
            yes = [np.broadcast_to(asked(part), len(part)) for part in everything]
            placed = sum(int(rows.sum()) for rows in yes)
            framed = sum(int((rows & EYE.frames(part.position, SHAPE)).sum()) for rows, part in zip(yes, everything))
            visible = sum(int((rows & np.isin(start + np.arange(len(rows)), seen)).sum()) for rows, start in zip(yes, starts))
            lines.append(box(text(label, classes="label"), kit.meter((visible / placed, (framed - visible) / placed)),
                             text(f"{placed:,} placed, {framed:,} in the frame, {visible:,} seen", classes="caption"), gap=4))
        return box(*lines, gap=9)

    # The crossing. Every cell is measured against the picture in which nothing was done.
    cell = {"wide": 1130 / len(RULES), "high": 150}
    close = within(still, CLOSE, cell["wide"] / cell["high"])

    @cache
    def untouched() -> np.ndarray:
        return light(shot(close, CLOSE, **cell, how="as it is"))

    @cache
    def matted(select: str):
        """White where a rule picked and black elsewhere, which is also where the light of a cell is measured."""
        picked, others = pick(close, RULES[select], CLOSE)
        return taken(lambda: black_and_white(picked, others), CLOSE, **cell, **{**EXACT, "pixel_ratio": 2, "samples": 4})

    def crossed(select: str, surface: str):
        made, picked = shot(close, CLOSE, **cell, select=select, surface=surface), pixels(matted(select))[..., 0] > 250
        times = light(made)[picked].mean() / untouched()[picked].mean()
        return box(image(made, width="100%", height=cell["high"]), text(f"{times:.2f} times as bright", classes="caption"), gap=5)

    def reach(select: str) -> str:
        yes, no = pick(still, RULES[select], CLOSE)
        return f"{sum(map(len, yes)):,} places, {(pixels(matted(select))[..., 0] > 127).mean():.1%} of the picture"

    # What is done.
    round_tiles = pick(within(still, ROOF, 2), lambda part, eye: (part.kind == "tile") & (part.size > 0), ROOF)

    def treated(label: str, how: str, keeps: tuple, caption: str, surface=SURFACES[SURFACE]):
        def made(wide=440):
            return taken(lambda: done(how, *round_tiles, surface), ROOF, wide, 220, **({"sun_wide": 0} if how == "shadow only" else {}))

        def laid_in():
            """The hole, and a drawing in it: the round tiles are white in a matte, and there the drawing is seen."""
            hole = made(216)
            white = taken(lambda: black_and_white(*round_tiles), ROOF, 216, 220, **{**EXACT, "samples": 4, "pixel_ratio": 2})
            pen = Graphics(216, 220)            # as large as it is shown, since a shader does not fit a drawing to its room
            enamel(pen)
            return box(*(image(each_, width="100%", height=220) for each_ in (hole, shader(LAID_IN, hole, pen, white))), display="grid",
                       grid_template_columns="1fr 1fr", gap=8)

        dots = row(*(row(box(classes=["dot", {"full": kept}]), text(word, classes="caption"), gap=5, align_items="center")
                     for word, kept in zip(("seen", "hides", "casts"), keeps)), gap=14)
        return kit.figure(later(laid_in, height=220) if how == "held out" else still_of(made, 220), dots, label=label,
                          code=broken(kit.source(HOWS[how]).removeprefix("lambda part, surface: ")), caption=caption)

    frost = lambda own: material("#ffffff80", alpha_mode="blend", roughness=1)

    said, telling = {}, []
    round_it = within({"moss": still["moss"]}, PATCH, 1)["moss"] + still["stones"]
    for label, more, caption in SAYS:
        said |= more
        telling.append(kit.figure(still_of(lambda laid=places(**said): taken(lambda: [stood(part) for part in (laid, *round_it)], PATCH, 216, 216), 216), label=label,
                                  code=", ".join(f"{word}={value}" for word, value in more.items()) or "places()", caption=caption))

    # The litter of the still, swept. What comes back says where each leaf is and how many lie round it, and a rule picks by that.
    litter = still["fallen"][0]
    meets = gust.standing(lie.stones, still["posts"][0].position)
    every = gust.IN_A_FRAME * gust.STEP

    answers = {gust.CLEAR: [], 1e-9: []}         # as it is, and with no leaf near enough to another to push it

    def blow(clear: float):
        """A gust, a picture of it to a frame."""
        going = gust.swept(litter.position[:, ::2], meets, BLOWN, clear)
        waiting.extend([lambda: answers[clear].append(next(going))] * (round(BLOWN / every) + 1) + [lambda: next(going, None)])

    def blown(at: int, caption: Callable[[], str]):
        def made():
            parts = within({**still, "fallen": [drifted(litter, answers[gust.CLEAR][at], lie)], "loose": []}, GUST, 322 / 200)
            return taken(lambda: done("instead", *pick(parts, lambda part, eye: part.lies_on == "drift", GUST), SURFACES["Gilt"]), GUST, 322, 200)
        return kit.figure(still_of(made, 200), label=f"{at * every:.1f} s", caption=words(lambda: f"{(answers[gust.CLEAR][at][:, 4] >= MANY).sum():,} in a drift. {caption()}"))

    def by_the_mound() -> str:
        x, z, wide, _ = MOUNDS[0]
        before, now = (int((np.hypot(numbers[:, 0] - x, numbers[:, 1] - z) < wide + 0.5).sum()) for numbers in (answers[gust.CLEAR][0], answers[gust.CLEAR][-1]))
        return f"It is over. {now:,} lie within half a metre of the mound, where {before:,} did."

    def in_drifts():
        many = [int((numbers[:, 4] >= MANY).sum()) for numbers in answers[gust.CLEAR]]
        return kit.chart([(at * every, number) for at, number in enumerate(many)], x=(0, BLOWN), x_ticks={0: "0 s", 2: "2", 4: "4", 6: "6 s"}, y_ticks=3, marked=True, height=130)

    def held_to_it():
        """The program beside the same rule in NumPy, as it is and with no heap, from one state at the height of the gust."""
        middle = round(BLOWN / every) // 2
        with_, without = (apart(numbers[middle], numbers[middle + 1], meets, middle * every, clear) for clear, numbers in answers.items())
        lines = [(label, *(f"{measure(far):.3f} mm" for far in (with_, without)))
                 for label, measure in (("Half of the leaves", np.median), ("99 of a hundred", lambda far: np.quantile(far, 0.99)), ("The farthest", np.max))]
        return box(kit.table(lines, heads=("Apart by, after 10 steps", "as it is", "no heap")), text(
            f"{(with_ > 0.1).sum()} leaves come out more than a tenth of a millimetre apart. In the gust run again without the heap it is {(without > 0.1).sum()}: which of two leaves slides "
            "off the other hangs on the last bit of a number.", classes="caption"), gap=8)

    def in_the_gust():
        blow(gust.CLEAR)
        return kit.comparison(
            blown(0, lambda: f"{len(litter):,} of the {down(still):,} that are down in the large picture: those that lay there before the first let go."),
            blown(12, lambda: "The wind is rising, and the stones stop what comes along the moss."),
            blown(20, lambda: "Leaves run in the gaps, and lie where a stone keeps the wind off."),
            blown(36, by_the_mound))

    def beside_numpy():
        blow(1e-9)
        return later(held_to_it, min_height=150)

    # The large picture again, told otherwise.
    def changed(label: str, code: str, caption: str, select=SELECT, sun=SUN, eye=EYE, **words):
        return kit.figure(still_of(lambda: shot(garden(HELD, **words) if words else still, eye, 322, 152, select=select, sun=sun), 152), label=label, code=code, caption=caption)

    def caught(left: Callable, right: Callable, high=150, **said):
        return kit.figure(box(still_of(left, high), still_of(right, high), display="grid", grid_template_columns="1fr 1fr", gap=8), **said)

    def near(bodies: Callable, eye: Eye, *said):
        return lambda: taken(lambda: bodies(*said), eye, 157, 150)

    lens, table, side = Eye((0, 1.2, 5.6), (0, -0.05, 0), 24), Eye((0, 1.6, 2.6), (0, 0.16, 0), 24), Eye((2.2, 0.75, 0.75), (2.95, 0.36, -0.75), 24)
    twice = pick(within(still, LOW, 157 / 150), RULES["On a stone"], LOW)
    ground_only = {"moss": [earth()], "stones": still["stones"]}

    def in_one_plane():
        return done("as it is", *twice, None) + [stood(part, SURFACES["Ink"], cast_shadow=False) for part in twice[0]]

    def asked_whole():
        """Each part by its places alone, and the ground has one, in its middle."""
        yes = [np.broadcast_to(RULES["Near the lens"](part, CLOSE), len(part)) for held in ground_only.values() for part in held]
        return [stood(part.rows(rows == want), surface) for part, rows in zip((part for held in ground_only.values() for part in held), yes)
                for want, surface in ((True, SURFACES["Ink"]), (False, None)) if (rows == want).any()]

    def snowed(keeps_tint: bool):
        made = SURFACES["Snow"](None)
        words = lambda own: {"color": made.color, "roughness": 1, "specular": 0.2}
        return done("instead", *twice, words if keeps_tint else SURFACES["Snow"])

    def edge(samples: int):
        """A few of the numbers, enlarged, and how much of all the picture has a number that is no place's."""
        made = passed("Which place") if samples == 1 else taken(lambda: PASSES["Which place"](everything), EYE, WIDE, HIGH, **{**EXACT, "samples": samples})
        edges.append((numbers(made) > sum(map(len, everything))).mean())
        return enlarged(made, 748, 210, 23, 22, 12)

    edges = []

    @cache
    def sunned(sun):
        return shot(still, EYE, 322, 152, sun=sun)

    def from_the_front() -> str:
        """How much the leaves on the tree and the plaster each gain by a sun that stands behind the lens."""
        gains = []
        for asked in (lambda part: part.lies_on == "twig", lambda part: (part.kind == "wall") & (part.size == 0)):
            there = pixels(taken(lambda: flat(everything, matte(everything, asked)), EYE, 322, 152, **{**EXACT, "pixel_ratio": 2, "samples": 4}))[..., 0] > 200
            gains.append(light(sunned(FRONT))[there].mean() / light(sunned(SUN))[there].mean())
        return (f"The plaster is {gains[1]:.1f} times as bright, and has the tree's shadow on it. The crown is {gains[0]:.2f} times, and no less, since its leaves "
                "lie level and the sun falls on their tops from either side.")

    def under(through: float):
        """Leaves from beneath, with the sun on their other side."""
        return shot({**still, "moss": still["moss"][1:]}, UNDER, 157, 152, select="Leaves", surface=lambda own: {"diffuse_transmission": through})

    def which_part():
        """The colours of the parts, by the groups they are of."""
        colors, at_ = named(still), np.cumsum([0, *map(len, still.values())])
        return box(*(box(row(*(box(height=12, flex=1, background="#" + "".join(f"{round(255 * part):02x}" for part in color)) for color in colors[start:end]), gap=1),
                         text(GROUPS[group_], classes="label"), text(f"{end - start} part{'s' if end - start > 1 else ''}, {sum(map(len, still[group_])):,} place"
                                                                     f"{'s' if sum(map(len, still[group_])) > 1 else ''}", classes="caption"), gap=3)
                     for group_, start, end in zip(still, at_, at_[1:])), display="grid", grid_template_columns=f"repeat({len(still)}, minmax(0, 1fr))", gap=8)

    program = gust.SWEEP.splitlines()
    heart = slice(next(at for at, line in enumerate(program) if "var heap" in line), next(at for at, line in enumerate(program) if "let most" in line))
    focus = lambda: shader(FOCUS, passed("Beauty"), passed("Depth"), size=(WIDE, HIGH), sharp=1 - (6.7 - 2.5) / 11, widest=11)
    ginkgo = lambda: shader(GINKGO, passed("Beauty"), passed("Matte of the leaves"))
    fewest = garden(HELD, leaves=3000)

    return kit.stage(
        box(space, *(label for label, _ in names), classes="room", width=WIDE, height=HIGH),
        kit.columns(
            kit.section("What came back", kit.numeral(computed(lambda: f"{fell():,}"), font_size=96, padding_bottom=10),
                text(computed(lambda: f"leaves are down, so {fell() // PER_POST} posts stand along the path, one for each {PER_POST}, the first of them by the wall. "
                                      f"With those on the tree and in the air there are always {on_tree + LOOSE + LEAVES:,}."), classes="caption"),
                kit.chart(gusts, x=(0, LAP), x_ticks={0: "0 s", 10: "10", 20: "20 s"}, y_ticks=3, at=computed(lambda: time() % LAP), marked=True, height=96),
                text("Leaves in the air, through a lap. The wind gets up three times.", classes="caption")),
            kit.section("Placed, in the frame, seen", later(seen_in_it, min_height=232),
                kit.legend([(RED, "Seen"), (INK, "In the frame, and hidden"), (kit.PALETTE.rule, "Out of it")], flex_direction="row", gap=12),
                text(f"Seen is how many different numbers there are in the picture beneath called Which place, at {HELD} s, one pixel to a unit. "
                     "The others lie behind something, or are smaller than a pixel.", classes="caption"),
                note="Three numbers, not one."),
            kit.section("Leaves on each stone", kit.chart([(str(at + 1), round(float(many))) for at, many in enumerate(thick)], kind="bar", height=190,
                                                          marked=str(int(thick.argmax()) + 1)),
                text(f"To a square metre, the stones in the order of the path from you to the wall. Most lie where the wind brings what the crown lets go. The {on_each[on_each.argmax()]} on "
                     f"stone {on_each.argmax() + 1} are the most on any, and it is {lie.areas()[on_each.argmax()] / np.median(lie.areas()):.1f} times as large as most, "
                     f"so size and wind both count. There are {on_each.sum()} on them all.", classes="caption")),
            kit.section("From above", kit.well(lambda pen: plan(pen, still, leaves_down), padding=0, height=262),
                text("Leaves on the tree in ink and those that are down in red, between the two lines that the lens takes in. The arrow is how far "
                     "the wind carries a leaf from the top of the tree.", classes="caption")),
            spans=(3, 3, 3, 3)),
        kit.section("How a place is made", kit.comparison(telling),
                    note="The same two hundred leaves on a square metre, each time told one thing more. The turns are made in this order: spin, tip, settle."),
        kit.section("Any part, in any surface", crossing(
            [box(heading(label, kit.source(asked_).removeprefix("lambda part, eye: ")), later(lambda label=label: text(reach(label), classes="caption"), min_height=28), gap=3)
             for label, asked_ in RULES.items()],
            [*((heading(surface, kit.source(call).removeprefix("lambda own: "), CHANGES.get(surface, "")),
                *(later(lambda select=select, surface=surface: crossed(select, surface), height=170) for select in RULES)) for surface, call in SURFACES.items()),
             (heading("Matte", "black_and_white(picked, others)", "White, and all else black: what a compositor is given."),
              *(still_of(lambda select=select: matted(select), cell["high"]) for select in RULES))], 200),
            note="A rule is asked of every place. Under each picture is how bright what was picked has become, against what it was."),
        kit.section("What is done with those that were picked", kit.comparison(
            treated("Another surface", "instead", (True, True, True), "Gilt in place of its own."),
            treated("A surface over its own", "over", (True, True, True), "Frost, which is seen through, a millimetre and a half above each tile.", frost),
            treated("Seen alone", "alone", (True, True, True), "The others are not stood, and what they hid is seen: the tiles of the far side.", lambda own: {}),
            treated("Held out", "held out", (False, True, True), "Unlit, in the colour of the sky: a hole. On the right a flat drawing is laid in it, by a matte of the same tiles."),
            treated("Its shadow alone", "shadow only", (False, False, True), "No word says it, so they were moved up the sun's own light, out of the picture. The ridge, which lies between, is now in their shade too."),
            treated("No shadow", "unshadowed", (True, True, False), "The lower half of the roof between them is in the sun, and they come off it. The upper is in the shade of the ridge."), columns=3),
            note="The round tiles of the wall. To be seen, to hide what is behind and to throw a shadow are three things."),
        kit.section("Any places, as any body", crossing(
            [heading(label, kit.source(mesh.func if isinstance(mesh, partial) else mesh).split("(")[0].removeprefix("def ")) for label, (mesh, *_) in BODIES.items()],
            [(heading(label, call.__name__ + "()", measured(source)), *(still_of(lambda source=source, body=body: dressed(source, body, 280, 168), 168) for body in BODIES))
             for label, call in SOURCES.items() for source in [call()]], 200),
            note="Each source with the ground it was worked out for, and each body set down by its own foot. The letter shows which way round a thing is set."),
        kit.section("Swept, on the graphics device", in_the_gust(),
            box(height=4), kit.columns(
                kit.section("In a drift", later(in_drifts, height=130),
                    text(f"Leaves with {MANY} or more within {100 * gust.CLEAR:.0f} cm. The program counts them for each leaf while it looks for those it touches.",
                         classes="caption"), minor=True),
                kit.section("The heart of it", kit.listing(*(line.removeprefix("    ") for line in program[heart]), marked=("place", "heap"), font_size=11),
                    text(f"Each of {len(litter):,} leaves looks at every other, {round(BLOWN / every)} times {gust.IN_A_FRAME} steps. A leaf is a column of a picture, each of its {len(gust.ROWS)} "
                         "numbers a row of it, 24 bits in red, green and blue.", classes="caption"), minor=True),
                kit.section("Held to the same rule in NumPy", beside_numpy(), minor=True),
                spans=(3, 5, 4)),
            note="A program moves every leaf, the numbers come back, and the rule picks those that lie in a drift."),
        kit.section("The passes", kit.comparison(*(kit.figure(still_of(partial(passed, label), 101), label=label, code=broken(kit.source(call).removeprefix("lambda parts: ")))
                                                   for label, call in PASSES.items())),
            which_part(), box(height=4), kit.columns(
                kit.figure(still_of(ginkgo, 316), label="Ginkgo", code=kit.source(ginkgo).removeprefix("lambda: "),
                           caption="Where the matte is white, red is turned to yellow and keeps its light. No leaf was told."),
                kit.figure(still_of(focus, 316), label="In focus at 6.7 m", code=kit.source(focus).removeprefix("lambda: "),
                           caption="Each point gathers from as far round it as its depth is from the one that is sharp."),
                spans=(6, 6)),
            note=f"The set once more in surfaces that say what is where, and two pictures made of those alone. Which part has a colour for each of the {len(everything)}, which are named under it."),
        kit.section("What a maker is caught out by", kit.comparison(
            caught(near(on_the_mound, side, "spin"), near(on_the_mound, side, "settle"), label="The order of turns", code="after(settle, spin), after(spin, settle)",
                   caption="after(second, first) is one turn and then another. A leaf that is settled and then spun turns about the world's up, not its own, and stands out of the mound."),
            caught(near(asked_whole, CLOSE), near(lambda: done("instead", *pick(ground_only, RULES["Near the lens"], CLOSE), SURFACES["Ink"]), CLOSE),
                   label="A rule by place, of one place", code="part.away(eye.position) < 2.7",
                   caption="Asked of the ground, which has one place, in its middle, the rule says no. On the right it is asked of each of its triangles."),
            caught(near(snowed, LOW, True), near(snowed, LOW, False), label="A colour on a colour", code='replace(own, color="#d5dade")',
                   caption="The tint of a place multiplies the colour of a surface, so snow that keeps the red of a leaf is as red as the leaf. On the right the places have no tint."),
            caught(near(in_one_plane, LOW), near(lambda: done("over", *twice, SURFACES["Ink"]), LOW), label="Laid over itself", code="lifted(part)",
                   caption="Ink on each leaf. In one plane with it the first that was drawn is seen, so on the right it is lifted by 1.5 mm."),
            caught(near(letters_mirrored, lens, False), near(letters_mirrored, lens, True), label="Mirrored", code="scale=(-1, 1, 1)",
                   caption="A scale under 0 turns a body inside out, and its far walls are seen. On the right, double_sided=True."),
            caught(near(under_glass, table, "opaque"), near(under_glass, table, "blend"), label="Behind glass", code='alpha_mode="blend"',
                   caption="The same leaves under a glass ball. On the right they blend, though nothing shows through them, and the glass does not see them."),
            caught(near(shadow_of_glass, table, True), near(shadow_of_glass, table, False), label="The shadow of glass", code="cast_shadow=False",
                   caption="A shadow is all or nothing: clear glass throws that of a stone, or none. Neither is what glass does."),
            kit.figure(box(still_of(partial(edge, 1), 150), still_of(partial(edge, 4), 150), display="grid", grid_template_columns="1fr 1fr", gap=8), label="A number at an edge",
                       code="samples=1, samples=4", caption=words(lambda: f"Smoothing mixes the numbers of two places into a third. On the right {edges[-1]:.0%} of all the large picture names no place there is.")),
            columns=4), note="Each on the left, and on the right with one thing changed."),
        kit.section("One word changed", kit.comparison(
            changed("Every place", 'select="Everything"', "The set in one surface, with its shapes and its shadows.", select="Everything"),
            changed("Fewer leaves", "leaves=3000", f"{down(fewest):,} are down, so {down(fewest) // PER_POST} posts stand, and the rope goes as far. Nothing else was told.", leaves=3000),
            changed("No wind", "wind=(0, 0)", "The litter is the crown, laid straight down.", wind=(0, 0)),
            changed("Wind to the wall", "wind=(0.3, -1.2)", "What would go past the wall lies in a drift at its foot.", wind=(0.3, -1.2)),
            changed("Another body", "body=letter", "On the twigs, in the air and on the ground, each turned as a leaf was. Seen from near, at the eleventh stone.", body=letter, eye=LOW),
            changed("Another way through", "walk=ACROSS", "Stones, posts and rope go along it, and moss and leaves lie by it.", walk=ACROSS),
            kit.figure(still_of(partial(sunned, FRONT), 152), label="The sun in front", code=f"sun={FRONT}", caption=words(from_the_front)),
            caught(partial(under, 0.75), partial(under, 0.0), 152, label="A leaf that keeps its light", code="diffuse_transmission=0.75, 0",
                   caption="From under the crown, with the sun over it. On the right no light comes through a leaf."),
            columns=4), note="The large picture, made again by the same calls."),
        title="Any part, any places",
        subtitle="A rule is asked of every place in a set, and what it picks is drawn in another surface. A place comes of a cause, and any body can stand there.",
        footer=f"A set of {sum(map(len, everything)):,} places in {len(everything)} parts. They are worked out on the processor, but for those of the gust. "
               "What the device works out comes back before it is drawn: no body takes its places from there directly.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".room", position="relative", overflow="hidden", flex_shrink=0),
            rule(".name", position="absolute", left=0, top=0, padding=(2, 6), background=PALE, font_size=12, font_weight=700, font_variant_numeric="tabular-nums"),
            rule(".live", color=RED),
            rule(".crossing", display="grid", gap=(14, 8)),
            rule(".code", font_size=10, overflow_wrap="break-word"), rule(".caption", font_size=11),
            rule(".dot", width=8, height=8, border_radius=4, border=(1, "solid", INK)), rule(".full", background=INK),
        ])


def plan(pen: Graphics, parts: dict[str, list[Part]], leaves: np.ndarray):
    """The set from above, with the wall at the top."""
    pen.translate(pen.width / 2 - 8, 0)
    pen.scale(pen.width / 9.4)
    pen.translate(0, -WALL + 0.35)
    pen.no_stroke()
    pen.fill(GREY)
    pen.rect(-7, WALL - 0.17, 14, 0.34)
    way = np.linspace(0, 2 * np.pi, 40)
    for stone in stones_along(WALK):
        out = rim(way, stone.cut)
        across, along = stone.wide * out * np.cos(way), stone.deep * out * np.sin(way)
        pen.fill(kit.PALETTE.sky)
        pen.polygon([*zip(stone.x + across * np.cos(stone.turned) + along * np.sin(stone.turned),
                          stone.z - across * np.sin(stone.turned) + along * np.cos(stone.turned))])
    for at, color, size in ((crown().position[::3], INK, 0.016), (leaves, RED, 0.018)):
        inside = EYE.frames(at, SHAPE)
        for which, tone in ((~inside, kit.PALETTE.sky), (inside, color)):
            pen.fill(tone)
            pen.instances(Path.circle(0, 0, size), at[which][:, ::2])
    pen.fill(INK)
    for part in parts["posts"]:
        if part.kind == "post":
            pen.instances(Path.circle(0, 0, 0.05), part.position[:, ::2])
    ahead, wide = np.subtract(EYE.target, EYE.position), np.tan(np.radians(EYE.fov / 2)) * SHAPE
    pen.stroke(kit.PALETTE.ash)
    pen.stroke_width(0.02)
    for side in (-1, 1):                        # what the lens takes in lies between two lines
        turned_by = np.arctan(side * wide)
        x = ahead[0] * np.cos(turned_by) - ahead[2] * np.sin(turned_by)
        z = ahead[0] * np.sin(turned_by) + ahead[2] * np.cos(turned_by)
        pen.line(EYE.position[0], EYE.position[2], EYE.position[0] + 3 * x, EYE.position[2] + 3 * z)
    pen.stroke(INK)
    pen.stroke_width(0.035)
    x, z = TREE[0], TREE[2]
    reach_x, reach_z = (each_ * 2.6 / FALLING for each_ in WIND)
    pen.line(x, z, x + reach_x, z + reach_z)
    way = np.arctan2(reach_z, reach_x)
    for side in (-1, 1):
        pen.line(x + reach_x, z + reach_z, x + reach_x - 0.22 * np.cos(way + 0.45 * side), z + reach_z - 0.22 * np.sin(way + 0.45 * side))
