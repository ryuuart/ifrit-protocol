"""What an element is given, held so that it stays as it was given.

A list a sketch hands an element is still the sketch's to edit, and an
element that read it again would say something else than the tree that
mounted it was told. So what is given in a list is taken out of it as the
element is made. Anything that is not a list, a tuple or a dictionary is
one thing the sketch made, such as an image, a path, a maker or a function,
and is held as it is, never copied.
"""

from __future__ import annotations

import copy
import dataclasses
from types import MappingProxyType

__all__ = ["held", "typed"]

# The classes of values that hold nothing.
_PLAIN = frozenset({str, int, float, bool, type(None)})


def held(value):
    """``value`` with every list in it a tuple, and every dictionary a copy that is read only, however deep.

    A tuple with neither in it is answered as it is, and so is any other value.
    """
    if value.__class__ in _PLAIN:
        return value
    if isinstance(value, tuple):
        parts = [held(part) for part in value]
        if all(part is given for part, given in zip(parts, value)):
            return value
        # A tuple with names is made again with them.
        return getattr(value, "_make", tuple)(parts)
    if isinstance(value, list):
        return tuple([held(part) for part in value])
    if isinstance(value, (dict, MappingProxyType)):
        return MappingProxyType({name: held(part) for name, part in value.items()})
    return value


def typed(settings):
    """A layout's settings object as an element holds it: itself where nothing it says can change, else a copy that says it.

    What is not an object of a dataclass is refused.
    """
    if not dataclasses.is_dataclass(settings) or isinstance(settings, type):
        raise TypeError(f"'layout' takes a layout's settings, such as BoxLayout.Settings(...), not {settings!r}")
    changed = {}
    for field in dataclasses.fields(settings):
        given = getattr(settings, field.name)
        value = held(given)
        if value is not given:
            changed[field.name] = value
    if not changed and settings.__dataclass_params__.frozen:
        return settings
    settings = copy.copy(settings)
    for name, value in changed.items():
        # Set past the class's own refusal, which a frozen one has.
        object.__setattr__(settings, name, value)
    return settings
