"""Effects: an element and all it holds filtered, masked, or laid over what is beneath it filtered.

Each is worked out on what the element painted, as one picture, and says
nothing of how it was painted. They come in CSS's order: what lies beneath
the element is filtered first and laid within its outline, the element is
filtered over it, and the mask cuts what the filter made. Its opacity and
blend are the group's round all of them.

A list of filters is a tuple of :class:`Step`, each a function of a
drawing with what it is given beside it. A list of ``blur``,
``drop-shadow`` and ``opacity`` alone, and a mask by alpha, are layers of
the picture, so they need no graphics device and a tree keeps them as it
keeps any painting. Any other filter is a composition the device makes,
over as much room as the element painted and its filters spread.
"""

from __future__ import annotations

import functools
import math
from contextlib import ExitStack
from dataclasses import dataclass, field
from weakref import WeakKeyDictionary

from .. import _native
from .. import compositor as composition
from .. import filters, masks
from ..draw import Graphics
from ..geometry import IDENTITY, Transform, coefficients
from ..painter import Painter
from . import clean, outline
from . import fill as fills
from . import transform

__all__ = ["EFFECTS", "READ", "Step", "paint"]

#: The declarations read here.
EFFECTS = frozenset({"filter", "backdrop_filter", "mask_image", "mask_mode", "mask_size"})
#: The ones that change what is painted by themselves.
STATED = ("filter", "backdrop_filter", "mask_image")

#: What of a mask lets the element through, by the names of CSS ``mask-mode``.
MODES = ("alpha", "luminance")


# -- as they are declared --------------------------------------------------


@dataclass(frozen=True)
class Step:
    """One filter: a function of a drawing, and what it is given after the drawing."""

    function: object
    given: tuple = ()
    named: dict = field(default_factory=dict)

    def __call__(self, drawing) -> composition.Node:
        made = self.function(drawing, *self.given, **self.named)
        if not isinstance(made, composition.Node):
            raise TypeError(f"a filter answers a composition of the drawing it is given, not {made!r}")
        return made


def _filters(name: str, value) -> tuple[Step, ...]:
    """A list of filters: CSS's text, a function of a drawing, or several of either, the first running first."""
    if isinstance(value, str):
        return tuple(Step(function, (), given) for function, given in filters._read(value))
    if isinstance(value, Step):
        return (value,)
    if isinstance(value, functools.partial):
        return (Step(value.func, value.args, value.keywords),)
    if isinstance(value, (tuple, list)):
        return tuple(step for each in value for step in _filters(name, each))
    if callable(value) and not isinstance(value, composition.Node) and not composition.is_maker(value):
        return (Step(value),)
    raise TypeError(f"'{name}' takes CSS's filter functions as text, such as 'blur(4px) saturate(1.4)', a function "
                    f"of a drawing, such as sigil.filters.glow, or a list of them, not {value!r}")


def _mask(name: str, value):
    """A mask: a gradient, an image, a drawing, or a function of the box's size that answers a paint."""
    if isinstance(value, str):
        if value.strip().lower() == "none":
            return None
        value = fills.css(value) or value
    if isinstance(value, (fills.Laid, _native.Gradient, _native.Image, composition.Node)) or composition.is_maker(value):
        return value
    if callable(value):
        return value
    raise TypeError(f"'{name}' takes a gradient, an image, a drawing or a composition, not {value!r}")


def _mode(name: str, value) -> str:
    if value not in MODES:
        raise ValueError(f"'{name}' takes alpha or luminance, not {value!r}")
    return value


def _mask_size(name: str, value):
    """How large a mask's image is: a word, or its width and height, each a length, a percentage or ``None`` for auto."""
    parts = value.split() if isinstance(value, str) else value if isinstance(value, (tuple, list)) else (value,)
    if len(parts) == 1 and parts[0] in ("auto", "cover", "contain"):
        return parts[0]
    if not 1 <= len(parts) <= 2:
        raise ValueError(f"'{name}' takes auto, cover, contain, or a width and a height, not {value!r}")
    read = tuple(None if part is None or part == "auto" else transform.distance(name, part) for part in parts)
    if any(part is not None and not isinstance(part[0], str) and part[0] < 0.0 for part in read):
        raise ValueError(f"'{name}' takes sizes of zero or more, not {value!r}")
    return read if len(read) == 2 else (read[0], None)


#: How each declaration here is read.
READ = {"filter": _filters, "backdrop_filter": _filters, "mask_image": _mask, "mask_mode": _mode,
        "mask_size": _mask_size}


# -- as they are painted ---------------------------------------------------


# What stands for each element's painting, and for what is beneath it, in
# the compositions its filters make: one drawing from frame to frame, so
# that each stays the surface it was.
_stand_ins: WeakKeyDictionary = WeakKeyDictionary()


def paint(graphics: Graphics, placed, record) -> None:
    """Paints an element that declares an effect where the graphics stands. ``record`` records its steps."""
    own = placed.own
    behind = own.get("backdrop_filter")
    if behind:
        _backdrop(graphics, placed, behind)
    painted = _alone(graphics, placed, record)
    steps, by = own.get("filter", ()), own.get("mask_image")
    if by is None:
        _filtered(graphics, placed, painted, steps)
        return
    _, _, width, height = placed.bounds
    if width <= 0.0 or height <= 0.0:
        return
    if own.get("mask_mode", "alpha") == "alpha":
        # The mask meets only what the layer round it holds, which is the element alone.
        with graphics.layer(clip=_native.Path.rect(0.0, 0.0, width, height)):
            _filtered(graphics, placed, painted, steps)
            with graphics.layer(blend="destination-in"):
                _lay_mask(graphics, placed, by, width, height)
        return
    masked, mask = Graphics(width, height), Graphics(width, height)
    _filtered(masked, placed, painted, steps)
    _lay_mask(mask, placed, by, width, height)
    graphics.image(masks.mask(masked, mask, mode="luminance"), 0.0, 0.0, width, height)


def _alone(graphics: Graphics, placed, record) -> "_native.Picture | Graphics":
    """What an element paints from its own corner, inside its effects: the recording kept of it while it is clean."""
    tree = placed._tree
    if (placed._clean and placed._kept is not None
            and clean.same(placed._kept_under, graphics._state.unplaced())):
        tree._counts.kept += 1
        return placed._kept
    apart = Graphics(graphics.width, graphics.height)
    apart._state = graphics._state.copy()
    apart._state.transform = IDENTITY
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
        return
    left, top, width, height = room
    drawing._wipe()
    drawing.width, drawing.height = width, height
    drawing.draw(painted, -left, -top)
    graphics.image(_through(steps, drawing), left, top, width, height)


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
          spread: float) -> tuple[float, float, float, float] | None:
    """``bounds`` as a place and a size a composition is made at, or ``None`` where nothing of it shows.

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
    painter = Painter.at_work()
    scale = 1.0 if painter is None else painter.scale
    left, top = math.floor(left * scale) / scale, math.floor(top * scale) / scale
    return left, top, math.ceil((right - left) * scale) / scale, math.ceil((bottom - top) * scale) / scale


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
        return
    left, top, across, down = room
    drawing.width, drawing.height = across, down
    drawing.apply(Transform.translate(-left, -top) @ back)
    drawing.draw(beneath)
    with graphics.layer(clip=outline.of(placed)):
        graphics.image(_through(steps, drawing), left, top, across, down)


# -- the mask -------------------------------------------------------------


def _lay_mask(graphics: Graphics, placed, by, width: float, height: float) -> None:
    """Draws a mask over an element's box from its top left corner, an image repeated as often as it takes."""
    if not isinstance(by, _native.Image) and composition.is_maker(by):
        # What a maker makes may be another drawing in the next frame.
        graphics._shown += 1
        made = Painter.current().content(by)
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
        laid, placing = fills.laid(by, width, height)
    graphics.picture.fill(_native.Path.rect(0.0, 0.0, width, height), graphics._paint_of(laid),
                          coefficients(graphics.transform), False,
                          None if placing is None else coefficients(placing))


def _sized(size, natural: tuple[float, float], width: float, height: float) -> tuple[float, float]:
    """How large a mask's image is drawn, as CSS sizes one of a ``natural`` size in a box."""
    if size == "auto":
        return natural
    if size in ("cover", "contain"):
        scale = (max if size == "cover" else min)(width / natural[0], height / natural[1])
        return natural[0] * scale, natural[1] * scale
    across = None if size[0] is None else transform._along(size[0], width)
    down = None if size[1] is None else transform._along(size[1], height)
    if across is None and down is None:
        return natural
    if across is None:
        return natural[0] * down / natural[1], down
    return across, natural[1] * across / natural[0] if down is None else down
