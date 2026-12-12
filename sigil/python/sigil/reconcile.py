"""Matching a new description to what the last one left mounted.

A tree that is described again every frame keeps what it built by finding,
for each newly described child, the child it was before. A child with a key
is the one that had that key; a child without one is the next unclaimed
child of its kind, in order. What nobody claims has left.

The rule is the same whatever is mounted, so the trees that are described
this way share this one function and differ only in what a kind and a key
are.
"""

from __future__ import annotations

from typing import Callable, Hashable, Sequence, TypeVar

__all__ = ["pair"]

Mounted = TypeVar("Mounted")
Described = TypeVar("Described")


def pair(old: Sequence[Mounted], new: Sequence[Described],
         mounted_as: Callable[[Mounted], tuple[bool, Hashable]],
         described_as: Callable[[Described], tuple[bool, Hashable]],
         ) -> tuple[list[Mounted | None], list[Mounted]]:
    """What each of ``new`` was among ``old``, and what of ``old`` has left.

    ``mounted_as`` and ``described_as`` say who a child is: ``(True, key)``
    for one that carries a key, which is matched to the one with an equal
    key, or ``(False, kind)`` for one that does not, which is matched to
    the first of that kind not yet claimed. The first list runs beside
    ``new`` and holds ``None`` where a child is new; the second holds, in
    their old order, the children no new one claimed.
    """
    if len(old) == len(new):
        # Where each new child is who the old one in its place was, and no
        # key is given twice, the rule pairs them in place: that is checked
        # first, as it is what a tree described again mostly meets.
        keys: set = set()
        for mounted, described in zip(old, new):
            who = described_as(described)
            if who != mounted_as(mounted):
                break
            if who[0]:
                if who[1] in keys:
                    break
                keys.add(who[1])
        else:
            return list(old), []
    keyed: dict[Hashable, Mounted] = {}
    loose: dict[Hashable, list[Mounted]] = {}
    for mounted in old:
        has_key, identity = mounted_as(mounted)
        if has_key:
            keyed[identity] = mounted
        else:
            loose.setdefault(identity, []).append(mounted)
    for queue in loose.values():
        queue.reverse()

    was: list[Mounted | None] = []
    claimed: set[int] = set()
    for described in new:
        has_key, identity = described_as(described)
        if has_key:
            mounted = keyed.pop(identity, None)
        else:
            queue = loose.get(identity)
            mounted = queue.pop() if queue else None
        if mounted is not None:
            claimed.add(id(mounted))
        was.append(mounted)
    return was, [mounted for mounted in old if id(mounted) not in claimed]
