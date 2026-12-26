"""The room and what is in it, as a game of the year 2000 would send it to be drawn: few triangles, and one small picture on each.

A corpse is its particles and no more, so what is seen of it is worked out from them anew in every frame: which way a part points
is one difference, which way its front faces is a cross product, and a skin of rings is laid round it by the two.
"""

import numpy as np

from sigil.io import image
from sigil.motion import random
from sigil.world import Mesh, cuboid, cylinder, group, lumens, material, model, point_light, rect_light, texture

from .solver import (
    HEAD, LEFT_ELBOW, LEFT_FOOT, LEFT_HAND, LEFT_HIP, LEFT_KNEE, LEFT_SHOULDER, LEFT_WAIST, NECK, RIDGE, RIGHT_ELBOW, RIGHT_FOOT,
    RIGHT_HAND, RIGHT_HIP, RIGHT_KNEE, RIGHT_SHOULDER, RIGHT_WAIST, SIDE,
)

METRE = 0.0036                                               # of a unit: the figure is 486 of them and stands 1.75 m
# The trousers are dark and blue so that no lamp, the bomb's orange least of all, gives them the colour of skin.
SHIRT, TROUSERS, SKIN, SHOES = (0.50, 0.59, 0.68), (0.17, 0.20, 0.29), (0.72, 0.55, 0.45), (0.20, 0.13, 0.09)


def metres(place):
    return tuple(float(part) * METRE for part in place)


def unit(way):
    return way / max(float(np.linalg.norm(way)), 1e-6)


def grown(size, cells, seed):
    """Chance as a small picture has it: a few numbers blown up and blended, twice."""
    chance = np.random.default_rng(seed)
    total = np.zeros((size, size))
    for count, share in ((cells, 0.65), (cells * 3, 0.35)):
        few = chance.random((count + 1, count + 1))
        at = np.linspace(0, count, size, endpoint=False)
        low, part = at.astype(int), at % 1
        rows = few[low] * (1 - part)[:, None] + few[low + 1] * part[:, None]
        total += share * (rows[:, low] * (1 - part) + rows[:, low + 1] * part)
    return total


def pixels(colors):
    """An array of colours as a picture, what is brighter than white or darker than black held to it."""
    return image(np.clip(colors, 0, 1))


def tiled(across, down, one, other, seed, size=512, joint=2, dirt=0.35, foot=0.0):
    """Tiles of a hundred units, no two of one colour, dirty where the mop does not reach."""
    y, x = np.mgrid[0:size, 0:size] / size
    column, row = (x * across).astype(int), (y * down).astype(int)
    chance = np.random.default_rng(seed).random((down, across))
    colors = np.where(((column + row) % 2 == 0)[..., None], one, other) * (0.93 + 0.14 * chance[row, column])[..., None]
    beside, below = x * across % 1, y * down % 1
    seam = np.minimum(np.minimum(beside, 1 - beside) * size / across, np.minimum(below, 1 - below) * size / down)
    colors = np.where((seam < joint / 2)[..., None], np.array([0.21, 0.22, 0.20]), colors)
    stain = grown(size, 5, seed + 1) ** 2 + foot * y ** 6
    return colors * (1 - dirt * stain)[..., None]


def surfaces():
    """What the room is papered with."""
    floor = pixels(tiled(10, 10, (0.55, 0.57, 0.50), (0.41, 0.45, 0.41), 3))
    size = 512
    y, x = np.mgrid[0:size, 0:size] / size
    glazed = tiled(10, 10, (0.64, 0.67, 0.58), (0.62, 0.65, 0.56), 7, dirt=0.3, foot=0.8)
    plaster = np.array([0.58, 0.55, 0.45]) * (0.80 + 0.30 * grown(size, 7, 9))[..., None]
    runs = grown(size, 24, 11)[:1].repeat(size, 0) > 0.72    # water has come down it from above
    plaster = plaster * (1 - 0.16 * runs * (1 - y / 0.6))[..., None]
    wall = np.where((y > 0.6)[..., None], glazed, plaster)
    wall = np.where((np.abs(y - 0.597) < 0.007)[..., None], np.array([0.16, 0.26, 0.21]), wall)
    concrete = np.array([0.50, 0.49, 0.46]) * (0.70 + 0.45 * grown(size, 9, 13))[..., None]
    warned = (((x * 24 + y * 6) % 2) < 1)[..., None]
    stripes = np.where(warned, (0.72, 0.58, 0.14), (0.12, 0.12, 0.11)) * (0.7 + 0.4 * grown(size, 30, 5))[..., None]
    concrete = np.where((np.abs(y - 0.5) < 0.05)[..., None], stripes, concrete)
    return floor, pixels(wall), pixels(concrete)


def sheet(corners, columns=1, rows=1):
    """A flat piece of the room, by its corners from the top left round."""
    a, b, c, d = (np.array(corner, float) for corner in corners)
    across, down = np.linspace(0, 1, columns + 1), np.linspace(0, 1, rows + 1)
    return Mesh.grid([[metres((a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v) for u in across] for v in down])


def room():
    """The inside of the cube, its bump, and what hangs in it. The wall that the eye looks through is left out."""
    floor, wall, concrete = surfaces()

    def papered(picture):
        return material(color_texture=picture, roughness=0.75, specular=0.4)

    walls = papered(wall)
    parts = [
        model(sheet([(0, 0, 0), (SIDE, 0, 0), (SIDE, 0, SIDE), (0, 0, SIDE)]), material=papered(floor)),
        model(sheet([(0, SIDE, 0), (SIDE, SIDE, 0), (SIDE, 0, 0), (0, 0, 0)]), material=walls),
        model(sheet([(0, SIDE, SIDE), (0, SIDE, 0), (0, 0, 0), (0, 0, SIDE)]), material=walls),
        model(sheet([(SIDE, SIDE, 0), (SIDE, SIDE, SIDE), (SIDE, 0, SIDE), (SIDE, 0, 0)]), material=walls),
        cuboid(SIDE * METRE, 0.02, 1.3 * SIDE * METRE, position=metres((500, SIDE + 3, 650)),
               material=material("#77715f", roughness=1)),
    ]
    return group(*parts, *ridge(papered(concrete)), *pipes(), *bed())


def ridge(concrete):
    """The bump: a slope up and a slope down, the picture laid once over both, and the end that faces the eye."""
    far, near = ([metres((x, y, z)) for x, y in RIDGE] for z in (0, SIDE))
    (left, top, right), (left_near, top_near, right_near) = far, near
    slopes = Mesh.triangles(
        [left, left_near, top_near, top, top, top_near, right_near, right],
        [0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7],
        uvs=[(0, 0), (1, 0), (1, 0.5), (0, 0.5), (0, 0.5), (1, 0.5), (1, 1), (0, 1)],
    )
    end = Mesh.triangles(near, [0, 2, 1], uvs=[(0, 0.45), (0.3, 0.45), (0.15, 0.1)])
    return model(slopes, material=concrete), model(end, material=concrete)


def pipes():
    """The one that the cloth hangs from, by a clamp, and the two that come down in the corner, by two brackets."""
    iron = material("#5d655f", roughness=0.5, metallic=0.4)

    def pipe(place, long, thick, **more):
        return cylinder(thick * METRE, long * METRE, position=metres(place), material=iron, **more)

    def block(place, wide, high, deep):
        return cuboid(wide * METRE, high * METRE, deep * METRE, position=metres(place), material=iron)

    return [
        pipe((500, 716, 300), SIDE, 7, rotation=(0, 0, np.pi / 2)),
        pipe((955, 500, 26), SIDE, 11),
        pipe((925, 500, 22), SIDE, 6),
        block((942, 240, 26), 40, 14, 26),
        block((942, 640, 26), 40, 14, 26),
        block((776, 710, 300), 24, 26, 24),
    ]


def bed():
    """What the plants stand in: a hole in the tiles, with a kerb round it."""
    picture = pixels(np.array([0.23, 0.17, 0.12]) * (0.4 + 1.1 * grown(64, 24, 21))[..., None])
    earth = sheet([(660, 1.5, 200), (960, 1.5, 200), (960, 1.5, 480), (660, 1.5, 480)])
    stone = material("#8b8a7c", roughness=0.8)
    kerbs = [
        (810, 200, 312, 10),
        (810, 480, 312, 10),
        (660, 340, 10, 280),
        (960, 340, 10, 280),
    ]
    return [
        model(earth, material=material(color_texture=picture, roughness=1)),
        *(cuboid(wide * METRE, 9 * METRE, deep * METRE, position=metres((x, 2, z)), material=stone)
          for x, z, wide, deep in kerbs),
    ]


def lights(flash):
    """One lamp under the ceiling, and the bomb, which lights the room for as long as it lasts."""
    size = dict(width=1.1, height=0.35)
    lamp = rect_light(metres((430, 985, 640)), metres((430, 0, 560)), **size, intensity=lumens(4300, 3.0, **size),
                      color="#fff1d2", shadows=True)
    return [lamp, point_light(metres((180, 45, 560)), intensity=flash, color="#ffb066")]


# The skin of the corpse.

def rings(stations, sides=8):
    """A skin round some stations: at each a middle, and the half axes of the ring there."""
    turn = np.linspace(0, 2 * np.pi, sides + 1)
    round_ = np.cos(turn), np.sin(turn)
    return np.array([middle + np.outer(round_[0], across) + np.outer(round_[1], deep) for middle, across, deep in stations])


def joined(skins):
    """Several skins as one mesh, each shaded round and with a picture laid once about it."""
    places, normals, uvs, faces, count = [], [], [], [], 0
    for skin in skins:
        rows, columns = skin.shape[:2]
        ring = np.concatenate([skin[:, -2:-1], skin, skin[:, 1:2]], 1)
        normal = np.cross(ring[:, 2:] - ring[:, :-2], np.gradient(skin, axis=0))
        normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-9)
        inward = (normal * (skin - skin.mean(1, keepdims=True))).sum() < 0      # a ring may go round either way
        normal = -normal if inward else normal
        corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel() + count
        around, up = (columns, 1) if inward else (1, columns)
        two = [corner, corner + around, corner + up, corner + around, corner + columns + 1, corner + up]
        faces.append(np.stack(two, -1).ravel())
        v, u = np.meshgrid(np.linspace(0, 1, rows), np.linspace(0, 1, columns), indexing="ij")
        places.append(skin.reshape(-1, 3))
        normals.append(normal.reshape(-1, 3))
        uvs.append(np.stack([u, v], -1).reshape(-1, 2))
        count += rows * columns
    places = np.concatenate(places) * METRE
    return Mesh.triangles(*(np.concatenate(parts).tolist() if isinstance(parts, list) else parts.tolist()
                            for parts in (places, faces, normals, uvs)))


def closed(stations):
    """Stations with the first and the last of them drawn together, so that the skin has two ends."""
    (first, *first_axes), (last, *last_axes) = stations[0], stations[-1]
    return [(first, *(axis * 0.02 for axis in first_axes)), *stations, (last, *(axis * 0.02 for axis in last_axes))]


def tapered(start, end, front, widths, flat=1.0):
    """A straight piece: from one place to another, as thick at each of its stations as ``widths`` says, and closed at both ends."""
    along = end - start
    across = unit(np.cross(along, front))
    deep = unit(np.cross(across, along))
    return rings(closed([(start + along * at, across * thick, deep * thick * flat) for at, thick in widths]))


def limb(start, joint, end, front, side, widths):
    """A sleeve or a trouser leg, one skin over the joint in it. A station's place is up to 1 before the joint and up to 2 after it.

    The rings turn from the one bone to the other over the joint, and the one on it stands half way between them, so that the skin
    stays whole however far it is bent.
    """
    above, below = joint - start, end - joint
    first, second = unit(above), unit(below)
    across = np.cross(first, front) if abs(first @ front) < abs(first @ side) else side
    stations = []
    for at, thick in widths:
        turned = min(max((at - 0.8) / 0.4, 0.0), 1.0)
        way = unit(first * (1 - turned) + second * turned)
        across = unit(across - way * (across @ way))         # carried on from the ring before, so that the skin does not twist
        place = start + above * at if at <= 1 else joint + below * (at - 1)
        stations.append((place, across * thick, np.cross(across, way) * thick))
    return rings(closed(stations))


# Where the rings of each skin are, and how large: for a limb how far along it and how thick, and for a head also how deep and how
# far forward.
SLEEVE = [
    (-0.14, 20), (0.05, 29), (0.55, 25), (0.86, 23), (1.00, 23), (1.14, 22), (1.45, 20),
    (1.86, 17), (1.95, 18), (1.955, 17),                     # the cuff, whose hem is flat and stands square to the wrist
]
LEG = [(0.0, 36), (0.30, 37), (0.70, 30), (0.88, 27), (1.00, 27), (1.12, 26), (1.35, 26), (1.70, 21), (1.98, 22)]
HAND = [(0.0, 10), (0.40, 11), (0.58, 19), (0.82, 17), (1.0, 8)]
SHOE = [(0.0, 15), (0.12, 18), (0.45, 17), (0.80, 21), (1.0, 11)]
FACE = [
    (-0.20, 17, 17, 0),
    (0.22, 16, 17, 2),
    (0.30, 21, 26, 10),
    (0.46, 27, 33, 7),
    (0.72, 31, 37, 4),
    (0.98, 29, 35, 1),
    (1.16, 18, 22, -1),
    (1.22, 1, 1, -1),
]
RIGHT = RIGHT_SHOULDER, RIGHT_ELBOW, RIGHT_HAND, RIGHT_HIP, RIGHT_KNEE, RIGHT_FOOT
LEFT = LEFT_SHOULDER, LEFT_ELBOW, LEFT_HAND, LEFT_HIP, LEFT_KNEE, LEFT_FOOT


def dressed(places):
    """The skins of the corpse, by what they are of. The front of the chest is what stands square to the shoulders and to the spine;
    a knee bends the way the hips face, and an elbow the other way."""
    p = np.array(places, float)
    shoulders, waist, hips = p[[LEFT_SHOULDER, LEFT_WAIST, LEFT_HIP]] - p[[RIGHT_SHOULDER, RIGHT_WAIST, RIGHT_HIP]]
    high, middle, low = (p[[RIGHT_SHOULDER, RIGHT_WAIST, RIGHT_HIP]] + p[[LEFT_SHOULDER, LEFT_WAIST, LEFT_HIP]]) / 2
    spine, loin = unit(p[NECK] - middle), unit(middle - low)
    chest, belly = unit(np.cross(shoulders, spine)), unit(np.cross(hips, loin))
    wide, narrow, broad = unit(shoulders), unit(waist), unit(hips)
    between = unit(chest + belly)

    def loins(share):
        """A place between the waist, at 0, and the hips, at 1."""
        return middle + (low - middle) * share

    shirt = [rings([
        (p[NECK] + spine * 6, wide * 2, chest * 2),
        (p[NECK] - spine * 2, wide * 24, chest * 22),
        (high + spine * 26, wide * 60, chest * 30),
        (high + spine * 2, wide * 88, chest * 38),
        (high * 0.6 + middle * 0.4, wide * 78, chest * 46),
        (middle, narrow * 63, between * 41),
        (loins(0.12), narrow * 63, between * 41),
        (loins(0.16), narrow * 3, between * 3),
    ], 10)]
    trousers = [rings([
        (loins(0.06), narrow * 3, between * 3),
        (loins(0.08), narrow * 65, between * 43),
        (loins(0.55), broad * 70, belly * 44),
        (low, broad * 74, belly * 44),
        (low - loin * 34, broad * 62, belly * 40),
        (low - loin * 46, broad * 8, belly * 8),
    ], 10)]
    belt = rings([
        (loins(-0.01), narrow * 56, between * 34),
        (loins(0.00), narrow * 68, between * 46),
        (loins(0.15), narrow * 69, between * 47),
        (loins(0.16), narrow * 56, between * 34),
    ], 10)
    skin, leather = [], [belt]
    for shoulder, elbow, hand, hip, knee, foot in (RIGHT, LEFT):
        shirt.append(limb(p[shoulder], p[elbow], p[hand], chest, wide, SLEEVE))
        fore = p[hand] - p[elbow]
        skin.append(tapered(p[hand] - fore * 0.3, p[hand] + unit(fore) * 40, wide, HAND, 0.6))
        trousers.append(limb(p[hip] + loin * 8, p[knee], p[foot], belly, broad, LEG))
        shank = unit(p[foot] - p[knee])
        ahead = unit(np.cross(np.cross(shank, belly), shank))
        sole = p[foot] + shank * 2
        leather.append(tapered(sole - ahead * 26, sole + ahead * 62, shank, SHOE, 0.62))
    neck = p[HEAD] - p[NECK]
    face = unit(np.cross(np.cross(neck, chest), neck))
    ear = unit(np.cross(neck, face))
    head = rings([(p[NECK] + neck * at + face * ahead, ear * across, face * deep) for at, across, deep, ahead in FACE], 12)
    return joined(shirt), joined(trousers), joined(skin), joined(leather), joined([head])


def wardrobe():
    """The pictures that the skins wear: 128 by 128, and a face of as many."""
    y, x = np.mgrid[0:128, 0:128] / 128

    def stuff(color, seed, folds):
        pulled = 0.5 + 0.5 * np.sin(folds * (x + 0.35 * np.sin(5 * y)) + 7 * grown(128, 5, seed))
        return pixels(np.array(color) * (0.78 + 0.16 * pulled + 0.16 * grown(128, 30, seed + 1))[..., None])

    def worn(picture, rough):
        return material(color_texture=texture(picture, 128, 128), roughness=rough, specular=0.3)

    return (
        worn(stuff(SHIRT, 31, 24), 0.9),
        worn(stuff(TROUSERS, 33, 18), 0.9),
        worn(stuff(SKIN, 35, 6), 0.6),
        worn(stuff(SHOES, 37, 8), 0.35),
        worn(portrait(x, y), 0.6),
    )


# What is painted on the face, one over another: how much of it, how far from the middle and how high, how wide and how tall, and in
# what colour. What is not in the middle is there on both sides.
PAINT = [
    (0.35, 0.0, 0.400, 0.240, 0.100, (0.42, 0.33, 0.28)),    # he has not shaved
    (0.55, 0.135, 0.620, 0.085, 0.035, (0.36, 0.24, 0.19)),  # the hollow of the eye, its white, its iris and the brow
    (0.95, 0.130, 0.615, 0.045, 0.014, (0.86, 0.84, 0.80)),
    (1.00, 0.130, 0.615, 0.018, 0.014, (0.07, 0.06, 0.06)),
    (0.90, 0.135, 0.662, 0.075, 0.012, (0.16, 0.10, 0.07)),
    (0.50, 0.0, 0.520, 0.045, 0.020, (0.44, 0.28, 0.22)),    # under the nose, and the mouth
    (0.80, 0.0, 0.452, 0.075, 0.009, (0.38, 0.19, 0.17)),
]


def portrait(x, y):
    """The head, laid round from one ear. Its front is a quarter of the way."""
    across = (x - 0.25) * 2.1
    color = np.array(SKIN) * (0.94 + 0.12 * grown(128, 14, 41))[..., None]
    for much, aside, high, wide, tall, tint in PAINT:
        for side in {aside, -aside}:
            spot = np.exp(-((((across - side) / wide) ** 2 + ((y - high) / tall) ** 2) ** 2))[..., None] * much
            color = color * (1 - spot) + np.array(tint) * spot
    line = np.where(np.abs(across) < 0.30, 0.755, 0.50) + 0.02 * grown(128, 30, 43)
    hair = np.array([0.15, 0.10, 0.07]) * (0.7 + 0.8 * grown(128, 30, 44))[..., None]
    return pixels(np.where((y > line)[..., None], hair, color))


# What bends.

def hung(cloth, across=5):
    """The cloth as a sheet, lit by how it lies."""
    places = np.array(cloth.now).reshape(-1, across, 3)
    normals = np.cross(np.gradient(places, axis=1), np.gradient(places, axis=0))
    normals = -normals / np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-9)
    return Mesh.grid((places * METRE).tolist(), normals.tolist())


def towel():
    y, x = np.mgrid[0:64, 0:64] / 64
    color = np.array([0.80, 0.78, 0.70]) * (0.86 + 0.18 * grown(64, 20, 51))[..., None]
    from_end = np.minimum(y, 1 - y)                          # two bands at either end, a broad one and a narrow
    band = (np.abs(from_end - 0.20) < 0.045) | (np.abs(from_end - 0.32) < 0.018)
    woven = pixels(np.where(band[..., None], (0.24, 0.35, 0.46), color))
    return material(color_texture=texture(woven, 64, 64), roughness=1, double_sided=True)


def leaves(plant, number):
    """Every particle over the root bears a leaf, of two pieces bent at the middle: away from the stem, and up, the lower ones less."""
    places = np.array(plant.now)
    stem = places.reshape(-1, 3, 3).mean(1)
    mesh, uvs, faces = [], [], []
    for index, place in enumerate(places[3:], 3):
        row, corner = divmod(index, 3)
        chance = random((number, index), 0, 1, seed="leaf")
        up = unit(stem[row] - stem[row - 1])
        away = place - stem[row]
        out = unit(unit(away) + (chance - 0.5) * 1.1 * unit(np.cross(up, away)))
        long, wide = 62 + 34 * chance, 15 + 7 * chance
        side = unit(np.cross(out, up)) * wide
        bend = place + out * long * 0.50 + up * long * (0.20 + 0.13 * row)
        tip = bend + out * long * 0.58 + up * long * (0.12 * row - 0.36)
        begin = len(mesh)
        mesh += [stem[row] - side * 0.5, stem[row] + side * 0.5, bend - side, bend + side, tip - side, tip + side]
        uvs += [(0, 1), (1, 1), (0, 0.5), (1, 0.5), (0, 0), (1, 0)]
        faces += [begin + step for step in (0, 1, 2, 1, 3, 2, 2, 3, 4, 3, 5, 4)]
    return Mesh.triangles((np.array(mesh) * METRE).tolist(), faces, uvs=uvs)


def leaf():
    """A leaf as such a game had it: a picture on a rectangle, cut out where it says there is nothing."""
    y, x = np.mgrid[0:128, 0:64] / 128
    x = 2 * x
    half = 0.47 * np.sin(np.pi * y ** 0.75) ** 0.8 + 0.05
    off = np.abs(x - 0.5)
    ribs = 0.5 + 0.5 * np.cos((y * 9 + off * 5) * 2 * np.pi)
    shade = (0.72 + 0.34 * ribs + 0.30 * (off < 0.035)) * (0.8 + 0.4 * grown(128, 9, 61)[:, :64])
    cut = pixels(np.dstack([np.array([0.24, 0.40, 0.17]) * shade[..., None], (off < half).astype(float)]))
    return material(color_texture=texture(cut, 64, 128), alpha_mode="mask", roughness=0.55, double_sided=True,
                    diffuse_transmission=0.25)
