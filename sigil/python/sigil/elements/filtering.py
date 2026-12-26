"""An element and all it holds filtered, masked, or laid over what is beneath it filtered.

Each is worked out on what the element painted, as one picture, and says
nothing of how it was painted. They come in CSS's order: what lies beneath
the element is filtered first and laid within its outline, the element is
filtered over it, and the mask cuts what the filter made. Its opacity and
blend are the group's round all of them.

A list of ``blur``, ``drop-shadow`` and ``opacity`` alone, and a mask by
alpha, are layers of the picture, so they need no graphics device and are
made again only when what the element paints is another. Any other filter is a
composition the device makes, over as much room as the element painted and
its filters spread, and as fine as it is enlarged to.
"""

from __future__ import annotations

import math
from contextlib import ExitStack
from weakref import WeakKeyDictionary

from sigil import _laid as laying
from sigil import _native
from sigil import _position as positions
from sigil import compositor as composition
from sigil import filters, masks
from sigil._reports import about
from sigil.draw import Graphics
from sigil.geometry import Transform, coefficients
from sigil.painter import Painter
from . import outline
from .effect import Step

__all__ = ["alters", "composes", "density", "paint"]

# What stands for each element's painting, and for what is beneath it, in
# the compositions its filters make: one drawing from frame to frame, so
# that each stays the surface it was.
_stand_ins: WeakKeyDictionary = WeakKeyDictionary()


def composes(own) -> bool:
    """Whether an element's filter or mask is a composition the device makes, from what the element states.

    Such an element is composed in every paint, for where it then stands.
    """
    return (own.get("mask_image") is not None and own.get("mask_mode", "alpha") == "luminance"
            or _layers(own.get("filter", ())) is None)


# The filters, as layers of a picture, that leave what they are given as it is.
_IDLE = ({"blur": None}, {"opacity": 1.0})


def alters(own) -> bool:
    """Whether what an element states of effects makes anything else of it than it painted.

    A filter that is ``none``, or a blur of nothing or a full opacity that
    one came to rest at, does not.
    """
    layers = _layers(own.get("filter", ()))
    return bool(layers is None or any(each not in _IDLE for each in layers) or own.get("backdrop_filter")
                or own.get("mask_image") is not None)


def paint(graphics: Graphics, placed, painted: Graphics, beneath, corner: tuple[float, float] | None,
          time: int | None = 0) -> None:
    """Paints an element that declares an effect, from its corner, given what it and all it holds ``painted``.

    ``beneath`` is called for what lies under the element, and answers it
    with where the element's corner is in it. ``corner`` is where the
    element stands on the surface, or ``None`` where it is not on it
    plainly. ``time`` is how many times it was painted in the same paint
    before, each of which shows a drawing of its own, and ``None`` outside
    a paint, where what is painted is nobody's to write over later.
    """
    own = placed.own
    behind = own.get("backdrop_filter")
    if behind:
        _backdrop(graphics, placed, behind, beneath, corner, time)
    steps, by = own.get("filter", ()), own.get("mask_image")
    width, height = placed.place[2:4]
    if by is None:
        _filtered(graphics, placed, painted, steps, corner, time)
        return
    if width <= 0.0 or height <= 0.0:
        return
    if own.get("mask_mode", "alpha") != "luminance":
        # The mask meets only what the layer round it holds, which is the element alone.
        with graphics.layer(clip=_native.Path.rect(0.0, 0.0, width, height)):
            _filtered(graphics, placed, painted, steps, corner, time)
            with graphics.layer(blend_mode="destination-in"):
                _lay_mask(graphics, placed, by, width, height)
        return
    finer = _density(graphics, width, height)
    if finer == 0.0:
        _unseen(graphics)
        return
    read = graphics._read * finer
    across, down = _whole(width, read), _whole(height, read)
    masked, mask = Graphics(across, down), Graphics(across, down)
    for each in (masked, mask):
        each._enlarged = each._read = read
        each._lasting = True
    _filtered(masked, placed, painted, steps, None, time)
    # Over the whole of the last pixels, so that an edge within one is as covered as the element covers it.
    _lay_mask(mask, placed, by, width, height, (across, down))
    graphics._compose(masks.mask(masked, mask, mode="luminance"), 0.0, 0.0, across, down, finer)


def _filtered(graphics: Graphics, placed, painted: Graphics, steps: tuple[Step, ...], corner, time: int | None) -> None:
    """Paints what an element painted, filtered by the steps in order."""
    layers = _layers(steps)
    if layers is not None:
        with ExitStack() as stack:
            # The first filter is the innermost.
            for each in reversed(layers):
                stack.enter_context(graphics.layer(**each))
            graphics.draw(painted)
        return
    drawing = _stand_in(placed, "filter", time)
    drawing._wipe()
    drawing.draw(painted)
    ink = drawing.finish().ink_bounds()
    if ink is None:
        return
    spread = filters.spread(_through("filter", steps, drawing))
    left, top, width, height = ink
    # What has no bound across or down is endless that way, wherever it begins.
    right = math.inf if width == math.inf else left + width
    bottom = math.inf if height == math.inf else top + height
    room = _room(graphics, placed, (left - spread, top - spread, right + spread, bottom + spread), spread, corner)
    if room is None:
        _unseen(graphics)
        return
    left, top, width, height, finer = room
    drawing._wipe()
    drawing.width, drawing.height = width, height
    drawing.draw(painted, -left, -top)
    graphics._compose(_through("filter", steps, drawing), left, top, width, height, finer)


def _layers(steps: tuple[Step, ...]) -> list[dict] | None:
    """The filters as layers of a picture, or ``None`` where one of them is none."""
    layers = []
    for step in steps:
        named = step.named
        if step.given:
            return None
        if step.function is filters.blur and named.keys() == {"std_deviation"}:
            if named["std_deviation"].__class__ is not float:
                return None
            layers.append({"blur": named["std_deviation"] or None})
        elif step.function is filters.opacity:
            layers.append({"opacity": min(1.0, float(named.get("amount", 1.0)))})
        elif (step.function is filters.drop_shadow
              and all(named.get(name, 0.0).__class__ is float for name in ("x", "y", "std_deviation"))):
            layers.append({"shadow": (named.get("x", 0.0), named.get("y", 0.0), 2 * named.get("std_deviation", 0.0),
                                      named.get("color", "#000000"))})
        else:
            return None
    return layers


def _through(name: str, steps: tuple[Step, ...], drawing) -> composition.Node:
    """What the steps that the declaration ``name`` states make of a drawing, one after the other."""
    node = composition._node(drawing)
    for step in steps:
        try:
            node = step(node)
        except Exception as problem:
            raise about(problem, name)
    return node


def _stand_in(placed, use: str, time: int | None) -> Graphics:
    # What is drawn on it is known by what it is drawn from, which is asked itself whether it goes on.
    if time is None:
        return Graphics(1.0, 1.0)
    kept = _stand_ins.get(placed)
    if kept is None:
        kept = _stand_ins[placed] = {}
    if (use, time) not in kept:
        kept[use, time] = Graphics(1.0, 1.0)
        kept[use, time]._lasting = True
    return kept[use, time]


def _room(graphics: Graphics, placed, edges: tuple[float, float, float, float],
          spread: float, corner: tuple[float, float] | None) -> tuple[float, float, float, float, float] | None:
    """``edges`` as a place, a size and a density a composition is made at, or ``None`` where nothing of it shows.

    They are rounded out to whole pixels from the element's corner, so
    that a composition of an element on whole pixels is shown pixel for
    pixel, and end ``spread`` past the surface where the element stands on
    it plainly, since nothing further shows.
    """
    tree = placed._tree
    left, top, right, bottom = edges
    if corner is None:
        reach = 2.0 * (tree.width + tree.height)
        left, top, right, bottom = max(left, -reach), max(top, -reach), min(right, reach), min(bottom, reach)
    else:
        across, down = corner
        left, top = max(left, -across - spread), max(top, -down - spread)
        right, bottom = min(right, tree.width - across + spread), min(bottom, tree.height - down + spread)
    if right <= left or bottom <= top:
        return None
    finer = _density(graphics, right - left, bottom - top)
    if finer == 0.0:
        return None
    read = graphics._read * finer
    scale = _pixel_ratio() * read
    left, top = math.floor(left * scale + _WHOLE) / scale, math.floor(top * scale + _WHOLE) / scale
    return left, top, _whole(right - left, read), _whole(bottom - top, read), finer


def _unseen(graphics: Graphics) -> None:
    """Counts a composition left out for where the element stands, which it may be shown at when what holds it moves.

    A drawing that leaves one out is no more to be kept than one that
    shows it: painted elsewhere, it would still show nothing.
    """
    graphics._shown += 1


# How near a whole number of pixels is taken for one, so that rounding does
# not add another; and the most pixels across or down a composition is made
# finer to, well within the largest texture any device takes.
_WHOLE = 1e-6
_FINEST = 8192.0


def _pixel_ratio() -> float:
    """How many pixels a unit the frame being painted has."""
    painter = Painter.at_work()
    return 1.0 if painter is None else painter.pixel_ratio


def _whole(length: float, read: float) -> float:
    """A length as the whole pixels that cover it, of a composition ``read`` times as fine as the frame."""
    scale = _pixel_ratio() * read
    return math.ceil(length * scale - _WHOLE) / scale


def _density(graphics: Graphics, width: float, height: float) -> float:
    """How many times finer than the graphics is read a composition is made, to stay sharp where it now stands.

    A composition is made no coarser than that, and 0 says that it is
    flattened and shows nothing.
    """
    return density(graphics._enlargement(), graphics._read, width, height)


def density(enlarged: float, read: float, width: float, height: float) -> float:
    """How many times finer than the ``read`` pixels a drawing ``enlarged`` so is composed, over so large a room."""
    if enlarged <= 0.0:
        return 0.0
    return max(1.0, min(enlarged / read, _FINEST / (max(width, height, 1.0) * _pixel_ratio() * read)))


def _backdrop(graphics: Graphics, placed, steps: tuple[Step, ...], beneath, corner,
              time: int | None) -> None:
    """Lays what was painted beneath an element, filtered, within the element's outline."""
    width, height = placed.place[2:4]
    if width <= 0.0 or height <= 0.0:
        return
    under, standing = beneath()
    try:
        back = standing.inverse()
    except ValueError:
        # Flattened, the element shows nothing.
        _unseen(graphics)
        return
    drawing = _stand_in(placed, "backdrop", time)
    drawing._wipe()
    spread = filters.spread(_through("backdrop_filter", steps, drawing))
    edges = (-spread, -spread, width + spread, height + spread)
    room = _room(graphics, placed, edges, 0.0, corner)
    if room is None:
        _unseen(graphics)
        return
    left, top, across, down, finer = room
    drawing.width, drawing.height = across, down
    drawing.apply(Transform.translate(-left, -top) @ back)
    drawing.draw(under)
    with graphics.layer(clip=outline.of(placed)):
        graphics._compose(_through("backdrop_filter", steps, drawing), left, top, across, down, finer)


# -- the mask -------------------------------------------------------------


def _lay_mask(graphics: Graphics, placed, by, width: float, height: float,
              over: tuple[float, float] | None = None) -> None:
    """Draws a mask over an element's box from its top left corner, an image repeated as often as it takes.

    A gradient and an image go on as far across and down as ``over``, where it is given.
    """
    try:
        _draw_mask(graphics, placed, by, width, height, over)
    except Exception as problem:
        raise about(problem, "mask_image")


def _draw_mask(graphics: Graphics, placed, by, width: float, height: float, over: tuple[float, float] | None) -> None:
    if not isinstance(by, _native.Image) and composition.is_maker(by):
        # What a maker makes may be another drawing in the next frame.
        graphics._shown += 1
        made = Painter.current(placed._tree._time).content(by)
        natural = (float(getattr(by, "width", width)), float(getattr(by, "height", height)))
        across, down = _sized(placed.own.get("mask_size", "auto"), natural, width, height)
        if isinstance(made, _native.Picture):
            with graphics.state():
                graphics._stretch(made, natural, across, down)
        else:
            graphics.image(made, 0.0, 0.0, across, down)
        return
    if isinstance(by, composition.Node):
        graphics.image(by, 0.0, 0.0, width, height)
        return
    if isinstance(by, _native.Image):
        natural = (float(by.width), float(by.height))
        across, down = _sized(placed.own.get("mask_size", "auto"), natural, width, height)
        if across <= 0.0 or down <= 0.0:
            return
        laid, placing = by.pattern(), Transform.scale(across / natural[0], down / natural[1])
    else:
        laid, placing = laying.laid(by, width, height, placed.color)
        # What a function answers may be a composition, which is made at the size of the box as one given is.
        laid, _ = graphics._paint_against(laid, width, height)
    graphics.picture.fill(_native.Path.rect(0.0, 0.0, *(over or (width, height))), laid,
                          coefficients(graphics.transform), False,
                          None if placing is None else coefficients(placing))


def _sized(size, natural: tuple[float, float], width: float, height: float) -> tuple[float, float]:
    """How large a mask's image is drawn, as CSS sizes one of a ``natural`` size in a box."""
    if size == "auto":
        return natural
    if size in ("cover", "contain"):
        scale = (max if size == "cover" else min)(width / natural[0], height / natural[1])
        return natural[0] * scale, natural[1] * scale
    across = None if size[0] is None else positions._along(size[0], width)
    down = None if size[1] is None else positions._along(size[1], height)
    if across is None and down is None:
        return natural
    if across is None:
        return natural[0] * down / natural[1], down
    return across, natural[1] * across / natural[0] if down is None else down
