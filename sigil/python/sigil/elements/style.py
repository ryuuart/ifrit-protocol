"""What an element may declare, and how a declaration is read.

A declaration is a keyword argument of an element. Each belongs to one of
three groups, and the set decides which step reads it:

- :data:`PAINT` declarations say how an element is painted: its own box
  (:data:`BOX`), the group it and what it holds are composited as
  (:data:`GROUP`), and where that is painted from where layout put it
  (:data:`~sigil.elements.transform.TRANSFORM`). A kind of element may
  read others of its own beside them.
- :data:`INHERITED` declarations are the type and ink text is set in. An
  element that does not state one has the value of the element it is in.
- Every other declaration is a setting of whatever layout places the
  element. An element keeps those as they were written and knows nothing
  of what they mean: the layout of the tree it is mounted on reads them,
  and refuses the ones it does not take.

A paint or type declaration that has more than one spelling is read where
it is written, by :data:`READ`, into the one form painting takes: an angle
into radians, a corner radius into a number or four, a shadow into a
list. One that cannot be read is refused there, naming itself: a shape
that is neither a path nor a function, for one.
"""

from __future__ import annotations

import dataclasses

from ..text import STYLE as _TEXT_STYLE
from . import outline, shadow, transform
from .transform import TRANSFORM

__all__ = ["BOX", "GROUP", "INHERITED", "PAINT", "READ", "declarations"]

#: The declarations that paint an element's own box: what it is filled
#: with, its border's colour, how its corners are rounded, the shadows it
#: casts, and the shape all of those follow in place of the box.
BOX = frozenset({"fill", "border_color", "border_radius", "box_shadow", "shape"})

#: The declarations that say how an element and everything in it meet what
#: is beneath them, as one group: faded, blended, blurred.
GROUP = frozenset({"opacity", "blend", "blur"})

#: The declarations that paint an element: what every kind this package offers reads.
PAINT = BOX | GROUP | TRANSFORM

#: The declarations text is set by, which an element takes from the one it
#: is in when it states none: the ink text is painted in, how its lines are
#: aligned, the shadows its glyphs cast, and every text style property but
#: its colour, which is the ink.
INHERITED = frozenset({"ink", "align", "text_shadow"} | (set(_TEXT_STYLE) - {"color"}))

#: What a tree is set in where no element says otherwise.
ROOT = {"ink": "#000000", "align": "start", "size": 16.0}


def _radii(name: str, value) -> float | tuple[float, float, float, float]:
    """Corner radii: one for every corner, or CSS's two, three or four, clockwise from the top left."""
    parts = value if isinstance(value, (tuple, list)) else (value,)
    if not 1 <= len(parts) <= 4 or any(isinstance(part, bool) or not isinstance(part, (int, float)) for part in parts):
        raise TypeError(f"'{name}' takes a number, or up to four for the corners clockwise from the top left, "
                        f"not {value!r}")
    if any(part < 0 for part in parts):
        raise ValueError(f"'{name}' takes radii of zero or more, not {value!r}")
    parts = tuple(float(part) for part in parts)
    if len(parts) == 1:
        return parts[0]
    top_left, top_right, bottom_right, bottom_left = (
        (parts[0], parts[1], parts[0], parts[1]) if len(parts) == 2
        else (parts[0], parts[1], parts[2], parts[1]) if len(parts) == 3
        else parts)
    if top_left == top_right == bottom_right == bottom_left:
        return top_left
    return (top_left, top_right, bottom_right, bottom_left)


def _amount(name: str, value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"'{name}' takes a number, not {value!r}")
    return float(value)


def _sigma(name: str, value) -> float:
    sigma = _amount(name, value)
    if sigma < 0:
        raise ValueError(f"'{name}' takes a blur of zero or more, not {value!r}")
    return sigma


def _blend(name: str, value) -> str:
    if not isinstance(value, str):
        raise TypeError(f"'{name}' takes the name of a blend, such as 'multiply', not {value!r}")
    return value


#: How each declaration with more than one spelling is read, by name. A
#: reader is given the name and the value as written, and answers the
#: value painting takes.
READ = {
    "border_radius": _radii,
    "shape": outline.shape,
    "box_shadow": shadow.box_shadows,
    "text_shadow": shadow.text_shadows,
    "opacity": _amount,
    "blend": _blend,
    "blur": _sigma,
    "translate_x": transform.distance,
    "translate_y": transform.distance,
    "rotate": transform.angle,
    "skew_x": transform.angle,
    "skew_y": transform.angle,
    "scale": transform.factor,
    "scale_x": transform.factor,
    "scale_y": transform.factor,
    "transform_origin": transform.origin,
}


def declarations(kind, given: dict, typed=None) -> tuple[dict, dict, dict]:
    """An element's keyword arguments sorted into layout settings, own and inherited declarations.

    ``kind`` is the element's :class:`~sigil.elements.Kind`: its
    ``declares`` are the names the element may state of its own. ``typed``
    is a layout's settings object, whose stated fields are settings too.
    Own and inherited declarations are read by :data:`READ` on the way.
    """
    settings: dict = {}
    own: dict = {}
    inherited: dict = {}
    if typed is not None:
        if not dataclasses.is_dataclass(typed) or isinstance(typed, type):
            raise TypeError(f"'layout' takes a layout's settings, such as BoxLayout.Settings(...), not {typed!r}")
        for field in dataclasses.fields(typed):
            value = getattr(typed, field.name)
            if value is not None:
                settings[field.name] = value
    for name, value in given.items():
        if value is None:
            settings.pop(name, None)
        elif name in kind.declares:
            own[name] = READ[name](name, value) if name in READ else value
        elif name in INHERITED:
            inherited[name] = READ[name](name, value) if name in READ else value
        else:
            settings[name] = value
    return settings, own, inherited
