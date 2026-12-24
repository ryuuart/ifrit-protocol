"""Shadows: what a box casts round itself or into itself, and what text casts.

A :class:`Shadow` is a value in CSS's words. ``box_shadow`` takes one, or
a list whose first is painted over the rest, and paints them with the
element's own box: a shadow cast outward lies beneath the background and shows
only outside the box, so a box whose background is see-through has no shadow
behind it; one cast ``inset`` lies over the background, inside the border, and
under whatever the element holds. An element whose outline is a shape
casts the shape, outward and inward alike, with no spread: only a box is
grown or shrunk. ``text_shadow`` takes the same value and
is cast by each glyph of the text set under the element that states it.
"""

from __future__ import annotations

from dataclasses import dataclass

from sigil import _native
from sigil import color as colors
from sigil import _length as lengths
from sigil.draw import Graphics
from sigil.geometry import coefficients
from .outline import grown, hole, outline, uniform

__all__ = ["LENGTHS", "Shadow", "box_shadows", "cast", "cast_inset", "cast_inset_path", "cast_path", "text_shadows"]

#: The parts of a :class:`Shadow` that are lengths.
LENGTHS = ("x", "y", "blur", "spread")


@dataclass(frozen=True)
class Shadow:
    """One shadow: where it falls, how soft it is, and its colour.

    ``x`` and ``y`` are how far it falls across and down. ``blur`` is
    CSS's blur radius: the shadow's edge fades over about that length
    either side of where a sharp one would end. ``spread`` grows the
    shadow on every side before it is blurred, or shrinks it when
    negative. ``inset`` casts it into the box in place of round it.

    Each of the four is a length: a number of units, or text such as
    ``"2pt"`` or ``"0.1em"``. A point is read into units here; an em or a
    rem stays as it was written until the element that declares the
    shadow is placed, and is then times that element's type.
    """

    x: float | str = 0.0
    y: float | str = 0.0
    blur: float | str = 0.0
    spread: float | str = 0.0
    color: object = "#000000"
    inset: bool = False

    def __post_init__(self):
        for name in LENGTHS:
            value = getattr(self, name)
            takes = (f"a shadow's {name} is a length: a number, or text such as '2px', '2pt', '0.1em' or '0.1rem', "
                     f"not {value!r}")
            try:
                read = lengths.read(name, value)
            except TypeError:
                raise TypeError(takes) from None
            except ValueError as problem:
                raise ValueError(f"{takes}: {problem}") from None
            object.__setattr__(self, name, read)
        if lengths.resolved(self.blur, 1.0, 1.0) < 0:
            raise ValueError(f"a shadow's blur is zero or more, not {self.blur!r}")
        try:
            colors.rgba(self.color)
        except (TypeError, ValueError) as problem:
            raise ValueError(f"a shadow's color is a colour, not {self.color!r}: {problem}") from None
        if not isinstance(self.color, str):
            # A list of numbers stays the sketch's to edit, so the shadow holds a tuple of them.
            object.__setattr__(self, "color", tuple(self.color))

    @property
    def std_deviation(self) -> float:
        """The standard deviation of the Gaussian the blur radius stands for."""
        return self.blur / 2.0


def _shadows(name: str, value) -> tuple[Shadow, ...]:
    listed = (value,) if isinstance(value, Shadow) else tuple(value) if isinstance(value, (tuple, list)) else None
    if listed is None or not all(isinstance(shadow, Shadow) for shadow in listed):
        raise TypeError(f"'{name}' takes a Shadow or a list of them, not {value!r}")
    return listed


def box_shadows(name: str, value) -> tuple[Shadow, ...]:
    """What ``box_shadow`` was given, as shadows in the order they were listed."""
    return _shadows(name, value)


def text_shadows(name: str, value) -> tuple[Shadow, ...]:
    """What ``text_shadow`` was given. A glyph casts no shadow inward and has no spread."""
    listed = _shadows(name, value)
    for shadow in listed:
        if shadow.inset or lengths.resolved(shadow.spread, 1.0, 1.0):
            raise ValueError(f"'{name}' takes shadows with no spread and no inset: a glyph casts its own shape")
    return listed


def cast(graphics: Graphics, shadows, width: float, height: float, radii) -> None:
    """Paints the shadows a box ``width`` by ``height`` casts outward, the first listed on top.

    The box's top left corner is the origin and ``radii`` round its
    corners. Each shadow is confined to what lies outside the box.
    """
    box = outline(0.0, 0.0, width, height, radii)
    for shadow in reversed(shadows):
        if shadow.inset:
            continue
        left, top = shadow.x - shadow.spread, shadow.y - shadow.spread
        across, down = width + 2 * shadow.spread, height + 2 * shadow.spread
        if across <= 0.0 or down <= 0.0:
            continue
        rounded = grown(radii, shadow.spread)
        # Everything the shadow can reach, with the box cut out of it: the
        # box runs the other way round, so the non-zero rule leaves it empty.
        reach = 3.0 * shadow.std_deviation + 1.0
        outside = _native.Path.rect(left - reach, top - reach, across + 2 * reach, down + 2 * reach)
        outside.extend(box.reversed())
        radius = uniform(rounded)
        if radius is not None and shadow.std_deviation > 0.0:
            graphics.picture.blurred_rect(left, top, across, down, radius, shadow.std_deviation, shadow.color,
                                          coefficients(graphics.transform), outside, False)
            continue
        # Corners that differ have no closed form: the outline is filled and
        # blurred as a layer. So is a sharp shadow, whose edge is then
        # smoothed as any other filled outline's is.
        with graphics.state(), graphics.layer(clip=outside):
            graphics.no_stroke()
            graphics.fill(shadow.color)
            with graphics.layer(blur=shadow.std_deviation or None):
                graphics.path(outline(left, top, across, down, rounded))


def cast_inset(graphics: Graphics, shadows, inside: tuple[float, float, float, float], radii) -> None:
    """Paints the shadows cast into a box, the first listed on top.

    ``inside`` is the room within the box's border, ``(x, y, width,
    height)`` from the box's corner, and ``radii`` round its corners. Each
    shadow is everything but that room moved and shrunk, confined to the
    room.
    """
    x, y, width, height = inside
    if width <= 0.0 or height <= 0.0:
        return
    room = outline(x, y, width, height, radii)
    for shadow in reversed(shadows):
        if not shadow.inset:
            continue
        left, top = x + shadow.x + shadow.spread, y + shadow.y + shadow.spread
        across, down = width - 2 * shadow.spread, height - 2 * shadow.spread
        if across <= 0.0 or down <= 0.0:
            # Nothing of the room is left unshadowed.
            with graphics.state():
                graphics.no_stroke()
                graphics.fill(shadow.color)
                graphics.path(room)
            continue
        shrunk = grown(radii, -shadow.spread)
        radius = uniform(shrunk)
        if radius is not None and shadow.std_deviation > 0.0:
            graphics.picture.blurred_rect(left, top, across, down, radius, shadow.std_deviation, shadow.color,
                                          coefficients(graphics.transform), room, True)
            continue
        reach = 3.0 * shadow.std_deviation + abs(shadow.x) + abs(shadow.y) + 1.0
        frame = _native.Path.rect(x - reach, y - reach, width + 2 * reach, height + 2 * reach)
        frame.extend(outline(left, top, across, down, shrunk).reversed())
        with graphics.state(), graphics.layer(clip=room):
            graphics.no_stroke()
            graphics.fill(shadow.color)
            with graphics.layer(blur=shadow.std_deviation or None):
                graphics.path(frame)


def _unspread(shadow: Shadow) -> None:
    if shadow.spread:
        raise ValueError("a shadow cast by a shape other than the box takes no spread: only a box is grown or shrunk")


def cast_path(graphics: Graphics, shadows, path: _native.Path) -> None:
    """Paints the shadows an outline that is a path casts outward, the first listed on top.

    Each is the outline moved and blurred, confined to what lies outside
    the outline where it stands.
    """
    left, top, right, bottom = path.bounds()
    against = hole(path)
    for shadow in reversed(shadows):
        if shadow.inset:
            continue
        _unspread(shadow)
        reach = 3.0 * shadow.std_deviation + abs(shadow.x) + abs(shadow.y) + 1.0
        outside = _native.Path.rect(left - reach, top - reach, right - left + 2 * reach, bottom - top + 2 * reach)
        outside.extend(against)
        with graphics.state(), graphics.layer(clip=outside):
            graphics.no_stroke()
            graphics.fill(shadow.color)
            graphics.translate(shadow.x, shadow.y)
            with graphics.layer(blur=shadow.std_deviation or None):
                graphics.path(path)


def cast_inset_path(graphics: Graphics, shadows, path: _native.Path) -> None:
    """Paints the shadows cast into an outline that is a path, the first listed on top.

    Each is everything but the outline moved, blurred, and confined to the
    outline where it stands.
    """
    left, top, right, bottom = path.bounds()
    against = hole(path)
    for shadow in reversed(shadows):
        if not shadow.inset:
            continue
        _unspread(shadow)
        reach = 3.0 * shadow.std_deviation + abs(shadow.x) + abs(shadow.y) + 1.0
        frame = _native.Path.rect(left - reach, top - reach, right - left + 2 * reach, bottom - top + 2 * reach)
        frame.extend(against.transformed([1.0, 0.0, 0.0, 1.0, shadow.x, shadow.y]))
        with graphics.state(), graphics.layer(clip=path):
            graphics.no_stroke()
            graphics.fill(shadow.color)
            with graphics.layer(blur=shadow.std_deviation or None):
                graphics.path(frame)
