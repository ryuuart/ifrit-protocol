"""Values kept by what they were read from, up to a bound.

What is read the same way every time it is written, such as colour text or
a selector, is kept by what was written, so that writing it again reads
nothing. Values made from data may be new every frame, so what is kept
has a bound. Past it, what has not been asked for longest is let go: what
was asked for since the store last made room is kept, so a working set as
large as half the bound is never read again however its values are
ordered, and letting go costs nothing per value.
"""

from __future__ import annotations

__all__ = ["Kept"]


class Kept(dict):
    """At most ``bound`` values, each by its key: ``kept[key]`` is the value, or ``None``.

    The store holds two halves: what was put or asked for since it last
    made room, which is this dict, and what was before. A value found in
    the earlier half is moved to the later. When the later half is full,
    the earlier is let go whole and the later becomes the earlier. A key a
    dict cannot hold raises :class:`TypeError`.
    """

    __slots__ = ("bound", "_earlier")

    def __init__(self, bound: int):
        super().__init__()
        self.bound = bound
        self._earlier: dict = {}

    def __missing__(self, key):
        found = self._earlier.get(key)
        if found is not None:
            self.put(key, found)
        return found

    def get(self, key, default=None):
        found = self[key]
        return default if found is None else found

    def __contains__(self, key) -> bool:
        return self[key] is not None

    def put(self, key, value) -> None:
        """Keeps ``value``, which is not ``None``, by ``key``."""
        if dict.__len__(self) >= self.bound // 2:
            self._earlier = dict(self)
            self.clear()
        self[key] = value

    def __len__(self) -> int:
        """How many values are kept, counting one kept in both halves once in each."""
        return dict.__len__(self) + len(self._earlier)
