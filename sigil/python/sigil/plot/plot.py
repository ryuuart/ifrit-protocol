"""A plot: layers drawn over one another by an x and a y scale, in whatever box layout gives them.

One call answers one element, which is placed, sized and styled as any
other::

    plot(
        axis("x"),
        axis("y", grid=True),
        area(readings),
        line(readings, stroke="#e6d4ad"),
        width=480, height=240,
    )

``x`` and ``y`` are scales of :mod:`sigil.scales`, or a domain alone: two
numbers are a linear scale, two moments a scale of time, and names a
band scale. Whatever range a scale has gives way to the plot's box, x
running across it and y up. A scale left out is made from the data: what
the layers hold, rounded outward to a tick, or a band for each name.

A plot is drawn in the ink and the type of the element it stands in, so a
plot under a style sheet is dressed by it: it carries the class
``plot``. The words along its axes are inside its box, which leaves the
data the room they do not take. With no size stated and none asked of it,
a plot is 300 by 150, as a picture with no size of its own is on a page.

:func:`paint` draws the same plot on a graphics, for a sketch with no tree.
"""

from __future__ import annotations

import datetime
import itertools
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from .. import scales
from .. import text as typesetting
from .._native import Path
from ..elements import Element
from ..elements.kind import Kind
from ..scales import Band, Scale
from .layers import Channel, Curve, Field, Layer, _Axis, area, axis, bars, dots, label, line, rules

__all__ = ["Channel", "Curve", "Field", "Layer", "area", "axis", "bars", "dots", "label", "line", "paint", "plot",
           "rules"]

#: The size of a plot nothing else decides one for.
WIDTH, HEIGHT = 300.0, 150.0


@dataclass(frozen=True)
class _Plot:
    """What a plot shows: its layers, each read, and its two scales."""

    layers: tuple
    x: Scale
    y: Scale
    clip: bool

    @staticmethod
    def of(layers: Iterable, x: Any, y: Any, clip: bool) -> "_Plot":
        layers = tuple(_opened(layers))
        stated = [layer for layer in layers if isinstance(layer, Layer)]
        x, y = None if x is None else _scale("x", x), None if y is None else _scale("y", y)
        x = _found("x", stated, x, y) if x is None else x
        # A function is read along x, and what it answers is among the values y runs over.
        layers = tuple(layer.over(x) if isinstance(layer, Layer) else layer for layer in layers)
        y = _found("y", [layer for layer in layers if isinstance(layer, Layer)], x, y) if y is None else y
        return _Plot(layers, x, y, clip)

    def paint(self, graphics, width: float, height: float, ink: Any, set_text: Callable) -> None:
        """Draws the plot from the graphics' origin, ``width`` by ``height``, in the type the graphics is set in."""
        field = self._field(width, height, ink, set_text)
        if field.right <= field.left or field.bottom <= field.top:
            return
        inside = Path.rect(field.left, field.top, field.right - field.left, field.bottom - field.top)
        for cut, layers in itertools.groupby(self.layers, lambda layer: self.clip and not isinstance(layer, _Axis)):
            if cut:
                with graphics.layer(clip=inside):
                    _paint(graphics, layers, field)
            else:
                _paint(graphics, layers, field)

    def _field(self, width: float, height: float, ink: Any, set_text: Callable) -> Field:
        """The room the axes leave the data, in whole units, and the scales carried to it."""
        left = top = right = bottom = 0.0
        for layer in self.layers:
            if isinstance(layer, _Axis):
                scale, length = (self.y, height) if layer.of == "y" else (self.x, width)
                needed = layer.margins(layer.marked(scale, length, set_text), scale, length, set_text)
                left, top = max(left, needed["left"]), max(top, needed["top"])
                right, bottom = max(right, needed["right"]), max(bottom, needed["bottom"])
        left, top = float(round(left)), float(round(top))
        right, bottom = float(round(width - right)), float(round(height - bottom))
        return Field(self.x.restated(range=(left, right)), self.y.restated(range=(bottom, top)), left, top, right,
                     bottom, ink, set_text)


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
            raise TypeError(f"a plot's layer is one of axis, area, line, bars, dots, rules and label, or a function "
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
    values = [value for layer in layers for value in layer.values(name, x, y) if value is not None and value == value]
    if not values:
        return scales.linear()
    if any(isinstance(value, str) for value in values) or any(layer.names(name, x, y) for layer in layers):
        return scales.band(values)
    ends = scales.extent(values)
    return scales.time(ends) if isinstance(ends[0], datetime.date) else scales.linear(ends, nice=True)


# What a plot keeps in its element's state: each line of text it shows, set.
_SET = "set"


class _PlotKind(Kind):
    """An element that shows a plot."""

    name = "plot"
    measured = True

    def depends(self, placed):
        # Text is set in the type the element has, and once for as long as it has it.
        return {name: value for name, value in placed.inherited.items() if name in _TYPE}

    def measure(self, placed, known_width, known_height, width, height):
        return (WIDTH if known_width is None else known_width, HEIGHT if known_height is None else known_height)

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

        def set_text(words: str) -> typesetting.Layout:
            found = now.get(words)
            if found is None:
                found = now[words] = before.get(words) or typesetting.layout(words, **placed.depends)
            return found

        placed.element.content.paint(graphics, width, height, placed.ink, set_text)
        # Words the plot no longer shows are let go.
        placed.state[_SET] = now


_TYPE = frozenset(typesetting.STYLE) - {"color"}
PLOT = _PlotKind()


def plot(*layers: Any, x: Any = None, y: Any = None, clip: bool = False, **declared: Any) -> Element:
    """An element that draws ``layers`` over one another, the first beneath, by an x and a y scale.

    Each of ``x`` and ``y`` is a scale or a domain, or is made from the
    data where it is left out. ``clip`` cuts what is drawn of the data to
    the room inside the axes; without it a mark at the edge is whole, and
    data past the end of a domain is drawn outside. The rest are an
    element's declarations.
    """
    classes = declared.pop("classes", None)
    classes = "plot" if classes is None else f"plot {classes}" if isinstance(classes, str) else ("plot", *classes)
    return Element(PLOT, content=_Plot.of(layers, x, y, clip), classes=classes, **declared)


def paint(graphics, *layers: Any, x: Any = None, y: Any = None, clip: bool = False,
          within: Sequence[float] | None = None) -> None:
    """Draws a plot on a graphics, in its fill and its type, over all of it or ``within`` a rectangle.

    The rectangle is its left, top, width and height, such as a
    :class:`~sigil.arrange.Rectangle`.
    """
    left, top, width, height = (0.0, 0.0, graphics.width, graphics.height) if within is None else within
    with graphics.state():
        graphics.translate(left, top)
        ink = graphics._state.fill
        typed = graphics._state.type
        kept: dict[str, typesetting.Layout] = {}

        def set_text(words: str) -> typesetting.Layout:
            if words not in kept:
                kept[words] = typesetting.layout(words, **typed)
            return kept[words]

        _Plot.of(layers, x, y, clip).paint(graphics, width, height, "#ffffff" if ink is None else ink, set_text)
