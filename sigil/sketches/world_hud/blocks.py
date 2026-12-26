"""Blocks made into a body: the bare faces, joined into rectangles, with their colours in a texture."""

import numpy as np

from sigil import io
from sigil.world import Mesh, material, model

from .amounts import ROUND, chance, colour, light_of, shown_as

HAZE = "#b3a0ae"
LINEAR = 1 / 998  # what the light a surface gives is multiplied by to be read as its colour, at the scene's exposure


def built(cells, filled, color, texels, corner=(0, 0, 0), size=1.0, air=None, shine=1.0):
    """Blocks as one body, how many of their faces are bare, and how many rectangles those were joined into.

    ``filled`` is every cell that hides what is behind it, a cell wider all round. The colour of each block, and the dark
    where a face meets others, are in a texture with ``texels`` along a block, since the corners of a ``Mesh`` have no colours of
    their own. ``air`` tells how much haze lies before a place; a scene has no haze, so it is in the texture as light given off.
    """
    lists, faces = [], 0
    for axis, way in (0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1):
        beyond = np.roll(filled, -way, axis)[1:-1, 1:-1, 1:-1]
        bare = np.moveaxis(cells & ~beyond, axis, 0)
        plane, row, column = places = np.nonzero(bare)
        if not len(plane):
            continue
        faces += len(plane)
        number = np.zeros(bare.shape, np.int32)
        number[places] = np.arange(len(plane))
        # How many of the three blocks round each corner of a face, on its open side, shut out the sky there.
        open_side = np.moveaxis(filled, axis, 0)
        beside = {(down, right): open_side[plane + 1 + way, row + 1 + down, column + 1 + right].astype(np.int8) for down, right in ROUND}
        shut = np.stack([beside[down, 0] + beside[0, right] + np.maximum(beside[down, right], beside[down, 0] & beside[0, right])
                         for down in (-1, 1) for right in (-1, 1)])
        # Faces in a line are one run, and runs of one place and length under each other one rectangle.
        first = np.flatnonzero(np.r_[True, (np.diff(plane) != 0) | (np.diff(row) != 0) | (np.diff(column) != 1)])
        length = np.diff(np.r_[first, len(plane)])
        runs = np.stack([plane[first], column[first], length, row[first]])
        runs = runs[:, np.lexsort(runs[::-1])]
        top = np.flatnonzero(np.r_[True, (np.diff(runs[:3]) != 0).any(0) | (np.diff(runs[3]) != 1)])
        tall = np.diff(np.r_[top, runs.shape[1]])
        plane, column, wide, row = runs[:, top]
        lists.append((axis, way, plane, row, column, tall, wide, number, shut, np.moveaxis(color, axis, 0)[places], places))

    # The rectangles are laid into the texture in shelves, the tallest first.
    tall, wide = (np.concatenate([one[place] for one in lists]) * texels for place in (5, 6))
    breadth = max(int((tall * wide).sum()**0.5 * 1.05), int(wide.max()), 64)
    left, top = np.empty(len(tall), int), np.empty(len(tall), int)
    x = y = shelf = 0
    for index in np.argsort(-tall, kind="stable").tolist():
        if x + wide[index] > breadth:
            x, y, shelf = 0, y + shelf, 0
        shelf = max(shelf, int(tall[index]))
        left[index], top[index] = x, y
        x += int(wide[index])
    sheet, glow = np.zeros((y + shelf, breadth, 3), np.float32), np.zeros((y + shelf, breadth), np.float32)
    lined = np.full(sheet.shape, colour("#18303a"), np.float32)

    points, normals, coordinates, done = [], [], [], 0
    for axis, way, plane, row, column, tall, wide, number, shut, colors, places in lists:
        x, y, count = left[done:done + len(plane)], top[done:done + len(plane)], tall * wide * texels**2
        done += len(plane)
        which = np.repeat(np.arange(len(plane)), count)
        step = np.arange(count.sum()) - np.repeat(count.cumsum() - count, count)
        down, right = np.divmod(step, wide[which] * texels)
        face = number[plane[which], row[which] + down // texels, column[which] + right // texels]
        below, across = (down % texels + 0.5) / texels, (right % texels + 0.5) / texels
        dark = ((shut[0, face] * (1 - across) + shut[1, face] * across) * (1 - below) + (shut[2, face] * (1 - across) + shut[3, face] * across) * below)
        at = y[which] + down, x[which] + right
        sheet[at] = colors[face] * (1 - 0.20 * dark[:, None])
        lined[at] = np.where(((down == 0) | (right == 0))[:, None], colour("#8fe0e6"), lined[at] * (0.7 + 0.6 * chance(which, axis)[:, None]))
        if air is not None:
            where = np.stack(places)
            spot = np.insert(where[1:], axis, where[0], 0) + 0.5
            glow[at] = air(*(spot * size + np.array(corner)[:, None]))[face]
        turn = -1 if (way > 0) == (axis == 1) else 1  # so that the corners go round the face the same way seen from outside
        for under, beyond in ((0, 0), (1, 0), (1, 1), (0, 1))[::turn]:
            spot = np.stack([row + under * tall, column + beyond * wide], 1).astype(float)
            points.append(np.insert(spot, axis, plane + (way > 0), 1))
            coordinates.append(np.column_stack([(x + (wide * texels - 0.5 if beyond else 0.5)) / breadth,
                                                (y + (tall * texels - 0.5 if under else 0.5)) / len(sheet)]))
        normals.append(np.repeat(np.eye(3)[[axis]] * way, 4 * len(plane), 0))

    # Each side gave four lists of corners; a rectangle is one of each.
    corners = np.concatenate([np.stack(points[start:start + 4], 1).reshape(-1, 3) for start in range(0, len(points), 4)])
    uvs = np.concatenate([np.stack(coordinates[start:start + 4], 1).reshape(-1, 2) for start in range(0, len(coordinates), 4)])
    indices = (np.arange(done)[:, None] * 4 + (0, 1, 2, 0, 2, 3)).ravel()
    mesh = Mesh.triangles((corners * size + corner).tolist(), indices.tolist(), np.concatenate(normals).tolist(), uvs.tolist())
    haze = {}
    if air is not None and glow.max() > 0.01:
        sheet = shown_as(light_of(sheet) * (1 - glow[..., None]))
        haze = dict(emissive_texture=io.image(shown_as(light_of(colour(HAZE)) * glow[..., None])), emissive_strength=LINEAR)
    drawn = io.image(np.clip(sheet, 0, 1))
    body = model(mesh, material=material(color_texture=drawn, roughness=shine, specular=0 if shine == 1 else 1, **haze))
    return body, (drawn, io.image(lined)), faces, done
