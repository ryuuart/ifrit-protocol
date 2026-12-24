"""The arrays a mark, or a body, is drawn at many places from, read whole and refused by name.

A place is a row of an array. What a place may say beside where it is, its
turn, its size and its colour, is one for each place or one for them all.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeAlias

from ._numpy import numpy as np
from .color import _ROUNDING, in_range, rgba

if TYPE_CHECKING:
    from numpy.typing import NDArray

__all__ = ["colors", "opacities", "places", "rotations", "scales", "segments", "transforms"]

Array: TypeAlias = "NDArray[Any]"


def _finite(name: str, value: object, expected: str) -> Array:
    """``value`` as an array of numbers, each of them finite."""
    try:
        read = np.asarray(value, np.float64)
    except (TypeError, ValueError):
        raise TypeError(f"'{name}' is {expected}, not {value!r}") from None
    if not np.isfinite(read).all():
        raise ValueError(f"'{name}' holds a number that is not finite")
    return read


def places(value: object, across: int) -> Array:
    """Where each is: a row of ``across`` numbers a place."""
    expected = f"an array of ({', '.join('xyz'[:across])}), a row for each place"
    read = _finite("position", value, expected)
    if read.size == 0:
        return np.empty((0, across))
    if read.ndim != 2 or read.shape[1] != across:
        raise ValueError(f"'position' is {expected}, not one of shape {read.shape}")
    return read


def scales(value: object, count: int, across: int) -> Array:
    """How large each is, along each of ``across`` axes: a row a place."""
    expected = f"one number, one for each of the {count} places, or {across} for each"
    read = _finite("scale", value, expected)
    if read.ndim == 0 or read.shape == (count,):
        return np.broadcast_to(read[..., None], (count, across))
    if read.shape != (count, across):
        raise ValueError(f"'scale' is {expected}, not an array of shape {read.shape}")
    return read


def transforms(position: object, rotate: object, scale: object) -> Array:
    """The six coefficients that scale a mark, turn it and move it to its place, a row a place."""
    stands = places(position, 2)
    count = len(stands)
    expected = f"one angle in radians, or one for each of the {count} places"
    angles = _finite("rotate", rotate, expected)
    if angles.shape not in ((), (count,)):
        raise ValueError(f"'rotate' is {expected}, not an array of shape {angles.shape}")
    sizes = scales(scale, count, 2)
    cosines, sines = np.cos(angles), np.sin(angles)
    made = np.empty((count, 6))
    made[:, 0], made[:, 1] = cosines * sizes[:, 0], sines * sizes[:, 0]
    made[:, 2], made[:, 3] = -sines * sizes[:, 1], cosines * sizes[:, 1]
    made[:, 4:] = stands
    return made


def opacities(value: object, count: int) -> Array:
    """How much of each shows, from 0 to 1."""
    expected = f"one number from 0 to 1, or one for each of the {count} places"
    read = _finite("opacity", value, expected)
    if read.shape not in ((), (count,)):
        raise ValueError(f"'opacity' is {expected}, not an array of shape {read.shape}")
    return np.broadcast_to(np.clip(read, 0, 1), count).astype(np.float32)


def segments(ends: object) -> Array:
    """The coefficients that lay a line from (0, 0) to (1, 0) between the two ends of each row."""
    expected = "an array of (x0, y0, x1, y1), or of two points (x, y), a row for each line"
    read = _finite("ends", ends, expected)
    if read.size == 0:
        return np.empty((0, 6))
    if read.ndim < 2 or read.shape[1:] not in ((4,), (2, 2)):
        raise ValueError(f"'ends' is {expected}, not one of shape {read.shape}")
    read = read.reshape(-1, 4)
    made = np.zeros((len(read), 6))
    made[:, :2] = read[:, 2:] - read[:, :2]
    made[:, 3] = 1
    made[:, 4:] = read[:, :2]
    return made


def rotations(value: object, count: int) -> Array:
    """How each body is turned, as a quaternion ``(x, y, z, w)`` a place.

    Three numbers are turns about the x, the y and then the z axis.
    """
    expected = f"three turns about x, y and z or a quaternion, one for all or a row for each of the {count} places"
    read = _finite("rotation", value, expected)
    if read.shape not in ((3,), (4,), (count, 3), (count, 4)):
        raise ValueError(f"'rotation' is {expected}, not an array of shape {read.shape}")
    if read.shape[-1] == 3:
        x, y, z = np.moveaxis(read / 2, -1, 0)
        (cx, cy, cz), (sx, sy, sz) = np.cos((x, y, z)), np.sin((x, y, z))
        read = np.stack([sx * cy * cz - cx * sy * sz, cx * sy * cz + sx * cy * sz,
                         cx * cy * sz - sx * sy * cz, cx * cy * cz + sx * sy * sz], axis=-1)
    return np.broadcast_to(read, (count, 4))


def _even(given: list) -> bool:
    """Whether every one of a list holds as many numbers as the first, or none of them says how many it holds."""
    try:
        return len({len(each) for each in given}) <= 1
    except TypeError:
        return True


def colors(name: str, value: object, count: int) -> Array:
    """The colour of each place: red, green, blue and straight alpha from 0 to 1, a row a place.

    ``value`` is an array of three or four numbers a place, or a list of
    colours of any kind, no two of which need be written alike.
    """
    expected = f"a colour for each of the {count} places: an array of three or four numbers from 0 to 1, or a list of colours"
    if isinstance(value, str):
        raise TypeError(f"'{name}' is {expected}, not {value!r}")
    if not isinstance(value, np.ndarray) or value.dtype.kind not in "fiub":
        try:
            given = list(value)
        except TypeError:
            raise TypeError(f"'{name}' is {expected}, not {value!r}") from None
        if any(isinstance(color, str) for color in given) or not _even(given):
            # Text said again is not read again.
            texts = {color: rgba(color) for color in set(color for color in given if isinstance(color, str))}
            given = [texts[color] if isinstance(color, str) else rgba(color) for color in given]
        value = given
    try:
        read = np.asarray(value, np.float32)
    except (TypeError, ValueError):
        raise TypeError(f"'{name}' is {expected}") from None
    if read.size == 0 and count == 0:
        return np.empty((0, 4), np.float32)
    if read.ndim != 2 or len(read) != count or read.shape[1] not in (3, 4):
        raise ValueError(f"'{name}' is {expected}, not one of shape {read.shape}")
    outside = ~((read >= -_ROUNDING) & (read <= 1 + _ROUNDING)).all(axis=1)
    if outside.any():
        in_range(f"'{name}'", [float(part) for part in read[outside.argmax()]])
    made = np.ones((count, 4), np.float32)
    np.clip(read, 0, 1, out=made[:, :read.shape[1]])
    return made
