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

import functools
import math
import struct
import zlib
from dataclasses import dataclass, replace
from typing import Callable, Iterable, Sequence

from . import _angle as angles
from . import _instances as many
from . import _native
from . import compositor as composition
from ._bound import bind
from ._device import device
from ._numpy import numpy as np
from .color import in_range
from .painter import Painter, Staged, sources

__all__ = [
    "Mesh", "Object", "Scene", "bent", "box", "camera", "cylinder", "dodecahedron", "facing", "group",
    "instances", "lamp", "lathe", "lumens", "material", "parametric", "polyhedron", "relief", "scene", "shape",
    "sheet", "sphere", "spot", "sun", "texture", "torus", "turn", "World",
]

Vector = tuple[float, float, float]
Quaternion = tuple[float, float, float, float]

#: How light brighter than a screen can show may be brought into range. ``reinhard`` takes red, green and blue each on
#: its own, which pales a bright colour, and ``reinhard-luminance`` how bright the colour is, which keeps its hue;
#: ``neutral`` is the Khronos group's curve, which leaves a colour nearly as it is until it nears white.
TONEMAPS = ("none", "reinhard", "reinhard-luminance", "aces", "agx", "tony", "neutral")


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
    parts = in_range("a colour", tuple(float(part) for part in value))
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


def _depth(near: float, far: float, orthographic: float | None) -> tuple[float, float]:
    """A camera's ``near`` and ``far`` as numbers with a depth between them."""
    near, far = float(near), float(far)
    if not (math.isfinite(far) and far > 0.0):
        raise ValueError(f"a camera's far is a finite number of more than 0, not {far!r}")
    if not (math.isfinite(near) and (near > 0.0 or orthographic is not None)):
        raise ValueError(f"a camera's near is a finite number of more than 0, not {near!r}")
    if near >= far:
        raise ValueError(f"a camera's near is less than its far, and {near!r} is not less than {far!r}")
    return near, far


def camera(position=(0.0, 0.0, 5.0), target=(0.0, 0.0, 0.0), *, up=(0.0, 1.0, 0.0),
           fov: float = math.radians(45.0), near: float = 0.1, far: float = 1000.0,
           orthographic: float | None = None) -> Camera:
    """A camera at ``position`` looking at ``target``.

    What is nearer than ``near`` is not seen, nor with ``orthographic``
    what is further off than ``far``. With a perspective what lies past
    ``far`` is seen, lit and shaded as the rest is.
    """
    near, far = _depth(near, far, orthographic)
    return Camera(_vector(position, "a camera's position"), _vector(target, "a camera's target"),
                  _vector(up, "a camera's up"), float(fov), near, far,
                  None if orthographic is None else float(orthographic))


def facing(height: float, *, fov: float = math.radians(35.0), target=(0.0, 0.0, 0.0),
           near: float = 0.1, far: float = 1000.0) -> Camera:
    """A camera in front of ``target`` at the distance from which ``height`` units there fill the frame.

    A sheet as tall as ``height`` standing at the target is then exactly
    as tall as the frame, so what it wears is seen at the size it was
    drawn until something moves.
    """
    near, far = _depth(near, far, None)
    x, y, z = _vector(target, "a camera's target")
    distance = (height / 2.0) / math.tan(fov / 2.0)
    return Camera((x, y, z + distance), (x, y, z), (0.0, 1.0, 0.0), float(fov), near, far)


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


def _reach(distance: float | None) -> str:
    return "" if distance is None else f" reaching {distance:g}"


def _range(distance: float | None) -> float | None:
    if distance is None:
        return None
    if not distance > 0:
        raise ValueError(f"a light's range is more than 0, or None for a light with no end, not {distance!r}")
    return None if math.isinf(distance) else float(distance)


@dataclass(frozen=True)
class Lamp:
    """Light from a point in every direction."""

    position: Vector = (0.0, 2.0, 2.0)
    color: object = "white"
    #: In lumens.
    intensity: float = 1_000_000.0
    #: How far off the light has been brought smoothly to nothing, or
    #: ``None`` for a light that falls off with the square of the distance
    #: and has no end.
    range: float | None = None
    shadows: bool = False

    def _lower(self) -> dict:
        return {"kind": "point", "position": self.position, "color": _color(self.color),
                "intensity": self.intensity, "range": self.range, "shadows": self.shadows}

    def describe(self) -> str:
        return (f"lamp at {_numbers(self.position)} {_hex(self.color)} {self.intensity:g} lumens"
                + _reach(self.range) + (" casting shadows" if self.shadows else ""))


@dataclass(frozen=True)
class Spot:
    """A cone of light from a point toward a target."""

    position: Vector = (0.0, 3.0, 3.0)
    target: Vector = (0.0, 0.0, 0.0)
    color: object = "white"
    #: In lumens.
    intensity: float = 1_000_000.0
    #: How far off the light has been brought to nothing, as a lamp's.
    range: float | None = None
    #: How far off its axis the light is still whole, in radians; four
    #: fifths of the outer angle where it is ``None``.
    inner_cone_angle: float | None = None
    #: How far off its axis the light ends, in radians.
    outer_cone_angle: float = math.radians(30.0)
    shadows: bool = False

    def _inner(self) -> float:
        return 0.8 * self.outer_cone_angle if self.inner_cone_angle is None else self.inner_cone_angle

    def _lower(self) -> dict:
        return {"kind": "spot", "position": self.position, "target": self.target,
                "color": _color(self.color), "intensity": self.intensity, "range": self.range,
                "inner_cone_angle": self._inner(), "outer_cone_angle": self.outer_cone_angle,
                "shadows": self.shadows}

    def describe(self) -> str:
        inner, outer = math.degrees(self._inner()), math.degrees(self.outer_cone_angle)
        return (f"spot at {_numbers(self.position)} toward {_numbers(self.target)} {_hex(self.color)} "
                f"{self.intensity:g} lumens{_reach(self.range)} whole within {inner:.6g}deg and gone by {outer:.6g}deg"
                + (" casting shadows" if self.shadows else ""))


def sun(direction=(-1.0, -1.0, -1.0), *, color="white", illuminance: float = 10_000.0,
        shadows: bool = False) -> Sun:
    """Sunlight travelling along ``direction``."""
    return Sun(_vector(direction, "a sun's direction"), color, float(illuminance), shadows)


def lamp(position=(0.0, 2.0, 2.0), *, color="white", intensity: float = 1_000_000.0,
         range: float | None = None, shadows: bool = False) -> Lamp:
    """A lamp at ``position``, whose light falls off with the square of the distance.

    With a ``range`` it is brought smoothly to nothing that far off.
    """
    return Lamp(_vector(position, "a lamp's position"), color, float(intensity), _range(range), shadows)


def lumens(illuminance: float, distance: float) -> float:
    """The ``intensity`` with which a lamp or a spot delivers ``illuminance`` lux ``distance`` units away.

    A light is then stated by what it does to its subject, in the unit a
    sun is, wherever it stands: ``lamp(place, intensity=lumens(5000, 4))``
    lights what is four units off as a sun of 5000 lux does. The width of
    a spot's cone changes neither.
    """
    if not distance > 0:
        raise ValueError(f"a light delivers its light more than 0 units away, not {distance!r}")
    # A lamp's lumens go out over a whole ball, and a spot's are counted as if they did.
    return float(illuminance) * 4.0 * math.pi * float(distance) ** 2


def spot(position=(0.0, 3.0, 3.0), target=(0.0, 0.0, 0.0), *, color="white",
         intensity: float = 1_000_000.0, range: float | None = None,
         inner_cone_angle: float | str | None = None, outer_cone_angle: float | str = math.radians(30.0),
         shadows: bool = False) -> Spot:
    """A spotlight at ``position`` aimed at ``target``; ``range`` is as a lamp's.

    Its light is whole as far off the way it is aimed as
    ``inner_cone_angle`` and falls to nothing at ``outer_cone_angle``, each
    half as wide as its cone is and given in radians or as CSS text, such
    as ``"22deg"``. An inner angle of 0 is an edge that is soft from the
    middle on, one as wide as the outer a hard edge; left out, it is four
    fifths of the outer.
    """
    outer = angles.read("outer_cone_angle", outer_cone_angle)
    if not 0 < outer < math.pi / 2:
        raise ValueError(f"a spot's outer_cone_angle is more than 0 and less than 90deg, not {outer_cone_angle!r}")
    inner = None if inner_cone_angle is None else angles.read("inner_cone_angle", inner_cone_angle)
    if inner is not None and not 0 <= inner <= outer:
        raise ValueError("a spot's inner_cone_angle is from 0 to its outer_cone_angle, "
                         f"{math.degrees(outer):.6g}deg, not {inner_cone_angle!r}")
    return Spot(_vector(position, "a spot's position"), _vector(target, "a spot's target"), color,
                float(intensity), _range(range), inner, outer, shadows)


# -- textures and materials ------------------------------------------------


@dataclass(frozen=True, eq=False)
class Texture:
    """Pixels a material wears, and where they come from."""

    #: A maker, a composition, an image, or a picture.
    source: object
    #: The size of a picture or a composition, in the units it was drawn in.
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
        elif isinstance(self.source, composition.Node):
            worn = f"composition {self.width:g} by {self.height:g}"
        else:
            worn = f"picture {self.width:g} by {self.height:g}"
        return worn if self.density == 1.0 else f"{worn} at density {self.density:g}"


def _is_maker(value) -> bool:
    return callable(getattr(value, "_paint", None))


def _extent(node: composition.Node) -> tuple[float, float]:
    """The size of the makers a composition shows, the widest and the tallest of them; nothing when it shows none."""
    if isinstance(node, composition.Shown):
        return (float(getattr(node.maker, "width", None) or 0.0), float(getattr(node.maker, "height", None) or 0.0))
    sizes = [_extent(inner) for inner in node._inputs_of()]
    return (max((width for width, _ in sizes), default=0.0), max((height for _, height in sizes), default=0.0))


def texture(source, width: float | None = None, height: float | None = None, *,
            density: float = 1.0) -> Texture:
    """What a material wears: a maker, a composition, an image, or a picture and its size.

    A maker is painted, at its own size, whenever the world wearing it is.
    A composition is as large as the makers in it unless told otherwise,
    and one of none, as a generated fill is, is given its size here.
    """
    if isinstance(source, Texture):
        return source if density == 1.0 else replace(source, density=float(density))
    if not density > 0:
        raise ValueError("a texture has more than zero pixels a unit")
    if _is_maker(source):
        return Texture(source, float(source.width), float(source.height), float(density))
    if isinstance(source, _native.Image):
        return Texture(source, None, None, float(density))
    if isinstance(source, composition.Node):
        if width is None or height is None:
            width, height = _extent(source)
        if not (width > 0 and height > 0):
            raise TypeError("a composition that shows no maker has no size of its own: "
                            "give texture(composition, width, height)")
        return Texture(source, float(width), float(height), float(density))
    if isinstance(source, _native.Picture):
        if width is None or height is None:
            raise TypeError("a picture has no size of its own: give texture(picture, width, height), "
                            "or the graphics that drew it")
        return Texture(source, float(width), float(height), float(density))
    if isinstance(source, str):
        raise TypeError(f"a texture is the maker itself, not the name '{source}': pass the graphics, page or world")
    raise TypeError(f"a texture is a maker, a composition, an image or a picture, not {source!r}")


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
    #: A normal map, as glTF has them: which way the surface faces at
    #: every point, each part carried from -1..1 into 0..1, with red to
    #: the right of the drawing, green toward its top and blue out of it.
    normal_texture: Texture | None = None
    #: An unlit surface shows its colour as it is, whatever the lights and
    #: the scene's exposure and, where the scene has no bloom, its tonemap.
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
        if self.normal_texture is not None:
            notes.append(f"facing as {self.normal_texture.describe()} says")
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
             relief_shoulder: float = 0.0, normal_texture=None, unlit: bool = False, double_sided: bool = False,
             alpha: str | float = "opaque") -> Material:
    """A material; every texture and ``relief`` take what :func:`texture` takes.

    ``relief`` is a drawing of heights and ``normal_texture`` one of the
    ways the surface faces, and a surface is shaped by one of the two.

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
    if relief is not None and normal_texture is not None:
        raise ValueError("a surface is shaped by its relief or by its normal_texture: give one of the two")
    worn = lambda source: None if source is None else _as_texture(source)  # noqa: E731
    if metallic is None:
        metallic = 0.0 if metallic_texture is None else 1.0
    if roughness is None:
        roughness = 0.5 if roughness_texture is None else 1.0
    return Material(color, worn(texture), emissive, float(emissive_strength), worn(emissive_texture),
                    float(metallic), float(roughness), worn(roughness_texture), worn(metallic_texture),
                    worn(relief), float(relief_depth), float(relief_shoulder), worn(normal_texture),
                    bool(unlit), bool(double_sided), alpha)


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
    at: Vector = (0.0, 0.0, 0.0)
    rotation: Quaternion = (0.0, 0.0, 0.0, 1.0)
    scale: Vector = (1.0, 1.0, 1.0)
    key: str | None = None
    #: Where the body is drawn within the object's own placement, when it is drawn at many places.
    instances: "Instances | None" = None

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
        if self.instances is not None:
            placed.append(self.instances.describe())
        return f"object {key}: {self.mesh.describe()} {' '.join(placed)}\n  {self.material.describe()}"


def shape(mesh: Mesh, *, at=(0.0, 0.0, 0.0), rotate=None, scale=1.0, key: str | None = None,
          material: Material | None = None, **look) -> Object:
    """An object of any mesh.

    ``rotate`` is three turns about x, y and z, or a quaternion as
    :func:`turn` makes one; ``scale`` is one number or one an axis. What
    it is made of is a :class:`Material`, or the arguments of
    :func:`material` given here directly, or both: an argument then stands
    in place of what the material says.
    """
    if not isinstance(mesh, Mesh):
        raise TypeError(f"an object's shape is a Mesh, not {mesh!r}")
    if material is None:
        made = _as_material(**look)
    elif look:
        kept = _look(material)
        for amount in ("metallic", "roughness"):
            # The number beside a drawing is what its white stands for, not the one the drawing takes the place of.
            if look.get(f"{amount}_texture") is not None and getattr(material, f"{amount}_texture") is None:
                del kept[amount]
        made = _as_material(**{**kept, **look})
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


class Instances:
    """The places one body is drawn at, and its colour at each, as :func:`instances` reads them."""

    __slots__ = ("_places", "_colors", "_native")

    def __init__(self, places, colors):
        self._places, self._colors = places, colors
        self._native = _native.Instances(places, colors)

    def __len__(self) -> int:
        return len(self._native)

    def describe(self) -> str:
        held = self._places.tobytes() + (b"" if self._colors is None else self._colors.tobytes())
        colored = "" if self._colors is None else " each in its colour"
        return f"at {len(self)} places{colored} {zlib.crc32(held):08x}"


def instances(body: Object | Mesh, at, *, rotate=(0.0, 0.0, 0.0), scale=1.0, color=None,
              key: str | None = None) -> Object:
    """One body at many places, given as arrays, as one object of the scene.

    ``body`` is a shape and what it is made of, such as ``sphere(0.1,
    roughness=0.3)``. ``at`` is an array of ``(x, y, z)``, a row for each
    place. ``rotate`` is three turns about x, y and z, or a quaternion,
    and ``scale`` a number, one for all or a row for each; ``scale`` may
    be three a place, one an axis, too. ``color`` is a colour for each
    place in place of the material's: an array of three or four numbers
    from 0 to 1 a row, or a list of colours.

    The renderer draws bodies of one mesh together, however many there
    are. Colours are told apart as a screen shows them, a byte a channel,
    and each is made ready the first frame it is seen in: bodies that take
    their colours from a palette cost less to recolour than ones that never
    repeat a colour. An object made once and shown every frame has its
    arrays read once.

    What comes back is an object: ``placed()`` and :func:`group` move all
    of them as one.
    """
    if isinstance(body, Mesh):
        body = shape(body)
    if not isinstance(body, Object):
        raise TypeError(f"instances() draws an object or a Mesh, not {body!r}")
    if body.instances is not None or (body.at, body.rotation, body.scale) != (
            (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0)):
        raise ValueError("instances() says where each body is: give it one with no at, rotate or scale of its own")
    placed = many.places(at, 3)
    count = len(placed)
    rows = np.empty((count, 10), np.float32)
    rows[:, :3] = placed
    rows[:, 3:7] = many.rotations(rotate, count)
    rows[:, 7:] = many.scales(scale, count, 3)
    colors = None if color is None else many.colors("color", color, count)
    return replace(body, instances=Instances(rows, colors), key=body.key if key is None else str(key))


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
    #: How many times brighter what is lit, and what gives off light, is
    #: seen, before the bloom and the tonemap. The background and unlit
    #: surfaces keep their colours.
    exposure: float = 1.0
    #: How strongly bright light spreads past its edges, or ``None`` for none.
    bloom: float | None = None
    #: How light brighter than a screen can show is brought into range.
    #: The background and unlit surfaces keep their colours under every
    #: tonemap, unless there is a bloom, which the whole frame's follows.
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

    def _staged(self, painter) -> tuple[dict, dict[str, object]]:
        """The scene as the renderer reads it, and what each texture it names is.

        A texture is an image, or the name of a surface among the
        painter's: a drawing at the size and density it is worn at, the
        map of roughness and metal made from one or two drawings, or the
        normals made from a drawing of heights. Each of those is a
        composition, so it is made on the graphics device and read there.
        """
        worn = self._worn()
        names = {_identity(texture): name for name, texture in worn.items()}
        shown: dict[str, composition.Node] = {}
        wears: dict[str, object] = {}

        def source(texture: Texture) -> composition.Node:
            """A drawing as a composition reads it: itself, the maker painted, or the picture or image held."""
            if isinstance(texture.source, composition.Node):
                return texture.source
            name = names[_identity(texture)]
            if name not in shown:
                held = texture.source
                shown[name] = composition.Source(painter.name(held) if _is_maker(held) else painter.hold(held))
            return shown[name]

        def surface(node: composition.Node, sized: Texture) -> str:
            """The surface a composition makes at the size and density a drawing is worn at."""
            held = sized.source
            # An image's pixel is a unit, since it has no others.
            width, height = (held.width, held.height) if isinstance(held, _native.Image) else (
                sized.width, sized.height)
            name = painter.show(node, width, height, sized.density, "texture")
            wears[name] = name
            return name

        def drawing(texture: Texture | None) -> str | None:
            if texture is None:
                return None
            if isinstance(texture.source, _native.Image):
                name = "image of " + names[_identity(texture)]
                wears[name] = texture.source
                return name
            return surface(source(texture), texture)

        def surface_map(rough: Texture | None, metal: Texture | None) -> str | None:
            sized = rough or metal
            if sized is None:
                return None
            # A drawing left out counts as white everywhere, which leaves
            # the material's own number to stand alone.
            amounts = [composition.solid("white") if texture is None else source(texture)
                       for texture in (rough, metal)]
            return surface(composition.shader(_SURFACE_MAP, *amounts), sized)

        def normals(made: Material) -> str | None:
            if made.normal_texture is not None:
                return surface(source(made.normal_texture), made.normal_texture)
            if made.relief is None:
                return None
            heights = source(made.relief)
            if made.relief_shoulder > 0:
                # A blur of this spread rounds an edge over the shoulder.
                heights = heights.blurred(made.relief_shoulder / 2)
            return surface(composition.shader(NORMALS, heights, depth=made.relief_depth), made.relief)

        objects = []
        for key, item in zip(self._keys(), self.objects):
            made = item.material
            objects.append({
                "key": key, "mesh": item.mesh._lower(), "translation": item.at,
                "rotation": item.rotation, "scale": item.scale,
                "instances": None if item.instances is None else item.instances._native,
                "material": {
                    "color": _color(made.color),
                    "texture": drawing(made.texture),
                    "emissive": made._glow(),
                    "emissive_texture": drawing(made.emissive_texture),
                    "metallic": made.metallic, "roughness": made.roughness,
                    "surface_texture": surface_map(made.roughness_texture, made.metallic_texture),
                    "normal_texture": normals(made),
                    "unlit": made.unlit, "double_sided": made.double_sided, "alpha": made.alpha,
                },
            })
        lowered = {
            "camera": self.camera._lower(),
            "background": (0.0, 0.0, 0.0, 0.0) if self.background is None else _color(self.background),
            "ambient": {"color": _color(self.ambient_color), "brightness": self.ambient},
            "lights": [light._lower() for light in self.lights],
            "objects": objects,
            "exposure": self.exposure,
            "bloom": self.bloom,
            "tonemap": self.tonemap,
        }
        return lowered, wears

    def describe(self) -> str:
        """The scene as text, for reading and for comparing."""
        notes = ["background " + ("none" if self.background is None else _hex(self.background)),
                 f"ambient {_hex(self.ambient_color)} {self.ambient:g}", f"tonemap {self.tonemap}"]
        if self.exposure != 1.0:
            notes.append(f"exposure {self.exposure:g}")
        if self.bloom is not None:
            notes.append(f"bloom {self.bloom:g}")
        lines = ["scene " + ", ".join(notes), self.camera.describe()]
        lines += [light.describe() for light in self.lights]
        lines += [item.describe(key) for key, item in zip(self._keys(), self.objects)]
        return "\n".join(lines)


def _parts(made: Material) -> tuple:
    """The drawings a material wears, each with the part it plays."""
    return (("color", made.texture), ("glow", made.emissive_texture), ("rough", made.roughness_texture),
            ("metal", made.metallic_texture), ("relief", made.relief), ("facing", made.normal_texture))


def _identity(worn: Texture) -> tuple:
    return (id(worn.source), worn.width, worn.height, worn.density)


def scene(*things, camera: Camera | None = None, background=None, ambient: float = 80.0,
          ambient_color="white", exposure: float = 1.0, bloom: float | None = None,
          tonemap: str = "tony") -> Scene:
    """A scene of objects and lights, in any order; lists of them are taken apart and ``None`` is skipped.

    ``exposure`` is how many times brighter the light in the scene is
    seen: 0.5 is half of it, which leaves room for what would be brighter
    than white. The background and unlit surfaces keep their colours. It
    also sets the unit the lights are stated in. At 998 a light that
    delivers 1 shows a white matte surface that faces it at 1 part in pi of
    white, so ``scene(..., exposure=998)`` is lit by ``sun(illuminance=2)``
    or ``lamp(place, intensity=lumens(2, 4))``; ``ambient`` and what a
    material gives off are then as many times brighter and are stated as
    many times less.

    ``tonemap`` is the curve that brings light brighter than white into
    range: ``tony``, ``aces`` and ``agx`` as film does, ``neutral`` with a
    colour nearly as it is until it nears white, ``reinhard`` red, green
    and blue each on its own and ``reinhard-luminance`` by how bright the
    colour is, or ``none``, which cuts it off at white. The background and
    unlit surfaces keep their colours under each of them. With a ``bloom``,
    which spreads light brighter than white, the curve is over the whole
    frame once the light has spread, and they are taken through it too.
    """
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
    if not 0 < exposure < math.inf:
        raise ValueError(f"a scene's exposure is more than 0, not {exposure!r}")
    if background is not None:
        _color(background)
    made = Scene(tuple(objects), tuple(lights), seen or Camera(), background, float(ambient),
                 ambient_color, float(exposure), None if bloom is None else float(bloom), tonemap)
    made._keys()
    return made


# -- rendering -------------------------------------------------------------


class World:
    """A maker: the scene it was last handed, rendered ``width`` by ``height`` units.

    ``scale`` is pixels a unit on top of the scale of whatever shows the
    world, for a world shown smaller than it should be rendered. A world
    renders on the graphics device everything else in a frame is drawn
    on: what it wears is read there as textures, and its frame is a
    texture there for whatever shows it.
    """

    def __init__(self, width: float, height: float, *, scale: float = 1.0):
        if not (width > 0 and height > 0 and scale > 0):
            raise ValueError("a world is more than zero units each way, at more than zero pixels a unit")
        self.width, self.height, self.scale = float(width), float(height), float(scale)
        #: The scene shown, as :meth:`render` was last given it.
        self.scene: Scene | None = None
        self._renderer: _native.World | None = None

    def render(self, scene: Scene) -> None:
        """Sets the scene the world shows from now on."""
        if not isinstance(scene, Scene):
            raise TypeError(f"a world renders a Scene, as scene(...) makes one, not {scene!r}")
        self.scene = scene

    def image(self, scale: float = 1.0, time: float = 0.0) -> _native.Image:
        """The world on its own as an image of ``scale`` pixels a unit, read back from the graphics device."""
        painter = Painter(time, scale)
        shown = painter.composition(self)
        return device().render(shown._native(), sources(painter.surfaces, scale), self.width, self.height, scale,
                               time, 0).image()

    def _paint(self, painter) -> "Staged":
        if self.scene is None:
            raise ValueError("a world shown before it was given a scene: call world.render(scene) in draw()")
        return Staged(self, self.scene, *self.scene._staged(painter))

    def _stage(self, lowered: dict, wears: dict[str, object], scale: float) -> _native.World:
        """The renderer readied with a scene at ``scale`` pixels a unit, for a frame on the device to draw."""
        pixels = (max(1, math.ceil(self.width * scale)), max(1, math.ceil(self.height * scale)))
        if self._renderer is None:
            # A world renders on the device everything else in a frame is
            # drawn on, which is what lets each read the other's textures.
            self._renderer = _native.World(device(), *pixels)
            bind(self, self._renderer)
        self._renderer.stage(lowered, wears, *pixels)
        return self._renderer


# A map of roughness, in green, and metal, in blue, from a drawing of each
# in which white is fully rough, or fully metal.
_SURFACE_MAP = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4<f32>(1.0, sample(input0, uv).r, sample(input1, uv).r, 1.0);
}
"""

#: The way a surface faces at every point, from a drawing of how high it
#: stands: white is raised over black by ``depth`` units of the drawing.
#: Each part of the facing is carried from -1..1 into 0..1, with x to the
#: right of the drawing, y toward its top and z out of it.
NORMALS = """
fn height(uv: vec2<f32>) -> f32 { return dot(sample(input0, uv).rgb, vec3<f32>(0.2126, 0.7152, 0.0722)); }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let step = 1.0 / frame.resolution;
    let left = height(uv - vec2<f32>(step.x, 0.0));
    let right = height(uv + vec2<f32>(step.x, 0.0));
    let above = height(uv - vec2<f32>(0.0, step.y));
    let below = height(uv + vec2<f32>(0.0, step.y));
    // A surface that climbs to the right faces left, and one that climbs
    // toward the top of the drawing faces down it.
    let climb = params.depth * frame.scale * 0.5;
    let facing = normalize(vec3<f32>(-(right - left) * climb, -(above - below) * climb, 1.0));
    return vec4<f32>(facing * 0.5 + vec3<f32>(0.5), 1.0);
}
"""
