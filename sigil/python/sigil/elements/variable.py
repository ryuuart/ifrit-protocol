"""Variables: values an element names for whatever is in it, CSS's custom properties.

An element or a rule states ``variables``, a dictionary of names and
values, and a declaration of that element or of anything in it takes one
by :func:`var` wherever it takes a value::

    box(row(box(width=12, height=12, background=var("accent")), text("Signal", color=var("accent"))),
        variables=dict(accent="#61d9cc", gutter=12), padding=var("gutter"))

As in CSS a variable is inherited, one stated nearer stands over the same
name stated further out, and its value is read where it is taken: a length
in ems is times the size of the type there. A value may take other
variables itself, those of the element that states it, and one that comes
round to itself has none. Where the name has no value the ``fallback`` is
taken, and with none either the declaration is as if it were taken back.
A part of a list or a value of a dictionary may be a variable as the whole
value may, and one with no value leaves nothing of the list or dictionary.

Where one declaration states several others and is given a variable, each of
those is a :class:`Part`: what it is is known once the variable is.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Callable

from .following import LIVE
from .held import held

__all__ = ["FOLLOWS", "NONE", "Part", "TAKES", "UNSET", "Var", "bound", "holds", "in_force", "stated", "var"]

#: The variables in force where no element states any.
NONE: Mapping = MappingProxyType({})

#: What a value comes to that takes a variable with no value and no fallback, and what a declaration is that an
#: element takes back for a moment of its own.
UNSET = object()

#: What :func:`holds` answers of a value that takes a variable, and of one a signal or a computed is in.
TAKES, FOLLOWS = 1, 2

# A name as CSS writes one after its two hyphens, or as Python writes one.
_NAME = re.compile(r"[^\W\d][\w-]*")


@dataclass(frozen=True)
class Var:
    """The value of a variable where it is taken, or ``fallback`` where it has none."""

    name: str
    fallback: object = None

    def __post_init__(self):
        _named("var", self.name)
        if holds(self.fallback) == FOLLOWS:
            raise TypeError(f"'var' takes a fallback that stays as it is, not {self.fallback!r}: give the variable the "
                            f"signal where an element states its 'variables'")
        object.__setattr__(self, "fallback", held(self.fallback))


@dataclass(frozen=True, slots=True)
class Part:
    """One of the declarations that ``name`` states at once, where what it states them as is a variable.

    ``several`` answers, for the name and a value, the declarations they
    come to in order, and this is the one at ``index``.
    """

    several: Callable[[str, Any], dict]
    name: str
    value: Var
    index: int

    def __repr__(self) -> str:
        return repr(self.value)


def var(name: str, fallback=None) -> Var:
    """The value of the variable ``name`` where a declaration takes it, or ``fallback`` where no element states one.

    It is written where a declaration's value is, or a part of a list or a
    dictionary that is one: ``background=var("accent", "#58a6ff")``,
    ``padding=(var("gutter"), 8)``. The fallback may be a variable too.
    """
    return Var(name, fallback)


def _named(what: str, name) -> str:
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise ValueError(f"'{what}' takes the name of a variable as text, without CSS's two hyphens, such as 'accent', "
                         f"not {name!r}")
    return name


def stated(name: str, value) -> Mapping:
    """What ``variables`` was given: names and their values, ``None`` for one that has none here."""
    if not isinstance(value, Mapping):
        raise TypeError(f"'{name}' takes a dictionary of names and their values, such as dict(accent='#58a6ff'), "
                        f"not {value!r}")
    for each in value:
        _named(name, each)
    return held(dict(value))


def holds(value) -> int:
    """Whether a value is to be read only where the element is placed, itself or for what a list or a dictionary in it holds.

    It is :data:`FOLLOWS` where a signal or a computed is in it, else
    :data:`TAKES` where it takes a variable, and else 0.
    """
    if value.__class__ is Var or value.__class__ is Part:
        return TAKES
    if isinstance(value, tuple):
        parts = value
    elif value.__class__ is MappingProxyType:
        parts = value.values()
    else:
        return FOLLOWS if value.__class__ in LIVE else 0
    found = 0
    for part in parts:
        one = holds(part)
        if one > found:
            found = one
    return found


def bound(value, find: Callable[[str], object]):
    """``value`` with each variable in it the value ``find`` answers for its name, or :data:`UNSET`."""
    if value.__class__ is Var:
        found = find(value.name)
        if found is not None:
            return found
        return UNSET if value.fallback is None else bound(value.fallback, find)
    if value.__class__ is Part:
        whole = bound(value.value, find)
        return UNSET if whole is UNSET else tuple(value.several(value.name, whole).values())[value.index]
    if isinstance(value, tuple) and holds(value):
        parts = [bound(part, find) for part in value]
        # A tuple with names is made again with them.
        return UNSET if any(part is UNSET for part in parts) else getattr(value, "_make", tuple)(parts)
    if value.__class__ is MappingProxyType and holds(value):
        named = {name: bound(part, find) for name, part in value.items()}
        return UNSET if any(part is UNSET for part in named.values()) else MappingProxyType(named)
    return value


def in_force(around: Mapping, own: Mapping) -> Mapping:
    """The variables in force in an element that states ``own`` where ``around`` are: each value with no variable in it."""
    found: dict = {}
    circular: set[str] = set()

    def follow(name: str, through: tuple[str, ...]):
        if name not in own:
            return around.get(name)
        if name in through:
            circular.update(through[through.index(name):])
            return None
        if name not in found:
            value = bound(own[name], lambda taken: follow(taken, (*through, name)))
            found[name] = None if value is UNSET or name in circular else value
        return found[name]

    for name in own:
        follow(name, ())
    return MappingProxyType({name: value for name, value in {**around, **found}.items() if value is not None})
