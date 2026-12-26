"""The part of a sketch to render, read from what it was given as and held to the sketch's size.

A region is a left, a top, a width and a height in the sketch's own units,
or a selector, which stands for where the first element it finds is seen.
Which pixels that is, and how they are drawn without the rest, is the
renderers' to say.
"""

from __future__ import annotations

from collections.abc import Sequence

from .arrange import Rectangle
from .elements import measuring
from .elements.selector import parsed
from .elements.tree import Tree
from ._length import number

__all__ = ["Region", "found", "from_text", "read"]

#: How the part of a sketch to render is given.
Region = Sequence[float] | str


def read(given: object, size: tuple[float, float]) -> Rectangle | str:
    """A region within a sketch of ``size``, or a selector, as it is written."""
    if isinstance(given, str):
        parsed(given)
        return given
    if not isinstance(given, Sequence) or len(given) != 4:
        raise TypeError(f"'region' takes four numbers, (x, y, width, height), or a selector such as '.title', not {given!r}")
    region = Rectangle(*(number("region", each) for each in given))
    width, height = size
    wrong = None
    if not (region.width > 0 and region.height > 0):
        wrong = "has no size: its width and its height are more than 0"
    # What rounding adds to a sum is no part outside.
    elif (min(region.x, region.y) < 0 or region.x + region.width > width * (1 + 1e-9)
          or region.y + region.height > height * (1 + 1e-9)):
        wrong = "reaches outside the sketch"
    if wrong is not None:
        x, y, across, down = region
        raise ValueError(f"the region ({x:g}, {y:g}, {across:g}, {down:g}) {wrong}; the sketch is {width:g} by {height:g} units")
    return region


def found(selector: str, tree: Tree, size: tuple[float, float]) -> Rectangle:
    """Where the first element of ``tree`` that ``selector`` finds is seen on a sketch of ``size``, with what is outside that left out."""
    compounds = parsed(selector)
    whole = Rectangle(0.0, 0.0, *size)
    # It is asked first, so that every element stands where it is painted.
    tree._stand_as_shown()
    matched = [placed for placed in tree._walk(tree.root) if any(compound.matches(*placed._answers()) for compound in compounds)]
    for placed in matched:
        seen = measuring.bounds(placed).intersection(whole)
        if seen.width > 0:
            return seen
    missing = "is seen in the sketch" if matched else "is in the sketch"
    raise ValueError(f"the region '{selector}' is where an element is, and none that it finds {missing}, "
                     f"which is {size[0]:g} by {size[1]:g} units")


def from_text(text: str) -> Region:
    """A region as it is written at a command line: four numbers with commas between them, or a selector."""
    try:
        numbers = tuple(float(each) for each in text.split(","))
    except ValueError:
        return text
    if len(numbers) != 4:
        raise ValueError("--region takes four numbers with commas between them, as in 0,0,100,50, or a selector such as .title, "
                         f"not {text!r}")
    return numbers
