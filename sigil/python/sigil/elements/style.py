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

A paint or type declaration that has more than one spelling, or a range,
is read where it is written, by :data:`READ`, into the one form painting
takes: an angle into radians, a corner radius into a number or four, a
shadow into a list. One that cannot be read is refused there, naming
itself: a shape that is neither a path nor a function, a colour that is
not one, a blend no layer has, a number that is not finite, a size below
zero, a family or a font's settings that are not text, a truth that is
not ``True`` or ``False``, or an alignment lines do not have.
Every number is read by :func:`sigil.elements.length.number`, so it is
anything Python counts as one but a truth value.

A length is read by :mod:`sigil.elements.length`: a point becomes units
where it is written, and an em or a rem is kept as it was written, since
the sizes it is times are known only where the element is placed. There
:func:`resolved` brings the declarations that hold one to units.
"""

from __future__ import annotations

import dataclasses

from .. import _native
from .. import color as colors
from .. import compositor
from ..text import STYLE as _TEXT_STYLE
from . import fill as fills
from . import length as lengths
from . import outline, shadow, transform
from .kept import Kept
from .transform import TRANSFORM

__all__ = ["BOX", "GROUP", "INHERITED", "PAINT", "READ", "declarations", "read", "resolved"]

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

# What an element is given beside its declarations, which no rule states,
# each with what it is.
_GIVEN = {
    "key": "it names the element among its siblings",
    "children": "they are what the element holds",
    "paint": "it is the steps the element is painted by",
    "content": "it is what the element shows",
    "options": "they are its kind's own settings that are not declarations",
    "layout": "it is the layout's settings as one object, and each of them is stated by its own name, "
              "such as width=120",
    "classes": "they are the names a selector matches the element by",
    "sheet": "it is the rules that apply to the element and everything in it",
}

# What text(...) takes beside its parts and its declarations: how the text
# is broken into lines and set, which no rule states.
_TEXT_OPTIONS = frozenset({"wrap", "max_lines", "ellipsis", "indent", "hanging", "writing_mode", "paragraph_spacing"})

#: What a tree is set in where no element says otherwise.
ROOT = {"ink": "#000000", "align": "start", "size": 16.0}


def _radii(name: str, value) -> float | str | tuple:
    """Corner radii: one for every corner, or CSS's two, three or four, clockwise from the top left.

    Each is a length, so a radius in ems or rems stays text until the tree
    brings it to units.
    """
    # One radius for every corner, written as a number, is read without a question.
    if value.__class__ is float or value.__class__ is int:
        if 0 <= value <= lengths.FURTHEST:
            return float(value)
        if value < 0:
            raise ValueError(f"'{name}' takes radii of zero or more, not {value!r}")
        return lengths.number(name, value, "radii")
    parts = value if isinstance(value, (tuple, list)) else (value,)
    takes = (f"'{name}' takes a length, or up to four for the corners clockwise from the top left, each a number "
             f"or text such as '12px', '12pt', '1.5em' or '0.75rem', not {value!r}")
    try:
        if not 1 <= len(parts) <= 4:
            raise TypeError
        parts = tuple(lengths.read(name, part) for part in parts)
    except TypeError:
        raise TypeError(takes) from None
    except ValueError as problem:
        raise ValueError(f"{takes}: {problem}") from None
    if any(lengths.resolved(part, 1.0, 1.0) < 0 for part in parts):
        raise ValueError(f"'{name}' takes radii of zero or more, not {value!r}")
    if len(parts) == 1:
        return parts[0]
    top_left, top_right, bottom_right, bottom_left = (
        (parts[0], parts[1], parts[0], parts[1]) if len(parts) == 2
        else (parts[0], parts[1], parts[2], parts[1]) if len(parts) == 3
        else parts)
    if top_left == top_right == bottom_right == bottom_left:
        return top_left
    return (top_left, top_right, bottom_right, bottom_left)


def _opacity(name: str, value) -> float:
    """How opaque: from 0 to 1, a number beyond either read as that end, as CSS reads one."""
    return min(1.0, max(0.0, lengths.number(name, value)))


def _sigma(name: str, value) -> float | str:
    sigma = lengths.read(name, value)
    if lengths.resolved(sigma, 1.0, 1.0) < 0:
        raise ValueError(f"'{name}' takes a blur of zero or more, not {value!r}")
    return sigma


def _size(name: str, value) -> float | str:
    size = lengths.read(name, value)
    if lengths.resolved(size, 1.0, 1.0) < 0:
        raise ValueError(f"'{name}' takes a size of zero or more, not {value!r}")
    return size


def _multiple(name: str, value) -> float:
    """A multiple of the size, zero or more."""
    return lengths.number(name, value, "a multiple of the size, a number such as 1.2", least=0.0)


def _weight(name: str, value) -> float:
    """How heavy a face is asked for: from 1 to 1000, 400 regular, as CSS weighs one."""
    return lengths.number(name, value, "a weight from 1 to 1000, such as 400 or 700", least=1.0, most=1000.0)


def _stretch(name: str, value) -> float:
    """How wide a face is asked for: a multiple of its normal width, zero or more."""
    return lengths.number(name, value, "a multiple of the face's normal width, such as 1.25", least=0.0)


def _text(name: str, value) -> str:
    """Text the type is set by as written: a family's name, or CSS's variation or feature settings.

    Settings are read as text is set by, and a list that cannot be read
    whole is refused.
    """
    if not isinstance(value, str):
        what = "the name of a font family, such as 'Inter'" if name == "family" else (
            "CSS's settings as text, such as '\"wght\" 650'" if name == "variations"
            else "CSS's settings as text, such as '\"tnum\", \"liga\" 0'")
        raise TypeError(f"'{name}' takes {what}, not {value!r}")
    if name != "family" and _SETTINGS[(name, value)] is None:
        try:
            _native.Paragraph("", {name: value})
        except ValueError as problem:
            raise ValueError(f"'{name}' takes CSS's settings as text: {problem}") from None
        _SETTINGS.put((name, value), True)
    return value


# Feature and variation settings read, kept so that text written again is not read again.
_SETTINGS = Kept(1024)


def _truth(name: str, value) -> bool:
    """Whether the type is italic, underlined or struck through: ``True`` or ``False``."""
    if value is not True and value is not False:
        raise TypeError(f"'{name}' takes True or False, not {value!r}")
    return value


# How lines of text are aligned: the names sigil.text.layout takes as ``align``.
_ALIGNS = tuple(_native.Paragraph.ALIGNS)


def _align(name: str, value) -> str:
    if not isinstance(value, str) or value not in _ALIGNS:
        raise ValueError(f"'{name}' takes one of {', '.join(_ALIGNS)}, not {value!r}")
    return value


# The names a layer has taken as blends: the binding holds the one list of them.
_BLENDS: set[str] = set()


#: How an image's source is fitted to the room its element has, by the names of CSS ``object-fit``.
FITS = ("fill", "contain", "cover", "none")


def _fit(name: str, value) -> str:
    if not isinstance(value, str) or value not in FITS:
        raise ValueError(f"'{name}' takes the way an image fits its box, one of {', '.join(FITS)}, not {value!r}")
    return value


def _blend(name: str, value) -> str:
    if not isinstance(value, str):
        raise TypeError(f"'{name}' takes the name of a blend, such as 'multiply', not {value!r}")
    if value not in _BLENDS:
        try:
            _native.Picture().push(blend=value)
        except ValueError as problem:
            raise ValueError(f"'{name}' takes the name of a blend, such as 'multiply', not {value!r}: "
                             f"{problem}") from None
        _BLENDS.add(value)
    return value


# Colours read as text, kept so that text written again is not read again.
_COLOURS = Kept(16384)

# What each declaration that paints takes, as a refusal says it.
_PAINTS = {
    "fill": "a colour, a paint or a fill laid against the box",
    "border_color": "a colour or a paint",
    "ink": "a colour or a paint",
}
_PAINTS_ARE = ("a colour is CSS colour text or three or four numbers; a paint is a Gradient, an Image, a "
               "composition, or a surface's name with its width and height, such as ('feed', 640, 360)")


def _paint(name: str, value):
    """A colour or a paint as painting takes it, read where it is written.

    A colour is CSS colour text, or three or four numbers in a tuple or a
    list, which are answered as a tuple. A surface a device is handed is
    its name with its width and height, answered as a tuple too. A
    gradient, an image and a composition are painted as written. A fill
    laid against the box, made by :mod:`sigil.elements.fill` or a function
    of the box's size, is taken by ``fill`` alone, since a border and a
    text's glyphs are not laid against a box. Anything else is refused
    here, naming the declaration.
    """
    if isinstance(value, str):
        if _COLOURS[value] is None:
            try:
                colors.rgba(value)
            except (TypeError, ValueError):
                raise ValueError(f"'{name}' takes {_PAINTS[name]}, not {value!r}: {_PAINTS_ARE}") from None
            _COLOURS.put(value, True)
        return value
    if isinstance(value, (tuple, list)):
        try:
            if len(value) == 3 and isinstance(value[0], str):
                return (value[0], lengths.number(name, value[1], least=0.0), lengths.number(name, value[2], least=0.0))
            if len(value) in (3, 4):
                return tuple(lengths.number(name, part) for part in value)
        except (TypeError, ValueError):
            pass
        raise ValueError(f"'{name}' takes {_PAINTS[name]}, not {value!r}: {_PAINTS_ARE}")
    if (isinstance(value, (_native.Gradient, _native.Image, compositor.Node)) or compositor.is_maker(value)
            or (name == "fill" and (isinstance(value, fills.Laid) or callable(value)))):
        return value
    if isinstance(value, fills.Laid) or callable(value):
        raise TypeError(f"'{name}' takes {_PAINTS[name]}, not {value!r}: a fill laid against the box is a fill's "
                        f"alone, since a border and a text's glyphs are not laid against a box")
    raise TypeError(f"'{name}' takes {_PAINTS[name]}, not {value!r}: {_PAINTS_ARE}")


#: How each declaration with more than one spelling is read, by name. A
#: reader is given the name and the value as written, and answers the
#: value painting takes.
READ = {
    "fill": _paint,
    "border_color": _paint,
    "ink": _paint,
    "border_radius": _radii,
    "shape": outline.shape,
    "box_shadow": shadow.box_shadows,
    "text_shadow": shadow.text_shadows,
    "opacity": _opacity,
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
    "size": _size,
    "letter_spacing": lengths.read,
    "word_spacing": lengths.read,
    "line_height": _multiple,
    "weight": _weight,
    "stretch": _stretch,
    "family": _text,
    "variations": _text,
    "features": _text,
    "italic": _truth,
    "underline": _truth,
    "strikethrough": _truth,
    "align": _align,
    "fit": _fit,
}

# The declarations whose values may hold an em or a rem once read, and the
# ones among them that hold shadows.
_RELATIVE = frozenset({"border_radius", "blur", "translate_x", "translate_y", "transform_origin", "size",
                       "letter_spacing", "word_spacing", "box_shadow", "text_shadow"})
_SHADOWS = frozenset({"box_shadow", "text_shadow"})


def read(name: str, value):
    """One declaration's value as painting takes it.

    A name :data:`READ` has a reader for is read by it, and refused there
    when its value cannot be; any other value is answered as written.
    """
    return READ[name](name, value) if name in READ else value


def declarations(kind, given: dict, typed=None, *, reading: bool = True) -> tuple[dict, dict, dict, bool]:
    """An element's keyword arguments sorted into layout settings, own and inherited declarations.

    ``kind`` is the element's :class:`~sigil.elements.Kind`: its
    ``declares`` are the names the element may state of its own, a type
    or ink name is inherited, and every other name is a setting of the
    layout. ``typed`` is a layout's settings object, whose stated fields
    are settings too. Own and inherited declarations are read by
    :func:`read` on the way, unless ``reading`` is false because
    ``given`` was read already, as a rule's declarations are; the last of
    the four answered is whether one of them, once read, holds an em or a
    rem.
    """
    settings: dict = {}
    own: dict = {}
    inherited: dict = {}
    relative = False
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
            continue
        declared = own if name in kind.declares else inherited if name in INHERITED else None
        if declared is None:
            settings[name] = value
            continue
        if name in READ:
            if reading:
                value = READ[name](name, value)
            if not relative and name in _RELATIVE:
                relative = _unresolved(name, value)
        declared[name] = value
    return settings, own, inherited, relative


def _unresolved(name: str, value) -> bool:
    """Whether a declaration :data:`READ` has read holds an em or a rem, which it keeps as text."""
    if name in _SHADOWS:
        return any(isinstance(getattr(cast, part), str) for cast in value for part in shadow.LENGTHS)
    return lengths.unresolved(value)


def _in_units(name: str, value, em: float, rem: float):
    if name in _SHADOWS:
        return tuple(dataclasses.replace(cast, **{part: lengths.resolved(getattr(cast, part), em, rem)
                                                  for part in shadow.LENGTHS})
                     for cast in value)
    return lengths.resolved(value, em, rem)


def resolved(declared: dict, em: float, rem: float) -> dict:
    """Declarations as :func:`declarations` read them, with every em times ``em`` and every rem times ``rem``.

    The same dictionary when none holds an em or a rem, so declarations
    that state none are never copied.
    """
    changed = {name: _in_units(name, value, em, rem) for name, value in declared.items()
               if name in _RELATIVE and _unresolved(name, value)}
    return {**declared, **changed} if changed else declared
