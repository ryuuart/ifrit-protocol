"""Round times along an axis: on the second, the quarter hour, the day, the month, and how each is written.

A time is a moment, a ``datetime``, or a number of seconds since
something began. Moments are read as a clock on the wall shows them.
"""

from __future__ import annotations

import datetime
import math
from bisect import bisect_right
from collections.abc import Callable, Sequence
from typing import TypeAlias

from . import _ticks

__all__ = ["Time", "moment", "nice", "ticks", "written"]

Time: TypeAlias = datetime.datetime | float

_MINUTE, _HOUR, _DAY = 60, 3600, 86400
_MONTH, _YEAR = 30 * _DAY, 365 * _DAY

# The steps a clock and a calendar are read by, each with about how many seconds it is.
_STEPS = [
    *(("second", many, many) for many in (1, 5, 15, 30)),
    *(("second", many * _MINUTE, many * _MINUTE) for many in (1, 5, 15, 30)),
    *(("second", many * _HOUR, many * _HOUR) for many in (1, 3, 6, 12)),
    ("day", 1, _DAY), ("day", 2, 2 * _DAY), ("week", 1, 7 * _DAY),
    ("month", 1, _MONTH), ("month", 3, 3 * _MONTH), ("year", 1, _YEAR),
]
_LENGTHS = [length for _, _, length in _STEPS]


def moment(value: object) -> Time:
    """A moment, or a number of seconds; a day is its midnight."""
    if isinstance(value, datetime.datetime):
        return value
    if isinstance(value, datetime.date):
        return datetime.datetime(value.year, value.month, value.day)
    return float(value)


def _between(start: Time, stop: Time) -> float:
    span = stop - start
    return span.total_seconds() if isinstance(span, datetime.timedelta) else span


def _chosen(start: Time, stop: Time, count: float) -> tuple[str, float]:
    """The unit and how many of it a step is, for about ``count`` steps between two times."""
    seconds = _between(start, stop) / count
    clock = not isinstance(start, datetime.datetime)
    after = bisect_right(_LENGTHS, seconds)
    if after == 0:
        return ("fraction", seconds)
    if clock and seconds >= _DAY:
        return ("days", seconds / _DAY)
    if after == len(_STEPS):
        years = _ticks.ticks(0, _between(start, stop) / _YEAR, count)
        return ("year", max(1, round(years[1] - years[0])) if len(years) > 1 else 1)
    # The nearer of the two steps the length lies between, as ratios go.
    nearer = after - 1 if seconds / _LENGTHS[after - 1] < _LENGTHS[after] / seconds else after
    return _STEPS[nearer][:2]


def _floor(time: Time, unit: str, many: int) -> Time:
    """The last time on the step that is not after ``time``."""
    if not isinstance(time, datetime.datetime):
        length = many if unit == "second" else many * _DAY
        return math.floor(time / length) * float(length)
    midnight = time.replace(hour=0, minute=0, second=0, microsecond=0)
    if unit == "second":
        return midnight + datetime.timedelta(seconds=(time - midnight).total_seconds() // many * many)
    if unit == "day":
        return midnight - datetime.timedelta(days=(time.day - 1) % many)
    if unit == "week":
        return midnight - datetime.timedelta(days=time.weekday())
    if unit == "month":
        return midnight.replace(month=(time.month - 1) // many * many + 1, day=1)
    return midnight.replace(year=max(1, time.year // many * many), month=1, day=1)


def _next(time: Time, unit: str, many: int) -> Time:
    """The time a step after one that is on the step."""
    if not isinstance(time, datetime.datetime):
        return time + (many if unit == "second" else many * _DAY)
    if unit == "second":
        return time + datetime.timedelta(seconds=many)
    if unit == "day":
        after = time + datetime.timedelta(days=many)
        # Each month counts its days from the first.
        return after if after.month == time.month else after.replace(day=1)
    if unit == "week":
        return time + datetime.timedelta(days=7)
    if unit == "month":
        months = time.month - 1 + many
        return time.replace(year=time.year + months // 12, month=months % 12 + 1)
    return time.replace(year=max(time.year + many - time.year % many, 1))


def ticks(start: Time, stop: Time, count: float) -> list[Time]:
    """About ``count`` round times between two, in the order they run."""
    if count <= 0:
        return []
    if start == stop:
        return [start]
    if stop < start:
        return ticks(stop, start, count)[::-1]
    unit, many = _chosen(start, stop, count)
    if unit in ("fraction", "days"):
        length = 1 if unit == "fraction" else _DAY
        if isinstance(start, datetime.datetime):
            second = start.replace(microsecond=0)
            return [second + datetime.timedelta(seconds=each)
                    for each in _ticks.ticks(_between(second, start), _between(second, stop), count)]
        return [each * length for each in _ticks.ticks(start / length, stop / length, count)]
    found, time = [], _floor(start, unit, many)
    while time <= stop:
        if time >= start:
            found.append(time)
        time = _next(time, unit, many)
    return found


def nice(start: Time, stop: Time, count: float) -> tuple[Time, Time]:
    """Two times moved apart to the round times nearest outside them."""
    if start == stop or count <= 0:
        return (start, stop)
    if stop < start:
        return nice(stop, start, count)[::-1]
    unit, many = _chosen(start, stop, count)
    if unit in ("fraction", "days"):
        if isinstance(start, datetime.datetime):
            return (start, stop)
        length = 1 if unit == "fraction" else _DAY
        low, high = _ticks.nice(start / length, stop / length, count)
        return (low * length, high * length)
    low, high = _floor(start, unit, many), _floor(stop, unit, many)
    return (low, high if high == stop else _next(high, unit, many))


def written(times: Sequence[Time]) -> Callable[[Time], str]:
    """A function that writes a time as an axis along ``times`` does.

    A moment is written as the part of it that is new there: the year on
    the first of January, the month on its first, the day at midnight, and
    the hour and minute or the seconds between. A number of seconds is
    written as a stopwatch shows it, ``1:30``.
    """
    places = _ticks.decimals(time for time in times if not isinstance(time, datetime.datetime))

    def write(time: Time) -> str:
        if not isinstance(time, datetime.datetime):
            return _stopwatch(time, places)
        if time.microsecond:
            return time.strftime(".%f").rstrip("0")
        if time.second:
            return time.strftime(":%S")
        if time.hour or time.minute:
            return time.strftime("%H:%M")
        if time.day > 1:
            return time.strftime("%b %d" if time.weekday() == 0 else "%a %d")
        return time.strftime("%B" if time.month > 1 else "%Y")

    return write


def _stopwatch(seconds: float, places: int) -> str:
    sign = "\N{MINUS SIGN}" if seconds < 0 else ""
    whole, seconds = divmod(round(abs(seconds), places), _MINUTE)
    hours, minutes = divmod(int(whole), 60)
    width = 2 + (places + 1 if places else 0)
    clock = f"{seconds:0{width}.{places}f}"
    return f"{sign}{hours}:{minutes:02d}:{clock}" if hours else f"{sign}{minutes}:{clock}"
