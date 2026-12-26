"""One panorama put round one set, by every way into it and then under every word that is said of it.

What surrounds a scene is one sheet, twice as wide as it is high: across it is
the way round, with straight ahead in the middle, and down it the way from
straight up to straight down. The set is two balls on a slab with no lamp: one
is a mirror and shows the sheet, the other is chalk and shows how much light
comes off it. The set and the camera are the same in every picture.

At the head the sheet is read: each red ring on the mirror is on the sheet too,
round what is seen inside it. Then one sky is made by five makers, and what
they made is compared pixel by pixel. Then come pictures of other shapes, six
faces and a scene seen six ways, which are unfolded into such a sheet, and a
ground laid into one. At the foot each word is said of the sky with three
values, and how many times the light of either body it makes is read back from
its pixels. Every sky rests, goes round once, and rests again.

EDIT THESE FIRST, a word or a number each
  AROUND       the sky at the head and under the dials: ``pen(STUDIO)``, ``SUNSET``, ``grounded(SUNSET, GROUND)``.
  STUDIO       what the five makers paint: how the light falls from top to bottom, and its boxes. A box more is on every sheet.
  MAKERS, SHEETS, DIALS: a line more or less, and the rows space themselves.
  FACES, SIDE  the colour and the bar of each of the six faces, and how many pixels each is wide.
  ROW, COLUMN, CROSS, TALL: how six faces are laid on one sheet. ``cube`` tells which by the shape of the sheet.
  GROUND       what the lower half of a sky is replaced with.
  DIALS        its three values and its call: how rough, how much of the second sky, how strong and how soft it is shown.
  BODIES, SHAPE, SLAB: what stands in every set. CAMERA: where it is seen from. ROOM: what is behind it.
  REST, ROUND  how many seconds the skies stand, and how many they take to go round.
"""

from collections.abc import Callable
from dataclasses import replace
from math import ceil, pi, radians
from typing import NamedTuple

import numpy as np

from sigil import Gradient, Graphics, Image, io, kit, on_mount, render, shapes, sketch, solids, use_time
from sigil.compositor import shader, stack
from sigil.elements import Tree, box, canvas, column, image, linear_gradient, rule, text
from sigil.fills import checker
from sigil.motion import smoothstep
from sigil.page import Page
from sigil.signals import computed, signal
from sigil.world import camera, cuboid, directional_light, environment, material, model, plane, scene, sphere, texture, torus

WIDE, HIGH = 1024, 512                          # of every sheet
PEAK = 3.2                                      # the light that white stands for: the brightest box of the studio
REST, ROUND = 4, 24

# The set.
BODIES = {"mirror": ((-52, 44, 0), material("#eeeff1", metallic=1, roughness=0.12)),
          "chalk": ((52, 44, 0), material("#c4c4c4", roughness=1))}
SHAPE = solids.superellipsoid((46, 46, 46), 2, width_segments=384, height_segments=192)    # 2 is a ball, and 8 nearly a box
SLAB = material("#7c7e86", roughness=0.65)
CAMERA = {"position": (0, 78, 250), "target": (0, 30, 0), "fov": "40deg"}
ROOM = "#0f1114"


def the_set(around, rougher=0, names=tuple(BODIES), slab=True, tonemap="reinhard-luminance", **stated):
    """What stands there, in the light of a sky and of nothing else."""
    def rough(made):
        return replace(made, roughness=min(1, made.roughness + rougher))

    return scene(
        *(model(SHAPE, position=BODIES[name][0], material=rough(BODIES[name][1]), key=name) for name in names),
        cuboid(300, 24, 300, radius=3, position=(0, -14, 0), material=rough(SLAB)) if slab else None,
        camera(**CAMERA), environment=around, tonemap=tonemap, **stated)


def lit(around, behind=None, height=150, **stated):
    """The set, and behind it a sky, where there is one, that is not the one it is lit by."""
    over = {"position": "absolute", "inset": 0}
    return box(None if behind is None else scene(camera(**CAMERA), environment=behind, background=behind,
                                                 tonemap="reinhard-luminance", **over),
               the_set(around, **over, **stated), position="relative", background=ROOM, height=height)


def sky(drawing, strength=1, turn=0, **said):
    """A drawing as what surrounds the set. White on every sheet is the same light."""
    turned = goes_round()
    return environment(
        texture(drawing, WIDE, HIGH), **said,
        intensity=998 * PEAK * strength,
        rotation=computed(
            lambda: radians(turned() + turn)))


def goes_round():
    """How many degrees every sky has turned by now."""
    time = use_time()
    return computed(lambda: 360 * float(smoothstep(0, 1, (time() % (REST + ROUND) - REST) / ROUND)))


# One sky, five makers. Each reads one description and answers something of its own.

def coded(light) -> np.ndarray:
    """Light as a picture keeps it, from 0 to 255 along sRGB's curve."""
    share = np.clip(np.asarray(light) / PEAK, 0, 1)
    curved = np.where(share <= 0.0031308, 12.92 * share, 1.055 * share ** (1 / 2.4) - 0.055)
    return np.round(255 * curved).astype(int)


def bell(away, wide):
    return np.exp(-0.5 * (away / wide) ** 2)


class Studio(NamedTuple):
    fall: np.ndarray                            # its colours from straight up to straight down, evenly apart
    boxes: dict                                 # left, top, width, height on the sheet, and how much light


DOWN = np.linspace(0, 1, 33)[:, None]
STUDIO = Studio(
    fall=coded(np.array([0.10, 0.11, 0.13]) + np.array([0.55, 0.56, 0.60]) * (1 - DOWN) ** 1.4
               + np.array([0.45, 0.42, 0.38]) * bell(DOWN - 0.78, 0.10) * (DOWN > 0.62)),
    boxes={"Key": (235, 98, 144, 112, 3.2), "Fill": (639, 118, 196, 154, 1.1), "Rim": (4, 6, 34, 214, 2.2)})


def stops(room: Studio) -> list:
    return [("rgb({} {} {})".format(*color), at / (len(room.fall) - 1)) for at, color in enumerate(room.fall)]


def grey(light: float) -> str:
    return "rgb({0} {0} {0})".format(coded(light))


def pen(room: Studio):
    drawn = Graphics(WIDE, HIGH)
    drawn.no_stroke()
    drawn.fill(Gradient.linear(0, 0, 0, HIGH, stops(room)))
    drawn.rect(0, 0, WIDE, HIGH)
    for *place, light in room.boxes.values():
        drawn.fill(grey(light))
        drawn.rect(*place)
    return drawn


def page(room: Studio):
    fall = ", ".join(f"{color} {100 * at}%" for color, at in stops(room))
    boxes = "".join(f'<i style="left:{x}px; top:{y}px; width:{wide}px; height:{high}px; background:{grey(light)}"></i>'
                    for x, y, wide, high, light in room.boxes.values())
    return Page.from_html("<style>i { position: absolute }</style>"
                          f'<body style="margin:0; height:{HIGH}px; background:linear-gradient({fall})">{boxes}', WIDE, HIGH)


def tree(room: Studio):
    drawn = Tree(WIDE, HIGH)
    drawn.render(box(*(box(position="absolute", left=x, top=y, width=wide, height=high, background=grey(light))
                       for x, y, wide, high, light in room.boxes.values()),
                     width=WIDE, height=HIGH, background=linear_gradient(*stops(room))))
    return drawn


PAINT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let down = uv.y * f32(params.fall_count - 1);
    let row = min(u32(down), params.fall_count - 2);
    var color = mix(params.fall[row].rgb, params.fall[row + 1].rgb, down - f32(row));
    let at = uv * params.size;
    for (var index = 0u; index < params.boxes_count; index++) {
        let place = params.boxes[index];
        if all(at > place.xy) && all(at < place.xy + place.zw) { color = vec3(params.lights[index].x); }
    }
    return vec4(color / 255.0, 1.0);
}
"""


def program(room: Studio):
    boxes = list(room.boxes.values())
    return shader(PAINT, size=(WIDE, HIGH), fall=room.fall, boxes=[place for *place, _ in boxes],
                  lights=[(coded(light),) for *_, light in boxes])


def array(room: Studio):
    down = (np.arange(HIGH) + 0.5) / HIGH
    fall = [np.interp(down, DOWN[:, 0], channel) for channel in room.fall.T]
    pixels = np.repeat(np.stack(fall, -1)[:, None], WIDE, axis=1)
    for x, y, wide, high, light in room.boxes.values():
        pixels[y:y + high, x:x + wide] = coded(light)
    return io.image(np.round(pixels).astype(np.uint8))


def sunset():
    """The second sky, light worked out for every place: a banded fall to a hot horizon, a sun, and violet ground."""
    across, down = (np.arange(WIDE)[None, :, None] + 0.5) / WIDE, (np.arange(HIGH)[:, None, None] + 0.5) / HIGH
    level = 0.52
    fallen, sunk = np.minimum(down / level, 1), (down - level) / (1 - level)
    bands = 0.82 + 0.18 * (0.5 + 0.5 * np.sin(40 * fallen + np.cos(13 * fallen))) * fallen ** 2
    above = ((np.array([0.05, 0.10, 0.30]) + np.array([1.0, 0.35, -0.15]) * fallen ** 1.6) * bands
             + np.array([2.6, 1.6, 0.7]) * bell(across - 0.5, 0.035) * bell(down - level + 0.06, 0.045)
             + np.array([1.6, 0.9, 0.45]) * bell(down - level, 0.008))
    below = np.array([0.16, 0.05, 0.16]) * (1 - 0.8 * sunk) + np.array([0.5, 0.2, 0.4]) * bell(down - level, 0.02)
    return io.image(coded(np.where(down < level, above, below)).astype(np.uint8))


# From a sheet to a sheet. None of these knows what is on it.

def grounded(drawing, color: str):
    """A sky whose lower half is of one colour, before anything is lit by it."""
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


def mixed(first, second, share: float):
    return shader(MIX, first, second, share=share)


HALF_ROUND = "fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, vec2(fract(uv.x + 0.5), uv.y)); }"
JOINED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return mix(sample(input0, uv), sample(input1, vec2(fract(uv.x + 0.5), uv.y)), step(0.25, abs(uv.x - 0.5)));
}
"""


def soft(drawing, degrees: float):
    """A sky blurred by so many degrees. A blur stops at the edges of a sheet, so its ends are blurred on one turned half round."""
    wide = degrees * WIDE / 360
    return shader(JOINED, stack(drawing).blurred(wide), shader(HALF_ROUND, drawing).blurred(wide))


def still(make: Callable, wide: int, high: int):
    """What a call makes, as an image."""
    @sketch(size=(wide, high), pixel_ratio=1)
    def alone():
        return box(make(), width=wide, height=high)
    return render(alone, 0, to="device")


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

UNFOLD = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let round = (uv.x - 0.5) * 6.2831853;
    let down = uv.y * 3.14159265;
    let way = vec3(sin(down) * sin(round), cos(down), -sin(down) * cos(round));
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


def laid(faces: list[Callable], layout: Layout):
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


def yard(target, up):
    """Another scene, seen from its middle one way: a floor, and one thing on each side."""
    return lambda: scene(
        plane(60, 60, position=(0, -1.2, 0), rotation=(-pi / 2, 0, 0), material=material(
            color_texture=texture(checker("#d8d2c4", "#8d8a80", size=20), 800, 800), roughness=1)),
        cuboid(1.6, 4.4, 1.6, position=(5, 1, 0), material=material("#e4002b", roughness=0.8)),
        sphere(1.5, position=(-5, 0.3, 0), material=material("#2f7bd9", roughness=0.8)),
        torus(1.7, 0.42, position=(0, 0.9, -5), rotation=(pi / 2, 0, 0), material=material("#f0bf3a", roughness=0.8)),
        *(cuboid(0.5, 3.6, 0.5, position=(x, 0.6, 5), material=material("#141411", roughness=0.8)) for x in (-2, -1, 0, 1, 2)),
        directional_light((-0.5, -1, -0.7), intensity=2.4, shadows=True), camera((0, 0, 0), target, up=up, fov="90deg"),
        ambient_intensity=0.55, exposure=998, tonemap="none", background="#dfe9f2", width=SIDE, height=SIDE)


VIEWS = [yard(*way) for way in LOOKING.values()]

GROUND = "#957c59"
SUNSET = sunset()
AROUND = pen(STUDIO)


# What stands on the sheet, a line each.

class Maker(NamedTuple):
    name: str
    call: Callable
    remark: str


MAKERS = [
    Maker("A pen", lambda: pen(STUDIO), "A gradient and three rectangles."),
    Maker("A page of HTML", lambda: page(STUDIO), "A background in CSS, and an element for each box."),
    Maker("A tree of elements", lambda: tree(STUDIO), "The same boxes, laid out here."),
    Maker("A program", lambda: program(STUDIO), "Asked for the colour of each place."),
    Maker("An array", lambda: array(STUDIO), "Numbers worked out by NumPy."),
]


class Sheet(NamedTuple):
    name: str
    given: Callable
    call: Callable
    remark: str
    is_first: bool = False                      # whether it is to come to the same as the first of them


SHEETS = [
    Sheet("Six faces", lambda: laid(FACES, ROW), lambda given: cube(given),
          "Each names the way it is seen in, and has a bar at a height of its own. A mirror turns them round."),
    Sheet("One sheet, a cross", lambda: laid(FACES, CROSS), lambda given: cube(given), "The same six, folded otherwise.", True),
    Sheet("Another scene", lambda: laid(VIEWS, TALL), lambda given: cube(given),
          "Six cameras in the middle of it, a right angle wide."),
    Sheet("A ground under faces", lambda: cube(laid(FACES, ROW)), lambda given: grounded(given, GROUND),
          "Both bodies have it from below. The slab looks up, and has little of it."),
    Sheet("A ground under another", lambda: AROUND, lambda given: grounded(given, GROUND), "Any sheet takes one."),
]


class Dial(NamedTuple):
    word: str
    unsaid: float                               # what it is when nothing is said
    values: tuple
    call: Callable                              # ``lit`` is handed to it, so that the same call is measured
    remark: str


DIALS = [
    Dial("exposure", 1, (0.5, 2, 4), lambda it, lit=lit: lit(sky(AROUND), exposure=it),
         "The camera's, and not the sky's: twice is one stop, whatever the light is."),
    Dial("rougher", 0, (0.2, 0.45, 0.8), lambda it, lit=lit: lit(sky(AROUND), rougher=it),
         "Added to the roughness of all that stands there. A rough mirror sends back less."),
    Dial("diffuse", 1, (0, 0.15, 2), lambda it, lit=lit: lit(sky(AROUND, diffuse=it)),
         "What is scattered. A mirror has a little of that too, as far as it is rough."),
    Dial("specular", 1, (0, 2, 4), lambda it, lit=lit: lit(sky(AROUND, specular=it)),
         "What is mirrored. Chalk mirrors a little too."),
    Dial("mixed", 0, (0.25, 0.75, 1), lambda it, lit=lit: lit(sky(mixed(AROUND, SUNSET, it))),
         "A second sky, and how much of the light it gives."),
    Dial("turn", 0, (90, 180, 270), lambda it, lit=lit: lit(sky(AROUND, turn=it)),
         "Degrees to the left. No sheet is made again for it."),
    Dial("soft", 0, (0, 4, 16), lambda it, lit=lit: lit(sky(SUNSET), behind=sky(soft(SUNSET, it))),
         "A sky shown behind, blurred by degrees. The mirror stays sharp."),
    Dial("strength", 1, (0.1, 0.4, 2), lambda it, lit=lit: lit(sky(SUNSET), behind=sky(SUNSET, strength=it)),
         "How bright it is shown behind. It lights no more for it."),
]


# How it is read.

def sheet_of(drawing):
    return still(lambda: image(drawing, width=WIDE, height=HIGH), WIDE, HIGH)


def agreement(first, other) -> str:
    """How far one sheet is from another, pixel by pixel."""
    apart = io.difference(first, other)
    if not apart.differing:
        return "The same as the first in every pixel."
    return f"{apart.differing:,} of its {WIDE * HIGH:,} pixels differ from the first's, by {apart.widest} of 255."


def outline(name: str) -> np.ndarray:
    """Which pixels of a small picture of the set are wholly of one body."""
    return io.to_array(still(lambda: the_set(None, names=(name,), slab=False), *SMALL))[..., 3] == 255


def metered(around, behind=None, exposure=1, **stated):
    """The set as ``lit`` has it, but so dark that nothing is past white, and with no curve: a pixel says how much light it had."""
    return the_set(around, exposure=exposure / 16, tonemap="none", **stated)


def light_of(picture, pixels: np.ndarray) -> float:
    """The light of a body on the mean, read from its pixels."""
    shown = io.to_array(picture)[pixels][:, :3] / 255
    light = np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)
    return float(np.mean(light @ (0.2126, 0.7152, 0.0722)))


SMALL = 210, 150                                # the picture that the light is read from
SHARES = 0.25, 0.5, 0.75, 1                     # how far from the middle of the mirror to its edge each ring goes


class Reading(NamedTuple):
    rings: list = []                            # each as places in the picture, and as the ways the mirror sends them on
    within: tuple = (0,) * len(SHARES)          # how much of all that is round the set each has in it


def solid_angle(a, b, c):
    """How much of all that is round a point lies between three ways from it, out of four pi."""
    return 2 * np.arctan2(np.abs(np.sum(a * np.cross(b, c), -1)), 1 + np.sum(a * b + b * c + c * a, -1))


def read(space, name: str = "mirror") -> Reading:
    """What a body mirrors, asked of the scene: which way it faces wherever it is seen. It may be of any shape."""
    middle = np.array(space.project(BODIES[name][0])[:2])

    def sent(place):
        met = space.raycast(*place)[:1]
        if not met or met[0].body.key != name:
            return None
        way, facing = np.array(space.ray(*place).direction), np.array(met[0].normal)
        return way - 2 * way @ facing * facing

    shares = np.unique([*SHARES, *np.sin(np.linspace(0, pi / 2, 14))])
    rays = []                                   # from the middle outward, each to the edge there
    for angle in np.linspace(0, 2 * pi, 91):
        way, on, off = np.array([np.cos(angle), np.sin(angle)]), 0, max(space.computed_style.width, 1)
        for _ in range(20):
            half = (on + off) / 2
            on, off = (on, half) if sent(middle + half * way) is None else (half, off)
        rays.append([(middle + share * on * way, sent(middle + share * on * way)) for share in shares])
    places = np.array([[place for place, _ in ray] for ray in rays])
    ways = np.array([[(np.nan,) * 3 if way is None else way for _, way in ray] for ray in rays], float)

    # A body is met on flat faces, so each way is evened with those on either side of it.
    ways[:-1] = sum(np.roll(ways[:-1], by, axis=0) for by in (-1, 0, 1))
    ways[-1] = ways[0]
    ways /= np.linalg.norm(ways, axis=-1, keepdims=True)
    # What lies between four places next to one another sends on a piece of the sky, of two triangles.
    a, b, c, d = ways[:-1, :-1], ways[1:, :-1], ways[1:, 1:], ways[:-1, 1:]
    within = np.cumsum(np.nansum(solid_angle(a, b, c) + solid_angle(a, c, d), axis=0)) / (4 * pi)
    at = np.searchsorted(shares, SHARES)
    return Reading([(places[:, each] - space.to_global(0, 0), ways[:, each]) for each in at], tuple(within[at - 1]))


# How it is shown.

RED = kit.DARK.warm


def red_line(drawn: Graphics, line):
    drawn.no_fill()
    drawn.stroke(RED)
    drawn.stroke_width(1.5)
    drawn.polygon(line, closed=False)
    drawn.no_stroke()


def the_sheet(drawn: Graphics, turned: float, reading: Reading):
    """The sky at the head, whole, the names of the ways round it, and in red what each ring of the mirror goes round."""
    wide, high = drawn.width, drawn.width / 2
    whole(AROUND)(drawn)
    drawn.text_style(font_family=kit.SANS, font_size=12)
    with drawn.layer(clip=shapes.xywh(0, 0, wide, high)):
        for share, (_, ways) in zip(SHARES, reading.rings):
            x, y, z = ways[~np.isnan(ways[:, 0])].T
            across, down = wide * (0.5 + np.unwrap(np.arctan2(x, -z)) / (2 * pi) + turned / 360), high * np.arccos(y) / pi
            for once_round in range(-2, 3):
                red_line(drawn, np.stack([across + once_round * wide, down], -1))
            across %= wide
            at = np.argmax(across) if share == 1 else np.argmin(np.abs(down - 0.55 * high) + wide * (across > wide / 2))
            x, y = across[at], down[at]
            drawn.fill("white")
            drawn.text(f"{share:g}" if share < 1 else "1, its edge", x + 8, y + 4)
    drawn.fill(kit.PALETTE.ash)
    drawn.text_align("center")
    for quarter, name in enumerate(("behind", "left", "ahead", "right")):
        x = (quarter / 4 + turned / 360) % 1
        for x in (0, 1) if x == 0 else (x,):
            drawn.text(name, min(max(wide * x, 20), wide - 20), high + 20)


def whole(drawing, wide=WIDE, high=HIGH, centered=False):
    """A drawing of a known size, all of it, as large as there is room for."""
    def show(drawn: Graphics):
        drawn.push()
        size = min(drawn.width / wide, drawn.height / high)
        drawn.translate((drawn.width - size * wide) / 2, (drawn.height - size * high) / 2 if centered else 0)
        drawn.scale(size)
        drawn.image(drawing, 0, 0, wide, high)
        drawn.pop()
    return show


def panorama(drawing):
    return canvas(whole(drawing), width="100%", aspect_ratio="2")


def given(picture):
    """What was there before, in a field of one height."""
    wide, high = (picture.width, picture.height) if isinstance(picture, Image) else (WIDE, HIGH)
    return kit.well(whole(picture, wide, high, centered=True), dark=True, height=148, padding=8)


def code(call: Callable):
    return text(kit.source(call), classes="code")


def times(light: float, before: float) -> str:
    return f"×{light / before:.2f}"


HEIGHT = 1830 + 255 * ceil(len(DIALS) / 2)
SHEET = [kit.STYLESHEET, rule(".content", gap=30), rule(".said", font_size=13, font_weight=700),
         rule(".light", font_size=11, color=kit.PALETTE.ash, font_variant_numeric="tabular-nums")]


@sketch(size=(1440, HEIGHT), pixel_ratio=2, capture_at=1)
def environment_maps():
    turned, reading = goes_round(), signal(Reading())
    space = the_set(sky(AROUND), background=ROOM, height=236)

    @on_mount
    def ask():
        reading.set(read(space))

    def rings_on_the_mirror(drawn: Graphics):
        for places, _ in reading().rings:
            red_line(drawn, places)

    first = sheet_of(MAKERS[0].call())
    makers = []
    for maker in MAKERS:
        made = maker.call()
        told = "" if maker is MAKERS[0] else " " + agreement(first, sheet_of(made))
        makers.append(kit.figure(panorama(made), lit(sky(made), height=184),
                                 label=maker.name, code=kit.source(maker.call), caption=maker.remark + told))

    sheets, unfolded = [], None
    for sheet in SHEETS:
        before = sheet.given()
        made = sheet.call(before)
        unfolded = unfolded or sheet_of(made)
        told = " " + agreement(unfolded, sheet_of(made)) if sheet.is_first else ""
        sheets.append(kit.figure(
            given(before), code(sheet.given), panorama(made), code(sheet.call), lit(sky(made), height=184),
            label=sheet.name, caption=sheet.remark + told))

    outlines = {name: outline(name) for name in BODIES}

    def dial(each: Dial):
        """A word with three values: the picture of each, and how many times the light of either body it makes."""
        def measured(value):
            picture = still(lambda: each.call(value, metered), *SMALL)
            return {name: light_of(picture, pixels) for name, pixels in outlines.items()}

        before = measured(each.unsaid)
        cells = []
        for value in each.values:
            after = measured(value)
            cells.append(column(
                each.call(value),
                box(text(f"{value:g}", classes="said"),
                    text("   ".join(f"{name} {times(after[name], before[name])}" for name in BODIES), classes="light"),
                    flex_direction="row", justify_content="space-between", align_items="baseline"), gap=6))
        return kit.section(each.word.capitalize(), kit.listing(kit.source(each.call), marked=each.word), kit.comparison(*cells),
                           note=each.remark, code=f"{each.unsaid} unless said", minor=True)

    return kit.stage(
        kit.columns(
            kit.section("The sheet", canvas(lambda drawn: the_sheet(drawn, turned(), reading()), height=366),
                        note="All that is round the set: across is the way round, down is from up to down."),
            kit.section("The set in it", box(space, canvas(rings_on_the_mirror, position="absolute", inset=0),
                                             position="relative"),
                        text("A mirror, chalk and a slab, and no lamp: all the light is off the sheet. "
                             "Each ring has the same sky in it here and there.", classes="caption"),
                        kit.listing(kit.source(sky), marked=("environment", "texture"), font_size=10.5)),
            kit.section("What the mirror sees",
                        kit.numeral(computed(lambda: f"{100 * reading().within[-1]:.1f}"), "%", font_size=112,
                                    caption="of all that is round it, in one body. The rest is straight behind that."),
                        kit.table([(f"Within {share:g} of the way to its edge" if share < 1 else "In all of it",
                                    computed(lambda at=at: f"{reading().within[at]:.1%}")) for at, share in enumerate(SHARES)])),
            spans=(6, 3, 3)),
        kit.section("One sky, any maker", kit.comparison(*makers), index=1,
                    note="Each is handed over as it is, and has come to the same sheet before the set sees it."),
        kit.section("Pictures of another shape", kit.comparison(*sheets), index=2,
                    note="What was given, the sheet it comes to, and the set in that."),
        kit.section("What is said of a sky", kit.comparison(*map(dial, DIALS), columns=2), index=3,
                    note="One word each, with three values, and how many times the light of either body it makes, "
                         "read back from its pixels while the sky rests."),
        title="One sky, any way in",
        subtitle="Whatever a panorama is made from, a surface sees one sheet. Then each word said of it does one thing.",
        footer=f"White on every sheet is {998 * PEAK:,.0f} candela per square metre. A sheet has 256 levels, and nothing on it is "
               "brighter than white.",
        stylesheet=SHEET)
