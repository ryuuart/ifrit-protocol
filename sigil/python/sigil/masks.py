"""Masks: a drawing shown only where another drawing lets it.

:func:`mask` is given two drawings and answers a third, which goes
wherever a drawing goes: the pen's ``image`` and ``fill``, an ``image``
element, a layer of a ``stack``, a world, another mask::

    canvas.image(mask(photograph, word), 20, 20)
    canvas.image(mask(photograph, linear_gradient("to right", "black", "transparent")), 20, 20)

What lets a drawing through is what CSS's ``mask-mode`` says of the mask:
how opaque it is, or how light. A mask is anything that has edges, soft or
hard, so a feathered one is a mask that was blurred, and a wipe is a
gradient whose stops move.

A mask by alpha is recorded as vectors, one layer cut by another, so a
frame that shows one is drawn without a graphics device where the two
drawings can be and the frame reads the mask itself, alone or in a
``stack``. A mask by luminance is worked out on the device.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal, TypeAlias

from ._laid import Laid, laid
from ._native import Gradient, Image, Path, Picture
from .compositor import Node, is_maker, shader, wanted
from .draw import Graphics

__all__ = ["Masked", "mask"]

#: What of a mask lets a drawing through: how opaque it is, or how light, which is black where it is clear.
Mode: TypeAlias = Literal["alpha", "luminance"]

LUMINANCE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let light = dot(sample(input1, uv).rgb, vec3<f32>(0.2126, 0.7152, 0.0722));
    return sample(input0, uv) * mix(light, 1.0 - light, params.invert);
}
"""


class Masked:
    """A drawing masked by another: a maker ``width`` by ``height`` units, painted from the two when it is shown."""

    def __init__(self, drawing: Node | object, by: Node | object, width: float, height: float, *, mode: Mode,
                 invert: bool):
        self.drawing, self.by = drawing, by
        self.width, self.height = width, height
        self.mode, self.invert = mode, invert

    def _paint(self, painter) -> Picture:
        picture = Picture()
        if self.mode == "luminance":
            self._lay(shader(LUMINANCE, self.drawing, self.by, invert=float(self.invert)), picture, painter)
            return picture
        # The cut meets only what the layer round it holds, which is the drawing alone, and nothing shows past the size.
        picture.push(Path.rect(0, 0, self.width, self.height))
        self._lay(self.drawing, picture, painter)
        picture.push(blend_mode="destination-out" if self.invert else "destination-in")
        self._lay(self.by, picture, painter)
        picture.pop()
        picture.pop()
        return picture

    def _wants(self, time: float) -> bool:
        return wanted(self.drawing, time) or wanted(self.by, time)

    def _lay(self, drawing: Node | object, picture: Picture, painter) -> None:
        """Draws one of the two from the top left corner: as vectors where it is made of them, else from the device."""
        made = drawing if isinstance(drawing, Node) else painter.content(drawing)
        if isinstance(made, Picture):
            picture.append(made)
        elif isinstance(made, Image):
            picture.image(made, (self.width / made.width, 0.0, 0.0, self.height / made.height, 0.0, 0.0))
        else:
            picture.surface(painter.show(made, self.width, self.height), self.width, self.height)


def mask(drawing: Node | Image | object, by: Node | Image | Laid | Gradient | Callable | object, *,
         mode: Mode = "alpha", invert: bool = False, size: tuple[float, float] | None = None) -> Masked:
    """``drawing`` shown only where ``by`` is opaque or, with ``mode="luminance"``, where it is light.

    Either is a graphics, a tree, a page, a world, an image or a
    composition, and ``by`` may be a gradient too, laid over the whole of
    the drawing. ``invert`` shows what the mask would hide. The two are
    laid from one top left corner, each in its own units but for images,
    worlds and compositions, which are stretched over the ``size``: that of
    the drawing where it is not said, or of the mask when the drawing has
    none. Nothing shows outside it. Only ``mode="luminance"`` needs a graphics device of itself.
    """
    if mode not in ("alpha", "luminance"):
        raise ValueError(f"{mode!r} is not what a mask is read by: use alpha or luminance")
    width, height = _size(drawing, by) if size is None else size
    if not (width > 0.0 and height > 0.0):
        raise ValueError(f"a masked drawing has a size, and {width:g} by {height:g} is none")
    return Masked(_drawn(drawing, width, height), _drawn(by, width, height, paints=True), float(width), float(height),
                  mode=mode, invert=bool(invert))


def _size(*drawings) -> tuple[float, float]:
    """The size of the first of these that has one."""
    for drawing in drawings:
        width, height = getattr(drawing, "width", None), getattr(drawing, "height", None)
        if width is not None and height is not None:
            return (width, height)
    raise ValueError("neither the drawing nor its mask has a size of its own: say size=(width, height)")


def _drawn(given, width: float, height: float, paints: bool = False) -> Node | object:
    """What was given as something that is shown: an image, and a gradient where one may be, drawn over the size."""
    if isinstance(given, Node) or is_maker(given):
        return given
    graphics = Graphics(width, height)
    graphics._lasting = True
    if isinstance(given, Image):
        graphics.image(given, 0, 0, width, height)
    elif paints and (isinstance(given, (Laid, Gradient)) or callable(given)):
        paint, placing = laid(given, width, height)
        graphics.picture.fill(Path.rect(0, 0, width, height), paint, None, False,
                              None if placing is None else placing.coefficients)
    else:
        raise TypeError(f"a mask is made of drawings, images and compositions{', or a gradient' if paints else ''}, "
                        f"not {given!r}")
    return graphics
