"""One change to what a tree has mounted, gathered whole before anything is let go.

As a description is taken, elements are mounted and stated at once, and
what else is to be done is noted in a :class:`Change`: what is no longer
described, which lists hold others, what is followed from now on. Only when
all of it was accepted does the tree let go, set leaving and put in order.

Where a refusal is to leave the tree as it was, each kept element is noted
too, as it stood before it was first touched, and is given all of that
back. What it held is put back and not worked out again, so no code of an
author's runs for it.

A new row of a list that is refused does not refuse the change. It is
found as the change is taken up, which is then taken back and taken up once more
``without`` what that row holds.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from operator import attrgetter
from types import MappingProxyType
from typing import Any, NamedTuple

from sigil.signals import Computed, Signal, Watcher
from .following import Following
from .placed import Placed
from .slots import Stretch

__all__ = ["Change", "LeftOut", "Opening", "Refused"]

# All a placed element holds of its statement.
_NAMES = ("element", "_given", "inherited", "own", "shows", "rules", "depends", "state", "settings", "_sizes", "_scope",
          "_matched", "_styled", "_context", "_altered", "_leaving", "_pinned", "_following", "_changing")
_held = attrgetter(*_NAMES)


class Opening(NamedTuple):
    """What a stretch follows and holds once a change is accepted."""

    stretch: Stretch
    source: Signal | Computed
    watcher: Watcher
    value: object
    items: tuple


class LeftOut(NamedTuple):
    """What a new row was refused, and the signals that something in it had begun to follow."""

    problem: Exception
    awaited: tuple[Signal | Computed, ...]


class Refused:
    """What an element or a live child was refused of the signals it follows, and what may mend it unheard.

    ``said`` has the message raised for each signal whose value it was, until
    that signal is written again. ``awaited`` are watchers of what the refused
    change had begun to follow, of which nothing that is mounted would tell.
    """

    __slots__ = ("said", "awaited")

    def __init__(self, said: dict[Signal | Computed, str], awaited: list[Watcher]):
        self.said = said
        self.awaited = awaited

    def close(self) -> None:
        for watcher in self.awaited:
            watcher.close()


class Returned(NamedTuple):
    """A placed element that holds again what it did, and what became of it meanwhile."""

    placed: Placed
    #: The element it was stated as, which was refused.
    refused: Any
    #: Whether its content was to be measured anew for that.
    remeasured: bool
    #: Whether it was on its way out and had been described again.
    leaves: bool
    #: Whether the tree asked it what its content depends on, and whether something of it was changing.
    watched: bool
    moving: bool


class Change:
    """What is still to be done of one change, and with ``returning`` what puts back the elements it touched."""

    __slots__ = ("mounted", "gone", "levels", "openings", "watching", "followed", "heard", "named", "awaited", "unfit",
                 "standing", "without", "left_out", "turning", "_noted")

    def __init__(self, returning: bool, without: Mapping[Computed, LeftOut] = MappingProxyType({})):
        #: The elements mounted, each after the one it is in.
        self.mounted: list[Placed] = []
        #: The elements and stretches no longer described.
        self.gone: list[Placed | Stretch] = []
        #: Each element or stretch that holds others, or in another order: what it held, and what is described there.
        self.levels: list[tuple[Placed | Stretch, list, list]] = []
        self.openings: list[Opening] = []
        #: The watchers made for stretches.
        self.watching: list[Watcher] = []
        #: What each element followed that follows something else, and what it follows now.
        self.followed: list[tuple[Following | None, Following | None]] = []
        #: What was told of a signal and was brought up to it here.
        self.heard: list[tuple[Placed | Stretch, dict]] = []
        #: The error that already says which live child it is of.
        self.named: BaseException | None = None
        #: The signals something began to follow, where the change may be refused.
        self.awaited: list[Signal | Computed] = []
        #: What is on its way out already and cannot be stated as what reaches it has it now, and so goes at once.
        self.unfit: list[Placed] = []
        #: The elements that something else than before stands in now, each with the thing or with none.
        self.standing: list[tuple[Placed, Any]] = []
        #: The rows that are shown without anything in them, and those that are to be, since something in them was refused.
        self.without = without
        self.left_out: dict[Computed, LeftOut] = {}
        #: Whether what is being opened is in a row that turns back.
        self.turning = False
        self._noted: dict[Placed, tuple] | None = {} if returning else None

    @property
    def returning(self) -> bool:
        return self._noted is not None

    def note(self, placed: Placed, watched: bool, moving: bool) -> None:
        """Notes how a kept element stands, before anything of it is first changed.

        ``watched`` and ``moving`` are what the tree keeps of it beside.
        """
        if self._noted is not None and placed not in self._noted:
            following, changing = placed._following, placed._changing
            self._noted[placed] = (_held(placed), None if following is None else following.standing(),
                                   None if changing is None else changing.standing(), watched, moving)

    def returned(self) -> Iterator[Returned]:
        """Gives each element noted what it held, one at a time, and answers what is to be told of it."""
        for placed, (held, following, changing, watched, moving) in (self._noted or {}).items():
            refused, state, stayed = placed.element, placed.state, not placed._leaving
            for name, value in zip(_NAMES, held):
                setattr(placed, name, value)
            if following is not None:
                placed._following.stand(following)
            if changing is not None:
                placed._changing.stand(changing)
            yield Returned(placed, refused, placed.state is not state, stayed and placed._leaving, watched, moving)
