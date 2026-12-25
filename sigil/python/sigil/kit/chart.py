"""A chart in the look: one or more series over an axis, drawn on :mod:`sigil.plot`.

It is a ``.chart``, in the ``color`` of whose rule its ink is, and its other
colours are variables that rule states: ``chart-marked`` for the accent,
``chart-second`` and ``chart-third`` for the greys of further series,
``chart-axis`` for the axis and ``chart-words`` for its numbers.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from numbers import Real
from typing import Any, Literal, TypeAlias, Unpack

from sigil import scales
from sigil._native import Path
from sigil.elements import Element, var
from sigil.elements.keywords import PieceKeywords
from sigil.plot import Curve, Field, Layer, axis, bars, line, plot
from sigil.scales import Format, Scale
from sigil.signals import Readable
from .look import PALETTE
from .pieces import classed, followed

__all__ = ["chart"]

#: What marks an axis: about how many ticks, the values that have one, or those with the words for each.
Ticks: TypeAlias = int | Iterable[Any] | Mapping[Any, str] | None

_MARKED, _AXIS, _WORDS = var("chart-marked", PALETTE.warm), var("chart-axis", PALETTE.foreground), var("chart-words", PALETTE.ash)
# The colours of series that are not marked, in the order they came: the ink, which is the chart's own, then the greys.
_COLORS = (None, var("chart-second", PALETTE.cool), var("chart-third", PALETTE.sky))

# How wide a line is, how round the mark on one, how far words stand from what they name, and how far under the lines
# their axis is, so that one that runs along the foot of the chart is a line beside it.
_WIDTH, _RADIUS, _GAP, _UNDER = 2.0, 4.5, 5.0, 3.0

# How far a value stands over its bar, or under one that hangs: less than beside one, as a line of type has room of its own.
_LOW = 3.0

# How much of the chart the names at the ends of its lines may take, past which they are broken into lines.
_NAMES = 0.4

# Further than any line goes past the top or the foot of a chart.
_FAR = 1e5


def chart(series: Any, *layers: Any, x: Any = None, y: Any = None, kind: Literal["line", "bar"] = "line",
          curve: Curve = "linear", marked: Any = None, at: Any = None, names_at: Any = None,
          x_ticks: Ticks | Readable[Ticks] = None, y_ticks: Ticks | Readable[Ticks] = None,
          x_tick_format: Format | None = None, y_tick_format: Format | None = None, y_margin: float | None = None,
          **declared: Unpack[PieceKeywords]) -> Element:
    """A series, or several by name, over an axis, with hairlines across it and their numbers at the right.

    A series is what :func:`sigil.plot.line` takes: values, pairs, a mapping
    of one number to another, or a function of x. Several are a mapping of a
    name to each, and a name stands past the end of its line, the numbers
    then at the left, or beside the line at the x that ``names_at`` says,
    one for all or a mapping of a name to its own::

        kit.chart([3, 5, 4, 7])
        kit.chart({"near": falloff(2), "broad": falloff(14)}, x=(0, 40), marked="broad", names_at=12)

    ``kind`` is a ``"line"`` through each series, or a ``"bar"`` for each
    datum of one, from a line at zero, with its value written at its end
    where there is room for every one of them and numbers beside if not;
    ``curve`` is how a line goes from datum to datum. ``marked`` is what is
    spoken of, in the accent: the name of a series or of a bar, or ``True``
    for the only series. ``at`` is the x where it stands now, a dot on every
    line and, where the chart goes on past it, a line down through it.

    ``x`` and ``y`` are scales or domains, as :func:`sigil.plot.plot` takes
    them, so :func:`sigil.scales.log` goes by tens. ``x_ticks`` and
    ``y_ticks`` are about how many ticks there are, the values that have
    one, or a mapping of each to its words; where there are none, ``()``,
    there is no axis. The words at the ends of the chart keep inside it.
    ``y_margin`` is the room the numbers take beside it, in units, for a
    chart that is to stand still as they grow or to end where another does.

    What none of this says is said with :mod:`sigil.plot`: a layer of its
    own given as a series is drawn as it is, and ``layers``, or functions of
    a graphics and the plot's field, are drawn over the series and under
    the names and the dots.
    """
    if kind not in ("line", "bar"):
        raise ValueError(f"'kind' is 'line' or 'bar', not {kind!r}")
    shown = followed(lambda series, marked: _read(_kept(series), kind, curve, marked), _kept(series), marked)
    layers = tuple(followed(_opened, layer) for layer in layers)

    def drawn(shown: tuple[_Series, ...], x_ticks: Ticks, y_ticks: Ticks, named: bool) -> list[Any]:
        if kind == "bar":
            return [_bars(shown, x_ticks, y_ticks, x_tick_format, y_tick_format, y_margin)]
        return [_numbers("left" if named else "right", y_ticks, y_tick_format, y_margin),
                _under(x_ticks, x_tick_format, offset=_UNDER), _Drawn(shown)]

    def said(shown: tuple[_Series, ...], at: Any, names_at: Any, x_ticks: Ticks) -> _Said:
        if isinstance(names_at, Mapping):
            _known("names_at", names_at, [each.name for each in shown])
            names_at = tuple(names_at.get(each.name) for each in shown)
        else:
            names_at = (names_at,) * len(shown)
        return _Said(shown, at, names_at, x_ticks is None or isinstance(x_ticks, int) or len(tuple(x_ticks)) > 0)

    x_ticks, y_ticks = _kept(x_ticks), _kept(y_ticks)
    over = followed(said, shown, at, names_at, x_ticks)
    named = followed(lambda over: bool(over.ended), over)

    def scaled(of: str) -> Any:
        return followed(lambda given, shown, *layers: _scale(of, shown, layers, kind) if given is None else given,
                        x if of == "x" else y, shown, *layers)

    return plot(followed(drawn, shown, x_ticks, y_ticks, named), *layers, over, x=scaled("x"), y=scaled("y"),
                classes=classed("chart", declared.pop("classes", None)), **declared)


@dataclass(frozen=True)
class _Series:
    """A series as it is drawn: its name, its layer, and its colour, where it is not the chart's."""

    name: str | None
    layer: Layer
    color: Any
    marked: bool = False
    #: Whether its line is the chart's own, which ends where the chart does.
    own: bool = False
    #: The one datum of a series that has no other, and so no line.
    alone: tuple | None = None

    def paint(self, graphics, field: Field) -> None:
        if not self.own:
            _paint(graphics, field, self.layer)
            return
        with graphics.layer(clip=Path.rect(field.left, field.top - _FAR, field.right - field.left, 2 * _FAR)):
            _paint(graphics, field, self.layer)


@dataclass(frozen=True)
class _Drawn(Layer):
    """The series over one another, the first over those after it, and the one in the accent over them all."""

    series: tuple[_Series, ...]

    def over(self, x):
        return replace(self, series=tuple(replace(series, layer=series.layer.over(x)) for series in self.series))

    def values(self, of, x, y):
        return [value for series in self.series for value in series.layer.values(of, x, y)]

    def names(self, of, x, y):
        return any(series.layer.names(of, x, y) for series in self.series)

    def margins(self, x, y, width, height, set_text):
        # A series may be a layer of the author's that asks for room, as an axis does.
        asked = [series.layer.margins(x, y, width, height, set_text) for series in self.series]
        return {side: max(margins.get(side, 0.0) for margins in asked) for side in {side for margins in asked for side in margins}}

    def paint(self, graphics, field):
        for series in sorted(reversed(self.series), key=lambda series: series.marked):
            series.paint(graphics, field)


@dataclass(frozen=True)
class _Said(_Drawn):
    """What is said of the series, over all that is drawn: a dot on each where it stands now, and their names."""

    now: Any
    names_at: tuple
    #: Whether there is an axis under them.
    axis: bool

    @property
    def ended(self) -> list[_Series]:
        """The series whose names stand at the ends of their lines."""
        return [series for series, at in zip(self.series, self.names_at) if at is None and series.name is not None]

    @property
    def _gap(self) -> float:
        """How far past the end of a line its name begins, clear of a dot that may stand there."""
        return _GAP + (0 if self.now is None else _RADIUS)

    def margins(self, x, y, width, height, set_text):
        named = max((set_text(series.name).width + self._gap for series in self.ended), default=0.0)
        return {"right": max(0.0 if self.now is None else _RADIUS, min(named, _NAMES * width))}

    def paint(self, graphics, field):
        graphics.no_stroke()
        for series in self.series:
            if series.alone is not None and (place := field.at(*series.alone)) is not None:
                graphics.fill(field.paint(series.color))
                graphics.circle(*place, _RADIUS)
        if self.now is not None:
            self._mark(graphics, field)
        graphics.text_align("left", "top")
        self._ending(graphics, field)
        for index, at in enumerate(self.names_at):
            if at is not None and self.series[index].name is not None:
                self._beside(graphics, field, index)

    def _mark(self, graphics, field: Field) -> None:
        """What says where it stands now, in the accent but on a line that stands beside the one spoken of."""
        across, spoken = field.x.center(self.now), any(series.marked for series in self.series)
        if field.left < across < field.right - 0.5:
            graphics.fill(field.paint(_MARKED))
            graphics.rect(round(across), field.top, 1, field.bottom - field.top)
        for series in self.series:
            if (place := series.layer.place(field, self.now)) is not None:
                graphics.fill(field.paint(series.color if spoken else _MARKED))
                graphics.circle(place[0], place[1], _RADIUS)

    def _ending(self, graphics, field: Field) -> None:
        """The names of the series that have none along them, past the ends of their lines and clear of one another."""
        # The names took what they asked for, or this share of a chart that is the rest of it wide.
        room, wide = field.right * _NAMES / (1 - _NAMES) - self._gap, 0.0
        for series in self.ended:
            wide = max(wide, field.set_text(series.name).width)
        ends = sorted(((place[1], place, series) for series in self.ended
                       if (place := series.layer.place(field, field.x.invert(field.right))) is not None), key=lambda end: end[0])
        words = [field.set_text(series.name) if wide <= room + 1 else field.set_text(series.name, max(1.0, room)) for *_, series in ends]
        tops, free = [], -math.inf
        for (y, *_), each in zip(ends, words):
            tops.append(max(y - each.height / 2, free))
            free = tops[-1] + each.height
        # Then from the foot up, so that none is among the words of the axis.
        foot = field.bottom + _UNDER if self.axis else math.inf
        for index in reversed(range(len(tops))):
            foot = tops[index] = min(tops[index], foot - words[index].height)
        for (*_, series), each, top in zip(ends, words, tops):
            graphics.fill(field.paint(series.color))
            graphics.text(each, field.right + self._gap, top)

    def _beside(self, graphics, field: Field, index: int) -> None:
        """A series' name over its line where there is room for it there, and clear of the line."""
        series = self.series[index]
        places = [each.layer.place(field, self.names_at[index]) for each in self.series]
        if places[index] is None:
            return
        x, y, angle = places[index]
        words, slope = field.set_text(series.name), math.tan(angle)
        if words.width > field.right - field.left:
            words = field.set_text(series.name, field.right - field.left)
        above = y - _GAP - words.height
        crowded = above < 0 or any(above - _GAP < other[1] < y - 1 for other in places if other is not None)
        # Over a line that falls there is room after the place and over one that rises before it, and under them the other way.
        lean = 0 if abs(slope) < 0.15 else math.copysign(1, slope) * (-1 if crowded else 1)
        wanted = x - words.width / 2 + lean * (words.width / 2 + _GAP)
        left = max(min(wanted, field.right - words.width), field.left)
        graphics.fill(field.paint(series.color))
        graphics.text(words, left, y + _GAP if crowded or lean and left != wanted else above)


@dataclass(frozen=True)
class _Bars(_Drawn):
    """Bars and the line they stand on, their names under it, and the value of each at its end.

    Where the values would run into one another, or an axis of them is
    asked for, there are hairlines behind the bars in their place.
    """

    #: Whether they run across, their names at the left.
    across: bool
    names_of: Layer | None
    measured: Layer | None
    valued: bool
    written: Format | None

    @property
    def _ends(self) -> list[tuple[Any, Any, Any, str]]:
        """The x and the y of each bar that has a value, that value, and the words for it."""
        layer = self.series[0].layer
        ends = [(x, y, x if self.across else y) for x, y in zip(layer.values("x", None, None), layer.values("y", None, None))]
        ends = [end for end in ends if end[2] is not None and math.isfinite(end[2])]
        write = scales.linear().tick_format([end[2] for end in ends], self.written)
        return [(*end, write(end[2])) for end in ends]

    def _clear(self, along: Scale, length: float, set_text) -> bool:
        """Whether every value is written, on a scale of names so long: there is room for each beside the next."""
        words = [set_text(said) for *_, said in self._ends] if self.valued else []
        needed = max((each.height if self.across else each.width + _GAP for each in words), default=0.0)
        return self.valued and needed * len(along.domain) <= length

    def _deep(self, end: int, set_text) -> float:
        """How far the values at one end of the bars, those above zero or those below, reach past them."""
        words = [set_text(said) for *_, value, said in self._ends if (value < 0) == (end < 0)]
        return max((each.width + _GAP if self.across else each.height + _LOW for each in words), default=0.0)

    def margins(self, x, y, width, height, set_text):
        margins = {} if self.names_of is None else dict(self.names_of.margins(x, y, width, height, set_text))
        if not self._clear(*((y, height) if self.across else (x, width)), set_text):
            asked = {} if self.measured is None else self.measured.margins(x, y, width, height, set_text)
            return {side: max(margins.get(side, 0.0), asked.get(side, 0.0)) for side in {**margins, **asked}}
        # The values below zero are between the bars and their names.
        for end, side in ((1, "right" if self.across else "top"), (-1, "left" if self.across else "bottom")):
            margins[side] = margins.get(side, 0.0) + self._deep(end, set_text)
        return margins

    def paint(self, graphics, field):
        clear = self._clear(*((field.y, field.bottom - field.top) if self.across else (field.x, field.right - field.left)), field.set_text)
        if self.measured is not None and not clear:
            _paint(graphics, field, self.measured)
        super().paint(graphics, field)
        # What bars are measured from is zero, or the end of their scale nearest it.
        length = field.x if self.across else field.y
        foot = math.floor(length.center(min(max(0.0, min(length.domain)), max(length.domain)))) + 0.5
        graphics.stroke(field.paint(_AXIS))
        graphics.stroke_width(1)
        graphics.line(*((foot, field.top, foot, field.bottom) if self.across else (field.left, foot, field.right, foot)))
        if self.names_of is not None:
            past = self._deep(-1, field.set_text) if clear else 0.0
            _paint(graphics, field._replace(left=field.left - past) if self.across else field._replace(bottom=field.bottom + past),
                   self.names_of)
        if not clear:
            return
        graphics.no_stroke()
        graphics.fill(field.color)
        graphics.text_align("left", "top")
        for x, y, value, said in self._ends:
            place, words = field.at(x, y), field.set_text(said)
            if place is None:
                continue
            if self.across:
                graphics.text(words, place[0] - _GAP - words.width if value < 0 else place[0] + _GAP, place[1] - words.height / 2)
            else:
                graphics.text(words, place[0] - words.width / 2, place[1] + _LOW if value < 0 else place[1] - _LOW - words.height)


def _paint(graphics, field: Field, layer: Layer) -> None:
    with graphics.state():
        layer.paint(graphics, field)


def _kept(given: Any) -> Any:
    """Data as it is, but what is read once, such as a generator, as a tuple that may be read again."""
    if isinstance(given, Mapping) and any(isinstance(value, Iterator) for value in given.values()):
        return {name: _kept(value) for name, value in given.items()}
    return tuple(given) if isinstance(given, Iterator) else given


def _opened(layer: Any) -> Any:
    """A layer as it is, and a list or a generator of them as a tuple."""
    if isinstance(layer, Iterable) and not callable(layer) and not isinstance(layer, (str, bytes, Mapping)):
        return tuple(_opened(each) for each in layer)
    return layer


def _known(keyword: str, given: Iterable[Any], names: Iterable[Any]) -> None:
    """Refuses a name that none of the chart's is."""
    names = [*names]
    for name in given:
        if name not in names:
            raise ValueError(f"'{keyword}' is told of {name!r}, which is not among {', '.join(map(repr, names))}")


def _read(series: Any, kind: str, curve: Curve, marked: Any) -> tuple[_Series, ...]:
    """The series there are, each with the layer that draws it and its colour."""
    several = isinstance(series, Mapping) and any(not isinstance(value, Real) and value is not None for value in series.values())
    if kind == "bar":
        if several:
            raise ValueError("bars are of one series, a value for each name: further ones are layers, sigil.plot.bars")
        layer = bars(series)
        told = [*layer.values("y" if layer.names("y", None, None) else "x", None, None)]
        if marked is not None and marked is not True:
            _known("marked", [marked], told)
        fills = iter([_MARKED if marked is True or name == marked else None for name in told])
        return (_Series(None, bars(series, fill=lambda _: next(fills), shape_rendering="crisp-edges"), None),)
    if several and marked is not None:
        _known("marked", [marked], series)
    if not several and marked not in (None, True, False):
        raise ValueError(f"'marked' is True for the only series there is, not {marked!r}")

    def drawn(place: int, name: Any, given: Any) -> _Series:
        spoken = name == marked if several else marked is True
        color = _MARKED if spoken else _COLORS[place % len(_COLORS)]
        named = None if name is None else str(name)
        if isinstance(given, Layer):
            return _Series(named, given, color if getattr(given, "stroke", None) is None else given.stroke, spoken)
        layer = line(given, stroke=color, stroke_width=_WIDTH, curve=curve, shape_rendering="crisp-edges")
        data = [*zip(layer.values("x", None, None), layer.values("y", None, None))]
        return _Series(named, layer, color, spoken, True, data[0] if len(data) == 1 else None)

    return tuple(drawn(place, *each) for place, each in enumerate(series.items() if several else [(None, series)]))


def _scale(of: str, series: tuple[_Series, ...], over: tuple, kind: str) -> Scale | None:
    """The scale for what is left out: a band for each bar, or along x from the first datum of all that is drawn to the last."""
    layers = [*(each.layer for each in series), *_stated(over)]
    if any(layer.names(of, None, None) for layer in layers):
        values = [value for layer in layers for value in layer.values(of, None, None) if value is not None]
        # The first bar of those that run across is the topmost, where y runs up.
        return scales.band(values if of == "x" else reversed(values), padding_inner=0.12, padding_outer=0)
    if of == "x" and kind == "line":
        values = [value for layer in layers for value in layer.values(of, None, None) if value is not None]
        if values and all(isinstance(value, Real) and math.isfinite(value) for value in values):
            first, last = scales.extent(values)
            return scales.linear((first, last)) if first < last else None
    return None


def _stated(layers: Iterable[Any]) -> Iterator[Layer]:
    for layer in layers:
        if isinstance(layer, Layer):
            yield layer
        elif isinstance(layer, tuple):
            yield from _stated(layer)


def _numbers(anchor: str, ticks: Ticks, written: Format | None, margin: float | None) -> Layer | None:
    """Hairlines across the chart, with their numbers past the ends of them, one under another by their last figures."""
    ticks, written = _ticks(ticks, written)
    return None if ticks == () else axis("y", anchor=anchor, ticks=ticks, tick_format=written, grid=True, line=False,
                                         tick_size=0, tick_padding=10, margin=margin, color=_WORDS, text_align="right")


def _under(ticks: Ticks, written: Format | None, **said: Any) -> Layer | None:
    """The axis under the chart."""
    ticks, written = _ticks(ticks, written)
    return None if ticks == () else axis("x", ticks=ticks, tick_format=written, tick_size=6, flush=True, stroke=_AXIS,
                                         color=_WORDS, **said)


def _bars(shown: tuple[_Series, ...], x_ticks: Ticks, y_ticks: Ticks, x_written: Format | None, y_written: Format | None,
          margin: float | None) -> _Bars:
    """Bars with their names, and the value of each at its end or the axis of values that is asked for."""
    across = shown[0].layer.names("y", None, None)
    name_ticks, value_ticks, name_written, written = ((y_ticks, x_ticks, y_written, x_written) if across else
                                                      (x_ticks, y_ticks, x_written, y_written))
    ticks, name_written = _ticks(name_ticks, name_written)
    named = None if ticks == () else axis("y" if across else "x", ticks=ticks, tick_format=name_written, tick_size=0,
                                          line=False, flush=True, color=_WORDS)
    measured = _under(value_ticks, written) if across else _numbers("right", value_ticks, written, margin)
    return _Bars(shown, across, named, measured, value_ticks is None, written)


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
