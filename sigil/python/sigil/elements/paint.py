"""Painting placed elements through the drawing verbs.

An element is painted by a list of steps, each a function of a
:class:`~sigil.Graphics`, whose origin is the top left corner of the box
being painted and which starts in the element's colour and type, and the
:class:`~sigil.elements.Placed` element. Nothing here decides where a box
is or what it declares: a step reads a placed element and draws.

An element that states no ``paint`` is painted by two steps, and then
what it holds is painted over them, back to front:

1. :func:`box`, the box as it declares it: the shadows it casts outward,
   its background, the shadows cast into it, and its border;
2. :func:`content`, what the element shows, which is its kind's: text, an
   image, a canvas.

What it holds is a step as well, :func:`children`, and two more lie over
it: :func:`strokes`, the strokes the element declares, and
:func:`outline`, its outline. A list that names one of the three says
where among the steps it is painted, so a step after it lies over it; the
ones a list does not name are painted after everything in it, in this
order. A step whose ``paints_children`` is true paints what the element
holds in a way of its own, and stands for :func:`children`.

Every part of :func:`box` follows the element's outline, which is its box
with the corners rounded unless the element declares a ``border_shape``. The
parts are steps of their own too, each given what it paints, so a
``paint`` list states them one by one, puts a step of the author's
between them, or hands one of them another shape: :func:`shadow`,
:func:`fill`, :func:`border` and :func:`stroke`; :func:`bevel` lights an
element's edge by two shadows cast into it. :func:`layer` paints any
steps apart and lays them down as one, blended, faded or cut to the
outline.

The whole is painted where the element's transform puts it and, when it
is faded, blended, blurred, filtered or masked, apart as one group.

A tree keeps what it painted, each part of an element apart from the
others and from its own top left corner: its box, its content, its strokes
and outline, and the edge what it holds is cut to. A part is drawn again
only when something it is drawn from is another, and where and how the
element stands is in none of them, so one that is moved, turned or faded
is not drawn again, nor is what stands beside or round one that changed.
Steps of an author's own are run in every paint, and so is the content of
an element whose kind says it is volatile and a part that shows a
composition; in a sketch that is a function, the function of a canvas is run
again only once something it read is another. :mod:`~sigil.elements.drawing` has the parts drawn and keeps
them; the steps here draw.
"""

from __future__ import annotations

import math
from contextlib import nullcontext
from typing import Any, Callable, TypeAlias

from sigil import _angle as angles
from sigil import _laid as laying
from sigil import _length as lengths
from sigil import _native
from sigil import color as colors
from sigil._reports import about
from sigil.draw import Graphics
from sigil.geometry import coefficients
from . import edging, ink
from . import border as borders
from . import outline as outlines
from . import shadow as shadows
from . import stroke as lines
from .outline import Shape, corners, grown, inset
from .placed import Placed
from .style import TYPE

__all__ = ["Shape", "Step", "USUAL", "bevel", "border", "box", "children", "clips", "content", "content_outline", "fill", "layer", "outline",
           "shadow", "shown", "started", "stroke", "strokes", "subtree"]

#: One mark of an element: the paints that stand in it side by side, and what draws it. One with none is in no paint
#: that a graphics is asked for as it is: a shadow, fills blended into one another, what is behind the words of a text.
_Mark: TypeAlias = tuple[tuple, Callable[[Graphics], object]]

#: A step of an element's painting: a function of the graphics and the placed element, whose answer is not read.
Step: TypeAlias = Callable[[Graphics, Placed], object]

# What an element that is not faded, blended or blurred is painted inside.
_UNGROUPED = nullcontext()


def started(graphics: Graphics, placed: Placed) -> None:
    """Has a graphics fill with an element's colour and set text in its type, as drawing of an author's own starts."""
    graphics.fill(placed.color)
    graphics.text_style(**{name: value for name, value in placed.inherited.items() if name in TYPE})


def shown(placed: Placed) -> bool:
    """Whether an element is painted at all: one its layout leaves out of the picture is not, nor what it holds."""
    return getattr(placed.settings, "display", None) != "none"


def subtree(graphics: Graphics, placed: Placed, origin: tuple[float, float] = (0.0, 0.0)) -> None:
    """Paints an element and everything in it. ``origin`` is where the box it is in stands.

    It is painted from what the tree keeps of it. The settings in force on
    the graphics, such as a stroke's width or a dash, reach what an author
    drew in it, the ``paint=`` steps and the kinds of an author's own, which
    start with them and are drawn again for this call alone; the box, the
    text and the lines of an element are drawn as they always are.
    """
    if shown(placed):
        placed._tree._drawing.subtree(graphics, placed, origin)


def _over(graphics: Graphics, placed: Placed, steps: tuple) -> None:
    """Paints the strokes and the outline over what an element holds, each unless one of its ``steps`` already did."""
    own = placed.own
    if "stroke" in own and strokes not in steps:
        strokes(graphics, placed)
    if ("outline_color" in own or "outline_style" in own) and outline not in steps:
        outline(graphics, placed)


# What lets what an element holds run over it, along one direction.
_UNCUT = (None, "visible")
_UNCLIPPED = (False, False)

# How far a cut along one direction only reaches along the other, in units
# either way from the box, the last further than anything an element holds
# is painted.
# workaround: the renderer places a line in single precision from its two
# ends, so a line whose ends lie far beyond the pixels it crosses is placed
# there only to within a fraction of a pixel, which antialiasing shows. A
# cut's edges are drawn through a point at each of these distances, each
# eight times the last, so the stretch of an edge that crosses the surface
# ends no more than eight times further out than it begins.
_REACHES = tuple(8.0 ** power for power in range(1, 8))


def clips(placed: Placed) -> tuple[bool, bool]:
    """Whether what an element holds is cut off where it runs over, across and down.

    ``overflow_x`` and ``overflow_y`` say it for one direction each and
    ``overflow`` for both where they say nothing. As in CSS, ``clip`` cuts
    in its own direction alone, and ``hidden`` or ``scroll`` in either
    direction cuts in both.
    """
    settings = placed.settings
    overflow = getattr(settings, "overflow", None)
    across = getattr(settings, "overflow_x", None) or overflow
    down = getattr(settings, "overflow_y", None) or overflow
    if across is None and down is None or across in _UNCUT and down in _UNCUT:
        return _UNCLIPPED
    if across in _UNCUT or across == "clip":
        if down in _UNCUT or down == "clip":
            return (across == "clip", down == "clip")
    return (True, True)


def _cut(placed: Placed) -> _native.Path:
    """The edge what an element that :func:`clips` holds is cut to, from its box's top left corner.

    It is the room inside the element's border, rounded as far as the
    box's corners reach in, as CSS cuts to the padding edge; an element
    that declares a shape cuts to the shape. Cut in one direction alone,
    it is that room's two sides in that direction, reaching as far as
    :data:`_REACHES` says in the other.
    """
    across, down = clips(placed)
    if "border_shape" in placed.own and across and down:
        return outlines.of(placed)
    width, height = placed.place[2:4]
    top, right, bottom, left = placed.border
    inner_width, inner_height = max(0.0, width - left - right), max(0.0, height - top - bottom)
    if not across:
        return _band(top, top + inner_height, width, lambda along, side: (along, side))
    if not down:
        return _band(left, left + inner_width, height, lambda along, side: (side, along))
    return outlines.outline(left, top, inner_width, inner_height,
                            inset(corners(placed, width, height), top, right, bottom, left))


def _band(near: float, far: float, extent: float, point) -> _native.Path:
    """The room between two sides, ``near`` and ``far``, reaching every way along them from a box ``extent`` long.

    ``point(along, side)`` places a point ``along`` the sides on the side
    standing at ``side``. Each side is drawn through the box's two ends and
    a point at each of :data:`_REACHES` beyond them.
    """
    along = [-reach for reach in reversed(_REACHES)] + [0.0, extent] + [extent + reach for reach in _REACHES]
    path = _native.Path()
    path.move_to(*point(along[0], near))
    for each in along[1:]:
        path.line_to(*point(each, near))
    for each in reversed(along):
        path.line_to(*point(each, far))
    path.close()
    return path


def _cuts_content(placed: Placed) -> bool:
    """Whether an element's content is cut to less than its room by a rounded corner or a shape."""
    return bool(placed.own.get("border_radius")) or "border_shape" in placed.own


def content_outline(placed: Placed) -> _native.Path:
    """The room an element's content is cut to, as a path.

    For a box it is the room inside the border and padding, rounded as far
    as the box's corners reach in. An element that declares a shape cuts
    its content to that shape.
    """
    if "border_shape" in placed.own:
        return outlines.of(placed)
    width, height = placed.place[2:4]
    x, y, inner_width, inner_height = placed.inner
    edges = [border + padding for border, padding in zip(placed.border, placed.padding)]
    return outlines.outline(x, y, inner_width, inner_height, inset(corners(placed, width, height), *edges))


# -- the steps ---------------------------------------------------------


def box(graphics: Graphics, placed: Placed) -> None:
    """An element's box as it declares it: its ``box_shadow``, its ``background``, and its border.

    Of several fills the first listed lies on top, and each meets those
    beneath it as ``background_blend_mode`` says and nothing beneath the
    element, a shorter list of blends being repeated.
    Each follows the element's outline. A box's border follows its rounded
    corners on both its edges: the outer is the box's own outline and the
    inner stands in from it by the border's width on each side.
    """
    for _, draw in _marks(placed):
        draw(graphics)


def _marks(placed: Placed) -> list[_Mark]:
    """The marks of an element's box as it declares it, the lowest first.

    :func:`box` draws one after the other. Whoever prints an element in
    something else than its colours goes by the same list, and tells by the
    paints of a mark what that is to be.
    """
    own = placed.own
    marks: list[_Mark] = []
    cast = own.get("box_shadow", ())
    if cast:
        marks.append(((), lambda graphics: _cast(graphics, placed, cast, None, False)))
    filled = own.get("background")
    if filled is not None:
        listed = ink.several(filled)
        if listed and "background_blend_mode" in own:
            marks.append(((), lambda graphics: _background(graphics, placed, filled, own["background_blend_mode"])))
        else:
            for each in reversed(filled) if listed else (filled,):
                marks.append(((placed.color if each == ink.CURRENT else each,),
                              lambda graphics, each=each: _background(graphics, placed, each, _UNBLENDED)))
    if cast:
        marks.append(((), lambda graphics: _cast(graphics, placed, cast, None, True)))
    edges = borders.drawn(own)
    if edges is not None:
        marks.append((tuple(placed.color if each == ink.CURRENT else each for each in edges[0]),
                      lambda graphics: _border(graphics, placed, *edges, None, None)))
    return marks


def content(graphics: Graphics, placed: Placed) -> None:
    """What the element shows, painted by its kind: a text's lines, an image's source, a canvas's drawing."""
    kind = placed.element.kind
    if not kind._sets_out:
        started(graphics, placed)
    kind.paint(graphics, placed)


def children(graphics: Graphics, placed: Placed) -> None:
    """What the element holds, back to front, cut to the room inside its border where it cuts off what runs over.

    An element's steps are painted under what it holds unless this is
    among them: a step listed after it lies over what the element holds.
    A step that calls this itself, to paint what the element holds in its
    own way, has an attribute ``paints_children`` that is true, and what
    the element holds is not painted again after it. The settings in force
    on the graphics reach what it holds as :func:`subtree` says.
    """
    if placed.children:
        placed._tree._drawing.children(graphics, placed)


def strokes(graphics: Graphics, placed: Placed) -> None:
    """The strokes the element declares along its outline, the first listed on top."""
    listed = lines.declared(placed.own)
    if listed:
        try:
            lines.draw(graphics, placed, listed)
        except Exception as problem:
            raise about(problem, "stroke")


def outline(graphics: Graphics, placed: Placed) -> None:
    """The element's outline as it declares it: a line round its edge, ``outline_offset`` away.

    Round a box its corners are rounded as much more as it stands outside
    them, and a square corner stays square.
    """
    stated = borders.outlined(placed.own)
    across, down = placed.place[2:4]
    if stated is None or across <= 0 or down <= 0:
        return
    color, style, width, offset = stated
    paint = placed.color if color == ink.CURRENT else color
    if not _boxed(placed, None):
        edging.edged_path(graphics, outlines.of(placed), offset, offset + width, paint, style)
        return
    # An outline that stands inside a box comes no further in than its middle.
    aside, above = max(offset, -across / 2) + width, max(offset, -down / 2) + width
    edging.edged(graphics, (-aside, -above, across + 2 * aside, down + 2 * above),
                 grown(corners(placed, across, down), max(aside, above)), (width,) * 4, (paint,) * 4, (style,) * 4)


#: The steps that paint an element which states no ``paint`` of its own.
#: What it holds, its strokes and its outline are painted after them.
USUAL: tuple[Step, ...] = (box, content)


def fill(paint: Any, shape: Shape | None = None) -> Step:
    """A step that fills the element's outline with ``paint``, which is whatever ``background`` takes, a list among them.

    Given a ``shape`` it fills that in the element's box, whatever the
    element's own outline is. A function given for a shape is the same
    shape for as long as it is the same function, so one written in place
    is another every time it is described.
    """
    paint = ink.fills("fill", paint)
    if shape is not None:
        outlines.shape("shape", shape)

    def step(graphics: Graphics, placed: Placed) -> None:
        _fills(graphics, placed, paint, shape, _UNBLENDED)

    return step


def _units(name: str, value, takes: str | None = None) -> float:
    """A length a step is given, in units; where ``takes`` says what it is, one of zero or more.

    An em or a rem is times the type of the element that declares it, and
    a step declares nothing, so one is refused.
    """
    amount = lengths.read(name, value, relative=False)
    return amount if takes is None else lengths.ranged(name, amount, takes, value, least=0.0)


def border(color: Any, width: float | str | None = None, *, shape: Shape | None = None, style: str = "solid") -> Step:
    """A step that paints a border in ``color`` just inside the element's outline, in any style ``border_style`` has.

    ``color`` is a colour or a paint, as ``border_color`` takes one. With
    no ``width`` the border is as wide on each side as layout made it; a
    ``width`` is one width on every side, in units, px or pt or by a name
    such as ``"thin"``, and takes no room in layout. Given a ``shape`` the
    border runs inside that in the element's box. Round a shape that is
    not the box a border is one width on every side.
    """
    color = ink.read("border_color", color)
    if width is not None:
        width = _units("border_width", borders.WIDTHS.get(width, width) if isinstance(width, str) else width,
                       "a width of zero or more")
    if shape is not None:
        outlines.shape("shape", shape)
    style = borders.style("border_top_style", style)

    def step(graphics: Graphics, placed: Placed) -> None:
        if style != "none":
            _border(graphics, placed, (color,) * 4, (style,) * 4, width, shape)

    return step


def stroke(paint: Any = ink.CURRENT, width: float = 1.0, *, linecap: str = "butt", linejoin: str = "miter",
           miterlimit: float = 4.0, dasharray=(), dashoffset: float = 0.0, start: float = 0.0, end: float = 1.0,
           corners: float | None = None, align: str = "center", shape: Shape | None = None) -> Step:
    """A step that draws one line along the element's outline, each option that of :class:`~sigil.elements.Stroke`.

    Given a ``shape`` the line runs along that in the element's box. Its
    lengths are units, px or pt: an em or a rem is times the type of the
    element that declares it, and a step declares nothing.
    """
    if shape is not None:
        outlines.shape("shape", shape)
    one = lines.Stroke(paint, width, linecap, linejoin, miterlimit, dasharray, dashoffset, start, end, corners,
                       align)
    for part in lines.LENGTHS:
        if lengths.unresolved(getattr(one, part)):
            raise ValueError(f"a stroke a step paints is in units, px or pt, not {getattr(one, part)!r}: "
                             f"an em or a rem is times the type of an element that declares it")

    def step(graphics: Graphics, placed: Placed) -> None:
        lines.draw(graphics, placed, (one,), shape)

    return step


def shadow(*cast: shadows.Shadow, shape: Shape | None = None) -> Step:
    """A step that paints shadows of the element's outline, the first given on top.

    One cast outward shows only outside the outline, and one cast
    ``inset`` only inside it, so a list places each where it belongs: the
    first beneath a fill and the second over it. Given a ``shape`` the
    shadows are that shape's in the element's box. A shape that is not
    the box casts a shadow with no spread. The shadows' lengths are units,
    px or pt: an em or a rem is times the type of the element that
    declares it, and a step declares nothing, so one is refused.
    """
    listed = shadows.box_shadows("shadow", cast)
    # A step is painted as it was made, so its lengths are units already.
    for one in listed:
        for part in shadows.LENGTHS:
            if isinstance(getattr(one, part), str):
                raise ValueError(f"a shadow a step paints is in units, px or pt, not {getattr(one, part)!r}: "
                                 f"an em or a rem is times the type of an element that declares it")
    if shape is not None:
        outlines.shape("shape", shape)

    def step(graphics: Graphics, placed: Placed) -> None:
        _cast(graphics, placed, listed, shape, False)
        _cast(graphics, placed, listed, shape, True)

    return step


# The step a bevel is painted by, whose name is its own shadow's there.
_shadow = shadow


def bevel(*, depth: float | str = 1.0, size: float | str = 2.0, azimuth: float | str = "225deg", highlight="#ffffffb3",
          shadow="#00000080", shape: Shape | None = None) -> Step:
    """A step that lights the edge of the element's outline from one side, as if it were raised.

    It is two shadows cast into the outline, away from each other: the
    edge toward the light is drawn in ``highlight`` and the one away from
    it in ``shadow``. The light comes from ``azimuth``, clockwise from the
    right, so ``"225deg"`` is the top left. ``depth`` is how far in each
    is cast and ``size`` how far its edge fades, as a shadow's ``blur``,
    both in units, px or pt.
    Nothing but the outline is read, so what the element holds has no
    edge of its own: :func:`sigil.filters.bevel` raises that too.
    """
    turned = angles.read("azimuth", azimuth)
    depth, size = _units("depth", depth), _units("size", size, "a length of zero or more")
    for name, color in (("highlight", highlight), ("shadow", shadow)):
        try:
            colors.rgba(color)
        except (TypeError, ValueError) as problem:
            raise type(problem)(f"'{name}' takes a colour, not {color!r}: {problem}") from None
    across, down = depth * math.cos(turned), depth * math.sin(turned)
    return _shadow(shadows.Shadow(across, down, size, color=shadow, inset=True),
                   shadows.Shadow(-across, -down, size, color=highlight, inset=True), shape=shape)


def layer(*steps: Step, opacity: float = 1.0, blend_mode: str = "normal", blur: float | str | None = None,
          clip: Shape | bool | None = None) -> Step:
    """A step that paints others apart, then composites them as one, each option that of :meth:`sigil.Graphics.layer`.

    ``opacity`` and ``blur`` are as an element declares them: an opacity
    is held to 0 to 1, and a blur is a length, in units, px or pt.
    ``blend_mode`` is how they meet what the steps before painted. ``clip``
    cuts them: ``True`` to the element's outline, and a shape, as
    ``shape`` takes one, to that in the element's box.
    """
    for one in steps:
        if not callable(one):
            raise TypeError(f"a layer holds steps, each a function of a graphics and the placed element, not {one!r}")
    if clip is not None and clip is not True:
        outlines.shape("clip", clip)
    opacity = min(1.0, max(0.0, lengths.number("opacity", opacity)))
    if blur is not None:
        blur = _units("blur", blur, "a blur of zero or more")
    # A layer blends the ways there are: another is refused where it is written.
    _native.Picture().push(opacity=opacity, blend_mode=blend_mode, blur=blur)

    def step(graphics: Graphics, placed: Placed) -> None:
        cut = None if clip is None else outlines.of(placed, None if clip is True else clip)
        with graphics.layer(opacity=opacity, blend_mode=blend_mode, blur=blur, clip=cut):
            for one in steps:
                with graphics.state():
                    one(graphics, placed)

    step.steps = steps
    return step


def _named(steps: tuple) -> tuple:
    """The steps a list names, those a :func:`layer` in it holds among them."""
    return tuple(each for step in steps for each in (step, *_named(getattr(step, "steps", ()))))


# -- how each part is painted -----------------------------------------


def _boxed(placed: Placed, shape) -> bool:
    """Whether the outline a part follows is the element's box."""
    return shape is None and "border_shape" not in placed.own


# How fills meet where nothing says.
_UNBLENDED = ("normal",)


def _fills(graphics: Graphics, placed: Placed, filled, shape, blends: tuple) -> None:
    """Fills an outline with one fill, or with each of a list of them, the first on top."""
    if not ink.several(filled):
        _fill(graphics, placed, filled, shape)
        return
    named = [blends[index % len(blends)] for index in range(len(filled))]
    # The lowest has nothing beneath it to meet.
    named[-1:] = _UNBLENDED if named else ()
    # Set apart as one group, so that a blend meets the fills beneath it and nothing beneath the element.
    with graphics.layer() if named.count("normal") < len(named) else _UNGROUPED:
        for paint, blend in zip(reversed(filled), reversed(named)):
            with graphics.layer(blend_mode=blend) if blend != "normal" else _UNGROUPED:
                _fill(graphics, placed, paint, shape)


def _background(graphics: Graphics, placed: Placed, filled, blends: tuple) -> None:
    try:
        _fills(graphics, placed, filled, None, blends)
    except Exception as problem:
        # It may be a function, which is asked only here, as each other part that takes one is.
        raise about(problem, "background")


def _fill(graphics: Graphics, placed: Placed, filled, shape) -> None:
    width, height = placed.place[2:4]
    if width <= 0 or height <= 0:
        return
    path = outlines.of(placed, shape)
    paint, placing = laying.laid(placed.color if filled == ink.CURRENT else filled, width, height, placed.color)
    if placing is None:
        graphics.no_stroke()
        graphics.fill(paint)
        # As CSS fills a box, whatever fill rule the drawing round it has.
        paint, placing = graphics._paint_against(paint, width, height, None if _boxed(placed, shape) else path.bounds())
        graphics.picture.fill(path, paint, coefficients(graphics.transform), False, placing)
    else:
        # A paint with a placing of its own is recorded with it: the
        # outline stays where the box is and only the paint is moved.
        graphics.picture.fill(path, graphics._ink(paint), coefficients(graphics.transform), False, coefficients(placing))


def _cast(graphics: Graphics, placed: Placed, cast, shape, inward: bool) -> None:
    """Paints the shadows among ``cast`` that fall ``inward``, or those that fall outside."""
    if any(shadow.inset == inward for shadow in cast):
        graphics._in_its_colors(lambda: _shadows(graphics, placed, cast, shape, inward))


def _shadows(graphics: Graphics, placed: Placed, cast, shape, inward: bool) -> None:
    width, height = placed.place[2:4]
    if not _boxed(placed, shape):
        if width > 0 and height > 0:
            (shadows.cast_inset_path if inward else shadows.cast_path)(graphics, cast, outlines.of(placed, shape))
        return
    radius = corners(placed, width, height)
    if not inward:
        # A box with no room still casts what its spread grows it to.
        shadows.cast(graphics, cast, max(0.0, width), max(0.0, height), radius)
        return
    # A shadow cast into a box falls on the room inside its border.
    top, right, bottom, left = placed.border
    shadows.cast_inset(graphics, cast, (left, top, width - left - right, height - top - bottom),
                       inset(radius, top, right, bottom, left))


def _border(graphics: Graphics, placed: Placed, colors: tuple, styles: tuple, width, shape) -> None:
    across, down = placed.place[2:4]
    if across <= 0 or down <= 0:
        return
    widths = placed.border if width is None else (width,) * 4
    if max(widths) <= 0.0:
        return
    paints = tuple(placed.color if color == ink.CURRENT else color for color in colors)
    if _boxed(placed, shape):
        edging.edged(graphics, (0.0, 0.0, across, down), corners(placed, across, down), widths, paints, styles)
        return
    top = widths[0]
    if widths.count(top) != 4:
        raise ValueError("a border round a shape other than the box is one width on every side, "
                         "not {:g}, {:g}, {:g} and {:g}".format(*widths))
    if colors.count(colors[0]) != 4 or styles.count(styles[0]) != 4:
        raise ValueError("a border round a shape other than the box is one colour and one style on every side")
    if paints[0] is not None:
        edging.edged_path(graphics, outlines.of(placed, shape), -top, 0.0, paints[0], styles[0])
