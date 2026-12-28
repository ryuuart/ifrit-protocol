"""A closed surface of triangles through a field that is under 0 inside a body: surface nets, a point in each cell that the surface crosses."""

from itertools import product
from math import prod
from typing import NamedTuple

import numpy as np

CORNERS = list(product((0, 1), repeat=3))


class Skin(NamedTuple):
    """The points of a surface, the three of each triangle wound to face outward, and the way the surface faces at each point."""

    points: np.ndarray
    triangles: np.ndarray
    normals: np.ndarray

    def moved(self, by) -> "Skin":
        """The same surface elsewhere."""
        return self._replace(points=self.points + by)

    def kept(self, chosen) -> "Skin":
        """Some of its triangles alone, with the points they need."""
        triangles = self.triangles[chosen]
        used, places = np.unique(triangles, return_inverse=True)
        return Skin(self.points[used], places.reshape(-1, 3), self.normals[used])


def volume(points, triangles) -> float:
    """How much a closed surface holds. Under 0 its triangles face inward."""
    first, second, third = points[triangles].swapaxes(0, 1)
    return float((first * np.cross(second, third)).sum() / 6)


def areas(points, triangles):
    """How large each triangle is."""
    first, second, third = points[triangles].swapaxes(0, 1)
    return np.linalg.norm(np.cross(second - first, third - first), axis=1) / 2


def facing(points, triangles):
    """Which way a surface faces at each point, the larger triangles counting for more."""
    first, second, third = points[triangles].swapaxes(0, 1)
    across, normals = np.cross(second - first, third - first), np.zeros_like(points)
    for corner in range(3):
        for axis in range(3):
            normals[:, axis] += np.bincount(triangles[:, corner], across[:, axis], len(points))
    return normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)


def parted(field):
    """The field with no square of its lattice inside at two opposite corners alone, where four walls would meet in one edge."""
    for _ in range(12):
        again = False
        for axis in range(3):
            one, two = [part for part in range(3) if part != axis]
            corners = [field[tuple(slice(shift[part], field.shape[part] - 1 + shift[part]) if part != axis else slice(None) for part in range(3))]
                       for shift in ({one: 0, two: 0}, {one: 1, two: 0}, {one: 1, two: 1}, {one: 0, two: 1})]
            inside = [corner < 0 for corner in corners]
            for start in (0, 1):
                crossed = inside[start] & inside[start + 2] & ~inside[1 - start] & ~inside[3 - start]
                if crossed.any():
                    again = True
                    corners[1 - start][crossed] = -1e-5
        if not again:
            break
    return field


def skin(field, start, cell: float) -> Skin:
    """The surface where a field on a lattice is nothing. ``start`` is where the lattice's first corner stands."""
    field = parted(field)
    inside, room = field < 0, np.array(field.shape) - 1

    def at_corner(values, corner):
        return values[tuple(slice(first, first + size) for first, size in zip(corner, room))]

    many = sum(at_corner(inside, corner).astype("i1") for corner in CORNERS)
    crossed = (many > 0) & (many < 8)
    cells = np.argwhere(crossed)
    index = np.full(crossed.shape, -1)
    index[crossed] = np.arange(len(cells))
    values = np.stack([at_corner(field, corner)[crossed] for corner in CORNERS], axis=1)

    # The point of a cell is the middle of the places where its edges are crossed.
    total, count = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for one, first in enumerate(CORNERS):
        for other, second in enumerate(CORNERS):
            if other > one and sum(abs(a - b) for a, b in zip(first, second)) == 1:
                cuts = (values[:, one] < 0) != (values[:, other] < 0)
                share = np.where(cuts, values[:, one] / np.where(cuts, values[:, one] - values[:, other], 1), 0)
                total += np.where(cuts[:, None], np.array(first) + share[:, None] * np.subtract(second, first), 0)
                count += cuts
    within = total / count[:, None]

    # The way the field grows there, from its corners.
    slopes = []
    for axis in range(3):
        slope = 0
        for place, corner in enumerate(CORNERS):
            weight = prod(within[:, part] if corner[part] else 1 - within[:, part] for part in range(3) if part != axis)
            slope = slope + (1 if corner[axis] else -1) * weight * values[:, place]
        slopes.append(slope)
    normals = np.stack(slopes, axis=1)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)

    # A square joins the points of the four cells round every edge of the lattice that is crossed: two triangles, one after the other.
    triangles = []
    for axis in range(3):
        one, two = (axis + 1) % 3, (axis + 2) % 3
        step = np.eye(3, dtype=int)
        first, second = (np.take(inside, range(low, field.shape[axis] - 1 + low), axis) for low in (0, 1))
        edges = np.argwhere(first != second)
        edges = edges[(edges[:, one] > 0) & (edges[:, two] > 0) & (edges[:, one] < room[one]) & (edges[:, two] < room[two])]
        outward = first[tuple(edges.T)]
        square = np.stack([index[tuple((edges - a * step[one] - b * step[two]).T)] for a, b in ((1, 1), (0, 1), (0, 0), (1, 0))], axis=1)
        square[~outward] = square[~outward][:, ::-1]
        triangles.append(np.stack([square[:, [0, 1, 2]], square[:, [0, 2, 3]]], axis=1).reshape(-1, 3))
    return Skin(start + cell * (cells + within), np.concatenate(triangles), normals)


def settled(made: Skin, field, cell: float) -> Skin:
    """A surface with each of its points brought to where a field is nothing, and facing the way the field grows there.

    ``field`` answers for places anywhere. No point goes farther than the cell it was found in.
    """
    def grows(points):
        steps = 0.5 * cell * np.eye(3)
        return np.stack([field(points + step) - field(points - step) for step in steps], axis=1) / cell

    points = made.points
    for _ in range(4):
        slopes = grows(points)
        by = -(field(points) / np.maximum((slopes ** 2).sum(1), 0.05))[:, None] * slopes
        points = points + by * np.minimum(1, 0.4 * cell / np.maximum(np.linalg.norm(by, axis=1, keepdims=True), 1e-12))
        gone = points - made.points
        points = made.points + gone * np.minimum(1, 0.9 * cell / np.maximum(np.linalg.norm(gone, axis=1, keepdims=True), 1e-12))
    # Of the two ways to part a square the one that lies nearer to the surface is taken, so that a ridge runs along edges.
    (first, second, third), fourth = made.triangles[::2].T, made.triangles[1::2, 2]
    as_it_is, other = (np.abs(field((points[one] + points[two]) / 2)) for one, two in ((first, third), (second, fourth)))
    triangles = np.where((other < 0.5 * as_it_is)[:, None], np.column_stack([first, second, fourth, second, third, fourth]), np.column_stack([first, second, third, first, third, fourth]))
    normals = grows(points)
    return Skin(points, triangles.reshape(-1, 3), normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12))


def bodies(made: Skin, least: float = 0.05) -> Skin:
    """A surface without its crumbs: what hangs together and has at least so large a share of the points of the largest piece."""
    label = np.arange(len(made.points))
    while True:
        lowest, new = label[made.triangles].min(1), label.copy()
        for corner in range(3):
            np.minimum.at(new, made.triangles[:, corner], lowest)
        new = new[new]
        if (new == label).all():
            break
        label = new
    sizes = np.bincount(label)
    return made.kept((sizes >= least * sizes.max())[label[made.triangles[:, 0]]])
