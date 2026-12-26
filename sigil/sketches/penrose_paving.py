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

The court is bounded. An iron drain runs round all four sides, the outer setts
cut along it, and a kerb of York stone stands up a little beyond. At the foot
the court comes to a threshold of slate and a step down. The threshold is cut
by the rule that the setts are: measured back from one stop at its right end,
a slab begins where the side of a sett stood at each cut and runs to where the
next stood, so every slab is longer than the next by the golden ratio, but for
the last, which is the side of a finished sett whole. The slab of cut 0 and
the blocks at either end lie there from the start. Each of the others is let
down onto its own combed and chalked bed as its cut begins, and is lettered
from the top down before the next: the number of the cut, how many fat setts
and how many thin show in this court, their ratio here, and their ratio in the
whole sun, where it comes to the golden ratio. At cut 0 the count is of the
ten halves themselves. The second slab and the third have either sett in
outline, with its sharp angle and the lines each half is cut along, and the
sett itself, laid, a little smaller than those of the court. The fourth has
the sun after three cuts.

The name is cut into the first slab, and along the front of all of them the
bed of a measure: grooves with a rough floor, lime on it, and the shadow of
one wall. When the court is laid and its arcs go in, outward from the pin, the
grooves are filled from left to right, the name with brass and the measure
with brass for the sides of the setts and steel, in metres, beside it, and
what the court comes to is cut in the flags below. Feet have dished the edge
of the step in the middle and keep the brass bright there, and its edge has
lost a flake or two. The drain rusts the slate beside it, water has run down
over the flags from the joints, and the step throws its shadow on them, longer
as the sun gets lower.

EDIT THESE FIRST
  EDGE, GENERATIONS: a finished sett's side, and how many cuts lead to it, from four to seven. The side they begin from
    is as long as the measure on the threshold, so with a cut more or less the edge has to shrink or grow by the golden
    ratio: 126.2 for five cuts, 48.2 for seven.
  MILLIMETRES: what that side is in the stone, from which every length given in it is worked out.
  KERB, NOSING: how wide the stones round the court are, and where the foot steps down. What is on the slabs moves with
    them, and is smaller where it has less room.
  STEP, UPSTAND, WORN: how far it steps down, how far a kerb stands up, and where feet cross, how widely and how deep.
  INSET: how deep the grooves are that the metal of the threshold goes into.
  LIMESTONE, SLATE: the beds each rhomb is cut from, two tones a bed.
  JOINT, ARRIS, LIPPAGE: the mortar between two setts, how far their edges are eased, how far one stands over the next.
  HOLLOW, LIFT, TOOLING: how deep a joint is struck, how high a sett comes down from, how rough its face is.
  BRASS, STEEL: the metals of the two arcs, and how wide each strip is.
  SLAB, CUT, YORK: the slate of the threshold, a letter in it, and the kerbs and flags.
  IRON, RUST, SUNK, TARNISH: the gratings, what the wet makes of them, how deep the silt lies, and brass no foot rubs.
  MORTAR, CHALK, OCHRE: the bed, the snapped lines, iron stain.
  MORNING, NOON, EVENING: where the sun stands, how high in degrees, and its colour.
  SKY, SHADED: what lights a shadow, and its share of all the light.
  EYE, SETTLED: how high the metal is seen from, and how far a strip may lie out of level.
  ZENITH, HAZE, CLOUD, DRIFT: the sky that it mirrors, overhead and lower down, and how fast its clouds go over.
  TREES, LEAF: the trees along the head that it mirrors, how far over the court and how low in the sky, and their green.
  FRONT, HIGH, BAY, STOREY, FACED, GLASS: the building that it mirrors, how far off, how high and how divided.
  FIRST_CUT, CUT_EVERY, INLAID, LIFTED, GATHERED: when each thing is done, in seconds.
  LANDS: when in its cut a slab of the threshold is let down.
"""

import math

import numpy as np

from sigil import Graphics, Path, motion, sketch
from sigil.color import rgba
from sigil.compositor import shader
from sigil.io import image

WIDTH, HEIGHT = 1600, 1200
PAVED = 1022  # how far down setts are laid: past the drain on every side, which they are cut along
KERB, CHANNEL = 22, 22  # how wide the stones round the court are, and the drain inside them, as its gratings are cast
FLOOR = (KERB + CHANNEL, KERB + CHANNEL, WIDTH - KERB - CHANNEL, PAVED - KERB - CHANNEL)
THRESHOLD, NOSING = FLOOR[3] + CHANNEL, 1146  # where the slabs along the foot begin, and the edge that they step down at
PIN = complex(WIDTH, PAVED) / 2
EDGE, GENERATIONS = 78, 6
JOINT, ARRIS, LIPPAGE = 2.0, 0.7, 0.45
HOLLOW, LIFT, TOOLING = 0.8, 16, 0.4
GOLDEN = (1 + math.sqrt(5)) / 2
MILLIMETRES = 300  # a sett's side as it is laid: every length that is given in the stone comes from it

FIRST_CUT, CUT_EVERY = 0.8, 1.8  # seconds: the sun alone, then a generation at a time
LAID = FIRST_CUT + GENERATIONS * CUT_EVERY
INLAID, LIFTED = (LAID + 1, LAID + 5), (30.5, 33)  # when the metal goes in, and when plain setts take its place
GATHERED, GATHER_EVERY = 36.4, 0.5
LANDS = 0.06, 0.24  # when in its own cut a slab of the threshold is let down, and how long that takes, in parts of the cut
LOOP = 40

LIMESTONE = [("#e3ddd0", "#cfc8b8"), ("#dfd6c4", "#cabfa7"), ("#d5d3cc", "#bdbbb2"), ("#e2d9c5", "#cfc2a6")]
SLATE = [("#626b74", "#4c555e"), ("#70757a", "#575c60"), ("#666f69", "#4e5752"), ("#6b656c", "#524c54")]
SLAB, CUT, YORK = "#3d454c", "#adb5b6", ("#b9ab93", "#96907f")
IRON, RUST, SUNK, TARNISH = "#35302e", "#6d452c", 5, "#a39a86"
STEP, UPSTAND, WORN = 9, 2.4, (800, 330, 5)  # how far the foot steps down, how far a kerb stands up, and where feet cross
INSET = 1.0  # how deep the slate is cut out for its metal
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
FAT, THIN, SLABS, DRAIN, FLAGS, KERBS = range(6)  # what a stone is, as the program that lights it knows it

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

// Feet have worn the step down in the middle, where they cross it, and here and there its edge has lost a flake.
fn trodden(x: f32) -> f32 { return exp(-pow((x - params.worn.x) / params.worn.y, 2.0)); }
fn rounded_to(x: f32) -> f32 { return params.nosing - params.worn.z * trodden(x) - 0.6 * noise(vec2<f32>(x * 0.05, 1.0)); }
// One length of the edge in three has a flake gone: where its middle is, how far it goes either way, and how far in.
fn flake(x: f32) -> vec3<f32> {
    let length_of_edge = vec2<f32>(floor(x / 88.0), 61.0);
    let gone = step(0.66, chance(length_of_edge));
    return vec3<f32>((length_of_edge.x + 0.25 + 0.5 * chance(length_of_edge + 3.0)) * 88.0,
                     9.0 + 9.0 * chance(length_of_edge + 5.0), gone * (3.6 + 2.0 * chance(length_of_edge + 7.0)));
}
fn nosing(x: f32) -> f32 {
    let lost = flake(x);
    let off = (x - lost.x) / lost.y;
    return rounded_to(x) - 0.22 * lost.z * sqrt(max(1.0 - off * off, 0.0)) * (0.8 + 0.4 * noise(vec2<f32>(x * 0.8, 8.0)));
}
// Where the pictures are asked what lies at a place: past the worn edge it is the ground below, though a slab was there.
fn beneath(p: vec2<f32>) -> vec2<f32> {
    if p.y < params.nosing - params.worn.z - 4.0 || p.y > params.nosing + 0.5 { return p; }
    return vec2<f32>(p.x, select(p.y, params.nosing + 0.5, p.y > nosing(p.x)));
}

// How far along a length of drain a place is, and how far across it.
fn channel(p: vec2<f32>, row: i32) -> vec2<f32> {
    let one = params.stones[row];
    let off = p - one.xy;
    return vec2<f32>(dot(off, normalize(one.zw - one.xy)), dot(off, normalize(params.stones[row + 1].xy - one.zw)));
}
// The iron grating of the drain: two rows of slots with round ends, the second row half a step along, cast in
// lengths. Out comes how far a place is from a slot.
fn grating(at: vec2<f32>) -> f32 {
    let pitch = 5.6;
    let low = at.y > 11.0;
    let along = at.x + select(0.0, pitch / 2.0, low);
    let off = vec2<f32>((fract(along / pitch) - 0.5) * pitch, max(abs(at.y - select(6.3, 15.7, low)) - 2.7, 0.0));
    // Each casting is closed at its ends.
    let casting = pitch * 23.0;
    let end = casting / 2.0 - abs(fract(at.x / casting) - 0.5) * casting;
    return min(max(length(off) - 1.25, 3.8 - end), max(end - 0.25, 0.0));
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
    if kind > 3.5 { return 0.10 * noise(q * 1.6) + 0.5 * noise(q * vec2<f32>(0.06, 0.13)) + 0.35 * noise(q * 0.31); }
    return select(stepped * 0.75 + fine, stepped * 0.16 + fine, kind > 1.5);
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

// York stone is a hard sandstone, buff where the iron in it has turned and grey where it has not, in thin even bands.
fn york(q: vec2<f32>, luck: f32) -> vec3<f32> {
    let band = cloud(q * vec2<f32>(0.007, 0.030) + luck);
    let turned_grey = smoothstep(0.25, 0.75, band + 0.3 * chance(vec2<f32>(luck, 2.0)) - 0.15);
    var color = mix(params.york[0].rgb, params.york[1].rgb, turned_grey);
    color = mix(color, params.ochre.rgb, 0.22 * smoothstep(0.60, 0.8, cloud(q * vec2<f32>(0.012, 0.05) + luck + 9.0)));
    return color * (0.80 + 0.14 * noise(q * 2.3) + 0.12 * chance(floor(q * 2.0)) + 0.10 * noise(q * 0.21));
}

// Water that comes over the step at a joint or a flake runs down over the flag, wider and less straight as it goes. Most
// of it dries on the way, and the dirt it carried to its edge is left there in a line.
fn ran(p: vec2<f32>, begins: f32, luck: f32) -> f32 {
    let down = p.y - params.nosing + 4.0;
    let reach = 24.0 + 34.0 * chance(vec2<f32>(luck, 51.0));
    let ragged = noise(p * vec2<f32>(0.16, 0.10) + luck) + 0.5 * noise(p * 0.45 + luck) - 0.75;
    let wide = 2.5 + (0.10 + 0.30 * chance(vec2<f32>(luck, 53.0))) * down + 7.0 * ragged * min(down / 20.0, 1.0);
    let strayed = (noise(vec2<f32>(p.y * 0.05, luck + 9.0)) - 0.5) * min(down, 40.0) * 0.7;
    let off = vec2<f32>((p.x - begins - strayed) / max(wide, 1.0), max(down / reach + 0.5 * ragged - 0.45, 0.0) / 0.55);
    let out = length(off);
    let within = (1.0 - smoothstep(0.70, 1.05, out)) * (0.25 + 0.75 * exp(-down / 14.0));
    return within + 0.30 * exp(-pow((out - 0.92) / 0.09, 2.0));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let read = vec2<i32>(round(textureLoad(input0, vec2<i32>(beneath(p)), 0).rg * 255.0));
    var row = (read.x + read.y * 256) * 3;
    let near = ground(p, row);
    if near.inside < 0.0 {
        let beside = vec2<i32>(round(textureLoad(input0, vec2<i32>(beneath(p + near.away * 1.6)), 0).rg * 255.0));
        row = (beside.x + beside.y * 256) * 3;
    }
    let one = params.stones[row];
    let two = params.stones[row + 1];
    let traits = params.stones[row + 2];
    let luck = traits.y;
    // A stone's bed runs as it was sawn from the block, not as the stone lies.
    let bedded = select((chance(vec2<f32>(luck, 3.0)) - 0.5) * 6.28, 0.0, traits.x > 1.5);
    let q = turned(p - (one.xy + two.xy) / 2.0, bedded) + luck * 31.7;
    if traits.x > 2.5 && traits.x < 3.5 {
        let at = channel(p, row);
        let here = grating(at);
        if params.sloping > 0.5 {
            let beside = vec2<f32>(grating(at + vec2<f32>(0.4, 0.0)), grating(at + vec2<f32>(0.0, 0.4)));
            let rises = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), beside) - smoothstep(0.0, 1.0, here);
            let sloped = rises * 0.7 + (noise(p * 1.4) - 0.5) * 0.12;
            return vec4<f32>(clamp(sloped, vec2<f32>(-1.0), vec2<f32>(1.0)) * 0.5 + 0.5, 0.0, 1.0);
        }
        // Cast iron goes nearly black out of doors, one casting more than the next, and rusts where the wet lies longest:
        // round the slots and at the joints between the castings.
        let casting = floor(at.x / (5.6 * 23.0)) + luck;
        let wet = 1.0 - smoothstep(0.1, 1.5, here);
        let rust = clamp(wet * 1.3 * noise(p * 0.21 + 3.0) + 0.9 * smoothstep(0.55, 0.8, cloud(p * 0.045 + 9.0)), 0.0, 1.0);
        var iron = params.iron.rgb * (0.7 + 0.6 * chance(vec2<f32>(casting, 4.0)) + 0.25 * noise(p * 0.8));
        iron = mix(iron, params.rust.rgb * (0.6 + 0.6 * noise(p * 0.9 + 5.0)), 0.45 * rust);
        // What was swept in: grit fills some slots, and a leaf or two lies across.
        let slot = floor(vec2<f32>(at.x / 5.6 + select(0.0, 0.5, at.y > 11.0), at.y / 11.0));
        let filled = step(0.86, chance(slot + 31.0)) * (0.4 + 0.5 * noise(p * 1.7));
        var color = mix(params.ochre.rgb * 0.45 * filled, iron, smoothstep(-0.25, 0.35, here));
        let stretch = floor(at.x / 74.0) + floor(luck) * 100.0;
        let fell = turned(at - vec2<f32>((floor(at.x / 74.0) + 0.2 + 0.6 * chance(vec2<f32>(stretch, 6.0))) * 74.0,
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
    // No two slabs of the threshold came from one bed.
    let bed = i32(floor(chance(vec2<f32>(luck, 5.0)) * 3.999)) * 2;
    var color = mix(params.slab.rgb, params.slate[bed + 1].rgb * 0.78, 0.55)
        * (0.84 + 0.2 * cloud(q * 0.017) + 0.09 * noise(q * 0.4) + 0.09 * noise(q * 1.1));
    if traits.x < 0.5 { color = limestone(q, luck); }
    else if traits.x < 1.5 { color = slate(q, luck); }
    else if traits.x > 3.5 { color = york(q, luck); }
    if traits.x > 1.5 {
        // What the wet leaves: rust beside the drain, and stains below the step.
        let shed = min(min(abs(p.x - params.court.x + 22.0), abs(p.x - params.court.z - 22.0)),
                       min(abs(p.y - params.court.y + 22.0), abs(p.y - params.court.w - 22.0)));
        let seeps = smoothstep(0.42, 0.8, noise(p * 0.055 + 40.0)) * exp(-shed / 5.0) * step(p.y, params.nosing - 20.0);
        color = mix(color, params.rust.rgb * (0.75 + 0.5 * noise(p * 0.7)), 0.55 * seeps);
        if traits.x > 3.5 && traits.x < 4.5 {
            let lost = flake(p.x);
            var wet = select(0.0, ran(p, lost.x, lost.x), lost.z > 0.0);
            for (var count = 0; count < i32(params.seams_count); count++) {
                let seam = params.seams[count].x;
                if chance(vec2<f32>(seam, 52.0)) > 0.5 { wet = max(wet, ran(p, seam, seam)); }
            }
            color *= 1.0 - 0.34 * min(wet, 1.0);
        }
    }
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
    var next = coming(beneath(p));
    var near = ground(p, next);
    if near.inside < 0.0 {
        next = coming(beneath(p + near.away * 1.6));
        near = ground(p, next);
    }
    return Laid(next, 0.0, false, true, near.inside, near.away);
}
// How far a stone that is to lie has come down, 0 to 1, or less while its bed is bare, and by how much the plain one
// that takes its place has.
fn fallen(turn: f32) -> vec2<f32> {
    // A slab of the threshold comes at the beginning of its own cut, and has the rest of it to be lettered in.
    if turn < -1.5 { return vec2<f32>((params.cuts + turn + 3.0 - params.landing.x) / params.landing.y, -1.0); }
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
    if turn >= 0.0 && fell.x <= -0.5 {
        let old = number(textureLoad(input0, unit(p), 0)) * 3;
        let near = ground(p, old);
        return Laid(old, 0.0, true, false, near.inside, near.away);
    }
    stone.lift = lifted(fell);
    stone.plain = fell.y > 0.0;
    if fell.x <= 0.0 || (fell.y > -0.4 && fell.y <= 0.0) { return Laid(-1, 0.0, true, true, stone.inside, stone.away); }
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
    // The stone stops short of the edge by half a joint, and one that meets the drain is cut off along it.
    let back = (stands + half - params.joint / 2.0) / slow;
    let short = params.joint / 2.0 / slow;
    var came = min(back.x, back.y);
    var goes = min(on.x - short.x, on.y - short.y);
    if params.stones[row + 2].w >= 0.0 {
        let middle = (params.court.xy + params.court.zw) / 2.0;
        let broad = (params.court.zw - params.court.xy) / 2.0 - params.joint / 2.0;
        let quick = max(abs(toward), vec2<f32>(0.001));
        let within = (over - middle) * sign(toward);
        came = min(came, min((within.x + broad.x) / quick.x, (within.y + broad.y) / quick.y));
        goes = min(goes, min((broad.x - within.x) / quick.x, (broad.y - within.y) / quick.y));
    }
    let through = smoothstep(0.0, 0.8, came + goes);
    let top = params.stones[row + 2].z + lift;
    return vec2<f32>(through * smoothstep(-0.25, 0.45, top - max(ray - came * rise, low) - 0.15), out);
}

// How much of a place the slate is cut out at for its metal.
fn cut_out(p: vec2<f32>) -> f32 {
    let last = vec2<i32>(frame.resolution) - 1;
    let read = textureLoad(input6, clamp(vec2<i32>(p * frame.pixel_ratio), vec2<i32>(0), last), 0);
    return min(read.r + read.b, 1.0);
}
// The wall of a groove on the side of the sun throws its shadow over the floor, as far as the groove is deep for the
// height of the sun.
fn sunk_in(p: vec2<f32>, toward: vec2<f32>, rise: f32) -> f32 {
    var shown = 1.0;
    for (var count = 1; count <= 5; count++) {
        shown = min(shown, smoothstep(0.15, 0.85, cut_out(p + toward * params.inset / rise * f32(count) / 5.0)));
    }
    return shown;
}

// How far the sun gets to a place, over the setts and the joints that stand toward it.
fn lit(p: vec2<f32>, own: i32, low: f32, toward: vec2<f32>, rise: f32) -> f32 {
    var shown = 1.0;
    var level = params.lippage * 1.8;
    if own >= 0 && params.stones[own + 2].x > 2.5 {
        // The kerbs stand up beside the drain. The ground below the step lies in the shadow of the step.
        level = params.upstand + 0.6;
        if low < -params.step * 0.5 {
            level = low + 1.0;
            let first = (p.y - nosing(p.x)) / max(-toward.y, 0.05);
            let came = (p.y - rounded_to(p.x + toward.x * first)) / max(-toward.y, 0.05);
            shown = smoothstep(-0.35, 0.55, low + came * rise);
        }
    }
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
    let landing = params.landing.z > 0.5 && p.y > params.court.w;
    if !landing && (away + reach < params.aloft.x || away - reach > params.aloft.y) { return shown; }
    along = 0.0;
    for (var count = 0; count < 12; count++) {
        let ray = low + along * rise;
        let over = p + toward * along;
        if ray > highest || shown < 0.02 || any(over < vec2<f32>(0.0))
            || any(over * frame.pixel_ratio > frame.resolution) { break; }
        let row = meant(over).row;
        let found = crossed(over, toward, row, low, ray, rise);
        // A slab comes down with the sett that is let into it, and neither shades the other.
        let turn = params.stones[row + 2].w;
        let together = turn < -1.5 && own >= 0 && turn == params.stones[max(own, 0) + 2].w;
        if row != own && !together { shown = min(shown, 1.0 - found.x); }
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

// A slab is lettered from the top down once it lies. The flags below say what the whole court comes to: they are cut from
// the left once it is laid, and are bare again when the first of it is taken up.
fn lettered(p: vec2<f32>, kind: f32, turn: f32) -> f32 {
    if kind > 3.5 {
        return step(p.x, params.let_in) * step((p.y - params.nosing) / 60.0, (params.cuts - params.whole) / 0.3 + 1.0);
    }
    if turn > -1.5 { return 1.0; }
    return step((p.y - params.court.w) / (params.nosing - params.court.w), (params.cuts + turn + 3.0 - 0.35) / 0.6);
}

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
    if stone.row < 0 {
        slope = slope * 0.4 + combed(p);
        if p.y > params.court.w {
            // Where the slabs are to meet is snapped across the bed.
            let dust = 0.45 + 0.75 * noise(p * 0.9) * (0.5 + noise(p * 0.12));
            color = mix(color, params.chalk.rgb, clamp((1.0 - smoothstep(0.6, 1.5, stone.inside)) * dust, 0.0, 1.0));
        }
    }
    var metal = vec4<f32>(0.0);
    var open = 0.7;
    var on = 0.0;
    var cut = 0.0;
    var smooth_face = 0.0;
    var open_to = 1.0;
    var rim = vec3<f32>(0.0);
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
        if traits.x > 2.5 && traits.x < 3.5 {
            // The sun comes down through one slot and falls on the silt under another.
            let at = channel(p, stone.row);
            let sunk = params.sunk / params.sun.z * params.sun.xy;
            let fallen_in = 1.0 - smoothstep(-0.5, 0.3, grating(channel(p + sunk, stone.row)));
            let through = 1.0 - smoothstep(-0.35, 0.2, grating(at));
            let wet = smoothstep(0.45, 0.7, noise(at * vec2<f32>(0.05, 0.02) + traits.y));
            face += through * (fallen_in * params.ochre.rgb * 0.55 * (0.5 + noise(p * 1.9)) + wet * params.haze.rgb * 0.13);
        } else if traits.x > 1.5 {
            // The letters are cut in a V, whose walls are fresh stone.
            let walls = textureLoad(input7, pixel, 0);
            let turned_out = lettered(p, traits.x, traits.w);
            cut = walls.b * turned_out;
            // Slate is pale where it is freshly cut. York stone is not, and is read by the dirt that lies in the V.
            let dirt = params.iron.rgb * 0.8;
            let silted = smoothstep(0.02, 0.20, walls.g) * (0.72 + 0.28 * noise(p * 0.9));
            face = mix(face, select(params.fresh.rgb, mix(face, dirt, silted), traits.x > 3.5), cut);
            smooth_face *= 1.0 - cut;
            let rises = (walls.r - 0.5) * 6.2832;
            dressed = mix(dressed, vec2<f32>(cos(rises), sin(rises)) * select(1.0, 0.6, traits.x > 3.5), cut);
            // The edge of the step is rounded by feet, and more so the more of them cross it.
            let edge = nosing(p.x) - p.y;
            let feet = trodden(p.x);
            if edge > 0.0 {
                let leans = clamp(1.0 - (rounded_to(p.x) - p.y) / (4.5 + 3.5 * feet), 0.0, 1.0);
                dressed.y -= 1.5 * leans * leans;
                // Rubbed smooth, it gives back the low sky where it begins to lean, and most where most feet cross.
                rim = mix(params.haze.rgb, params.fresh.rgb, 0.7) * (0.20 + 0.22 * feet) * smoothstep(0.10, 0.34, leans)
                    * smoothstep(0.66, 0.40, leans) * (0.4 + 0.9 * noise(p * vec2<f32>(0.11, 1.5)));
                // A flake leaves a hollow of fresh slate, shallow as a shell, that falls away to the edge.
                let lost = flake(p.x);
                let off = vec2<f32>(p.x - lost.x, p.y - rounded_to(p.x)) / vec2<f32>(lost.y, max(lost.z, 0.01));
                let round = length(off) + 0.5 * (noise(p * vec2<f32>(0.30, 0.8)) - 0.5);
                let hollow = (1.0 - smoothstep(0.86, 1.0, round)) * step(0.01, lost.z);
                face = mix(face, params.fresh.rgb * (0.74 + 0.12 * sin(round * 13.0)), 0.7 * hollow);
                dressed = mix(dressed, vec2<f32>(0.3 * off.x, -0.16), hollow);
                rim *= 1.0 - hollow;
            } else if traits.x > 3.5 {
                open_to = 1.0 - 0.55 * exp(edge / 5.0);
            }
            if traits.x < 2.5 {
                // Brass and steel are let in level with the slate, each in a groove that is cut for it first.
                let let_in = textureLoad(input6, pixel, 0).rgb;
                let covered = min(let_in.r + let_in.b, 1.0) * turned_out;
                let filled = step(p.x, params.let_in);
                let hair = max(cut_out(p + azimuth * 1.2), 0.5 * cut_out(p - azimuth * 1.2)) * turned_out;
                face *= 1.0 - 0.72 * max(covered, hair) * filled;
                let empty = covered * (1.0 - filled);
                if empty > 0.0 {
                    // The groove waiting: a floor left rough by the chisel, lime of the bedding on it, and walls that lean.
                    let struck = vec2<f32>(p.x * 0.8 + p.y * 0.6, p.y * 0.8 - p.x * 0.6) * vec2<f32>(0.30, 1.3);
                    let bedding = smoothstep(0.55, 0.90, noise(p * 0.12 + 70.0) + 0.25 * noise(p * 0.9))
                        * (0.4 + 0.6 * noise(p * 1.7));
                    let leans = vec2<f32>(cut_out(p + vec2<f32>(0.7, 0.0)) - cut_out(p - vec2<f32>(0.7, 0.0)),
                                          cut_out(p + vec2<f32>(0.0, 0.7)) - cut_out(p - vec2<f32>(0.0, 0.7)));
                    let bruised = mix(face, params.fresh.rgb, 0.16) * (0.86 + 0.22 * noise(struck));
                    let floored = mix(bruised, params.mortar.rgb * 0.72, 0.5 * bedding);
                    let wall = params.fresh.rgb * (0.40 + 0.35 * noise(p * 0.35));
                    face = mix(face, mix(floored, wall, min(length(leans), 1.0)), empty);
                    let rough = vec2<f32>(noise(struck + 0.4), noise(struck + 30.0)) - 0.5;
                    dressed = mix(dressed, rough * 0.12 - leans * params.inset, empty);
                    shown *= mix(1.0, sunk_in(p, azimuth, params.sun.z / length(params.sun.xy)), empty);
                    smooth_face *= 1.0 - empty;
                    open_to *= 1.0 - 0.2 * empty;
                }
                if filled * covered > 0.0 {
                    let brass = let_in.r > let_in.b;
                    var bright = polished(p, p.y / 5.0, vec2<f32>(1.0, 0.0), brass, traits.y, shown);
                    // Feet keep it bright; where none come it goes dull, and everywhere it is pitted.
                    if brass {
                        let dull = 0.6 * (1.0 - feet) * noise(p * vec2<f32>(0.03, 0.12) + 5.0)
                            + 0.35 * step(0.82, noise(p * 1.1 + 60.0));
                        let pale = dot(bright, vec3<f32>(0.3, 0.5, 0.2)) * 1.5 * params.brass.rgb;
                        bright = mix(bright, pale, 0.45) * mix(vec3<f32>(1.27), params.tarnish.rgb, dull);
                    } else {
                        // A measure is ground dull, so that its figures are read at any hour.
                        let ground_dull = params.steel.rgb
                            * (params.sky.rgb * 0.16 + params.sunlight.rgb * (0.22 + 0.18 * shown));
                        bright = mix(bright, ground_dull * (0.92 + 0.16 * noise(p * vec2<f32>(0.09, 3.1))), 0.78);
                    }
                    // What is engraved in it is filled with black wax.
                    metal = vec4<f32>(bright * (1.0 - 0.88 * let_in.g), filled * covered * on);
                }
            }
        } else if traits.w < 0.0 || (stone.comes && !stone.plain) {
            // The two arcs. Metal is let in after its groove has been cut, round from one edge to the other.
            let start = select((params.inlaid - 0.7 * traits.w) / 0.3, 2.0 * step(p.x, params.let_in), traits.w < 0.0);
            if start > 0.0 {
                // The patterns in the threshold are smaller than the setts of the court, and their arcs with them.
                let size = select(1.0, distance(one.xy, one.zw) / (params.radii.x + params.radii.y), traits.w < 0.0);
                let radii = params.radii * size;
                let wide = params.wide * size;
                let radius = select(radii.y, radii.x, traits.x < 0.5);
                let warm = strip(p, one.zw, one.xy, two.xy, radius, wide.x);
                let cold = strip(p, two.zw, one.xy, two.xy, radii.z, wide.y);
                let brass = warm.x < cold.x || warm.x < 0.9;
                let arc = select(cold, warm, brass);
                let corner = select(two.zw, one.zw, brass);
                let out = normalize(p - corner);
                let strayed = length(p - corner) - select(radii.z, radius, brass);
                let done = step(arc.w, start * 2.0 - 1.0);
                // Cut, the groove is dark right across. Filled, a hair of it shows, and more of it away from the sun.
                let hair = mix(1.0, select(0.85, 0.45, brass) + 0.55 * max(dot(out * sign(strayed), -azimuth), 0.0), done);
                let groove = step(arc.w, start * 2.0) * (1.0 - smoothstep(0.1, select(1.4, 1.0, brass), arc.x)) * hair;
                let filled = done * (1.0 - smoothstep(-1.5 * soft, 1.5 * soft, arc.x)) * on;
                face *= 1.0 - min(0.75 * groove, 0.9);
                dressed = mix(dressed, tilt(stone.row), filled);
                metal = vec4<f32>(polished(p, strayed / (select(wide.y, wide.x, brass) / 2.0),
                                           arc.yz, brass, traits.y, shown), filled);
            }
        }
        dressed -= stone.away * 0.32 * clamp(1.0 - worn / params.arris, 0.0, 1.0);
        color = mix(color, face, on);
        slope = mix(slope, dressed, on);
        open = mix(open, 1.0, on) * open_to;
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
    faced = mix(faced, clamp(faced, 0.42, 1.5), cut);
    let direct = params.sunlight.rgb * (1.0 - params.shaded) * faced;
    // Less of the sky reaches the wall of a letter, and slate gives back a broad pale gleam where it leans to the sun.
    let sky = params.sky.rgb * params.shaded * (1.5 - 0.4 * cut) * open * (0.4 + 0.6 * normal.z);
    let halfway = normalize(params.sun.xyz + vec3<f32>(0.0, 0.0, 1.0));
    let gleam = params.sunlight.rgb * 0.20 * smoothstep(0.80, 1.0, dot(normal, halfway)) * smooth_face * shown;
    // The arris between a letter and the face is where its light wall is whitest.
    let arris = params.sunlight.rgb * 0.45 * 4.0 * cut * (1.0 - cut) * smoothstep(1.0, 1.4, faced);
    let seen = mix(color * (direct * shown + sky) + gleam + arris + rim * on, metal.rgb, metal.a);
    // What is nearly white is rolled off, not cut off.
    return vec4<f32>(min(seen, vec3<f32>(0.75)) + 0.25 * (1.0 - exp(-max(seen - 0.75, vec3<f32>(0.0)) / 0.25)), 1.0);
}
"""

# Letters cut in a V. Both walls of a stroke fall as steeply from its edges and meet in a sharp line down its middle, so
# which way a wall faces is known by where the nearest of what is not cut lies. Out come the way it rises, as a part of a
# turn, how far in from the edge of the stroke a place is, in fours of a unit, and how much is cut away.
CARVED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let here = vec2<i32>(uv * frame.resolution);
    let covered = textureLoad(input0, here, 0).a;
    if covered < 0.02 { return vec4<f32>(0.5, 0.0, 0.0, 1.0); }
    let last = vec2<i32>(frame.resolution) - 1;
    var outward = vec2<f32>(0.00001, 0.0);
    var nearest = 9.0;
    for (var down = -9; down <= 9; down++) {
        for (var across = -9; across <= 9; across++) {
            let off = vec2<f32>(f32(across), f32(down));
            let there = textureLoad(input0, clamp(here + vec2<i32>(across, down), vec2<i32>(0), last), 0).a;
            // The nearer by far outweighs the further.
            outward += (1.0 - there) * off / pow(dot(off, off) + 0.5, 3.0);
            nearest = min(nearest, length(off) + 9.0 * there);
        }
    }
    let rises = atan2(outward.y, outward.x) / 6.2832 + 0.5;
    return vec4<f32>(rises, clamp(nearest / frame.pixel_ratio / 4.0, 0.0, 1.0), covered, 1.0);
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
    """The whole rhombs of the halves that reach the paved ground, one to a pair: apex, first, far apex, second."""
    apex, first, second = halves.T
    corners = np.stack([apex, first, first + second - apex, second], 1)
    x, y = corners.real, corners.imag
    corners = corners[(x.max(1) > 0) & (x.min(1) < WIDTH) & (y.max(1) > 0) & (y.min(1) < PAVED)]
    return corners[np.unique(np.round(corners.mean(1) * 8), return_index=True)[1]]


def rhomb(middle, angle, side):
    """A sett on its long diagonal, laid level about ``middle``, whose sharp corners have ``angle`` degrees."""
    half = math.radians(angle) / 2
    across, down = side * math.cos(half), side * math.sin(half) * 1j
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
    height = (chance.uniform(-LIPPAGE, LIPPAGE, count) if kind < SLABS
              else np.full(count, {FLAGS: -STEP, KERBS: UPSTAND}.get(kind, 0)))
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
        begins, top, ends, bottom = (FLOOR if stone[-1] >= 0 else (0, NOSING, WIDTH, HEIGHT) if stone[8] == FLAGS
                                     else (0, 0, WIDTH, NOSING))
        left, right = (int(np.clip(edge, begins, ends)) for edge in (corners.real.min(), corners.real.max() + 1))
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
    left, top, right, bottom = FLOOR
    kinds = stones[np.unique(onto[top:bottom, left:right]), 8]
    return np.count_nonzero(kinds == FAT), np.count_nonzero(kinds == THIN)


def listed(stones, most):
    """Stones as rows of four, followed by empty ones: a list that grows has its program made anew, one of a length not."""
    return np.pad(stones, ((0, most - len(stones)), (0, 0))).reshape(-1, 4)


def table(numbers):
    """The numbers of the stones as a picture that a program looks them up in."""
    return image(np.stack([numbers % 256, numbers // 256, numbers * 0], -1).astype(np.uint8))


# The foot. The threshold is cut as the sun is: measured back from one stop, a slab begins where the side of a sett stood
# at each cut, and runs to where the next one did. The last is the side of a finished sett, whole. All that is on the slabs
# is placed from their edges and from the step, so that it moves with them.

STOP = (WIDTH + EDGE * GOLDEN ** GENERATIONS) / 2
MARKS = [STOP - EDGE * GOLDEN ** (GENERATIONS - cut) for cut in range(GENERATIONS + 1)]
SLAB_ENDS = (KERB, *MARKS, STOP, WIDTH - KERB)
FLAG_ENDS = (-20, MARKS[0] - 14, 640, 870, 1058, STOP + 14, WIDTH + 20)  # the ground below, a long flag under each line
RULE = (NOSING - 39, NOSING - 26, NOSING - 11)  # the brass, and against it the steel
ROWS = [THRESHOLD + 26, *np.linspace(THRESHOLD + 46, RULE[0] - 9, 4)]
SMALL = 10.2 * min((MARKS[0] - KERB) / 78, 1)  # the lettering of the end blocks, which have to hold it
# Two thin setts stand one over the other in the slab of the second cut, and a fat one beside another in that of the first.
SIDE = (RULE[0] - THRESHOLD - 31) / 3.81 / math.sin(math.radians(18))
RISE = SIDE * math.sin(math.radians(18))
CUTTING = (MARKS[1] + 114 + 1j * (THRESHOLD + RULE[0]) / 2, MARKS[2] + 124 + 1j * (THRESHOLD + 20.5 + 0.81 * RISE))
PATTERNS = (MARKS[1] + 256 + 1j * (THRESHOLD + RULE[0]) / 2, MARKS[2] + 124 + 1j * (RULE[0] - 5 - RISE))


def box(left, top, right, bottom):
    """The corners of a stone cut square."""
    return np.array([left + top * 1j, right + top * 1j, right + bottom * 1j, left + bottom * 1j])


def coursed(start, end, chance):
    """Where the joints fall in a run of kerb, no two stones of one length."""
    lengths = chance.uniform(0.75, 1.25, max(round((end - start) / 190), 1))
    return start + np.insert(np.cumsum(lengths), 0, 0) * (end - start) / lengths.sum()


def bounds():
    """What bounds the court: the kerbs, the drain inside them, the ground below the step, the slabs, and a pattern of either
    sett let into the slab of its own cut."""
    chance = np.random.default_rng(4)
    left, top, right, bottom = FLOOR
    runs = coursed(0, WIDTH, chance), coursed(KERB, NOSING, chance), coursed(KERB, NOSING, chance)
    # The kerbs go on beyond the picture on every side.
    head = [-20, *runs[0][1:-1], WIDTH + 20]
    kerbs = [box(start, -20, end, KERB) for start, end in zip(head, head[1:])]
    for run, begins, ends in (runs[1], -20, KERB), (runs[2], WIDTH - KERB, WIDTH + 20):
        # The last of each run reaches past the edge that it is worn back from.
        kerbs += [box(begins, start, ends, end + 9 * (end == run[-1])) for start, end in zip(run, run[1:])]
    drains = [box(KERB, KERB, WIDTH - KERB, top), box(KERB, bottom, WIDTH - KERB, THRESHOLD),
              box(KERB, top, left, bottom)[[3, 0, 1, 2]], box(right, top, WIDTH - KERB, bottom)[[1, 2, 3, 0]]]
    flags = [box(start, NOSING - 9, end, HEIGHT + 60) for start, end in zip(FLAG_ENDS, FLAG_ENDS[1:])]
    slabs = [box(start, THRESHOLD, end, NOSING + 9) for start, end in zip(SLAB_ENDS, SLAB_ENDS[1:])]
    # A stone that is always there has the turn -1, and one that comes with a cut is as much below -2 as that cut is on.
    comes = [-1, *(-2 - cut for cut in range(GENERATIONS + 1)), -1]
    fixed = [rows(np.array(corners), kind, np.full(len(corners), -1), chance)
             for corners, kind in ((kerbs, KERBS), (drains, DRAIN), (flags, FLAGS))]
    return np.vstack([*fixed, rows(np.array(slabs), SLABS, comes, chance),
                      rows(rhomb(PATTERNS[0], 72, SIDE)[None], FAT, [-3], chance),
                      rows(rhomb(PATTERNS[1], 36, SIDE)[None], THIN, [-4], chance)])


def scribed(pen, corners, angle):
    """A sett in outline with the lines each half of it is cut along, the two parts of a cut side, and its sharp angle."""
    apex, first, far, second = corners
    thin = angle == 36
    pen.no_fill()
    pen.stroke("white")
    pen.stroke_width(1.6)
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
    pen.text_align("center", "middle")
    side = (apex, first) if thin else (first, apex)
    out = -1j * (first - apex) / abs(first - apex) * (1 if thin else -1)
    for share, said in ((0.5 / GOLDEN, "φ"), ((1 + 1 / GOLDEN) / 2, "1")):
        at = side[0] + (side[1] - side[0]) * share + out * 9
        pen.text(said, at.real, at.imag, font_family=FACE, font_size=14, font_weight=700)
    sharp, along = (apex, far - apex) if thin else (first, second - first)
    at = sharp + along / abs(along) * (35 if thin else 22)
    pen.text(f"{angle}°", at.real, at.imag, font_family=FACE, font_size=10, font_weight=900)


def lettering(generations, sun_cut):
    """What is cut into the slabs and the ground below them, and beside it what is let into them, drawn once: brass in
    red, steel in blue, and with green over either what is engraved in it."""
    pen, metal = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
    metal.no_stroke()
    metal.fill("black")
    metal.rect(0, 0, WIDTH, HEIGHT)

    def words(said, x, y, size, spacing=0.8, align="left", weight=900, onto=pen, color="white", within=None):
        """A line of capitals, set smaller where it would be longer than the ``within`` it is given."""
        style = {"font_family": FACE, "font_weight": weight}
        if within:
            fit = min(within / onto.text_layout(said, font_size=size, letter_spacing=spacing, **style).width, 1)
            size, spacing = size * fit, spacing * fit
        onto.no_stroke()
        onto.fill(color)
        onto.text_align(align, "alphabetic")
        onto.text(said, x, y, font_size=size, letter_spacing=spacing, **style)

    # The name and the lines under it fill what the numbers leave of the first slab.
    title, room = MARKS[0] + 58, MARKS[1] - MARKS[0] - 70
    words("PENROSE PAVING", title - 2, ROWS[0] + 20, 60, 3.6, weight=700, onto=metal, color="#ff0000", within=room)
    for line, said in zip(ROWS[2:], ("P3, CUT FROM A SUN OF TEN THIN HALVES",
                                     "FAT RHOMB OF 72° LIMESTONE · THIN RHOMB OF 36° SLATE",
                                     "BRASS MEETS BRASS, STEEL MEETS STEEL · NO PERIOD CAN FORM")):
        words(said, title, line, 13, 0.8, within=room)

    for said, line in zip(("CUT", "FAT, HERE", "THIN, HERE", "FAT : THIN", "WHOLE SUN"), ROWS):
        words(said, SLAB_ENDS[1] - 6, line, SMALL, 0.3, "right")
        words(said, STOP + 6, line, SMALL, 0.3)
    for cut, (fat, thin, whole) in enumerate(generations):
        # A generation with none of one kind has no ratio to give. A narrow slab has its numbers small.
        ratios = [f"{ratio:.3f}" if ratio else "–" for ratio in (thin and fat / thin, whole)]
        column = min(SLAB_ENDS[cut + 2] - MARKS[cut] - 6, 42)
        words(str(cut), MARKS[cut] + column, ROWS[0], 27, 0, "right", 700, within=column - 5)
        for line, said in zip(ROWS[1:], (str(fat), str(thin), *ratios)):
            words(said, MARKS[cut] + column, line, 13.6, 0.3, "right", within=column - 5)

    scribed(pen, rhomb(CUTTING[0], 72, SIDE), 72)
    scribed(pen, rhomb(CUTTING[1], 36, SIDE), 36)
    for name, places in ("CUT", CUTTING), ("LAID", PATTERNS):
        words(name, places[0].real - 0.60 * SIDE, places[0].imag + 0.62 * SIDE, 11, 0.6, "center")
        words(name, places[1].real + 0.80 * SIDE, places[1].imag + 0.33 * SIDE, 11, 0.6, "center")
    # The sun itself after three cuts, small.
    pen.no_fill()
    pen.stroke("white")
    pen.stroke_width(1.2)
    middle, small = MARKS[3] + 86 + 1j * (THRESHOLD + RULE[0]) / 2, 36 / (EDGE * GOLDEN ** GENERATIONS)
    for halves in sun_cut:
        apex, first, second = ((halves - PIN) * small + middle).T
        pen.lines(np.concatenate([np.stack([pairs(apex), pairs(end)], 1) for end in (first, second)]))

    # The rule. On the brass is the side of a sett at each cut, and on the steel the same length in metres.
    top, between, bottom = RULE
    for color, high, low in ("#ff0000", top, between), ("#0000ff", between, bottom):
        metal.no_stroke()
        metal.fill(color)
        metal.rect(MARKS[0], high, STOP - MARKS[0], low - high)
    metre = EDGE / MILLIMETRES * 1000
    metal.fill("#ffff00")
    metal.rect(MARKS[0], between - 0.35, STOP - MARKS[0], 0.7)
    metal.fill("#00ffff")
    for count in range(int((STOP - MARKS[0]) / metre * 100) + 1):
        long = bottom - between if count % 100 == 0 else 5.4 if count % 10 == 0 else 3.8 if count % 5 == 0 else 2.2
        wide = 1 if count % 100 == 0 else 0.6
        metal.rect(STOP - count * metre / 100 - wide / 2, bottom - long, wide, long)
    for count in range(1, int((STOP - MARKS[0]) / metre) + 1):
        words(f"{count} m", STOP - count * metre + 4, bottom - 6.3, 10.5, 0.6, onto=metal, color="#00ffff")
    for cut, mark in enumerate((*MARKS, STOP)):
        metal.fill("#ffff00")
        metal.rect(mark - 0.5, top, 1, between - top)
        if cut <= GENERATIONS:
            said = f"{round(MILLIMETRES * GOLDEN ** (GENERATIONS - cut))} mm"
            if cut == 0:
                said = f"THE SIDE OF THE SUN IS {said}, AND EACH CUT DIVIDES IT BY φ"
            elif cut < 3:
                said = f"CUT {cut}, A SIDE OF {said}"
            words(said, mark + 5, between - 3.3, 9.5, 0.7, weight=700, onto=metal, color="#ffff00",
                  within=SLAB_ENDS[cut + 2] - mark - 7)

    # The two scales are named at one end, and at the other an arrow is cut to the stop that both are measured from.
    words("SIDE", MARKS[0] - 6, between - 2.5, SMALL, 0.3, "right")
    words("METRES", MARKS[0] - 6, bottom - 3.5, SMALL, 0.3, "right")
    pen.path(Path.polygon([(STOP + 4, between), (STOP + 12, between - 4.5), (STOP + 12, between + 4.5)]))
    words("FROM HERE", STOP + 15, between + 4, SMALL * 0.9, 0.2, within=WIDTH - KERB - STOP - 19)

    left, top, right, bottom = FLOOR
    wide, high = ((end - start) * MILLIMETRES / EDGE / 1000 for start, end in ((left, right), (top, bottom)))
    fat, thin, _ = generations[-1]
    words(f"THIS COURT IS {wide:.2f} BY {high:.2f} m, LAID IN {fat + thin} SETTS OF {MILLIMETRES} mm",
          MARKS[0], NOSING + 40, 15, 1.3, weight=700, within=FLAG_ENDS[2] - MARKS[0] - 14)
    words(f"FAT : THIN IN THE WHOLE SUN COMES TO φ = {GOLDEN:.3f}", STOP, NOSING + 40, 15, 1.3, "right", 700,
          within=STOP - FLAG_ENDS[4] - 14)
    return pen, metal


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
        foot = bounds()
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
                                   ochre=OCHRE, york=YORK, court=FLOOR, nosing=NOSING, worn=WORN,
                                   seams=[(seam, 0, 0, 0) for seam in SLAB_ENDS[1:-1]]))
                       for sloping in (0, 1)] for numbers, each in zip(self.numbers, generations)]
        self.fixed = len(foot)
        letters, self.metals = lettering([(*shown(onto, each), len(whole[0]) / len(whole[1]))
                                          for onto, each, whole in zip(numbers, generations, halves)], halves[3])
        self.walls = kept(shader(CARVED, letters))

    def draw(self):
        now = self.context.clock.time % LOOP
        depth = (cuts_made(max(now - FIRST_CUT, 0) / CUT_EVERY) if now < GATHERED
                 else GENERATIONS - cuts_made((now - GATHERED) / GATHER_EVERY))
        standing = min(math.floor(depth), GENERATIONS - 1)
        crossing = motion.sine(now - LAID, 0, 1, period=GATHERED - LAID, phase=-0.25) if LAID < now < GATHERED else 0
        toward, sunlight = sun_at(crossing)
        lifted = motion.remap(now, *LIFTED, 0, 1)
        # The metal of the threshold goes in from the left while the arcs of the court do, and is drawn as it is gathered.
        let_in = min(motion.smoothstep(*INLAID, now), 1 - motion.smoothstep(GATHERED, LOOP - GATHER_EVERY, now))
        return shader(
            COURT, *self.numbers[standing:standing + 2], *self.faces[standing], *self.faces[standing + 1],
            self.metals, self.walls,
            stones=self.stones[standing], second=self.second[standing], fixed=self.fixed,
            work=depth - standing, cuts=depth, whole=GENERATIONS, inlaid=motion.remap(now, *INLAID, 0, 1), lifted=lifted,
            lift=LIFT, aloft=self.aloft(standing, depth - standing, lifted),
            joint=JOINT, hollow=HOLLOW, arris=ARRIS, lippage=LIPPAGE,
            radii=(EDGE / GOLDEN, EDGE / GOLDEN ** 2, EDGE / GOLDEN ** 3), wide=(BRASS[1], STEEL[1]),
            pin=(PIN.real, PIN.imag), court=FLOOR, nosing=NOSING, worn=WORN, step=STEP, upstand=UPSTAND, sunk=SUNK,
            inset=INSET, landing=(*LANDS, LANDS[0] < depth % 1 < sum(LANDS)), let_in=WIDTH * let_in,
            tarnish=TARNISH, ochre=OCHRE,
            fresh=CUT, iron=IRON, mortar=MORTAR, chalk=CHALK, brass=BRASS[0], steel=STEEL[0],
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
