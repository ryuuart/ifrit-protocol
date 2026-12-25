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

A length is a number, and every number an element declares is read by
:func:`number`: anything Python counts as a number but a truth value,
finite, and no further from zero than :data:`FURTHEST`. A declaration
that takes less, such as a size that is zero or more, says so where it
reads its number.
"""

from __future__ import annotations

import math
import numbers
import re
import reprlib

__all__ = ["FURTHEST", "number", "one_of", "ranged", "read", "resolved", "rewritten", "unresolved", "written"]

#: The furthest from zero a number an element declares may be. Layout and
#: painting work in single precision, which past it no longer holds every
#: whole number, so a box placed or painted there would not stand where it
#: was declared.
FURTHEST = 2.0 ** 24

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


def number(name: str, value, takes: str = "a number", *, least: float | None = None,
           most: float | None = None) -> float:
    """A number as it is written, read for the declaration ``name``.

    A number is anything Python counts as one (a :class:`numbers.Number`
    with a value as a float), such as numpy's, a fraction or a decimal,
    but not a truth value, Python's or numpy's, and not text; anything
    else is refused with a :class:`TypeError` saying the declaration
    ``takes`` what it does. A number that is not finite, that is further
    from zero than :data:`FURTHEST`, however far, or that is below
    ``least`` or above ``most``, is refused with a :class:`ValueError`
    naming ``name``.
    """
    # Python's own numbers are the ones most often written, and are read without a question.
    if value.__class__ is float or value.__class__ is int:
        try:
            amount = float(value)
        except OverflowError:
            raise _beyond(name, value) from None
    else:
        if isinstance(value, bool) or not isinstance(value, numbers.Number):
            raise TypeError(f"'{name}' takes {takes}, not {value!r}{one_of(value)}")
        try:
            amount = float(value)
        except OverflowError:
            raise _beyond(name, value) from None
        except (TypeError, ValueError):
            raise TypeError(f"'{name}' takes {takes}, not {value!r}") from None
    return ranged(name, amount, takes, value, least=least, most=most)


def one_of(value: object) -> str:
    """What is added to the refusal of a whole rectangle where one number goes: how one of its four is given."""
    if not (isinstance(value, tuple) and hasattr(value, "width")):
        return ""
    return ": give one part of it, such as its width, which of a live value is computed(lambda: at().width)"


def _beyond(name: str, written) -> ValueError:
    """The refusal of a number further from zero than :data:`FURTHEST`, quoting it as ``written``, shortened."""
    return ValueError(f"'{name}' takes numbers no further than {FURTHEST:.0f} from zero, not {reprlib.repr(written)}")


def ranged(name: str, amount: float, takes: str, written, *, least: float | None = None,
           most: float | None = None) -> float:
    """``amount``, read from ``written`` for the declaration ``name``, or a refusal of a number out of its range.

    A number is finite and no further from zero than :data:`FURTHEST`,
    and no less than ``least`` and no more than ``most`` where they are
    given.
    """
    if not -FURTHEST <= amount <= FURTHEST:
        if math.isfinite(amount):
            raise _beyond(name, written)
        raise ValueError(f"'{name}' takes a finite number, not {written!r}")
    if least is not None and amount < least:
        raise ValueError(f"'{name}' takes {takes}, and {written!r} is below {least:g}")
    if most is not None and amount > most:
        raise ValueError(f"'{name}' takes {takes}, and {written!r} is above {most:g}")
    return amount


def read(name: str, value, *, relative: bool = True) -> float | str:
    """A length as it is written, read for the declaration ``name``.

    A number, unitless text, px or pt becomes a number of units; an em or
    a rem is answered as the text it was written in, until
    :func:`resolved` is given the sizes it is times. ``relative`` false
    refuses an em or a rem, for a length that is read where no type is.
    A number is read by :func:`number`, and so is the number written
    before a unit. Anything that is not a length is refused, naming
    ``name``.
    """
    # Python's own numbers are the lengths most often written, and are read without a question.
    if value.__class__ is float or value.__class__ is int:
        if -FURTHEST <= value <= FURTHEST:
            return float(value)
        return number(name, value, "a length")
    if not isinstance(value, str):
        return number(name, value, f"a length: {_EXAMPLES}")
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
        ranged(name, amount, "a length", value)
        return text
    return ranged(name, _units(amount, unit, 0.0, 0.0), "a length", value)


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


def rewritten(text: str, em: float, rem: float, *, zero: bool = False) -> str:
    """CSS text with every pt, em and rem in it written as px.

    Only the lengths change: ``"minmax(4rem, 1fr)"`` with a rem of 16 is
    ``"minmax(64px, 1fr)"``, and text with no pt, em or rem in it is
    answered as it is. A length whose number has no end, such as
    ``"1e400em"``, is left as it was written, so whoever reads the text
    finds the number and refuses it. ``zero`` says the text holds lengths,
    among which a zero is one with no unit, as CSS has it, and is written
    as ``0px``.
    """
    # Text with no such unit in it is passed over without a search.
    if "em" not in text and "pt" not in text and not (zero and "0" in text):
        return text

    def unit(found: re.Match) -> str:
        if found[2] is None:
            return "0px" if zero and float(found[1]) == 0.0 else found[0]
        if found[2] == "px":
            return found[0]
        amount = float(found[1])
        if not math.isfinite(amount):
            return found[0]
        return written(_units(amount, found[2], em, rem)) + "px"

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
