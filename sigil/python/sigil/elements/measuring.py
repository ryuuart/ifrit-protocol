"""Where a mounted element is seen: its shape on the page, a point turned from the page into it and back, and what is at a point.

A layout gives an element a place in what holds it, and its transforms and
those of everything round it say where that is painted. Both are in the
tree already, so an answer is worked out for the element that is asked, when
it is asked, and nothing is kept of it: in a frame in which nobody asks there
is nothing here to do. Every function takes elements their tree has laid out.

The page is the surface of the tree the element is mounted on, and a point
in an element is counted from the corner of its box.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from sigil import _native, glyphs, paths
from sigil.arrange import Rectangle
from sigil.geometry import IDENTITY, Transform
from sigil.text import TextLayout
from . import outline as outlines
from . import paint as painting
from . import transform as transforming
from .placed import Placed

__all__ = ["bounds", "contains", "displayed", "flattened", "from_point", "hit", "reached", "shape", "standing", "text_rects", "touch"]


def standing(placed: Placed) -> Transform:
    """How a point counted from the corner of an element's box comes to the page, through every transform on the way."""
    whole = IDENTITY
    for each in _around(placed):
        whole = whole @ _within(each)
    return whole


def shape(placed: Placed) -> _native.Path:
    """An element's outline on the page, or a path with nothing in it where the element is not displayed."""
    if not displayed(placed):
        return _native.Path()
    return outlines.of(placed).transformed(standing(placed).coefficients)


def bounds(placed: Placed) -> Rectangle:
    """The upright rectangle of the page round an element's border box as it is painted, or one of no size where it is not displayed."""
    if not displayed(placed):
        return Rectangle(0.0, 0.0, 0.0, 0.0)
    return _round(standing(placed), placed._place.width, placed._place.height)


def text_rects(placed: Placed, layout: TextLayout, x: float, y: float, start: int, end: int) -> list[Rectangle]:
    """The upright rectangles of the page round some characters of an element's text, one for each line they are on.

    ``layout`` is the text as it is set, with its corner at ``(x, y)`` of the element's box.
    """
    if not displayed(placed):
        return []
    whole = standing(placed)
    return [_round(whole @ Transform.translate(x + each.x, y + each.y), each.width, each.height)
            for each in glyphs._rects(layout, start, end)]


def contains(placed: Placed, x: float, y: float) -> bool:
    """Whether a point of the page is in an element's shape."""
    if not displayed(placed):
        return False
    point = _taken_back(standing(placed), x, y)
    return point is not None and _covers(placed, *point)


def touch(one: Placed, other: Placed) -> bool:
    """Whether the shapes of two elements of one page overlap."""
    if one._tree is not other._tree or not (displayed(one) and displayed(other)):
        return False
    # The boxes round them settle it for most pairs, and cost no path.
    if not _box(one).intersects(_box(other)):
        return False
    return paths.intersect(shape(one), shape(other)).area() != 0.0


def flattened(placed: Placed) -> Placed | None:
    """The element whose own transform leaves no plane of an element: itself, or the outermost round it that does."""
    return next((each for each in _around(placed) if _taken_back(_within(each), 0.0, 0.0) is None), None)


def from_point(placed: Placed, x: float, y: float) -> list[Any]:
    """The things in an element that are seen at a point of the page, front first, the element's own the last of them.

    One on its way out, not displayed or flattened is passed over with all
    it holds, and so is what an element round it cuts off there. What is
    mounted of no thing, a text given as a bare string, counts as the
    element it is in. Off the page there is nothing.
    """
    point = reached(placed, x, y)
    if point is None or any(each._leaving or not painting.shown(each) for each in _around(placed)[:-1]):
        return []
    found: list[Any] = []
    # The elements in which one of no thing is seen, whose own outline need not reach there.
    counted: set[int] = set()
    for each, covered in _walked(placed, *point):
        if not covered and id(each) not in counted:
            continue
        if each._thing is not None:
            found.append(each._thing)
        elif each is not placed:
            counted.add(id(each.parent))
    return found


def hit(placed: Placed, x: float, y: float) -> Placed | None:
    """The frontmost element with a key whose outline a point of the page is in, of ``placed``, the root of its tree, and all in it.

    One the pointer is to pass over, by its ``pointer_events``, is passed
    over here too, and what it holds is asked for itself. Off the page there is nothing.
    """
    if not _on_page(placed, x, y):
        return None
    return next((each for each, covered in _walked(placed, x, y)
                 if covered and each.key is not None and each.inherited.get("pointer_events") != "none"), None)


def reached(placed: Placed, x: float, y: float) -> tuple[float, float] | None:
    """A point of the page counted in the box an element is in, or ``None`` where nothing the element shows is seen there.

    That is so off the page, where what is round the element cuts it off,
    and where a transform round it leaves no plane of it. The element
    itself is not asked.
    """
    if not _on_page(placed, x, y):
        return None
    point: tuple[float, float] | None = (x, y)
    for each in _around(placed)[:-1]:
        point = _taken_back(_within(each), *point)
        if point is None or not _holds(each, *point):
            return None
    return point


def _on_page(placed: Placed, x: float, y: float) -> bool:
    """Whether a point is on the surface of the tree an element is in, past which nothing is seen."""
    return 0.0 <= x < placed._tree.width and 0.0 <= y < placed._tree.height


def _walked(placed: Placed, x: float, y: float) -> Iterator[tuple[Placed, bool]]:
    """An element and all in it that may be seen at a point of what holds it, each with whether its own outline reaches there.

    They come front first, each after what it holds. One on its way out or
    not displayed is left out with all it holds, and so is what an element
    round it cuts off there.
    """
    point = _point_in(placed, x, y)
    if point is None:
        return
    if _holds(placed, *point):
        children = placed.children
        if any(child._place.z_index for child in children):
            children = sorted(children, key=lambda child: child._place.z_index)
        for child in reversed(children):
            yield from _walked(child, *point)
    yield placed, _covers(placed, *point)


def _around(placed: Placed) -> list[Placed]:
    """The elements an element is in, the outermost first, and itself the last."""
    chain = []
    each: Placed | None = placed
    while each is not None:
        chain.append(each)
        each = each.parent
    chain.reverse()
    return chain


def displayed(placed: Placed) -> bool:
    """Whether an element is painted at all, which is so where neither it nor one round it is left out of the picture."""
    return all(map(painting.shown, _around(placed)))


def _within(placed: Placed) -> Transform:
    """How a point counted from the corner of an element's box comes to one counted from that of the box it is in."""
    place, (across, down) = placed._place, placed._offset
    there = Transform.translate(place.x + across, place.y + down)
    moved = transforming.matrix(placed.own, place.width, place.height, place.x, place.y)
    return there if moved is None else there @ moved


def _taken_back(transform: Transform, x: float, y: float) -> tuple[float, float] | None:
    """A point before a transform, or ``None`` where that flattens the plane and no one point is."""
    try:
        return transform.inverse().apply(x, y)
    except ValueError:
        return None


def _point_in(placed: Placed, x: float, y: float) -> tuple[float, float] | None:
    """A point of the box an element is in as the element has it, or ``None`` where nothing of the element is seen."""
    if placed._leaving or not painting.shown(placed):
        return None
    return _taken_back(_within(placed), x, y)


def _box(placed: Placed) -> Rectangle:
    """The upright rectangle of the page round an element's shape, no smaller than that."""
    declared, width, height = placed.own.get("border_shape"), placed._place.width, placed._place.height
    if declared is not None and not isinstance(declared, _native.Path):
        # A function may answer a path that runs past the box.
        return Rectangle(*shape(placed).bounds())
    return _round(standing(placed), width, height)


def _round(whole: Transform, width: float, height: float) -> Rectangle:
    """The upright rectangle round a box of a size, from its own corner, once it is moved."""
    *turned, left, top = whole.coefficients
    if turned == [1.0, 0.0, 0.0, 1.0]:
        # Only moved, it is exactly as large as it was.
        return Rectangle(left, top, width, height)
    across, down = zip(*(whole.apply(*corner) for corner in ((0.0, 0.0), (width, 0.0), (width, height), (0.0, height))))
    left, top = min(across), min(down)
    return Rectangle(left, top, max(across) - left, max(down) - top)


def _covers(placed: Placed, x: float, y: float) -> bool:
    """Whether a point is in an element's outline.

    Of a box the left and the top side are in it and the others are not, so
    of two that stand side by side a point is in one.
    """
    declared = placed.own.get("border_shape")
    if declared is None or isinstance(declared, _native.Path):
        # The outline is the box or lies in it.
        if not (0.0 <= x < placed._place.width and 0.0 <= y < placed._place.height):
            return False
        if declared is None and not placed.own.get("border_radius"):
            return True
    return outlines.of(placed).contains(x, y)


def _holds(placed: Placed, x: float, y: float) -> bool:
    """Whether what an element holds is seen at a point, and not cut off there."""
    across, down = painting.clips(placed)
    if not (across or down):
        return True
    if across and down and "border_shape" in placed.own:
        return _covers(placed, x, y)
    place = placed._place
    top, right, bottom, left = place.border
    if across and not left <= x < place.width - right or down and not top <= y < place.height - bottom:
        return False
    return not (across and down and placed.own.get("border_radius")) or painting._cut(placed).contains(x, y)
