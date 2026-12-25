"""Angles: a number of radians, or CSS's text for one."""

from __future__ import annotations

import math

from . import _length as lengths

__all__ = ["UNITS", "read"]

#: One of each angle unit, in radians.
UNITS = {"deg": math.pi / 180.0, "grad": math.pi / 200.0, "rad": 1.0, "turn": math.tau}


def read(name: str, value) -> float:
    """An angle in radians: a number as it is, or CSS's text, such as ``"45deg"`` or ``"0.25turn"``."""
    if isinstance(value, str):
        text = value.strip()
        for unit, radians in UNITS.items():
            if text.endswith(unit):
                try:
                    amount = float(text[: -len(unit)])
                except ValueError:
                    break
                return lengths.ranged(name, amount, "an angle", value) * radians
        raise ValueError(f"{value!r} is not an angle for '{name}': write a number of radians, "
                         f"or text ending in {', '.join(sorted(UNITS))}")
    return lengths.number(name, value, "a number of radians or CSS angle text")


def _is_angle(text: str) -> bool:
    return text.endswith(tuple(UNITS)) and text[:1] in "+-.0123456789"
