"""Sheets drawn by whatever draws: one studio said once and painted by five makers, and one sheet that each is good for."""

from collections.abc import Callable
from typing import NamedTuple

import numpy as np

from sigil import Gradient, Graphics, Image, io, kit, render, shapes, sketch
from sigil.compositor import shader
from sigil.elements import Tree, box, image, linear_gradient
from sigil.page import Page

from environment_maps.light import coded

WIDE, HIGH = 1024, 512                          # of a sheet that is drawn


def still(make: Callable, wide: int, high: int) -> Image:
    """What a call makes, as an image."""
    @sketch(size=(wide, high), pixel_ratio=1)
    def alone():
        return box(make(), width=wide, height=high)
    return render(alone, 0, to="device")


def sheet_of(drawing) -> Image:
    return still(lambda: image(drawing, width=WIDE, height=HIGH), WIDE, HIGH)


# One studio. Each maker reads this one description and answers something of its own.

class Studio(NamedTuple):
    fall: np.ndarray                            # its colours from straight up to straight down, evenly apart
    boxes: dict                                 # left, top, width, height on the sheet, and its light from its top to its foot


DOWN = np.linspace(0, 1, 33)[:, None]


def bell(away, wide):
    return np.exp(-0.5 * (away / wide) ** 2)


STUDIO = Studio(
    fall=coded(np.array([0.016, 0.017, 0.020]) + np.array([0.05, 0.05, 0.055]) * (1 - DOWN) ** 1.4
               + np.array([0.30, 0.28, 0.25]) * bell(DOWN - 0.86, 0.13) * (DOWN > 0.5), 1).astype(int),
    boxes={"Stand of the key": (300, 205, 5, 110, (0.004, 0.004)), "Key": (232, 92, 142, 116, (0.30, 1.0, 0.42)),
           "Flag": (440, 40, 150, 240, (0.003, 0.003)), "Stand of the fill": (742, 270, 5, 50, (0.004, 0.004)),
           "Fill": (640, 112, 208, 162, (0.10, 0.21, 0.12)), "Strip": (946, 60, 40, 196, (0.35, 0.62, 0.35)),
           "Stand of the strip": (964, 256, 4, 60, (0.004, 0.004))})


def stops(colors) -> list:
    """Colours, evenly apart, as the stops of a gradient."""
    return [("rgb({} {} {})".format(*color), at / (len(colors) - 1)) for at, color in enumerate(colors)]


def lit(light: tuple) -> list:
    """Even greys, as many as there are lights."""
    return [(int(level),) * 3 for level in coded(light, 1)]


def pen(room: Studio):
    drawn = Graphics(WIDE, HIGH)
    drawn.no_stroke()
    drawn.fill(Gradient.linear(0, 0, 0, HIGH, stops(room.fall)))
    drawn.rect(0, 0, WIDE, HIGH)
    for x, y, wide, high, light in room.boxes.values():
        drawn.fill(Gradient.linear(0, y, 0, y + high, stops(lit(light))))
        drawn.rect(x, y, wide, high)
    return drawn


def falling(colors) -> str:
    return "linear-gradient({})".format(", ".join(f"{color} {100 * at}%" for color, at in stops(colors)))


def page(room: Studio):
    boxes = "".join(f'<i style="left:{x}px; top:{y}px; width:{wide}px; height:{high}px; background:{falling(lit(light))}"></i>'
                    for x, y, wide, high, light in room.boxes.values())
    return Page.from_html("<style>i { position: absolute }</style>"
                          f'<body style="margin:0; height:{HIGH}px; background:{falling(room.fall)}">{boxes}', WIDE, HIGH)


def tree(room: Studio):
    drawn = Tree(WIDE, HIGH)
    drawn.render(box(*(box(position="absolute", left=x, top=y, width=wide, height=high, background=linear_gradient(*stops(lit(light))))
                       for x, y, wide, high, light in room.boxes.values()),
                     width=WIDE, height=HIGH, background=linear_gradient(*stops(room.fall))))
    return drawn


PAINT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let down = uv.y * f32(params.fall_count - 1);
    let row = min(u32(down), params.fall_count - 2);
    var color = mix(params.fall[row].rgb, params.fall[row + 1].rgb, down - f32(row));
    let at = uv * params.size;
    for (var index = 0u; index < params.boxes_count; index++) {
        let place = params.boxes[index];
        let within = (at - place.xy) / place.zw;
        let light = params.lights[index];
        if all(within > vec2(0.0)) && all(within < vec2(1.0)) {
            color = vec3(mix(mix(light.x, light.y, min(1.0, 2.0 * within.y)), light.z, max(0.0, 2.0 * within.y - 1.0)));
        }
    }
    return vec4(color / 255.0, 1.0);
}
"""


def program(room: Studio):
    boxes = list(room.boxes.values())
    greys = [[grey for grey, *_ in lit(light)] for *_, light in boxes]
    return shader(PAINT, size=(WIDE, HIGH), fall=room.fall, boxes=[place for *place, _ in boxes],
                  lights=[(top, foot if len(rest) == 1 else rest[0], foot) for top, *rest in greys for foot in rest[-1:]])


def array(room: Studio):
    down = (np.arange(HIGH) + 0.5) / HIGH
    pixels = np.repeat(np.stack([np.interp(down, DOWN[:, 0], channel) for channel in room.fall.T], -1)[:, None], WIDE, axis=1)
    for x, y, wide, high, light in room.boxes.values():
        greys = [grey for grey, *_ in lit(light)]
        pixels[y:y + high, x:x + wide] = np.interp((np.arange(high) + 0.5) / high, np.linspace(0, 1, len(greys)), greys)[:, None, None]
    return io.image(np.round(pixels).astype(np.uint8))


# What each maker is good for.

def hall():
    """Pen lines: a dark hall, an arched window of leaded panes each side, and the light it lays along the floor."""
    drawn = Graphics(WIDE, HIGH)
    drawn.no_stroke()
    drawn.fill(Gradient.linear(0, 0, 0, HIGH, [("#17120f", 0), ("#3a2e26", 0.44), ("#4a3c31", 0.55), ("#33281f", 0.56), ("#1a130e", 1)]))
    drawn.rect(0, 0, WIDE, HIGH)
    for middle, wide, sky in ((250, 118, "#ffffff"), (620, 64, "#c9dcff"), (770, 64, "#c9dcff"), (985, 60, "#a9b6cc")):
        left, top, foot = middle - wide / 2, 236 - 1.35 * wide, 268
        drawn.fill(Gradient.linear(0, foot + 20, 0, foot + 190, [("rgb(255 226 180 / 0.55)", 0), ("rgb(255 226 180 / 0)", 1)]))
        drawn.polygon([(left + 4, foot + 22), (left + wide - 4, foot + 22), (left + 1.5 * wide, foot + 190), (left - 0.5 * wide, foot + 190)])
        arch = shapes.xywh(left, top, wide, foot - top, corner_radius=(wide / 2, wide / 2, 0, 0))
        drawn.fill("#0c0907")
        drawn.path(shapes.xywh(left - 6, top - 6, wide + 12, foot - top + 12, corner_radius=(wide / 2 + 6, wide / 2 + 6, 0, 0)))
        with drawn.layer(clip=arch):
            drawn.fill(Gradient.linear(0, top, 0, foot, [(sky, 0), (sky, 0.7), ("#d8c79a", 1)]))
            drawn.path(arch)
            drawn.stroke("#0c0907")
            drawn.stroke_width(max(2, 0.028 * wide))
            for share in (0.25, 0.5, 0.75):
                drawn.line(left + share * wide, top, left + share * wide, foot)
            for level in np.arange(foot - 0.28 * wide, top, -0.28 * wide):
                drawn.line(left, level, left + wide, level)
            drawn.no_stroke()
    return drawn


def poster():
    """Type: which way each part of the sheet is seen, set by CSS and read the other way round in a mirror."""
    words = "".join(f'<b style="left:{left}px; width:256px">{word}</b>'
                    for word, left in (("BEHIND", -128), ("LEFT", 128), ("AHEAD", 384), ("RIGHT", 640), ("BEHIND", 896)))
    return Page.from_html(f"""<style>
        body {{ margin: 0; height: {HIGH}px; background: #f4f2ed; overflow: hidden; font-family: {kit.SANS} }}
        b {{ position: absolute; top: 172px; text-align: center; font-size: 66px; letter-spacing: -3px; color: #141410 }}
        i {{ position: absolute; left: 0; width: 100% }}
        </style><body><i style="top:0; height:96px; background:#e4002b"></i>{words}
        <i style="top:256px; height:12px; background:#141410"></i><i style="top:268px; height:244px; background:#77736a"></i>""", WIDE, HIGH)


CLOUDS = """
fn chance(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let at = floor(p);
    let part = smoothstep(vec2(0.0), vec2(1.0), p - at);
    return mix(mix(chance(at), chance(at + vec2(1.0, 0.0)), part.x), mix(chance(at + vec2(0.0, 1.0)), chance(at + 1.0), part.x), part.y);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let round = (uv.x - 0.5) * 6.2831853;
    let way = vec3(sin(uv.y * 3.14159265) * sin(round), cos(uv.y * 3.14159265), -sin(uv.y * 3.14159265) * cos(round));
    if way.y <= 0.0 { return vec4(mix(vec3(0.55, 0.57, 0.50), vec3(0.36, 0.40, 0.28), smoothstep(0.0, 0.25, -way.y)), 1.0); }
    var at = way.xz / max(way.y, 0.04) * 0.7 + vec2(0.05 * params.time, 3.0);     // where the way meets a level sheet of cloud
    var cloud = 0.0;
    var share = 0.5;
    for (var octave = 0; octave < 6; octave++) { cloud += share * noise(at); at = at * 2.03 + 7.0; share *= 0.5; }
    let sky = mix(vec3(0.80, 0.88, 0.94), vec3(0.20, 0.40, 0.72), smoothstep(0.0, 0.7, way.y));
    let thick = smoothstep(0.46, 0.66, cloud);
    return vec4(mix(sky, mix(vec3(1.0), vec3(0.62, 0.65, 0.70), smoothstep(0.6, 0.85, cloud)), thick * smoothstep(0.02, 0.14, way.y)), 1.0);
}
"""


def clouds(time=0.0):
    """A question asked of every place in every picture: cloud that goes by."""
    return shader(CLOUDS, time=time)
