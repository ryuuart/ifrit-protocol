"""Breaks: where a text leaves one frame for the next, a frame being a column or the room of one element.

A text fills each frame as far as it goes, but does not leave a line of a
paragraph alone: at least ``orphans`` lines of one stay at the foot of a
frame that it breaks across, and at least ``widows`` go on to the next,
two of each unless the text says otherwise, as CSS has it. A frame that
would keep too few gives them up, unless it would then hold nothing.
"""

from __future__ import annotations

from typing import NamedTuple

from sigil import _native
from sigil.text import Flow

__all__ = ["Frame", "Keep", "keep", "set_in"]

# Added to a length that lines whose own lengths add up to it are to reach:
# more than a single is rounded by, and less than anyone sees.
SLACK = 0.01

# How far apart frames stand where they are set to tell which holds a line:
# more than twice what a line reaches out of its own.
_APART = 65536.0


class Keep(NamedTuple):
    """The fewest lines of a paragraph left before a break, and the fewest after it."""

    orphans: int = 2
    widows: int = 2


def keep(placed) -> Keep:
    """What a text states of where it breaks."""
    orphans, widows = getattr(placed.settings, "orphans", None), getattr(placed.settings, "widows", None)
    return Keep(Keep().orphans if orphans is None else orphans, Keep().widows if widows is None else widows)


class Frame(NamedTuple):
    """One stretch of page a text is set into: its size, the areas out of the room it is in, and where it stands.

    ``height`` is ``None`` for one that has no foot. ``x`` is how far
    across the room it is, which is where the areas are written from.
    """

    width: float
    height: float | None
    areas: tuple = ()
    x: float = 0.0
    y: float = 0.0

    def flow(self) -> Flow:
        """The frame as a flow, with what each area takes of it cut out."""
        flow = Flow(self.width, None if self.height is None else self.height + SLACK)
        for area in self.areas:
            left, top, right, bottom = area.edges
            if (right <= self.x or left >= self.x + self.width or bottom <= 0.0
                    or self.height is not None and top >= self.height):
                continue
            path = area.standoff.path
            if path is None:
                left, right = max(left - self.x, -1.0), min(right - self.x, self.width + 1.0)
                flow.exclude(_native.Path.rect(left, top, right - left, bottom - top))
            else:
                flow.exclude(path.transformed([1.0, 0.0, 0.0, 1.0, area.x - self.x, area.y]), area.standoff.margin)
        return flow


def set_in(paragraph, frames: list[Frame], kept: Keep):
    """A paragraph set into frames one after another."""
    if len(frames) > 1 and (kept.orphans > 1 or kept.widows > 1):
        apart = None
        for index in range(len(frames) - 1):
            apart = apart or _apart(paragraph, frames)
            height = _shorter(*apart, index, kept)
            if height is not None:
                frames = [*frames[:index], frames[index]._replace(height=height), *frames[index + 1:]]
                apart = None
    return paragraph.layout(flow=Flow.frames([(frame.flow(), frame.x, frame.y) for frame in frames]))


def _apart(paragraph, frames: list[Frame]):
    """The paragraph set into the frames far from one another, and the rows of lines each holds.

    Where a frame stands changes nothing of what is set in it. A line does
    not say which one it is in, and may start outside it, as one with a mark
    that hangs, an indent below nothing or a right-to-left word too long for
    it does, so between frames that are near its place alone would not tell.
    Each row is the character it starts at and how far down its frame it is.
    """
    made = paragraph.layout(flow=Flow.frames([(frame.flow(), index * _APART, 0.0)
                                              for index, frame in enumerate(frames)]))
    rows: list[list[tuple[int, float]]] = [[] for _ in frames]
    for line in made.lines:
        held = rows[round(line.left / _APART)]
        # Lines on either side of what stands in the frame are one row.
        if not held or line.top > held[-1][1]:
            held.append((line.start, line.top))
    return made, rows


def _shorter(made, rows: list[list[tuple[int, float]]], index: int, kept: Keep) -> float | None:
    """How tall a frame is to be for its foot to keep, and to send on, as many lines as are asked; ``None`` as it is."""
    here, after = rows[index], [start for later in rows[index + 1:] for start, _ in later]
    if not here or not after:
        return None
    begins = made.text.rfind("\n", 0, after[0]) + 1
    if begins == after[0]:
        return None
    ends = made.text.find("\n", after[0])
    before = sum(start >= begins for start, _ in here)
    going_on = sum(ends < 0 or start <= ends for start in after)
    # Of a paragraph not all set, more would go on.
    cut_short = made.overflow_start is not None and (ends < 0 or made.overflow_start <= ends)
    given = 0 if cut_short else max(0, kept.widows - going_on)
    if before - given < min(kept.orphans, before + going_on):
        given = before
    if given == 0 or given >= len(here):
        return None
    return here[len(here) - given][1]
