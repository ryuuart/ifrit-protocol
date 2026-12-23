"""The lights of a scene: a sun, a lamp and a spot, and how bright one is where it falls."""

from __future__ import annotations

import math
from dataclasses import dataclass

from sigil import _angle as angles
from .values import Vector, _color, _hex, _numbers, _vector

__all__ = ["Lamp", "Spot", "Sun", "lamp", "lumens", "spot", "sun"]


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
