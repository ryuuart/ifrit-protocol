"""The shape of a body in space: triangles point by point, or a kind the renderer has of its own.

What makes one from numbers or from a path stands above this, and so does
what places one in a scene.
"""

from __future__ import annotations

import functools
import math
import struct
import zlib
from collections.abc import Sequence
from dataclasses import dataclass

from . import _native
from ._checked import Vector, _vector

__all__ = ["Mesh"]


@dataclass(frozen=True, eq=False)
class Mesh:
    """The shape of an object, centred on its own origin."""

    kind: str
    measures: tuple

    @staticmethod
    def triangles(positions: Sequence[Sequence[float]], indices: Sequence[int],
                  normals: Sequence[Sequence[float]] | None = None,
                  uvs: Sequence[Sequence[float]] | None = None) -> "Mesh":
        """Triangles point by point; every three ``indices`` are one, wound anticlockwise from its front.

        ``uvs`` say where on a texture each point is, from (0, 0) at the
        texture's top left to (1, 1) at its bottom right. Without
        ``normals`` each point faces the way its triangles do. The mesh
        keeps the points as they were given and is read into the renderer
        once, however many frames show it.
        """
        positions = tuple(_vector(point, "a point") for point in positions)
        indices = tuple(int(index) for index in indices)
        if len(indices) % 3 or any(not 0 <= index < len(positions) for index in indices):
            raise ValueError(f"a mesh's indices are whole triangles over its {len(positions)} points")
        if normals is None:
            normals = tuple(_facing(positions, indices))
        else:
            normals = tuple(_vector(normal, "a normal") for normal in normals)
        if uvs is None:
            uvs = ((0.0, 0.0),) * len(positions)
        else:
            uvs = tuple((float(u), float(v)) for u, v in uvs)
        if len(normals) != len(positions) or len(uvs) != len(positions):
            raise ValueError(f"a mesh of {len(positions)} points has a normal and a texture coordinate a point")
        return Mesh("triangles", (positions, normals, uvs, indices))

    @staticmethod
    def grid(points: Sequence[Sequence[Vector]], normals: Sequence[Sequence[Vector]] | None = None) -> "Mesh":
        """A sheet through rows of points, top row first, textured edge to edge."""
        rows, columns = len(points) - 1, len(points[0]) - 1
        if rows < 1 or columns < 1 or any(len(row) != columns + 1 for row in points):
            raise ValueError("a grid is at least two rows of at least two points, every row as long")
        positions = [point for row in points for point in row]
        uvs = [(column / columns, row / rows) for row in range(rows + 1) for column in range(columns + 1)]
        indices = []
        for row in range(rows):
            for column in range(columns):
                corner = row * (columns + 1) + column
                below = corner + columns + 1
                indices += [corner, below, corner + 1, corner + 1, below, below + 1]
        flat = None if normals is None else [normal for row in normals for normal in row]
        return Mesh.triangles(positions, indices, flat, uvs)

    def _lower(self) -> tuple:
        if self.kind == "triangles":
            return ("triangles", self._triangles)
        return (self.kind, *self.measures)

    @functools.cached_property
    def _triangles(self) -> _native.Triangles:
        """The points as the renderer reads them, read the first time a scene is staged with them."""
        return _native.Triangles(*self.measures)

    def describe(self) -> str:
        if self.kind == "triangles":
            positions, _, _, indices = self.measures
            packed = struct.pack(f"<{len(positions) * 3}f", *(part for point in positions for part in point))
            return f"mesh of {len(positions)} points in {len(indices) // 3} triangles {zlib.crc32(packed):08x}"
        measures = [f"{measure:g}" for measure in self.measures]
        if self.kind == "box" and len(measures) > 3:
            return f"box {' by '.join(measures[:3])} rounded {measures[3]}"
        return f"{self.kind} {' by '.join(measures)}"


def _facing(positions: Sequence[Vector], indices: Sequence[int]) -> list[Vector]:
    """A normal a point: the way the triangles around it face, larger triangles counting for more."""
    sums = [[0.0, 0.0, 0.0] for _ in positions]
    for at in range(0, len(indices), 3):
        a, b, c = (positions[index] for index in indices[at:at + 3])
        u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        for index in indices[at:at + 3]:
            for axis in range(3):
                sums[index][axis] += cross[axis]
    normals = []
    for x, y, z in sums:
        length = math.sqrt(x * x + y * y + z * z)
        normals.append((x / length, y / length, z / length) if length else (0.0, 0.0, 1.0))
    return normals
