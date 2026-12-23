"""What an object is made of: its colour, its shine, and the drawings it wears."""

from __future__ import annotations

from dataclasses import dataclass, replace

from sigil import _native
from sigil import compositor as composition
from .values import Vector, _color, _hex, _linear, _numbers

__all__ = ["Material", "NORMALS", "Texture", "material", "texture"]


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
