"""Travel: where along a path a thing stands, and the way it faces there, in the words of CSS's motion path."""

from __future__ import annotations

import math
import re
from functools import lru_cache

from . import _angle as angles
from . import _native

__all__ = ["measured", "path", "stands", "turn"]

# How far apart the ends of a closed path may be read, for a unit of its
# length and for a path of more than a unit. A curve is measured to about
# a thousandth of a unit and no finer, so its end is not read where its
# start is.
_CLOSED, _READ = 1e-5, 1e-3

# A path as CSS writes one: its data in quotes, in brackets.
_PATH = re.compile(r"""\s*path\(\s*(["'])(.*)\1\s*\)\s*""", re.DOTALL)


def path(name: str, value) -> _native.Path | None:
    """A path to stand on: a :class:`sigil.Path`, CSS's ``'path("M0 0 L90 40")'``, or ``None`` for ``"none"``."""
    if isinstance(value, _native.Path):
        return value
    if isinstance(value, str):
        if value.strip() == "none":
            return None
        found = _PATH.fullmatch(value)
        if found is not None:
            return _data(found[2])
    raise TypeError(f"'{name}' takes a Path, or text such as 'path(\"M0 0 L90 40\")', not {value!r}")


@lru_cache(maxsize=256)
def _data(data: str) -> _native.Path:
    return _native.Path.from_svg(data)


def turn(value) -> tuple[bool, float]:
    """An ``offset_rotate``: whether a thing turns with the path, and the angle it is turned by beside that.

    What this answers is taken back as it is.
    """
    if isinstance(value, tuple) and len(value) == 2 and isinstance(value[0], bool):
        return value
    if not isinstance(value, str):
        return False, angles.read("offset_rotate", value)
    words = value.split()
    follows = [word for word in words if word in ("auto", "reverse")]
    turned = [word for word in words if word not in ("auto", "reverse")]
    if not words or len(follows) > 1 or len(turned) > 1:
        raise ValueError(f"{value!r} is not an offset_rotate: write auto, reverse, an angle, "
                         "or one of the two words and an angle, such as 'auto 45deg'")
    beside = angles.read("offset_rotate", turned[0]) if turned else 0.0
    return bool(follows), beside + (math.pi if follows == ["reverse"] else 0.0)


def measured(path: _native.Path) -> tuple[float, bool]:
    """A path's length, and whether it ends where it begins."""
    length = path.length()
    begins, ends = path.point_at_length(0.0), path.point_at_length(length)
    return length, 0.0 < length and math.dist(begins[:2], ends[:2]) <= length * _CLOSED + _READ * min(1.0, length)


def stands(path: _native.Path, distance: float, follows: bool, turned: float) -> tuple[float, float, float]:
    """The point ``distance`` units along a path, and the angle a thing that turns so faces there."""
    x, y, heading = path.point_at_length(distance)
    return x, y, heading + turned if follows else turned
