"""A Penrose paving, laid while you watch in limestone and slate, inlaid with brass and steel, under a low sun.

A forecourt seen from straight above. Ten thin half-rhombs meet at a brass
pin. Each generation cuts every half into smaller ones by the golden ratio:
the new joints are snapped in blue chalk on the stone, outward from the pin,
and sawn, and new setts are laid between them in the same order, each let
down onto the combed bed until it meets its shadow. After six cuts the court
is paved in two rhombs, a fat one of 72° in limestone, dressed with a chisel,
and a thin one of 36° in riven slate, that never repeat.

Then the matching rules go in. On every sett an arc is cut round one corner
and filled with brass, and one round the opposite corner and filled with
steel, which takes the blue of the sky. Each stops at its own sett's edge,
and meets its like across every joint. The sun crosses from the morning side
to the evening side and back: it rakes the tooling and the clefts, throws the
arris of each sett over the joint behind it, and lights each arc where the
brushed metal lies across it. At the end plain setts are laid in place of the
inlaid ones, and the paving is gathered back into the sun it was cut from.

Along the foot lies a threshold of slate with its letters cut in a V, lit by
the same sun: what the two setts are, a register to which each generation
adds its column, the line each half is cut along, and a pattern of either
sett let into the slab.

EDIT THESE FIRST
  EDGE, GENERATIONS: a finished sett's side, and how many cuts lead to it.
  LIMESTONE, SLATE: the beds each rhomb is cut from, two tones a bed.
  JOINT, ARRIS, LIPPAGE: the mortar between two setts, how far its edges are worn, how far one stands over the next.
  HOLLOW, LIFT, TOOLING: how deep a joint is struck, how high a sett comes down from, how rough its face is dressed.
  BRASS, STEEL: the metals of the two arcs, and how wide each strip is.
  SLAB, CUT, MORTAR, CHALK, OCHRE: the threshold, a letter in it, the bed, the snapped lines, iron stain.
  MORNING, NOON, EVENING: where the sun stands, how high in degrees, and its colour.
  SKY, SHADED: what lights a shadow, and its share of all the light.
  FIRST_CUT, CUT_EVERY, INLAID, LIFTED, GATHERED: when each thing is done, in seconds.
"""

import math

import numpy as np

from sigil import Graphics, Path, motion, sketch
from sigil.color import rgba
from sigil.compositor import shader, stack
from sigil.io import image

WIDTH, HEIGHT = 1600, 1200
THRESHOLD = 1044  # where the paving ends and the slab along its foot begins
PIN = complex(WIDTH, THRESHOLD) / 2
EDGE, GENERATIONS = 78, 6
JOINT, ARRIS, LIPPAGE = 3.4, 1.2, 0.6
HOLLOW, LIFT, TOOLING = 1.4, 16, 0.4
GOLDEN = (1 + math.sqrt(5)) / 2

FIRST_CUT, CUT_EVERY = 0.8, 1.8  # seconds: the sun alone, then a generation at a time
LAID = FIRST_CUT + GENERATIONS * CUT_EVERY
INLAID, LIFTED = (LAID + 1, LAID + 5), (30.5, 33)  # when the metal goes in, and when plain setts take its place
GATHERED, GATHER_EVERY = 36.4, 0.5
LOOP = 40

LIMESTONE = [("#efe9da", "#d9cfb9"), ("#eae1ca", "#d2c3a4"), ("#e2dfd7", "#c6c2b6"), ("#eee0c4", "#d8c39d")]
SLATE = [("#5f7488", "#3b4b5c"), ("#76808a", "#4d565f"), ("#647a6e", "#3f5248"), ("#76627c", "#4c3d53")]
SLAB, CUT = "#3d474f", "#b9c0bd"
MORTAR, CHALK, OCHRE = "#a79c8a", "#3a72d4", "#bd9058"
BRASS, STEEL = ("#d6962a", 6.8), ("#3f9bd6", 6.6)
MORNING, NOON, EVENING = ((-145, 17, "#ffedcf"), (-90, 34, "#fff8ec"), (-31, 15, "#ecc896"))
SKY, SHADED = "#a9bdd6", 0.3

FACE = "Optima, 'Gill Sans', 'Avenir Next'"
FAT, THIN, SLABS = 0, 1, 2  # what a stone is, as the program that lights it knows it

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

# A generation's stones as they come from the mason, under no light: their colour, or how their faces slope.
DRESSED = GROUND + """
fn turned(p: vec2<f32>, angle: f32) -> vec2<f32> {
    return vec2<f32>(p.x * cos(angle) + p.y * sin(angle), p.y * cos(angle) - p.x * sin(angle));
}

// Limestone is dressed in strokes of a broad chisel, course by course; slate is riven, in terraces along its cleavage.
fn relief(q: vec2<f32>, kind: f32, luck: f32) -> f32 {
    if kind < 0.5 {
        let course = floor(q.y / 13.0 + 0.35 * noise(vec2<f32>(q.x * 0.05, q.y * 0.02)));
        let across = q.x + q.y * (chance(vec2<f32>(course, luck)) - 0.5) * 0.25;
        return 0.40 * noise(vec2<f32>(across * 0.34, course * 9.7)) * (0.3 + 1.0 * noise(q * 0.045 + luck))
            + 0.12 * noise(q * 0.7) + 0.5 * noise(q * 0.06);
    }
    let leaf = (noise(q * vec2<f32>(0.008, 0.028) + luck) + 0.20 * noise(q * vec2<f32>(0.035, 0.09) + luck)
        + 0.03 * noise(q * vec2<f32>(0.16, 0.5))) * 6.0;
    let terrace = floor(leaf) + smoothstep(0.76, 1.0, fract(leaf)) + 0.4 * fract(leaf);
    let fine = 0.10 * noise(q * vec2<f32>(0.05, 0.45)) + 0.05 * noise(q * vec2<f32>(0.2, 1.3)) + 0.5 * noise(q * 0.045);
    return select(terrace * 0.62 + fine, fine, kind > 1.5);
}

fn limestone(q: vec2<f32>, luck: f32) -> vec3<f32> {
    let bed = i32(floor(chance(vec2<f32>(luck, 5.0)) * 3.999)) * 2;
    let band = cloud(vec2<f32>(q.x * 0.008, q.y * 0.045) + luck);
    var color = mix(params.limestone[bed].rgb, params.limestone[bed + 1].rgb, smoothstep(0.25, 0.85, band));
    // Iron stains some beds, and a wavering seam of clay runs through a few.
    let iron = smoothstep(0.56, 0.85, cloud(q * vec2<f32>(0.012, 0.022) + luck * 1.7))
        * step(0.6, chance(vec2<f32>(luck, 6.0)));
    color = mix(color, color * params.ochre.rgb * 1.6, iron * 0.4);
    let seam = q.y - luck * 31.7 - 7.0
        + 9.0 * noise(vec2<f32>(q.x * 0.05, luck)) + 5.0 * noise(vec2<f32>(q.x * 0.22, luck + 4.0))
        + 44.0 * (chance(vec2<f32>(luck, 8.0)) - 0.5);
    color *= 1.0 - 0.32 * step(0.8, chance(vec2<f32>(luck, 7.0))) * (1.0 - smoothstep(0.2, 1.1, abs(seam)));
    color *= 0.88 + 0.13 * noise(q * 1.3) + 0.10 * noise(q * 0.31 + 4.0);
    // What lived in it: slivers of shell, and the small round joints of sea lilies.
    let square = floor(q / 24.0);
    let key = square + luck;
    if chance(key) < 0.40 {
        let radius = 5.0 + 8.0 * chance(key + 31.0);
        let half = 1.6 + 4.4 * chance(key + 17.0);
        let strayed = vec2<f32>(chance(key + 11.0), chance(key + 23.0)) * 12.0 + 6.0;
        let shell = turned(q - square * 24.0 - strayed, chance(key + 5.0) * 6.28) + vec2<f32>(radius, 0.0);
        let round = atan2(shell.y, shell.x) * radius / half;
        let thick = 0.95 * (1.0 - round * round);
        let shown = 1.0 - smoothstep(-0.3, 0.4, abs(length(shell) - radius) - thick);
        color *= 1.0 + shown * select(-0.17, 0.13, chance(key + 3.0) > 0.5);
    }
    let speck = floor(q / 7.0);
    let round = length(q - (speck + 0.3 + 0.4 * vec2<f32>(chance(speck + luck), chance(speck + luck + 9.0))) * 7.0);
    let wide = 0.5 + 1.1 * chance(speck + luck + 2.0);
    let grain = step(0.72, chance(speck + luck + 6.0)) * (1.0 - smoothstep(wide - 0.4, wide + 0.4, round));
    return color * (1.0 + grain * select(-0.10, 0.11, chance(speck + luck + 4.0) > 0.45));
}
fn slate(q: vec2<f32>, luck: f32) -> vec3<f32> {
    let bed = i32(floor(chance(vec2<f32>(luck, 5.0)) * 3.999)) * 2;
    let vein = noise(q * vec2<f32>(0.006, 0.030) + luck) * 0.7 + noise(q * vec2<f32>(0.03, 0.05) + luck) * 0.3;
    var color = mix(params.slate[bed].rgb, params.slate[bed + 1].rgb, smoothstep(0.1, 0.9, vein));
    color *= 0.93 + 0.10 * noise(q * vec2<f32>(0.05, 0.6)) + 0.05 * noise(q * 0.8);
    if bed == 6 {
        // The purple bed has green spots, drawn out along the cleavage.
        let square = floor(q / 21.0);
        let at = (q - (square + 0.3 + 0.4 * vec2<f32>(chance(square + luck), chance(square + luck + 9.0))) * 21.0);
        let spot = 1.0 - smoothstep(1.4, 2.4, length(at * vec2<f32>(0.55, 1.0)));
        color = mix(color, params.slate[4].rgb, 0.7 * spot * step(0.7, chance(square + luck + 2.0)));
    }
    return color;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let read = vec2<i32>(round(textureLoad(input0, vec2<i32>(p), 0).rg * 255.0));
    let row = (read.x + read.y * 256) * 3;
    let one = params.stones[row];
    let two = params.stones[row + 1];
    let traits = params.stones[row + 2];
    let luck = traits.y;
    // A stone's bed runs as it was sawn from the block, not as the stone lies.
    let bedded = select((chance(vec2<f32>(luck, 3.0)) - 0.5) * 6.28, 0.0, traits.x > 1.5);
    let q = turned(p - (one.xy + two.xy) / 2.0, bedded) + luck * 31.7;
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
        * (0.86 + 0.2 * cloud(q * vec2<f32>(0.01, 0.05)) + 0.14 * noise(q * vec2<f32>(0.2, 0.9)));
    if traits.x < 0.5 { color = limestone(q, luck); }
    else if traits.x < 1.5 { color = slate(q, luck); }
    // Dirt keeps to the edges, and feet to the middle.
    let inside = ground(p, row).inside - params.joint / 2.0;
    return vec4<f32>(color * (1.0 - 0.22 * exp(-max(inside, 0.0) / 3.0)), 1.0);
}
"""

# The court under the sun: which stone stands where just now, the shadows over it, the metal, the chalk and the letters.
COURT = GROUND + """
struct Laid { row: i32, lift: f32, plain: bool, comes: bool }

fn number(read: vec4<f32>) -> i32 { return i32(round(read.r * 255.0)) + i32(round(read.g * 255.0)) * 256; }
fn coming(at: vec2<i32>) -> i32 {
    let found = number(textureLoad(input1, at, 0));
    return select(found, found + i32(params.second), found >= i32(params.fixed)) * 3;
}

// The stone at a place now, by its first row, or -1 where the bed is bare.
fn laid(p: vec2<f32>) -> Laid {
    let at = clamp(vec2<i32>(p), vec2<i32>(0), vec2<i32>(textureDimensions(input0)) - 1);
    let next = coming(at);
    let turn = params.stones[next + 2].w;
    if turn < 0.0 { return Laid(next, 0.0, false, true); }
    let down = (params.work - 0.45 - 0.45 * turn) / 0.1;
    if down <= -0.5 { return Laid(number(textureLoad(input0, at, 0)) * 3, 0.0, true, false); }
    if down <= 0.0 { return Laid(-1, 0.0, true, true); }
    let again = (params.lifted - 0.8 * turn) / 0.2;
    if again > -0.4 && again <= 0.0 && params.lifted > 0.0 { return Laid(-1, 0.0, true, true); }
    let up = 1.0 - clamp(min(down, select(1.0, again, again > 0.0)), 0.0, 1.0);
    return Laid(next, params.lift * up * up, again > 0.0, true);
}
// A stone lies a little out of true, by the same rise from corner to corner whatever its size.
fn tilt(row: i32) -> vec2<f32> {
    let traits = params.stones[row + 2];
    if traits.x > 1.5 { return vec2<f32>(0.0); }
    let way = vec2<f32>(chance(vec2<f32>(traits.y, 1.0)), chance(vec2<f32>(traits.y, 2.0))) - 0.5;
    return way * 2.0 * params.lippage / distance(params.stones[row].xy, params.stones[row].zw);
}
// How high the ground is, over the arris of a stone and the joint beside it.
fn height(p: vec2<f32>, stone: Laid, inside: f32) -> f32 {
    if stone.row < 0 { return -params.hollow * 1.6; }
    let middle = (params.stones[stone.row].xy + params.stones[stone.row + 1].xy) / 2.0;
    let worn = inside - params.joint / 2.0;
    let edge = clamp(1.0 - worn / params.arris, 0.0, 1.0);
    let top = params.stones[stone.row + 2].z + stone.lift + dot(p - middle, tilt(stone.row))
        - params.arris * 0.5 * edge * edge;
    return mix(-params.hollow, top, clamp(worn / 0.7 + 0.5, 0.0, 1.0));
}

// How far the sun gets to a place, over the setts and the joints that stand toward it.
fn lit(p: vec2<f32>, low: f32, toward: vec2<f32>, rise: f32) -> f32 {
    var shown = 1.0;
    var along = 0.8;
    let highest = params.lippage * 1.8 + params.lift * params.lifting;
    for (var count = 0; count < 40; count++) {
        let ray = low + along * rise;
        if ray > highest || shown < 0.02 { break; }
        let over = p + toward * along;
        let stone = laid(over);
        var inside = 0.0;
        if stone.row >= 0 { inside = ground(over, stone.row).inside; }
        shown = min(shown, 1.0 - smoothstep(-0.25, 0.45, height(over, stone, inside) - ray - 0.15));
        along += min(0.6 + along * 0.16, 2.0);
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
    return step((p.y - params.columns.w) / 140.0, params.cuts + 1.0 - floor(along));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let pixel = vec2<i32>(uv * frame.resolution);
    let soft = 0.5 / frame.pixel_ratio;
    let azimuth = normalize(params.sun.xy);
    let stone = laid(p);

    // The bed and the joints: mortar, and where it lies bare the furrows a trowel left for the stone to press in.
    var color = params.mortar.rgb * (0.76 + 0.20 * noise(p * 0.9) + 0.16 * noise(p * 0.11));
    var slope = (vec2<f32>(noise(p * 0.6 + 0.6), noise(p * 0.6 + 40.0)) - 0.5) * 0.18;
    if stone.row < 0 {
        let along = (p.x + 14.0 * noise(p * 0.02)) / 86.0;
        let aside = (fract(along) - 0.5) * 5.6;
        let bend = p.y + aside * aside + 40.0 * chance(vec2<f32>(floor(along), 3.0));
        slope += vec2<f32>(0.03, 0.12) * cos(bend * 0.52 + 2.0 * noise(p * 0.05)) * (0.5 + noise(p * 0.03));
    }
    var metal = vec4<f32>(0.0);
    var open = 0.7;
    var here = Ground(0.0, vec2<f32>(0.0));
    if stone.row >= 0 {
        here = ground(p, stone.row);
        let worn = here.inside - params.joint / 2.0;
        let on = clamp(worn / 0.7 + 0.5, 0.0, 1.0);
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
        if traits.x > 1.5 {
            // The letters are cut in a V, whose walls are fresh stone.
            let reach = 0.6 * frame.pixel_ratio / frame.resolution;
            let right = vec2<f32>(reach.x, 0.0);
            let below = vec2<f32>(0.0, reach.y);
            let cut = sample(input6, uv).a * column(p);
            face = mix(face, params.fresh.rgb, cut * 0.92);
            dressed = mix(dressed, 1.1 * vec2<f32>(sample(input7, uv - right).a - sample(input7, uv + right).a,
                                                   sample(input7, uv - below).a - sample(input7, uv + below).a), cut);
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
                let groove = step(arc.w, start * 2.0) * (1.0 - smoothstep(0.55 - soft, 0.9 + soft, arc.x));
                let filled = step(arc.w, start * 2.0 - 1.0) * (1.0 - smoothstep(-soft, soft, arc.x)) * on;
                face *= 1.0 - 0.8 * groove;
                dressed = mix(dressed, tilt(stone.row), filled);
                // Brushed along its length, it turns the sun back where it lies across the light.
                let between = normalize(params.sun.xyz + vec3<f32>(0.0, 0.0, 1.0));
                let across = dot(between, vec3<f32>(arc.yz, 0.0));
                let streak = pow(1.0 - across * across, 18.0);
                let brushed = noise(vec2<f32>(distance(p, corner) * 2.3, traits.y)) * 0.22;
                let own = select(params.steel.rgb, params.brass.rgb, brass);
                metal = vec4<f32>(own * (0.62 + brushed + 0.8 * streak)
                                  + params.sunlight.rgb * 0.6 * pow(streak, 5.0), filled);
            }
        }
        dressed -= here.away * 0.55 * clamp(1.0 - worn / params.arris, 0.0, 1.0);
        color = mix(color, face, on);
        slope = mix(slope, dressed, on);
        open = mix(open, 1.0, on);
        // The next generation's joints, snapped in chalk outward from the pin.
        if params.work > 0.0 && !stone.comes {
            let next = coming(vec2<i32>(p));
            let near = ground(p, next).inside;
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
        color *= 1.0 - 0.6 * (1.0 - smoothstep(8.2, 9.6, length(off)));
        let cross = 1.0 - smoothstep(0.4, 0.9, min(abs(off.x), abs(off.y)));
        let turn = pow(abs(dot(normalize(off + 0.001), azimuth)), 6.0);
        metal = mix(metal, vec4<f32>(params.brass.rgb * (0.7 + 0.6 * turn) * (1.0 - 0.7 * cross), 1.0), pin);
        slope *= 1.0 - pin;
    }

    let normal = normalize(vec3<f32>(-slope, 1.0));
    var shown = lit(p, height(p, stone, here.inside), azimuth, params.sun.z / length(params.sun.xy));
    if length(off) < 7.5 { shown = 1.0; }
    let faced = min(max(dot(normal, params.sun.xyz), 0.0) / params.sun.z, 3.4);
    let direct = params.sunlight.rgb * (1.0 - params.shaded) * faced;
    let sky = params.sky.rgb * params.shaded * 1.5 * open * (0.4 + 0.6 * normal.z);
    let seen = mix(color * (direct * shown + sky), metal.rgb * (0.4 + 0.66 * shown), metal.a);
    // What is nearly white is rolled off, not cut off.
    return vec4<f32>(min(seen, vec3<f32>(0.75)) + 0.25 * (1.0 - exp(-max(seen - 0.75, vec3<f32>(0.0)) / 0.25)), 1.0);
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
    corners = corners[(x.max(1) > 0) & (x.min(1) < WIDTH) & (y.max(1) > 0) & (y.min(1) < THRESHOLD)]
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
    height = chance.uniform(-LIPPAGE, LIPPAGE, count) if kind != SLABS else np.zeros(count)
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
        top, bottom = (THRESHOLD, HEIGHT) if stone[-1] < 0 else (0, THRESHOLD)
        left, right = (int(np.clip(edge, 0, WIDTH)) for edge in (corners.real.min(), corners.real.max() + 1))
        high, low = (int(np.clip(edge, top, bottom)) for edge in (corners.imag.min(), corners.imag.max() + 1))
        places = np.arange(left, right) + 0.5 + 1j * (np.arange(high, low)[:, None] + 0.5)
        sides = [((end - start).conjugate() * (places - start)).imag
                 for start, end in zip(corners, np.roll(corners, -1))]
        onto[high:low, left:right][np.min(sides, 0) * np.max(sides, 0) >= 0] = number
    return onto


def shown(onto, stones):
    """How many fat setts and how many thin ones have a place in the court."""
    kinds = stones[np.unique(onto[:THRESHOLD]), 8]
    return np.count_nonzero(kinds == FAT), np.count_nonzero(kinds == THIN)


def listed(stones, most):
    """Stones as rows of four, followed by empty ones: a list that grows has its program made anew, one of a length not."""
    return np.pad(stones, ((0, most - len(stones)), (0, 0))).reshape(-1, 4)


def table(numbers):
    """The numbers of the stones as a picture that a program looks them up in."""
    return image(np.stack([numbers % 256, numbers // 256, numbers * 0], -1).astype(np.uint8))


# The threshold.

SLAB_ENDS = (0, 560, 1010, WIDTH)
REGISTER, COLUMN = 676, 46  # where the first column of the register begins, and how wide each is
ROWS = [THRESHOLD + 34 + line * 23 for line in range(5)]
LEVEL = (THRESHOLD + HEIGHT) / 2 * 1j
# Where the drawings of a fat and a thin sett stand, and where the setts themselves.
CUTTING = (1101 + LEVEL, 1440 + LEVEL - 33j)
PATTERNS = (1261 + LEVEL, 1440 + LEVEL + 33j)


def threshold():
    """The slabs along the foot, and a pattern of either sett let into the last of them."""
    chance = np.random.default_rng(4)
    top, foot = THRESHOLD * 1j, HEIGHT * 1j
    ends = np.array([[left + top, right + top, right + foot, left + foot]
                     for left, right in zip(SLAB_ENDS, SLAB_ENDS[1:])])
    fat, thin = rhomb(PATTERNS[0], 72), rhomb(PATTERNS[1], 36)
    return np.vstack([rows(ends, SLABS, np.full(3, -1), chance), rows(fat[None], FAT, [-1], chance),
                      rows(thin[None], THIN, [-1], chance)])


def scribed(pen, corners, thin):
    """A sett in outline with the lines each half of it is cut along, and the two parts of a cut side."""
    apex, first, far, second = corners
    pen.no_fill()
    pen.stroke("white")
    pen.stroke_width(1.3)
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
        pen.text(said, at.real, at.imag, font_family=FACE, font_size=13, font_weight=500)


def lettering(generations):
    """Everything that is cut into the slabs, drawn once; the program shows each column of the register in its turn."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.fill("white")
    pen.no_stroke()

    def words(said, x, y, size, spacing=1.2, align="left", weight=500):
        pen.text_align(align, "alphabetic")
        pen.text(said, x, y, font_family=FACE, font_size=size, letter_spacing=spacing, font_weight=weight)

    words("PENROSE PAVING", 40, THRESHOLD + 66, 52, 3.5)
    words("FAT RHOMB OF 72° IN LIMESTONE · THIN RHOMB OF 36° IN SLATE", 42, THRESHOLD + 98, 14)
    words("BRASS MEETS BRASS, STEEL MEETS STEEL · NO PERIOD CAN FORM", 42, THRESHOLD + 122, 14)
    for name, at in ("CUT", CUTTING), ("LAID", PATTERNS):
        words(name, at[0].real, at[0].imag + 64, 12, align="center")
        words(name, at[1].real + 84, at[1].imag + 5, 12)
    scribed(pen, rhomb(CUTTING[0], 72), False)
    scribed(pen, rhomb(CUTTING[1], 36), True)
    for line, said in zip(ROWS, ("CUT", "FAT SETTS", "THIN SETTS", "FAT : THIN", "WHOLE SUN")):
        words(said, 580, line, 13)
    for cuts, (fat, thin, whole) in enumerate(generations):
        ratio = f"{fat / thin:.3f}" if thin else "∞"
        x = REGISTER + COLUMN * (cuts + 1) - 4
        for line, said in zip(ROWS, (str(cuts), str(fat), str(thin), ratio, f"{whole:.3f}")):
            words(said, x, line, 13, 0.4, "right")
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
                                   slate=[tone for bed in SLATE for tone in bed], slab=SLAB, ochre=OCHRE))
                       for sloping in (0, 1)] for numbers, each in zip(self.numbers, generations)]
        self.fixed = len(foot)
        self.letters = lettering([(*shown(onto, each), len(whole[0]) / len(whole[1]))
                                  for onto, each, whole in zip(numbers, generations, halves)])
        self.walls = kept(stack(self.letters).blurred(0.8))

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
            lift=LIFT, lifting=float(0.45 < depth - standing < 1 or 0 < lifted < 1),
            joint=JOINT, hollow=HOLLOW, arris=ARRIS, lippage=LIPPAGE,
            radii=(EDGE / GOLDEN, EDGE / GOLDEN ** 2, EDGE / GOLDEN ** 3), wide=(BRASS[1], STEEL[1]),
            pin=(PIN.real, PIN.imag), columns=(REGISTER, COLUMN, GENERATIONS + 1, THRESHOLD),
            fresh=CUT, mortar=MORTAR, chalk=CHALK, brass=BRASS[0], steel=STEEL[0],
            sun=toward, sunlight=sunlight, sky=SKY, shaded=SHADED)
