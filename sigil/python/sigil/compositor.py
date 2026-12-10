"""Compositions: how finished surfaces become a frame.

A sketch draws surfaces (a pen's picture, a page, an image, a rendered
world), each known by a name. A composition says how those are put
together: stacked with opacity and blending, blurred, run through a
shader, or fed back from the frame before. It is a description and draws
nothing; a device evaluates it.

Every node stands for a whole frame. A composition is built from the
functions here::

    glow = source("canvas").blurred(12)
    frame = stack(solid("#101418"), source("canvas"), layer(glow, blend="add", opacity=0.6))
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from . import _native
from .color import Color, rgba
from .geometry import IDENTITY, Transform

__all__ = [
    "Node", "Source", "Solid", "Layer", "Stack", "Shader", "Blur", "Previous",
    "source", "solid", "layer", "stack", "shader", "previous", "BLENDS",
]

#: The ways a layer combines with what is beneath it.
BLENDS = ("normal", "add", "multiply", "screen")


class Node:
    """One step of a composition, standing for a whole frame."""

    def blurred(self, sigma: float) -> "Blur":
        """This node under a Gaussian blur of ``sigma`` units."""
        return Blur(self, float(sigma))

    def sources(self) -> set[str]:
        """The names of the surfaces this composition reads."""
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

    def _native(self, scale: float = 1.0) -> _native.Node:
        """The composition as the device takes it, with lengths turned into pixels."""
        raise NotImplementedError

    def describe(self, indent: str = "") -> str:
        """The composition as text, one node a line, for reading and for comparing."""
        raise NotImplementedError

    def __str__(self) -> str:
        return self.describe()


@dataclass(frozen=True)
class Source(Node):
    """A surface the frame supplies under a name, stretched over the frame."""

    name: str

    def sources(self) -> set[str]:
        return {self.name}

    @property
    def needs_device(self) -> bool:
        return False

    def _native(self, scale: float = 1.0) -> _native.Node:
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

    def _native(self, scale: float = 1.0) -> _native.Node:
        return _native.Node.solid(self.color)

    def describe(self, indent: str = "") -> str:
        return f"{indent}solid {_hex(self.color)}"


@dataclass(frozen=True)
class Layer:
    """A node in a stack: how opaque it is, how it blends and where it is placed."""

    node: Node
    opacity: float = 1.0
    blend: str = "normal"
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

    def _native(self, scale: float = 1.0) -> _native.Node:
        # A placement is in units and the device works in pixels, so it is
        # carried into pixels: scale down, place, scale back up.
        to_pixels, to_units = Transform.scale(scale), Transform.scale(1.0 / scale)
        return _native.Node.stack([
            (
                item.node._native(scale),
                item.opacity,
                item.blend,
                None if item.transform == IDENTITY else (to_pixels @ item.transform @ to_units).coefficients,
            )
            for item in self.layers
        ])

    def describe(self, indent: str = "") -> str:
        lines = [f"{indent}stack"]
        for item in self.layers:
            notes = []
            if item.opacity != 1.0:
                notes.append(f"opacity {item.opacity:g}")
            if item.blend != "normal":
                notes.append(item.blend)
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
    premultiplied colour. It reads ``frame.resolution`` (pixels) and
    ``frame.time`` (seconds), samples its inputs with
    ``sample(input0, uv)``, ``sample(input1, uv)`` and so on, and reads
    each uniform as ``params.<name>``.
    """

    wgsl: str
    inputs: tuple[Node, ...] = ()
    uniforms: tuple[tuple[str, object], ...] = ()

    def _inputs_of(self) -> tuple[Node, ...]:
        return self.inputs

    def sources(self) -> set[str]:
        return set().union(*(node.sources() for node in self.inputs))

    def _native(self, scale: float = 1.0) -> _native.Node:
        return _native.Node.shader(self.wgsl, [node._native(scale) for node in self.inputs],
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
    sigma: float

    def _inputs_of(self) -> tuple[Node, ...]:
        return (self.input,)

    def sources(self) -> set[str]:
        return self.input.sources()

    def _native(self, scale: float = 1.0) -> _native.Node:
        return self.input._native(scale).blurred(self.sigma * scale)

    def describe(self, indent: str = "") -> str:
        return f"{indent}blur {self.sigma:g}\n{self.input.describe(indent + '  ')}"


@dataclass(frozen=True)
class Previous(Node):
    """The finished frame before this one; transparent on the first frame."""

    @property
    def feeds_back(self) -> bool:
        return True

    def _native(self, scale: float = 1.0) -> _native.Node:
        return _native.Node.previous()

    def describe(self, indent: str = "") -> str:
        return f"{indent}previous frame"


def _hex(color: Sequence[float]) -> str:
    return "#" + "".join(f"{round(min(max(part, 0.0), 1.0) * 255):02x}" for part in color)


def _uniform_text(value) -> str:
    if isinstance(value, (int, float)):
        return f"{value:g}"
    return "(" + ", ".join(f"{part:g}" for part in value) + ")"


def source(name: str) -> Source:
    """The surface a sketch drew under ``name``."""
    return Source(name)


def solid(color: Color) -> Solid:
    """The whole frame in one colour."""
    return Solid(rgba(color))


def layer(node: Node, *, opacity: float = 1.0, blend: str = "normal",
          transform: Transform | None = None) -> Layer:
    """A node as one layer of a stack."""
    if blend not in BLENDS:
        raise ValueError(f"'{blend}' is not a layer blend: use one of {', '.join(BLENDS)}")
    return Layer(node, float(opacity), blend, IDENTITY if transform is None else transform)


def stack(*layers: Node | Layer | Iterable) -> Stack:
    """Layers one over another, the first at the bottom."""
    read: list[Layer] = []
    for item in layers:
        if isinstance(item, Layer):
            read.append(item)
        elif isinstance(item, Node):
            read.append(Layer(item))
        elif item is None:
            continue
        else:
            read.extend(stack(*item).layers)
    return Stack(tuple(read))


def shader(wgsl: str, *inputs: Node, **uniforms) -> Shader:
    """A WGSL fragment pass over ``inputs``, with each keyword a uniform.

    A uniform is a number, two to four numbers, or a colour as CSS text,
    which reaches the shader premultiplied.
    """
    read = []
    for name, value in uniforms.items():
        if isinstance(value, str):
            red, green, blue, alpha = rgba(value)
            value = (red * alpha, green * alpha, blue * alpha, alpha)
        elif isinstance(value, (int, float)):
            value = float(value)
        else:
            value = tuple(float(part) for part in value)
            if not 2 <= len(value) <= 4:
                raise ValueError(f"the uniform '{name}' is a number or two to four numbers")
        read.append((name, value))
    return Shader(wgsl, tuple(inputs), tuple(read))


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
    if isinstance(node, Solid):
        picture.fill(frame, node.color, placed.coefficients)
    elif isinstance(node, Source):
        surface = surfaces.get(node.name)
        if surface is None:
            raise KeyError(f"the composition reads a surface named '{node.name}' and none was drawn")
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
            plain = item.opacity == 1.0 and item.blend == "normal"
            if not plain:
                picture.push(None, None, item.opacity, item.blend)
            _flatten_into(item.node, surfaces, width, height, picture, inner)
            if not plain:
                picture.pop()
    else:
        raise ValueError(f"a {type(node).__name__.lower()} is evaluated on a graphics device, not in a picture")
