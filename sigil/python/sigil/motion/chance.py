"""Chance that keeps nothing: the same seed and index draw the same value, in any order and in every frame.

A ``seed`` is a number or a word. Two draws at one index that should not
follow each other take seeds of their own: ``random(index, seed="x")``
and ``random(index, seed="y")``.
"""

from __future__ import annotations

import math
import operator
import zlib
from functools import lru_cache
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


def _unit(index: Any, key: int) -> Any:
    """A number from 0 up to 1 for a whole number, or for each in an array of them."""
    if getattr(index, "ndim", 0):
        index = index.astype("int64").astype("uint64")
    else:
        index = operator.index(index)
    return (_scrambled((index * _STRIDE + key) & _WORD) >> 11) * 2.0**-53


@overload
def random(index: int, *, step: float | None = None, seed: int | str = 0) -> float: ...
@overload
def random(index: int, low: float, high: float, *, step: float | None = None, seed: int | str = 0) -> float: ...
@overload
def random(index: numpy.ndarray, *, step: float | None = None, seed: int | str = 0) -> numpy.ndarray: ...
@overload
def random(index: numpy.ndarray, low: float, high: float, *, step: float | None = None,
           seed: int | str = 0) -> numpy.ndarray: ...
def random(index: Any, low: float | None = None, high: float | None = None, *, step: float | None = None,
           seed: int | str = 0) -> Any:
    """The number that chance gives ``index``, from ``low`` to ``high`` or from 0 to 1, by a ``step`` when it is said.

    ``random(index, 1, 6, step=1)`` is a die, both ends among its faces.
    The index comes first: it is what makes one draw another. Beside
    Python's own module of this name it is written ``motion.random``.
    """
    if (low is None) != (high is None):
        raise TypeError("random takes an index and then a low and a high, or neither: random(index, 1, 6)")
    if low is None:
        low, high = 0.0, 1.0
    drawn = _unit(index, _key("random", seed))
    if step is None:
        return low + (high - low) * drawn
    finite(step=step)
    if step <= 0.0:
        raise ValueError(f"random goes by a step above 0, not {step}")
    # A range that is a whole number of steps but for rounding holds its end.
    count = max(math.floor((high - low) / step + 0.001), 0) + 1
    return low + step * (drawn * count // 1)


def random_item(index: int, items: Sequence[Item], *, seed: int | str = 0) -> Item:
    """The one of ``items`` that chance gives ``index``, each as likely as another."""
    if not items:
        raise ValueError("random_item needs at least one item")
    return items[int(_unit(index, _key("random_item", seed)) * len(items))]


def noise(time: Time, low: float = -1.0, high: float = 1.0, *, frequency: float = 1.0, seed: int | str = 0,
          octaves: int = 1, falloff: float = 0.5) -> Time:
    """A smooth wander between ``low`` and ``high``, making for a new value ``frequency`` times a second.

    Each octave past the first adds a tremble twice as quick and
    ``falloff`` as strong, and leaves the range as it is.
    """
    if not 1 <= octaves <= OCTAVES:
        raise ValueError(f"'octaves' is a whole number from 1 to {OCTAVES}, not {octaves!r}")
    finite(time=time, frequency=frequency, falloff=falloff)
    position = time * frequency
    total, weight, weights = 0.0, 1.0, 0.0
    for octave in range(octaves):
        cell = position // 1.0
        across = position - cell
        if not getattr(cell, "ndim", 0):
            cell = int(cell)
        key = _key(f"noise {octave}", seed)
        start, end = _unit(cell, key), _unit(cell + 1, key)
        # The rate and its own rate are both zero at each value, so the
        # wander has no corner where it sets off for the next.
        eased = across * across * across * (across * (across * 6.0 - 15.0) + 10.0)
        total = total + weight * (start + (end - start) * eased)
        weights += weight
        weight *= falloff
        position = position * 2.0
    return low + (high - low) * total / weights
