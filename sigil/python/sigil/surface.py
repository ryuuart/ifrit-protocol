"""A drawing as what a surface is made of: its heights, the way it faces, how rough it is and where it is metal.

A material's maps are drawings, and each function here makes one from a
drawing the sketch already has, so a page or a graphics is painted once
and every map is worked out from it. :func:`relief` is the whole of it in
one call, a material whose drawing stands out of the plane that wears
it::

    title = Graphics(640, 360)
    ...
    plane(6.4, 3.6, material=relief(title, background="#b8b0a0"))

The others make one map each, for a material put together by hand or for a
variant of one: what is drawn is metal, and smoother than what it is drawn
on, where the numbers beside the maps are what white in them stands for::

    plated = dataclasses.replace(relief(title), metallic=1, metallic_texture=amount(title),
                                 roughness=1, roughness_texture=amount(title, outside=0.9, inside=0.3))

A drawing is a maker (a graphics, a page, a tree, a world), an image or a
composition, a generated fill among them. A map is a composition too: it
goes wherever one does, it may be the input of another, and it is as large
as the makers in it. One of no maker is given its size with
:func:`sigil.world.texture`.

A map holds numbers: black is none and white is all of it, in a normal map
excepted. Lengths are in the units of the drawing, so a map says the same
at any scale and density. The numbers are uniforms, so one that moves with
the clock is one program from frame to frame.
"""

from __future__ import annotations

from ._checked import number, numbers
from ._drawn import Drawing, node
from .color import Color
from .compositor import Blur, Node, Shader, shader, solid, stack
from ._length import read as _units
from .masks import Mode
from .world.materials import NORMALS, Material, Texture, material, texture

__all__ = ["amount", "height", "normal", "relief"]

AMOUNT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let seen = sample(input0, uv);
    let light = dot(seen.rgb, vec3<f32>(0.2126, 0.7152, 0.0722));
    return vec4<f32>(vec3<f32>(mix(params.outside, params.inside, mix(seen.a, light, params.luminance))), 1.0);
}
"""


def amount(drawing: Drawing, *, mode: Mode = "alpha", outside: float = 0.0, inside: float = 1.0) -> Shader:
    """A map of one amount from 0 to 1: ``inside`` where something is drawn, ``outside`` where nothing is.

    With ``mode="luminance"`` it is how light the drawing is that counts:
    ``inside`` where it is white and ``outside`` where it is black.
    """
    if mode not in ("alpha", "luminance"):
        raise ValueError(f"{mode!r} is not what counts of a drawing: use alpha or luminance")
    numbers(outside=outside, inside=inside)
    return shader(AMOUNT, node(drawing), outside=outside, inside=inside, luminance=float(mode == "luminance"))


def height(drawing: Drawing, *, mode: Mode = "alpha", shoulder: float | str = 4.0) -> Shader | Blur:
    """A drawing of heights, what is drawn standing over what is not, with each edge rounded over a ``shoulder``.

    The shoulder is twice the standard deviation of the blur that rounds
    the edge, in units, so most of the slope lies within it on either side
    of where the edge was. ``mode`` is what counts as height, as
    :func:`amount` reads it.
    """
    shoulder = _shoulder(shoulder)
    raised = amount(drawing, mode=mode)
    return raised.blurred(shoulder / 2) if shoulder > 0.0 else raised


def normal(heights: Drawing, *, depth: float | str = 1.0) -> Shader:
    """The normal map of a drawing of heights: white stands ``depth`` units above black, or below it when less than 0.

    It is what a material takes as its ``normal_texture``, and faces as
    glTF's normal maps do, with green toward the top of the drawing.
    """
    return shader(NORMALS, node(heights), depth=_units("depth", depth, relative=False))


def relief(drawing: Texture | Drawing, *, depth: float | str = 4.0, shoulder: float | str = 4.0,
           mode: Mode = "alpha", background: Color = "white") -> Material:
    """A material that wears ``drawing``, what is drawn standing ``depth`` units out of the ``background`` under light.

    A ``depth`` less than 0 sinks it in. ``shoulder`` is how far each edge
    is rounded over, as :func:`height` reads it, and ``mode`` what of the
    drawing stands out: what is drawn, or with ``"luminance"`` what is
    light, for a drawing that covers its whole surface. ``background`` is
    the colour where nothing is drawn. These are the material's ``relief``,
    ``relief_depth`` and ``relief_shoulder``, and a variant may change any
    of it: ``dataclasses.replace(relief(title), roughness=0.3)``.
    """
    sized = texture(drawing)

    shown = node(sized.source)
    # An image is as large as its pixels, where a texture of one says no size.
    width, height = (getattr(sized.source, name) if said is None else said
                     for name, said in (("width", sized.width), ("height", sized.height)))

    def worn(shown: Node) -> Texture:
        return texture(shown, width, height, density=sized.density)

    return material(color_texture=worn(stack(solid(background), shown)), relief=worn(amount(shown, mode=mode)),
                    relief_depth=_units("depth", depth, relative=False), relief_shoulder=_shoulder(shoulder))


def _shoulder(value: float | str) -> float:
    return number("shoulder", _units("shoulder", value, relative=False), "a length, 0 or more", least=0.0)
