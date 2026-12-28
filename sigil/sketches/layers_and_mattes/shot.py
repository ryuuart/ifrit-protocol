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
MOMENT = 2.5                                    # when the shot is looked at wherever it holds still, in seconds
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
    "beyond": Leaf((710, 18, -132), 97, 262, pitch=-4, roll=12, droop=10, curl=10, seed=9),
    "behind": Leaf((894, 40, -138), 63, 290, pitch=-6, roll=-8, droop=26, curl=10, seed=5),
    "far": Leaf((1000, 74, 10), -16, 250, pitch=14, roll=30, droop=62, curl=30, seed=3),
    "last": Leaf((1188, 169, 40), 18, 118, pitch=10, roll=-30, droop=30, curl=26, seed=8),
    "back": Leaf((498, 25, 40), 14, 214, pitch=4, roll=-20, droop=26, curl=14, seed=2),
    "lit": Leaf((538, 23, 74), 66, 318, pitch=10, roll=10, droop=-20, curl=16, seed=1),
    "left": Leaf((300, 52, 30), 74, 270, pitch=-4, roll=34, droop=26, curl=30, seed=6),
    "outer": Leaf((96, 116, 20), 150, 250, pitch=26, roll=-34, droop=-46, curl=34, seed=4),
}
NEAR = Leaf((300, 392, 240), -21, 726, pitch=2, roll=74, droop=-26, curl=4, wave=0, seed=7)
NEAR_FRAME = 1000, 460                          # what it is drawn in: past the frame of the shot on two sides, so that no edge of it is blurred there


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


# x, y, how wide and how bright: a few that hang together, and two that are by themselves.
GLINTS = ((64, 262, 15, 0.13), (83, 244, 6, 0.30), (92, 270, 3.5, 0.42), (47, 281, 4, 0.20), (188, 322, 9, 0.16), (232, 236, 2.6, 0.46), (446, 296, 5, 0.20), (459, 288, 2.4, 0.38))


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
    for x, y, wide, bright in GLINTS if hour.glints else ():
        # Wet leaves that catch the sky, on the one side where the trees are open.
        glints.fill((0.45, 0.72, 0.72, bright))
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
    return {"beyond": casts["beyond"], "behind": casts["behind"], "far": casts["far"], "stem": over(stems), "last": casts["last"], "back": casts["back"], "left": casts["left"], "outer": casts["outer"], "lit": casts["lit"], "unlit": unlit}


@cache
def spray_cast() -> Cast:
    return over(growth().values())


@cache
def near_leaf() -> Node:
    """A leaf so near that it is a dark shape with no edge. It comes up from below the frame, and its tip is before the foot of the husk."""
    x, y = -100, HEIGHT + 100 - NEAR_FRAME[1]
    midrib = NEAR.places()[0][NEAR.places()[0].shape[0] // 2]
    stalk = tube([(60, 520, 240), (180, 450, 240), NEAR.base, midrib[90]], (15, 13, 11, 3), NEAR_FRAME, lambda places, facing: 0.25 * bark(places + (x, y, 0), facing))
    leaf = NEAR.cast(NEAR_FRAME, lamp=AT - (x, y, 0), strength=BURNS * 0.07, sky_strength=0.05)
    drawing = pen()
    drawing.image(still(stack(layer(shown(over([stalk, leaf])), blur=3.6)), *NEAR_FRAME, fine=FINE), x, y, *NEAR_FRAME)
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
    light = exposure * (np.array([7.4, 2.7, 0.52]) * deep ** 1.7 + np.array([2.2, 0.42, 0.03]))
    return picture(numbers(light), np.clip((1 - away) * radius * FINE + 0.5, 0, 1))


@cache
def lantern(exposure: float = 1.0) -> Node:
    """The husk as one group: a whole one is drawn, and the gaps are rubbed out of it, on the far side and on the near one, with the berry between."""
    (far, far_gaps), (near, near_gaps) = halves(exposure)
    return stack(stack(far, layer(far_gaps, blend_mode="destination-out")), berry(exposure), stack(near, layer(near_gaps, blend_mode="destination-out")))


@cache
def spread() -> Image:
    """The light that the husk gives to the air: the berry and the inside of the net, blurred near, farther and far."""
    source = stack(berry(), layer(halves()[0][0], opacity=0.55, blend_mode="plus-lighter"))
    return still(stack(solid("black"), layer(source, blur=14, opacity=0.34, blend_mode="plus-lighter"), layer(source, blur=54, opacity=0.46, blend_mode="plus-lighter"),
                       layer(source, blur=140, opacity=1.0, blend_mode="plus-lighter")), WIDTH, HEIGHT)


@cache
def shine() -> Image:
    """All of the light that is spread: in the air round the husk, and in the eye round the brightest of what the water gives back."""
    given = mask(mirrored(MOMENT), gives_back(), mode="luminance", size=SIZE)
    return still(stack(spread(), layer(given, blur=22, opacity=0.75, blend_mode="plus-lighter")), WIDTH, HEIGHT)


# Sparks.

SPARKS, FALL = 170, 40                          # how many there are, and how many of them are too heavy for the warm air
SHUTTER = 0.075                                 # how long each is seen for, in seconds


@cache
def sparks_thrown() -> np.ndarray:
    chance = np.random.default_rng(8)
    return np.stack([chance.uniform(0, 1, SPARKS), chance.uniform(2.6, 5.2, SPARKS), chance.normal(0, 40, SPARKS), chance.uniform(22, 74, SPARKS), chance.uniform(0.55, 1.55, SPARKS) ** 1.6,
                     chance.uniform(0, 6.28, SPARKS), chance.normal(-0.25, 1.0, SPARKS), np.arange(SPARKS) < FALL], -1)


def sparks(time: float) -> Node:
    """Embers on black film. Most rise on the warm air, turn with it, slow, cool and go out. A heavy one falls out of the foot of the husk. Each draws a
    short line while the shutter is open."""
    phase, lasts, across, rises, large, turn, drift, falls = sparks_thrown().T[..., None]
    ago = np.linspace(0, 1, 26)[None]
    age = (np.mod(phase + time / lasts, 1) * lasts - ago * SHUTTER * (0.7 + large)).clip(0)
    share = age / lasts
    x = AT[0] + 4 + across * (1 + 1.1 * share) + 26 * share * np.sin(age * 2.3 + turn) + 150 * drift * share ** 1.9
    y = AT[1] - 96 - 40 * np.sin(turn) - rises * age * (1 - 0.35 * share) + 10 * np.cos(age * 3.1 + turn)
    # The air under the husk is drawn in to the flame, from the right to the left here, and takes what falls with it.
    x = np.where(falls, AT[0] + 0.7 * across - (6 + 22 * large + 16 * drift) * age - 7 * age ** 2 + 9 * np.sin(age * 3.0 + turn), x)
    y = np.where(falls, AT[1] + 72 - 0.8 * np.abs(across) + (4 + 0.35 * rises) * age + 4 * age ** 2, y)
    heat = np.clip(1.15 - share, 0, 1) * (1 - 0.75 * ago)
    fade = smooth(0, 0.06, share) * (1 - smooth(0.72, 1.0, share))
    light = np.stack([3.6 * heat ** 1.2, 2.3 * heat ** 2.6, 0.95 * heat ** 5], -1) * fade[..., None]
    colors = numbers(light)
    drawing = pen()
    drawing.fill("black")
    drawing.rect(0, 0, WIDTH, HEIGHT)
    places = np.stack([x, y], -1).reshape(-1, 2)
    size = ((1.35 - 0.75 * share) * large * (1 - 0.62 * ago)).ravel()
    drawing.instances(Path.circle(0, 0, 1), places, scale=size, fill=colors.reshape(-1, 3), blend_mode="lighten")
    return stack(drawing, layer(drawing, blur=4, blend_mode="plus-lighter"))


# Dew.

DEW = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    var drop = vec4<f32>(0.0);
    var hangs = 0.0;
    for (var index = 0u; index < params.drops_count; index++) {
        let at = params.drops[index];
        // Its foot is the fuller, where it hangs.
        let off = (p - at.xy) / vec2<f32>(at.z * (1.0 + 0.10 * clamp((p.y - at.y) / at.z, -1.0, 1.0) * at.w), at.z * (1.0 + 0.22 * at.w));
        let cover = clamp((1.0 - length(off)) * at.z * 1.6 + 0.5, 0.0, 1.0);
        if (cover > drop.z) { drop = vec4<f32>(off, cover, at.z); hangs = at.w; }
    }
    let far = length(drop.xy);
    // A drop is a lens: what is behind it is upside down in it, and bent the more the nearer its rim. One that lies on a leaf sees the leaf. One
    // that hangs clear is seen through from side to side, and has the lantern in it.
    let wide = select(3.2 + 7.0 * far * far, 13.0 + 9.0 * far * far, hangs > 0.5);
    var behind = vec3<f32>(0.0);
    for (var tap = 0; tap < 25; tap++) {
        let aside = (vec2<f32>(f32(tap % 5), f32(tap / 5)) - 2.0) * 0.2 * 0.5 / drop.w;
        let bent = p - (drop.xy + aside) * drop.w * wide;
        behind += sample(input0, clamp(bent / params.size, vec2<f32>(0.0), vec2<f32>(1.0))).rgb / 25.0;
    }
    let to_lamp = normalize(params.lamp.xy - p);
    // The lamp is seen in it twice more: small where its face mirrors it, and spread along the rim that is away from it.
    let glint = smoothstep(0.24, 0.0, length(drop.xy - to_lamp * 0.62)) * (1.0 - 0.4 * hangs);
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
    for name, many in (("lit", 14), ("back", 9), ("far", 7), ("behind", 9), ("beyond", 8), ("left", 7), ("outer", 4)):
        places, _, _ = LEAVES[name].places()
        rows, columns = places.shape[:2]
        for _ in range(many):
            row = (0.055 if chance.random() < 0.5 else 0.945) if chance.random() < 0.55 else chance.uniform(0.15, 0.85)
            x, y, _ = places[int(row * rows), int(chance.uniform(0.2, 0.9) * columns)]
            drops.append((x, y, chance.uniform(1.8, 5.0), 0.3))
    x, y = tip_of("lit")
    drops.append((x - 1, y + 10, 15, 1))
    seen = stack(night(), shown(spray_cast()), lantern(), layer(spread(), blend_mode="screen", opacity=0.8))
    return still(shader(DEW, still(seen, WIDTH, HEIGHT), size=SIZE, drops=drops, lamp=tuple(AT[:2])), WIDTH, HEIGHT, fine=FINE)


# Before a blue wall.

BLUE = "#1629cb"
LEAF = 0.3                                      # how much blue a leaf has itself, of the middle of its red and its green
LEEWAY = 0.12                                   # and how much more than that may be there and nothing is taken yet


@cache
def wall() -> Image:
    """The wall with nothing before it, lit a little less at its ends."""
    drawing = pen()
    drawing.fill(Gradient.radial(700, 220, 900, [("#172bd0", 0), (BLUE, 0.7), ("#1528c6", 1)]))
    drawing.rect(0, 0, WIDTH, HEIGHT)
    return still(drawing, WIDTH, HEIGHT, fine=FINE)


@cache
def plate() -> Image:
    """The stem and its leaves as they were shot, before the wall."""
    return still(stack(wall(), shown(spray_cast()), near_leaf()), WIDTH, HEIGHT, fine=FINE)


def keyed(drawing, wall: str = BLUE, own: float = 1.0) -> Node:
    """A plate that is clear where it has the colour of the wall.

    Whichever of red, green and blue the wall has most of, the last row takes from the coverage as much as that is more than the middle of the
    other two, so many times that at the wall itself a little more than all of it goes. ``own`` is the share of that middle that the thing before the
    wall has itself: all of it if it is grey, and less if it is a leaf, which has hardly any blue.
    """
    colors = parse(wall)[:3]
    most = max(range(3), key=lambda channel: colors[channel])
    more = colors[most] - own * (sum(colors) - colors[most]) / 2
    whole = 1.0 + LEEWAY * (1 - own)
    gain = (whole + 0.05) / more
    take = [-gain if channel == most else own * gain / 2 for channel in range(3)]
    return filters.color_matrix(drawing, (1, 0, 0, 0, 0,
                                          0, 1, 0, 0, 0,
                                          0, 0, 1, 0, 0,
                                          *take, 1, whole - 1))


WALL_OUT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    // What is seen is the plant's share and the wall's. Less the wall's, and over how much of it the plant is, it is the plant's own.
    let cover = sample(input2, uv).a;
    let own = clamp((sample(input0, uv).rgb - (1.0 - cover) * sample(input1, uv).rgb) / max(cover, 0.02), vec3<f32>(0.0), vec3<f32>(1.0));
    // The blue that the wall threw on it is let go too: no more of it stays than the middle of red and green.
    return vec4<f32>(own.rg, min(own.b, 0.5 * (own.r + own.g)), 1.0);
}
"""


def without_the_wall(seen, bare, matte, size=SIZE) -> Node:
    """The colour that a plant has itself, by the plate, the wall with nothing before it, and how much of each place the plant is."""
    return shader(WALL_OUT, seen, bare, matte, size=size)


@cache
def plate_less_blue() -> Node:
    return keyed(plate(), own=LEAF)


# Water.

RIPPLE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    let down = (params.water - p.y) / params.high;
    if (down < 0.0) { return vec4<f32>(0.0, 0.0, 0.0, 1.0); }
    // Where on the water this is, looked at from one unit over it: so far away, so far aside, and how much of the way away one unit of the frame spans.
    let steep = radians(mix(params.far, params.near, down));
    let away = 1.0 / tan(steep);
    let aside = (p.x - 0.5 * params.size.x) / params.lens * away;
    let spans = 1.0 / (sin(steep) * sin(steep) * params.lens);
    // Waves of four lengths. Where one is smaller than a unit of the frame it is no longer seen as a wave, and only makes the water rougher.
    var slope = vec2<f32>(0.0);
    var rough = 0.0;
    var long = 1.5;
    for (var turn = 0; turn < 4; turn++) {
        let at = vec2<f32>(aside / (2.4 * long) + 7.3 * f32(turn), away / long + params.time * (0.16 + 0.05 * f32(turn)) / sqrt(long));
        let seen = exp(-pow(1.1 * spans / long, 2.0));
        let high = noise(at) - 0.5;
        slope += seen * vec2<f32>(noise(at + vec2<f32>(31.7, 5.1)) - 0.5, high);
        rough += 1.0 - seen;
        long *= 0.46;
    }
    // A slope sends the eye up or down by twice itself, and aside by much less, the flatter it looks.
    let moved = params.lens * params.waves * vec2<f32>(slope.x * sin(steep) * 4.0, slope.y);
    let reach = params.lens * params.waves * (0.10 + 0.16 * rough);
    var sum = vec3<f32>(0.0);
    var weight = 0.0;
    for (var tap = -12; tap <= 12; tap++) {
        let share = f32(tap) / 12.0;
        let heavy = exp(-2.0 * share * share);
        let at = p + moved + vec2<f32>(0.30 * reach * sin(f32(tap) * 2.4), reach * share);
        let seen = sample(input0, at / params.size).rgb;
        // The middle of several is taken of them as light, and is then a number again.
        sum += heavy * seen * seen;
        weight += heavy;
    }
    return vec4<f32>(sqrt(sum / weight), 1.0);
}
"""
LOOKS_DOWN = 2.0, 6.0                           # how steeply the far edge of the water is looked down at, and the near one, in degrees
WAVES = 0.015                                   # how steep its waves are
EXPOSED = 0.12                                  # how much of its light what is mirrored is drawn with, so that the berry is not white and keeps its colour in the water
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
    """The water as greys, by the law from its far edge to its near one: at each place as light as what it gives back, and black where there is none."""
    drawing = pen()
    drawing.fill("black")
    drawing.rect(0, 0, WIDTH, HEIGHT)
    far, near = LOOKS_DOWN
    stops = [((given_back(far + (near - far) * place / 24) ** (1 / 2.2),) * 3, place / 24) for place in range(25)]
    drawing.fill(Gradient.linear(0, WATER, 0, HEIGHT, stops))
    drawing.rect(0, WATER, WIDTH, HEIGHT - WATER)
    return drawing


@cache
def over_the_water() -> Image:
    """What hangs over the water, all of it with the same share of its light."""
    return still(stack(solid("black"), shown(spray_cast(), EXPOSED), lantern(EXPOSED), layer(spread(), blend_mode="screen", opacity=EXPOSED ** (1 / 2.2))), WIDTH, HEIGHT, fine=FINE)


def mirrored(time: float) -> Node:
    """What hangs over the water, shaken as the water is and turned over about its far edge."""
    above = stack(over_the_water(), layer(sparks(time), blur=2, blend_mode="plus-lighter", opacity=EXPOSED ** (1 / 2.2)))
    far, near = LOOKS_DOWN
    # So long a lens has the water's steepness go from the one to the other in the height that it has in the frame.
    lens = (HEIGHT - WATER) / float(np.radians(near - far))
    return stack(layer(shader(RIPPLE, above, size=SIZE, water=float(WATER), high=float(HEIGHT - WATER), far=far, near=near, lens=lens, waves=WAVES, time=float(time)), transform=TURNED_OVER))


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
    return mask(without_the_wall(plate(), wall(), plate_less_blue()), plate_less_blue(), size=SIZE)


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
        "lantern": layer(mask(lantern(), near_leaf(), invert=True, size=SIZE)),
        "sparks": layer(mask(sparks(time), near_leaf(), invert=True, size=SIZE), blend_mode="plus-lighter"),
        "glow": layer(glow(), blend_mode="screen", opacity=0.8),
    }


def shot(time: float, without: Collection[str] = ()) -> Node:
    """The strips over black, which is what a frame is before anything is laid on it. Pigment laid on nothing at all would show as itself."""
    return stack(solid("black"), *(strip for name, strip in strips(time).items() if name not in without))


# The same, done. What is shown small, cut up or read pixel by pixel is the shot at one moment.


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
