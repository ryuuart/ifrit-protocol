"""What tells apart the makers and functions an element is given, which are asked what they show as it is painted.

Everything else an element states is a value, and two that are equal show
the same. A maker or a function that can be hashed is a value too, which
stays as it is. One that cannot be may equal another, or be the very one
given before, and answer otherwise.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Iterator, Mapping
from types import MappingProxyType

from sigil import _native
from sigil.compositor import is_maker
from .held import held
from .style import SIMPLE
from .variable import Var

__all__ = ["changeable", "live", "told"]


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
    """What tells apart the makers and functions among declared values or a kind's options, however deep in them.

    What a maker makes is asked for whenever the element is painted, so it
    is told as a paint step is. What a function answers is kept with what
    the element painted, so one that cannot be hashed is told by all it
    holds now, and where that is not known is told from everything, itself
    in another element among them.
    """
    return [told(value) if is_maker(value) else told(value, _as_it_is) for value in _asked(declared.values())]


def changeable(value) -> bool:
    """Whether a value is, or holds, a maker or a function that cannot be hashed, and so may answer otherwise later."""
    if value.__class__ in SIMPLE:
        return False
    for each in _asked((value,)):
        try:
            hash(each)
        except Exception:
            return True
    return False


def _asked(values) -> Iterator:
    """The makers and functions among ``values``: each itself, or in a list, a dictionary or a variable's fallback."""
    for value in values:
        if value.__class__ in SIMPLE:
            continue
        if isinstance(value, tuple):
            yield from _asked(value)
        elif value.__class__ is MappingProxyType:
            yield from _asked(value.values())
        elif value.__class__ is Var:
            yield from _asked((value.fallback,))
        elif callable(value) or is_maker(value):
            yield value


def _as_it_is(value) -> object:
    """A function that cannot be hashed, as a value equal to that of another only while the two hold the same.

    What a frozen dataclass answers is made of its fields, which it cannot
    have others of, though a list or a path among them may be changed where
    it is. So it is its class and its fields as they are now. What any
    other function reads is not known, and nothing else is told by it.
    """
    described = vars(type(value)).get("__dataclass_params__")
    if described is None or not (described.frozen and described.eq):
        return object()
    return (type(value), *[_field(getattr(value, field.name)) for field in dataclasses.fields(value) if field.compare])


def _field(value):
    if value.__class__ in (list, tuple):
        return value.__class__([_field(part) for part in value])
    return held(value) if isinstance(value, _native.Path) else told(value, _as_it_is)
