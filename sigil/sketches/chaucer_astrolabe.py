"""An English astrolabe of the kind Chaucer describes, lying on an open book about it.

Two materials, and neither imitates the other. The instrument is latten, the
medieval brass, of another alloy in each part, cut with one graver and full of
dirt in its cuts. A flat part has one bright edge, toward the window, and what
is round has the window itself in it, the dark wall and the page beneath. The
book is vellum, ruled in lead and written with a broad pen, its initial
flourished in red and blue, and the writing on the other side of a leaf shows
through. One hand is on both, a textura whose letters are drawn in
`chaucer_astrolabe/cut_hand.py` and kept as a font beside it.

Every curve of the plate is a circle, and each is the sphere seen from the
south pole of the sky upon the plane of the equator: the tropics, the horizon
with the circles of altitude above it, the azimuths, and the ring of the
zodiac. The rete is built as those of the English astrolabes of the
fourteenth century are, a Y within the zodiac and a brace beneath it, in a
ring that a dragon ends. It is one sheet, sawn through: every beast grows out
of a ring or an arm, and a star is a sharp tip, of a flame, a beak, a beard, a
wing or the tongue of a hound.

It rests first where Chaucer's stood on the 12th of March 1391, the sun's
degree on the circle of 25 degrees and a half, the label over it, and a prick
of ink at both. Then a hand turns it through a day and rests again. The strip
of vellum tied to the figure on the right follows the sun, the note in the
margin is written anew at every hour, and the last column of the stars says
how high each stands. What is under the earth is written pale.

After the astrolabe dated 1326 in the British Museum, which has no letters on
its limb: these are the ones the Treatise gives.

EDIT THESE FIRST
  LATITUDE: the place the plate is cut for. Its circles, the hours and the heights all follow.
  REST, DAY: the seconds the instrument stands at Chaucer's moment, and those of the turn after it.
  SUN: the sun's degree of the zodiac, from the head of Aries.
  LATTEN: the brass of each part, as it is where nothing shines on it.
"""

import json
from functools import partial
from math import acos, asin, atan2, cos, floor, hypot, pi, radians, sin, tan, tau
from pathlib import Path as File

import numpy as np

from sigil import Gradient, Graphics, Path, motion, paths, shapes, sketch, use_time
from sigil.compositor import shader, stack
from sigil.elements import box, canvas, rule, text
from sigil.glyphs import Move
from sigil.signals import computed
from sigil.text import Flow, layout, register_font

LATITUDE = radians(51 + 50 / 60)
OBLIQUITY = radians(23 + 50 / 60)
SUN = radians(1)
ALTITUDE = radians(25.5)
REST, DAY = 5, 26
LATTEN = {"plate": "#7a5a26", "limb": "#ae9150", "rete": "#c9ab5e", "label": "#bba052"}

WIDTH, HEIGHT = 2400, 1600
GUTTER = WIDTH / 2
PIN = 606, 902                          # where the pin stands on the left page
R = 452                                 # the Tropic of Capricorn, which is the edge of the rete
WELL, LIMB = 466, 545                   # the inner edge of the limb, and its outer
DISC = 2 * LIMB + 40, 2 * LIMB + 40     # the room the instrument is drawn in, with the pin in its middle

VERMILION, AZURITE, WET, DRY = "#a23a2a", "#2c3f66", "#2c1e13", "#6b5439"
LEAD, PENCIL, PALE = "#8d877760", "#77726a", "#8a7a5c88"

DATA = File(__file__).with_suffix("")
SKY, WORDS, BEASTS = (json.loads((DATA / name).read_text(encoding="utf-8"))
                      for name in ("sky.json", "content.json", "beasts.json"))
for name in ("hand.ttf", "hand-pen.ttf", "hand-lead.ttf"):
    register_font(DATA / name, family="Astrolabe Textura")
GRAVER = dict(font_family="Astrolabe Textura", font_weight=400)
PEN = dict(font_family="Astrolabe Textura", font_weight=700)
POINT = dict(font_family="Astrolabe Textura", font_weight=300)


# The sphere upon the plate. A place is counted from the pin, across and down, and an angle clockwise from the right.

EQUATOR = tan((pi / 2 - OBLIQUITY) / 2) * R
ZODIAC = (R + EQUATOR**2 / R) / 2       # the radius of the ring of the zodiac, whose middle lies this far above the pin
ZODIAC_UP = ZODIAC - R
BAND, RIM = 0.10 * R, 0.042 * R


def polar(radius, angle, y=0.0):
    return radius * cos(angle), y + radius * sin(angle)


def seen(declination):
    """How far from the pin a declination lies."""
    return EQUATOR * tan((pi / 2 - declination) / 2)


def of_zodiac(longitude):
    """The right ascension and declination of a degree of the zodiac."""
    return atan2(cos(OBLIQUITY) * sin(longitude), cos(longitude)), asin(sin(OBLIQUITY) * sin(longitude))


def on_rete(ascension, declination):
    """A place of the sky on the rete, held with the head of Capricorn at the top."""
    return polar(seen(declination), pi - ascension)


def altitude(declination, hour):
    """How high a declination stands, so far past the meridian."""
    return asin(sin(LATITUDE) * sin(declination) + cos(LATITUDE) * cos(declination) * cos(hour))


def almucantar(height):
    """The circle of one altitude, as x, y and a radius."""
    share = EQUATOR / (sin(LATITUDE) + sin(height))
    return 0, -share * cos(LATITUDE), share * cos(height)


def azimuth(turn):
    """The circle through the zenith that stands so far from east and west."""
    return EQUATOR * tan(turn) / cos(LATITUDE), EQUATOR * tan(LATITUDE), EQUATOR / (cos(LATITUDE) * cos(turn))


def unequal_hour(count):
    """The line of an hour of the night: a circle through the twelfths of the two tropics and of the equator."""
    def division(declination):
        setting = acos(-tan(LATITUDE) * tan(declination))
        return complex(*polar(seen(declination), setting + count * (tau - 2 * setting) / 12 - pi / 2))

    a, b, c = (division(declination) for declination in (OBLIQUITY, 0, -OBLIQUITY))
    way = (c - a) / (b - a)
    if abs(way.imag) < 1e-6:
        return Path.line(a.real, a.imag, c.real, c.imag)
    middle = a + (b - a) * (way - abs(way)**2) / (2j * way.imag)
    return Path.circle(middle.real, middle.imag, abs(a - middle))


SUN_ASCENSION, SUN_DECLINATION = of_zodiac(SUN)
CHAUCER = -acos((sin(ALTITUDE) - sin(LATITUDE) * sin(SUN_DECLINATION)) / (cos(LATITUDE) * cos(SUN_DECLINATION)))
STARS = [on_rete(radians(star["ra"]), radians(star["dec"])) for star in SKY["stars"]]


# Latten. One window stands to the north, at the upper left, whatever turns beneath it.

METAL = """
const light = vec2<f32>(-0.62, -0.785);

// Where in the drawing of the part a place on the page falls, counted from the pin.
fn turned(p: vec2<f32>) -> vec2<f32> {
    let c = cos(params.turn);
    let s = sin(params.turn);
    return vec2<f32>(c * p.x + s * p.y, c * p.y - s * p.x);
}
fn at(p: vec2<f32>) -> vec2<f32> { return (turned(p) + params.pin) * frame.pixel_ratio / frame.resolution; }
fn height(p: vec2<f32>) -> f32 { return sample(input2, at(p)).b * params.relief; }
fn within(value: f32, half_width: f32, soft: f32) -> f32 { return 1.0 - smoothstep(half_width - soft, half_width + soft, abs(value)); }

// What a flat face gives back of the room: the window, whose bars the abrasive has blurred; then the dark of the wall
// beyond it; and at the far side the warmth of the page.
fn window(p: vec2<f32>) -> f32 {
    let q = vec2<f32>(0.94 * p.x + 0.34 * p.y, -0.20 * p.x + 0.98 * p.y) - vec2<f32>(-235.0, -190.0);
    let panes = within(q.x, 175.0, 60.0) * within(q.y, 285.0, 70.0);
    return panes * (1.0 - 0.55 * within(q.x, 12.0, 26.0)) * (1.0 - 0.4 * within(q.y + 70.0, 8.0, 26.0));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio - params.pin;
    let place = at(p);
    let sheet = sample(input0, place).a;
    let shadow = sample(input3, at(p - vec2<f32>(0.62, 0.785) * params.lift)).a * params.shadow * (1.0 - sheet);
    if (sheet < 0.004) { return vec4<f32>(0.055, 0.032, 0.008, 1.0) * shadow; }

    let x = vec2<f32>(0.8, 0.0);
    let y = vec2<f32>(0.0, 0.8);
    let fall = -vec2<f32>(height(p + x) - height(p - x), height(p + y) - height(p - y));
    let facing = dot(fall, light) / sqrt(1.0 + 0.45 * dot(fall, fall));

    // The two walls of a cut across the light catch it, and those of a cut along the light do not.
    let cut = sample(input1, place).a;
    let grime = sample(input5, place).a * params.dirt;
    let beside = sample(input1, at(p + light * 1.9)).a + sample(input1, at(p - light * 1.9)).a;
    let across = clamp(1.15 * cut - 0.62 * beside, 0.0, 1.0);

    let wear = sample(input4, fract(place + params.shift)).rg;
    let reflected = p + params.lift * 5.0;
    let toward = dot(reflected, light);
    let from_pin = length(turned(p));

    var color = params.metal.rgb * (0.98 + toward * params.falloff);
    color *= mix(vec3<f32>(1.0), vec3<f32>(1.05, 0.95, 0.80), smoothstep(-60.0, -480.0, toward));
    color *= 1.0 - 0.17 * within(toward + 215.0, 50.0, 120.0);
    color += vec3<f32>(0.060, 0.040, 0.012) * smoothstep(-360.0, -520.0, toward);
    color += vec3<f32>(0.98, 0.96, 0.82) * window(reflected) * params.polish;
    color = mix(color, vec3<f32>(0.97, 0.90, 0.70), 0.75 * smoothstep(0.80, 1.20, color.r));                 // no brighter than the sky
    color += vec3<f32>(1.0, 0.95, 0.74) * wear.r * (0.20 + 0.22 * window(p)) * params.worn;
    color = mix(color, vec3<f32>(0.20, 0.105, 0.012), wear.g * 0.78 * params.worn);
    // Where no hand comes to rub it, under the edge of the limb, the brass has gone brown.
    color = mix(color, color * vec3<f32>(0.62, 0.52, 0.42), params.sheltered * smoothstep(410.0, 468.0, from_pin));
    color *= 1.0 - 0.27 * min(grime * 1.4, 1.0);
    color *= 1.0 + clamp(facing, -1.0, 1.0) * select(0.80, 0.62, facing > 0.0);
    color += vec3<f32>(1.0, 0.97, 0.84) * pow(clamp(facing, 0.0, 1.0), 2.5) * 0.6;

    // The sheet is cut square: the edge toward the window is a bright line, and any other only an edge.
    let edge_lit = sheet - sample(input0, at(p + light * 1.5)).a;
    let edge_dark = sheet - sample(input0, at(p - light * 1.3)).a;
    color += vec3<f32>(1.0, 0.95, 0.76) * clamp(edge_lit, 0.0, 1.0) * 0.52;
    color *= 1.0 - 0.45 * clamp(edge_dark, 0.0, 1.0);

    let walls = mix(vec3<f32>(0.145, 0.070, 0.015), vec3<f32>(0.86, 0.80, 0.62), across * (1.0 - params.dirt));
    color = mix(color, walls, min(cut * 1.05, 0.94));
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0) * sheet + vec4<f32>(0.055, 0.032, 0.008, 1.0) * shadow;
}
"""

# What is round and polished gives back the room it lies in: a window toward the north, the dark wall, the page beneath.
ROUND = """
const light = vec2<f32>(-0.62, -0.785);
const ball = vec3<f32>(0.0, 4.0, 43.0);
const hoop = vec4<f32>(70.0, -62.0, 88.0, 8.5);

fn soft(value: f32, half_width: f32, blur: f32) -> f32 { return 1.0 - smoothstep(half_width - blur, half_width + blur, abs(value)); }

// The crosspiece, like the head of an axe: its half breadth down from the horns to the waist, and its hollow top.
fn breadth(y: f32) -> f32 {
    let spread = smoothstep(-44.0, -82.0, y);
    return 21.5 + 5.5 * smoothstep(-44.0, -18.0, y) + 27.0 * spread * spread - 3.0 * smoothstep(-88.0, -108.0, y);
}
fn top(x: f32) -> f32 { return -98.0 - 13.0 * smoothstep(8.0, 40.0, abs(x)) + 9.0 * smoothstep(42.0, 52.0, abs(x)); }
fn axe_edge(p: vec2<f32>) -> f32 {
    let slope = breadth(p.y + 0.5) - breadth(p.y - 0.5);
    return min(min((breadth(p.y) - abs(p.x)) / sqrt(1.0 + slope * slope), 0.92 * (p.y - top(p.x))), -8.0 - p.y);
}
fn axe_height(p: vec2<f32>) -> f32 {
    let across = clamp(abs(p.x) / breadth(p.y), 0.0, 1.0);
    let over = 1.0 - clamp((p.y - top(p.x)) / 19.0, 0.0, 1.0);
    let hollow = 0.30 * exp(-pow((p.y + 60.0) / 17.0, 2.0));
    return 27.0 * sqrt(max(1.0 - pow(across, 2.4), 0.0)) * (1.0 - hollow - 0.55 * over * over * over);
}
fn edge(p: vec2<f32>) -> f32 {
    let ring = hoop.w - abs(length(p - hoop.xy) - hoop.z);
    return mix(max(ball.z - length(p - ball.xy), axe_edge(p)), ring, params.ring);
}

fn room(way: vec3<f32>) -> vec3<f32> {
    let toward = dot(way.xy, light);
    let aside = (light.x * way.y - light.y * way.x) / max(toward, 0.05);
    let up = way.z / max(toward, 0.05);
    // Above is a dim ceiling, round it a wall that is darkest low down, and under that the page, which is lit.
    var seen = mix(vec3<f32>(0.13, 0.11, 0.085), vec3<f32>(0.78, 0.76, 0.68), smoothstep(-0.05, 1.05, way.z + 0.42 * toward));
    seen = mix(seen, vec3<f32>(0.96, 0.87, 0.70) * (0.62 + 0.28 * toward), smoothstep(0.10, -0.38, way.z));
    let pane = soft(aside, 0.62, 0.09) * soft(up - 0.98, 0.62, 0.09) * step(0.05, toward);
    let bars = 1.0 - 0.85 * max(soft(aside, 0.035, 0.05), soft(up - 0.88, 0.03, 0.05));
    return seen + vec3<f32>(2.5, 2.55, 2.5) * pane * bars + vec3<f32>(0.74, 0.74, 0.68) * exp(-1.5 * (aside * aside + (up - 0.98) * (up - 0.98))) * step(0.05, toward);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio - params.pin;
    let cover = smoothstep(-0.45, 0.45, edge(p));
    let shadow = smoothstep(-7.0, 5.0, edge(p - vec2<f32>(0.62, 0.785) * params.lift)) * 0.62 * (1.0 - cover);
    if (cover < 0.004) { return vec4<f32>(0.055, 0.032, 0.008, 1.0) * shadow; }

    var normal = vec3<f32>(0.0, 0.0, 1.0);
    var near = 1.0;
    let from_ball = (p - ball.xy) / ball.z;
    if (params.ring > 0.5) {
        let out = p - hoop.xy;
        let over = clamp((length(out) - hoop.z) / hoop.w, -0.995, 0.995);
        normal = vec3<f32>(normalize(out) * over, sqrt(1.0 - over * over));
        near = 1.0 - 0.7 * soft(dot(normalize(out), vec2<f32>(0.42, 0.907)) - 1.0, 0.00004, 0.00006);     // where its ends were joined
    } else if (length(from_ball) < 1.03) {
        let out = from_ball * min(1.0, 0.995 / length(from_ball));
        normal = vec3<f32>(out, sqrt(1.0 - dot(out, out)));
    } else {
        let step = 0.7;
        let across = axe_height(p + vec2<f32>(step, 0.0)) - axe_height(p - vec2<f32>(step, 0.0));
        let down = axe_height(p + vec2<f32>(0.0, step)) - axe_height(p - vec2<f32>(0.0, step));
        normal = normalize(vec3<f32>(-across, -down, 2.0 * step));
        near = smoothstep(1.0, 1.35, length(from_ball)) * 0.65 + 0.35;
    }
    let way = reflect(vec3<f32>(0.0, 0.0, -1.0), normal);
    let latten = vec3<f32>(0.80, 0.655, 0.375);
    var color = latten * room(way) * near;
    color += vec3<f32>(0.5, 0.46, 0.36) * pow(1.0 - normal.z, 4.0) * 0.35;                               // brass is paler seen aslant
    let wear = sample(input0, uv * 0.35 + 0.31).rg;
    color = mix(color, color * 0.72 + 0.05, wear.r * 0.5);
    color = mix(color, vec3<f32>(0.16, 0.09, 0.02), wear.g * 0.5);
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0) * cover + vec4<f32>(0.055, 0.032, 0.008, 1.0) * shadow;
}
"""


def drawn(draw, size, pin, blur=0.0):
    """A drawing made about the pin, as it is or out of focus."""
    pen = Graphics(*size)
    pen.translate(*pin)
    pen.no_stroke()
    pen.fill("black")
    with pen.layer(blur=blur):
        draw(pen)
    return pen


def wear():
    """What six hundred years leave on brass: the abrasive's hairlines, a few scratches, and pits in clusters."""
    chance = np.random.default_rng(1326)
    size = DISC[0]
    pen = Graphics(size, size)
    pen.clear("black")
    pen.no_fill()

    def scratches(count, length, headings, width, opacity):
        middle, half = chance.uniform(0, size, (count, 2)), chance.uniform(*length, count)[:, None] / 2
        heading = chance.choice(headings, count) + chance.normal(0, 0.14, count)
        along = np.stack([np.cos(heading), np.sin(heading)], axis=1) * half
        pen.stroke((1, 0, 0, opacity))
        pen.stroke_width(width)
        pen.lines(np.concatenate([middle - along, middle + along], axis=1), blend_mode="plus-lighter")

    scratches(3600, (20, 130), (-0.62, -0.55), 0.7, 0.15)
    scratches(170, (20, 160), (-0.5, 1.05), 0.7, 0.5)
    pen.no_stroke()
    with pen.layer(blend_mode="plus-lighter"):
        for middle in chance.uniform(0.12 * size, 0.88 * size, (11, 2)):
            count = chance.integers(26, 90)
            spots = middle + chance.normal(0, 1, (count, 2)) * chance.uniform(12, 46, 2)
            pen.instances(shapes.blob(int(count), amplitude=0.4), spots, scale=np.minimum(0.45 + chance.exponential(0.5, count), 3.2),
                          fill=np.tile((0, 1, 0, 0.85), (count, 1)))
    return pen


WEAR = wear()


def cast(sheet, cuts=None, size=DISC, middle=None, soft=4.0):
    """A part in the drawings its metal is made from: the shape, where it rises in blue; the cuts; and out of focus the
    shape, for how it rises and then for its shadow, and the cuts, for their dirt. Drawn once, however the part is turned."""
    draw = partial(drawn, size=size, pin=middle or (size[0] / 2, size[1] / 2))
    cuts = cuts or (lambda pen: None)
    return draw(sheet), draw(cuts), draw(sheet, blur=0.9), draw(sheet, blur=soft), WEAR, draw(cuts, blur=2.6)


def latten(alloy, part, size=DISC, *, turn=0.0, lift=0.0, shadow=0.0, relief=2.1, dirt=0.8, shift=(0.0, 0.0),
           polish=0.24, falloff=0.0005, worn=1.0, sheltered=0.0):
    """The metal of a part, turned so far and standing so high above what it shades."""
    return shader(METAL, *part, metal=LATTEN[alloy], pin=(size[0] / 2, size[1] / 2), turn=turn, lift=lift, shadow=shadow,
                  relief=relief, dirt=dirt, shift=shift, polish=polish, falloff=falloff, worn=worn, sheltered=sheltered)


# What a graver does. It has one weight, and rank is shown by kind.

LINE = 1.35


def engrave(pen, path, depth=0.85, width=LINE):
    with pen.state():
        pen.no_fill()
        pen.stroke((0, 0, 0, depth))
        pen.stroke_width(width)
        pen.path(path)


def prick(pen, places, radius=1.5):
    pen.instances(shapes.circle(radius=radius), np.array(places))


def letter(pen, words, radius, angle, size, *, y=0.0, outward=False, spacing=0.0, style=GRAVER):
    """Words round a middle, the middle of them at an angle, with their heads outward or in to the pin."""
    way = 1 if outward else -1
    arc = shapes.sector(start=angle - way * pi / 2, end=angle + way * pi / 2, inner_radius=1, radius=radius - way * 0.25 * size, y=y)
    pen.text_on_path(pen.text_layout(words, font_size=size, letter_spacing=spacing, **style), arc, "50%", text_anchor="middle")


def ladder(pen, count, inner, outer, start=-pi / 2, depth=0.85, width=LINE):
    engrave(pen, shapes.ticks(count, inner_radius=inner / outer, radius=outer, start=start), depth, width)


def circle(pen, radius, y=0.0, depth=0.85, width=LINE):
    engrave(pen, Path.circle(0, y, radius), depth, width)


# The fore side: the limb with its throne, and the plate for Oxford sunk in it.

THRONE = Path.from_svg("M -104 -528 C -112 -556, -96 -592, -62 -593 C -44 -593, -34 -606, -26 -618 L 26 -618 "
                       "C 34 -606, 44 -593, 62 -593 C 96 -592, 112 -556, 104 -528 Z")


def limb_sheet(pen):
    pen.path(paths.union(paths.subtract(shapes.circle(radius=LIMB), shapes.circle(radius=WELL)), THRONE))


def limb_cuts(pen):
    """From the plate outward: a degree each, fives and their numbers, then Chaucer's 23 letters and a small cross."""
    for radius in (WELL + 2.5, WELL + 13, WELL + 39, LIMB - 6):
        circle(pen, radius)
    ladder(pen, 360, WELL + 2.5, WELL + 13)
    ladder(pen, 72, WELL + 2.5, WELL + 40)
    prick(pen, [polar(LIMB - 6, (index + 0.5) * tau / 24) for index in range(24)], 2.2)
    for index in range(72):
        letter(pen, str(5 * index + 5), WELL + 26, radians(5 * index + 2.5) - pi / 2, 21, outward=True)
    for index, hour in enumerate(SKY["letters"]):
        letter(pen, hour, WELL + 56, radians(15 * index + 15) - pi / 2, 38, outward=True)
    for side in (-1, 1):
        lobe = Path.from_svg("M 98 -545 C 101 -566, 88 -584, 62 -585 C 50 -585, 44 -578, 41 -566 C 40 -556, 41 -550, 42 -547")
        engrave(pen, Path.polygon(np.array(lobe.points(0.2)) * (side, 1), closed=False))


def altitude_numbers():
    """Where the tens of altitude stand on the meridian: a number, a height across it, and its size."""
    for tens in range(10, 90, 10):
        _, y, radius = almucantar(radians(tens))
        for place in (y - radius, y + radius):
            if -R < place < R and (tens < 80 or place > y):
                yield tens, place, 40 - 0.25 * tens


def plate_cuts(pen):
    horizon, edge = Path.circle(*almucantar(0)), Path.circle(0, 0, WELL)
    tropic = paths.intersect(horizon, shapes.circle(radius=R))
    numbers = Path()
    for _, place, size in altitude_numbers():
        numbers = paths.union(numbers, Path.ellipse(0, place, 0.66 * size, 0.46 * size))
    engraved = paths.subtract(tropic, numbers)
    with pen.layer(clip=edge):
        with pen.layer(clip=paths.subtract(Path.circle(0, 0, R + 2), Path.circle(*almucantar(radians(-0.6))))):
            for count in range(1, 12):
                engrave(pen, unequal_hour(count))
            twilight = Path.circle(*almucantar(radians(-18)))
            engrave(pen, twilight, width=1.1)
            for along in np.arange(0, twilight.length(), 21):
                x, y, heading = twilight.point_at_length(along)
                engrave(pen, Path.polygon([(x + a * cos(heading) - b * sin(heading), y + a * sin(heading) + b * cos(heading))
                                           for a, b in ((-3.4, -3.6), (0.8, 0), (-3.4, 3.6))], closed=False), width=1.1)
        with pen.layer(clip=engraved):
            for degrees in range(2, 88, 2):
                engrave(pen, Path.circle(*almucantar(radians(degrees))), *((0.95, 1.8) if degrees % 10 == 0 else (0.8, 0.95)))
            # The azimuths stop short of the zenith, so that it is not clogged.
            with pen.layer(clip=paths.subtract(engraved, Path.circle(*almucantar(radians(76))))):
                for degrees in range(-75, 90, 15):
                    engrave(pen, Path.circle(*azimuth(radians(degrees))), 0.8, 0.95)
        engrave(pen, horizon, width=2)
        engrave(pen, Path.circle(*almucantar(radians(-0.55))))
        engrave(pen, Path.line(0, -WELL, 0, WELL))
        engrave(pen, Path.line(-WELL, 0, WELL, 0))
        for radius in (EQUATOR, EQUATOR**2 / R, R):
            circle(pen, radius)
    for tens, place, size in altitude_numbers():
        for figure, across in zip(str(tens), (-0.50, 0.06)):
            pen.text(figure, across * size, place + 0.27 * size, font_size=size, **GRAVER)
    setting = acos(tan(LATITUDE) * tan(OBLIQUITY))
    for count in range(12):
        letter(pen, str(count + 1), R - 58, setting + (count + 0.5) * (tau - 2 * setting) / 12 - pi / 2, 40, outward=True)


# The rete: a pierced sheet, held here with Capricorn at the top.


def curve(*points):
    """A line that bends through its points, given in shares of the radius."""
    points = np.array(points, float) * R
    held = np.concatenate([2 * points[:1] - points[1:2], points, 2 * points[-1:] - points[-2:-1]])
    t = np.linspace(0, 1, 14)[:, None]
    return np.concatenate([0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3)
                           for a, b, c, d in zip(held, held[1:], held[2:], held[3:])])


def strip(spine, *width):
    """A line given a breadth, one number or one for its start, its end and what is between."""
    along = np.gradient(spine, axis=0)
    along /= np.maximum(np.hypot(*along.T), 1e-6)[:, None]
    across = np.stack([-along[:, 1], along[:, 0]], axis=1)
    half = np.interp(np.linspace(0, 1, len(spine)), np.linspace(0, 1, len(width)), width)[:, None] / 2 if len(width) > 1 else width[0] / 2
    return Path.polygon(np.concatenate([spine + across * half, (spine - across * half)[::-1]]))


ARMS = [curve(*((side * x, y) for x, y in ((0.05, -0.08), (0.10, -0.22), (0.20, -0.39), (0.35, -0.52), (0.585, -0.60)))) for side in (-1, 1)]
BRACES = [curve(*((side * x, y) for x, y in ((0, 0.39), (0.018, 0.565), (0.12, 0.632), (0.25, 0.592), (0.42, 0.522), (0.56, 0.56), (0.70, 0.69))))
          for side in (-1, 1)]
STEM = curve((0, 0.08), (0, 0.24), (0, 0.38))
SERPENT = curve((0.60, 0.02), (0.53, 0.035), (0.475, -0.015), (0.505, -0.085), (0.515, -0.145), (0.47, -0.185))
OPENS, CLOSES = radians(-30), radians(219)          # the outer ring, from the dragon round the foot to the first pointer


def towards(root, tip, side=1):
    """What lays a drawing whose star is at the origin and whose foot is 44 below it between two places, or its mirror image."""
    root, tip = np.array(root), np.array(tip)
    way = (root - tip) / 44
    return lambda points: tip + side * points[:, :1] * np.array([way[1], -way[0]]) + points[:, 1:] * way


def grown(place, middle, base):
    """What lays a drawing whose star is at the origin on a ring, upright to one who has the pin above him."""
    angle, reach = atan2(place[1] - middle, place[0]), hypot(place[0], place[1] - middle)
    def laid(points):
        turn, radius = angle - points[:, 0] * R / 456 / base, reach + points[:, 1] * R / 456
        return np.stack([radius * np.cos(turn), middle + radius * np.sin(turn)], axis=1)
    return laid


def laid(path, place):
    return [Path.polygon(place(np.array(part.points(0.15))), closed=part.is_closed()) for part in Path.from_svg(path).subpaths()]


def flame(root, tip, foot):
    """The common pointer: a notched block, and a flame of two bends that stands on it and runs out to a hair."""
    root, tip = np.array(root), np.array(tip)
    run = tip - root
    length = hypot(*run)
    share = min(foot / length, 0.5)
    along = np.linspace(0, 1, 60)
    swing = 0.075 * length * np.sin(tau * np.clip((along - share) / (1 - share), 0, 1))
    spine = root + run * along[:, None] + np.array([-run[1], run[0]])[None] / length * swing[:, None]
    fire = strip(spine, 8.5, 8.5, 7, 6, 4.4, 3, 1.7, 0.35)
    if foot < 12:
        return [fire]
    ahead = run / length
    blocks = [strip(np.array([root + ahead * a, root + ahead * b]), wide) for a, b, wide in
              ((-6, 0.3 * foot, 15), (0.3 * foot, 0.72 * foot, 7), (0.72 * foot, foot + 2, 18))]
    return [fire, *blocks]


def placed_beasts():
    """Every star's own drawing: its shape as paths; of a beast, what is cut in it and what lays that in its place; and
    where it springs from the rest of the rete."""
    placed = []
    for star, place in zip(SKY["stars"], STARS):
        kind = star["shape"]
        root = np.array(star.get("root", (0, 0))) * R
        if kind == "duck":                              # a head, on a neck that grows out of the arm
            lay = towards(root, place, star.get("side", 1))
            arm = np.array(star["arm"]) * R
            throat = lay(np.array([(-20.5, 2), (-21, 20)]))
            run = arm - throat[1]                       # which bends as a swan's does
            bend = throat[1] + 0.52 * run + 0.17 * star.get("side", 1) * np.array([-run[1], run[0]])
            neck = strip(curve(*(np.array([*throat, bend, arm]) / R)), 13, 15, 14, 13.5, 15)
            placed.append(([*laid(BEASTS[kind]["outline"], lay), neck], BEASTS[kind], lay, [arm]))
        elif kind in ("hound", "bird", "man"):
            lay = grown(place, 0, R) if kind == "hound" else grown(place, ZODIAC_UP, ZODIAC - BAND)
            placed.append((laid(BEASTS[kind]["outline"], lay), BEASTS[kind], lay, lay(np.array(BEASTS[kind]["feet"], float))))
        elif kind == "flame":
            placed.append((flame(root, place, 0), None, None, [root]))
        elif kind == "tower":
            placed.append((flame(root, place, 42), None, None, []))
        elif kind == "serpent":
            placed.append(([strip(SERPENT, 0.05 * R, 0.045 * R, 0.04 * R), *flame(SERPENT[-1] - (0, 1), place, 0)], None, None, [SERPENT[4]]))
    dragon = grown(polar(R, OPENS), 0, R * R / 456)
    placed.append((laid(BEASTS["dragon"]["outline"], dragon), BEASTS["dragon"], dragon, dragon(np.array(BEASTS["dragon"]["feet"], float))))
    return placed


PLACED = placed_beasts()


def thinned(path, apart=1.2):
    """An outline with no two corners nearer than that, which is all a round corner needs."""
    kept = []
    for ring in path.subpaths():
        points = np.array(ring.points(0.15))
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
        points = points[np.unique(np.floor(run / apart), return_index=True)[1]]
        if len(points) > 5:
            kept.append(points)
    return Path.polygons(kept)


def pierced():
    """The whole rete as one outline. A saw leaves a round corner where one part springs from another, so that every
    root spreads a little: the outline is moved out and in again, and what that fills is kept about the roots."""
    ring = shapes.sector(start=OPENS, end=CLOSES, inner_radius=1 - RIM / R, radius=R)
    zodiac = shapes.sector(inner_radius=1 - BAND / ZODIAC, radius=ZODIAC, y=ZODIAC_UP)
    first = polar(R - RIM / 2, CLOSES)
    strut = flame(first, polar(ZODIAC - 6, atan2(first[1] - ZODIAC_UP, first[0]) + 0.05, ZODIAC_UP), 60)[1:]
    pointer = flame(first, polar(0.985 * R, CLOSES + 0.17), 0)
    spines = [strip(arm, 0.052 * R) for arm in ARMS] + [strip(arm, 0.052 * R, 0.052 * R, *[0.046 * R] * 6) for arm in BRACES]
    whole = paths.union(ring, zodiac, shapes.circle(radius=0.13 * R), strip(STEM, 0.056 * R), *strut, *pointer, *spines,
                        *(path for outline, *_ in PLACED for path in outline))
    ends = [arm[-1] for arm in ARMS + BRACES] + [arm[0] for arm in ARMS] + [(0, 0.38 * R), (0, 0.13 * R)]
    spread = []
    for x, y in [*ends, *(place for *_, places in PLACED for place in places)]:
        filled = paths.intersect(whole, Path.circle(x, y, 42))
        for distance in (7, -7):
            filled = paths.offset(thinned(filled), distance, linejoin="round")
        spread.append(paths.intersect(filled, Path.circle(x, y, 26)))
    return paths.union(whole, *spread)


RETE = pierced()


def rete_sheet(pen):
    pen.path(RETE)
    # What is modelled rises: the bevel of the zodiac falls to the plate, and the beasts are chased up from within.
    with pen.layer(blend_mode="source-atop"):
        pen.fill(Gradient.radial(0, ZODIAC_UP, ZODIAC, [("#0000ff", 1 - 0.36 * BAND / ZODIAC), ("#000000", 1)]))
        pen.path(shapes.sector(inner_radius=1 - 0.40 * BAND / ZODIAC, radius=ZODIAC, y=ZODIAC_UP))
        for _, drawing, lay, _ in PLACED:
            if drawing:
                with pen.layer(blur=1.7):
                    pen.fill("#0000d8")
                    for path in laid(drawing["raised"], lay):
                        pen.path(path)


def almury(pen):
    """The tooth on the head of Capricorn, a square peg that runs over the limb's degrees."""
    pen.path(Path.polygon([(-8, -R + 0.105 * R), (-6.2, -WELL + 1), (6.2, -WELL + 1), (8, -R + 0.105 * R)]))


def zodiac_turn(degrees):
    x, y = on_rete(*of_zodiac(radians(degrees)))
    return atan2(y - ZODIAC_UP, x)


def rete_cuts(pen):
    # The outer band counts the degrees of a sign by sixes, with a tick at every second one; the inner has its name.
    edge, inside = ZODIAC - 0.36 * BAND, ZODIAC - BAND + 2.5
    for radius in (edge, inside):
        circle(pen, radius, ZODIAC_UP)
    marks = Path()
    for degrees in range(0, 360, 2):
        reach = inside if degrees % 30 == 0 else edge if degrees % 6 == 0 else ZODIAC - 0.12 * BAND
        for start, radius in ((marks.move_to, ZODIAC + 1), (marks.line_to, reach)):
            start(*polar(radius, zodiac_turn(degrees), ZODIAC_UP))
    engrave(pen, marks)
    for degrees in range(6, 366, 6):
        letter(pen, str(degrees % 30 or 30), ZODIAC - 0.235 * BAND, zodiac_turn(degrees - 3), 11.5, y=ZODIAC_UP)
    for index, name in enumerate(SKY["signs"]):
        start, end = zodiac_turn(30 * index), zodiac_turn(30 * index + 30)
        letter(pen, name, ZODIAC - 0.66 * BAND, start - (start - end) % tau / 2, 29, y=ZODIAC_UP)
    for star in SKY["stars"]:
        if "written" in star:
            letter(pen, star["name"], R - RIM / 2, radians(star["written"]), 18.5)
    engrave(pen, shapes.sector(start=OPENS + 0.03, end=CLOSES, inner_radius=1, radius=R - 2.5))
    for spine, names in ((ARMS[0], ("Alradif",)), (ARMS[1], ("Alkaid", "Alpheta")), (BRACES[0][::-1], ("Alnath", "Alkab")),
                         (BRACES[1], ("Algomeisa", "K. alasad")), (SERPENT[::-1], ("Alramih",))):
        line = Path.polygon(spine, closed=False)
        for share, name in zip((0.5,) if len(names) == 1 else (0.36, 0.72), names):
            pen.text_on_path(pen.text_layout(name, font_size=18.5, **GRAVER), line, line.length() * share, text_anchor="middle",
                             baseline_shift=-4.6)
    circle(pen, 0.118 * R)
    for _, drawing, lay, _ in PLACED:
        if drawing:
            for path in laid(drawing["cuts"], lay):
                engrave(pen, path, 0.95, 1.5)
            for x, y, radius in drawing["eyes"]:
                ring = shapes.circle(radius=radius, x=x, y=y).points(0.1)
                engrave(pen, Path.polygon(lay(np.array(ring))), 0.95, 1.5)
            x, y, _ = drawing["eyes"][-1]
            prick(pen, lay(np.array([[x, y]])), 1.2)
    # A star that stands on the zodiac itself is cut in it.
    for star, place in zip(SKY["stars"], STARS):
        if star["shape"] == "cut":
            engrave(pen, flame(np.array(place) + (16, 22), place, 0)[0], width=1.1)
            prick(pen, [place], 1.8)
    engrave(pen, Path.line(0, -WELL + 3, 0, -R + 0.1 * R))


def label_sheet(pen):
    """The label: a broad strip whose edge that reads lies on the pin, a step out of the boss, an ogee at the end."""
    pen.path(paths.union(shapes.circle(radius=27), Path.from_svg(
        f"M 0 0 L {WELL + 36} 0 C {WELL + 30} -10, {WELL + 20} -9, {WELL + 15} -17 C {WELL + 11} -24, {WELL + 4} -26, {WELL - 6} -26 L 0 -26 Z")))
    pen.path(Path.polygon([(0, 0), (-64, 0), (-78, 12), (-64, 22), (0, 22)]))


def label_cuts(pen):
    for y in (-4, -22):
        engrave(pen, Path.line(30, y, WELL - 6, y))
    for declination in range(-20, 71, 10):
        radius = seen(radians(declination))
        if radius > 40:
            engrave(pen, Path.line(radius, 0, radius, -26 if declination == 0 else -10))
    for declination in range(-20, 51, 10):
        words = str(abs(declination))
        pen.text(words, seen(radians(declination)) - 0.33 * 15 * len(words) - 6, -11.5, font_size=17, **GRAVER)
    circle(pen, 23)


def pin_sheet(pen):
    """The pin, a flat disc, and the long wedge through it that is called the horse."""
    pen.path(paths.union(shapes.circle(radius=14), Path.polygon([(-37, 24), (-34, 27), (41, -22), (37, -31)])))


SHACKLE = 420, 420                      # the room of the shackle, whose ball is a little under its middle


def instrument(hour):
    """What stands still in one drawing, and what a hand turns in another over it."""
    corner = PIN[0] - DISC[0] / 2, PIN[1] - DISC[1] / 2
    tall = DISC[0], DISC[1] + 160
    hang = 0, SHACKLE[1] / 2 + 70
    head = PIN[0] - SHACKLE[0] / 2, PIN[1] - 628 - hang[1]
    plate = latten("plate", cast(lambda pen: pen.circle(0, 0, WELL + 4), plate_cuts), polish=0.17, falloff=0.00042, worn=0.5, sheltered=0.8)
    limb = latten("limb", cast(limb_sheet, limb_cuts, tall), tall, lift=5, shadow=0.75, falloff=0.0007)
    ring, shackle = (shader(ROUND, WEAR, pin=(SHACKLE[0] / 2, hang[1]), ring=part, lift=lift) for part, lift in ((1.0, 8.0), (0.0, 13.0)))
    pin = latten("label", cast(pin_sheet, soft=2.5), lift=4, shadow=0.7)
    rete, tooth, label = cast(rete_sheet, rete_cuts), cast(almury, soft=2), cast(label_sheet, label_cuts)

    def still(pen):
        # The skin under it is dark close to the metal, and less so further from the window.
        whole = paths.union(shapes.circle(radius=LIMB, x=PIN[0], y=PIN[1]), THRONE.transformed((1, 0, 0, 1, *PIN)))
        for x, y, blur, colour in ((26, 34, 46, "#2b210f70"), (5, 7, 9, "#1c1407b8")):
            with pen.layer(shadow=(x, y, blur, colour)):
                pen.fill("#5a4a20")
                pen.path(whole)
        pen.image(ring, *head, *SHACKLE)
        pen.image(plate, *corner, *DISC)
        pen.image(limb, corner[0], corner[1] - 80, *tall)
        pen.image(shackle, *head, *SHACKLE)

    def turning(pen):
        turn, aim = hour() + SUN_ASCENSION + pi / 2, hour() - pi / 2
        pen.image(latten("rete", rete, turn=turn, lift=11, shadow=0.75, falloff=0.0006, worn=0.75, shift=(0.33, 0.05)), *corner, *DISC)
        pen.image(latten("rete", tooth, turn=turn, lift=4, shadow=0.7), *corner, *DISC)
        pen.image(latten("label", label, turn=aim, lift=8, shadow=0.75, dirt=0.6, shift=(0.4, -0.2)), *corner, *DISC)
        pen.image(pin, *corner, *DISC)

    return still, turning


# The hand of the book, and the leaf it is written on.


def mixed(share, wet=WET, dry=DRY):
    """The ink of a pen that has written so much of what it holds."""
    ends = [np.array([int(colour[index:index + 2], 16) for index in (1, 3, 5)]) for colour in (wet, dry)]
    return "#{:02x}{:02x}{:02x}".format(*(ends[0] + (ends[1] - ends[0]) * share).round().astype(int))


def written(words, size, seed=0, **declared):
    """Words in ink, dipped anew every few of them, with the marks of the paragraphs in red and in blue by turns."""
    chance = np.random.default_rng(seed)
    spans, held, left, marks = [], 1, 0, 0
    start = 0
    for word in words.split(" "):
        if left <= 0:
            held = left = chance.integers(6, 13)
        end = start + len(word)
        colour = mixed(0.85 * (1 - left / held) ** 1.6)
        if word == "¶":
            colour, marks = (VERMILION, AZURITE)[marks % 2], marks + 1
        spans.append((start, end, dict(color=colour)))
        start, left = end + 1, left - 1
    return layout(words.replace("¶ ", "¶\u00a0"), font_size=size, spans=spans, **PEN, **declared)


PITCH, SMALL = 36, 30                   # from one ruled line to the next, and the size of the hand of the text
HEAD = 110                              # the first line that is written on
LEFT, RIGHT = (118, 1086), (1318, 2202) # the two uprights of each page's frame


def line(count):
    return HEAD + PITCH * count


INITIAL = Path.from_svg(
    "M 2 21 C 8 6, 30 0, 51 7 C 69 13, 86 11, 98 0 C 99 17, 86 29, 66 27 C 45 25, 22 15, 2 21 Z "
    "M 45 21 C 22 28, 6 45, 6 66 C 6 88, 25 102, 52 102 C 73 102, 90 92, 97 72 C 86 83, 74 87, 63 86 C 44 85, 35 74, 36 59 C 37 43, 43 31, 54 25 Z")


def hairline(x, y, heading, length, *bends):
    """A stroke drawn without lifting: it sets off at a heading, and turns by so much more in each part of its way."""
    along = np.linspace(0, 1, 90)
    turned = heading + np.interp(along, np.linspace(0, 1, len(bends) + 1), np.concatenate([[0], np.cumsum(bends)]))
    steps = np.stack([np.cos(turned), np.sin(turned)], axis=1) * length / 90
    return np.array([x, y]) + np.cumsum(steps, axis=0) - steps[0]


def flourishes():
    """The penwork that springs from the initial, as strokes, their ink, their breadth and when each is begun.

    A few stems lean down the margin and run out in long curls under the page. Along them the pen goes in loops that
    grow and shrink, a group in red and a group in blue, and lifts for three beads and a tendril between them.
    """
    chance = np.random.default_rng(23)
    strokes = []

    def stroke(points, ink=VERMILION, width=1.05, begins=0.0):
        strokes.append((points if isinstance(points, Path) else Path.polygon(points, closed=False), ink, width, begins))

    def bead(x, y, size, ink, begins):
        stroke(shapes.blob(int(chance.integers(99)), amplitude=0.12, radius=size, x=x, y=y), ink, 1.0, begins)

    def loops(stem, start, end, side, ink, widest, begins):
        """Loops along a stem, from one share of its way to another, the widest of them in the middle."""
        line = Path.polygon(stem, closed=False)
        length, at = line.length(), start
        run = []
        while at < end:
            swell = sin(pi * (at - start) / (end - start)) ** 0.8
            size = (0.30 + 0.70 * swell) * widest * chance.uniform(0.88, 1.1)
            x, y, heading = line.point_at_length(at * length)
            turn = np.linspace(0, tau, 19)
            reach = size * (0.5 - 0.5 * np.cos(turn))                               # a long loop out to the side and back,
            drift = size * (0.46 * turn / tau - 0.30 * np.sin(turn)) - 0.34 * reach     # leaning, and past its own beginning
            run.append(np.stack([x + drift * cos(heading) - side * reach * sin(heading),
                                 y + drift * sin(heading) + side * reach * cos(heading)], axis=1))
            at += 0.46 * size / length
        stroke(np.concatenate(run), ink, 1.0, begins)

    def through(*points, curl=()):
        """A long stroke through a few places, which ends as a hairline that turns into itself."""
        way = curve(*(np.array(points) / R))
        dx, dy = way[-1] - way[-2]
        return np.concatenate([way, hairline(*way[-1], atan2(dy, dx), *curl)[1:]]) if curl else way

    # Down the margin: three stems out of the corner of the initial, which part at the foot.
    down = [through((1310, 341), (1290, 450), (1279, 580), (1275, 720), (1279, 860), (1281, 1000), (1272, 1140), (1262, 1280), (1266, 1400),
                    (1300, 1490), (1378, 1534), (1490, 1536), (1610, 1514), (1720, 1512), curl=(210, 0.30, 0.45, 0.9, 3.0, 4.2)),
            through((1314, 341), (1294, 450), (1283, 580), (1279, 720), (1282, 860), (1283, 1000), (1271, 1140), (1256, 1270), (1246, 1390),
                    (1254, 1480), (1294, 1545), curl=(205, -0.45, -0.55, -0.9, -2.2, -4.0)),
            through((1311, 328), (1286, 450), (1275, 580), (1271, 720), (1275, 860), (1277, 1000), (1262, 1130), curl=(74, 0.3, 0.6, 1.3, 3.6))]
    for index, stem in enumerate(down):
        stroke(stem, VERMILION, 1.25 if index == 0 else 1.05, 0.05 * index)

    along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(down[0], axis=0).T))])

    def at(y):
        """Which corner of the first stem stands at a height of the page."""
        return int(np.argmax(down[0][:, 1] >= y))

    def share(y):
        return along[at(y)] / along[-1]

    for start, end, widest, ink in ((400, 520, 17, VERMILION), (572, 770, 24, AZURITE), (900, 1010, 16, VERMILION), (1052, 1232, 23, AZURITE),
                                    (1290, 1392, 15, VERMILION)):
        begins = 0.55 * (start - 350) / 1200
        loops(down[0], share(start), share(end), 1, ink, widest, begins)
        loops(down[0], share(start + 26), share(end - 30), -1, ink, 0.62 * widest, begins + 0.05)
        x, y = down[0][at(end + 14)]
        for dx, dy in ((-11, 0), (-18, 7), (-11, 14)):
            bead(x + dx, y + dy, 2.8, ink, begins + 0.2)
        bead(x + 9, y + 6, 2.4, ink, begins + 0.2)
    for y, heading, length, bends, ink in ((818, 2.35, 78, (-0.3, -0.3, 1.5, 4.0), VERMILION), (1256, 2.3, 60, (-0.3, 1.2, 3.8), AZURITE)):
        stroke(hairline(*down[0][at(y)], heading, length, *bends), ink, 1.0, 0.5)

    # Up the margin and over the head of the page.
    left, top = RIGHT[0] - 6, line(3) - 34
    up = [hairline(left + 1, top + 2, -1.74, 215, 0.10, 0.10, -0.2, -0.9, -4.2), hairline(left + 4, top + 2, -1.70, 330, 0.10, 0.15, 0.4, 1.0, 0.45, 0.2, 3.6)]
    for index, stem in enumerate(up):
        stroke(stem, VERMILION, 1.05, 0.05 * index)
    loops(up[0], 0.10, 0.46, -1, AZURITE, 15, 0.15)

    # And from the outer ends of the long ones below, small ones that leave them as they go.
    for stem, x, side, length in ((0, 1400, 1, 92), (0, 1470, -1, 58), (0, 1575, 1, 84), (0, 1650, -1, 62), (0, 1735, 1, 60), (1, 1322, -1, 54)):
        index = int(np.argmax((down[stem][:, 0] >= x) & (down[stem][:, 1] > 1450)))
        (x, y), (dx, dy) = down[stem][index], down[stem][index + 1] - down[stem][index]
        tendril = hairline(x, y, atan2(dy, dx), length, 0.35 * side, 0.7 * side, 1.7 * side, 3.4 * side)
        stroke(tendril, VERMILION, 1.0, 0.55)
        bead(*tendril[-1], 2.3, AZURITE, 0.7)
    return strokes


def penwork(pen, share):
    """The flourishes, as far as the pen has come with each."""
    pen.no_fill()
    for path, ink, width, begins in FLOURISHES:
        drawn_share = motion.clamp((share - begins) / 0.28) if share < 1 else 1
        if drawn_share <= 0:
            continue
        length = path.length()
        pen.stroke(ink + "d8")
        pen.stroke_width(width)
        pen.stroke_dasharray((drawn_share * length, length + 1) if drawn_share < 1 else None)
        pen.path(path)
    pen.stroke_dasharray(None)


FLOURISHES = flourishes()


def spray(x, y, heading, length, *bends, leaves=(), size=11.0):
    """A stem with leaves to either side of it: the outline of all of it, and the ribs of the leaves."""
    stem = hairline(x, y, heading, length, *bends)
    shape, ribs = [strip(stem, 3.0, 2.8, 2.0)], []
    for order, share in enumerate(leaves):
        index = min(int(90 * share), 88)
        side = 0 if share >= 1 else 1 if order % 2 else -1
        turn = atan2(*(stem[index + 1] - stem[index])[::-1]) + 0.85 * side
        reach = size * (1.05 - 0.35 * share)
        for lobe, spread in ((1, 0), (0.62, 0.95), (0.62, -0.95)):                  # three lobes, the middle one longest
            tip, half = turn + spread, 0.27 * reach * lobe
            along, across = np.array([cos(tip), sin(tip)]), np.array([-sin(tip), cos(tip)])
            t = np.linspace(0, 1, 12)[:, None]
            bulge = 2.1 * half * np.sin(pi * t ** 0.75)
            shape.append(Path.polygon(np.concatenate([stem[index] + along * reach * lobe * t + across * bulge / 2,
                                                      (stem[index] + along * reach * lobe * t - across * bulge / 2)[::-1]])))
            ribs.append((stem[index] + along * 0.18 * reach * lobe, stem[index] + along * 0.8 * reach * lobe))
    return paths.union(*shape), ribs


def initial(pen):
    """A blue T four lines high, on sprays of leaves that are the bare skin in a ground of red hatching."""
    size = 4 * PITCH - 12
    x, y = RIGHT[0] + 4, line(3) - 26
    chance = np.random.default_rng(3)
    sprays = [spray(99, 101, -2.0, 104, -0.3, -0.25, 0.5, 1.5, 1.7, leaves=(0.10, 0.26, 0.42, 0.58, 0.78, 1), size=21),
              spray(4, 60, -1.45, 44, 0.3, 0.5, leaves=(0.3, 1), size=17),
              spray(4, 100, -0.5, 34, -0.5, -0.4, leaves=(0.35, 1), size=15),
              spray(101, 34, -2.7, 26, 0.6, leaves=(0.4, 1), size=13),
              spray(56, 1, 0.15, 30, 0.2, leaves=(0.2, 1), size=10),
              spray(3, 4, 0.3, 22, 0.1, leaves=(1,), size=12)]
    ground = paths.subtract(Path.rect(0, 0, 104, 106), INITIAL)
    leaves = paths.intersect(ground, paths.union(*(shape for shape, _ in sprays)))
    with pen.state():
        pen.translate(x, y)
        pen.scale(size / 102)
        pen.no_fill()
        pen.stroke("#a8402fd0")
        pen.stroke_width(0.9)
        for inset in (-5, -8):
            pen.rect(inset, inset, 104 - 2 * inset, 106 - 2 * inset)
        with pen.layer(clip=paths.subtract(ground, leaves)):
            for lean, step, width in ((-0.62, 2.15, 1.15), (0.30, 3.6, 0.6)):       # hatched one way, and more lightly the other
                for start in np.arange(-90, 200, step):
                    wander = chance.normal(0, 0.28, 4)
                    pen.stroke_width(width * chance.uniform(0.8, 1.15))
                    pen.path(Path.polygon([(a, start + lean * a + b) for a, b in zip((-2, 34, 70, 106), wander)], closed=False))
        pen.stroke_width(0.85)
        pen.path(leaves)
        with pen.layer(clip=ground):
            pen.stroke_width(0.7)
            for _, ribs in sprays:
                for start, end in ribs:
                    pen.line(*start, *end)
        pen.no_stroke()
        pen.fill(AZURITE)
        pen.path(INITIAL)
        pen.no_fill()                                   # a white line left in the blue
        pen.stroke("#e4dfcc")
        pen.stroke_width(1.5)
        pen.path(Path.from_svg("M 21 52 C 15 68, 20 84, 38 92 M 16 14 C 32 6, 50 13, 70 18"))
        pen.no_stroke()


BACK, FIGURE = 262, (RIGHT[0] + 268, 846)


def back_ink(pen):
    """The back, drawn with a compass and one pen: the year runs against the clock, with midsummer under the ring."""
    def stroke(path, width=1.15, ink=WET):
        with pen.state():
            pen.no_fill()
            pen.stroke(ink)
            pen.stroke_width(width)
            pen.path(path)

    def rung(count, inner, outer, start=0.0, width=0.95):
        stroke(shapes.ticks(count, inner_radius=inner / outer, radius=outer * BACK, start=start), width)

    def number(words, share, angle, size=16.5):
        letter(pen, words, share * BACK, angle, size, style=PEN)

    with pen.state():
        pen.translate(*FIGURE)
        stroke(Path.line(0, -BACK - 34, 0, BACK + 30), 0.9, "#8d8777a0")
        stroke(Path.line(-BACK - 30, 0, BACK + 30, 0), 0.9, "#8d8777a0")
        for share in (1, 0.94, 0.915, 0.86, 0.785, 0.77, 0.745, 0.69, 0.61, 0.598):
            # A compass that is lifted does not always meet its own beginning.
            begins = 7 * share * 9
            stroke(shapes.sector(start=begins, end=begins + tau - 0.012, inner_radius=1, radius=share * BACK + 0.6 * sin(40 * share)))
        rung(360, 0.915, 0.94)
        rung(36, 0.86, 0.94)
        rung(12, 0.785, 0.945, width=1.15)
        for quarter in range(4):
            for tens in range(1, 10):
                height = 10 * (9 - tens if quarter % 2 else tens)
                if height:
                    number(str(height), 0.97, radians(90 * quarter + 10 * tens), 15)
        for index, name in enumerate(SKY["signs"]):
            for tens in (10, 20, 30):
                number(str(tens), 0.8875, -radians(30 * index + tens - 4.6), 15)
            number(name, 0.8225, -radians(30 * index + 15), 21)

        def of_day(day):
            return -tau * (day - 70.5) / 365            # the sun enters Aries on the 12th of March

        rung(365, 0.745, 0.77, of_day(0), 0.8)
        day = 0
        for month in SKY["months"]:
            stroke(Path.line(*polar(0.61 * BACK, of_day(day)), *polar(0.773 * BACK, of_day(day))))
            for count in (10, 20, month["days"]):
                mark = of_day(day + count)
                stroke(Path.line(*polar(0.69 * BACK, mark), *polar(0.77 * BACK, mark)), 0.95)
                number(str(count), 0.7175, of_day(day + count - 4.6), 14)
            number(month["name"], 0.6525, of_day(day + month["days"] / 2), 20)
            day += month["days"]

        # The shadow square: two ladders hung from the cross-line, whose rungs all aim at the pin.
        for half, width in ((0.40, 1.15), (0.375, 0.95), (0.315, 1.15)):
            half *= BACK
            stroke(Path.polygon([(-half, 0), (-half, half), (half, half), (half, 0)], closed=False), width)
        for side in (-1, 1):
            for part in range(1, 25):
                outer, inner = 0.40 * BACK, (0.315 if part % 2 == 0 else 0.375) * BACK
                along = part / 24
                for swap in (False, True):
                    a, b = (side * outer, along * outer), (side * inner, along * inner)
                    stroke(Path.line(*(a[::-1] if swap and side > 0 else (-a[1], outer) if swap else a),
                                     *(b[::-1] if swap and side > 0 else (-b[1], inner) if swap else b)), 0.9)
            for part in (4, 8, 12):
                along, middle = (part - 0.5) / 12, 0.3475 * BACK
                corner = [(side * middle, middle)]      # where the two ladders meet, one number serves for both
                for x, y in corner if part == 12 else ((side * middle, along * middle), (side * along * middle, middle)):
                    pen.text_align("center")
                    pen.text(str(part), x, y + 4.5, font_size=14.5, **PEN)
        pen.text(WORDS["shadow"][0], 0, 0.29 * BACK, font_size=17, **PEN)
        for side in (-1, 1):
            with pen.state():
                pen.translate(side * 0.262 * BACK, 0.12 * BACK)
                pen.rotate(-side * pi / 2)
                pen.text(WORDS["shadow"][1], 0, 4, font_size=17, **PEN)
        pen.text_align("left")
        east = -BACK - 14
        stroke(Path.lines([(east - 7, 0, east + 7, 0), (east, -7, east, 7)]), 2.4, VERMILION)


# The tables.

HOURS = 1900, 588, 302, 20.2            # the lettres: left, the first row, breadth, from row to row
STAR_TABLE = RIGHT[0], 1186, 25.2       # left, the first line that is written on, from row to row
SUN_TABLE = 1842, 29                    # left, the breadth of an hour


def clock(hour):
    """The hours and minutes of the day at an hour angle."""
    return divmod(round((hour / tau + 0.5) % 1 * 1440) % 1440, 60)


def degrees(angle):
    """An angle in degrees and minutes."""
    return divmod(round(abs(angle) * 60 * 180 / pi), 60)


def cell(pen, words, x, y, size=21, ink=WET, align="center"):
    pen.fill(ink)
    pen.text_align(align)
    pen.text(str(words), x, y, font_size=size, **PEN)
    pen.text_align("left")


def ruled(pen, lines, ink="#a8402fb0", width=0.95):
    pen.stroke(ink)
    pen.stroke_width(width)
    pen.lines(np.array(lines, float))
    pen.no_stroke()


def tables(pen):
    left, top, breadth, step = HOURS
    cell(pen, WORDS["hours"], left, top - 35, 25, VERMILION, "left")
    edges, foot = (0, 42, 88, 148, breadth - 62), top + 24 * step + 5
    ruled(pen, [(left + x + d, top - 25, left + x + d, foot + 4) for x in edges for d in (0, 3)])
    ruled(pen, [(left - 6, y + d, left + breadth - 53, y + d) for y in (top - 25, top - 2, foot) for d in (0, 3)])
    ruled(pen, [(left, top + step * index + 1.5, left + breadth - 62, top + step * index + 1.5) for index in range(4, 24, 4)], "#a8402f70", 0.8)
    for words, x in zip(WORDS["hour_heads"], (67, 119.5, 194)):
        cell(pen, words, left + x, top - 7, 15.5, VERMILION)
    for index, hour in enumerate(SKY["letters"]):
        y = top + step * (index + 1) - 3
        count = index + 1
        height = altitude(SUN_DECLINATION, count * tau / 24)
        whole, minutes = degrees(height)
        cell(pen, hour, left + 22.5, y, 21, (VERMILION, AZURITE)[index % 2])
        cell(pen, (count - 1) % 12 + 1, left + 66.5, y, 19)
        cell(pen, 15 * count, left + 119.5, y, 19, mixed(0.35))
        cell(pen, whole, left + 174, y, 19, WET if height > 0 else PALE)
        cell(pen, minutes, left + 215, y, 19, mixed(0.45) if height > 0 else PALE)
    # What is common to twelve rows is written once, beside a brace over all of them.
    pen.no_fill()
    pen.stroke(VERMILION)
    x = left + breadth - 47
    for half, words in enumerate(WORDS["half"]):
        start, end = top + 12 * step * half + 6, top + 12 * step * (half + 1) - 4
        middle = (start + end) / 2
        for swell, width in ((0, 1.1), (1.6, 1.1)):                                 # thick where the nib comes down broadside
            pen.stroke_width(width)
            pen.path(Path.from_svg(
                f"M {x} {start} C {x + 13 + swell} {start + 5}, {x + 9 + swell} {start + 26}, {x + 9 + swell} {middle - 34} "
                f"C {x + 9 + swell} {middle - 14}, {x + 11} {middle - 5}, {x + 20} {middle} "
                f"C {x + 11} {middle + 5}, {x + 9 + swell} {middle + 14}, {x + 9 + swell} {middle + 34} "
                f"C {x + 9 + swell} {end - 26}, {x + 13 + swell} {end - 5}, {x} {end}"))
        with pen.state():
            pen.translate(x + 47, middle)
            pen.rotate(-pi / 2)
            pen.no_stroke()
            cell(pen, words, 0, 0, 25, VERMILION)
    pen.no_stroke()

    left, top, step = STAR_TABLE
    foot = top + 11 * step + 9

    def frame(left, width, doubles, singles):
        """A canon table's red rules: double ones between its parts, single within them, and pale ones under every row."""
        ruled(pen, [(left + x + d, top - 42, left + x + d, foot) for x in (0, *doubles, width) for d in (0, 3)])
        ruled(pen, [(left - 6, y + d, left + width + 9, y + d) for y in (top - 42, top - 19, foot) for d in (0, 3)])
        ruled(pen, [(left + x, top - 42 if doubles == (92,) else top - 17, left + x, foot) for x in singles]
              + [(left, top + step * index + 6, left + width, top + step * index + 6) for index in range(11)], "#a8402f58", 0.7)

    cell(pen, WORDS["stars"], left, top - 52, 25, VERMILION, "left")
    frame(left, 500, (130, 222, 312, 416), (271, 377))
    for words, x in zip(WORDS["heads"], (268, 366, 460)):
        cell(pen, words, left + x, top - 24, 17, VERMILION)
    for index, star in enumerate(SKY["stars"]):
        y = top + step * index
        cell(pen, star["name"], left + 9, y, 22.5, mixed(0.10 * (index % 5)), "left")
        for value, whole_at, minutes_at in ((star["ra"], 248, 292), (abs(star["dec"]), 356, 397)):
            whole, minutes = divmod(round(value * 60), 60)
            cell(pen, whole, left + whole_at, y, 21)
            cell(pen, minutes, left + minutes_at, y, 21, mixed(0.4))
        cell(pen, "s" if star["dec"] > 0 else "m", left + 329, y, 19, VERMILION)

    left, breadth = SUN_TABLE
    cell(pen, WORDS["sun"], left + 4, top - 52, 25, VERMILION, "left")
    frame(left, 92 + 9 * breadth, (92,), [94 + breadth * index for index in range(1, 9)])
    for hour in range(9):
        cell(pen, hour or 12, left + 95 + breadth * (hour + 0.5), top - 24, 17, AZURITE)
    for index, sign in enumerate(SKY["signs"]):
        y = top + step * index
        _, declination = of_zodiac(radians(30 * index))
        cell(pen, sign, left + 9, y, 21 if len(sign) < 9 else 18.5, mixed(0.12 * (index % 4)), "left")
        for hour in range(9):
            height = altitude(declination, hour * tau / 24)
            if height > 0:
                cell(pen, floor(height * 180 / pi), left + 95 + breadth * (hour + 0.5), y, 19.5, mixed(0.3))


# What is on the skin before anyone writes: its ruling, the hair it had, the knife that scraped it.


def ruling(pen):
    """Lead lines from edge to edge, a double frame, and the pricks that set them out."""
    ruled(pen, [(x0, line(count) + 2, x1, line(count) + 2) for count in range(39) for x0, x1 in ((16, GUTTER), (GUTTER, WIDTH - 16))], LEAD, 0.9)
    ruled(pen, [(x + d, 0, x + d, HEIGHT) for x in (*LEFT, *RIGHT) for d in (-8, 0)], LEAD, 0.9)
    pen.fill("#4a3c26c0")
    slit = Path.ellipse(0, 0, 0.9, 2.6)
    pen.instances(slit, [(x, line(count) + 2) for count in range(39) for x in (34, WIDTH - 34)])
    pen.fill(LEAD)


def scraped(pen):
    """Where the knife that thinned the skin skipped: short strokes side by side, a patch here and there by the spine."""
    chance = np.random.default_rng(29)
    pen.no_fill()
    for x, y, count in ((1085, 1440, 20), (1040, 62, 18), (1250, 640, 14), (1140, 640, 16), (1246, 1130, 14), (1120, 1010, 12)):
        heading = 0.95 + chance.normal(0, 0.12)
        along, across = np.array([cos(heading), sin(heading)]), np.array([-sin(heading), cos(heading)])
        places = (np.array([x, y]) + across * np.sort(chance.uniform(-1, 1, count))[:, None] * 5.2 * count
                  + along * chance.normal(0, 13, count)[:, None])
        for place in places:
            half, bow = chance.uniform(12, 38), chance.uniform(1, 4)
            pen.stroke((0, 0, 0, chance.uniform(0.15, 0.6)))
            pen.stroke_width(chance.uniform(1.5, 4.5))
            pen.path(Path.polygon([place + along * half * t + across * bow * (1 - t * t) for t in np.linspace(-1, 1, 7)], closed=False))


def skin(pen):
    """The marks of the skin itself, in tones that darken it."""
    chance = np.random.default_rng(1391)
    pen.clear("white")
    pen.no_stroke()
    # The hair side has its follicles still, in rows that drift along the spine of the beast.
    places = []
    for row in range(66):
        x = np.arange(-20, 420, 7.5) + chance.normal(0, 1.5, 59)
        y = 26 * row + 9 * np.sin(x / 90 + row * 0.35) + 0.0006 * (x - 200) ** 2 + chance.normal(0, 2.2, 59)
        for shift in (0, 3.2, -2.6):                     # they stand in threes
            places.append(np.stack([GUTTER - 30 - x + shift, y + abs(shift)], axis=1))
    places = np.concatenate(places)
    fade = np.clip(1.15 - (GUTTER - places[:, 0]) / 380, 0, 1) * chance.uniform(0.2, 1, len(places))
    ink = np.concatenate([np.tile((0.47, 0.39, 0.24), (len(places), 1)), 0.24 * fade[:, None]], axis=1)
    pen.instances(Path.ellipse(0, 0, 0.75, 1.3), places, rotate=0.5, fill=ink)
    # The leaves beneath stand out a little at either fore-edge.
    for side in (0, WIDTH):
        for step, tone in enumerate(("#c9bf9f", "#a79b78", "#d3caad", "#8f835f")):
            edge = np.arange(0, HEIGHT + 40, 40)
            way = -1 if side else 1
            across = side + way * (13 - 3.4 * step + 1.1 * np.sin(edge / (170 + 40 * step) + step))
            pen.fill(tone)
            pen.polygon([(side + way * -5, 0), *zip(across, edge), (side + way * -5, HEIGHT)])


VELLUM = """
const light = vec2<f32>(-0.62, -0.785);

// The skin never lies flat: a broad swell rises along a line, and one side of it is turned from the window.
fn swell(p: vec2<f32>, middle: vec2<f32>, heading: f32, width: f32) -> f32 {
    let normal = vec2<f32>(-sin(heading), cos(heading));
    let d = dot(p - middle, normal) / width;
    return -2.0 * d * exp(-d * d) * dot(normal, light);
}

// Damp creeps in from the corner and dries: it carries what it has loosened to its shore, and leaves it there, more in
// one place than in another. How dark that is, for a shore at such a distance.
fn tide(p: vec2<f32>, middle: vec2<f32>, radius: f32, turn: f32) -> f32 {
    let q = p - middle;
    let a = atan2(q.y, q.x);
    let shore = radius * (1.0 + 0.055 * sin(3.0 * a + turn) + 0.032 * sin(8.0 * a + 2.3 * turn + 1.2 * sin(5.0 * a)) + 0.010 * sin(23.0 * a - turn + 1.6 * sin(6.0 * a))
                          + 0.005 * sin(61.0 * a + 3.0 * turn + 2.0 * sin(11.0 * a)));
    let inside = shore - length(q);
    let kept = 0.12 + 0.88 * smoothstep(-0.8, 0.9, sin(3.0 * a + 1.7 * turn) + 0.6 * sin(7.0 * a - turn));
    return smoothstep(-1.3, 0.7, inside) * (0.52 * exp(-max(inside, 0.0) / 2.2) + 0.13 * exp(-max(inside, 0.0) / 48.0)) * kept;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let x = p.x - 1200.0;
    let recto = step(0.0, x);
    let away = abs(x);
    var color = mix(vec3<f32>(0.868, 0.830, 0.722), vec3<f32>(0.897, 0.878, 0.806), recto);
    color *= sample(input2, uv).rgb;

    // The other side of the leaf shows through, soft and greenish.
    color = mix(color, vec3<f32>(0.735, 0.722, 0.590), sample(input1, uv).a * 0.42);

    let corner = vec2<f32>(2440.0, 1665.0);
    let damp = 0.8 * tide(p, corner, 318.0, 0.6) + 1.0 * tide(p, corner, 246.0, 2.1) + 0.65 * tide(p, corner, 171.0, 4.0);
    color *= 1.0 - vec3<f32>(0.20, 0.27, 0.42) * min(damp, 1.0);

    var lie = swell(p, vec2<f32>(300.0, 210.0), 0.35, 210.0) + 0.8 * swell(p, vec2<f32>(900.0, 1480.0), -0.22, 170.0);
    lie += (0.9 * swell(p, vec2<f32>(1900.0, 420.0), -0.30, 260.0) + 0.9 * swell(p, vec2<f32>(2280.0, 1080.0), 1.15, 190.0)
           + 0.7 * swell(p, vec2<f32>(1560.0, 1380.0), 0.18, 210.0)) * recto;
    var shade = 1.0 - 0.055 * lie;
    // Both pages run down into the gutter, the left one away from the window and the right one toward it.
    shade -= mix(0.30 * exp(-away / 46.0) + 0.05 * exp(-away / 190.0), 0.42 * exp(-away / 15.0), recto);
    shade += recto * 0.05 * exp(-pow((away - 74.0) / 46.0, 2.0));
    shade += 0.045 - 0.10 * dot(uv, vec2<f32>(0.45, 0.55));
    // Each stroke of the knife left a hollow, with a side to the window and a side from it.
    let to_window = vec2<f32>(-0.62, -0.785) * 1.6 * frame.pixel_ratio / frame.resolution;
    shade += 0.075 * (sample(input4, uv + to_window).a - sample(input4, uv - to_window).a);
    color *= shade;

    // Iron-gall ink bites, and is darkest where a stroke dries last, at its edges.
    let ink = sample(input0, uv);
    let near = sample(input3, uv).a;
    if (ink.a > 0.003) {
        let bitten = 1.0 - 0.20 * (1.0 - smoothstep(0.55, 0.95, near));
        color = mix(color, ink.rgb / ink.a * bitten * (0.55 + 0.45 * shade), ink.a * 0.95);
    }
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


def page_ink(pen):
    """Both pages, all that is written on them once."""
    ruling(pen)
    pen.no_stroke()
    # The left page is written from edge to edge, though most of it lies under the instrument.
    pen.fill(WET)
    pen.text(written(WORDS["left"], SMALL, 3, width=LEFT[1] - LEFT[0], line_height=f"{PITCH}px", text_align="justify"), LEFT[0], line(0))

    # The right page: a first line whose ascenders are drawn up, the rubric, the passage, and what it comes to.
    left, right = RIGHT
    title = layout(WORDS["title"], font_size=74, letter_spacing=1.5, **PEN)
    pen.fill(WET)
    pen.text(title, left - 2, line(1) - 6)
    pen.fill(VERMILION)
    rubric = layout(WORDS["rubric"], font_size=27, width=right - left - title.width - 34, line_height=f"{PITCH}px", **PEN)
    pen.text(rubric, left + title.width + 34, line(0))
    initial(pen)
    quote, deep = WORDS["quote"][1:], 4 * PITCH + 20
    whole, minutes = clock(CHAUCER)
    counted = "{} degrees and {} minutes".format
    found = dict(sun="firste", declination=counted(*degrees(SUN_DECLINATION)), altitude=counted(*degrees(ALTITUDE)),
                 hour=counted(*degrees(CHAUCER)), clock=f"{whole} houres and {minutes} minutes")
    words = f"{quote} {WORDS['reading'].format(**found)}"
    flow = Flow(right - left).exclude(Path.rect(-10, -20, deep, 4 * PITCH + 16), 0)
    passage = written(words, SMALL, 11, line_height=f"{PITCH}px", text_align="justify", flow=flow)
    pen.fill(WET)
    pen.text(passage, left, line(3))
    count = 3 + len(passage.lines)
    pen.fill(VERMILION)
    pen.text(WORDS["gloss"], left, line(count), font_size=SMALL - 1, **PEN)
    cell(pen, WORDS["figure"], left, HOURS[1] - 35, 25, VERMILION, "left")
    pen.fill(WET)
    back_ink(pen)
    tables(pen)

    # A later owner's lead, which has no broad edge.
    pen.fill(PENCIL)
    for index, star in enumerate(SKY["stars"]):
        pen.text(star["modern"], left + 140, STAR_TABLE[1] + STAR_TABLE[2] * index, font_size=18.5, **POINT)
    pen.text(layout(WORDS["provenance"], font_size=20, **POINT), LEFT[0], line(40) - 3)
    pen.text("14", 2322, 62, font_size=30, **POINT)


def other_side(pen):
    """What is written on the backs of the two leaves, seen from this side."""
    pen.fill("#000000")
    first, _, last = WORDS["left"].partition("¶ The pyn")
    for (left, right), words in ((RIGHT, first + "¶" + last), (LEFT, last + "¶" + first)):
        with pen.state():
            pen.translate(right + 14, 0)
            pen.scale(-1, 1)
            set_text = layout(words, font_size=SMALL, width=right - left, line_height=f"{PITCH}px", text_align="justify", **PEN)
            pen.no_stroke()
            with pen.layer(clip=Path.rect(-20, 60, right - left + 40, line(38) - 40)):
                pen.text(set_text, 0, line(0) + 15)


STYLESHEET = [
    rule(":root", background="#d8cfb4", color=WET, font_family="Astrolabe Textura", font_weight=700, font_size=21),
    rule(".whole", position="absolute", inset=0),
    rule(".placed", position="absolute", white_space="nowrap"),
    rule(".margin", position="absolute", left=RIGHT[1] + 16, top=742, width=128, font_size=22, line_height="25px"),
]


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=1.5, capture_at=2.5, tags=("Data/Astronomy", "Studies/Science"))
def chaucer_astrolabe():
    time = use_time()
    beat = computed(lambda: time() % (REST + DAY))
    hour = computed(lambda: CHAUCER + tau * motion.tween(beat(), 0, 1, DAY, delay=REST, easing="sine-in-out"))
    height = computed(lambda: altitude(SUN_DECLINATION, hour()))
    grown_share = computed(lambda: motion.tween(time(), 0, 1, 1.8, easing="cubic-out"))
    resting = computed(lambda: max(0.0, 1 - max(beat() - REST, 0) / 0.8))
    struck = computed(lambda: floor((hour() / tau * 24 + 0.5) % 24))        # the hours past noon, to the nearest

    ink, other, marks, hollows = (Graphics(WIDTH, HEIGHT) for _ in range(4))
    for pen, draw in ((ink, page_ink), (other, other_side), (marks, skin), (hollows, scraped)):
        draw(pen)
    leaf = shader(VELLUM, ink, stack(other).blurred(1.7), marks, stack(ink).blurred(0.8), stack(hollows).blurred(1.3))
    still, turning = instrument(hour)

    def glint(pen):
        """At rest the circles of 25 and 26 degrees are the ones that catch the light."""
        if resting() > 0:
            with pen.layer(clip=Path.circle(*PIN, R), opacity=resting()):
                pen.no_fill()
                pen.stroke_width(1.5)
                for degree in (25, 26):
                    x, y, radius = almucantar(radians(degree))
                    # A cut gives back the window where it runs across the light, and nothing where it runs along it.
                    toward = atan2(-0.785, -0.62)
                    pen.stroke(Gradient.conic(PIN[0] + x, PIN[1] + y, toward, toward + tau, [
                        ("#f4e6b4" + shown, turn / 4) for turn, shown in enumerate(("e0", "18", "b0", "18", "e0"))]))
                    pen.circle(PIN[0] + x, PIN[1] + y, radius)

    def pricks(pen):
        """Chaucer's prick of ink, on the degree of the sun, and another on the limb at the label's edge."""
        aim = hour() - pi / 2
        for radius, size, seed in ((seen(SUN_DECLINATION), 3.6, 5), (WELL + 40, 2.9, 8)):
            x, y = polar(radius, aim)
            pen.no_stroke()
            pen.fill("#120b05e8")
            pen.path(shapes.blob(seed, amplitude=0.3, radius=size, x=PIN[0] + x, y=PIN[1] + y))

    def volvelle(pen):
        """A strip of vellum tied at the middle of the figure, whose edges that read lie on one line through the knot."""
        pen.translate(*FIGURE)
        pen.rotate(-max(height(), 0))
        reach = 0.965 * BACK
        half = f"L {reach} 0 C {reach - 5} 6, {reach - 11} 5, {reach - 14} 11 C {reach - 16} 16, {reach - 20} 17, {reach - 26} 17 L 22 17"
        arm = Path.from_svg(f"M 0 0 {half} L 0 17 Z")
        whole = paths.union(arm, Path.polygon(-np.array(arm.points(0.2))), shapes.circle(radius=22))
        with pen.layer(shadow=(3, 5, 6, "#2b210fa0")):
            pen.no_stroke()
            pen.fill("#efe9d6")
            pen.path(whole)
        pen.no_fill()
        pen.stroke("#6a553690")
        pen.stroke_width(1)
        for _ in range(2):
            pen.line(24, 13.5, reach - 26, 13.5)
            pen.line(0.66 * BACK, 0, 0.66 * BACK, 17)
            pen.rotate(pi)
        pen.stroke("#4d3520")                               # brown thread, over and over
        pen.stroke_width(2)
        for turn in (0.4, 1.2, 2.0, 2.7):
            pen.line(5.5 * cos(turn), 5.5 * sin(turn), -5.5 * cos(turn), -5.5 * sin(turn))
        pen.bezier(3, 4, 12, 9, 10, 18, 21, 16)

    def rubricated(pen):
        """The hour the label is in, underlined in red in the table of letters, and in that of the sun its height."""
        left, top, breadth, step = HOURS
        row = int(struck() - 1) % 24
        pen.stroke(VERMILION)
        pen.stroke_width(2)
        pen.line(left - 12, top + step * (row + 1) - 0.5, left + breadth - 46, top + step * (row + 1) - 1.5)
        count = min(int(struck()), 24 - int(struck()))
        if count < 9:
            pen.no_fill()
            pen.ellipse(SUN_TABLE[0] + 95 + SUN_TABLE[1] * (count + 0.5), STAR_TABLE[1] - 5, 13.5, 11.5)

    def noted():
        """The note in the margin: what the instrument says at rest, and then at each hour as it is struck."""
        at_rest = beat() <= REST
        now = CHAUCER if at_rest else struck() * tau / 24
        whole, minutes = clock(now)
        said = f"{whole % 12 or 12} houres {minutes} minutes" if minutes else f"{whole % 12 or 12} of the clokke"
        up = altitude(SUN_DECLINATION, now)
        first, high, low = WORDS["note"]
        sun = high.format(height="{} degrees {} minutes".format(*degrees(up))) if up >= 0 else low
        return first.format(letter=SKY["letters"][int(struck() - 1) % 24],
                            clock=said, half=WORDS["half"][whole < 12]) + "\n" + sun

    def wetness(piece):
        """Each letter as it is written: nothing until the pen has come to it."""
        begun = 1.0 if beat() <= REST else ((hour() / tau * 24 + 0.5) % 1) * 2.4
        return Move(opacity=motion.clamp(begun * piece.count - piece.index))

    def height_of(star):
        """How high a star of the rete stands, in whole degrees."""
        ascension, declination = radians(star["ra"]), radians(star["dec"])
        return computed(lambda: floor(altitude(declination, hour() + SUN_ASCENSION - ascension) * 180 / pi))

    left, top, step = STAR_TABLE
    heights = [height_of(star) for star in SKY["stars"]]
    return box(
        canvas(lambda pen: pen.image(leaf, 0, 0, WIDTH, HEIGHT), classes="whole"),
        canvas(lambda pen: penwork(pen, grown_share()), classes="whole"),
        (text(computed(lambda above=above: str(above()) if above() >= 0 else WORDS["under"]), classes="placed",
              left=left + 460, top=top + step * index - 16.8, translate_x="-50%",
              color=computed(lambda above=above: VERMILION if above() >= 0 else PALE))
         for index, above in enumerate(heights)),
        canvas(rubricated, classes="whole"),
        text(computed(noted), classes="margin", move=wetness),
        canvas(volvelle, classes="whole"),
        canvas(still, classes="whole"),
        canvas(glint, classes="whole"),
        canvas(turning, classes="whole"),
        canvas(pricks, classes="whole"),
        stylesheet=STYLESHEET)
