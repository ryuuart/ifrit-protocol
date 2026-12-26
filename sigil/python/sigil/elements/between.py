"""What lies between two values of one declaration.

:func:`mixing` answers a function of an amount, 0 at one value and 1 at
the other, or ``None`` where there is nothing between them: two names of a
``mix_blend_mode``, a colour and a gradient, a length and ``"auto"``. Numbers,
lengths and angles are mixed as numbers, and lists of them part by part. A
colour is mixed as CSS mixes one, each channel multiplied by its alpha, so
a colour that comes from ``"transparent"`` never passes through grey: in
sRGB for a colour written as ``#``, ``rgb()``, ``hsl()``, a name or
numbers, and in Oklab where either is written in one of the wider
functions. Shadows are paired in order, the shorter list filled up with
shadows that cannot be seen. CSS text is mixed where the two differ only
in their numbers, a zero taking the unit of what it is mixed with.
Filters are mixed where the two lists run the same functions in the same
order, the shorter filled up with functions that change nothing.

A value an element does not state is mixed as the one it then has: an
``opacity`` as 1, a ``background`` as transparent. Upright letters are
mixed as an oblique of no angle. An easing may carry a value
past either end, and one with a range is held in it. A count, such as
``column_count``, passes through whole numbers.

A name a kind of the sketch's own declares says nothing of what it holds,
so :func:`mixing_by_value` goes by its two values: two that are colours,
one of them at least written as text, are mixed as colours, and numbers,
lists and CSS text as they are for any other declaration.
"""

from __future__ import annotations

import dataclasses
import math
import re
from typing import Callable

from sigil import _native
from sigil import color as colors
from sigil import filters
from sigil import _length as lengths
from .effect import Step
from .ink import CURRENT, several
from .shadow import Shadow
from .stroke import Stroke

__all__ = ["mixing", "mixing_by_value"]

_CENTRE = ((0.5, True), (0.5, True))
_NOTHING = (0.0, 0.0, 0.0, 0.0)

# The declarations whose value is a colour, or one for each side.
_COLOURS = frozenset({"background", "color", "outline_color", "border_color", "border_top_color", "border_right_color",
                      "border_bottom_color", "border_left_color", "text_decoration_color", "text_emphasis_color"})

# What an element that states none of these has.
_UNSTATED = {
    "opacity": 1.0, "blur": 0.0, "border_radius": 0.0, "box_shadow": (), "text_shadow": (),
    "translate_x": (0.0, False), "translate_y": (0.0, False), "rotate": 0.0, "scale": 1.0, "scale_x": 1.0,
    "scale_y": 1.0, "skew_x": 0.0, "skew_y": 0.0, "transform_origin": _CENTRE,
    "offset_distance": (0.0, False), "offset_rotate": (True, 0.0), "filter": (), "backdrop_filter": (),
    "object_position": _CENTRE,
    "background": _NOTHING, "border_color": CURRENT, "outline_color": CURRENT, "outline_offset": 0.0,
    **_native.Paragraph.UNSTATED, "font_style": "normal",
    "text_decoration_color": CURRENT, "text_emphasis_color": CURRENT, "hyphenate_limit_zone": 0.0,
    "text_indent": 0.0, "last_line_indent": 0.0, "line_height_step": 0.0,
    "stroke_width": 1.0, "stroke_dashoffset": 0.0, "stroke_start": 0.0, "stroke_end": 1.0,
    "margin": "0px", "padding": "0px", "border_width": "0px", "gap": "0px", "row_gap": "0px", "column_gap": "0px",
    "flex_grow": "0", "flex_shrink": "1", "z_index": "0",
}
# The settings that state one side of another.
_SIDE = re.compile(r"(margin|padding)_(?:top|right|bottom|left)$")

# The least and the most a declaration's number may be.
_LEAST = {"opacity": 0.0, "blur": 0.0, "border_radius": 0.0, "font_size": 0.0, "line_height": 0.0, "font_stretch": 0.0,
          "horizontal_scale": 0.0, "text_autospace_size": 0.0, "text_decoration_thickness": 0.0, "tab_size": 0.0, "hyphenate_limit_zone": 0.0,
          "line_height_step": 0.0, "font_weight": 1.0, "outline_width": 0.0, "stroke_width": 0.0, "stroke_dasharray": 0.0}
_MOST = {"opacity": 1.0, "font_weight": 1000.0}
# The settings whose numbers are zero or more.
_UNSIGNED = re.compile(r"(?:(?:min_|max_|line_)?(?:width|height)|padding.*|border.*_width|.*gap|flex_.*|"
                       r"text_decoration_thickness|tab_size|hyphenate_limit_zone|grid_(?:template|auto)_.*)$")
# The settings that hold numbers with nothing between them: which line of a grid.
_LINES = re.compile(r"grid_(?:row|column)(?:_start|_end)?$")
# The settings that hold a count, each with the least it may be.
_COUNTS = {"column_count": 1.0, "orphans": 1.0, "widows": 1.0, "hyphenate_limit_lines": 0.0}
# The settings whose text says no lengths, so that there is nothing between two of them though both have numbers in them.
_SAID = frozenset({"font_family", "font_feature_settings", "hyphenate_character", "hyphenate_limit_chars",
                   "text_combine_upright", "text_emphasis_style", "no_line_start", "no_line_end"})
# A ``font_style`` that states no angle, each as the one that leans its letters as far.
_LEANS = {"normal": "oblique 0deg", "oblique": "oblique 14deg"}
# How many times less than both its ends an ``aspect_ratio`` on its way may come to.
_NARROWEST = 100.0
# The settings that take one part for every side, or two, three or four.
_SIDED = frozenset({"margin", "padding", "inset", "border_width"})

# A colour's functions that are not mixed in sRGB.
_WIDE = re.compile(r"\s*(?:ok)?(?:lab|lch)\(|\s*color\(|\s*color-mix\(", re.I)
# A number standing on its own in CSS text, and its unit; the digits of a colour written as ``#`` are none.
_NUMBER = re.compile(r"(?<![\w.\-#])([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)([a-zA-Z%]*)(?![\w.])")

Mixing = Callable[[float], object]


def mixing(name: str, start, end, inks: tuple = (None, None)) -> Mixing | None:
    """What lies between two values of the declaration ``name``, as a function of an amount, or ``None`` for nothing.

    A value is as painting or the layout reads it, every length in units,
    and ``None`` where it is not stated. ``inks`` are the element's own
    ``color`` beside each value, which ``"currentcolor"`` stands for.
    """
    start, end = (_unstated(name) if value is None else value for value in (start, end))
    if start is None or end is None:
        return None
    if name == "background" and (several(start) or several(end)):
        if not (several(start) and several(end) and len(start) == len(end)):
            return None
        return _together([_colours(one, other, inks) for one, other in zip(start, end)])
    if name in _COLOURS:
        return _colours(start, end, inks)
    if name in ("box_shadow", "text_shadow"):
        return _shadows(start, end)
    if name in ("translate_x", "translate_y", "offset_distance"):
        return _distance(start, end)
    if name == "offset_rotate":
        turned = _numbers(start[1], end[1]) if start[0] is end[0] else None
        return None if turned is None else lambda amount: (start[0], turned(amount))
    if name in ("filter", "backdrop_filter"):
        return _filters(start, end)
    if name in ("transform_origin", "object_position"):
        return _together([_distance(*pair) for pair in zip(start, end)])
    if name == "border_radius":
        start, end = _matched(start, end)
        if isinstance(start, tuple):
            return _each(start, end, _radius)
    if name in ("stroke", "text_stroke"):
        return _strokes(start, end, inks)
    if name in _COUNTS:
        counted = _numbers(start, end, _COUNTS[name])
        return None if counted is None else lambda amount: math.floor(counted(amount) + 0.5)
    if isinstance(start, str) and isinstance(end, str):
        if name in _SAID or _LINES.match(name):
            return None
        return _text(name, start, end)
    return _numbers(start, end, _LEAST.get(name, -math.inf), _MOST.get(name, math.inf))


def mixing_by_value(start, end, inks: tuple = (None, None)) -> Mixing | None:
    """What lies between two values of a declaration of which nothing but the values is known, as :func:`mixing` has it.

    Four numbers may be a colour or four of anything, so two lists of
    them are mixed as numbers.
    """
    if isinstance(start, str) or isinstance(end, str):
        if _reads_as_colour(start) and _reads_as_colour(end):
            return _colours(start, end, inks)
        return _text("", start, end) if isinstance(start, str) and isinstance(end, str) else None
    if isinstance(start, tuple) and isinstance(end, tuple):
        return _each(start, end, lambda one, other: mixing_by_value(one, other, inks))
    return _numbers(start, end)


def _unstated(name: str):
    return "0px" if _SIDE.match(name) else _UNSTATED.get(name)


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _numbers(start, end, least: float = -math.inf, most: float = math.inf) -> Mixing | None:
    """Between two numbers, or two lists of as many."""
    if _is_number(start) and _is_number(end):
        return lambda amount: min(most, max(least, start + (end - start) * amount))
    if isinstance(start, tuple) and isinstance(end, tuple):
        return _each(start, end, lambda one, other: _numbers(one, other, least, most))
    return None


def _each(start: tuple, end: tuple, between: Callable) -> Mixing | None:
    """Between two lists of as many, part by part; one whose parts have names keeps them, and two named otherwise are two things."""
    named = {each.__class__ for each in (start, end) if hasattr(each, "_make")}
    if len(start) != len(end) or not start or len(named) > 1:
        return None
    return _together([between(one, other) for one, other in zip(start, end)], named.pop()._make if named else tuple)


def _together(parts: list[Mixing | None], made: Callable = tuple) -> Mixing | None:
    """A tuple of what lies between each pair, where something lies between every one of them."""
    if None in parts:
        return None
    return lambda amount: made(part(amount) for part in parts)


def _matched(start, end) -> tuple:
    """Two values that are each one for every corner or one for each, as many of the one as of the other."""
    if isinstance(start, tuple) is not isinstance(end, tuple):
        return tuple(value if isinstance(value, tuple) else (value,) * 4 for value in (start, end))
    return start, end


def _distance(start: tuple, end: tuple) -> Mixing | None:
    """Between two lengths, or two shares of an extent; no length at all is also no share of one."""
    (one, shared), (other, sharing) = start, end
    if shared is not sharing and one and other:
        return None
    share = sharing if other else shared
    return lambda amount: (one + (other - one) * amount, share)


def _radius(start, end) -> Mixing | None:
    """Between two radii of a corner, each units, or a share of the box with that it is one."""
    between = _distance(*(each if isinstance(each, tuple) else (each, False) for each in (start, end)))
    if between is None:
        return None

    def radius(amount: float):
        size, share = between(amount)
        return (max(0.0, size), True) if share else max(0.0, size)
    return radius


# -- colours -----------------------------------------------------------------


def _is_colour(value) -> bool:
    return isinstance(value, str) or (isinstance(value, tuple) and len(value) in (3, 4)
                                      and all(_is_number(part) for part in value))


def _reads_as_colour(value) -> bool:
    """Whether a value is one a colour is written as, or the name of the element's own."""
    if not _is_colour(value):
        return False
    try:
        colors.rgba(value)
    except ValueError:
        return value == CURRENT
    return True


def _colours(start, end, inks: tuple) -> Mixing | None:
    """Between two colours, or the colours of the four sides."""
    start, end = (ink if value == CURRENT else value for value, ink in zip((start, end), inks))
    if not (_is_colour(start) and _is_colour(end)):
        if any(isinstance(value, tuple) and len(value) == 4 and not _is_number(value[0]) for value in (start, end)):
            sides = [value if isinstance(value, tuple) and not _is_number(value[0]) else (value,) * 4
                     for value in (start, end)]
            if all(len(side) == 4 for side in sides):
                return _together([_colours(one, other, inks) for one, other in zip(*sides)])
        return None
    space = "oklab" if any(isinstance(value, str) and _WIDE.match(value) for value in (start, end)) else "srgb"
    one, other = colors.rgba(start), colors.rgba(end)

    def mixed(amount: float) -> tuple:
        alpha = min(1.0, max(0.0, one[3] + (other[3] - one[3]) * amount))
        # Mixed with each channel multiplied by its alpha, and divided by the alpha it comes to.
        weight = amount * other[3] / alpha if alpha > 0.0 else amount
        return (*colors.mix(one, other, weight, space)[:3], alpha)

    return mixed


# -- lists of shadows and strokes ----------------------------------------------


def _shadows(start: tuple, end: tuple) -> Mixing | None:
    pairs = []
    for index in range(max(len(start), len(end))):
        one, other = (listed[index] if index < len(listed) else None for listed in (start, end))
        one = Shadow(color=_NOTHING, inset=other.inset) if one is None else one
        other = Shadow(color=_NOTHING, inset=one.inset) if other is None else other
        if one.inset is not other.inset:
            return None
        pairs.append(_shadow(one, other))
    return _together(pairs)


def _shadow(one: Shadow, other: Shadow) -> Mixing:
    colour = _colours(one.color, other.color, (None, None))
    reach = _numbers((one.x, one.y, one.spread), (other.x, other.y, other.spread))
    blur = _numbers(one.blur, other.blur, 0.0)

    def mixed(amount: float) -> Shadow:
        x, y, spread = reach(amount)
        return Shadow(x, y, blur(amount), spread, colour(amount), one.inset)

    return mixed


# What a filter is given that says nothing, by the name it is given it under.
_GIVEN = {"amount": 1.0, "angle": 0.0, "std_deviation": 0.0, "x": 0.0, "y": 0.0, "color": "#000000"}
# What CSS's filters are given to change nothing.
_IDLE = {
    **dict.fromkeys((filters.brightness, filters.contrast, filters.opacity, filters.saturate), {"amount": 1.0}),
    **dict.fromkeys((filters.grayscale, filters.invert, filters.sepia), {"amount": 0.0}),
    filters.blur: {"std_deviation": 0.0}, filters.hue_rotate: {"angle": 0.0}, filters.drop_shadow: {"color": _NOTHING},
}


def _filters(start: tuple, end: tuple) -> Mixing | None:
    """Between two lists of filters that run the same functions as far as both go."""
    pairs = []
    for index in range(max(len(start), len(end))):
        one, other = (listed[index] if index < len(listed) else None for listed in (start, end))
        one = Step(other.function, (), _IDLE.get(other.function, {})) if one is None else one
        other = Step(one.function, (), _IDLE.get(one.function, {})) if other is None else other
        pairs.append(_filter(one, other))
    return _together(pairs)


def _filter(one: Step, other: Step) -> Mixing | None:
    if one.function != other.function or one.given != other.given:
        return None
    parts = {}
    for name in {**one.named, **other.named}:
        given = [each.named.get(name, _GIVEN.get(name)) for each in (one, other)]
        if None in given:
            return None
        parts[name] = (_colours(*given, (None, None)) if name == "color"
                       else _numbers(*given, 0.0 if name in ("amount", "std_deviation") else -math.inf))
    if None in parts.values():
        return None
    return lambda amount: Step(one.function, one.given, {name: part(amount) for name, part in parts.items()})


def _strokes(start: tuple, end: tuple, inks: tuple) -> Mixing | None:
    if len(start) != len(end):
        return None
    return _together([_stroke(one, other, inks) for one, other in zip(start, end)])


def _stroke(one: Stroke, other: Stroke, inks: tuple) -> Mixing | None:
    parts = {}
    for field in dataclasses.fields(Stroke):
        before, after = getattr(one, field.name), getattr(other, field.name)
        if before == after:
            continue
        between = (_colours(before, after, inks) if field.name == "paint"
                   else _numbers(before, after, _LEAST.get(f"stroke_{field.name}", -math.inf)))
        if between is None:
            return None
        parts[field.name] = between
    return lambda amount: dataclasses.replace(other, **{name: part(amount) for name, part in parts.items()})


# -- CSS text ---------------------------------------------------------------------


def _text(name: str, start: str, end: str) -> Mixing | None:
    """Between two pieces of CSS text that differ only in their numbers."""
    if name in _SIDED:
        start, end = _four_sides(start), _four_sides(end)
    if name == "font_style":
        start, end = (_LEANS.get(value.strip(), value) for value in (start, end))
    one, other = _NUMBER.findall(start), _NUMBER.findall(end)
    if not one or len(one) != len(other) or _NUMBER.sub("\0", start) != _NUMBER.sub("\0", end):
        return None
    parts = []
    for (before, unit), (after, united) in zip(one, other):
        before, after = float(before), float(after)
        if unit != united:
            if before and after:
                return None
            unit = united if after else unit
        elif before != after and not unit and "repeat(" in start:
            # A track is repeated a whole number of times.
            return None
        parts.append((before, after, unit))
    least, most = 0.0 if _UNSIGNED.match(name) else -math.inf, math.inf
    if name == "font_style":
        # No letter leans further than it could lie.
        least, most = -90.0, 90.0
    if name == "aspect_ratio":
        # A ratio is above zero: a shape so far narrower than either end is as narrow as it gets.
        least = min(number for before, after, _ in parts for number in (before, after)) / _NARROWEST
    between = _NUMBER.sub("\0", end).split("\0")

    def mixed(amount: float) -> str:
        written = [between[0]]
        for (before, after, unit), following in zip(parts, between[1:]):
            written += lengths.written(min(most, max(least, before + (after - before) * amount))), unit, following
        return "".join(written)

    return mixed


def _four_sides(text: str) -> str:
    parts = text.split()
    if not 1 <= len(parts) <= 4:
        return text
    top = parts[0]
    right = parts[1] if len(parts) > 1 else top
    bottom = parts[2] if len(parts) > 2 else top
    left = parts[3] if len(parts) > 3 else right
    return f"{top} {right} {bottom} {left}"
