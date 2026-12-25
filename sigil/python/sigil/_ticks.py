"""Round numbers along an axis: where they stand between two ends, the ends rounded out to them, and how they are written.

A round number is a whole multiple of 1, 2 or 5 times a power of ten. A
step is worked with as a whole number or as one over a whole number, so a
tick is the nearest number there is to the one it is written as: 0.3, not
0.1 added up three times.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterable

__all__ = ["decimals", "nice", "signed", "ticks", "written"]

# Where a step's leading digits pass from 1 to 2, to 5 and to 10: halfway between them, as ratios go.
_TEN, _FIVE, _TWO = math.sqrt(50), math.sqrt(10), math.sqrt(2)

# The most digits a number is written with after its point.
_FINEST = 12


def _step(low: float, high: float, count: float) -> tuple[float, bool]:
    """The round step that makes about ``count`` of them between two numbers, and whether it is one over that."""
    rough = (high - low) / count
    power = math.floor(math.log10(rough))
    leading = rough / 10.0 ** power
    factor = 10 if leading >= _TEN else 5 if leading >= _FIVE else 2 if leading >= _TWO else 1
    return (10.0 ** -power / factor, True) if power < 0 else (10.0 ** power * factor, False)


def ticks(start: float, stop: float, count: float) -> list[float]:
    """About ``count`` round numbers between two, both among them where they are round, in the order they run."""
    if count <= 0:
        return []
    if start == stop:
        return [start]
    low, high = min(start, stop), max(start, stop)
    first, last = 1, 0
    # A step too long for any to fall between the two is tried again at half the length.
    while last < first:
        step, inverse = _step(low, high, count)
        first = math.ceil(low * step - 1e-9) if inverse else math.ceil(low / step - 1e-9)
        last = math.floor(high * step + 1e-9) if inverse else math.floor(high / step + 1e-9)
        count *= 2
    # Nought is written without a sign, whichever way it was reached.
    found = [(index / step if inverse else index * step) + 0.0 for index in range(first, last + 1)]
    return found[::-1] if stop < start else found


def nice(start: float, stop: float, count: float) -> tuple[float, float]:
    """Two numbers moved apart to the round numbers nearest outside them, so an axis begins and ends on a tick."""
    low, high = min(start, stop), max(start, stop)
    before = None
    # Moved apart, two numbers may ask for a longer step, whose multiples lie further out again.
    for _ in range(10):
        if low == high or count <= 0:
            break
        step = _step(low, high, count)
        if step == before:
            break
        length, inverse = before = step
        if inverse:
            low, high = math.floor(low * length + 1e-9) / length, math.ceil(high * length - 1e-9) / length
        else:
            low, high = math.floor(low / length + 1e-9) * length, math.ceil(high / length - 1e-9) * length
    return (high, low) if stop < start else (low, high)


def decimals(values: Iterable[float]) -> int:
    """How many digits after the point the one that needs most takes."""
    most = 0
    for value in values:
        if math.isfinite(value):
            digits = f"{value:.{_FINEST}f}".rstrip("0")
            most = max(most, len(digits) - digits.index(".") - 1)
    return most


def signed(words: str) -> str:
    """Words with the sign of a number below nought in them as wide as a figure, where a hyphen is a stroke."""
    return re.sub(r"(?<![\w.)])-(?=\.?\d)", "\N{MINUS SIGN}", words)


def written(among: Iterable[float], places: int | None = None) -> Callable[[float], str]:
    """A function that writes a number of an axis as the numbers ``among`` are written, all alike.

    Each has as many digits after its point as the one that needs most,
    or ``places``. A number below nought has a minus sign and not a
    hyphen. The thousands are set apart where any number is ten thousand
    or more, so a year is written as one. A number too large or too small
    to be read digit by digit has an exponent.
    """
    among = tuple(among)
    places = decimals(among) if places is None else places
    apart = "," if any(1e4 <= abs(value) < math.inf for value in among) else ""

    def write(value: float) -> str:
        size = abs(value)
        if size and not 1e-6 <= size < 1e15:
            text = f"{size:g}"
        else:
            text = f"{size:{apart}.{places}f}"
        return f"\N{MINUS SIGN}{text}" if value < 0 and float(text.replace(",", "")) else text

    return write
