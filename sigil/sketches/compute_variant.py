"""A maple loses its leaves over a moss garden, and any part of it is drawn in any surface, by a rule, and any body stands at any places.

A set is a list of parts, and a part is one mesh at a number of places. A place
has a cause: a twig, a fall in the wind, a walk, a surface to lie on. It says
more than where. It has a turn, a size and a tint, and two facts that a rule
may ask for, how large the thing there is and what it lies on.

A rule is asked of every place of every part, and so it reaches one leaf in
nine thousand as it does the wall. What it picks is drawn in another surface,
over its own, alone, as a hole or as nothing but a shadow. And the picture is
asked in turn: which places are seen in it is counted from one in which each has a
number for its colour.

A program on the graphics device moves the litter in a gust, each leaf by the
wind, the stones and every other leaf. What it answers comes back as numbers, and
a rule picks by them: what lies in a drift.

The large picture is live. A leaf lets go, falls and lies, and the posts of the
path are the tally, one for each five hundred leaves that are down.

EDIT THESE FIRST, a word or a number each
  SELECT: a name in RULES. A rule is a function of a part and the eye that answers yes or no, for all of the part or place by place.
  SURFACE: a name in SURFACES. Each is told the surface a thing has, and answers with another or with a change of that one.
  HOW: instead, over, alone, held_out, shadow_only or unshadowed, what is done with those that were picked.
  EYE, CLOSE: where the large picture and those of the crossing are taken from. SUNLIGHT, SKYLIGHT: how much of each there is.
  In compute_variant/garden.py: LEAVES, how many are down before the first lets go; LOOSE, how many let go in a lap; WIND, how far it
    carries a leaf in a second, to the right and toward you; PER_POST, how many leaves a post stands for; WALK, where the path goes;
    SUN, the way its light goes; TIERS, where the crown is; REDS, LEAF, the tints and the sizes of a leaf; TUFTS, how much moss.
  In compute_variant/gust.py: BLOWS, WAY, how hard the gust is and which way it goes; REST, what wind a leaf lies still in.
"""

import gc
from collections.abc import Callable
from dataclasses import replace
from functools import lru_cache, partial
from typing import NamedTuple

import numpy as np

from compute_variant import gust
from compute_variant.garden import (
    FALLING, LAP, LEAVES, LOOSE, MOUNDS, PER_POST, REDS, SUN, TREE, TUFTS, UP, WALK, WALL, WIND, Eye, Flight, Lie, Part, after, azaleas, crown, down, earth, facing,
    garden, ground, half_pipe, landed, lying, maple_leaf, moss, over_mounds, picture, rim, settled, sky, stone_mesh, stone_parts, stones_along, tally, tree, turn, turned,
    unit, wall,
)
from sigil import Frame, Graphics, Path, Session, kit, sketch, solids, use_frame, use_time
from sigil.compositor import shader
from sigil.elements import box, image, row, rule, text
from sigil.signals import computed, each
from sigil.text import layout
from sigil.world import Mesh, directional_light, environment, group, instances, material, model, scene, sphere, texture

INK, RED, GREY, PALE = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.background
AIR = "#eae7e0"                                 # what is behind everything

EYE = Eye((2.3, 1.55, 7.6), (0.35, 1.12, -1.2), 26)
CLOSE = Eye((2.35, 1.05, 2.9), (1.05, 0.02, 0.25), 25)      # the path under the crown
LOW = Eye((0.42, 0.74, 2.05), (0.88, 0.06, 0.86), 17)       # and one of its stones
ROOF = Eye((3.5, 2.85, -1.3), (3.0, 1.72, -3.5), 27)        # the tiles of the wall, which stand in the sun
WIDE, HIGH = 1360, 640
HELD = 9.2                                      # the moment of the lap at which every still is taken
SUNLIGHT, SKYLIGHT = 7.0, 2.7


# A rule, and the surface.

RULES = {
    "Leaves": lambda part, eye: part.kind == "leaf",
    "On a stone": lambda part, eye: part.lies_on == "stone",
    "Large stones": lambda part, eye: (part.kind == "stone") & (part.size > 0.7),
    "Near the lens": lambda part, eye: part.away(eye.position) < 2.7,
    "Everything": lambda part, eye: True,
}
SURFACES = {
    "Ink": lambda own: material("#2b2b30", roughness=0.7, specular=0.5),
    "Snow": lambda own: material("#f4f6f8", roughness=1, sheen_color="white", sheen_roughness=0.6),
    "Gilt": lambda own: material("#ffc65c", metallic=1, roughness=0.24),
    "Wet": lambda own: replace(own, roughness=0.35, clearcoat=0.7, clearcoat_roughness=0.05),
    "Matte": lambda own: material("#ffffff", unlit=True),
}


def pick(parts: dict[str, list[Part]], asked: Callable, eye: Eye) -> tuple[list[Part], list[Part]]:
    """The places that a rule picks, and the others, each as parts again: a part it divides comes out as two."""
    picked, others = [], []
    for part in (part for held in parts.values() for part in held):
        yes = np.broadcast_to(asked(part, eye), len(part))
        picked += [part.rows(yes)] if yes.any() else []
        others += [part.rows(~yes)] if not yes.all() else []
    return picked, others


def stood(part: Part, surface: Callable | None = None, now: Callable[[], Part] | None = None, **said):
    """A part as a body of the scene, or as it is from moment to moment. Its places keep their tints while its surface keeps its colour."""
    def told(name: str):
        return getattr(part, name) if now is None else computed(lambda: getattr(now(), name))

    own = part.surface()
    made = own if surface is None else replace(surface(own), double_sided=own.double_sided)
    tinted = part.color is not None and made.color == own.color and not made.unlit
    return instances(model(part.mesh, material=made), told("position"), rotation=told("rotation"), scale=told("scale"),
                     color=told("color") if tinted else None, **said)


# What is done with those that were picked. Each answers the bodies of the scene.

def as_it_is(picked: list[Part], others: list[Part], surface: Callable) -> list:
    return [stood(part) for part in (*picked, *others)]


def instead(picked: list[Part], others: list[Part], surface: Callable) -> list:
    return [stood(part) for part in others] + [stood(part, surface) for part in picked]


def over(picked: list[Part], others: list[Part], surface: Callable) -> list:
    """A second body lies on the first, lifted off it and larger by a little. Of two in one plane the first drawn would be seen."""
    lifted = (replace(part, position=part.position + 0.0015 * turned(part.rotation, UP), scale=part.scale * 1.01) for part in picked)
    return as_it_is(picked, others, surface) + [stood(part, surface, cast_shadow=False) for part in lifted]


def alone(picked: list[Part], others: list[Part], surface: Callable) -> list:
    return [stood(part) for part in picked]


def held_out(picked: list[Part], others: list[Part], surface: Callable) -> list:
    """No light falls on it and it has the colour of what is behind everything, so it is a hole in whatever it stands before."""
    return instead(picked, others, lambda own: material(AIR, unlit=True))


def shadow_only(picked: list[Part], others: list[Part], surface: Callable) -> list:
    """Moved up the sun's own light until it is out of the picture, a thing throws its shadow where it did, if the sun has no size,
    and on whatever is between as well."""
    away = 14 * unit(np.array(SUN))
    return [stood(part) for part in others] + [stood(replace(part, position=part.position - away)) for part in picked]


def unshadowed(picked: list[Part], others: list[Part], surface: Callable) -> list:
    return [stood(part) for part in others] + [stood(part, cast_shadow=False) for part in picked]


SELECT, SURFACE, HOW = "On a stone", "Gilt", instead


# The picture.

def daylight(*bodies, eye: Eye, sun=SUN, soft="0.8deg", **stated):
    """A scene in the light of the garden: a low sun behind the tree, and the sky it stands in."""
    return scene(*bodies, directional_light(sun, intensity=SUNLIGHT, color="#ffe0b8", shadows=True, angular_size=soft), **{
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
    return taken(lambda: how(picked, others, SURFACES[surface]), eye, wide, high, **stated)


def pixels(made) -> np.ndarray:
    return np.frombuffer(made.rgba8(), np.uint8).reshape(made.height, made.width, 4)[..., :3].astype(int)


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


SAYS = (("Where", "at", {}, "All face one way, and lie level where the stone does not."),
        ("Settled", "settle=True", {"settle": True}, "Each lies along what is under it."),
        ("Spun", "spin=True", {"spin": True}, "Turned about its own up, so there is no pattern."),
        ("Tipped", "tip=0.2", {"tip": 0.2}, "A little, so that each takes the light otherwise."),
        ("A size", "sizes=True", {"sizes": True}, "Three to six centimetres from stalk to point."),
        ("A tint", "tints=True", {"tints": True}, "Four reds, some in more shade than others."))


# Any places, as any body.

class Source(NamedTuple):
    """Places that come of one cause, how large a thing at them may be, and the ground they were worked out for."""

    at: np.ndarray
    turns: np.ndarray
    size: float
    ground: list[Part]
    eye: Eye


def along_a_walk() -> Source:
    stones = stones_along(WALK)
    at = np.array([(stone.x, 0.02, stone.z) for stone in stones])
    at[:, 1] += ground(at[:, 0], at[:, 2])
    return Source(at, turn(UP, [stone.turned for stone in stones]), 0.46, [moss(TUFTS, Lie()), earth()], Eye((1.6, 1.9, 6.6), (1.1, 0, 1.2), 27))


def over_a_mound() -> Source:
    at, faces = over_mounds(230)
    chance = np.random.default_rng(3)
    laid = lying(at[:230], faces[:230], chance, tip=0, lift=0.02)
    return Source(laid["position"], laid["rotation"], 0.13, [moss(TUFTS, Lie()), earth(), azaleas()[1]], Eye((3.0, 1.5, 2.2), (3.35, 0.24, -1.15), 26))


def by_a_fall() -> Source:
    chance = np.random.default_rng(8)
    x, z = landed(crown().position[chance.integers(5000, size=240)], WIND, chance)
    at = np.column_stack([x, ground(x, z), z])
    laid = lying(at, facing(ground, x, z), chance, tip=0.1, lift=0.02)
    return Source(laid["position"], laid["rotation"], 0.17, [moss(TUFTS, Lie()), earth(), tree()], Eye((0.9, 2.5, 4.4), (0.0, 0.0, -0.9), 36))


def on_a_roof() -> Source:
    tiles = next(part for part in wall() if part.kind == "tile" and len(part) > 1)
    front = tiles.rows(slice(0, len(tiles) // 2))
    return Source(front.position, front.rotation, 0.20, [part for part in wall() if len(part) == 1], Eye((0.7, 2.75, -1.2), (0.15, 1.78, -3.5), 30))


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
    "Letter": (letter, lambda: material("#e9e4d8", roughness=0.7), 0.9),
}


def dressed(source: Source, body: str, wide: float, high: float):
    """A body at every place of a source, on the ground that belongs to it."""
    mesh, surface, one_unit = BODIES[body]
    part = Part("any", mesh(), surface, source.at, source.turns, source.size * np.broadcast_to(one_unit, (1, 3)))
    seen = within({"moss": source.ground}, source.eye, wide / high)["moss"] if len(source.ground[0]) > 1 else source.ground
    return taken(lambda: [stood(each_) for each_ in (part, *seen)], source.eye, wide, high)


def measured(source: Source) -> str:
    wide, high, deep = np.ptp(source.at, axis=0)
    apart = np.linalg.norm(source.at[:, None] - source.at[None], axis=2)
    np.fill_diagonal(apart, np.inf)
    return f"{len(source.at)} places in {wide:.1f} by {high:.1f} by {deep:.1f} m. The two nearest are {100 * apart.min():.0f} cm apart."


# The litter in a gust, by a program that runs on the graphics device.

GUST = Eye((2.6, 2.5, 4.4), (1.72, 0, -0.62), 24)      # over the path to the mound
BLOWN, MANY = 6.0, 12                           # how long it blows, and how many leaves round one make a drift


def drifted(litter: Part, numbers: np.ndarray, lie: Lie) -> Part:
    """The same leaves where a program left them. One that has many round it lies on a drift, and higher."""
    chance, (x, z), many = np.random.default_rng(1), numbers[:, :2].T, numbers[:, 4]
    at = np.column_stack([x, lie.height(x, z) + 0.010 + 0.0035 * np.minimum(many, 30) * chance.random(len(x)), z])
    return replace(litter, position=at, rotation=after(settled(facing(lie.height, x, z)), turn(UP, chance.uniform(0, 2 * np.pi, len(x)))),
                   lies_on=np.where(many < MANY, litter.lies_on, "drift"))


def apart(numbers: np.ndarray, following: np.ndarray, stones: tuple, start: float) -> np.ndarray:
    """How far the program's leaves are from those of the same rule in NumPy, in metres, when both have gone on from one state."""
    for step in range(gust.IN_A_FRAME):
        numbers = gust.stepped(numbers, stones, start + step * gust.STEP, BLOWN)
    return np.linalg.norm(numbers[:, :2] - following[:, :2], axis=1)


# What a maker is caught out by.

def letters_mirrored(double_sided: bool):
    def bodies():
        made = material("#a83a35", roughness=0.6, double_sided=double_sided)
        turns = turn((1, 0, 0), np.pi * 0.36)
        return [instances(model(letter(), material=made), [(-0.62, 0, 0), (0.62, 0, 0)], rotation=np.tile(turns, (2, 1)),
                          scale=[(1, 1, 1), (-1, 1, 1)])]
    return bodies


def under_glass(alpha_mode: str):
    def bodies():
        chance = np.random.default_rng(2)
        at = np.column_stack([chance.uniform(-0.55, 0.55, 60), np.full(60, 0.01), chance.uniform(-0.45, 0.45, 60)])
        leaves = Part("leaf", maple_leaf(), lambda: material(tuple(REDS[1]), roughness=0.6, double_sided=True, alpha_mode=alpha_mode),
                      **lying(at, np.tile(UP, (60, 1)), chance), scale=np.full(60, 0.075))
        return [stood(leaves), sphere(0.3, position=(0, 0.3, 0), material=material("white", transmission=1, roughness=0, thickness=0.3, ior=1.25)),
                model(Mesh.grid([[(-4, 0, -4), (4, 0, -4)], [(-4, 0, 4), (4, 0, 4)]]), material=material("#5d5b55", roughness=1))]
    return bodies


def enlarged(made, left: int, top: int, wide: int, high: int, times: int):
    """A few pixels, each as a square."""
    return picture(np.repeat(np.repeat(pixels(made)[top:top + high, left:left + wide] / 255, times, 0), times, 1))


# The sheet.

COUNTED = {"On the tree": lambda part, eye: part.lies_on == "twig", "In the air": lambda part, eye: part.lies_on == "air",
           "Down": lambda part, eye: (part.kind == "leaf") & np.isin(part.lies_on, ("moss", "stone")),
           "Moss": lambda part, eye: (part.kind == "moss") & (part.size > 0)}


@sketch(size=(1440, 6275), capture_at=HELD, pixel_ratio=2)
def compute_variant():
    time = use_time()
    still = garden(HELD)
    lie = Lie(stones_along(WALK))
    flight = Flight(LOOSE, WIND, lie)

    # The large picture. All that moves in it is one part, which is asked where it is at every frame.
    loose = computed(lambda: flight.at(time()))
    lies = computed(lambda: loose().lies_on)
    on_tree = len(crown()) - LOOSE                  # and those of the loose that hang there too
    in_air = computed(lambda: int((lies() == "air").sum()))
    fell = computed(lambda: LEAVES + int(np.isin(lies(), ("moss", "stone")).sum()))
    asked = RULES[SELECT]
    picked, others = pick(garden(None), asked, EYE)

    def moving(want: bool):
        def rows() -> Part:
            return loose().rows(np.broadcast_to(asked(loose(), EYE), len(loose())) == want)
        return computed(rows)

    posts = each(computed(lambda: [fell() // PER_POST]), lambda count: group(*map(stood, tally(count * PER_POST, PER_POST))))
    space = daylight(*HOW(picked, others, SURFACES[SURFACE]), stood(flight.leaf, now=moving(False)), stood(flight.leaf, SURFACES[SURFACE], now=moving(True)),
                     posts, eye=EYE, position="absolute", inset=0)

    def name(place, *said, live=False):
        return text(*said, classes=["name", {"live": live}]), place

    names = [name((-2.9, 2.62, 0), "On the tree ", computed(lambda: f"{on_tree + int((lies() == 'twig').sum()):,}")),
             name((1.75, 1.45, 0.4), "In the air ", computed(in_air)),
             name((-2.35, 0.10, 0.2), "Down ", computed(lambda: f"{fell():,}")),
             name((1.75, 0.02, 0.75), "On a stone ", computed(lambda: f"{len(on_stones) + int((lies() == 'stone').sum()):,}"), live=SELECT == "On a stone"),
             name((-1.63, 0.20, 2.30), "Posts ", computed(lambda: f"{fell() // PER_POST}"), f", one for {PER_POST} down")]
    on_stones = still["fallen"][0].rows(still["fallen"][0].lies_on == "stone")

    @use_frame
    def follow(frame: Frame):
        for label, place in names:
            label.translate_x, label.translate_y = space.to_local(*space.project(place)[:2])

    # What is asked of the picture, at the moment that every still is of.
    everything = [part for held in still.values() for part in held]
    by_number = taken(lambda: flat(everything, numbered(everything)), EYE, WIDE, HIGH, **EXACT)
    seen = np.unique(numbers(by_number))
    starts = np.cumsum([1, *map(len, everything)])

    def counted(asked: Callable) -> tuple[int, int, int]:
        """How many places a rule picks, how many of them come into the picture, and how many are seen in it."""
        placed = framed = visible = 0
        for start, part in zip(starts, everything):
            yes = np.broadcast_to(asked(part, EYE), len(part))
            placed += yes.sum()
            framed += (yes & EYE.frames(part.position, WIDE / HIGH)).sum()
            visible += (yes & np.isin(start + np.arange(len(part)), seen)).sum()
        return int(placed), int(framed), int(visible)

    counts = {label: counted(asked_) for label, asked_ in COUNTED.items()}
    leaves_down = np.concatenate([part.position[np.isin(part.lies_on, ("moss", "stone"))] for part in (*still["fallen"], *still["loose"])])
    on_a_stone = np.concatenate([part.position[part.lies_on == "stone"] for part in (*still["fallen"], *still["loose"])])
    nearest = np.argmin([stone.across(on_a_stone[:, 0], on_a_stone[:, 2])[0] for stone in lie.stones], axis=0)
    on_each = np.bincount(nearest, minlength=len(lie.stones))
    gusts = [(at / 4, int((flight.at(at / 4).lies_on == "air").sum())) for at in range(int(4 * LAP) + 1)]

    # The crossing. Every cell is measured from the picture that is shown in it.
    cell = {"wide": 1130 / len(RULES), "high": 150}
    close = within(still, CLOSE, cell["wide"] / cell["high"])
    low, bare = within(still, LOW, 157 / 150), within(still, ROOF, 2)
    untouched = pixels(shot(close, CLOSE, **cell, how=as_it_is))

    def crossed(select: str, surface: str):
        made = shot(close, CLOSE, **cell, select=select, surface=surface)
        share = (abs(pixels(made) - untouched).max(-1) > 6).mean()
        return box(image(made, width="100%", height=cell["high"]), text(f"{share:.1%} of the picture", classes="caption"), gap=5)

    def reach(select: str) -> str:
        yes, no = pick(still, RULES[select], CLOSE)
        return f"{sum(map(len, yes)):,} of {sum(map(len, (*yes, *no))):,} places, in {len(yes)} of the parts"

    def done(label: str, how: Callable, keeps: tuple, caption: str, surface=SURFACES[SURFACE]):
        parts = pick(bare, lambda part, eye: (part.kind == "tile") & (len(part) > 1), ROOF)
        made = taken(lambda: how(*parts, surface), ROOF, 440, 220, **({"soft": 0} if how is shadow_only else {}))
        dots = row(*(row(box(classes=["dot", {"full": kept}]), text(word, classes="caption"), gap=5, align_items="center")
                     for word, kept in zip(("seen", "hides", "casts"), keeps)), gap=14)
        return kit.figure(image(made, width="100%", height=220), dots, label=label, code=how.__name__, caption=caption)

    frost = lambda own: material("#ffffff80", alpha_mode="blend", roughness=1)

    said, telling = {}, []
    for label, code, more, caption in SAYS:
        said |= more
        laid, ground_there = places(**said), within({"moss": still["moss"]}, PATCH, 1)["moss"] + still["stones"]
        made = taken(lambda: [stood(part) for part in (laid, *ground_there)], PATCH, 216, 216)
        telling.append(kit.figure(image(made, width="100%", height=216), label=label, code=code, caption=caption))

    # The passes, all of the set as it stands in the large picture.
    named = [(0.12 + 0.8 * ((3 * at) % 8) / 8,) * 3 for at in range(len(still))]
    leaves = [(1.0, 1.0, 1.0) if part.kind == "leaf" else (0.0, 0.0, 0.0) for part in everything]
    beauty = taken(lambda: [stood(part) for part in everything], EYE, WIDE, HIGH, pixel_ratio=1)
    matte = taken(lambda: flat(everything, leaves), EYE, WIDE, HIGH, **{**EXACT, "samples": 4})
    depth = taken(lambda: by_depth(everything, EYE, 2.5, 13.5), EYE, WIDE, HIGH, **EXACT)
    clay = taken(lambda: [stood(part, lambda own: material("#d8d4ca", roughness=0.9)) for part in everything], EYE, WIDE, HIGH, pixel_ratio=1)
    by_part = taken(lambda: flat(everything, [color for color, held in zip(named, still.values()) for _ in held]), EYE, WIDE, HIGH, **EXACT)
    passes = (("Beauty", "stood(part)", beauty), ("Clay", 'stood(part, clay)', clay), ("Which part", "flat(parts, greys)", by_part),
              ("Which place", "flat(parts, numbered(parts))", by_number), ("Matte of the leaves", "flat(parts, white_or_black)", matte),
              ("Depth", "by_depth(parts, EYE, 2.5, 13.5)", depth))

    def edges(samples: int):
        made = taken(lambda: flat(everything, numbered(everything)), EYE, WIDE, HIGH, **{**EXACT, "samples": samples})
        found = numbers(made)
        return enlarged(made, 748, 210, 23, 22, 12), (found > sum(map(len, everything))).mean()

    plain, mixed = edges(1), edges(4)

    # The litter of the still, swept. What comes back says where each leaf is and how many lie round it, and a rule picks by that.
    litter = still["fallen"][0]
    answers = list(gust.swept(litter.position[:, ::2], lie.stones, BLOWN))
    in_drifts = [int((numbers[:, 4] >= MANY).sum()) for numbers in answers]
    every = gust.IN_A_FRAME * gust.STEP
    middle = len(answers) // 2
    differ = 1000 * apart(answers[middle], answers[middle + 1], lie.stones, middle * every)

    parted = answers[middle + 1][differ > 0.1, 4] > 0
    x, z, wide, _ = MOUNDS[0]
    round_mound = [int((np.hypot(numbers[:, 0] - x, numbers[:, 1] - z) < wide + 0.5).sum()) for numbers in (answers[0], answers[-1])]

    def blown(at: int, caption: str):
        parts = within({**still, "fallen": [drifted(litter, answers[at], lie)], "loose": []}, GUST, 322 / 200)
        made = taken(lambda: instead(*pick(parts, lambda part, eye: part.lies_on == "drift", GUST), SURFACES["Gilt"]), GUST, 322, 200)
        return kit.figure(image(made, width="100%", height=200), label=f"{at * every:.1f} s", caption=f"{in_drifts[at]:,} in a drift. {caption}")

    fewer = garden(HELD, leaves=3000, loose=800)

    def changed(label: str, code: str, caption: str, select=SELECT, surface=SURFACE, sun=SUN, eye=EYE, **words):
        parts = garden(HELD, **words) if words else still
        return kit.figure(image(shot(parts, eye, 322, 152, select=select, surface=surface, sun=sun), width="100%", height=152),
                          label=label, code=code, caption=caption)

    def caught(*made, **said):
        return kit.figure(box(*(image(each_, width="100%", height=150) for each_ in made), display="grid", grid_template_columns="1fr 1fr", gap=8), **said)

    def near(bodies: Callable, eye: Eye):
        return taken(bodies, eye, 157, 150)

    lens, table = Eye((0, 1.2, 5.6), (0, -0.05, 0), 24), Eye((0, 1.6, 2.6), (0, 0.16, 0), 24)
    twice = pick(low, RULES["On a stone"], LOW)
    in_one_plane = lambda: as_it_is(*twice, None) + [stood(part, SURFACES["Ink"], cast_shadow=False) for part in twice[0]]
    lifted = lambda: over(*twice, SURFACES["Ink"])

    def crossing(columns, rows, width: int):
        return box(text(""), *columns, *(part for line in rows for part in line), classes="crossing",
                   grid_template_columns=f"{width}px repeat({len(columns)}, minmax(0, 1fr))")

    def heading(label: str, code: str, caption: str = ""):
        return box(text(label, classes="label"), text(code.replace("(", "(\u200b"), classes="code"),
                   *([text(caption, classes="caption")] if caption else []), gap=3)

    return kit.stage(
        box(space, *(label for label, _ in names), classes="room", width=WIDE, height=HIGH),
        kit.columns(
            kit.section("What came back", kit.numeral(computed(lambda: f"{fell():,}"), font_size=96, padding_bottom=10),
                text(computed(lambda: f"leaves are down, so {fell() // PER_POST} posts stand along the path, one for each {PER_POST}. "
                                      f"With those on the tree and in the air there are always {on_tree + LOOSE + LEAVES:,}."), classes="caption"),
                kit.chart(gusts, x=(0, LAP), x_ticks={0: "0 s", 10: "10", 20: "20 s"}, y_ticks=3, at=computed(lambda: time() % LAP), marked=True, height=96),
                text("Leaves in the air, through a lap. The wind gets up three times.", classes="caption")),
            kit.section("Placed, in the frame, seen",
                *(box(text(label, classes="label"),
                      kit.meter((visible / placed, (framed - visible) / placed)),
                      text(f"{placed:,} placed, {framed:,} in the frame, {visible:,} seen", classes="caption"), gap=5)
                  for label, (placed, framed, visible) in counts.items()),
                kit.legend([(RED, "Seen"), (INK, "In the frame, and hidden"), (kit.PALETTE.rule, "Out of it")], flex_direction="row", gap=12),
                text(f"Seen is how many different numbers there are in the picture beneath called Which place, at {HELD} s, one pixel to a unit. "
                     "The others lie behind something, or are smaller than a pixel.", classes="caption"),
                note="Three numbers, not one."),
            kit.section("Leaves on each stone", kit.chart([(str(at + 1), int(many)) for at, many in enumerate(on_each)], kind="bar", height=190,
                                                          marked=str(int(on_each.argmax()) + 1)),
                text(f"The stones in the order of the path, from you to the wall. {on_each.sum()} leaves lie on them, most of all "
                     "where the wind brings what the crown lets go.", classes="caption")),
            kit.section("From above", kit.well(lambda pen: plan(pen, still, leaves_down), padding=0, height=262),
                text("Leaves on the tree in ink and those that are down in red, between the two lines that the lens takes in. The arrow is how far "
                     "the wind carries a leaf from the top of the tree.", classes="caption")),
            spans=(3, 3, 3, 3)),
        kit.section("How a place is made", kit.comparison(telling),
                    note="The same two hundred leaves on a square metre, each time told one thing more. The turns are made in this order: tip, spin, settle."),
        kit.section("Any part, in any surface", crossing(
            [heading(label, kit.source(asked_), reach(label)) for label, asked_ in RULES.items()],
            [(heading(surface, kit.source(call)), *(crossed(select, surface) for select in RULES)) for surface, call in SURFACES.items()], 200),
            note="A rule is asked of every place. Under each picture is how much of it changed."),
        kit.section("What is done with those that were picked", kit.comparison(
            done("Another surface", instead, (True, True, True), "Gilt in place of its own."),
            done("A surface over its own", over, (True, True, True), "Frost, which is seen through, a millimetre and a half above each tile.", frost),
            done("Seen alone", alone, (True, True, True), "The others are left out, and what they hid is seen: the tiles of the far side."),
            done("Held out", held_out, (False, True, True), "Unlit, in the colour of the sky: a hole for something else to be laid in."),
            done("Its shadow alone", shadow_only, (False, False, True), "No word says it, so they were moved up the sun's own light, out of the picture. The ridge, which lies between, is now in their shade too."),
            done("No shadow", unshadowed, (True, True, False), "cast_shadow=False. The roof between them is in the sun, and they come off it."), columns=3),
            note="The round tiles of the wall. To be seen, to hide what is behind and to throw a shadow are three things."),
        kit.section("Any places, as any body", crossing(
            [heading(label, kit.source(mesh.func if isinstance(mesh, partial) else mesh).split("(")[0].removeprefix("def ")) for label, (mesh, *_) in BODIES.items()],
            [(heading(label, call.__name__ + "()", measured(source)), *(image(dressed(source, body, 280, 168), width="100%", height=168) for body in BODIES))
             for label, call in SOURCES.items() for source in [call()]], 200),
            note="Each source with the ground it was worked out for. The letter shows which way round a thing is set."),
        kit.section("Swept, on the graphics device", kit.comparison(
            blown(0, "The litter as it lies in the large picture."),
            blown(12, "The wind is rising, and the stones stop what comes along the moss."),
            blown(20, "Leaves run in the gaps, and lie where a stone keeps the wind off."),
            blown(36, f"It is over. {round_mound[1]:,} lie within half a metre of the mound, where {round_mound[0]:,} did.")),
            box(height=4), kit.columns(
                kit.section("In a drift", kit.chart([(at * every, many) for at, many in enumerate(in_drifts)], x=(0, BLOWN), x_ticks={0: "0 s", 2: "2", 4: "4", 6: "6 s"},
                                                    y_ticks=3, marked=True, height=130),
                    text(f"Leaves with {MANY} or more within {100 * gust.CLEAR:.0f} cm. The program counts them for each leaf while it looks for those it touches.",
                         classes="caption"), minor=True),
                kit.section("The heart of it", kit.listing(
                    "for (var other = 0; other < count; other++) {",
                    "    let apart = at - place(other);",
                    "    let far = length(apart);",
                    "    if (other != me && far < clear) {",
                    "        heap += 1.0;",
                    "        slide += apart / far * (1.0 - far / clear);",
                    "    }",
                    "}", marked=("place", "heap")),
                    text(f"Each of {len(litter):,} leaves looks at every other, {len(answers) - 1} times {gust.IN_A_FRAME} steps. A leaf is a column of a picture, each of its {len(gust.ROWS)} "
                         "numbers a row of it, 24 bits in red, green and blue.", classes="caption"), minor=True),
                kit.section("Held to the same rule in NumPy", kit.table(
                    [("Half of the leaves", f"{np.median(differ):.4f} mm"), ("99 of a hundred", f"{np.quantile(differ, 0.99):.3f} mm"),
                     ("The one that is farthest", f"{differ.max():.1f} mm")], heads=(f"Apart by, after {gust.IN_A_FRAME} steps", "")),
                    text(f"Both go on from one state, at the height of the gust. Of the {len(parted)} that are more than a tenth of a millimetre apart {int(parted.sum())} touch "
                         "another leaf: in a heap the last bit of a number says which one slides off.", classes="caption"), minor=True),
                spans=(4, 4, 4)),
            note="A program moves every leaf, the numbers come back, and the rule picks those that lie in a drift."),
        kit.section("The passes", kit.comparison(*(kit.figure(image(made, width="100%", height=101), label=label, code=code) for label, code, made in passes)),
            box(height=4), kit.columns(
                kit.figure(image(shader(GINKGO, beauty, matte), width="100%", height=316), label="Ginkgo", code="shader(GINKGO, beauty, matte)",
                           caption="Where the matte is white, red is turned to yellow and keeps its light. No leaf was told."),
                kit.figure(image(shader(FOCUS, beauty, depth, size=(WIDE, HIGH), sharp=1 - (6.7 - 2.5) / 11, widest=11), width="100%", height=316), label="In focus at 6.7 m",
                           code="shader(FOCUS, beauty, depth, sharp=1 - (6.7 - 2.5) / 11)", caption="Each point gathers from as far round it as its depth is from the one that is sharp."),
                spans=(6, 6)),
            note="The set once more in surfaces that say what is where, and two pictures made of those alone."),
        kit.section("What a maker is caught out by", kit.comparison(
            caught(near(letters_mirrored(False), lens), near(letters_mirrored(True), lens), label="Mirrored", code="scale=(-1, 1, 1)",
                       caption="A scale under 0 turns a body inside out, and its far walls are seen. On the right, double_sided=True."),
            caught(near(in_one_plane, LOW), near(lifted, LOW), label="Laid over itself", code="over()",
                       caption="Ink on each leaf. In one plane with it the first that was drawn is seen, so on the right it is lifted by 1.5 mm."),
            caught(near(under_glass("opaque"), table), near(under_glass("blend"), table), label="Behind glass", code='alpha_mode="blend"',
                       caption="The same leaves under a glass ball. On the right they blend, though nothing shows through them, and the glass does not see them."),
            caught(plain[0], mixed[0], label="A number at an edge", code="samples=1, samples=4",
                       caption=f"Smoothing mixes the numbers of two places into a third. On the right {mixed[1]:.0%} of the picture names no place there is.")),
            note="Each on the left, and on the right with one thing changed."),
        kit.section("One word changed", kit.comparison(
            changed("Another rule", 'select="Large stones"', "By a measure and not by a name. The leaves that lie on them stay as they were.", select="Large stones"),
            changed("Another surface", 'select="Everything", surface="Snow"', "The set in one surface, with its shapes and its shadows.", select="Everything", surface="Snow"),
            changed("Fewer leaves", "leaves=3000, loose=800", f"{down(fewer):,} are down, so {down(fewer) // PER_POST} posts stand. Nothing else was told.", leaves=3000, loose=800),
            changed("No wind", "wind=(0, 0)", "The litter is the crown, laid straight down.", wind=(0, 0)),
            changed("Wind to the wall", "wind=(0.3, -1.2)", "What would go past the wall lies in a drift at its foot.", wind=(0.3, -1.2)),
            changed("Another body", "body=letter, eye=LOW", "On the twigs, in the air and on the ground, each turned as a leaf was. Seen at the eleventh stone.", body=letter, eye=LOW),
            changed("Another way through", "walk=ACROSS", "Stones, posts and rope go along it, and moss and leaves lie by it.", walk=ACROSS),
            changed("The sun in front", "sun=(-0.8, -0.55, -0.38)", "The leaves no longer glow: light that came through them now comes off them.", sun=(-0.8, -0.55, -0.38)),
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


ACROSS = (-4.2, 2.6), (-2.4, 1.9), (-0.6, 1.5), (1.2, 1.6), (3.2, 1.1), (5.4, 1.4)


def plan(pen: Graphics, parts: dict[str, list[Part]], leaves: np.ndarray):
    """The set from above, with the wall at the top."""
    pen.translate(pen.width / 2 - 8, 0)
    pen.scale(pen.width / 9.4)
    pen.translate(0, -WALL + 0.35)
    shape = WIDE / HIGH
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
        inside = EYE.frames(at, shape)
        for which, tone in ((~inside, kit.PALETTE.sky), (inside, color)):
            pen.fill(tone)
            pen.instances(Path.circle(0, 0, size), at[which][:, ::2])
    pen.fill(INK)
    for part in parts["posts"]:
        if part.kind == "post":
            pen.instances(Path.circle(0, 0, 0.05), part.position[:, ::2])
    ahead, wide = np.subtract(EYE.target, EYE.position), np.tan(np.radians(EYE.fov / 2)) * shape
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
