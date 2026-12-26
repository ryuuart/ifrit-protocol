"""Numbers: held in a range, moved between two, and read from CSS time text."""

from __future__ import annotations

import math
from collections.abc import Iterable
from numbers import Number
from typing import TYPE_CHECKING, Any, TypeVar

from sigil import _length as lengths
from sigil import color
from sigil._native import parse_duration

if TYPE_CHECKING:
    import numpy

__all__ = ["clamp", "finite", "lasting", "lerp", "remap", "seconds", "smoothstep"]

# A number, or an array of them, which is answered with an array.
_Value = TypeVar("_Value", float, "numpy.ndarray")


def seconds(duration: float | str) -> float:
    """A length of time in seconds, from a number of seconds or CSS time text."""
    if isinstance(duration, str):
        return parse_duration(duration)
    duration = float(duration)
    if math.isnan(duration):
        raise ValueError("a length of time is a number of seconds or text such as '300ms', not nan")
    return duration


def lasting(name: str, duration: float | str) -> float:
    """A length of time in seconds that is 0 or more and has an end, refused by the ``name`` it was given."""
    return lengths.ranged(name, seconds(duration), "a length of time of 0 or more", duration, least=0.0)


def finite(**given: Any) -> None:
    """Refuses any of ``given`` that is no finite number, naming it. An array is taken as it is."""
    for name, value in given.items():
        if isinstance(value, Number):
            if not math.isfinite(value):
                raise ValueError(f"'{name}' takes a finite number, not {value!r}")
        elif not hasattr(value, "dtype"):
            raise TypeError(f"'{name}' takes a number, not {value!r}")


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """``value`` held between ``low`` and ``high``."""
    return low if value < low else high if value > high else value


def lerp(start: Any, end: Any, amount: float) -> Any:
    """The value ``amount`` of the way from ``start`` to ``end``.

    Numbers and arrays are mixed as they are, a sequence element by
    element, and text as the colour it names, by :func:`sigil.color.mix`.
    """
    if isinstance(start, (int, float)) or isinstance(start, Number) or hasattr(start, "dtype"):
        return start + (end - start) * amount
    if isinstance(start, str) or isinstance(end, str):
        return color.mix(start, end, amount)
    if not isinstance(start, Iterable):
        raise TypeError(f"there is nothing between {start!r} and {end!r}: "
                        "lerp takes numbers, arrays, colours and sequences of them")
    between = [lerp(one, other, amount) for one, other in zip(start, end, strict=True)]
    # A named tuple takes its fields one by one.
    return start._make(between) if hasattr(start, "_make") else type(start)(between)


def remap(value: float, from_low: float, from_high: float, to_low: float, to_high: float) -> float:
    """``value`` carried from its place between the first two numbers to the same place between the last two."""
    if from_high == from_low:
        return to_low
    return to_low + (value - from_low) * (to_high - to_low) / (from_high - from_low)


def smoothstep(low: float, high: float, value: _Value) -> _Value:
    """0 up to ``low``, 1 from ``high`` on, and a smooth S between: the function shaders have by this name.

    An array of values answers with an array of the same shape, of its own
    kind of number or, where that is a whole one, of doubles.
    """
    # NumPy's small whole numbers wrap round where a whole number is taken from them, and not where a float is.
    low, high = float(low), float(high)
    if getattr(value, "ndim", 0):
        import numpy

        if low == high:
            return numpy.where(value < low, 0.0, 1.0).astype(numpy.result_type(value, low))
        progress = numpy.clip((value - low) / (high - low), 0.0, 1.0)
    elif low == high:
        return 0.0 if value < low else 1.0
    else:
        progress = clamp((value - low) / (high - low))
    return progress * progress * (3.0 - 2.0 * progress)
