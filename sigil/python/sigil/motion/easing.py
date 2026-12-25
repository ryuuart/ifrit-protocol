"""Easings: functions of progress that say how a move spends its time.

An easing takes progress from 0 to 1 and gives how much of the move is
made. CSS's own are here by CSS's names, as text and as calls, and go on
past 0 and 1 as CSS has them go on; the rest hold at their ends.
"""

from __future__ import annotations

import math
import re
from bisect import bisect_right
from functools import lru_cache
from typing import Callable, Literal

from .values import clamp

__all__ = ["EASINGS", "Easing", "StepPosition", "cubic_bezier", "ease", "linear", "steps"]

Easing = Callable[[float], float]
StepPosition = Literal["jump-start", "jump-end", "jump-none", "jump-both", "start", "end"]


def cubic_bezier(x1: float, y1: float, x2: float, y2: float) -> Easing:
    """CSS's ``cubic-bezier()``: the curve from (0, 0) to (1, 1) pulled toward these two points."""
    if not (0.0 <= x1 <= 1.0 and 0.0 <= x2 <= 1.0):
        raise ValueError(f"a cubic-bezier's x1 and x2 are from 0 to 1, not {x1} and {x2}")
    # Each axis as a polynomial in the curve's parameter: ((a t + b) t + c) t.
    x_c, y_c = 3.0 * x1, 3.0 * y1
    x_b, y_b = 3.0 * (x2 - x1) - x_c, 3.0 * (y2 - y1) - y_c
    x_a, y_a = 1.0 - x_c - x_b, 1.0 - y_c - y_b

    # Past either end the curve goes on along its tangent there, which is
    # toward the nearest control point that is not the end itself.
    if x1 > 0.0:
        before = y1 / x1
    elif y1 == 0.0 and x2 > 0.0:
        before = y2 / x2
    else:
        before = 1.0 if y1 == y2 == 0.0 else 0.0
    if x2 < 1.0:
        after = (y2 - 1.0) / (x2 - 1.0)
    elif y2 == 1.0 and x1 < 1.0:
        after = (y1 - 1.0) / (x1 - 1.0)
    else:
        after = 1.0 if y1 == y2 == 1.0 else 0.0

    def parameter_at(progress: float) -> float:
        guess = progress
        for _ in range(8):
            miss = ((x_a * guess + x_b) * guess + x_c) * guess - progress
            if abs(miss) < 1e-9:
                return guess
            slope = (3.0 * x_a * guess + 2.0 * x_b) * guess + x_c
            if abs(slope) < 1e-6:
                break
            guess -= miss / slope
        # Where the curve is nearly upright Newton's steps do not settle.
        # Its x only ever grows with the parameter, so halving finds it.
        low, high = 0.0, 1.0
        for _ in range(40):
            guess = (low + high) / 2.0
            if ((x_a * guess + x_b) * guess + x_c) * guess < progress:
                low = guess
            else:
                high = guess
        return guess

    def easing(progress: float) -> float:
        if progress <= 0.0:
            return before * progress
        if progress >= 1.0:
            return 1.0 + after * (progress - 1.0)
        at = parameter_at(progress)
        return ((y_a * at + y_b) * at + y_c) * at

    return easing


def steps(count: int, position: StepPosition = "jump-end") -> Easing:
    """CSS's ``steps()``: a staircase of ``count`` treads, ``position`` saying at which ends it also jumps."""
    if position not in ("jump-start", "jump-end", "jump-none", "jump-both", "start", "end"):
        raise ValueError(f"{position!r} is not where steps jump: use jump-start, jump-end, jump-none or jump-both")
    fewest = 2 if position == "jump-none" else 1
    if count != int(count) or count < fewest:
        raise ValueError(f"steps with {position} takes a whole number from {fewest} up, not {count}")
    jumps = count + {"jump-none": -1, "jump-both": 1}.get(position, 0)
    first = 1 if position in ("jump-start", "start", "jump-both") else 0

    def easing(progress: float) -> float:
        step = math.floor(progress * count) + first
        if progress >= 0.0:
            step = max(step, 0)
        if progress <= 1.0:
            step = min(step, jumps)
        return step / jumps

    return easing


def linear(*stops: float | tuple[float, ...]) -> Easing:
    """CSS's ``linear()``: straight lines through stops, each an output or ``(output, progress)``.

    ``linear(0, (0.25, 0.75), 1)`` is CSS's ``linear(0, 0.25 75%, 1)``. A
    stop may give two progresses, and holds its output between them; one
    that gives none stands evenly between its neighbours.
    """
    if not stops:
        raise ValueError("linear() needs at least one stop")
    outputs: list[float] = []
    places: list[float | None] = []
    farthest = -math.inf
    for index, stop in enumerate(stops):
        output, *given = stop if isinstance(stop, tuple) else (stop,)
        if len(given) > 2:
            raise ValueError(f"a stop is an output and at most two progresses, not {stop}")
        if not given and index == 0:
            given = [0.0]
        elif not given and index == len(stops) - 1:
            given = [1.0]
        for place in given or [None]:
            if place is not None:
                # A stop never stands before one written ahead of it.
                place = farthest = max(place, farthest)
            outputs.append(output)
            places.append(place)
    inputs: list[float] = []
    for index, place in enumerate(places):
        if place is None:
            ahead = next(later for later in range(index, len(places)) if places[later] is not None)
            place = inputs[-1] + (places[ahead] - inputs[-1]) / (ahead - index + 1)
        inputs.append(place)
    if len(inputs) == 1:
        return lambda progress: outputs[0]

    def easing(progress: float) -> float:
        after = min(max(bisect_right(inputs, progress), 1), len(inputs) - 1)
        low, high = inputs[after - 1], inputs[after]
        if low == high:
            return outputs[after] if progress >= high else outputs[after - 1]
        return outputs[after - 1] + (outputs[after] - outputs[after - 1]) * (progress - low) / (high - low)

    return easing


def _expo(progress: float) -> float:
    return 0.0 if progress <= 0.0 else 2.0 ** (10.0 * progress - 10.0)


def _back(progress: float) -> float:
    overshoot = 1.70158
    return progress * progress * ((overshoot + 1.0) * progress - overshoot)


def _elastic(progress: float) -> float:
    if progress <= 0.0 or progress >= 1.0:
        return progress
    return -(2.0 ** (10.0 * progress - 10.0)) * math.sin((10.0 * progress - 10.75) * math.tau / 3.0)


def _bounce(progress: float) -> float:
    fallen, strength = 1.0 - progress, 7.5625
    for reach, middle, floor in ((1.0, 0.0, 0.0), (2.0, 1.5, 0.75), (2.5, 2.25, 0.9375), (math.inf, 2.625, 0.984375)):
        if fallen < reach / 2.75:
            break
    return 1.0 - (strength * (fallen - middle / 2.75) ** 2 + floor)


#: Each family by the curve it leaves with; it arrives by the same curve turned round.
_FAMILIES: dict[str, Easing] = {
    "sine": lambda progress: 1.0 - math.cos(progress * math.pi / 2.0),
    "quad": lambda progress: progress**2,
    "cubic": lambda progress: progress**3,
    "quart": lambda progress: progress**4,
    "quint": lambda progress: progress**5,
    "expo": _expo,
    "circ": lambda progress: 1.0 - math.sqrt(1.0 - progress * progress),
    "back": _back,
    "elastic": _elastic,
    "bounce": _bounce,
}


def _directions(name: str, curve: Easing) -> dict[str, Easing]:
    def leaving(progress: float) -> float:
        return curve(clamp(progress))

    def arriving(progress: float) -> float:
        return 1.0 - curve(1.0 - clamp(progress))

    def both(progress: float) -> float:
        doubled = 2.0 * clamp(progress)
        return curve(doubled) / 2.0 if doubled < 1.0 else 1.0 - curve(2.0 - doubled) / 2.0

    return {f"{name}-in": leaving, f"{name}-out": arriving, f"{name}-in-out": both}


#: The easings a name selects: CSS's keywords, and ``sine``, ``quad``, ``cubic``, ``quart``, ``quint``, ``expo``,
#: ``circ``, ``back``, ``elastic`` and ``bounce``, each with ``-in``, ``-out`` and ``-in-out``.
EASINGS: dict[str, Easing] = {
    "linear": lambda progress: progress,
    "ease": cubic_bezier(0.25, 0.1, 0.25, 1.0),
    "ease-in": cubic_bezier(0.42, 0.0, 1.0, 1.0),
    "ease-out": cubic_bezier(0.0, 0.0, 0.58, 1.0),
    "ease-in-out": cubic_bezier(0.42, 0.0, 0.58, 1.0),
    "step-start": steps(1, "jump-start"),
    "step-end": steps(1, "jump-end"),
}
for _name, _curve in _FAMILIES.items():
    EASINGS.update(_directions(_name, _curve))

_NUMBER = r"[+-]?(?:\d+\.)?\d+(?:e[+-]?\d+)?|[+-]?\.\d+(?:e[+-]?\d+)?"


def _number(text: str) -> float:
    if not re.fullmatch(_NUMBER, text):
        raise ValueError(f"'{text}' is not a number")
    return float(text)


def _stop(text: str) -> tuple[float, ...]:
    """One stop of CSS's ``linear()``: a number with up to two percentages, all before it or all after."""
    words = text.split()
    numbers = [index for index, word in enumerate(words) if not word.endswith("%")]
    if len(numbers) != 1 or numbers[0] not in (0, len(words) - 1) or len(words) > 3:
        raise ValueError(f"'{text}' is not a stop: write a number and at most two percentages")
    output = _number(words.pop(numbers[0]))
    return (output, *(_number(word[:-1]) / 100.0 for word in words))


@lru_cache(maxsize=256)
def _from_css(text: str) -> Easing | None:
    """The easing a CSS function's text describes, or ``None`` when it names no function CSS has."""
    called = re.fullmatch(r"\s*(cubic-bezier|steps|linear)\((.*)\)\s*", text, re.S)
    if not called:
        return None
    name, arguments = called[1], [argument.strip() for argument in called[2].split(",")]
    try:
        if name == "linear":
            return linear(*map(_stop, arguments))
        if name == "cubic-bezier":
            if len(arguments) != 4:
                raise ValueError("it takes four numbers")
            return cubic_bezier(*map(_number, arguments))
        if len(arguments) > 2 or not re.fullmatch(r"\+?\d+", arguments[0]):
            raise ValueError("it takes a whole number and where it jumps")
        return steps(int(arguments[0]), *arguments[1:])
    except ValueError as problem:
        raise ValueError(f"'{text}' is not an easing: {problem}") from None


def ease(name_or_function: str | Easing) -> Easing:
    """The easing a name or CSS text selects, such as ``"ease-out"`` or ``"steps(4)"``, or the function itself."""
    if callable(name_or_function):
        return name_or_function
    if not isinstance(name_or_function, str):
        raise TypeError(f"an easing is a name, CSS text or a function of progress, not {name_or_function!r}")
    found = EASINGS.get(name_or_function)
    if found is None:
        # CSS reads its keywords and function names in any letter case.
        text = name_or_function.strip().lower()
        found = EASINGS.get(text) or _from_css(text)
    if found is None:
        known = ", ".join(sorted(EASINGS))
        raise ValueError(f"{name_or_function!r} is not an easing: use one of {known}, "
                         "or CSS's cubic-bezier(), steps() or linear()")
    return found
