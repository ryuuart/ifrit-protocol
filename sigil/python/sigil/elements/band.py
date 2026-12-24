"""Bands: lines of a width that run along an outline, on it or to one side of it.

A band lies between two distances from an outline, less than zero being
inside it. Along the outline of a box the line in the middle of the band
is an outline itself, so the band is that line stroked. Along any other
path it is what a line along the path covers on the side the band is on:
twice as wide, and cut to that side.
"""

from __future__ import annotations

from typing import Callable

from sigil import _native
from sigil.draw import Graphics
from .outline import Cut, grown, hole, outline

__all__ = ["along", "middle", "outside", "traced"]

# How far along its handles stand from the ends of a quarter of an ellipse
# drawn as one cubic curve, as a share of its radius.
_QUARTER = 0.5522847498307936

#: Draws a line along a path, so many units wide.
Line = Callable[[_native.Path, float], None]


def _pairs(radii) -> tuple:
    listed = radii if isinstance(radii, tuple) else (radii,) * 4
    return tuple(radius if isinstance(radius, tuple) else (radius, radius) for radius in listed)


def traced(x: float, y: float, width: float, height: float, radii=0.0) -> _native.Path:
    """A rounded rectangle's outline from where SVG starts one: the left end of the top side, then clockwise.

    One whose corners are cut otherwise starts at its top left corner, where the left side ends.
    """
    if isinstance(radii, Cut):
        return outline(x, y, width, height, radii)
    right, foot = x + width, y + height
    (tl_across, tl_down), (tr_across, tr_down), (br_across, br_down), (bl_across, bl_down) = _pairs(radii)
    path = _native.Path()
    path.move_to(x + tl_across, y)
    # Each side, then the corner it runs into: the corner's point, and the way into it and out of it.
    for end_x, end_y, corner_x, corner_y, in_x, in_y, out_x, out_y in (
            (right - tr_across, y, right, y, tr_across, 0.0, 0.0, tr_down),
            (right, foot - br_down, right, foot, 0.0, br_down, -br_across, 0.0),
            (x + bl_across, foot, x, foot, -bl_across, 0.0, 0.0, -bl_down),
            (x, y + tl_down, x, y, 0.0, -tl_down, tl_across, 0.0)):
        rounded = (in_x or in_y) and (out_x or out_y)
        last = corner_x == x and corner_y == y
        # The last side of a square corner is the closing line.
        if rounded or not last:
            path.line_to(end_x, end_y)
        if rounded:
            path.bezier_curve_to(end_x + in_x * _QUARTER, end_y + in_y * _QUARTER,
                                 corner_x + out_x * (1.0 - _QUARTER), corner_y + out_y * (1.0 - _QUARTER),
                                 corner_x + out_x, corner_y + out_y)
    path.close()
    return path


def middle(width: float, height: float, radii, near: float, far: float) -> tuple[_native.Path, bool] | None:
    """The line in the middle of the band from ``near`` to ``far`` round a box, and whether it is to be cut to the box.

    ``None`` where the band leaves no room inside the box, so no line is
    in the middle of it. A line inside is cut to the box where a corner
    is rounded by less than half the line's width, whose own edge would be
    square there.
    """
    by = (near + far) / 2.0
    if width + 2 * near <= 0.0 or height + 2 * near <= 0.0:
        return None
    sharp = by < 0.0 and any(0.0 < radius < -by for pair in _pairs(radii) for radius in pair)
    return traced(-by, -by, width + 2 * by, height + 2 * by, grown(radii, by) if by else radii), sharp


def outside(path: _native.Path, reach: float) -> _native.Path:
    """Everything within ``reach`` of ``path``'s bounds that is not inside it."""
    left, top, right, bottom = path.bounds()
    around = _native.Path.rect(left - reach, top - reach, right - left + 2 * reach, bottom - top + 2 * reach)
    around.extend(hole(path))
    return around


def along(graphics: Graphics, path: _native.Path, near: float, far: float, line: Line, corner: float = 4.0) -> None:
    """Paints the band from ``near`` to ``far`` of ``path`` with ``line``, less than zero being inside the path.

    ``corner`` is how many times its half width a line may stand out from
    the path where it turns.
    """
    if near == -far:
        line(path, 2 * far)
        return
    if near < 0.0 < far:
        along(graphics, path, near, 0.0, line, corner)
        along(graphics, path, 0.0, far, line, corner)
        return
    inside = far <= 0.0
    close, wide = (-far, -near) if inside else (near, far)
    with graphics.layer(clip=path if inside else outside(path, wide * max(corner, 2.0) + 1.0)):
        if close <= 0.0:
            line(path, 2 * wide)
            return
        with graphics.layer():
            line(path, 2 * wide)
            with graphics.layer(blend_mode="destination-out"), graphics.state():
                graphics.no_fill()
                graphics.stroke_dasharray(None)
                graphics.stroke("#000000")
                graphics.stroke_width(2 * close)
                graphics.path(path)
