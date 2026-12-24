"""What a call was given, read before it is worked with, so a number that cannot serve is refused by its name.

A number here is a finite one, as every number an element declares is, but
for the few that serve without an end, such as a radius that rounds a
corner as far as there is room, which :func:`endless` reads. A
count is a whole number, and no more than :data:`MOST` of anything is
made in one call: past that the number was a slip, such as a spacing of
nearly nothing, and the call says so where it would otherwise run on.
"""

from __future__ import annotations

import math
import operator

from ._length import number

__all__ = ["MOST", "Vector", "count", "endless", "number", "numbers", "seed"]

#: The most things one call makes.
MOST = 1_000_000

#: A place or a way in space, along x, y and z.
Vector = tuple[float, float, float]


def numbers(**given: object) -> None:
    """Refuses any of ``given`` that is not a finite number, naming it."""
    for name, value in given.items():
        number(name, value)


def endless(name: str, value: object) -> float:
    """A number that may be without an end, ``math.inf`` among them."""
    return float(value) if isinstance(value, float) and math.isinf(value) else number(name, value)


def count(name: str, value: object, *, least: int = 0, most: int = MOST) -> int:
    """A whole number from ``least`` to ``most``."""
    try:
        amount = operator.index(value)
    except TypeError:
        raise TypeError(f"'{name}' takes a whole number, not {value!r}") from None
    if amount < least:
        raise ValueError(f"'{name}' is at least {least}, not {amount}")
    if amount > most:
        raise ValueError(f"'{name}' is at most {most}, not {amount}")
    return amount


def _vector(value, what: str) -> Vector:
    try:
        x, y, z = (float(part) for part in value)
    except (TypeError, ValueError):
        raise TypeError(f"{what} is three numbers, not {value!r}") from None
    if not math.isfinite(x + y + z):
        raise ValueError(f"{what} is three finite numbers, not {value!r}")
    return (x, y, z)


def seed(value: object) -> int | str:
    """What chance is drawn from: a whole number or a word."""
    if isinstance(value, str):
        return value
    try:
        return operator.index(value)
    except TypeError:
        raise TypeError(f"'seed' takes a whole number or a word, not {value!r}") from None
