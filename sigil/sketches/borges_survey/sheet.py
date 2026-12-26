"""The sheet as a thing: the copper it was printed from, the paper, the linen it is pasted on, the washes, and how it folds.

``SHOWN`` is one program that shows any moment of it. It is told how far each piece of work has come and works out for a place of
the picture what lies there: the table, the plate, the back of a sheet that is being turned over, a square of the map or the
cloth between two, or the back of it as it is folded up.
"""

import numpy as np

from sigil import Graphics, Path, paths
from sigil.io import image

from .floor import CORNERS, moved
from .plate import PANELS, ROMAN, SHEET, SHORES, SQUARE
from .script import Pen

GAP, ROUND = 3.2, 27                                         # the linen between two squares, and the table about the sheet
OPEN = tuple(SHEET[axis] + (PANELS[axis] - 1) * GAP for axis in (0, 1))
WIDTH, HEIGHT = round(OPEN[0] + 2 * ROUND), round(OPEN[1] + 2 * ROUND)
LONGEST = 3.0                                                # rooms: the table of when a place is laid goes so far
# When each part of a room is coloured, in shares of the time he takes to a room, from when he comes in.
HOURS = {"floor": (0.52,), "walls": (1.0,), "books": (0.85, 1.35), "wells": (1.2, 1.75), "glass": (1.85,), "lamps": (1.8,)}
# Transparent colours, by what they let through of the light. The order is that of the hours.
OCHRE, ROSE, UMBER, BLUE, SKY, YELLOW = "#ecc88e", "#dc5c70", "#a86c3a", "#48719b", "#7fc0dc", "#f0bd2c"

SHOWN = """
fn chance(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(chance(i), chance(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(chance(i + vec2<f32>(0.0, 1.0)), chance(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
// How high the paper stands: felted fibres, which are what a colour settles between.
fn tooth(p: vec2<f32>) -> f32 { return noise(p * 0.9) * 0.45 + noise(p.yx * vec2<f32>(0.35, 0.6)) * 0.35 + noise(p * 0.12) * 0.2; }
// How far a point is inside a box, less than 0 outside it.
fn within(p: vec2<f32>, low: vec2<f32>, high: vec2<f32>) -> f32 {
    let near = min(p - low, high - p);
    return min(near.x, near.y);
}
fn rounded(p: vec2<f32>, low: vec2<f32>, high: vec2<f32>, corner: f32) -> f32 {
    let half = (high - low) * 0.5;
    let away = abs(p - (low + high) * 0.5) - half + corner;
    return corner - length(max(away, vec2<f32>(0.0))) - min(max(away.x, away.y), 0.0);
}

// Boards of oak, planed and oiled, each from another place of the tree. The grain goes round a knot as water round a stone.
fn table(p: vec2<f32>) -> vec3<f32> {
    let broad = 236.0;
    let board = floor((p.y + 74.0) / broad);
    let inward = p.y + 74.0 - board * broad;
    let own = chance(vec2<f32>(board, 5.0));
    var push = 0.0;
    var heart = 0.0;
    for (var i = 0; i < 2; i++) {
        let one = f32(i);
        let middle = vec2<f32>((0.12 + 0.36 * one + 0.4 * chance(vec2<f32>(board, one + 1.0))) * params.picture.x, (0.2 + 0.6 * chance(vec2<f32>(board, one + 7.0))) * broad);
        let size = 7.0 + 9.0 * chance(vec2<f32>(board, one + 3.0));
        let from_it = (vec2<f32>(p.x, inward) - middle) * vec2<f32>(0.38, 1.0);
        let far = length(from_it) / size;
        push += from_it.y * 1.5 * exp(-far * far / 7.0);
        heart = max(heart, smoothstep(1.35, 0.4, far + 0.25 * noise(p * 0.15)));
    }
    let along = p.x + own * 2300.0;
    let grain_y = p.y - push + 34.0 * noise(vec2<f32>(along * 0.0016, board * 3.0));
    let years = 0.5 + 0.5 * sin(grain_y * mix(0.10, 0.22, own) + 15.0 * noise(vec2<f32>(along * 0.0009, inward * 0.020 + board * 4.0)));
    let fibre = noise(vec2<f32>(along * 0.010, grain_y * 0.55)) * 0.55 + noise(vec2<f32>(along * 0.03, grain_y * 1.7)) * 0.45;
    let pores = smoothstep(0.80, 0.95, noise(vec2<f32>(along * 0.05, grain_y * 2.2)));
    var color = params.wood.rgb * mix(vec3<f32>(0.86, 0.84, 0.82), vec3<f32>(1.22, 1.16, 1.06), own) * (0.70 + 0.36 * fibre + 0.20 * years) * (1.0 - 0.30 * pores);
    color = mix(color, params.wood.rgb * 0.34, 0.8 * heart);
    // He has cut his prints into squares here, and the knife went through into the wood.
    let q = p - params.round;
    for (var i = 0; i < 5; i++) {
        let one = f32(i);
        let off = 5.0 * (chance(vec2<f32>(one, 21.0)) - 0.5);
        let lean = 0.010 * (chance(vec2<f32>(one, 22.0)) - 0.5);
        let grid = params.square + 1.6;
        let near = abs(q - round(q / grid) * grid - off - lean * q.yx);
        let went = vec2<f32>(noise(vec2<f32>(q.y * 0.011, one * 7.0 + 40.0)), noise(vec2<f32>(q.x * 0.011, one * 7.0 + 60.0)));
        let cuts = (1.0 - smoothstep(vec2<f32>(0.25), vec2<f32>(0.75), near)) * smoothstep(vec2<f32>(0.64), vec2<f32>(0.76), went) * step(vec2<f32>(0.5), round(q / grid));
        color = mix(color, params.wood.rgb * 1.9, 0.42 * max(cuts.x, cuts.y));
    }
    // A bottle of ink has stood on it, and been put down again beside where it stood.
    for (var i = 0; i < 2; i++) {
        let from_it = length(p - vec2<f32>(1392.0 + 23.0 * f32(i), 250.0 - 15.0 * f32(i)));
        let ring = exp(-pow((from_it - 39.0) / 2.2, 2.0)) * smoothstep(0.30, 0.65, noise(p * 0.03 + f32(i) * 9.0)) + 0.16 * smoothstep(40.0, 34.0, from_it) * noise(p * 0.05);
        color *= 1.0 - vec3<f32>(0.62, 0.60, 0.42) * clamp(ring, 0.0, 1.0);
    }
    // The boards have shrunk apart, and years of sleeves have rounded their edges, which shine.
    let joint = min(inward, broad - inward);
    color *= 1.0 - 0.82 * smoothstep(1.7, 0.6, joint);
    let toward = (p - params.lamp) / vec2<f32>(560.0, 330.0);
    let sheen = exp(-dot(toward, toward)) * (0.45 + 0.55 * fibre + 0.35 * years) * (1.0 - 0.6 * pores);
    color += vec3<f32>(0.155, 0.112, 0.070) * (sheen + 0.5 * exp(-pow((inward - 3.4) / 1.5, 2.0)));
    return color;
}

// Of a line that is cut, how much is there by now.
fn cut_by_now(at: vec2<f32>) -> f32 {
    let line = sample(input0, at / params.picture);
    if (line.a < 0.01) { return 0.0; }
    let late = (line.r * 0.70 + line.g * 0.30) / line.a;
    return line.a * smoothstep(0.0, 0.006, params.work.y * 1.01 - late);
}

// The copper, which holds everything the wrong way round. A line cut in it has a dark side and one that catches the light.
fn copper(q: vec2<f32>) -> vec3<f32> {
    let at = vec2<f32>(params.sheet.x - q.x, q.y);
    // The tarnish has no grain of its own, so each of its sizes lies across the last.
    let leant = vec2<f32>(q.x * 0.80 - q.y * 0.60, q.x * 0.60 + q.y * 0.80);
    let across_that = vec2<f32>(q.x * 0.28 - q.y * 0.96, q.x * 0.96 + q.y * 0.28);
    let blot = noise(leant * 0.0042) * 0.50 + noise(across_that * 0.0105 + 9.0) * 0.32 + noise(leant.yx * 0.026 + 4.0) * 0.18;
    let brushed = noise(q * vec2<f32>(0.9, 0.012)) - 0.5 + 0.6 * (noise(q * vec2<f32>(2.1, 0.03)) - 0.5);
    var color = mix(vec3<f32>(0.60, 0.375, 0.205), vec3<f32>(0.80, 0.545, 0.315), smoothstep(0.22, 0.78, blot)) * (1.0 + 0.10 * brushed);
    let glare = exp(-pow((q.x * 0.55 + q.y - 520.0 + 90.0 * (blot - 0.5)) / 300.0, 2.0));
    color += vec3<f32>(0.20, 0.155, 0.10) * glare * (0.8 + 0.5 * brushed);
    let off = vec2<f32>(0.55, -0.55);
    let here = cut_by_now(at);
    let slope = cut_by_now(at + off) - cut_by_now(at - off);
    // What was scribed first is a scratch that throws off the burnish and holds hardly any ink.
    let scratch = sample(input2, at / params.picture);
    let marked = scratch.r * step(scratch.g / max(scratch.r, 0.01), params.work.x);
    color = mix(color, vec3<f32>(1.0, 0.86, 0.62), 0.62 * marked * (1.0 - smoothstep(0.75, 1.0, params.work.y)));
    // The ink is rolled on, goes into the lines, and is wiped off what stands between them.
    let across = q.x / params.sheet.x + 0.012 * noise(vec2<f32>(q.y * 0.06, 1.0)) + 0.03 * noise(vec2<f32>(q.y * 0.008, 5.0));
    let rolled = step(across, params.work.z);
    let wiped = smoothstep(0.0, 0.03, params.work.w - across);
    let filled = rolled * here;
    color *= 1.0 - (1.0 - rolled) * 0.62 * here;
    color += (1.0 - 0.8 * rolled) * vec3<f32>(0.42, 0.33, 0.22) * max(slope, 0.0) - 0.25 * max(-slope, 0.0) * (1.0 - rolled);
    let film = rolled * mix(0.93 - 0.05 * noise(q * vec2<f32>(0.02, 0.2)), 0.10 + 0.05 * noise(q * vec2<f32>(0.01, 0.11)), wiped);
    color = mix(color, params.ink.rgb, max(film, 0.96 * filled));
    let edge = rounded(q, vec2<f32>(9.0), params.sheet - 9.0, 16.0);
    color *= 1.0 + 0.45 * exp(-pow((edge - 3.0) / 2.2, 2.0)) * sign(params.sheet.x * 0.5 + params.sheet.y * 0.5 - q.x - q.y) * 0.6;
    return color;
}

// When the brush comes to a place about a room, in rooms, from a table of numbers of sixteen bits each.
fn hour(texel: vec2<i32>) -> f32 {
    let most = vec2<i32>(textureDimensions(input4)) - 1;
    let two = textureLoad(input4, clamp(texel, vec2<i32>(0), most), 0).rg;
    return (two.r * 255.0 * 256.0 + two.g * 255.0) / 65535.0 * params.longest;
}
fn laid_at(at: vec2<f32>, row: vec4<f32>) -> f32 {
    let place = floor((at.x - params.rooms.x) / params.rooms.y);
    let spot = vec2<f32>(at.x - params.rooms.x - place * params.rooms.y, at.y - row.x - params.rooms.z) - 0.5;
    let corner = floor(spot);
    let part = spot - corner;
    let cell = vec2<i32>(corner);
    let one = mix(hour(cell), hour(cell + vec2<i32>(1, 0)), part.x);
    let other = mix(hour(cell + vec2<i32>(0, 1)), hour(cell + vec2<i32>(1, 1)), part.x);
    return place + mix(one, other, part.y);
}

// A drawing in a program keeps its own units, from the corner of the picture, so a place of one is that over the size of the picture.
// The printed side: ``at`` is a place of the print, whatever squares it was cut in since.
fn printed(at: vec2<f32>, square: vec2<f32>, local: vec2<f32>) -> vec3<f32> {
    let spot = at / params.picture;
    let height = tooth(at);
    let lit_side = tooth(at + vec2<f32>(0.8, 0.8)) - height;
    var color = params.paper.rgb * (1.0 - 0.05 * lit_side) * (0.985 + 0.03 * noise(at * 0.013));
    let mounted = clamp(params.gap / 3.0, 0.0, 1.0);
    // Every square has cockled a little by itself where the paste drew it, and lies otherwise to the light.
    color *= 1.0 + mounted * (0.030 * (chance(square + 3.0) - 0.5) + 0.05 * ((local.x + local.y) / (params.square.x + params.square.y) - 0.5) * (chance(square) - 0.5));
    let inside = within(local, vec2<f32>(0.0), params.square);
    let outer = select(0.0, 1.0, square.x < 0.5 && square.y < 0.5);
    let grime = exp(-inside / (3.0 + 16.0 * noise(at * 0.03))) * (0.09 + 0.10 * outer) + outer * 0.03 * noise(at * 0.02);
    color *= mix(vec3<f32>(1.0), params.dirt.rgb, clamp(grime * mounted, 0.0, 1.0));
    // The edge of the plate is pressed into the sheet, and the copper kept a film of ink when it was wiped.
    let mark = rounded(at, vec2<f32>(9.0), params.sheet - 9.0, 16.0);
    if (mark > 0.0) { color *= 0.985 - 0.020 * noise(at * vec2<f32>(0.004, 0.05)); }
    color *= 1.0 - 0.12 * exp(-mark * mark * 1.2) + 0.10 * exp(-(mark + 1.6) * (mark + 1.6) * 1.2);
    // A cloth drawn once more over the plate pulls a little ink out of lines that lie close, so that what is solid is grey between them.
    // Where two shores meet the lines stand wider apart, and there he leaves more of it, so that the tone is even from afar.
    let solid = sample(input1, spot).r;
    var print = sample(input0, spot).a;
    if (solid > 0.0) {
        var held = 0.0;
        for (var i = 0; i < 8; i++) {
            let turn = f32(i) * 0.7854 + 0.4;
            held += sample(input0, spot + (1.7 + 1.5 * f32(i % 2)) * vec2<f32>(cos(turn), sin(turn)) / params.picture).a / 8.0;
        }
        // Lines that come nearer than two pixels of what is drawn would beat with them, so there the ruling goes over to the grey it makes.
        let apart = params.ruled * frame.resolution.x / params.picture.x;
        print = mix(print, held, solid * smoothstep(2.4, 1.6, apart));
        let film = 0.54 + 0.55 * clamp(0.42 - held, -0.15, 0.42) + 0.16 * (noise(at * vec2<f32>(0.012, 0.03)) - 0.5) + 0.10 * (0.5 - height);
        color = mix(color, params.film.rgb, solid * film);
    }

    // The washes. The brush goes along a wall, or lets a pool run down the tilted board; where it has been the colour is wet and deep,
    // and it dries from the edge, where a rim is left of what the water carried there.
    // It keeps to the engraved line only nearly.
    let strays = 0.9 * vec2<f32>(noise(at * 0.045) + noise(at * 0.13) - 1.0, noise(at * 0.045 + 31.0) + noise(at * 0.13 + 31.0) - 1.0);
    let brushed = spot + 1.5 * strays / params.picture;
    let pigment = sample(input3, brushed);
    if (pigment.a > 0.004) {
        let row = select(params.rows[1], params.rows[0], abs(at.y - params.rows[0].x) < abs(at.y - params.rows[1].x));
        let when = laid_at(at, row);
        let ago = params.now - row.y - (when + 0.012 * (noise(at * 0.35) + noise(at * 0.12) - 1.0)) * row.z;
        if (ago > 0.0 && row.z > 0.0) {
            let hue = clamp(pigment.rgb / pigment.a, vec3<f32>(0.02), vec3<f32>(1.0));
            var beside = 0.0;                                // how much of what lies about a place is of another colour or of none
            for (var i = 0; i < 12; i++) {
                let turn = f32(i) * 1.0472 + 0.5 * f32(i / 6);
                let there = sample(input3, brushed + (1.4 + 1.9 * f32(i / 6)) * vec2<f32>(cos(turn), sin(turn)) / params.picture);
                beside += min(length(there - pigment) * 2.2 / (0.2 + pigment.a), 1.0) / 12.0;
            }
            let rim = clamp(beside * 1.5, 0.0, 1.0);
            let wet = exp(-ago / 1.1);
            let bead = exp(-ago / (0.05 * row.z));
            // A brush holds so much: it is full where it was dipped, and paler before it is dipped again.
            let load = 0.5 - fract(when * 1.37 + chance(vec2<f32>(row.x, floor(when * 1.37))) * 0.3);
            // The water stands deeper where the sheet has sunk, and carries the colour there; the grains of it lie in the hollows.
            let pools = noise(at * 0.022 + 9.0) * 0.55 + noise(at * 0.055 + 3.0) * 0.30 + noise(at * 0.14) * 0.15 - 0.5;
            let settles = 0.55 * (0.5 - height) * (1.0 - wet) + 0.95 * pools + 0.24 * load;
            let deep = pigment.a * smoothstep(0.0, 0.022 * row.z, ago) * (0.86 + settles + 0.75 * rim * (1.0 - 0.8 * wet) + 0.35 * wet + 0.5 * bead);
            color *= pow(hue, vec3<f32>(max(deep, 0.0)));
            let lies = smoothstep(0.52, 0.80, noise(at * vec2<f32>(0.030, 0.07) + 2.0));
            color += wet * (0.02 + 0.13 * lies) * (1.0 - color);
        }
    }

    // Printer's ink stands on the sheet as it was drawn out of the line; the hand's ink goes into it.
    color = mix(color, params.ink.rgb * (0.95 + 0.45 * noise(at * 0.6)), print * (0.92 + 0.08 * height));
    let hand = sample(input5, spot);
    if (hand.a > 0.004) { color = mix(color, color * 0.10 + hand.rgb / hand.a * 0.90, min(1.0, hand.a * 1.1) * (0.92 + 0.08 * noise(at * 0.5))); }
    return color;
}

// Light that comes along it, ``raking``, finds every thread.
fn linen(q: vec2<f32>, raking: f32) -> vec3<f32> {
    let warp = sin(q.x * 3.3 + 0.7 * noise(q * vec2<f32>(0.2, 0.02)));
    let weft = sin(q.y * 3.3 + 0.7 * noise(q * vec2<f32>(0.02, 0.2)));
    let slubs = noise(q * vec2<f32>(0.03, 1.1)) * 0.5 + noise(q * vec2<f32>(1.1, 0.03)) * 0.5;
    let thick = noise(vec2<f32>(q.x * 0.008, q.y * 0.34)) + noise(vec2<f32>(q.x * 0.34, q.y * 0.008)) - 1.0;
    let rough = 0.045 * warp * weft + 0.13 * (slubs - 0.5) + 0.06 * thick;
    return params.cloth.rgb * (0.93 + rough * (1.0 + 1.7 * raking) + 0.07 * (noise(q * 0.01) - 0.5));
}

// The map opened out, by a place of it with the cloth between its squares.
fn face(q: vec2<f32>) -> vec3<f32> {
    let step = params.square + params.gap;
    let square = clamp(floor(q / step), vec2<f32>(0.0), params.cut - 1.0);
    let local = q - square * step;
    if (within(local, vec2<f32>(0.0), params.square) < 0.0) {
        let past = local - params.square;                    // the paper has thickness, and keeps the light from the cloth beside it
        let lee = min(select(9.0, past.x, past.x > 0.0), select(9.0, past.y, past.y > 0.0));
        return linen(q, 0.0) * mix(0.62, 0.98, smoothstep(0.0, 2.0, lee));
    }
    return printed(square * params.square + local, square, local);
}

// The back of it: cloth, creased where the squares end. On the first square a label is pasted, to be read when all is folded.
fn back(q: vec2<f32>, raking: f32, which: f32) -> vec3<f32> {
    let step = params.square + params.gap;
    let square = clamp(floor(q / step), vec2<f32>(0.0), params.cut - 1.0);
    let near = within(q - square * step, vec2<f32>(0.0), params.square);
    var color = linen(q, raking) * (1.0 - 0.13 * exp(-max(near, 0.0) / 3.0)) * (1.0 - 0.10 * smoothstep(0.5, -1.0, near));
    if (square.x < 0.5 && square.y < 0.5) {
        let at = vec2<f32>(q.x, params.square.y - q.y);
        let label = mix(sample(input6, at / params.picture), sample(input7, at / params.picture), which);
        let about = within(at - vec2<f32>(3.0, 4.0), params.label.xy, params.label.xy + params.label.zw);
        color *= 1.0 - 0.35 * smoothstep(-4.0, 1.0, about) * (1.0 - label.a);
        color = mix(color, label.rgb / max(label.a, 0.01) * (0.97 + 0.05 * tooth(q)), label.a);
    }
    return color;
}

// How much light a flap takes from the lamp, which stands over the table a little way off, against what lies flat under it.
fn slanted(p: vec2<f32>, angle_sine: f32, angle_cosine: f32, face: f32, upright: bool) -> vec3<f32> {
    let toward = normalize(vec3<f32>(params.lamp - p, 620.0));
    let sideways = select(toward.y, toward.x, upright);
    let light = 0.5 + 0.5 * face * (angle_cosine * toward.z - angle_sine * sideways);
    let flat = 0.5 + 0.5 * toward.z;
    // What the lamp does not reach has its light from the table, which is brown.
    let share = clamp(light / flat, 0.0, 1.12);
    return mix(vec3<f32>(0.62, 0.47, 0.37), vec3<f32>(1.0), smoothstep(0.25, 1.0, share)) * (0.66 + 0.34 * share);
}

// The two sides of the pile that can be seen: to the right the creases, where cloth goes round cloth, and at the foot those and the cut
// edges of the head, paper on cloth.
fn piled(q: vec2<f32>, low: vec2<f32>, high: vec2<f32>, layers: f32, below: vec3<f32>) -> vec3<f32> {
    let lean = vec2<f32>(1.15, 1.60) * layers;
    let past = (q - high) / lean;
    let depth = max(past.x, past.y);
    if (depth <= 0.0 || depth >= 1.0 || within(q - lean * depth, low, high) < -0.01) { return below; }
    let right = past.x > past.y;
    let along = select(q.x, q.y, right);
    let slack = 0.5 * (noise(vec2<f32>(along * 0.012, 3.0 * f32(right))) - 0.5) + 0.22 * (noise(vec2<f32>(along * 0.05, 9.0)) - 0.5);
    let leaf = depth * layers + slack;
    let cut_edge = !right && leaf > layers * 0.34 && leaf < layers * 0.68;
    let share = fract(select(leaf * 0.5, leaf, cut_edge));
    var color = params.cloth.rgb * (0.30 + 0.80 * sin(share * 3.14159265)) * (0.92 + 0.16 * noise(vec2<f32>(along * 0.9, leaf)));
    if (cut_edge) { color = mix(params.cloth.rgb * 0.42, params.paper.rgb * 0.98, smoothstep(0.25, 0.42, share) * smoothstep(0.98, 0.80, share)); }
    return color * select(0.60, 0.78, right) * (1.0 - 0.40 * depth);
}

// The map as it is folded, four folds in all: its right half over its left, that once more, its foot up and its head down.
fn folded(p: vec2<f32>, below: vec3<f32>, folds_done: f32, slid: f32, which: f32) -> vec3<f32> {
    let whole = params.square * params.cut + params.gap * (params.cut - 1.0);
    let half = params.gap * 0.5;
    let folds = array<vec4<f32>, 4>(                         // where the crease is, how long the flap, on which side it is, and whether it is upright
        vec4<f32>(params.square.x * 2.0 + params.gap + half, params.square.x * 2.0 + params.gap + half, 1.0, 1.0),
        vec4<f32>(params.square.x + half, params.square.x + params.gap, 1.0, 1.0),
        vec4<f32>(params.square.y * 2.0 + params.gap + half, params.square.y + half, 1.0, 0.0),
        vec4<f32>(params.square.y + half, params.square.y + half, -1.0, 0.0));
    let layered = array<f32, 5>(1.0, 2.0, 4.0, 8.0, 12.0);
    let fold = min(i32(floor(folds_done)), 3);
    let share = clamp(folds_done - f32(fold), 0.0, 1.0);
    let goes = smoothstep(0.0, 4.0, folds_done);
    let moved = vec2<f32>((whole.x - params.square.x) * 0.5 * goes + slid, 0.0);
    let q = p - params.round - moved;
    let eye = (params.sheet * 0.5 + params.gap) - moved;
    var low = vec2<f32>(0.0);
    var high = whole;
    if (fold >= 1) { high.x = folds[0].x; }
    if (fold >= 2) { high.x = folds[1].x; }
    if (fold >= 3) { high.y = folds[2].x; }
    let one = folds[fold];
    let upright = one.w > 0.5;
    let angle = share * 3.14159265;
    let s = sin(angle);
    let c = cos(angle);
    let far = 3400.0;
    var color = below;

    // What lies still, and its shadow on the table: dark and sharp where it touches, wide and soft for how high it is.
    var still_low = low;
    var still_high = high;
    if (share > 0.0) {
        if (upright) { still_high.x = one.x; } else if (one.z > 0.0) { still_high.y = one.x; } else { still_low.y = one.x; }
    }
    let layers = mix(layered[fold], layered[fold + 1], smoothstep(0.5, 1.0, share));
    let foot = select(vec2<f32>(0.0), vec2<f32>(1.15, 1.60) * layers, layers > 1.5);
    let near = within(q - vec2<f32>(1.5, 2.0) - foot * 0.5, still_low, still_high + foot * 0.5);
    let wide = within(q - vec2<f32>(3.0, 4.0) - foot * 1.6, still_low, still_high + foot * 0.6);
    color *= 1.0 - 0.60 * smoothstep(-5.0 - 0.5 * layers, 1.0, near);
    color *= 1.0 - 0.66 * smoothstep(-12.0 - 3.6 * layers, 6.0, wide);
    if (layers > 1.5) { color = piled(q, still_low, still_high, layers, color); }
    let axis = select(q.y, q.x, upright);
    let toward = one.z * (axis - one.x);
    if (within(q, still_low, still_high) >= 0.0) {
        var seen = vec3<f32>(0.0);
        if (fold == 0) { seen = face(q); }
        else if (fold == 1) { seen = back(vec2<f32>(2.0 * folds[0].x - q.x, q.y), 0.0, which); }
        else if (fold == 2) { seen = back(vec2<f32>(2.0 * folds[1].x - q.x, q.y), 0.0, which); }
        else if (q.y > folds[3].x) { seen = back(vec2<f32>(q.x, 2.0 * folds[2].x - q.y), 0.0, which); }
        else { seen = back(vec2<f32>(2.0 * folds[1].x - q.x, q.y), 0.0, which); }
        if (share > 0.0 && share < 1.0) {                    // the flap keeps the light off what it is coming down on
            let covers = max(-c, 0.0) * one.y;
            seen *= 1.0 - 0.55 * smoothstep(covers + 190.0 * s, covers - 10.0, -toward) * smoothstep(0.0, 0.25, share);
        }
        color = seen;
    }

    // The flap: where the look through this place meets it.
    if (share > 0.0) {
        let centre = one.z * (select(eye.y, eye.x, upright) - one.x);
        let slope = c * far + (toward - centre) * s;
        let out = toward * far / slope;
        let height = out * s;
        let other = select(q.x, q.y, upright);
        let other_eye = select(eye.x, eye.y, upright);
        let place = other_eye + (other - other_eye) * (far - height) / far;
        let on_flap = select(vec2<f32>(place, one.x + one.z * out), vec2<f32>(one.x + one.z * out, place), upright);
        let ends = select(within(vec2<f32>(place, 1.0), vec2<f32>(low.x, 0.0), vec2<f32>(high.x, 2.0)), within(vec2<f32>(place, 1.0), vec2<f32>(low.y, 0.0), vec2<f32>(high.y, 2.0)), upright);
        if (slope * sign(c + 1e-6) > 0.0 && out > 0.0 && out < one.y && ends > 0.0 && abs(c) > 0.004) {
            if (c > 0.0) {
                if (fold == 0) { color = face(on_flap); }
                else if (fold == 1) { color = back(vec2<f32>(2.0 * folds[0].x - on_flap.x, on_flap.y), s, which); }
                else { color = back(vec2<f32>(2.0 * folds[1].x - on_flap.x, on_flap.y), s, which); }
            } else { color = back(on_flap, s, which); }
            // It is stiff paper hinged in cloth: it hangs back at the crease and curls over at its free edge, and each square bends by itself.
            let square = select(params.square.y, params.square.x, upright) + params.gap;
            let along = out / one.y;
            let bent = angle + s * (1.15 * along - 0.62 + 0.20 * cos(6.2831853 * out / square) + 0.10 * (noise(on_flap * 0.012) - 0.5));
            color *= slanted(p, one.z * sin(bent), cos(bent), sign(c), upright);
            // The thickness of what is turned over shows along its free edges.
            let edge = min(one.y - out, min(place - select(low.x, low.y, upright), select(high.x, high.y, upright) - place));
            color = mix(color, mix(params.cloth.rgb * 0.45, params.paper.rgb, step(1.1, edge)), 0.85 * smoothstep(2.6, 2.0, edge) * smoothstep(0.0, 0.3, s));
        }
    }
    return color;
}

// The print before it is cut: laid damp on the plate with its blank side up, lifted, and turned over.
fn turned_over(p: vec2<f32>, below: vec3<f32>) -> vec3<f32> {
    let q = p - params.round - vec2<f32>(0.0, -(params.sheet.y + 90.0) * (1.0 - params.over.x));
    let angle = params.over.y * 3.14159265;
    let s = sin(angle);
    let c = cos(angle);
    let half = params.sheet * 0.5;
    let far = 5200.0;
    let lift = half.x * s;
    let seen = q - half;
    let slope = c * far + seen.x * s;
    let out = seen.x * (far - lift) / slope;
    let height = lift + out * s;
    let down = seen.y * (far - height) / far;
    var color = below;
    let shadow = within(q - vec2<f32>(5.0, 7.0) - vec2<f32>(60.0, 90.0) * s, vec2<f32>(half.x * (1.0 - abs(c)), 0.0), vec2<f32>(half.x * (1.0 + abs(c)), params.sheet.y));
    color *= 1.0 - 0.55 * smoothstep(-14.0 - 90.0 * s, 4.0 + 30.0 * s, shadow);
    if (abs(out) < half.x && abs(down) < half.y && slope * sign(c + 1e-6) > 0.0 && abs(c) > 0.004) {
        if (c > 0.0) {
            // The blank side of a damp sheet: what is printed on the other shows through a little where the press drove it in.
            let at = vec2<f32>(half.x - out, half.y + down);
            let through = sample(input0, at / params.picture).a;
            color = params.paper.rgb * vec3<f32>(0.955, 0.950, 0.935) * (0.97 + 0.05 * tooth(at)) * (1.0 - 0.10 * through * step(0.001, params.over.y + params.pressed));
        } else {
            let at = vec2<f32>(half.x - out, half.y + down);
            let square = clamp(floor(at / params.square), vec2<f32>(0.0), params.cut - 1.0);
            color = printed(at, square, at - square * params.square);
        }
        color *= slanted(p, s * sign(c), abs(c), 1.0, true);
    }
    return color;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv / (frame.pixel_ratio / frame.resolution);
    var color = table(p);
    if (params.over.y < 1.0) {
        let q = p - params.round;
        let edge = rounded(q, vec2<f32>(9.0), params.sheet - 9.0, 16.0);
        color *= 1.0 - 0.7 * smoothstep(-14.0, 2.0, rounded(q - vec2<f32>(4.0, 5.0), vec2<f32>(9.0), params.sheet - 9.0, 16.0));
        if (edge > 0.0) { color = mix(color, copper(q), clamp(edge * 2.0, 0.0, 1.0)); }
        if (params.over.x > 0.0) { color = turned_over(p, color); }
    } else {
        color = folded(p, color, params.fold.x, params.slid.x, 0.0);
        if (params.slid.x != 0.0) { color = folded(p, color, params.fold.y, params.slid.y, 1.0); }
    }
    // One lamp, which he moves to where he works. What is far from it goes brown before it goes dark, and the table is lost.
    let away = length((p - params.lamp) * vec2<f32>(0.80, 1.0)) / params.sheet.y;
    let reach = 1.0 / (1.0 + 1.15 * away * away);
    color *= mix(vec3<f32>(0.50, 0.40, 0.31), vec3<f32>(1.07, 1.045, 1.0), smoothstep(0.38, 0.97, reach));
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


def hours_table(floor):
    """When the brush comes to every place about a room, as an image: sixteen bits to a number, in its red and its green, since the
    blue would hold less than a brush's breadth."""
    when = np.clip(floor.laid(HOURS) / LONGEST, 0, 1) * 65535
    whole = np.round(when).astype(np.uint32)
    return image(np.stack([whole >> 8, whole & 255, 0 * whole], -1).astype(np.uint8))


def washes(plate, rows):
    """The colours of his row and of the one his figures lead him to: what lets through which light, and how much of it there is."""
    floor, pen = plate.floor, Graphics(*SHEET)
    x = np.arange(-1, 6)
    one, other, level = floor.mirror
    pen.no_stroke()
    with pen.layer(clip=plate.frame):
        for row in rows:
            spots = [plate.room(row, int(index)) for index in x]
            pen.fill(ROSE + "e6")
            pen.path(paths.subtract(paths.union(*(moved(floor.lining, *spot) for spot in spots)), *plate.open_words))
            pen.fill(OCHRE + "d0")
            pen.path(paths.union(*(moved(floor.boards, *spot) for spot in spots)))
            for spot in spots:
                pen.fill(UMBER + "d8")
                for case in floor.cases:
                    pen.path(moved(case, *spot))
                pen.fill(BLUE + "50")
                pen.path(Path.polygon(CORNERS * floor.rim + spot))
                for below in range(1, floor.rails() + 1, 2): # one coat more for every other floor, till the paint takes no more
                    pen.path(Path.polygon(CORNERS * floor.rim * floor.seen_below(below) + spot))
                pen.fill(SKY)
                pen.rect(spot[0] + one, spot[1] + level - 3.4, other - one, 6.4)
                pen.fill(YELLOW)
                for side in (-1, 1):
                    pen.circle(*(floor.lamp * side + spot), 6.8)
    return pen


LABEL = (92.0, 118.0, 226.0, 178.0)


def label(number):
    """What is pasted on the outside of the folded map."""
    pen = Graphics(*SHEET)
    x, y, wide, high = LABEL
    pen.no_stroke()
    pen.fill("#efe6d0")
    pen.rect(*LABEL)
    pen.no_fill()
    pen.stroke("#1e1a1b")
    pen.stroke_width(1.6)
    pen.rect(x + 8, y + 8, wide - 16, high - 16)
    pen.stroke_width(0.6)
    pen.rect(x + 12, y + 12, wide - 24, high - 24)
    pen.no_stroke()
    pen.fill("#1e1a1b")
    pen.text_align("center", "alphabetic")
    middle = x + wide / 2
    pen.text("LA BIBLIOTECA", middle, y + 54, font_size=22, letter_spacing=1.6, **ROMAN)
    pen.text("DE BABEL", middle, y + 80, font_size=22, letter_spacing=1.6, **ROMAN)
    pen.text("one floor", middle, y + 108, font_size=15, font_family="Bodoni 72, Didot, serif", font_style="italic")
    Pen(pen, number).write(f"print {number}", middle, y + 146, 10.5, "#a8281c", "center")
    return pen


def program(plate, row_begins):
    """What the program is told whatever the moment, with the rows that are coloured, each by its middle, when its first room is begun and
    how long he takes to one."""
    x, y, _, _ = plate.floor.laid_box
    return dict(sheet=SHEET, picture=(WIDTH, HEIGHT), square=SQUARE, cut=PANELS, round=(ROUND, ROUND), rooms=(plate.left, plate.floor.pitch, y, 0.0), longest=LONGEST, label=LABEL,
                rows=[(plate.room(row, 0)[1], begun, lasts, 0.0) for row, begun, lasts in row_begins],
                ruled=SHORES[0], paper="#f1e8d4", ink="#1b181b", film="#6f675e", wood="#3a2a20", cloth="#d8c9a8", dirt="#8d7a5c")
