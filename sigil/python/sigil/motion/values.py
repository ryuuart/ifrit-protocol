"""Numbers: held in a range, moved between two, and read from CSS time text."""

from __future__ import annotations

from typing import Any

from .._native import parse_duration


def seconds(duration: float | str) -> float:
    """A length of time in seconds, from a number of seconds or CSS time text."""
    if isinstance(duration, str):
        return parse_duration(duration)
    return float(duration)


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """``value`` held between ``low`` and ``high``."""
    return low if value < low else high if value > high else value


def lerp(start: Any, end: Any, amount: float) -> Any:
    """The value ``amount`` of the way from ``start`` to ``end``; sequences go element by element."""
    if isinstance(start, (int, float)):
        return start + (end - start) * amount
    return type(start)(lerp(a, b, amount) for a, b in zip(start, end, strict=True))


def remap(value: float, from_low: float, from_high: float, to_low: float, to_high: float) -> float:
    """``value`` carried from its place between the first two numbers to the same place between the last two."""
    if from_high == from_low:
        return to_low
    return to_low + (value - from_low) * (to_high - to_low) / (from_high - from_low)


def smoothstep(low: float, high: float, value: float) -> float:
    """0 up to ``low``, 1 from ``high`` on, and a smooth S between: the function shaders have by this name."""
    if low == high:
        return 0.0 if value < low else 1.0
    progress = clamp((value - low) / (high - low))
    return progress * progress * (3.0 - 2.0 * progress)
