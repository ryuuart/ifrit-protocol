"""Borders and outlines as they are declared, in CSS's words.

A border has a width, a colour and a style on each of four sides, clockwise
from the top. ``border_width``, ``border_color`` and ``border_style`` say
all four at once, with one value or with two, three or four laid out as
CSS lays them; ``border_top_width``, ``border_top_color``,
``border_top_style`` and those of the other sides say one side's.
``border``, ``border_top`` and the rest say all three of one side or of
every side in one value, ``"1px dashed red"``. An ``outline`` has one
width, colour and style, and an ``outline_offset``.

A side is drawn where it states a colour or a style: the colour it does
not state is the element's ink, and the style it does not state is
``"solid"``. A side whose style is ``"none"`` has no width, in layout too.

Whichever is stated last decides: a value for every side takes the place
of one side's stated before it, and one side's stated after it stands. So
does what a stronger rule or the element itself states over a weaker one.
"""

from __future__ import annotations

from sigil import _length as lengths
from . import ink

__all__ = ["JOINED", "NAMES", "OUTLINE", "SIDES", "STYLES", "WIDTHS", "color", "drawn", "expanded", "offset",
           "outlined", "overlaid", "settled", "style", "taken_back", "width"]

#: The sides of a box, clockwise from the top.
SIDES = ("top", "right", "bottom", "left")

#: The styles an edge is drawn in, and ``"none"``, which draws nothing.
STYLES = ("none", "solid", "dashed", "dotted", "double")

#: The widths CSS names, in units.
WIDTHS = {"thin": 1.0, "medium": 3.0, "thick": 5.0}

_COLORS = tuple(f"border_{side}_color" for side in SIDES)
_STYLED = tuple(f"border_{side}_style" for side in SIDES)
_WIDE = tuple(f"border_{side}_width" for side in SIDES)

#: What an element states of its border's painting. How wide it is, is its layout's.
NAMES = frozenset({"border_color", "border_style", *_COLORS, *_STYLED})

#: What an element states of its outline.
OUTLINE = frozenset({"outline_color", "outline_style", "outline_width", "outline_offset"})

# The names that state every side at once, each with one side's names clockwise from the top.
_SIDED = {"border_color": _COLORS, "border_style": _STYLED, "border_width": _WIDE}

# The names that state a width, a style and a colour in one value, each with the three names it states.
_WHOLE = {"border": ("border_width", "border_style", "border_color"),
          "outline": ("outline_width", "outline_style", "outline_color"),
          **{f"border_{side}": (f"border_{side}_width", f"border_{side}_style", f"border_{side}_color")
             for side in SIDES}}

# What the text of a length begins with, and no colour does.
_DIGITS = frozenset("+-.0123456789")

# Every name that takes the place of others.
_OVER = _SIDED.keys() | _WHOLE.keys()
_EVERY_STYLE = frozenset({"border_style", *_STYLED})
_ONE_WIDTH = frozenset(_WIDE)

# What :func:`expanded` has something to do for: the names that state three,
# and one side's, whose place a name for every side may take.
_EXPANDED = frozenset(_WHOLE) | {*_COLORS, *_STYLED, *_WIDE}

#: The names that say something of one another. Declarations with none of
#: them are answered as they are by :func:`expanded` and :func:`settled`.
JOINED = _EXPANDED | _EVERY_STYLE


# -- reading ------------------------------------------------------------


def _four(values):
    """One to four values as the four sides', clockwise from the top; one value when they are alike."""
    top = values[0]
    right = values[1] if len(values) > 1 else top
    bottom = values[2] if len(values) > 2 else top
    left = values[3] if len(values) > 3 else right
    return top if top == right == bottom == left else (top, right, bottom, left)


def _number(value) -> bool:
    return not isinstance(value, (str, tuple, list)) and hasattr(value, "__float__")


def color(name: str, value):
    """``border_color`` as it is written: a colour or a paint for every side, or up to four clockwise from the top.

    Three or four numbers are one colour, and a name with two numbers one
    surface; any other tuple or list holds the sides', and so does text
    that names two, three or four colours.
    """
    if isinstance(value, str):
        listed = ink.parts(value)
        if not 2 <= len(listed) <= 4:
            return ink.read(name, value)
        try:
            return ink.read(name, value)
        except ValueError:
            return _four([ink.read(name, each) for each in listed])
    if isinstance(value, (tuple, list)) and 1 <= len(value) <= 4 and not any(_number(each) for each in value):
        return _four([ink.read(name, each) for each in value])
    return ink.read(name, value)


def _one_style(name: str, value) -> str:
    if not isinstance(value, str) or value not in STYLES:
        raise ValueError(f"'{name}' takes one of {', '.join(STYLES)}, not {value!r}")
    return value


def style(name: str, value):
    """How an edge is drawn: one of :data:`STYLES`, or for ``border_style`` up to four clockwise from the top."""
    if name != "border_style":
        return _one_style(name, value)
    listed = value.split() if isinstance(value, str) else value if isinstance(value, (tuple, list)) else ()
    if not 1 <= len(listed) <= 4:
        raise ValueError(f"'{name}' takes one of {', '.join(STYLES)}, or up to four clockwise from the top, "
                         f"not {value!r}")
    return _four([_one_style(name, each) for each in listed])


def width(name: str, value) -> float | str:
    """How wide a line is: a length of zero or more, or ``"thin"``, ``"medium"`` or ``"thick"``."""
    if isinstance(value, str) and value in WIDTHS:
        return WIDTHS[value]
    read = lengths.read(name, value)
    if lengths.resolved(read, 1.0, 1.0) < 0:
        raise ValueError(f"'{name}' takes a width of zero or more, not {value!r}")
    return read


def offset(name: str, value) -> float | str:
    """How far an outline stands from the element's edge: outside it, or inside it when negative."""
    return lengths.read(name, value)


# -- one value that states three --------------------------------------------


def _three(name: str, value) -> tuple:
    """The width, the style and the colour one value states in any order, each CSS's where it states none.

    A width is a number or a length, a style is a name of
    :data:`STYLES`, and anything else is the colour or the paint.
    """
    listed = ink.parts(value) if isinstance(value, str) else value if isinstance(value, (tuple, list)) else (value,)
    stated: dict = {}
    for each in listed:
        if isinstance(each, str) and each in STYLES:
            part, read = "style", each
        elif _number(each) or isinstance(each, str) and (each in WIDTHS or each[:1] in _DIGITS):
            part, read = "width", width(name, each)
        else:
            part, read = "color", each
        if part in stated:
            raise ValueError(f"'{name}' takes one width, one style and one colour, such as '1px solid red', "
                             f"not {value!r}")
        stated[part] = read
    if not stated:
        raise ValueError(f"'{name}' takes a width, a style and a colour, such as '1px solid red', not {value!r}")
    return (stated.get("width", WIDTHS["medium"]), stated.get("style", "solid"), stated.get("color", ink.CURRENT))


def expanded(declared: dict) -> dict:
    """Declarations with each that states three named by the three, and no side's that a later one took the place of.

    The same dictionary where none does either.
    """
    if _EXPANDED.isdisjoint(declared) or _OVER.isdisjoint(declared):
        return declared
    stated: dict = {}
    for name, value in declared.items():
        if name in _WHOLE:
            three = (None, None, None) if value is None else _three(name, value)
            for each, part in zip(_WHOLE[name], three):
                _put(stated, each, part)
        else:
            _put(stated, name, value)
    return stated


def _put(stated: dict, name: str, value) -> None:
    """States ``name`` after everything in ``stated``."""
    for side in _SIDED.get(name, ()):
        stated.pop(side, None)
    stated[name] = value


def overlaid(under: dict, over: dict) -> dict:
    """The declarations ``over`` stated on top of ``under``: every side's over one side's as well as name over name."""
    merged = {**under, **over}
    if not _OVER.isdisjoint(over):
        for name, sides in _SIDED.items():
            if name in over:
                for side in sides:
                    if side in under and side not in over:
                        del merged[side]
    return merged


def taken_back(name: str) -> tuple[str, ...]:
    """Every name an element takes back by stating ``None`` for one: itself, and each side's."""
    return (name, *_SIDED.get(name, ()))


# -- what a border comes to -----------------------------------------------------


def _sides(own: dict, name: str) -> tuple:
    """The four sides' values of ``border_color`` or ``border_style`` with each side's own over them."""
    every = own.get(name)
    # Four numbers are one colour.
    split = isinstance(every, tuple) and len(every) == 4 and not _number(every[0])
    return tuple(own.get(side, every[index] if split else every) for index, side in enumerate(_SIDED[name]))


def settled(settings: dict, own: dict) -> dict:
    """An element's layout settings with ``border_width`` the four sides' as its layout reads them.

    One side's width stands over the width of every side, and a side whose
    style is ``"none"`` has none. The same dictionary where the settings
    say no such thing.
    """
    sided = "border_width" in settings and not _ONE_WIDTH.isdisjoint(settings)
    styles = _sides(own, "border_style") if own and not _EVERY_STYLE.isdisjoint(own) else ()
    if not sided and "none" not in styles:
        return settings
    every = settings.get("border_width", 0.0)
    listed = every.split() if isinstance(every, str) else every if isinstance(every, (tuple, list)) else (every,)
    if not 1 <= len(listed) <= 4:
        # Not widths of sides: the layout says so when it reads them.
        return settings
    four = _four(listed)
    four = four if isinstance(four, tuple) else (four,) * 4
    widths = tuple(0.0 if styles and styles[index] == "none" else settings.get(side, four[index])
                   for index, side in enumerate(_WIDE))
    return {**{name: value for name, value in settings.items() if name not in _WIDE}, "border_width": widths}


def drawn(own: dict) -> tuple[tuple, tuple] | None:
    """The colours and the styles the four sides are drawn in, or ``None`` when no side is drawn.

    A side that is not drawn has no colour.
    """
    if NAMES.isdisjoint(own):
        return None
    colors, styles = _sides(own, "border_color"), _sides(own, "border_style")
    return (tuple(None if style == "none" else ink.CURRENT if color is None and style is not None else color
                  for color, style in zip(colors, styles)),
            tuple("solid" if style is None else style for style in styles))


def outlined(own: dict) -> tuple[object, str, float, float] | None:
    """The colour, style, width and offset of an element's outline, or ``None`` when it has none."""
    color, style = own.get("outline_color"), own.get("outline_style")
    if style == "none" or color is None and style is None:
        return None
    return (ink.CURRENT if color is None else color, style or "solid", own.get("outline_width", WIDTHS["medium"]),
            own.get("outline_offset", 0.0))
