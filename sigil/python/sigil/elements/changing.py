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

from .between import mixing, mixing_by_value
from .clean import same
from .covering import SIDES
from .style import READ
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
    """An element's declarations in their three groups: the type and colour in force, its own paint, and its layout's settings.

    One is asked for by its group and its name, such as ``("own",
    "background")``: a kind may declare a name that is a layout setting's
    too, or one of the type's, and the two are then two declarations.
    """

    inherited: dict
    own: dict
    settings: object

    def get(self, declaration: tuple[str, str]):
        """The value of a declaration, or ``None`` where it is not stated.

        One side's that is not stated is that side of what is stated for
        every side.
        """
        group, name = declaration
        if group != "settings":
            return getattr(self, group).get(name)
        value = getattr(self.settings, name, None)
        if value is None and name in _ONE_SIDE:
            every, index = _ONE_SIDE[name]
            return _side(getattr(self.settings, every, None), index)
        return value

    def replaced(self, values: dict) -> "Values":
        """These with some declarations at other values, ``None`` for one not stated."""
        groups: dict[str, dict] = {"inherited": {}, "own": {}, "settings": {}}
        for (group, name), value in values.items():
            groups[group][name] = value
        settings = groups["settings"]
        return Values(_over(self.inherited, groups["inherited"]), _over(self.own, groups["own"]),
                      type(self.settings)(**{**_settings(self.settings), **settings}) if settings else self.settings)

    def differing(self, other: "Values") -> set[tuple[str, str]]:
        """The declarations two hold otherwise, each by its group and its name."""
        found = set()
        for group in ("inherited", "own", "settings"):
            one, another = getattr(self, group), getattr(other, group)
            if one is not another:
                if group == "settings":
                    one, another = _settings(one), _settings(another)
                found.update((group, name) for name in one.keys() | another.keys()
                             if not same(one.get(name), another.get(name)))
        return found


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


def _discrete(declaration: tuple[str, str], start, end):
    """One value and then the other, the change half way; an element is displayed for as long as either value has it so."""
    if declaration == ("settings", "display") and "none" in (start, end):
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
        # Each by the group and the name of its declaration.
        self._held: dict[tuple[str, str], object] = {}
        self._runs: dict[tuple[str, str], _Run] = {}

    def standing(self) -> tuple:
        """What it is in the middle of, for :meth:`stand` to give back."""
        return (self.target, self.plan, self._held, dict(self._runs))

    def stand(self, standing: tuple) -> None:
        self.target, self.plan, self._held, self._runs = standing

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
            for declaration in shown.differing(target) | self._runs.keys():
                value, name = shown.get(declaration), declaration[1]
                timing = None if plan is None or name in at_once else plan.of(name)
                run = self._runs.get(declaration)
                if timing is not None and (run is not None and same(run.end, target.get(declaration))
                                           or self._mixing(declaration, value, timing, shown) is not None):
                    held[declaration] = value
                else:
                    self._runs.pop(declaration, None)
            self._held = held
        elif self._runs:
            held = {declaration: shown.get(declaration) for declaration in self._runs} | held
        return target.replaced(held) if held else target

    def _mixing(self, declaration: tuple[str, str], value, timing: Timing, shown: Values | None = None):
        ink, end = self.target.inherited.get("color"), self.target.get(declaration)
        inks = (ink if shown is None else shown.inherited.get("color"), ink)
        group, name = declaration
        # A name only its kind knows, though a setting may be called so too, is known by its values alone.
        mixed = (mixing_by_value(value, end, inks) if group == "own" and name not in READ
                 else mixing(name, value, end, inks))
        return _discrete(declaration, value, end) if mixed is None and timing.discrete else mixed

    def at(self, now: float | None) -> Values:
        """What the element shows ``now``, in seconds, what was held having begun; with no time there is, what it states."""
        if now is None:
            self._held, self._runs = {}, {}
            return self.target
        held, self._held = self._held, {}
        for declaration, value in held.items():
            self._begin(declaration, value, now)
        values = {}
        for declaration, run in list(self._runs.items()):
            if now >= run.begins + run.duration:
                del self._runs[declaration]
            else:
                values[declaration] = run.at(now)
        return self.target.replaced(values) if values else self.target

    def _begin(self, declaration: tuple[str, str], value, now: float) -> None:
        """Begins the change of one declaration from the value it has, or turns the one under way."""
        run, end, timing = self._runs.get(declaration), self.target.get(declaration), self.plan.of(declaration[1])
        if run is not None:
            if same(run.end, end):
                return
            value = run.at(now)
        mixed = None if same(value, end) else self._mixing(declaration, value, timing)
        if mixed is None:
            self._runs.pop(declaration, None)
        elif run is not None and same(run.turned, end):
            share = min(1.0, max(0.0, abs(run.eased(now) * run.share + 1.0 - run.share)))
            if share > 0.0:
                self._runs[declaration] = _Run(value, end, mixed, timing, now, run.end, share)
            else:
                del self._runs[declaration]
        else:
            self._runs[declaration] = _Run(value, end, mixed, timing, now, value)
