"""What the square is built of: blocks, walls with arches and openings in them, turned things and rows of tiles, in metres.

A form is held as arrays, so that many stand in one mesh, and so that each may be told anew where on a drawing its points lie.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from math import cos, pi, sin

import numpy as np

from sigil import solids
from sigil.world import Mesh

ARC = 18                                        # the flat pieces that an arch is turned in


@dataclass(frozen=True, eq=False)
class Form:
    """Triangles, with which way each point faces and where on a drawing it is."""

    points: np.ndarray
    normals: np.ndarray
    uvs: np.ndarray
    triangles: np.ndarray

    def moved(self, x: float = 0, y: float = 0, z: float = 0, turn: float = 0) -> Form:
        """Turned about the upright by ``turn`` radians, and then set down at a place."""
        about = np.array([[cos(turn), 0, sin(turn)], [0, 1, 0], [-sin(turn), 0, cos(turn)]])
        return replace(self, points=self.points @ about.T + (x, y, z), normals=self.normals @ about.T)

    def drawn(self, across: Callable[[np.ndarray], np.ndarray], left: float, right: float, foot: float, top: float) -> Form:
        """Wearing one drawing from ``left`` to ``right`` of whatever ``across`` says of its points, and from ``foot`` to ``top``."""
        return replace(self, uvs=np.column_stack([(across(self.points) - left) / (right - left), (top - self.points[:, 1]) / (top - foot)]))

    def mesh(self) -> Mesh:
        return Mesh.triangles(self.points.tolist(), self.triangles.ravel().tolist(), self.normals.tolist(), self.uvs.tolist())


def along_x(points: np.ndarray) -> np.ndarray:
    """How far along a wall, and then how far into it: the inside of an arch goes on with the drawing that its face wears."""
    return points[:, 0] - points[:, 2]


def joined(*forms: Form | Iterable[Form]) -> Form:
    """Several as one."""
    each = [one for form in forms for one in ([form] if isinstance(form, Form) else form)]
    starts = np.cumsum([0, *(len(form.points) for form in each[:-1])])
    return Form(np.concatenate([form.points for form in each]), np.concatenate([form.normals for form in each]),
                np.concatenate([form.uvs for form in each]), np.concatenate([form.triangles + start for form, start in zip(each, starts)]))


def sheets(corners: Sequence, normals: np.ndarray | None = None) -> Form:
    """Flat four-cornered pieces, each from its lower left corner round, anticlockwise as it is seen."""
    corners = np.asarray(corners, float).reshape(-1, 4, 3)
    if normals is None:
        across = np.cross(corners[:, 1] - corners[:, 0], corners[:, 3] - corners[:, 0])
        normals = np.repeat((across / np.maximum(np.linalg.norm(across, axis=1), 1e-12)[:, None])[:, None], 4, axis=1)
    count = len(corners)
    return Form(corners.reshape(-1, 3), np.asarray(normals, float).reshape(-1, 3), np.tile([(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)], (count, 1)),
                (np.arange(count)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3))


def block(x: float, y: float, z: float, width: float, height: float, depth: float) -> Form:
    """A block that stands with the middle of its foot at a place."""
    a, b, c, d, e, f = x - width / 2, x + width / 2, y, y + height, z - depth / 2, z + depth / 2
    return sheets([[(a, c, f), (b, c, f), (b, d, f), (a, d, f)], [(b, c, e), (a, c, e), (a, d, e), (b, d, e)],
                   [(b, c, f), (b, c, e), (b, d, e), (b, d, f)], [(a, c, e), (a, c, f), (a, d, f), (a, d, e)],
                   [(a, d, f), (b, d, f), (b, d, e), (a, d, e)], [(a, c, e), (b, c, e), (b, c, f), (a, c, f)]])


def arcade(bays: int, bay: float, foot: float, top: float, spring: float, radius: float, thick: float) -> Form:
    """A wall that is all arches, from 0 along x, its front at z = 0 and its back at ``-thick``."""
    turns = np.linspace(pi, 0, ARC + 1)
    front, back, soffit, facing = [], [], [], []

    def upright(left, right, low_left, low_right):
        front.append([(left, low_left, 0), (right, low_right, 0), (right, top, 0), (left, top, 0)])
        back.append([(right, low_right, -thick), (left, low_left, -thick), (left, top, -thick), (right, top, -thick)])

    def under(one, other, turned_one, turned_other):
        soffit.append([(*one, 0), (*one, -thick), (*other, -thick), (*other, 0)])
        facing.append([(*turned_one, 0), (*turned_one, 0), (*turned_other, 0), (*turned_other, 0)])

    for place in range(bays):
        middle = (place + 0.5) * bay
        upright(place * bay, middle - radius, foot, foot)
        upright(middle + radius, (place + 1) * bay, foot, foot)
        ring = [(middle + radius * cos(turn), spring + radius * sin(turn)) for turn in turns]
        for (left, low), (right, high), turn, further in zip(ring, ring[1:], turns, turns[1:]):
            upright(left, right, low, high)
            under((left, low), (right, high), (-cos(turn), -sin(turn)), (-cos(further), -sin(further)))
        under((middle - radius, foot), (middle - radius, spring), (1, 0), (1, 0))
        under((middle + radius, spring), (middle + radius, foot), (-1, 0), (-1, 0))
    length = bays * bay
    ends = [[(length, foot, 0), (length, foot, -thick), (length, top, -thick), (length, top, 0)], [(0, foot, -thick), (0, foot, 0), (0, top, 0), (0, top, -thick)],
            [(0, top, 0), (length, top, 0), (length, top, -thick), (0, top, -thick)]]
    return joined(sheets(front), sheets(back), sheets(soffit, np.array(facing)), sheets(ends))


def pierced(length: float, foot: float, top: float, openings: Sequence[tuple[float, float, float, float]], thick: float) -> Form:
    """A wall with openings of one height, each ``(left, right, sill, head)``, its front at z = 0 and its reveals ``thick`` deep."""
    front, reveals, reached = [], [], 0.0

    def flat(left, right, low, high):
        front.append([(left, low, 0), (right, low, 0), (right, high, 0), (left, high, 0)])

    for left, right, sill, head in openings:
        flat(reached, left, foot, top)
        flat(left, right, foot, sill)
        flat(left, right, head, top)
        reveals += [[(left, sill, 0), (left, sill, -thick), (left, head, -thick), (left, head, 0)], [(right, sill, -thick), (right, sill, 0), (right, head, 0), (right, head, -thick)],
                    [(left, head, 0), (left, head, -thick), (right, head, -thick), (right, head, 0)], [(left, sill, -thick), (left, sill, 0), (right, sill, 0), (right, sill, -thick)]]
        reached = right
    flat(reached, length, foot, top)
    return joined(sheets(front), sheets(reveals))


def turned(profile: Sequence[tuple[float, float]], segments: int = 40) -> Form:
    """A profile of radius and height turned round the upright."""
    points, normals, uvs, indices = solids.lathe(profile, segments=segments).measures
    form = Form(np.array(points, float), np.zeros((len(points), 3)), np.array(uvs, float), np.array(indices).reshape(-1, 3))
    return replace(form, normals=np.array(normals, float) if normals is not None else faced(form))


def faced(form: Form) -> np.ndarray:
    """Which way each point faces, by the triangles it is a corner of."""
    one, two, three = (form.points[form.triangles[:, corner]] for corner in range(3))
    across, sums = np.cross(two - one, three - one), np.zeros_like(form.points)
    for corner in range(3):
        np.add.at(sums, form.triangles[:, corner], across)
    return sums / np.maximum(np.linalg.norm(sums, axis=1), 1e-12)[:, None]


def rod(one: Sequence[float], other: Sequence[float], thick: float, sides: int = 6) -> Form:
    """A thin round bar from one place to another."""
    start, end = np.array(one, float), np.array(other, float)
    along = (end - start) / np.linalg.norm(end - start)
    side = np.cross(along, (0, 1, 0) if abs(along[1]) < 0.9 else (1, 0, 0))
    side /= np.linalg.norm(side)
    beside, turns = np.cross(along, side), np.linspace(0, 2 * pi, sides + 1)
    ways = np.cos(turns)[:, None] * side + np.sin(turns)[:, None] * beside
    ring = ways * thick
    corners = np.stack([start + ring[:-1], start + ring[1:], end + ring[1:], end + ring[:-1]], axis=1)
    return sheets(corners, np.stack([ways[:-1], ways[1:], ways[1:], ways[:-1]], axis=1))


def many(form: Form, places: np.ndarray, rotations: np.ndarray, scales: np.ndarray) -> Form:
    """A form at many places, turned about x, then y, then z, as ``instances`` turns a body: one mesh of them all."""
    turns = matrices(rotations)
    points = np.einsum("nij,pj->npi", turns, form.points) * scales[:, None, None] + places[:, None]
    count, size = len(places), len(form.points)
    return Form(points.reshape(-1, 3), np.einsum("nij,pj->npi", turns, form.normals).reshape(-1, 3), np.tile(form.uvs, (count, 1)),
                (form.triangles[None] + np.arange(count)[:, None, None] * size).reshape(-1, 3))


def matrices(rotations: np.ndarray) -> np.ndarray:
    """Three turns a row, as a matrix each: the turn about x is the first and that about z the last."""
    (a, b, c), (d, e, f) = np.cos(rotations).T, np.sin(rotations).T
    return np.stack([np.stack([b * c, d * e * c - a * f, a * e * c + d * f], -1), np.stack([b * f, d * e * f + a * c, a * e * f - d * c], -1),
                     np.stack([-e, d * b, a * b], -1)], 1)
