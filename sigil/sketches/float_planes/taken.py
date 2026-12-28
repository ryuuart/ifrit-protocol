"""The church, photographed: its light in takes two stops apart and put together as numbers, and what is known of every pixel besides."""

from dataclasses import dataclass
from functools import cache
from math import atan, pi

import numpy as np

from sigil import solids
from sigil.io import image, to_array
from sigil.world import Object, Scene, World, camera, directional_light, material, point_light, rect_light

from float_planes.glass import DENSITY, FIELD, MIDDLE, window
from float_planes.light import blurred, enlarged, glowing, linear, lit
from float_planes.nave import AISLE, FAR, Body, glass, joined, of, room
from float_planes.stones import flags, stuffs

WIDE, HIGH = 1360, 960                  # the picture, in units
SCALE = 2                               # pixels to a unit
EYE, LONG = (0.75, 3.3, 15.4), 930.0    # where the camera stands, and how long its lens is in units of the picture
HORIZON = 560                           # how far down the picture the horizon lies. The lens is shifted, as for buildings, so that upright stays upright
STOPS = (8, 6, 4, 2, 0, -2, -4, -6, -8) # how much brighter each take is than the one that shows white as white

SUN = np.array((0.16, -1.42, 1.0))      # the way its light goes
SUNLIGHT, SKY = 60.0, 150.0             # lux before the glass; and how many times white the sky behind it is
AIR = 0.09                              # how much of the sun's light the dust of one metre turns aside
GLARE = 0.004                           # how much of all light the lens spreads
CANDLES = ((3.0, 7.6), (-3.2, 4.6))     # where the two stands of candles are


def seen(up: float = 1.0):
    """The camera, or for `up` = -1 the one that stands as far under the floor, which sees what the floor mirrors."""
    half = max(HORIZON, HIGH - HORIZON)
    x, y, z = EYE
    return camera((x, up * y, z), (x, up * y, 0), fov=2 * atan(half / LONG))


def shot(world: World, things, exposure: float, samples: int = 4, up: float = 1.0, **said) -> np.ndarray:
    """One picture of the room, cut to the frame, as levels from 0 to 1."""
    # A World has no part in a page: it renders values, and so the bodies here are objects of a Scene.
    bodies, lamps = [each for each in things if isinstance(each, Object)], [each for each in things if not isinstance(each, Object)]
    world.render(Scene(tuple(bodies), tuple(lamps), seen(up), exposure=exposure, tonemap="none", background="#000000", samples=samples, **said))
    whole = to_array(world.image())[..., :3]
    if up < 0:
        whole = whole[::-1]
    half = max(HORIZON, HIGH - HORIZON)
    top = round((half - HORIZON) * whole.shape[0] / (2 * half))
    return whole[top:top + round(HIGH * whole.shape[0] / (2 * half))]


def stage(scale: float = SCALE) -> World:
    return World(round(WIDE * scale), round(2 * max(HORIZON, HIGH - HORIZON) * scale))


LIGHT = linear(np.arange(256) / 255).astype(np.float32)             # what each byte of a take stands for
TRUST = np.clip(np.minimum((np.arange(256) - 5) / 50, (251 - np.arange(256)) / 38), 1e-6, 1).astype(np.float32)   # and how much it is believed


def merged(world: World, things, stops=STOPS, **said) -> np.ndarray:
    """Takes at several exposures as one picture of light. Each says most where it is neither black nor burnt out."""
    total = weight = 0
    for stop in stops:
        level = shot(world, things, 998 * 2.0**stop, **said)
        brightest = level.max(axis=2)
        # Nothing is known past white, so a take that burns out is believed only where none is darker.
        trust = np.where(brightest >= 252, 1e-9, TRUST[brightest])[..., None]
        total, weight = total + LIGHT[level] * (trust / 2.0**stop), weight + trust
    return total / weight


# ------------------------------------------------------------------ what is known of each pixel besides its light

COARSE = 4096


def _told(world: World, u, v, table: np.ndarray, samples: int = 1) -> np.ndarray:
    """The room with two numbers of each point in place of its colour, read off a table picture that both look up."""
    wears = material("#ffffff", unlit=True, double_sided=True, color_texture=image(table))
    bodies = [Object(body.mesh(np.column_stack([u(body), v(body)])), wears) for body in [*room().values(), glass(), *furniture().values()]]
    return shot(world, bodies, 1.0, samples).astype(np.float32)


def measured(world: World) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """How far before the camera each pixel's stone is, in metres, and which way it faces: from the picture the renderer makes, so of the very pixels it lit."""
    deep = EYE[2] + 1.0
    # The fine digit runs up and then down again, so that mixing two texels never mixes its two ends.
    k = np.arange(COARSE)
    fine = np.abs((k % 32) - 16) * 15
    table = np.zeros((256, COARSE, 3), np.uint8)
    table[..., 0], table[..., 1], table[..., 2] = k >> 4, fine, np.arange(256)[:, None]
    told = _told(world, lambda body: (EYE[2] - body.points[:, 2]) / deep, lambda body: body.normals[:, 2] * 0.5 + 0.5, table)
    coarse, digit = told[..., 0], told[..., 1] / 15
    whole = coarse * 16 + np.where(coarse.astype(int) % 2 == 0, 16 - digit, digit)
    depth = (whole + 0.5) / COARSE * deep
    across = np.zeros((256, 256, 3), np.uint8)
    across[..., 0], across[..., 1] = np.arange(256), np.arange(256)[:, None]
    flat = _told(world, lambda body: body.normals[:, 0] * 0.5 + 0.5, lambda body: body.normals[:, 1] * 0.5 + 0.5, across)
    facing = np.dstack([flat[..., 0], flat[..., 1], told[..., 2]]) / 127.5 - 1
    black, white = (material(color, unlit=True, double_sided=True) for color in ("#000000", "#ffffff"))
    panes = shot(world, [*(Object(body.mesh(), black) for body in [*room().values(), *furniture().values()]), Object(glass().mesh(), white)], 1.0, 4)
    return depth, facing / np.maximum(np.linalg.norm(facing, axis=2, keepdims=True), 1e-6), linear(panes[..., 0] / 255)


def places(depth: np.ndarray, scale: float = SCALE) -> np.ndarray:
    """Where in the room each pixel lies."""
    rows, columns = depth.shape
    x = ((np.arange(columns) + 0.5) / scale - WIDE / 2) / LONG
    y = (HORIZON - (np.arange(rows) + 0.5) / scale) / LONG
    return np.dstack([EYE[0] + x[None] * depth, EYE[1] + y[:, None] * depth, EYE[2] - depth])


# ------------------------------------------------------------------ light

@cache
def softened() -> np.ndarray:
    """The glass as the sun throws it some ten metres off: blurred by how wide the sun is."""
    return blurred(window(), 0.030 * DENSITY)


def through(points: np.ndarray, glass: np.ndarray) -> np.ndarray:
    """What of the sun's light is left at each place once it has come through the window."""
    half, foot, head = FIELD
    back = points[..., 2] + 0.27
    x, y = points[..., 0] - SUN[0] * back, points[..., 1] - SUN[1] * back
    column, row = ((x + half) * DENSITY).astype(int), ((head - y) * DENSITY).astype(int)
    inside = (column >= 0) & (column < glass.shape[1]) & (row >= 0) & (row < glass.shape[0]) & (back > 0)
    return glass[row.clip(0, glass.shape[0] - 1), column.clip(0, glass.shape[1] - 1)] * inside[..., None]


def returned() -> list:
    """What the floor and the stones give back of the sun that falls on them: a flat lamp over each part of the patch, in that part's colour."""
    lamps, albedo = [], 0.10
    down = SUN[1] / np.linalg.norm(SUN)
    for x in np.arange(-3.6, 4.6, 1.6):
        for z in np.arange(0.8, 8.0, 1.6):
            grid = np.stack(np.meshgrid(np.linspace(x - 0.75, x + 0.75, 12), [0.0], np.linspace(z - 0.75, z + 0.75, 12), indexing="ij"), axis=-1)
            color = through(grid, softened()).mean((0, 1, 2)) * SUNLIGHT * -down * albedo
            if color.max() > 0.02:
                lamps.append(rect_light((float(x), 0.03, float(z)), (float(x), 5, float(z)), width=1.5, height=1.5,
                                        color=tuple(float(each) for each in lit(color / color.max())), intensity=float(color.max() * 2.6)))
    return lamps


@cache
def furniture() -> dict[str, Body]:
    """Two iron stands of candles, their wax and their flames."""
    iron, wax, flame = [], [], []
    chance = np.random.default_rng(11)
    for x, z in CANDLES:
        iron.append(of(solids.lathe([(0.30, 0.0), (0.30, 0.03), (0.06, 0.07), (0.028, 0.2), (0.028, 0.5), (0.05, 0.53), (0.028, 0.56), (0.028, 1.0), (0.055, 1.03), (0.02, 1.06)], segments=16)).moved(x, 0, z))
        for level, (high, radius, count) in enumerate(((0.92, 0.50, 11), (1.12, 0.30, 7), (1.30, 0.0, 1))):
            iron.append(of(solids.lathe([(radius - 0.055 if radius else 0.0, high), (radius + 0.055, high), (radius + 0.065, high + 0.028), (radius + 0.055, high + 0.012), (radius - 0.055 if radius else 0.0, high + 0.012)], segments=40)).moved(x, 0, z))
            for k in range(count):
                angle = k * 2 * pi / count + level * 0.4
                tall = float(chance.uniform(0.10, 0.30))
                px, pz = x + radius * np.cos(angle), z + radius * np.sin(angle)
                wax.append(of(solids.lathe([(0.0, 0.0), (0.021, 0.0), (0.020, tall - 0.008), (0.016, tall), (0.0, tall - 0.006)], segments=12)).moved(px, high + 0.012, pz))
                flame.append(of(solids.lathe([(0.0, 0.0), (0.008, 0.008), (0.0125, 0.026), (0.009, 0.052), (0.003, 0.076), (0.0, 0.086)], segments=10)).moved(px, high + tall + 0.018, pz))
    return {"iron": joined(*iron), "wax": joined(*wax), "flame": joined(*flame)}


def furnished() -> list:
    made = furniture()
    return [Object(made["iron"].mesh(), material("#17140f", metallic=0.7, roughness=0.5)),
            Object(made["wax"].mesh(), material("#f3e3c0", roughness=0.5, emissive="#ff9c48", emissive_strength=0.22 / 998), cast_shadow=False),
            Object(made["flame"].mesh(), material("#000000", specular=0, emissive="#ffd49a", emissive_strength=260 / 998), cast_shadow=False)]


def stones(without=(), casting=True) -> list:
    return [Object(body.mesh(), stuffs()[name], cast_shadow=casting and name not in ("wall",)) for name, body in room().items() if name not in without]


def burning() -> list:
    """The candles, one lamp to a stand."""
    return [point_light((x, 1.75, z), color="#ffac60", intensity=power, radius=0.14, shadows=True) for (x, z), power in zip(CANDLES, (56.0, 62.0))]


def filling() -> list:
    """The sky's light through the glass, and what the lit floor gives back."""
    return [rect_light((0, MIDDLE, 0.2), (0, 3.0, 12), width=5.2, height=5.2, color="#3f74ff", intensity=15.0, shadows=True),
            rect_light((0, 2.2, 0.2), (0, 1.5, 12), width=7.0, height=2.2, color="#5a78ff", intensity=3.0), *returned()]


def openness(depth: np.ndarray, facing: np.ndarray, scale: float, reach: float = 1.3, asked: int = 40) -> np.ndarray:
    """How much of the room each place looks out on, from 0 in a crease to 1 in the open: places about it are asked whether they stand before it."""
    points, chance = places(depth, scale), np.random.default_rng(2)
    rows, columns = depth.shape
    shut = np.zeros(depth.shape, np.float32)
    row, column = np.mgrid[:rows, :columns]
    turned = chance.uniform(0, 2 * pi, depth.shape)
    for k in range(asked):
        far, angle = reach * ((k + 0.7) / asked) ** 1.4 * LONG * scale / depth, turned + k * 2.39996
        there = points[(row + far * np.sin(angle)).astype(int).clip(0, rows - 1), (column + far * np.cos(angle)).astype(int).clip(0, columns - 1)] - points
        length = np.linalg.norm(there, axis=2) + 1e-4
        over = (there * facing).sum(axis=2) / length
        shut += np.clip(over - 0.12, 0, 1) * np.clip(1.6 - length / reach, 0, 1)
    return blurred(np.clip(1 - 2.6 * shut / asked, 0, 1)[..., None], 1.6 * scale)[..., 0]


def beams(depth: np.ndarray, coarse: int = 4, steps: int = 72) -> np.ndarray:
    """The sun in the dust: along the way to each pixel, how much light crosses the air there."""
    small = depth[::coarse, ::coarse]
    whole, air = places(depth)[::coarse, ::coarse], blurred(window(), 0.05 * DENSITY)
    eye, total = np.array(EYE), np.zeros((*small.shape, 3), np.float32)
    jitter = np.random.default_rng(3).uniform(0, 1, small.shape)[..., None]
    for k in range(steps):
        total += through(eye + (whole - eye) * (k + jitter) / steps, air)
    total *= (np.linalg.norm(whole - eye, axis=2) / steps)[..., None]
    return enlarged(blurred(total, 1.5), coarse)


@dataclass
class Taken:
    """The planes of the picture, one array for each, all of one size."""

    light: np.ndarray
    depth: np.ndarray
    facing: np.ndarray
    glass: np.ndarray
    layers: dict[str, np.ndarray]


LAYERS = "Sky", "Sun", "Candles", "Window"      # what the light of the picture is made up of, each a picture of its own


def taken() -> Taken:
    world = stage()
    depth, facing, panes = measured(world)
    points, near = places(depth), dict(ambient_intensity=0)
    pane = Object(glass().mesh(), material("#000000", specular=0, roughness=1, emissive="#ffffff", emissive_texture=image(lit(window())), emissive_strength=SKY / 998))
    open_to_the_room = enlarged(openness(depth[::2, ::2], facing[::2, ::2], SCALE / 2)[..., None], 2)
    dark = material("#000000", unlit=True, double_sided=True)
    own = merged(world, [pane, *(Object(body.mesh(), dark) for body in [*room().values(), *furniture().values()])], (2, 0, -2, -4, -6, -8), **near)
    candles = merged(world, [*stones(), *furnished(), *burning()], (8, 6, 4, 2, 0, -2, -4, -6, -8), **near)
    sky = merged(world, [*stones(), *furnished()[:2], *filling()], (10, 8, 6, 4, 2, 0), ambient_intensity=0.012, ambient_color="#7f97d8") * open_to_the_room
    # The sun alone, on bodies that shade one another. The window's own shadow is its glass, looked up along the ray.
    sun = merged(world, [*stones(), *furnished()[:2], directional_light(tuple(float(each) for each in SUN), intensity=SUNLIGHT, angular_size="0.53deg", shadows=True)], (2, 0, -2, -4, -6), **near) * through(points, softened())
    floor = mirrored([*stones(("floor",)), pane, *furnished(), *burning(), *filling()], points, facing)
    layers = dict(Sky=sky + floor, Sun=sun + beams(depth) * AIR, Candles=candles, Window=own)
    layers = {name: glowing(layer, 4 * GLARE if name == "Candles" else GLARE).astype(np.float32) for name, layer in layers.items()}
    return Taken(sum(layers.values()), depth, facing, panes, layers)


def mirrored(things, points: np.ndarray, facing: np.ndarray) -> np.ndarray:
    """What the floor mirrors: the room from as far under it, laid upside down, softer the rougher the stone, and stronger the lower it is looked at."""
    under = merged(stage(SCALE / 2), things, (4, 2, 0, -2, -4, -6), up=-1.0, ambient_intensity=0.012)
    x, y, z = np.moveaxis(points, 2, 0)
    is_floor = (np.abs(y) < 0.012) & (facing[..., 1] > 0.95)
    rough = flags()[1]
    at = rough[(z / FAR * rough.shape[0]).astype(int).clip(0, rough.shape[0] - 1), ((x + AISLE) / (2 * AISLE) * rough.shape[1]).astype(int).clip(0, rough.shape[1] - 1)]
    slant = EYE[1] / np.linalg.norm(points - EYE, axis=2)
    much = (0.04 + 0.96 * (1 - slant) ** 5) * np.clip(0.11 - 0.20 * at, 0.005, 1)
    near, far = (enlarged(blurred(under, wide * SCALE), 2) for wide in (1.0, 3.5))
    share = np.clip((at - 0.15) / 0.3, 0, 1)[..., None]
    return (near * (1 - share) + far * share) * (much * is_floor)[..., None]
