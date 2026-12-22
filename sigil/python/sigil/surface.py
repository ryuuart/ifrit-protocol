"""A drawing as what a surface is made of: its heights, the way it faces, how rough it is and where it is metal.

A material's maps are drawings, and each function here makes one from a
drawing the sketch already has, so a page or a graphics is painted once
and every map is worked out from it. :func:`relief` is the whole of it in
one call, a material whose drawing stands out of the sheet that wears
it::

    title = Graphics(640, 360)
    ...
    sheet(6.4, 3.6, material=relief(title, ground="#b8b0a0"))

The others make one map each, for a material put together by hand: what is
drawn is metal, and smoother than what it is drawn on::

    sheet(6.4, 3.6, material=relief(title), metallic_texture=mask(title),
          roughness_texture=mask(title, outside=0.9, inside=0.3))

A drawing is a maker (a graphics, a page, a tree, a world) or a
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

from typing import Literal, TypeAlias

from .color import Color
from .compositor import Blur, Node, Shader, shader, solid, stack
from .world import NORMALS, Material, Texture, material, texture

__all__ = ["height", "mask", "normal", "relief"]

#: What of a drawing counts, as CSS masks have it: how opaque it is, or how light, which is black where it is clear.
Mode: TypeAlias = Literal["alpha", "luminance"]

MASK = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let seen = sample(input0, uv);
    let light = dot(seen.rgb, vec3<f32>(0.2126, 0.7152, 0.0722));
    return vec4<f32>(vec3<f32>(mix(params.outside, params.inside, mix(seen.a, light, params.luminance))), 1.0);
}
"""


def mask(drawing: Node | object, *, mode: Mode = "alpha", outside: float = 0.0, inside: float = 1.0) -> Shader:
    """A map of one amount from 0 to 1: ``inside`` where something is drawn, ``outside`` where nothing is.

    With ``mode="luminance"`` it is how light the drawing is that counts:
    ``inside`` where it is white and ``outside`` where it is black.
    """
    if mode not in ("alpha", "luminance"):
        raise ValueError(f"'{mode}' is not what a mask reads of a drawing: use alpha or luminance")
    return shader(MASK, drawing, outside=outside, inside=inside, luminance=float(mode == "luminance"))


def height(drawing: Node | object, *, mode: Mode = "alpha", shoulder: float = 4.0) -> Shader | Blur:
    """A drawing of heights, what is drawn standing over what is not, with each edge a slope ``shoulder`` units wide.

    ``mode`` is what counts as height, as :func:`mask` reads it.
    """
    if not shoulder >= 0.0:
        raise ValueError(f"'shoulder' is 0 or more, not {shoulder}")
    raised = mask(drawing, mode=mode)
    # A blur of this spread rounds an edge over the shoulder.
    return raised.blurred(shoulder / 2) if shoulder > 0.0 else raised


def normal(heights: Node | object, *, depth: float = 1.0) -> Shader:
    """The normal map of a drawing of heights: white stands ``depth`` units above black, or below it when less than 0.

    It is what a material takes as its ``normal_texture``, and faces as
    glTF's normal maps do, with green toward the top of the drawing.
    """
    return shader(NORMALS, heights, depth=depth)


def relief(drawing: Texture | Node | object, *, depth: float = 4.0, shoulder: float = 4.0, mode: Mode = "alpha",
           ground: Color = "white") -> Material:
    """A material that wears ``drawing``, with what is drawn standing ``depth`` units out of its ``ground`` under light.

    A ``depth`` less than 0 sinks it in. ``shoulder`` is how wide the
    slope at each edge is, in units, and ``mode`` what of the drawing
    stands out: what is drawn, or with ``"luminance"`` what is light, for
    a drawing that covers its whole surface. ``ground`` is the colour
    where nothing is drawn. An argument beside ``material=`` changes the
    rest: ``sheet(4, 3, material=relief(title), roughness=0.3)``.
    """
    sized = texture(drawing)

    def worn(node: Node) -> Texture:
        return texture(node, sized.width, sized.height, density=sized.density)

    return material(texture=worn(stack(solid(ground), sized.source)), normal_texture=worn(
        normal(height(sized.source, mode=mode, shoulder=shoulder), depth=depth)))
