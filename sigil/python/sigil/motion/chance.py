"""Chance that keeps nothing: the same seed and index draw the same value, in any order and in every frame.

A ``seed`` is a number or a word. Two draws at one index that should not
follow each other take seeds of their own: ``random(index, seed="x")``
and ``random(index, seed="y")``. What is asked about is one number, or a
place: a tuple of coordinates, such as ``(column, row)`` or
``(x, y, time)``. Each may be an array, and the answer is then an array.
"""

from __future__ import annotations

import math
import operator
import zlib
from functools import lru_cache
from numbers import Number
from typing import TYPE_CHECKING, Any, Sequence, TypeVar, overload

from sigil import _checked
from .values import finite
from .waves import Time

if TYPE_CHECKING:
    import numpy

__all__ = ["OCTAVES", "noise", "random", "random_item"]

Item = TypeVar("Item")

#: The most octaves of noise: each past it would be of numbers too large to have a part between them.
OCTAVES = 32

_WORD = 0xFFFFFFFFFFFFFFFF
_STRIDE = 0x9E3779B97F4A7C15


def _scrambled(bits: Any) -> Any:
    """Sixty-four bits, each of them changed by every bit handed in."""
    bits = (bits ^ (bits >> 30)) * 0xBF58476D1CE4E5B9 & _WORD
    bits = (bits ^ (bits >> 27)) * 0x94D049BB133111EB & _WORD
    return bits ^ (bits >> 31)


@lru_cache(maxsize=1024)
def _key(use: str, seed: int | str) -> int:
    """Where a seed's draws start, apart from what another use draws from the same seed."""
    seed = _checked.seed(seed)
    number = zlib.crc32(seed.encode()) if isinstance(seed, str) else seed
    return _scrambled((number * _STRIDE + zlib.crc32(use.encode())) & _WORD)


def _folded(index: Any, bits: Any) -> Any:
    """The bits drawn by a whole number, or by each in an array of them, after ``bits``."""
    if getattr(index, "ndim", 0):
        index = index.astype("int64").astype("uint64") * _STRIDE
    else:
        index = operator.index(index) * _STRIDE & _WORD
    return _scrambled((index + bits) & _WORD)


def _fraction(bits: Any) -> Any:
    """Sixty-four bits as a number from 0 up to 1."""
    return (bits >> 11) * 2.0**-53


def _unit(index: Any, key: int) -> Any:
    """A number from 0 up to 1 for a whole number or a place of them, or for each in arrays of them."""
    bits = key
    for part in _coordinates("index", index):
        if not _is_whole(part):
            given = "an array with fractions in it" if getattr(part, "ndim", 0) else repr(index)
            raise TypeError(f"'index' takes a whole number, or a tuple of them such as (column, row), not {given}")
        bits = _folded(part, bits)
    return _fraction(bits)


def _coordinates(name: str, place: Any) -> tuple[Any, ...]:
    """The coordinates of a place, one number being a place on a line."""
    parts = place if isinstance(place, tuple) else (place,)
    if not parts:
        raise ValueError(f"'{name}' is a number or a tuple of coordinates, not an empty one")
    for part in parts:
        if not isinstance(part, Number) and not hasattr(part, "dtype"):
            raise TypeError(f"'{name}' is a number or a tuple of coordinates such as (x, y), not {place!r}")
        finite(**{name: part})
    return parts


def _is_whole(part: Any) -> bool:
    """Whether a coordinate is a whole number, or an array of nothing else, whatever type it holds them in."""
    if getattr(part, "ndim", 0):
        return part.dtype.kind in "iub" or bool((part % 1 == 0).all())
    try:
        operator.index(part)
    except TypeError:
        return False
    return True


@overload
def random(index: int, *, step: float | None = None, seed: int | str = 0) -> float: ...
@overload
def random(index: int, low: float, high: float, *, step: float | None = None, seed: int | str = 0) -> float: ...
@overload
def random(index: numpy.ndarray, *, step: float | None = None, seed: int | str = 0) -> numpy.ndarray: ...
@overload
def random(index: numpy.ndarray, low: float, high: float, *, step: float | None = None,
           seed: int | str = 0) -> numpy.ndarray: ...
@overload
def random(index: tuple[int, ...], low: float = ..., high: float = ..., *, step: float | None = None,
           seed: int | str = 0) -> float: ...
@overload
def random(index: tuple[int | numpy.ndarray, ...], low: float = ..., high: float = ..., *, step: float | None = None,
           seed: int | str = 0) -> numpy.ndarray: ...
def random(index: Any, low: float | None = None, high: float | None = None, *, step: float | None = None,
           seed: int | str = 0) -> Any:
    """The number that chance gives ``index``, from ``low`` to ``high`` or from 0 to 1, by a ``step`` when it is said.

    ``random(index, 1, 6, step=1)`` is a die, both ends among its faces,
    and ``random((column, row))`` is a draw for a cell of a grid.
    The index comes first: it is what makes one draw another. Beside
    Python's own module of this name it is written ``motion.random``.
    """
    if (low is None) != (high is None):
        raise TypeError("random takes an index and then a low and a high, or neither: random(index, 1, 6)")
    if low is None:
        low, high = 0.0, 1.0
    finite(low=low, high=high)
    drawn = _unit(index, _key("random", seed))
    if step is None:
        return low + (high - low) * drawn
    finite(step=step)
    if step <= 0.0:
        raise ValueError(f"'step' is a number above 0, not {step!r}")
    # A range that is a whole number of steps but for rounding holds its end.
    count = max(math.floor((high - low) / step + 0.001), 0) + 1
    return low + step * (drawn * count // 1)


def random_item(index: int | tuple[int, ...], items: Sequence[Item], *, seed: int | str = 0) -> Item:
    """The one of ``items`` that chance gives ``index``, each as likely as another."""
    if len(items) == 0:
        raise ValueError("'items' is what one is chosen from, and holds none")
    drawn = _unit(index, _key("random_item", seed))
    if getattr(drawn, "ndim", 0):
        raise TypeError("'index' of random_item is one whole number or one tuple of them, not an array")
    return items[int(drawn * len(items))]


@overload
def noise(time: Time, low: float = -1.0, high: float = 1.0, *, frequency: float = 1.0, seed: int | str = 0,
          num_octaves: int = 1, falloff: float = 0.5) -> Time: ...
@overload
def noise(time: tuple[float, ...], low: float = -1.0, high: float = 1.0, *, frequency: float = 1.0,
          seed: int | str = 0, num_octaves: int = 1, falloff: float = 0.5) -> float: ...
@overload
def noise(time: tuple[float | numpy.ndarray, ...], low: float = -1.0, high: float = 1.0, *, frequency: float = 1.0,
          seed: int | str = 0, num_octaves: int = 1, falloff: float = 0.5) -> numpy.ndarray: ...
def noise(time: Any, low: float = -1.0, high: float = 1.0, *, frequency: float = 1.0, seed: int | str = 0,
          num_octaves: int = 1, falloff: float = 0.5) -> Any:
    """A smooth wander between ``low`` and ``high``, making for a new value ``frequency`` times a second.

    A tuple is a place, and the wander is smooth every way from it:
    ``noise((x, y))`` is a still field, making for a new value
    ``frequency`` times a unit, and ``noise((x, y, time))`` one that
    changes. Coordinates that are arrays are met as NumPy meets them, a
    row with a column being every place of a grid.

    Each octave past the first adds a tremble twice as quick and
    ``falloff`` as strong, a number of 0 or more, and leaves the range as
    it is.
    """
    num_octaves = _checked.count("num_octaves", num_octaves, least=1, most=OCTAVES)
    falloff = _checked.number("falloff", falloff, "a number of 0 or more", least=0.0)
    finite(low=low, high=high, frequency=frequency)
    place = [part * frequency for part in _coordinates("time", time)]
    total, weight, weights = 0.0, 1.0, 0.0
    for octave in range(num_octaves):
        total = total + weight * _smoothed([_cell(part) for part in place], _key(f"noise {octave}", seed))
        weights += weight
        weight *= falloff
        place = [part * 2.0 for part in place]
    return low + (high - low) * total / weights


def _cell(position: Any) -> tuple[Any, Any]:
    """The whole number at or before a position, and how much of the way to the next one's value it has gone."""
    cell = position // 1.0
    across = position - cell
    # The rate and its own rate are both zero at each value, so the
    # wander has no corner where it sets off for the next.
    eased = across * across * across * (across * (across * 6.0 - 15.0) + 10.0)
    return cell if getattr(cell, "ndim", 0) else int(cell), eased


def _smoothed(cells: list[tuple[Any, Any]], bits: Any) -> Any:
    """Between the values drawn at every corner of the cell a place is in, one coordinate after another."""
    (cell, eased), *rest = cells
    start, end = _folded(cell, bits), _folded(cell + 1, bits)
    start, end = (_smoothed(rest, start), _smoothed(rest, end)) if rest else (_fraction(start), _fraction(end))
    return start + (end - start) * eased
