"""The plot itself: its scales, found or given, the room its axes take, and the element or graphics it is drawn on."""

from __future__ import annotations

import datetime
import itertools
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from numbers import Real
from typing import Any, Unpack

from sigil import _position, scales
from sigil import text as typesetting
from sigil._checked import number
from sigil._native import Path
from sigil.elements import variable
from sigil.elements.element import Element
from sigil.elements.keywords import PieceKeywords
from sigil.elements.kind import Kind
from sigil.scales import Scale
from sigil.signals import Readable, computed

from .layers import Field, Layer, _Axis

__all__ = ["paint", "plot"]

# The size of a plot nothing else decides one for.
_WIDTH, _HEIGHT = 300.0, 150.0


@dataclass(frozen=True)
class _Plot:
    """What a plot shows: its layers, each read, and its two scales."""

    layers: tuple
    x: Scale
    y: Scale
    clip: bool
    #: How wide and how high it is in units of its own, one of which is as long across as down.
    size: tuple[float, float] | None = None
    #: Where the origin of its units stands in its box, and how long one of them is, for one whose scales are of the box.
    origin: tuple | None = None
    unit: float = 1.0

    @staticmethod
    def of(layers: Iterable, x: Any, y: Any, clip: bool, view_box: Any, origin: Any, unit: Any) -> "_Plot":
        layers, size = tuple(_opened(layers)), None
        if origin is not None or unit is not None:
            if x is not None or y is not None or view_box is not None:
                raise ValueError("a plot has an 'origin' and a 'unit', or a 'view_box', or an 'x' and a 'y', and not two of them")
            unit = 1.0 if unit is None else number("unit", unit)
            if unit <= 0:
                raise ValueError(f"'unit' is a length above 0, not {unit:g}")
            return _Plot(layers, scales.linear(), scales.linear(), clip, None,
                         _position.origin("origin", (0, 0) if origin is None else origin, relative=False), unit)
        if view_box is not None:
            if x is not None or y is not None:
                raise ValueError("a plot has a 'view_box' or an 'x' and a 'y', not both")
            left, top, *size = _seen(view_box)
            # A scale of y begins at the foot, and a view box counts down from its top.
            x, y = (left, left + size[0]), (top + size[1], top)
        stated = [layer for layer in layers if isinstance(layer, Layer)]
        x, y = None if x is None else _scale("x", x), None if y is None else _scale("y", y)
        x = _found("x", stated, x, y) if x is None else x
        # A function is read along x, and what it answers is among the values y runs over.
        layers = tuple(layer.over(x) if isinstance(layer, Layer) else layer for layer in layers)
        y = _found("y", [layer for layer in layers if isinstance(layer, Layer)], x, y) if y is None else y
        return _Plot(layers, x, y, clip, None if size is None else tuple(size))

    def paint(self, graphics, width: float, height: float, color: Any, set_text: Callable,
              variables: Mapping = variable.NONE) -> None:
        """Draws the plot from the graphics' origin, ``width`` by ``height``, in the type the graphics is set in."""
        if self.origin is not None:
            self = self._within(width, height)
        field = self._field(width, height, color, set_text, variables)
        if field.right <= field.left or field.bottom <= field.top:
            return
        inside = Path.rect(field.left, field.top, field.right - field.left, field.bottom - field.top)
        for cut, layers in itertools.groupby(self.layers, lambda layer: self.clip and not isinstance(layer, _Axis)):
            if cut:
                with graphics.layer(clip=inside):
                    _paint(graphics, layers, field)
            else:
                _paint(graphics, layers, field)

    def _within(self, width: float, height: float) -> "_Plot":
        """This plot with the scales its origin and its unit come to in a box, and what is read along them read."""
        across, down = (_position._along(place, length) for place, length in zip(self.origin, (width, height)))
        x = scales.linear((-across / self.unit, (width - across) / self.unit))
        y = scales.linear(((height - down) / self.unit, -down / self.unit))
        return replace(self, x=x, y=y, layers=tuple(layer.over(x) if isinstance(layer, Layer) else layer for layer in self.layers))

    def _field(self, width: float, height: float, color: Any, set_text: Callable, variables: Mapping) -> Field:
        """The room the layers leave the data, in whole units, and the scales carried to it."""
        asked = [layer.margins(self.x, self.y, width, height, set_text) for layer in self.layers if isinstance(layer, Layer)]
        left, top, right, bottom = (max((margins.get(side, 0.0) for margins in asked), default=0.0)
                                    for side in ("left", "top", "right", "bottom"))
        # Words that ask for more than there is leave the data a share of it, so that what is wrong is seen.
        left, right = _within(left, right, width)
        top, bottom = _within(top, bottom, height)
        left, top = float(round(left)), float(round(top))
        right, bottom = float(round(width - right)), float(round(height - bottom))
        if self.size is not None:
            # As large as there is room for with one unit as long either way, in the middle of that room.
            wide, high = self.size
            unit = max(0.0, min((right - left) / wide, (bottom - top) / high))
            across, down = (right - left - unit * wide) / 2, (bottom - top - unit * high) / 2
            left, top, right, bottom = left + across, top + down, right - across, bottom - down
        if self.origin is not None:
            # What an axis takes is cut from what is seen, and moves nothing.
            x, y = self.x.replace(range=(0.0, width)), self.y.replace(range=(height, 0.0))
            return Field(x.replace(domain=(x.invert(left), x.invert(right)), range=(left, right)),
                         y.replace(domain=(y.invert(bottom), y.invert(top)), range=(bottom, top)), left, top, right, bottom,
                         color, set_text, variables)
        return Field(self.x.replace(range=(left, right)), self.y.replace(range=(bottom, top)), left, top, right,
                     bottom, color, set_text, variables)


def _seen(view_box: Any) -> tuple[float, float, float, float]:
    """A view box as SVG has it: its left, its top, how wide it is and how high."""
    given = tuple(view_box) if isinstance(view_box, Iterable) and not isinstance(view_box, str) else ()
    if len(given) != 4:
        raise ValueError(f"'view_box' is a left, a top, a width and a height, not {view_box!r}")
    left, top, wide, high = (number("view_box", each) for each in given)
    if wide <= 0 or high <= 0:
        raise ValueError(f"'view_box' has a width and a height above 0, not {wide:g} and {high:g}")
    return left, top, wide, high


def _within(before: float, after: float, length: float) -> tuple[float, float]:
    """The room taken at two ends of a length, both less by one measure where they leave under a fifth of it between them."""
    most = 0.8 * length
    return (before, after) if before + after <= most else (before * most / (before + after), after * most / (before + after))


def _paint(graphics, layers: Iterable, field: Field) -> None:
    for layer in layers:
        # What one layer leaves the graphics set to is not the next one's.
        with graphics.state():
            if isinstance(layer, Layer):
                layer.paint(graphics, field)
            else:
                layer(graphics, field)


def _opened(layers: Iterable) -> Iterable:
    """Layers as given, lists and generators of them opened in order, and ``None`` and ``False`` left out."""
    for layer in layers:
        if layer is None or layer is False:
            continue
        if isinstance(layer, Layer) or callable(layer):
            yield layer
        elif isinstance(layer, Iterable) and not isinstance(layer, (str, bytes, dict)):
            yield from _opened(layer)
        else:
            raise TypeError(f"a plot's layer is one of axis, area, line, bars, dots, rules, label, path and dimension, or a function "
                            f"of a graphics and the plot's field, not {layer!r}")


def _scale(name: str, given: Any) -> Scale:
    """A scale as it is, or a domain as the scale that reads it."""
    if isinstance(given, Scale):
        return given
    if isinstance(given, str) or not isinstance(given, Iterable):
        raise TypeError(f"'{name}' takes a scale or a domain, such as (0, 100) or a list of names, not {given!r}")
    domain = tuple(given)
    if len(domain) == 2 and all(isinstance(end, datetime.date) for end in domain):
        return scales.time(domain)
    if len(domain) == 2 and not any(isinstance(end, str) for end in domain):
        return scales.linear(domain)
    return scales.band(domain)


def _found(name: str, layers: Sequence[Layer], x: Scale | None, y: Scale | None) -> Scale:
    """The scale that shows everything the layers hold along x or y."""
    values = [value for layer in layers for value in layer.values(name, x, y) if value is not None and not (isinstance(value, Real) and not math.isfinite(value))]
    if not values:
        return scales.linear()
    if any(isinstance(value, str) for value in values) or any(layer.names(name, x, y) for layer in layers):
        return scales.band(values)
    ends = scales.extent(values)
    return scales.time(ends) if isinstance(ends[0], datetime.date) else scales.linear(ends, nice=True)


# What a plot keeps in its element's state: the text it shows, set.
_SET = "set"


class _PlotKind(Kind):
    """An element that shows a plot."""

    name = "plot"
    measured = True
    # Any size serves a plot, so the one it takes by itself is not one it may not be made smaller than.
    layout = {"min_width": 0, "min_height": 0}

    def depends(self, placed):
        # Text is set in the type the element has, and once for as long as it has it.
        return {name: value for name, value in placed.inherited.items() if name in _TYPE}

    def measure(self, placed, known_width, known_height, width, height):
        size = placed.element.content.size
        if size is not None:
            # One with units of its own keeps their proportion where only one of its sides is decided, or neither.
            if known_width is None:
                known_width = _WIDTH if known_height is None else known_height * size[0] / size[1]
            if known_height is None:
                known_height = known_width * size[1] / size[0]
        return (_WIDTH if known_width is None else known_width, _HEIGHT if known_height is None else known_height)

    def volatile(self, placed) -> bool:
        """A layer that is a function may draw otherwise each time."""
        return not all(isinstance(layer, Layer) for layer in placed.element.content.layers)

    def paint(self, graphics, placed):
        x, y, width, height = placed.inner
        if width <= 0 or height <= 0:
            return
        graphics.translate(x, y)
        graphics.text_style(**placed.depends)
        before, now = placed.state.get(_SET, {}), {}

        def set_text(words: str, width: float | None = None) -> typesetting.TextLayout:
            found = now.get((words, width))
            if found is None:
                found = now[words, width] = before.get((words, width)) or _set(words, width, placed.depends)
            return found

        placed.element.content.paint(graphics, width, height, placed.color, set_text, placed.inherited["variables"])
        # Words the plot no longer shows are let go.
        placed.state[_SET] = now


_TYPE = frozenset(typesetting.STYLE) - {"color"}
_PLOT = _PlotKind()


def plot(*layers: Any, x: Any = None, y: Any = None, view_box: Any = None, origin: Any = None, unit: Any = None,
         clip: bool = False, **declared: Unpack[PieceKeywords]) -> Element:
    """An element that draws ``layers`` over one another, the first beneath, by an x and a y scale.

    Each of ``x`` and ``y`` is a scale or a domain, or is made from the
    data where it is left out. ``view_box`` makes both, for a drawing in
    units of its own: the left, the top, the width and the height of what is
    seen, y running down and one unit as long across as down, as large as
    there is room for and in the middle of it, as SVG's is::

        plot(path(outline), dimension("40", (0, 0), (40, 0)), view_box=(-10, -10, 60, 60))

    ``origin`` and ``unit`` make both too, for a drawing as large as it is
    told: where 0, 0 stands in the plot's box, across and down, each a length
    or a share such as ``"50%"``, the corner at the top left unless stated,
    and how many units of the page one of the drawing's is, 1 unless stated.
    A plot laid over a picture has its units so::

        plot(dimension("40", (0, 0), (40, 0)), origin=(164, 34), unit=4.5, position="absolute", inset=0)

    ``clip`` cuts what is drawn of the data to
    the room inside the axes; without it a mark at the edge is whole, and
    data past the end of a domain is drawn outside. A layer, or a list of
    them, a scale, a domain or what stands in place of them may be a signal
    or a computed, which the plot follows. The rest are an element's
    declarations.
    """
    classes = declared.pop("classes", None)
    classes = "plot" if classes is None else f"plot {classes}" if isinstance(classes, str) else ("plot", *classes)
    if any(isinstance(given, Readable) for given in (*layers, x, y, view_box, origin, unit)):
        content = computed(lambda: _Plot.of(map(_now, layers), _now(x), _now(y), clip, _now(view_box), _now(origin), _now(unit)))
    else:
        content = _Plot.of(layers, x, y, clip, view_box, origin, unit)
    return Element(_PLOT, content=content, classes=classes, **declared)


def _set(words: str, width: float | None, type: Mapping) -> typesetting.TextLayout:
    """Words in a type: one line of them, or lines broken at a width, within a word that is wider than it."""
    return typesetting.layout(words, **(type if width is None else {**type, "overflow_wrap": "anywhere"}), width=width)


def _now(given: Any) -> Any:
    """What a signal or a computed has now, and anything else as it is."""
    return given() if isinstance(given, Readable) else given


def paint(graphics, *layers: Any, x: Any = None, y: Any = None, view_box: Any = None, origin: Any = None, unit: Any = None,
          clip: bool = False, within: Sequence[float] | None = None) -> None:
    """Draws a plot on a graphics, in its fill and its type, over all of it or ``within`` a rectangle.

    The rectangle is its left, top, width and height, such as a
    :class:`~sigil.arrange.Rectangle`.
    """
    left, top, width, height = (0.0, 0.0, graphics.width, graphics.height) if within is None else within
    with graphics.state():
        graphics.translate(left, top)
        color = graphics._state.fill
        typed = graphics._state.type
        kept: dict[tuple[str, float | None], typesetting.TextLayout] = {}

        def set_text(words: str, width: float | None = None) -> typesetting.TextLayout:
            if (words, width) not in kept:
                kept[words, width] = _set(words, width, typed)
            return kept[words, width]

        _Plot.of(layers, x, y, clip, view_box, origin, unit).paint(graphics, width, height, "#ffffff" if color is None else color, set_text)
