"""What tells apart the makers and functions an element is given, which are asked what they show as it is painted.

Everything else an element states is a value, and two that are equal show
the same. A maker or a function may equal another, or be the very one given
before, and answer otherwise.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

from sigil.compositor import is_maker
from . import style

__all__ = ["live", "told"]


def told(value, unhashable: Callable = id):
    """What tells a paint step, or a maker or a function that is declared, from another.

    Each is asked what it shows whenever the element is painted. One that
    can be hashed is a value that stays as it is, and is told by equality;
    one that cannot may equal another and show otherwise later, and is told
    by what ``unhashable`` answers of it, which it is unless another is given.
    """
    try:
        hash(value)
    except Exception:
        return unhashable(value)
    return value


def live(declared: Mapping) -> list:
    """What tells apart the makers and functions among declared values or a kind's options, alone or in a list of them.

    What a maker makes is asked for whenever the element is painted, so it
    is told as a paint step is. What a function answers is kept with what
    the element painted, so one that cannot be hashed, which may have
    changed since it was last given, is told from everything, itself in
    another element among them.
    """
    return [told(value) if is_maker(value) else told(value, _anew) for stated in declared.values()
            if stated.__class__ not in style.SIMPLE
            for value in (stated if isinstance(stated, tuple) else (stated,))
            if value.__class__ not in style.SIMPLE and (callable(value) or is_maker(value))]


def _anew(value) -> object:
    """What nothing else is told by, for a value that may have changed each time it is given."""
    return object()
