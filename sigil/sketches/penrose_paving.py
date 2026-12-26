"""A Penrose paving, laid while you watch in limestone and slate, inlaid with brass and steel that mirror the sky.

A forecourt seen from straight above. Ten thin half-rhombs meet at a brass
pin. Each generation cuts every half into smaller ones by the golden ratio:
the new joints are snapped in blue chalk on the stone, outward from the pin,
and sawn, and new setts are laid between them in the same order, each let
down onto the combed bed until it meets its shadow. After six cuts the court
is paved in two rhombs, a fat one of 72° in limestone, sawn and rubbed until
its shells stand out in nests of arcs, and a thin one of 36° in riven slate,
that never repeat.

Then the matching rules go in. On every sett an arc is cut round one corner
and filled with brass, and one round the opposite corner and filled with
steel. Each stops at its own sett's edge, and meets its like across every
joint. The strips lie flat and mirror what stands over them, seen from an eye
above the pin: blue sky, heaped clouds that go over, the white about the sun,
toward the head the crowns of trees, and toward the foot the front of a
building, dark window and pale stone by turns. Steel gives it back greyed and
a step darker than the limestone round it, but where the sun runs along its
brushing, and brass in its own colour. None is quite level, so a mirrored edge
jumps where it crosses a joint. The sun crosses from the morning side to the
evening side and back, rakes the shells and the clefts, and throws the edge of
each sett over the joint behind it. At the end plain setts are laid in place
of the inlaid ones, and the paving is gathered back into the sun it was cut
from.

Along the foot run the iron gratings of a drain, and behind them lies a
threshold of slate with its letters cut in a V, lit by the same sun: what the
two setts are, a register to which each generation adds its column, the line
each half is cut along, and a pattern of either sett let into the slab. The
register counts the setts that show in this court, but for the ten thin halves
the sun begins as, and gives the ratio of fat to thin among them and in the
whole sun, where it comes to the golden ratio.

EDIT THESE FIRST
  EDGE, GENERATIONS: a finished sett's side, and how many cuts lead to it.
  LIMESTONE, SLATE: the beds each rhomb is cut from, two tones a bed.
  JOINT, ARRIS, LIPPAGE: the mortar between two setts, how far their edges are eased, how far one stands over the next.
  HOLLOW, LIFT, TOOLING: how deep a joint is struck, how high a sett comes down from, how rough its face is.
  BRASS, STEEL: the metals of the two arcs, and how wide each strip is.
  SLAB, CUT, IRON, RUST: the threshold, a letter in it, the gratings of the drain and what the wet makes of them.
  MORTAR, CHALK, OCHRE: the bed, the snapped lines, iron stain.
  MORNING, NOON, EVENING: where the sun stands, how high in degrees, and its colour.
  SKY, SHADED: what lights a shadow, and its share of all the light.
  EYE, SETTLED: how high the metal is seen from, and how far a strip may lie out of level.
  ZENITH, HAZE, CLOUD, DRIFT: the sky that it mirrors, overhead and lower down, and how fast its clouds go over.
  TREES, LEAF: the trees along the head that it mirrors, how far over the court and how low in the sky, and their green.
  FRONT, HIGH, BAY, STOREY, FACED, GLASS: the building that it mirrors, how far off, how high and how divided.
  FIRST_CUT, CUT_EVERY, INLAID, LIFTED, GATHERED: when each thing is done, in seconds.
"""

import math

import numpy as np

from sigil import Graphics, Path, motion, sketch
from sigil.color import rgba
from sigil.compositor import shader
from sigil.io import image

WIDTH, HEIGHT = 1600, 1200
COURT_ENDS, THRESHOLD = 1022, 1044  # where the paving stops at the drain, and where the slabs along the foot begin
PIN = complex(WIDTH, COURT_ENDS) / 2
EDGE, GENERATIONS = 78, 6
JOINT, ARRIS, LIPPAGE = 2.0, 0.7, 0.45
HOLLOW, LIFT, TOOLING = 0.8, 16, 0.4
GOLDEN = (1 + math.sqrt(5)) / 2

FIRST_CUT, CUT_EVERY = 0.8, 1.8  # seconds: the sun alone, then a generation at a time
LAID = FIRST_CUT + GENERATIONS * CUT_EVERY
INLAID, LIFTED = (LAID + 1, LAID + 5), (30.5, 33)  # when the metal goes in, and when plain setts take its place
GATHERED, GATHER_EVERY = 36.4, 0.5
LOOP = 40

LIMESTONE = [("#e3ddd0", "#cfc8b8"), ("#dfd6c4", "#cabfa7"), ("#d5d3cc", "#bdbbb2"), ("#e2d9c5", "#cfc2a6")]
SLATE = [("#626b74", "#4c555e"), ("#70757a", "#575c60"), ("#666f69", "#4e5752"), ("#6b656c", "#524c54")]
SLAB, CUT, IRON, RUST = "#3d454c", "#adb5b6", "#35302e", "#6d452c"
MORTAR, CHALK, OCHRE = "#a39a8b", "#3a72d4", "#c2a075"
BRASS, STEEL = ("#c2a263", 8.0), ("#dfe2e4", 7.2)
MORNING, NOON, EVENING = ((-145, 17, "#fff0da"), (-90, 34, "#fff8ec"), (-31, 15, "#f9e1be"))
SKY, SHADED = "#a9bdd6", 0.3

EYE = 640  # over the pin
ZENITH, HAZE, CLOUD = "#5a86bd", "#b3c8de", "#f7f5f0"
FRONT, HIGH = 1290, 1500  # where the building at the foot stands, and how high
BAY, STOREY, FACED, GLASS = 170, 260, "#cdb996", "#2b323b"
TREES, LEAF = (900, 0.92), "#5b6653"  # how far the crowns stand over the court, and how low in the sky they reach
DRIFT, SETTLED = 0.02, 0.035

FACE = "Optima, 'Gill Sans', 'Avenir Next'"
FAT, THIN, SLABS, DRAIN = 0, 1, 2, 3  # what a stone is, as the program that lights it knows it

# What both programs read: chance, and how a place lies in the stone it is in. A stone is three rows of a list: two of
# its corners, the two facing them, and then its kind, its chance, its height and its turn.
GROUND = """
struct Ground { inside: f32, away: vec2<f32> }

fn chance(p: vec2<f32>) -> f32 {
    var q = fract(vec3<f32>(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(chance(i), chance(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(chance(i + vec2<f32>(0.0, 1.0)), chance(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
fn cloud(p: vec2<f32>) -> f32 { return noise(p) * 0.55 + noise(p * 2.13 + 7.0) * 0.3 + noise(p * 4.41 + 3.0) * 0.15; }

// How far inside its cell a place is, and which way the nearest edge lies. Facing sides of every stone are parallel.
fn ground(p: vec2<f32>, row: i32) -> Ground {
    let one = params.stones[row];
    let off = p - (one.xy + params.stones[row + 1].xy) / 2.0;
    let side = normalize(one.zw - one.xy);
    let next = normalize(params.stones[row + 1].xy - one.zw);
    let across = vec2<f32>(-side.y, side.x);
    let along = vec2<f32>(-next.y, next.x);
    let corner = (one.xy - params.stones[row + 1].xy) / 2.0;
    let far = vec2<f32>(dot(off, across), dot(off, along));
    let inside = abs(vec2<f32>(dot(corner, across), dot(corner, along))) - abs(far);
    if inside.x < inside.y { return Ground(inside.x, across * sign(far.x)); }
    return Ground(inside.y, along * sign(far.y));
}
"""

# A generation's stones as they come from the mason, under no light, and the gratings of the drain with them: their
# colour, or how their faces slope.
DRESSED = GROUND + """
fn turned(p: vec2<f32>, angle: f32) -> vec2<f32> {
    return vec2<f32>(p.x * cos(angle) + p.y * sin(angle), p.y * cos(angle) - p.x * sin(angle));
}

// What one square of a limestone holds, if anything: the edges of a shell laid down one after another as arcs about a
// hinge, a broken piece of one seen edge on, or the round of a stem. Out come how high it stands and how far a place is
// in it, 0 to 1. No two lie the same way.
fn shell(q: vec2<f32>, luck: f32, wide: f32, among: f32) -> vec2<f32> {
    let square = floor(q / wide);
    let key = square + luck + wide;
    if chance(key) > among { return vec2<f32>(0.0); }
    let half = wide * (0.10 + 0.36 * chance(key + 17.0) * chance(key + 18.0) + 0.05 * chance(key + 19.0));
    let strayed = (vec2<f32>(chance(key + 11.0), chance(key + 23.0)) - 0.5) * (wide - 2.0 * half);
    let at = turned(q - (square + 0.5) * wide - strayed, chance(key + 5.0) * 6.28);
    let sort = chance(key + 61.0);
    if sort < 0.24 {
        let off = abs(vec2<f32>(at.x + 0.5 * noise(at * 0.8 + luck), at.y));
        let within = (1.0 - smoothstep(0.25, 0.7, off.x)) * (1.0 - smoothstep(half * 0.7, half, off.y));
        return vec2<f32>(within, within * 0.8);
    }
    if sort < 0.34 {
        let ring = abs(length(at) - min(half * 0.45, 1.5));
        let within = 1.0 - smoothstep(0.25, 0.75, ring);
        return vec2<f32>(within, within);
    }
    let radius = half * (0.75 + 1.3 * chance(key + 31.0));
    let out = at + vec2<f32>(radius, 0.0);
    let far = length(out) - radius + 0.6 * noise(at * 0.7 + luck);
    let round = atan2(out.y, out.x) * radius;
    let narrow = 1.2 + 6.0 * chance(key + 41.0);
    let within = (1.0 - smoothstep(0.35, 1.0, (far * far * narrow + round * round) / (half * half)))
        * smoothstep(0.18, 0.5, noise(at * 0.9 + luck + 7.0));
    return vec2<f32>(within * (0.5 + 0.5 * sin(far * (4.4 - 0.2 * min(half, 8.0)))), within);
}
// Grit of them everywhere they are, valves among it and a whole shell now and then. They were washed together in
// drifts, so that one bed is full of them and the next has none.
fn nest(q: vec2<f32>, luck: f32) -> vec2<f32> {
    let full = smoothstep(0.35, 0.95, chance(vec2<f32>(luck, 12.0)));
    let drift = full * smoothstep(0.36, 0.66, noise(q * vec2<f32>(0.022, 0.05) + luck * 3.0));
    let grit = shell(q, luck, 6.5, drift * 0.75);
    let valve = shell(q + 3.0, luck + 40.0, 13.0, drift * 0.7);
    let whole = shell(q + 9.0, luck + 80.0, 29.0, drift * 0.35 + 0.02 * full);
    return max(max(grit * 0.75, valve), whole);
}

// The iron grating of the drain: two rows of slots with round ends, the second row half a step along, cast in
// lengths. Out comes how far a place is from a slot.
fn grating(at: vec2<f32>) -> f32 {
    let pitch = 4.6;
    let low = at.y > 11.0;
    let along = at.x + select(0.0, pitch / 2.0, low);
    let off = vec2<f32>((fract(along / pitch) - 0.5) * pitch, max(abs(at.y - select(6.8, 15.2, low)) - 2.4, 0.0));
    // Each casting is closed at its ends.
    let casting = pitch * 26.0;
    let end = casting / 2.0 - abs(fract(at.x / casting) - 0.5) * casting;
    return min(max(length(off) - 1.0, 3.6 - end), max(end - 0.22, 0.0));
}

// Limestone is sawn and rubbed: nearly flat, with the sweep of the saw just to be seen and its shells standing out.
// Slate is riven along its cleavage.
fn relief(q: vec2<f32>, kind: f32, luck: f32) -> f32 {
    if kind < 0.5 {
        let saw = length(q + vec2<f32>(190.0, 40.0 * chance(vec2<f32>(luck, 9.0))));
        return 0.17 * nest(q, luck).x + 0.012 * sin(saw * 2.1) * noise(q * 0.05)
            + 0.075 * noise(q * 1.9) + 0.03 * noise(q * 0.36) + 0.45 * noise(q * 0.05);
    }
    // A cleft face is nearly smooth. It falls away one way, by a few low steps whose scalloped edges run out again.
    let leaf = q.y * 0.020 + 1.3 * noise(q * vec2<f32>(0.010, 0.02) + luck) + 0.05 * noise(q * 0.13 + luck);
    let broken = floor(leaf) + smoothstep(0.93, 1.0, fract(leaf));
    let fine = 0.035 * noise(q * vec2<f32>(0.10, 0.5)) + 0.7 * noise(q * vec2<f32>(0.03, 0.045));
    let stepped = mix(leaf, broken, smoothstep(0.40, 0.62, noise(q * vec2<f32>(0.021, 0.03) + luck + 20.0)));
    return select(stepped * 0.75 + fine, fine, kind > 1.5);
}

fn limestone(q: vec2<f32>, luck: f32) -> vec3<f32> {
    let bed = i32(floor(chance(vec2<f32>(luck, 5.0)) * 3.999)) * 2;
    // Some of a bed is still as blue as it was in the ground, and the rest has gone buff.
    let band = cloud(q * vec2<f32>(0.004, 0.019) + luck);
    var color = mix(params.limestone[bed].rgb, params.limestone[bed + 1].rgb, smoothstep(0.3, 0.75, band));
    let iron = smoothstep(0.52, 0.85, cloud(q * vec2<f32>(0.005, 0.034) + luck * 1.7))
        * step(0.7, chance(vec2<f32>(luck, 6.0)));
    color = mix(color, color * params.ochre.rgb * 1.5, iron * 0.26);
    // Sawn across, it is all grains, close and even.
    color *= 0.87 + 0.10 * noise(q * 2.6) + 0.08 * chance(floor(q * 2.0)) + 0.05 * noise(q * 0.13 + 4.0);
    color *= 1.0 - 0.10 * nest(q, luck).y;
    // Oolite: a grain here and there is dark, or a pore.
    let speck = floor(q / 3.1);
    let round = length(q - (speck + 0.2 + 0.6 * vec2<f32>(chance(speck + luck), chance(speck + luck + 9.0))) * 3.1);
    let grain = step(0.97 - 0.18 * noise(q * 0.09 + luck), chance(speck + luck + 6.0)) * (1.0 - smoothstep(0.3, 0.8, round));
    return color * (1.0 - grain * 0.16);
}
fn slate(q: vec2<f32>, luck: f32) -> vec3<f32> {
    let bed = i32(floor(chance(vec2<f32>(luck, 5.0)) * 3.999)) * 2;
    let vein = cloud(q * vec2<f32>(0.010, 0.022) + luck);
    var color = mix(params.slate[bed].rgb, params.slate[bed + 1].rgb, smoothstep(0.1, 0.9, vein));
    color *= 0.92 + 0.10 * noise(q * vec2<f32>(0.05, 0.22)) + 0.05 * noise(q * 1.8);
    if bed == 6 {
        // The purple bed has green spots, drawn out along the cleavage.
        let square = floor(q / 21.0);
        let at = (q - (square + 0.3 + 0.4 * vec2<f32>(chance(square + luck), chance(square + luck + 9.0))) * 21.0);
        let spot = 1.0 - smoothstep(1.4, 2.4, length(at * vec2<f32>(0.55, 1.0)));
        color = mix(color, params.slate[4].rgb, 0.6 * spot * step(0.7, chance(square + luck + 2.0)));
    }
    return color;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let read = vec2<i32>(round(textureLoad(input0, vec2<i32>(p), 0).rg * 255.0));
    var row = (read.x + read.y * 256) * 3;
    let near = ground(p, row);
    if near.inside < 0.0 {
        let beside = vec2<i32>(round(textureLoad(input0, vec2<i32>(p + near.away * 1.6), 0).rg * 255.0));
        row = (beside.x + beside.y * 256) * 3;
    }
    let one = params.stones[row];
    let two = params.stones[row + 1];
    let traits = params.stones[row + 2];
    let luck = traits.y;
    // A stone's bed runs as it was sawn from the block, not as the stone lies.
    let bedded = select((chance(vec2<f32>(luck, 3.0)) - 0.5) * 6.28, 0.0, traits.x > 1.5);
    let q = turned(p - (one.xy + two.xy) / 2.0, bedded) + luck * 31.7;
    if traits.x > 2.5 {
        let at = p - one.xy;
        let here = grating(at);
        if params.sloping > 0.5 {
            let beside = vec2<f32>(grating(at + vec2<f32>(0.4, 0.0)), grating(at + vec2<f32>(0.0, 0.4)));
            let rises = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), beside) - smoothstep(0.0, 1.0, here);
            let sloped = rises * 0.7 + (noise(p * 1.4) - 0.5) * 0.12;
            return vec4<f32>(clamp(sloped, vec2<f32>(-1.0), vec2<f32>(1.0)) * 0.5 + 0.5, 0.0, 1.0);
        }
        // Cast iron goes nearly black out of doors, one casting more than the next, and rusts where the wet lies longest:
        // round the slots and at the joints between the castings.
        let casting = floor(at.x / (4.6 * 26.0));
        let wet = 1.0 - smoothstep(0.1, 1.5, here);
        let rust = clamp(wet * 1.3 * noise(p * 0.21 + 3.0) + 0.9 * smoothstep(0.55, 0.8, cloud(p * 0.045 + 9.0)), 0.0, 1.0);
        var iron = params.iron.rgb * (0.7 + 0.6 * chance(vec2<f32>(casting, 4.0)) + 0.25 * noise(p * 0.8));
        iron = mix(iron, params.rust.rgb * (0.6 + 0.6 * noise(p * 0.9 + 5.0)), 0.45 * rust);
        // What was swept in: grit fills some slots, and a leaf or two lies across.
        let slot = floor(vec2<f32>(at.x / 4.6 + select(0.0, 0.5, at.y > 11.0), at.y / 11.0));
        let filled = step(0.86, chance(slot + 31.0)) * (0.4 + 0.5 * noise(p * 1.7));
        var color = mix(params.ochre.rgb * 0.45 * filled, iron, smoothstep(-0.25, 0.35, here));
        let stretch = floor(at.x / 74.0);
        let fell = turned(at - vec2<f32>((stretch + 0.2 + 0.6 * chance(vec2<f32>(stretch, 6.0))) * 74.0,
                                         6.0 + 10.0 * chance(vec2<f32>(stretch, 7.0))), chance(vec2<f32>(stretch, 8.0)) * 6.28);
        let blade = length(vec2<f32>(fell.x, abs(fell.y) + 3.4)) - 5.6;
        if blade < 0.0 && chance(vec2<f32>(stretch, 9.0)) > 0.62 {
            let vein = 1.0 - smoothstep(0.1, 0.35, abs(fell.y));
            color = params.ochre.rgb * (0.55 + 0.35 * chance(vec2<f32>(stretch, 2.0)) - 0.25 * vein)
                * (1.0 - smoothstep(-0.8, 0.0, blade));
        }
        return vec4<f32>(color, 1.0);
    }
    if params.sloping > 0.5 {
        let here = relief(q, traits.x, luck);
        let rises = vec2<f32>(relief(q + vec2<f32>(0.7, 0.0), traits.x, luck) - here,
                              relief(q + vec2<f32>(0.0, 0.7), traits.x, luck) - here) / 0.7;
        let slope = turned(rises, -bedded) * params.tooling;
        // The whole court was never quite level either.
        let fall = vec2<f32>(cloud(p * 0.006), cloud(p * 0.006 + 50.0)) - 0.5;
        return vec4<f32>(clamp(slope + fall * 0.10, vec2<f32>(-1.0), vec2<f32>(1.0)) * 0.5 + 0.5, 0.0, 1.0);
    }
    var color = params.slab.rgb
        * (0.84 + 0.2 * cloud(q * 0.017) + 0.09 * noise(q * 0.4) + 0.09 * noise(q * 1.1));
    if traits.x < 0.5 { color = limestone(q, luck); }
    else if traits.x < 1.5 { color = slate(q, luck); }
    // Dirt keeps to the edges, and feet to the middle.
    let inside = ground(p, row).inside - params.joint / 2.0;
    return vec4<f32>(color * (1.0 - 0.10 * exp(-max(inside, 0.0) / 2.0)), 1.0);
}
"""

# The court under the sun: which stone stands where just now, the shadows over it, the metal, the chalk and the letters.
COURT = GROUND + """
struct Laid { row: i32, lift: f32, plain: bool, comes: bool, inside: f32, away: vec2<f32> }

fn number(read: vec4<f32>) -> i32 { return i32(round(read.r * 255.0)) + i32(round(read.g * 255.0)) * 256; }
fn unit(p: vec2<f32>) -> vec2<i32> {
    return clamp(vec2<i32>(p), vec2<i32>(0), vec2<i32>(textureDimensions(input0)) - 1);
}
fn coming(p: vec2<f32>) -> i32 {
    let found = number(textureLoad(input1, unit(p), 0));
    return select(found, found + i32(params.second), found >= i32(params.fixed)) * 3;
}
// The stone that is to lie at a place, and where in it the place is. The pictures say which it is for a whole unit;
// within one, the place is beyond an edge or it is not.
fn meant(p: vec2<f32>) -> Laid {
    var next = coming(p);
    var near = ground(p, next);
    if near.inside < 0.0 {
        next = coming(p + near.away * 1.6);
        near = ground(p, next);
    }
    return Laid(next, 0.0, false, true, near.inside, near.away);
}
// How far a stone that is to lie has come down, 0 to 1, or less while its bed is bare, and by how much the plain one
// that takes its place has.
fn fallen(turn: f32) -> vec2<f32> {
    if turn < 0.0 { return vec2<f32>(1.0, -1.0); }
    return vec2<f32>((params.work - 0.45 - 0.45 * turn) / 0.1,
                     select(-1.0, (params.lifted - 0.8 * turn) / 0.2, params.lifted > 0.0));
}
fn lifted(fell: vec2<f32>) -> f32 {
    let up = 1.0 - clamp(min(fell.x, select(1.0, fell.y, fell.y > 0.0)), 0.0, 1.0);
    return params.lift * up * up;
}

// The stone at a place now, by its first row, or -1 where the bed is bare.
fn laid(p: vec2<f32>) -> Laid {
    var stone = meant(p);
    let turn = params.stones[stone.row + 2].w;
    let fell = fallen(turn);
    if fell.x <= -0.5 {
        let old = number(textureLoad(input0, unit(p), 0)) * 3;
        let near = ground(p, old);
        return Laid(old, 0.0, true, false, near.inside, near.away);
    }
    stone.lift = lifted(fell);
    stone.plain = fell.y > 0.0;
    if fell.x <= 0.0 || (fell.y > -0.4 && fell.y <= 0.0) { return Laid(-1, 0.0, true, true, 0.0, vec2<f32>(0.0)); }
    return stone;
}
// A stone lies a little out of true, by the same rise from corner to corner whatever its size.
fn tilt(row: i32) -> vec2<f32> {
    let traits = params.stones[row + 2];
    if traits.x > 1.5 { return vec2<f32>(0.0); }
    let way = vec2<f32>(chance(vec2<f32>(traits.y, 1.0)), chance(vec2<f32>(traits.y, 2.0))) - 0.5;
    return way * 2.0 * params.lippage / distance(params.stones[row].xy, params.stones[row].zw);
}
// How high the ground is, over the arris of a stone and the joint beside it.
fn height(p: vec2<f32>, stone: Laid) -> f32 {
    if stone.row < 0 { return -params.hollow * 1.6; }
    let middle = (params.stones[stone.row].xy + params.stones[stone.row + 1].xy) / 2.0;
    let worn = stone.inside - params.joint / 2.0;
    let edge = clamp(1.0 - worn / params.arris, 0.0, 1.0);
    let top = params.stones[stone.row + 2].z + stone.lift + dot(p - middle, tilt(stone.row))
        - params.arris * 0.5 * edge * edge;
    return mix(-params.hollow, top, clamp(worn / 0.7 + 0.5, 0.0, 1.0));
}

// What a ray that leaves `low` for the sun, and is now `ray` high over a place, has of the stone that is to lie there:
// how much of the sun the stone keeps from it while it is in the air, and how far on the ray goes out over its edge.
fn crossed(over: vec2<f32>, toward: vec2<f32>, row: i32, low: f32, ray: f32, rise: f32) -> vec2<f32> {
    let one = params.stones[row];
    let two = params.stones[row + 1];
    let off = over - (one.xy + two.xy) / 2.0;
    let side = normalize(one.zw - one.xy);
    let next = normalize(two.xy - one.zw);
    let across = vec2<f32>(-side.y, side.x);
    let along = vec2<f32>(-next.y, next.x);
    let corner = (one.xy - two.xy) / 2.0;
    let half = abs(vec2<f32>(dot(corner, across), dot(corner, along)));
    let speed = vec2<f32>(dot(toward, across), dot(toward, along));
    let stands = vec2<f32>(dot(off, across), dot(off, along)) * sign(speed);
    let slow = max(abs(speed), vec2<f32>(0.001));
    let on = (half - stands) / slow;
    let out = min(on.x, on.y);
    let lift = lifted(fallen(params.stones[row + 2].w));
    if lift < 0.2 || lift >= params.lift { return vec2<f32>(0.0, out); }
    // The stone stops short of the edge by half a joint, and one that meets the threshold is cut off along it.
    let back = (stands + half - params.joint / 2.0) / slow;
    let foot = select(10000.0, (params.foot - params.joint / 2.0 - over.y) / max(-toward.y, 0.001), toward.y < 0.0);
    let came = min(min(back.x, back.y), foot);
    let short = params.joint / 2.0 / slow;
    let through = smoothstep(0.0, 0.8, came + min(on.x - short.x, on.y - short.y));
    let top = params.stones[row + 2].z + lift;
    return vec2<f32>(through * smoothstep(-0.25, 0.45, top - max(ray - came * rise, low) - 0.15), out);
}

// How far the sun gets to a place, over the setts and the joints that stand toward it.
fn lit(p: vec2<f32>, own: i32, low: f32, toward: vec2<f32>, rise: f32) -> f32 {
    var shown = 1.0;
    let level = params.lippage * 1.8;
    // Over what is laid the ray soon rises clear.
    var along = 0.8;
    for (var count = 0; count < 16; count++) {
        let ray = low + along * rise;
        if ray > level || shown < 0.02 { break; }
        let over = p + toward * along;
        shown = min(shown, 1.0 - smoothstep(-0.25, 0.45, height(over, laid(over)) - ray - 0.15));
        along += min(0.6 + along * 0.16, 2.0);
    }
    // The setts that are in the air stand in a ring round the pin. From away from it none of them is in the way, and
    // from near it the ray is followed from each stone to the one it comes to next.
    let away = distance(p, params.pin);
    let highest = level + params.lift;
    let reach = (highest - low) / rise;
    if away + reach < params.aloft.x || away - reach > params.aloft.y { return shown; }
    along = 0.0;
    for (var count = 0; count < 12; count++) {
        let ray = low + along * rise;
        let over = p + toward * along;
        if ray > highest || shown < 0.02 || any(over < vec2<f32>(0.0))
            || any(over * frame.pixel_ratio > frame.resolution) { break; }
        let row = meant(over).row;
        let found = crossed(over, toward, row, low, ray, rise);
        if row != own { shown = min(shown, 1.0 - found.x); }
        along += max(found.y, 0.0) + 0.3;
    }
    return shown;
}

// An arc of metal round a corner: how far a place is outside its strip, which way the strip runs, and how far round.
fn strip(p: vec2<f32>, corner: vec2<f32>, before: vec2<f32>, after: vec2<f32>, radius: f32, wide: f32) -> vec4<f32> {
    let out = p - corner;
    let first = normalize(before - corner);
    let whole = acos(clamp(dot(first, normalize(after - corner)), -1.0, 1.0));
    let round = acos(clamp(dot(first, normalize(out)), -1.0, 1.0)) / whole;
    return vec4<f32>(abs(length(out) - radius) - wide / 2.0, normalize(vec2<f32>(-out.y, out.x)), round);
}

// The register is cut a column at a time, from the top down, as its generation is laid.
fn column(p: vec2<f32>) -> f32 {
    let along = (p.x - params.columns.x) / params.columns.y;
    if along < 0.0 || along > params.columns.z { return 1.0; }
    if p.y > params.columns.w + 128.0 { return 1.0; }
    return step((p.y - params.columns.w) / 128.0, params.cuts + 1.0 - floor(along));
}

fn radius_of(brass: bool, warm: f32) -> f32 { return select(params.radii.z, warm, brass); }

// What stands over the court, along a ray that leaves a place on it and goes `way` across for every unit it climbs: the
// front of the building along the foot, bay by bay and storey by storey, or the sky and its clouds.
fn above(p: vec2<f32>, way: vec2<f32>) -> vec3<f32> {
    let climbed = (params.front.x - p.y) / max(way.y, 0.0001);
    if climbed < params.front.y {
        let at = vec2<f32>((p.x + way.x * climbed) / params.front.z, climbed / params.front.w);
        let off = abs(fract(at) - 0.5);
        let opened = (1.0 - smoothstep(0.38, 0.41, off.x)) * (1.0 - smoothstep(0.41, 0.44, off.y));
        // A sash bar stands down the middle of each window, and some have their blinds drawn.
        let bar = 1.0 - smoothstep(0.015, 0.035, off.x);
        let blind = step(0.6, chance(floor(at) + 3.0)) * step(0.5, fract(at.y));
        let block = chance(floor(at * vec2<f32>(1.0, 2.0)) + 8.0);
        let stone = params.faced.rgb * (0.75 + 0.3 * params.sunlight.rgb * block);
        // One pane is dark and the next has the sky in it.
        let pane = mix(params.glass.rgb, params.haze.rgb, 0.8 * pow(chance(floor(at) + 21.0), 3.0));
        return mix(stone, mix(pane, params.faced.rgb * 0.45, max(bar, 0.8 * blind)), opened);
    }
    let ray = normalize(vec3<f32>(way, 1.0));
    let blue = mix(params.zenith.rgb, params.haze.rgb, smoothstep(0.1, 1.5, length(way)));
    let near = max(dot(ray, params.sun.xyz), 0.0);
    // Heaps of cloud with hard rims, bright above and grey beneath.
    let over = way * 3.4 + vec2<f32>(params.drift, params.drift * 0.35);
    let heaped = cloud(over + 0.35 * noise(over * 3.1));
    let bank = params.cloud.rgb * mix(1.0, 0.52, smoothstep(0.56, 0.74, heaped + 0.12 * noise(over * 6.0 + 9.0)));
    let sky = mix(blue, bank, smoothstep(0.50, 0.53, heaped)) + params.sunlight.rgb * 0.6 * pow(near, 9.0);
    // Along the head of the court stand trees, their crowns open to the sky here and there.
    let up = vec2<f32>(p.x + way.x * params.trees.x, -way.y);
    let crown = params.trees.y - 0.55 * cloud(vec2<f32>(up.x * 0.006, 3.0))
        - 0.10 * noise(vec2<f32>(up.x * 0.05, way.y * 30.0));
    let leaves = step(crown, up.y) * step(0.36, noise(vec2<f32>(up.x * 0.030, way.y * 19.0)));
    return mix(sky, params.leaf.rgb * (0.7 + 0.7 * noise(vec2<f32>(up.x * 0.07, way.y * 41.0))), leaves);
}

// A strip of metal lies flat and is brushed along its length. Steel gives back what stands over it, a little dulled;
// brass takes that into its own colour, and lights up besides where it lies across the sun. No strip is let in quite
// level, so what one mirrors does not run on into the next.
fn polished(p: vec2<f32>, aside: f32, along: vec2<f32>, brass: bool, luck: f32, shown: f32) -> vec3<f32> {
    let way = vec2<f32>(chance(vec2<f32>(luck, 21.0)), chance(vec2<f32>(luck, 22.0))) - 0.5;
    let settled = way * 2.0 * params.settled;
    let hairs = noise(vec2<f32>(aside * 9.0, luck)) + 0.7 * noise(vec2<f32>(aside * 21.0, luck + 3.0)) - 0.85;
    let mirrored = above(p, (p - params.pin) / params.eye + settled * 2.0);
    let level = vec2<f32>(p.x * 0.8 + p.y * 0.6, p.y * 0.8 - p.x * 0.6);
    let scratched = smoothstep(0.84, 0.97, noise(level * vec2<f32>(0.16, 2.6)))
        + smoothstep(0.86, 0.98, noise(level.yx * vec2<f32>(0.13, 2.9) + 31.0));
    let across = dot(normalize(params.sun.xyz + vec3<f32>(0.0, 0.0, 1.0)).xy, along);
    let glow = pow(1.0 - across * across, 6.0);
    if !brass {
        // Brushed steel has no colour, and holds back a good part of the light and of what it mirrors: it stands darker
        // than the pale stone round it, but where the sun itself comes back along the hairs.
        let grey = vec3<f32>(dot(mirrored, vec3<f32>(0.3, 0.5, 0.2)));
        let given = mix(grey, mirrored, 0.42);
        let sheen = params.sunlight.rgb * 0.30 * pow(glow, 3.0) * (0.3 + 0.7 * shown);
        return params.steel.rgb * (given * 0.80 + 0.03 + sheen) * (1.0 + 0.20 * hairs + 0.12 * scratched);
    }
    let marks = 1.0 + 0.07 * hairs + 0.10 * scratched;
    let lit = params.sky.rgb * 0.12 + params.sunlight.rgb * (0.24 + 0.46 * glow) * (0.35 + 0.65 * shown);
    // The brushing blurs what brass mirrors until little of its colour is left.
    let blurred = mix(mirrored, vec3<f32>(dot(mirrored, vec3<f32>(0.3, 0.5, 0.2))), 0.65);
    return params.brass.rgb * (lit + blurred * 0.80) * marks;
}

// The furrows a toothed trowel leaves: each stroke a long arc as an arm swings, laid over the one before.
fn combed(p: vec2<f32>) -> vec2<f32> {
    let reach = vec2<f32>(150.0, 42.0);
    let q = vec2<f32>(p.x * 0.88 - p.y * 0.47, p.y * 0.88 + p.x * 0.47);
    let cell = floor(q / reach);
    var latest = -1.0;
    var place = vec3<f32>(0.0);
    var way = vec2<f32>(1.0, 0.0);
    for (var row = -2; row <= 2; row++) {
        for (var column = -1; column <= 1; column++) {
            let stroke = cell + vec2<f32>(f32(column), f32(row));
            let when = chance(stroke + 5.0);
            if when < latest { continue; }
            let off = q - (stroke + 0.3 + 0.4 * vec2<f32>(chance(stroke), chance(stroke + 19.0))) * reach;
            let angle = (chance(stroke + 41.0) - 0.5) * 0.5;
            let toward = vec2<f32>(cos(angle), sin(angle));
            let along = dot(off, toward);
            let bend = 0.0009 + 0.0009 * when;
            let across = off.y * toward.x - off.x * toward.y + along * along * bend;
            if abs(along) > 128.0 || abs(across) > 40.0 { continue; }
            latest = when;
            place = vec3<f32>(along, across, bend);
            way = toward;
        }
    }
    let up = normalize(vec2<f32>(-way.y, way.x) + way * 2.0 * place.z * place.x);
    let ridge = sin(place.y * 1.45 + 0.4 * noise(p * 0.07));
    let slope = up * (0.20 * ridge * abs(ridge) * (0.75 + 0.4 * noise(p * 0.21))
        + 0.2 * sign(place.y) * smoothstep(38.4, 40.0, abs(place.y)));
    return vec2<f32>(slope.x * 0.88 + slope.y * 0.47, slope.y * 0.88 - slope.x * 0.47);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let pixel = vec2<i32>(uv * frame.resolution);
    let soft = 0.5 / frame.pixel_ratio;
    let azimuth = normalize(params.sun.xy);
    let stone = laid(p);

    // The bed and the joints: mortar, and where it lies bare the furrows a trowel left for the stone to press in.
    var color = params.mortar.rgb * (0.74 + 0.26 * noise(p * 2.3) + 0.16 * noise(p * 0.11));
    var slope = (vec2<f32>(noise(p * 0.6 + 0.6), noise(p * 0.6 + 40.0)) - 0.5) * 0.18;
    if stone.row < 0 { slope = slope * 0.4 + combed(p); }
    var metal = vec4<f32>(0.0);
    var open = 0.7;
    var on = 0.0;
    var cut = 0.0;
    var smooth_face = 0.0;
    let own = select(-1, stone.row, stone.comes);
    var shown = lit(p, own, height(p, stone), azimuth, params.sun.z / length(params.sun.xy));
    if stone.row >= 0 {
        let worn = stone.inside - params.joint / 2.0;
        on = clamp(worn / 0.95 + 0.5, 0.0, 1.0);
        let one = params.stones[stone.row];
        let two = params.stones[stone.row + 1];
        let traits = params.stones[stone.row + 2];
        var face = textureLoad(input2, pixel, 0).rgb;
        var dressed = textureLoad(input3, pixel, 0).rg;
        if stone.comes {
            face = textureLoad(input4, pixel, 0).rgb;
            dressed = textureLoad(input5, pixel, 0).rg;
        }
        dressed = dressed * 2.0 - 1.0 + tilt(stone.row);
        smooth_face = on * step(0.5, traits.x) * step(traits.x, 2.5) * select(1.0, 0.5, traits.x > 1.5);
        if traits.x > 1.5 {
            // The letters are cut in a V, whose walls are fresh stone.
            let walls = textureLoad(input7, pixel, 0);
            cut = walls.b * column(p);
            face = mix(face, params.fresh.rgb, cut);
            smooth_face *= 1.0 - cut;
            dressed = mix(dressed, (walls.rg * 2.0 - 1.0) * 1.2, cut);
        } else if traits.w < 0.0 || (stone.comes && !stone.plain) {
            // The two arcs. Metal is let in after its groove has been cut, round from one edge to the other.
            let start = select((params.inlaid - 0.7 * traits.w) / 0.3, 2.0, traits.w < 0.0);
            if start > 0.0 {
                let radius = select(params.radii.y, params.radii.x, traits.x < 0.5);
                let warm = strip(p, one.zw, one.xy, two.xy, radius, params.wide.x);
                let cold = strip(p, two.zw, one.xy, two.xy, params.radii.z, params.wide.y);
                let brass = warm.x < cold.x || warm.x < 0.9;
                let arc = select(cold, warm, brass);
                let corner = select(two.zw, one.zw, brass);
                let out = normalize(p - corner);
                let strayed = length(p - corner) - radius_of(brass, radius);
                let done = step(arc.w, start * 2.0 - 1.0);
                // Cut, the groove is dark right across. Filled, a hair of it shows, and more of it away from the sun.
                let hair = mix(1.0, select(0.85, 0.45, brass) + 0.55 * max(dot(out * sign(strayed), -azimuth), 0.0), done);
                let groove = step(arc.w, start * 2.0) * (1.0 - smoothstep(0.1, select(1.4, 1.0, brass), arc.x)) * hair;
                let filled = done * (1.0 - smoothstep(-1.5 * soft, 1.5 * soft, arc.x)) * on;
                face *= 1.0 - min(0.75 * groove, 0.9);
                dressed = mix(dressed, tilt(stone.row), filled);
                metal = vec4<f32>(polished(p, strayed / (select(params.wide.y, params.wide.x, brass) / 2.0),
                                           arc.yz, brass, traits.y, shown), filled);
            }
        }
        dressed -= stone.away * 0.32 * clamp(1.0 - worn / params.arris, 0.0, 1.0);
        color = mix(color, face, on);
        slope = mix(slope, dressed, on);
        open = mix(open, 1.0, on);
        // The next generation's joints, snapped in chalk outward from the pin.
        if params.work > 0.0 && !stone.comes {
            let next = coming(p);
            let near = abs(ground(p, next).inside);
            let snapped = smoothstep(0.0, 0.05, params.work / 0.4 - distance(p, params.pin) / 1000.0);
            let dust = 0.45 + 0.75 * noise(p * 0.9) * (0.5 + noise(p * 0.12));
            let line = ((1.0 - smoothstep(0.7, 1.6, near)) + 0.18 * exp(-near / 3.0)) * dust;
            color = mix(color, params.chalk.rgb, clamp(line * snapped, 0.0, 1.0));
            // Then sawn along the chalk, a little before the stone it makes is laid.
            let sawn = step(0.15 + 0.45 * params.stones[next + 2].w, params.work);
            color *= 1.0 - 0.75 * sawn * (1.0 - smoothstep(0.7, 1.3, near));
        }
    }

    // The pin the court is set out from, its head marked with a cross.
    let off = p - params.pin;
    if length(off) < 10.0 {
        let pin = 1.0 - smoothstep(7.5 - soft, 7.5 + soft, length(off));
        color *= 1.0 - 0.7 * (1.0 - smoothstep(7.6, 8.4, length(off)));
        let cross = 1.0 - smoothstep(0.4 - soft, 0.4 + soft, min(abs(off.x), abs(off.y)));
        let head = polished(p, length(off) / 7.5, normalize(vec2<f32>(-off.y, off.x) + 0.001), true, 7.0, 1.0);
        metal = mix(metal, vec4<f32>(head * (1.0 - 0.75 * cross), 1.0), pin);
        slope *= 1.0 - pin;
    }

    let normal = normalize(vec3<f32>(-slope, 1.0));
    // The far wall of a joint throws some light back into it, so that its mortar is never lost in the dark.
    if stone.row >= 0 { shown = max(shown, 0.34 * (1.0 - on)); }
    var faced = min(max(dot(normal, params.sun.xyz), 0.0) / params.sun.z, 3.4);
    // So does the bright wall of a letter, on to the one that faces it.
    faced = mix(faced, clamp(faced, 0.20, 1.5), cut);
    let direct = params.sunlight.rgb * (1.0 - params.shaded) * faced;
    // Little of the sky reaches the wall of a letter, and slate gives back a broad pale gleam where it leans to the sun.
    let sky = params.sky.rgb * params.shaded * (1.5 - 0.75 * cut) * open * (0.4 + 0.6 * normal.z);
    let halfway = normalize(params.sun.xyz + vec3<f32>(0.0, 0.0, 1.0));
    let gleam = params.sunlight.rgb * 0.20 * smoothstep(0.80, 1.0, dot(normal, halfway)) * smooth_face * shown;
    // The arris between a letter and the face is where its light wall is whitest.
    let arris = params.sunlight.rgb * 0.45 * 4.0 * cut * (1.0 - cut) * smoothstep(1.0, 1.4, faced);
    let seen = mix(color * (direct * shown + sky) + gleam + arris, metal.rgb, metal.a);
    // What is nearly white is rolled off, not cut off.
    return vec4<f32>(min(seen, vec3<f32>(0.75)) + 0.25 * (1.0 - exp(-max(seen - 0.75, vec3<f32>(0.0)) / 0.25)), 1.0);
}
"""

# Letters cut in a V. Both walls of a stroke fall as steeply from its edges and meet in a sharp line down its middle, so
# which way a wall faces is known by where the nearest of what is not cut lies. Out come how it slopes, across and down,
# and how much is cut away.
CARVED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let here = vec2<i32>(uv * frame.resolution);
    let covered = textureLoad(input0, here, 0).a;
    if covered < 0.02 { return vec4<f32>(0.5, 0.5, 0.0, 1.0); }
    let last = vec2<i32>(frame.resolution) - 1;
    var inward = vec2<f32>(0.0);
    for (var down = -9; down <= 9; down++) {
        for (var across = -9; across <= 9; across++) {
            let off = vec2<f32>(f32(across), f32(down));
            let there = textureLoad(input0, clamp(here + vec2<i32>(across, down), vec2<i32>(0), last), 0).a;
            // The nearer by far outweighs the further.
            inward -= (1.0 - there) * off / pow(dot(off, off) + 0.5, 3.0);
        }
    }
    return vec4<f32>(0.5 - 0.5 * inward / (length(inward) + 0.004), covered, 1.0);
}
"""


# The tiling. A place is a complex number, and a half-rhomb three of them: its apex, and the two ends of the
# diagonal it was cut along. A fat half has 108° at its apex, a thin one 36°.


def sun():
    """The thin halves round the pin, alternately mirrored, so large that the last cut leaves setts of ``EDGE``."""
    rim = EDGE * GOLDEN ** GENERATIONS * np.exp(1j * math.pi / 10 * (2 * np.arange(10)[:, None] + [-1, 1]))
    rim[::2] = rim[::2, ::-1]
    return np.zeros((0, 3), complex), np.insert(rim, 0, 0, axis=1) + PIN


def subdivided(fat, thin):
    """Every half cut into two or three, smaller by the golden ratio and covering the same ground."""
    apex, first, second = fat.T
    side, base = first + (apex - first) / GOLDEN, first + (second - first) / GOLDEN
    top, left, right = thin.T
    cut = top + (left - top) / GOLDEN
    fat = (base, second, apex), (side, base, first), (cut, right, top)
    thin = (base, side, apex), (right, cut, left)
    return tuple(np.concatenate([np.stack(half, 1) for half in halves]) for halves in (fat, thin))


def setts(halves):
    """The whole rhombs of the halves that reach the court, one to a pair: apex, first, far apex, second."""
    apex, first, second = halves.T
    corners = np.stack([apex, first, first + second - apex, second], 1)
    x, y = corners.real, corners.imag
    corners = corners[(x.max(1) > 0) & (x.min(1) < WIDTH) & (y.max(1) > 0) & (y.min(1) < COURT_ENDS)]
    return corners[np.unique(np.round(corners.mean(1) * 8), return_index=True)[1]]


def rhomb(middle, angle):
    """A sett on its long diagonal, laid level about ``middle``, whose sharp corners have ``angle`` degrees."""
    half = math.radians(angle) / 2
    across, down = EDGE * math.cos(half), EDGE * math.sin(half) * 1j
    # The arcs go round the second corner and the fourth: the sharp ones of a fat sett, the blunt ones of a thin one.
    corners = [-down, -across, down, across] if angle == 72 else [-across, -down, across, down]
    return np.array(corners) + middle


def pairs(places):
    """Places as rows of x and y, which is how the pen takes them."""
    return np.stack([places.real, places.imag], -1)


# The stones, as the programs read them.


def rows(corners, kind, turns, chance):
    """Stones of one kind, each as its four corners and then its kind, its chance, its height and its turn."""
    count = len(corners)
    height = chance.uniform(-LIPPAGE, LIPPAGE, count) if kind < SLABS else np.zeros(count)
    traits = np.column_stack([np.full(count, kind), chance.uniform(0, 97, count), height, turns])
    return np.hstack([np.stack([corners.real, corners.imag], -1).reshape(count, 8), traits])


def generation(fat, thin):
    """One generation's setts, each with its turn, from the pin outward."""
    chance = np.random.default_rng(len(fat))
    away = np.abs(np.concatenate([fat, thin]).mean(1) - PIN)
    turns = np.argsort(np.argsort(away)) / len(away)
    return np.vstack([rows(fat, FAT, turns[:len(fat)], chance), rows(thin, THIN, turns[len(fat):], chance)])


def numbered(stones):
    """Which stone lies at each unit of the picture, counted from nothing: a pattern set after its slab lies over it."""
    onto = np.zeros((HEIGHT, WIDTH), int)
    for number, stone in enumerate(stones):
        corners = stone[0:8:2] + 1j * stone[1:8:2]
        top, bottom = (COURT_ENDS, HEIGHT) if stone[-1] < 0 else (0, COURT_ENDS)
        left, right = (int(np.clip(edge, 0, WIDTH)) for edge in (corners.real.min(), corners.real.max() + 1))
        high, low = (int(np.clip(edge, top, bottom)) for edge in (corners.imag.min(), corners.imag.max() + 1))
        places = np.arange(left, right) + 0.5 + 1j * (np.arange(high, low)[:, None] + 0.5)
        sides = [((end - start).conjugate() * (places - start)).imag / abs(end - start)
                 for start, end in zip(corners, np.roll(corners, -1))]
        # Only a set stone knows where its edge is, not the slab about it: it has every unit that it reaches into.
        reach = 0.75 if stone[-1] < 0 and stone[8] < SLABS else 0
        onto[high:low, left:right][np.maximum(np.min(sides, 0), -np.max(sides, 0)) >= -reach] = number
    return onto


def shown(onto, stones):
    """How many fat setts and how many thin ones have a place in the court."""
    kinds = stones[np.unique(onto[:COURT_ENDS]), 8]
    return np.count_nonzero(kinds == FAT), np.count_nonzero(kinds == THIN)


def listed(stones, most):
    """Stones as rows of four, followed by empty ones: a list that grows has its program made anew, one of a length not."""
    return np.pad(stones, ((0, most - len(stones)), (0, 0))).reshape(-1, 4)


def table(numbers):
    """The numbers of the stones as a picture that a program looks them up in."""
    return image(np.stack([numbers % 256, numbers // 256, numbers * 0], -1).astype(np.uint8))


# The threshold.

SLAB_ENDS = (0, 546, 1026, WIDTH)
REGISTER, COLUMN = 676, 46.5  # where the first column of the register begins, and how wide each is
ROWS = [THRESHOLD + 32 + line * 22 for line in range(5)]
LEVEL = (THRESHOLD + HEIGHT) / 2 * 1j
# Where the drawings of a fat and a thin sett stand, and where the setts themselves.
CUTTING = (1112 + LEVEL - 4j, 1442 + LEVEL - 36j)
PATTERNS = (1266 + LEVEL - 4j, 1442 + LEVEL + 32j)


def threshold():
    """The drain and the slabs along the foot, and a pattern of either sett let into the last slab."""
    chance = np.random.default_rng(4)
    top, foot = THRESHOLD * 1j, HEIGHT * 1j
    ends = np.array([[left + top, right + top, right + foot, left + foot]
                     for left, right in zip(SLAB_ENDS, SLAB_ENDS[1:])])
    drain = np.array([[COURT_ENDS * 1j, WIDTH + COURT_ENDS * 1j, WIDTH + top, top]])
    fat, thin = rhomb(PATTERNS[0], 72), rhomb(PATTERNS[1], 36)
    return np.vstack([rows(drain, DRAIN, [-1], chance), rows(ends, SLABS, np.full(3, -1), chance),
                      rows(fat[None], FAT, [-1], chance), rows(thin[None], THIN, [-1], chance)])


def scribed(pen, corners, thin):
    """A sett in outline with the lines each half of it is cut along, and the two parts of a cut side."""
    apex, first, far, second = corners
    pen.no_fill()
    pen.stroke("white")
    pen.stroke_width(1.8)
    pen.path(Path.polygon(pairs(corners)))
    for top in apex, far:
        if thin:
            cut = top + (first - top) / GOLDEN
            lines = [(second, cut)]
        else:
            cut, base = first + (top - first) / GOLDEN, first + (second - first) / GOLDEN
            lines = [(cut, base), (base, top)]
        pen.lines(np.array([pairs(np.array(line)) for line in lines]))
    pen.no_stroke()
    pen.fill("white")
    side = (apex, first) if thin else (first, apex)
    out = -1j * (first - apex) / abs(first - apex) * (1 if thin else -1)
    for share, said in ((0.5 / GOLDEN, "φ"), ((1 + 1 / GOLDEN) / 2, "1")):
        at = side[0] + (side[1] - side[0]) * share + out * 10
        pen.text_align("center", "middle")
        pen.text(said, at.real, at.imag, font_family=FACE, font_size=15, font_weight=700)


def lettering(generations):
    """Everything that is cut into the slabs, drawn once; the program shows each column of the register in its turn."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.fill("white")
    pen.no_stroke()

    def words(said, x, y, size, spacing=0.9, align="left", weight=700):
        pen.text_align(align, "alphabetic")
        pen.text(said, x, y, font_family=FACE, font_size=size, letter_spacing=spacing, font_weight=weight)

    words("PENROSE PAVING", 38, THRESHOLD + 60, 52, 3.5, weight=500)
    for line, said in enumerate(("P3, CUT FROM A SUN OF TEN THIN HALVES", "FAT RHOMB OF 72° LIMESTONE · THIN RHOMB OF 36° SLATE",
                                 "BRASS MEETS BRASS, STEEL MEETS STEEL · NO PERIOD CAN FORM")):
        words(said, 40, THRESHOLD + 88 + 23 * line, 14.5)
    for name, at in ("CUT", CUTTING), ("LAID", PATTERNS):
        words(name, at[0].real, at[0].imag + 68, 13, align="center")
        words(name, at[1].real + 86, at[1].imag + 5, 13)
    scribed(pen, rhomb(CUTTING[0], 72), False)
    scribed(pen, rhomb(CUTTING[1], 36), True)
    for line, said in zip(ROWS, ("CUT", "FAT, HERE", "THIN, HERE", "FAT : THIN", "WHOLE SUN")):
        words(said, 566, line, 14)
    for cuts, (fat, thin, whole) in enumerate(generations):
        # A generation with none of one kind has no ratio to give.
        ratios = [f"{ratio:.3f}" if ratio else "–" for ratio in (thin and fat / thin, whole)]
        x = REGISTER + COLUMN * (cuts + 1) - 3
        for line, said in zip(ROWS, (str(cuts), str(fat), str(thin), *ratios)):
            words(said, x, line, 14, 0.2, "right")
    words("FAT : THIN IN THE WHOLE SUN COMES TO φ = 1.618", 566, THRESHOLD + 143, 14)
    return pen


def kept(composed):
    """A composition shown in a drawing that stays as it is, and so made once: a pass in a pass is made every frame."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.image(composed, 0, 0, WIDTH, HEIGHT)
    return pen


# The clock.


def cuts_made(progress):
    """How many cuts stand at ``progress``: each moves in the first four fifths of its time and rests after."""
    return min(math.floor(progress) + motion.smoothstep(0, 0.8, progress % 1), GENERATIONS)


def sun_at(share):
    """The way to the sun and its colour at a share of its crossing, over the head of the court at the middle of it."""
    places = (0, 0.5, 1)
    turn, height = (math.radians(np.interp(share, places, [stand[part] for stand in (MORNING, NOON, EVENING)]))
                    for part in (0, 1))
    colors = [rgba(stand[2])[:3] for stand in (MORNING, NOON, EVENING)]
    return ((math.cos(height) * math.cos(turn), math.cos(height) * math.sin(turn), math.sin(height)),
            tuple(float(np.interp(share, places, channel)) for channel in zip(*colors)))


@sketch(size=(WIDTH, HEIGHT), capture_at=22, pixel_ratio=2, duration=LOOP, tags=("Patterns/Tiling",))
class PenrosePaving:
    def setup(self):
        halves = [sun()]
        for _ in range(GENERATIONS):
            halves.append(subdivided(*halves[-1]))
        laid = [(setts(fat), setts(thin)) for fat, thin in halves]
        foot = threshold()
        generations = [np.vstack([foot, generation(*each)]) for each in laid]
        numbers = [numbered(each) for each in generations]
        self.numbers = [table(onto) for onto in numbers]
        most = sum(map(len, generations[-2:]))
        # What the light reads at once: the slabs, the setts that are laid and those that take their place.
        self.stones = [listed(np.vstack([one, two[len(foot):]]), most)
                       for one, two in zip(generations, generations[1:])]
        self.second = [len(one) - len(foot) for one in generations]
        # Each generation's faces are drawn once and kept, and only the light over them is new in every frame.
        self.faces = [[kept(shader(DRESSED, numbers, stones=listed(each, most), sloping=sloping, tooling=TOOLING,
                                   joint=JOINT, limestone=[tone for bed in LIMESTONE for tone in bed],
                                   slate=[tone for bed in SLATE for tone in bed], slab=SLAB, iron=IRON, rust=RUST,
                                   ochre=OCHRE))
                       for sloping in (0, 1)] for numbers, each in zip(self.numbers, generations)]
        self.fixed = len(foot)
        self.letters = lettering([(*shown(onto, each), len(whole[0]) / len(whole[1]))
                                  for onto, each, whole in zip(numbers, generations, halves)])
        self.walls = kept(shader(CARVED, self.letters))

    def draw(self):
        now = self.context.clock.time % LOOP
        depth = (cuts_made(max(now - FIRST_CUT, 0) / CUT_EVERY) if now < GATHERED
                 else GENERATIONS - cuts_made((now - GATHERED) / GATHER_EVERY))
        standing = min(math.floor(depth), GENERATIONS - 1)
        crossing = motion.sine(now - LAID, 0, 1, period=GATHERED - LAID, phase=-0.25) if LAID < now < GATHERED else 0
        toward, sunlight = sun_at(crossing)
        lifted = motion.remap(now, *LIFTED, 0, 1)
        return shader(
            COURT, *self.numbers[standing:standing + 2], *self.faces[standing], *self.faces[standing + 1],
            self.letters, self.walls,
            stones=self.stones[standing], second=self.second[standing], fixed=self.fixed,
            work=depth - standing, cuts=depth, inlaid=motion.remap(now, *INLAID, 0, 1), lifted=lifted,
            lift=LIFT, aloft=self.aloft(standing, depth - standing, lifted),
            joint=JOINT, hollow=HOLLOW, arris=ARRIS, lippage=LIPPAGE,
            radii=(EDGE / GOLDEN, EDGE / GOLDEN ** 2, EDGE / GOLDEN ** 3), wide=(BRASS[1], STEEL[1]),
            pin=(PIN.real, PIN.imag), foot=COURT_ENDS, columns=(REGISTER, COLUMN, GENERATIONS + 1, THRESHOLD),
            fresh=CUT, mortar=MORTAR, chalk=CHALK, brass=BRASS[0], steel=STEEL[0],
            sun=toward, sunlight=sunlight, sky=SKY, shaded=SHADED,
            eye=EYE, settled=SETTLED, front=(FRONT, HIGH, BAY, STOREY), faced=FACED, glass=GLASS,
            zenith=ZENITH, haze=HAZE, cloud=CLOUD, drift=self.context.clock.time * DRIFT,
            trees=TREES, leaf=LEAF)

    def aloft(self, standing, work, lifted):
        """How near the pin and how far from it setts are in the air."""
        stones = self.stones[standing][3 * (self.second[standing] + self.fixed):].reshape(-1, 12)
        turns = stones[:, 11]
        down, again = (work - 0.45 - 0.45 * turns) / 0.1, (lifted - 0.8 * turns) / 0.2
        moving = stones[stones[:, :8].any(1) & ((0 < down) & (down < 1) | (0 < again) & (again < 1))]
        if not len(moving):
            return 0, -1
        corners = moving[:, 0:8:2] + 1j * moving[:, 1:8:2]
        middles = corners[:, ::2].mean(1)
        away, wide = np.abs(middles - PIN), np.abs(corners - middles[:, None]).max(1)
        return float((away - wide).min()), float((away + wide).max())
