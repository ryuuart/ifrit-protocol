"""Edging: what a border and an outline are drawn as, in each of CSS's styles.

:func:`edged` draws the border of a box, side by side where the sides
differ: each is what lies between the box's outline and the edge inside
it, as far as the line that runs in from the box's corner at either end.
:func:`edged_path` draws one round any other outline, alike all the way.

A solid side is filled. A double one is two lines a third of the width
each. A dashed one is dashes twice as long as they are wide, a width
apart, and a dotted one round dots a width apart, both spread a little so
that a whole number of them fits. A narrow line's are longer and further
apart, and its dots are square. Where the corners are square, a side has
a dash or a dot at each end; round corners are followed by one row all
the way round.
"""

from __future__ import annotations

import math

from sigil import _native
from sigil.draw import Graphics
from . import band
from .outline import Cut, inset, outline

__all__ = ["edged", "edged_path"]

# A width under which a double line has no room for its gap, and is solid.
_DOUBLE = 3.0
# A width under which dashes are three times as long as they are wide and two widths apart.
_NARROW = 3.0
# A width under which a dot is square.
_ROUND = 2.0
# How many times its width an edge round a shape stands out where the shape comes to a point, before it is cut.
_MITER = 10.0
# How long a dot is along its line, which its round caps make a dot of.
_DOT = 1e-3


def edged(graphics: Graphics, room: tuple[float, float, float, float], radii, widths: tuple, paints: tuple,
          styles: tuple) -> None:
    """Draws the border of a box: four widths, paints and styles, clockwise from the top.

    ``room`` is the box, ``(x, y, width, height)``, and ``radii`` round
    its corners. A side with no paint is left undrawn.
    """
    seen = [side for side in range(4) if widths[side] > 0.0]
    shown = [side for side in seen if paints[side] is not None]
    if not shown or room[2] <= 0.0 or room[3] <= 0.0:
        return
    with graphics.state():
        graphics.no_stroke()
        graphics.no_fill()
        # A solid border is a line of its own, whatever pen the drawing round it has.
        graphics.stroke_dasharray(None)
        graphics.stroke_linejoin("miter")
        first = shown[0]
        alike = len(shown) == len(seen) and all(
            styles[side] == styles[first] and _same(paints[side], paints[first]) for side in shown)
        if alike and styles[first] in ("solid", "double"):
            _filled(graphics, room, radii, widths, paints[first], styles[first])
        elif alike and len(seen) == 4 and min(widths) == max(widths):
            _patterned(graphics, room, radii, widths, paints[first], styles[first], range(4))
        else:
            _apart(graphics, room, radii, widths, paints, styles, shown)


def edged_path(graphics: Graphics, path: _native.Path, near: float, far: float, paint, style: str) -> None:
    """Draws a border or an outline from ``near`` to ``far`` of ``path``, less than zero being inside it."""
    wide = far - near
    if wide <= 0.0:
        return
    if style == "double" and wide >= _DOUBLE:
        edged_path(graphics, path, near, near + wide / 3.0, paint, "solid")
        edged_path(graphics, path, far - wide / 3.0, far, paint, "solid")
        return
    if style == "dotted" and wide >= _ROUND:
        with graphics.state():
            graphics.no_stroke()
            graphics.fill(paint)
            graphics.path(_dots(path, (near + far) / 2.0, wide))
        return
    pattern = _fitted(path.length(), wide, style) if style in ("dashed", "dotted") else None

    def line(path: _native.Path, width: float) -> None:
        graphics.stroke(paint)
        graphics.stroke_width(width)
        graphics.stroke_dasharray(pattern)
        graphics.path(path)

    with graphics.state():
        graphics.no_fill()
        graphics.stroke_linecap("butt")
        graphics.stroke_linejoin("miter", _MITER)
        band.along(graphics, path, near, far, line, _MITER)


def _dots(path: _native.Path, away: float, width: float) -> _native.Path:
    """Round dots ``width`` across all the way along a path, each with its middle ``away`` outside it."""
    length = path.length()
    count = max(1, round(length / (2.0 * width)))
    # Outside is on the left of a path that runs clockwise, and on the right of one that runs the other way.
    away = away if path.area() > 0.0 else -away
    row = _native.Path()
    for index in range(count):
        x, y, heading = path.point_at_length(length * index / count)
        row.extend(_native.Path.circle(x + away * math.sin(heading), y - away * math.cos(heading), width / 2.0))
    return row


def _same(one, other) -> bool:
    try:
        return one is other or bool(one == other)
    except Exception:
        return False


def _fitted(length: float, width: float, style: str) -> tuple[float, float] | None:
    """The dash and the gap a line ``width`` wide is drawn in all the way round an outline ``length`` long."""
    dash, gap = _sizes(width, style)
    count = max(1, round(length / (dash + gap)))
    if length <= dash:
        return None
    if style == "dotted" and width >= _ROUND:
        return (_DOT, length / count - _DOT)
    return (dash, max(length / count - dash, 0.0))


def _sizes(width: float, style: str) -> tuple[float, float]:
    """How long a dash or a dot is, and the gap after it, before a whole number of them is fitted."""
    if style == "dotted":
        return (width, width)
    return (2.0 * width, width) if width >= _NARROW else (3.0 * width, 2.0 * width)


# -- filled sides -------------------------------------------------------------


def _between(room, radii, widths, start: float, stop: float) -> _native.Path:
    """What lies between two outlines that stand ``start`` and ``stop`` of the widths inside the box's own."""
    def within(share: float):
        x, y, across, down = room
        top, right, bottom, left = (width * share for width in widths)
        inner_across, inner_down = across - left - right, down - top - bottom
        if inner_across <= 0.0 or inner_down <= 0.0:
            return None
        return outline(x + left, y + top, inner_across, inner_down,
                       inset(radii, top, right, bottom, left) if share else radii)

    ring, hollow = within(start), within(stop)
    if ring is None:
        return _native.Path()
    if hollow is not None:
        # The inner outline runs the other way round, so that the non-zero rule leaves it empty.
        ring.extend(hollow.reversed())
    return ring


def _filled(graphics: Graphics, room, radii, widths, paint, style: str) -> None:
    """The whole border in one paint, solid or double."""
    x, y, across, down = room
    top = widths[0]
    if style == "double" and max(widths) >= _DOUBLE:
        ring = _between(room, radii, widths, 0.0, 1.0 / 3.0)
        ring.extend(_between(room, radii, widths, 2.0 / 3.0, 1.0))
    elif (not isinstance(radii, Cut) and widths.count(top) == 4 and 2 * top < across and 2 * top < down
            and (all(corner == 0.0 or corner >= top for corner in radii) if isinstance(radii, tuple)
                 and not any(isinstance(corner, tuple) for corner in radii)
                 else not isinstance(radii, tuple) and (radii == 0.0 or radii >= top))):
        # A border of one width that leaves room inside, round corners that
        # are square or at least as round as it is wide, is exactly a line
        # along the middle of it, whose corners are rounded half its width less.
        half = top / 2
        graphics.stroke(paint)
        graphics.stroke_width(top)
        graphics.path(outline(x + half, y + half, across - top, down - top, inset(radii, half, half, half, half)))
        graphics.no_stroke()
        return
    else:
        ring = _between(room, radii, widths, 0.0, 1.0)
    graphics.fill(paint)
    graphics.path(ring)
    graphics.no_fill()


# -- sides that differ ----------------------------------------------------------


def _apart(graphics: Graphics, room, radii, widths, paints, styles, shown) -> None:
    """Each side by itself, those alike together."""
    wedges = _wedges(room, radii, widths)
    square = radii == 0.0 or isinstance(radii, tuple) and not any(radii)
    left = list(shown)
    while left:
        first = left[0]
        whole = styles[first] in ("solid", "double")
        together = [side for side in left if whole and styles[side] == styles[first]
                    and _same(paints[side], paints[first])] or [first]
        left = [side for side in left if side not in together]
        within = _native.Path()
        for side in together:
            within.extend(_native.Path.polygon(wedges[side]))
        if whole and square and styles[first] == "solid":
            graphics.fill(paints[first])
            graphics.path(within)
            graphics.no_fill()
        elif whole:
            with graphics.layer(clip=within):
                _filled(graphics, room, radii, widths, paints[first], styles[first])
        elif square and widths[first - 1] <= 0.0 and widths[(first + 1) % 4] <= 0.0:
            _patterned(graphics, room, radii, widths, paints[first], styles[first], (first,))
        else:
            with graphics.layer(clip=within):
                if square:
                    _patterned(graphics, room, radii, widths, paints[first], styles[first], (first,))
                else:
                    with graphics.layer(clip=_between(room, radii, widths, 0.0, 1.0)):
                        _followed(graphics, room, radii, widths, widths[first], paints[first], styles[first])


def _wedges(room, radii, widths) -> tuple:
    """The four parts of a box its sides are drawn in, each as its corners.

    They meet along the lines from the box's corners through those of the
    room inside the border, and on past those to where the line leaves
    the border at a corner that is round inside.
    """
    x, y, across, down = room
    top, right, bottom, left = widths
    inner = inset(radii, top, right, bottom, left)
    inner = inner if isinstance(inner, tuple) else (inner,) * 4
    outer = ((x, y), (x + across, y), (x + across, y + down), (x, y + down))
    # Which way is in from each corner, and the widths beside it.
    inward = ((1, 1, left, top), (-1, 1, right, top), (-1, -1, right, bottom), (1, -1, left, bottom))
    met = []
    for (corner_x, corner_y), (way_x, way_y, beside, above), radius in zip(outer, inward, inner):
        round_x, round_y = radius if isinstance(radius, tuple) else (radius, radius)
        if isinstance(inner, Cut) and beside > 0.0 and above > 0.0:
            # A corner cut otherwise than round may reach as far in as it is wide, and none past the middle of the box.
            past = max(1.0, min(1.0 + 1.05 * max(round_x / beside, round_y / above),
                                across / 2.0 / beside, down / 2.0 / above))
        else:
            past = 1.0 + _past(beside, above, round_x, round_y)
        met.append((corner_x + way_x * beside * past, corner_y + way_y * above * past))
    return tuple([outer[side], outer[(side + 1) % 4], met[(side + 1) % 4], met[side]] for side in range(4))


def _past(beside: float, above: float, round_x: float, round_y: float) -> float:
    """How many times the widths beside a corner the line between two sides runs on past the corner inside.

    It is as far as the round of the inner corner, and a little further so
    that the border ends before the line does.
    """
    if round_x <= 0.0 or round_y <= 0.0:
        return 0.0
    a, b = beside / round_x, above / round_y
    squares = a * a + b * b
    return 1.05 * (a + b - math.sqrt(2.0 * a * b)) / squares if squares > 0.0 else 0.0


# -- dashes and dots -------------------------------------------------------------


def _patterned(graphics: Graphics, room, radii, widths, paint, style: str, sides) -> None:
    """Sides in dashes or dots: a row along each where every corner is square, one all the way round where not."""
    if isinstance(radii, tuple) and any(radii) or not isinstance(radii, tuple) and radii > 0.0:
        _followed(graphics, room, radii, widths, widths[0], paint, style)
        return
    row = _native.Path()
    for side in sides:
        _lay(row, room, side, widths[side], style)
    graphics.fill(paint)
    graphics.path(row)
    graphics.no_fill()


def _followed(graphics: Graphics, room, radii, widths, width: float, paint, style: str) -> None:
    """Dashes or dots ``width`` wide along the middle of the border, all the way round."""
    x, y, across, down = room
    top, right, bottom, left = (each / 2.0 for each in widths)
    inner_across, inner_down = across - left - right, down - top - bottom
    if inner_across <= 0.0 or inner_down <= 0.0:
        return
    path = band.traced(x + left, y + top, inner_across, inner_down, inset(radii, top, right, bottom, left))
    pattern = _fitted(path.length(), width, style)
    with graphics.state():
        graphics.stroke(paint)
        graphics.stroke_width(width)
        graphics.stroke_linecap("round" if pattern is not None and pattern[0] == _DOT else "butt")
        graphics.stroke_dasharray(pattern)
        graphics.path(path)


def _lay(row: _native.Path, room, side: int, width: float, style: str) -> None:
    """Adds the dashes or the dots of one straight side to ``row``, one at each end of it."""
    x, y, across, down = room
    level = side % 2 == 0
    length = across if level else down
    dash, gap = _sizes(width, style)
    if length <= dash:
        dash, count = length, 1
    else:
        # A dash at each end leaves one gap fewer than there are dashes.
        count = max(2, round((length + gap) / (dash + gap)))
        while count > 2 and count * dash > length:
            count -= 1
    step = (length - dash) / (count - 1) if count > 1 else 0.0
    if step < dash and count > 1:
        # Two that would meet are one line.
        dash, count = length, 1
    round_ = style == "dotted" and width >= _ROUND and dash == width
    for index in range(count):
        along = step * index
        left, top = ((x + along, y if side == 0 else y + down - width) if level
                     else (x if side == 3 else x + across - width, y + along))
        if round_:
            row.extend(_native.Path.circle(left + width / 2.0, top + width / 2.0, width / 2.0))
        elif level:
            row.extend(_native.Path.rect(left, top, dash, width))
        else:
            row.extend(_native.Path.rect(left, top, width, dash))
