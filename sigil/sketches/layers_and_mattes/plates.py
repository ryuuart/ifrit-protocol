"""What was shot to be cut: a chart, a flame on black, and the woman before a green wall."""

from functools import cache

from sigil import Gradient, Graphics, Image, Path, filters
from sigil.compositor import Node, layer, shader, stack

from .look import still
from .shot import of_her, pen

SIZE = 440, 330
GREEN = "#3aa957"
FROM = 742, 14                                  # which part of the frame she was shot in


@cache
def card() -> Image:
    """The left half is opaque and goes from white to black. The right half is white all down, and goes clear."""
    drawing, (width, height) = pen(*SIZE), SIZE
    drawing.fill(Gradient.linear(0, 0, 0, height, [("white", 0), ("black", 1)]))
    drawing.rect(0, 0, width / 2, height)
    drawing.fill(Gradient.linear(0, 0, 0, height, [("white", 0), ((1, 1, 1, 0), 1)]))
    drawing.rect(width / 2, 0, width / 2, height)
    return still(drawing, *SIZE)


@cache
def flame() -> Image:
    """A match on black: the black is as opaque as the fire."""
    drawing = pen(*SIZE)
    drawing.translate(220, 0)
    black = pen(*SIZE)
    black.fill("#000000")
    black.rect(0, 0, *SIZE)
    for path, colors in (("M 0 24 C 14 78 62 116 58 178 C 56 226 28 246 0 246 C -28 246 -56 226 -54 178 C -50 132 -14 104 0 24 Z", ("#ff5a14", "#ffa030")),
                         ("M 2 74 C 12 112 40 142 38 188 C 36 222 18 238 0 238 C -18 238 -36 222 -34 188 C -32 154 -4 130 2 74 Z", ("#ffb040", "#ffe08a")),
                         ("M 0 132 C 8 154 22 170 20 196 C 18 218 10 230 0 230 C -10 230 -20 218 -18 196 C -16 176 -4 160 0 132 Z", ("#fff0b8", "#ffffff"))):
        drawing.fill(Gradient.linear(0, 40, 0, 240, [(colors[0], 0), (colors[1], 1)]))
        drawing.path(Path.from_svg(path))
    blue = pen(*SIZE)
    blue.translate(220, 0)
    blue.fill("#2b5cff")
    blue.ellipse(0, 238, 26, 12)
    stick = pen(*SIZE)
    stick.fill(Gradient.linear(212, 0, 228, 0, [("#6a3c1c", 0), ("#e0a468", 0.4), ("#4a2810", 1)]))
    stick.rect(215, 244, 10, 90)
    stick.fill("#1a0c08")
    stick.ellipse(220, 238, 8, 14)
    return still(stack(black, layer(drawing, blur=34, opacity=0.8, blend_mode="screen"), stick, layer(blue, blur=6, blend_mode="screen"),
                       layer(drawing, blur=6, blend_mode="screen"), layer(drawing, blur=2, opacity=0.7, blend_mode="screen")), *SIZE)


@cache
def shot_on_green() -> Image:
    """She stands before a green wall that is lit unevenly and ends within the frame, with a lamp stand beside her."""
    drawing, (width, height) = pen(*SIZE), SIZE
    drawing.fill("#1d1c1b")
    drawing.rect(0, 0, width, height)
    drawing.fill(Gradient.radial(200, 150, 330, [("#48bd66", 0), (GREEN, 0.6), ("#2f9049", 1)]))
    drawing.polygon([(26, 0), (404, 0), (410, height), (20, height)])
    drawing.fill(Gradient.linear(404, 0, 440, 0, [("#5a5550", 0), ("#2b2927", 1)]))
    drawing.rect(414, 0, 6, height)
    drawing.no_fill()
    drawing.stroke("#26282a")
    drawing.stroke_width(5)
    drawing.line(372, 60, 372, height)
    drawing.stroke_width(3)
    drawing.line(372, 250, 340, height)
    drawing.line(372, 250, 400, height)
    drawing.no_stroke()
    drawing.fill("#d9d6cf")
    drawing.polygon([(340, 30), (398, 22), (402, 74), (344, 82)])
    drawing.image(of_her(*FROM, *SIZE), 0, 0)
    return still(drawing, *SIZE)


def keyed(plate):
    """A plate that is clear where it is green: the last row takes from the coverage as much as green is more than red and blue."""
    return filters.color_matrix(plate, (1, 0, 0, 0, 0,
                                        0, 1, 0, 0, 0,
                                        0, 0, 1, 0, 0,
                                        1.7, -3.4, 1.7, 1, 0))


SPILL = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let seen = sample(input0, uv);
    return vec4<f32>(seen.r, min(seen.g, 0.5 * (seen.r + seen.b)), seen.b, seen.a);
}
"""


def unspilled(picture) -> Node:
    """A picture with green let go wherever it is more than the middle of red and blue: what thin hair and an edge have of the wall."""
    return shader(SPILL, picture, size=SIZE)


# A line drawn by hand round what is wanted, well clear of her.
LOOSE = Path.from_svg("M 40 60 L 110 6 L 262 2 L 322 90 L 328 206 L 322 262 L 318 330 L 46 330 L 60 230 L 34 170 Z")


@cache
def garbage() -> Graphics:
    drawing = pen(*SIZE)
    drawing.path(LOOSE)
    return drawing

