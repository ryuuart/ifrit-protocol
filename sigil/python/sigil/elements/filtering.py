"""An element and all it holds filtered, masked, or laid over what is beneath it filtered.

Each is worked out on what the element painted, as one picture, and says
nothing of how it was painted. They come in CSS's order: what lies beneath
the element is filtered first and laid within its outline, the element is
filtered over it, and the mask cuts what the filter made. Its opacity and
blend are the group's round all of them.

A list of ``blur``, ``drop-shadow`` and ``opacity`` alone, and a mask by
alpha, are layers of the picture, so they need no graphics device and a
tree keeps them as it keeps any painting. Any other filter is a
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
from sigil.draw import Graphics
from sigil.geometry import IDENTITY, Transform, coefficients
from sigil.painter import Painter
from . import clean, outline
from .effect import Step

__all__ = ["composes", "paint"]

# What stands for each element's painting, and for what is beneath it, in
# the compositions its filters make: one drawing from frame to frame, so
# that each stays the surface it was.
_stand_ins: WeakKeyDictionary = WeakKeyDictionary()


def composes(own) -> bool:
    """Whether an element's filter or mask is a composition the device makes, from what the element states.

    What holds such an element is painted every time.
    """
    return (own.get("mask_image") is not None and own.get("mask_mode", "alpha") == "luminance"
            or _layers(own.get("filter", ())) is None)


def paint(graphics: Graphics, placed, record) -> None:
    """Paints an element that declares an effect where the graphics stands. ``record`` records its steps."""
    own = placed.own
    behind = own.get("backdrop_filter")
    if behind:
        _backdrop(graphics, placed, behind)
    steps, by = own.get("filter", ()), own.get("mask_image")
    _, _, width, height = placed.bounds
    luminance = by is not None and own.get("mask_mode", "alpha") == "luminance"
    # What a composition is made of is read as finely as the composition is made.
    composed = composes(own)
    painted = _alone(graphics, placed, record,
                     graphics._read * (_density(graphics, width, height) if composed else 1.0))
    if by is None:
        _filtered(graphics, placed, painted, steps)
        return
    if width <= 0.0 or height <= 0.0:
        return
    if not luminance:
        # The mask meets only what the layer round it holds, which is the element alone.
        with graphics.layer(clip=_native.Path.rect(0.0, 0.0, width, height)):
            _filtered(graphics, placed, painted, steps)
            with graphics.layer(blend="destination-in"):
                _lay_mask(graphics, placed, by, width, height)
        return
    density = _density(graphics, width, height)
    if density == 0.0:
        _unseen(graphics)
        return
    read = graphics._read * density
    across, down = _whole(width, read), _whole(height, read)
    masked, mask = Graphics(across, down), Graphics(across, down)
    for each in (masked, mask):
        each._enlarged = each._read = read
    _filtered(masked, placed, painted, steps)
    # Over the whole of the last pixels, so that an edge within one is as covered as the element covers it.
    _lay_mask(mask, placed, by, width, height, (across, down))
    graphics._compose(masks.mask(masked, mask, mode="luminance"), 0.0, 0.0, across, down, density)


def _alone(graphics: Graphics, placed, record, read: float) -> "_native.Picture | Graphics":
    """What an element paints from its own corner, inside its effects: the recording kept of it while it is clean.

    ``read`` is how many times finer than the frame's own pixels it is read.
    """
    tree = placed._tree
    if (placed._clean and placed._kept is not None
            and clean.same(placed._kept_under, graphics._state.unplaced())):
        tree._counts.kept += 1
        return placed._kept
    apart = Graphics(graphics.width, graphics.height)
    apart._state = graphics._state.copy()
    apart._state.transform = IDENTITY
    apart._enlarged, apart._read = graphics._enlargement(), read
    under = apart._state.unplaced()
    # A part of it shown from a texture would be read at other pixels than the frame's.
    showing, tree._showing = tree._showing, None
    whole = placed._clean
    tree._keeping += whole
    try:
        record(apart, placed)
    finally:
        tree._keeping -= whole
        tree._showing = showing
    if not placed._clean:
        return apart
    if not tree._keeping:
        placed._kept, placed._kept_under = apart.finish(), under
    return apart.finish()


def _filtered(graphics: Graphics, placed, painted, steps: tuple[Step, ...]) -> None:
    """Paints what an element painted, filtered by the steps in order."""
    layers = _layers(steps)
    if layers is not None:
        with ExitStack() as stack:
            # The first filter is the innermost.
            for each in reversed(layers):
                stack.enter_context(graphics.layer(**each))
            graphics.draw(painted)
        return
    drawing = _stand_in(placed, "filter")
    drawing._wipe()
    drawing.draw(painted)
    ink = drawing.finish().ink_bounds()
    if ink is None:
        return
    spread = filters.spread(_through(steps, drawing))
    left, top, right, bottom = ink
    room = _room(graphics, placed, (left - spread, top - spread, right + spread, bottom + spread), spread)
    if room is None:
        _unseen(graphics)
        return
    left, top, width, height, density = room
    drawing._wipe()
    drawing.width, drawing.height = width, height
    drawing.draw(painted, -left, -top)
    graphics._compose(_through(steps, drawing), left, top, width, height, density)


def _layers(steps: tuple[Step, ...]) -> list[dict] | None:
    """The filters as layers of a picture, or ``None`` where one of them is none."""
    layers = []
    for step in steps:
        named = step.named
        if step.given:
            return None
        if step.function is filters.blur and named.keys() == {"deviation"}:
            if named["deviation"].__class__ is not float:
                return None
            layers.append({"blur": named["deviation"] or None})
        elif step.function is filters.opacity:
            layers.append({"opacity": min(1.0, float(named.get("amount", 1.0)))})
        elif (step.function is filters.drop_shadow
              and all(named.get(name, 0.0).__class__ is float for name in ("x", "y", "deviation"))):
            layers.append({"shadow": (named.get("x", 0.0), named.get("y", 0.0), named.get("deviation", 0.0),
                                      named.get("color", "#000000"))})
        else:
            return None
    return layers


def _through(steps: tuple[Step, ...], drawing) -> composition.Node:
    node = composition._node(drawing)
    for step in steps:
        node = step(node)
    return node


def _stand_in(placed, use: str) -> Graphics:
    kept = _stand_ins.get(placed)
    if kept is None:
        kept = _stand_ins[placed] = {}
    if use not in kept:
        kept[use] = Graphics(1.0, 1.0)
    return kept[use]


def _room(graphics: Graphics, placed, bounds: tuple[float, float, float, float],
          spread: float) -> tuple[float, float, float, float, float] | None:
    """``bounds`` as a place, a size and a density a composition is made at, or ``None`` where nothing of it shows.

    They are rounded out to whole pixels from the element's corner, so
    that a composition of an element on whole pixels is shown pixel for
    pixel, and end ``spread`` past the surface where the element stands on
    it plainly, since nothing further shows.
    """
    tree = placed._tree
    left, top, right, bottom = bounds
    across, down = _on_surface(graphics, placed) or (None, None)
    if across is None:
        reach = 2.0 * (tree.width + tree.height)
        left, top, right, bottom = max(left, -reach), max(top, -reach), min(right, reach), min(bottom, reach)
    else:
        left, top = max(left, -across - spread), max(top, -down - spread)
        right, bottom = min(right, tree.width - across + spread), min(bottom, tree.height - down + spread)
    if right <= left or bottom <= top:
        return None
    density = _density(graphics, right - left, bottom - top)
    if density == 0.0:
        return None
    read = graphics._read * density
    scale = _scale() * read
    left, top = math.floor(left * scale + _WHOLE) / scale, math.floor(top * scale + _WHOLE) / scale
    return left, top, _whole(right - left, read), _whole(bottom - top, read), density


def _unseen(graphics: Graphics) -> None:
    """Counts a composition left out for where the element stands, which it may be shown at when what holds it moves.

    A recording that leaves one out is no more to be kept than one that
    shows it: painted elsewhere, it would still show nothing.
    """
    graphics._shown += 1


# How near a whole number of pixels is taken for one, so that rounding does
# not add another; and the most pixels across or down a composition is made
# finer to, well within the largest texture any device takes.
_WHOLE = 1e-6
_FINEST = 8192.0


def _scale() -> float:
    """How many pixels a unit the frame being painted has."""
    painter = Painter.at_work()
    return 1.0 if painter is None else painter.scale


def _whole(length: float, read: float) -> float:
    """A length as the whole pixels that cover it, of a composition ``read`` times as fine as the frame."""
    scale = _scale() * read
    return math.ceil(length * scale - _WHOLE) / scale


def _density(graphics: Graphics, width: float, height: float) -> float:
    """How many times finer than the graphics is read a composition is made, to stay sharp where it now stands.

    A composition is made no coarser than that, and 0 says that it is
    flattened and shows nothing.
    """
    enlarged = graphics._enlargement()
    if enlarged <= 0.0:
        return 0.0
    read = graphics._read
    return max(1.0, min(enlarged / read, _FINEST / (max(width, height, 1.0) * _scale() * read)))


def _on_surface(graphics: Graphics, placed) -> tuple[float, float] | None:
    """Where the element's corner is on the tree's surface, when the graphics is the surface and it is only moved."""
    across, skew, lean, down, right, below = graphics.transform.coefficients
    if (across, skew, lean, down) == (1.0, 0.0, 0.0, 1.0) and (right, below) == placed._origin:
        return right, below
    return None


def _backdrop(graphics: Graphics, placed, steps: tuple[Step, ...]) -> None:
    """Lays what was painted beneath an element, filtered, within the element's outline."""
    _, _, width, height = placed.bounds
    if width <= 0.0 or height <= 0.0:
        return
    try:
        back = graphics.transform.inverse()
    except ValueError:
        # Flattened, the element shows nothing.
        _unseen(graphics)
        return
    beneath = Graphics(graphics.width, graphics.height)
    picture = graphics.picture
    showing = placed._tree._showing
    if showing is not None and showing.parts:
        # What the frame shows from textures only it can read is drawn from the pictures they were made of.
        picture = picture.with_surfaces({name: sized.picture for name, sized in showing.parts.items()})
    else:
        picture = picture.copy()
    # The layers open round the element are closed over what they hold so far.
    for _ in range(graphics._layers):
        picture.pop()
    beneath.picture, beneath._shows = picture, [list(show) for show in graphics._shows]
    drawing = _stand_in(placed, "backdrop")
    drawing._wipe()
    spread = filters.spread(_through(steps, drawing))
    bounds = (-spread, -spread, width + spread, height + spread)
    room = _room(graphics, placed, bounds, 0.0)
    if room is None:
        _unseen(graphics)
        return
    left, top, across, down, density = room
    drawing.width, drawing.height = across, down
    drawing.apply(Transform.translate(-left, -top) @ back)
    drawing.draw(beneath)
    with graphics.layer(clip=outline.of(placed)):
        graphics._compose(_through(steps, drawing), left, top, across, down, density)


# -- the mask -------------------------------------------------------------


def _lay_mask(graphics: Graphics, placed, by, width: float, height: float,
              over: tuple[float, float] | None = None) -> None:
    """Draws a mask over an element's box from its top left corner, an image repeated as often as it takes.

    A gradient and an image go on as far across and down as ``over``, where it is given.
    """
    if not isinstance(by, _native.Image) and composition.is_maker(by):
        # What a maker makes may be another drawing in the next frame.
        graphics._shown += 1
        made = Painter.current(placed._tree._time or 0.0).content(by)
        natural = (float(getattr(by, "width", width)), float(getattr(by, "height", height)))
        across, down = _sized(placed.own.get("mask_size", "auto"), natural, width, height)
        if isinstance(made, _native.Picture):
            with graphics.state():
                graphics.scale(across / natural[0], down / natural[1])
                graphics.draw(made)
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
        laid, placing = laying.laid(by, width, height, placed.ink)
    graphics.picture.fill(_native.Path.rect(0.0, 0.0, *(over or (width, height))), graphics._paint_of(laid),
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
