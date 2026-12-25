"""What an object is made of: its colour, its shine, and the drawings it wears."""

from __future__ import annotations

import math
from dataclasses import dataclass, fields, replace
from typing import TYPE_CHECKING, Any, TypeAlias

from sigil import _angle as angles
from sigil import _native
from sigil import compositor as composition
from sigil._checked import Vector, endless, number
from sigil._drawn import Drawing
from sigil.color import Color
from sigil.signals import Readable
from sigil.signals import owner as owners
from .thing import Amount, SceneThing, Shade, Size, Switch, words
from .values import _brightness, _color, _hex, _linear, _numbers, _read_color

__all__ = ["Material", "MaterialThing", "NORMALS", "Texture", "material", "texture"]


#: What a word of a material takes: a colour or a drawing, or a signal or a computed of one.
Tint: TypeAlias = Color | Readable[Any]
Drawn: TypeAlias = "Texture | Drawing | Readable[Any]"


@dataclass(frozen=True, eq=False)
class Texture:
    """Pixels a material wears, and where they come from."""

    #: A maker, a composition, an image, or a picture.
    source: object
    #: The size of a picture or a composition, in the units it was drawn in.
    width: float | None = None
    height: float | None = None
    #: Pixels a unit, on top of the frame's own pixel ratio: more for a
    #: surface the camera comes close to.
    density: float = 1.0

    def _size(self) -> tuple[float, float]:
        """How large it is in its own units. An image's pixel is a unit, since it has no others."""
        held = self.source
        return (held.width, held.height) if isinstance(held, _native.Image) else (self.width, self.height)

    def _identity(self) -> tuple:
        """What tells one drawing at one size and density from another."""
        return (id(self.source), self.width, self.height, self.density)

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


def _is_drawing(value) -> bool:
    """Whether a value is of the kinds :func:`texture` takes, where a colour may stand too."""
    return isinstance(value, (Texture, _native.Image, _native.Picture, composition.Node)) or _is_maker(value)


def _extent(node: composition.Node) -> tuple[float, float]:
    """The size of the makers a composition shows, the widest and the tallest of them; nothing when it shows none."""
    if isinstance(node, composition.Shown):
        return (float(getattr(node.maker, "width", None) or 0.0), float(getattr(node.maker, "height", None) or 0.0))
    sizes = [_extent(inner) for inner in node._inputs_of()]
    return (max((width for width, _ in sizes), default=0.0), max((height for _, height in sizes), default=0.0))


def texture(source: Texture | Drawing, width: float | None = None, height: float | None = None, *,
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


@dataclass(frozen=True, eq=False)
class Material:
    """What a surface is made of, as :func:`material` makes one.

    Each field takes what the argument of its name takes, and is read and
    checked however the material is made. A variant is made as one of any
    dataclass is, with :func:`dataclasses.replace`::

        dull = replace(made, roughness=0.9)

    What is not named there stays as it was, the number beside a drawing
    among it: a surface that was no metal is given ``metallic=1`` beside its
    ``metallic_texture``, so that the drawing's white stands for metal.
    """

    #: The surface's colour, multiplied with ``color_texture`` where there is one.
    color: object = "white"
    color_texture: Texture | None = None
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
    #: How the alpha of the colour is read, as glTF says it: ``opaque`` leaves
    #: it unread, ``blend`` shows what is behind through it, and ``mask`` cuts
    #: the surface away where it is less than ``alpha_cutoff``.
    alpha_mode: str = "opaque"
    #: The least alpha that is seen where ``alpha_mode`` is ``mask``.
    alpha_cutoff: float = 0.5
    #: How strongly a surface that is not metal mirrors what it faces head
    #: on: 1 is what its ``ior`` gives, 0 a surface that mirrors nothing.
    specular: float = 1.0
    #: The colour of what a surface that is not metal mirrors head on.
    specular_color: object = "white"
    #: The index of refraction, how much the material slows light: how
    #: strongly it mirrors head on and how far it bends what is seen
    #: through it. 1.5 is glass and most plastics, 1.33 water.
    ior: float = 1.5
    #: How much there is of a clear layer over the surface, as lacquer is.
    clearcoat: float = 0.0
    #: How rough that layer is, apart from the surface under it.
    clearcoat_roughness: float = 0.0
    #: Drawings of how much of the layer there is and of how rough it is:
    #: white is the number above, black none of it.
    clearcoat_texture: Texture | None = None
    clearcoat_roughness_texture: Texture | None = None
    #: A normal map of the layer alone. Without one it lies smooth over
    #: whatever the surface under it is shaped as.
    clearcoat_normal_texture: Texture | None = None
    #: How much of the light that is not mirrored goes through, so that
    #: what is behind the surface is seen, bent and blurred by its roughness.
    transmission: float = 0.0
    #: A drawing of where it does: white is ``transmission``, black lets none through.
    transmission_texture: Texture | None = None
    #: How much of the light on the back of the surface is scattered out of
    #: its front, as through paper or a leaf.
    diffuse_transmission: float = 0.0
    #: How thick the body under the surface is, in the units of its mesh,
    #: so that it grows with the object's ``scale``; 0 is a thin sheet,
    #: which bends and colours nothing.
    thickness: float = 0.0
    #: How far light goes through that body before it has taken on
    #: ``attenuation_color``, in the scene's units.
    attenuation_distance: float = math.inf
    attenuation_color: object = "white"
    #: How far the body splits the colours of what is seen through it: 20
    #: over the Abbe number of the glass, so 0 is none, and heavy flint is 0.8.
    dispersion: float = 0.0
    #: How far the shine is drawn out along one direction, as on brushed metal.
    anisotropy: float = 0.0
    #: That direction, in radians anticlockwise from the way the surface's
    #: texture runs across it.
    anisotropy_rotation: float = 0.0
    #: Which way and how far it is drawn out at every point, as glTF has it:
    #: the way in red and green, as a normal map says one along the surface,
    #: turned by ``anisotropy_rotation``, and in blue how far, where white is
    #: ``anisotropy``.
    anisotropy_texture: Texture | None = None
    #: The colour of the soft shine of fibres seen along the surface, as on
    #: velvet; black is none.
    sheen_color: object = "black"
    #: How widely that shine spreads from the edge of what is seen.
    sheen_roughness: float = 1.0
    #: A drawing of that colour, multiplied with ``sheen_color``. Where nothing is drawn there is no sheen.
    sheen_color_texture: Texture | None = None
    #: How much there is of a film over the surface about as thick as a wave
    #: of light is long, whose colours turn with the angle it is seen at, as
    #: on a soap bubble, on oil or on heated steel.
    iridescence: float = 0.0
    #: The film's index of refraction. 1.33 is water, and 1.3 glTF's.
    iridescence_ior: float = 1.3
    #: How thick the film is, in nanometres.
    iridescence_thickness: float = 400.0
    #: Drawings of how much of a film there is and of how thick it is: white
    #: is the number above, black none of it.
    iridescence_texture: Texture | None = None
    iridescence_thickness_texture: Texture | None = None

    def __post_init__(self):
        given = self.__dict__
        for name, left, read in _FIELDS:
            value = given[name]
            # A material is made for every object of a frame, and most of its fields are left as they are.
            if value is not left:
                object.__setattr__(self, name, read(name, value))
        if self.relief is not None and self.normal_texture is not None:
            raise ValueError("a surface is shaped by its relief or by its normal_texture: give one of the two")

    def _alpha(self) -> str | float:
        """How the alpha is read as the renderer takes it: a word, or the number under which the surface is cut away."""
        return self.alpha_cutoff if self.alpha_mode == "mask" else self.alpha_mode

    def _layers(self) -> dict:
        """What the surface is beyond its colour and its shine, as the renderer reads it; nothing of what it is not."""
        layers: dict = {}
        if self.specular != 1.0:
            layers["specular"] = self.specular
        if self.specular_color is not Material.specular_color and _tint(self.specular_color) != (1.0, 1.0, 1.0):
            layers["specular_color"] = _color(self.specular_color)
        if self.ior != 1.5:
            layers["ior"] = self.ior
        if self.clearcoat != 0.0:
            layers["clearcoat"] = {"factor": self.clearcoat, "roughness": self.clearcoat_roughness}
        if self.transmission != 0.0 or self.diffuse_transmission != 0.0:
            layers["transmission"] = {
                "factor": self.transmission, "diffuse": self.diffuse_transmission, "thickness": self.thickness,
                "attenuation_distance": self.attenuation_distance,
                "attenuation_color": _color(self.attenuation_color), "dispersion": self.dispersion,
            }
        if self.anisotropy != 0.0:
            layers["anisotropy"] = {"strength": self.anisotropy, "rotation": self.anisotropy_rotation}
        if self.sheen_color is not Material.sheen_color and _tint(self.sheen_color) != (0.0, 0.0, 0.0):
            layers["sheen"] = {"color": _color(self.sheen_color), "roughness": self.sheen_roughness}
        if self.iridescence != 0.0:
            layers["iridescence"] = {
                "factor": self.iridescence, "ior": self.iridescence_ior, "thickness": self.iridescence_thickness,
            }
        return layers

    def _layers_described(self) -> list[str]:
        layers, notes = self._layers(), []
        if "specular" in layers:
            notes.append(f"specular {self.specular:g}")
        if "specular_color" in layers:
            notes.append(f"mirroring {_hex(_tint(self.specular_color))}")
        if "ior" in layers:
            notes.append(f"ior {self.ior:g}")
        if "clearcoat" in layers:
            notes.append(f"clearcoat {self.clearcoat:g} roughness {self.clearcoat_roughness:g}")
            notes += self._drawn("clearcoat_texture", "coated where {} is white")
            notes += self._drawn("clearcoat_roughness_texture", "its coat rough as {} is white")
            notes += self._drawn("clearcoat_normal_texture", "its coat facing as {} says")
        if "transmission" in layers:
            if self.transmission > 0.0:
                notes.append(f"transmission {self.transmission:g}")
                notes += self._drawn("transmission_texture", "seen through where {} is white")
            if self.diffuse_transmission > 0.0:
                notes.append(f"diffuse transmission {self.diffuse_transmission:g}")
            if self.thickness > 0.0:
                notes.append(f"{self.thickness:g} thick")
            if self.attenuation_distance < math.inf:
                notes.append(f"{_hex(_tint(self.attenuation_color))} through {self.attenuation_distance:g}")
            if self.dispersion > 0.0:
                notes.append(f"dispersion {self.dispersion:g}")
        if "anisotropy" in layers:
            notes.append(f"anisotropy {self.anisotropy:g}" + (
                f" turned {math.degrees(self.anisotropy_rotation):.6g}deg" if self.anisotropy_rotation else ""))
            notes += self._drawn("anisotropy_texture", "along the ways {} says")
        if "sheen" in layers:
            notes.append(f"sheen {_hex(_tint(self.sheen_color))} roughness {self.sheen_roughness:g}")
            notes += self._drawn("sheen_color_texture", "its sheen coloured by {}")
        if "iridescence" in layers:
            notes.append(f"iridescence {self.iridescence:g} in a film {self.iridescence_thickness:g}nm thick of ior "
                         f"{self.iridescence_ior:g}")
            notes += self._drawn("iridescence_texture", "its film where {} is white")
            notes += self._drawn("iridescence_thickness_texture", "its film thick as {} is white")
        return notes

    def _drawn(self, name: str, said: str) -> list[str]:
        """What a drawing says, where there is one."""
        drawing = getattr(self, name)
        return [] if drawing is None else [said.format(drawing.describe())]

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
        if self.color_texture is not None:
            notes.append(f"wearing {self.color_texture.describe()}")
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
        notes += self._layers_described()
        if self.unlit:
            notes.append("unlit")
        if self.double_sided:
            notes.append("double sided")
        if self.alpha_mode != "opaque":
            notes.append("blended" if self.alpha_mode == "blend" else f"cut under alpha {self.alpha_cutoff:g}")
        return ", ".join(notes)


def _share(name: str, amount: float) -> float:
    return number(name, amount, "a number from 0 to 1", least=0.0, most=1.0)


def _attenuation(name: str, distance: float) -> float:
    distance = endless(name, distance)
    if not distance > 0.0:
        raise ValueError("a material's attenuation_distance is more than 0 units, or math.inf for a body that "
                         f"colours nothing, not {distance!r}")
    return distance


def _alpha_mode(name: str, mode: str) -> str:
    if mode not in ("opaque", "mask", "blend"):
        raise ValueError(f"{mode!r} is not an '{name}': use opaque, blend, or mask, "
                         "which cuts the surface away under its alpha_cutoff")
    return mode


def _worn(name: str, source) -> Texture | None:
    return None if source is None else texture(source)


#: How each field of a material is read, by its name.
_READ = {
    **dict.fromkeys(("color", "specular_color", "attenuation_color", "sheen_color"),
                    lambda _, color: _read_color(color)),
    "emissive": lambda _, color: None if color is None else _read_color(color),
    "emissive_strength": lambda name, times: _brightness(name, times, "times its colour"),
    **dict.fromkeys(("color_texture", "emissive_texture", "roughness_texture", "metallic_texture", "relief",
                     "normal_texture", "clearcoat_texture", "clearcoat_roughness_texture", "clearcoat_normal_texture",
                     "transmission_texture", "anisotropy_texture", "sheen_color_texture", "iridescence_texture",
                     "iridescence_thickness_texture"), _worn),
    **dict.fromkeys(("metallic", "roughness", "specular", "clearcoat", "clearcoat_roughness", "transmission",
                     "diffuse_transmission", "anisotropy", "sheen_roughness", "iridescence", "alpha_cutoff"), _share),
    **dict.fromkeys(("relief_depth", "relief_shoulder"), lambda _, units: float(units)),
    **dict.fromkeys(("unlit", "double_sided"), lambda _, said: bool(said)),
    "alpha_mode": _alpha_mode,
    **dict.fromkeys(("ior", "iridescence_ior"),
                    lambda name, ior: number(name, ior, "an index of refraction, 1 or more", least=1.0)),
    "iridescence_thickness": lambda name, thick: number(name, thick, "a number of nanometres, 0 or more", least=0.0),
    "dispersion": lambda name, split: number(name, split, "20 over the Abbe number of a glass, 0 or more", least=0.0),
    "thickness": lambda name, units: number(name, units, "a number of units, 0 or more", least=0.0),
    "attenuation_distance": _attenuation,
    "anisotropy_rotation": angles.read,
}

#: Each field of a material with what it is when it is left as it is, and how it is read when it is not.
_FIELDS = tuple((field.name, field.default, _READ[field.name]) for field in fields(Material))


class MaterialThing(SceneThing, Material):
    """A :class:`Material` made in the body of a component, whose words are assigned to: ``steel.roughness = 0.2``."""

    _value, _reads, _unsaid = Material, _READ, words(Material)
    _goes_in = "a material is worn by a body, as in sphere(1, material=...)"
    _stands = False
    _together = frozenset({"relief", "normal_texture"})
    _called = "material"

    if TYPE_CHECKING:
        color: Shade
        color_texture: Any
        emissive: Shade
        emissive_strength: Size
        emissive_texture: Any
        metallic: Size
        roughness: Size
        roughness_texture: Any
        metallic_texture: Any
        relief: Any
        relief_depth: Size
        relief_shoulder: Size
        normal_texture: Any
        unlit: Switch
        double_sided: Switch
        alpha_mode: Any
        alpha_cutoff: Size
        specular: Size
        specular_color: Shade
        ior: Size
        clearcoat: Size
        clearcoat_roughness: Size
        clearcoat_texture: Any
        clearcoat_roughness_texture: Any
        clearcoat_normal_texture: Any
        transmission: Size
        transmission_texture: Any
        diffuse_transmission: Size
        thickness: Size
        attenuation_distance: Size
        attenuation_color: Shade
        dispersion: Size
        anisotropy: Size
        anisotropy_rotation: Size
        anisotropy_texture: Any
        sheen_color: Shade
        sheen_roughness: Size
        sheen_color_texture: Any
        iridescence: Size
        iridescence_ior: Size
        iridescence_thickness: Size
        iridescence_texture: Any
        iridescence_thickness_texture: Any


def material(color: Tint = "white", *, color_texture: Drawn | None = None, emissive: Tint | None = None,
             emissive_strength: Amount = 1.0, emissive_texture: Drawn | None = None, metallic: Amount | None = None,
             roughness: Amount | None = None, roughness_texture: Drawn | None = None,
             metallic_texture: Drawn | None = None, relief: Drawn | None = None, relief_depth: Amount = 1.0,
             relief_shoulder: Amount = 0.0, normal_texture: Drawn | None = None, unlit: bool | Readable[Any] = False,
             double_sided: bool | Readable[Any] = False, alpha_mode: str | Readable[Any] = "opaque",
             alpha_cutoff: Amount = 0.5, specular: Amount = 1.0, specular_color: Tint = "white", ior: Amount = 1.5,
             clearcoat: Amount | None = None, clearcoat_roughness: Amount | None = None,
             clearcoat_texture: Drawn | None = None, clearcoat_roughness_texture: Drawn | None = None,
             clearcoat_normal_texture: Drawn | None = None, transmission: Amount | None = None,
             transmission_texture: Drawn | None = None, diffuse_transmission: Amount = 0.0, thickness: Amount = 0.0,
             attenuation_distance: Amount = math.inf, attenuation_color: Tint = "white",
             dispersion: Amount = 0.0, anisotropy: Amount | None = None, anisotropy_rotation: Amount | str = 0.0,
             anisotropy_texture: Drawn | None = None, sheen_color: Tint | None = None, sheen_roughness: Amount = 1.0,
             sheen_color_texture: Drawn | None = None, iridescence: Amount | None = None,
             iridescence_ior: Amount = 1.3, iridescence_thickness: Amount = 400.0,
             iridescence_texture: Drawn | None = None,
             iridescence_thickness_texture: Drawn | None = None) -> MaterialThing:
    """A material; every texture and ``relief`` take what :func:`texture` takes.

    ``relief`` is a drawing of heights and ``normal_texture`` one of the
    ways the surface faces, and a surface is shaped by one of the two.

    A surface is half rough and not metal unless told otherwise. Where a
    drawing says how much there is of something, the number beside it is what
    the drawing's white stands for, and is one unless given: of
    ``roughness_texture`` and ``metallic_texture``, and of each drawing of
    the layers below.

    ``alpha_mode`` is how the alpha of the colour is read: ``opaque`` leaves
    it unread, ``blend`` shows what is behind through it, and ``mask`` cuts
    the surface away where it is less than ``alpha_cutoff``, which says
    nothing in the other two.

    The rest are glTF's material extensions, each doing nothing until it
    is given. The amounts and the roughnesses are from 0 to 1.

    - ``clearcoat`` is a clear layer over the surface with a shine of its
      own, as rough as ``clearcoat_roughness``: lacquer, a glaze.
      ``clearcoat_texture`` draws where there is one, and
      ``clearcoat_roughness_texture`` how rough it is.
      ``clearcoat_normal_texture`` is a normal map of the layer and not of
      what is under it, as :func:`sigil.surface.normal` makes one: the fine
      cracks of a glaze.
    - ``transmission`` lets light through, as glass does, and what is
      behind is seen through the surface, blurred by its ``roughness``,
      where ``transmission_texture`` is white.
      ``thickness`` is how much of the body it goes through, in the units of
      the mesh, which bends it by the ``ior``; white light has become
      ``attenuation_color`` after ``attenuation_distance`` of the body, so a
      body with no thickness colours nothing. ``dispersion`` has such a body
      bend blue further than red, by 20 over the Abbe number of its glass.
      ``diffuse_transmission`` lets the light
      on its back out at its front in the surface's colour, with nothing seen
      through it, as paper does.
    - ``anisotropy`` draws the shine out along one direction, as on brushed
      metal: the way the texture runs across the surface, turned
      anticlockwise by ``anisotropy_rotation``, in radians or as CSS text
      such as ``"45deg"``. The texture of a :func:`~sigil.world.sphere`
      runs round the point that faces the viewer. ``anisotropy_texture``
      says at every point which way and how far, and
      :func:`sigil.surface.brushed` makes one that follows the outlines of
      a drawing.
    - ``sheen_color`` is the soft shine of fibres seen along the surface, as
      on velvet, spread as widely as ``sheen_roughness`` says, which is 1
      unless given, where glTF has 0. ``sheen_color_texture`` draws its
      colour, in place of ``sheen_color`` or multiplied with it.
    - ``iridescence`` is a thin film over the surface, of an
      ``iridescence_ior`` and as many nanometres thick as
      ``iridescence_thickness`` says, whose colours turn with the angle:
      soap, oil, heated steel. ``iridescence_texture`` draws where it is and
      ``iridescence_thickness_texture`` how thick, white being the whole of
      it.
    - ``specular``, ``specular_color`` and ``ior`` are how strongly and in
      what colour a surface that is not metal mirrors what it faces head on.

    In the body of a component it answers a material that is there from then
    on: each word takes a signal or a computed, and is assigned to. Worn by
    several bodies it is one, and a change of it shows on them all.
    """
    if metallic is None:
        metallic = 0.0 if metallic_texture is None else 1.0
    if roughness is None:
        roughness = 0.5 if roughness_texture is None else 1.0
    if clearcoat is None:
        clearcoat = 0.0 if clearcoat_texture is None else 1.0
    if clearcoat_roughness is None:
        clearcoat_roughness = 0.0 if clearcoat_roughness_texture is None else 1.0
    if transmission is None:
        transmission = 0.0 if transmission_texture is None else 1.0
    if anisotropy is None:
        anisotropy = 0.0 if anisotropy_texture is None else 1.0
    if sheen_color is None:
        sheen_color = "black" if sheen_color_texture is None else "white"
    if iridescence is None:
        iridescence = 0.0 if iridescence_texture is None and iridescence_thickness_texture is None else 1.0
    return (MaterialThing if owners._place is owners.BODY else Material)(
        color=color, color_texture=color_texture, emissive=emissive, emissive_strength=emissive_strength,
        emissive_texture=emissive_texture, metallic=metallic, roughness=roughness,
        roughness_texture=roughness_texture, metallic_texture=metallic_texture, relief=relief,
        relief_depth=relief_depth, relief_shoulder=relief_shoulder, normal_texture=normal_texture, unlit=unlit,
        double_sided=double_sided, alpha_mode=alpha_mode, alpha_cutoff=alpha_cutoff, specular=specular,
        specular_color=specular_color, ior=ior, clearcoat=clearcoat, clearcoat_roughness=clearcoat_roughness,
        clearcoat_texture=clearcoat_texture, clearcoat_roughness_texture=clearcoat_roughness_texture,
        clearcoat_normal_texture=clearcoat_normal_texture, transmission=transmission,
        transmission_texture=transmission_texture, diffuse_transmission=diffuse_transmission, thickness=thickness,
        attenuation_distance=attenuation_distance, attenuation_color=attenuation_color, dispersion=dispersion, anisotropy=anisotropy,
        anisotropy_rotation=anisotropy_rotation, anisotropy_texture=anisotropy_texture, sheen_color=sheen_color,
        sheen_roughness=sheen_roughness, sheen_color_texture=sheen_color_texture,
        iridescence=iridescence, iridescence_ior=iridescence_ior, iridescence_thickness=iridescence_thickness,
        iridescence_texture=iridescence_texture, iridescence_thickness_texture=iridescence_thickness_texture)


def _tint(color) -> Vector:
    """The red, green and blue of a colour whose alpha says nothing."""
    return _color(color)[:3]


def _amounts_in(channels: str) -> str:
    """The shader of a map with a drawing for each of these ``channels`` in which white is all of an amount."""
    amounts = [f"sample(input{channels.index(channel)}, uv).r" if channel in channels else "1.0" for channel in "rgb"]
    return f"""
fn shade(uv: vec2<f32>) -> vec4<f32> {{
    return vec4<f32>({", ".join(amounts)}, 1.0);
}}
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
    let climb = params.depth * frame.pixel_ratio * 0.5;
    let facing = normalize(vec3<f32>(-(right - left) * climb, -(above - below) * climb, 1.0));
    return vec4<f32>(facing * 0.5 + vec3<f32>(0.5), 1.0);
}
"""
