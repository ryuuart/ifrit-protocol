"""What an element may declare, and how a declaration is read.

A declaration is a keyword argument of an element. Each belongs to one of
three sets, and the set decides which step reads it:

- :data:`LAYOUT` declarations size and place the element's box. They are
  CSS's box properties with underscores for hyphens, and are handed to the
  layout as CSS text.
- :data:`PAINT` declarations say how an element's own box is painted. A
  kind of element may read others of its own beside them.
- :data:`INHERITED` declarations are the type and ink text is set in. An
  element that does not state one has the value of the element it is in.
"""

from __future__ import annotations

from .. import _native
from ..text import STYLE as _TEXT_STYLE

__all__ = ["INHERITED", "LAYOUT", "PAINT", "declarations", "length"]

#: The declarations that size and place a box.
LAYOUT = frozenset(name.replace("-", "_") for name in _native.Boxes.properties())

#: The declarations that paint a box: what every kind this package offers reads.
PAINT = frozenset({"fill", "border_color", "border_radius", "opacity"})

#: The declarations text is set by, which an element takes from the one it
#: is in when it states none: the ink text is painted in, how its lines are
#: aligned, and every text style property but its colour, which is the ink.
INHERITED = frozenset({"ink", "align"} | (set(_TEXT_STYLE) - {"color"}))

#: What a tree is set in where no element says otherwise.
ROOT = {"ink": "#000000", "align": "start", "size": 16.0}

# Layout properties whose numbers are numbers, not lengths.
_BARE = frozenset({
    "flex_grow", "flex_shrink", "aspect_ratio", "grid_row", "grid_column", "grid_row_start",
    "grid_row_end", "grid_column_start", "grid_column_end",
})


def _number(value: float) -> str:
    rounded = round(float(value), 4)
    return str(int(rounded)) if rounded == int(rounded) else repr(rounded)


def length(name: str, value) -> str:
    """A layout declaration as the CSS text the layout reads.

    A number is a length in the surface's units, or a bare number where
    the property takes one; text is CSS as written, such as ``"50%"`` or
    ``"1fr 2fr"``; a tuple is its parts in order, as ``padding=(8, 16)``.
    """
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        raise TypeError(f"'{name}' takes a number or CSS text, not {value!r}")
    if isinstance(value, (int, float)):
        return _number(value) if name in _BARE else _number(value) + "px"
    if isinstance(value, (tuple, list)):
        return " ".join(length(name, part) for part in value)
    raise TypeError(f"'{name}' takes a number or CSS text, not {value!r}")


def declarations(kind, given: dict) -> tuple[dict, dict, dict]:
    """An element's keyword arguments sorted into layout, own and inherited declarations.

    ``kind`` is the element's :class:`~sigil.elements.Kind`: its
    ``declares`` are the names the element may state of its own. A layout
    declaration is checked here, where it was written, so that a value
    the layout would refuse names the element that stated it.
    """
    layout: dict[str, str] = {}
    own: dict = {}
    inherited: dict = {}
    for name, value in given.items():
        if value is None:
            continue
        if name in LAYOUT:
            layout[name] = _checked(kind.name, name, length(name, value))
        elif name in kind.declares:
            own[name] = value
        elif name in INHERITED:
            inherited[name] = value
        else:
            raise TypeError(f"'{name}' is not something a {kind.name} declares: use a layout property "
                            f"({', '.join(sorted(LAYOUT))}), one of {', '.join(sorted(kind.declares))}, "
                            f"or a text property ({', '.join(sorted(INHERITED))})")
    return layout, own, inherited


_scratch: _native.Boxes | None = None
_scratch_box = 0
_accepted: set[tuple[str, str]] = set()


def _checked(kind: str, name: str, value: str) -> str:
    """``value`` once the layout has taken it for ``name``, or a refusal naming the element."""
    global _scratch, _scratch_box
    if (name, value) in _accepted:
        return value
    if _scratch is None:
        _scratch = _native.Boxes()
        _scratch_box = _scratch.create()
    try:
        _scratch.set(_scratch_box, name.replace("_", "-"), value)
    except ValueError as problem:
        raise ValueError(f"on a {kind}: {problem}") from None
    _accepted.add((name, value))
    return value
