"""One program's answer read by another: what of a number is left once it has been a colour."""

import numpy as np

from sigil import io, kit
from sigil.compositor import Node, shader
from sigil.elements import Element, image, text
from sigil.surface import normal

from shaders.dial import taken

WIDE, TALL = 325, 220

# A boss of brass, a shallow dome with a ring turned in it. `p` is from -1 to 1 across the picture.
FORM = """
fn form(p: vec2<f32>) -> f32 {
    let out = length(p);
    let dome = 0.80 * sqrt(max(1.0 - 0.36 * out * out, 0.0)) - 0.20;
    return dome - 0.05 * exp(-pow((out - 0.62) / 0.05, 2.0));
}
"""
LIT = """
fn lit(slope: vec2<f32>) -> vec4<f32> {
    let n = normalize(vec3(-slope, 1.0));
    let s = normalize(vec3(-0.70, -0.45, 0.42));
    let shine = pow(max(dot(n, normalize(s + vec3(0.0, 0.0, 1.0))), 0.0), 40.0);
    let c = vec3(0.86, 0.62, 0.30) * (0.10 + 0.85 * max(dot(n, s), 0.0)) + vec3(1.0, 0.88, 0.66) * 0.55 * shine;
    return vec4(pow(c, vec3(1.0 / 2.2)), 1.0);
}
"""
ACROSS = """
fn across(uv: vec2<f32>) -> vec2<f32> { return (uv - 0.5) * 2.0 * vec2(frame.resolution.x / frame.resolution.y, 1.0); }
"""
FOUR_TIMES = "form(p + vec2(e, 0.0)) - form(p - vec2(e, 0.0)), form(p + vec2(0.0, e)) - form(p - vec2(0.0, e))"
ONE = FORM + LIT + ACROSS + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = across(uv); let e = 2.0 / frame.resolution.y;
    return lit(vec2(""" + FOUR_TIMES + """) / (2.0 * e));
}
"""
HEIGHT = FORM + ACROSS + """
fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(form(across(uv))), 1.0); }
"""
TWO_PARTS = "vec4(floor(v) / 255.0, fract(v), 0.0, 1.0)"
SPLIT = FORM + ACROSS + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let v = clamp(form(across(uv)), 0.0, 1.0) * 255.0;
    return """ + TWO_PARTS + """;
}
"""
READ = LIT + """
fn high(uv: vec2<f32>) -> f32 { let c = sample(input0, uv); return c.r + params.fine * c.g / 255.0; }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let e = 1.0 / frame.resolution; let span = 4.0 / frame.resolution.y;
    return lit(vec2(high(uv + vec2(e.x, 0.0)) - high(uv - vec2(e.x, 0.0)), high(uv + vec2(0.0, e.y)) - high(uv - vec2(0.0, e.y))) / span);
}
"""
MAP = LIT + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let n = sample(input0, uv).xyz * 2.0 - 1.0;
    return lit(vec2(-n.x, n.y) / max(n.z, 0.05));
}
"""


def _cell(label: str, code: str, caption: str, made: Node) -> Element:
    picture = taken(made, WIDE, TALL, 1)
    cut = io.to_array(picture)[TALL // 2 + 20, :, 0].astype(int)
    levels, step = len(set(cut.tolist())), int(np.abs(np.diff(cut)).max())
    return kit.figure(
        image(picture, width=WIDE, height=TALL, image_rendering="pixelated"),
        kit.chart(cut.tolist(), x_ticks=(), y=(0, 255), y_ticks=(0, 255), marked=True, height=76),
        label=label, code=code, caption=[caption, f" Along the line there are {levels} different levels, and the largest jump is {step}."])


def section() -> list[Element]:
    return [
        kit.comparison(
            _cell("In one program", "shader(ONE)",
                  "To find the slope the height is asked four times, two across and two down. Each answer is a full number.", shader(ONE)),
            _cell("The height handed on", "shader(READ, shader(HEIGHT))",
                  "The second program reads the height as a picture of 256 greys. Between neighbours the grey is mostly the same or one more, "
                  "and that shows as steps.", shader(READ, shader(HEIGHT), fine=0)),
            _cell("The library’s own word", "shader(MAP, normal(shader(HEIGHT)))",
                  "normal() works out the slope, but from the same picture of 256 greys.",
                  shader(MAP, normal(shader(HEIGHT), depth=TALL / 2))),
            _cell("Split over two channels", TWO_PARTS,
                  "By hand: red holds the whole steps and green what is left over, so the number arrives with 256 times as many.",
                  shader(READ, shader(SPLIT), fine=1))),
        text("What one program hands to another is a colour: each part from 0 to 1, in 256 steps, multiplied by its alpha. A place, a "
             "direction or a distance below 0 or above 1 does not arrive. So work that needs exact numbers is done in one program, and "
             "what is handed on is a picture.", classes="caption", width=900),
    ]
