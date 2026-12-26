"""The room and what is in it, as a game of the year 2000 would send it to be drawn: few triangles, and one small picture on each.

A corpse is its particles and no more, so what is seen of it is worked out from them anew in every frame: which way a part points
is one difference, which way its front faces is a cross product, and a skin of rings is laid round it by the two.
"""

import numpy as np

from sigil import Image
from sigil.motion import random
from sigil.world import Mesh, cuboid, cylinder, group, lumens, material, model, point_light, rect_light, texture

from .solver import (HEAD, RIGHT_ELBOW, RIGHT_FOOT, RIGHT_HAND, RIGHT_HIP, RIGHT_KNEE, RIGHT_SHOULDER, RIGHT_WAIST, NECK, RIDGE, LEFT_ELBOW, LEFT_FOOT, LEFT_HAND,
                     LEFT_HIP, LEFT_KNEE, LEFT_SHOULDER, LEFT_WAIST, SIDE)

METRE = 0.0036                                               # of a unit: the figure is 486 of them and stands 1.75 m
SHIRT, TROUSERS, SKIN, SHOES = (0.60, 0.66, 0.70), (0.47, 0.44, 0.41), (0.72, 0.55, 0.45), (0.33, 0.22, 0.15)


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
    """An array of colours, 0 to 1, as a picture."""
    rows, columns, parts = colors.shape
    solid = np.ones((rows, columns, 4))
    solid[..., :parts] = colors
    return Image.from_rgba8(columns, rows, (np.clip(solid, 0, 1) * 255).astype(np.uint8).tobytes())


def tiled(across, down, one, other, seed, size=512, joint=2, dirt=0.35, foot=0.0):
    """Tiles of a hundred units, no two of one colour, dirty where the mop does not reach."""
    y, x = np.mgrid[0:size, 0:size] / size
    column, row = (x * across).astype(int), (y * down).astype(int)
    chance = np.random.default_rng(seed).random((down, across))
    colors = np.where(((column + row) % 2 == 0)[..., None], one, other) * (0.93 + 0.14 * chance[row, column])[..., None]
    seam = np.minimum(np.minimum(x * across % 1, 1 - x * across % 1) * size / across, np.minimum(y * down % 1, 1 - y * down % 1) * size / down)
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
    concrete = np.where((np.abs(y - 0.5) < 0.05)[..., None], np.where(warned, (0.72, 0.58, 0.14), (0.12, 0.12, 0.11)) * (0.7 + 0.4 * grown(size, 30, 5))[..., None], concrete)
    return floor, pixels(wall), pixels(concrete)


def sheet(corners, columns=1, rows=1):
    """A flat piece of the room, by its corners from the top left round."""
    a, b, c, d = (np.array(corner, float) for corner in corners)
    return Mesh.grid([[metres((a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v) for u in np.linspace(0, 1, columns + 1)] for v in np.linspace(0, 1, rows + 1)])


def room():
    """The inside of the cube, its bump, and what hangs in it. The wall that the eye looks through is left out."""
    floor, wall, concrete = surfaces()
    of = lambda picture, **more: material(color_texture=picture, roughness=0.75, specular=0.4, **more)
    (left, _), (top, high), (right, _) = RIDGE
    walls = of(wall)
    parts = [
        model(sheet([(0, 0, 0), (SIDE, 0, 0), (SIDE, 0, SIDE), (0, 0, SIDE)]), material=of(floor)),
        model(sheet([(0, SIDE, 0), (SIDE, SIDE, 0), (SIDE, 0, 0), (0, 0, 0)]), material=walls),
        model(sheet([(0, SIDE, SIDE), (0, SIDE, 0), (0, 0, 0), (0, 0, SIDE)]), material=walls),
        model(sheet([(SIDE, SIDE, 0), (SIDE, SIDE, SIDE), (SIDE, 0, SIDE), (SIDE, 0, 0)]), material=walls),
    ]
    slopes = [[(left, 0, 0), (top, high, 0), (right, 0, 0)], [(left, 0, SIDE), (top, high, SIDE), (right, 0, SIDE)]]
    places = [metres(point) for point in (slopes[0][0], slopes[1][0], slopes[1][1], slopes[0][1], slopes[0][1], slopes[1][1], slopes[1][2], slopes[0][2])]
    parts.append(model(Mesh.triangles(places, [0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7], uvs=[(0, 0), (1, 0), (1, 0.5), (0, 0.5), (0, 0.5), (1, 0.5), (1, 1), (0, 1)]), material=of(concrete)))
    parts.append(model(Mesh.triangles([metres(point) for point in slopes[1]], [0, 2, 1], uvs=[(0, 0.45), (0.3, 0.45), (0.15, 0.1)]), material=of(concrete)))
    parts.append(cuboid(1.0 * SIDE * METRE, 0.02, 1.3 * SIDE * METRE, position=metres((500, SIDE + 3, 650)), material=material("#77715f", roughness=1)))
    iron = material("#5d655f", roughness=0.5, metallic=0.4)
    pipe = lambda at, long, thick, **more: cylinder(thick * METRE, long * METRE, position=metres(at), material=iron, **more)
    parts += [pipe((500, 716, 300), SIDE, 7, rotation=(0, 0, np.pi / 2)), pipe((955, 500, 26), SIDE, 11), pipe((925, 500, 22), SIDE, 6)]
    parts += [cuboid(40 * METRE, 14 * METRE, 26 * METRE, position=metres((at, high, 26)), material=iron) for at, high in ((942, 240), (942, 640))]
    parts.append(cuboid(24 * METRE, 26 * METRE, 24 * METRE, position=metres((776, 710, 300)), material=iron))
    # The bed that the plants stand in is a hole in the tiles.
    earth = pixels(np.array([0.23, 0.17, 0.12]) * (0.4 + 1.1 * grown(64, 24, 21))[..., None])
    parts.append(model(sheet([(660, 1.5, 200), (960, 1.5, 200), (960, 1.5, 480), (660, 1.5, 480)]), material=material(color_texture=earth, roughness=1)))
    parts += [cuboid(wide * METRE, 9 * METRE, deep * METRE, position=metres((x, 2, z)), material=material("#8b8a7c", roughness=0.8))
              for x, z, wide, deep in ((810, 200, 312, 10), (810, 480, 312, 10), (660, 340, 10, 280), (960, 340, 10, 280))]
    return group(*parts)


def lights(flash):
    """One lamp under the ceiling, and the bomb, which lights the room for as long as it lasts."""
    lamp = rect_light(metres((430, 985, 640)), metres((430, 0, 560)), width=1.1, height=0.35, intensity=lumens(4300, 3.0, width=1.1, height=0.35), color="#fff1d2", shadows=True)
    return [lamp, point_light(metres((180, 45, 560)), intensity=flash, color="#ffb066")]


# The skin of the corpse.

def rings(stations, sides=8):
    """A skin round some stations: at each a middle, and the half axes of the ring there."""
    turn = np.linspace(0, 2 * np.pi, sides + 1)
    return np.array([middle + np.outer(np.cos(turn), across) + np.outer(np.sin(turn), deep) for middle, across, deep in stations])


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
        faces.append(np.stack([corner, corner + around, corner + up, corner + around, corner + columns + 1, corner + up], -1).ravel())
        v, u = np.meshgrid(np.linspace(0, 1, rows), np.linspace(0, 1, columns), indexing="ij")
        places.append(skin.reshape(-1, 3))
        normals.append(normal.reshape(-1, 3))
        uvs.append(np.stack([u, v], -1).reshape(-1, 2))
        count += rows * columns
    return Mesh.triangles((np.concatenate(places) * METRE).tolist(), np.concatenate(faces).tolist(), np.concatenate(normals).tolist(), np.concatenate(uvs).tolist())


def tapered(start, end, front, widths, flat=1.0):
    """A limb: from one particle to the next, as thick at each of its stations as ``widths`` says, and closed at both ends."""
    along = end - start
    across = unit(np.cross(along, front))
    deep = unit(np.cross(across, along))
    stations = [(start + along * at, across * thick, deep * thick * flat) for at, thick in widths]
    first, last = stations[0], stations[-1]
    return rings([(first[0], first[1] * 0.02, first[2] * 0.02), *stations, (last[0], last[1] * 0.02, last[2] * 0.02)])


def dressed(places):
    """The skins of the corpse, by what they are of. The front of the chest is what stands square to the shoulders and to the spine;
    a knee bends the way the hips face, and an elbow the other way."""
    p = np.array(places, float)
    shoulders, waist, hips = (p[a] - p[b] for a, b in ((LEFT_SHOULDER, RIGHT_SHOULDER), (LEFT_WAIST, RIGHT_WAIST), (LEFT_HIP, RIGHT_HIP)))
    high, middle, low = ((p[a] + p[b]) / 2 for a, b in ((RIGHT_SHOULDER, LEFT_SHOULDER), (RIGHT_WAIST, LEFT_WAIST), (RIGHT_HIP, LEFT_HIP)))
    spine, loin = unit(p[NECK] - middle), unit(middle - low)
    chest, belly = unit(np.cross(shoulders, spine)), unit(np.cross(hips, loin))
    wide, narrow, broad = unit(shoulders), unit(waist), unit(hips)
    between = unit(chest + belly)
    shirt = [rings([
        (p[NECK] + spine * 6, wide * 2, chest * 2), (p[NECK] - spine * 2, wide * 24, chest * 22), (high + spine * 26, wide * 60, chest * 30), (high + spine * 2, wide * 88, chest * 38),
        (high * 0.6 + middle * 0.4, wide * 78, chest * 46), (middle, narrow * 63, between * 41), (middle * 0.45 + low * 0.55, broad * 67, belly * 42), (middle * 0.4 + low * 0.6, broad * 3, belly * 3)], 10)]
    trousers = [rings([(middle * 0.5 + low * 0.5, broad * 3, belly * 3), (middle * 0.48 + low * 0.52, broad * 65, belly * 40), (low, broad * 74, belly * 44), (low - loin * 34, broad * 62, belly * 40), (low - loin * 46, broad * 8, belly * 8)], 10)]
    skin, shoes = [], []
    for shoulder, elbow, hand, hip, knee, foot, side in ((RIGHT_SHOULDER, RIGHT_ELBOW, RIGHT_HAND, RIGHT_HIP, RIGHT_KNEE, RIGHT_FOOT, 1), (LEFT_SHOULDER, LEFT_ELBOW, LEFT_HAND, LEFT_HIP, LEFT_KNEE, LEFT_FOOT, -1)):
        shirt.append(tapered(p[shoulder], p[elbow], chest, [(-0.14, 20), (0.05, 29), (0.55, 24), (1.06, 21)]))
        shirt.append(tapered(p[elbow], p[hand], chest, [(-0.12, 19), (0.15, 21), (0.80, 16), (0.84, 17)]))
        fore = p[hand] - p[elbow]
        skin.append(tapered(p[hand] - fore * 0.2, p[hand] + unit(fore) * 40, wide * side, [(0.0, 11), (0.30, 11), (0.52, 19), (0.80, 17), (1.0, 8)], 0.55))
        trousers.append(tapered(p[hip] + loin * 8, p[knee], belly, [(0.0, 36), (0.30, 37), (0.75, 28), (1.06, 25)]))
        trousers.append(tapered(p[knee], p[foot], belly, [(-0.10, 24), (0.20, 26), (0.70, 20), (0.98, 21)]))
        shank = unit(p[foot] - p[knee])
        ahead = unit(np.cross(np.cross(shank, belly), shank))
        sole = p[foot] + shank * 2
        shoes.append(tapered(sole - ahead * 26, sole + ahead * 62, shank, [(0.0, 15), (0.12, 18), (0.45, 17), (0.80, 21), (1.0, 11)], 0.62))
    neck = p[HEAD] - p[NECK]
    face = unit(np.cross(np.cross(neck, chest), neck))
    ear = unit(np.cross(neck, face))
    head = rings([(p[NECK] + neck * at + face * ahead, ear * wide_, face * deep) for at, wide_, deep, ahead in (
        (-0.2, 17, 17, 0), (0.22, 16, 17, 2), (0.30, 21, 26, 10), (0.46, 27, 33, 7), (0.72, 31, 37, 4), (0.98, 29, 35, 1), (1.16, 18, 22, -1), (1.22, 1, 1, -1))], 12)
    return joined(shirt), joined(trousers), joined(skin), joined(shoes), joined([head])


def wardrobe():
    """The pictures that the skins wear: 128 by 128, and a face of as many."""
    def stuff(color, seed, folds):
        y, x = np.mgrid[0:128, 0:128] / 128
        pulled = 0.5 + 0.5 * np.sin(folds * (x + 0.35 * np.sin(5 * y)) + 7 * grown(128, 5, seed))
        return pixels(np.array(color) * (0.78 + 0.16 * pulled + 0.16 * grown(128, 30, seed + 1))[..., None])

    # The head has its picture laid round from one ear; its front is a quarter of the way.
    y, x = np.mgrid[0:128, 0:128] / 128
    across, down = (x - 0.25) * 2.1, y
    color = np.array(SKIN) * (0.94 + 0.12 * grown(128, 14, 41))[..., None]
    spot = lambda at, high, wide, tall: np.exp(-(((across - at) / wide) ** 2 + ((down - high) / tall) ** 2) ** 2)
    shade = lambda color, spot, tint: color * (1 - spot[..., None]) + np.array(tint) * spot[..., None]
    color = shade(color, 0.35 * spot(0, 0.40, 0.24, 0.10), (0.42, 0.33, 0.28))                    # he has not shaved
    for side in (-1, 1):
        color = shade(color, 0.55 * spot(side * 0.135, 0.62, 0.085, 0.035), (0.36, 0.24, 0.19))
        color = shade(color, 0.95 * spot(side * 0.13, 0.615, 0.045, 0.014), (0.86, 0.84, 0.80))
        color = shade(color, spot(side * 0.13, 0.615, 0.018, 0.014), (0.07, 0.06, 0.06))
        color = shade(color, 0.9 * spot(side * 0.135, 0.662, 0.075, 0.012), (0.16, 0.10, 0.07))
    color = shade(color, 0.5 * spot(0, 0.52, 0.045, 0.02), (0.44, 0.28, 0.22))
    color = shade(color, 0.8 * spot(0, 0.452, 0.075, 0.009), (0.38, 0.19, 0.17))
    line = np.where(np.abs(across) < 0.30, 0.755, 0.50) + 0.02 * grown(128, 30, 43)
    hair = (down > line)[..., None]
    color = np.where(hair, np.array([0.15, 0.10, 0.07]) * (0.7 + 0.8 * grown(128, 30, 44))[..., None], color)
    cloth = lambda picture, rough=0.9: material(color_texture=texture(picture, 128, 128), roughness=rough, specular=0.3)
    return cloth(stuff(SHIRT, 31, 24)), cloth(stuff(TROUSERS, 33, 18)), cloth(stuff(SKIN, 35, 6), 0.6), cloth(stuff(SHOES, 37, 8), 0.35), cloth(pixels(color), 0.6)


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
    band = (np.abs(y - 0.80) < 0.045) | (np.abs(y - 0.68) < 0.018) | (np.abs(y - 0.20) < 0.045) | (np.abs(y - 0.32) < 0.018)
    return material(color_texture=texture(pixels(np.where(band[..., None], (0.24, 0.35, 0.46), color)), 64, 64), roughness=1, double_sided=True)


def leaves(plant, number):
    """Every particle over the root bears a leaf, of two pieces bent at the middle: away from the stem, and up, the lower ones less."""
    places = np.array(plant.now)
    stem = places.reshape(-1, 3, 3).mean(1)
    mesh, uvs, faces = [], [], []
    for index, place in enumerate(places[3:], 3):
        row, corner = divmod(index, 3)
        chance = random((number, index), 0, 1, seed="leaf")
        up = unit(stem[row] - stem[row - 1])
        out = unit(unit(place - stem[row]) + (chance - 0.5) * 1.1 * unit(np.cross(up, place - stem[row])))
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
    color = np.array([0.24, 0.40, 0.17]) * (0.72 + 0.34 * ribs + 0.30 * (off < 0.035))[..., None] * (0.8 + 0.4 * grown(128, 9, 61)[:, :64])[..., None]
    return material(color_texture=texture(pixels(np.dstack([color, (off < half).astype(float)])), 64, 128), alpha_mode="mask", roughness=0.55, double_sided=True, diffuse_transmission=0.25)
