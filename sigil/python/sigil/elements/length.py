"""Lengths: how far something reaches, in the surface's units or relative to type.

A length is a number of the surface's units, which are CSS's px, or text
that names its unit: ``"12px"``, ``"12pt"``, a point being 96/72 of a
unit, ``"1.5em"``, times the size of the type it is set in, or
``"0.75rem"``, times the size of the tree's root. :func:`read` is the one
reader of a length, and everything else here works from what it reads.

A point is a fixed number of units, so it becomes units where it is read.
An em or a rem is not known until the tree knows the sizes of the type
round it, so :func:`read` keeps it as it was written, and the tree brings
it to units with :func:`resolved`. CSS text the box layout reads, such as
``"0.5rem 1.5rem"`` or ``"repeat(2, 10em)"``, has each length in it
brought to px by :func:`rewritten` before the layout sees it.
"""

from __future__ import annotations

import math
import re

__all__ = ["read", "resolved", "rewritten", "unresolved", "written"]

# Units in a point.
_POINT = 96.0 / 72.0

# A number and the unit written after it, standing on its own in CSS text:
# not part of a name, such as ``col1em``, and not followed by another unit,
# such as ``fr`` or ``%``.
_LENGTH = re.compile(r"(?<![\w.\-])([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)(px|pt|rem|em)?(?![\w.%])")

# The units a length cannot be brought to without the sizes of the type round it.
_RELATIVE = ("em", "rem")

_EXAMPLES = "a number, or text such as '12px', '12pt', '1.5em' or '0.75rem'"


def _units(amount: float, unit: str | None, em: float, rem: float) -> float:
    if unit is None or unit == "px":
        return amount
    if unit == "pt":
        return amount * _POINT
    return amount * (em if unit == "em" else rem)


def written(units: float) -> str:
    """A number as CSS text writes it, to four places and with no unit.

    A number with no end, or none at all, is written as Python writes it,
    ``inf`` or ``nan``, which no CSS property takes, so the layout refuses
    it naming the setting.
    """
    units = float(units)
    if not math.isfinite(units):
        return repr(units)
    rounded = round(units, 4)
    return str(int(rounded)) if rounded == int(rounded) else repr(rounded)


def read(name: str, value, *, relative: bool = True) -> float | str:
    """A length as it is written, read for the declaration ``name``.

    A number, unitless text, px or pt becomes a number of units; an em or
    a rem is answered as the text it was written in, until
    :func:`resolved` is given the sizes it is times. ``relative`` false
    refuses an em or a rem, for a length that is read where no type is.
    A number is anything Python reads as one, such as numpy's, but not
    ``True`` or ``False``. Anything that is not a length is refused,
    naming ``name``.
    """
    # Python's own numbers are the lengths most often written, and are read without a question.
    if value.__class__ is float or value.__class__ is int:
        return float(value)
    if not isinstance(value, str):
        if isinstance(value, bool) or not hasattr(value, "__float__"):
            raise TypeError(f"'{name}' takes a length: {_EXAMPLES}, not {value!r}")
        try:
            return float(value)
        except (TypeError, ValueError):
            raise TypeError(f"'{name}' takes a length: {_EXAMPLES}, not {value!r}") from None
    text = value.strip()
    found = _LENGTH.fullmatch(text)
    if found is None:
        raise ValueError(f"'{value}' is not a length for '{name}': write {_EXAMPLES}")
    amount, unit = float(found[1]), found[2]
    if unit in _RELATIVE:
        if not relative:
            raise ValueError(f"'{value}' is not a length for '{name}': an em or a rem is times the size of type, "
                             f"and '{name}' is read where there is none: write a number, or text such as '12px' "
                             f"or '12pt'")
        return text
    return _units(amount, unit, 0.0, 0.0)


def resolved(value, em: float, rem: float):
    """What :func:`read` answered, in units: an em times ``em`` and a rem times ``rem``.

    A tuple is resolved part by part, and anything else that is not text
    is answered as it is, so a length kept with a flag beside it, such as
    ``("1em", False)`` given an em of 16, comes back as ``(16.0, False)``.
    """
    if isinstance(value, str):
        found = _LENGTH.fullmatch(value)
        return _units(float(found[1]), found[2], em, rem)
    if isinstance(value, tuple):
        return tuple(resolved(part, em, rem) for part in value)
    return value


def rewritten(text: str, em: float, rem: float) -> str:
    """CSS text with every pt, em and rem in it written as px.

    Only the lengths change: ``"minmax(4rem, 1fr)"`` with a rem of 16 is
    ``"minmax(64px, 1fr)"``, and text with no pt, em or rem in it is
    answered as it is.
    """
    # Text with no such unit in it is passed over without a search.
    if "em" not in text and "pt" not in text:
        return text

    def unit(found: re.Match) -> str:
        if found[2] is None or found[2] == "px":
            return found[0]
        return written(_units(float(found[1]), found[2], em, rem)) + "px"

    return _LENGTH.sub(unit, text)


def unresolved(value) -> bool:
    """Whether a value holds an em or a rem: text with one in it, or a tuple or list that holds such text."""
    if value.__class__ is float:
        return False
    if isinstance(value, str):
        # Text with no em in it is passed over without a search.
        return "em" in value and any(found[2] in _RELATIVE for found in _LENGTH.finditer(value))
    if isinstance(value, (tuple, list)):
        for part in value:
            if unresolved(part):
                return True
    return False
