"""Scales: a value of the data carried to the place, or the colour, that stands for it.

A scale is a value, called with a datum. Its ``domain`` is what the data
runs over and its ``range`` what that is carried to, the first of one to
the first of the other, so an axis that runs up a surface has a range
that runs down::

    height = scales.linear((0, 80), (365, 32))
    height(40)                                   # 198.5
    height.invert(198.5)                         # 40.0
    height.ticks(5)                              # [0.0, 20.0, 40.0, 60.0, 80.0]

    species = scales.band(("Staghorn", "Holly fern"), (0, 200))
    species("Holly fern"), species.bandwidth     # where its band starts, and how wide a band is

    heat = scales.linear((0, 100), ("#203040", "#efb87e"))
    heat(50)                                     # the colour half way

:func:`linear`, :func:`log`, :func:`power`, :func:`symlog` and
:func:`time` carry a value anywhere between two ends; :func:`band` and
:func:`point` deal out the range among names. Every scale answers
``ticks``, the values worth a mark on an axis, and ``tick_format``, a
function that writes one. Two scales made from the same arguments are
equal, and :meth:`Scale.restated` answers another with some of them
stated anew.
"""

from __future__ import annotations

import datetime
import math
from collections.abc import Callable, Hashable, Iterable, Sequence
from dataclasses import dataclass, replace
from typing import Any, TypeAlias

from . import _ticks, _times
from ._checked import number
from .color import mix
from .motion.values import lerp

__all__ = ["Band", "Continuous", "Format", "Linear", "Log", "Power", "Scale", "Symlog", "Time", "band", "extent",
           "linear", "log", "point", "power", "symlog", "time"]

#: How a tick is written: a function of its value, a format of Python's such as ``".0%"`` or ``"%H:%M"``, or text
#: that holds one, such as ``"{:g} cm"``.
Format: TypeAlias = Callable[[Any], str] | str


class Scale:
    """What a scale answers, whatever it is a scale of."""

    domain: tuple
    range: tuple
    #: How much of the range one value has to itself: nothing, but for a band scale.
    bandwidth: float = 0.0

    def __call__(self, value: Any) -> Any:
        """Where in the range a value of the domain stands; a band scale answers where its band starts."""
        raise NotImplementedError

    def center(self, value: Any) -> Any:
        """Where the middle of what a value has to itself stands, which is where a mark for it goes."""
        return self(value)

    def invert(self, place: float) -> Any:
        """The value of the domain that stands at a place in the range."""
        raise NotImplementedError

    def ticks(self, count: int = 10) -> list:
        """About ``count`` values worth a mark on an axis, in the order they run."""
        raise NotImplementedError

    def tick_format(self, ticks: int | Sequence = 10, format: Format | None = None) -> Callable[[Any], str]:
        """A function that writes a tick, among ``ticks``: a count that :meth:`ticks` is asked for, or the values.

        ``format`` says how each is written. With none, each scale writes its own as they are read.
        """
        if format is None:
            return self._format(ticks)
        if callable(format):
            return format
        if not isinstance(format, str):
            raise TypeError(f"'format' takes a function of a tick or text such as '.0%' or '{{:g}} cm', not {format!r}")
        return format.format if "{" in format else lambda value: value.__format__(format)

    def _format(self, ticks: int | Sequence) -> Callable[[Any], str]:
        raise NotImplementedError

    def restated(self, **stated: Any) -> "Scale":
        """This scale with some of what it was made with stated anew, such as its ``range``."""
        return replace(self, **stated)


@dataclass(frozen=True)
class Continuous(Scale):
    """A scale from one end of its domain to the other, by whatever measure its class spaces values.

    ``clamp`` holds a value past an end of the domain at that end; without
    it the scale goes on past both. A domain whose ends are one value
    stands at the middle of the range.
    """

    domain: tuple = (0.0, 1.0)
    range: tuple = (0.0, 1.0)
    clamp: bool = False


    def __post_init__(self) -> None:
        for name in ("domain", "range"):
            ends = getattr(self, name)
            if isinstance(ends, str) or not hasattr(ends, "__len__") or len(ends) != 2:
                raise TypeError(f"'{name}' takes two ends, such as (0, 100), not {ends!r}")
        first, last = (self._read("domain", end) for end in self.domain)
        start, stop = self.range
        # Two ends that are numbers are carried to without asking what is between them.
        plain = not any(isinstance(end, (str, bytes)) or hasattr(end, "__len__") for end in (start, stop))
        if plain:
            start, stop = number("range", start), number("range", stop)
        self._keep(domain=(first, last), range=(start, stop), _plain=plain)
        low = self._measure(first)
        self._keep(_low=low, _across=self._measure(last) - low)

    @staticmethod
    def _read(name: str, end: Any) -> Any:
        """An end of the domain: any finite number, however large, since data is no length."""
        try:
            value = math.nan if isinstance(end, (str, bytes, bool)) else float(end)
        except (TypeError, ValueError, OverflowError):
            value = math.nan
        if not math.isfinite(value):
            raise TypeError(f"'{name}' takes two finite numbers, and {end!r} is not one")
        return value

    def _keep(self, **worked_out: Any) -> None:
        for name, value in worked_out.items():
            object.__setattr__(self, name, value)

    def _measure(self, value: Any) -> Any:
        """How far along a value is, by the measure that spaces values evenly in the range."""
        return value

    def _measured(self, along: Any) -> Any:
        """The value that is so far along."""
        return along

    def position(self, value: Any) -> Any:
        """How far through the domain a value stands, from 0 at its start to 1 at its end."""
        along = self._measure(value) - self._low
        share = along / self._across if self._across else along * 0.0 + 0.5
        return _held(share) if self.clamp else share

    def __call__(self, value: Any) -> Any:
        share = self.position(value)
        start, stop = self.range
        if self._plain:
            return start + (stop - start) * share
        if isinstance(start, str) or isinstance(stop, str):
            # A colour past either end is that end's: there is none further on.
            return mix(start, stop, _held(share))
        return lerp(start, stop, share)

    def invert(self, place: float) -> Any:
        if not self._plain:
            raise TypeError(f"only a range of two numbers is inverted, not {self.range!r}")
        start, stop = self.range
        share = (place - start) / (stop - start) if stop != start else 0.5
        return self._measured(self._low + self._across * (_held(share) if self.clamp else share))

    def ticks(self, count: int = 10) -> list:
        return _ticks.ticks(*self.domain, count)

    def nice(self, count: int = 10) -> "Continuous":
        """This scale with its domain rounded outward, so that it begins and ends on one of about ``count`` ticks."""
        return replace(self, domain=_ticks.nice(*self.domain, count))

    def _format(self, ticks: int | Sequence) -> Callable[[Any], str]:
        return _ticks.written(self.ticks(ticks) if isinstance(ticks, int) else ticks)


class Linear(Continuous):
    """Equal steps of the value are equal steps of the range."""


@dataclass(frozen=True)
class Power(Continuous):
    """The range follows the value raised to ``exponent``, a value below nought as its opposite is."""

    exponent: float = 1.0

    def __post_init__(self) -> None:
        if number("exponent", self.exponent) == 0:
            raise ValueError("'exponent' is any number but 0, which would stand every value at one place")
        super().__post_init__()

    def _measure(self, value: Any) -> Any:
        return _signed(value, abs(value) ** self.exponent)

    def _measured(self, along: Any) -> Any:
        return _signed(along, abs(along) ** (1 / self.exponent))


@dataclass(frozen=True)
class Log(Continuous):
    """Multiplying the value by one number is always one step of the range.

    The domain lies wholly above nought or wholly below it. A value on the
    other side of nought, or at it, has no place, and is answered with a
    number that is none, ``math.nan``.
    """

    domain: tuple = (1.0, 10.0)
    base: float = 10.0

    def __post_init__(self) -> None:
        if number("base", self.base) <= 1:
            raise ValueError(f"'base' is above 1, not {self.base!r}")
        self._keep(_sign=-1.0 if self._read("domain", self.domain[0]) < 0 else 1.0)
        super().__post_init__()
        if not math.isfinite(self._across) or not math.isfinite(self._low):
            raise ValueError(f"the domain of a log scale lies on one side of 0 and does not touch it, "
                             f"which {self.domain!r} does")

    def _measure(self, value: Any) -> Any:
        value = value * self._sign
        if hasattr(value, "dtype") and getattr(value, "ndim", 0):
            import numpy
            return numpy.log(numpy.where(value > 0, value, numpy.nan))
        return math.log(value) if value > 0 else math.nan

    def _measured(self, along: Any) -> Any:
        return self._sign * math.e ** along

    def _powers(self) -> tuple[float, float]:
        """Between which powers of the base the domain runs, the lower first and as far as each goes."""
        # Near a whole power is that power, which a logarithm may miss by its last digit.
        ends = [math.log(abs(end), self.base) for end in self.domain]
        return tuple(sorted(round(end) if abs(end - round(end)) < 1e-9 else end for end in ends))

    def ticks(self, count: int = 10) -> list:
        """Powers of the base where the domain runs over ``count`` of them or more, and otherwise their multiples too.

        A domain too short to hold many multiples has round numbers between its ends.
        """
        lower, upper = self._powers()
        low, high = sorted(abs(end) for end in self.domain)
        if count <= 0:
            return []
        if self.base % 1 or upper - lower >= count:
            found = [self.base ** each for each in _ticks.ticks(lower, upper, min(upper - lower, count))]
        else:
            found = [many * self.base ** power if power >= 0 else many / self.base ** -power
                     for power in range(math.floor(lower), math.ceil(upper) + 1)
                     for many in range(1, int(self.base))]
            found = [each for each in found if low * (1 - 1e-12) <= each <= high * (1 + 1e-12)]
            if len(found) * 2 < count:
                found = _ticks.ticks(low, high, count)
        found = [each * self._sign for each in found]
        return sorted(found, reverse=self.domain[1] < self.domain[0])

    def nice(self, count: int = 10) -> "Log":
        """This scale with its domain rounded outward to whole powers of the base."""
        lower, upper = self._powers()
        ends = (self._sign * self.base ** math.floor(lower), self._sign * self.base ** math.ceil(upper))
        return replace(self, domain=tuple(sorted(ends, reverse=self.domain[1] < self.domain[0])))

    def _format(self, ticks: int | Sequence) -> Callable[[Any], str]:
        """Each tick with the digits it needs; where there are more than were asked for, only the lower multiples."""
        found = self.ticks(ticks) if isinstance(ticks, int) else ticks

        def write(value: float) -> str:
            return _ticks.written(found, _ticks.decimals((value,)))(value)

        if not isinstance(ticks, int):
            return write
        most = max(1.0, self.base * ticks / max(1, len(found)))

        def write_some(value: float) -> str:
            power = math.floor(math.log(abs(value), self.base) + 1e-9)
            return write(value) if abs(value) / self.base ** power <= most + 1e-9 else ""

        return write_some


@dataclass(frozen=True)
class Symlog(Continuous):
    """Logarithmic on both sides of nought and even within about ``constant`` of it, for data of both signs."""

    constant: float = 1.0

    def __post_init__(self) -> None:
        if number("constant", self.constant) <= 0:
            raise ValueError(f"'constant' is above 0, not {self.constant!r}")
        super().__post_init__()

    def _measure(self, value: Any) -> Any:
        if hasattr(value, "dtype") and getattr(value, "ndim", 0):
            import numpy
            return numpy.sign(value) * numpy.log1p(abs(value) / self.constant)
        return math.copysign(math.log1p(abs(value) / self.constant), value)

    def _measured(self, along: Any) -> Any:
        return _signed(along, (math.e ** abs(along) - 1.0) * self.constant)


class Time(Continuous):
    """Equal lengths of time are equal steps of the range, with ticks on the round times of a clock and a calendar.

    The domain is two moments, ``datetime`` or ``date``, or two numbers of
    seconds since something began.
    """

    @staticmethod
    def _read(name: str, end: Any) -> Any:
        return _times.moment(end) if isinstance(end, datetime.date) else Continuous._read(name, end)

    def _measure(self, value: Any) -> Any:
        first = self.domain[0]
        if not isinstance(first, datetime.datetime):
            return value
        return (_times.moment(value) - first).total_seconds()

    def _measured(self, along: Any) -> Any:
        first = self.domain[0]
        return first + datetime.timedelta(seconds=along) if isinstance(first, datetime.datetime) else along

    def ticks(self, count: int = 10) -> list:
        return _times.ticks(*self.domain, count)

    def nice(self, count: int = 10) -> "Time":
        """This scale with its domain rounded outward to the round times its ticks stand on."""
        return replace(self, domain=_times.nice(*self.domain, count))

    def _format(self, ticks: int | Sequence) -> Callable[[Any], str]:
        write = _times.written(self.ticks(ticks) if isinstance(ticks, int) else ticks)
        return lambda value: write(_times.moment(value))


@dataclass(frozen=True)
class Band(Scale):
    """The range dealt out evenly among the names of the domain, each with a band of it to itself.

    ``padding_inner`` is the gap between two bands and ``padding_outer``
    the gap before the first and after the last, both as shares of a
    step, and ``align`` is how much of what is left over stands before the
    first. With a ``padding_inner`` of 1 a band has no width and is a point.
    """

    domain: tuple = ()
    range: tuple = (0.0, 1.0)
    padding_inner: float = 0.0
    padding_outer: float = 0.0
    align: float = 0.5

    def __post_init__(self) -> None:
        # A name given twice has one band.
        domain = tuple(dict.fromkeys(self.domain))
        if len(self.range) != 2:
            raise TypeError(f"'range' takes two ends, such as (0, 100), not {self.range!r}")
        first, last = (number("range", end) for end in self.range)
        inner, outer = number("padding_inner", self.padding_inner), number("padding_outer", self.padding_outer)
        if not 0 <= inner <= 1:
            raise ValueError(f"'padding_inner' is a share of a step, from 0 to 1, not {self.padding_inner!r}")
        start, stop = min(first, last), max(first, last)
        step = (stop - start) / max(1.0, len(domain) - inner + outer * 2)
        start += (stop - start - step * (len(domain) - inner)) * number("align", self.align)
        places = [start + step * index for index in range(len(domain))]
        for name, value in {
            "domain": domain, "range": (first, last), "step": step, "bandwidth": step * (1 - inner),
            "_places": dict(zip(domain, places[::-1] if last < first else places)),
        }.items():
            object.__setattr__(self, name, value)

    def __call__(self, value: Hashable) -> float:
        try:
            return self._places[value]
        except (KeyError, TypeError):
            raise ValueError(f"{value!r} is not among the {len(self.domain)} names of the domain") from None

    def __contains__(self, value: object) -> bool:
        return value in self._places

    def center(self, value: Hashable) -> float:
        return self(value) + self.bandwidth / 2

    def invert(self, place: float) -> Any:
        """The name whose band is nearest a place, or ``None`` where there are no names."""
        return min(self.domain, key=lambda name: abs(self.center(name) - place), default=None)

    def ticks(self, count: int | None = None) -> list:
        """Every name, or one every so many where there are more than ``count``."""
        if count is not None and count <= 0:
            return []
        every = 1 if count is None else max(1, math.ceil(len(self.domain) / count))
        return list(self.domain[::every])

    def _format(self, ticks: int | Sequence) -> Callable[[Any], str]:
        return str


def _held(share: Any) -> Any:
    """A share held between 0 and 1, each of an array's."""
    if hasattr(share, "clip"):
        return share.clip(0.0, 1.0)
    return min(max(share, 0.0), 1.0)


def _signed(value: Any, size: Any) -> Any:
    """``size`` with the sign ``value`` has."""
    if hasattr(value, "dtype") and getattr(value, "ndim", 0):
        import numpy
        return numpy.copysign(size, value)
    return math.copysign(size, value)


def _made(scale: Continuous, nice: bool | int) -> Any:
    return scale if nice is False else scale.nice() if nice is True else scale.nice(nice)


def linear(domain: Sequence = (0, 1), range: Sequence = (0, 1), *, nice: bool | int = False,
           clamp: bool = False) -> Linear:
    """A scale along which equal steps of the value are equal steps of the range.

    ``nice`` rounds the domain outward to a tick, of about ten or of as
    many as it says, and ``clamp`` holds a value past an end at that end.
    A range is two numbers, two colours, or two of anything
    :func:`sigil.motion.lerp` finds the way between, such as two places.
    """
    return _made(Linear(tuple(domain), tuple(range), clamp), nice)


def power(domain: Sequence = (0, 1), range: Sequence = (0, 1), *, exponent: float = 2, nice: bool | int = False,
          clamp: bool = False) -> Power:
    """A scale whose range follows the value raised to ``exponent``.

    An exponent of 0.5, the square root, is the scale of a circle's
    radius whose area stands for the value.
    """
    return _made(Power(tuple(domain), tuple(range), clamp, exponent), nice)


def log(domain: Sequence = (1, 10), range: Sequence = (0, 1), *, base: float = 10, nice: bool | int = False,
        clamp: bool = False) -> Log:
    """A scale along which multiplying the value by one number is always one step of the range.

    The domain does not reach 0. ``nice`` rounds it outward to powers of ``base``.
    """
    return _made(Log(tuple(domain), tuple(range), clamp, base), nice)


def symlog(domain: Sequence = (0, 1), range: Sequence = (0, 1), *, constant: float = 1, nice: bool | int = False,
           clamp: bool = False) -> Symlog:
    """A scale that is logarithmic on both sides of 0 and passes through it, even within about ``constant`` of it."""
    return _made(Symlog(tuple(domain), tuple(range), clamp, constant), nice)


def time(domain: Sequence, range: Sequence = (0, 1), *, nice: bool | int = False, clamp: bool = False) -> Time:
    """A scale of moments, ``datetime`` or ``date``, or of seconds since something began.

    Its ticks stand on the round times of a clock and a calendar.
    """
    return _made(Time(tuple(domain), tuple(range), clamp), nice)


def band(domain: Iterable[Hashable], range: Sequence = (0, 1), *, padding: float = 0.1,
         padding_inner: float | None = None, padding_outer: float | None = None, align: float = 0.5) -> Band:
    """A scale that gives each name of its domain a band of the range: where it starts, ``bandwidth`` wide.

    ``padding`` is the gap between two bands and at both ends, as a share
    of the step from one band to the next; ``padding_inner`` and
    ``padding_outer`` state the two apart.
    """
    return Band(tuple(domain), tuple(range), padding if padding_inner is None else padding_inner,
                padding if padding_outer is None else padding_outer, align)


def point(domain: Iterable[Hashable], range: Sequence = (0, 1), *, padding: float = 0.5,
          align: float = 0.5) -> Band:
    """A scale that stands each name of its domain at a point, evenly along the range.

    ``padding`` is the room before the first and after the last, as a
    share of the step between two; with 0 they stand at the range's ends.
    """
    return Band(tuple(domain), tuple(range), 1.0, padding, align)


def extent(values: Iterable) -> tuple:
    """The least and the greatest of some values, for a domain, leaving out ``None`` and what is not a number."""
    found = [value for value in values if value is not None and value == value]
    if not found:
        raise ValueError("there is no value to take an extent of")
    return (min(found), max(found))
