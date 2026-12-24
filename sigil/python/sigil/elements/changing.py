"""What a mounted element shows while its declarations change.

A declaration that is stated otherwise, and that
:mod:`sigil.elements.transition` gives a time, is held at the value shown
until the tree is told the time of the frame, and changes from there. The
rules are CSS's: a change stated half way starts from the value it has
come to, one turned back takes as long to return as it had taken, and a
declaration with nothing between its two values changes at once.
"""

from __future__ import annotations

import dataclasses
from typing import NamedTuple
from weakref import WeakKeyDictionary

from .between import mixing
from .clean import same
from .covering import SIDES
from .style import INHERITED
from .transition import Plan, Timing

__all__ = ["Changing", "Values"]

# The settings of one side, each with the one that states every side's length and which of its parts it is.
_ONE_SIDE = {side: (every, index) for every in ("padding", "margin", "inset", "gap")
             for index, side in enumerate(SIDES[every])}


def _side(every: str | None, index: int) -> str | None:
    """One side's part of CSS text that states one to four lengths, or ``None`` where it is no such text."""
    parts = every.split() if isinstance(every, str) and "(" not in every else ()
    if not parts:
        return None
    # The left is the right's where it is not said, and every other the first's, or that of the side across from it.
    return parts[index] if index < len(parts) else parts[index - 2] if index - 2 in range(len(parts)) else parts[0]



class Values(NamedTuple):
    """An element's declarations in their three groups: the type and ink in force, its own paint, and its layout's settings."""

    inherited: dict
    own: dict
    settings: object

    def get(self, name: str):
        """The value of a declaration, or ``None`` where it is not stated.

        One side's that is not stated is that side of what is stated for
        every side.
        """
        if name in self.own:
            return self.own[name]
        if name in INHERITED:
            return self.inherited.get(name)
        value = getattr(self.settings, name, None)
        if value is None and name in _ONE_SIDE:
            every, index = _ONE_SIDE[name]
            return _side(getattr(self.settings, every, None), index)
        return value

    def replaced(self, values: dict) -> "Values":
        """These with some declarations at other values, ``None`` for one not stated."""
        inherited, own, settings = {}, {}, {}
        for name, value in values.items():
            (inherited if name in INHERITED else settings if name in _settings(self.settings) else own)[name] = value
        return Values(_over(self.inherited, inherited), _over(self.own, own),
                      type(self.settings)(**{**_settings(self.settings), **settings}) if settings else self.settings)

    def differing(self, other: "Values") -> set[str]:
        """The names of the declarations two hold otherwise."""
        names = set()
        for one, another in ((self.inherited, other.inherited), (self.own, other.own),
                             (self.settings, other.settings)):
            if one is not another:
                if one is self.settings:
                    one, another = _settings(one), _settings(another)
                names.update(name for name in one.keys() | another.keys() if not same(one.get(name), another.get(name)))
        return names


# The names an object of each class of settings is made from, which are asked for in every frame a setting moves in.
_NAMES: WeakKeyDictionary[type, tuple[str, ...]] = WeakKeyDictionary()


def _settings(settings) -> dict:
    """What a layout's settings object says, under the names it is made from."""
    if settings is None:
        return {}
    names = _NAMES.get(type(settings))
    if names is None:
        names = _NAMES[type(settings)] = tuple(field.name for field in dataclasses.fields(settings) if field.init)
    return {name: getattr(settings, name) for name in names}


def _over(under: dict, values: dict) -> dict:
    if not values:
        return under
    return {name: value for name, value in {**under, **values}.items() if value is not None or name not in values}


class _Run:
    """One declaration on its way from one value to another."""

    __slots__ = ("start", "end", "mixed", "begins", "duration", "easing", "turned", "share")

    def __init__(self, start, end, mixed, timing: Timing, now: float, turned, share: float = 1.0):
        self.start, self.end, self.mixed = start, end, mixed
        self.begins = now + (timing.delay if timing.delay >= 0.0 else timing.delay * share)
        self.duration, self.easing = timing.duration * share, timing.easing
        # The value a change back would be to, and the share of a whole
        # change this one is: one turned back half way takes half as long.
        self.turned, self.share = turned, share

    def eased(self, now: float) -> float:
        if now >= self.begins + self.duration:
            return 1.0
        return self.easing(max(0.0, (now - self.begins) / self.duration))

    def at(self, now: float):
        return self.start if now < self.begins else self.end if now >= self.begins + self.duration \
            else self.mixed(self.eased(now))


def _discrete(name: str, start, end):
    """One value and then the other, the change half way; an element is displayed for as long as either value has it so."""
    if name == "display" and "none" in (start, end):
        return lambda amount: end if start == "none" else start
    return lambda amount: start if amount < 0.5 else end


class Changing:
    """What one mounted element shows while its declarations change.

    ``target`` is what the element states, as :class:`Values`. A
    declaration stated otherwise is *held* at the value shown until the
    tree is told the time, since that is when its change begins, and then
    runs to its new value.
    """

    __slots__ = ("target", "plan", "_held", "_runs")

    def __init__(self):
        self.target: Values | None = None
        self.plan: Plan | None = None
        self._held: dict[str, object] = {}
        self._runs: dict[str, _Run] = {}

    @property
    def under_way(self) -> bool:
        """Whether any declaration is held or on its way."""
        return bool(self._held or self._runs)

    def state(self, plan: Plan | None, target: Values, shown: Values | None, following: bool, at_once=()) -> Values:
        """Takes what the element states now, and answers what it shows until the tree is next told the time.

        ``shown`` is what it shows, or for one just mounted what it starts
        from, and ``None`` where that is what it states. ``following``
        says that only what reaches the element from the one it is in
        moved, on a change of that one's, which it follows and does not
        make a change of its own. What ``at_once`` names changes at once.
        """
        self.plan, self.target = plan, target
        if shown is None:
            return target
        held = self._held
        if not following:
            held = {}
            for name in shown.differing(target) | self._runs.keys():
                value = shown.get(name)
                timing = None if plan is None or name in at_once else plan.of(name)
                run = self._runs.get(name)
                if timing is not None and (run is not None and same(run.end, target.get(name))
                                           or self._mixing(name, value, timing, shown) is not None):
                    held[name] = value
                else:
                    self._runs.pop(name, None)
            self._held = held
        elif self._runs:
            held = {name: shown.get(name) for name in self._runs} | held
        return target.replaced(held) if held else target

    def _mixing(self, name: str, value, timing: Timing, shown: Values | None = None):
        ink, end = self.target.inherited.get("ink"), self.target.get(name)
        mixed = mixing(name, value, end, (ink if shown is None else shown.inherited.get("ink"), ink))
        return _discrete(name, value, end) if mixed is None and timing.discrete else mixed

    def at(self, now: float | None) -> Values:
        """What the element shows ``now``, in seconds, what was held having begun; with no time there is, what it states."""
        if now is None:
            self._held, self._runs = {}, {}
            return self.target
        held, self._held = self._held, {}
        for name, value in held.items():
            self._begin(name, value, now)
        values = {}
        for name, run in list(self._runs.items()):
            if now >= run.begins + run.duration:
                del self._runs[name]
            else:
                values[name] = run.at(now)
        return self.target.replaced(values) if values else self.target

    def _begin(self, name: str, value, now: float) -> None:
        """Begins the change of one declaration from the value it has, or turns the one under way."""
        run, end, timing = self._runs.get(name), self.target.get(name), self.plan.of(name)
        if run is not None:
            if same(run.end, end):
                return
            value = run.at(now)
        mixed = None if same(value, end) else self._mixing(name, value, timing)
        if mixed is None:
            self._runs.pop(name, None)
        elif run is not None and same(run.turned, end):
            share = min(1.0, max(0.0, abs(run.eased(now) * run.share + 1.0 - run.share)))
            if share > 0.0:
                self._runs[name] = _Run(value, end, mixed, timing, now, run.end, share)
            else:
                del self._runs[name]
        else:
            self._runs[name] = _Run(value, end, mixed, timing, now, value)
