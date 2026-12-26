"""Surfaces through rows of places: how they are lit by the way they lie, and folds that cloth is drawn into."""

from math import tau

import numpy as np

from sigil.world import Mesh


def faced(places, closed=False):
    """Which way a surface faces at each of its places. A ``closed`` one ends in the column that it begins with."""
    places = np.asarray(places, float)
    if closed:
        ring = np.concatenate([places[:, -2:-1], places, places[:, 1:2]], 1)
        across = (ring[:, 2:] - ring[:, :-2]) / 2
    else:
        across = np.gradient(places, axis=1)
    normals = np.cross(np.gradient(places, axis=0), across)
    return normals / np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-12)


def net(places, closed=False, kept=None):
    """A surface through rows of places, or as much of it as has a number over none in ``kept``."""
    places = np.asarray(places, float)
    rows, columns = places.shape[:2]
    corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    if kept is not None:
        within = np.asarray(kept).ravel() > 0
        corner = corner[within[corner] & within[corner + 1] & within[corner + columns] & within[corner + columns + 1]]
    faces = np.stack([corner, corner + columns, corner + 1, corner + 1, corner + columns, corner + columns + 1], -1)
    v, u = np.meshgrid(np.linspace(0, 1, rows), np.linspace(0, 1, columns), indexing="ij")
    return Mesh.triangles(places.reshape(-1, 3).tolist(), faces.ravel().tolist(), normals=faced(places, closed).reshape(-1, 3).tolist(),
                          uvs=np.stack([u, v], -1).reshape(-1, 2).tolist())


def finer(places, times):
    """The same surface through so many times as many places, round where it was bent."""
    places = np.asarray(places, float)
    for axis in (0, 1):
        count = places.shape[axis]
        before = np.moveaxis(places, axis, 0)
        at = np.linspace(0, count - 1, (count - 1) * times + 1)
        first = np.minimum(at.astype(int), count - 2)
        t = (at - first).reshape(-1, *[1] * (places.ndim - 1))
        one, two = before[first], before[first + 1]
        into = (two - before[np.maximum(first - 1, 0)]) / 2
        out = (before[np.minimum(first + 2, count - 1)] - one) / 2
        made = (2 * t**3 - 3 * t**2 + 1) * one + (t**3 - 2 * t**2 + t) * into + (3 * t**2 - 2 * t**3) * two + (t**3 - t**2) * out
        places = np.moveaxis(made, 0, axis)
    return places


def rope(line, thick, around=8, closed=False, strands=0.0):
    """A cord along a line, round, and laid of ``strands`` turns of two yarns where that is more than none."""
    line = np.asarray(line, float)
    way = np.roll(line, -1, 0) - np.roll(line, 1, 0) if closed else np.gradient(line, axis=0)
    if closed:                                               # the last place is the first
        way[0] = way[-1] = line[1] - line[-2]
    way /= np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)
    guide = np.eye(3)[np.argmin(np.abs(way).sum(0))]
    side = np.cross(way, guide)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    other = np.cross(way, side)
    turn = np.linspace(0, tau, around + 1)[None, :]
    laid = np.arange(len(line))[:, None] / (len(line) - 1) * strands * tau
    wide = np.broadcast_to(thick, len(line))[:, None] * (1 + (0.22 * np.cos(2 * turn - laid) if strands else 0))
    return line[:, None] + wide[..., None] * (np.cos(turn)[..., None] * side[:, None] + np.sin(turn)[..., None] * other[:, None])


def folded(along, seed):
    """Folds of cloth side by side, one to each whole number of ``along``: how high each stands there, from 0 where two meet to 1,
    and two numbers by chance for each fold, of which one can make it higher and the other longer than the next."""
    chance = np.random.default_rng(seed).random((2, 512))
    which = np.floor(along).astype(int) % 512
    return np.abs(np.sin(np.pi * along)), chance[0][which], chance[1][which]
