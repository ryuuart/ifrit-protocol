"""Painting placed elements through the drawing verbs.

An element is painted by a list of steps, each a function of a
:class:`~sigil.Graphics`, whose origin is the top left corner of the box
being painted and which starts in the element's ink and type, and the
:class:`~sigil.elements.Placed` element. Nothing here decides where a box
is or what it declares: a step reads a placed element and draws.

An element that states no ``paint`` is painted by two steps, and then
what it holds is painted over them, back to front:

1. :func:`box`, the box as it declares it: the shadows it casts outward,
   its fill, the shadows cast into it, and its border;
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
with the corners rounded unless the element declares a ``shape``. The
parts are steps of their own too, each given what it paints, so a
``paint`` list states them one by one, puts a step of the author's
between them, or hands one of them another shape: :func:`shadow`,
:func:`fill`, :func:`border` and :func:`stroke`; :func:`bevel` lights an
element's edge by two shadows cast into it. :func:`layer` paints any
steps apart and lays them down as one, blended, faded or cut to the
outline.

The whole is painted where the element's transform puts it and, when it
is faded, blended, blurred, filtered or masked, apart as one group.

A tree keeps what it painted. An element whose painting reads nothing
that changed since it was last painted is clean, and a recording of one,
with what it holds, is taken apart from its own top left corner and
inside its transform and group, and painted in its place after that,
under whatever placement, offset, transform, opacity, blend, blur,
filter or mask it has then. Recordings are taken apart at two times. The
first time a tree paints an element, the element is recorded apart if it
holds few enough others to be a piece and nothing it is in is one, or if
all it holds are pieces; so a tree is in pieces from its first paint,
and the first change to it records the piece that changed and what holds
pieces, never the whole again. And a clean element with no recording
beside one that changed is recorded apart then, from the pieces in it
where it has some. An element that states steps of its own, whose kind
says it is volatile, or that showed a composition, is recorded every
time, and so is everything it is in.

An element recorded again because of what it holds, or of what it shows,
may have its own box as it was. So beside the recording of the whole a
tree keeps one of the box alone, which :func:`_own_box` says the terms of.

In a frame painted live on the graphics device, a recording kept may be
shown from a texture the device keeps of it instead, where
:mod:`~sigil.elements.textures` says it may.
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
from sigil.draw import Graphics
from sigil.geometry import IDENTITY, coefficients
from . import clean, edging, effect, filtering, ink
from . import border as borders
from . import fill as laid
from . import outline as outlines
from . import shadow as shadows
from . import stroke as lines
from . import transform
from .outline import Shape, corners, grown, inset
from .placed import Placed
from .style import TYPE

__all__ = ["Shape", "Step", "USUAL", "bevel", "border", "box", "children", "clips", "content", "content_outline", "fill", "layer", "outline",
           "shadow", "shown", "started", "stroke", "strokes", "subtree"]

#: A step of an element's painting: a function of the graphics and the placed element, whose answer is not read.
Step: TypeAlias = Callable[[Graphics, Placed], object]

# What an element that is not faded, blended or blurred is painted inside.
_UNGROUPED = nullcontext()


def started(graphics: Graphics, placed: Placed) -> None:
    """Has a graphics fill with an element's ink and set text in its type, as drawing of an author's own starts."""
    graphics.fill(placed.ink)
    graphics.text_style(**{name: value for name, value in placed.inherited.items() if name in TYPE})


def shown(placed: Placed) -> bool:
    """Whether an element is painted at all: one its layout leaves out of the picture is not, nor what it holds."""
    return getattr(placed.settings, "display", None) != "none"


def subtree(graphics: Graphics, placed: Placed, origin: tuple[float, float] = (0.0, 0.0)) -> None:
    """Paints an element and everything in it. ``origin`` is where the box it is in stands.

    What the element and everything in it record is painted from a
    recording kept of them where the tree keeps one, and recorded where it
    does not: a clean element is painted from the recording kept of it
    when it was recorded under the same drawing settings; one with none is
    recorded apart and kept, and so is a piece, or what holds only pieces,
    painted for the first time, unless it is being recorded into a
    recording kept of an element it is in, which holds it already; any
    other is recorded. This, :func:`_record` and :func:`children` are the
    three calls a level of the tree is painted through, so that a tree is
    painted as deep as the interpreter's recursion allows.
    """
    if not shown(placed):
        # Nothing of it is painted, so nothing it records differs from what
        # it last did: a change to it later reaches what it is in.
        placed._clean = True
        return
    own = placed.own
    opacity = own.get("opacity", 1.0)
    if opacity <= 0.0:
        placed._clean = True
        return
    x, y, width, height = placed.bounds
    # Only the placement is changed here, so only the placement is put back.
    placement = graphics.transform
    try:
        graphics.translate(x - origin[0] + placed.offset[0], y - origin[1] + placed.offset[1])
        moved = transform.matrix(own, width, height, placed.place.x, placed.place.y)
        if moved is not None:
            graphics.apply(moved)
        blend, blur = own.get("blend", "normal"), own.get("blur", 0.0)
        grouped = opacity < 1.0 or blend != "normal" or blur > 0.0
        with graphics.layer(opacity=min(opacity, 1.0), blend=blend, blur=blur or None) if grouped else _UNGROUPED:
            kept = placed._kept if placed._clean else None
            if not own.keys().isdisjoint(effect.STATED):
                filtering.paint(graphics, placed, _record)
            elif kept is not None and clean.same(placed._kept_under, graphics._state.unplaced()):
                tree = placed._tree
                showing, at = tree._showing, graphics._state.transform.coefficients
                if placed._part is _UNUSED:
                    # Its first use counts as the paint it was recorded in, so it may be a texture from the next.
                    textured = False
                    if not tree._keeping:
                        placed._part = None
                        if showing is not None:
                            showing.kept += 1
                else:
                    textured = (showing.show(graphics, placed, kept, at)
                                if showing is not None and showing.asks(placed._part) else False)
                if textured is None and placed.children and placed.element.painters is None:
                    showing.look_within(graphics, placed, _apart)
                elif not textured:
                    graphics.picture.append(kept, at)
                tree._counts.kept += 1
            elif placed._tree._keeping:
                _record(graphics, placed)
            elif placed._clean:
                _keep(graphics, placed)
            elif placed._kept_under is None and placed.parent is not None and (
                    (whole := _piece(placed)) or _pieces(placed)):
                _keep(graphics, placed, True, whole)
            else:
                _record(graphics, placed)
    finally:
        graphics._state.transform = placement


# The most elements a piece is made of, itself among them. The first change
# in a piece records all of it, and each piece costs a recording of its own
# the first time it is painted.
_PIECE = 16

# What stands for the texture of a recording kept from an element's first
# paint, until the recording is first painted from.
_UNUSED = object()


def _piece(placed: Placed) -> bool:
    """Whether an element is a piece: it and all it holds are few, and each may be recorded apart.

    One known to be painted every time may not, nor one that filters its
    backdrop, which reads what is painted beneath it from the picture it
    is recorded into. Nor may one a filter or a mask makes a composition
    of: what holds it is painted every time, and the composition covers no
    more than shows on the surface. Recorded apart it could not tell where
    that ends, and would cover another room in the first paint than in
    every later one.
    """
    within = [placed]
    # The list grows as it is walked, by what each element in it holds.
    for one in within:
        within.extend(one.children)
        if (len(within) > _PIECE or one.element.painters is not None or "backdrop_filter" in one.own
                or one.element.kind.volatile(one) or filtering.composes(one.own)):
            return False
    return True


def _pieces(placed: Placed) -> bool:
    """Whether an element holds pieces and nothing else, and is not known to be painted every time itself.

    One that holds an element too large for a piece is no such element, so
    along a deep chain only what is near its end is recorded apart at once.
    """
    return (placed.element.painters is None and not placed.element.kind.volatile(placed)
            and all(_piece(child) for child in placed.children))


def _keep(graphics: Graphics, placed: Placed, first: bool = False, whole: bool = True) -> None:
    """Records an element apart, from the origin under the drawing settings in force, and paints the recording.

    The recording is kept while the element is clean after it. ``first``
    says this is the element's first paint. Kept ``whole``, what the
    element holds is kept only as part of it; otherwise the pieces it
    holds are kept as well.
    """
    tree = placed._tree
    apart = Graphics(graphics.width, graphics.height)
    apart._state = graphics._state.copy()
    apart._state.transform = IDENTITY
    apart._enlarged, apart._read = graphics._enlargement(), graphics._read
    under = apart._state.unplaced()
    # Nothing in a recording that is kept is shown from a texture.
    showing, tree._showing = tree._showing, None
    tree._keeping += whole
    try:
        _record(apart, placed)
    finally:
        tree._keeping -= whole
        tree._showing = showing
    if placed._clean:
        recording = apart.finish()
        placed._kept, placed._kept_under = recording, under
        if first:
            placed._part = _UNUSED
        elif showing is not None:
            showing.kept += 1
    else:
        recording = graphics._adopt(apart)
    graphics.picture.append(recording, graphics.transform.coefficients)


def _apart(graphics: Graphics, placed: Placed) -> None:
    """Paints a clean element's steps afresh and what it holds each by itself, leaving its recording kept.

    A part that may not be shown whole from a texture is painted so,
    letting the parts it holds be shown from textures of their own.
    """
    placed._tree._counts.recorded += 1
    _own_box(graphics, placed)
    with graphics.state():
        content(graphics, placed)
    children(graphics, placed)
    _over(graphics, placed, USUAL)


def _record(graphics: Graphics, placed: Placed) -> None:
    """Runs an element's steps and paints what it holds.

    Afterwards the element is clean when everything it holds is and it is
    not volatile: it states no steps of its own, its kind does not say it
    is, and nothing it recorded showed a composition.
    """
    placed._kept = placed._part = None
    # No settings are these, but an element that has them was painted before.
    placed._kept_under = ()
    entered = graphics._shown
    placed._tree._counts.recorded += 1
    element = placed.element
    if element.painters is None:
        steps = USUAL
        _own_box(graphics, placed)
        with graphics.state():
            content(graphics, placed)
    else:
        for step in element.painters:
            # What one step leaves the graphics set to is not the next one's.
            with graphics.state():
                started(graphics, placed)
                step(graphics, placed)
        steps = _named(element.painters)
    # What the element holds is painted last unless a step already painted it, and its strokes and outline over that.
    if children not in steps and not any(getattr(step, "paints_children", False) for step in steps):
        children(graphics, placed)
    _over(graphics, placed, steps)
    placed._clean = (element.painters is None and graphics._shown == entered and not element.kind.volatile(placed)
                     and all(child._clean for child in placed.children))


# The declarations :func:`box` reads, and those of them without which it draws nothing.
_DRAWN = frozenset({"fill", "box_shadow"}) | borders.NAMES
_READ = _DRAWN | {"fill_blend", *outlines.DECLARED}

# The classes of values that say the same whenever they are asked, with a tuple of them. A path is among them since
# an element holds a copy of its own. A function is not, nor a maker, nor a fill of an author's own class.
_SETTLED = frozenset({str, int, float, bool, type(None), shadows.Shadow, laid.Linear, laid.Radial, laid.Sweep,
                      _native.Gradient, _native.Image, _native.Pattern, _native.Path})


def _own_box(graphics: Graphics, placed: Placed) -> None:
    """Runs :func:`box` for an element painted by the usual steps, or paints the recording kept of what it drew.

    The recording is of the box alone, taken from its top left corner. It
    is identified by all the step reads: the element's own paint, its ink,
    its width, height and border, and the drawing settings in force. Each
    is compared whenever the element is recorded, by identity and then by
    equality, so an element stated or placed otherwise has it stale and
    one in which only something it holds or shows changed does not. The
    step reads no placement and no scale, so it serves wherever the
    element stands and however large.

    One is made the second time the box is painted from the same, so one
    that is another at every painting costs no recording, and none is made
    where the step may draw otherwise with all of those the same: for a
    fill or a shape that is a function, a maker or of an author's own
    class, a place whose border a layout gave as anything but a tuple, a
    box that showed a composition, a kind that says it is volatile, or an
    element whose declarations are changing over time. An
    element with steps of its own is not painted here. The element keeps
    one at most, until its box is painted from anything else, a repaint of
    it is asked for, or the tree lets it go.
    """
    own = placed.own
    if not own or _DRAWN.isdisjoint(own):
        return
    inked, place, before = placed.inherited["ink"], placed.place, placed._box
    if before is not None:
        painted, filled, stood, kept, under = before
        if not ((painted is own or clean.same(painted, own)) and (filled is inked or clean.same(filled, inked))
                and (stood is place or stood.width == place.width and stood.height == place.height
                     and stood.border == place.border)):
            before = None
        elif kept is None:
            if _settled(placed):
                _keep_box(graphics, placed)
                return
        elif kept is not _UNKEPT:
            if clean.same(under, graphics._state.unplaced()):
                graphics.picture.append(kept, graphics._state.transform.coefficients)
                return
            before = None
    if before is None:
        placed._box = (own, inked, place, None, None)
    with graphics.state():
        box(graphics, placed)


# What stands for the recording of a box that is not kept though it is painted from the same.
_UNKEPT = object()


def _settled(placed: Placed) -> bool:
    """Whether a box painted again from the same declarations and place is known to be drawn the same."""
    if placed._changing is not None and placed._changing.under_way or placed.element.kind.volatile(placed):
        return False
    if placed.place.border.__class__ is tuple and all(
            _says_the_same(value) for name, value in placed.own.items() if name in _READ):
        return True
    placed._box = (*placed._box[:3], _UNKEPT, None)
    return False


def _says_the_same(value) -> bool:
    return value.__class__ in _SETTLED or value.__class__ is tuple and all(map(_says_the_same, value))


def _keep_box(graphics: Graphics, placed: Placed) -> None:
    """Records an element's box apart, from its corner under the drawing settings in force, and paints the recording."""
    apart = Graphics(graphics.width, graphics.height)
    apart._state = graphics._state.copy()
    apart._state.transform = IDENTITY
    under = apart._state.unplaced()
    box(apart, placed)
    if apart._shown:
        kept, under, recording = _UNKEPT, None, graphics._adopt(apart)
    else:
        kept = recording = apart.finish()
    placed._box = (*placed._box[:3], kept, under)
    graphics.picture.append(recording, graphics._state.transform.coefficients)


def _over(graphics: Graphics, placed: Placed, steps) -> None:
    """Paints the strokes and the outline over what an element holds, each unless one of its steps already did."""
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


def _cut(placed: Placed, across: bool = True, down: bool = True) -> _native.Path:
    """The edge what an element holds is cut to, from its box's top left corner.

    It is the room inside the element's border, rounded as far as the
    box's corners reach in, as CSS cuts to the padding edge; an element
    that declares a shape cuts to the shape. Cut in one direction alone,
    it is that room's two sides in that direction, reaching as far as
    :data:`_REACHES` says in the other.
    """
    if "shape" in placed.own and across and down:
        return outlines.of(placed)
    _, _, width, height = placed.bounds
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


def _depth(placed: Placed) -> float:
    return placed.place.z


def content_outline(placed: Placed) -> _native.Path:
    """The room an element's content is cut to, as a path.

    For a box it is the room inside the border and padding, rounded as far
    as the box's corners reach in. An element that declares a shape cuts
    its content to that shape.
    """
    if "shape" in placed.own:
        return outlines.of(placed)
    _, _, width, height = placed.bounds
    x, y, inner_width, inner_height = placed.inner
    edges = [border + padding for border, padding in zip(placed.border, placed.padding)]
    return outlines.outline(x, y, inner_width, inner_height, inset(corners(placed, width, height), *edges))


# -- the steps ---------------------------------------------------------


def box(graphics: Graphics, placed: Placed) -> None:
    """An element's box as it declares it: its ``box_shadow``, its ``fill``, and its border.

    Of several fills the first listed lies on top, and each meets those
    beneath it as ``fill_blend`` says and nothing beneath the element, a
    shorter list of blends being repeated.
    Each follows the element's outline. A box's border follows its rounded
    corners on both its edges: the outer is the box's own outline and the
    inner stands in from it by the border's width on each side.
    """
    own = placed.own
    cast = own.get("box_shadow", ())
    if cast:
        _cast(graphics, placed, cast, None, False)
    filled = own.get("fill")
    if filled is not None:
        _fills(graphics, placed, filled, None, own.get("fill_blend", _UNBLENDED))
    if cast:
        _cast(graphics, placed, cast, None, True)
    edges = borders.drawn(own)
    if edges is not None:
        _border(graphics, placed, *edges, None, None)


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
    the element holds is not painted again after it.
    """
    if not placed.children:
        return
    here = placed.bounds[:2]
    # Back to front: by the depth the layout gave each, and in the tree's
    # order where depths are equal.
    held = placed.children
    if any(child.place.z for child in held):
        held = sorted(held, key=_depth)
    across, down = clips(placed)
    if across or down:
        with graphics.layer(clip=_cut(placed, across, down)):
            for child in held:
                subtree(graphics, child, here)
    else:
        for child in held:
            subtree(graphics, child, here)


def strokes(graphics: Graphics, placed: Placed) -> None:
    """The strokes the element declares along its outline, the first listed on top."""
    listed = lines.declared(placed.own)
    if listed:
        lines.draw(graphics, placed, listed)


def outline(graphics: Graphics, placed: Placed) -> None:
    """The element's outline as it declares it: a line round its edge, ``outline_offset`` away.

    Round a box its corners are rounded as much more as it stands outside
    them, and a square corner stays square.
    """
    stated = borders.outlined(placed.own)
    _, _, across, down = placed.bounds
    if stated is None or across <= 0 or down <= 0:
        return
    color, style, width, offset = stated
    paint = placed.ink if color == ink.CURRENT else color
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
    """A step that fills the element's outline with ``paint``, which is whatever ``fill`` takes, a list among them.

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
           corners: float | None = None, alignment: str = "center", shape: Shape | None = None) -> Step:
    """A step that draws one line along the element's outline, each option that of :class:`~sigil.elements.Stroke`.

    Given a ``shape`` the line runs along that in the element's box. Its
    lengths are units, px or pt: an em or a rem is times the type of the
    element that declares it, and a step declares nothing.
    """
    if shape is not None:
        outlines.shape("shape", shape)
    one = lines.Stroke(paint, width, linecap, linejoin, miterlimit, dasharray, dashoffset, start, end, corners,
                       alignment)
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


def layer(*steps: Step, opacity: float = 1.0, blend: str = "normal", blur: float | str | None = None,
          clip: Shape | bool | None = None) -> Step:
    """A step that paints others apart, then composites them as one, each option that of :meth:`sigil.Graphics.layer`.

    ``opacity`` and ``blur`` are as an element declares them: an opacity
    is held to 0 to 1, and a blur is a length, in units, px or pt.
    ``blend`` is how they meet what the steps before painted. ``clip``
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
    _native.Picture().push(opacity=opacity, blend=blend, blur=blur)

    def step(graphics: Graphics, placed: Placed) -> None:
        cut = None if clip is None else outlines.of(placed, None if clip is True else clip)
        with graphics.layer(opacity=opacity, blend=blend, blur=blur, clip=cut):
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
    return shape is None and "shape" not in placed.own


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
            with graphics.layer(blend=blend) if blend != "normal" else _UNGROUPED:
                _fill(graphics, placed, paint, shape)


def _fill(graphics: Graphics, placed: Placed, filled, shape) -> None:
    _, _, width, height = placed.bounds
    if width <= 0 or height <= 0:
        return
    path = outlines.of(placed, shape)
    paint, placing = laying.laid(placed.ink if filled == ink.CURRENT else filled, width, height, placed.ink)
    if placing is None:
        graphics.no_stroke()
        graphics.fill(paint)
        graphics.path(path)
    else:
        # A paint with a placing of its own is recorded with it: the
        # outline stays where the box is and only the paint is moved.
        graphics.picture.fill(path, paint, coefficients(graphics.transform), False, coefficients(placing))


def _cast(graphics: Graphics, placed: Placed, cast, shape, inward: bool) -> None:
    _, _, width, height = placed.bounds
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
    _, _, across, down = placed.bounds
    if across <= 0 or down <= 0:
        return
    widths = placed.border if width is None else (width,) * 4
    if max(widths) <= 0.0:
        return
    paints = tuple(placed.ink if color == ink.CURRENT else color for color in colors)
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
