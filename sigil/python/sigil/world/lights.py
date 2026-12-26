"""The lights of a scene, from one direction, a point, a cone, a rectangle or a disc, and how bright one is where it falls."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar

from sigil import _angle as angles
from sigil._checked import Vector, _vector, count, endless, number
from sigil.color import Color
from sigil.signals import Readable
from .thing import Amount, Angle, Numbers, SceneThing, Shade, Size, Switch, Triple, made, seen, words
from .values import Read, _brightness, _color, _hex, _numbers, _read_color, read_fields

__all__ = [
    "DirectionalLight", "DirectionalLightThing", "DiskLight", "DiskLightThing", "PointLight", "PointLightThing", "RectLight", "RectLightThing",
    "SpotLight", "SpotLightThing", "directional_light", "disk_light", "lumens", "point_light", "rect_light", "spot_light",
]


def _reach(distance: float | None) -> str:
    return "" if distance is None else f" reaching {distance:g}"


def _range(distance: float | None) -> float | None:
    if distance is None:
        return None
    distance = endless("range", distance)
    if not distance > 0:
        raise ValueError(f"a light's range is more than 0, or None for a light with no end, not {distance!r}")
    return None if math.isinf(distance) else distance


def _radius(radius: float) -> float:
    return number("radius", radius, "how large the ball a light comes from is, 0 or more", least=0.0)


def _angular_size(name: str, angle: float | str) -> float:
    size = angles.read(name, angle)
    if not 0 <= size < math.pi:
        raise ValueError(f"a directional light's {name} is from 0 to less than 180deg, not {angle!r}")
    return size


def _samples(name: str, samples: int | None) -> int | None:
    return None if samples is None else count(name, samples, least=1, most=256)


def _bias(name: str, bias: float | None) -> float | None:
    return None if bias is None else number(name, bias, "how many texels a surface is lifted, 0 or more", least=0.0)


def _shadowed(light: DirectionalLight | PointLight | SpotLight | RectLight, lowered: dict) -> dict:
    """A light's description with its shadows, of which only what was stated is said."""
    said = {name: value for name in ("shadow_samples", "shadow_normal_bias") if (value := getattr(light, name)) is not None}
    return {**lowered, "shadows": light.shadows, **said}


def _casting(light: DirectionalLight | PointLight | SpotLight | RectLight | DiskLight) -> str:
    return " casting shadows" if light.shadows else ""


def _ball(radius: float) -> str:
    return "" if radius == 0.0 else f" from a ball of radius {radius:g}"


def _side(shape: str) -> Read:
    """How a size of a shape of light is read."""
    def read(name: str, size: float) -> float:
        size = number(name, size)
        if size <= 0.0:
            raise ValueError(f"a {shape} of light's {name} is more than 0 units, not {size!r}")
        return size

    return read


def _cone(name: str, angle: float | str) -> float:
    """How far off its axis a spot light ends."""
    outer = angles.read(name, angle)
    if not 0 < outer < math.pi / 2:
        raise ValueError(f"a spot light's {name} is more than 0 and less than 90deg, not {angle!r}")
    return outer


def _in(unit: str) -> Read:
    return lambda name, amount: _brightness(name, amount, unit)


def _at(what: str) -> Read:
    return lambda _, point: _vector(point, what)


#: How each field that lights share is read, by its name.
_READ: dict[str, Read] = {
    "color": lambda _, color: _read_color(color), "intensity": _in("lumens"), "range": lambda _, far: _range(far),
    "shadows": lambda _, casts: bool(casts), "radius": lambda _, radius: _radius(radius),
    "shadow_samples": _samples, "shadow_normal_bias": _bias,
}


@dataclass(frozen=True)
class DirectionalLight:
    """Parallel light from far away, travelling along ``direction``."""

    direction: Vector = (-1.0, -1.0, -1.0)
    color: object = "white"
    #: In lux, since light from so far off is as strong everywhere.
    intensity: float = 10_000.0
    #: How wide what gives the light is, seen from the scene, in radians.
    #: The sun is half a degree wide.
    angular_size: float = 0.0
    shadows: bool = False
    #: How many places of a light with a size its shadow is made from, or
    #: ``None`` for as many as serve.
    shadow_samples: int | None = None
    #: How far a surface is lifted off itself before it is asked what shades
    #: it, in texels of the shadow map, or ``None`` for as far as serves.
    shadow_normal_bias: float | None = None

    _reads: ClassVar[Mapping[str, Read]] = {
        **_READ, "direction": _at("a directional light's direction"), "intensity": _in("lux"),
        "angular_size": _angular_size}

    def __post_init__(self) -> None:
        read_fields(self)

    def _lower(self) -> dict:
        return _shadowed(self, {"kind": "directional", "direction": self.direction, "color": _color(self.color),
                                "illuminance": self.intensity, "angular_size": self.angular_size})

    def describe(self) -> str:
        return (f"directional light along {_numbers(self.direction)} {_hex(self.color)} {self.intensity:g} lux"
                + (f" from {math.degrees(self.angular_size):.6g}deg of the sky" if self.angular_size else "") + _casting(self))


@dataclass(frozen=True)
class PointLight:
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
    #: How large the ball is that the light comes from: its shadows are as
    #: soft as such a ball's, and what a smooth surface mirrors of it is
    #: that large.
    radius: float = 0.0
    #: As a directional light's.
    shadow_samples: int | None = None
    shadow_normal_bias: float | None = None

    _reads: ClassVar[Mapping[str, Read]] = {**_READ, "position": _at("a point light's position")}

    def __post_init__(self) -> None:
        read_fields(self)

    def _lower(self) -> dict:
        lowered = {"kind": "point", "position": self.position, "color": _color(self.color),
                   "intensity": self.intensity, "range": self.range}
        lowered = _shadowed(self, lowered)
        return lowered if self.radius == 0.0 else {**lowered, "radius": self.radius}

    def describe(self) -> str:
        return (f"point light at {_numbers(self.position)} {_hex(self.color)} {self.intensity:g} lumens"
                + _ball(self.radius) + _reach(self.range) + _casting(self))


@dataclass(frozen=True)
class SpotLight:
    """A cone of light from a point toward a target."""

    position: Vector = (0.0, 3.0, 3.0)
    target: Vector = (0.0, 0.0, 0.0)
    color: object = "white"
    #: In lumens.
    intensity: float = 1_000_000.0
    #: How far off the light has been brought to nothing, as a point light's.
    range: float | None = None
    #: How far off its axis the light is still whole, in radians; four
    #: fifths of the outer angle where it is ``None``.
    inner_cone_angle: float | None = None
    #: How far off its axis the light ends, in radians.
    outer_cone_angle: float = math.radians(30.0)
    shadows: bool = False
    #: How large the ball is that the light comes from, as a point light's.
    radius: float = 0.0
    #: As a directional light's.
    shadow_samples: int | None = None
    shadow_normal_bias: float | None = None

    _reads: ClassVar[Mapping[str, Read]] = {
        **_READ, "position": _at("a spot light's position"), "target": _at("a spot light's target"),
        "outer_cone_angle": _cone,
        "inner_cone_angle": lambda name, angle: None if angle is None else angles.read(name, angle)}

    def __post_init__(self) -> None:
        read_fields(self)
        inner, outer = self.inner_cone_angle, self.outer_cone_angle
        if inner is not None and not 0 <= inner <= outer:
            raise ValueError("a spot light's inner_cone_angle is from 0 to its outer_cone_angle, "
                             f"{math.degrees(outer):.6g}deg, not {inner!r}")

    def _inner(self) -> float:
        return 0.8 * self.outer_cone_angle if self.inner_cone_angle is None else self.inner_cone_angle

    def _lower(self) -> dict:
        lowered = {"kind": "spot", "position": self.position, "target": self.target,
                   "color": _color(self.color), "intensity": self.intensity, "range": self.range,
                   "inner_cone_angle": self._inner(), "outer_cone_angle": self.outer_cone_angle}
        lowered = _shadowed(self, lowered)
        return lowered if self.radius == 0.0 else {**lowered, "radius": self.radius}

    def describe(self) -> str:
        inner, outer = math.degrees(self._inner()), math.degrees(self.outer_cone_angle)
        return (f"spot light at {_numbers(self.position)} toward {_numbers(self.target)} {_hex(self.color)} "
                f"{self.intensity:g} lumens{_ball(self.radius)}{_reach(self.range)} whole within {inner:.6g}deg and gone by "
                f"{outer:.6g}deg" + _casting(self))


@dataclass(frozen=True)
class RectLight:
    """Light from one face of a rectangle, as a window or a soft box gives."""

    #: The middle of the rectangle.
    position: Vector = (0.0, 3.0, 3.0)
    #: The point its lit face is turned toward.
    target: Vector = (0.0, 0.0, 0.0)
    #: Its size across, which lies level unless it faces straight up or
    #: down, and its size the other way.
    width: float = 1.0
    height: float = 1.0
    color: object = "white"
    #: In lumens, all of them out of the one face: far off it lights what it
    #: faces four times as brightly as a point light of as many does.
    intensity: float = 1_000_000.0
    #: How far off its middle the light has been brought to nothing, as a point light's.
    range: float | None = None
    #: Shadows as soft as the rectangle is large.
    shadows: bool = False
    #: As a directional light's.
    shadow_samples: int | None = None
    shadow_normal_bias: float | None = None

    _reads: ClassVar[Mapping[str, Read]] = {
        **_READ, "position": _at("a rectangle of light's position"), "target": _at("a rectangle of light's target"),
        "width": _side("rectangle"), "height": _side("rectangle")}

    def __post_init__(self) -> None:
        read_fields(self)
        if self.position == self.target:
            raise ValueError("a rectangle of light is turned toward a target that is not where it stands, "
                             f"{_numbers(self.position)}")

    def _lower(self) -> dict:
        return _shadowed(self, {"kind": "rect", "position": self.position, "target": self.target, "width": self.width,
                                "height": self.height, "color": _color(self.color), "intensity": self.intensity,
                                "range": self.range})

    def describe(self) -> str:
        return (f"rectangle of light {self.width:g} by {self.height:g} at {_numbers(self.position)} "
                f"toward {_numbers(self.target)} {_hex(self.color)} {self.intensity:g} lumens" + _reach(self.range)
                + _casting(self))


@dataclass(frozen=True)
class DiskLight:
    """Light from one face of a disc, as a round panel gives."""

    #: The middle of the disc.
    position: Vector = (0.0, 3.0, 3.0)
    #: The point its lit face is turned toward.
    target: Vector = (0.0, 0.0, 0.0)
    radius: float = 0.5
    color: object = "white"
    #: In lumens, all of them out of the one face: far off it lights what it
    #: faces four times as brightly as a point light of as many does.
    intensity: float = 1_000_000.0
    #: How far off its middle the light has been brought to nothing, as a point light's.
    range: float | None = None
    #: Shadows as soft as the disc is large.
    shadows: bool = False
    #: As a directional light's.
    shadow_samples: int | None = None
    shadow_normal_bias: float | None = None

    _reads: ClassVar[Mapping[str, Read]] = {
        **_READ, "position": _at("a disc of light's position"), "target": _at("a disc of light's target"),
        "radius": _side("disc")}

    def __post_init__(self) -> None:
        read_fields(self)
        if self.position == self.target:
            raise ValueError("a disc of light is turned toward a target that is not where it stands, "
                             f"{_numbers(self.position)}")

    def _lower(self) -> dict:
        return _shadowed(self, {"kind": "disk", "position": self.position, "target": self.target,
                                "radius": self.radius, "color": _color(self.color), "intensity": self.intensity,
                                "range": self.range})

    def describe(self) -> str:
        return (f"disc of light of radius {self.radius:g} at {_numbers(self.position)} "
                f"toward {_numbers(self.target)} {_hex(self.color)} {self.intensity:g} lumens" + _reach(self.range)
                + _casting(self))


def _hidden(words: Mapping[str, Any], visible: Any) -> Mapping[str, Any]:
    """The words of a light with the one beside them by which a light that stands is hidden."""
    return {**words, "visible": visible}


class DirectionalLightThing(SceneThing, DirectionalLight):
    """A DirectionalLight made in the body of a component, whose words are assigned to."""

    _value, _reads, _unsaid = DirectionalLight, _hidden(DirectionalLight._reads, seen), _hidden(words(DirectionalLight), True)
    _triples = frozenset({"direction"})
    _called = "directional_light"

    if TYPE_CHECKING:
        direction: Numbers
        color: Shade
        intensity: Size
        angular_size: Angle
        shadows: Switch
        shadow_samples: Size
        shadow_normal_bias: Size
        visible: Switch


class PointLightThing(SceneThing, PointLight):
    """A PointLight made in the body of a component, whose words are assigned to."""

    _value, _reads, _unsaid = PointLight, _hidden(PointLight._reads, seen), _hidden(words(PointLight), True)
    _triples = frozenset({"position"})
    _called = "point_light"

    if TYPE_CHECKING:
        position: Numbers
        color: Shade
        intensity: Size
        range: Size
        shadows: Switch
        shadow_samples: Size
        shadow_normal_bias: Size
        radius: Size
        visible: Switch


class SpotLightThing(SceneThing, SpotLight):
    """A SpotLight made in the body of a component, whose words are assigned to."""

    _value, _reads, _unsaid = SpotLight, _hidden(SpotLight._reads, seen), _hidden(words(SpotLight), True)
    _triples = frozenset({"position", "target"})
    _together = frozenset({"inner_cone_angle", "outer_cone_angle"})
    _called = "spot_light"

    if TYPE_CHECKING:
        position: Numbers
        target: Numbers
        color: Shade
        intensity: Size
        range: Size
        inner_cone_angle: Angle
        outer_cone_angle: Angle
        shadows: Switch
        shadow_samples: Size
        shadow_normal_bias: Size
        radius: Size
        visible: Switch


class RectLightThing(SceneThing, RectLight):
    """A RectLight made in the body of a component, whose words are assigned to."""

    _value, _reads, _unsaid = RectLight, _hidden(RectLight._reads, seen), _hidden(words(RectLight), True)
    _triples = _together = frozenset({"position", "target"})
    _called = "rect_light"

    if TYPE_CHECKING:
        position: Numbers
        target: Numbers
        width: Size
        height: Size
        color: Shade
        intensity: Size
        range: Size
        shadows: Switch
        shadow_samples: Size
        shadow_normal_bias: Size
        visible: Switch


class DiskLightThing(SceneThing, DiskLight):
    """A DiskLight made in the body of a component, whose words are assigned to."""

    _value, _reads, _unsaid = DiskLight, _hidden(DiskLight._reads, seen), _hidden(words(DiskLight), True)
    _triples = _together = frozenset({"position", "target"})
    _called = "disk_light"

    if TYPE_CHECKING:
        position: Numbers
        target: Numbers
        radius: Size
        color: Shade
        intensity: Size
        range: Size
        shadows: Switch
        shadow_samples: Size
        shadow_normal_bias: Size
        visible: Switch


def directional_light(direction: Triple = (-1.0, -1.0, -1.0), *, color: Color | Readable[object] = "white",
                      intensity: Amount = 10_000.0, angular_size: Amount | str = 0.0,
                      shadows: bool | Readable[object] = False, shadow_samples: Amount | None = None,
                      shadow_normal_bias: Amount | None = None,
                      visible: bool | Readable[object] = True) -> DirectionalLightThing:
    """Light from as far off as the sun is, travelling along ``direction``, its ``intensity`` in lux.

    ``angular_size`` is how wide what gives it is, seen from the scene, in
    radians or as CSS text: ``"0.5deg"`` is the sun's, and an overcast sky
    is a good part of it all. With ``shadows`` it casts them, which are
    sharp where a body stands on what it shades and soften away from it as
    much as the light is wide; from a light with no size they are sharp all
    over.

    A shadow is good as it is. ``shadow_samples`` is how many places of a
    light with a size each point is lit from, 128 unless it says otherwise
    and at most 256; for a sun, a lamp and a spot it is rounded up to a
    multiple of eight. More are smoother in a very wide shadow, and cost more.
    ``shadow_normal_bias`` is how many texels of the shadow map a surface is
    lifted off itself, a half unless it says otherwise and 1.8 for a light with
    no size: fewer let a shadow begin closer to what casts it, and too few have
    surfaces shade themselves.

    A light of any kind lights nothing while it is not ``visible``, and
    nothing is made for it when it shines again. That is of one made in the
    body of a component.
    """
    return made("directional_light", DirectionalLight, DirectionalLightThing, direction=direction, color=color,
                intensity=intensity, angular_size=angular_size, shadows=shadows, shadow_samples=shadow_samples,
                shadow_normal_bias=shadow_normal_bias, visible=visible)


def point_light(position: Triple = (0.0, 2.0, 2.0), *, color: Color | Readable[object] = "white",
                intensity: Amount = 1_000_000.0, range: Amount | None = None, radius: Amount = 0.0,
                shadows: bool | Readable[object] = False, shadow_samples: Amount | None = None,
                shadow_normal_bias: Amount | None = None,
                visible: bool | Readable[object] = True) -> PointLightThing:
    """Light from ``position`` in every direction, which falls off with the square of the distance.

    Its ``intensity`` is in lumens. With a ``range`` it is brought smoothly
    to nothing that far off. With a ``radius`` it comes from a ball that
    large: its ``shadows`` soften with how far they fall, and a smooth
    surface mirrors it that large, though dimmer than such a ball would be;
    it lights a matte surface as it would without. What is within the ball,
    such as the bulb it stands for, casts no shadow. ``shadow_samples`` and
    ``shadow_normal_bias`` are as a directional light's.
    """
    return made("point_light", PointLight, PointLightThing, position=position, color=color, intensity=intensity,
                range=range, shadows=shadows, radius=radius, shadow_samples=shadow_samples,
                shadow_normal_bias=shadow_normal_bias, visible=visible)


def lumens(illuminance: float, distance: float, *, width: float | None = None, height: float | None = None,
           radius: float | None = None) -> float:
    """The ``intensity`` with which a light delivers ``illuminance`` lux ``distance`` units away.

    A light is then stated by what it does to its subject, in the unit a
    directional light is, wherever it stands: ``point_light(place,
    intensity=lumens(5000, 4))`` lights what is four units off as a
    directional light of 5000 lux does. The width of a spot light's cone and
    the radius of either change nothing.

    A rectangle of light sends all it has out of one face, and close to it
    a large one is not as bright as a small one of as many lumens, so its
    ``width`` and ``height`` are given here too: ``rect_light(place, width=2,
    height=1, intensity=lumens(5000, 4, width=2, height=1))`` delivers 5000
    lux to what faces its middle four units off. A disc of light is given its
    ``radius`` in the same way, which the ball of a point light or of a spot
    light is not: ``disk_light(place, radius=1, intensity=lumens(5000, 4,
    radius=1))``.
    """
    illuminance = _brightness("illuminance", illuminance, "lux")
    distance = number("distance", distance)
    if not distance > 0:
        raise ValueError(f"a light delivers its light more than 0 units away, not {distance!r}")
    if radius is not None:
        if width is not None or height is not None:
            raise ValueError("a disc of light is stated by its radius and a rectangle by its width and its height: "
                             "give lumens() the one or the other two")
        # What the disc fills of what a surface sees is the square of the sine of the angle it reaches to.
        return illuminance * math.pi * (distance ** 2 + _side("disc")("radius", radius) ** 2)
    if width is None and height is None:
        # A point light's lumens go out over a whole ball, and a spot light's are counted as if they did.
        return illuminance * 4.0 * math.pi * distance ** 2
    if width is None or height is None:
        raise ValueError("a rectangle of light is stated by its width and its height: give lumens() both, "
                         "or neither for a point light or a spot light")
    width, height = _side("rectangle")("width", width), _side("rectangle")("height", height)
    # The share of what a surface sees that the rectangle fills, each part of
    # it counted as far as the surface faces it.
    across, up = width / (2.0 * distance), height / (2.0 * distance)
    wide, tall = math.hypot(1.0, across), math.hypot(1.0, up)
    filled = 2.0 / math.pi * (across / wide * math.atan(up / wide) + up / tall * math.atan(across / tall))
    return illuminance * width * height / filled


def spot_light(position: Triple = (0.0, 3.0, 3.0), target: Triple = (0.0, 0.0, 0.0), *,
               color: Color | Readable[object] = "white", intensity: Amount = 1_000_000.0, range: Amount | None = None,
               inner_cone_angle: Amount | str | None = None, outer_cone_angle: Amount | str = math.radians(30.0),
               radius: Amount = 0.0, shadows: bool | Readable[object] = False,
               shadow_samples: Amount | None = None, shadow_normal_bias: Amount | None = None,
               visible: bool | Readable[object] = True) -> SpotLightThing:
    """A cone of light from ``position`` toward ``target``.

    ``intensity``, ``range``, ``radius`` and what is said of its shadows are
    as a point light's.

    Its light is whole as far off the way it is aimed as
    ``inner_cone_angle`` and falls to nothing at ``outer_cone_angle``, each
    half as wide as its cone is and given in radians or as CSS text, such
    as ``"22deg"``. An inner angle of 0 is an edge that is soft from the
    middle on, one as wide as the outer a hard edge; left out, it is four
    fifths of the outer.
    """
    return made("spot_light", SpotLight, SpotLightThing, position=position, target=target, color=color,
                intensity=intensity, range=range, inner_cone_angle=inner_cone_angle,
                outer_cone_angle=outer_cone_angle, shadows=shadows, radius=radius, shadow_samples=shadow_samples,
                shadow_normal_bias=shadow_normal_bias, visible=visible)


def rect_light(position: Triple = (0.0, 3.0, 3.0), target: Triple = (0.0, 0.0, 0.0), *,
               width: Amount = 1.0, height: Amount = 1.0, color: Color | Readable[object] = "white",
               intensity: Amount = 1_000_000.0, range: Amount | None = None,
               shadows: bool | Readable[object] = False, shadow_samples: Amount | None = None,
               shadow_normal_bias: Amount | None = None,
               visible: bool | Readable[object] = True) -> RectLightThing:
    """Light from one face of a rectangle at ``position``, turned toward ``target``: a window, a soft box, a tube.

    It wraps round what it lights, and a smooth surface mirrors it as a
    rectangle ``width`` by ``height``. The width lies level unless the
    light faces straight up or down. Nothing behind it is lit. Its
    ``shadows`` soften with how far they fall and as much as it is large,
    each way by itself. ``range`` is as a point light's, counted from its
    middle, and :func:`lumens` gives the ``intensity`` that delivers so much
    light so far away. ``shadow_samples`` and ``shadow_normal_bias`` are as
    a directional light's.
    """
    return made("rect_light", RectLight, RectLightThing, position=position, target=target, width=width,
                height=height, color=color, intensity=intensity, range=range, shadows=shadows,
                shadow_samples=shadow_samples, shadow_normal_bias=shadow_normal_bias, visible=visible)


def disk_light(position: Triple = (0.0, 3.0, 3.0), target: Triple = (0.0, 0.0, 0.0), *,
               radius: Amount = 0.5, color: Color | Readable[object] = "white",
               intensity: Amount = 1_000_000.0, range: Amount | None = None,
               shadows: bool | Readable[object] = False, shadow_samples: Amount | None = None,
               shadow_normal_bias: Amount | None = None,
               visible: bool | Readable[object] = True) -> DiskLightThing:
    """Light from one face of a disc at ``position``, turned toward ``target``: a round panel, a beauty dish.

    It is a rectangle's light in all but its shape: it wraps round what it
    lights, a smooth surface mirrors it as a disc that reaches ``radius``
    from its middle, nothing behind it is lit, and its ``shadows`` soften as
    much as it is large. :func:`lumens` takes its ``radius`` for the
    ``intensity`` that delivers so much light so far away.
    """
    return made("disk_light", DiskLight, DiskLightThing, position=position, target=target, radius=radius,
                color=color, intensity=intensity, range=range, shadows=shadows,
                shadow_samples=shadow_samples, shadow_normal_bias=shadow_normal_bias, visible=visible)
