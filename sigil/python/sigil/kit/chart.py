"""A chart in the look: one or more series over an axis, drawn on :mod:`sigil.plot`.

It is a ``.chart``, in the ``color`` of whose rule its ink is, and its other
colours are variables that rule states: ``chart-marked`` for the accent,
``chart-tint`` for the room under a line in it, ``chart-second`` and
``chart-third`` for the greys of further series, and ``chart-words`` for
its numbers.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from numbers import Real
from typing import Any, Literal, TypeAlias, Unpack

from sigil import scales
from sigil._native import Path
from sigil.elements import Element, var
from sigil.elements.keywords import PieceKeywords
from sigil.plot import Curve, Field, Layer, area, axis, bars, label, line, plot
from sigil.scales import Format, Scale
from sigil.signals import Readable
from .look import PALETTE
from .pieces import followed

__all__ = ["chart"]

#: What marks an axis: about how many ticks, the values that have one, or those with the words for each.
Ticks: TypeAlias = int | Iterable[Any] | Mapping[Any, str] | None

_MARKED, _TINT, _WORDS = var("chart-marked", PALETTE.warm), var("chart-tint", PALETTE.rose), var("chart-words", PALETTE.ash)
# The colours of series that are not marked, in the order they came: the ink, which is the chart's own, then the greys.
_COLORS = (None, var("chart-second", PALETTE.cool), var("chart-third", PALETTE.sky))

# How wide a line is, and one in the accent; how round the mark on one is; and how far words stand from what they name.
_WIDTH, _MARKED_WIDTH, _RADIUS, _GAP = 2.0, 2.5, 4.5, 5.0


def chart(series: Any, *layers: Any, x: Any = None, y: Any = None, mark: Literal["line", "area", "bar"] = "line",
          curve: Curve = "linear", marked: Any = None, at: Any = None, names_at: Any = None,
          x_ticks: Ticks | Readable[Ticks] = None, y_ticks: Ticks | Readable[Ticks] = None,
          x_tick_format: Format | None = None, y_tick_format: Format | None = None,
          **declared: Unpack[PieceKeywords]) -> Element:
    """A series, or several by name, over an axis, with hairlines across it and their numbers at the right.

    A series is what :func:`sigil.plot.line` takes: values, pairs, a mapping
    of one number to another, or a function of x. Several are a mapping of a
    name to each, and a name stands past the end of its line, the numbers
    then at the left, or beside the line at the x that ``names_at`` says,
    one for all or a mapping of a name to its own::

        kit.chart([3, 5, 4, 7])
        kit.chart({"near": falloff(2), "broad": falloff(14)}, x=(0, 40), marked="broad", names_at=12)

    ``mark`` draws it as a ``"line"``, as an ``"area"`` under one or as a
    ``"bar"`` for each datum, with its value written at the end, and
    ``curve`` is how a line goes from datum to datum. ``marked`` is what is
    spoken of, in the accent: the name of a series, ``True`` for the only
    one, ``(start, end)`` for a stretch along x, or the name of a bar.
    ``at`` is the x where it stands now, a dot on every line and, where the
    chart goes on past it, a line down through it.

    ``x`` and ``y`` are scales or domains, as :func:`sigil.plot.plot` takes
    them, so :func:`sigil.scales.log` goes by tens. ``x_ticks`` and
    ``y_ticks`` are about how many ticks there are, the values that have
    one, or a mapping of each to its words; where there are none, ``()``,
    there is no axis. The words at the ends of the chart keep inside it.

    What none of this says is said with :mod:`sigil.plot`: a layer of its
    own given as a series is drawn as it is, and ``layers``, or functions of
    a graphics and the plot's field, are drawn over the series and under
    the names and the dots.
    """
    if mark not in ("line", "area", "bar"):
        raise ValueError(f"'mark' is 'line', 'area' or 'bar', not {mark!r}")

    def drawn(series: Any, marked: Any, x_ticks: Ticks, y_ticks: Ticks, named: bool) -> list[Any]:
        shown = _read(series, mark, curve, marked)
        if mark == "bar":
            return [*_under_bars(shown[0].layers[0], x_ticks, y_ticks, x_tick_format, y_tick_format), _Drawn(shown)]
        return [_numbers("left" if named else "right", y_ticks, y_tick_format), _under(x_ticks, x_tick_format, flush=True), _Drawn(shown)]

    def said(series: Any, marked: Any, at: Any, names_at: Any) -> _Said:
        shown = _read(series, mark, curve, marked)
        return _Said(shown, at, tuple(names_at.get(each.name) if isinstance(names_at, Mapping) else names_at for each in shown))

    over = followed(said, series, marked, at, names_at)
    named = followed(lambda over: bool(over.ended), over)

    def scaled(of: str, given: Any, series: Any) -> Any:
        return given if given is not None else _scale(of, _read(series, mark, curve, None), mark)

    classes = declared.pop("classes", None)
    given = (classes,) if classes is None or isinstance(classes, (str, Mapping, Readable)) else classes
    return plot(followed(drawn, series, marked, x_ticks, y_ticks, named), *layers, over,
                x=followed(lambda x, series: scaled("x", x, series), x, series),
                y=followed(lambda y, series: scaled("y", y, series), y, series),
                classes=["chart", *(each for each in given if each)], **declared)


@dataclass(frozen=True)
class _Series:
    """A series as it is drawn: its name, its layers with the line last, and its colour, where it is not the chart's."""

    name: str | None
    layers: tuple[Layer, ...]
    color: Any
    marked: bool = False
    #: The layers over again in the accent, and the stretch along x where those are what is seen.
    spoken: tuple[Layer, ...] = ()
    stretch: tuple = ()

    def over(self, x: Scale) -> _Series:
        return replace(self, layers=tuple(layer.over(x) for layer in self.layers),
                       spoken=tuple(layer.over(x) for layer in self.spoken))

    def paint(self, graphics, field: Field) -> None:
        if not self.stretch:
            _paint(graphics, field, self.layers)
            return
        # Each part is cut to its own room, so that no edge of the one is seen beside the other.
        start, end = sorted(field.x.center(value) for value in self.stretch)
        top, high = field.top - _RADIUS, field.bottom - field.top + 2 * _RADIUS
        for left, right, layers in ((field.left - _RADIUS, start, self.layers), (start, end, self.spoken),
                                    (end, field.right + _RADIUS, self.layers)):
            if right > left:
                with graphics.layer(clip=Path.rect(left, top, right - left, high)):
                    _paint(graphics, field, layers)


@dataclass(frozen=True)
class _Drawn(Layer):
    """The series over one another, the first over those after it, and the one in the accent over them all."""

    series: tuple[_Series, ...]

    def over(self, x):
        return replace(self, series=tuple(series.over(x) for series in self.series))

    def values(self, of, x, y):
        return [value for series in self.series for layer in series.layers for value in layer.values(of, x, y)]

    def names(self, of, x, y):
        return any(layer.names(of, x, y) for series in self.series for layer in series.layers)

    def margins(self, x, y, width, height, set_text):
        # A series may be a layer of the author's that asks for room, as an axis does.
        asked = [layer.margins(x, y, width, height, set_text) for series in self.series for layer in series.layers]
        return {side: max(margins.get(side, 0.0) for margins in asked) for side in {side for margins in asked for side in margins}}

    def paint(self, graphics, field):
        for series in sorted(reversed(self.series), key=lambda series: series.marked):
            series.paint(graphics, field)


@dataclass(frozen=True)
class _Said(_Drawn):
    """What is said of the series, over all that is drawn: a dot on each where it stands now, and their names."""

    now: Any
    names_at: tuple

    @property
    def ended(self) -> list[_Series]:
        """The series whose names stand at the ends of their lines."""
        return [series for series, at in zip(self.series, self.names_at) if at is None and series.name is not None]

    @property
    def _gap(self) -> float:
        """How far past the end of a line its name begins, clear of a dot that may stand there."""
        return _GAP + (0 if self.now is None else _RADIUS)

    def margins(self, x, y, width, height, set_text):
        named = [set_text(series.name).width + self._gap for series in self.ended]
        return {"right": max([0.0 if self.now is None else _RADIUS, *named])}

    def paint(self, graphics, field):
        graphics.no_stroke()
        if self.now is not None:
            self._mark(graphics, field)
        graphics.text_align("left", "top")
        self._ending(graphics, field)
        for index, at in enumerate(self.names_at):
            if at is not None:
                self._beside(graphics, field, index)

    def _mark(self, graphics, field: Field) -> None:
        """What says where it stands now, in the accent but on a line that stands beside the one spoken of."""
        across, spoken = field.x.center(self.now), any(series.marked for series in self.series)
        if field.left < across < field.right - 0.5:
            graphics.fill(field.paint(_MARKED))
            graphics.rect(round(across), field.top, 1, field.bottom - field.top)
        for series in self.series:
            if (place := series.layers[-1].place(field, self.now)) is not None:
                graphics.fill(field.paint(series.color if spoken else _MARKED))
                graphics.circle(place[0], place[1], _RADIUS)

    def _ending(self, graphics, field: Field) -> None:
        """The names of the series that have none along them, past the ends of their lines and clear of one another."""
        ends = [(place[1], series) for series in self.ended
                if (place := series.layers[-1].place(field, field.x.invert(field.right))) is not None]
        free = -math.inf
        for y, series in sorted(ends, key=lambda end: end[0]):
            words = field.set_text(series.name)
            top = max(y - words.height / 2, free)
            free = top + words.height
            graphics.fill(field.paint(series.color))
            graphics.text(words, field.right + self._gap, top)

    def _beside(self, graphics, field: Field, index: int) -> None:
        """A series' name over its line where there is room for it there, and clear of the line."""
        series = self.series[index]
        places = [each.layers[-1].place(field, self.names_at[index]) for each in self.series]
        if places[index] is None:
            return
        x, y, angle = places[index]
        words, slope = field.set_text(series.name), math.tan(angle)
        above = y - _GAP - words.height
        crowded = above < 0 or any(above - _GAP < other[1] < y - 1 for other in places if other is not None)
        # Over a line that falls there is room after the place and over one that rises before it, and under them the other way.
        lean = 0 if abs(slope) < 0.15 else math.copysign(1, slope) * (-1 if crowded else 1)
        wanted = x - words.width / 2 + lean * (words.width / 2 + _GAP)
        left = min(max(wanted, field.left), field.right - words.width)
        graphics.fill(field.paint(series.color))
        graphics.text(words, left, y + _GAP if crowded or lean and left != wanted else above)


def _paint(graphics, field: Field, layers: Iterable[Layer]) -> None:
    for layer in layers:
        with graphics.state():
            layer.paint(graphics, field)


def _read(series: Any, mark: str, curve: Curve, marked: Any) -> tuple[_Series, ...]:
    """The series there are, each with the layers that draw it and its colour."""
    several = isinstance(series, Mapping) and any(not isinstance(value, Real) and value is not None for value in series.values())
    stretch = marked if isinstance(marked, tuple) and mark != "bar" else ()
    if stretch:
        marked = None
    if several and marked is not None and marked not in series:
        raise ValueError(f"'marked' is the name of a series, one of {', '.join(map(repr, series))}, or a stretch along x, not {marked!r}")
    if not several and mark != "bar" and marked not in (None, True, False):
        raise ValueError(f"'marked' is True for the only series there is, or a stretch along x, (start, end), not {marked!r}")

    def drawn(place: int, name: Any, given: Any) -> _Series:
        spoken = name == marked if several else marked is True
        color = _MARKED if spoken else _COLORS[place % len(_COLORS)]
        named = None if name is None else str(name)
        if isinstance(given, Layer):
            return _Series(named, (given,), color if getattr(given, "stroke", None) is None else given.stroke, spoken)
        if mark == "bar":
            layer = bars(given)
            told = layer.values("y" if layer.names("y", None, None) else "x", None, None)
            fills = iter([_MARKED if name == marked and marked is not True else color for name in told])
            return _Series(named, (bars(given, fill=lambda _: next(fills)),), color, spoken)
        return _Series(named, _through(given, mark, curve, color, spoken), color, spoken,
                       _through(given, mark, curve, _MARKED, True) if stretch else (), stretch)

    return tuple(drawn(place, *each) for place, each in enumerate(series.items() if several else [(None, series)]))


def _through(data: Any, mark: str, curve: Curve, color: Any, marked: bool) -> tuple[Layer, ...]:
    """A line through a series, over the room under it where that is wanted."""
    over = line(data, stroke=color, stroke_width=_MARKED_WIDTH if marked else _WIDTH, curve=curve)
    return (over,) if mark == "line" else (area(data, fill=_TINT if marked else None, curve=curve), over)


def _scale(of: str, series: tuple[_Series, ...], mark: str) -> Scale | None:
    """The scale for what is left out: a band for each bar, or along x from the first datum to the last."""
    layers = [layer for each in series for layer in each.layers]
    values = [value for layer in layers for value in layer.values(of, None, None) if value is not None]
    if any(layer.names(of, None, None) for layer in layers):
        # The first bar of those that run across is the topmost, where y runs up.
        return scales.band(values if of == "x" else reversed(values), padding_inner=0.12)
    if of == "x" and mark != "bar" and values and all(isinstance(value, Real) for value in values):
        first, last = scales.extent(values)
        return scales.linear((first, last)) if first < last else None
    return None


def _numbers(anchor: str, ticks: Ticks, written: Format | None) -> Layer | None:
    """Hairlines across the chart, with their numbers past the ends of them."""
    ticks, written = _ticks(ticks, written)
    return None if ticks == () else axis("y", anchor=anchor, ticks=ticks, tick_format=written, grid=True, line=False,
                                         tick_size=0, tick_padding=10, color=_WORDS)


def _under(ticks: Ticks, written: Format | None, **said: Any) -> Layer | None:
    """The axis under the chart, in ink."""
    ticks, written = _ticks(ticks, written)
    return None if ticks == () else axis("x", ticks=ticks, tick_format=written, stroke=var("chart-ink", PALETTE.foreground),
                                         color=_WORDS, **said)


def _under_bars(layer: Layer, x_ticks: Ticks, y_ticks: Ticks, x_written: Format | None, y_written: Format | None) -> list[Any]:
    """The names of bars on the line they stand on, and the value of each at its end, or the axis of values asked for."""
    across = layer.names("y", None, None)
    names, values = ("y", "x") if across else ("x", "y")
    name_ticks, value_ticks, written = (y_ticks, x_ticks, x_written) if across else (x_ticks, y_ticks, y_written)
    ticks, name_written = _ticks(name_ticks, y_written if across else x_written)
    named = None if ticks == () else axis(names, ticks=ticks, tick_format=name_written, tick_size=0, line=not across,
                                          stroke=var("chart-ink", PALETTE.foreground), color=_WORDS)
    if value_ticks is not None:
        return [_under(value_ticks, written, flush=True) if across else _numbers("right", value_ticks, written), named]
    # What the bars stand on comes after the values themselves, and there is a name for each.
    pairs = [*zip(layer.values("x", None, None), layer.values("y", None, None))]
    ends = [pair[0 if across else 1] for pair in pairs]
    said = scales.linear().tick_format([end for end in ends if end is not None], written)
    placed = dict(text_align="left", text_baseline="middle", offset=(4, 0)) if across else dict(text_baseline="bottom", offset=(0, -3))
    room = axis(names, anchor="right" if across else "top", ticks=(), line=False, margin=40 if across else 18)
    return [room, named, *(label(said(end), *pair, **placed) for pair, end in zip(pairs, ends) if end is not None)]


def _ticks(ticks: Ticks, written: Format | None) -> tuple[Any, Format | None]:
    """The ticks of an axis and how each is written, as an axis of a plot takes them."""
    if isinstance(ticks, Mapping):
        return tuple(ticks), _Words(tuple(ticks.items()))
    return ticks if ticks is None or isinstance(ticks, int) else tuple(ticks), written


@dataclass(frozen=True)
class _Words:
    """The words for each tick of an axis."""

    said: tuple[tuple[Any, str], ...]

    def __call__(self, tick: Any) -> str:
        return dict(self.said)[tick]
