"""The shot: a winter cherry over still water by night, whose berry burns in what the winter has left of its husk, as eight strips laid one on another.

A strip is a layer of ``sigil.compositor``. What it is drawn with, how it meets what is beneath it, how strongly, from where it is
seen and what holds it out are all in that one value, and whoever tells of a strip on the sheet reads them there.

There is one light, and it is the berry. Every leaf and vein is as bright as its distance from there makes it.
"""

from collections.abc import Collection
from functools import cache
from random import Random
from typing import NamedTuple

import numpy as np

from sigil import Gradient, Graphics, Image, Path, Transform, filters
from sigil.compositor import Layer, Node, Stack, layer, shader, solid, stack
from sigil.color import rgba as parse
from sigil.masks import Masked, mask

from .form import FINE, LAMP, MOON, Cast, laid, numbers, over, picture, shown, smooth, tube
from .husk import BERRY, Husk, by_a_light, by_its_own_light, left_over, whole
from .leaf import THROUGH, Leaf
from .look import still

WIDTH, HEIGHT = 1280, 600
SIZE = WIDTH, HEIGHT
WATER = 412                                     # how far down the far edge of the water is
BURNS = 11.0                                    # how strongly the berry lights a thing 100 units off
LANTERN = Husk((812, 100, 0), 104, tilt=5, turn=14)
UNLIT = Husk((1172, 214, 46), 54, tilt=-7, turn=40)
AT = LANTERN.berry()                            # where the light is

# The stem and its stalks, each a run of places with a width at each, and the leaves, from the farthest to the nearest. A z is toward the viewer.
STEM = [(-30, 178, 10), (120, 104, 14), (300, 52, 18), (520, 24, 14), (700, 20, 4), (846, 34, -4), (980, 66, 6), (1100, 118, 22), (1168, 172, 40)], (9, 8, 7, 6, 5.2, 4.6, 3.8, 3, 2.4)
STALKS = [
    ([(824, 31, 0), (829, 52, 0), (824, 82, 0), (813, 113, 0)], (3.8, 2.8, 2.6, 3.6)),
    ([(1140, 146, 34), (1160, 168, 40), (1170, 194, 45), (1172, 220, 46)], (2.8, 2.0, 1.9, 2.4)),
]
LEAVES = {
    "behind": Leaf((902, 42, -84), 58, 290, pitch=-6, roll=-8, droop=26, curl=10, seed=5),
    "far": Leaf((1000, 74, 10), -16, 250, pitch=14, roll=30, droop=62, curl=30, seed=3),
    "last": Leaf((1188, 169, 40), 18, 118, pitch=10, roll=-30, droop=30, curl=26, seed=8),
    "back": Leaf((498, 25, 40), 36, 300, pitch=4, roll=-20, droop=24, curl=14, seed=2),
    "lit": Leaf((538, 23, 74), 66, 318, pitch=10, roll=10, droop=-20, curl=16, seed=1),
    "left": Leaf((300, 52, 30), 74, 270, pitch=-4, roll=34, droop=26, curl=30, seed=6),
    "outer": Leaf((96, 116, 20), 150, 250, pitch=26, roll=-34, droop=-46, curl=34, seed=4),
}
NEAR = Leaf((60, 330, 240), -20, 540, pitch=6, roll=30, droop=34, curl=10, seed=7)
NEAR_FRAME = 700, 420                           # what it is drawn in: past the frame of the shot on two sides, so that no edge of it is blurred there


def pen(width: float = WIDTH, height: float = HEIGHT) -> Graphics:
    drawing = Graphics(width, height)
    drawing.no_stroke()
    return drawing


# What is far off.

class Hour(NamedTuple):
    """What the far side of the pond is painted with at one hour."""
    sky: tuple[str, str, str, str]              # from the top down to the water
    trees: tuple[str, str, str]                 # the farthest first
    mist: tuple[float, float, float, float]
    pond: tuple[str, str, str, str]             # from the far edge to the near one
    glints: bool


NIGHT = Hour(("#06121a", "#0b2029", "#173c44", "#1f4a50"), ("#0f2c34", "#0a2027", "#06151b"), (0.30, 0.52, 0.54, 0.34), ("#12333a", "#0a1f26", "#050f14", "#02070a"), True)
NOON = Hour(("#a9cbd8", "#c4dde2", "#e2ecea", "#edf1ea"), ("#a9c2b4", "#7fa28c", "#567c62"), (0.95, 0.97, 0.94, 0.55), ("#c9dcdc", "#9fbfc4", "#7ba2aa", "#5f8893"), False)


@cache
def pond(hour: Hour, blur: float = 9) -> Image:
    """The other side of the water, out of focus: trees against the sky, mist at their feet, and the pond, which gives back the sky."""
    chance, trees, glints, sky, mist, water = Random(11), pen(), pen(), pen(), pen(), pen()
    sky.fill(Gradient.linear(0, 0, 0, WATER, list(zip(hour.sky, (0, 0.45, 0.86, 1)))))
    sky.rect(0, 0, WIDTH, WATER)
    # Each tree is a heap of leaves, darker the nearer it stands.
    for color, tall in zip(hour.trees, (210, 170, 120)):
        x = -80.0
        while x < WIDTH + 80:
            high = tall * chance.uniform(0.45, 1.15)
            trees.fill(color)
            for _ in range(26):
                up = chance.random()
                trees.ellipse(x + chance.gauss(0, 34) * (1.2 - up), WATER - high * up, chance.uniform(14, 34), chance.uniform(10, 26))
            trees.rect(x - 60, WATER - high * 0.3, 120, high * 0.3 + 4)
            x += chance.uniform(50, 130)
    for _ in range(17 if hour.glints else 0):
        # Wet leaves that catch the sky, on the one side where the trees are open.
        x, y, wide = 150 + chance.gauss(0, 95), 250 + chance.gauss(0, 50), chance.uniform(5, 15)
        glints.fill((0.45, 0.72, 0.72, chance.uniform(0.05, 0.22)))
        glints.circle(x, y, wide)
    mist.fill(Gradient.linear(0, WATER - 74, 0, WATER, [((*hour.mist[:3], 0), 0), (hour.mist, 1)]))
    mist.rect(0, WATER - 74, WIDTH, 74)
    water.fill(Gradient.linear(0, WATER, 0, HEIGHT, list(zip(hour.pond, (0, 0.22, 0.6, 1)))))
    water.rect(0, WATER, WIDTH, HEIGHT - WATER)
    edge = pen()
    edge.fill((*hour.mist[:3], 0.4))
    edge.rect(0, WATER - 0.6, WIDTH, 1.2)
    return still(stack(sky, layer(trees, blur=blur), layer(glints, blur=1.2, blend_mode="plus-lighter"), layer(mist, blur=5), water, layer(edge, blur=0.8)), WIDTH, HEIGHT, fine=FINE)


def night() -> Image:
    return pond(NIGHT)


# What grows.

def bark(places, facing):
    toward = AT - places
    far = np.linalg.norm(toward, axis=-1)
    slant = np.clip(np.sum(facing * toward, axis=-1) / far, 0, 1)
    down = np.clip(facing @ np.array([-0.35, -0.75, 0.55]), 0, 1)
    return (BURNS * (100 / np.maximum(far, 40)) ** 2 * slant)[..., None] * LAMP * np.array([0.20, 0.17, 0.07]) + (0.55 * down)[..., None] * MOON * np.array([0.10, 0.17, 0.08])


class Veil:
    """What a leaf leaves of the lamp's light to whatever is behind it as the lamp sees it: the leaf drawn from where the lamp is."""

    def __init__(self, leaf: Leaf) -> None:
        places, across, along = leaf.places()
        way = places - AT
        self.from_x, self.from_y = way[..., 0] / way[..., 2], way[..., 1] / way[..., 2]
        self.low = np.array([self.from_x.min(), self.from_y.min()]) - 0.1
        self.scale = 300 / max(np.ptp(self.from_x), np.ptp(self.from_y))
        seen = np.dstack([(self.from_x - self.low[0]) * self.scale, (self.from_y - self.low[1]) * self.scale, np.zeros_like(self.from_x)])
        down, over_it = np.gradient(seen, axis=0), np.gradient(seen, axis=1)
        area = np.abs(down[..., 0] * over_it[..., 1] - down[..., 1] * over_it[..., 0])
        self.cover = laid(seen, area, np.zeros_like(seen), np.zeros_like(seen), (340, 340)).cover

    def __call__(self, places: np.ndarray) -> np.ndarray:
        way = places - AT
        ahead = way[..., 2] > 1
        depth = np.where(ahead, way[..., 2], 1.0)
        x, y = ((way[..., 0] / depth - self.low[0]) * self.scale * FINE).astype(int), ((way[..., 1] / depth - self.low[1]) * self.scale * FINE).astype(int)
        inside = ahead & (x >= 0) & (y >= 0) & (x < self.cover.shape[1]) & (y < self.cover.shape[0])
        held = np.where(inside, self.cover[np.clip(y, 0, self.cover.shape[0] - 1), np.clip(x, 0, self.cover.shape[1] - 1)], 0)[..., None]
        return 1 - held + held * THROUGH


def shadow_of_the_net(places: np.ndarray) -> np.ndarray:
    return LANTERN.let_through(places, skin=left_over)


@cache
def growth() -> dict[str, Cast]:
    """Each thing on the stem by itself, lit, from the farthest to the nearest."""
    moonlit = {"sky_strength": 0.20, "lamp": AT, "strength": BURNS, "shadows": shadow_of_the_net}
    casts = {name: leaf.cast(SIZE, before=Veil(LEAVES["back"]) if name == "lit" else None, **moonlit) for name, leaf in LEAVES.items()}
    # Each leaf has a stalk that goes a little way into its midrib.
    midribs = [places[places.shape[0] // 2] for places in (leaf.places()[0] for leaf in LEAVES.values())]
    stalks = [([leaf.base, midrib[4], midrib[30]], (3.4, 2.6, 0.6)) for leaf, midrib in zip(LEAVES.values(), midribs)]
    stems = [tube(*each, SIZE, bark) for each in (STEM, *STALKS, *stalks)]
    unlit, _ = UNLIT.half_of_it(False, SIZE, by_a_light(AT, BURNS * 1.5, 0.05), whole)
    return {"behind": casts["behind"], "far": casts["far"], "stem": over(stems), "last": casts["last"], "back": casts["back"], "left": casts["left"], "outer": casts["outer"], "lit": casts["lit"], "unlit": unlit}


@cache
def spray_cast() -> Cast:
    return over(growth().values())


@cache
def near_leaf() -> Node:
    """A leaf so near that it is a dark shape with no edge."""
    drawing = pen()
    x, y = -100, HEIGHT + 100 - NEAR_FRAME[1]
    drawing.image(still(stack(layer(shown(NEAR.cast(NEAR_FRAME, lamp=AT - (x, y, 0), strength=BURNS * 0.35, sky_strength=0.05)), blur=9)), *NEAR_FRAME, fine=FINE), x, y, *NEAR_FRAME)
    return stack(drawing)


# The burning husk.

@cache
def half_casts() -> list:
    return [LANTERN.half_of_it(far, SIZE, by_its_own_light(LANTERN, 2.1, 0.25), left_over) for far in (True, False)]


@cache
def halves(exposure: float = 1.0) -> list[tuple[Image, Image]]:
    """The far half and the near one, each as the whole skin and as its gaps."""
    return [(shown(cast, exposure), picture(np.zeros((*gap.shape, 3)), gap * cast.cover)) for cast, gap in half_casts()]


@cache
def berry(exposure: float = 1.0) -> Image:
    """A ball that gives light of its own: white in its middle, where it is seen deepest into, and red at its limb."""
    radius = BERRY[1] * LANTERN.half
    y, x = (np.mgrid[0:HEIGHT * FINE, 0:WIDTH * FINE] + 0.5) / FINE
    away = np.hypot(x - AT[0], y - AT[1]) / radius
    deep = np.sqrt(np.clip(1 - away ** 2, 0, 1))[..., None]
    light = exposure * (np.array([7.4, 2.9, 0.80]) * deep ** 1.7 + np.array([2.2, 0.42, 0.03]))
    return picture(numbers(light), np.clip((1 - away) * radius * FINE + 0.5, 0, 1))


@cache
def lantern(exposure: float = 1.0) -> Node:
    """The husk as one group: a whole one is drawn, and the gaps are rubbed out of it, on the far side and on the near one, with the berry between."""
    (far, far_gaps), (near, near_gaps) = halves(exposure)
    return stack(stack(far, layer(far_gaps, blend_mode="destination-out")), berry(exposure), stack(near, layer(near_gaps, blend_mode="destination-out")))


@cache
def shine() -> Image:
    """The light that the husk gives to the air: the berry and the inside of the net, blurred near, farther and far."""
    source = stack(berry(), layer(halves()[0][0], opacity=0.55, blend_mode="plus-lighter"))
    return still(stack(solid("black"), layer(source, blur=14, opacity=0.22, blend_mode="plus-lighter"), layer(source, blur=54, opacity=0.30, blend_mode="plus-lighter"),
                       layer(source, blur=140, opacity=0.60, blend_mode="plus-lighter")), WIDTH, HEIGHT)


# Sparks.

SPARKS, SHUTTER = 84, 0.075                     # how many there are, and how long each is seen for, in seconds


@cache
def sparks_thrown() -> np.ndarray:
    chance = np.random.default_rng(8)
    return np.stack([chance.uniform(0, 1, SPARKS), chance.uniform(2.6, 5.2, SPARKS), chance.normal(0, 40, SPARKS), chance.uniform(22, 74, SPARKS), chance.uniform(0.55, 1.35, SPARKS) ** 1.6,
                     chance.uniform(0, 6.28, SPARKS), chance.normal(0.35, 0.9, SPARKS)], -1)


def sparks(time: float) -> Node:
    """Embers on black film. Each rises on the warm air, turns with it, slows, cools and goes out, and draws a short line while the shutter is open."""
    phase, lasts, across, rises, large, turn, drift = sparks_thrown().T[..., None]
    ago = np.linspace(0, 1, 26)[None]
    age = (np.mod(phase + time / lasts, 1) * lasts - ago * SHUTTER * (0.7 + large)).clip(0)
    share = age / lasts
    x = AT[0] + 4 + across * (1 + 1.1 * share) + 26 * share * np.sin(age * 2.3 + turn) + 150 * drift * share ** 1.9
    y = AT[1] - 96 - 40 * np.sin(turn) - rises * age * (1 - 0.35 * share) + 10 * np.cos(age * 3.1 + turn)
    heat = np.clip(1.15 - share, 0, 1) * (1 - 0.75 * ago)
    fade = smooth(0, 0.06, share) * (1 - smooth(0.72, 1.0, share))
    light = np.stack([3.6 * heat ** 1.2, 2.3 * heat ** 2.6, 0.95 * heat ** 5], -1) * fade[..., None]
    colors = numbers(light)
    drawing = pen()
    drawing.fill("black")
    drawing.rect(0, 0, WIDTH, HEIGHT)
    places = np.stack([x, y], -1).reshape(-1, 2)
    size = ((1.25 - 0.75 * share) * large * (1 - 0.62 * ago)).ravel()
    drawing.instances(Path.circle(0, 0, 1), places, scale=size, fill=colors.reshape(-1, 3), blend_mode="lighten")
    return stack(drawing, layer(drawing, blur=4, blend_mode="plus-lighter"))


# Dew.

DEW = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    var drop = vec4<f32>(0.0);
    for (var index = 0u; index < params.drops_count; index++) {
        let at = params.drops[index];
        // Its foot is the fuller, where it hangs.
        let off = (p - at.xy) / vec2<f32>(at.z * (1.0 + 0.10 * clamp((p.y - at.y) / at.z, -1.0, 1.0) * at.w), at.z * (1.0 + 0.22 * at.w));
        let cover = clamp((1.0 - length(off)) * at.z * 1.6 + 0.5, 0.0, 1.0);
        if (cover > drop.z) { drop = vec4<f32>(off, cover, at.z); }
    }
    let far = length(drop.xy);
    // A drop is a lens: what is behind it is upside down in it, and bent the more the nearer its rim.
    let bent = p - drop.xy * drop.w * (3.2 + 7.0 * far * far);
    let behind = sample(input0, clamp(bent / params.size, vec2<f32>(0.0), vec2<f32>(1.0))).rgb;
    let to_lamp = normalize(params.lamp.xy - p);
    // The lamp is seen in it twice: small where its face mirrors it, and spread along the rim that is away from it.
    let glint = smoothstep(0.24, 0.0, length(drop.xy - to_lamp * 0.55));
    let through = smoothstep(0.55, 1.0, far) * pow(max(0.0, dot(drop.xy / max(far, 0.01), -to_lamp)), 2.0);
    let near = clamp(170.0 / length(params.lamp.xy - p), 0.12, 1.0);
    let seen = behind * (1.0 - 0.45 * smoothstep(0.6, 1.0, far)) + vec3<f32>(1.0, 0.86, 0.55) * glint * near + vec3<f32>(1.0, 0.62, 0.22) * through * near * 0.9;
    return vec4<f32>(min(seen, vec3<f32>(1.0)) * drop.z, drop.z);
}
"""


@cache
def tip_of(name: str) -> tuple[float, float]:
    places, _, _ = LEAVES[name].places()
    return tuple(places[places.shape[0] // 2, -1, :2])


@cache
def dew() -> Image:
    """One large drop at the tip of the lit leaf, and small ones along its margin and its fellows'. Each is over what lies beneath it."""
    chance, drops = np.random.default_rng(3), []
    for name, many in (("lit", 11), ("back", 7), ("far", 6), ("behind", 5), ("left", 5)):
        places, _, _ = LEAVES[name].places()
        rows, columns = places.shape[:2]
        for _ in range(many):
            row = (0.055 if chance.random() < 0.5 else 0.945) if chance.random() < 0.55 else chance.uniform(0.15, 0.85)
            x, y, _ = places[int(row * rows), int(chance.uniform(0.2, 0.9) * columns)]
            drops.append((x, y, chance.uniform(1.6, 4.2), 0.3))
    x, y = tip_of("lit")
    drops.append((x - 1, y + 7, 11, 1))
    return still(shader(DEW, stack(night(), shown(spray_cast())), size=SIZE, drops=drops, lamp=tuple(AT[:2])), WIDTH, HEIGHT, fine=FINE)


# Before a blue wall.

BLUE = "#1629cb"


@cache
def plate() -> Image:
    """The stem and its leaves as they were shot: before a wall of blue that is lit a little less at its ends."""
    wall = pen()
    wall.fill(Gradient.radial(700, 220, 900, [("#1a2fd6", 0), (BLUE, 0.7), ("#1426bf", 1)]))
    wall.rect(0, 0, WIDTH, HEIGHT)
    return still(stack(wall, shown(spray_cast()), near_leaf()), WIDTH, HEIGHT, fine=FINE)


def keyed(drawing, wall: str = BLUE) -> Node:
    """A plate that is clear where it has the colour of the wall.

    Whichever of red, green and blue the wall has most of, the last row takes from the coverage as much as that is more than the middle of the
    other two, so many times that at the wall itself a little more than all of it goes.
    """
    colors = parse(wall)[:3]
    most = max(range(3), key=lambda channel: colors[channel])
    more = colors[most] - (sum(colors) - colors[most]) / 2
    take = [-1.05 / more if channel == most else 0.525 / more for channel in range(3)]
    return filters.color_matrix(drawing, (1, 0, 0, 0, 0,
                                          0, 1, 0, 0, 0,
                                          0, 0, 1, 0, 0,
                                          *take, 1, 0))


SPILL = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let seen = sample(input0, uv);
    return vec4<f32>(seen.rg, min(seen.b, 0.5 * (seen.r + seen.g)), seen.a);
}
"""


def unspilled(drawing, size=SIZE) -> Node:
    """A picture with blue let go wherever it is more than the middle of red and green: what an edge and a thin stalk have of the wall."""
    return shader(SPILL, drawing, size=size)


@cache
def plate_less_blue() -> Node:
    return keyed(plate())


# Water.

RIPPLE = """
fn waves(p: vec2<f32>, down: f32) -> vec2<f32> {
    // Long flat ones, that are seen closer together the farther off they are.
    let away = log(0.05 + down);
    let slow = noise(vec2<f32>(p.x / 210.0 + 3.0, away * 15.0 + params.time * 0.5)) - 0.5;
    let quick = noise(vec2<f32>(p.x / 74.0 + 11.0, away * 34.0 - params.time * 0.8)) - 0.5;
    return vec2<f32>(slow * 16.0 + quick * 9.0, slow * 60.0 + quick * 54.0) * (0.08 + down);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    let down = (params.water - p.y) / 190.0;
    if (down < 0.0) { return vec4<f32>(0.0, 0.0, 0.0, 1.0); }
    var sum = vec3<f32>(0.0);
    // Each place of the water is a little rough, so it gives back a short upright line of what is over it.
    for (var tap = -3; tap <= 3; tap++) {
        let at = p + waves(p, down) + vec2<f32>(0.0, f32(tap) * (0.4 + 3.4 * down));
        let seen = sample(input0, at / params.size).rgb;
        // The middle of several is taken of them as light, and is then a number again.
        sum += seen * seen;
    }
    return vec4<f32>(sqrt(sum / 7.0), 1.0);
}
"""
LOOKS_DOWN = 5.0, 34.0                          # how steeply the far edge of the water is looked down at, and the near one, in degrees
KEPT = 0.11                                     # the most of the light that the water gives back anywhere
TURNED_OVER = Transform.scale(1, -1, origin=(0, WATER))


def given_back(degrees: float) -> float:
    """The share of light that still water gives back, looked at so steeply: Fresnel's law, for the two ways that light swings."""
    before = np.radians(90 - degrees)
    after = np.arcsin(np.sin(before) / 1.333)
    across = (np.cos(before) - 1.333 * np.cos(after)) / (np.cos(before) + 1.333 * np.cos(after))
    along = (np.cos(after) - 1.333 * np.cos(before)) / (np.cos(after) + 1.333 * np.cos(before))
    return float((across ** 2 + along ** 2) / 2)


@cache
def gives_back() -> Graphics:
    """The water as greys: at each place as light as what it gives back, and black where there is none."""
    drawing = pen()
    drawing.fill("black")
    drawing.rect(0, 0, WIDTH, HEIGHT)
    far, near = LOOKS_DOWN
    stops = [((min(1.0, (given_back(far + (near - far) * place / 12) / KEPT) ** (1 / 2.2)),) * 3, place / 12) for place in range(13)]
    drawing.fill(Gradient.linear(0, WATER, 0, HEIGHT, stops))
    drawing.rect(0, WATER, WIDTH, HEIGHT - WATER)
    return drawing


@cache
def over_the_water() -> Image:
    """What hangs over the water with only so much of its light, so that what is too bright for its colour in the shot has it in the water."""
    hung = stack(shown(spray_cast(), 1.6 * KEPT), lantern(KEPT))
    return still(stack(solid("black"), layer(hung, blur=1.3), layer(shine(), blend_mode="screen", opacity=0.5)), WIDTH, HEIGHT, fine=FINE)


def mirrored(time: float) -> Node:
    """What hangs over the water, shaken as the water is and turned over about its far edge."""
    above = stack(over_the_water(), layer(sparks(time), blend_mode="plus-lighter"))
    return stack(layer(shader(RIPPLE, above, size=SIZE, water=float(WATER), time=float(time)), transform=TURNED_OVER))


# The strips.

@cache
def net_thrown() -> Image:
    """The shadow of the net as a print: white where the lamp's light comes by, dark behind a vein, and orange behind what is left of the skin."""
    cast = spray_cast()
    # A share of the light, as the share of a number that comes to it.
    color = np.power(np.clip(cast.passed / np.maximum(cast.cover, 1e-4)[..., None], 0, 1), 1 / 2.2)
    return picture(color * cast.cover[..., None] + 1 - cast.cover[..., None], np.ones_like(cast.cover))


@cache
def spray() -> Masked:
    return mask(unspilled(plate()), plate_less_blue(), size=SIZE)


@cache
def shadow() -> Masked:
    return mask(net_thrown(), spray(), size=SIZE)


@cache
def glow() -> Masked:
    return mask(shine(), near_leaf(), invert=True, size=SIZE)


#: What a matte is called on the sheet and what of it is read, by the drawing that is one.
MATTES = {gives_back: ("what the water gives back", "light"), plate_less_blue: ("its plate less blue", "colour"), spray: ("the spray", "coverage"), near_leaf: ("the near leaf", "coverage")}


def matte_of(strip: Layer) -> tuple[str, str, str] | None:
    """What holds a strip out: what it is called, what of it is read and which side of it is kept. It is found in what the strip shows."""
    masked = getattr(strip.node, "maker", None)
    if not isinstance(masked, Masked):
        return None
    called, by = next(named for made, named in MATTES.items() if made() is masked.by)
    # A key is a plate made clear by its colour, so the mask reads its coverage.
    assert masked.mode == ("luminance" if by == "light" else "alpha")
    return called, by, "removed" if masked.invert else "kept"


def place_of(strip: Layer) -> Transform:
    """Where a strip is put, or where what it shows is put within its matte, which stays where it is."""
    masked = getattr(strip.node, "maker", None)
    return masked.drawing.layers[0].transform if isinstance(masked, Masked) and isinstance(masked.drawing, Stack) else strip.transform


def strips(time: float) -> dict[str, Layer]:
    """The eight, from the bottom up."""
    return {
        "night": layer(night()),
        "water": layer(mask(mirrored(time), gives_back(), mode="luminance", size=SIZE), blend_mode="plus-lighter"),
        "spray": layer(spray()),
        "net": layer(shadow(), blend_mode="multiply"),
        "dew": layer(dew()),
        "lantern": layer(lantern()),
        "sparks": layer(mask(sparks(time), near_leaf(), invert=True, size=SIZE), blend_mode="plus-lighter"),
        "glow": layer(glow(), blend_mode="screen", opacity=0.8),
    }


def shot(time: float, without: Collection[str] = ()) -> Node:
    """The strips over black, which is what a frame is before anything is laid on it. Pigment laid on nothing at all would show as itself."""
    return stack(solid("black"), *(strip for name, strip in strips(time).items() if name not in without))


# The same, done. What is shown small, cut up or read pixel by pixel is the shot at one moment.

MOMENT = 2.5


@cache
def moment(fine: float = 1) -> Image:
    return still(shot(MOMENT), WIDTH, HEIGHT, fine=fine)


@cache
def alone(name: str) -> Image:
    """One strip by itself on nothing, at its full strength and cut to its matte."""
    return still(stack(strips(MOMENT)[name].node), WIDTH, HEIGHT)


def cut(picture: Image, left: float, top: float, width: float, height: float, fine: float = 1) -> Image:
    """A part of a picture of the whole frame, so many units wide and high."""
    drawing = pen(width, height)
    drawing.image(picture, -left, -top, WIDTH, HEIGHT)
    return still(drawing, width, height, fine=fine)
