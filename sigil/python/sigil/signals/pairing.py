"""Which row of a list each item of the next one has.

The items a list begins with and ends with as it did before keep their rows
by their places. Of what is between, a list that has only lost some has the
rest in the order they were, and any other has equal items paired in the
order they occur. So two equal items are two rows, and where one of them
goes it is that one's row which does, as far as the lists can tell.

:func:`sigil.reconcile.pair` alone would not serve here. It pairs all of
two lists by occurrence, so a list that loses the first of two equal items
would keep the row of the first and end that of the second.
"""

from __future__ import annotations

from collections.abc import Hashable, Sequence

from sigil.reconcile import pair

__all__ = ["paired"]


def paired(before: Sequence[Hashable], now: Sequence[Hashable]) -> list[int | None]:
    """For each item of ``now`` the place in ``before`` of the one it was, or ``None`` for a new one; no place twice."""
    start, end, now_end = 0, len(before), len(now)
    while start < end and start < now_end and _are_one(before[start], now[start]):
        start += 1
    while start < end and start < now_end and _are_one(before[end - 1], now[now_end - 1]):
        end, now_end = end - 1, now_end - 1
    between = _without_some(before, now[start:now_end], start, end)
    if between is None:
        between, _ = pair(range(start, end), now[start:now_end], lambda place: (True, before[place]), lambda item: (True, item))
    return [*range(start), *between, *range(end, len(before))]


def _without_some(before: Sequence[Hashable], now: Sequence[Hashable], start: int, end: int) -> list[int | None] | None:
    """The places of all of ``now`` where that is what ``before`` holds between two places with some left out, else ``None``."""
    if len(now) >= end - start:
        return None
    places: list[int | None] = []
    for item in now:
        while start < end and not _are_one(before[start], item):
            start += 1
        if start == end:
            return None
        places.append(start)
        start += 1
    return places


def _are_one(one: Hashable, other: Hashable) -> bool:
    """Whether two items are equal as a dict has its keys be."""
    # Two whose hashes differ are never asked, since == of an author's own may take none but its kind.
    return one is other or hash(one) == hash(other) and bool(one == other)
