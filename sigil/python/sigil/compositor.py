"""Compositions: how what the makers made becomes a frame.

A sketch holds makers: a :class:`~sigil.Graphics`, a
:class:`~sigil.page.Page`, a :class:`~sigil.world.World`. A
composition says how what they make is put together: stacked with
opacity and blending, blurred, run through a shader, or fed back from the
frame before. It takes the makers themselves, is a description, and
draws nothing; whoever paints it asks each maker for its picture at the
clock's time, and a device evaluates the rest.

A composition has no size of its own. Returned from ``draw`` it is the
frame; shown in a drawing, with ``graphics.image(composition, x, y, width,
height)``, it is made at the size it is shown at. Every node stands for
the whole of that size, and a maker in one is drawn over it. An image
stands wherever a maker does, stretched over the whole. A composition
is built from the functions here::

    frame = stack(solid("#101418"), canvas, layer(canvas, blur=12, blend_mode="plus-lighter", opacity=0.6))

Everything a composition is made from stays on the graphics device: what a
maker draws is rasterised into a texture there, a composition shown in a
drawing is a texture the drawing samples, and only the finished frame is
read back, when someone asks for its pixels.
"""

from __future__ import annotations

import math
import re
import weakref
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Callable, Sequence, TypeAlias

from . import _native
from ._length import number
from ._native import Image
from .color import Color, rgba
from .geometry import IDENTITY, Transform

__all__ = ["Node", "Composed", "solid", "layer", "stack", "shader", "previous", "BLEND_MODES"]

# How much shows of a layer and of what is beneath it, where the two meet: for each of them a share, and how much
# is added to that share for each part the other is opaque. They are the operators Porter and Duff name.
_OPERATORS = {
    "source-in": ((0, 1), (0, 0)),
    "source-out": ((1, -1), (0, 0)),
    "source-atop": ((0, 1), (1, -1)),
    "destination-over": ((1, -1), (1, 0)),
    "destination-in": ((0, 0), (0, 1)),
    "destination-out": ((0, 0), (1, -1)),
    "destination-atop": ((1, -1), (0, 1)),
    "xor": ((1, -1), (1, -1)),
}

#: The ways a layer combines with what is beneath it. The first four lay it over that, their colours mixed; the
#: rest are a 2D canvas's compositing operations by their names there, where the source is the layer and the
#: destination what is beneath it: ``destination-out`` erases by the layer, and ``destination-in`` masks by it.
BLEND_MODES = ("normal", "plus-lighter", "multiply", "screen", *_OPERATORS)

#: ``input0`` is what is beneath, and ``input1`` the layer.
COMPOSITE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let beneath = sample(input0, uv);
    let above = sample(input1, uv);
    return above * (params.layer.x + params.layer.y * beneath.a)
        + beneath * (params.beneath.x + params.beneath.y * above.a);
}
"""

#: A colour moved a share of the way to another, and by one of a surface's 256 levels at the least: a share of the
#: last few levels is less than a half of one, and rounded away would leave the colour where it was.
FADE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let before = sample(input0, uv);
    let left = params.toward - before;
    let level = min(abs(left), vec4<f32>(ceil(params.amount) / 255.0));
    return before + sign(left) * max(abs(left) * params.amount, level);
}
"""


class Node:
    """One step of a composition, standing for the whole of what the composition is made at."""

    def blurred(self, std_deviation: float) -> "Blur":
        """This node under a Gaussian blur of ``std_deviation`` units."""
        return Blur(self, number("std_deviation", std_deviation, "a blur of 0 or more", least=0.0))

    def faded(self, amount: float, toward: Color = "transparent") -> "Shader":
        """This node moved ``amount`` of the way to the colour ``toward``: 0 leaves it, and 1 is the colour.

        Fed back it always arrives. Every channel not there yet moves by
        a level at least, so a trail made with it fades away whole, where
        one under an ``opacity`` or a thin wash stops a few levels short
        and leaves a ghost::

            stack(solid("#0c0e18"), previous().faded(0.15, "#0c0e18"), canvas)

        The amount is of each frame, however long a frame is.
        """
        amount = number("amount", amount, "a number from 0 to 1", least=0.0, most=1.0)
        return shader(FADE, self, amount=amount, toward=_premultiplied(toward))

    def keyed(self, key) -> "Keyed":
        """This composition as one told apart by ``key`` from another that is alike.

        A composition shown in a drawing is the same one from frame to
        frame while its program and what it reads stay, whatever numbers
        it is given, so one that reads :func:`previous` finds its own
        history. Two that are alike in that are told apart by the order
        they are shown in, which a key replaces with a name that stays.
        """
        return Keyed(self, key)

    def sources(self) -> set[str]:
        """The names of the surfaces this composition reads, once painted."""
        return set()

    @property
    def needs_device(self) -> bool:
        """Whether only a graphics device can evaluate this: shaders, blurs and feedback do."""
        return True

    @property
    def feeds_back(self) -> bool:
        """Whether this reads the frame before it, so that frames must be drawn in order."""
        return any(node.feeds_back for node in self._inputs_of())

    def _inputs_of(self) -> tuple["Node", ...]:
        """The nodes this one is made from."""
        return ()

    def _wants(self, time: float) -> bool:
        """Whether this may come out otherwise at ``time`` than it last did, though nobody changed anything of it."""
        return any(node._wants(time) for node in self._inputs_of())

    def _past(self, left: float, top: float, room: tuple[float, float]) -> "Node | None":
        """This laid in a ``room``, a width and a height, as it goes on past it, from ``left`` and ``top`` of its corner.

        ``None`` for a composition that ends with its room, as a program does whose ``uv`` runs from one
        corner of it to the other.
        """
        return None

    def _native(self) -> _native.Node:
        """The composition as the device takes it. Lengths stay in units: the device knows the pixels a unit."""
        raise NotImplementedError

    def describe(self, indent: str = "") -> str:
        """The composition as text, one node a line, for reading and for comparing."""
        raise NotImplementedError

    def __str__(self) -> str:
        return self.describe()


@dataclass(frozen=True, eq=False)
class Shown(Node):
    """A maker, stretched over the frame, before it is painted."""

    maker: object

    @property
    def needs_device(self) -> bool:
        return False

    def _wants(self, time: float) -> bool:
        return wanted(self.maker, time)

    def describe(self, indent: str = "") -> str:
        return f"{indent}{type(self.maker).__name__.lower()} {_size(self.maker)}"


@dataclass(frozen=True)
class Keyed(Node):
    """A composition under a key, which says which one it is among those alike. It draws as the composition does."""

    node: Node
    key: object

    def _inputs_of(self) -> tuple[Node, ...]:
        return (self.node,)

    def sources(self) -> set[str]:
        return self.node.sources()

    @property
    def needs_device(self) -> bool:
        return self.node.needs_device

    def _past(self, left: float, top: float, room: tuple[float, float]) -> "Keyed | None":
        node = self.node._past(left, top, room)
        return None if node is None else replace(self, node=node)

    def _native(self) -> _native.Node:
        return self.node._native()

    def describe(self, indent: str = "") -> str:
        return self.node.describe(indent)


def _signature(node: Node) -> tuple:
    """What a painted composition is, apart from the numbers it is given.

    Its steps, the program of each shader with the names of its uniforms,
    and the names of the surfaces it reads. Two compositions with one
    signature are the same effect given different numbers.
    """
    if isinstance(node, Keyed):
        return _signature(node.node)
    if isinstance(node, Source):
        return ("source", node.name)
    if isinstance(node, Stack):
        return ("stack", tuple(_signature(item.node) for item in node.layers))
    if isinstance(node, Shader):
        return ("shader", node.wgsl, tuple(name for name, _ in node.uniforms),
                tuple(_signature(item) for item in node.inputs))
    if isinstance(node, Blur):
        return ("blur", _signature(node.input))
    return (type(node).__name__.lower(),)


@dataclass(frozen=True)
class Composed:
    """A composition made at a size of its own: what a frame holds for one a drawing shows or a world wears.

    ``node`` is the composition with every maker in it already a surface
    by name; ``width`` and ``height`` are in units, and the device makes
    it as fine as whatever reads it, times ``density``, which is more
    than one for a texture a camera comes close to.
    """

    node: Node
    width: float
    height: float
    density: float = 1.0

    def describe(self, indent: str = "") -> str:
        return self.node.describe(indent)

    def _native(self) -> tuple:
        """The composition as the device takes it: its description, its size in units and its density."""
        return (self.node._native(), self.width, self.height, self.density)


def _size(maker) -> str:
    width, height = getattr(maker, "width", None), getattr(maker, "height", None)
    return "" if width is None else f"{width:g} by {height:g}"


def is_maker(value) -> bool:
    """Whether something makes a picture when a composition is painted."""
    return callable(getattr(value, "_paint", None))


def wanted(maker, time: float) -> bool:
    """Whether ``maker`` may make another picture at ``time`` than it last did, though nothing said it would.

    A maker that knows answers by a method ``_wants``. Any other is taken
    to, so what shows it is painted in every frame.
    """
    wants = getattr(maker, "_wants", None)
    return True if wants is None else bool(wants(time))


#: What a composition is made of, and what is filtered, masked, repeated or lit: a composition, an image, or a maker of pictures, such as a graphics,
#: a tree, a page or a world.
Drawing: TypeAlias = Node | Image | object


class Tile:
    """A drawing alone in a texture of its own, ``width`` by ``height`` units of it and ``density`` times as fine."""

    def __init__(self, drawing: Drawing, width: float, height: float, density: float):
        self.drawing = drawing
        self.width, self.height, self.density = width, height, density

    def _paint(self, painter) -> Image | Composed:
        if isinstance(self.drawing, Image):
            return self.drawing
        return Composed(painter.composition(self.drawing), self.width, self.height, self.density)

    def _wants(self, time: float) -> bool:
        return not isinstance(self.drawing, Image) and wanted(self.drawing, time)


#: Each tile some composition shows, by what it is a tile of, so that a drawing shown twice is one texture. A
#: tile holds its drawing, so no other object has the drawing's identity while the tile is here.
_tiles: weakref.WeakValueDictionary[tuple, Shown] = weakref.WeakValueDictionary()


def tiled(drawing: Drawing, width: float, height: float, density: float = 1.0) -> Shown:
    """A drawing in a texture of its own, the same one for as long as something shows it."""
    key = (id(drawing), width, height, density)
    shown = _tiles.get(key)
    if shown is None:
        shown = _tiles[key] = Shown(Tile(drawing, width, height, density))
    return shown


def _node(item) -> Node:
    """A drawing as a node: a composition as it is, a maker as what shows it, and an image shown whole."""
    if isinstance(item, Node):
        return item
    if isinstance(item, Image):
        # An image has no pen and paints nothing, so it is stood up as a maker: a tile as large as its pixels.
        return tiled(item, float(item.width), float(item.height))
    if is_maker(item):
        return Shown(item)
    raise TypeError(f"a composition is made of makers, nodes and images, not {item!r}")


@dataclass(frozen=True)
class Source(Node):
    """A surface the frame supplies under a name, stretched over the frame: a maker once painted."""

    name: str

    def sources(self) -> set[str]:
        return {self.name}

    @property
    def needs_device(self) -> bool:
        return False

    def _native(self) -> _native.Node:
        return _native.Node.source(self.name)

    def describe(self, indent: str = "") -> str:
        return f"{indent}source {self.name}"


@dataclass(frozen=True)
class Solid(Node):
    """The whole frame in one colour."""

    color: tuple[float, float, float, float]

    @property
    def needs_device(self) -> bool:
        return False

    def _past(self, left: float, top: float, room: tuple[float, float]) -> "Solid":
        return self

    def _native(self) -> _native.Node:
        return _native.Node.solid(self.color)

    def describe(self, indent: str = "") -> str:
        return f"{indent}solid {_hex(self.color)}"


@dataclass(frozen=True)
class Layer:
    """A node in a stack: how opaque it is, how it blends and where it is placed."""

    node: Node
    opacity: float = 1.0
    blend_mode: str = "normal"
    transform: Transform = IDENTITY


@dataclass(frozen=True)
class Stack(Node):
    """Layers drawn one over another, the first at the bottom."""

    layers: tuple[Layer, ...]

    def _inputs_of(self) -> tuple[Node, ...]:
        return tuple(item.node for item in self.layers)

    def sources(self) -> set[str]:
        return set().union(*(item.node.sources() for item in self.layers))

    @property
    def needs_device(self) -> bool:
        return any(item.node.needs_device for item in self.layers)

    def _past(self, left: float, top: float, room: tuple[float, float]) -> "Stack | None":
        nodes = [item.node._past(left, top, room) for item in self.layers]
        # A layer with a placing of its own is placed from the corner of the room.
        if None in nodes or any(item.transform != IDENTITY for item in self.layers):
            return None
        return Stack(tuple(replace(item, node=node) for item, node in zip(self.layers, nodes)))

    def _native(self) -> _native.Node:
        laid: list[tuple] = []
        for item in self.layers:
            placed = None if item.transform == IDENTITY else item.transform.coefficients
            shares = _OPERATORS.get(item.blend_mode)
            if shares is None:
                laid.append((item.node._native(), item.opacity, item.blend_mode, placed))
                continue
            # The device's own blends lay a layer over what is beneath, so one that takes from it, or that is
            # taken from, is a pass over the two, each composed apart.
            above = _native.Node.stack([(item.node._native(), item.opacity, "normal", placed)])
            uniforms = list(zip(("layer", "beneath"), shares))
            laid = [(_native.Node.shader(COMPOSITE, [_native.Node.stack(laid), above], uniforms), 1.0, "normal", None)]
        return _native.Node.stack(laid)

    def describe(self, indent: str = "") -> str:
        lines = [f"{indent}stack"]
        for item in self.layers:
            notes = []
            if item.opacity != 1.0:
                notes.append(f"opacity {item.opacity:g}")
            if item.blend_mode != "normal":
                notes.append(item.blend_mode)
            if item.transform != IDENTITY:
                notes.append("placed (" + ", ".join(f"{part:g}" for part in item.transform.coefficients) + ")")
            if notes:
                lines.append(f"{indent}  layer {' '.join(notes)}")
                lines.append(item.node.describe(indent + "    "))
            else:
                lines.append(item.node.describe(indent + "  "))
        return "\n".join(lines)


@dataclass(frozen=True)
class Shader(Node):
    """A WGSL fragment pass over input nodes.

    The source defines ``fn shade(uv: vec2<f32>) -> vec4<f32>`` returning
    premultiplied colour. It reads ``frame.resolution`` (pixels),
    ``frame.pixel_ratio`` (pixels a unit, for a measure given in units) and
    ``frame.time`` (seconds), samples its inputs with
    ``sample(input0, uv)``, ``sample(input1, uv)`` and so on, and reads
    each uniform as ``params.<name>``: a list as ``params.<name>[index]``,
    a ``vec4<f32>``, with ``params.<name>_count``, a ``u32``, for how many
    rows it has. It calls ``chance``, ``noise`` and ``cloud`` without
    writing them, as :func:`shader` says.
    """

    wgsl: str
    inputs: tuple[Node, ...] = ()
    uniforms: tuple[tuple[str, object], ...] = ()
    #: How a program that goes on past the room it is laid in does, answering for this what :meth:`_past` does.
    _going_on: Callable[["Shader", float, float, tuple[float, float]], "Shader"] | None = field(
        default=None, compare=False, repr=False)

    def _inputs_of(self) -> tuple[Node, ...]:
        return self.inputs

    def _past(self, left: float, top: float, room: tuple[float, float]) -> "Shader | None":
        return None if self._going_on is None else self._going_on(self, left, top, room)

    def sources(self) -> set[str]:
        return set().union(*(node.sources() for node in self.inputs))

    def _wants(self, time: float) -> bool:
        return _reads_time(self.wgsl) or super()._wants(time)

    def _native(self) -> _native.Node:
        return _native.Node.shader(self.wgsl, [node._native() for node in self.inputs],
                                   [(name, value) for name, value in self.uniforms])

    def describe(self, indent: str = "") -> str:
        uniforms = " ".join(f"{name}={_uniform_text(value)}" for name, value in self.uniforms)
        lines = [f"{indent}shader of {len(self.wgsl.splitlines())} lines" + (f" {uniforms}" if uniforms else "")]
        lines.extend(node.describe(indent + "  ") for node in self.inputs)
        return "\n".join(lines)


@dataclass(frozen=True)
class Blur(Node):
    """A node under a Gaussian blur."""

    input: Node
    std_deviation: float

    def _inputs_of(self) -> tuple[Node, ...]:
        return (self.input,)

    def sources(self) -> set[str]:
        return self.input.sources()

    def _native(self) -> _native.Node:
        return self.input._native().blurred(self.std_deviation)

    def describe(self, indent: str = "") -> str:
        return f"{indent}blur {self.std_deviation:g}\n{self.input.describe(indent + '  ')}"


@dataclass(frozen=True)
class Previous(Node):
    """The finished frame before this one; transparent on the first frame."""

    @property
    def feeds_back(self) -> bool:
        return True

    def _wants(self, time: float) -> bool:
        return True

    def _native(self) -> _native.Node:
        return _native.Node.previous()

    def describe(self, indent: str = "") -> str:
        return f"{indent}previous frame"


# What a program is read by to find its time: its comments, and a member of that name of anything but its uniforms.
_COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
_TIME = re.compile(r"(?<!\bparams)\s*\.\s*time\b")


@lru_cache(maxsize=256)
def _reads_time(wgsl: str) -> bool:
    """Whether a program may read the frame's time, itself or through something it handed the frame to."""
    return _TIME.search(_COMMENT.sub(" ", wgsl)) is not None


def _hex(color: Sequence[float]) -> str:
    return "#" + "".join(f"{round(min(max(part, 0.0), 1.0) * 255):02x}" for part in color)


def _uniform_text(value) -> str:
    if isinstance(value, (int, float)):
        return f"{value:g}"
    if _is_rows(value):
        return "[" + ", ".join(_uniform_text(row) for row in value) + "]"
    return "(" + ", ".join(f"{part:g}" for part in value) + ")"


def _premultiplied(color: Color) -> tuple[float, float, float, float]:
    """A colour as a surface holds it and a program reads it: each channel times the alpha."""
    red, green, blue, alpha = rgba(color)
    return (red * alpha, green * alpha, blue * alpha, alpha)


def _is_rows(parts: tuple) -> bool:
    """Whether a uniform is a list of rows, which an empty one is, and not one row of numbers."""
    return not parts or any(hasattr(part, "__len__") for part in parts)


def _check_still(name: str, parts) -> None:
    """Refuses a signal, or anything else that is asked for its value, among the ``parts`` of a uniform."""
    live = next((part for part in parts if callable(part)), None)
    if live is not None:
        raise TypeError(f"the uniform '{name}' is given a value, not {live!r}: for one that changes, give what shows the "
                        f"shader a computed that reads it, as in background=computed(lambda: shader(PROGRAM, "
                        f"{name}=level())), which makes the shader again when level is another") from None


def _uniform(name: str, value) -> float | tuple:
    """A uniform as a program is given it: a number, two to four of them, or a tuple of rows of one to four."""
    if isinstance(value, str):
        return _premultiplied(value)
    if isinstance(value, (int, float)):
        return float(value)
    _check_still(name, (value,))
    try:
        parts = tuple(value)
    except TypeError:
        raise TypeError(f"the uniform '{name}' is a number, two to four numbers, a colour as CSS text, or a list of "
                        f"such rows, not {value!r}") from None
    _check_still(name, parts)
    if not _is_rows(parts):
        if 2 <= len(parts) <= 4:
            return tuple(float(part) for part in parts)
        raise ValueError(f"the uniform '{name}' is a number or two to four numbers, and {len(parts)} were given: for a "
                         f"list write each as a row, {name}=[(first,), (second,), ...], and read "
                         f"params.{name}[index].x")
    rows = []
    for index, part in enumerate(parts):
        try:
            row = _premultiplied(part) if isinstance(part, str) else tuple(float(number) for number in part)
        except TypeError:
            _check_still(name, part if hasattr(part, "__iter__") else ())
            raise TypeError(f"row {index} of the uniform '{name}' is one to four numbers, or a colour as CSS text, "
                            f"not {part!r}") from None
        rows.append(row)
    # What rows a program can be handed is the engine's to say, and is asked here so that the author is told at the call.
    _native.Node.shader("", [], [(name, rows)])
    return tuple(rows)


def solid(color: Color) -> Solid:
    """The whole frame in one colour."""
    return Solid(rgba(color))


def layer(shown, *, opacity: float = 1.0, blend_mode: str = "normal", transform: Transform | None = None,
          blur: float | None = None) -> Layer:
    """A maker, a node or an image as one layer of a stack, placed by ``transform`` and blurred by ``blur`` units.

    ``blend_mode`` is one of :data:`BLEND_MODES`, and meets only what the
    stack itself holds beneath the layer: ``stack(photograph, layer(word,
    blend_mode="destination-in"))`` is the photograph where the word is, and
    is laid over something else as a layer of another stack.
    """
    if blend_mode not in BLEND_MODES:
        raise ValueError(f"{blend_mode!r} is not a layer blend: use one of {', '.join(BLEND_MODES)}")
    node = _node(shown)
    if blur is not None:
        node = node.blurred(number("blur", blur, "a blur of 0 or more", least=0.0))
    return Layer(node, min(1.0, max(0.0, number("opacity", opacity))), blend_mode,
                 IDENTITY if transform is None else transform)


def stack(*layers) -> Stack:
    """Makers, nodes, images and layers one over another, the first at the bottom; lists and tuples are taken apart, and None is passed over."""
    read: list[Layer] = []
    for item in layers:
        if isinstance(item, Layer):
            read.append(item)
        elif isinstance(item, (Node, Image)) or is_maker(item):
            read.append(Layer(_node(item)))
        elif item is None:
            continue
        elif isinstance(item, (list, tuple)):
            read.extend(stack(*item).layers)
        else:
            raise TypeError(f"a stack takes makers, nodes, images, layers and lists of them, not {item!r}")
    return Stack(tuple(read))


def shader(wgsl: str, *inputs, **uniforms) -> Shader:
    """A WGSL fragment pass over ``inputs``, makers, nodes or images, with each keyword a uniform.

    An image is stretched over the whole that ``uv`` spans, and has its own
    pixels: ``textureDimensions(input0)`` is how many, and
    ``textureLoad(input0, vec2<i32>(column, row), 0)`` reads one unmixed
    with those beside it, so an image is a table too. Its pixels reach the
    program premultiplied, so one that is a table keeps its alpha at 255.

    A uniform is a number, two to four numbers, or a colour as CSS text,
    which reaches the shader premultiplied. A list of such rows, however
    many, is an array: ``balls=[(x, y, radius), ...]`` is read as
    ``params.balls[index]``, a ``vec4<f32>`` with zeros after the numbers
    given, and ``params.balls_count``, a ``u32``, is how many there are.

    The program calls these without writing them, each at a place, a
    ``vec2<f32>``, for an ``f32``:

    - ``chance(at)``, a number by chance from 0 up to but not 1, one for
      each place: ``chance(floor(p / 8.0))`` is one for each square of 8.
    - ``noise(at)``, from 0 to 1, chance at whole places and a smooth way
      between them: ``noise(p / 40.0)`` rises and falls over about 40.
    - ``cloud(at, octaves)``, from 0 to 1, so many layers of noise added,
      each finer than the one before and half as strong.

    A function the program writes under one of these names is its own, and
    ``noise`` is laid over the program's own ``chance`` where it writes one,
    as ``cloud`` is over its ``noise``.
    """
    read = tuple((name, _uniform(name, value)) for name, value in uniforms.items())
    return Shader(wgsl, tuple(_node(item) for item in inputs), read)


def previous() -> Previous:
    """The finished frame before this one, for trails and feedback."""
    return Previous()


def _flatten(node: Node, surfaces: dict, width: float, height: float) -> _native.Picture:
    """A composition that needs no device as one picture.

    Stacks of sources and solids are what a picture can express exactly;
    anything else raises, because a blur or a shader on a device is not
    the same arithmetic as one in a picture.
    """
    picture = _native.Picture()
    _flatten_into(node, surfaces, width, height, picture, IDENTITY)
    return picture


def _flatten_into(node: Node, surfaces: dict, width: float, height: float, picture: _native.Picture,
             placed: Transform) -> None:
    frame = _native.Path.rect(0, 0, width, height)
    if isinstance(node, Keyed):
        _flatten_into(node.node, surfaces, width, height, picture, placed)
    elif isinstance(node, Solid):
        picture.fill(frame, node.color, placed.coefficients)
    elif isinstance(node, Source):
        surface = surfaces.get(node.name)
        if surface is None:
            raise KeyError(f"the composition reads a surface named '{node.name}' and none was painted")
        if isinstance(surface, _native.Image):
            stretched = placed @ Transform.scale(width / surface.width, height / surface.height)
            picture.image(surface, stretched.coefficients)
        else:
            picture.push(frame, placed.coefficients)
            picture.append(surface, placed.coefficients)
            picture.pop()
    elif isinstance(node, Stack):
        for item in node.layers:
            inner = placed @ item.transform
            # A layer is drawn apart and then laid over what is beneath it
            # when it is not plain, and when it is a stack whose own layers
            # blend otherwise than normally: they blend only with each other.
            plain = item.opacity == 1.0 and item.blend_mode == "normal" and not _blends_within(item.node)
            if not plain:
                picture.push(None, None, item.opacity, item.blend_mode)
            _flatten_into(item.node, surfaces, width, height, picture, inner)
            if not plain:
                picture.pop()
    else:
        raise ValueError(f"a {type(node).__name__.lower()} is evaluated on a graphics device, not in a picture")


def _blends_within(node: Node) -> bool:
    """Whether a node is a stack with a layer that blends otherwise than normally."""
    while isinstance(node, Keyed):
        node = node.node
    return isinstance(node, Stack) and any(item.blend_mode != "normal" for item in node.layers)


def _drawn_as_shown(composed: Node, surfaces: dict, picture_of: Callable[[str], object], width: float,
                    height: float) -> tuple[Node, dict]:
    """A painted composition with what its layers enlarge drawn at the size it is shown at, and the surfaces it reads.

    The device makes a surface at the pixels a unit of the frame and lays
    it down under its layer's transform, so one enlarged there would show
    its pixels. A picture is drawn again under the transform instead, as a
    surface of its own beside ``surfaces``, which is left as it is. So it
    is in every composition among the surfaces too. ``picture_of`` answers
    what a name stands for with every part of it a drawing.

    So is a colour that fills the whole, whose edges the device would
    soften as a layer's. What is no picture has no finer drawing to be
    made of it, and is enlarged as pixels: an image, a world, and what a
    blur or a shader made.
    """
    if not (_places(composed) or any(isinstance(each, Composed) and _places(each.node) for each in surfaces.values())):
        return composed, surfaces
    enlarging = _Enlarging(surfaces, picture_of)
    composed = enlarging.within(composed, IDENTITY, (width, height))[0]
    for name, surface in surfaces.items():
        if isinstance(surface, Composed) and _places(surface.node):
            enlarging.drawn[name] = replace(
                surface, node=enlarging.within(surface.node, IDENTITY, (surface.width, surface.height))[0])
    return composed, {**surfaces, **enlarging.drawn}


class _Enlarging:
    """What the layers of a frame's compositions enlarge, each drawn once for a transform and a room it is shown in.

    ``drawn`` has each drawing by the name of its surface. A frame's
    surfaces are held here only while its compositions are gone through,
    and nothing here refers to itself, so they are let go with the frame.
    """

    __slots__ = ("drawn", "_named", "_surfaces", "_picture_of")

    def __init__(self, surfaces: dict, picture_of: Callable[[str], object]):
        self.drawn: dict[str, object] = {}
        self._named: dict[tuple, str] = {}
        self._surfaces, self._picture_of = surfaces, picture_of

    def within(self, node: Node, placed: Transform, room: tuple[float, float]) -> tuple[Node, Transform]:
        """``node`` laid down under ``placed``: what is laid down for it, and the transform that is left to do it by."""
        if isinstance(node, Keyed):
            inner, left = self.within(node.node, placed, room)
            return replace(node, node=inner), left
        if isinstance(node, Stack):
            # A stack is composed at the size of the whole, so where it is placed is where each of its layers is.
            layers = []
            for item in node.layers:
                inner, left = self.within(item.node, placed @ item.transform, room)
                layers.append(replace(item, node=inner, transform=left))
            return Stack(tuple(layers)), IDENTITY
        if isinstance(node, Shader):
            return replace(node, inputs=tuple(self.within(each, IDENTITY, room)[0] for each in node.inputs)), placed
        if isinstance(node, Blur):
            return replace(node, input=self.within(node.input, IDENTITY, room)[0]), placed
        source = node.name if isinstance(node, Source) else None
        if not _enlarges(placed) or not (isinstance(node, Solid)
                                         or isinstance(self._surfaces.get(source), _native.Picture)):
            return node, placed
        name = self._named.get((node, placed, room))
        if name is None:
            count = 1
            while (name := f"{source or 'solid'} enlarged {count}") in self._surfaces or name in self.drawn:
                count += 1
            self._named[node, placed, room] = name
            picture = self.drawn[name] = _native.Picture()
            _flatten_into(node, {source: self._picture_of(source)} if source else {}, *room, picture, placed)
        return Source(name), IDENTITY


def _places(node: Node) -> bool:
    """Whether a layer anywhere in a composition has a transform."""
    return (isinstance(node, Stack) and any(item.transform != IDENTITY for item in node.layers)
            or any(_places(each) for each in node._inputs_of()))


def _enlarges(transform: Transform) -> bool:
    """Whether what a transform places is longer in some direction than it was."""
    across, skew, lean, down, _, _ = transform.coefficients
    squares, area = across * across + skew * skew + lean * lean + down * down, across * down - skew * lean
    # The square of the most it stretches any direction by, with room for what a turn is rounded to.
    return (squares + math.sqrt(max(0.0, squares * squares - 4.0 * area * area))) / 2.0 > 1.0 + 1e-6
