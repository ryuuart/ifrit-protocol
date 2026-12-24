"""What stands in a scene: an object of a mesh, many of one, objects moved as one body, and the meshes with a word of their own."""

from __future__ import annotations

import functools
import math
import struct
import zlib
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Callable, Iterable, Sequence

from sigil import _instances as many
from sigil import _native
from sigil._numpy import numpy as np
from sigil.color import Color
from .materials import Material, _is_drawing
from .values import Quaternion, Vector, _after, _numbers, _rotation, _turned, _vector

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray

__all__ = [
    "Instances", "Mesh", "Object", "box", "curved_plane", "cylinder", "dodecahedron", "group", "heightfield",
    "instances", "lathe", "model", "parametric", "plane", "polyhedron", "sphere", "torus",
]


# -- meshes ----------------------------------------------------------------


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
        return f"{self.kind} {' by '.join(f'{measure:g}' for measure in self.measures)}"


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


# -- objects ---------------------------------------------------------------


@dataclass(frozen=True, eq=False)
class Object:
    """One thing in the scene: a shape, what it is made of and where it is."""

    mesh: Mesh
    material: Material
    position: Vector = (0.0, 0.0, 0.0)
    rotation: Quaternion = (0.0, 0.0, 0.0, 1.0)
    scale: Vector = (1.0, 1.0, 1.0)
    key: str | None = None
    #: Where the body is drawn within the object's own placement, when it is drawn at many places.
    instances: "Instances | None" = None

    def replace(self, *, position: Sequence[float] | None = None, rotation: Sequence[float] | None = None,
                scale: float | Sequence[float] | None = None, key: str | None = None) -> "Object":
        """A copy of this object that stands, is turned, is as large or is keyed as given, and is otherwise as it was."""
        if scale is not None:
            scale = (float(scale),) * 3 if isinstance(scale, (int, float)) else _vector(scale, "a scale")
        return replace(
            self,
            position=self.position if position is None else _vector(position, "where an object is"),
            rotation=self.rotation if rotation is None else _rotation(rotation),
            scale=self.scale if scale is None else scale,
            key=self.key if key is None else str(key),
        )

    def describe(self, key: str) -> str:
        placed = [f"at {_numbers(self.position)}"]
        if self.rotation != (0.0, 0.0, 0.0, 1.0):
            placed.append(f"turned {_numbers(self.rotation)}")
        if self.scale != (1.0, 1.0, 1.0):
            placed.append(f"scaled {_numbers(self.scale)}")
        if self.instances is not None:
            placed.append(self.instances.describe())
        return f"object {key}: {self.mesh.describe()} {' '.join(placed)}\n  {self.material.describe()}"


def model(mesh: Mesh, *, position: Sequence[float] = (0.0, 0.0, 0.0), rotation: Sequence[float] | None = None,
          scale: float | Sequence[float] = 1.0, key: str | None = None, material: Material | None = None) -> Object:
    """An object of any mesh.

    ``rotation`` is three turns about x, y and z, or a quaternion as
    :func:`quaternion` makes one; ``scale`` is one number or one an axis.
    ``material`` is what it is made of, as :func:`material` makes one, and
    the plain material where it is left out.
    """
    if not isinstance(mesh, Mesh):
        raise TypeError(f"an object's shape is a Mesh, not {mesh!r}")
    if material is None:
        material = Material()
    elif not isinstance(material, Material):
        part = "color_texture" if _is_drawing(material) else "color"
        raise TypeError(f"'material' takes a Material, not {material!r}: give material=material({part}=...)")
    scale = (float(scale),) * 3 if isinstance(scale, (int, float)) else _vector(scale, "a scale")
    return Object(mesh, material, _vector(position, "where an object is"),
                  (0.0, 0.0, 0.0, 1.0) if rotation is None else _rotation(rotation), scale,
                  None if key is None else str(key))


def group(*things: Object | Iterable | None, position: Sequence[float] = (0.0, 0.0, 0.0),
          rotation: Sequence[float] | None = None, scale: float = 1.0, key: str | None = None) -> list[Object]:
    """Objects moved as one body: each keeps its own place within the group, and the group is placed.

    The group is scaled, then turned about its own origin, then moved
    to ``position``. With a ``key`` each object's key is that of the group, a
    stroke, and its own.
    """
    position = _vector(position, "where a group is")
    turned = (0.0, 0.0, 0.0, 1.0) if rotation is None else _rotation(rotation)
    scale = float(scale)
    placed: list[Object] = []

    def take(thing) -> None:
        if thing is None:
            return
        if isinstance(thing, Object):
            x, y, z = _turned(tuple(part * scale for part in thing.position), turned)
            own = thing.key if thing.key is not None else f"#{len(placed)}"
            placed.append(replace(
                thing, position=(x + position[0], y + position[1], z + position[2]),
                rotation=_after(thing.rotation, turned), scale=tuple(part * scale for part in thing.scale),
                key=thing.key if key is None else f"{key}/{own}"))
        elif isinstance(thing, (list, tuple)) or hasattr(thing, "__next__"):
            for inner in thing:
                take(inner)
        else:
            raise TypeError(f"a group is made of objects, not {thing!r}")

    take(things)
    return placed


class Instances:
    """The places one body is drawn at, and its colour at each, as :func:`instances` reads them."""

    __slots__ = ("_places", "_colors", "_native")

    def __init__(self, places: "NDArray", colors: "NDArray | None"):
        self._places, self._colors = places, colors
        self._native = _native.Instances(places, colors)

    def __len__(self) -> int:
        return len(self._native)

    def describe(self) -> str:
        held = self._places.tobytes() + (b"" if self._colors is None else self._colors.tobytes())
        colored = "" if self._colors is None else " each in its colour"
        return f"at {len(self)} places{colored} {zlib.crc32(held):08x}"


def instances(body: Object | Mesh, position: "ArrayLike", *, rotation: "ArrayLike" = (0.0, 0.0, 0.0),
              scale: "ArrayLike" = 1.0, color: "ArrayLike | Sequence[Color] | None" = None,
              key: str | None = None) -> Object:
    """One body at many places, given as arrays, as one object of the scene.

    ``body`` is a shape and what it is made of, such as ``sphere(0.1,
    material=material(roughness=0.3))``. ``position`` is an array of rows
    ``(x, y, z)``, one for each place. ``rotation`` is three turns about x,
    y and z, or a quaternion, and ``scale`` a number, one for all or a row
    for each; ``scale`` may be three a place, one an axis, too. ``color``
    is a colour for each place in place of the material's: an array of
    three or four numbers from 0 to 1 a row, or a list of colours.

    The renderer draws bodies of one mesh together, however many there
    are. Colours are told apart as a screen shows them, a byte a channel,
    and each is made ready the first frame it is seen in: bodies that take
    their colours from a palette cost less to recolour than ones that never
    repeat a colour. An object made once and shown every frame has its
    arrays read once.

    What comes back is an object: ``replace()`` and :func:`group` move all
    of them as one.
    """
    if isinstance(body, Mesh):
        body = model(body)
    if not isinstance(body, Object):
        raise TypeError(f"instances() draws an object or a Mesh, not {body!r}")
    if body.instances is not None or (body.position, body.rotation, body.scale) != (
            (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0)):
        raise ValueError("instances() says where each body is: "
                         "give it one with no position, rotation or scale of its own")
    placed = many.places(position, 3)
    count = len(placed)
    rows = np.empty((count, 10), np.float32)
    rows[:, :3] = placed
    rows[:, 3:7] = many.rotations(rotation, count)
    rows[:, 7:] = many.scales(scale, count, 3)
    colors = None if color is None else many.colors("color", color, count)
    return replace(body, instances=Instances(rows, colors), key=body.key if key is None else str(key))


def plane(width: float, height: float, *, position: Sequence[float] = (0.0, 0.0, 0.0),
          rotation: Sequence[float] | None = None, scale: float | Sequence[float] = 1.0, key: str | None = None,
          material: Material | None = None) -> Object:
    """A flat rectangle facing the viewer, textured edge to edge with the texture's top up."""
    return model(Mesh("rectangle", (float(width), float(height))),
                 position=position, rotation=rotation, scale=scale, key=key, material=material)


def box(width: float, height: float, depth: float, *, position: Sequence[float] = (0.0, 0.0, 0.0),
        rotation: Sequence[float] | None = None, scale: float | Sequence[float] = 1.0, key: str | None = None,
        material: Material | None = None) -> Object:
    """A box."""
    return model(Mesh("box", (float(width), float(height), float(depth))),
                 position=position, rotation=rotation, scale=scale, key=key, material=material)


def sphere(radius: float, *, position: Sequence[float] = (0.0, 0.0, 0.0), rotation: Sequence[float] | None = None,
           scale: float | Sequence[float] = 1.0, key: str | None = None, material: Material | None = None) -> Object:
    """A ball."""
    return model(Mesh("sphere", (float(radius),)), position=position, rotation=rotation, scale=scale, key=key,
                 material=material)


def cylinder(radius: float, height: float, *, position: Sequence[float] = (0.0, 0.0, 0.0),
             rotation: Sequence[float] | None = None, scale: float | Sequence[float] = 1.0, key: str | None = None,
             material: Material | None = None) -> Object:
    """A cylinder standing along y."""
    return model(Mesh("cylinder", (float(radius), float(height))),
                 position=position, rotation=rotation, scale=scale, key=key, material=material)


def torus(radius: float, tube: float, *, position: Sequence[float] = (0.0, 0.0, 0.0),
          rotation: Sequence[float] | None = None,
          scale: float | Sequence[float] = 1.0, key: str | None = None, material: Material | None = None) -> Object:
    """A ring lying flat, ``radius`` from its centre to the middle of a tube ``tube`` thick."""
    return model(Mesh("torus", (float(tube), float(radius))),
                 position=position, rotation=rotation, scale=scale, key=key, material=material)


def curved_plane(width: float, height: float, angle: float, *, width_segments: int = 48,
                 position: Sequence[float] = (0.0, 0.0, 0.0), rotation: Sequence[float] | None = None,
                 scale: float | Sequence[float] = 1.0, key: str | None = None,
                 material: Material | None = None) -> Object:
    """A plane rolled about a vertical axis through ``angle``, as wide along its curve as a flat one.

    A positive angle carries its edges away from the viewer, as a page
    wrapped on a column; a negative one brings them toward the viewer, as
    a screen that surrounds. It is drawn in ``width_segments`` flat strips.
    """
    if abs(angle) < 1e-6:
        return plane(width, height, position=position, rotation=rotation, scale=scale, key=key, material=material)
    radius = width / angle
    top, bottom = height / 2.0, -height / 2.0
    points: list[list[Vector]] = [[], []]
    normals: list[list[Vector]] = [[], []]
    for column in range(width_segments + 1):
        swept = (column / width_segments - 0.5) * angle
        x, z = radius * math.sin(swept), radius * (math.cos(swept) - 1.0)
        normal = (math.sin(swept), 0.0, math.cos(swept))
        points[0].append((x, top, z))
        points[1].append((x, bottom, z))
        normals[0].append(normal)
        normals[1].append(normal)
    return model(Mesh.grid(points, normals), position=position, rotation=rotation, scale=scale, key=key,
                 material=material)


def heightfield(width: float, height: float, depth: Callable[[float, float], float], *, width_segments: int = 32,
                height_segments: int = 32, position: Sequence[float] = (0.0, 0.0, 0.0),
                rotation: Sequence[float] | None = None,
                scale: float | Sequence[float] = 1.0, key: str | None = None, material: Material | None = None) -> Object:
    """A plane whose points are pushed toward the viewer by ``depth(u, v)``.

    ``u`` runs from 0 at the left to 1 at the right and ``v`` from 0 at
    the top to 1 at the bottom, as the texture does.
    """
    columns, rows = width_segments, height_segments
    points = [[(width * (column / columns - 0.5), height * (0.5 - row / rows),
                float(depth(column / columns, row / rows)))
               for column in range(columns + 1)] for row in range(rows + 1)]
    normals = []
    for row in range(rows + 1):
        line = []
        for column in range(columns + 1):
            left, right = points[row][max(column - 1, 0)], points[row][min(column + 1, columns)]
            above, under = points[max(row - 1, 0)][column], points[min(row + 1, rows)][column]
            along = (right[0] - left[0], right[1] - left[1], right[2] - left[2])
            up = (above[0] - under[0], above[1] - under[1], above[2] - under[2])
            x = along[1] * up[2] - along[2] * up[1]
            y = along[2] * up[0] - along[0] * up[2]
            z = along[0] * up[1] - along[1] * up[0]
            length = math.sqrt(x * x + y * y + z * z) or 1.0
            line.append((x / length, y / length, z / length))
        normals.append(line)
    return model(Mesh.grid(points, normals), position=position, rotation=rotation, scale=scale, key=key,
                 material=material)


def _unit(x: float, y: float, z: float, otherwise: Vector = (0.0, 0.0, 1.0)) -> Vector:
    length = math.sqrt(x * x + y * y + z * z)
    return (x / length, y / length, z / length) if length > 1e-12 else otherwise


def _cross(a: Vector, b: Vector) -> Vector:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def lathe(profile: Sequence[Sequence[float]], *, segments: int = 48, position: Sequence[float] = (0.0, 0.0, 0.0),
          rotation: Sequence[float] | None = None, scale: float | Sequence[float] = 1.0, key: str | None = None,
          material: Material | None = None) -> Object:
    """A shape turned on a lathe: ``profile`` is radius and height pairs from foot to lip, swept about y.

    The outside is the side away from the axis as the profile climbs.
    The texture wraps once around, its top at the profile's last pair.
    """
    profile = [(float(radius), float(height)) for radius, height in profile]
    if len(profile) < 2 or segments < 3:
        raise ValueError("a lathe turns a profile of at least two pairs through at least three segments")
    last = len(profile) - 1
    positions, normals, uvs, indices = [], [], [], []
    for index, (radius, height) in enumerate(profile):
        before, after = profile[max(index - 1, 0)], profile[min(index + 1, last)]
        # The profile's own normal, in the plane of the axis: its
        # direction of travel turned a quarter turn away from the axis.
        out, up, _ = _unit(after[1] - before[1], before[0] - after[0], 0.0, (1.0, 0.0, 0.0))
        for segment in range(segments + 1):
            swept = segment / segments * 2.0 * math.pi
            positions.append((radius * math.cos(swept), height, radius * math.sin(swept)))
            normals.append((out * math.cos(swept), up, out * math.sin(swept)))
            uvs.append((segment / segments, 1.0 - index / last))
    for index in range(last):
        for segment in range(segments):
            corner = index * (segments + 1) + segment
            above = corner + segments + 1
            indices += [corner, above, corner + 1, above, above + 1, corner + 1]
    return model(Mesh.triangles(positions, indices, normals, uvs),
                 position=position, rotation=rotation, scale=scale, key=key, material=material)


def parametric(point: Callable[[float, float], Sequence[float]], *, width_segments: int = 64, height_segments: int = 24,
               position: Sequence[float] = (0.0, 0.0, 0.0), rotation: Sequence[float] | None = None,
               scale: float | Sequence[float] = 1.0, key: str | None = None,
               material: Material | None = None) -> Object:
    """A surface through ``point(u, v)`` for u and v from 0 to 1, textured edge to edge.

    Its front is the side from which u runs to the right while v runs
    down. Each point faces the way the surface does there, so a surface
    that closes on itself shows no seam.
    """
    step = 1e-4

    def across(u: float, v: float) -> Vector | None:
        """The way the surface faces, or ``None`` where u or v moves along it no distance."""
        right, left = point(u + step, v), point(u - step, v)
        under, above = point(u, v + step), point(u, v - step)
        along = (right[0] - left[0], right[1] - left[1], right[2] - left[2])
        down = (under[0] - above[0], under[1] - above[1], under[2] - above[2])
        facing = _cross(down, along)
        length = math.hypot(*facing)
        if length <= 1e-9 * (math.hypot(*along) ** 2 + math.hypot(*down) ** 2):
            return None
        return (facing[0] / length, facing[1] / length, facing[2] / length)

    columns, rows = width_segments, height_segments
    points, normals = [], []
    for row in range(rows + 1):
        line, facing_line = [], []
        for column in range(columns + 1):
            u, v = column / columns, row / rows
            line.append(_vector(point(u, v), "a point of a surface"))
            # A side drawn together to a point, as a ball's pole is, faces as the surface does just inside it.
            faces = across(u, v) or across(u + (0.5 - u) * 1e-3, v + (0.5 - v) * 1e-3)
            facing_line.append(faces or (0.0, 0.0, 1.0))
        points.append(line)
        normals.append(facing_line)
    return model(Mesh.grid(points, normals), position=position, rotation=rotation, scale=scale, key=key,
                 material=material)


def polyhedron(points: Sequence[Sequence[float]], faces: Sequence[Sequence[int]], *,
               position: Sequence[float] = (0.0, 0.0, 0.0), rotation: Sequence[float] | None = None,
               scale: float | Sequence[float] = 1.0, key: str | None = None,
               material: Material | None = None) -> Object:
    """A solid with flat faces; each face lists its corners anticlockwise seen from outside."""
    points = [_vector(point, "a corner") for point in points]
    positions, normals, uvs, indices = [], [], [], []
    for face in faces:
        if len(face) < 3:
            raise ValueError("a face has at least three corners")
        corners = [points[index] for index in face]
        a, b, c = corners[0], corners[1], corners[2]
        normal = _unit(*_cross((b[0] - a[0], b[1] - a[1], b[2] - a[2]), (c[0] - a[0], c[1] - a[1], c[2] - a[2])))
        first = len(positions)
        for turn_, corner in enumerate(corners):
            swept = turn_ / len(corners) * 2.0 * math.pi
            positions.append(corner)
            normals.append(normal)
            uvs.append((0.5 + 0.5 * math.cos(swept), 0.5 - 0.5 * math.sin(swept)))
        for fan in range(1, len(corners) - 1):
            indices += [first, first + fan, first + fan + 1]
    return model(Mesh.triangles(positions, indices, normals, uvs),
                 position=position, rotation=rotation, scale=scale, key=key, material=material)


def dodecahedron(radius: float, *, position: Sequence[float] = (0.0, 0.0, 0.0), rotation: Sequence[float] | None = None,
                 scale: float | Sequence[float] = 1.0, key: str | None = None,
                 material: Material | None = None) -> Object:
    """The regular solid of twelve pentagons, its corners ``radius`` from its centre."""
    golden = (1.0 + math.sqrt(5.0)) / 2.0
    small = 1.0 / golden
    signs = (-1.0, 1.0)
    corners = [(x, y, z) for x in signs for y in signs for z in signs]
    corners += [(0.0, y * small, z * golden) for y in signs for z in signs]
    corners += [(x * small, y * golden, 0.0) for x in signs for y in signs]
    corners += [(x * golden, 0.0, z * small) for x in signs for z in signs]
    reach = radius / math.sqrt(3.0)
    corners = [(x * reach, y * reach, z * reach) for x, y, z in corners]
    # Each face looks along one corner of the twenty-sided solid this one
    # is the dual of, and is the five corners furthest that way.
    outward = [(x, 0.0, z * golden) for x in signs for z in signs]
    outward += [(x * golden, y, 0.0) for x in signs for y in signs]
    outward += [(0.0, y * golden, z) for y in signs for z in signs]
    faces = []
    for normal in outward:
        normal = _unit(*normal)
        reaching = sorted(range(len(corners)), key=lambda index: -sum(a * b for a, b in zip(corners[index], normal)))[:5]
        across = _unit(*_cross(normal, (0.0, 0.0, 1.0) if abs(normal[2]) < 0.9 else (1.0, 0.0, 0.0)))
        upward = _cross(normal, across)
        centre = [sum(corners[index][axis] for index in reaching) / 5.0 for axis in range(3)]

        def around(index: int) -> float:
            offset = [corners[index][axis] - centre[axis] for axis in range(3)]
            return math.atan2(sum(a * b for a, b in zip(offset, upward)), sum(a * b for a, b in zip(offset, across)))

        faces.append(sorted(reaching, key=around))
    return polyhedron(corners, faces, position=position, rotation=rotation, scale=scale, key=key, material=material)
