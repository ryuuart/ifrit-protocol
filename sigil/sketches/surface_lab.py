"""Ten things that a maker would name, on one table under one set of panels, that differ only by what their material is told.

There is one kind of surface here. It is told a colour, how rough it is, how
much of a metal, which way it faces, what light it gives off and what it lets
through, and what lies over it: a coat, a sheen, a film. Each of these is a
number or a drawing, and each thing is one call. What makes one read as copper
or as celadon is that a drawing is of a cause, a stain, a crack, a crust, and
reaches several words at once.

What a surface mirrors is the studio. Its panels are listed once, and of that
list come both the lamps, which light and cast, and the panorama, which shows
them to whatever is smooth. The two turn together.

Beneath, each thing stands over the drawings it was told and its call. Then one
of them is built up a word at a time, eight words are turned one at a time on a
row of balls, and the whole table is made again with one thing changed.

EDIT THESE FIRST, a word or a number each
  BACK, FRONT: a body is a name, a form and a call that makes its material. Any call goes on any form.
  PANELS: where each stands, how large and how bright it is. Its lamp and what is mirrored of it follow. Leave one out. DUSK is another list.
  The drawings, STAIN to GRASSES: each is named in the calls that wear it, and tells every word that it reaches.
  over(), mixed(): one material laid over another, and one drawing or number over another, where a drawing is light.
  DIALS: a word, the values it is given and the call they go in. Any word of a material does.
  SWING, LOOP: how far the studio turns to each side, and the seconds of a round. 0 holds it.
  PAPER: the ground, the step and the wall. EXPOSURE, SCATTERED: how light the picture is, and how much a dull body is lit
    by what surrounds it.
"""

from collections.abc import Callable
from dataclasses import fields, replace
from math import acos, atan, atan2, cos, pi, radians, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Frame, Graphics, kit, shapes, sketch, solids, use_frame, use_time
from sigil.compositor import Node, shader, solid, stack
from sigil.elements import box, canvas, row, rule, span, text
from sigil.fills import stripes, turbulence
from sigil.signals import computed, signal
from sigil.surface import normal
from sigil.world import (
    Material, camera, cuboid, directional_light, environment, group, lumens, material, model, parametric, rect_light, scene, spot_light, texture,
)

UNIT = 998                                      # the exposure at which a lux on white shows as a part in pi of white
EXPOSURE, SCATTERED = 1.45, 0.55
SWING, LOOP = 24, 16
PAPER = "#837e77"
WIDE, HIGH = 1360, 640                          # the large picture
STEP, PITCH, SHIFT = 0.4, 1.13, 0.27            # how high the back row stands, from body to body, and how far the rows are apart
EYE = {"position": (0, 2.3, 8.4), "target": (0, 0.75, 0), "fov": "20.4deg"}


# The studio. A panel is said once.

class Panel(NamedTuple):
    around: float                               # degrees to the right of the camera, seen from the table
    up: float                                   # degrees over the level
    away: float
    width: float
    height: float
    color: str
    lux: float                                  # what it gives the middle of the table
    shadows: bool = False


PANELS = {
    "Key": Panel(-58, 24, 5.2, 1.7, 4.2, "#fff4e6", 2.2, shadows=True),
    "Strip": Panel(62, 10, 4.6, 0.4, 4.6, "#e8f0ff", 1),
    "Rim": Panel(-140, 18, 6.8, 0.6, 5, "#ffffff", 0.9),
    "Over": Panel(180, 62, 3.6, 4.2, 0.8, "#f4f6ff", 1.1),
}
AIM = 0, 0.5, 0                                 # what every panel is turned to, and turns about
PEAK = 1.8                                      # the light that white stands for: a panorama holds none brighter

ROOM = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    var light = mix(params.ceiling.rgb, params.wall.rgb, smoothstep(0.05, 0.5, uv.y));
    if (uv.y > 0.5) { light = mix(params.table.rgb, params.underfoot.rgb, smoothstep(0.5, 0.8, uv.y)); }
    for (var index = 0u; index < params.places_count; index++) {
        let place = params.places[index];
        let across = abs(uv.x - place.x);
        let past = abs(vec2(min(across, 1.0 - across), uv.y - place.y)) - place.zw;
        let edge = max(past.x, past.y);
        let face = params.colors[index].rgb * mix(0.7, 1.0, smoothstep(0.0, -0.012, edge));
        light = mix(light, face, smoothstep(0.002, -0.002, edge));
    }
    return vec4(light, 1.0);
}
"""


def on_panorama(direction) -> tuple[float, float]:
    """Where on the panorama what lies that way is: how far across and down it, from 0 to 1."""
    x, y, z = direction
    return (0.5 + atan2(x, -z) / tau) % 1, acos(y) / pi


def toward(panel: Panel) -> tuple[float, float, float]:
    around, up = radians(panel.around), radians(panel.up)
    return sin(around) * cos(up), sin(up), cos(around) * cos(up)


def studio(panels: dict[str, Panel]):
    """What surrounds the table: a dark ceiling, the table's own paper below the level, and each panel as large as it is seen."""
    places = [(*on_panorama(toward(each)), atan(each.width / 2 / each.away) / tau / cos(radians(each.up)),
               atan(each.height / 2 / each.away) / pi) for each in panels.values()]
    return shader(ROOM, ceiling="#1d1e20", wall="#4e4e50", table="#6d6b68", underfoot="#424140",
                  places=places, colors=[each.color for each in panels.values()])


def lamp(panel: Panel):
    """The light of a panel. Its range ends before the wall behind the table does."""
    place = tuple(middle + panel.away * part for middle, part in zip(AIM, toward(panel)))
    size = {"width": panel.width, "height": panel.height}
    return rect_light(place, AIM, **size, color=panel.color, shadows=panel.shadows, shadow_samples=256, range=1.75 * panel.away,
                      intensity=lumens(panel.lux, panel.away, **size))


def bare(panel: Panel):
    """As much light from the same side, of no size: what is smooth mirrors a point."""
    return directional_light(tuple(-part for part in toward(panel)), intensity=panel.lux, color=panel.color, shadows=panel.shadows)


def soft(panels: dict[str, Panel]):
    """The same surroundings with no edge in them."""
    return studio(panels).blurred(90)


DUSK = {"Window": Panel(-74, 22, 4.4, 3, 3.4, "#c9dcff", 2.6, shadows=True), "Lantern": Panel(66, 6, 4, 0.7, 0.7, "#ff9748", 0.9)}


# Drawings. Each goes once round a body from the back, its middle in front and its top at the top. Round a hollow one it
# begins inside at the bottom, comes over the lip near its middle and ends under the foot. White is the whole of an amount.

ROUND = 1024, 512


def worn(drawing):
    return texture(drawing, *ROUND)


def grey(amount: float) -> str:
    return f"rgb({255 * amount} {255 * amount} {255 * amount})"


def clouds(*stops, frequency, octaves=4, seed=1):
    return turbulence(*(stops or ("black", "white")), type="fractalNoise", base_frequency=frequency, num_octaves=octaves, seed=seed)


MIXED = "fn shade(uv: vec2<f32>) -> vec4<f32> { return mix(sample(input0, uv), sample(input1, uv), sample(input2, uv).r); }"


def mixed(dark, light, mask):
    """One thing where a mask is dark and another where it is light, each a drawing, a colour or an amount."""
    drawn = (solid(grey(each)) if isinstance(each, (int, float)) else solid(each) if isinstance(each, str) else each
             for each in (dark, light))
    return shader(MIXED, *drawn, mask)


CELLS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.cells;
    var nearest = 9.0;
    var second = 9.0;
    for (var index = 0; index < 9; index++) {
        let cell = floor(at) + vec2(f32(index % 3), f32(index / 3)) - 1.0;
        let seed = vec2((cell.x + params.cells.x) % params.cells.x, cell.y);
        let away = distance(at, cell + 0.15 + 0.7 * vec2(chance(seed), chance(seed + 17.0)));
        if (away < nearest) { second = nearest; nearest = away; } else if (away < second) { second = away; }
    }
    let crack = 1.0 - smoothstep(0.0, params.crack, second - nearest);
    return vec4(vec3(select(nearest * nearest, crack, params.crack > 0.0)), 1.0);
}
"""
FACETS = shader(CELLS, cells=(44, 18), crack=0)                 # a hollow to each blow of a hammer
CRAZE = shader(CELLS, cells=(40, 26), crack=0.05)               # the net of cracks in a glaze

STAIN = stack(clouds(("black", 0.38), ("white", 0.66), frequency=0.012, seed=4), FACETS.faded(0.75))     # left by heat
SMEARS = clouds((grey(0.02), 0.5), (grey(0.2), 0.74), frequency=0.008, seed=9)                          # left by a cloth
GROOVES = clouds((grey(0.16), 0.3), (grey(0.36), 0.7), frequency=(0.001, 0.45), octaves=3)              # left by a lathe

KNURL = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let lines = abs(fract(vec2(uv.x * 72.0 + uv.y * 34.0, uv.x * 72.0 - uv.y * 34.0)) - 0.5) * 2.0;
    return vec4(vec3(mix(1.0, min(lines.x, lines.y), step(abs(uv.y - 0.578), 0.063))), 1.0);
}
""")                                            # pyramids on one band of the wall

DIPPED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let line = 0.80 + 0.01 * sin(uv.x * 31.0) + 0.02 * noise(uv * vec2(14.0, 1.0));
    return vec4(vec3(1.0 - smoothstep(line - 0.004, line + 0.004, uv.y)), 1.0);
}
""")                                            # as far as the pot was held into the glaze
GLAZE = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let pooled = smoothstep(0.66, 0.80, uv.y) + 0.8 * smoothstep(0.10, 0.0, abs(uv.y - 0.43));
    let milk = 0.6 * noise(uv * vec2(9.0, 5.0)) + 0.4 * noise(uv * vec2(33.0, 19.0));
    return vec4(mix(mix(vec3(0.66, 0.76, 0.68), vec3(0.56, 0.69, 0.60), milk), vec3(0.33, 0.50, 0.42), min(pooled, 1.0)), 1.0);
}
""")                                            # deeper where it ran together, over the foot and under the lip

CORRODED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let from_waist = (uv.y - 0.70) / 0.07;
    let from_foot = (uv.y - 0.86) / 0.025;
    let from_lip = (uv.y - 0.475) / 0.02;
    let sheltered = 0.9 * exp(-from_waist * from_waist) + 0.8 * exp(-from_foot * from_foot) + 0.7 * exp(-from_lip * from_lip)
                  + 0.8 * smoothstep(0.43, 0.38, uv.y);
    return vec4(vec3(smoothstep(params.first, params.last, sample(input0, uv).r + 0.24 * sheltered - 0.084)), 1.0);
}
"""
PITS = clouds(frequency=(0.011, 0.016), octaves=7, seed=12)
CRUST = shader(CORRODED, PITS, first=0.52, last=0.56)           # where no hand rubs: the waist, the foot, under the lip, inside
TARNISH = shader(CORRODED, PITS, first=0.38, last=0.53)         # and wider round it
SALT = clouds(("#4a6456", 0.28), ("#7fa390", 0.5), ("#b9c9ae", 0.7), frequency=(0.04, 0.055), octaves=5, seed=3)

HEAT = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(vec3(mix(1.0, 0.42, smoothstep(0.42, 0.98, uv.y + 0.08 * (sample(input0, uv).r - 0.5)))), 1.0);
}
""", clouds(frequency=0.006))                   # it came from the mouth, and thickened the film there

STRUCK = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(vec3(smoothstep(0.485, 0.49, uv.y) - smoothstep(0.640, 0.646, uv.y)), 1.0);
}
""")                                            # by the grit, between two masks
FLUTES = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cut = 0.5 - 0.5 * cos(uv.x * 113.0973);
    return vec4(vec3(1.0 - cut * cut * smoothstep(0.646, 0.662, uv.y)), 1.0);
}
""")                                            # eighteen, under the lower mask

SCALE = clouds(("black", 0.4), ("white", 0.58), frequency=(0.016, 0.044), octaves=6, seed=8)            # black where it flaked
EMBERS = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let heat = smoothstep(0.56, 0.02, uv.y);
    let light = heat * mix(1.0, 0.14 + 0.62 * heat * heat, 1.0 - sample(input0, uv).r);
    return vec4(mix(vec3(0.50, 0.01, 0.0), vec3(1.0, 0.47, 0.05), light * light) * sqrt(light), 1.0);
}
""", SCALE)                                     # hot from the top down, and brighter where no scale has formed

NAP = clouds(("#4d0719", 0.35), ("#8c1836", 0.65), frequency=(0.006, 0.009), octaves=3, seed=2)
TWILL = stripes((grey(0.28), 1.6), (grey(0.62), 1.6), angle="60deg")


def blade(pen: Graphics, x, y, across, up, bend, width):
    """A stroke that leaves its root upright, bends over by a power and comes to a point."""
    along = np.linspace(0, 1, 28)
    xs, ys = x + across * along ** bend, y - up * along
    way_x, way_y = np.gradient(xs), np.gradient(ys)
    half = 0.5 * width * (0.9 * np.sin(pi * along ** 0.6).clip(0) ** 0.8 + 0.1 * (1 - along)) / np.hypot(way_x, way_y)
    pen.polygon([*zip(xs - way_y * half, ys + way_x * half), *zip((xs + way_y * half)[::-1], (ys - way_x * half)[::-1])])


def grasses() -> Graphics:
    """Autumn grass before a full moon. Each stroke has a black edge, which parts it from the gold behind it."""
    pen = Graphics(*ROUND)
    pen.clear("black")
    pen.fill("white")
    pen.no_stroke()
    pen.ellipse(600, 215, 104, 90)
    pen.stroke("black")
    pen.stroke_width(1.6)
    root, chance = 372, np.random.default_rng(7)
    for blades in ((430, 170, 250, 2, 8), (415, -70, 170, 2.2, 7), (455, 60, 225, 2.4, 8), (400, 95, 150, 1.8, 6), (470, 190, 120, 1.7, 7),
                   (440, -110, 110, 1.6, 6), (520, 90, 90, 1.7, 5), (365, -40, 120, 2, 6), (700, 60, 160, 2.1, 7), (690, -50, 130, 1.9, 6),
                   (720, 120, 100, 1.7, 6), (300, 50, 130, 2, 6), (290, -60, 90, 1.8, 5)):
        blade(pen, blades[0], root, *blades[1:])
    for x, across, up, bend in ((425, 120, 285, 2.3), (448, -20, 260, 2.2), (705, 75, 230, 2.2), (300, -40, 210, 2)):
        blade(pen, x, root, across, up, bend, 3)
        for at in np.linspace(0.6, 1, 22):      # the ear, whose hairs hang to both sides
            for side in (-1, 1):
                long = 58 - 30 * at
                blade(pen, x + across * at ** bend, root - up * at, 10 + 0.55 * side * long, 0.2 * long - 8 * side, 1.5, 3.4)
    pen.no_stroke()
    for x, low, radius in zip(chance.uniform(0, 1024, 110), chance.exponential(9, 110), chance.uniform(0.6, 2.2, 110)):
        pen.circle(x, root + 14 + low, radius)
    return pen


def carnation(pen: Graphics, x, y, size):
    """A flower seen from the side: nine toothed petals in a fan, each with a slip of the ground in it, over their cup."""
    def spread(points):
        pen.polygon([(x + size * far * sin(turn), y - size * far * cos(turn)) for far, turn in points])

    for middle in np.radians(np.linspace(-73, 73, 9)):
        turns = middle + np.radians(np.linspace(-8, 8, 7))
        pen.fill("black")
        spread([(0.22, turns[0]), *((1 + 0.1 * (at % 2), turn) for at, turn in enumerate(turns)), (0.22, turns[-1])])
        pen.fill("white")
        spread([(0.52, middle), (0.74, turns[1]), (0.88, middle), (0.74, turns[-2])])
    pen.fill("black")
    pen.polygon([(x + size * across, y + size * down) for across, down in
                 ((-0.17, -0.12), (0.17, -0.12), (0.10, 0.26), (0, 0.36), (-0.10, 0.26))])
    pen.fill("white")
    pen.circle(x, y + 0.06 * size, 0.06 * size)


def pile() -> Graphics:
    """Where a velvet's pile stands, in white: round carnations in a lattice of pointed arches, on the face and on the back."""
    pen = Graphics(*ROUND)
    pen.clear("white")
    for face in (0, 512, 1024):
        for column, line in ((0, 0), (-1, -1), (1, -1), (-1, 1), (1, 1)):
            x, y = face + 190 * column, 262 + 205 * line
            with pen.layer(clip=shapes.xywh(face - 256, 0, 512, 512)):
                pen.no_fill()
                pen.stroke("black")
                pen.stroke_width(7)
                for side in (-1, 1):
                    pen.path(shapes.curve([(x + side * across, y + down) for across, down in
                                           ((0, -196), (60, -130), (168, -30), (168, 30), (60, 130), (0, 196))]))
                pen.no_stroke()
                carnation(pen, x, y + 42, 116)
                pen.fill("black")
                for side in (-1, 1):
                    blade(pen, x, y + 158, 92 * side, 66, 1.6, 17)
    return pen


GRASSES, PILE = stack(grasses()), stack(pile())


# Materials out of materials.

LAID = {"color": "white", "roughness": "white", "metallic": "white", "normal": "#8080ff"}    # and what of each is no change

LAY = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(mix(sample(input0, uv) * params.base, sample(input1, uv) * params.top, sample(input2, uv).r).rgb, 1.0);
}
"""
LIFT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let facing = sample(input0, uv).rgb;
    return vec4(facing.rg + sample(input1, uv).rg - 0.5, facing.b, 1.0);
}
"""


def number(made: Material, word: str) -> str:
    """What a material says of a word beside its drawing, as a colour: the grey of an amount."""
    value = getattr(made, word, "white")
    return grey(value) if isinstance(value, (int, float)) else value or "black"


def over(base: Material, top: Material, mask, raised: float = 0) -> Material:
    """``top`` laid over ``base`` where ``mask`` is light, its edge ``raised``: one mask mixes every word of LAID in both.

    What a material says past those, a coat or a film, stays as the base has it.
    """
    laid = {}
    for word, flat in LAID.items():
        maps = [getattr(each, f"{word}_texture") for each in (base, top)]
        drawn = shader(LAY, *(each.source if each else solid(flat) for each in maps), mask,
                       base=number(base, word), top=number(top, word))
        if word == "normal":
            drawn = shader(LIFT, drawn, normal(mask.blurred(1), depth=raised))
        else:
            laid[word] = "white" if word == "color" else 1
        laid[f"{word}_texture"] = worn(drawn)
    return replace(base, **laid)


# Forms. A form stands on the ground, in front of its place's middle where it leans, and takes a material.

def turned(*profile, crease="45deg", **said):
    """What a lathe leaves: a smooth line through pairs of a radius and a height, turned round."""
    shape = solids.lathe(shapes.curve([(radius, -height) for radius, height in profile]), segments=160, crease_angle=crease)
    return lambda made: model(shape, material=made, **said)


bottle = turned((0.01, 0.03), (0.19, 0.02), (0.215, 0), (0.235, 0.02), (0.23, 0.09), (0.33, 0.2), (0.425, 0.42), (0.36, 0.68),
                (0.17, 0.86), (0.105, 1.02), (0.105, 1.16), (0.2, 1.29), (0.205, 1.31), (0.185, 1.31), (0.08, 1.17), (0.07, 0.95))
beaker = turned((0.01, 0.05), (0.24, 0.04), (0.29, 0), (0.32, 0.03), (0.27, 0.13), (0.245, 0.32), (0.27, 0.55), (0.36, 0.84),
                (0.45, 1), (0.46, 1.03), (0.43, 1.035), (0.33, 0.84), (0.24, 0.55), (0.21, 0.3), (0.01, 0.2))
caddy = turned((0.01, 0), (0.2, 0), (0.27, 0.02), (0.345, 0.12), (0.395, 0.35), (0.405, 0.58), (0.385, 0.73), (0.3, 0.82),
               (0.15, 0.85), (0.01, 0.855))
spire = turned((0.01, 0), (0.25, 0), (0.29, 0.03), (0.28, 0.1), (0.19, 0.3), (0.115, 0.6), (0.075, 0.95), (0.065, 1.2),
               (0.1, 1.4), (0.155, 1.48), (0.14, 1.485), (0.08, 1.4), (0.04, 1.2))
bowl = turned((0.01, 0.03), (0.17, 0.02), (0.19, 0), (0.21, 0.02), (0.205, 0.08), (0.37, 0.2), (0.5, 0.44), (0.52, 0.52),
              (0.505, 0.53), (0.485, 0.5), (0.35, 0.23), (0.01, 0.12))
# Glass is told to cast no shadow, since the one it would cast is that of a solid body.
tumbler = turned((0.01, 0), (0.26, 0), (0.31, 0.02), (0.33, 0.08), (0.365, 0.45), (0.395, 0.8), (0.385, 0.82), (0.37, 0.8),
                 (0.335, 0.45), (0.3, 0.2), (0.2, 0.15), (0.01, 0.14), cast_shadow=False)


def knob(made: Material):
    chamfered = (0, 0.5), (0.33, 0.5), (0.39, 0.44), (0.39, 0.29), (0.41, 0.27), (0.44, 0.27), (0.47, 0.24), (0.47, 0.03), (0.44, 0), (0, 0)
    return model(solids.lathe(chamfered, segments=200, crease_angle="20deg"), material=made)


def ring(made: Material):
    lean, radius, thick = radians(24), 0.3, 0.125
    return model(solids.lathe(shapes.circle(x=radius, radius=thick), segments=160, tolerance=0.0002),
                 position=(0, radius * cos(lean) + thick, -0.36), rotation=(pi / 2 - lean, 0, 0), material=made)


def cushion(made: Material):
    lean = radians(30)

    def seam_to_seam(u, v):
        y, face = 1 - 2 * v, 1 if 0.25 <= u <= 0.75 else -1
        x = 4 * u - 2 if face > 0 else 4 * (1 - u) if u > 0.5 else -4 * u
        plump = 0.23 * (max(0, 1 - abs(x) ** 2.6) * max(0, 1 - abs(y) ** 2.6)) ** 0.5
        return 0.5 * x * (0.93 + 0.07 * y * y), 0.46 * y * (0.93 + 0.07 * x * x), face * plump
    return parametric(seam_to_seam, width_segments=160, height_segments=80, position=(0, 0.46 * cos(lean) + 0.06, -0.38),
                      rotation=(-lean, 0, 0), material=made)


def bar(made: Material, tall: float = 1.42, half: float = 0.118):
    """A square bar with its edges eased, turned once round its own length between a fifth and three fifths of the way up."""
    def twisted(u, v):
        up, around = tall * (1 - v), tau * (u - 0.5)
        end = min(1, max(0, (tall - up) / 0.03))
        square = (abs(cos(around)) ** 8 + abs(sin(around)) ** 8) ** (-1 / 8)
        out = half * square * (0.75 + 0.25 * (1 - (1 - end) ** 2) ** 0.5) * (v > 0)
        part = min(1, max(0, (up - 0.2) / 0.62))
        around += 0.55 + tau * 0.75 * part * part * (3 - 2 * part)
        return out * sin(around), up, out * cos(around)
    return parametric(twisted, width_segments=128, height_segments=240, material=made)


def ball(made: Material):
    return model(solids.superellipsoid((0.45, 0.45, 0.45), 2, width_segments=128, height_segments=96), position=(0, 0.45, 0),
                 material=made)


class Body(NamedTuple):
    name: str
    form: Callable
    call: Callable[[], Material]


BACK = [
    Body("Crackled celadon", bottle, lambda: material(
        color_texture=worn(mixed("#9a6a4a", mixed(GLAZE, "#5b4a34", CRAZE), DIPPED)), roughness=0.5, clearcoat_texture=worn(DIPPED),
        clearcoat_roughness=0.04, clearcoat_normal_texture=worn(normal(CRAZE, depth=-1.2)))),
    Body("Lacquer, gold laid on", caddy, lambda: material(
        color_texture=worn(mixed("#0b0809", "#e2ad4e", GRASSES)), metallic_texture=worn(GRASSES),
        roughness_texture=worn(mixed(0.5, 0.28, GRASSES)), normal_texture=worn(normal(GRASSES.blurred(1), depth=3)),
        clearcoat_texture=worn(mixed(1, 0, GRASSES)), clearcoat_roughness=0.02)),
    Body("Bronze under verdigris", beaker, lambda: over(
        material(color_texture=worn(mixed("#b98a58", "#3a2a20", TARNISH)), metallic=1, roughness_texture=worn(mixed(0.22, 0.55, TARNISH)),
                 normal_texture=worn(normal(PITS, depth=6))),
        material(color_texture=worn(SALT), roughness=0.93, normal_texture=worn(normal(SALT, depth=3))), CRUST, raised=5)),
    Body("Iron from the forge", bar, lambda: material(
        color_texture=worn(mixed("#17181a", "#4a4540", SCALE)), metallic=0.6, roughness=0.7, normal_texture=worn(normal(SCALE, depth=7)),
        emissive_texture=worn(EMBERS), emissive_strength=1.1 / UNIT)),
    Body("Heat-blued steel", spire, lambda: material(
        "#a39c97", metallic=1, roughness=0.24, iridescence=0.75, iridescence_ior=1.9, iridescence_thickness=175,
        iridescence_thickness_texture=worn(HEAT))),
]
FRONT = [
    Body("Hammered copper", bowl, lambda: material(
        color_texture=worn(mixed("#f4b48e", "#7c3420", STAIN)), metallic=1, roughness_texture=worn(mixed(0.16, 0.5, STAIN)),
        normal_texture=worn(normal(FACETS, depth=9)))),
    Body("Turned aluminium", knob, lambda: material(
        "#cfd2d6", metallic=1, roughness_texture=worn(GROOVES), anisotropy=0.85, normal_texture=worn(normal(KNURL, depth=5)))),
    Body("Polished steel", ring, lambda: material("#eef0f2", metallic=1, roughness_texture=worn(SMEARS))),
    Body("Blasted glass", tumbler, lambda: material(
        transmission=1, thickness=0.2, attenuation_color="#58ad8c", attenuation_distance=0.8,
        roughness_texture=worn(mixed(0.02, 0.4, STRUCK)), normal_texture=worn(normal(FLUTES, depth=5).blurred(1.5)))),
    Body("Cut velvet", cushion, lambda: material(
        color_texture=worn(mixed("#d8b878", NAP, PILE)), metallic_texture=worn(mixed(0.9, 0, PILE)),
        roughness_texture=worn(mixed(TWILL, 1, PILE)), normal_texture=worn(normal(PILE.blurred(1.5), depth=3.5)),
        sheen_color_texture=worn(mixed("black", "#ff9fb4", PILE)), sheen_roughness=0.35)),
]


# The table.

def sweep(u, v):
    """One sheet of paper that comes down the wall and curves out over the table, seen from its front."""
    across, along, bend = 18 * (u - 0.5), 9 - 14 * v, 2.2
    if along < 0:
        return across, 0, -1 - along
    around = min(pi / 2, along / bend)
    return across, bend * (1 - cos(around)) + max(0, along - bend * pi / 2), -1 - bend * sin(around)


def paper(**said):
    return parametric(sweep, width_segments=2, height_segments=140, material=material(PAPER, roughness=0.62), **said)


def bars(count: int = 12) -> Graphics:
    """A card of black bars, one of them red, for glass to bend."""
    pen = Graphics(30 * count, 200)
    pen.clear("#e9e6df")
    pen.no_stroke()
    for bar in range(count):
        pen.fill("#e4002b" if bar == count // 2 else "#161616")
        pen.rect(30 * bar + 8, 0, 14, 200)
    return pen


def places(bodies: list, shift: float) -> list[float]:
    """How far across each body of a row stands."""
    return [PITCH * (at - (len(bodies) - 1) / 2) + shift for at in range(len(bodies))]


def stood(bodies: list[Body], shift: float, y: float, z: float):
    return [group(body.form(body.call()), position=(x, y, z)) for body, x in zip(bodies, places(bodies, shift))]


def lit(*things, turn=0, panels=PANELS, lamps=lamp, surroundings=studio, **said):
    """Things on the paper in the studio: of one list of panels come its lamps and its panorama, turned by one angle."""
    if surroundings:
        said["environment"] = environment(texture(surroundings(panels), 2048, 1024), intensity=PEAK, diffuse=SCATTERED, rotation=turn)
    else:
        said["ambient_intensity"] = 0
    return scene(*things, paper(), group(*(lamps(each) for each in panels.values() if lamps), rotation=(0, turn, 0)),
                 **{"exposure": UNIT * EXPOSURE, "tonemap": "neutral", "background": "#55534f"} | said)


def lab(back=BACK, front=FRONT, **said):
    """The whole table, and its ten bodies: two rows, a step, a card behind the glass and a light on the wall, which stands still."""
    rows = stood(back, -SHIFT, STEP, -0.85), stood(front, SHIFT, 0, 0.72)
    wall_light = spot_light((1, 3.6, 0.6), (0.5, 1.3, -3.2), intensity=lumens(1.3, 4.4), inner_cone_angle="4deg", outer_cone_angle="36deg")
    card = model(solids.extrude(shapes.xywh(-0.5, -0.3, 1, 0.6), 0.012), position=(1.44, 0.285, 0.08), rotation=(-0.35, 0, 0),
                 material=material(color_texture=bars(), roughness=0.9))
    return lit(*rows[0], *rows[1], card, wall_light,
               cuboid(6.6, STEP, 1.3, radius=0.03, position=(0, STEP / 2, -0.8), material=material(PAPER, roughness=0.62)),
               camera(**EYE), **said), rows


# What is said of it.

def taken_apart(node: Node) -> list[Node]:
    """A drawing and every drawing it is made of."""
    inside = [*getattr(node, "inputs", ()), *(each.node for each in getattr(node, "layers", ()))]
    if hasattr(node, "input"):
        inside.append(node.input)
    return [node, *(deeper for each in inside for deeper in taken_apart(each))]


def named_in(call: Callable) -> dict[str, Node]:
    """The drawings that a call names."""
    named = ((name, globals().get(name)) for name in call.__code__.co_names)
    return {name: drawing for name, drawing in named if isinstance(drawing, Node)}


MAPS = [each.name.removesuffix("_texture") for each in fields(Material) if each.name.endswith("_texture")]
COUNTED = {"emissive_strength", "thickness", "attenuation_distance", "iridescence_ior", "iridescence_thickness"}    # no share of a whole


def tile(show, word: str, *said: str):
    return box(canvas(show, height=44) if callable(show) else show, text(word, *said, classes="tiny"), gap=4)


def facing_you(drawing):
    """The middle of a drawing, which is what a body shows of it from the front."""
    def show(pen: Graphics):
        wide, high = ROUND
        with pen.layer(clip=shapes.xywh(0, 0, pen.width, pen.height)):
            pen.translate(pen.width / 2, 0)
            pen.scale(pen.height / high)
            pen.image(drawing, -wide / 2, 0, wide, high)
    return show


def specimen(body: Body):
    """A body's name, its call, and a tile for each word its material says, over the drawings in that word.

    A drawing that reaches more than one word is in red wherever it is named, and has a tile of its own before the rest.
    """
    made, bare, drawings = body.call(), material(), named_in(body.call)
    worn_by = {word: taken_apart(made_of.source) for word in MAPS if (made_of := getattr(made, f"{word}_texture"))}
    reached = {name: sum(any(drawing is each for each in nodes) for nodes in worn_by.values()) for name, drawing in drawings.items()}
    shared = {name for name, words in reached.items() if words > 1}

    def spelled(name: str):
        return span(name, color=kit.PALETTE.warm, font_weight=700) if name in shared else name

    tiles = [tile(facing_you(drawings[name]), spelled(name), f"\nin {reached[name]} words") for name in drawings if name in shared]
    for word in dict.fromkeys(each.name.removesuffix("_texture") for each in fields(Material)):
        plain, value = word.replace("_", " "), getattr(made, word, None)
        if word in worn_by:
            inside = [name for name, drawing in drawings.items() if any(drawing is each for each in worn_by[word])]
            tiles.append(tile(facing_you(getattr(made, f"{word}_texture").source), plain,
                              *(part for name in inside for part in ("\n", spelled(name)))))
        elif value != getattr(bare, word, None):
            amount = isinstance(value, (int, float))
            show = box(text(f"{value:.3g}", classes="amount"), classes="said") if amount and word in COUNTED else \
                box(height=44, background=grey(value) if amount else value)
            tiles.append(tile(show, plain, "\n", f"{value:.3g}" if amount else value))
    # A break may fall after a bracket, where the zero-width space is, so that no name or number is cut in two.
    return kit.figure(
        box(*tiles, classes="tiles"),
        kit.listing(kit.source(body.call).replace("(", "(\u200b"), marked=sorted(shared), white_space="pre-wrap", font_size=9.5,
                    line_height=1.35, padding=0, background="transparent"),
        label=body.name)


# One word at a time.

class Dial(NamedTuple):
    word: str
    values: tuple
    call: Callable[..., Material]
    said: str
    unit: str = ""


DIALS = [
    Dial("roughness", (0, 0.1, 0.2, 0.35, 0.5, 0.75, 1), lambda value: material("#d4d6dc", metallic=1, roughness=value),
         "A panel is seen, then where it stands, then that there is light."),
    Dial("metallic", (0, 0.15, 0.3, 0.5, 0.7, 0.85, 1), lambda value: material("#c98a4b", metallic=value, roughness=0.18),
         "What it mirrors takes its own colour, and it scatters none."),
    Dial("clearcoat", (0, 0.1, 0.25, 0.4, 0.6, 0.8, 1),
         lambda value: material("#9e2f28", roughness=0.7, clearcoat=value, clearcoat_roughness=0.03),
         "A second surface over a dull one, which stays as dull."),
    Dial("anisotropy", (0, 0.2, 0.4, 0.6, 0.75, 0.85, 0.95), lambda value: material("#cfd2d6", metallic=1, roughness=0.3, anisotropy=value),
         "Brushed round, so the studio is drawn out up and down, though the lamps' own marks are not."),
    Dial("depth", (-14, -8, -3, 0, 3, 8, 14),
         lambda value: material("#d6d3cc", roughness=0.3, normal_texture=worn(normal(FACETS, depth=value))),
         "How far white stands over black, in units of the drawing. Under 0 each hollow is a boss."),
    Dial("sheen_roughness", (0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1),
         lambda value: material("#4c0f22", roughness=1, sheen_color="#ff9fb4", sheen_roughness=value),
         "The light of fibres, at the rim first and then all over."),
    Dial("iridescence_thickness", (60, 100, 140, 180, 240, 320, 420),
         lambda value: material("#a39c97", metallic=1, roughness=0.2, iridescence=0.9, iridescence_ior=1.9, iridescence_thickness=value),
         "Straw, then blue, then pale and gold, and round again.", " nm"),
    Dial("transmission", (0, 0.2, 0.4, 0.6, 0.8, 0.9, 1),
         lambda value: material("#dff0ea", roughness=0.03, transmission=value, thickness=0.5),
         "Paint thins into glass, before the card of bars."),
]
NEAR = 0.4                                      # how large a row of balls stands, so that every panel is far from all of it


def turned_up(dial: Dial):
    """A row of balls that are told one word more and more strongly, over what each is told."""
    across = [1.13 * (at - (len(dial.values) - 1) / 2) for at in range(len(dial.values))]
    behind = [model(solids.extrude(shapes.xywh(-4.2, -0.62, 8.4, 0.62), 0.01), position=(0, 0, -0.75),
                    material=material(color_texture=bars(28), roughness=0.9))] if dial.word == "transmission" else []
    show = lit(group(*behind, *(group(ball(dial.call(value)), position=(x, 0, 0)) for value, x in zip(dial.values, across)), scale=NEAR),
               camera((0, 0.62, 9), (0, 0.17, 0), fov="3.55deg"), height=118)
    readings = row(*(text(f"{value:g}{dial.unit}", classes="reading") for value in dial.values))
    return kit.figure(show, readings, label=dial.word.replace("_", " "), code=kit.source(dial.call), caption=dial.said)


BUILT = (("The form", "material()", "White, and half as rough as can be.", ()),
         ("Colour", "color", "Paint: a picture of bronze on a pot.", ("color",)),
         ("Metal", "metallic", "Where there is no crust it mirrors.", ("metallic",)),
         ("Roughness", "roughness", "Bare metal is keen, the crust is dead.", ("roughness",)),
         ("Relief", "normal", "The crust stands over pitted metal.", ("normal",)))


def built_up(body: Body):
    """One body told its words one after another, each time with those before."""
    told = {}
    for label, code, said, words in BUILT:
        made = body.call()
        for word in words:
            told |= {word: getattr(made, word), f"{word}_texture": getattr(made, f"{word}_texture")} if hasattr(made, word) else \
                {f"{word}_texture": getattr(made, f"{word}_texture")}
        yield kit.figure(alone(body.form(material(**told))), label=label, code=code, caption=said)
    yield kit.figure(alone(body.form(body.call()), lamps=bare, surroundings=soft), label="No size, no edge",
                     code="lamps=bare, surroundings=soft", caption="All told, in light from points and a sky of soft bands.")


def alone(body, **said):
    return lit(body, camera((0, 1.25, 6), (0, 0.51, 0), fov="12.4deg"), height=236, **said)


# Other tables.

def painted(body: Body) -> Body:
    """A body that is told its colour and nothing else."""
    def call():
        made = body.call()
        return material(made.color, color_texture=made.color_texture)
    return body._replace(call=call)


def studio_of(pen: Graphics, drawn: Node, turned: float, view: list):
    """The panorama as it stands now, its panels by name, and in red the part that the large picture shows."""
    wide, high = pen.width, pen.width / 2
    with pen.layer(clip=shapes.xywh(0, 0, wide, high)):
        for start in (-1, 0):
            pen.image(drawn, round(wide * (start + (-turned / 360) % 1)), 0, wide, high)
    pen.no_fill()
    pen.stroke(kit.PALETTE.warm)
    pen.stroke_width(1.5)
    pen.polygon([(wide * x, high * y) for x, y in view])
    pen.no_stroke()
    pen.text_style(font_family=kit.SANS, font_size=11.5, font_weight=700)
    pen.fill("white")
    pen.text_align("center")
    for name, panel in PANELS.items():
        x, y = on_panorama(toward(panel._replace(around=panel.around + turned)))
        low = y + (atan(panel.height / 2 / panel.away) / pi)
        pen.text(name, min(max(wide * x, 20), wide - 20), high * low + 15)
    pen.text_style(font_family=kit.SANS, font_size=11, font_weight=400)
    pen.fill(kit.PALETTE.ash)
    for share, side, aligned in ((0, "behind you", "left"), (0.25, "left", "center"), (0.5, "ahead", "center"),
                                 (0.75, "right", "center"), (1, "behind you", "right")):
        pen.text_align(aligned)
        pen.text(side, wide * share, high + 17)


def round_the_picture(steps: int = 12):
    """Points along the edge of the large picture, once round it."""
    corners = (0, 0), (WIDE, 0), (WIDE, HIGH), (0, HIGH), (0, 0)
    return [(x + (to_x - x) * at / steps, y + (to_y - y) * at / steps)
            for (x, y), (to_x, to_y) in zip(corners, corners[1:]) for at in range(steps)]


@sketch(size=(1440, 4016), capture_at=1.5, pixel_ratio=2)
def surface_lab():
    time = use_time()
    turned = computed(lambda: SWING * sin(tau * time() / LOOP))
    space, rows = lab(turn=computed(lambda: radians(turned())), samples=16, position="absolute", inset=0)
    drawn, view = studio(PANELS), signal([])
    names = [(text(body.name, classes="name"), stands, standing is rows[0])
             for bodies, standing in zip((BACK, FRONT), rows) for body, stands in zip(bodies, standing)]

    @use_frame
    def follow(frame: Frame):
        for name, stands, over_it in names:
            around = stands.bounds
            x, y = space.to_local(*space.project((around.center[0], around.max[1] if over_it else 0, around.center[2]))[:2])
            name.translate_x, name.translate_y = x - 80, y - 30 if over_it else 566
        view.set([on_panorama(space.ray(*space.to_global(x, y)).direction) for x, y in round_the_picture()])

    def changed(label: str, code: str, caption: str, **words):
        return kit.figure(lab(height=208, **words)[0], label=label, code=code, caption=caption)

    bronze = next(body for body in BACK if body.form is beaker)
    return kit.stage(
        box(space, *(name for name, *_ in names), position="relative", width=WIDE, height=HIGH, flex_shrink=0, overflow="hidden",
            color=kit.DARK.foreground),
        kit.section("What each is told", *(kit.comparison(map(specimen, bodies)) for bodies in (BACK, FRONT)),
                    note="A tile for each word: flat, it is a number or a colour, and any other is a drawing. "
                         "In red, the drawings that reach more than one word, and how many."),
        kit.section(f"{bronze.name}, a word at a time", kit.comparison(built_up(bronze)),
                    note="Each has the words before it too. All four are told of one crust, so it reads as one thing."),
        kit.section("One dial at a time", kit.comparison(map(turned_up, DIALS), columns=2),
                    note="A ball for each value, in the same studio, and nothing else changed."),
        kit.section("One thing changed", kit.comparison(
            changed("No lamps", "lamps=None", "The panels are mirrored still, and light little. No shadow is left.", lamps=None),
            changed("Nothing round it", "surroundings=None", "The lamps are mirrored, and between them is black.", surroundings=None),
            changed("No size, no edge", "lamps=bare, surroundings=soft", "The same light from the same sides. Metal goes flat.",
                    lamps=bare, surroundings=soft),
            changed("Told the colour alone", "material(made.color, color_texture=made.color_texture)",
                    "The same drawings of the same things, on one plastic.", back=[*map(painted, BACK)], front=[*map(painted, FRONT)]),
            changed("Every form a ball", "body._replace(form=ball)", "Each material as it was. A drawing made for a foot or a lip has none.",
                    back=[body._replace(form=ball) for body in BACK], front=[body._replace(form=ball) for body in FRONT]),
            changed("Another studio", "panels=DUSK", "A window and a lantern. Lamps and panorama are of the one list.", panels=DUSK),
            columns=3), note="The same table, made again by the same call."),
        kit.columns(
            kit.section("The studio, unrolled", canvas(lambda pen: studio_of(pen, drawn, turned(), view()), height=466),
                        note="What surrounds the table, all of it, as every smooth body sees it. In red, what is seen above."),
            kit.section("The turn", kit.numeral(
                computed(lambda: f"{turned():.0f}"), "°",
                caption=f"The studio swings {SWING}° to each side in {LOOP} seconds, its lamps and its panorama by one angle, so a "
                        "highlight and what is mirrored stay one thing. Nothing on the table moves."),
                kit.table([(name, f"{panel.around}°", f"{panel.up}°", f"{panel.width:g} × {panel.height:g}", f"{panel.lux:g}")
                           for name, panel in PANELS.items()], heads=("Panel", "Round", "Up", "Size", "Lux")),
                text("Round and up from the camera, seen from the table, and the light that reaches its middle. "
                     "Of each row come a lamp and a shape in the panorama. One light more, on the wall, stands still and has no shape there.",
                     classes="caption")),
            spans=(8, 4),
        ),
        title="Surface lab",
        subtitle="There is one kind of surface here. What it is depends on what it is told, and on what there is for it to mirror.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".name", position="absolute", left=0, top=0, width=160, text_align="center", font_size=12.5, font_weight=700),
            rule(".tiles", display="grid", grid_template_columns="repeat(4, 1fr)", gap=(8, 6)),
            rule(".tiny", font_size=9, line_height=1.25, color=kit.PALETTE.ash),
            rule(".said", height=44, background=kit.PALETTE.cell, align_items="center", justify_content="center"),
            rule(".amount", font_size=15, font_weight=700),
            rule(".reading", flex="1 1 0", text_align="center", font_size=11, font_variant_numeric="tabular-nums"),
        ],
    )
