"""Threads: one text continued through a chain of elements.

A text that states ``flow_into`` sends what it shows into the flow of that
name, and each text that states ``flow_from`` shows what of it the ones
before had no room for, in the order the tree has them, as CSS Regions
has it. A text that states both of one name holds the text and is the
first to show it; one that only sends it away shows nothing where it
stands and takes no room.

The text is set in the type, colour and alignment it was written in,
whichever element shows it. It is shaped once and set in all the rooms
together, so a word is never broken off or left out between two, and it is
set again only when a room is another size or the text itself changes. An
element with no height of its own is as tall as all that is left for it to
show.

A flow is what is described: an element no longer described, on its way
out, is part of none and goes on showing the lines it had.
"""

from __future__ import annotations

import math

from sigil.text import _Part
from . import breaks
from . import columns as columned
from .kept import Kept

__all__ = ["AREAS", "Left", "SETTINGS", "THREAD", "Thread", "inner", "of"]

#: Where the layout keeps, in a placed text's ``state``, the areas text
#: runs round in its room, and the thread it shows with its place in it;
#: and where a thread keeps, in its source's, how it was set.
AREAS, THREAD, SETTINGS = "areas", "thread", "threaded"

# How far apart two rooms stand in the one setting, more than anything a
# line reaches above or below itself.
_APART = 2048.0

# How many settings of a thread are kept.
_KEPT = 64


def of(placed) -> "tuple[Thread | Left, int] | None":
    """The thread a text shows and which of its elements it is, or ``None`` for one that shows its own text."""
    return placed.state.get(THREAD)


def inner(placed) -> tuple[float, float]:
    """How wide and how tall the room inside an element's border and padding is, where layout last put it."""
    place = placed._place
    (top, right, bottom, left), (above, after, below, before) = place.padding, place.border
    return (max(0.0, place.width - left - right - before - after),
            max(0.0, place.height - top - bottom - above - below))


class Left:
    """What an element on its way out goes on showing of a flow: the lines it had, set as they were."""

    __slots__ = ("source", "_part")

    def __init__(self, thread: "Thread", index: int):
        self.source = thread.source
        self._part = None if thread.source is None else thread.part(index)

    def part(self, index: int):
        return self._part

    def measured(self, placed, index: int, width: float | None):
        return self._part


class Thread:
    """One flow by name: the text sent into it, and the texts that show it in order."""

    __slots__ = ("source", "regions", "rooms", "_asked", "_painted")

    def __init__(self, source, regions: list):
        self.source, self.regions = source, regions
        #: The room of each region as it was last laid out: its width, its
        #: height, the areas out of it and its columns.
        self.rooms: tuple = ()
        # Where the text began in each region whose content was last measured.
        self._asked: dict[int, int | None] = {}
        self.begin()
        # The rooms the regions had when the last layout was done.
        self._painted = self.rooms

    def begin(self) -> None:
        """Forgets the rooms of the regions, as before they were first laid out."""
        self.rooms = ((0.0, 0.0, (), None),) * len(self.regions)
        self._asked.clear()

    def moved(self) -> bool:
        """Whether the rooms are others than when this was last asked."""
        before, self._painted = self._painted, self.rooms
        return before != self.rooms

    def _setting(self, index: int, rooms: tuple) -> _Part:
        """What the region ``index`` shows of the text set in ``rooms``, from the corner of that region's room."""
        kept = self.source.state.get(SETTINGS)
        if kept is None:
            kept = self.source.state[SETTINGS] = Kept(_KEPT)
        key = (index, rooms)
        part = kept.get(key)
        if part is None:
            heights = [0.0]
            for _, height, _, _ in rooms[:-1]:
                heights.append(heights[-1] + height + _APART)
            listed = [frame for (width, height, areas, columns), y in zip(rooms, heights)
                      for frame in columned.frames(width, height, areas, columns, y - heights[index])]
            paragraph = self.source.element.kind.paragraph(self.source)
            whole = breaks.set_in(paragraph, listed, breaks.keep(self.source))
            height = rooms[index][1]
            part = _Part(whole, -_APART / 2.0, math.inf if height is None else height + _APART / 2.0)
            kept.put(key, part)
        return part

    def part(self, index: int):
        """What a region shows, in the rooms layout last gave them all."""
        return self._setting(index, self.rooms)

    def measured(self, placed, index: int, width: float | None) -> _Part:
        """What a region would show in a room ``width`` wide and as tall as that takes."""
        kind = self.source.element.kind
        if width is None:
            # As wide as the text wants is as wide as it is set with no room to break at.
            width = math.ceil(max(0.0, kind.set(self.source, None).width))
        columns = columned.of(placed, width)
        before, areas = self.rooms[:index], placed.state.get(AREAS, ())
        part = self._setting(index, (*before, (width, None, areas, None if columns is None
                                              else columns._replace(count=1))))
        if columns is not None and columns.count > 1:
            tall = columned.even(lambda tall: self._setting(index, (*before, (width, tall, areas, columns))),
                                 part, columns.count)
            part = self._setting(index, (*before, (width, tall, areas, columns)))
        self._asked[index] = self._start(part)
        return part

    @staticmethod
    def _start(part: _Part) -> int | None:
        return part.lines[0].start if part.lines else None

    def settle(self) -> list:
        """Takes the rooms layout gave the regions, and answers those whose content is to be measured anew."""
        rooms = []
        for region in self.regions:
            width, height = inner(region)
            width = region.element.kind.extent(region, width)
            rooms.append((width, height, region.state.get(AREAS, ()), columned.of(region, width)))
        rooms = tuple(rooms)
        if rooms == self.rooms:
            return []
        self.rooms = rooms
        return [self.regions[index] for index, start in self._asked.items() if self._start(self.part(index)) != start]
