"""The Great Pavement at Westminster, laid in cut stone, glass and brass while you watch, with a ledger slab beside it.

One band loops five roundels and crosses itself between them, a quincunx,
on a square turned on its point. Four great roundels fill the corners the
square leaves, and a border runs twenty more round the whole, five to a
corner, held by bands of their own. Every piece is an outline of its own,
cut to fit its field, with a joint of mortar round it: a tessera of a
tiling, a length of fillet, a square of the band, a lozenge of a roundel, a
slab of the Purbeck between them, a letter.

It goes down in the order such a floor is laid. The lines are struck on the
bare mortar with cord and compass. The Purbeck slabs are set round them,
then the roundels from the middle outward, the small stones likewise, the
band once round, and the brass letters one at a time: the date and the
makers round the edge, the age of the world round the turned square, and
round the onyx what the floor claims to be. Last it is rubbed down and
polished. From then on the light of a window goes over it every eight
seconds, and each stone, set a hair out of true, breaks it its own way.

The ledger shows the same lines with what each comes to, a piece of every
quarry with how many the floor took of it, and the sum its letters hold.
Beside this file, `pavement.json` holds the quarries with their two tones,
and the words.

EDIT THESE FIRST
  cosmati/pavement.json: the tones of a quarry in `quarries`, the brass letters in `inscription`.
  QUADRANTS, CORNERS, PANELS: the tiling of every field, its size and its stones.
  ORBITING, GREAT, ROSETTES: how the roundels round the middle, in the corners and in the border are cut.
  LAYING: when each part of the floor goes down, in seconds.
  JOINT, TILT, EVENNESS: how wide the mortar is, how far a stone lies out of true and how alike two of one quarry are.
  LIGHT_EVERY, THROW: how long the light takes to cross, and how far aside a leaning stone sends it.
"""

import json
from math import acos, ceil, cos, degrees, hypot, pi, sin, sqrt, tau
from pathlib import Path as File

import numpy as np

from sigil import Graphics, Path, brush, motion, paths, shapes, sketch
from sigil.compositor import shader
from sigil.text import layout

WORDS = json.loads((File(__file__).with_suffix("") / "pavement.json").read_text())
QUARRIES, INK = WORDS["quarries"], WORDS["ink"]
LOMBARDIC, BOOK = "Luminari, 'Zapf Dingbats', serif", "'Plantagenet Cherokee', Palatino, serif"

WIDTH, HEIGHT, MARGIN = 1240, 800, 40
# The setting-out, in units from the pavement's corner.
SIDE, MIDDLE = 720, 360
STRIP, BORDER = 30, 100  # how far in the strip of letters ends, and the border
LANE = (STRIP + BORDER) / 2  # the line the border's roundels and panels stand on
FILLET, GAP = 2.5, 12  # the marble edge of every field, and the Purbeck left between two of them
PANEL, PANEL_DEPTH, BORDER_ROUNDEL, BORDER_LOOP = 176, 50, 24, 28.5
PITCH = (MIDDLE - PANEL / 2 - LANE + 25) / 3
ONYX, RING, LOOP = 50, 68, 76  # the roundel in the middle, its lettered ring, and the band's loop round both
ORBIT, SATELLITE, SATELLITE_LOOP = 150, 34, 42
BAND, BORDER_BAND = 13, 6
GREAT_ROUNDEL = 54
NEAR = BORDER + (MIDDLE - BORDER) * (2 - 2 ** 0.5) / 2  # a great roundel touches all three sides of its corner alike
REACH = MIDDLE - BORDER - GAP * 2 ** 0.5  # from the middle to a point of the turned square

JOINT, TILT, EVENNESS = 0.75, 0.13, 0.8
THROW = 260  # how far aside, in units, a stone that leans as far as one can throws the light
LAYING = dict(struck=(0, 1.0), slabs=(0.75, 1.25), roundels=(1.1, 2.4), fields=(1.9, 3.1), band=(2.5, 4.2),
              letters=(3.7, 5.3), rubbed=(4.7, 5.8))
LIGHT_EVERY, LIGHT_FROM = 8, 2.4
CLOCK = 6.4  # what a setting-time of 1 stands for, in seconds
STONES = [*QUARRIES, "touch", "brass"]
TONES = {**{name: (told["hi"], told["lo"]) for name, told in QUARRIES.items()},
         "touch": ("#33312c", "#1c1b18"), "brass": ("#dcc07a", "#8f7338")}
OCHRE, LIME, SUN = "#8e3b22", "#ddd3bb", "#ffeccb"


CHANCE = """
fn chance(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(chance(i), chance(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(chance(i + vec2<f32>(0.0, 1.0)), chance(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
fn cloud(p: vec2<f32>) -> f32 { return noise(p) * 0.5 + noise(p * 2.13 + 7.1) * 0.3 + noise(p * 4.41 + 3.7) * 0.2; }
fn turned(p: vec2<f32>, angle: f32) -> vec2<f32> {
    return vec2<f32>(p.x * cos(angle) + p.y * sin(angle), p.y * cos(angle) - p.x * sin(angle));
}
"""
# What each stone is, worked out once for the whole floor: its colour, and in the fourth number how well it takes a
# polish.
STONE = CHANCE + """
// A crystal in some of the squares of a lattice, a slab `slender` times as long as it is thick: how far it covers a
// point, and a number it keeps.
fn crystal(p: vec2<f32>, size: f32, share: f32, slender: f32) -> vec2<f32> {
    let cell = floor(p / size);
    let kept = chance(cell + 3.0);
    let aside = vec2<f32>(chance(cell + 17.0), chance(cell + 31.0)) - 0.5;
    let from_middle = p - (cell + 0.5 + aside * 0.62) * size;
    let lying = abs(turned(from_middle, kept * 6.28));
    let long = size * (0.14 + 0.26 * chance(cell + 7.0));
    let away = max(lying.x - long, lying.y - long / slender);
    return vec2<f32>(select(0.0, 1.0 - smoothstep(-0.2, 0.3, away), chance(cell) < share), kept);
}
// The section of a snail shell: whorls round a middle, each thinner than the one outside it.
fn shell(p: vec2<f32>, size: f32, share: f32) -> f32 {
    let cell = floor(p / size);
    let wide = size * (0.26 + 0.2 * chance(cell + 7.0));
    let out = turned(p - (cell + 0.5) * size, chance(cell + 3.0) * 6.28) * vec2<f32>(1.0, 1.0 + chance(cell + 5.0));
    let far = length(out) / wide;
    let whorl = abs(fract(far * 2.0 - atan2(out.y, out.x) / 6.283) - 0.5) * 2.0;
    return select(0.0, smoothstep(0.62, 0.95, whorl) * (1.0 - smoothstep(0.85, 1.0, far)), chance(cell) < share);
}
fn vein(p: vec2<f32>, fine: f32) -> f32 {
    return pow(1.0 - abs(2.0 * cloud(p + 2.0 * cloud(p * 0.7)) - 1.0), fine);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    // At a joint a pixel holds something of two stones, and what it says is neither: the nearest whole one is asked.
    let here = vec2<i32>(uv * frame.resolution);
    var piece = textureLoad(input0, here, 0);
    let covered = piece.a;
    for (var side = 0; side < 8 && piece.a < 0.996; side++) {
        let step = vec2<i32>(vec2<f32>(1.45) * vec2<f32>(cos(f32(side) * 0.785398), sin(f32(side) * 0.785398)));
        let beside = textureLoad(input0, here + step, 0);
        if beside.a > piece.a + 0.002 { piece = beside; }
    }
    if covered < 0.004 { return vec4<f32>(0.0); }
    piece = piece / piece.a;
    let kind = i32(piece.r * 16.0);
    let p = uv * frame.resolution / frame.pixel_ratio;
    // Every piece is sawn from its own place in the block, and lies its own way.
    let q = turned(p, piece.g * 25.0) + piece.g * vec2<f32>(913.0, 571.0);
    let light = params.lit[kind].rgb;
    let dark = params.shade[kind].rgb;
    var color = mix(dark, light, 0.5);
    var polish = 0.5;
    if kind == 0 {  // porphyry: a purple paste, thick with small pale crystals
        color = mix(dark, light, 0.25 + 0.6 * cloud(q * 0.12));
        let small = crystal(q, 1.7, 0.62, 1.7);
        let large = crystal(q + 40.0, 3.6, 0.3, 1.5);
        color = mix(color, mix(color, vec3<f32>(0.80, 0.63, 0.57), 0.62), max(small.x * 0.75, large.x));
        color *= 1.0 - 0.45 * crystal(q + 90.0, 2.3, 0.3, 1.2).x;
        polish = 1.0;
    } else if kind == 1 {  // green porphyry: long pale crystals that lie across one another
        color = mix(dark, light, 0.1 + 0.55 * cloud(q * 0.15)) * vec3<f32>(0.90, 0.98, 0.88);
        let first = crystal(q, 2.7, 0.9, 2.6);
        let second = crystal(q + 1.7, 3.9, 0.8, 3.0);
        let third = crystal(q + 60.0, 1.8, 0.6, 2.0);
        let laths = max(max(first.x * (0.6 + 0.4 * first.y), second.x * (0.55 + 0.45 * second.y)), third.x * 0.45);
        color = mix(color, vec3<f32>(0.62, 0.70, 0.52), laths * 0.55);
        polish = 1.0;
    } else if kind == 2 {  // giallo antico: yellow, cut through by veins of a redder earth
        color = mix(dark, light, 0.35 + 0.85 * cloud(q * 0.09));
        color = mix(color, vec3<f32>(0.56, 0.36, 0.20), 0.5 * vein(q * 0.05, 9.0) + 0.2 * vein(q * 0.16 + 9.0, 12.0));
        color = mix(color, vec3<f32>(0.95, 0.87, 0.66), 0.35 * smoothstep(0.62, 0.8, cloud(q * 0.13 + 30.0)));
        polish = 0.75;
    } else if kind == 3 {  // white marble: sugar-grained, a grey vein now and then
        color = mix(dark, light, 0.45 + 0.45 * cloud(q * 0.2));
        color = mix(color, vec3<f32>(0.50, 0.50, 0.50), 0.42 * vein(q * vec2<f32>(0.03, 0.075), 8.0));
        color *= 0.98 + 0.05 * chance(floor(q * 1.6));
        polish = 0.6;
    } else if kind == 4 {  // onyx: laid down in waves about a hollow, honey and cream by turns, lit from within
        let from_middle = (p - params.hollow) * vec2<f32>(1.0, 1.2);
        let warp = vec2<f32>(noise(p * 0.028), noise(p * 0.028 + 50.0)) - 0.5;
        let far = length(from_middle + warp * 46.0) + 5.0 * noise(p * 0.09);
        let band = far * 0.052;
        let wave = 0.5 + 0.5 * sin(band * 6.283);
        let fine = 0.5 + 0.5 * sin(band * 47.0 + 1.6 * noise(p * 0.12));
        color = mix(vec3<f32>(0.56, 0.37, 0.19), light, smoothstep(0.0, 0.7, wave + 0.25 * (fine - 0.5)));
        color = mix(color, vec3<f32>(0.88, 0.80, 0.62), 0.6 * smoothstep(0.6, 1.0, wave) + 0.12 * fine);
        color = mix(color, vec3<f32>(0.45, 0.24, 0.12), 0.6 * vein(p * 0.026 + 14.0, 22.0));
        color *= 0.86 + 0.26 * exp(-far * far / 1500.0) + 0.1 * (cloud(p * 0.16) - 0.5);
        polish = 0.95;
    } else if kind == 5 {  // Purbeck marble: no marble but a limestone, packed with pond snails
        color = mix(dark, light, 0.42 + 0.8 * cloud(q * 0.035)) * vec3<f32>(1.02, 1.0, 0.96);
        let shells = max(shell(q, 5.2, 0.8), max(shell(q + 91.3, 7.4, 0.6), 0.8 * shell(q * 1.02 + 40.7, 3.6, 0.7)));
        color = mix(color, vec3<f32>(0.70, 0.67, 0.58), shells * 0.46 * smoothstep(0.34, 0.66, cloud(q * 0.04 + 60.0)));
        color *= 1.0 - 0.28 * smoothstep(0.55, 0.8, cloud(q * 0.21 + 20.0));
        polish = 0.34;
    } else if kind < 9 {  // glass: opaque, poured on a slab, with a stream in it and the pits of its bubbles
        let hue = light / max(light.r, max(light.g, light.b));
        color = mix(dark, light, 0.35 + 0.8 * noise(q * vec2<f32>(0.07, 0.6))) * mix(vec3<f32>(1.0), hue, 0.3) * 1.02;
        color *= 1.0 + 0.35 * crystal(q, 1.9, 0.12, 1.0).x;
        polish = 0.92;
    } else if kind == 9 {  // black Tournai limestone: a few white fossils, a hair of calcite
        color = mix(dark, light, 0.2 + 0.9 * cloud(q * 0.02));
        let fossils = 0.42 * crystal(q, 13.0, 0.03, 6.0).x;
        color = mix(color, vec3<f32>(0.42, 0.41, 0.38), fossils + 0.4 * vein(q * 0.004, 700.0));
        polish = 0.5;
    } else {  // brass: cast, filed one way and rubbed
        color = mix(dark, light, 0.45 + 0.5 * noise(q * vec2<f32>(0.12, 1.7)));
        polish = 1.0;
    }
    color *= params.evenness + (1.0 - params.evenness) * 2.0 * piece.b;
    // The arris of a piece is ground off a little.
    color *= mix(0.72, 1.0, smoothstep(0.35, 1.0, covered));
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), polish);
}
"""
# The floor as it stands at a moment, and the light on it. `input0` is the stone, `input1` how each piece lies and when
# it is set, `input2` what is struck on the mortar under them and `input3` what is written over them.
LIGHT = CHANCE + """
// A window of two lancets under a round, `soft` at its edges: how much of its light comes to a point, in units of a
// lancet.
fn window(p: vec2<f32>, soft: f32) -> f32 {
    let light = vec2<f32>(abs(p.x) - 0.62, p.y);
    let head = length(vec2<f32>(abs(light.x), max(-light.y - 1.6, 0.0)) * vec2<f32>(1.0, 0.8));
    let sill = 1.0 - smoothstep(3.0 - soft * 2.0, 3.0 + soft * 2.0, p.y);
    let lancet = (1.0 - smoothstep(0.5 - soft, 0.5 + soft, head)) * sill;
    let away = p - vec2<f32>(0.0, -2.75);
    let foil = length(away) - 0.62 - 0.07 * cos(6.0 * atan2(away.y, away.x));
    // Lead between the panes, and an iron bar across at every fourth.
    let pane = abs(fract(vec2<f32>(p.x + p.y * 0.72, p.x - p.y * 0.72) * 2.6) - 0.5);
    let lead = 1.0 - 0.5 * smoothstep(0.40 - soft, 0.5, max(pane.x, pane.y));
    let bar = smoothstep(0.03, 0.03 + soft, abs(fract(p.y * 0.9) - 0.5));
    return max(lancet, 1.0 - smoothstep(-soft, soft, foil)) * lead * (0.35 + 0.65 * bar);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let time = frame.time;
    let from_middle = p - params.middle;
    let outside = max(abs(from_middle.x), abs(from_middle.y)) > params.middle.x - params.margin + 0.5;

    // The bed: lime and sand drawn level with a long board, whose passes show.
    let passes = noise(p * vec2<f32>(0.006, 0.16)) * 0.5 + noise(p * vec2<f32>(0.011, 0.55) + 7.0) * 0.3;
    let board = passes + cloud(p * 0.018) * 0.4;
    let grit = 0.24 * chance(floor(p * 1.6)) - 0.3 * step(0.985, chance(floor(p * 0.7) + 9.0));
    var color = params.mortar.rgb * (1.25 + 0.42 * board) * (0.86 + grit);
    // The joints are floated full when the stones are rubbed, and that hides the lines.
    let floated = smoothstep(params.rubbed.x, params.rubbed.y, time);
    color *= 1.0 - 0.36 * floated;
    let lines = sample(input2, uv);
    if !outside { color = color * (1.0 - lines.a * (1.0 - floated)) + lines.rgb * (1.0 - floated); }

    // A stone comes down the last of its way in the time of `drop`, so while one is falling it is looked for up the way
    // it came.
    var at = uv;
    var lies = sample(input1, uv);
    if time < params.finished {
        lies = vec4<f32>(0.0);
        for (var step = 0; step < 6; step++) {
            let height = f32(step) / 5.0;
            let place = uv + height * height * vec2<f32>(5.0, 9.0) * frame.pixel_ratio / frame.resolution;
            let there = sample(input1, place);
            let since = (time - there.b / max(there.a, 0.01) * params.clock) / params.drop;
            // At no height it lies, from when it comes down on; higher up it is met only as it goes by.
            let met = select(abs(since - 1.0 + height) < 0.1, since > 0.9, step == 0);
            if there.a > 0.5 && met {
                at = place;
                lies = there;
            }
        }
    }
    let stone = sample(input0, at);
    if lies.a > 0.0 {
        let lean = (lies.rg / lies.a - 0.5) * 2.0;
        // Rubbed with sand and water from the middle outward, a stone goes from dusty to deep.
        let far = length(from_middle) / (params.middle.x * 1.42);
        let work = (time - params.rubbed.x) / (params.rubbed.y - params.rubbed.x);
        let rubbed = select(smoothstep(0.0, 0.25, work * 1.25 - far), 1.0, outside);
        let grey = dot(stone.rgb, vec3<f32>(0.3, 0.55, 0.15));
        let dusty = mix(stone.rgb, vec3<f32>(grey), 0.22) * 0.92 + 0.06;
        let deep = pow(max(mix(vec3<f32>(grey), stone.rgb, 1.2), vec3<f32>(0.0)), vec3<f32>(1.14)) * 1.08;
        var laid = mix(dusty, deep, rubbed) * (1.0 + 0.22 * dot(lean, vec2<f32>(-0.6, -0.8)));

        // The window over the floor, thrown long by a low light. The floor has settled a little, and no two stones lie
        // alike.
        let crossed = fract((time - params.light_from) / params.light_every);
        let settled = vec2<f32>(cloud(p * 0.011), cloud(p * 0.011 + 40.0)) - 0.5;
        var thrown = p - vec2<f32>(-190.0 + 1620.0 * crossed, 400.0) + lean * params.aside + settled * 90.0;
        thrown = turned(thrown, 0.24) / vec2<f32>(86.0, 128.0);
        let up = smoothstep(params.light_from - 0.6, params.light_from + 0.6, time);
        let shone = window(thrown, mix(0.34, 0.07, stone.a)) * up;
        let glow = exp(-dot(thrown, thrown * vec2<f32>(0.32, 0.055)));
        let gloss = stone.a * mix(0.25, 1.0, rubbed);
        let tint = mix(vec3<f32>(1.0), params.sun.rgb, glow);
        let gain = (0.94 + glow * 0.46) * (1.0 + 0.95 * shone * (0.25 + 0.75 * gloss)) * tint;
        laid = laid * gain / (1.0 + laid * max(gain - 1.0, vec3<f32>(0.0)) * 0.8);
        laid += (1.0 - laid) * params.sun.rgb * shone * 0.10 * gloss * gloss;
        color = mix(color, laid, smoothstep(0.1, 1.0, lies.a));
    }
    if outside { color = color * (1.0 - lines.a) + lines.rgb; }
    let written = sample(input3, uv);
    color = color * (1.0 - written.a) + written.rgb;
    // The far ends of the choir stand in the dark.
    color *= 1.0 - 0.34 * smoothstep(0.35, 1.15, length((uv - vec2<f32>(0.36, 0.46)) * vec2<f32>(1.15, 1.0)) * 1.5);
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


# Pieces. A piece is the corners of its outline, an array of a row (x, y) each.


def shrunk(piece, joint=JOINT):
    """A piece with half a joint taken off all round."""
    return np.array(paths.offset(Path.polygon(piece), -joint / 2, miterlimit=20).points())


def trimmed(pieces, region, inside=True, least=1.6):
    """The pieces cut to what a region covers, or to what it leaves, with the splinters thrown away."""
    whole, crossed = [], []
    for piece in pieces:
        around = (*piece, *(piece + np.roll(piece, 1, 0)) / 2)  # its corners, and the middles of its sides
        untouched = all(region.contains(x, y) is inside for x, y in around)
        (whole if untouched else crossed).append(piece)
    if crossed:
        cut = (paths.intersect if inside else paths.subtract)(Path.polygons(crossed), region)
        whole += [np.array(piece.points()) for piece in cut.subpaths() if abs(piece.area()) > least]
    return whole


def turned(corners, angle):
    return np.asarray(corners) @ [[cos(angle), sin(angle)], [-sin(angle), cos(angle)]]


def frame(corners, width, length=38):
    """A fillet along the inside of a straight-sided field, mitred at its corners and cut to lengths."""
    corners = np.asarray(corners, float)
    inner = np.array(paths.offset(Path.polygon(corners), -width, miterlimit=20).points())
    inner = np.array([min(inner, key=lambda point: hypot(*(point - corner))) for corner in corners])
    for start, end, inner_start, inner_end in zip(corners, np.roll(corners, -1, 0), inner, np.roll(inner, -1, 0)):
        across = inner_start - start
        way = (end - start) / hypot(*(end - start))
        across = across - way * (across @ way)
        parts = max(1, round(hypot(*(end - start)) / length))
        cuts = [(start, inner_start), *((start + (end - start) * part / parts,) * 2 for part in range(1, parts)),
                (end, inner_end)]
        cuts = [(outer, inside if place in (0, parts) else inside + across)
                for place, (outer, inside) in enumerate(cuts)]
        for (a, b), (c, d) in zip(cuts, cuts[1:]):
            yield shrunk([a, c, d, b])


class Course:
    """A closed line that pieces are laid along: a place on it is how far along, and how far across to its left."""

    def __init__(self, points):
        self.points = np.asarray(points, float)
        closed = np.vstack([self.points, self.points[:1]])
        steps = np.diff(closed, axis=0)
        self.reached = np.concatenate([[0], np.cumsum(np.hypot(*steps.T))])
        self.length, self.closed = self.reached[-1], closed
        ways = steps / np.hypot(*steps.T)[:, None]
        ways = ways + np.roll(ways, 1, 0)
        self.ways = np.vstack([ways, ways[:1]]) / np.hypot(*ways.T).mean()
        self.path = Path.polygon(self.points)

    @classmethod
    def ring(cls, x, y, radius):
        angles = np.arange(240) * tau / 240 - pi / 2
        return cls(np.column_stack([x + radius * np.cos(angles), y + radius * np.sin(angles)]))

    def at(self, along, across):
        along, across = np.broadcast_arrays(np.asarray(along, float) % self.length, across)
        place = [np.interp(along, self.reached, self.closed[:, axis]) for axis in (0, 1)]
        way = [np.interp(along, self.reached, self.ways[:, axis]) for axis in (0, 1)]
        size = np.hypot(*way)
        return np.stack([place[0] + across * way[1] / size, place[1] - across * way[0] / size], -1)

    def lengths(self, low, high, length, samples=4):
        """A strip of the band, between two distances across it, in equal lengths that bend with the line."""
        parts = max(3, round(self.length / length))
        starts = np.arange(parts)[:, None] * self.length / parts
        along = starts + np.linspace(JOINT / 2, self.length / parts - JOINT / 2, samples)
        return np.concatenate([self.at(along, low), self.at(along[:, ::-1], high)], 1), starts[:, 0]

    def repeated(self, corners, step):
        """One small piece, its corners in shares of a step along and in units across, at every step."""
        parts = max(3, round(self.length / step))
        starts = np.arange(parts)[:, None] * self.length / parts
        corners = np.asarray(corners, float)
        return self.at(starts + corners[:, 0] * self.length / parts, corners[:, 1]), starts[:, 0]


def belt(circles):
    """The line of a band run round circles by turns, ``(x, y, radius, sense)``, straight from each to the next."""
    middles = np.array([complex(x, y) for x, y, *_ in circles])
    radii, senses = np.array([circle[2:] for circle in circles]).T
    apart, lean = np.roll(middles, -1) - middles, np.roll(senses * radii, -1) - senses * radii
    ways = apart / (np.sqrt(abs(apart) ** 2 - lean ** 2) + 1j * lean)
    leaves, comes = np.angle(-1j * senses * ways), np.angle(-1j * senses * np.roll(ways, 1))
    points = []
    for middle, radius, sense, start, end in zip(middles, radii, senses, comes, leaves):
        swept = (end - start) * sense % tau
        points.append(middle + radius * np.exp(1j * (start + sense * np.linspace(0, swept, ceil(swept * radius) + 2))))
    points = np.concatenate(points)
    return Course(np.column_stack([points.real, points.imag]))


# Tilings: the two steps one is repeated by, and what stands at every step, each piece with its stone.


def tile(steps, *pieces):
    return np.array(steps, float), [(shrunk(corners), stone) for corners, stone in pieces]


def triangle(x, y, side, up=True):
    rise = side * 0.75 ** 0.5
    if up:
        return [(x, y + rise), (x + side / 2, y), (x + side, y + rise)]
    return [(x, y), (x + side, y), (x + side / 2, y + rise)]


def triangles(side, colored, ground):
    """Equal triangles, three stones by turns pointing up and one between them."""
    rise = side * 0.75 ** 0.5
    up = [(triangle(turn * side, 0, side), stone) for turn, stone in enumerate(colored)]
    return tile([(3 * side, 0), (1.5 * side, rise)], *up,
                *((triangle((turn + 0.5) * side, 0, side, up=False), ground) for turn in range(3)))


def sieve(side, first, second, ground):
    """A triangle with a triangle taken out of its middle, and out of each of the three that leaves another."""
    rise = side * 0.75 ** 0.5
    pieces = [(triangle(side / 4, rise / 2, side / 2, up=False), first)]
    for x, y in (0, rise / 2), (side / 2, rise / 2), (side / 4, 0):
        pieces.append((triangle(x + side / 8, y + rise / 4, side / 4, up=False), second))
        for right, down in (0, rise / 4), (side / 4, rise / 4), (side / 8, 0):
            pieces.append((triangle(x + right, y + down, side / 4), ground))
    swapped = {first: second, second: first}
    # The triangles that point down are the same cut, turned over, their two stones changed about.
    down = [(np.multiply(corners, (1, -1)) + (side / 2, rise), swapped.get(stone, stone)) for corners, stone in pieces]
    return tile([(side, 0), (side / 2, rise)], *pieces, *down)


def wheels(side, first, second, ground):
    """Hexagons cut into six triangles, two stones by turns, and a triangle of a third between them."""
    rise = side * 0.75 ** 0.5
    round_about = [(cos(turn * tau / 6) * side, sin(turn * tau / 6) * side) for turn in range(7)]
    cut = [([(0, 0), *round_about[turn:turn + 2]], second if turn % 2 else first) for turn in range(6)]
    between = [(np.add(triangle(0, 0, side, up=up), shift), ground)
               for up, shift in ((True, (side / 2, 0)), (False, (side / 2, -rise)))]
    return tile([(2 * side, 0), (side, 2 * rise)], *cut, *between)


def lozenged(side, *stones):
    """Hexagons cut into three lozenges, a stone for each way they lie."""
    corner = [(cos(turn * tau / 6 + pi / 6) * side, sin(turn * tau / 6 + pi / 6) * side) for turn in range(6)]
    cut = [([(0, 0), corner[turn], corner[turn + 1], corner[(turn + 2) % 6]], stone)
           for turn, stone in zip((0, 2, 4), stones)]
    return tile([(side * sqrt(3), 0), (side * sqrt(3) / 2, side * 1.5)], *cut)


def chequer(half, first, second):
    """Squares on their points, two stones by turns."""
    square = np.array([(0, -half), (half, 0), (0, half), (-half, 0)])
    return tile([(2 * half, 0), (0, 2 * half)], (square, first), (square + half, second))


def quartered(side, plain, set_in, ground):
    """Squares by turns whole, and holding a square on its point with a triangle in each corner."""
    pieces = []
    for x, y in (0, 0), (side, side):
        pieces.append(([(x, y), (x + side, y), (x + side, y + side), (x, y + side)], plain))
    half = side / 2
    for x, y in (side, 0), (0, side):
        points = [(x + half, y), (x + side, y + half), (x + half, y + side), (x, y + half)]
        ends = [(x + side, y), (x + side, y + side), (x, y + side), (x, y)]
        pieces.append((points, set_in))
        pieces += [([points[turn], ends[turn], points[(turn + 1) % 4]], ground) for turn in range(4)]
    return tile([(2 * side, 0), (0, 2 * side)], *pieces)


def octagons(edge, first, second, eye, between):
    """Octagons cut into eight about an eye, two stones by turns, with a square on its point where four meet."""
    apart, outer = edge * (1 + sqrt(2)), edge / 2 / sin(pi / 8)
    ring = np.array([(cos(angle), sin(angle)) for angle in (np.arange(9) + 0.5) * pi / 4])
    pieces = [(ring[:8] * outer * 0.36, eye)]
    for turn in range(8):
        side = ring[turn:turn + 2] * outer
        pieces.append(([*side, *side[::-1] * 0.36], second if turn % 2 else first))
    half = edge / sqrt(2)
    pieces.append((np.array([(0, -half), (half, 0), (0, half), (-half, 0)]) + apart / 2, between))
    return tile([(apart, 0), (0, apart)], *pieces)


def hourglasses(side, first, second):
    """Squares cut along both diagonals, the two stones changing places from each to the next."""
    pieces = []
    for column, line in (0, 0), (1, 0), (0, 1), (1, 1):
        x, y = column * side, line * side
        middle, ends = (x + side / 2, y + side / 2), [(x, y), (x + side, y), (x + side, y + side), (x, y + side)]
        pieces += [([middle, ends[turn], ends[(turn + 1) % 4]], (first, second)[(turn + column + line) % 2])
                   for turn in range(4)]
    return tile([(2 * side, 0), (0, 2 * side)], *pieces)


# The turned square from its upper right side round, the corners from the upper left, and the panels from the top.
QUADRANTS = [sieve(34, "porphyry", "giallo", "marble"), triangles(13, ("porphyry", "serpentine", "giallo"), "marble"),
             wheels(12.5, "serpentine", "giallo", "marble"), lozenged(9.6, "porphyry", "marble", "serpentine")]
CORNERS = [chequer(7, "serpentine", "marble"), quartered(12.5, "porphyry", "giallo", "marble"),
           octagons(10.5, "serpentine", "giallo", "red", "marble"), hourglasses(14.5, "porphyry", "marble")]
PANELS = [chequer(5.6, "porphyry", "giallo"), hourglasses(12.5, "serpentine", "giallo"),
          lozenged(7.2, "porphyry", "giallo", "marble"), quartered(10, "porphyry", "red", "giallo")]


# Outlines of what is set into a roundel, as shares of its radius.


def lozenges(count, inner, outer, start=0.0, width=0.84):
    """A ring of lozenges that point outward, each ``width`` of its share of the ring wide at its waist."""
    waist, middle = pi / count * width, (inner + outer) / 2
    return around(count, [(inner, 0), (middle, -waist), (outer, 0), (middle, waist)], start)


def rays(count, eye, notch, outer, start=0.0):
    """A star cut into its rays, each from the eye out to its tip."""
    half = pi / count
    return around(count, [(eye, -half), (notch, -half), (outer, 0), (notch, half), (eye, half)], start)


def teeth(count, inner, outer, start=0.0):
    """A ring of triangles that stand on the inner edge."""
    return around(count, [(inner, -pi / count), (outer, 0), (inner, pi / count)], start)


def petals(count, inner, outer, start=0.0, width=0.9):
    """A ring of leaves, pointed at both ends."""
    share = np.linspace(0, 1, 9)
    bow = pi / count * width * np.sin(share * pi)
    side = np.column_stack([inner + (outer - inner) * share, bow])
    return around(count, [*side, *(side[-2:0:-1] * (1, -1))], start)


def around(count, corners, start):
    """A piece given by radius and angle, set round a middle ``count`` times."""
    radius, angle = np.array(corners).T
    angle = angle + start + tau / count * np.arange(count)[:, None]
    return list(np.stack([radius * np.cos(angle), radius * np.sin(angle)], 2))


def disc(radius=1.0, sides=0):
    turns = np.arange(sides or 96) * tau / (sides or 96) - pi / 2
    return [np.column_stack([radius * np.cos(turns), radius * np.sin(turns)])]


# Round the middle: how many sides, 0 for a circle, and the stones of the roundel, its ring of lozenges and its eye.
ORBITING = [(0, "porphyry", "giallo", "turquoise"), (6, "serpentine", "marble", "red"),
            (7, "porphyry", "marble", "cobalt"), (8, "serpentine", "giallo", "red")]
# In the corners: a roundel's stone, and each set of pieces let into it with its stone.
GREAT = [
    ("porphyry", (rays(8, 0.31, 0.45, 0.80), "giallo"), (disc(0.27), "red")),
    ("serpentine", (lozenges(10, 0.36, 0.80), "marble"), (disc(0.32), "porphyry")),
    ("porphyry", (rays(6, 0.32, 0.46, 0.80, -pi / 2), "serpentine"), (disc(0.27, 6), "giallo")),
    ("serpentine", (lozenges(16, 0.55, 0.82, width=0.7), "giallo"), (lozenges(8, 0.16, 0.5, 0.39), "turquoise")),
]
# In the border: five ways to cut a roundel, each at four counts, so that no two of the twenty are alike.
ROSETTES = [lambda count: [(lozenges(count, 0.42, 0.84), 0), (disc(0.30), 1)],
            lambda count: [(teeth(count, 0.60, 0.86), 0), (teeth(count, 0.52, 0.30, pi / count), 0), (disc(0.22), 1)],
            lambda count: [(rays(count, 0.30, 0.44, 0.86), 0), (disc(0.24), 1)],
            lambda count: [(petals(count, 0.24, 0.86), 0), (disc(0.16), 1)],
            lambda count: [(teeth(count, 0.42, 0.62), 0), (lozenges(count, 0.66, 0.90, pi / count, 0.6), 0),
                           (disc(0.32), 1)]]
COUNTS = (8, 6, 10, 12)


# The floor: every piece drawn twice, once as what it is cut from and once as how it lies and when it is set.


class Floor:
    """Pieces of stone as two drawings of numbers, which the programs below read, and how many each quarry gave."""

    def __init__(self, seed):
        self.cut_from, self.lies = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
        self.chance = np.random.default_rng(seed)
        self.counted = dict.fromkeys(STONES, 0)
        self.first = dict.fromkeys(STONES, CLOCK)
        for pen in (self.cut_from, self.lies):
            pen.no_stroke()
            pen.stroke_linejoin("round")
            pen.translate(MARGIN, MARGIN)

    def lay(self, pieces, stone, when, tilt=TILT, thickened=0.0):
        """Sets pieces of a stone, each from its own place in the quarry, at one moment or at one for each."""
        pieces = list(pieces)
        moments = np.broadcast_to(when, len(pieces))
        slabs, tones = self.chance.uniform(0, 1, len(pieces)), self.chance.beta(2, 2, len(pieces))
        leans = np.clip(0.5 + self.chance.normal(0, tilt, (len(pieces), 2)) / 2, 0, 1)
        for piece, moment, slab, tone, lean in zip(pieces, moments, slabs, tones, leans):
            outline = piece if isinstance(piece, Path) else Path.polygon(piece)
            for pen, numbers in ((self.cut_from, ((STONES.index(stone) + 0.5) / 16, slab, tone)),
                                 (self.lies, (*lean, min(moment / CLOCK, 1)))):
                pen.fill(numbers)
                if thickened:
                    pen.stroke(numbers)
                    pen.stroke_width(thickened)
                pen.path(outline)
                pen.no_stroke()
        if pieces:
            self.counted[stone] += len(pieces)
            self.first[stone] = min(self.first[stone], float(moments.min()))

    def sink(self, *outlines, grown=0.0):
        """Cuts beds down to the mortar, for what is to be set in them."""
        for pen in (self.cut_from, self.lies):
            with pen.layer(blend_mode="destination-out"):
                pen.fill("black")
                if grown:
                    pen.stroke("black")
                    pen.stroke_width(2 * grown)
                for outline in outlines:
                    pen.path(outline)
                pen.no_stroke()

    def field(self, region, tiling, origin, turn=0.0):
        """Covers a region with a tiling from an origin, each piece cut to fit, from the middle of the floor outward."""
        steps, pieces = tiling
        left, top, width, height = region.bounds()
        box = np.array([(left, top), (left + width, top), (left, top + height), (left + width, top + height)])
        reached = turned(box - origin, -turn) @ np.linalg.inv(steps)
        (first, up), (last, down) = np.floor(reached.min(0)) - 2, np.ceil(reached.max(0)) + 3
        places = np.stack(np.mgrid[first:last, up:down], -1).reshape(-1, 2) @ steps
        for corners, stone in pieces:
            set_down = turned(places[:, None] + corners, turn) + origin
            low, high = set_down.min(1), set_down.max(1)
            near = np.all((high > (left, top)) & (low < (left + width, top + height)), 1)
            cut = trimmed(set_down[near], region)
            if cut:
                middles = np.array([piece.mean(0) for piece in cut])
                self.lay(cut, stone, outward(middles, *LAYING["fields"]))


def outward(places, start, stop):
    """When each of several places is come to by work that goes from the middle of the floor outward."""
    away = np.hypot(*(np.asarray(places) - MIDDLE).T) / (MIDDLE * sqrt(2))
    # Of two hands side by side one is always a little ahead.
    ahead = 0.05 * np.sin(np.asarray(places)[:, 0] * 91.7)
    return start + (stop - start) * np.clip(away + ahead, 0, 1)


def turned_about(side, corners):
    """A place in the upper left of the pavement, turned to another of its four sides."""
    return turned(np.asarray(corners, float) - MIDDLE, side * pi / 2) + MIDDLE


def circle(x, y, radius):
    return Path.polygon(disc(radius)[0] + (x, y))


# The parts of the pavement, each from the middle outward.


def slabs(floor):
    """The Purbeck everything is set into, cut into slabs that part where the figure lets them."""
    # The border parts between its second roundel and its third, and beside the panel.
    beyond = [LANE + 1.5 * PITCH, MIDDLE - PANEL / 2 - 8]
    border = [0, STRIP, *beyond, *(SIDE - line for line in reversed(beyond)), SIDE - STRIP, SIDE]
    rows = [0, STRIP, BORDER, MIDDLE - 97, MIDDLE + 97, SIDE - BORDER, SIDE - STRIP, SIDE]
    pieces = []
    # The slab in the middle is left out, for the band and what it holds take all of it.
    for top, bottom in zip(rows, rows[1:]):
        across = rows if BORDER <= top < SIDE - BORDER else border
        pieces += [shrunk([(left, top), (right, top), (right, bottom), (left, bottom)], 0.9)
                   for left, right in zip(across, across[1:])
                   if not (left < MIDDLE < right and top < MIDDLE < bottom)]
    floor.lay(pieces, "purbeck", outward([piece.mean(0) for piece in pieces], *LAYING["slabs"]), tilt=TILT / 2)
    for inset in (STRIP, BORDER):
        edge = np.array([(inset, inset), (SIDE - inset, inset), (SIDE - inset, SIDE - inset), (inset, SIDE - inset)])
        inner = edge + np.sign(MIDDLE - edge) * FILLET
        floor.sink(paths.subtract(Path.polygon(edge), Path.polygon(inner)))
        floor.lay(frame(edge, FILLET, 46), "marble", LAYING["slabs"][1])


def fields(floor, band):
    """The small stones: four tilings in the turned square, four in the corners, and a panel to each side."""
    at = LAYING["fields"][0]
    figure = paths.offset(band.path, (BAND + JOINT) / 2, linejoin="round")
    # The turned square comes to a point on each axis, where a fillet parts one tiling from the next.
    points = [(MIDDLE, MIDDLE - REACH), (MIDDLE + REACH, MIDDLE), (MIDDLE, MIDDLE + REACH), (MIDDLE - REACH, MIDDLE)]
    floor.sink(paths.subtract(Path.polygon(points), figure))
    floor.lay(frame(points, FILLET), "marble", at)
    inner = REACH - FILLET * sqrt(2)
    for index, tiling in enumerate(QUADRANTS):
        right, foot = MIDDLE + 1.6, MIDDLE - 1.6
        quarter = turned_about(index, [(right, foot - inner + 3.2), (right + inner - 3.2, foot), (right, foot)])
        floor.field(paths.subtract(Path.polygon(quarter), figure), tiling, origin=(MIDDLE, MIDDLE))
        spine = turned_about(index, [(MIDDLE - 1.2, MIDDLE - inner + 3), (MIDDLE + 1.2, MIDDLE - inner + 3),
                                     (MIDDLE + 1.2, MIDDLE - ORBIT), (MIDDLE - 1.2, MIDDLE - ORBIT)])
        floor.lay(trimmed([spine], figure, inside=False), "marble", at)
    # Inside each loop of the band, where it narrows to the crossing, are the smallest triangles.
    lobes = paths.offset(paths.union(band.path), -(BAND + JOINT) / 2)
    fours = [circle(*turned_about(side, (MIDDLE, MIDDLE - ORBIT)), SATELLITE_LOOP - BAND / 2) for side in range(4)]
    wedges = paths.subtract(lobes, circle(MIDDLE, MIDDLE, LOOP - BAND / 2), *fours)
    floor.sink(wedges)
    floor.field(wedges, triangles(7, ("red", "porphyry", "serpentine"), "marble"), origin=(MIDDLE, MIDDLE))
    near, reach = BORDER + GAP, MIDDLE - BORDER - 2 * GAP - GAP * 2 ** 0.5
    for index, tiling in enumerate(CORNERS):
        corner = turned_about(index, [(near, near), (near + reach, near), (near, near + reach)])
        great = circle(*turned_about(index, (NEAR, NEAR)), GREAT_ROUNDEL + JOINT)
        floor.sink(Path.polygon(corner))
        floor.lay(trimmed(frame(corner, FILLET), great, inside=False), "marble", at)
        region = paths.subtract(paths.offset(Path.polygon(corner), -FILLET - JOINT / 2, miterlimit=20), great)
        floor.field(region, tiling, origin=tuple(turned_about(index, (NEAR, NEAR))), turn=index * pi / 2)
    for index, tiling in enumerate(PANELS):
        left, top = MIDDLE - PANEL / 2, LANE - PANEL_DEPTH / 2
        right, bottom = left + PANEL, top + PANEL_DEPTH
        panel = turned_about(index, [(left, top), (right, top), (right, bottom), (left, bottom)])
        floor.sink(Path.polygon(panel))
        floor.lay(frame(panel, FILLET), "marble", at)
        floor.field(paths.offset(Path.polygon(panel), -FILLET - JOINT / 2, miterlimit=20), tiling,
                    origin=tuple(turned_about(index, (MIDDLE, LANE))), turn=index * pi / 2)


def roundel(floor, x, y, radius, stone, *sets, when, sides=0, teethed=None):
    """A disc or a polygon in a marble rim, with pieces let into it, and small triangles round it in two stones."""
    outline = disc(radius, sides)[0] + (x, y)
    floor.sink(Path.polygon(outline), grown=JOINT / 2)
    if sides:
        floor.lay(frame(outline, FILLET * 0.8, 99), "marble", when)
    else:
        floor.lay(Course.ring(x, y, radius).lengths(0, -FILLET, 15)[0], "marble", when)
    inside = radius - FILLET - JOINT / 2
    if teethed:
        deep = 6.5
        ring = Course.ring(x, y, inside)
        inward, out = [(0.06, 0), (0.94, 0), (0.5, 0.6 - deep)], [(0.56, -deep), (1.44, -deep), (1, -0.6)]
        for corners, each in zip((inward, out), teethed):
            floor.lay(ring.repeated(corners, 9.4)[0], each, when)
        inside -= deep + JOINT
    floor.lay([outline_of * inside + (x, y) for outline_of in disc(1, sides)], stone, when, tilt=TILT / 2)
    for pieces, each in sets:
        placed = [piece * inside + (x, y) for piece in pieces]
        floor.sink(Path.polygons(placed), grown=JOINT * 0.6)
        floor.lay(placed, each, when)


def roundels(floor):
    """From the middle outward: the onyx, the four about it, the four great ones and the border's twenty."""
    start, stop = LAYING["roundels"]
    floor.sink(circle(MIDDLE, MIDDLE, RING))
    ring = Course.ring(MIDDLE, MIDDLE, RING - 0.4)
    floor.lay(ring.lengths(0, ONYX - RING + 1.6, 74)[0], "purbeck", start, tilt=TILT / 2)
    floor.lay(disc(ONYX) + np.array((MIDDLE, MIDDLE)), "onyx", start, tilt=0)
    for index, (sides, stone, course, eye) in enumerate(ORBITING):
        x, y = turned_about(index, (MIDDLE, MIDDLE - ORBIT))
        ring = lozenges(sides or 12, 0.38, 0.86, -pi / 2)
        roundel(floor, x, y, SATELLITE, stone, (ring, course), (disc(0.30, sides), eye), sides=sides,
                when=start + 0.2 + 0.1 * index)
    for index, (stone, *sets) in enumerate(GREAT):
        x, y = turned_about(index, (NEAR, NEAR))
        rim = ("marble", "porphyry") if stone == "serpentine" else ("marble", "serpentine")
        roundel(floor, x, y, GREAT_ROUNDEL, stone, *sets, when=start + 0.6 + 0.1 * index, teethed=rim)
    for index in range(20):
        x, y = border_places(index // 5)[index % 5]
        stone = ("porphyry", "serpentine")[index % 2]
        sets = ROSETTES[index % 5](COUNTS[(index // 5 + index % 5) % 4])
        inlaid = ("marble", "giallo")[index % 2], ("turquoise", "red", "cobalt")[index % 3]
        roundel(floor, x, y, BORDER_ROUNDEL, stone, *((pieces, inlaid[which]) for pieces, which in sets),
                when=start + 1 + 0.015 * index)


def border_places(corner):
    """The five roundels held together at a corner of the border, along one side to the corner and down the next."""
    first, second = LANE + PITCH, LANE + 2 * PITCH
    return turned_about(corner, [(LANE, second), (LANE, first), (LANE, LANE), (first, LANE), (second, LANE)])


def quincunx():
    """The one line of the great band: round the middle and out to each of the four, over and back."""
    return belt([circle for side in range(4) for circle in
                 ((MIDDLE, MIDDLE, LOOP, 1), (*turned_about(side, (MIDDLE, MIDDLE - ORBIT)), SATELLITE_LOOP, -1))])


def chain(corner):
    """The line of a corner's band: along its five roundels by turns on either side, and back."""
    places = border_places(corner)
    return belt([(*places[index], BORDER_LOOP, 1 - 2 * (index % 2)) for index in (0, 1, 2, 3, 4, 3, 2, 1)])


def lay_band(floor, line, wide, stones, start, stop):
    """A band of two fillets with squares on their points between, laid once along, over and under itself by turns."""
    # `paths.weave` draws a band in strokes. Here each of its pieces is an outline, so those that go under are cut.
    ground, square, edge = stones
    lean = wide * 0.14
    half, inside = wide / 2, wide / 2 - lean - JOINT * 0.6
    tall = JOINT * 0.45
    step = 2 * inside
    courses = [(line.lengths(half, half - lean, 5 * wide / 6), edge),
               (line.lengths(lean - half, -half, 5 * wide / 6), edge),
               (line.repeated([(0.07, 0), (0.5, inside), (0.93, 0), (0.5, -inside)], step), square),
               (line.repeated([(0.57, inside), (1.43, inside), (1, tall)], step), ground),
               (line.repeated([(0.57, -inside), (1, -tall), (1.43, -inside)], step), ground)]
    floor.sink(brush.ribbon(line.path, wide + JOINT))
    crossed = paths.crossings(line.path, width=wide)
    for (pieces, along), stone in courses:
        moments, kept, when = start + (stop - start) * along / line.length, [], []
        for piece, place, moment in zip(pieces, along, moments):
            left = [piece]
            for crossing in crossed:
                away = abs((place - crossing.under.distance + line.length / 2) % line.length - line.length / 2)
                if away < 2.5 * wide:
                    left = trimmed(left, brush.ribbon(crossing.over.patch, wide + 1.6 * JOINT), inside=False)
            kept += left
            when += [moment] * len(left)
        floor.lay(kept, stone, when)


def letters(floor, line, places, start, stop, thick=0.5):
    """Brass letters let into the stone one after another, each in a bed cut to its outline."""
    outlines = [line.outline(glyph).transformed(placed.transform.coefficients)
                for glyph, placed in zip(line.glyphs, places) if line.outline(glyph).segments()]
    floor.sink(*outlines, grown=0.55 + thick / 2)
    floor.lay(outlines, "brass", np.linspace(start, stop, len(outlines)), tilt=TILT * 1.6, thickened=thick)


# The verses round the turned square give the age of the world: each of nine lives three times as long as the last.
VERSES = ["SI LECTOR POSITA PRVDENTER CVNCTA REVOLVAT HIC FINEM",
          "PRIMI MOBILIS INVENIET SEPES TRINA CANES ET EQVOS",
          "HOMINESQVE SVBADDAS CERVOS ET CORVOS AQVILAS IMMANIA",
          "CETE MVNDVM QVODQVE SEQVENS PREEVNTIS TRIPLICAT ANNOS"]
LIVES = ["sepes hedge", "canis dog", "equus horse", "homo man", "cervus stag", "corvus raven", "aquila eagle",
         "cete whale", "mundus world"]


def inscriptions(floor):
    """The three texts in brass: round the edge, round the turned square and round the onyx."""
    start, stop = LAYING["letters"]
    third = (stop - start) / 3
    for side in range(4):
        begins = side * third / 4
        words = layout(WORDS["inscription"]["sides"][side], font_family=LOMBARDIC, font_size=17, letter_spacing="0.2em")
        edge = Path.polygon(turned_about(side, [(0, 21), (SIDE, 21)]), closed=False)
        letters(floor, words, words.on_path(edge, "50%", text_anchor="middle"), start + begins,
                start + begins + third / 2)
        # The channel runs between the fillet of the turned square and that of the corner; the letters stand in its
        # middle.
        out = REACH + GAP * sqrt(2) - 5.2
        run = turned_about(side, [(MIDDLE - out, MIDDLE), (MIDDLE, MIDDLE - out)])
        unit = layout(VERSES[side], font_family=LOMBARDIC, font_size=1, letter_spacing="0.04em").width
        size = 0.9 * out * sqrt(2) / unit
        words = layout(VERSES[side], font_family=LOMBARDIC, font_size=size, letter_spacing="0.04em")
        letters(floor, words, words.on_path(Path.polygon(run, closed=False), "50%", text_anchor="middle"),
                start + third + begins, start + third + begins + third / 2, thick=0.3)
    # The ring stops a little short of where its reading begins, at twelve o'clock.
    ring = shapes.sector(start=-pi / 2, end=1.5 * pi, inner_radius=1, radius=ONYX + 5.6, x=MIDDLE, y=MIDDLE)
    words, spacing = WORDS["inscription"]["ring"].strip(), 0.12
    # At a size of one unit, the run from the first letter to the last, without the spacing after it.
    run = layout(words, font_family=LOMBARDIC, font_size=1, letter_spacing=spacing).width - spacing
    size = 0.977 * ring.length() / run
    line = layout(words, font_family=LOMBARDIC, font_size=size, letter_spacing=spacing * size)
    letters(floor, line, line.on_path(ring), start + 2 * third, stop, thick=0.3)


# What is struck before a stone is laid.


def struck():
    """The lines the floor is laid to, in the order they are struck."""
    square = [(0, 0), (SIDE, 0), (SIDE, SIDE), (0, SIDE)]
    yield Path.polygon(square)
    yield Path.lines([(0, 0, SIDE, SIDE), (SIDE, 0, 0, SIDE), (MIDDLE, 0, MIDDLE, SIDE), (0, MIDDLE, SIDE, MIDDLE)])
    for inset in (STRIP, BORDER):
        yield Path.rect(inset, inset, SIDE - 2 * inset, SIDE - 2 * inset)
    yield shapes.regular_polygon(4, radius=REACH, x=MIDDLE, y=MIDDLE)
    for radius in (ONYX, LOOP, ORBIT):
        yield Path.circle(MIDDLE, MIDDLE, radius)
    for side in range(4):
        for radius in (SATELLITE, SATELLITE_LOOP):
            yield Path.circle(*turned_about(side, (MIDDLE, MIDDLE - ORBIT)), radius)
        yield Path.circle(*turned_about(side, (NEAR, NEAR)), GREAT_ROUNDEL)
    for side in range(4):
        for place in border_places(side):
            for radius in (BORDER_ROUNDEL, BORDER_LOOP):
                yield Path.circle(*place, radius)


def strike(pen, lines, reached):
    """Draws the lines one after another as far as a share of the work has come, each begun before the last is done."""
    pen.no_fill()
    for index, line in enumerate(lines):
        through = motion.clamp((reached * 1.25 - index / len(lines)) * 4)
        if through >= 1:
            pen.stroke_dasharray(None)
            pen.path(line)
        elif through:
            for part in line.subpaths():
                pen.stroke_dasharray([through * part.length(), part.length()])
                pen.path(part)
    pen.stroke_dasharray(None)


# The ledger beside the pavement: a slab of black Tournai, with brass and samples of the stones let into it.

LEFT, RIGHT = SIDE + 48, SIDE + 440
DRAWN = 180  # how wide the setting-out is drawn
FLOOR_SIDE = 298  # the side of the floor at Westminster, 24 feet 10 inches
# Where a stone was quarried, for those whose entry says something else.
WHENCE = {"porphyry": "Mons Porphyrites", "giallo": "Simitthus, Numidia", "purbeck": "Dorset; the slabs"}


def write(pen, words, x, y, size, width=None, color=LIME, family=BOOK, **style):
    """Letters cut in the slab and filled, from a top left corner; answers how far down they come."""
    lines = layout(words, width=width, font_family=family, font_size=size, **style)
    pen.fill(color)
    pen.text(lines, x, y)
    return y + lines.height


def brass(floor, words, x, baseline, size, thick=0.4, spacing="0.02em"):
    """A line of letters cast in brass and let into the slab; answers where it ends."""
    line = layout(words, font_family=LOMBARDIC, font_size=size, letter_spacing=spacing)
    letters(floor, line, line.on_path(Path.line(x, baseline, x + 600, baseline)), 0, 0, thick=thick)
    return x + line.width


def sample(index, x, y, half=16):
    """An outline for a sample of a stone: one of the ways the floor has it cut."""
    sides, start = ((48, 0), (4, 0), (6, 0), (4, pi / 4), (48, 0), (4, pi / 4),
                    (3, -pi / 2), (8, pi / 8), (6, pi / 6))[index]
    angles = start + np.arange(sides) * tau / sides
    return np.column_stack([x + half * np.cos(angles), y + half * np.sin(angles)])


def ground(floor):
    """The black slabs of the floor round the pavement, and the bed that is left in them for it."""
    near, end = SIDE + 14, WIDTH - MARGIN
    slabs = [[(near, -MARGIN), (end, -MARGIN), (end, HEIGHT), (near, HEIGHT)]]
    cuts = [-MARGIN, 104, 316, 528, near]
    slabs += [[(left, top), (right, top), (right, bottom), (left, bottom)]
              for left, right in zip(cuts, cuts[1:]) for top, bottom in ((-MARGIN, 0), (SIDE, HEIGHT))]
    slabs += [[(left, top), (right, top), (right, bottom), (left, bottom)]
              for top, bottom in ((0, 200), (200, 440), (440, SIDE)) for left, right in ((-MARGIN, 0), (SIDE, near))]
    floor.lay([shrunk(slab, 1) for slab in slabs], "touch", 0, tilt=TILT / 4)
    floor.sink(Path.rect(-JOINT, -JOINT, SIDE + 2 * JOINT, SIDE + 2 * JOINT))


def ledger(floor, pen):
    """What the slab beside the pavement says: its name, its lines, its quarries and the sum in its letters."""
    words, wide = WORDS["apparatus"], RIGHT - LEFT
    counted, first = dict(floor.counted), dict(floor.first)
    edge = [(LEFT - 20, 0), (RIGHT + 12, 0), (RIGHT + 12, SIDE), (LEFT - 20, SIDE)]
    floor.sink(paths.subtract(Path.polygon(edge), paths.offset(Path.polygon(edge), -2.4)), grown=0.3)
    floor.lay(frame(edge, 2.4, 120), "brass", 0)

    def heading(words, baseline):
        """A name in brass, and a hair of brass from it to the end of the line."""
        end = brass(floor, words.upper(), LEFT, baseline, 13, thick=0.25, spacing="0.07em")
        top, bottom = baseline - 4.4, baseline - 3.6
        floor.lay([[(end + 8, top), (RIGHT, top), (RIGHT, bottom), (end + 8, bottom)]], "brass", 0)

    write(pen, words["eyebrow"], LEFT, 18, 12.4, letter_spacing="0.04em")
    brass(floor, words["title"], LEFT - 2, 70, 47, thick=0.9)
    write(pen, words["lead"], LEFT, 91, 12.4)
    foot = write(pen, words["reading"], LEFT, 113, 12.2, wide, line_height="15.5px", text_wrap="pretty")

    drawn, beside = foot + 34, LEFT + DRAWN + 18
    heading(words["settingOut"], drawn - 14)
    write(pen, words["settingOutNote"], beside, drawn - 2, 10.8, RIGHT - beside, line_height="13.4px",
          text_wrap="pretty")
    figures = [("the side, in parts", f"{SIDE}"), ("one part, on the floor itself", f"{FLOOR_SIDE / SIDE:.2f} in"),
               ("the border", f"{BORDER}"), ("the turned square", f"{REACH * sqrt(2):.0f}"),
               ("the great roundels", f"{GREAT_ROUNDEL}"),
               ("the circle of the four", f"{ORBIT}"), ("the loops of the band", f"{LOOP}, {SATELLITE_LOOP}"),
               ("where it leaves a loop", f"{degrees(acos((LOOP + SATELLITE_LOOP) / ORBIT)):.1f}°")]
    for index, (name, figure) in enumerate(figures):
        line = drawn + DRAWN - 13.2 * (len(figures) - index)
        write(pen, name, beside, line, 11)
        write(pen, figure, RIGHT - layout(figure, font_family=BOOK, font_size=11).width, line, 11, color=INK["rule"])

    top = drawn + DRAWN + 42
    heading(words["key"], top - 17)
    for index, (quarry, told) in enumerate(QUARRIES.items()):
        x, y = LEFT + index % 3 * wide / 3, top + index // 3 * 42
        outline = sample(index, x + 16, y + 17)
        floor.sink(Path.polygon(outline), grown=JOINT)
        floor.lay([outline], quarry, first[quarry], tilt=0)
        write(pen, told["name"], x + 39, y - 1, 11.2)
        write(pen, WHENCE.get(quarry, told["source"]), x + 39, y + 11, 10.2, color=INK["ash"])
        write(pen, f"{counted[quarry]:,} cut", x + 39, y + 23, 10.2, color=INK["rule"])

    top += 3 * 42 + 34
    heading("The age of the world, in years", top - 18)
    for index, life in enumerate(LIVES):
        x = LEFT + index * (wide - 47) / (len(LIVES) - 1)
        latin, english = life.split()
        write(pen, latin, x, top - 5, 11.8, color=INK["rule"], family=LOMBARDIC)
        write(pen, english, x, top + 10, 10.6)
        write(pen, f"{3 ** (index + 1):,}", x, top + 22, 11.6)
    foot = write(pen, words["quote"], LEFT, top + 44, 11.6, wide, line_height="14.4px", text_wrap="pretty",
                 font_style="italic")
    write(pen, words["attribution"], LEFT, foot + 2, 10.2, color=INK["ash"])
    return drawn


def share(time, span):
    """How far a time is through a span, from 0 to 1."""
    start, stop = span
    return motion.clamp((time - start) / (stop - start))


@sketch(size=(WIDTH, HEIGHT), capture_at=6, pixel_ratio=2, tags=("Patterns/Tiling",))
class Cosmati:
    def setup(self):
        self.floor, self.words = Floor(1268), Graphics(WIDTH, HEIGHT)
        self.lines, self.reached = list(struck()), None
        self.bed = Graphics(WIDTH, HEIGHT)
        ground(self.floor)
        band = quincunx()
        slabs(self.floor)
        fields(self.floor, band)
        roundels(self.floor)
        lay_band(self.floor, band, BAND, ("porphyry", "giallo", "marble"), *LAYING["band"])
        for corner in range(4):
            lay_band(self.floor, chain(corner), BORDER_BAND, ("serpentine", "giallo", "marble"), *LAYING["band"])
        inscriptions(self.floor)
        self.words.translate(MARGIN, MARGIN)
        self.drawn = ledger(self.floor, self.words)
        lit, shade = zip(*(TONES[stone] for stone in STONES))
        self.stone = shader(STONE, self.floor.cut_from, lit=lit, shade=shade, evenness=EVENNESS,
                            hollow=(MARGIN + MIDDLE - 9, MARGIN + MIDDLE + 6))

    def draw(self):
        time = self.context.clock.time
        reached = share(time, LAYING["struck"])
        if reached != self.reached:
            self.reached = reached
            self.bed.clear()
            self.bed.translate(MARGIN, MARGIN)
            self.bed.stroke(OCHRE)
            self.bed.stroke_width(1.1)
            strike(self.bed, self.lines, reached)
            self.bed.translate(LEFT, self.drawn)
            self.bed.scale(DRAWN / SIDE)
            self.bed.stroke(INK["rule"])
            self.bed.stroke_width(0.7 * SIDE / DRAWN)
            strike(self.bed, self.lines, reached)
        return shader(LIGHT, self.stone, self.floor.lies, self.bed, self.words, mortar=INK["mortar"], sun=SUN,
                      middle=(MARGIN + MIDDLE, MARGIN + MIDDLE), margin=MARGIN, clock=CLOCK, drop=0.16,
                      finished=LAYING["letters"][1] + 0.3, rubbed=LAYING["rubbed"],
                      light_from=LIGHT_FROM, light_every=LIGHT_EVERY, aside=THROW)
