"""The world as one string: the engraved monochord of 1617, its cord plucked, and a printed leaf that reads its steps.

The engraving is Robert Fludd's, a scan whose dark is kept as ink and whose
paper is let go, so its hatching is printed on the laid paper drawn here,
inside the dent of its copper plate. Every twelve seconds the engraved cord
itself is plucked: it bends in the engraving, goes red as loudly as it
sounds, and falls quiet in black, sounding its first three partials by
turns, with a red ring at each place between its ends that stands still.

The leaf on the right is set as a page of the same book would be, in black
and red. It divides a string truly at the fifteen letters of the plate, by
the tones and semitones written on the plate's edge, and braces the regions
between them into three worlds; it draws the octave, the fifth and the
fourth as the share of a string that sounds, each under its proportion set
on a curve; and at its foot stand the three partials, the one that sounds in
red, over a rule of the seconds, hatched the closer the louder the string
is, on which a bridge follows the pluck into quiet.

EDIT THESE FIRST
  EVERY, FADE — the seconds from pluck to pluck, and those in which a pluck falls to about a third.
  PITCH — how fast the first partial swings, in radians a second; the others swing two and three times as fast.
  SWING — how far the pluck throws the engraved cord and the drawn partials.
  STEPS — the tones and semitones from the lowest letter to the highest; every length on the leaf comes from them.
  INTERVALS — each ratio on the leaf, its names and the share of the string that sounds.
"""

import re
from fractions import Fraction
from itertools import accumulate
from math import pi
from pathlib import Path as File

import numpy as np

from sigil import Graphics, Path, brush, io, motion, shapes, sketch
from sigil.color import rgba
from sigil.compositor import shader
from sigil.text import Flow, hyphenate, layout

EVERY, FADE, PITCH = 12, 2.5, 31
SWING = 8, 25
STEPS = "TTSTTTSSTTTTTS"
LETTERS = "Γ A B C D E F G a b c d e f gg".split()
# What lies between each letter and the next. The Sun has the two steps about G to itself, and is drawn there.
REGIONS = ["Aqua", "Aer", "Ignis", "Luna", "Mercurius", "Venus", None, None, "Mars", "Iupiter", "Saturnus",
           "Ephioniæ locus", "Epiphonomiæ regio", "Epiphaniæ ſedis pars"]
WORLDS = [      # each world, the first and the last of the letters it lies between, and what stands there
    ("Empyrean", 11, 14, "The tuning figure lies beyond the cosmos."),
    ("Æthereal", 3, 11, "Planetary signs occupy the middle register, the Sun at the half of the string."),
    ("Elemental", 0, 3, "Fire, air, water and earth descend below."),
]
# The strokes of each planet's sign in a square of twenty, each swelling to its middle.
SIGNS = {
    "Luna": ("M 15 2 C 4 1 2 15 14 18.5", "M 15 2 C 9 5 8.5 14 14 18.5"),
    "Mercurius": ("M 10 4.4 C 3.6 4.4 3.6 13 10 13", "M 10 4.4 C 16.4 4.4 16.4 13 10 13",
                  "M 5.4 0 C 6 3.4 8 4.4 10 4.4 C 12 4.4 14 3.4 14.6 0", "M 10 13 L 10 20.5", "M 5.8 17 L 14.2 17"),
    "Venus": ("M 10 0 C 2.6 0 2.6 11 10 11", "M 10 0 C 17.4 0 17.4 11 10 11", "M 10 11 L 10 20.5",
              "M 5.2 15.6 L 14.8 15.6"),
    "Mars": ("M 7.6 7 C 0 7 0 18.6 7.6 18.6", "M 7.6 7 C 15.2 7 15.2 18.6 7.6 18.6", "M 11.6 8.6 L 17.4 2.2",
             "M 11.8 3.4 C 14 3.2 16 2.8 17.8 1.8", "M 17.8 1.8 C 16.8 3.6 16.6 5.6 16.8 8"),
    "Iupiter": ("M 3 5.6 C 3.6 0 11.4 0 10.6 6 C 10 10.6 6 13.4 2.4 14.8", "M 2.4 14.8 C 8 13.6 12 14 18 14.6",
                "M 14.2 1.6 L 13.8 20.5"),
    "Saturnus": ("M 7 0 L 6.8 13.6", "M 2.6 4.2 L 12.4 3.8",
                 "M 6.9 9.6 C 9 5.6 15.4 6.6 14.4 11.6 C 13.8 14.6 10.6 16 11.6 19",
                 "M 11.6 19 C 12.4 20.8 14.6 20.4 15.4 18.4"),
}
INTERVALS = [
    (173, "2 : 1", "Diapason", "Proportio dupla", Fraction(1, 2)),
    (419, "3 : 2", "Diapente", "Proportio sesquialtera", Fraction(2, 3)),
    (665, "4 : 3", "Diatessaron", "Proportio sesquitertia", Fraction(3, 4)),
]
# Each partial by its number: which it is, how it parts the string, and its interval above the whole string.
PARTIALS = {1: ("first", "The whole string.", "Vnisonus"),
            2: ("second", "Two halves.", "Diapason"),
            3: ("third", "Three thirds.", "Diapason cum diapente")}

INK, RED = "#241f17", "#a5361f"
SERIF = "Hoefler Text, Garamond, Palatino, serif"
LEAF = 838, 1980
LEFT, RIGHT = 60, 778                       # the edges of what is printed on the leaf
SCALE = 624, 1003                           # the head and the foot of the divided string, down the leaf
BESIDE = 176, 590                           # the ends of the drawn partials across the leaf
DOWN = {1: 1566, 2: 1638, 3: 1710}          # how far down the leaf each partial is drawn
QUIET = 1836, 22                            # the lower edge of the rule of seconds, and how tall it is

PAGE = 2310, 2190
SHEET = 1300, 1980
SHEET_AT, LEAF_AT = (62, 83), (1412, 83)    # where the two sheets lie on the table
SCAN = io.image(File(__file__).with_suffix("") / "monochord.jpeg")
PRINTED = 1180 / SCAN.width                 # units to a pixel of the scan
PLATE = 1180, SCAN.height * PRINTED
CORNER = np.array([61, 115])                # where the scan's corner lies on its sheet
CORD = np.array([(418.7, 230), (396, 1114)])  # the nut and the foot of the engraved cord, in pixels of the scan
STRING = CORNER + PRINTED * CORD
WINDOW = 375 / SCAN.width, 228 / SCAN.height, 65 / SCAN.width, 888 / SCAN.height     # what the cord swings in

NOISE = """
fn hash(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let f = fract(p) * fract(p) * (3.0 - 2.0 * fract(p));
    return mix(mix(hash(i), hash(i + vec2<f32>(1.0, 0.0)), f.x),
               mix(hash(i + vec2<f32>(0.0, 1.0)), hash(i + 1.0), f.x), f.y);
}
fn foxing(p: vec2<f32>, room: f32) -> f32 {
    let cell = floor(p / room);
    let at = (fract(p / room) - 0.5 - 0.5 * (vec2<f32>(hash(cell), hash(cell + 9.0)) - 0.5)) * room;
    let size = room * (0.03 + 0.09 * hash(cell + 4.0));
    let there = step(0.86, hash(cell + 2.0)) * smoothstep(0.42, 0.65, cloud(p / 260.0));
    return there * exp(-pow(length(at + 3.0 * (noise(p / 5.0) - 0.5)) / size, 2.0));
}
fn cloud(p: vec2<f32>) -> f32 {
    return 0.5 * noise(p) + 0.28 * noise(p * 2.1 + 7.3) + 0.22 * noise(p * 4.7 + 1.9);
}
"""

# A reader's table in green cloth, under a pool of light, and what lies on it.
TABLE = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let pool = exp(-1.5 * length(uv - vec2<f32>(0.42, 0.36)));
    let warp = sin(p.x * 2.1) * (0.6 + 0.4 * hash(floor(p / vec2<f32>(3.0, 11.0))));
    let weft = sin(p.y * 2.1) * (0.6 + 0.4 * hash(floor(p / vec2<f32>(9.0, 3.0))));
    let nap = 0.86 + 0.22 * warp * weft + 0.32 * (cloud(p / 170.0) - 0.5) + 0.09 * hash(floor(p));
    let cloth = mix(vec3<f32>(0.040, 0.056, 0.044), vec3<f32>(0.21, 0.255, 0.185), pool) * nap;
    let lying = sample(input0, uv);
    return vec4<f32>(lying.rgb + cloth * (1.0 - lying.a), 1.0);
}
"""

# Laid paper: the wires of the mould close together and its chains far apart, foxing, a damp edge, the shade of the
# gutter, and the dent and thin film of ink that a copper plate leaves where there was one.
PAPER = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let p = uv * size + params.seed * 731.0;
    let wire = sin(p.y * 1.02 + 0.5 * noise(p / 60.0)) * 0.0045;
    let chain = exp(-pow((fract(p.x / 158.0) - 0.5) * 158.0 / 3.0, 2.0)) * 0.012;
    let fibre = hash(floor(p)) * 0.012 + noise(p * vec2<f32>(0.09, 0.6)) * 0.008;
    let pulp = (cloud(p / 210.0) - 0.5) * 0.05;
    let edge = min(min(uv.x, 1.0 - uv.x) * size.x, min(uv.y, 1.0 - uv.y) * size.y);
    let toned = exp(-edge / 46.0) * 0.075 + exp(-edge / 7.0) * 0.05;
    let gutter = exp(-(1.0 - uv.x) * size.x / 52.0) * 0.07 * params.gutter;
    let speck = foxing(p, 61.0) + 0.7 * foxing(p + 400.0, 23.0);
    let tide = cloud(p / 240.0) * 190.0 - length((uv - vec2<f32>(1.0, 1.02)) * size) + 300.0;
    let damp = smoothstep(-3.0, 5.0, tide) * (0.020 + 0.05 * exp(-max(tide, 0.0) / 11.0));
    let brown = vec3<f32>(0.35, 0.58, 1.0);
    var paper = vec3<f32>(0.925, 0.892, 0.803) + wire + chain - fibre + pulp
              - (toned + gutter + speck * 0.10 + damp) * brown;
    let q = uv * size;
    let inside = min(min(q.x - params.mark.x, params.mark.z - q.x), min(q.y - params.mark.y, params.mark.w - q.y));
    let lit = select(1.0, -1.0, min(q.x - params.mark.x, q.y - params.mark.y)
                              < min(params.mark.z - q.x, params.mark.w - q.y));
    let dent = exp(-pow((inside - 1.5) / 2.0, 2.0)) * lit - 0.6 * exp(-pow((inside + 2.5) / 2.4, 2.0)) * lit;
    // The dent is shallow where lines of type were printed over the edge of the plate.
    let over = smoothstep(-30.0, 10.0, q.x - params.type_over.x) * smoothstep(-30.0, 10.0, params.type_over.y - q.x)
             * step(q.y, params.mark.y + 20.0);
    let film = smoothstep(0.0, 2.0, inside) * (0.017 + 0.02 * cloud(q / 90.0));
    paper += (dent * 0.075 * (1.0 - 0.8 * over) - film * vec3<f32>(0.9, 1.0, 1.15)) * params.pressed;
    return vec4<f32>(paper, 1.0);
}
"""

# The dark of the scan as ink, over a window of the plate: all of it with the strip the cord lies in left out, or that
# strip alone, which is moved sideways by the partial that sounds, and whose cord goes red as loudly as it does.
PRESS = NOISE + """
fn grey(p: vec2<f32>) -> f32 {
    let seen = (p / params.scan - params.window.xy) / params.window.zw;
    return dot(sample(input0, seen).rgb, vec3<f32>(0.25, 0.62, 0.13));
}
fn shade(inside: vec2<f32>) -> vec4<f32> {
    let uv = params.window.xy + inside * params.window.zw;
    var p = uv * params.scan;
    let along = (p.y - params.cord.y) / (params.cord.w - params.cord.y);
    let thrown = select(0.0, params.first * sin(params.partial * PI * along)
                             + params.third * sin(3.0 * params.partial * PI * along), along > 0.0 && along < 1.0);
    let beside = p.x - mix(params.cord.x, params.cord.z, along);
    p.x -= thrown * (1.0 - smoothstep(5.0, 17.0, abs(beside - 0.5 * thrown)));
    let in_strip = abs(beside) < 19.0 && along > 0.0 && along < 1.0;
    if in_strip != (params.sounds > 0.5) { return vec4<f32>(0.0); }
    let cord = (1.0 - smoothstep(4.4, 5.6, abs(beside - thrown))) * smoothstep(-0.01, 0.0, along)
             * (1.0 - smoothstep(0.995, 1.0, along));

    let here = grey(p);
    let round = 0.25 * (grey(p + vec2<f32>(1.0, 0.0)) + grey(p - vec2<f32>(1.0, 0.0))
                        + grey(p + vec2<f32>(0.0, 1.0)) + grey(p - vec2<f32>(0.0, 1.0)));
    let paper = 0.865 - 0.15 * smoothstep(0.955, 1.0, uv.x);
    let dark = paper - (here + 1.1 * (here - round));
    let at = uv * params.scan * PRINTED;
    let pressure = 0.90 + 0.10 * hash(floor(at * 1.7)) - 0.10 * cloud(at / 130.0);
    let trimmed = (1.0 - smoothstep(0.985, 0.996, uv.x)) * step(uv.y, 0.997);
    // The rays and the cloud are worn thin where they reach the edge of the copper, below the lines of type.
    let edge = select(69.0, 60.0, at.x > 1106.0);
    let below = at.y - edge - 26.0 * noise(vec2<f32>(at.x / 5.0, 3.0)) - 14.0 * noise(vec2<f32>(at.x / 31.0, 8.0));
    let worn = select(1.0, smoothstep(-14.0, 16.0, below), at.x > 800.0 && at.y > edge);
    let ink = smoothstep(0.17 + 0.3 * (1.0 - worn), 0.50 + 0.2 * (1.0 - worn), dark) * pressure * trimmed * worn;
    let colour = mix(vec3<f32>(0.115, 0.098, 0.070), vec3<f32>(0.66, 0.17, 0.09), cord * params.loudness);
    return vec4<f32>(colour * ink, ink);
}
""".replace("PRINTED", str(PRINTED)).replace("PI", str(pi))

# Type and engraved lines as damp paper takes them: edges that spread a little and unevenly, and ink that is thin in
# places.
LETTERPRESS = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * frame.resolution / frame.pixel_ratio;
    let one = 0.75 / (frame.resolution / frame.pixel_ratio);
    let c = sample(input0, uv);
    let near = 0.2 * (c + sample(input0, uv + vec2<f32>(one.x, 0.0)) + sample(input0, uv - vec2<f32>(one.x, 0.0))
                        + sample(input0, uv + vec2<f32>(0.0, one.y)) + sample(input0, uv - vec2<f32>(0.0, one.y)));
    let spread = clamp(near.a * (1.28 + 0.45 * noise(at / 9.0)) + (noise(at * 0.8) - 0.5) * 0.7 * near.a, 0.0, 1.0);
    let ink = spread * (1.04 - 0.24 * cloud(at / 55.0) - 0.10 * hash(floor(at * 1.3)));
    return vec4<f32>(near.rgb / max(near.a, 0.001) * ink, ink);
}
"""


def cut_edge(width, height, seed):
    """The edge of a sheet cut by hand: a rectangle that is nowhere quite straight."""
    chance = np.random.default_rng(seed)
    corners = np.array([(0, 0), (width, 0), (width, height), (0, height), (0, 0)], dtype=float)
    points = np.concatenate([a + (b - a) * np.linspace(0, 1, 90, endpoint=False)[:, None]
                             for a, b in zip(corners, corners[1:])])
    drift = np.interp(np.arange(len(points)), np.arange(0, len(points) + 12, 12),
                      chance.normal(0, 0.7, len(points) // 12 + 1), period=len(points))
    return Path.polygon(points + (drift + chance.normal(0, 0.22, len(points)))[:, None] * (1, 1))


def old(words):
    """English or Latin as a compositor of the time set it, with the long s everywhere but at a word's end."""
    return re.sub(r"s(?=\u00ad?[a-eg-zæ])", "ſ", words)


def write(pen, words, x, y, size=20, color=INK, **style):
    """Words whose baseline begins at a place, or is centred on it where the pen aligns text so."""
    pen.no_stroke()
    pen.fill(color)
    pen.text(old(words), x, y, font_size=size, **style)


def passage(pen, words, x, y, width, size=20, color=INK, notch=None, **style):
    """A justified paragraph hung from its first line's top, round a notch of a width and a height at its corner."""
    room = Flow(width, 600)
    if notch:
        room = room.exclude(Path.rect(-1, -1, *notch))
    pen.no_stroke()
    pen.fill(color)
    with pen.state():
        pen.text_align("left", "top")
        pen.text(layout(old(hyphenate(words, "en-us")), flow=room, font_size=size, **{
            "font_family": SERIF, "line_height": 1.18, "text_align": "justify"} | style), x, y)


def flowers(pen, names, x, y, size, color=INK, uneven=0.26):
    """A row of the printer's flowers cast with Hoefler Text, each called by its key, set by hand and inked unevenly.

    They stand at places of that face's own, and no other face has them: where it is missing, boxes are drawn.
    """
    pen.no_stroke()
    chance = np.random.default_rng(len(names) + int(x + y))
    for place, name in enumerate(names):
        off, down, thin = chance.uniform((-0.012, -0.022, 0), (0.012, 0.022, uneven)) * (size, size, 1)
        pen.fill((*rgba(color)[:3], 1 - thin))
        pen.text(chr(0xF000 + ord(name)), x + place * size + off, y + down, font_size=size)


def engrave(pen, path, width=1.6, color=INK, ends=0.35):
    """A line cut by a burin, which swells to its middle and leaves the copper thin."""
    pen.no_stroke()
    pen.fill(color)
    pen.path(brush.ribbon(path, (width * ends, width, width * ends)))


def dotted(pen, path, width=1.15, color=INK, dash=(4.2, 3.6)):
    """A line picked out in short strokes, as the plate has its arcs."""
    with pen.state():
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_width(width)
        pen.stroke_dasharray(dash)
        pen.path(path)


def cord(pen, start, end, width=5, color=INK):
    """A twisted cord between two places: its two edges, and the turns of its strands between them."""
    start, end = np.array(start, float), np.array(end, float)
    long = np.hypot(*(end - start))
    onward = (end - start) / long
    aside = np.array([-onward[1], onward[0]]) * width / 2
    turns = start + onward * np.arange(width * 0.3, long - width * 0.5, width * 0.72)[:, None]
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(1.1)
    pen.lines(np.array([(*(start + aside), *(end + aside)), (*(start - aside), *(end - aside))]))
    pen.stroke_width(0.95)
    pen.lines(np.concatenate([turns - aside, turns + aside + onward * width * 0.45], axis=1))


def bridge(pen, x, y, color=INK, size=9):
    """The movable bridge a string is stopped by, its foot below the string."""
    pen.no_stroke()
    pen.fill(color)
    pen.path(Path.polygon([(x, y), (x + size * 0.62, y + size * 1.5), (x - size * 0.62, y + size * 1.5)]))


def sign(pen, name, x, y, size, color=INK):
    """A planet's sign cut by a burin, in a square whose corner is at a place."""
    share = size / 20
    for stroke in SIGNS[name]:
        engrave(pen, Path.from_svg(stroke).transformed((share, 0, 0, share, x, y)), 2.4, color, ends=0.42)


def heading(pen, numeral, words, y):
    """A numeral in red and its heading, centred between two rules that swell."""
    middle = (LEFT + RIGHT) / 2
    set_words = layout(old(words), font_family=SERIF, font_size=31, font_style="italic")
    set_numeral = layout(numeral, font_family=SERIF, font_size=25, letter_spacing=2)
    start = middle - (set_numeral.width + 16 + set_words.width) / 2
    pen.text_align("left")
    write(pen, numeral, start, y, 25, RED, letter_spacing=2)
    write(pen, words, start + set_numeral.width + 16, y, 31, font_style="italic")
    end = start + set_numeral.width + 16 + set_words.width
    engrave(pen, Path.line(LEFT, y - 9, start - 22, y - 9), 2.2, ends=0.2)
    engrave(pen, Path.line(end + 22, y - 9, RIGHT, y - 9), 2.2, ends=0.2)


def reading_leaf() -> Graphics:
    """All that stands still on the leaf."""
    pen = Graphics(*LEAF)
    pen.text_style(SERIF)
    draw_title(pen)
    heading(pen, "I.", "One string, several worlds.", 432)
    draw_initial(pen, "T", LEFT, 452, 98)
    passage(pen, "he World is tuned as one string, by a hand out of a cloud. The Sun at its half divides the material "
                 "part from the formal, and the stellar belt at d the planets from the Empyrean; curved inscriptions "
                 "bind distance to ratio. The letters and the steps are those of the plate. A line leads from each "
                 "letter to the place where the string is stopped to sound it, and beside it is the part of the "
                 "whole, from the head, that then sounds.",
            LEFT, 452, RIGHT - LEFT, 21.5, notch=(110, 100))
    draw_scale(pen)
    heading(pen, "II.", "Proportion becomes interval.", 1081)
    for interval in INTERVALS:
        draw_interval(pen, *interval)
    passage(pen, "The geometry above uses sounding-length ratios, and the part that sounds is red. Frequency runs "
                 "inversely to the vibrating length: half of the string trembles twice as fast as the whole.",
            LEFT, 1381, RIGHT - LEFT, 21.5)
    heading(pen, "III.", "A pluck, then quiet.", 1499)
    for partial in PARTIALS:
        draw_rest(pen, partial)
    draw_quiet(pen)
    draw_colophon(pen)
    return pen


def draw_title(pen):
    """The running head, a band of flowers and the title, each line of it smaller than the one above."""
    middle = (LEFT + RIGHT) / 2
    pen.text_align("right")
    write(pen, "Reading leaf", RIGHT, 66, 21, font_style="italic")
    pen.text_align("center")
    write(pen, "MVSICA MVNDANA", middle, 66, 22, letter_spacing=5)
    pen.text_align("left")
    engrave(pen, Path.line(LEFT, 80, RIGHT, 80), 1.6, ends=0.8)
    size = (RIGHT - LEFT) / 20
    for x in (LEFT, middle + 2 * size):
        flowers(pen, "abababab", x, 84 + size * 0.98, size)
        flowers(pen, "cdcdcdcd", x, 84 + size * 1.98, size)
    # The Sun has the middle of the band, as it has the half of the string.
    flowers(pen, "t", middle - 38, 84 + size + 27, 76)
    engrave(pen, Path.line(LEFT, 164, RIGHT, 164), 1.6, ends=0.8)
    pen.text_align("center")
    write(pen, "THE WORLD", middle + 6, 245, 76, letter_spacing=11)
    write(pen, "AS A STRING", middle + 5, 299, 43, RED, letter_spacing=10)
    write(pen, "A tuning hand outside the world.", middle, 341, 28, font_style="italic")
    pen.text_align("left")
    flowers(pen, "0", middle - 47, 393, 60)


def draw_initial(pen, letter, x, y, size):
    """An initial cut white out of a dark block, among flowers."""
    with pen.layer():
        pen.no_stroke()
        pen.fill(INK)
        pen.rect(x, y, size, size)
        with pen.layer(blend_mode="destination-out"):
            for row, names in enumerate(("abab", "cdcd", "abab", "cdcd")):
                flowers(pen, names, x + 4, y + 4 + (size - 8) * (row + 0.985) / 4, (size - 8) / 4, uneven=0)
        pen.text_align("center")
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(13)
        pen.stroke_linejoin("round")
        pen.text(letter, x + size / 2, y + size * 0.8, font_size=size * 0.88)
        with pen.layer(blend_mode="destination-out"):
            write(pen, letter, x + size / 2, y + size * 0.8, size * 0.88)
        pen.text_align("left")


def sounding():
    """The share of the string that sounds at each letter, from the steps between them."""
    step = {"T": Fraction(8, 9), "S": Fraction(243, 256)}
    return list(accumulate((step[name] for name in STEPS), lambda share, by: share * by, initial=Fraction(1)))


def draw_scale(pen):
    """The string divided at its letters, led across to a table of the regions and braced into three worlds."""
    head, foot = SCALE
    shares = sounding()
    row = (foot - head) / len(STEPS)
    string, edge = LEFT + 26, LEFT + 52
    letter, region, step_at, part = 196, 230, 402, 556

    # The neck: the cord from its nut to its foot, and the edge of the board hatched as the engraver has it.
    pen.no_fill()
    pen.stroke(INK)
    pen.stroke_width(1.4)
    pen.path(Path.polygon([(LEFT + 4, head - 8), (edge + 9, head - 8), (edge + 9, foot + 26), (LEFT + 4, foot + 26)]))
    pen.line(edge, head - 8, edge, foot + 26)
    pen.stroke_width(0.8)
    pen.path(brush.hatch(Path.rect(edge, head - 8, 9, foot - head + 34), 3.1, angle="-52deg"))
    cord(pen, (string, head - 8), (string, foot + 12))
    bridge(pen, string, foot, size=11)

    for index, (name, share) in enumerate(zip(LETTERS, shares)):
        at, line = head + (foot - head) * float(share), foot - row * index
        world = name in ("Γ", "C", "d", "gg")
        path = shapes.curve([(LEFT + 4, at), (edge + 9, at), (edge + 24, at + (line - at) * 0.08),
                             (letter - 28, line - (line - at) * 0.08), (letter - 13, line)])
        if world:
            engrave(pen, path, 1.7, ends=0.8)
            engrave(pen, Path.line(letter + 15, line, part - 82, line), 1.5, ends=0.8)
        else:
            dotted(pen, path, 0.95)
            dotted(pen, Path.line(region + 63 if name == "G" else letter + 15, line, part - 82, line), 0.95)
        pen.text_align("center")
        write(pen, name, letter, line + 7, 23)
        pen.text_align("right")
        write(pen, f"{share.numerator} : {share.denominator}" if index else "1", part, line + 6, 18.5)
    pen.text_align("left")
    for index, (step, name) in enumerate(zip(STEPS, REGIONS)):
        line = foot - row * index - 9.5
        if name in SIGNS:
            sign(pen, name, region, line - 14.5, 17)
        if name:
            write(pen, name, region + (32 if name in SIGNS else 0), line, 20, font_style="italic")
        write(pen, "Tonus" if step == "T" else "Semiton.", step_at, line, 16, RED if step == "S" else INK,
              font_style="italic")
    flowers(pen, "t", region - 7, foot - row * 7 + 11, 32, RED)
    write(pen, "Sol", region + 32, foot - row * 7 + 6, 20, font_style="italic")
    write(pen, "Terra", region, foot + 20, 20, font_style="italic")

    for name, low, high, meaning in WORLDS:
        top, bottom = foot - row * high + 3, foot - row * low - 3 + (22 if low == 0 else 0)
        brace(pen, part + 14, top, bottom)
        middle = (top + bottom) / 2
        write(pen, name, part + 42, middle - 10, 28, RED, font_style="italic")
        passage(pen, meaning, part + 42, middle - 3, RIGHT - part - 42, 18, text_align="left", line_height=1.12)


def brace(pen, x, top, bottom):
    """A brace that gathers what is to its left, thick where a pen would press."""
    middle, half = (top + bottom) / 2, (bottom - top) / 2
    reach = min(half * 0.5, 22)
    for way in (-1, 1):
        engrave(pen, Path.from_svg(f"M {x} {middle + way * half} C {x + 13} {middle + way * half}, "
                                   f"{x + 7} {middle + way * reach * 1.6}, {x + 7} {middle + way * reach} "
                                   f"C {x + 7} {middle + way * reach * 0.35}, {x + 11} {middle + way}, "
                                   f"{x + 18} {middle}"), 3.4, ends=0.25)


def draw_interval(pen, x, ratio, name, proportion, share):
    """A string across a circle, the part of it that sounds in red and bowed out, under the proportion on a curve."""
    y, radius, half = 1213, 107, 76
    left, right = x - half, x + half
    stop = left + 2 * half * float(share)

    dotted(pen, shapes.circle(radius=radius, x=x, y=y), 1.3)
    engrave(pen, shapes.circle(radius=half, x=x, y=y), 1.5, ends=0.9)
    pen.no_fill()
    pen.stroke(INK)
    pen.stroke_width(0.75)
    lower = shapes.sector(start=0, end=pi, radius=half, x=x, y=y)
    hollow = shapes.sector(start=0, end=pi, radius=half * 0.93, x=x - 5, y=y - 3)
    with pen.layer(clip=lower):
        pen.path(brush.hatch(lower, 3.6, angle="-38deg", jitter=0.3))
        with pen.layer(blend_mode="destination-out"):
            pen.no_stroke()
            pen.fill(INK)
            pen.path(hollow)

    bow = np.linspace(0, 1, 60)
    span, lift = stop - left, 30 * np.sin(pi * bow)
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(0.8)
    across = np.arange(left + 4, stop - 2, 3.4)
    rise = 30 * np.sin(pi * (across - left) / span)
    pen.lines(np.stack([across, y - rise, across, np.full(len(across), y - 3)], axis=1))
    dotted(pen, Path.polygon(np.stack([left + span * bow, y - lift], axis=1), closed=False), 1.3, RED, dash=(3, 2.4))
    cord(pen, (stop, y), (right, y), 4.4)
    cord(pen, (left, y), (stop, y), 4.8, RED)
    for part in range(1, share.denominator):
        pen.stroke(INK)
        pen.stroke_width(1.1)
        at = left + 2 * half * part / share.denominator
        pen.line(at, y - 6, at, y + 6)
    bridge(pen, stop, y + 3, size=11)
    pen.text_align("center")
    write(pen, ratio, x, y + 50, 31)
    write(pen, name, x, y + radius + 40, 31, font_style="italic")
    pen.fill(INK)
    pen.text_style(font_size=20, font_style="italic")
    pen.text_on_path(old(proportion),
                     shapes.sector(start="180deg", end="360deg", inner_radius=1, radius=half, x=x, y=y),
                     "50%", text_anchor="middle", baseline_shift=10)
    pen.text_style(font_size=17.5, font_style="italic", letter_spacing=1.7)
    pen.text_on_path(old(f"{share.numerator} of {share.denominator} parts sound{'s' if share.numerator == 1 else ''}"),
                     shapes.sector(start="180deg", end="0deg", inner_radius=1, radius=radius, x=x, y=y),
                     "50%", text_anchor="middle", baseline_shift=9)
    pen.text_style(SERIF, font_style="normal", letter_spacing=0)
    pen.text_align("left")


def wave(partial, y, height, samples=160):
    """The line of a partial along the leaf, thrown so far from its rest."""
    along = np.linspace(0, 1, samples)
    return np.stack([BESIDE[0] + (BESIDE[1] - BESIDE[0]) * along, y - height * np.sin(partial * pi * along)], axis=1)


def draw_rest(pen, partial):
    """The room a partial swings in, hatched between its two extremes, its cord at rest and its nodes."""
    y = DOWN[partial]
    left, right = BESIDE
    across = np.arange(left + 3, right - 1, 4.0)
    reach = SWING[1] * np.abs(np.sin(partial * pi * (across - left) / (right - left)))
    pen.no_fill()
    pen.stroke(INK)
    pen.stroke_width(0.6)
    pen.lines(np.stack([across, y - reach, across, y + reach], axis=1))
    for way in (-1, 1):
        dotted(pen, Path.polygon(wave(partial, y, way * SWING[1]), closed=False), 1.1, dash=(3.4, 2.8))
    for end in BESIDE:
        engrave(pen, Path.line(end, y - 21, end, y + 21), 4.4, ends=0.5)
    ordinal, meaning, name = PARTIALS[partial]
    write(pen, f"{partial} : 1", LEFT, y - 2, 30)
    write(pen, ordinal, LEFT, y + 18, 18, font_style="italic")
    write(pen, meaning, right + 20, y - 6, 19)
    write(pen, name, right + 20, y + 17, 18.5, RED, font_style="italic")


def second_at(second):
    """How far across the leaf a second after the pluck stands on the rule."""
    return BESIDE[0] + (BESIDE[1] - BESIDE[0]) * second / EVERY


def draw_quiet(pen):
    """A rule of the seconds from one pluck to the next, hatched the closer the louder the string is."""
    y, tall = QUIET
    left, right = BESIDE
    seconds = np.linspace(0, EVERY, 2000)
    cut = np.cumsum([motion.decay(second, FADE) for second in seconds])
    cut /= cut[-1]
    strokes = second_at(np.interp((np.arange(58) + 0.5) / 58, cut, seconds))
    pen.no_fill()
    pen.stroke(INK)
    pen.stroke_width(0.95)
    pen.lines(np.stack([strokes + 2, np.full(58, y - tall), strokes - 2, np.full(58, y)], axis=1))
    for edge in (y - tall, y):
        engrave(pen, Path.line(left, edge, right, edge), 1.9, ends=0.9)
    pen.text_align("center")
    for second in range(EVERY + 1):
        x = second_at(second)
        longer = 10 if second % 3 == 0 else 5
        engrave(pen, Path.line(x, y - (tall if second % 3 == 0 else 0), x, y + longer), 1.7, ends=0.9)
        write(pen, str(second), x, y + 26, 16)
    pen.text_align("left")
    write(pen, "Seconds", LEFT, y - 6, 23)
    write(pen, "from the pluck", LEFT, y + 14, 17, font_style="italic")
    whole, over = divmod(FADE, 1)
    spoken = f"{'no one two three four five six seven eight nine ten'.split()[int(whole)]} seconds"
    passage(pen, f"In {spoken}{' and a half' if over == 0.5 else ''} it is fallen to "
                 f"{100 * motion.decay(FADE, FADE):.0f} parts of 100.",
            right + 20, y - tall - 16, RIGHT - right - 20, 18, font_style="italic", text_align="left", line_height=1.12)


def draw_second(pen, since):
    """The bridge that stands on the rule of seconds at the second the pluck has come to."""
    x, (y, tall) = second_at(since), QUIET
    engrave(pen, Path.line(x, y - tall, x, y), 2.6, RED, ends=0.9)
    pen.path(Path.polygon([(x, y - tall), (x + 6, y - tall - 13), (x - 6, y - tall - 13)]))


def draw_colophon(pen):
    """What the engraving is from, and what the leaf is made of."""
    middle = (LEFT + RIGHT) / 2
    engrave(pen, Path.line(LEFT, 1900, RIGHT, 1900), 1.8, ends=0.8)
    pen.text_align("center")
    write(pen, "ROBERT FLVDD  ·  VTRIVSQVE COSMI HISTORIA  ·  1617", middle, 1927, 19, letter_spacing=2)
    write(pen, "Engraving, curved type & harmonic motion.", middle, 1950, 19, font_style="italic")
    pen.text_align("left")


def lay_sheet(pen, width, height, seed, **paper):
    """A sheet of paper cut by hand, lying on two more of the same."""
    top = cut_edge(width, height, seed + 2)
    pen.no_stroke()
    for index, (color, by) in enumerate((("#b8ab8a", 9), ("#c9bd9c", 4))):
        with pen.state(), pen.layer(shadow=(9, 15, 26, "#020403d0") if index == 0 else (3, 4, 7, "#02040390")):
            pen.translate(by, by - 1)
            pen.fill(color)
            pen.path(cut_edge(width, height, seed + index))
    pen.fill("#d8ccab")
    with pen.layer(shadow=(3, 4, 7, "#02040390")):
        pen.path(top)
    with pen.layer(clip=top):
        pen.image(shader(PAPER, seed=seed, **paper), 0, 0, width, height)


def plate_in(window):
    """What of the scan is seen in a window of the plate, given as shares of it: left, top, width and height."""
    left, top, width, height = np.multiply(window, (*PLATE, *PLATE))
    seen = Graphics(width, height)
    seen.image(SCAN, -left, -top, *PLATE)
    return seen


def press(plate, window, sounds=0, partial=1, loudness=0, first=0, third=0):
    """The engraving in a window of its plate, printed without its cord, or the cord alone as a partial throws it."""
    return shader(PRESS, plate, scan=(SCAN.width, SCAN.height), cord=CORD.ravel(), window=window, sounds=sounds,
                  partial=partial, loudness=loudness, first=first, third=third)


def still_picture():
    """All that never moves, as one picture: the cloth, the two sheets, the engraving but for its cord, and the leaf."""
    pen = Graphics(*PAGE)
    pen.text_style(SERIF)
    with pen.state():
        pen.translate(*SHEET_AT)
        lay_sheet(pen, *SHEET, 1, mark=(40, 184, 1262, 1890), type_over=(260, 1160), pressed=1, gutter=1)
        pen.image(press(plate_in((0, 0, 1, 1)), (0, 0, 1, 1)), *CORNER, *PLATE)
    with pen.state():
        pen.translate(*LEAF_AT)
        lay_sheet(pen, *LEAF, 4, mark=(0, 0, 1, 1), type_over=(0, 1), pressed=0, gutter=0)
        pen.image(shader(LETTERPRESS, reading_leaf()), 0, 0, *LEAF)
    write(pen, "Robert Fludd, the World as a string.", 66, 2128, 23, "#b9b594", font_style="italic")
    return shader(TABLE, pen)


def caption(partial):
    """What is written under the engraving, and under the drawn partials, while a partial sounds."""
    under, beneath = Graphics(PLATE[0], 40), Graphics(LEAF[0], 40)
    for pen in (under, beneath):
        pen.text_style(SERIF)
    write(under, "A living string: the cord of the engraving, plucked.", 30, 28, 25, font_style="italic")
    under.text_align("right")
    write(under, f"The {PARTIALS[partial][0]} partial,  {partial} : 1.", 1149, 28, 25, RED, font_style="italic")
    write(beneath, f"Partial {partial}; its nodes remain still as the string moves.", BESIDE[0], 28, 20,
          font_style="italic")
    return shader(LETTERPRESS, under), shader(LETTERPRESS, beneath)


@sketch(size=PAGE, capture_at=0.36, tags=("Studies/Manuscripts", "Typography/Curved", "Motion/Waves"))
class FluddMonochord:
    def setup(self):
        self.strip = plate_in(WINDOW)
        self.still = still_picture()
        self.captions = {partial: caption(partial) for partial in PARTIALS}

    def draw(self):
        pen = self.context.canvas
        plucks, since = divmod(self.context.clock.time, EVERY)
        partial = 1 + int(plucks) % len(PARTIALS)
        loudness = motion.decay(since, FADE)
        under, beneath = self.captions[partial]
        pen.image(self.still, 0, 0, *PAGE)
        with pen.state():
            pen.translate(*SHEET_AT)
            self.draw_cord(pen, partial, loudness)
            pen.image(under, CORNER[0], 1900, PLATE[0], 40)
        with pen.state():
            pen.translate(*LEAF_AT)
            pen.image(beneath, 0, 1737, LEAF[0], 40)
            self.draw_partials(pen, partial, loudness)
            draw_second(pen, since)

    def swing(self, partial):
        """How far a partial is through its swing, from -1 to 1."""
        return np.sin(self.context.clock.time * PITCH * partial)

    def draw_cord(self, pen, partial, loudness):
        """The engraved cord, thrown by a partial with a little of the one three times as high in it, and its nodes."""
        left, top, width, height = np.multiply(WINDOW, (*PLATE, *PLATE))
        throw = SWING[0] / PRINTED * loudness
        pen.image(press(self.strip, WINDOW, sounds=1, partial=partial, loudness=loudness,
                        first=throw * self.swing(partial), third=0.19 * throw * self.swing(3 * partial)),
                  CORNER[0] + left, CORNER[1] + top, width, height)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(2.2)
        for still in range(1, partial):
            pen.circle(*(STRING[0] + (STRING[1] - STRING[0]) * still / partial), 11)

    def draw_partials(self, pen, partial, loudness):
        """The cord of each partial between its nodes: the one that sounds in red as it swings, the others at rest."""
        for each, y in DOWN.items():
            sounds = each == partial
            height = SWING[1] * loudness * self.swing(each) if sounds else 0
            engrave(pen, Path.polygon(wave(each, y, height), closed=False), 4 if sounds else 1.8,
                    RED if sounds else INK, ends=0.8)
            for still in np.linspace(*BESIDE, each + 1)[1:-1]:
                pen.fill("#e6dcc3")
                pen.stroke(INK)
                pen.stroke_width(1.6)
                pen.circle(still, y, 5)
