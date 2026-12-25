"""The layers of a plot: what is drawn of the data, and what it is read against.

A layer is a value. It holds the data it was given, read into numbers,
and no place: a plot carries them to places by its two scales, in the box
it is painted in. So the same layer made again from the same data is the
same layer, whatever the data was held in.

Data is pairs of an x and a y, the values alone, which stand at 0, 1, 2
and on, a mapping of one to the other, or records of any kind with ``x``
and ``y`` naming what is read from each: a key or an attribute, a place
in a sequence, or a function of the record::

    line([3, 5, 4])
    bars({"Staghorn": 45, "Holly fern": 41})
    dots(table, x="light", y="height", radius=lambda row: row["water"] / 8)

A ``line`` or an ``area`` may be given a function of x instead, which is
read at ``samples`` places along the plot. A value that is ``None``, or is
no number, leaves a gap.

Where a layer states no colour it is drawn in the plot's ``color``, and one it
states may be a variable, :func:`sigil.elements.var`, that has its value where
the plot stands. Any function of a graphics and the :class:`Field` is a layer
too, for what none of these draws.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field as attribute, replace
from numbers import Real
from typing import Any, Literal, NamedTuple, TypeAlias

from sigil._checked import count, number
from sigil._length import read as _units, written as _figures
from sigil._native import Path
from sigil._ticks import signed
from sigil.color import rgba, with_alpha
from sigil.elements import variable
from sigil.scales import Band, Format, Scale
from sigil.signals import Readable

__all__ = ["Channel", "Curve", "Field", "Layer", "ShapeRendering", "area", "axis", "bars", "dots", "label", "line", "rules"]

#: What is read from one record: a key or an attribute by name, a place in a sequence, or a function of the record.
Channel: TypeAlias = str | int | Callable[[Any], Any]

#: How a line goes from one datum to the next: straight; in steps that rise half way between the two, at the first or
#: at the second; or in a smooth curve that never rises above the higher of two or falls below the lower.
Curve: TypeAlias = Literal["linear", "step", "step-before", "step-after", "monotone-x"]

#: How the edges of a mark meet the units it is drawn on: where they come to, which is smooth in motion, or moved by less
#: than a unit onto whole ones, where a level or an upright edge has no soft row beside it.
ShapeRendering: TypeAlias = Literal["auto", "crisp-edges"]

#: The room round words, as CSS's ``padding`` takes it: one length for every side, or two for above and below and for
#: the sides, or three or four, from the top clockwise.
Padding: TypeAlias = float | str | tuple[float | str, ...]

_CURVES = ("linear", "step", "step-before", "step-after", "monotone-x")
_STEPS = ("step", "step-before", "step-after")

# How much of the plot's ``color`` shows in what stands behind the data: an
# axis's line and ticks, its words, a line across the field, and the room under a curve.
_LINE, _WORDS, _RULE, _AREA = 0.5, 0.75, 0.18, 0.2


class Field(NamedTuple):
    """The room a plot's data is drawn in, with its two scales carried to it, as every layer is given it.

    ``x`` and ``y`` answer places on the graphics being drawn on, ``y``
    running up from ``bottom`` to ``top``. ``color`` is what the plot draws
    in where a layer states no colour, ``set_text`` sets a line of text in
    the plot's type, once for as long as the plot shows it, or lines of it
    where a ``width`` to break them at comes after the words, and
    ``variables`` are those in force where it stands.
    """

    x: Scale
    y: Scale
    left: float
    top: float
    right: float
    bottom: float
    color: Any
    set_text: Callable[..., Any]
    variables: Mapping = variable.NONE

    def at(self, x: Any, y: Any) -> tuple[float, float] | None:
        """Where a datum's mark stands, the middle of its band on a band scale, or ``None`` where it has no place."""
        if x is None or y is None:
            return None
        place = (self.x.center(x), self.y.center(y))
        return place if math.isfinite(place[0]) and math.isfinite(place[1]) else None

    def paint(self, paint: Any) -> Any:
        """A colour as it is where the plot stands: the value of a variable, and the plot's own for ``None``."""
        paint = variable.bound(paint, self.variables.get)
        return self.color if paint is None or paint is variable.UNSET else paint

    def scale(self, of: str) -> Scale:
        """The scale an axis measures, by its name: ``"x"`` or ``"y"``."""
        return self.x if of == "x" else self.y


class Layer:
    """What a plot asks of a layer: the values it holds along each scale, and to be painted."""

    def over(self, x: Scale) -> "Layer":
        """The layer once the x scale is known, which is when one given a function reads it."""
        return self

    def values(self, of: str, x: Scale | None, y: Scale | None) -> Iterable:
        """The values it holds along ``x`` or ``y``, for a plot given no domain there."""
        return ()

    def names(self, of: str, x: Scale | None, y: Scale | None) -> bool:
        """Whether its values along a scale are names, each given a band, though they may be numbers."""
        return False

    def place(self, field: Field, x: Any) -> tuple[float, float, float] | None:
        """Where a line or the top of an area stands at a value of x, and the angle it goes on at.

        It is on the curve that is drawn, between two data as well, and after
        the rise of a step that stands there. ``None`` is of a gap, of a
        value past the ends and of a layer that is no line.
        """
        return None

    def margins(self, x: Scale, y: Scale, width: float, height: float, set_text: Callable[[str], Any]) -> Mapping[str, float]:
        """The room it takes outside the field, by the side it is on: ``left``, ``top``, ``right`` and ``bottom``.

        The room is of a plot ``width`` by ``height``, and each side of the
        field gives way by the most that any layer asks for there.
        """
        return {}

    def paint(self, graphics, field: Field) -> None:
        """Draws the layer on a graphics, in the room and by the scales of the field."""
        raise NotImplementedError


# Reading data.

def _read(channel: Channel | None, record: Any, otherwise: int) -> Any:
    """What a channel reads from a record; with no channel, what stands at ``otherwise`` in it."""
    if channel is None:
        return record[otherwise]
    if callable(channel):
        return channel(record)
    if isinstance(channel, str) and not isinstance(record, Mapping) and hasattr(record, channel):
        return getattr(record, channel)
    return record[channel]


def _records(data: Iterable) -> Iterable:
    """Data as its records: an array's rows as numbers of Python's, and a mapping's pairs."""
    if isinstance(data, Mapping):
        return data.items()
    if hasattr(data, "tolist"):
        return data.tolist()
    if isinstance(data, (str, bytes)) or not isinstance(data, Iterable):
        raise TypeError(f"data is pairs, values or records in order, or a mapping, not {data!r}")
    return data


def _alone(record: Any) -> bool:
    """Whether a record is a value by itself."""
    return record is None or isinstance(record, (int, float)) or getattr(record, "ndim", None) == 0


def _pairs(data: Iterable, x: Channel | None, y: Channel | None) -> list[tuple]:
    """Every record's x and y, then the record itself."""
    return [(index if x is None else _read(x, record, 0), record if y is None else _read(y, record, 1), record)
            if _alone(record) else (_read(x, record, 0), _read(y, record, 1), record)
            for index, record in enumerate(_records(data))]


def _each(given: Any, record: Any) -> Any:
    """An option that is one value for every record, or a function of the record."""
    return given(record) if callable(given) else given


def _held(layer: str, given: Any) -> Any:
    """What a layer is given to say or to stand at, which is a value: a layer never changes, and a signal does."""
    if isinstance(given, Readable):
        raise TypeError(f"{layer}() takes a value, not {given!r}: for one that changes, give the plot "
                        f"computed(lambda: {layer}(\N{HORIZONTAL ELLIPSIS})), which is made again when what it reads does")
    return given


def _words(layer: str, given: Any) -> str:
    """What a layer says: words as they are, and a number to four places at most, with a minus sign and not a hyphen."""
    number = isinstance(_held(layer, given), Real) and not isinstance(given, bool)
    return signed(_figures(given)) if number else str(given)


# Painting.

def _faded(color: Any, share: float) -> Any:
    """A colour with ``share`` of it showing; what is no colour, such as a gradient, as it is."""
    if isinstance(color, (str, tuple, list)):
        try:
            return with_alpha(color, rgba(color)[3] * share)
        except (TypeError, ValueError):
            return color
    return color


def _crisp(place: float, width: float) -> float:
    """A place moved by less than a unit so a straight line ``width`` wide covers whole units and is not blurred."""
    return math.floor(place) + 0.5 if width % 2 == 1 else round(place)


def _snapped(run: Sequence[tuple[float, float]], curve: str, width: float) -> list[tuple[float, float]]:
    """A run of places with what is level in it on whole units, and where it goes in steps, what is upright too."""
    if curve in _STEPS:
        # Its ends stay as far along as they are, since a line begins and ends with the data.
        ends = (0, len(run) - 1)
        return [(x if place in ends else _crisp(x, width), _crisp(y, width)) for place, (x, y) in enumerate(run)]
    if curve != "linear":
        return [*run]
    level = [before[1] == after[1] for before, after in zip(run, run[1:])]
    return [(x, _crisp(y, width)) if any(level[max(0, place - 1):place + 1]) else (x, y) for place, (x, y) in enumerate(run)]


def _whole(start: float, end: float) -> tuple[float, float]:
    """Where a bar from one place to another begins and how long it is, in whole units, and in one at least where it has a length."""
    first, last = round(start), round(end)
    if first == last and start != end:
        last += 1 if end > start else -1
    return float(min(first, last)), float(abs(last - first))


def _even(along: Scale, side: float, width: float) -> tuple[float, float]:
    """The side of a bar and its width in whole units, one width for all, the first and the last at the ends of their bands."""
    count, wide = len(along.domain) if isinstance(along, Band) else 1, max(1, round(width))
    if count > 1:
        first = along(min(along.domain, key=along))
        length = round(along.step * (count - 1) + width)
        # Of the widths near it, the nearest that leaves gaps of one width too.
        near = [each for each in range(max(1, math.ceil(width * 0.8)), math.floor(width * 1.1) + 1)
                if each * count < length and (length - each * count) % (count - 1) == 0]
        wide = min(near, key=lambda each: abs(each - width), default=wide)
        return float(round(first + (side - first) / (along.step * (count - 1)) * (length - wide))), float(wide)
    return float(round(side + (width - wide) / 2)), float(wide)


def _pen(graphics, paint: Any, width: float, dashes: Sequence[float] | None, cap: str = "butt") -> None:
    graphics.no_fill()
    graphics.stroke(paint)
    graphics.stroke_width(width)
    graphics.stroke_linecap(cap)
    graphics.stroke_linejoin("round")
    graphics.stroke_dasharray(dashes)


def _padding(value: Padding) -> tuple[float, float, float, float]:
    """The room round words as CSS writes it, as ``(top, right, bottom, left)``."""
    sides = value.split() if isinstance(value, str) else value if isinstance(value, (tuple, list)) else (value,)
    if not 1 <= len(sides) <= 4:
        raise ValueError(f"'padding' takes one length for every side, or two, three or four of them in CSS's order, "
                         f"not {value!r}")
    top = sides[0]
    right = sides[1] if len(sides) > 1 else top
    bottom = sides[2] if len(sides) > 2 else top
    left = sides[3] if len(sides) > 3 else right
    return tuple(number("padding", _units("padding", side, relative=False), "a length of 0 or more", least=0.0)
                 for side in (top, right, bottom, left))


def _extent(words: Any, padding: tuple) -> tuple[float, float]:
    """How wide and how high words are with the room round them."""
    top, right, bottom, left = padding
    return left + words.width + right, top + words.height + bottom


def _write(graphics, words: Any, left: float, top: float, padding: tuple, ground: Any, color: Any) -> None:
    """Draws words that are set, the room round them from ``(left, top)``, on a ground of their own if they have one."""
    graphics.no_stroke()
    if ground is not None:
        graphics.fill(ground)
        graphics.rect(left, top, *_extent(words, padding))
    graphics.fill(color)
    graphics.text_align("left", "top")
    graphics.text(words, left + padding[3], top + padding[0])


def _runs(places: Iterable[tuple | None]) -> list[list[tuple]]:
    """Places with the gaps between them, as the runs that have none."""
    runs: list[list[tuple]] = [[]]
    for place in places:
        if place is None:
            runs.append([])
        else:
            runs[-1].append(place)
    return [run for run in runs if run]


def _trace(path: Path, run: Sequence[tuple[float, float]], curve: str) -> None:
    """Goes on from the first place of a run, where the path already stands, through the rest."""
    if curve == "linear" or len(run) < 3 and curve == "monotone-x":
        for x, y in run[1:]:
            path.line_to(x, y)
    elif curve == "monotone-x":
        slopes = _slopes(run)
        for (x, y), (x_after, y_after), slope, slope_after in zip(run, run[1:], slopes, slopes[1:]):
            third = (x_after - x) / 3
            path.bezier_curve_to(x + third, y + third * slope, x_after - third, y_after - third * slope_after,
                                 x_after, y_after)
    else:
        turn = {"step-after": 1.0, "step-before": 0.0, "step": 0.5}[curve]
        for (x, y), (x_after, y_after) in zip(run, run[1:]):
            across = x + (x_after - x) * turn
            path.line_to(across, y)
            path.line_to(across, y_after)
            path.line_to(x_after, y_after)


def _slopes(run: Sequence[tuple[float, float]]) -> list[float]:
    """How steeply a curve passes each of three places or more, so that between two it stays between their heights."""
    steps = [after[0] - before[0] for before, after in zip(run, run[1:])]
    rises = [(after[1] - before[1]) / step if step else 0.0 for before, after, step in zip(run, run[1:], steps)]
    slopes = []
    for step, step_after, rise, rise_after in zip(steps, steps[1:], rises, rises[1:]):
        if rise * rise_after <= 0 or step + step_after == 0:
            slopes.append(0.0)
            continue
        mean = (rise * step_after + rise_after * step) / (step + step_after)
        slopes.append(math.copysign(2 * min(abs(rise), abs(rise_after), abs(mean) / 2), rise))
    # At an end, the slope that bends the curve least.
    return [(3 * rises[0] - slopes[0]) / 2, *slopes, (3 * rises[-1] - slopes[-1]) / 2]


def _based(scale: Scale, base: Any) -> Any:
    """What a length is measured from: what was stated, or 0, or the end of the domain nearest it where 0 is outside."""
    if base is not None:
        return base
    low, high = min(scale.domain), max(scale.domain)
    return min(max(0.0, low), high) if isinstance(low, (int, float)) else low


# The layers.

@dataclass(frozen=True)
class _Series(Layer):
    """A line through data, or the area between it and a base."""

    #: Each datum's x, its y and the base under it, or ``None`` until a function is read.
    data: tuple | None
    function: Callable | None
    samples: int
    curve: str
    base: Any = None
    #: What was last made of it: each path, by the method that traced it, with the two scales it was traced for, and the
    #: series a function was read into, with the x scale it was read along. What a series holds never changes, so an entry
    #: is stale only where its scales are others, and is then replaced. All of it goes with the series.
    _made: dict = attribute(default_factory=dict, init=False, repr=False, compare=False)

    def _kept(self, trace: Callable[[Field], Path | None], field: Field) -> Path | None:
        """What a method of its own traces in a field, from the last time where the scales are the same."""
        return self._once(trace.__name__, (field.x, field.y), lambda: trace(field))

    def _once(self, name: str, scales: Any, make: Callable[[], Any]) -> Any:
        """What was made by a name for these scales, or what is made of them now."""
        kept = self._made.get(name)
        if kept is None or kept[0] != scales:
            kept = self._made[name] = (scales, make())
        return kept[1]

    @property
    def crisp(self) -> float | None:
        """How wide a line is whose level and upright stretches cover whole units, or ``None`` where they need not."""
        return None

    def over(self, x: Scale) -> "_Series":
        if self.function is None:
            return self
        unit = x.replace(range=(0.0, 1.0))
        return self._once("over", unit, lambda: self._along(unit))

    def _along(self, unit: Scale) -> "_Series":
        """The series its function comes to along an x scale that runs from 0 to 1."""
        if isinstance(unit, Band):
            along = unit.domain
        else:
            along = [unit.invert(index / self.samples) for index in range(self.samples + 1)]
        data = tuple((value, self.function(value), _each(self.base, value)) for value in along)
        return replace(self, data=data, function=None, base=None)

    def values(self, of, x, y):
        data = self.data or ()
        return [datum[0] for datum in data] if of == "x" else [datum[1] for datum in data]

    def _outline(self, field: Field) -> Path | None:
        """The line through every run of the data."""
        path = Path()
        runs = _runs(field.at(x, y) for x, y, _ in self.data)
        for run in runs:
            run = run if self.crisp is None else _snapped(run, self.curve, self.crisp)
            path.move_to(*run[0])
            _trace(path, run, self.curve)
        return path if runs else None

    def place(self, field, x):
        across, path = field.x.center(x), self._kept(self._outline, field)
        if path is None or not math.isfinite(across):
            return None
        if self.crisp is not None and self.curve in _STEPS:
            across = _crisp(across, self.crisp)
        # The last place along the line that is no further across.
        before, after = 0.0, path.length()
        if path.point_at_length(after)[0] <= across + 1e-3:
            before = after
        while after - before > 1e-3:
            middle = (before + after) / 2
            before, after = (middle, after) if path.point_at_length(middle)[0] <= across + 1e-3 else (before, middle)
        place = path.point_at_length(before)
        return place if abs(place[0] - across) < 0.5 else None


@dataclass(frozen=True)
class _Line(_Series):
    stroke: Any = None
    stroke_width: float = 1.5
    stroke_dasharray: tuple | None = None
    shape_rendering: str = "auto"

    @property
    def crisp(self):
        return None if self.shape_rendering == "auto" else self.stroke_width

    def paint(self, graphics, field):
        path = self._kept(self._outline, field)
        if path is not None:
            _pen(graphics, field.paint(self.stroke), self.stroke_width,
                 self.stroke_dasharray, "butt" if self.stroke_dasharray else "round")
            graphics.path(path)


@dataclass(frozen=True)
class _Area(_Series):
    fill: Any = None

    def values(self, of, x, y):
        found = super().values(of, x, y)
        if of == "x":
            return found
        return found + [0.0 if base is None else base for _, _, base in self.data or ()]

    def _room(self, field: Field) -> Path:
        """The outline of every run of the data, there along its values and back along its base."""
        path, foot = Path(), _based(field.y, None)
        for run in _runs(self._between(field, x, y, foot if base is None else base) for x, y, base in self.data):
            path.move_to(run[0][0], run[0][1])
            _trace(path, [(x, y) for x, y, _ in run], self.curve)
            path.line_to(run[-1][0], run[-1][2])
            # The base is followed back, so a step that rose at one end of it now rises at the other.
            back = {"step-after": "step-before", "step-before": "step-after"}.get(self.curve, self.curve)
            _trace(path, [(x, base) for x, _, base in reversed(run)], back)
            path.close()
        return path

    def paint(self, graphics, field):
        graphics.no_stroke()
        graphics.fill(_faded(field.color, _AREA) if self.fill is None else field.paint(self.fill))
        graphics.path(self._kept(self._room, field))

    @staticmethod
    def _between(field: Field, x: Any, y: Any, base: Any) -> tuple | None:
        above, below = field.at(x, y), field.at(x, base)
        return None if above is None or below is None else (*above, below[1])


@dataclass(frozen=True)
class _Bars(Layer):
    #: Each datum's x, its y, the base its length is measured from and what it is filled with.
    data: tuple
    width: float | None
    corner_radius: float
    shape_rendering: str = "auto"

    def _across(self, x: Scale | None, y: Scale | None) -> bool:
        """Whether the bars run across: the names are the y, and the x their lengths."""
        if isinstance(x, Band) or isinstance(y, Band):
            return not isinstance(x, Band)
        return bool(self.data) and isinstance(self.data[0][1], str) and not isinstance(self.data[0][0], str)

    def names(self, of, x, y):
        return of == ("y" if self._across(x, y) else "x")

    def values(self, of, x, y):
        found = [datum[0 if of == "x" else 1] for datum in self.data]
        if self.names(of, x, y):
            return found
        return found + [0.0 if base is None else base for _, _, base, _ in self.data]

    def paint(self, graphics, field):
        across = self._across(field.x, field.y)
        along, length = (field.y, field.x) if across else (field.x, field.y)
        width = self._width(along, 1 if across else 0)
        foot = _based(length, None)
        graphics.no_stroke()
        for x, y, base, fill in self.data:
            place = field.at(x, y)
            start = length.center(foot if base is None else base)
            if place is None or not math.isfinite(start):
                continue
            middle, end = place[::-1] if across else place
            low, extent = min(start, end), abs(end - start)
            graphics.fill(field.paint(fill))
            side, wide = middle - width / 2, width
            if self.shape_rendering != "auto":
                side, wide = _even(along, side, width)
                low, extent = _whole(start, end)
            radius = min(self.corner_radius, wide / 2, extent / 2)
            if across:
                graphics.rect(low, side, extent, wide, radius)
            else:
                graphics.rect(side, low, wide, extent, radius)

    def _width(self, along: Scale, which: int) -> float:
        """How wide a bar is: as stated, its band, or most of the way to the nearest bar beside it."""
        if self.width is not None:
            return self.width
        if along.bandwidth:
            return along.bandwidth
        places = sorted({along.center(datum[which]) for datum in self.data if datum[which] is not None})
        return 0.9 * min((after - before for before, after in zip(places, places[1:])), default=10.0)


@dataclass(frozen=True)
class _Dots(Layer):
    #: Each datum's x, its y, its radius and what it is filled with.
    data: tuple
    stroke: Any
    stroke_width: float
    symbol: Path | None

    def values(self, of, x, y):
        return [datum[0 if of == "x" else 1] for datum in self.data]

    def paint(self, graphics, field):
        graphics.stroke(None if self.stroke is None else field.paint(self.stroke))
        graphics.stroke_width(self.stroke_width)
        for x, y, radius, fill in self.data:
            place = field.at(x, y)
            if place is None or not radius > 0:
                continue
            graphics.fill(field.paint(fill))
            if self.symbol is None:
                graphics.circle(*place, radius)
            else:
                graphics.path(self.symbol.transformed((radius, 0.0, 0.0, radius, *place)))


@dataclass(frozen=True)
class _Rules(Layer):
    x: tuple
    y: tuple
    stroke: Any
    stroke_width: float
    stroke_dasharray: tuple | None

    def values(self, of, x, y):
        return self.x if of == "x" else self.y

    def paint(self, graphics, field):
        _pen(graphics, _faded(field.color, _LINE) if self.stroke is None else field.paint(self.stroke), self.stroke_width,
             self.stroke_dasharray)
        _across_field(graphics, field, "x", self.x, self.stroke_width)
        _across_field(graphics, field, "y", self.y, self.stroke_width)


def _across_field(graphics, field: Field, of: str, values: Iterable, width: float) -> None:
    """A line across the field at each value of one scale, in the pen the graphics holds."""
    scale = field.scale(of)
    for value in values:
        place = scale.center(value)
        if not math.isfinite(place):
            continue
        place = _crisp(place, width)
        if of == "x":
            graphics.line(place, field.top, place, field.bottom)
        else:
            graphics.line(field.left, place, field.right, place)


@dataclass(frozen=True)
class _Label(Layer):
    words: str
    x: Any
    y: Any
    text_align: str
    text_baseline: str
    offset: tuple[float, float]
    color: Any
    background: Any
    padding: tuple
    type: dict

    def paint(self, graphics, field):
        place = field.at(self.x, self.y)
        if place is None:
            return
        graphics.text_style(**self.type)
        graphics.text_align(self.text_align, self.text_baseline)
        words = graphics.text_layout(self.words)
        wide, high = _extent(words, self.padding)
        # Columns have no baseline to stand on: their top is what is placed.
        baseline = 0.0 if words.vertical else self.padding[0] + words.baseline
        left = place[0] + self.offset[0] - {"left": 0.0, "center": wide / 2, "right": wide}[self.text_align]
        top = (place[1] + self.offset[1]
               - {"alphabetic": baseline, "top": 0.0, "middle": high / 2, "bottom": high}[self.text_baseline])
        if self.background is not None:
            # Its sides are on whole units, as a rule is, and the words stay in the middle of it.
            graphics.no_stroke()
            graphics.fill(field.paint(self.background))
            broad, tall = round(wide), round(high)
            left, top = round(left + (wide - broad) / 2), round(top + (high - tall) / 2)
            graphics.rect(left, top, broad, tall)
            left, top = left + (broad - wide) / 2, top + (tall - high) / 2
        _write(graphics, words, left, top, self.padding, None, field.paint(self.color))


def _coordinates(data: Any, x: Channel | None, y: Channel | None, base: Any) -> tuple:
    return tuple((along, value, _each(base, record)) for along, value, record in _pairs(data, x, y))


def _curve(name: str) -> str:
    if name not in _CURVES:
        raise ValueError(f"{name!r} is not a curve: use {', '.join(_CURVES[:-1])} or {_CURVES[-1]}")
    return name


def _rendering(name: str) -> str:
    if name not in ("auto", "crisp-edges"):
        raise ValueError(f"'shape_rendering' is 'auto' or 'crisp-edges', not {name!r}")
    return name


def _sized(name: str, value: float) -> float:
    """How wide, round or far across a mark is: a number of 0 or more."""
    return number(name, value, "a number of 0 or more", least=0.0)


def _radius(value: Any) -> float | None:
    """A dot's radius as its record has it, ``None`` where there is none, or no number to draw one by."""
    return None if value is None or isinstance(value, Real) and not math.isfinite(value) else _sized("radius", value)


def _dashes(pattern: Sequence[float] | None) -> tuple | None:
    return None if pattern is None else tuple(pattern)


def line(data: Iterable | Callable, *, x: Channel | None = None, y: Channel | None = None, stroke: Any = None,
         stroke_width: float = 1.5, stroke_dasharray: Sequence[float] | None = None, curve: Curve = "linear",
         samples: int = 240, shape_rendering: ShapeRendering = "auto") -> Layer:
    """A line through data in the order it is given, or along a function of x.

    ``shape_rendering="crisp-edges"`` moves what is level in it, and the
    rises of one that goes in steps, by less than a unit onto whole ones.
    A function is read once for as long as the x scale is the same, so one
    that comes to answer otherwise is given as another function.
    """
    given = callable(data)
    return _Line(None if given else _coordinates(data, x, y, None), data if given else None,
                 count("samples", samples, least=1), _curve(curve), None, stroke, _sized("stroke_width", stroke_width), _dashes(stroke_dasharray),
                 _rendering(shape_rendering))


def area(data: Iterable | Callable, *, x: Channel | None = None, y: Channel | None = None, base: Any = None,
         fill: Any = None, curve: Curve = "linear", samples: int = 240) -> Layer:
    """The room between data, or a function of x, and a base under it.

    ``base`` is a value of y, or a function of the record, or of x, that
    answers one, which is a band between two lines. With none it is 0, or
    the end of the y domain nearest 0.
    """
    given = callable(data)
    return _Area(None if given else _coordinates(data, x, y, base), data if given else None,
                 count("samples", samples, least=1), _curve(curve), base if given else None, fill)


def bars(data: Iterable, *, x: Channel | None = None, y: Channel | None = None, base: Any = None, fill: Any = None,
         width: float | None = None, corner_radius: float = 0.0, shape_rendering: ShapeRendering = "auto") -> Layer:
    """A bar for each datum, from a base to its value.

    Bars stand on x and rise along y, or run across where the y is the
    scale of names. Each is as wide as its band, or ``width`` units.
    ``base`` is a value, or a function of the record that answers one,
    which stacks one layer of bars on another. ``fill`` is a paint, or a
    function of the record that answers one. With
    ``shape_rendering="crisp-edges"`` every edge is on a whole unit and the
    bars are all of one width, the least of them a unit long.
    """
    return _Bars(tuple((along, value, _each(base, record), _each(fill, record))
                       for along, value, record in _pairs(data, x, y)), None if width is None else _sized("width", width),
                 _sized("corner_radius", corner_radius), _rendering(shape_rendering))


def dots(data: Iterable, *, x: Channel | None = None, y: Channel | None = None, radius: float | Channel = 3.0,
         fill: Any = None, stroke: Any = None, stroke_width: float = 1.5, symbol: Path | None = None) -> Layer:
    """A dot at each datum.

    ``radius`` is a number of units or what is read from the record, and
    ``fill`` a paint or a function of the record that answers one; a
    :func:`~sigil.scales.power` scale of exponent 0.5 makes a dot's area
    stand for a value. ``symbol`` is a path drawn in place of the circle,
    made round the origin with a radius of 1, as :mod:`sigil.shapes` makes
    its shapes.
    """
    every = _sized("radius", radius) if isinstance(radius, (Real, type(None))) else None
    # A dot with no radius has no place, so it is left out as one with no value is.
    read = [(along, value, _radius(_read(radius, record, 0)) if every is None else every, record)
            for along, value, record in _pairs(data, x, y)]
    return _Dots(tuple((along, None if across is None else value, across or 0.0, _each(fill, record))
                       for along, value, across, record in read), stroke, _sized("stroke_width", stroke_width), symbol)


def rules(*, x: Any = (), y: Any = (), stroke: Any = None, stroke_width: float = 1.0,
          stroke_dasharray: Sequence[float] | None = None) -> Layer:
    """A line across the plot at each value stated of x or of y, for the data to be read against."""
    def listed(values: Any) -> tuple:
        return tuple(values) if isinstance(values, Iterable) and not isinstance(values, str) else (values,)

    return _Rules(listed(x), listed(y), stroke, _sized("stroke_width", stroke_width), _dashes(stroke_dasharray))


def label(text: str | float, x: Any, y: Any, *, text_align: str = "center", text_baseline: str = "middle",
          offset: tuple[float, float] = (0.0, 0.0), color: Any = None, background: Any = None, padding: Padding = 0.0,
          **type: Any) -> Layer:
    """Words at a value of x and of y.

    ``text_align`` and ``text_baseline`` are the point of the words that
    stands there, as ``Graphics.text_align`` takes them, ``offset`` moves
    them by units, and ``type`` is any of the text style, such as
    ``font_size=14``, where the words are not set in the plot's own.
    ``background`` is laid behind the words, which hides what is drawn there
    before them, and ``padding`` the room it has round them; it is the
    padded box whose side or corner is placed, its edges on whole units.
    """
    return _Label(_words("label", text), _held("label", x), _held("label", y), text_align, text_baseline, tuple(offset), color, background,
                  _padding(padding), type)


# The sides of the field an axis stands on, by what it measures, the first where none is stated.
_SIDES = {"x": ("bottom", "top"), "y": ("left", "right")}

# How many units of an axis there are to one tick, where no count is stated: words lie across, so they need more there.
_SPACING = {"x": 80.0, "y": 35.0}


@dataclass(frozen=True)
class _Axis(Layer):
    of: str
    anchor: str
    at: Any
    ticks: int | tuple | None
    tick_format: Format | None
    tick_size: float
    tick_padding: float
    line: bool
    grid: bool
    flush: bool
    label: str | None
    margin: float | None
    stroke: Any
    color: Any
    background: Any
    padding: tuple
    offset: float
    text_align: str | None

    def values(self, of, x, y):
        return self.ticks if of == self.of and isinstance(self.ticks, tuple) else ()

    def marked(self, scale: Scale, length: float, set_text) -> list[tuple[Any, str]]:
        """Each tick with the words for it, on an axis ``length`` long.

        Where neither how many nor which is stated, there are as many as
        stand clear of one another.
        """
        if isinstance(self.ticks, tuple):
            write = scale.tick_format(self.ticks, self.tick_format)
            return [(tick, write(tick)) for tick in self.ticks]
        if self.ticks is not None:
            return self._counted(scale, self.ticks)
        count = len(scale.domain) if isinstance(scale, Band) else int(length / _SPACING[self.of])
        across = scale.replace(range=(0.0, length))
        while True:
            marked = self._counted(scale, max(1, count))
            if count <= 1 or self._clear(marked, across, set_text):
                return marked
            count = math.ceil(count / 2) if isinstance(scale, Band) else count - 1

    def _counted(self, scale: Scale, count: int) -> list[tuple[Any, str]]:
        write = scale.tick_format(count, self.tick_format)
        return [(tick, write(tick)) for tick in scale.ticks(count)]

    def _clear(self, marked: list[tuple[Any, str]], across: Scale, set_text) -> bool:
        """Whether no tick's words run into the next one's."""
        length = max(across.range)
        sizes = [(tick, _extent(set_text(words), self.padding)) for tick, words in marked if words]
        long = [high if self.of == "y" else wide + 4.0 for _, (wide, high) in sizes]
        placed = [(self._middle(across.center(tick), size[self.of == "y"], 0.0, length), size) for tick, size in sizes]
        return all(abs(after[0] - before[0]) >= (one + other) / 2
                   for before, after, one, other in zip(placed, placed[1:], long, long[1:]))

    def _middle(self, place: float, long: float, start: float, end: float) -> float:
        """Where the middle of a tick's words stands: on the tick, or within the ends of the axis where it is flush."""
        return min(max(place, start + long / 2), end - long / 2) if self.flush and start - 0.5 <= place <= end + 0.5 else place

    def margins(self, x, y, width, height, set_text):
        """Its ticks and words on the side it stands on, and what overhangs its ends."""
        upright = self.of == "y"
        scale, length = (y, height) if upright else (x, width)
        marked = self.marked(scale, length, set_text)
        words = [(tick, *_extent(set_text(written), self.padding)) for tick, written in marked if written]
        deep = max((wide if upright else high for _, wide, high in words), default=0.0)
        needed = self.tick_size + (self.tick_padding + deep if words else 0.0)
        margins = dict.fromkeys(("left", "top", "right", "bottom"), 0.0)
        # Words stand centred on their ticks, so those near an end reach past it.
        across = scale.replace(range=(0.0, length))
        first, last = ("bottom", "top") if upright else ("left", "right")
        for tick, wide, high in words:
            half, place = (high if upright else wide) / 2, across.center(tick)
            if 0 <= place <= length and not self.flush:
                margins[first] = max(margins[first], half - place)
                margins[last] = max(margins[last], half - (length - place))
        if self.label:
            named = set_text(self.label).height + self.tick_padding
            if upright:
                # It stands over the axis, clear of the words of a tick at its very top.
                margins["top"] = named + max((high for _, _, high in words), default=0.0) / 2
            else:
                needed += named
        if self.at is None:
            # Words ranged to the far side of the room end on a whole unit, as the field does.
            margins[self.anchor] = self.offset + (needed if self.text_align is None else math.ceil(needed))
        if self.margin is not None:
            margins[self.anchor] = self.margin
        return margins

    def paint(self, graphics, field):
        upright, scale = self.of == "y", field.scale(self.of)
        near, far = (field.bottom, field.top) if upright else (field.left, field.right)
        marked = self.marked(scale, abs(far - near), field.set_text)
        if self.grid:
            _pen(graphics, _faded(field.color, _RULE), 1.0, None)
            _across_field(graphics, field, self.of, [tick for tick, _ in marked], 1.0)

        # An axis is drawn as one across, its ticks reaching out from the
        # field, and each point turned over where it stands upright.
        across = field.scale("x" if upright else "y")
        side = {"left": field.left, "right": field.right, "top": field.top, "bottom": field.bottom}[self.anchor]
        out = -1.0 if self.anchor in ("left", "top") else 1.0
        stands = _crisp((side if self.at is None else across.center(self.at)) + out * self.offset, 1.0)

        def stroke(from_along, from_out, to_along, to_out):
            ends = (from_along, stands + out * from_out), (to_along, stands + out * to_out)
            graphics.line(*(each for end in ends for each in (end[::-1] if upright else end)))

        _pen(graphics, _faded(field.color, _LINE) if self.stroke is None else field.paint(self.stroke), 1.0, None)
        if self.line:
            stroke(near, 0, far, 0)
        if self.tick_size:
            for tick, _ in marked:
                place = _crisp(scale.center(tick), 1.0)
                stroke(place, 0, place, self.tick_size)

        color = _faded(field.color, _WORDS) if self.color is None else field.paint(self.color)

        def write(words, center, reach, padding, ground):
            """Writes words centred along the axis, beginning ``reach`` out from it."""
            wide, high = _extent(words, padding)
            center = self._middle(center, high if upright else wide, min(near, far), max(near, far))
            if upright:
                near_side = stands + out * reach
                # As the words nearest the axis begin there, the others are ranged with the widest of them.
                left, top = near_side - (wide if out < 0 else 0), center - high / 2
                if self.text_align is not None and self.text_align != ("left" if out > 0 else "right"):
                    left = far_side - wide if out > 0 else far_side
            else:
                left, top = center - wide / 2, stands + out * reach - (high if out < 0 else 0)
            _write(graphics, words, left, top, padding, ground, color)

        reach = self.tick_size + self.tick_padding
        ground = None if self.background is None else field.paint(self.background)
        written = [(tick, field.set_text(text)) for tick, text in marked if text]
        widest = max((_extent(words, self.padding)[0] for _, words in written), default=0.0)
        far_side = stands + out * (reach + widest) if self.at is not None else side + out * (self.offset + math.ceil(reach + widest))
        for tick, words in written:
            write(words, scale.center(tick), reach, self.padding, ground)
        if not self.label:
            return
        named, bare = field.set_text(self.label), (0.0,) * 4
        sizes = [_extent(words, self.padding) for _, words in written]
        deep = reach + max((wide if upright else high for wide, high in sizes), default=0.0)
        if upright:
            # Over the axis, from as far out as its words reach.
            half = max((high for _, high in sizes), default=0.0) / 2
            _write(graphics, named, stands - deep if out < 0 else stands + deep - named.width,
                   field.top - half - self.tick_padding - named.height, bare, None, color)
        else:
            write(named, field.right - named.width / 2, deep + self.tick_padding, bare, None)


def axis(of: Literal["x", "y"], *, anchor: Literal["bottom", "top", "left", "right"] | None = None, at: Any = None,
         ticks: int | Iterable | None = None, tick_format: Format | None = None, tick_size: float = 5.0,
         tick_padding: float = 4.0, line: bool = True, grid: bool = False, flush: bool = False, label: str | None = None,
         margin: float | None = None, stroke: Any = None, color: Any = None, background: Any = None,
         padding: Padding = 0.0, offset: float = 0.0, text_align: Literal["left", "right"] | None = None) -> Layer:
    """The axis of ``"x"`` or of ``"y"``: its line, its ticks and the words for them.

    ``anchor`` is the side of the plot it stands on, below or at the left
    unless stated, and ``at`` stands it at a value of the other scale
    instead. ``ticks`` is about how many there are, as many as the axis
    has room for unless stated, or the values to mark. ``tick_format``
    says how each is written, as :meth:`sigil.scales.Scale.tick_format`
    takes it. ``grid`` draws a line across the plot at every tick,
    ``flush`` keeps the words of a tick near an end of the axis within that
    end, so that nothing stands out past the plot there, and ``label`` says
    what the axis measures. ``offset`` stands it so many units away from the
    plot, clear of data that runs along the edge, and ``text_align`` ranges
    the words of an upright axis at that side of the room they take, where
    they otherwise begin or end beside it. ``background`` is laid behind the
    words of each tick and ``padding`` the room it has round them, so an
    axis stood over the data with ``at`` has its numbers clear of what is
    drawn before it.

    The plot leaves what is outside its field room enough for the words.
    Where they change as it runs, ``margin`` states the units an axis takes
    at its side, so the field stands still.
    """
    if of not in _SIDES:
        raise ValueError(f"an axis is of 'x' or 'y', not {of!r}")
    anchor = _SIDES[of][0] if anchor is None else anchor
    if anchor not in _SIDES[of]:
        raise ValueError(f"an axis of {of} stands at the {' or the '.join(_SIDES[of])}, not at {anchor!r}")
    if text_align not in ((None, "left", "right") if of == "y" else (None,)):
        raise ValueError(f"'text_align' is 'left' or 'right' for an axis of y, and nothing for one of x, not {text_align!r}")
    return _Axis(of, anchor, at, ticks if ticks is None or isinstance(ticks, int) else tuple(ticks), tick_format,
                 tick_size, tick_padding, line, grid, flush, label, margin, stroke, color, background, _padding(padding), offset, text_align)
