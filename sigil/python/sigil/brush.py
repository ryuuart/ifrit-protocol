"""Natural-media brushes: a path painted by a tip put down many times along it.

:func:`paint` paints a path with a brush, in the pen's stroke colour or
one it is given, and :func:`fill` covers a region with one::

    from sigil import brush

    brush.paint(graphics, path, brush.charcoal)
    brush.paint(graphics, path, brush.ink, size=24, color="crimson")
    brush.fill(graphics, leaf, brush.watercolor, color="seagreen", edge=0.6)

A :class:`Brush` is a value. The stock ones are ``pencil``, ``ink``,
``nib``, ``marker``, ``charcoal``, ``pastel``, ``crayon``, ``dry_brush``,
``watercolor`` and ``spray``, and another is one of them with something
changed, or a new one::

    from dataclasses import replace

    soft_lead = replace(brush.pencil, size=5, density=0.8)
    leaves = brush.Brush(size=18, tip=leaf, spacing=0.9, scatter=0.4,
                         rotate_by=brush.Drive("random", (0, math.tau)))

A :class:`Drive` has a setting answer the hand: the pressure, the speed,
the tilt, how far along the path a dab is, or chance. A path carries none
of the first three, so a stroke is told them: ``pressure=(0.2, 1, 0.4)``
stands evenly along the path. ``time=`` says when the hand was where,
and the speed is worked out from it. Where nothing is said the brush presses as
its own ``pressure`` says, which is what gives a stock stroke its ends.

Two paths are made for a brush or beside one. :func:`hatch` answers lines
cut to a region, each a stroke, and :func:`ribbon` the outline of a band
whose width follows the hand, to be filled with any paint::

    brush.paint(graphics, brush.hatch(leaf, 12, angle="30deg"), brush.pencil)
    graphics.path(brush.ribbon(line, (0, 40, 0)))

The same call draws the same stroke. ``seed`` draws another by the same
brush, and ``end`` paints the stroke as far as it has come, so one can be
written while it is watched.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import TYPE_CHECKING, Literal, NamedTuple, TypeAlias

from ._angle import read as read_angle
from ._checked import count, number, numbers
from ._checked import seed as read_seed
from ._length import read as read_length
from ._native import Gradient, Image, Path, check_brush, hatch_path, lay_dabs, ribbon_path
from ._numpy import numpy
from .color import Color, rgba
from .draw import Graphics
from .paths import FillRule

if TYPE_CHECKING:
    from numpy.typing import NDArray

__all__ = [
    "Brush", "Dabs", "Drive", "charcoal", "crayon", "dabs", "dry_brush", "fill", "hatch", "ink", "marker", "nib",
    "paint", "pastel", "pencil", "ribbon", "spray", "watercolor",
]

#: What a drive reads at each dab.
Input: TypeAlias = Literal["pressure", "speed", "tilt", "azimuth", "twist", "distance", "progress", "bristle", "random"]

#: What is observed along a path: one number for all of it, or a run of them.
Observed: TypeAlias = "float | Sequence[float] | NDArray | None"


@dataclass(frozen=True)
class Drive:
    """How one setting of a brush answers one input.

    ``factors`` stand evenly along ``over``, the stretch of the input they
    are for, with a smooth curve through them that never passes beyond two
    neighbours, and an input outside it answers as its nearer end. The setting is multiplied by the answer,
    except in ``rotate_by``, where the answer is an angle in radians that
    is added.

    ``input`` is ``"pressure"``, from 0 to 1; ``"speed"``, in whatever
    units the stroke says it, or units a second where it is told the
    ``time``; ``"tilt"``, from 0 upright to 1 flat; ``"azimuth"`` and
    ``"twist"``, the way the pen leans and how far it is turned about its
    length, in radians; ``"distance"`` along the path in its units;
    ``"progress"`` along it from 0 to 1; ``"bristle"``, a number from 0 to 1
    each bristle keeps; or ``"random"``, one drawn for each dab.
    """

    input: Input
    factors: Sequence[float] = (0.0, 1.0)
    over: tuple[float, float] = (0.0, 1.0)

    def __post_init__(self) -> None:
        object.__setattr__(self, "factors", _run("factors", self.factors))
        object.__setattr__(self, "over", _run("over", self.over))
        if len(self.over) != 2:
            raise ValueError(f"'over' is the two ends of a stretch of the input, not {self.over}")


Drives: TypeAlias = Drive | Sequence[Drive]


@dataclass(frozen=True)
class Brush:
    """How a tip is put down along a path, and how the stroke it makes is laid on what is beneath.

    A length is a share of ``size`` unless it says otherwise, so a brush is
    made larger by its size alone. A setting that ends in ``_by`` is a
    :class:`Drive` of the setting it is named for, or several.
    """

    #: How wide the brush is, in the pen's units.
    size: float = 10.0
    #: What is put down: a path, filled; an image or a graphics, whose
    #: colours the stroke's multiplies, so a white one takes it; or
    #: ``None`` for a disc. It is centred, its longer side as long as the dab.
    tip: Path | Image | Graphics | None = None
    #: How far out a disc is solid, from 0, fading from its middle, to 1, a hard edge.
    hardness: float = 1.0
    #: How large one dab is.
    dab: float = 1.0
    #: How far one dab is from the next: a share of the dab, which closes up
    #: as the brush narrows, or text in the pen's units, as ``"2px"``, which
    #: stays as it is whatever drives the size.
    spacing: float | str = 0.1
    #: How far a dab may stand along the path from its place, to either side, as a share of the spacing.
    jitter: float = 0.0
    #: How many dabs are laid at one place, each with chances of its own.
    count: int = 1
    #: How many dabs stand side by side across the brush, each keeping its place.
    bristles: int = 1
    #: How far a dab may land from its place.
    scatter: float = 0.0
    #: What scattered dabs are spread evenly over: the ``"radius"``, which
    #: gathers them about their place, or the ``"area"``, as thick at the
    #: edge of the round they land in as in its middle.
    scatter_over: Literal["radius", "area"] = "radius"
    #: How far a dab stands from its place the way the pen leans, which is the stroke's ``azimuth``.
    offset: float = 0.0
    #: How likely a dab is to land, from 0 to 1.
    density: float = 1.0
    #: How long a bristle goes on landing or missing. At 0 every dab is on its own.
    streak: float = 0.0
    #: How much one dab covers, from 0 to 1. Dabs laid over one another build up.
    flow: float = 1.0
    #: How tall a dab is as a share of how wide it is.
    roundness: float = 1.0
    #: How a dab is turned: radians, or CSS's text for an angle.
    rotate: float | str = 0.0
    #: Whether a dab turns with the path besides.
    follow: bool = True
    #: How hard the hand presses where a stroke does not say, evenly along the path.
    pressure: float | Sequence[float] = 1.0
    #: The size drives the whole brush: its dabs, their scatter and offset, and a spacing that is a share.
    size_by: Drives = ()
    #: The dab alone, all else standing as it is.
    dab_by: Drives = ()
    spacing_by: Drives = ()
    offset_by: Drives = ()
    scatter_by: Drives = ()
    density_by: Drives = ()
    flow_by: Drives = ()
    roundness_by: Drives = ()
    rotate_by: Drives = ()
    #: How much the stroke covers as a whole, however its dabs overlap.
    opacity: float = 1.0
    #: How the stroke meets what is beneath it: a blend of :meth:`sigil.Graphics.layer`.
    blend_mode: str = "normal"
    #: A paint that stands still on the surface and lets the stroke through
    #: where it is opaque: the tooth of a paper, as ``image.pattern()``. It
    #: is laid where the pen is placed, and moves with it.
    paper: object = None

    def __post_init__(self) -> None:
        numbers(size=self.size, dab=self.dab, jitter=self.jitter, scatter=self.scatter, offset=self.offset,
                density=self.density, streak=self.streak, flow=self.flow, roundness=self.roundness)
        for name in ("bristles", "count"):
            object.__setattr__(self, name, count(name, getattr(self, name), least=1))
        if not isinstance(self.scatter_over, str):
            raise TypeError(f"'scatter_over' of a brush is 'radius' or 'area', not {self.scatter_over!r}")
        if not isinstance(self.follow, bool):
            raise TypeError(f"'follow' takes True or False, not {self.follow!r}")
        object.__setattr__(self, "rotate", read_angle("rotate", self.rotate))
        for name in ("hardness", "opacity"):
            if not 0.0 <= number(name, getattr(self, name)) <= 1.0:
                raise ValueError(f"'{name}' of a brush is from 0 to 1, not {getattr(self, name)}")
        if not (self.tip is None or isinstance(self.tip, (Path, Image, Graphics))):
            raise TypeError(f"the 'tip' of a brush is a Path, an Image, a Graphics or None for a disc, not {self.tip!r}")
        object.__setattr__(self, "pressure", _run("pressure", self.pressure))
        for name in ("size_by", "dab_by", "spacing_by", "offset_by", "scatter_by", "density_by", "flow_by",
                     "roundness_by", "rotate_by"):
            object.__setattr__(self, name, _drives(name, getattr(self, name)))
        check_brush(self)

    @property
    def _spaced(self) -> tuple[float, bool]:
        """The spacing as a number, and whether it is in units and not a share of the dab."""
        if not isinstance(self.spacing, str):
            return number("spacing", self.spacing, "a share of the dab, or text such as '2px'"), False
        if not self.spacing.strip().endswith(("px", "pt")):
            raise ValueError(f"'spacing' of a brush is a share of the dab as a number, or text in the pen's units, "
                             f"such as '2px' or '2pt', not {self.spacing!r}")
        return read_length("spacing", self.spacing, relative=False), True


class Dabs(NamedTuple):
    """Every dab of a stroke as arrays, a row a dab in the order they are laid, as :func:`dabs` answers them."""

    #: Where the middle of each stands: ``(x, y)``.
    position: NDArray
    #: How each is turned, in radians.
    rotate: NDArray
    #: How wide and how tall each is, before it is turned.
    scale: NDArray
    #: How much each covers, from 0 to 1.
    opacity: NDArray


def dabs(path: Path, brush: Brush, *, seed: int | str = 0, pressure: Observed = None, speed: Observed = None,
         tilt: Observed = None, azimuth: Observed = None, twist: Observed = None, time: Observed = None,
         at: Observed = None, start: float = 0.0, end: float = 1.0) -> Dabs:
    """Where a brush puts its tip along a path, for a sketch that draws its own thing there.

    The arguments are those of :func:`paint`, which draws the brush's tip
    at every one.
    """
    _is_brush(brush)
    numbers(start=start, end=end)
    hand = _hand(pressure=pressure, speed=speed, tilt=tilt, azimuth=azimuth, twist=twist, time=time, at=at)
    places, turns, sizes, opacities = (numpy.frombuffer(bytearray(laid)) for laid in
                                       lay_dabs(path, brush, hand, _chance(seed), (start, end)))
    return Dabs(places.reshape(-1, 2), turns, sizes.reshape(-1, 2), opacities)


def paint(graphics: Graphics, path: Path, brush: Brush, *, color: Color | None = None, size: float | None = None,
          seed: int | str = 0, pressure: Observed = None, speed: Observed = None, tilt: Observed = None,
          azimuth: Observed = None, twist: Observed = None, time: Observed = None, at: Observed = None,
          start: float = 0.0, end: float = 1.0) -> None:
    """Paints ``path`` with ``brush``, each subpath a stroke of its own.

    ``color`` is the pen's stroke colour where it is not given, black
    until the pen is told another, and its alpha fades the stroke as a
    whole. ``size`` is the brush's own where it is not given.

    ``pressure``, ``speed``, ``tilt``, ``azimuth`` and ``twist`` are what
    the hand did, each one number for the whole path or a run of them. A
    run stands evenly along the path, or, where ``at`` gives a distance
    along it for each, there. ``time``, the second the hand was at each of
    them, is given in the place of ``speed``, which is worked out from them
    in the pen's units a second, starting from rest and smoothed over some
    hundredths of a second. ``seed`` is what chance is drawn from.
    ``start`` and ``end`` are the part to paint, as shares of each subpath,
    and what is painted there is what the whole stroke has there.

    However many dabs a stroke has, they are one operation of the picture.
    """
    brush, colored = _loaded("paint", graphics, brush, color, size)
    laid = dabs(path, brush, seed=seed, pressure=pressure, speed=speed, tilt=tilt, azimuth=azimuth, twist=twist,
                time=time, at=at, start=start, end=end)
    _lay_on(graphics, brush, laid, colored)


def fill(graphics: Graphics, region: Path, brush: Brush, *, color: Color | None = None, size: float | None = None,
         seed: int | str = 0, angle: float | str = "45deg", edge: float = 0.0, fill_rule: FillRule = "nonzero") -> None:
    """Covers what ``region`` fills with ``brush``, laid in strokes side by side and cut off at its outline.

    The strokes run at ``angle``, close enough together for the brush held
    as it is that they overlap, pressed evenly; ``color``, ``size`` and ``seed`` are as :func:`paint`
    takes them. ``edge``, from 0 to 1, is how much the colour gathers along
    the inside of the outline, as a wash dries darker there: a second,
    narrower stroke of the brush that faint. A region that moves keeps its
    strokes. ``fill_rule`` says which parts of one that crosses itself are
    inside it.

    For lines that stand apart, paint a :func:`hatch`.
    """
    brush, colored = _loaded("fill", graphics, brush, color, size)
    if not 0.0 <= number("edge", edge) <= 1.0:
        raise ValueError(f"'edge' is from 0 to 1, not {edge}")
    along = read_angle("angle", angle)
    across = region.transformed((math.cos(along), -math.sin(along), math.sin(along), math.cos(along), 0, 0)).bounds()
    # As many as leave no gap, evenly from one side of the region to the other. Two spacings
    # that are alike stand from the region's own edge, and so move with it.
    high = across[3] - across[1]
    apart = high / max(1, math.ceil(high / (_breadth(brush, along) * _OVERLAP))) or brush.size
    strokes = hatch(region, (apart, apart), angle=along, jitter=_LEAN, seed=seed, fill_rule=fill_rule)
    _lay_on(graphics, brush, dabs(strokes, brush, seed=seed, pressure=1.0), colored, clip=region, fill_rule=fill_rule)
    if edge:
        rim = replace(brush, size=brush.size * _RIM, opacity=brush.opacity * edge)
        _lay_on(graphics, rim, dabs(region, rim, seed=seed, pressure=1.0), colored, clip=region, fill_rule=fill_rule)


def _breadth(brush: Brush, along: float) -> float:
    """How wide a stroke of ``brush`` is that runs ``along`` an angle, as wide as the brush where its dabs spread."""
    if brush.bristles > 1 or brush.scatter:
        return brush.size
    tip = brush.tip
    if tip is None:
        shape = Path.circle(0, 0, 0.5)
    elif isinstance(tip, Path):
        shape = _centred(tip)
    else:
        longer = max(tip.width, tip.height)
        shape = Path.rect(-tip.width / longer / 2, -tip.height / longer / 2, tip.width / longer, tip.height / longer)
    turned = read_angle("rotate", brush.rotate) - (0.0 if brush.follow else along)
    sine, cosine = math.sin(turned), math.cos(turned)
    _, top, _, bottom = shape.transformed((cosine, sine, -sine * brush.roundness, cosine * brush.roundness, 0, 0)).bounds()
    return brush.size * max(brush.dab * (bottom - top), _THINNEST)


#: How far each end of a stroke of a fill leans, as a share of how far one is from the next.
_LEAN = 0.25

#: How far one stroke of a fill is from the next, as a share of its breadth: two that lean apart still meet.
_OVERLAP = 0.99 / (1.0 + 2.0 * _LEAN)

#: The least breadth a stroke is counted as having, as a share of the brush's size.
_THINNEST = 0.02

#: How wide the stroke is that gathers at the edge of a fill, half of it inside, as a share of the brush's size.
_RIM = 0.4


def _loaded(verb: str, graphics: Graphics, brush: Brush, color: Color | None,
            size: float | None) -> tuple[Brush, tuple[float, float, float, float]]:
    """The brush at the size it is asked for, and the colour it paints in, the pen's stroke where none is given."""
    _is_brush(brush)
    if color is None:
        color = graphics._state.stroke
        if not isinstance(color, (str, tuple, list)):
            raise ValueError(f"a brush paints in a colour, and the pen's stroke is {color!r}: give {verb}() a color")
    return brush if size is None else replace(brush, size=size), rgba(color)


def _lay_on(graphics: Graphics, brush: Brush, laid: Dabs, color: tuple[float, float, float, float],
            clip: Path | None = None, fill_rule: FillRule = "nonzero") -> None:
    """Puts a brush's tip at every dab in one colour, and the whole of them on the surface as the brush says."""
    if not len(laid.position):
        return
    red, green, blue, alpha = color
    colors = numpy.empty((len(laid.position), 4))
    colors[:] = red, green, blue, 1
    colors[:, 3] = laid.opacity

    opacity = alpha * brush.opacity
    if opacity == 1.0 and brush.blend_mode == "normal" and brush.paper is None and clip is None:
        _put(graphics, brush, laid, colors)
        return
    if brush.paper is not None:
        # Tried on a picture of its own, so a paper that is no paint is refused with nothing drawn.
        tried = Graphics(1, 1)
        tried.fill(brush.paper)
        tried.rect(0, 0, 1, 1)
    with graphics.layer(opacity=opacity, blend_mode=brush.blend_mode, clip=clip, fill_rule=fill_rule):
        _put(graphics, brush, laid, colors)
        if brush.paper is not None:
            reach = laid.scale.max()
            left, top = laid.position.min(axis=0) - reach
            right, bottom = laid.position.max(axis=0) + reach
            with graphics.layer(blend_mode="destination-in"), graphics.state():
                graphics.no_stroke()
                graphics.fill(brush.paper)
                graphics.rect(left, top, right - left, bottom - top)


def hatch(region: Path, spacing: float | Sequence[float] = 8.0, *, angle: float | str = "45deg", jitter: float = 0.0,
          seed: int | str = 0, fill_rule: FillRule = "nonzero") -> Path:
    """Lines side by side cut to what ``region`` fills, each a stroke of its own for :func:`paint`.

    ``spacing`` is how far one line is from the next. One number stands
    them at multiples of it from the origin, so regions hatched alike meet
    and one that moves passes over its lines; several stand evenly across
    the region, for lines that crowd towards one side of it.

    ``angle`` is the way the lines run, in radians or CSS's text.
    ``jitter`` moves each end of a line aside by as much as that share of
    the spacing, by the chance of ``seed``.
    """
    if fill_rule not in ("nonzero", "evenodd"):
        raise ValueError(f"'{fill_rule}' is not a fill rule: use nonzero or evenodd")
    return hatch_path(region, _run("spacing", spacing), read_angle("angle", angle), number("jitter", jitter),
                      _chance(seed), fill_rule == "evenodd")


def ribbon(path: Path, width: float | Sequence[float], *, width_by: Drives = (), pressure: Observed = None,
           speed: Observed = None, tilt: Observed = None, azimuth: Observed = None, twist: Observed = None,
           time: Observed = None, at: Observed = None, start: float = 0.0, end: float = 1.0) -> Path:
    """The outline of a band along ``path``, a path to be filled with any paint, stroked or clipped to.

    ``width`` is how wide the band is, one number for all of it or a run of
    them that stands along the path as a ``pressure`` does, so
    ``(0, 20, 0)`` swells in the middle and comes to a point at both ends.
    ``width_by`` drives it by what the hand did, which is said as
    :func:`paint` takes it.

    The band goes round a corner in an arc, and along a closed subpath it is
    a ring. Where it lies over itself it is filled once, by the nonzero rule.
    """
    numbers(start=start, end=end)
    hand = _hand(pressure=pressure, speed=speed, tilt=tilt, azimuth=azimuth, twist=twist, time=time, at=at)
    return ribbon_path(path, _run("width", width), _drives("width_by", width_by), hand, (start, end))


def _is_brush(brush: object) -> None:
    if not isinstance(brush, Brush):
        raise TypeError(f"'brush' takes a Brush, such as brush.ink, not {brush!r}")


def _put(graphics: Graphics, brush: Brush, laid: Dabs, colors: NDArray) -> None:
    """Draws the tip of a brush at every dab."""
    tip = brush.tip
    if tip is None and brush.hardness < 1.0:
        graphics.instances(_soft(brush.hardness), laid.position, rotate=laid.rotate, scale=laid.scale, tint=colors)
    elif isinstance(tip, Image):
        graphics.instances(tip, laid.position, rotate=laid.rotate, scale=laid.scale / max(tip.width, tip.height),
                           tint=colors)
    elif isinstance(tip, Graphics):
        centred = Graphics(tip.width, tip.height)
        centred.draw(tip, -tip.width / 2, -tip.height / 2)
        graphics.instances(centred, laid.position, rotate=laid.rotate, scale=laid.scale / max(tip.width, tip.height),
                           tint=colors)
    else:
        with graphics.state():
            graphics.no_stroke()
            graphics.fill_rule("nonzero")
            graphics.instances(_DISC if tip is None else _centred(tip), laid.position, rotate=laid.rotate,
                               scale=laid.scale, fill=colors)


_DISC = Path.circle(0, 0, 0.5)


@lru_cache(maxsize=64)
def _soft(hardness: float) -> Graphics:
    """A white disc one unit across, solid as far out as its hardness and fading from there."""
    disc = Graphics(1, 1)
    disc.no_stroke()
    # The fade is a cosine's, so neither end of it shows as a ring.
    fade = [((1.0, 1.0, 1.0, alpha), hardness + (1 - hardness) * share)
            for share, alpha in ((0, 1), (0.25, 0.854), (0.5, 0.5), (0.75, 0.146), (1, 0))]
    disc.fill(Gradient.radial(0, 0, 0.5, fade))
    disc.path(_DISC)
    return disc


def _centred(tip: Path) -> Path:
    """A path moved so its middle is the origin and scaled so its longer side is one unit."""
    left, top, right, bottom = tip.bounds()
    longer = max(right - left, bottom - top)
    if not longer > 0.0:
        raise ValueError("the 'tip' of a brush is a path that covers something")
    scale = 1 / longer
    return tip.transformed((scale, 0, 0, scale, -scale * (left + right) / 2, -scale * (top + bottom) / 2))


def _drives(name: str, value: object) -> tuple[Drive, ...]:
    """One drive or several, as a tuple of them."""
    drives = tuple(value) if isinstance(value, (list, tuple)) else (value,)
    if not all(isinstance(drive, Drive) for drive in drives):
        raise TypeError(f"'{name}' is a Drive or several, not {value!r}")
    return drives


def _chance(seed: object) -> int:
    """The number the crate draws from, for what a sketch gives as a seed."""
    seed = read_seed(seed)
    # A whole number and its negative seed Python's chance alike, and its text does not.
    return random.Random(str(seed) if isinstance(seed, int) and seed < 0 else seed).getrandbits(64)


def _hand(**observed: object) -> list[NDArray]:
    """What was observed along a path, each a run of numbers, in the order the crate takes them."""
    return [_observed(name, observed[name])
            for name in ("pressure", "speed", "tilt", "azimuth", "twist", "time", "at")]


def _run(name: str, value: object) -> tuple[float, ...]:
    """One number or several, as a tuple of them."""
    try:
        given = tuple(value)
    except TypeError:
        given = (value,)
    return tuple(number(name, each) for each in given)


def _observed(name: str, value: object) -> NDArray:
    """What was observed along a path as a run of numbers, none where nothing was."""
    if value is None:
        return numpy.empty(0)
    try:
        read = numpy.array(value, numpy.float64, ndmin=1)
    except (TypeError, ValueError):
        read = None
    if read is None or read.ndim != 1 or not len(read):
        raise TypeError(f"'{name}' is one number for the whole path or a run of them along it, not {value!r}")
    return read


#: A lead dragged over paper: fine grains, denser the harder it is pressed.
pencil = Brush(
    size=3.2, dab=0.32, spacing=0.3, bristles=3, scatter=0.12, density=0.72, flow=0.75,
    pressure=(0.55, 1, 1, 0.9, 0.45),
    size_by=(Drive("pressure", (0.5, 1)), Drive("random", (0.7, 1.3))), density_by=Drive("pressure", (0.3, 1)),
    flow_by=Drive("random", (0.4, 1)),
)

#: A round brush loaded with ink, which swells with the pressure and runs out to a point.
ink = Brush(size=12, spacing=0.05, pressure=(0.1, 0.7, 1, 0.75, 0.45, 0.05), size_by=Drive("pressure", (0.05, 1)))

#: A broad pen held at one angle, thick across it and thin along it.
nib = Brush(size=13, tip=Path.rect(-0.5, -0.5, 1, 1), spacing=0.03, roundness=0.14, rotate="-40deg", follow=False)

#: A felt tip: an even, see-through band that darkens where strokes cross and not where one lies on itself.
marker = Brush(size=14, tip=Path.rounded_rect(-0.5, -0.5, 1, 1, 0.25), spacing=0.04, opacity=0.75,
               blend_mode="multiply")

#: A burnt stick: coarse grains in a bed of dust, thinning out towards the edges.
charcoal = Brush(
    size=16, dab=0.13, spacing=0.16, bristles=8, scatter=0.24, density=0.7, flow=0.3, hardness=0.35,
    pressure=(0.55, 1, 1, 0.9, 0.5),
    size_by=(Drive("pressure", (0.6, 1)), Drive("random", (0.3, 0.8, 2))), density_by=Drive("pressure", (0.2, 1)),
    flow_by=Drive("random", (0.3, 0.8, 3)),
)

#: A soft stick of pigment: a powdery band that covers more with each pass.
pastel = Brush(
    size=20, dab=0.11, spacing=0.16, bristles=12, scatter=0.08, density=0.7, flow=0.24, hardness=0.4,
    pressure=(0.7, 1, 1, 0.8), size_by=Drive("random", (0.5, 1, 2)), flow_by=Drive("pressure", (0.3, 1)),
)

#: A stick of wax: hard flecks that catch in short runs.
crayon = Brush(
    size=11, dab=0.13, spacing=0.3, bristles=11, scatter=0.07, density=0.62, streak=0.1, flow=0.9,
    pressure=(0.8, 1, 1, 0.8), size_by=Drive("random", (0.4, 1, 1.7)), density_by=Drive("pressure", (0.4, 1)),
)

#: Stiff hairs that part as the paint on them runs out along the stroke.
dry_brush = Brush(
    size=26, dab=0.055, spacing=0.25, bristles=30, scatter=0.008, streak=2.2, flow=0.85, pressure=(0.8, 1, 1, 0.9),
    size_by=Drive("pressure", (0.6, 1)), density_by=Drive("progress", (1, 0.85, 0.5, 0.25)),
    flow_by=Drive("bristle", (0.45, 1)),
)

#: A wet brush: a pale wash with a wandering edge, whose strokes darken where they cross.
watercolor = Brush(
    size=26, dab=0.8, spacing=0.06, bristles=2, scatter=0.06, flow=0.07, hardness=0.94, opacity=0.6,
    pressure=(0.7, 1, 0.9, 1, 0.7), size_by=(Drive("pressure", (0.5, 1)), Drive("random", (0.75, 1.1))),
    blend_mode="multiply",
)

#: A can of paint: a mist of fine drops, thickest along the middle.
spray = Brush(size=34, dab=0.035, spacing=0.07, scatter=0.5, flow=0.6, size_by=Drive("random", (0.4, 1, 2)))
