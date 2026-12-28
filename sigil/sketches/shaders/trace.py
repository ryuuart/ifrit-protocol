"""What a line of the program answers at one pixel, and everywhere.

The library has no word for it: a program answers a colour and nothing else. So the program is written again with one line more after
each that is asked about, which puts the value by, and its answer is the bits of what was put by, a byte to a pixel, in the red alone.
Of four bytes in one colour three would come back scaled by the fourth, since a colour is kept multiplied by its alpha.
"""

import re

import numpy as np

from sigil import Image

from shaders.dial import SCENE, SHARED, taken, told


def _putting_by(asked: list[tuple[str, str]]) -> str:
    """The program and its scene with a line after each of the lines that are named, by their first words."""
    text = SHARED + SCENE
    for place, (line, value) in enumerate(asked):
        found = re.search(rf"^ *{re.escape(line)}.*$", text, re.MULTILINE)
        if not found:
            raise ValueError(f"the program has no line that begins with {line!r}")
        text = f"{text[:found.end()]}\n    told[{place}] = {value};{text[found.end():]}"
    return f"var<private> told: array<f32, {len(asked)}>;\n{text}"


def values(asked: list[tuple[str, str]], pixel: tuple[int, int], room: tuple[int, int], **given) -> list[float]:
    """What each value is at a pixel of a picture of so many. A value is a number, asked for as `n.x`."""
    text = _putting_by(asked).replace("frame.resolution", "params.room").replace("fn shade(", "fn whole(") + f"""
        fn shade(uv: vec2<f32>) -> vec4<f32> {{
            clock = params.hour;
            let there = film(look((params.pixel + 0.5) / params.room));
            let byte = u32(uv.x * {4 * len(asked)}.0);
            let bits = (bitcast<u32>(told[byte / 4u]) >> (8u * (byte % 4u))) & 255u;
            return vec4(f32(bits) / 255.0, 0.0, 0.0, 1.0 + 0.0 * there.x);
        }}"""
    pixels = taken(told(text, pixel=pixel, room=room, looks=1, **given), 4 * len(asked), 1, ratio=1).rgba8()
    return [float(value) for value in np.frombuffer(pixels[::4], np.float32)]


def everywhere(asked: list[tuple[str, str]], shown: str, width: int, height: int, **given) -> Image:
    """A picture of the whole view in which each pixel shows what the values are there, in ``told``, by an expression that answers a colour.

    One that is not come to at a pixel is -1 there."""
    text = _putting_by(asked).replace("fn shade(", "fn whole(") + f"""
        fn shade(uv: vec2<f32>) -> vec4<f32> {{
            clock = params.hour;
            for (var i = 0; i < {len(asked)}; i++) {{ told[i] = -1.0; }}
            let there = look(uv);
            return vec4({shown}, 1.0 + 0.0 * there.x);
        }}"""
    return taken(told(text, looks=1, **given), width, height)
