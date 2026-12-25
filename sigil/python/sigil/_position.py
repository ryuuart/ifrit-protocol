"""Places in a box: a length along one of its sides, or a share of it, and two of them as a point.

A place is ``(amount, share)``: units when ``share`` is false, and that
fraction of the box's extent when it is true. An amount written as an em
or a rem is text until the tree brings it to units.
"""

from __future__ import annotations

from . import _length as lengths

__all__ = ["distance", "origin"]

# The sides of a box as percentages of it.
_SIDES = {"left": 0.0, "top": 0.0, "center": 50.0, "right": 100.0, "bottom": 100.0}
# Those that are only across it, and those only down it.
_ACROSS, _DOWN = ("left", "right"), ("top", "bottom")


def distance(name: str, value, *, relative: bool = True) -> tuple[float | str, bool]:
    """A length along an axis, or ``"50%"`` of the element's own extent.

    The length is read as every length is, so an em or a rem stays text
    until the tree brings it to units; ``relative`` false refuses one.
    What this answers is taken back as it is: ``(amount, share)``, a
    length when ``share`` is false and that fraction of the element's own
    extent when it is true, so a placed element's ``own`` can be declared
    again.
    """
    if isinstance(value, str) and value.strip().endswith("%"):
        try:
            share = float(value.strip()[:-1])
        except ValueError:
            raise ValueError(f"{value!r} is not a percentage for '{name}': write a number before the '%'") from None
        return (lengths.ranged(name, share, "a percentage", value) / 100.0, True)
    if isinstance(value, tuple) and len(value) == 2 and isinstance(value[1], bool):
        amount, share = value
        if share:
            return (lengths.number(name, amount, "a fraction of the element's extent"), True)
        return distance(name, amount, relative=relative)
    try:
        return (lengths.read(name, value, relative=relative), False)
    except ValueError as problem:
        raise ValueError(f"{problem}, or a percentage such as '50%'") from None


def origin(name: str, value, *, relative: bool = True) -> tuple[tuple[float | str, bool], tuple[float | str, bool]]:
    """A point of a box as CSS writes one: across then down, each a side or read as :func:`distance` reads it.

    Two sides come in either order, and one part alone has the other in
    the middle; beside a length a side stands in its own place.
    """
    parts = tuple(value.split()) if isinstance(value, str) else value
    if not isinstance(parts, (tuple, list)) or not 1 <= len(parts) <= 2:
        raise TypeError(f"'{name}' takes two parts, across then down, such as ('0%', '100%') or 'left bottom', "
                        f"or one of them, not {value!r}")
    across, down = parts if len(parts) == 2 else ("center", *parts) if _names(parts[0], _DOWN) else (*parts, "center")
    if (_names(across, _DOWN) or _names(down, _ACROSS)) and _names(across, _SIDES) and _names(down, _SIDES):
        across, down = down, across
    if _names(across, _DOWN) or _names(down, _ACROSS):
        raise ValueError(f"'{name}' takes a place across and then one down, such as 'left bottom', not {value!r}")
    return tuple(distance(name, f"{_SIDES[part]}%" if _names(part, _SIDES) else part, relative=relative)
                 for part in (across, down))


def _names(part, sides) -> bool:
    return isinstance(part, str) and part in sides


def _along(length: tuple[float, bool] | None, extent: float) -> float:
    if length is None:
        return 0.0
    amount, share = length
    return amount * extent if share else amount
