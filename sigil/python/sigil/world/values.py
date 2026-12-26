"""The vectors, colours and turns a scene is written in, as they are read and as they are named in its description."""

from __future__ import annotations

import math
import numbers
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import fields
from typing import Any, ClassVar, Protocol, TypeAlias

from sigil import _angle as angles
from sigil import _native
from sigil._checked import Vector, _vector
from sigil.color import in_range

__all__ = ["Quaternion", "Read", "quaternion", "read_fields"]

Quaternion = tuple[float, float, float, float]

#: How something that is stated by a name is read: given the name and what was written, it answers what is held.
Read: TypeAlias = Callable[[str, Any], Any]


class _Stated(Protocol):
    _reads: ClassVar[Mapping[str, Read]]


def read_fields(made: _Stated) -> None:
    """Has each field of a dataclass that was just made hold what its reader makes of it, those left as they are aside."""
    given, reads = vars(made), made._reads
    for field in fields(made):  # type: ignore[arg-type]
        value = given[field.name]
        if value is not field.default:
            object.__setattr__(made, field.name, reads[field.name](field.name, value))


#: The most light the renderer can count.
_BRIGHTEST = 3.4e38


def _brightness(name: str, value: object, unit: str) -> float:
    """An amount of light, which is further from zero than any length is."""
    if isinstance(value, bool) or not isinstance(value, numbers.Number):
        raise TypeError(f"'{name}' takes a number of {unit}, not {value!r}")
    if not 0 <= value <= _BRIGHTEST:
        raise ValueError(f"'{name}' takes a finite number of {unit}, 0 or more, not {value!r}")
    return float(value)


def _color(value) -> tuple[float, float, float, float]:
    """Straight sRGB red, green, blue and alpha from CSS text or numbers."""
    if isinstance(value, str):
        return _native.parse_color(value)
    try:
        parts = tuple(float(part) for part in value)
    except (TypeError, ValueError):
        parts = ()
    if len(parts) not in (3, 4):
        raise TypeError(f"a colour is CSS text, or three or four numbers from 0 to 1, not {value!r}")
    parts = in_range("a colour", parts)
    return parts if len(parts) == 4 else (*parts, 1.0)


def _read_color(value):
    """A colour as it was given, once it is known to be one."""
    _color(value)
    return value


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


def quaternion(x: float | str = 0.0, y: float | str = 0.0, z: float | str = 0.0, *, axis: Sequence[float] | None = None,
               angle: float | str = 0.0) -> Quaternion:
    """A rotation as a quaternion: turns about the x, the y and then the z axis, or one turn of ``angle`` about an ``axis``.

    A positive turn is anticlockwise seen from the end of its axis, so a
    positive turn about y carries the right of a plane away from the
    viewer and brings its left closer. Each is in radians or text such as
    ``"90deg"``.
    """
    if axis is not None:
        return _about(_vector(axis, "an axis"), angles.read("angle", angle))
    turned = _about((1.0, 0.0, 0.0), angles.read("x", x))
    turned = _after(turned, _about((0.0, 1.0, 0.0), angles.read("y", y)))
    return _after(turned, _about((0.0, 0.0, 1.0), angles.read("z", z)))


def _turned(point: Vector, by: Quaternion) -> Vector:
    """A point carried round by a rotation."""
    x, y, z, w = by
    px, py, pz = point
    # Twice the cross product of the rotation's axis part with the point,
    # and that again, is all a unit quaternion's turn comes to.
    tx, ty, tz = 2 * (y * pz - z * py), 2 * (z * px - x * pz), 2 * (x * py - y * px)
    return (px + w * tx + y * tz - z * ty, py + w * ty + z * tx - x * tz, pz + w * tz + x * ty - y * tx)


# How long a quaternion is of which nothing is left once the engine has squared its parts.
_NO_TURN = 1e-22


def _turns(_: str, value) -> tuple[float, ...]:
    """A rotation as it is written: three turns, or the four numbers of a quaternion."""
    wrong = (f"a rotation is three turns about x, y and z in radians, or a quaternion of four numbers, such as "
             f"quaternion('90deg', 0, 0), not {value!r}")
    try:
        parts = tuple(float(part) for part in value)
    except (TypeError, ValueError):
        raise TypeError(wrong) from None
    if len(parts) not in (3, 4):
        raise TypeError(wrong)
    if not math.isfinite(sum(parts)):
        raise ValueError(f"a rotation is of finite numbers, not {value!r}")
    if len(parts) == 4 and math.hypot(*parts) < _NO_TURN:
        raise ValueError(f"a quaternion says which way a thing is turned, which four numbers of 0 do not, as {value!r}: no turn "
                         "is (0, 0, 0, 1), and quaternion(x, y, z) makes any other")
    return parts


def _rotation(value) -> Quaternion:
    parts = _turns("rotation", value)
    return parts if len(parts) == 4 else quaternion(*parts)
