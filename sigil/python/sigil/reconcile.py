"""Matching a new description to what the last one left mounted.

A tree that is described again every frame keeps what it built by finding,
for each newly described child, the child it was before. A child with a key
is the one that had that key; a child without one is the next unclaimed
child of its kind, in order. Siblings that share a key are matched among
themselves the same way, in order. What nobody claims has left.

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
    for one that carries a key, or ``(False, kind)`` for one that does not.
    A child is matched to the first of ``old`` not yet claimed that is who
    it is, compared as a dict compares its keys, so children with an equal
    key are matched in order among themselves as children of one kind
    are, and 1, 1.0 and ``True`` are one key. A new child's identity is a dict
    key, so a key that cannot be hashed raises ``TypeError``. The first list
    runs beside ``new`` and holds ``None`` where a child is new; the second
    holds, in their old order, the children no new one claimed.
    """
    if len(old) == len(new):
        # Where each new child is who the old one in its place was, the
        # rule pairs them in place: that is checked first, as it is what a
        # tree described again mostly meets. Every child in ``old`` was
        # hashed when it was matched, so this hashes nothing.
        try:
            for mounted, described in zip(old, new):
                if described_as(described) != mounted_as(mounted):
                    break
            else:
                return list(old), []
        except Exception:
            # A key that is compared with none but its kind. A dict, which asks only those of one hash, tells below.
            pass
    waiting: dict[tuple[bool, Hashable], list[Mounted]] = {}
    for mounted in old:
        waiting.setdefault(mounted_as(mounted), []).append(mounted)
    for queue in waiting.values():
        queue.reverse()

    was: list[Mounted | None] = []
    claimed: set[int] = set()
    for described in new:
        queue = waiting.get(described_as(described))
        mounted = queue.pop() if queue else None
        if mounted is not None:
            claimed.add(id(mounted))
        was.append(mounted)
    return was, [mounted for mounted in old if id(mounted) not in claimed]
