"""The mounted elements that have a key, found by it.

A tree is asked for an element by its key at any moment, and what it has
mounted changes a little at a time. So each element is entered as it is
mounted and taken out as it leaves, which costs what came and went and not
the tree. Keys are seldom shared; of several elements with one key the
first in the tree's order answers, which is looked for in the tree when it
is asked and kept until elements come, go or move.
"""

from __future__ import annotations

from typing import Callable, Iterable

from .placed import Placed

__all__ = ["Keyed"]


class Keyed:
    """Every mounted element with a key, but for those on their way out."""

    __slots__ = ("_by_key", "_first")

    def __init__(self):
        # The one element with a key, or a dict of the several with it.
        self._by_key: dict[object, Placed | dict[Placed, None]] = {}
        # Of the several with one key, the first in the tree's order, where it was looked for since that last changed.
        self._first: dict[object, Placed] = {}

    def add(self, placed: Placed) -> None:
        key = placed.key
        if key is None:
            return
        found = self._by_key.setdefault(key, placed)
        if found.__class__ is dict:
            found[placed] = None
        elif found is not placed:
            self._by_key[key] = {found: None, placed: None}

    def remove(self, placed: Placed) -> None:
        """Takes an element out, which may be out already."""
        key = placed.key
        if key is None:
            return
        found = self._by_key.get(key)
        if found is placed:
            del self._by_key[key]
        elif found.__class__ is dict and placed in found:
            del found[placed]
            self._first.pop(key, None)
            if len(found) == 1:
                self._by_key[key], = found

    def reordered(self) -> None:
        """Says that elements came, went or moved, so another of the several with one key may be the first."""
        self._first.clear()

    def find(self, key, walk: Callable[[], Iterable[Placed]]) -> Placed | None:
        """The element with a key, the first that ``walk`` comes to where several have it."""
        found = self._by_key.get(key)
        if found.__class__ is not dict:
            return found
        first = self._first.get(key)
        if first is None:
            # None while a change is under way, when those just mounted stand nowhere yet.
            first = next((placed for placed in walk() if placed in found), None)
            if first is not None:
                self._first[key] = first
        return first
