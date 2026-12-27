"""Pictures of other shapes made into a sheet, and sheets made of sheets. None of these knows what is on them."""

from collections.abc import Callable
from math import pi
from typing import NamedTuple

import numpy as np

from sigil import Gradient, Graphics, Image, io, kit, solids
from sigil.compositor import shader, stack
from sigil.elements import box, text
from sigil.fills import checker
from sigil.world import camera, cuboid, cylinder, directional_light, material, model, plane, scene, texture

from environment_maps.light import all_round, coded, share_of_sphere, smaller
from environment_maps.makers import HIGH, WIDE, still

# Six square pictures, each what is seen from the middle looking one way, on one sheet.

# In the order in which a sheet of six usually has them. Which way each looks, and which way is up in it.
LOOKING = {"right": ((1, 0, 0), (0, 1, 0)), "left": ((-1, 0, 0), (0, 1, 0)), "up": ((0, 1, 0), (0, 0, 1)),
           "down": ((0, -1, 0), (0, 0, -1)), "ahead": ((0, 0, -1), (0, 1, 0)), "behind": ((0, 0, 1), (0, 1, 0))}
SIDE = 256


class Layout(NamedTuple):
    columns: int
    rows: int
    places: list                                # the column and the row of each, in that order, and 1 for one upside down


ROW = Layout(6, 1, [(at, 0, 0) for at in range(6)])
COLUMN = Layout(1, 6, [(0, at, 0) for at in range(6)])
CROSS = Layout(4, 3, [(2, 1, 0), (0, 1, 0), (1, 0, 0), (1, 2, 0), (1, 1, 0), (3, 1, 0)])
TALL = Layout(3, 4, [(2, 1, 0), (0, 1, 0), (1, 0, 0), (1, 2, 0), (1, 1, 0), (1, 3, 1)])

WAY = """
fn seen(uv: vec2<f32>) -> vec3<f32> {
    let round = (uv.x - 0.5) * 6.2831853;
    let down = uv.y * 3.14159265;
    return vec3(sin(down) * sin(round), cos(down), -sin(down) * cos(round));
}
"""

UNFOLD = WAY + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let way = seen(uv);
    let far = max(abs(way.x), max(abs(way.y), abs(way.z)));
    var face = select(4, 5, way.z > 0.0);
    var at = vec2(-sign(way.z) * way.x, -way.y);
    if abs(way.x) == far { face = select(0, 1, way.x < 0.0); at = vec2(sign(way.x) * way.z, -way.y); }
    if abs(way.y) == far { face = select(2, 3, way.y < 0.0); at = vec2(way.x, -sign(way.y) * way.z); }
    let place = params.places[face];
    let within = clamp(0.5 + 0.5 * at / far * (1.0 - 2.0 * place.z), vec2(params.edge), vec2(1.0 - params.edge));
    return sample(input0, (place.xy + within) / params.size);
}
"""


def cube(sheet):
    """A sheet of six faces as a panorama. Which layout it has is known by its shape."""
    layout = next(each for each in (ROW, COLUMN, CROSS, TALL) if each.columns * sheet.height == each.rows * sheet.width)
    return shader(UNFOLD, sheet, size=layout[:2], places=layout.places, edge=0.5 * layout.columns / sheet.width)


def laid_out(faces: list[Callable], layout: Layout) -> Image:
    """Six pictures on one sheet. Each is made by a call, and is any element."""
    return still(lambda: box(
        *(box(face(), position="absolute", left=SIDE * across, top=SIDE * down, width=SIDE, height=SIDE, rotate=pi * over)
          for face, (across, down, over) in zip(faces, layout.places)),
        width=SIDE * layout.columns, height=SIDE * layout.rows), SIDE * layout.columns, SIDE * layout.rows)


def face(name: str, color: str, bar: float):
    """A colour, a bar at a height of its own, and a name in a ring: which face it is and which way up can be told."""
    return lambda: box(
        box(position="absolute", left=0, top=SIDE * bar, width=SIDE, height=0.1 * SIDE, background="rgb(255 255 255 / 0.85)"),
        box(position="absolute", inset=0.24 * SIDE, border=(0.07 * SIDE, "solid", "rgb(0 0 0 / 0.55)"), border_radius=SIDE),
        text(name, font_family=kit.SANS, font_weight=700, font_size=0.115 * SIDE, color="#141411"),
        width=SIDE, height=SIDE, background=color, align_items="center", justify_content="center")


FACES = [face("right", "#db5247", 0.15), face("left", "#4d85e0", 0.30), face("up", "#f0db66", 0.45),
         face("down", "#949cad", 0.60), face("ahead", "#5ccc8f", 0.75), face("behind", "#b870db", 0.86)]


def court(target, up) -> Callable:
    """Another scene, seen from its middle one way: a paved court in a square of columns, a cypress in each corner and a door ahead."""
    stone, dark = material("#d8c8a8", roughness=0.9), material("#40352b", roughness=0.9)
    column_ = solids.lathe([(0, 0), (0.42, 0), (0.42, 0.22), (0.30, 0.34), (0.26, 3.3), (0.40, 3.5), (0.42, 3.7), (0, 3.7)], segments=28)
    cypress = solids.lathe([(0, 0.3), (0.55, 0.8), (0.72, 1.9), (0.45, 3.9), (0.02, 5.6)], segments=24)
    around = [(x, z) for x in range(-6, 7, 3) for z in range(-6, 7, 3) if max(abs(x), abs(z)) == 6]
    return lambda: scene(
        plane(60, 60, position=(0, -1.6, 0), rotation=(-pi / 2, 0, 0), material=material(
            color_texture=texture(checker("#cbbd9e", "#a4937a", size=20), 1200, 1200), roughness=1)),
        *(model(column_, position=(x, -1.6, z), material=stone) for x, z in around),
        *(cuboid(*size, position=place, material=stone) for size, place in (
            ((13, 0.6, 0.9), (0, 2.4, -6)), ((13, 0.6, 0.9), (0, 2.4, 6)), ((0.9, 0.6, 12), (-6, 2.4, 0)), ((0.9, 0.6, 12), (6, 2.4, 0)))),
        *(cuboid(*size, position=place, material=material(color, roughness=1)) for size, place, color in (
            ((22, 7, 0.4), (0, 1.9, -9.5), "#b4583a"), ((22, 5, 0.4), (0, 0.9, 9.5), "#d9b98c"),
            ((0.4, 5, 19), (-10, 0.9, 0), "#d9b98c"), ((0.4, 7, 19), (10, 1.9, 0), "#b4583a"))),
        cuboid(1.5, 2.9, 0.3, position=(0, -0.15, -9.2), material=dark),
        *(model(cypress, position=(x, -1.6, z), material=material("#2f4a2c", roughness=1)) for x in (-3.4, 3.4) for z in (-3.4, 3.4)),
        cylinder(1.0, 0.5, position=(1.5, -1.35, 1.8), material=stone),
        directional_light((0.55, -1, -0.45), color="#ffe9c8", intensity=2.6, shadows=True), camera((0, 0, 0), target, up=up, fov="90deg"),
        ambient_intensity=0.5, ambient_color="#a9c8ee", exposure=998, tonemap="none", background="#8fb7e2", width=SIDE, height=SIDE)


VIEWS = [court(*way) for way in LOOKING.values()]


# A chrome ball photographed. It has nearly the whole place in it, and all that is behind it in a thin rim.

UNWRAP = WAY + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let way = seen(uv) * vec3(params.side, 1.0, params.side);         // as the camera has it, which stands along +z
    let facing = normalize(way + vec3(0.0, 0.0, 1.0));                // a mirror faces half way between the camera and what it shows
    return vec4(sample(input0, vec2(0.5 + 0.5 * facing.x, 0.5 - 0.5 * facing.y)).rgb, mix(1.0, facing.z, params.told));
}
"""
BETTER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let one = sample(input0, uv);
    let other = sample(input1, uv);
    return vec4(mix(one.rgb, other.rgb, smoothstep(-0.05, 0.05, other.a - one.a)), 1.0);
}
"""


def photographed(surroundings, side: int = 1, pixels: int = 1024) -> Image:
    """A chrome ball in a place, seen from so far that every way to it is one way. ``side`` is -1 for the camera across from it."""
    chrome = model(solids.superellipsoid((1, 1, 1), 2, width_segments=384, height_segments=192), material=material("white", metallic=1, roughness=0))
    return still(lambda: scene(chrome, camera((0, 0, 20 * side), (0, 0, 0), orthographic=2.0), environment=surroundings, tonemap="none",
                               background="black", width=pixels, height=pixels), pixels, pixels)


def unwrapped(front: Image, back: Image | None = None):
    """A ball's picture as a panorama: every way is found where the ball sends it to the camera. Of two, each where it is good."""
    if back is None:
        return shader(UNWRAP, front, side=1.0, told=0.0)
    # How squarely the ball is seen in each way is told in the alpha of either sheet.
    return shader(BETTER, shader(UNWRAP, front, side=1.0, told=1.0), shader(UNWRAP, back, side=-1.0, told=1.0))


ANGULAR = WAY + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let way = seen(uv);
    let far = acos(clamp(-way.z, -1.0, 1.0)) / 3.14159265;            // from the middle, straight ahead, to the rim, straight behind
    let aside = way.xy / max(length(way.xy), 1e-5);
    return vec4(sample(input0, 0.5 + 0.5 * far * vec2(aside.x, -aside.y)).rgb, 1.0);
}
"""


def angular(light: np.ndarray, white: float, pixels: int = 1024) -> Image:
    """A place as an angular map: ahead in the middle, and as far from it as a way is turned from ahead."""
    x, y = np.meshgrid(*[(np.arange(2 * pixels) + 0.5) / pixels - 1] * 2)
    far, round_ = np.hypot(x, y), np.arctan2(-y, x)
    turn = np.pi * np.minimum(far, 1)
    way = np.stack([np.sin(turn) * np.cos(round_), np.sin(turn) * np.sin(round_), -np.cos(turn)], -1)
    high, wide = light.shape[:2]
    across = ((np.arctan2(way[..., 0], -way[..., 2]) / (2 * pi) + 0.5) * wide).astype(int) % wide
    down = np.minimum((np.arccos(np.clip(way[..., 1], -1, 1)) / pi * high).astype(int), high - 1)
    four = np.minimum(light[down, across], white) * (far < 1)[..., None]
    return io.image(coded(four.reshape(pixels, 2, pixels, 2, 3).mean((1, 3)), white))


def from_angular(sheet: Image):
    return shader(ANGULAR, sheet)


# From sheets to a sheet.

def grounded(drawing, color: str):
    """A sheet whose lower half is of one colour, before anything is lit by it."""
    ground = Graphics(WIDE, HIGH)
    ground.no_stroke()
    ground.fill(Gradient.linear(0, 0.5 * HIGH, 0, 0.53 * HIGH, [("transparent", 0), (color, 1)]))
    ground.rect(0, 0, WIDE, HIGH)
    return stack(drawing, ground)


# A picture is not kept as light, so the two are made light, mixed, and made a picture again.
MIX = """
fn light(c: vec3<f32>) -> vec3<f32> { return select(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, c <= vec3(0.04045)); }
fn coded(c: vec3<f32>) -> vec3<f32> { return select(1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, 12.92 * c, c <= vec3(0.0031308)); }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(coded(mix(light(sample(input0, uv).rgb), light(sample(input1, uv).rgb), params.share)), 1.0);
}
"""
AS_IT_IS_KEPT = "fn shade(uv: vec2<f32>) -> vec4<f32> { return mix(sample(input0, uv), sample(input1, uv), params.share); }"


def mixed(first, second, share: float, as_light=True):
    return shader(MIX if as_light else AS_IT_IS_KEPT, first, second, share=share)


HALF_ROUND = "fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, vec2(fract(uv.x + 0.5), uv.y)); }"
JOINED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return mix(sample(input0, uv), sample(input1, vec2(fract(uv.x + 0.5), uv.y)), step(0.25, abs(uv.x - 0.5)));
}
"""


def soft(drawing, degrees: float):
    """A sheet blurred by so many degrees. A blur stops at the edges of one, so its ends are blurred on one turned half round."""
    wide = degrees * WIDE / 360
    return shader(JOINED, stack(drawing).blurred(wide), shader(HALF_ROUND, drawing).blurred(wide))


def as_a_metal_blurs(light: np.ndarray, roughness: float, wide: int = 128) -> np.ndarray:
    """A sheet as metal so rough sees it: every way is the mean of those about it, weighed as the ridges of the metal turn them."""
    if roughness < 0.12:
        return smaller(light, 512)
    small, ways = smaller(light, wide).reshape(-1, 3), all_round(wide, wide // 2).reshape(-1, 3)
    near = np.clip(ways @ ways.T, 0, 1)
    ridge = (1 + near) / 2                      # the squared cosine from a way to the middle between it and another
    weight = near * share_of_sphere(wide, wide // 2).reshape(1, -1) / (ridge * (roughness ** 4 - 1) + 1) ** 2
    return ((weight @ small) / weight.sum(1, keepdims=True)).reshape(wide // 2, wide, 3)
