"""The plot itself: its scales, found or given, the room its axes take, and the element or graphics it is drawn on."""

from __future__ import annotations

import datetime
import itertools
import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from numbers import Real
from typing import Any, Unpack

from sigil import scales
from sigil import text as typesetting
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

    def paint(self, graphics, width: float, height: float, color: Any, set_text: Callable,
              variables: Mapping = variable.NONE) -> None:
        """Draws the plot from the graphics' origin, ``width`` by ``height``, in the type the graphics is set in."""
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
        return Field(self.x.replace(range=(left, right)), self.y.replace(range=(bottom, top)), left, top, right,
                     bottom, color, set_text, variables)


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


def plot(*layers: Any, x: Any = None, y: Any = None, clip: bool = False,
         **declared: Unpack[PieceKeywords]) -> Element:
    """An element that draws ``layers`` over one another, the first beneath, by an x and a y scale.

    Each of ``x`` and ``y`` is a scale or a domain, or is made from the
    data where it is left out. ``clip`` cuts what is drawn of the data to
    the room inside the axes; without it a mark at the edge is whole, and
    data past the end of a domain is drawn outside. A layer, or a list of
    them, a scale or a domain may be a signal or a computed, which the plot
    follows. The rest are an element's declarations.
    """
    classes = declared.pop("classes", None)
    classes = "plot" if classes is None else f"plot {classes}" if isinstance(classes, str) else ("plot", *classes)
    if any(isinstance(given, Readable) for given in (*layers, x, y)):
        content = computed(lambda: _Plot.of(map(_now, layers), _now(x), _now(y), clip))
    else:
        content = _Plot.of(layers, x, y, clip)
    return Element(_PLOT, content=content, classes=classes, **declared)


def _set(words: str, width: float | None, type: Mapping) -> typesetting.TextLayout:
    """Words in a type: one line of them, or lines broken at a width, within a word that is wider than it."""
    return typesetting.layout(words, **(type if width is None else {**type, "overflow_wrap": "anywhere"}), width=width)


def _now(given: Any) -> Any:
    """What a signal or a computed has now, and anything else as it is."""
    return given() if isinstance(given, Readable) else given


def paint(graphics, *layers: Any, x: Any = None, y: Any = None, clip: bool = False,
          within: Sequence[float] | None = None) -> None:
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

        _Plot.of(layers, x, y, clip).paint(graphics, width, height, "#ffffff" if color is None else color, set_text)
