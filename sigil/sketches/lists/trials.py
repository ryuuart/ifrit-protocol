"""Small towers that are run ahead and looked at in every picture, so that what the sheet says of a list is what a list did.

A trial is a component mounted by ``sigil.testing``, with changes made at
certain pictures. Its rows report as those of the head do: a row says which
one it is as its body runs, and counts the pictures it runs in. One that is
seen and does not count is on its way out.
"""

from collections.abc import Callable, Mapping
from typing import NamedTuple

from sigil import use_frame
from sigil.elements import Element
from sigil.signals import signal
from sigil.testing import Mounted, mount


class Seen(NamedTuple):
    """One row in one picture."""

    number: int                                 # which body this is, from 1 on in the order they ran
    item: str                                   # what it was made for
    top: float
    height: float
    count: int                                  # the pictures it has run in, as it counts them itself
    is_leaving: bool


class Row:
    def __init__(self, number: int, item: str):
        self.number, self.item = number, item
        self.thing: Element | None = None
        self.count = signal(0)
        self.before = -1


class Rows:
    """The rows of one trial. ``made`` is called in the body of each."""

    def __init__(self):
        self.all: list[Row] = []

    def made(self, item: str, thing: Callable[[Row], Element]) -> Element:
        row = Row(len(self.all) + 1, item)
        self.all.append(row)
        use_frame(lambda frame: row.count.set(row.count() + 1))
        row.thing = thing(row)
        return row.thing

    def seen(self) -> list[Seen]:
        """The rows there are on the page now, from the top down."""
        found = []
        for row in self.all:
            assert row.thing is not None
            if row.thing.parent is None:
                continue
            at, count = row.thing.bounds, row.count.peek()
            found.append(Seen(row.number, row.item, at.y, at.height, count, count == row.before))
            row.before = count
        return sorted(found, key=lambda seen: (seen.top, seen.is_leaving))


def run(component: Callable[[Rows], Element], changes: Mapping[int, Callable[[Mounted], object]], pictures: int, *, rate: float = 15,
        settle: int = 12, size: tuple[int, int] = (200, 200)) -> list[list[Seen]]:
    """What there was in each picture. ``changes`` is what is done just before the picture of that number, counted once all stands still."""
    rows, film = Rows(), []
    with mount(lambda: component(rows), size=size, fps=rate, target="cpu") as page:
        page.advance(settle)
        rows.seen()
        for picture in range(pictures):
            if picture in changes:
                changes[picture](page)
            page.advance()
            film.append(rows.seen())
    return film
