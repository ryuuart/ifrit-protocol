"""Drawing on a graphics.

A :class:`Graphics` is a surface and the verbs that draw on it. It records
what it is told to draw into a :class:`~sigil.Picture`: nothing is
rasterised here, so a graphics can be used anywhere, and what it recorded
can be read back as text, shown on a page, worn by a world, or handed to
the compositor.

A graphics keeps a current fill, stroke, type and transform, in the way a
p5.js sketch expects: set them, then draw. Lengths are in the surface's
units with y running down, angles are in radians, and a circle is given
by its radius.
"""

from __future__ import annotations

import itertools
import math
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Callable, Iterable, Iterator, Literal, Sequence

from . import _instances as many
from . import compositor as composition
from . import text as typesetting
from ._native import Gradient, Image, Path, Pattern, Picture, check_paint
from .color import in_range
from .geometry import IDENTITY, Transform, coefficients
from .painter import extent

if TYPE_CHECKING:
    from typing_extensions import Buffer

__all__ = ["Graphics"]

# What a composition shown in a drawing is called until the drawing is
# painted, which is when the frame gives it a name. No two drawings share
# one, so a drawing drawn into another brings no name the other has.
_UNPAINTED = "unpainted composition "
_unpainted = itertools.count(1)

# Colour text a paint was given as and read, so that text set again is not
# read again. Let go whole once it holds this much.
_COLORS = 4096
_colors: set[str] = set()

# How far past a box a shape may reach and still end with it, in units: what rounding makes of one that does.
_BESIDE = 1.0 / 64.0

# What a text style is that a call does not state, where None takes one back.
_UNSAID: Any = object()


def _reached(start: float, extent: float, room: float, surface: float) -> tuple[float, float]:
    """Where along one axis a paint laid in a ``room`` begins and ends to reach over ``extent`` from ``start``.

    It is moved by whole units, so that its pixels are those of what it is
    painted on, and reaches no further past the room on either side than
    half of the ``surface``, so that a device has room for it.
    """
    most = math.ceil(surface / 2)
    before, after = (min(most, max(0, math.ceil(past - _BESIDE))) for past in (-start, start + extent - room))
    return -before, room + after


def _usable(verb: str, paint):
    """``paint``, or a refusal of one that nothing can be painted with, by the ``verb`` it was given to."""
    if paint is None or isinstance(paint, (Gradient, Image, Pattern, composition.Node)):
        return paint
    text = isinstance(paint, str)
    if text and paint in _colors or not text and composition.is_maker(paint):
        return paint
    try:
        check_paint(paint)
    except TypeError:
        raise TypeError(f"{verb}() takes a colour, a Gradient, an Image, a pattern of one, a composition or a maker, "
                        f"not {paint!r}") from None
    if text:
        if len(_colors) >= _COLORS:
            _colors.clear()
        _colors.add(paint)
    elif not isinstance(paint[0], str):
        in_range(f"{verb}()", paint)
    return paint


def _even_odd(rule: str) -> bool:
    """Whether a fill rule is the even-odd one, or a refusal of what is no fill rule."""
    if rule not in ("nonzero", "evenodd"):
        raise ValueError(f"{rule!r} is not a fill rule: use nonzero or evenodd")
    return rule == "evenodd"


def _named(given) -> str:
    """What a refusal calls ``given``: a composition by its kind, as its programs would run on for pages."""
    return f"a composition ({type(given).__name__})" if isinstance(given, composition.Node) else repr(given)


def _is_cased(paint: list | tuple) -> bool:
    """Whether the list a pen's stroke was given is one of strokes, not the numbers of one colour."""
    return not any(isinstance(part, str) or hasattr(part, "__float__") for part in paint)


def _strokes(listed) -> list[tuple[object, float]]:
    """A list of strokes read, each a paint and a width, or a refusal of what is not one."""
    expected = "stroke() takes a paint, or a list of strokes with the first on top, each (paint, width)"
    if not listed:
        raise ValueError(f"{expected}: an empty list draws nothing, which no_stroke() says")
    read = []
    for each in listed:
        if not isinstance(each, (list, tuple)) or len(each) != 2:
            raise TypeError(f"{expected}, not {_named(each)}")
        paint, width = each
        if paint is None or not hasattr(width, "__float__") or not 0.0 < float(width) < math.inf:
            raise ValueError(f"{expected}, the width a number above 0, not {(paint, width)!r}")
        read.append((_usable("stroke", paint), float(width)))
    return read


class _State:
    """The paint, type and placement a graphics draws with.

    Every field holds a value that is replaced, never changed in place:
    ``type`` among them is a new dict whenever a verb sets type. So a copy
    that shares every field with the state it copies is a save of it.
    """

    __slots__ = ("fill", "stroke", "weight", "casing", "cap", "join", "miter_limit", "dash", "dash_offset", "transform",
                 "type", "align", "even_odd")

    def __init__(self):
        self.fill: object | None = "#ffffff"
        self.stroke: object | None = "#000000"
        self.weight: float = 1.0
        #: The strokes laid beneath that one, each a paint and a width, the lowest first.
        self.casing: tuple[tuple[object, float], ...] = ()
        self.cap: str = "butt"
        self.join: str = "miter"
        self.miter_limit: float = 4.0
        self.dash: tuple[float, ...] | None = None
        self.dash_offset: float = 0.0
        self.transform: Transform = IDENTITY
        self.type: dict = {"font_size": 16.0}
        self.align: tuple[str, str] = ("left", "alphabetic")
        self.even_odd: bool = False

    def copy(self) -> "_State":
        copied = _State.__new__(_State)
        copied.fill, copied.stroke, copied.weight = self.fill, self.stroke, self.weight
        copied.casing, copied.cap, copied.join, copied.miter_limit = self.casing, self.cap, self.join, self.miter_limit
        copied.dash, copied.dash_offset, copied.transform = self.dash, self.dash_offset, self.transform
        copied.type, copied.align, copied.even_odd = self.type, self.align, self.even_odd
        return copied

    def unplaced(self) -> tuple:
        """Every field but the transform: what decides how something is drawn, wherever it is placed."""
        return (self.fill, self.stroke, self.weight, self.casing, self.cap, self.join, self.miter_limit, self.dash,
                self.dash_offset, self.type, self.align, self.even_odd)

    def strokes(self) -> tuple[tuple[object, float], ...]:
        """The strokes an outline is drawn with, each a paint and a width, in the order they are laid."""
        if self.stroke is None or not self.weight > 0.0:
            return self.casing
        return (*self.casing, (self.stroke, self.weight))

    def alone(self, fill: object | None, stroke: object | None, weight: float) -> "_State":
        """A copy that is placed nowhere and draws with one fill and one stroke."""
        copied = self.copy()
        copied.fill, copied.stroke, copied.weight, copied.casing = fill, stroke, weight, ()
        copied.transform = IDENTITY
        return copied


class _Saving:
    """What ``with graphics.state():`` enters: a push on the way in and a pop on the way out."""

    __slots__ = ("graphics",)

    def __init__(self, graphics: "Graphics"):
        self.graphics = graphics

    def __enter__(self) -> "Graphics":
        self.graphics.push()
        return self.graphics

    def __exit__(self, *raised) -> None:
        self.graphics.pop()


class Graphics:
    """A surface ``width`` by ``height`` units, recording what is drawn on it into a picture."""

    def __init__(self, width: float, height: float, *, picture: Picture | None = None):
        self.width = float(width)
        self.height = float(height)
        self.picture = Picture() if picture is None else picture
        #: Each composition the picture shows: the name the picture has it
        #: under, the composition, the size it is shown at and how many
        #: times finer than the picture is read it is made.
        self._shows: list[list] = []
        #: How many times a composition was shown or painted with, whether
        #: or not the picture already showed it.
        self._shown = 0
        # Whether nobody draws on it once it is shown but who made it, and says so elsewhere.
        self._lasting = False
        self._state = _State()
        self._saved: list[_State] = []
        self._layers = 0
        # How many times larger what is recorded here is laid down than it
        # is recorded, and how many times finer than the frame's own pixels
        # what shows it reads it.
        self._enlarged = self._read = 1.0
        # How many of the layers open blend otherwise than normally, and
        # the deviation of the widest blur among them, in this surface's units.
        self._blended = 0
        self._blurred = 0.0
        self._shape: Path | None = None
        self._shape_begun = False

    # -- the surface ---------------------------------------------------

    def clear(self, color=None) -> None:
        """Wipes the surface to transparent, or to ``color``, and resets the transform.

        What was drawn before is gone; the fill, stroke and type stay as
        they were set.
        """
        if self._layers or self._shape is not None:
            raise RuntimeError("clear() inside a layer or a shape: close it first")
        color = _usable("clear", color)
        self.picture = Picture()
        self._shows = []
        self._state.transform = IDENTITY
        if color is not None:
            self.picture.fill(Path.rect(0, 0, self.width, self.height), self._paint_of(color))

    def _wipe(self) -> None:
        """Wipes the surface and puts every setting back as a new graphics has it."""
        self._layers = self._blended = 0
        self._blurred = 0.0
        self._shape = None
        self._saved = []
        self._state = _State()
        self.clear()

    # -- paint ---------------------------------------------------------

    def fill(self, paint) -> None:
        """What shapes and text are filled with: a colour, a gradient, an image or a composition.

        A gradient's points and an image are laid from the pen's origin,
        as a canvas lays them, whatever they paint: one gradient runs
        through a shape and a text drawn side by side, and through every
        letter that :meth:`glyphs` puts somewhere of its own. An image is
        laid once and its edge carried on; ``image.pattern()`` is the
        paint that repeats it.

        A composition is made at the size of this graphics and laid from
        the pen's origin too, so that what it paints is a window onto it.
        A maker (another graphics, a page, a world) is
        painted with as the composition that shows it. Either stays on
        the graphics device, so a frame painted with one is drawn there.
        """
        self._state.fill = _usable("fill", paint)

    def no_fill(self) -> None:
        self._state.fill = None

    def stroke(self, paint: object | Sequence[tuple[object, float]]) -> None:
        """What outlines are drawn with: any paint :meth:`fill` takes, as wide as :meth:`stroke_width` says.

        A list of ``(paint, width)`` draws every outline once with each,
        the first on top as CSS lists what lies over what, so the widest
        comes last and is seen either side of the one before it: a cased
        line is ``[("gold", 5), ("black", 8)]``. They all have the pen's
        cap, join and dash. Each is laid along the whole of what one call
        draws before the one over it, every line of :meth:`lines` and every
        mark of :meth:`instances`, so lines that cross or meet are joined
        inside one casing. The first is the pen's stroke wherever there is
        one alone: :meth:`stroke_width` is the width of that, and a colour
        for each line or mark is its colour.
        """
        state = self._state
        if isinstance(paint, (list, tuple)) and _is_cased(paint):
            (state.stroke, state.weight), *beneath = _strokes(paint)
            state.casing = tuple(reversed(beneath))
            return
        state.stroke, state.casing = _usable("stroke", paint), ()

    def _ink(self, paint):
        """What is put down wherever ``paint`` is named, which is ``paint``.

        Every fill and every stroke asks here, once, by :meth:`_paint_of` or :meth:`_paint_against`, so a graphics that
        prints what it is told in something else than its colours answers otherwise here. The colours that a text was set
        with, that of a layer's shadow and those given in an array are recorded as they are.
        """
        return paint

    def _in_its_colors(self, draw: Callable[[], object]) -> None:
        """Has ``draw`` draw here in the very colours it names, whatever :meth:`_ink` answers for them.

        A shadow is drawn so, and what was drawn before in colours that are no longer told.
        """
        draw()

    def _paint_of(self, paint):
        """What this graphics puts down for a paint, as the picture takes it."""
        return self._made_whole(self._ink(paint))

    def _made_whole(self, paint):
        """A paint as the picture takes it: a composition as the surface it is made in, as large as this graphics, by its name here."""
        if isinstance(paint, composition.Node) or composition.is_maker(paint):
            return (self._show(composition._node(paint), self.width, self.height), self.width, self.height)
        return paint

    def _paint_against(self, paint, width: float, height: float, bounds: tuple[float, float, float, float] | None = None):
        """A paint laid against a box, as the picture takes it, and the transform that places it where it has one.

        A composition is made at the size of the box. ``bounds`` is the rectangle round what is painted, from the
        corner of the box, where that may reach past it: a composition that goes on past its room is made over all
        of that, and any other carries the colours of its edge on.
        """
        paint = self._ink(paint)
        if not (isinstance(paint, composition.Node) or composition.is_maker(paint)):
            return paint, None
        node = composition._node(paint)
        if bounds is not None:
            x, y, wide, high = bounds
            (left, right), (top, bottom) = (_reached(x, wide, width, self.width), _reached(y, high, height, self.height))
            whole = (left, top, right, bottom) == (0, 0, width, height)
            going_on = None if whole else node._past(left, top, (width, height))
            if going_on is not None:
                size = right - left, bottom - top
                return (self._show(going_on, *size), *size), (1.0, 0.0, 0.0, 1.0, left, top)
        return (self._show(node, width, height), width, height), None

    def no_stroke(self) -> None:
        self._state.stroke, self._state.casing = None, ()

    def stroke_width(self, width: float) -> None:
        """How wide outlines are drawn, the first of them where :meth:`stroke` was given a list."""
        self._state.weight = float(width)

    def stroke_linecap(self, linecap: str) -> None:
        """How an open outline ends: butt, round or square."""
        self._state.cap = linecap

    def stroke_linejoin(self, linejoin: str, miterlimit: float = 4.0) -> None:
        """How an outline turns a corner: miter, round or bevel, a miter longer than ``miterlimit`` times the width cut."""
        self._state.join = linejoin
        self._state.miter_limit = miterlimit

    def stroke_dasharray(self, dasharray: Sequence[float] | None, dashoffset: float = 0.0) -> None:
        """Lengths of dash and gap in turn along an outline, begun ``dashoffset`` into them; ``None`` draws it solid.

        Drawing an outline refuses a length below nought, and lengths that
        come to more than a million dashes and gaps along it.
        """
        self._state.dash = None if dasharray is None else tuple(float(length) for length in dasharray)
        self._state.dash_offset = dashoffset

    def fill_rule(self, rule: str) -> None:
        """Which parts of a self-crossing shape are inside: nonzero or evenodd."""
        self._state.even_odd = _even_odd(rule)

    # -- placement -----------------------------------------------------

    def translate(self, x: float, y: float) -> None:
        self._state.transform = self._state.transform @ Transform.translate(x, y)

    def rotate(self, angle: float) -> None:
        self._state.transform = self._state.transform @ Transform.rotate(angle)

    def scale(self, x: float, y: float | None = None) -> None:
        self._state.transform = self._state.transform @ Transform.scale(x, y)

    def apply(self, transform: Transform | Sequence[float]) -> None:
        """Places what is drawn next by ``transform`` inside the current placement."""
        self._state.transform = self._state.transform @ Transform(coefficients(transform))

    def reset_transform(self) -> None:
        self._state.transform = IDENTITY

    @property
    def transform(self) -> Transform:
        return self._state.transform

    def push(self) -> None:
        """Remembers the paint, type and placement, to be restored by :meth:`pop`."""
        self._saved.append(self._state.copy())

    def pop(self) -> None:
        if not self._saved:
            raise RuntimeError("pop() without a push() before it")
        self._state = self._saved.pop()

    def state(self) -> _Saving:
        """``with graphics.state():`` restores paint, type and placement on the way out."""
        return _Saving(self)

    @contextmanager
    def layer(self, *, opacity: float = 1.0, blend_mode: str = "normal", blur: float | None = None,
              shadow: tuple | None = None, clip: Path | None = None,
              fill_rule: Literal["nonzero", "evenodd"] = "nonzero") -> Iterator["Graphics"]:
        """Draws what is inside the ``with`` apart, then composites it as one.

        ``opacity`` fades the group as a whole, so overlapping shapes
        inside it do not show through each other; ``blur`` is the
        standard deviation of a Gaussian, as in CSS's ``blur()``;
        ``shadow`` is ``(x, y, blur, colour)`` as CSS writes a shadow,
        whose blur is twice that deviation; ``clip`` is a path, in
        the current placement, outside which nothing is drawn, and
        ``fill_rule`` says which parts of one that crosses itself are
        inside, whatever rule the pen fills shapes by. A layer takes a blur
        or a shadow, not both.

        ``blend_mode`` names how the group meets what is beneath it in the
        layer it is drawn in. A CSS mix-blend-mode name mixes their
        colours, and ``"plus-lighter"`` sums them. A compositing name of a 2D
        canvas says which of the two shows, the source being this group
        and the destination what is beneath: ``"destination-out"`` cuts
        the group's shape out of what is beneath, ``"destination-in"``
        keeps what is beneath only inside it, and ``"source-in"``,
        ``"source-out"``, ``"source-atop"``, ``"destination-over"``,
        ``"destination-atop"`` and ``"xor"`` are the rest. What is
        beneath is everything drawn so far in the enclosing layer, so a
        cut meant for one drawing is made inside a layer that holds that
        drawing alone.
        """
        self.picture.push(clip, coefficients(self._state.transform), opacity, blend_mode, blur, shadow,
                          _even_odd(fill_rule))
        blended, blurred = blend_mode != "normal", self._blurred
        self._layers += 1
        self._blended += blended
        if blur:
            across, skew, lean, down, _, _ = self._state.transform.coefficients
            self._blurred = max(blurred, blur * max(math.hypot(across, skew), math.hypot(lean, down)))
        try:
            yield self
        finally:
            self._layers -= 1
            self._blended -= blended
            self._blurred = blurred
            self.picture.pop()

    # -- shapes --------------------------------------------------------

    def path(self, path: Path) -> None:
        """Fills and strokes a path with the current paint."""
        state = self._state
        transform = coefficients(state.transform)
        if state.fill is not None:
            self.picture.fill(path, self._paint_of(state.fill), transform, state.even_odd)
        if state.casing:
            self._case(path)
        if state.stroke is not None and state.weight > 0.0:
            self.picture.stroke(path, self._paint_of(state.stroke), state.weight, transform, state.cap, state.join,
                                state.miter_limit, None if state.dash is None else list(state.dash),
                                state.dash_offset)

    def _case(self, path: Path) -> None:
        """Draws a path's outline with the strokes the pen lays beneath its first."""
        state = self._state
        for paint, width in state.casing:
            self.picture.stroke(path, self._paint_of(paint), width, coefficients(state.transform), state.cap, state.join,
                                state.miter_limit, None if state.dash is None else list(state.dash),
                                state.dash_offset)

    def rect(self, x: float, y: float, width: float, height: float, corner_radius: float = 0.0) -> None:
        if corner_radius > 0.0:
            self.path(Path.rounded_rect(x, y, width, height, corner_radius))
        else:
            self.path(Path.rect(x, y, width, height))

    def square(self, x: float, y: float, side: float, corner_radius: float = 0.0) -> None:
        self.rect(x, y, side, side, corner_radius)

    def circle(self, x: float, y: float, radius: float) -> None:
        self.path(Path.circle(x, y, radius))

    def ellipse(self, x: float, y: float, radius_x: float, radius_y: float | None = None) -> None:
        """An ellipse centred on ``(x, y)`` that reaches ``radius_x`` across and ``radius_y`` down, a circle with one."""
        self.path(Path.ellipse(x, y, radius_x, radius_x if radius_y is None else radius_y))

    def line(self, x0: float, y0: float, x1: float, y1: float) -> None:
        state, line = self._state, Path.line(x0, y0, x1, y1)
        if state.casing:
            self._case(line)
        if state.stroke is not None and state.weight > 0.0:
            self.picture.stroke(line, self._paint_of(state.stroke), state.weight, coefficients(state.transform),
                                state.cap, state.join, state.miter_limit,
                                None if state.dash is None else list(state.dash), state.dash_offset)

    def lines(self, ends, *, stroke=None, blend_mode: str = "normal") -> None:
        """Many lines, each stroked as :meth:`line` strokes one, from an array of their ends.

        ``ends`` is a row ``(x0, y0, x1, y1)`` for each line, or two
        points for each, as ``points[links]`` picks them. ``stroke`` is a
        colour for each in place of the pen's: an array of three or four
        numbers from 0 to 1 a row, or a list of colours. The lines are one
        operation of the picture, and one laid over another shows
        through it where they are see-through, or is blended with it as
        ``blend_mode`` says, in the words of :meth:`instances`.
        """
        places = many.segments(ends)
        strokes = None if stroke is None else many.colors("stroke", stroke, len(places))
        if not len(places):
            return
        self._scatter(Path.line(0, 0, 1, 0), None, places, strokes=strokes, even_strokes=True, blend_mode=blend_mode)

    def _scatter(self, mark: Path, fill, places, *, fills=None, strokes=None, tints=None, even_strokes: bool = False,
                 blend_mode: str = "normal") -> None:
        """Draws a path at many places, filled with ``fill`` and outlined with the strokes of the pen.

        It is one operation of the picture, or where the pen has several
        strokes one for the fill and one for each of them. ``fills``,
        ``strokes`` and ``tints`` are a colour for each place; the
        stroke on top is the one that takes ``strokes``.
        """
        state = self._state
        if fills is not None:
            fill = tuple(fills[0].tolist())
        top = (state.stroke if strokes is None else tuple(strokes[0].tolist()), state.weight)
        passes = [(fill, top, fills, strokes)]
        if state.casing:
            passes = [(fill, (None, 0.0), fills, None), *((None, stroke, None, None) for stroke in state.casing),
                      (None, top, None, strokes)]
        for inside, (paint, width), inside_colors, stroke_colors in passes:
            alone = Graphics(self.width, self.height)
            alone._state = state.alone(self._paint_of(inside), self._paint_of(paint), width)
            alone.path(mark)
            if len(alone.picture):
                self.picture.instances(alone.picture, places, coefficients(state.transform), inside_colors, stroke_colors,
                                       None, tints, even_strokes=even_strokes, blend_mode=blend_mode)

    def point(self, x: float, y: float) -> None:
        """A dot as wide as the stroke, in the stroke's paint."""
        for paint, width in self._state.strokes():
            self.picture.fill(Path.circle(x, y, width / 2), self._paint_of(paint), coefficients(self._state.transform))

    def triangle(self, x0: float, y0: float, x1: float, y1: float, x2: float, y2: float) -> None:
        self.path(Path.polygon([(x0, y0), (x1, y1), (x2, y2)]))

    def quad(self, x0: float, y0: float, x1: float, y1: float, x2: float, y2: float,
             x3: float, y3: float) -> None:
        self.path(Path.polygon([(x0, y0), (x1, y1), (x2, y2), (x3, y3)]))

    def polygon(self, points: "Buffer | Iterable[Iterable[float]]", closed: bool = True) -> None:
        """The straight sides between ``points``, any run of pairs or an array of shape ``(n, 2)``.

        Many are one path, ``graphics.path(Path.polygons(corners))``.
        """
        self.path(Path.polygon(points, closed))

    def arc(self, x: float, y: float, radius_x: float, radius_y: float, start: float, end: float,
            mode: str = "open") -> None:
        """Part of an ellipse centred on ``(x, y)``, from the angle ``start`` to ``end``.

        ``mode`` says how the two ends meet: ``open`` leaves them apart,
        ``chord`` joins them with a line, ``pie`` joins both to the centre.
        """
        if mode not in ("open", "chord", "pie"):
            raise ValueError(f"{mode!r} is not an arc mode: use open, chord or pie")
        sweep = end - start
        if abs(sweep) >= math.tau:
            self.ellipse(x, y, radius_x, radius_y)
            return
        path = Path()
        # An arc is built from pieces of at most a quarter turn, each one
        # cubic curve, which is as close to an ellipse as a picture needs.
        pieces = max(1, math.ceil(abs(sweep) / (math.pi / 2)))
        step = sweep / pieces
        handle = 4 / 3 * math.tan(step / 4)
        angle = start
        if mode == "pie":
            path.move_to(x, y)
            path.line_to(x + radius_x * math.cos(angle), y + radius_y * math.sin(angle))
        else:
            path.move_to(x + radius_x * math.cos(angle), y + radius_y * math.sin(angle))
        for _ in range(pieces):
            after = angle + step
            cos0, sin0, cos1, sin1 = math.cos(angle), math.sin(angle), math.cos(after), math.sin(after)
            path.bezier_curve_to(
                x + radius_x * (cos0 - handle * sin0), y + radius_y * (sin0 + handle * cos0),
                x + radius_x * (cos1 + handle * sin1), y + radius_y * (sin1 - handle * cos1),
                x + radius_x * cos1, y + radius_y * sin1,
            )
            angle = after
        if mode != "open":
            path.close()
        self.path(path)

    def bezier(self, x0: float, y0: float, c0x: float, c0y: float, c1x: float, c1y: float,
               x1: float, y1: float) -> None:
        path = Path()
        path.move_to(x0, y0)
        path.bezier_curve_to(c0x, c0y, c1x, c1y, x1, y1)
        self.path(path)

    def begin_shape(self) -> None:
        """Starts a shape made of the vertices that follow, until :meth:`end_shape`."""
        self._shape = Path()
        self._shape_begun = False

    def vertex(self, x: float, y: float) -> None:
        shape = self._open_shape()
        if self._shape_begun:
            shape.line_to(x, y)
        else:
            shape.move_to(x, y)
            self._shape_begun = True

    def quadratic_vertex(self, cx: float, cy: float, x: float, y: float) -> None:
        self._open_shape().quadratic_curve_to(cx, cy, x, y)

    def bezier_vertex(self, c0x: float, c0y: float, c1x: float, c1y: float, x: float, y: float) -> None:
        self._open_shape().bezier_curve_to(c0x, c0y, c1x, c1y, x, y)

    def end_shape(self, closed: bool = False) -> None:
        """Draws the shape its vertices make, joined back to its first where it is ``closed``."""
        shape = self._open_shape()
        self._shape = None
        if not self._shape_begun:
            return
        if closed:
            shape.close()
        self.path(shape)

    def _open_shape(self) -> Path:
        if self._shape is None:
            raise RuntimeError("a vertex needs begin_shape() before it")
        return self._shape

    # -- pictures and images -------------------------------------------

    def image(self, image, x: float = 0.0, y: float = 0.0, width: float | None = None,
              height: float | None = None, opacity: float = 1.0, *,
              source_rect: tuple[float, float, float, float] | None = None,
              image_rendering: str = "auto") -> None:
        """Draws an image with its top left corner at ``(x, y)``, stretched to a size if one is given.

        ``source_rect`` is ``(x, y, width, height)`` in the image's pixels,
        the part of it to draw, which is then what is placed and stretched;
        nothing from beside it is mixed in at its edges, and what of it
        lies past the image is left empty. ``image_rendering`` is
        ``"auto"``, which mixes neighbouring pixels where the image is
        drawn at another size, or ``"pixelated"``, which shows the nearest
        as a square of its colour. Both are for an :class:`~sigil.Image`.

        A composition is drawn the same way. It has no size of its own,
        so it is given one here and made at it: a shader in it fills
        ``width`` by ``height``, a maker in it is drawn over that. It
        stays on the graphics device, so a frame with one in a drawing is
        drawn there.

        A maker is drawn as the composition that shows it, at its own
        size where none is given: a world or a guest stretched over the
        size, a graphics or a page from its top left corner in its own
        units.
        """
        if not isinstance(image, Image) and (source_rect is not None or image_rendering != "auto"):
            raise TypeError(f"image() takes a source_rect and an image_rendering for an Image, not for {_named(image)}")
        if composition.is_maker(image):
            if width is None or height is None:
                across, down = extent(image)
                width, height = across if width is None else width, down if height is None else height
            image = composition.Shown(image)
        if isinstance(image, composition.Node):
            if width is None or height is None:
                raise ValueError("a composition has no size of its own: give image() the width and height "
                                 "to make it at")
            named = self._show(image, float(width), float(height))
            self.picture.surface(named, width, height,
                                 coefficients(self._state.transform @ Transform.translate(x, y)), opacity)
            return
        if not isinstance(image, Image):
            raise TypeError(f"image() draws an Image, a composition or a maker, not {_named(image)}"
                            + (": draw() draws a Picture" if isinstance(image, Picture) else ""))
        if source_rect is None:
            across, down = image.width, image.height
        else:
            across, down = source_rect[2:]
            if not (across > 0.0 and down > 0.0):
                raise ValueError(f"the width and the height of a source_rect are more than 0, not {across} and {down}")
        if width is None and height is None:
            width, height = across, down
        elif width is None:
            width = across * height / down
        elif height is None:
            height = down * width / across
        placed = self._state.transform @ Transform.translate(x, y) @ Transform.scale(width / across, height / down)
        self.picture.image(image, coefficients(placed), opacity, source_rect, image_rendering)

    def draw(self, picture: "Picture | Graphics", x: float = 0.0, y: float = 0.0) -> None:
        """Draws another picture, or what another graphics has drawn so far, with its origin at ``(x, y)``.

        A graphics that shows compositions is drawn as itself and not as
        its picture, since it is the graphics that knows what they are.
        """
        if isinstance(picture, Graphics):
            picture = self._adopt(picture)
        self.picture.append(self._apart(picture), coefficients(self._state.transform @ Transform.translate(x, y)))

    def _stretch(self, picture: Picture, natural: tuple[float, float], width: float, height: float) -> None:
        """Draws the picture of a maker ``natural`` in size over ``width`` by ``height``, the pen moved and scaled to it.

        A maker's surface is its own and ends at its size, so nothing it
        drew past that shows, and what it blends meets what it drew itself
        and nothing beneath it. One that neither runs over nor blends
        with what lies outside it is drawn with no layer round it.
        """
        across, down = natural
        if across <= 0.0 or down <= 0.0:
            return
        self.scale(width / across, height / down)
        ink = picture.ink_bounds()
        within = ink is None or (ink[0] >= 0.0 and ink[1] >= 0.0 and ink[0] + ink[2] <= across
                                 and ink[1] + ink[3] <= down)
        # One a texture of it could stand for reads nothing of what is beneath it.
        if within and picture.alone(1.0) is not None:
            self.draw(picture)
        else:
            with self.layer(clip=Path.rect(0.0, 0.0, across, down)):
                self.draw(picture)

    def instances(self, mark: "Path | Image | Picture | Graphics", position, *, rotate=0.0, scale=1.0, fill=None,
                  stroke=None, opacity=None, tint=None, blend_mode: str = "normal",
                  stroke_scaling: bool = True) -> None:
        """Draws one mark at many places, given as arrays, as one operation.

        ``position`` is an array of ``(x, y)``, a row for each place, and the
        mark is drawn as if the pen were moved there, turned by
        ``rotate`` and scaled by ``scale``, once for each in their order.
        ``rotate`` is an angle in radians and ``scale`` a number, one for
        all or one for each; ``scale`` may be a row ``(across, down)`` for
        each too. A stroke is scaled with its mark, but with
        ``stroke_scaling=False`` it is as wide wherever the mark is put as
        the pen draws it here, and a gradient or an image it is painted
        with stays where the pen is.

        A path is filled and stroked with the current paint about its own
        origin, a pen with several strokes laying each at every place
        before the next. A gradient or an image it is painted with goes with it; a
        composition stays where the pen is, so that each mark is a window
        onto one picture. An image stands with its middle on the place,
        faded by ``opacity``, one number from 0 to 1 for all or one for
        each. ``fill`` and ``stroke`` are a colour for each place in
        place of the pen's: an array of three or four numbers from 0 to 1
        a row, or a list of colours. Another graphics or a picture is
        drawn as it was recorded, about its origin, and ``fill`` and
        ``stroke`` then colour everything it fills and strokes. ``tint``,
        a colour for each place as ``fill`` is, multiplies all that the
        mark paints, so an image or a gradient keeps its shades and what is
        white in it becomes the colour.

        ``blend_mode`` is how each mark meets what is beneath it, the marks
        drawn before it among that, by the names :meth:`layer` takes, so
        with ``"plus-lighter"`` marks that overlap brighten one another. A
        name that changes what is beneath where the mark is not, such as
        ``"destination-in"``, is for a layer round the whole call.

        A mark holds no layer: one goes round the whole call. A graphics
        or a picture that shows a composition, or is painted with one, is
        refused. A graphics given to itself is drawn as far as it has
        come.
        """
        places = many.transforms(position, rotate, scale)
        count = len(places)
        if not count:
            return
        fills = None if fill is None else many.colors("fill", fill, count)
        strokes = None if stroke is None else many.colors("stroke", stroke, count)
        opacities = None if opacity is None else many.opacities(opacity, count)
        if opacities is not None and not isinstance(mark, Image):
            raise ValueError("instances() fades an image by its opacity; a shape is faded by the alpha of its fill and stroke")
        tints = None if tint is None else many.colors("tint", tint, count)
        if isinstance(mark, Graphics):
            picture = self._apart(mark.finish())
        elif isinstance(mark, Picture):
            picture = self._apart(mark)
        elif isinstance(mark, Path):
            self._scatter(mark, self._state.fill, places, fills=fills, strokes=strokes, tints=tints,
                          even_strokes=not stroke_scaling, blend_mode=blend_mode)
            return
        elif isinstance(mark, Image):
            if fills is not None or strokes is not None:
                raise ValueError("instances() takes a fill and a stroke for a shape; an image is coloured by its tint")
            alone = Graphics(self.width, self.height)
            alone.image(mark, -mark.width / 2, -mark.height / 2)
            picture = alone.picture
        else:
            raise TypeError(f"instances() draws a Path, an Image, a Picture or a Graphics, not {_named(mark)}")
        if isinstance(mark, (Graphics, Picture)) and picture.surfaces():
            raise ValueError("a graphics or a picture drawn at many places shows no composition and is painted with none")
        self.picture.instances(picture, places, coefficients(self._state.transform), fills, strokes, opacities, tints,
                               even_strokes=not stroke_scaling, blend_mode=blend_mode)

    def _show(self, shown: composition.Node, width: float, height: float, density: float = 1.0) -> str:
        """The name the picture has a composition under at a size and a density, entering it if it is new here."""
        self._shown += 1
        for name, node, *made in self._shows:
            same = node is shown or (isinstance(node, composition.Shown) and isinstance(shown, composition.Shown)
                                     and node.maker is shown.maker)
            if same and made == [width, height, density]:
                return name
        name = f"{_UNPAINTED}{next(_unpainted)}"
        self._shows.append([name, shown, width, height, density])
        return name

    def _enlargement(self) -> float:
        """How many times larger than its units what is drawn now is laid down, the more so of its two directions."""
        across, skew, lean, down, _, _ = self._state.transform.coefficients
        return self._enlarged * max(math.hypot(across, skew), math.hypot(lean, down))

    def _compose(self, shown, x: float, y: float, width: float, height: float, density: float) -> None:
        """Draws a composition as :meth:`image` does, made ``density`` times finer than this drawing is read."""
        named = self._show(composition._node(shown), float(width), float(height), density)
        self.picture.surface(named, width, height, coefficients(self._state.transform @ Transform.translate(x, y)), 1.0)

    def _apart(self, picture: Picture) -> Picture:
        """``picture``, or a copy of it where it is the one this graphics is recording into."""
        return picture.copy() if picture is self.picture else picture

    def _adopt(self, other: "Graphics") -> Picture:
        """Another graphics' picture as this one can hold it, with what it shows entered here too."""
        picture = other.finish()
        self._shown += len(other._shows)
        if other is self:
            return picture
        # A name a frame gave may be one this picture has for something
        # else, so each goes back to a name nothing shares.
        painted = {show[0]: f"{_UNPAINTED}{next(_unpainted)}" for show in other._shows
                   if not show[0].startswith(_UNPAINTED)}
        if painted:
            picture = picture.copy()
            picture.rename_surfaces(painted)
        self._shows.extend([painted.get(name, name), *made] for name, *made in other._shows)
        return picture

    # -- type ----------------------------------------------------------

    def text_style(self, font_family: str | None = _UNSAID, font_size: float | str | None = _UNSAID, **style) -> None:
        """Sets what text is drawn in: any of the text style properties, and no more than are given.

        ``font_family`` is a CSS family list and ``font_size`` how large
        the letters are; ``font_weight``, ``font_style``,
        ``letter_spacing`` and the rest are given by name. ``None`` takes
        one back to what text is set in where nothing says.
        """
        # The type is replaced, never changed in place, so a saved state keeps the one it had.
        typed = dict(self._state.type)
        stated = {"font_family": font_family, "font_size": font_size, **style}
        for name, value in typesetting._expanded(stated).items():
            if value is _UNSAID:
                continue
            if name not in typesetting.STYLE or name == "color":
                raise ValueError(f"'{name}' is not a text style a graphics keeps: the fill is the text's colour")
            if value is None:
                typed.pop(name, None)
            else:
                typed[name] = value
        self._state.type = typed

    def text_align(self, text_align: str, text_baseline: str = "alphabetic") -> None:
        """Which point of the text ``text()`` is given, by the canvas's names.

        ``text_align`` is across: left, center or right. ``text_baseline``
        is down: alphabetic (the baseline of the first line), top, middle
        or bottom, the last three of all the lines together.
        """
        if text_align not in ("left", "center", "right"):
            raise ValueError(f"{text_align!r} is not a 'text_align' of a pen: use left, center or right")
        if text_baseline not in ("alphabetic", "top", "middle", "bottom"):
            raise ValueError(f"{text_baseline!r} is not a 'text_baseline': use alphabetic, top, middle or bottom")
        self._state.align = (text_align, text_baseline)

    def text_layout(self, text: str, width: float | None = None, **options) -> typesetting.TextLayout:
        """Sets text in the current type without drawing it.

        ``options`` are those of :func:`sigil.text.layout`: a ``flow``
        to fill, a ``text_wrap``, ``max_lines`` and a ``text_overflow``, and any style property to set this text apart from
        the current type.
        """
        broken = width is not None or options.get("flow") is not None
        options.setdefault("text_align", self._state.align[0] if broken else "start")
        return typesetting.layout(str(text), width=width,
                                  **{**self._state.type, **typesetting._expanded(options)})

    def text(self, text, x: float, y: float, width: float | None = None,
             **options) -> typesetting.TextLayout:
        """Draws text at ``(x, y)`` and returns how it was set.

        With a ``width`` the text is broken into lines that wide and
        ``x`` is the left of that column; without one it is a single line
        placed by :meth:`text_align`. ``options`` are those of
        :meth:`text_layout`.

        ``text`` may be a layout already set, by :meth:`text_layout`
        or :func:`sigil.text.layout`, which is drawn as it was set: text
        that does not change is set once and drawn every frame. ``x`` is
        then the left of what it was set in, as with a ``width``.

        The letters are filled, and with no fill drawn in outline with every
        stroke of the pen, its cap, join and dash, as a path is.
        """
        if isinstance(text, typesetting.TextLayout):
            if width is not None or options:
                raise ValueError("a layout is already set: its width and options were given when it was")
            set_text = text
        else:
            set_text = self.text_layout(text, width, **options)
        text_align, text_baseline = self._state.align
        if set_text.vertical and text_baseline == "alphabetic":
            # Columns have no baseline to hang from: their top is given.
            text_baseline = "top"
        left = x
        if width is None and set_text is not text:
            left = x - {"left": 0.0, "center": set_text.width / 2, "right": set_text.width}[text_align]
        top = y - {"alphabetic": set_text.baseline, "top": 0.0, "middle": set_text.height / 2,
                   "bottom": set_text.height}[text_baseline]
        placed = self._state.transform @ Transform.translate(left, top)
        set_text._draw_backgrounds(self.picture, placed)
        first, state = len(self.picture), self._state
        if state.fill is not None:
            set_text._draw(self.picture, placed, self._paint_of(state.fill))
        else:
            for paint, stroke_width in state.strokes():
                set_text._draw(self.picture, placed, self._paint_of(paint),
                               (stroke_width, state.cap, state.join, state.miter_limit, state.dash, state.dash_offset))
        self.picture.lay_paints(first, coefficients(self._state.transform))
        return set_text

    def glyph(self, layout: typesetting.TextLayout, glyph: typesetting.Glyph, x: float = 0.0, y: float = 0.0,
              transform: Transform | None = None, fill=None) -> None:
        """Draws one glyph of a layout whose top left corner is at ``(x, y)``.

        ``transform`` turns and scales the glyph about its own origin on
        the baseline, which is what moves letters one at a time. ``fill``
        stands in place of the pen's, and like it is laid from the pen's
        origin.
        """
        where = Transform.translate(glyph.x, glyph.y)
        if transform is not None:
            where = where @ transform
        self.glyphs(layout, [typesetting.PlacedGlyph(glyph.run, glyph.index, where, fill)], x, y)

    def glyphs(self, layout: typesetting.TextLayout, placed, x: float = 0.0, y: float = 0.0) -> None:
        """Draws glyphs of a layout where each :class:`sigil.text.PlacedGlyph` puts it.

        ``(x, y)`` is where the layout's top left corner would be. A
        placed glyph with no paint of its own takes the current fill.
        Either is laid from the pen's origin, wherever the glyph is put
        and however it is turned. The pen's stroke is not drawn: a
        :class:`sigil.glyphs.Piece` is what outlines a letter. Nor is what the
        layout has beside its letters: the background of a span, the lines
        under, over and through them, a ruby and the marks of emphasis.
        """
        first = len(self.picture)
        placed = [typesetting.PlacedGlyph(*each) for each in placed]
        # A composition several letters are painted with is shown once.
        paints = {id(each.fill): each.fill for each in placed if each.fill is not None}
        paints = {name: self._paint_of(paint) for name, paint in paints.items()}
        placed = [each if each.fill is None else each._replace(fill=paints[id(each.fill)]) for each in placed]
        layout._draw_placed(self.picture, placed, self._state.transform @ Transform.translate(x, y),
                            self._paint_of(self._state.fill))
        self.picture.lay_paints(first, coefficients(self._state.transform))

    def text_on_path(self, text, path: Path, start_offset: float | str = 0.0, **options) -> list:
        """Draws text on a path, starting ``start_offset`` along it, and returns where each glyph went.

        ``text`` is a string, set in the current type, or a layout
        already set. The baseline lies on the path. ``start_offset`` is a
        length or a share of the path such as ``"50%"``, and ``options`` are
        the words of :meth:`sigil.text.TextLayout.on_path`: ``text_anchor``,
        which part of the text stands there; ``side`` of the path and
        ``baseline_shift`` off it; ``text_length`` the text is brought to and
        ``length_adjust``, what gives way for it; and ``offset_rotate``,
        how each letter is turned.
        """
        layout = text if isinstance(text, typesetting.TextLayout) else self.text_layout(text)
        placed = layout.on_path(path, start_offset, **options)
        self.glyphs(layout, placed)
        return placed

    # -- finishing -----------------------------------------------------

    def _paint(self, painter) -> Picture:
        """The picture, with every composition it shows composed by ``painter`` and named as its frame names it."""
        picture = self.finish()
        if painter is None or not self._shows:
            return picture
        renamed: dict[str, str] = {}
        for show in self._shows:
            name, *made = show
            show[0] = painter.show(*made)
            if show[0] != name:
                renamed[name] = show[0]
        if renamed:
            if not all(name.startswith(_UNPAINTED) for name in renamed):
                # A frame painted before may hold the picture under the
                # names it was given then.
                picture = self.picture = picture.copy()
            picture.rename_surfaces(renamed)
        return picture

    def _wants(self, time: float) -> bool:
        # Whoever has it may have drawn on it since, which nothing tells of.
        return not self._lasting

    def finish(self) -> Picture:
        """The picture, once every layer and shape opened on the graphics is closed."""
        if self._layers or self._shape is not None:
            raise RuntimeError("the graphics still has a layer or a shape open")
        return self.picture
