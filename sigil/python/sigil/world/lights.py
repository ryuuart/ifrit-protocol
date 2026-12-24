"""The lights of a scene: a sun, a lamp, a spot and a rectangle, and how bright one is where it falls."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from sigil import _angle as angles
from sigil._checked import endless, number
from sigil.color import Color
from .values import Vector, _brightness, _color, _hex, _numbers, _read_color, _vector

__all__ = ["Lamp", "RectLight", "Spot", "Sun", "lamp", "lumens", "rect_light", "spot", "sun"]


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
    distance = endless("range", distance)
    if not distance > 0:
        raise ValueError(f"a light's range is more than 0, or None for a light with no end, not {distance!r}")
    return None if math.isinf(distance) else distance


def _radius(radius: float) -> float:
    return number("radius", radius, "how large the ball a light comes from is, 0 or more", least=0.0)


def _ball(radius: float) -> str:
    return "" if radius == 0.0 else f" from a ball of radius {radius:g}"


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
    #: How large the ball is that the light comes from: what a smooth
    #: surface mirrors of the lamp is that large.
    radius: float = 0.0

    def _lower(self) -> dict:
        lowered = {"kind": "point", "position": self.position, "color": _color(self.color),
                   "intensity": self.intensity, "range": self.range, "shadows": self.shadows}
        return lowered if self.radius == 0.0 else {**lowered, "radius": self.radius}

    def describe(self) -> str:
        return (f"lamp at {_numbers(self.position)} {_hex(self.color)} {self.intensity:g} lumens"
                + _ball(self.radius) + _reach(self.range) + (" casting shadows" if self.shadows else ""))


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
    #: How large the ball is that the light comes from, as a lamp's.
    radius: float = 0.0

    def _inner(self) -> float:
        return 0.8 * self.outer_cone_angle if self.inner_cone_angle is None else self.inner_cone_angle

    def _lower(self) -> dict:
        lowered = {"kind": "spot", "position": self.position, "target": self.target,
                   "color": _color(self.color), "intensity": self.intensity, "range": self.range,
                   "inner_cone_angle": self._inner(), "outer_cone_angle": self.outer_cone_angle,
                   "shadows": self.shadows}
        return lowered if self.radius == 0.0 else {**lowered, "radius": self.radius}

    def describe(self) -> str:
        inner, outer = math.degrees(self._inner()), math.degrees(self.outer_cone_angle)
        return (f"spot at {_numbers(self.position)} toward {_numbers(self.target)} {_hex(self.color)} "
                f"{self.intensity:g} lumens{_ball(self.radius)}{_reach(self.range)} whole within {inner:.6g}deg and gone by "
                f"{outer:.6g}deg" + (" casting shadows" if self.shadows else ""))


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
    #: faces four times as brightly as a lamp of as many does.
    intensity: float = 1_000_000.0
    #: How far off its middle the light has been brought to nothing, as a lamp's.
    range: float | None = None

    def _lower(self) -> dict:
        return {"kind": "rect", "position": self.position, "target": self.target, "width": self.width,
                "height": self.height, "color": _color(self.color), "intensity": self.intensity,
                "range": self.range}

    def describe(self) -> str:
        return (f"rectangle of light {self.width:g} by {self.height:g} at {_numbers(self.position)} "
                f"toward {_numbers(self.target)} {_hex(self.color)} {self.intensity:g} lumens" + _reach(self.range))


def sun(direction: Sequence[float] = (-1.0, -1.0, -1.0), *, color: Color = "white",
        illuminance: float = 10_000.0, shadows: bool = False) -> Sun:
    """Sunlight travelling along ``direction``."""
    return Sun(_vector(direction, "a sun's direction"), _read_color(color),
               _brightness("illuminance", illuminance, "lux"), shadows)


def lamp(position: Sequence[float] = (0.0, 2.0, 2.0), *, color: Color = "white",
         intensity: float = 1_000_000.0, range: float | None = None, radius: float = 0.0,
         shadows: bool = False) -> Lamp:
    """A lamp at ``position``, whose light falls off with the square of the distance.

    With a ``range`` it is brought smoothly to nothing that far off. With
    a ``radius`` it comes from a ball that large, and a smooth surface
    mirrors it that large, though dimmer than such a ball would be; it
    lights a matte surface as it would without.
    """
    return Lamp(_vector(position, "a lamp's position"), _read_color(color),
                _brightness("intensity", intensity, "lumens"), _range(range), shadows,
                _radius(radius))


def lumens(illuminance: float, distance: float, *, width: float | None = None, height: float | None = None) -> float:
    """The ``intensity`` with which a light delivers ``illuminance`` lux ``distance`` units away.

    A light is then stated by what it does to its subject, in the unit a
    sun is, wherever it stands: ``lamp(place, intensity=lumens(5000, 4))``
    lights what is four units off as a sun of 5000 lux does. The width of
    a spot's cone and the radius of either change nothing.

    A rectangle of light sends all it has out of one face, and close to it
    a large one is not as bright as a small one of as many lumens, so its
    ``width`` and ``height`` are given here too: ``rect_light(place, width=2,
    height=1, intensity=lumens(5000, 4, width=2, height=1))`` delivers 5000
    lux to what faces its middle four units off.
    """
    illuminance = _brightness("illuminance", illuminance, "lux")
    distance = number("distance", distance)
    if not distance > 0:
        raise ValueError(f"a light delivers its light more than 0 units away, not {distance!r}")
    if width is None and height is None:
        # A lamp's lumens go out over a whole ball, and a spot's are counted as if they did.
        return illuminance * 4.0 * math.pi * distance ** 2
    if width is None or height is None:
        raise ValueError("a rectangle of light is stated by its width and its height: give lumens() both, "
                         "or neither for a lamp or a spot")
    width, height = _side("width", width), _side("height", height)
    # The share of what a surface sees that the rectangle fills, each part of
    # it counted as far as the surface faces it.
    across, up = width / (2.0 * distance), height / (2.0 * distance)
    wide, tall = math.hypot(1.0, across), math.hypot(1.0, up)
    filled = 2.0 / math.pi * (across / wide * math.atan(up / wide) + up / tall * math.atan(across / tall))
    return illuminance * width * height / filled


def spot(position: Sequence[float] = (0.0, 3.0, 3.0), target: Sequence[float] = (0.0, 0.0, 0.0), *,
         color: Color = "white", intensity: float = 1_000_000.0, range: float | None = None,
         inner_cone_angle: float | str | None = None, outer_cone_angle: float | str = math.radians(30.0),
         radius: float = 0.0, shadows: bool = False) -> Spot:
    """A spotlight at ``position`` aimed at ``target``; ``range`` and ``radius`` are as a lamp's.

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
    return Spot(_vector(position, "a spot's position"), _vector(target, "a spot's target"), _read_color(color),
                _brightness("intensity", intensity, "lumens"), _range(range), inner, outer, shadows, _radius(radius))


def rect_light(position: Sequence[float] = (0.0, 3.0, 3.0), target: Sequence[float] = (0.0, 0.0, 0.0), *,
               width: float = 1.0, height: float = 1.0, color: Color = "white",
               intensity: float = 1_000_000.0, range: float | None = None) -> RectLight:
    """Light from one face of a rectangle at ``position``, turned toward ``target``: a window, a soft box, a tube.

    It wraps round what it lights, and a smooth surface mirrors it as a
    rectangle ``width`` by ``height``. The width lies level unless the
    light faces straight up or down. Nothing behind it is lit, and it
    casts no shadows. ``range`` is as a lamp's, counted from its middle, and :func:`lumens` gives
    the ``intensity`` that delivers so much light so far away.
    """
    position = _vector(position, "a rectangle of light's position")
    target = _vector(target, "a rectangle of light's target")
    if position == target:
        raise ValueError("a rectangle of light is turned toward a target that is not where it stands, "
                         f"{_numbers(position)}")
    return RectLight(position, target, _side("width", width), _side("height", height), _read_color(color),
                     _brightness("intensity", intensity, "lumens"), _range(range))


def _side(name: str, size: float) -> float:
    size = number(name, size)
    if size <= 0.0:
        raise ValueError(f"a rectangle of light's {name} is more than 0 units, not {size!r}")
    return size
