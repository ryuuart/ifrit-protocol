"""A scene in three dimensions, as values, and the world that renders one.

A :class:`Scene` is a camera, lights and objects, each object a shape and
what it is made of. What an object is made of is where the rest of a
sketch comes in. A material's ``texture`` is another maker (a
:class:`~sigil.Graphics`, a :class:`~sigil.page.Page`, another
:class:`World`), an image, or a picture with a size, so a page that was
laid out and typeset is the face of a lit surface.

A :class:`World` is the maker: a sketch holds one, hands it a scene with
:meth:`World.render`, and shows it like any other maker. It is rendered
on the graphics device when what shows it is painted.

Lengths are in the scene's own units, with x to the right, y up and z
toward the viewer. Angles are in radians. Light is in the units a
physically based renderer expects: lux for a sun, lumens for a lamp.
An object keeps its identity from one frame to the next by its ``key``,
or by its place among the scene's objects when it has none.
"""

from __future__ import annotations

import math
import struct
import zlib
from dataclasses import dataclass, replace
from typing import Callable, Iterable, Sequence

from . import _native

__all__ = [
    "Mesh", "Object", "Scene", "bent", "box", "camera", "cylinder", "dodecahedron", "facing", "group",
    "lamp", "lathe", "material", "parametric", "polyhedron", "relief", "scene", "shape",
    "sheet", "sphere", "spot", "sun", "texture", "torus", "turn", "World",
]

Vector = tuple[float, float, float]
Quaternion = tuple[float, float, float, float]

TONEMAPS = ("none", "reinhard", "aces", "agx", "tony")


def _vector(value, what: str) -> Vector:
    try:
        x, y, z = (float(part) for part in value)
    except (TypeError, ValueError):
        raise TypeError(f"{what} is three numbers, not {value!r}") from None
    return (x, y, z)


def _color(value) -> tuple[float, float, float, float]:
    """Straight sRGB red, green, blue and alpha from CSS text or numbers."""
    if isinstance(value, str):
        return _native.parse_color(value)
    parts = tuple(float(part) for part in value)
    if len(parts) == 3:
        return (*parts, 1.0)
    if len(parts) == 4:
        return parts
    raise TypeError(f"a colour is CSS text, or three or four numbers from 0 to 1, not {value!r}")


def _hex(color) -> str:
    red, green, blue, alpha = _color(color)
    parts = (red, green, blue) if alpha == 1.0 else (red, green, blue, alpha)
    return "#" + "".join(f"{round(min(max(part, 0.0), 1.0) * 255):02x}" for part in parts)


def _linear(encoded: float) -> float:
    return encoded / 12.92 if encoded <= 0.04045 else ((encoded + 0.055) / 1.055) ** 2.4


def _numbers(values: Iterable[float]) -> str:
    return "(" + " ".join(f"{value:.6g}" for value in values) + ")"


# -- rotation --------------------------------------------------------------


def _about(axis: Vector, angle: float) -> Quaternion:
    x, y, z = axis
    length = math.sqrt(x * x + y * y + z * z)
    if length == 0.0:
        raise ValueError("a turn is about an axis with a direction")
    half = math.sin(angle / 2.0) / length
    return (x * half, y * half, z * half, math.cos(angle / 2.0))


def _after(first: Quaternion, then: Quaternion) -> Quaternion:
    """The turn that is ``first`` followed by ``then``."""
    ax, ay, az, aw = then
    bx, by, bz, bw = first
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def turn(x: float = 0.0, y: float = 0.0, z: float = 0.0, *, about: Sequence[float] | None = None,
         angle: float = 0.0) -> Quaternion:
    """A rotation: turns about the x, the y and then the z axis, or one turn of ``angle`` about an axis.

    A positive turn is anticlockwise seen from the end of its axis, so a
    positive turn about y carries the right of a sheet away from the
    viewer and brings its left closer.
    """
    if about is not None:
        return _about(_vector(about, "an axis"), angle)
    turned = _about((1.0, 0.0, 0.0), x)
    turned = _after(turned, _about((0.0, 1.0, 0.0), y))
    return _after(turned, _about((0.0, 0.0, 1.0), z))


def _turned(point: Vector, by: Quaternion) -> Vector:
    """A point carried round by a rotation."""
    x, y, z, w = by
    px, py, pz = point
    # Twice the cross product of the rotation's axis part with the point,
    # and that again, is all a unit quaternion's turn comes to.
    tx, ty, tz = 2 * (y * pz - z * py), 2 * (z * px - x * pz), 2 * (x * py - y * px)
    return (px + w * tx + y * tz - z * ty, py + w * ty + z * tx - x * tz, pz + w * tz + x * ty - y * tx)


def _rotation(value) -> Quaternion:
    parts = tuple(float(part) for part in value)
    if len(parts) == 3:
        return turn(*parts)
    if len(parts) == 4:
        return parts
    raise TypeError("a rotation is three turns about x, y and z, or a quaternion of four numbers")


# -- camera and lights -----------------------------------------------------


@dataclass(frozen=True)
class Camera:
    """Where the scene is seen from."""

    position: Vector = (0.0, 0.0, 5.0)
    #: The point the camera looks at.
    target: Vector = (0.0, 0.0, 0.0)
    up: Vector = (0.0, 1.0, 0.0)
    #: The vertical field of view.
    fov: float = math.radians(45.0)
    near: float = 0.1
    far: float = 1000.0
    #: With a height the camera has no perspective and shows that many
    #: units from the bottom of the frame to the top.
    orthographic: float | None = None

    def _lower(self) -> dict:
        return {"position": self.position, "target": self.target, "up": self.up, "fov": self.fov,
                "near": self.near, "far": self.far, "orthographic": self.orthographic}

    def describe(self) -> str:
        lens = (f"showing {self.orthographic:g} units with no perspective" if self.orthographic is not None
                else f"fov {math.degrees(self.fov):.6g}deg")
        return f"camera at {_numbers(self.position)} toward {_numbers(self.target)} {lens}"


def camera(position=(0.0, 0.0, 5.0), target=(0.0, 0.0, 0.0), *, up=(0.0, 1.0, 0.0),
           fov: float = math.radians(45.0), near: float = 0.1, far: float = 1000.0,
           orthographic: float | None = None) -> Camera:
    """A camera at ``position`` looking at ``target``."""
    return Camera(_vector(position, "a camera's position"), _vector(target, "a camera's target"),
                  _vector(up, "a camera's up"), float(fov), float(near), float(far),
                  None if orthographic is None else float(orthographic))


def facing(height: float, *, fov: float = math.radians(35.0), target=(0.0, 0.0, 0.0),
           near: float = 0.1, far: float = 1000.0) -> Camera:
    """A camera in front of ``target`` at the distance from which ``height`` units there fill the frame.

    A sheet as tall as ``height`` standing at the target is then exactly
    as tall as the frame, so what it wears is seen at the size it was
    drawn until something moves.
    """
    x, y, z = _vector(target, "a camera's target")
    distance = (height / 2.0) / math.tan(fov / 2.0)
    return Camera((x, y, z + distance), (x, y, z), (0.0, 1.0, 0.0), float(fov), float(near), float(far))


@dataclass(frozen=True)
class Sun:
    """Parallel light from far away, travelling along ``direction``."""

    direction: Vector = (-1.0, -1.0, -1.0)
    color: object = "white"
    #: In lux.
    illuminance: float = 10_000.0
    shadows: bool = False

    def _lower(self) -> dict:
        return {"kind": "directional", "direction": self.direction, "color": _color(self.color),
                "illuminance": self.illuminance, "shadows": self.shadows}

    def describe(self) -> str:
        return (f"sun along {_numbers(self.direction)} {_hex(self.color)} {self.illuminance:g} lux"
                + (" casting shadows" if self.shadows else ""))


@dataclass(frozen=True)
class Lamp:
    """Light from a point in every direction."""

    position: Vector = (0.0, 2.0, 2.0)
    color: object = "white"
    #: In lumens.
    intensity: float = 1_000_000.0
    #: How far the light reaches.
    range: float = 20.0
    shadows: bool = False

    def _lower(self) -> dict:
        return {"kind": "point", "position": self.position, "color": _color(self.color),
                "intensity": self.intensity, "range": self.range, "shadows": self.shadows}

    def describe(self) -> str:
        return (f"lamp at {_numbers(self.position)} {_hex(self.color)} {self.intensity:g} lumens "
                f"reaching {self.range:g}" + (" casting shadows" if self.shadows else ""))


@dataclass(frozen=True)
class Spot:
    """A cone of light from a point toward a target."""

    position: Vector = (0.0, 3.0, 3.0)
    target: Vector = (0.0, 0.0, 0.0)
    color: object = "white"
    #: In lumens.
    intensity: float = 1_000_000.0
    range: float = 20.0
    #: The half angle of the cone.
    angle: float = math.radians(30.0)
    shadows: bool = False

    def _lower(self) -> dict:
        return {"kind": "spot", "position": self.position, "target": self.target,
                "color": _color(self.color), "intensity": self.intensity, "range": self.range,
                "angle": self.angle, "shadows": self.shadows}

    def describe(self) -> str:
        return (f"spot at {_numbers(self.position)} toward {_numbers(self.target)} {_hex(self.color)} "
                f"{self.intensity:g} lumens reaching {self.range:g} within {math.degrees(self.angle):.6g}deg"
                + (" casting shadows" if self.shadows else ""))


def sun(direction=(-1.0, -1.0, -1.0), *, color="white", illuminance: float = 10_000.0,
        shadows: bool = False) -> Sun:
    """Sunlight travelling along ``direction``."""
    return Sun(_vector(direction, "a sun's direction"), color, float(illuminance), shadows)


def lamp(position=(0.0, 2.0, 2.0), *, color="white", intensity: float = 1_000_000.0,
         range: float = 20.0, shadows: bool = False) -> Lamp:
    """A lamp at ``position``."""
    return Lamp(_vector(position, "a lamp's position"), color, float(intensity), float(range), shadows)


def spot(position=(0.0, 3.0, 3.0), target=(0.0, 0.0, 0.0), *, color="white",
         intensity: float = 1_000_000.0, range: float = 20.0, angle: float = math.radians(30.0),
         shadows: bool = False) -> Spot:
    """A spotlight at ``position`` aimed at ``target``."""
    return Spot(_vector(position, "a spot's position"), _vector(target, "a spot's target"), color,
                float(intensity), float(range), float(angle), shadows)


# -- textures and materials ------------------------------------------------


@dataclass(frozen=True, eq=False)
class Texture:
    """Pixels a material wears, and where they come from."""

    #: A maker, an image, or a picture.
    source: object
    #: The size of a picture, in the units it was drawn in.
    width: float | None = None
    height: float | None = None
    #: Pixels a unit, on top of the frame's own scale: more for a surface
    #: the camera comes close to.
    density: float = 1.0

    def describe(self) -> str:
        if _is_maker(self.source):
            worn = f"{type(self.source).__name__.lower()} {self.width:g} by {self.height:g}"
        elif isinstance(self.source, _native.Image):
            worn = f"image {self.source.width} by {self.source.height}"
        else:
            worn = f"picture {self.width:g} by {self.height:g}"
        return worn if self.density == 1.0 else f"{worn} at density {self.density:g}"


def _is_maker(value) -> bool:
    return callable(getattr(value, "_paint", None))


def texture(source, width: float | None = None, height: float | None = None, *,
            density: float = 1.0) -> Texture:
    """What a material wears: a maker, an image, or a picture and its size.

    A maker is painted, at its own size, whenever the world wearing it is.
    """
    if isinstance(source, Texture):
        return source if density == 1.0 else replace(source, density=float(density))
    if not density > 0:
        raise ValueError("a texture has more than zero pixels a unit")
    if _is_maker(source):
        return Texture(source, float(source.width), float(source.height), float(density))
    if isinstance(source, _native.Image):
        return Texture(source, None, None, float(density))
    if isinstance(source, _native.Picture):
        if width is None or height is None:
            raise TypeError("a picture has no size of its own: give texture(picture, width, height), "
                            "or the graphics that drew it")
        return Texture(source, float(width), float(height), float(density))
    if isinstance(source, str):
        raise TypeError(f"a texture is the maker itself, not the name '{source}': pass the graphics, page or world")
    raise TypeError(f"a texture is a maker, an image or a picture, not {source!r}")


# The builders under names their own arguments do not hide.
_as_texture = texture


@dataclass(frozen=True, eq=False)
class Material:
    """What a surface is made of."""

    #: The surface's colour, multiplied with ``texture`` where there is one.
    color: object = "white"
    texture: Texture | None = None
    #: The colour of the light the surface gives off, or ``None`` for none.
    emissive: object | None = None
    #: How strongly it gives that light off; past one is what a bloom spreads.
    emissive_strength: float = 1.0
    #: Where the surface gives off light: bright where the texture is.
    emissive_texture: Texture | None = None
    metallic: float = 0.0
    roughness: float = 0.5
    #: A drawing of how rough the surface is: white is ``roughness``,
    #: black is mirror smooth.
    roughness_texture: Texture | None = None
    #: A drawing of where the surface is metal: white is ``metallic``,
    #: black is not metal at all.
    metallic_texture: Texture | None = None
    #: A drawing of how high the surface stands: white is raised, and
    #: lit as raised.
    relief: Texture | None = None
    #: How far white stands above black, in units of the relief's drawing.
    relief_depth: float = 1.0
    #: How far a sharp edge of the relief is rounded over, in the same units.
    relief_shoulder: float = 0.0
    #: An unlit surface shows its colour as it is, whatever the lights.
    unlit: bool = False
    #: A double sided surface is drawn, and lit, from behind too.
    double_sided: bool = False
    #: ``opaque``, ``blend``, or a threshold under which the surface is cut away.
    alpha: str | float = "opaque"

    def _glow(self) -> Vector:
        """The light given off, in linear red, green and blue."""
        emissive = self.emissive
        if emissive is None:
            if self.emissive_texture is None:
                return (0.0, 0.0, 0.0)
            emissive = "white"
        red, green, blue, _ = _color(emissive)
        return tuple(_linear(part) * self.emissive_strength for part in (red, green, blue))

    def describe(self) -> str:
        notes = [_hex(self.color)]
        if self.texture is not None:
            notes.append(f"wearing {self.texture.describe()}")
        if any(self._glow()):
            notes.append(f"glowing {_numbers(self._glow())}")
        if self.emissive_texture is not None:
            notes.append(f"where {self.emissive_texture.describe()} is bright")
        notes.append(f"metallic {self.metallic:g} roughness {self.roughness:g}")
        if self.roughness_texture is not None:
            notes.append(f"rough as {self.roughness_texture.describe()} is white")
        if self.metallic_texture is not None:
            notes.append(f"metal where {self.metallic_texture.describe()} is white")
        if self.relief is not None:
            notes.append(f"raised {self.relief_depth:g} where {self.relief.describe()} is white, "
                         f"over a shoulder of {self.relief_shoulder:g}")
        if self.unlit:
            notes.append("unlit")
        if self.double_sided:
            notes.append("double sided")
        if self.alpha != "opaque":
            notes.append("blended" if self.alpha == "blend" else f"cut under alpha {self.alpha:g}")
        return ", ".join(notes)


def material(color="white", *, texture=None, emissive=None, emissive_strength: float = 1.0,
             emissive_texture=None, metallic: float | None = None, roughness: float | None = None,
             roughness_texture=None, metallic_texture=None, relief=None, relief_depth: float = 1.0,
             relief_shoulder: float = 0.0, unlit: bool = False, double_sided: bool = False,
             alpha: str | float = "opaque") -> Material:
    """A material; every texture and ``relief`` take what :func:`texture` takes.

    A surface is half rough and not metal unless told otherwise. Where a
    drawing says how rough or how metallic it is, the number is what the
    drawing's white stands for, and is one unless given.
    """
    if isinstance(alpha, str):
        if alpha not in ("opaque", "blend"):
            raise ValueError(f"'{alpha}' is not how a material uses alpha: use opaque, blend, "
                             "or a threshold from 0 to 1")
    else:
        alpha = float(alpha)
    _color(color)
    worn = lambda source: None if source is None else _as_texture(source)  # noqa: E731
    if metallic is None:
        metallic = 0.0 if metallic_texture is None else 1.0
    if roughness is None:
        roughness = 0.5 if roughness_texture is None else 1.0
    return Material(color, worn(texture), emissive, float(emissive_strength), worn(emissive_texture),
                    float(metallic), float(roughness), worn(roughness_texture), worn(metallic_texture),
                    worn(relief), float(relief_depth), float(relief_shoulder), bool(unlit),
                    bool(double_sided), alpha)


_as_material = material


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
        ``normals`` each point faces the way its triangles do.
        """
        positions = [_vector(point, "a point") for point in positions]
        indices = [int(index) for index in indices]
        if len(indices) % 3 or any(not 0 <= index < len(positions) for index in indices):
            raise ValueError(f"a mesh's indices are whole triangles over its {len(positions)} points")
        if normals is None:
            normals = _facing(positions, indices)
        else:
            normals = [_vector(normal, "a normal") for normal in normals]
        if uvs is None:
            uvs = [(0.0, 0.0)] * len(positions)
        else:
            uvs = [(float(u), float(v)) for u, v in uvs]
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
        return (self.kind, *self.measures)

    def describe(self) -> str:
        if self.kind == "triangles":
            positions, _, _, indices = self.measures
            packed = struct.pack(f"<{len(positions) * 3}f", *(part for point in positions for part in point))
            return f"mesh of {len(positions)} points in {len(indices) // 3} triangles {zlib.crc32(packed):08x}"
        return f"{self.kind} {' by '.join(f'{measure:g}' for measure in self.measures)}"


def _facing(positions: list[Vector], indices: list[int]) -> list[Vector]:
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
    at: Vector = (0.0, 0.0, 0.0)
    rotation: Quaternion = (0.0, 0.0, 0.0, 1.0)
    scale: Vector = (1.0, 1.0, 1.0)
    key: str | None = None

    def placed(self, *, at=None, rotate=None, scale=None, key: str | None = None) -> "Object":
        """This object somewhere else: what is given replaces where it was, how it was turned and its size."""
        if scale is not None:
            scale = (float(scale),) * 3 if isinstance(scale, (int, float)) else _vector(scale, "a scale")
        return replace(
            self,
            at=self.at if at is None else _vector(at, "where an object is"),
            rotation=self.rotation if rotate is None else _rotation(rotate),
            scale=self.scale if scale is None else scale,
            key=self.key if key is None else str(key),
        )

    def describe(self, key: str) -> str:
        placed = [f"at {_numbers(self.at)}"]
        if self.rotation != (0.0, 0.0, 0.0, 1.0):
            placed.append(f"turned {_numbers(self.rotation)}")
        if self.scale != (1.0, 1.0, 1.0):
            placed.append(f"scaled {_numbers(self.scale)}")
        return f"object {key}: {self.mesh.describe()} {' '.join(placed)}\n  {self.material.describe()}"


def shape(mesh: Mesh, *, at=(0.0, 0.0, 0.0), rotate=None, scale=1.0, key: str | None = None,
          material: Material | None = None, **look) -> Object:
    """An object of any mesh.

    ``rotate`` is three turns about x, y and z, or a quaternion as
    :func:`turn` makes one; ``scale`` is one number or one an axis. What
    it is made of is a :class:`Material`, or the arguments of
    :func:`material` given here directly.
    """
    if not isinstance(mesh, Mesh):
        raise TypeError(f"an object's shape is a Mesh, not {mesh!r}")
    if material is None:
        made = _as_material(**look)
    elif look:
        made = _as_material(**{**_look(material), **look})
    else:
        made = material
    scale = (float(scale),) * 3 if isinstance(scale, (int, float)) else _vector(scale, "a scale")
    return Object(mesh, made, _vector(at, "where an object is"),
                  (0.0, 0.0, 0.0, 1.0) if rotate is None else _rotation(rotate), scale,
                  None if key is None else str(key))


def group(*things, at=(0.0, 0.0, 0.0), rotate=None, scale: float = 1.0, key: str | None = None) -> list[Object]:
    """Objects moved as one body: each keeps its own place within the group, and the group is placed.

    The group is scaled, then turned about its own origin, then moved
    to ``at``. With a ``key`` each object's key is that of the group, a
    stroke, and its own.
    """
    at = _vector(at, "where a group is")
    turned = (0.0, 0.0, 0.0, 1.0) if rotate is None else _rotation(rotate)
    scale = float(scale)
    placed: list[Object] = []

    def take(thing) -> None:
        if thing is None:
            return
        if isinstance(thing, Object):
            x, y, z = _turned(tuple(part * scale for part in thing.at), turned)
            own = thing.key if thing.key is not None else f"#{len(placed)}"
            placed.append(replace(
                thing, at=(x + at[0], y + at[1], z + at[2]), rotation=_after(thing.rotation, turned),
                scale=tuple(part * scale for part in thing.scale),
                key=thing.key if key is None else f"{key}/{own}"))
        elif isinstance(thing, (list, tuple)) or hasattr(thing, "__next__"):
            for inner in thing:
                take(inner)
        else:
            raise TypeError(f"a group is made of objects, not {thing!r}")

    take(things)
    return placed


def _look(made: Material) -> dict:
    return {name: getattr(made, name) for name in Material.__dataclass_fields__}


def sheet(width: float, height: float, **placed) -> Object:
    """A flat sheet facing the viewer, textured edge to edge with the texture's top up."""
    return shape(Mesh("rectangle", (float(width), float(height))), **placed)


def box(width: float, height: float, depth: float, **placed) -> Object:
    """A box."""
    return shape(Mesh("box", (float(width), float(height), float(depth))), **placed)


def sphere(radius: float, **placed) -> Object:
    """A ball."""
    return shape(Mesh("sphere", (float(radius),)), **placed)


def cylinder(radius: float, height: float, **placed) -> Object:
    """A cylinder standing along y."""
    return shape(Mesh("cylinder", (float(radius), float(height))), **placed)


def torus(radius: float, tube: float, **placed) -> Object:
    """A ring lying flat, ``radius`` from its centre to the middle of a tube ``tube`` thick."""
    return shape(Mesh("torus", (float(tube), float(radius))), **placed)


def bent(width: float, height: float, angle: float, *, columns: int = 48, **placed) -> Object:
    """A sheet rolled about a vertical axis through ``angle``, as wide along its curve as a flat one.

    A positive angle carries its edges away from the viewer, as a page
    wrapped on a column; a negative one brings them toward the viewer, as
    a screen that surrounds.
    """
    if abs(angle) < 1e-6:
        return sheet(width, height, **placed)
    radius = width / angle
    top, bottom = height / 2.0, -height / 2.0
    points: list[list[Vector]] = [[], []]
    normals: list[list[Vector]] = [[], []]
    for column in range(columns + 1):
        swept = (column / columns - 0.5) * angle
        x, z = radius * math.sin(swept), radius * (math.cos(swept) - 1.0)
        normal = (math.sin(swept), 0.0, math.cos(swept))
        points[0].append((x, top, z))
        points[1].append((x, bottom, z))
        normals[0].append(normal)
        normals[1].append(normal)
    return shape(Mesh.grid(points, normals), **placed)


def relief(width: float, height: float, depth: Callable[[float, float], float], *, columns: int = 32,
           rows: int = 32, **placed) -> Object:
    """A sheet whose points are pushed toward the viewer by ``depth(u, v)``.

    ``u`` runs from 0 at the left to 1 at the right and ``v`` from 0 at
    the top to 1 at the bottom, as the texture does.
    """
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
    return shape(Mesh.grid(points, normals), **placed)


def _unit(x: float, y: float, z: float, otherwise: Vector = (0.0, 0.0, 1.0)) -> Vector:
    length = math.sqrt(x * x + y * y + z * z)
    return (x / length, y / length, z / length) if length > 1e-12 else otherwise


def _cross(a: Vector, b: Vector) -> Vector:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def lathe(profile: Sequence[Sequence[float]], *, segments: int = 48, **placed) -> Object:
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
    return shape(Mesh.triangles(positions, indices, normals, uvs), **placed)


def parametric(point: Callable[[float, float], Sequence[float]], *, columns: int = 64, rows: int = 24,
               **placed) -> Object:
    """A surface through ``point(u, v)`` for u and v from 0 to 1, textured edge to edge.

    Its front is the side from which u runs to the right while v runs
    down. Each point faces the way the surface does there, so a surface
    that closes on itself shows no seam.
    """
    step = 1e-4
    points, normals = [], []
    for row in range(rows + 1):
        line, facing_line = [], []
        for column in range(columns + 1):
            u, v = column / columns, row / rows
            line.append(_vector(point(u, v), "a point of a surface"))
            right, left = point(u + step, v), point(u - step, v)
            under, above = point(u, v + step), point(u, v - step)
            along = (right[0] - left[0], right[1] - left[1], right[2] - left[2])
            down = (under[0] - above[0], under[1] - above[1], under[2] - above[2])
            facing_line.append(_unit(*_cross(down, along)))
        points.append(line)
        normals.append(facing_line)
    return shape(Mesh.grid(points, normals), **placed)


def polyhedron(points: Sequence[Sequence[float]], faces: Sequence[Sequence[int]], **placed) -> Object:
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
    return shape(Mesh.triangles(positions, indices, normals, uvs), **placed)


def dodecahedron(radius: float, **placed) -> Object:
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
    return polyhedron(corners, faces, **placed)


# -- the scene -------------------------------------------------------------


@dataclass(frozen=True, eq=False)
class Scene:
    """Everything a render of the world shows."""

    objects: tuple[Object, ...] = ()
    lights: tuple = ()
    camera: Camera = Camera()
    #: What is seen where no object is, or ``None`` to leave the frame
    #: see-through there for what a composition puts under the world.
    background: object | None = None
    #: Light that reaches every surface from every side.
    ambient: float = 80.0
    ambient_color: object = "white"
    #: How strongly bright light spreads past its edges, or ``None`` for none.
    bloom: float | None = None
    #: How light brighter than a screen can show is brought into range.
    #: ``none`` keeps an unlit texture exactly the colours it was drawn in.
    tonemap: str = "tony"

    def _keys(self) -> list[str]:
        """Each object's key: its own, or its place among the objects."""
        keys = [item.key if item.key is not None else f"#{index}" for index, item in enumerate(self.objects)]
        repeated = {key for key in keys if keys.count(key) > 1}
        if repeated:
            raise ValueError(f"two objects in the scene are keyed '{sorted(repeated)[0]}'")
        return keys

    def _worn(self) -> dict[str, Texture]:
        """Every drawing the scene's materials wear, under the name it is rasterised by.

        A drawing is named for the first object that wears it and the part
        it plays there, and shared by every object that wears it.
        """
        named: dict[str, Texture] = {}
        seen: dict[tuple, str] = {}
        for key, item in zip(self._keys(), self.objects):
            for part, worn in _parts(item.material):
                if worn is None:
                    continue
                identity = _identity(worn)
                if identity not in seen:
                    seen[identity] = f"{key} {part}"
                    named[seen[identity]] = worn
        return named

    def _makers(self) -> list:
        """The makers the scene's materials wear."""
        found = []
        for worn in self._worn().values():
            if _is_maker(worn.source) and not any(worn.source is seen for seen in found):
                found.append(worn.source)
        return found

    def _painted(self, painter) -> "Scene":
        """This scene with every maker it wears replaced by what the maker made."""
        def flat(worn: Texture | None) -> Texture | None:
            if worn is None or not _is_maker(worn.source):
                return worn
            return replace(worn, source=painter.content(worn.source))

        objects = []
        for item in self.objects:
            made = item.material
            objects.append(replace(item, material=replace(
                made, texture=flat(made.texture), emissive_texture=flat(made.emissive_texture),
                roughness_texture=flat(made.roughness_texture), metallic_texture=flat(made.metallic_texture),
                relief=flat(made.relief))))
        return replace(self, objects=tuple(objects))

    def _maps(self) -> tuple[dict, dict[str, tuple]]:
        """The scene as the renderer reads it, and the textures it names.

        Each texture is ``("drawing", name)`` for a drawing as it is,
        ``("surface", rough, metal)`` for the map of roughness and metal
        made from one or two drawings, or ``("relief", name, depth,
        shoulder)`` for the normals made from a drawing of heights; the
        names are those of :meth:`_worn`.
        """
        names = {_identity(worn): name for name, worn in self._worn().items()}
        named = lambda worn: None if worn is None else names[_identity(worn)]  # noqa: E731
        textures: dict[str, tuple] = {}

        def wear(*made) -> str:
            name = " ".join(str(part) for part in made)
            textures[name] = made
            return name

        objects = []
        for key, item in zip(self._keys(), self.objects):
            made = item.material
            rough, metal, raised = named(made.roughness_texture), named(made.metallic_texture), named(made.relief)
            objects.append({
                "key": key, "mesh": item.mesh._lower(), "translation": item.at,
                "rotation": item.rotation, "scale": item.scale,
                "material": {
                    "color": _color(made.color),
                    "texture": None if made.texture is None else wear("drawing", named(made.texture)),
                    "emissive": made._glow(),
                    "emissive_texture": (None if made.emissive_texture is None
                                         else wear("drawing", named(made.emissive_texture))),
                    "metallic": made.metallic, "roughness": made.roughness,
                    "surface_texture": None if rough is None and metal is None else wear("surface", rough, metal),
                    "normal_texture": (None if raised is None
                                       else wear("relief", raised, made.relief_depth, made.relief_shoulder)),
                    "unlit": made.unlit, "double_sided": made.double_sided, "alpha": made.alpha,
                },
            })
        lowered = {
            "camera": self.camera._lower(),
            "background": (0.0, 0.0, 0.0, 0.0) if self.background is None else _color(self.background),
            "ambient": {"color": _color(self.ambient_color), "brightness": self.ambient},
            "lights": [light._lower() for light in self.lights],
            "objects": objects,
            "bloom": self.bloom,
            "tonemap": self.tonemap,
        }
        return lowered, textures

    def _lower(self) -> dict:
        """The scene as the renderer reads it."""
        return self._maps()[0]

    def describe(self) -> str:
        """The scene as text, for reading and for comparing."""
        notes = ["background " + ("none" if self.background is None else _hex(self.background)),
                 f"ambient {_hex(self.ambient_color)} {self.ambient:g}", f"tonemap {self.tonemap}"]
        if self.bloom is not None:
            notes.append(f"bloom {self.bloom:g}")
        lines = ["scene " + ", ".join(notes), self.camera.describe()]
        lines += [light.describe() for light in self.lights]
        lines += [item.describe(key) for key, item in zip(self._keys(), self.objects)]
        return "\n".join(lines)


def _parts(made: Material) -> tuple:
    """The drawings a material wears, each with the part it plays."""
    return (("color", made.texture), ("glow", made.emissive_texture), ("rough", made.roughness_texture),
            ("metal", made.metallic_texture), ("relief", made.relief))


def _identity(worn: Texture) -> tuple:
    return (id(worn.source), worn.width, worn.height, worn.density)


def scene(*things, camera: Camera | None = None, background=None, ambient: float = 80.0,
          ambient_color="white", bloom: float | None = None, tonemap: str = "tony") -> Scene:
    """A scene of objects and lights, in any order; lists of them are taken apart and ``None`` is skipped."""
    objects: list[Object] = []
    lights: list = []
    seen = camera

    def take(thing) -> None:
        nonlocal seen
        if thing is None:
            return
        if isinstance(thing, Object):
            objects.append(thing)
        elif isinstance(thing, (Sun, Lamp, Spot)):
            lights.append(thing)
        elif isinstance(thing, Camera):
            seen = thing
        elif isinstance(thing, (list, tuple)) or hasattr(thing, "__next__"):
            for inner in thing:
                take(inner)
        else:
            raise TypeError(f"a scene is made of objects, lights and a camera, not {thing!r}")

    take(things)
    if tonemap not in TONEMAPS:
        raise ValueError(f"'{tonemap}' is not a tonemap: use {', '.join(TONEMAPS)}")
    if background is not None:
        _color(background)
    made = Scene(tuple(objects), tuple(lights), seen or Camera(), background, float(ambient),
                 ambient_color, None if bloom is None else float(bloom), tonemap)
    made._keys()
    return made


# -- rendering -------------------------------------------------------------


class World:
    """A maker: the scene it was last handed, rendered ``width`` by ``height`` units.

    ``scale`` is pixels a unit on top of the scale of whatever shows the
    world, for a world shown smaller than it should be rendered. A world
    keeps its renderer, and what it last rasterised and worked out, so
    that a drawing it wears that has not changed is not drawn again.
    """

    def __init__(self, width: float, height: float, *, scale: float = 1.0):
        if not (width > 0 and height > 0 and scale > 0):
            raise ValueError("a world is more than zero units each way, at more than zero pixels a unit")
        self.width, self.height, self.scale = float(width), float(height), float(scale)
        #: The scene shown, as :meth:`render` was last given it.
        self.scene: Scene | None = None
        self._renderer: _native.World | None = None
        # What each drawing was last rasterised from, how, and the image that gave.
        self._rasters: dict[str, tuple] = {}
        # What each map was last worked out from, and the image that gave.
        self._kept_maps: dict[str, tuple] = {}

    def render(self, scene: Scene) -> None:
        """Sets the scene the world shows from now on."""
        if not isinstance(scene, Scene):
            raise TypeError(f"a world renders a Scene, as scene(...) makes one, not {scene!r}")
        self.scene = scene

    def image(self, scale: float = 1.0, time: float = 0.0) -> _native.Image:
        """The world rendered on its own, at ``scale`` pixels a unit on top of its own scale."""
        from .painter import Painter

        return Painter(time, scale).content(self)

    def _paint(self, painter) -> "Staged":
        if self.scene is None:
            raise ValueError("a world shown before it was given a scene: call world.render(scene) in draw()")
        return Staged(self, self.scene._painted(painter))

    def _pixels(self, worn: Texture, name: str, scale: float, exact: bool) -> _native.Image:
        source = worn.source
        if isinstance(source, _native.Image):
            return source
        how = (worn.width, worn.height, scale * worn.density, exact)
        drawn = self._rasters.get(name)
        if drawn is not None and drawn[1] == how and drawn[0] == source:
            return drawn[2]
        if source.surfaces():
            # What a world wears is drawn off the frame's device and handed to
            # the world as pixels, and a composition is a texture on that device.
            raise ValueError("a world wears a drawing that shows a composition, which is made on the frame's "
                             "graphics device and does not reach a world's textures: show the composition "
                             "in the frame, or let the world wear the drawing without it")
        image = _native.render_cpu(source, worn.width, worn.height, scale * worn.density, None, exact)
        # The picture is kept as it was when it was drawn, since the one given
        # can be drawn on further.
        self._rasters[name] = (source.copy(), how, image)
        return image

    def _map(self, name: str, made: tuple, drawings: dict[str, _native.Image], scale: float) -> _native.Image:
        """The image a texture of the scene shows, worked out again only when what it is made from changed."""
        kind = made[0]
        if kind == "drawing":
            return drawings[made[1]]
        if kind == "surface":
            given = (None if made[1] is None else drawings[made[1]],
                     None if made[2] is None else drawings[made[2]])
        else:
            # Depth and shoulder are in units of the drawing; the map is in its
            # pixels, of which there are `scale` a unit.
            given = (drawings[made[1]], made[2] * scale, made[3] * scale)
        before = self._kept_maps.get(name)
        if before is not None and _same(before[0], given):
            return before[1]
        image = _native.surface_map(*given) if kind == "surface" else _native.relief_map(*given)
        self._kept_maps[name] = (given, image)
        return image

    def _render(self, scene: Scene, scale: float, exact: bool) -> _native.Image:
        """A scene whose drawings are pictures and images, rendered at ``scale`` pixels a unit.

        A picture is rasterised on the CPU at that scale times its
        texture's density; with ``exact`` that is the reference
        rasteriser, whose pixels are the same on every machine.
        """
        worn = scene._worn()
        drawings = {name: self._pixels(texture, name, scale, exact) for name, texture in worn.items()}
        lowered, textures = scene._maps()
        images = {}
        for name, made in textures.items():
            density = scale * worn[made[1]].density if made[0] == "relief" else scale
            images[name] = self._map(name, made, drawings, density)
        for kept, used in ((self._rasters, worn), (self._kept_maps, textures)):
            for name in [name for name in kept if name not in used]:
                del kept[name]
        pixels = (max(1, math.ceil(self.width * scale)), max(1, math.ceil(self.height * scale)))
        if self._renderer is None:
            self._renderer = _native.World(*pixels)
        return self._renderer.render(lowered, images, *pixels)


@dataclass(frozen=True, eq=False)
class Staged:
    """A world's scene as painted at one time, every drawing it wears already made."""

    world: World
    scene: Scene

    def image(self, scale: float = 1.0, exact: bool = True) -> _native.Image:
        """The scene rendered, at ``scale`` pixels a unit on top of the world's own scale."""
        return self.world._render(self.scene, scale * self.world.scale, exact)


def _same(before: tuple, now: tuple) -> bool:
    """Whether two lists of what a map was made from are the same images and the same numbers."""
    return len(before) == len(now) and all(
        was is given if isinstance(given, _native.Image) else was == given for was, given in zip(before, now))
