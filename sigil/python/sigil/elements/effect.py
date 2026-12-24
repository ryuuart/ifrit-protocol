"""Effects as they are declared: filters over an element and over what lies beneath it, and masks, in CSS's words.

A list of filters is a tuple of :class:`Step`, each a function of a
drawing with what it is given beside it, so two lists that say the same
are equal.
"""

from __future__ import annotations

import functools
from collections.abc import Mapping
from dataclasses import dataclass, field

from sigil import _laid as laying
from sigil import _native
from sigil import _position as positions
from sigil import compositor as composition
from sigil import filters
from . import fill as fills
from .held import held

__all__ = ["EFFECTS", "READ", "STATED", "Step"]

#: The declarations read here.
EFFECTS = frozenset({"filter", "backdrop_filter", "mask_image", "mask_mode", "mask_size"})
#: The ones that change what is painted by themselves.
STATED = ("filter", "backdrop_filter", "mask_image")

#: What of a mask lets the element through, by the names of CSS ``mask-mode``.
MODES = ("alpha", "luminance")


@dataclass(frozen=True)
class Step:
    """One filter: a function of a drawing, and what it is given after the drawing."""

    function: object
    given: tuple = ()
    #: Read only, and a copy of what was given: a filter's text is read once for every element that states it.
    named: Mapping = field(default_factory=dict)

    def __post_init__(self):
        object.__setattr__(self, "given", held(self.given))
        object.__setattr__(self, "named", held(dict(self.named)))

    def __call__(self, drawing) -> composition.Node:
        made = self.function(drawing, *self.given, **self.named)
        if not isinstance(made, composition.Node):
            raise TypeError(f"a filter answers a composition of the drawing it is given, not {made!r}")
        return made


def _filters(name: str, value) -> tuple[Step, ...]:
    """A list of filters: CSS's text, a function of a drawing, or several of either, the first running first."""
    if isinstance(value, str):
        return tuple(Step(function, (), given) for function, given in filters._read(value))
    if isinstance(value, Step):
        return (value,)
    if isinstance(value, functools.partial):
        return (_partial(value),)
    if isinstance(value, (tuple, list)):
        return tuple(step for each in value for step in _filters(name, each))
    if callable(value) and not isinstance(value, composition.Node) and not composition.is_maker(value):
        return (Step(value),)
    raise TypeError(f"'{name}' takes CSS's filter functions as text, such as 'blur(4px) saturate(1.4)', a function "
                    f"of a drawing, such as sigil.filters.glow, or a list of them, not {value!r}")


def _partial(value: functools.partial) -> Step:
    """A function of a drawing with what it is given, read as CSS's text of the same is where the text can say it."""
    function, given, named = value.func, value.args, value.keywords
    first = {filters.blur: "std_deviation", filters.opacity: "amount"}.get(function)
    if first is not None and len(given) == 1 and first not in named:
        given, named = (), {first: given[0], **named}
    if function in (filters.blur, filters.drop_shadow):
        named = {name: filters._length(name, each) if name in ("x", "y", "std_deviation")
                 and not isinstance(each, (tuple, list)) else each for name, each in named.items()}
    return Step(function, given, named)


def _mask(name: str, value):
    """A mask: a gradient, an image, a drawing, or a function of the box's size that answers a paint."""
    if isinstance(value, str):
        if value.strip().lower() == "none":
            return None
        value = fills.css(value) or value
    if (isinstance(value, (laying.Laid, _native.Gradient, _native.Image, composition.Node))
            or composition.is_maker(value) or callable(value)):
        return value
    raise TypeError(f"'{name}' takes a gradient, an image, a drawing or a composition, not {value!r}")


def _mode(name: str, value) -> str:
    if value not in MODES:
        raise ValueError(f"'{name}' takes alpha or luminance, not {value!r}")
    return value


def _mask_size(name: str, value):
    """How large a mask's image is: a word, or its width and height, each a length or ``None`` for auto."""
    parts = value.split() if isinstance(value, str) else value if isinstance(value, (tuple, list)) else (value,)
    if len(parts) == 1 and parts[0] in ("auto", "cover", "contain"):
        return parts[0]
    if not 1 <= len(parts) <= 2:
        raise ValueError(f"'{name}' takes auto, cover, contain, or a width and a height, not {value!r}")
    read = tuple(None if part is None or part == "auto" else positions.distance(name, part) for part in parts)
    if any(part is not None and not isinstance(part[0], str) and part[0] < 0.0 for part in read):
        raise ValueError(f"'{name}' takes sizes of zero or more, not {value!r}")
    return read if len(read) == 2 else (read[0], None)


#: How each declaration here is read.
READ = {"filter": _filters, "backdrop_filter": _filters, "mask_image": _mask, "mask_mode": _mode,
        "mask_size": _mask_size}
