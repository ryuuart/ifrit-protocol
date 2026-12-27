"""A milliner's head: a face as plain as a mannequin's, with the planes that a light is judged on.

It is carved from a field, a number at every place that is under 0 inside. Each
part is a ball, a rod or an egg of its own, and each is run into the rest as
softly as it is told, so a nose goes over into a cheek with no seam. The skin is
where the field is 0. Its lengths are centimetres, from the middle of the head:
x to a side, y up, z out of the face. One half is carved, and the other is its
mirror image.
"""

from functools import cache

import numpy as np

from sigil.world import Mesh

EYE = (3.15, 0.05, 6.75), 1.3                   # the middle of an eyeball, and how large it is
FOOT = -20.5                                    # how low the bust is cut
FINE, COARSE = 0.1, 0.3                         # how finely the face is carved, and the rest


def ball(at, middle, radius):
    return np.sqrt(sum((part - to) ** 2 for part, to in zip(at, middle))) - radius


def egg(at, middle, radii, tilt=0.0):
    """An ellipsoid, leaned by ``tilt`` about the line of sight."""
    x, y, z = (part - to for part, to in zip(at, middle))
    x, y = x * np.cos(tilt) + y * np.sin(tilt), y * np.cos(tilt) - x * np.sin(tilt)
    near = np.sqrt(sum((part / radius) ** 2 for part, radius in zip((x, y, z), radii)))
    steep = np.sqrt(sum((part / radius ** 2) ** 2 for part, radius in zip((x, y, z), radii)))
    return near * (near - 1) / np.maximum(steep, 1e-9)


def rod(at, start, end, first, last):
    """A rod from one place to another, as thick at each as is said."""
    way = np.subtract(end, start)
    away = [part - to for part, to in zip(at, start)]
    along = np.clip(sum(part * step for part, step in zip(away, way)) / (way @ way), 0, 1)
    return np.sqrt(sum((part - along * step) ** 2 for part, step in zip(away, way))) - (first + (last - first) * along)


def joined(one, other, soft):
    share = np.clip(0.5 + 0.5 * (other - one) / soft, 0, 1)
    return other + (one - other) * share - soft * share * (1 - share)


def cut(one, away, soft):
    return -joined(-one, away, soft)


def field(x, y, z):
    x = np.abs(x)
    at = x, y, z
    past = np.sqrt(x * x + 0.25), y, z          # for a pair of parts that meet in the middle, so that they leave no crease there
    skin = egg(at, (0, 3.0, -1.4), (7.5, 8.5, 9.3))
    skin = joined(skin, egg(at, (0, -2.9, 1.7), (6.3, 8.0, 6.9)), 3.0)
    skin = joined(skin, rod(past, (4.7, -5.4, 0.2), (1.2, -9.4, 5.7), 1.5, 1.3), 3.0)        # the jaw
    skin = joined(skin, egg(at, (0, -9.5, 6.7), (2.1, 1.6, 1.7)), 1.8)                      # the chin
    skin = joined(skin, egg(at, (0, 5.0, 3.6), (5.6, 4.4, 4.0)), 3.5)                       # the forehead
    skin = joined(skin, rod(past, (1.0, 2.05, 7.5), (5.1, 1.8, 5.3), 0.7, 0.6), 1.7)         # the brow
    skin = joined(skin, egg(at, (4.1, -2.5, 5.1), (2.4, 1.7, 2.0), -0.35), 3.0)             # the cheekbone
    skin = cut(skin, egg(at, (3.2, -0.05, 9.1), (2.0, 1.25, 2.3)), 1.3)                     # the socket
    skin = joined(skin, egg(at, (0, -6.5, 6.8), (2.7, 2.1, 1.7)), 1.6)                      # what the lips lie on
    skin = joined(skin, rod(at, (0, 1.5, 7.75), (0, -3.0, 10.15), 0.62, 0.8), 1.1)          # the nose
    skin = joined(skin, ball(at, (0, -3.35, 10.05), 0.92), 0.6)
    skin = joined(skin, egg(at, (1.25, -3.65, 9.0), (0.72, 0.72, 1.05)), 0.5)
    skin = cut(skin, egg(at, (0.62, -4.4, 9.55), (0.36, 0.42, 0.6)), 0.3)
    skin = joined(skin, egg(past, (0.85, -6.0, 8.05), (1.5, 0.5, 0.75), -0.16), 0.5)          # the lips
    skin = joined(skin, egg(at, (0, -7.15, 7.95), (1.75, 0.62, 0.85)), 0.5)
    skin = cut(skin, egg(at, (0, -6.6 + 0.02 * x * x, 9.1), (2.3, 0.2, 1.0)), 0.6)
    (across, up, out), size = EYE
    lid = ball(at, EYE[0], size + 0.15)
    wide = np.clip(1 - ((x - across) / 1.36) ** 2, -1, 1)
    slot = np.maximum(y - up - 0.05 - 0.56 * wide, up - 0.05 - 0.44 * wide - y)
    lid = cut(lid, np.maximum(slot, out - z), 0.16)
    skin = joined(skin, lid, 0.35)
    skin = np.maximum(skin, -np.maximum(np.maximum(slot, out + 0.4 - z), ball(at, EYE[0], size + 0.6)))
    ear = egg(at, (7.45, -1.3, -1.6), (0.75, 3.0, 1.75), -0.12)
    ear = cut(ear, egg(at, (8.3, -0.8, -1.2), (0.7, 1.7, 0.85), -0.12), 0.5)
    skin = joined(skin, ear, 0.6)
    round_ = np.hypot(x, (z + 2.6) * 0.95)
    low = np.clip((-11.5 - y) / 9, 0, 1)
    neck = round_ - (5.1 + 3.3 * low ** 2 * (3 - 2 * low) - 1.0 * np.clip((y + 8) / 8, 0, 1))
    neck = np.maximum(neck * 0.8, y + 3)
    skin = joined(skin, neck, 1.8)
    return cut(skin, y - FOOT, 0.7)


def carved(field, across, up, out):
    """The skin of a field, the same on both sides of x = 0: a point in every cell of a lattice that it goes through, moved onto it,
    and a face for each edge of the lattice that it cuts. ``across``, ``up`` and ``out`` are where the lattice has its lines."""
    half = field(*np.meshgrid(across, up, out, indexing="ij", sparse=True))
    values = np.concatenate([half[:0:-1], half])
    axes = [np.concatenate([-across[:0:-1], across]), up, out]
    inside = values < 0
    corners = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    sizes = [size - 1 for size in values.shape]

    def corner(of, at):
        return of[tuple(slice(start, start + size) for start, size in zip(at, sizes))]

    count = sum(corner(inside, at).astype(np.int8) for at in corners)
    cubes = np.argwhere((count > 0) & (count < 8))
    number = np.full(sizes, -1, np.int32)
    number[tuple(cubes.T)] = np.arange(len(cubes))
    total, crossed = np.zeros((len(cubes), 3)), np.zeros(len(cubes))
    for at in corners:
        for axis in range(3):
            if at[axis]:
                continue
            start, end = np.array(at), np.array(at)
            end[axis] = 1
            one, other = (values[tuple((cubes + to).T)] for to in (start, end))
            through = (one < 0) != (other < 0)
            share = np.where(through, one / np.where(through, one - other, 1), 0)
            place = start + share[:, None] * (end - start)
            total += place * through[:, None]
            crossed += through
    places = cubes + total / crossed[:, None]
    points = np.stack([np.interp(places[:, axis], np.arange(len(lines)), lines) for axis, lines in enumerate(axes)], 1)

    def slope(points):
        near = 0.02
        return np.stack([field(*(points + near * way).T) - field(*(points - near * way).T) for way in np.eye(3)], 1) / (2 * near)

    for _ in range(3):
        way = slope(points)
        points -= np.clip(field(*points.T), -COARSE, COARSE)[:, None] * way / np.maximum((way ** 2).sum(1), 0.2)[:, None]
    way = slope(points)
    normals = way / np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]

    faces = []
    for axis in range(3):
        side, up = (axis + 1) % 3, (axis + 2) % 3
        one = inside[tuple(slice(None, -1) if each == axis else slice(1, -1) for each in range(3))]
        other = inside[tuple(slice(1, None) if each == axis else slice(1, -1) for each in range(3))]
        for goes_in, turned in ((one & ~other, False), (~one & other, True)):
            at = np.argwhere(goes_in)
            at[:, side] += 1
            at[:, up] += 1
            back = np.eye(3, dtype=int)
            around = [at - back[side] - back[up], at - back[up], at, at - back[side]]
            a, b, c, d = (number[tuple(each.T)] for each in (around[::-1] if turned else around))
            faces += [np.stack([a, b, c], 1), np.stack([a, c, d], 1)]
    return points, normals, np.concatenate(faces)


def lines(*parts) -> np.ndarray:
    """Places along an axis, from each of ``parts`` to the next as far apart as it says."""
    return np.concatenate([np.arange(start, end - step / 2, step) for (start, step), (end, _) in zip(parts, parts[1:])])


@cache
def head() -> Mesh:
    """The bust in metres, on y = 0, looking along z."""
    points, normals, faces = carved(
        field, lines((0, FINE), (5.4, COARSE), (9.6, 0)), lines((FOOT - 0.5, COARSE), (-8.6, FINE), (2.6, COARSE), (12.4, 0)),
        lines((-11.8, COARSE), (3.6, FINE), (11.8, 0)))
    points = (points - (0, FOOT, 0)) / 100
    return Mesh.triangles(points.tolist(), faces.ravel().tolist(), normals.tolist())
