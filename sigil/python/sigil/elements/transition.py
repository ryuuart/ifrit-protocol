"""Transitions: a changed declaration that takes time to change.

An element states which of its declarations move, for how long, by which
easing and after what wait, in CSS's five properties, or in the one
shorthand that states them all::

    transition="opacity 300ms, translate_y 600ms ease-out 100ms"
    transition=0.3                      # everything, for 0.3 seconds

``transition_property`` is names, ``"all"`` or ``"none"``;
``transition_duration`` and ``transition_delay`` are seconds or CSS time;
``transition_timing_function`` is what :func:`sigil.motion.ease` reads.
A declaration with nothing between its two values, such as a
``mix_blend_mode``, changes at once; ``transition_behavior`` of
``"allow-discrete"`` has it change half way instead. Each is one value or a
list, and a shorter list is repeated for the names left over, as CSS repeats
it.

``starting_style`` is the declarations an element changes from when it is
first mounted, and ``ending_style`` those it changes to once it is no
longer described: each a dictionary of declarations, laid over what the
element otherwise states. An ``ending_style`` may state a transition too,
which is how the element changes as it leaves.
"""

from __future__ import annotations

import math
import re
from functools import lru_cache
from typing import Callable, Iterable, NamedTuple

from sigil import color as colors
from sigil import motion
from . import border
from .transform import TRANSFORM

__all__ = ["NAMES", "Plan", "READ", "Timing", "check", "expanded", "plan"]


class Timing(NamedTuple):
    """How one declaration changes: for how many seconds, by which easing, after how many, and whether with nothing between."""

    duration: float
    easing: object
    delay: float
    discrete: bool


# What a name covers besides itself.
_COVERS = {
    "transform": TRANSFORM,
    "translate": frozenset({"translate_x", "translate_y"}),
    "scale": frozenset({"scale", "scale_x", "scale_y"}),
    "skew": frozenset({"skew_x", "skew_y"}),
    "inset": frozenset({"inset", "top", "right", "bottom", "left"}),
    "flex": frozenset({"flex_grow", "flex_shrink", "flex_basis"}),
    "gap": frozenset({"gap", "row_gap", "column_gap"}),
    "margin": frozenset({"margin", *(f"margin_{side}" for side in border.SIDES)}),
    "padding": frozenset({"padding", *(f"padding_{side}" for side in border.SIDES)}),
    "outline": border.OUTLINE,
    "border": frozenset({"border_width", "border_color"}).union(
        *({f"border_{side}_color", f"border_{side}_width"} for side in border.SIDES)),
    "border_color": frozenset({"border_color", *(f"border_{side}_color" for side in border.SIDES)}),
    "border_width": frozenset({"border_width", *(f"border_{side}_width" for side in border.SIDES)}),
}


# -- reading -----------------------------------------------------------------

# What a time in CSS text begins with, and no name or easing does.
_TIME = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)m?s$", re.I)
_BEHAVIORS = ("normal", "allow-discrete")
# A comma that is not inside a function's brackets.
_COMMA = re.compile(r",(?![^(]*\))")


def _listed(value) -> list:
    """One value or several, text being several where commas part it."""
    if isinstance(value, str):
        return [part.strip() for part in _COMMA.split(value)]
    return list(value) if isinstance(value, (tuple, list)) else [value]


def _seconds(name: str, value, least: float) -> float:
    try:
        seconds = motion.seconds(value) if value.__class__ is not bool else None
    except (TypeError, ValueError):
        seconds = None
    if seconds is None or not math.isfinite(seconds) or seconds < least:
        raise ValueError(f"'{name}' takes a number of seconds or CSS time such as '300ms'"
                         f"{', zero or more' if least == 0.0 else ''}, not {value!r}")
    return seconds


def _property(name: str, value) -> tuple[str, ...]:
    listed = _listed(value)
    if not listed or not all(isinstance(each, str) and re.fullmatch(r"[a-zA-Z_][\w-]*", each) for each in listed):
        raise ValueError(f"'{name}' takes the names of declarations, such as 'opacity, translate_y', 'all' or 'none', "
                         f"not {value!r}")
    return tuple(each.replace("-", "_") for each in listed)


def _several(read: Callable) -> Callable:
    def reader(name: str, value) -> tuple:
        listed = _listed(value)
        if not listed:
            raise ValueError(f"'{name}' takes one value or more, not {value!r}")
        return tuple(read(name, each) for each in listed)
    return reader


def _easing(name: str, value):
    try:
        motion.ease(value)
    except (TypeError, ValueError) as problem:
        raise type(problem)(f"'{name}': {problem}") from None
    return value


def _behavior(name: str, value) -> str:
    if value not in _BEHAVIORS:
        raise ValueError(f"'{name}' takes one of {', '.join(_BEHAVIORS)}, not {value!r}")
    return value


#: How each of the five properties is read: into a tuple, one item for each thing listed.
READ = {
    "transition_property": _property,
    "transition_duration": _several(lambda name, value: _seconds(name, value, 0.0)),
    "transition_timing_function": _several(_easing),
    "transition_delay": _several(lambda name, value: _seconds(name, value, -math.inf)),
    "transition_behavior": _several(_behavior),
}

#: What an element states of how its declarations change.
NAMES = frozenset(READ) | {"starting_style", "ending_style"}


def _shorthand(value) -> tuple:
    """The five properties ``transition`` states, each change's own parts in any order, a duration before a delay."""
    changes = []
    for each in _listed(value):
        name, times, easing, behavior = "all", [], None, "normal"
        for part in (colors.parts(each) or _refuse(value)) if isinstance(each, str) else [each]:
            if not isinstance(part, str) or _TIME.match(part):
                times.append(part)
            elif part in motion.EASINGS or "(" in part:
                easing = part if easing is None else _refuse(value)
            elif part in _BEHAVIORS:
                behavior = part
            else:
                name = part if name == "all" else _refuse(value)
        if len(times) > 2:
            _refuse(value)
        duration, delay = (*times, 0.0, 0.0)[:2]
        changes.append((_property("transition", name)[0], _seconds("transition", duration, 0.0),
                        _easing("transition", easing or "ease"), _seconds("transition", delay, -math.inf),
                        behavior))
    if not changes:
        _refuse(value)
    return tuple(zip(*changes))


# The same of a text, which always states the same five: by the text, the last ones asked for.
_shorthand_of_text = lru_cache(maxsize=1024)(_shorthand)


def _refuse(value):
    raise ValueError(f"'transition' takes a name, a duration, an easing and a delay for each change, such as "
                     f"'opacity 300ms ease-out, translate_y 1s', not {value!r}")


def expanded(declared: dict, taking: bool = True) -> dict:
    """Declarations with ``transition`` named by the five properties it states; the same dictionary without one.

    ``None`` for it takes the five back, or says nothing where ``taking`` is false.
    """
    if "transition" not in declared:
        return declared
    stated: dict = {}
    for name, value in declared.items():
        if value is None and not taking:
            continue
        if name == "transition":
            five = ((None,) * 5 if value is None
                    else (_shorthand_of_text if value.__class__ is str else _shorthand)(value))
            for each, part in zip(READ, five):
                stated.pop(each, None)
                stated[each] = part
        else:
            stated[name] = value
    return stated


# -- what an element's come to --------------------------------------------------


class Plan:
    """The timings an element's five lists come to, looked up by a declaration's name."""

    __slots__ = ("properties", "_lists", "_found")

    def __init__(self, properties: tuple, durations: tuple, functions: tuple, delays: tuple, behaviors: tuple):
        self.properties = properties
        self._lists = (durations, functions, delays, behaviors)
        self._found: dict[str, Timing | None] = {}

    def of(self, name: str) -> Timing | None:
        """How the declaration ``name`` changes, or ``None`` when it changes at once; the last name that covers it says."""
        if name not in self._found:
            self._found[name] = self._timing(name)
        return self._found[name]

    def _timing(self, name: str) -> Timing | None:
        if name in NAMES:
            return None
        for index in reversed(range(len(self.properties))):
            stated = self.properties[index]
            if stated == "all" or stated == name or name in _COVERS.get(stated, ()):
                duration, function, delay, behavior = (listed[index % len(listed)] for listed in self._lists)
                # A change that is over when it begins is none.
                return (Timing(duration, motion.ease(function), delay, behavior == "allow-discrete")
                        if duration + delay > 0.0 else None)
        return None


@lru_cache(maxsize=1024)
def _planned(*listed: tuple) -> Plan:
    return Plan(*listed)


def plan(own: dict) -> Plan | None:
    """What an element's own declarations say of how the rest change, or ``None`` when all of them change at once."""
    durations, delays = own.get("transition_duration", (0.0,)), own.get("transition_delay", (0.0,))
    if durations == (0.0,) and delays == (0.0,):
        return None
    return _planned(own.get("transition_property", ("all",)), durations,
                    own.get("transition_timing_function", ("ease",)), delays,
                    own.get("transition_behavior", ("normal",)))


def check(properties: Iterable[str], known: Iterable[str], kind: str) -> None:
    """Refuses names of what changes that an element of ``kind`` cannot declare, whose misspelling would change nothing."""
    for name in properties:
        if name not in ("all", "none") and name not in _COVERS and name not in known:
            raise ValueError(f"'transition_property' names declarations of the element, 'all' or 'none', and a {kind} "
                             f"declares no {name!r}")
