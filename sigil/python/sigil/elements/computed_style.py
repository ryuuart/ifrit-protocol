"""What each declaration of a mounted element has come to: what ``thing.computed_style`` answers.

An element is stated by itself, by the rules that match it and by what it
is in, and is on its way from one value to another while a transition
lasts. The tree holds what all of that makes of it, in the form painting
and the layout take. Here that is read back in the form an author writes,
one form for each declaration however it was stated.
"""

from __future__ import annotations

import math
import re
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from sigil import _length as lengths
from sigil import color as colors
from . import covering, flowing, naming, shorthand, style, transition
from .ink import CURRENT
from .initial import _WORKED_OUT, initial
from .kind import TEXT
from .placed import Placed

if TYPE_CHECKING:
    from ._declared import ComputedAttributes
else:
    ComputedAttributes = object

__all__ = ["ComputedStyle"]

# What the layout came to for four sides, by where that is in the element's place.
_LAID_OUT = {"padding": "padding", "border_width": "border"}
# The four or two of one declaration, by the name of each side: the one that states them all, and which it is.
_SIDE = {side: (every, index) for every, sides in covering.SIDES.items() for index, side in enumerate(sides)}
# The sides that are written with a stroke between them.
_SLASHED = frozenset({"grid_row", "grid_column"})
# What has a value for each of the changes ``transition`` lists, or for each layer of the background.
_LISTED = (transition.NAMES - {"starting_style", "ending_style"}) | {"background_blend_mode"}
# Text that is one number, or one length in px.
_NUMBER = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?(?:px)?")


class ComputedStyle(ComputedAttributes):
    """What every declaration of a thing had come to when it was asked for: an attribute for each, to be read.

    - A colour is four numbers from 0 to 1, red, green, blue and opacity,
      ``currentcolor`` with them: ``red, green, blue, _ = look.background``.
      A paint that is no colour, such as a gradient, is that, with those
      numbers where it says ``currentcolor``, and several layers are a tuple
      of what each is.
    - ``width`` and ``height`` are those of the box, border included, and
      ``padding`` and ``border_width`` and their sides what they take: what
      the layout came to, in numbers.
    - Every other length is a number, whatever unit it was written in, and
      so is an angle, in radians. A percentage is text, ``"10%"``, but of
      those above. A ``line_height`` that is a length is text too,
      ``"24px"``, since a number there is times the size of the type.
    - A declaration of several sides is one value where all are alike, and
      else a tuple with each, clockwise from the top.
    - A size or a place nobody stated is ``"auto"``, and any other what CSS
      has it be at first, or ``None`` where that is no value, as for the
      ``font_family`` nobody chose.

    What each answers is taken by the same name of another thing. One that
    only states others, such as ``border``, is asked by those. Nothing is
    assigned here: assign to the thing.
    """

    __slots__ = ("_kind", "_place", "_stated", "_settings", "_names")

    def __init__(self, placed: Placed) -> None:
        put = object.__setattr__
        put(self, "_kind", placed.element.kind)
        put(self, "_place", placed._place)
        # None of these is written to once an element holds it, so this is how things were from now on.
        put(self, "_stated", (placed.inherited, placed.own))
        put(self, "_settings", placed.settings)
        put(self, "_names", frozenset(placed._tree.layout.settings()))

    def _answer(self, name: str) -> Any:
        """What an attribute is answered as."""
        if name[0] == "_":
            raise AttributeError(f"a computed style has no attribute '{name}'")
        if name in shorthand.NAMES:
            raise AttributeError(f"'{name}' states several declarations and is none itself: read what it states, "
                                 f"{', '.join(dict.fromkeys(shorthand.several(name, None)))}")
        if name in ("starting_style", "ending_style"):
            raise AttributeError(f"'{name}' is other declarations for a moment of the thing's, and comes to nothing by "
                                 f"itself: read what was written as thing.{name}")
        sides = covering.SIDES.get(name)
        if sides is not None:
            each = tuple(self._side(side, name, index) for index, side in enumerate(sides))
            if all(one == each[0] for one in each):
                return each[0]
            return " / ".join(f"{one:g}" if isinstance(one, float) else one for one in each) if name in _SLASHED else each
        if name in _SIDE:
            return self._side(name, *_SIDE[name])
        if name in ("width", "height"):
            return getattr(self._place, name)
        if name not in self._declares():
            near = naming.nearest(name, self._declares())
            raise AttributeError(f"a {self._kind.name} has no declaration '{name}'"
                                 + (f": did you mean '{near}'?" if near else ""))
        value = self._held(name)
        return self._read(name, self._unstated(name) if value is None else value)

    if not TYPE_CHECKING:
        # A type checker that knew of it would take any name for an attribute.
        __getattr__ = _answer

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError(f"'{name}' of a computed style is what it has come to, to be read: assign it to the thing, as "
                             f"in thing.{name} = {value!r}")

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f"'{name}' of a computed style is what it has come to, and is not deleted: assign None to it "
                             "on the thing, which takes it back")

    def __dir__(self) -> list[str]:
        return sorted(self._declares() - shorthand.NAMES - {"starting_style", "ending_style"})

    def __repr__(self) -> str:
        return f"<computed style of a {self._kind.name}>"

    def _declares(self) -> frozenset[str]:
        """Every declaration an element of the kind may state."""
        names = self._kind.declares | style.INHERITED | transition.NAMES | self._names
        return names if self._kind is TEXT else names - flowing._TEXT_ONLY

    def _held(self, name: str) -> Any:
        """What is in force for a name, as painting or the layout takes it, or ``None`` where nothing is stated."""
        for stated in self._stated:
            if name in stated:
                return stated[name]
        return getattr(self._settings, name, None)

    def _unstated(self, name: str) -> Any:
        """What a declaration is that nobody stated."""
        try:
            return initial(self._kind, name)
        except AttributeError:
            # A size or a place is for the layout to work out, and of a few, as a setting of an author's own layout,
            # nothing is known.
            return "auto" if name in _WORKED_OUT else None

    def _side(self, name: str, every: str, index: int) -> Any:
        """One side's: what the layout came to, or what is stated of it, or of all of them."""
        if every in _LAID_OUT:
            return getattr(self._place, _LAID_OUT[every])[index]
        value = self._held(name)
        if value is None:
            value = self._held(every)
            if value is not None and not (every.endswith("_color") and _is_color(value)):
                value = covering.side(value, index, len(covering.SIDES[every]))
        return self._read(name, self._unstated(name) if value is None else value)

    def _read(self, name: str, value: Any) -> Any:
        """A value that painting or the layout takes, as an author writes one of ``name``."""
        if name.endswith("color") or name == "background":
            return self._color(value)
        if name in self._names:
            if isinstance(value, str) and _NUMBER.fullmatch(value):
                return float(value.removesuffix("px"))
            return value
        if value == () and self._unstated(name) == "none":
            return "none"
        if name in ("stroke", "text_stroke") and isinstance(value, tuple):
            strokes = tuple(replace(each, paint=self._ink(each.paint)) for each in value)
            # The line round letters is one, all the way round and along the middle of each outline.
            return strokes if name == "stroke" else replace(strokes[0], start=None, end=None, corners=None, align=None)
        if name == "line_height" and isinstance(value, str) and _NUMBER.fullmatch(value):
            return lengths.written(float(value.removesuffix("px"))) + "px"
        if name in _LISTED:
            return value[0] if isinstance(value, tuple) and len(value) == 1 else value
        if name == "offset_rotate":
            return _turn(value)
        if name in ("transform_origin", "object_position") and value == "center":
            return ("50%", "50%")
        if name == "border_radius" and isinstance(value, tuple):
            value = tuple(map(_length, value))
            return value[0] if len(set(value)) == 1 else value
        return _length(value)

    def _color(self, value: Any) -> Any:
        """A colour as four numbers, several layers each by itself, and any other paint as it is."""
        if isinstance(value, str):
            if value.lower() == "currentcolor":
                return self._color(self._stated[0]["color"])
            return colors.rgba(value)
        if _is_color(value):
            return colors.rgba(value)
        return tuple(map(self._color, value)) if isinstance(value, (tuple, list)) else self._ink(value)

    def _ink(self, paint: Any) -> Any:
        """A paint as it is, with the thing's colour where it says ``currentcolor``, which would be another's on another thing."""
        if paint == CURRENT if isinstance(paint, str) else any(stop == CURRENT for stop, _ in getattr(paint, "stops", ())):
            color = self._color(CURRENT)
            if isinstance(paint, str):
                return color
            # A gradient is refused a stop that is itself a paint.
            return replace(paint, stops=tuple((color if stop == CURRENT else stop, place) for stop, place in paint.stops)
                           ) if _is_color(color) else paint
        return paint


def _is_color(value: Any) -> bool:
    """Whether a value is one colour, as text or as numbers."""
    return isinstance(value, str) or isinstance(value, tuple) and all(isinstance(part, (int, float)) for part in value)


def _length(value: Any) -> Any:
    """A length held with whether it is a share of the box as a number or as text such as ``"50%"``, and any other value as it is."""
    if isinstance(value, tuple) and len(value) == 2:
        if value[1].__class__ is bool:
            return f"{value[0] * 100:g}%" if value[1] else value[0]
        if all(isinstance(part, tuple) and len(part) == 2 and part[1].__class__ is bool for part in value):
            return tuple(map(_length, value))
    return value


def _turn(value: Any) -> Any:
    """How an element turns with its path, held as whether it does and the angle beside that."""
    if not isinstance(value, tuple):
        return value
    along, angle = value
    return angle if not along else f"auto {math.degrees(angle):g}deg" if angle else "auto"
