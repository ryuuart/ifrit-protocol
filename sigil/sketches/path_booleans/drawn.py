"""How an outline is shown: ink is kept, red is added or in the way, rose is taken, and a hairline is what was given.

A drawing is in millimetres. The width of its lines is not, so a small thing drawn large has no thicker an edge.
"""

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np

from sigil import Path, kit, paths
from sigil.elements import Element, box, row, text
from sigil.plot import dimension, path, plot

INK, ASH, RED, ROSE, GREY, PAPER = (kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.warm, kit.PALETTE.rose, kit.PALETTE.sky,
                                    kit.PALETTE.background)
STEEL = "#c4beb2"                               # what is kept but not spoken of: the sheet round a part, the block round a tail


def view(*outlines: Path, margin: float = 0.06) -> tuple[float, float, float, float]:
    """What is shown of the page, in millimetres: all of some outlines, and round them a share of the longer side."""
    boxes = np.array([outline.bounds() for outline in outlines if outline.segments()])
    (left, top), (right, bottom) = boxes[:, :2].min(0), (boxes[:, :2] + boxes[:, 2:]).max(0)
    room = margin * max(right - left, bottom - top)
    return left - room, top - room, right - left + 2 * room, bottom - top + 2 * room


def drawing(*layers, of, height: float, **declared) -> Element:
    """Layers in a well, one over another, showing what ``of`` says: outlines, or the four numbers of a view."""
    seen = tuple(of) if isinstance(of[0], (int, float, np.floating)) else view(*of)
    return kit.well(plot(*layers, view_box=seen, clip=True), height=height, place="stretch", **{"padding": 0, **declared})


def filled(outline: Path, color=INK) -> list:
    return [path(outline, fill=color)] if outline.segments() else []


def lined(outline: Path, color=ASH, width: float = 1, **dashes) -> list:
    return [path(outline, stroke=color, stroke_width=width, **dashes)] if outline.segments() else []


def changed(given: Path, answer: Path, *beside: Path) -> list:
    """What an operation made of what it was given, and hairlines of what else it was given."""
    return [*filled(paths.subtract(given, answer), ROSE), *filled(answer), *filled(paths.subtract(answer, given), RED),
            *(line for each in (given, *beside) for line in lined(each))]


def measured(value: float, start, end, unit: str = "", **said):
    return dimension(f"{value:z.4g}{unit}", start, end, **{"font_size": 11, "color": INK, **said})


class Shares(NamedTuple):
    """How much of what was given is taken and how much kept, and how much is added to it."""

    taken: float
    kept: float
    added: float

    @classmethod
    def of(cls, given: Path, answer: Path) -> "Shares":
        kept, whole = paths.intersect(given, answer).area(), given.area()
        return cls(1 - kept / whole, kept / whole, (answer.area() - kept) / whole)


def bar(shares: Shares, longest: float) -> Element:
    """The three as one bar, over a tick at all that was given. ``longest`` is what the full width stands for."""
    return box(kit.meter([share / longest for share in shares], bar=(ROSE, INK, RED), track=False),
               box(classes="whole", width=f"{100 / longest}%"))


def said(shares: Shares) -> str:
    return f"{shares.kept:z.0%} kept, {shares.added:z.0%} added, {shares.taken:z.0%} taken"


def shelf(changes: Sequence[tuple[str, str, Path, Path, str]], height: float, beside: Sequence[Path] = (), named: Sequence = ()) -> Element:
    """Changes side by side at one scale, each a name, its call, what was given, what was answered and a remark.

    ``beside`` is outlined in every one, and ``named`` are layers that lie over it.
    """
    every = [outline for _, _, given, answer, _ in changes for outline in (given, answer)] + [*beside]
    parts = [Shares.of(given, answer) for _, _, given, answer, _ in changes]
    longest = max(1 + each.added for each in parts)
    return kit.comparison([
        kit.figure(drawing(*changed(given, answer, *beside), *named, of=every, height=height), bar(each, longest),
                   text(said(each), classes="caption"), text(code, classes="code"), label=name, caption=remark)
        for (name, code, given, answer, remark), each in zip(changes, parts)])


def counted(count: int, one: str, more: str | None = None) -> str:
    """A number of things, in words for one or for more."""
    return f"{count} {one if count == 1 else more or one + 's'}"


def pair(*wells: Element, label: str, code: str, caption: str) -> Element:
    """Wells side by side under one name, with the call and the remark under them, as those of a figure of one well stand."""
    return kit.figure(row(*wells, gap=8), text(code, classes="code"), text(caption, classes="caption"), label=label)
