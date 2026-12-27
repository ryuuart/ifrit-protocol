"""What stands in every place: seven things in metres, each a form and a material, and the shade they keep on the ground."""

from collections.abc import Callable
from math import cos, pi, radians, sin
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Image, curves, io, shapes, solids
from sigil.world import cuboid, group, material, model, plane, sphere

from environment_maps.grounds import about
from environment_maps.light import LUMINANCE, all_round, share_of_sphere, smaller
from environment_maps.places import UP

ROUND = 0.12                                    # the radius of a ball
BALL = solids.superellipsoid((ROUND,) * 3, 2, width_segments=256, height_segments=128)     # 2 is a ball, and 8 nearly a box

CHROME = material("#f2f3f4", metallic=1, roughness=0.03)
GREY = material("#767676", roughness=0.42, specular=0)          # it sends back 18 parts in 100, and at this roughness most evenly
ALUMINIUM = material("#dcdee0", metallic=1, roughness=0.17)
BLACK = material("#141414", roughness=0.35)
COPPER = material("#f0a283", metallic=1, roughness=0.33)
BRASS = material("#d9b26a", metallic=1, roughness=0.28)
PORCELAIN = material("#f1efe9", roughness=0.55, clearcoat=1, clearcoat_roughness=0.04)
GLASS = material("#f4fbf8", roughness=0, transmission=1, thickness=0.004, ior=1.5)
FOOT = material("#eefaf5", roughness=0, transmission=1, thickness=0.05, ior=1.5)
TEA = material("#ffffff", roughness=0, transmission=1, thickness=0.11, ior=1.33, attenuation_color="#c4560e", attenuation_distance=1.7)


def lacquer():
    """Black without and red within, under one clear coat. The drawing runs along the line that was turned: foot, wall, lip, well."""
    painted = Graphics(4, 256)
    painted.clear("#8e1a12")
    painted.no_stroke()
    painted.fill("#0b0809")
    painted.rect(0, 112, 4, 144)
    return material(color_texture=painted, roughness=0.6, clearcoat=1, clearcoat_roughness=0.02)


def ball(made):
    return model(BALL, position=(0, ROUND, 0), material=made)


def turned(profile, made, **said):
    """What a lathe leaves of a smooth line through pairs of a radius and a height."""
    return model(solids.lathe(shapes.curve([(radius, -height) for radius, height in profile]), segments=128, crease_angle="40deg"),
                 material=made, **said)


def handle(points, thick, made):
    return model(curves.tube(curves.curve(points), thick), material=made)


def coffee_pot():
    """Eight flat sides over eight, so that each takes one patch of the place."""
    def eight(*profile):
        return model(solids.lathe(profile, segments=8, crease_angle="10deg"), material=ALUMINIUM)
    return group(
        eight((0, 0.002), (0.088, 0.002), (0.092, 0.008), (0.071, 0.118), (0, 0.118)),
        model(solids.lathe([(0.066, 0.118), (0.075, 0.12), (0.075, 0.132), (0.066, 0.134)]), material=ALUMINIUM),
        eight((0, 0.134), (0.064, 0.134), (0.088, 0.246), (0.082, 0.25), (0.014, 0.272), (0, 0.272)),
        sphere(0.014, position=(0, 0.284, 0), material=BLACK),
        handle([(0.072, 0.236, 0), (0.128, 0.238, 0), (0.140, 0.215, 0), (0.134, 0.14, 0), (0.126, 0.10, 0)], 0.0095, BLACK),
        rotation=(0, radians(-28), 0))


def pan():
    """A copper pot with a rolled lip and a brass handle."""
    pot = turned([(0.002, 0.004), (0.09, 0.002), (0.108, 0.012), (0.115, 0.05), (0.115, 0.125), (0.122, 0.134), (0.121, 0.139),
                  (0.111, 0.134), (0.109, 0.05), (0.098, 0.014), (0.002, 0.010)], COPPER)
    return group(pot, handle([(0.112, 0.112, 0), (0.16, 0.122, 0), (0.25, 0.146, 0), (0.275, 0.150, 0)], 0.0085, BRASS),
                 rotation=(0, radians(38), 0))


def bowl():
    return turned([(0.002, 0.012), (0.052, 0.010), (0.056, 0.0), (0.062, 0.002), (0.060, 0.022), (0.098, 0.052), (0.126, 0.105),
                   (0.130, 0.128), (0.127, 0.130), (0.122, 0.108), (0.092, 0.058), (0.040, 0.034), (0.002, 0.032)], lacquer())


def jug():
    body = turned([(0.002, 0.006), (0.052, 0.004), (0.058, 0.0), (0.064, 0.008), (0.086, 0.062), (0.082, 0.118), (0.054, 0.168),
                   (0.050, 0.196), (0.060, 0.222), (0.057, 0.224), (0.045, 0.196), (0.049, 0.166), (0.074, 0.116), (0.078, 0.06),
                   (0.05, 0.014), (0.002, 0.012)], PORCELAIN)
    return group(body, handle([(0.050, 0.205, 0), (0.086, 0.212, 0), (0.114, 0.178, 0), (0.106, 0.128, 0), (0.078, 0.098, 0)], 0.0085, PORCELAIN),
                 rotation=(0, radians(-24), 0))


def tumbler():
    """A glass of tea: a foot as thick as a thumb, which turns the place over, a thin wall, and what is in it."""
    foot = turned([(0.002, 0.002), (0.062, 0.0), (0.072, 0.006), (0.0745, 0.02), (0.075, 0.036), (0.066, 0.043), (0.002, 0.040)], FOOT, cast_shadow=False)
    wall = turned([(0.0755, 0.036), (0.080, 0.10), (0.086, 0.19), (0.084, 0.194), (0.081, 0.19), (0.076, 0.10), (0.0715, 0.044)], GLASS, cast_shadow=False)
    tea = turned([(0.002, 0.046), (0.066, 0.047), (0.0705, 0.054), (0.0745, 0.10), (0.0765, 0.138), (0.074, 0.140), (0.002, 0.139)], TEA)
    return group(foot, tea, wall)


class Thing(NamedTuple):
    name: str
    form: Callable
    stands: tuple = (ROUND, ROUND)              # the radius and the height of the balls that its shade is that of
    told: str = ""


THINGS = [
    Thing("Chrome ball", lambda: ball(CHROME), told="A mirror: one way for each point"),
    Thing("Grey ball", lambda: ball(GREY), told="Dull: half of all there is, for each point"),
    Thing("Coffee pot", coffee_pot, (0.08, 0.08, 0.2), "Flat sides: one patch each"),
    Thing("Copper pot", pan, (0.11, 0.07), "Satin: a cone of ways"),
    Thing("Lacquer bowl", bowl, (0.10, 0.08), "A coat: 4 in 100, and nearly all at the rim"),
    Thing("Porcelain jug", jug, (0.075, 0.07, 0.17), "Dull and white, under a glaze"),
    Thing("Glass", tumbler, (0.05, 0.03), "What is behind, bent by tea and by a thick foot"),
]

# The patches of the chart that a photographer lays in a picture, row by row.
PATCHES = """735244 c29682 627a9d 576c43 8580b1 67bdaa d67e2c 505ba6 c15a63 5e3c6c 9dbc40 e0a32e
             383d96 469449 af363c e7c71f bb5695 0885a1 f3f3f2 c8c8c8 a0a0a0 7a7a79 555555 343434""".split()


def chart(wide=0.30):
    """Six patches by four on a black board, which leans on a stand."""
    drawn = Graphics(620, 420)
    drawn.clear("#101010")
    drawn.no_stroke()
    for at, patch in enumerate(PATCHES):
        drawn.fill(f"#{patch}")
        drawn.rect(20 + 98 * (at % 6), 16 + 98 * (at // 6), 88, 88)
    high, lean = wide * 420 / 620, radians(-14)
    face = plane(wide, high, position=(0, 0.5 * high * cos(lean), 0.5 * high * sin(lean) + 0.0045), rotation=(lean, 0, 0),
                 material=material(color_texture=drawn, roughness=0.9, specular=0.3))
    board = cuboid(wide, high, 0.006, position=(0, 0.5 * high * cos(lean), 0.5 * high * sin(lean)), rotation=(lean, 0, 0),
                   material=material("#101010", roughness=0.7))
    return group(board, face)


APART = 0.38


def with_its_own_shade(light: np.ndarray, lit, falls: np.ndarray) -> np.ndarray:
    """A sheet as a body that stands there mirrors it: the ground right under it has less light, for the body is in the way of it.

    The body is taken for a ball that touches the ground, and ``falls`` is how much light the ground has where nothing is in its way.
    """
    sees = all_round(light.shape[1], light.shape[0])[len(light) // 2:]
    steep = -sees[..., 1:2]                     # how far down it is looked: 1 is straight under the middle
    of_lamps = np.zeros(3, np.float32)
    lost = np.zeros((*steep.shape[:2], 3), np.float32)
    for lamp, brings in lit:
        way = np.array(lamp.way, np.float32)
        along = (sees @ way)[..., None]
        off = np.sqrt(np.clip(1 - along ** 2, 0, 1)) / np.maximum(steep, 1e-3)
        lost += np.clip((1.06 - off) / 0.12, 0, 1) * (along < 0) * brings * max(way @ UP, 0)
        of_lamps = of_lamps + brings * max(way @ UP, 0)
    lost += steep ** 3 * (falls - of_lamps)
    return np.concatenate([light[:len(light) // 2], light[len(light) // 2:] * (1 - lost / falls)]).astype(np.float32)


def places_in_a_row(count: int, apart=APART) -> list[tuple[float, float]]:
    return [(apart * (at - (count - 1) / 2), 0.0) for at in range(count)]


def stood(things, places, turned=0.0) -> list:
    return [group(thing.form(), position=(x, 0, z), rotation=(0, turned, 0)) for thing, (x, z) in zip(things, places)]


# The shade of what stands there. Surroundings are far off, and a scene lets nothing that is near stand in their way, so how much
# of them each place of the ground has lost to the things on it is worked out here, and laid over the ground as a see-through black.

def shade(light: np.ndarray, lit, things, places, turned=0.0, casts=False, wide=2.8, deep=1.4) -> Image:
    """How much of its light each place of the ground has lost, as black that is as thick, from the back to the front.

    A thing is taken for the balls it is about as large as. ``lit`` are lamps and what each brings. One that ``casts`` for itself
    has its shadow from the scene, and takes no part here but in how much light there is.
    """
    small, sees = smaller(light, 128 if light.shape[1] >= 128 else light.shape[1]) @ LUMINANCE, all_round(128, 64)
    over = sees[..., 1] > 0
    ways, falls = sees[over], (small * share_of_sphere(128, 64))[over] * sees[over][:, 1]
    round_ = about(turned)
    lamps = [(lamp.way, float(brings @ LUMINANCE) * max(lamp.way[1], 0)) for lamp, brings in lit]
    whole = falls.sum() + sum(brings for _, brings in lamps)
    if lamps and not casts:
        ways = np.concatenate([ways, np.array([way for way, _ in lamps], np.float32)])
        falls = np.concatenate([falls, np.array([brings for _, brings in lamps], np.float32)])
    strong = falls > falls.max() * 2e-4
    ways, falls = ways[strong] @ round_, falls[strong]

    columns, rows = round(80 * wide), round(80 * deep)
    x, z = wide * ((np.arange(columns) + 0.5) / columns - 0.5), deep * ((np.arange(rows) + 0.5) / rows - 0.5)
    ground = np.stack(np.broadcast_arrays(x[None], np.float32(0), z[:, None]), -1).reshape(-1, 3).astype(np.float32)
    hidden = np.zeros((len(ground), len(ways)), bool)
    for thing, (at_x, at_z) in zip(things, places):
        radius, *heights = thing.stands
        for height in heights:
            to = np.array([at_x, height, at_z], np.float32) - ground
            near = np.flatnonzero((to ** 2).sum(1) < 0.8)
            along = to[near] @ ways.T
            hidden[near] |= (along > 0) & ((to[near] ** 2).sum(1, keepdims=True) - along ** 2 < radius ** 2)
    lost = (hidden @ falls / whole).reshape(rows, columns)
    edge = np.minimum(np.minimum(x + wide / 2, wide / 2 - x)[None], np.minimum(z + deep / 2, deep / 2 - z)[:, None])
    return io.image(np.dstack([np.zeros((rows, columns, 3)), lost * np.clip(edge / 0.2, 0, 1)]))


def shade_on_the_ground(drawn: Image, wide=2.8, deep=1.4):
    return plane(wide, deep, position=(0, 0.0015, 0), rotation=(-pi / 2, 0, 0), cast_shadow=False,
                 material=material(color_texture=drawn, unlit=True, alpha_mode="blend"))
