"""A botanical painter's field sheet: a sprig drawn in pencil, noted in numbers, then brought into colour wet and dry.

A painter who could carry no colours drew in pencil, and wrote at every part the number of its colour on a card painted at
home. Here that is done. The dividers take a leaf, the sprig is drawn, and at each leaf stand the numbers of its light half,
its half in shade and the colour let in at the tip: the first figure is the cake, the other two how strong it is. Then the card
is mixed and the leaves are painted from their numbers. Seven are wet: a wash on which a second colour is let in, with the
shine kept back from it, and once that is dry a second and a third painted round the veins. Three are dry: the brush, nearly
empty, is dragged along the side veins and touches only the hills of the paper. The leaf at the foot shows each stage alone.

A wash is worked out in `WASH` from what water does: it goes on level, its edge dries dark, coarse colour sinks into the
hollows, and it strays over the pencil line. All colour is what light it takes away, so one wash over another is their sum. All
that a point draws, the lead, the ink and the dry brush, is painted by `sigil.brush` or as ribbons, each mark in the colour of
the second it is made, and so one picture of each holds the whole making.

EDIT THESE FIRST
  LEAVES: where each leaf leaves the branch, its size, the way it points, its cake and what is let into it.
  CAKES: the colours, and how coarsely each is ground.
  STATIONS: where the side veins leave the midrib. The dividers, the pencil and the brushes keep to them.
  SPILLS, HOLES: where a puddle ran over the line, and where something has eaten.
  MAKING, STANDS: how many seconds the sheet takes to make, and how long it then stands.
  HAND: the letters, each as the strokes of a pen.
"""

from dataclasses import dataclass, replace
from math import cos, hypot, log, pi, sin, tau

import numpy as np

from sigil import Graphics, Path, brush, paths, shapes, sketch, use_time
from sigil.color import rgba
from sigil.compositor import shader
from sigil.elements import canvas

WIDTH, HEIGHT = 1100, 780
MILLIMETRE = 2.0                                    # units to one, so that the sheet is 550 by 390 and the sprig as large as life
MAKING, STANDS, FADES = 40.0, 24.0, 2.0
FULL = 1.6                                          # how much colour a cake gives at its strongest, where 1 is its own colour

# A leaf: where it leaves the branch, how long it is, how broad from its midrib, the way it points, how far it bows, its cake,
# the cake that is let into it while it is wet, and how strong the wash is.
LEAVES = [
    ((286, 626), 184, 48, -2.45, -0.10, 0, 3, 1.0),
    ((354, 584), 196, 54, 0.34, 0.13, 1, 0, 1.0),
    ((434, 536), 205, 57, -2.48, 0.09, 2, 0, 0.9),
    ((503, 487), 192, 51, 0.12, -0.11, 3, 1, 1.0),
    ((584, 431), 211, 61, -2.57, -0.08, 4, 5, 1.0),
    ((650, 373), 185, 47, -0.06, 0.12, 0, 2, 1.1),
    ((720, 310), 180, 50, -2.62, 0.10, 1, 3, 1.0),
    ((779, 248), 157, 43, -0.46, -0.08, 2, 1, 1.0),
    ((829, 190), 139, 39, -2.68, 0.06, 3, 4, 1.0),
    ((865, 147), 115, 33, -0.63, -0.06, 4, 5, 0.9),
]
# The cakes of colour: a name, the colour, and how coarse it is ground, which is how it settles in the hollows of the paper.
CAKES = [
    ("sap green", (0.10, 0.31, 0.22), 0.25), ("green bice", (0.20, 0.47, 0.31), 0.9), ("verdigris", (0.05, 0.40, 0.42), 0.6),
    ("yellow lake", (0.47, 0.53, 0.13), 0.15), ("raw sienna", (0.73, 0.42, 0.10), 0.7), ("carmine", (0.74, 0.12, 0.10), 0.1),
    ("bistre", (0.30, 0.22, 0.13), 0.4),
]
BISTRE = 6
# It grows from leaf to leaf, and at each turns a little away from the one it has just made.
BRANCH = [(145, 718), *((x - 4 * cos(angle), y - 4 * sin(angle)) for (x, y), _, _, angle, *_ in LEAVES), (906, 102)]
BERRIES = [(903, 111), (936, 128), (918, 151), (957, 160), (888, 166), (934, 190), (971, 119)]
# How far along the blade each pair of side veins leaves the midrib. The dividers were set to the same places.
STATIONS = [0.14 + 0.12 * index for index in range(7)]
# A place and a size: a puddle that ran over the pencil line, and a hole with its brown rim.
SPILLS = [(833, 364, 11), (147, 512, 9), (266, 566, 10), (692, 512, 8)]
HOLES = [(611, 508, 5.5), (622, 499, 3.2), (166, 560, 4.0)]

WASH = """
const PI = 3.14159265;

// The hollows and hills of cold-pressed paper.
fn tooth(at: vec2<f32>) -> f32 {
    let turned = vec2<f32>(0.8 * at.x - 0.6 * at.y, 0.6 * at.x + 0.8 * at.y);
    return noise(turned * 0.8) * 0.5 + noise(turned * 1.7 + 7.0) * 0.32 + noise(at * 0.37 + 3.0) * 0.18;
}

// How much colour a wash has left at a place. It goes on level. Then water runs to its edge and takes colour along, so it
// dries with a dark rim, and what is coarsely ground sinks into the hollows. `front` is how far inside the wet a place is.
fn laid(front: f32, at: vec2<f32>, age: f32, coarse: f32) -> f32 {
    if front < -0.5 || age <= 0.0 { return 0.0; }
    let dried = smoothstep(params.drying * 0.3, params.drying, age);
    let rim = 1.15 * exp(-max(front, 0.0) / 0.9) + 0.28 * exp(-max(front, 0.0) / 4.5);
    let flow = 0.7 * noise(at / 19.0) + 0.5 * noise(at / 7.0 + 11.0) - 0.6;
    let settled = 0.86 + rim + 0.42 * flow + (0.35 + 1.5 * coarse) * (0.5 - tooth(at));
    return smoothstep(-0.4, 0.4, front) * min(age * 12.0, 1.0) * mix(1.12, max(settled, 0.0), dried);
}
fn wetness(front: f32, age: f32) -> f32 {
    return step(0.0, front) * step(0.0, age) * (1.0 - smoothstep(params.drying * 0.3, params.drying, age));
}
// The hand keeps to the pencil line only nearly.
fn stray(at: vec2<f32>, seed: f32) -> f32 {
    return (noise(at / 6.0 + seed * 7.0) - 0.5) * 1.5 + (noise(at / 27.0 + seed * 13.0) - 0.5) * 3.0 + 0.2;
}

fn breadth(along: f32, side: f32, long: f32, broad: f32, lean: f32, seed: f32) -> f32 {
    let u = clamp(along, 0.0, 1.0);
    let form = pow(u, 0.75) * pow(1.0 - u, 1.05) / 0.2885;
    let wave = 1.0 + 0.03 * sin(u * 11.0 + seed * 2.4 + side) + 0.008 * sin(u * 23.0 + seed * 5.0);
    return broad * form * (1.0 + side * lean * sin(PI * u)) * wave + min(form * 3.0, 1.0) * long / 120.0 * fract(u * long / 7.5);
}

struct Laid { colour: vec3<f32>, inside: f32, wet: f32 }

fn leaf(at: vec2<f32>, place: vec4<f32>, form: vec4<f32>, paint: vec4<f32>, hand: vec4<f32>) -> Laid {
    var answer = Laid(vec3<f32>(0.0), -99.0, 0.0);
    let long = place.z;
    let away = at - place.xy;
    let axis = vec2<f32>(cos(form.x), sin(form.x));
    let along = dot(away, axis) / long;
    if along < -0.2 || along > 1.2 || abs(dot(away, vec2<f32>(-axis.y, axis.x))) > place.w * 1.9 { return answer; }
    let across = dot(away, vec2<f32>(-axis.y, axis.x)) - sin(PI * clamp(along, 0.0, 1.0)) * form.y * long;
    let blade = long * (1.0 - form.w);
    let u = (along - form.w) / (1.0 - form.w);
    let side = select(-1.0, 1.0, across >= 0.0);
    let half = breadth(u, side, blade, place.w, form.z, hand.y);
    let slope = (breadth(u + 0.012, side, blade, place.w, form.z, hand.y)
               - breadth(u - 0.012, side, blade, place.w, form.z, hand.y)) / (0.024 * blade);
    let past = max(-u, u - 1.0) * blade;
    answer.inside = select((half - abs(across)) / sqrt(1.0 + min(slope * slope, 9.0)),
                           -length(vec2<f32>(across, past)), past > 0.0);
    if answer.inside < -22.0 { return answer; }

    var front = answer.inside + stray(at, hand.y);
    for (var index = 0u; index < params.spills_count; index++) {
        let spill = params.spills[index];
        let far = at - spill.xy;
        front += spill.z * exp(-dot(far, far) / (spill.z * spill.z * 1.6)) * (0.15 + 0.9 * noise(at / 9.0 + 5.0));
    }
    var eaten = 99.0;
    for (var index = 0u; index < params.holes_count; index++) {
        let hole = params.holes[index];
        eaten = min(eaten, length(at - hole.xy) - hole.z * (0.75 + 0.5 * noise(at / 4.0)));
    }
    front = min(front, eaten);

    let s = abs(across) / max(half, 0.5);
    let main = u32(paint.x);
    let coarse = params.cakes[main].w;
    let lit = side == hand.z;
    let broken = noise(at / 5.0 + hand.y) - 0.5;

    // Between one side vein and the next the blade is a little cushion: it catches the light on its slope toward the base and
    // turns from it toward the tip.
    let rise = 0.3 * (0.6 * s + 0.4 * s * s * s);
    let run = (u * (1.0 + rise) - rise - 0.14 - 0.015 * side) / 0.12;
    let cushion = fract(run);
    let vein = min(cushion, 1.0 - cushion) * 0.12 * blade * 0.8
             + max(s - 0.86, 0.0) * 30.0 + max(-run, 0.0) * 9.0 + max(run - 6.2, 0.0) * 9.0;
    let rib = abs(across);

    let begun = params.now - paint.z;
    // The brush leads its puddle from the foot to the tip, a little ahead along the midrib.
    let ragged = noise(vec2<f32>(0.8 * at.x - 0.6 * at.y, 0.6 * at.x + 0.8 * at.y) / 13.0) + 0.5 * noise(at / 5.0);
    let first = begun - 1.2 * u - 0.12 * s - 0.1 * ragged;
    if paint.w == 1.0 {                                  // a dry leaf has only the water the brush was rinsed in
        answer.colour = params.cakes[main].rgb * 0.13 * hand.x * laid(front, at, first, 0.0);
        answer.wet = 0.5 * wetness(front, first);
        return answer;
    }
    let light = smoothstep(0.12, 0.3, cushion) * (1.0 - smoothstep(0.5, 0.86, cushion)) * smoothstep(0.08, 0.3, s)
              * (1.0 - smoothstep(0.6, 0.88, s)) * smoothstep(0.1, 0.24, u) * (1.0 - smoothstep(0.66, 0.84, u));
    let shining = 1.0 - smoothstep(0.05, 0.3, abs(u - 0.32 - 0.3 * noise(vec2<f32>(hand.y * 3.7, 1.5))));
    let kept = smoothstep(0.22, 0.8, light * (0.55 + 0.6 * shining) + 0.4 * (noise(at / 11.0 + hand.y) - 0.5) + 0.3 * broken)
             * (0.45 + 0.7 * chance(vec2<f32>(floor(run) + 9.0, hand.y))) * select(0.0, 1.0, lit);
    let let_in = 0.75 * smoothstep(0.35, 1.0, u * 0.8 + 0.7 * noise(at / 21.0 + hand.y) - 0.15) * smoothstep(0.0, 0.8, s + 0.3 * broken);
    let mixed = mix(params.cakes[main].rgb, params.cakes[u32(paint.y)].rgb, let_in);
    answer.colour = mixed * hand.x * (0.5 + 0.22 * u) * (1.0 - 0.9 * kept) * laid(front, at, first, coarse);
    answer.colour += params.sky.rgb * kept * laid(front, at, first, 0.2);       // a shine is the sky, a thin cold grey
    answer.wet = wetness(front, first) * (1.0 - kept);

    // The second wash waits for the first to dry, and is painted round the veins, which so are the first wash left alone.
    if paint.w > 1.5 && paint.w < 2.5 { return answer; }  // the study that stops at one wash
    let second = begun - params.drying - 1.4 - 0.9 * u;
    let within = min(min(vein - 1.0, rib - 1.7), min(answer.inside - 0.9, eaten - 1.0)) + 0.4 * broken;
    let shaded = select(within, min(within, (cushion - mix(0.6, 0.86, s) + 0.12 * broken) * 0.12 * blade), lit);
    answer.colour += params.cakes[main].rgb * hand.x * 0.42 * (1.1 - 0.4 * cushion) * laid(shaded, at, second, coarse);
    answer.wet = max(answer.wet, wetness(shaded, second));
    // The third, stronger, only where the blade goes down to the midrib in shade.
    let third = second - params.drying - 0.4;
    let deep = min(within - 0.7, (select(0.62, 0.3, lit) + 0.35 * (noise(at / 15.0 + hand.y) - 0.5) - s) * half * 0.6 - cushion * 5.0);
    answer.colour += mix(params.cakes[main].rgb, params.cakes[0].rgb, 0.5) * hand.x * 0.3 * laid(deep, at, third, coarse * 0.5);
    answer.colour += params.cakes[6].rgb * 0.7 * exp(-max(eaten, 0.0) / 1.4) * step(0.0, eaten) * step(0.0, third);
    return answer;
}

fn berry(at: vec2<f32>, ball: vec4<f32>, seed: f32) -> Laid {
    let away = (at - ball.xy) / ball.z;
    let far = length(away);
    var answer = Laid(vec3<f32>(0.0), (1.0 - far) * ball.z, 0.0);
    if answer.inside < -4.0 { return answer; }
    let front = answer.inside + 0.45 * stray(at, seed);
    let age = params.now - ball.w - 0.2 * (away.y + 0.5 * away.x + 1.5) - 0.25 * noise(at / 6.0 + seed);
    // The window, and a softer light where the shine runs out of it, are the bare sheet.
    let pane = length((away + vec2<f32>(0.34, 0.38)) * vec2<f32>(1.0, 1.25)) - 0.17;
    let glow = 1.0 - smoothstep(0.0, 0.5, pane);
    let red = params.cakes[5].rgb;
    answer.colour = red * (0.72 - 0.5 * glow) * laid(min(front, pane * ball.z), at, age, 0.1)
                  * (1.0 - 0.25 * smoothstep(0.8, 1.0, far) * smoothstep(0.2, 0.8, away.y + away.x));
    answer.wet = wetness(min(front, pane * ball.z), age);
    let moon = length(away + vec2<f32>(0.3, 0.4)) + 0.12 * (noise(at / 4.0 + seed) - 0.5);      // the shade is a crescent
    let shade = min((moon - 0.88) * ball.z, answer.inside - 0.8);
    answer.colour += red * 0.5 * laid(shade, at, age - params.drying, 0.1);
    let core = min((moon - 1.1) * ball.z, (0.88 - far) * ball.z);
    answer.colour += (red * 0.35 + params.cakes[0].rgb * 0.35) * laid(core, at, age - 2.0 * params.drying, 0.1);
    return answer;
}

// The fruit cut across: skin, flesh, and what is about each stone.
fn cut(at: vec2<f32>, ball: vec4<f32>) -> vec3<f32> {
    let away = at - ball.xy;
    let far = length(away);
    if far > ball.z + 5.0 { return vec3<f32>(0.0); }
    let age = params.now - ball.w;
    let turn = atan2(away.y, away.x) / (2.0 * PI) * params.stones + 0.5;
    let middle = (fract(turn) - 0.5) * 2.0 * PI / params.stones;
    let stone = vec2<f32>(far * cos(middle) - ball.z * 0.42, far * sin(middle)) / vec2<f32>(ball.z * 0.25, ball.z * 0.13);
    let shell = (length(stone) - 1.0) * ball.z * 0.15;
    let wobble = 0.5 * stray(at, 3.0);
    let skin = min(ball.z - far, far - ball.z * (0.91 + 0.05 * (noise(at / 7.0) - 0.5)));
    let fibre = noise(vec2<f32>(atan2(away.y, away.x) * 16.0 + 60.0, far / 9.0));
    var colour = params.cakes[5].rgb * (0.1 + 0.26 * fibre * smoothstep(0.2, 1.0, far / ball.z))
               * laid(min(ball.z - far + wobble, shell - 0.6), at, age, 0.1);
    colour += params.cakes[4].rgb * 0.28 * laid(ball.z * 0.62 - far + wobble * 3.0, at, age - 0.6, 0.4);
    colour += params.cakes[5].rgb * 0.75 * laid(skin + 0.4 * wobble, at, age - params.drying, 0.1);
    colour += params.cakes[6].rgb * 0.6 * laid(-shell - 1.0 + 0.3 * wobble, at, age - params.drying - 1.0, 0.4);
    colour += params.cakes[6].rgb * 0.5 * laid(min(-shell - 1.6, stone.y * ball.z * 0.1), at, age - 2.0 * params.drying, 0.4);
    return colour;
}

fn limb(at: vec2<f32>) -> Laid {
    var answer = Laid(vec3<f32>(0.0), -99.0, 0.0);
    var across = 0.0;
    var by = vec4<f32>(0.0);
    var green = 0.0;
    for (var index = 0u; index < params.limbs_count; index++) {
        let row = params.limbs[index];
        let to = row.zw - row.xy;
        let share = clamp(dot(at - row.xy, to) / dot(to, to), 0.0, 1.0);
        let away = at - row.xy - to * share;
        let wide = mix(params.girths[index].x, params.girths[index].y, share);
        let inside = wide - length(away);
        if inside > answer.inside {
            answer.inside = inside;
            across = dot(away, vec2<f32>(0.5, 0.85)) / wide;
            by = params.girths[index];
        }
    }
    if answer.inside < -4.0 { return answer; }
    // The butt was cut with a knife, on the slant.
    answer.inside = min(answer.inside, dot(at - params.butt.xy, params.butt.zw));
    let front = answer.inside + 0.3 * stray(at, 1.0);
    let age = params.now - by.z;
    let bark = mix(params.cakes[6].rgb, params.cakes[3].rgb, by.w);
    let body = by.x;
    answer.colour = bark * 0.42 * laid(front, at, age, 0.4);
    let under = min((across + 0.05 + 0.5 * (noise(at / 5.0) - 0.5)) * body, answer.inside - 0.3);
    answer.colour += mix(bark, params.cakes[6].rgb, 0.5) * 0.55 * laid(under, at, age - params.drying, 0.5);
    let lowest = min((across - 0.42 + 0.5 * (noise(at / 3.0) - 0.5)) * body, answer.inside - 0.3);
    answer.colour += params.cakes[6].rgb * 0.5 * laid(lowest, at, age - 2.0 * params.drying, 0.3);
    // A drop of the leaf's own green, let in at its stalk, runs on through the wet bark.
    for (var index = 0u; index < params.leaves_count; index++) {
        let far = at - params.leaves[index].xy;
        let run = exp(-dot(far, far) / (130.0 * smoothstep(0.0, 1.5, age - 0.5) + 0.1))
                * smoothstep(0.1, 0.5, noise(at / 5.0)) * params.hands[index].w;
        answer.colour += params.cakes[u32(params.paints[index].x)].rgb * 0.7 * run * smoothstep(-1.0, 1.0, answer.inside);
    }
    answer.wet = wetness(front, age);
    return answer;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    let edge = min(min(at.x, params.size.x - at.x), min(at.y, params.size.y - at.y)) - params.margin;
    let deckle = edge + 2.4 * (noise(at / 17.0) - 0.5) + 0.8 * (noise(at / 3.1) - 0.5);
    if deckle < 0.0 {
        let shadow = 1.0 - 0.35 * exp(deckle / 3.2);
        return vec4<f32>(params.board.rgb * shadow * (0.95 + 0.1 * noise(at * vec2<f32>(0.03, 0.9))), 1.0);
    }
    let hill = tooth(at) - tooth(at + vec2<f32>(0.7, 0.9));
    var sheet = params.paper.rgb * (1.0 + 0.055 * hill + 0.012 * (noise(at / 70.0) - 0.5));
    sheet *= 1.0 - 0.05 * exp(-deckle / 2.0);

    var colour = vec3<f32>(0.0);
    var open = 1.0;
    var wet = 0.0;
    for (var index = params.berries_count; index > 0u; index--) {
        let one = berry(at, params.berries[index - 1u], f32(index));
        colour += one.colour * open;
        wet = max(wet, one.wet * open);
        open *= 1.0 - smoothstep(-0.3, 0.3, one.inside);
    }
    let wood = limb(at);
    colour += wood.colour * open;
    wet = max(wet, wood.wet * open);
    open *= 1.0 - smoothstep(-0.3, 0.3, wood.inside);
    for (var index = 0u; index < params.leaves_count; index++) {
        let one = leaf(at, params.leaves[index], params.forms[index], params.paints[index], params.hands[index]);
        colour += one.colour * open;
        wet = max(wet, one.wet * open);
        open *= 1.0 - smoothstep(-0.3, 0.3, one.inside);
    }
    colour += cut(at, params.cut);
    for (var index = 0u; index < params.swatches_count; index++) {
        let box = params.swatches[index];
        let along = (at.x - box.x) / box.z;
        let inside = min(min(at.x - box.x, box.x + box.z - at.x), min(at.y - box.y, box.y + box.w - at.y));
        if inside > -3.0 {
            let cake = params.cakes[index];
            let age = params.now - params.mixing - f32(index) * 0.4 - along * 0.8;
            let front = inside + 0.6 * stray(at, f32(index));
            colour += cake.rgb * params.full * (1.0 - clamp(along, 0.0, 1.0)) * laid(front, at, age, cake.w * 0.8);
            wet = max(wet, wetness(front, age));
        }
    }

    // What the dry brush left lies on the hills of the paper alone.
    let dry = sample(input1, uv);
    let done = clamp((params.now - dry.r / max(dry.a, 0.004) * params.making) * 5.0, 0.0, 1.0);
    let loaded = params.cakes[u32(round(dry.g / max(dry.a, 0.004) * 16.0)) % 7u].rgb + params.cakes[6].rgb * dry.b / max(dry.a, 0.004);
    colour += loaded * dry.a * smoothstep(0.03, 0.15, dry.a) * done * (0.5 + 1.1 * smoothstep(0.36, 0.6, tooth(at)));

    let drawn = sample(input0, uv);
    let come = clamp((params.now - drawn.r / max(drawn.a, 0.004) * params.making) * 6.0, 0.0, 1.0);
    let ink = drawn.g / max(drawn.a, 0.004);
    let lead = drawn.a * smoothstep(0.03, 0.15, drawn.a) * come
             * mix(0.35 + 0.95 * smoothstep(0.3, 0.6, tooth(at)), 0.85 + 0.5 * noise(at / 4.0), ink);
    colour += mix(params.lead.rgb, params.ink.rgb, ink) * lead;

    sheet *= exp(-colour);
    // Standing water: the sheet swells under it, and it gives back the window.
    let swell = noise(at / 33.0 + 2.0) - noise((at + 5.0) / 33.0 + 2.0);
    sheet = sheet * (1.0 + 0.5 * swell * wet) + 0.16 * wet * smoothstep(0.56, 0.74, noise(at * vec2<f32>(0.03, 0.07) + 9.0) + 0.12 * swell);
    return vec4<f32>(sheet, 1.0);
}
"""


@dataclass(frozen=True)
class Leaf:
    """A blade on its own axes: ``along`` it from 0 at its foot to 1 at its tip, and ``out`` from its midrib to its margin."""

    base: tuple
    length: float
    width: float
    angle: float
    bend: float
    cake: int
    let_in: int
    strength: float
    index: int
    begins: float
    dry: bool = False
    stalk: float = 0.11
    lean: float = 0.10

    @property
    def lit(self):
        """The half that is turned to the light, which comes over the left shoulder: 1 or -1."""
        return 1 if -sin(self.angle) * 0.5 + cos(self.angle) * 0.85 > 0 else -1

    def breadth(self, along, side):
        along, long = np.clip(along, 0, 1), self.length * (1 - self.stalk)
        form = along ** 0.75 * (1 - along) ** 1.05 / 0.2885
        wave = 1 + 0.03 * np.sin(along * 11 + self.index * 2.4 + side) + 0.008 * np.sin(along * 23 + self.index * 5)
        return (self.width * form * (1 + side * self.lean * np.sin(pi * along)) * wave
                + np.minimum(form * 3, 1) * long / 120 * (along * long / 7.5 % 1))

    def at(self, along, out=0.0, side=1):
        """A place on the sheet for each place on the blade."""
        along, out = np.broadcast_arrays(np.asarray(along, float), out)
        share = self.stalk + (1 - self.stalk) * along
        across = np.sin(pi * np.clip(share, 0, 1)) * self.bend * self.length + side * out * self.breadth(along, side)
        axis, normal = np.array([cos(self.angle), sin(self.angle)]), np.array([-sin(self.angle), cos(self.angle)])
        return self.base + share[..., None] * self.length * axis + across[..., None] * normal

    def margin(self, side, count=150):
        return self.at(np.linspace(0, 1, count), 1, side)

    @property
    def outline(self):
        return Path.polygon(np.vstack([self.margin(1), self.margin(-1)[::-1]]))

    def vein(self, station, side, start=0.0, end=0.93):
        out = np.linspace(start, end, 12)
        return self.at(risen(station + 0.015 * side, out), out, side)


def risen(along, out):
    """How far along the blade a side vein has come, that left the midrib at ``along``, once it is ``out`` toward the margin."""
    rise = 0.3 * (0.6 * out + 0.4 * out ** 3)
    return (along + rise) / (1 + rise)


# The hand that writes on the sheet: every letter as the strokes a pen makes, upward from the line, a small letter 1 high.
HAND = {
    "a": (.9, "66,92 38,100 10,62 8,20 26,0 50,25 68,98", "68,98 60,30 68,2 90,20"),
    "b": (.8, "14,180 10,90 10,8", "10,55 35,98 62,85 66,40 42,2 10,10"),
    "c": (.68, "62,85 40,100 12,70 10,25 32,0 62,20"),
    "d": (.92, "64,92 36,100 10,62 8,20 26,0 50,25 66,90", "74,180 66,90 62,30 70,2 90,20"),
    "e": (.72, "12,50 45,58 62,80 42,100 14,70 10,25 32,0 64,20"),
    "f": (.56, "76,162 58,180 42,150 32,50 20,-40 0,-60", "12,95 60,98"),
    "g": (.86, "66,92 38,100 10,62 8,20 26,0 50,25 68,98", "68,98 60,10 48,-50 20,-70 -4,-50"),
    "h": (.86, "14,180 10,90 8,0", "10,55 40,98 60,80 56,25 64,2 84,20"),
    "i": (.42, "10,95 6,30 16,2 36,20", "17,142 20,138"),
    "k": (.76, "14,180 8,0", "56,98 14,50", "20,52 48,10 74,10"),
    "l": (.42, "16,180 8,40 16,2 36,20"),
    "m": (1.16, "10,95 6,0", "9,50 34,98 50,80 46,0", "48,50 74,98 90,80 86,25 94,2 114,20"),
    "n": (.82, "10,95 6,0", "9,50 38,98 56,80 52,25 60,2 80,20"),
    "o": (.76, "40,100 12,70 10,25 34,0 60,30 62,75 40,100"),
    "p": (.8, "12,98 2,-70", "10,50 36,98 62,85 64,40 40,2 8,12"),
    "r": (.56, "10,95 6,0", "9,50 30,92 52,96"),
    "s": (.6, "52,88 32,100 14,80 32,52 46,25 28,0 4,14"),
    "t": (.48, "20,140 12,40 20,2 42,18", "0,95 42,98"),
    "u": (.86, "10,95 6,30 20,2 44,25 60,95", "60,95 54,25 62,2 82,20"),
    "v": (.64, "6,95 20,30 26,2", "26,2 50,50 54,95"),
    "w": (.98, "6,95 14,30 22,2", "22,2 44,50 50,90", "50,90 54,30 62,2", "62,2 84,50 90,95"),
    "y": (.78, "10,95 8,35 24,10 46,35 60,95", "60,95 50,10 36,-50 10,-70 -6,-55"),
    "F": (.86, "34,162 26,80 12,5 -8,2", "6,148 30,166 70,158 104,172", "26,86 68,90"),
    "N": (1.24, "20,160 6,0", "20,160 86,2", "86,2 100,150 118,168"),
    "0": (.72, "36,140 10,90 12,20 34,0 60,50 58,110 36,140"),
    "1": (.48, "8,108 32,142", "32,142 24,0"),
    "2": (.72, "10,110 30,142 56,115 36,60 6,4", "6,4 36,8 66,0"),
    "3": (.7, "10,130 36,142 54,112 26,78", "26,78 58,62 54,15 26,0 4,14"),
    "4": (.76, "40,142 6,45", "6,45 70,50", "52,95 40,0"),
    "5": (.7, "20,140 14,82", "14,82 46,90 56,45 34,0 6,10", "20,140 60,142"),
    "6": (.7, "52,140 20,100 8,40 26,0 54,25 46,68 14,50"),
    "7": (.68, "8,134 34,138 64,136", "64,136 36,70 22,0"),
    "8": (.7, "50,125 30,142 14,114 34,76 54,38 32,0 8,28 30,72 52,108 50,125"),
    "9": (.7, "54,110 34,142 10,110 24,74 50,95 56,120", "56,120 50,50 30,0"),
    "½": (.86, "4,120 16,142", "16,142 12,84", "2,48 66,92", "50,42 62,54 74,42 48,2", "48,2 80,4"),
    ".": (.3, "8,6 12,2"), ",": (.4, "14,8 4,-30"), "+": (.9, "10,50 78,52", "46,86 40,16"),
    "×": (.7, "10,20 60,80", "12,80 58,18"), "/": (.8, "72,150 4,-20"), " ": (.5,),
}
LETTERS = {letter: (wide, [np.array([mark.split(",") for mark in stroke.split()], float) / 100 for stroke in strokes])
           for letter, (wide, *strokes) in HAND.items()}
LEAD = replace(brush.pencil, size=1.2, dab=0.75, spacing=0.22, bristles=2, scatter=0.08, density=0.94, density_by=(),
               flow_by=brush.Drive("random", (0.7, 1)))
RINSED = replace(brush.dry_brush, size=7, dab=0.13, bristles=11, streak=1.4)


class Sheet:
    """What is put on the paper with a point: lead and ink on one drawing, the dry brush on another, each mark with the second it is made."""

    def __init__(self):
        self.drawn, self.dried = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
        self.drawn.no_stroke()
        self.dried.no_stroke()

    def pencil(self, path, begins, takes=0.5, strength=0.75, size=1.5, pressure=None, seed=0):
        pieces = max(1, min(8, round(takes / 0.15)))
        for piece in range(pieces):
            brush.paint(self.drawn, path, LEAD, size=size, color=((begins + takes * piece / pieces) / MAKING, 0, 0, strength),
                        pressure=pressure, seed=seed, start=piece / pieces, end=(piece + 1) / pieces)

    def rule(self, start, end, begins, strength=0.45, size=1.1):
        self.pencil(Path.line(*start, *end), begins, 0.2, strength, size, seed=int(start[0] * 7 + start[1]))

    def write(self, words, x, y, size, begins, tool="ink", align="left", pace=0.06):
        """A line of words, stroke by stroke, with a broad pen held at one angle or with the pencil."""
        wide = sum(LETTERS[letter][0] for letter in words) * size
        x -= {"left": 0, "right": wide, "center": wide / 2}[align]
        chance = np.random.default_rng(int(x * 31 + y))
        nib = size * 0.125 * np.array([cos(0.7), -sin(0.7)])
        for index, letter in enumerate(words):
            advance, strokes = LETTERS[letter]
            rise = chance.normal(0, 0.03)
            turn = (begins + index * pace) / MAKING
            for stroke in strokes:
                points = stroke + chance.normal(0, 0.012, stroke.shape)
                places = [(x + (across + 0.2 * up) * size, y - (up + rise) * size) for across, up in points]
                line = np.array(shapes.curve(places).points(0.03))
                if tool == "lead":
                    self.pencil(Path.polygon(line, closed=False), turn * MAKING, 0.1, 0.85, 1.35, seed=index)
                else:
                    self.drawn.fill((turn, 1, 0))
                    quads = np.stack([line[:-1] - nib, line[:-1] + nib, line[1:] + nib, line[1:] - nib], axis=1)
                    away = line[1:] - line[:-1]
                    backward = away[:, 0] * nib[1] < away[:, 1] * nib[0]
                    quads[backward] = quads[backward][:, ::-1]                # all go round one way, so none cuts another out
                    self.drawn.path(Path.polygons(quads))
                    self.drawn.path(brush.ribbon(Path.polygon(line, closed=False), size * 0.04))
            x += advance * size
        return wide

    def brush(self, path, cake, begins, strength=0.7, size=7.0, seed=0):
        brush.paint(self.dried, path, RINSED, size=size, color=(begins / MAKING, cake / 16, 0, strength), seed=seed)

    def line(self, path, wide, cake, begins, strength=0.8, bistre=0.4):
        """One stroke of the fine brush, full where it is laid down and gone where it is lifted. Bistre is let into its colour."""
        self.dried.fill((begins / MAKING, cake / 16, bistre, strength))
        self.dried.path(brush.ribbon(path, wide))


def joined(lines):
    """Many lines as one path, so that one stroke of the pen draws them all."""
    path = Path()
    for line in lines:
        path.extend(Path.polygon(line, closed=False))
    return path


def draw_leaf(sheet, leaf, seen, begins):
    """A leaf in pencil: the midrib first, then a margin from foot to tip on either side, the side veins and some shading."""
    with sheet.drawn.layer(clip=seen):
        sheet.pencil(joined([leaf.at(np.linspace(-leaf.stalk, 1, 40))]), begins, 0.4, 0.5)
        for side in 1, -1:
            sheet.pencil(joined([leaf.margin(side)]), begins + 0.35, 0.6, 0.62, 1.3, pressure=(0.6, 1, 0.8, 1, 0.7), seed=side + 3)
            sheet.pencil(joined([leaf.vein(station, side) for station in STATIONS]), begins + 0.9, 0.2, 0.5, 1.1, pressure=(1, 0.7, 0.2))
        shaded = Path.polygon(np.vstack([leaf.margin(-leaf.lit), leaf.at(np.linspace(1, 0, 30))]))
        sheet.pencil(brush.hatch(shaded, 5, angle=leaf.angle - leaf.lit * 0.9, jitter=0.6, seed=leaf.index), begins + 1.1, 0.2, 0.32, 1.1)


def finish_leaf(sheet, leaf, seen, begins):
    """The dry brush. It follows the side veins out from the midrib, and then the point of it draws the veins themselves."""
    chance = np.random.default_rng(leaf.index + 40)
    with sheet.dried.layer(clip=seen):
        for side in 1, -1:
            shaded = side != leaf.lit
            count = (46 if leaf.dry else 26) if shaded else (32 if leaf.dry else 9)
            for index, station in enumerate(np.sort(chance.uniform(-0.02, 0.9, count))):
                start, end = (0.02, chance.uniform(0.75, 1.0)) if leaf.dry else (0.03, chance.uniform(0.3, 0.75))
                if not shaded and not leaf.dry:
                    start, end = chance.uniform(0.5, 0.7), 0.97
                path = joined([leaf.vein(station, side, start, end)])
                sheet.brush(path, leaf.cake, begins + 1.6 * index / count, (0.62 if shaded else 0.42) if leaf.dry else 0.22,
                            (6 if leaf.dry else 5) * leaf.length / 190, seed=index + 100 * side)
            for index, station in enumerate(STATIONS):
                line = joined([leaf.vein(station - 0.008, side)])
                sheet.line(line, (1.5, 0.9, 0.2), leaf.cake, begins + 1.8 + 0.06 * index, 0.55 if shaded else 0.38)
                # The smallest veins run across from one side vein to the next, as rungs do.
                if index:
                    rungs = []
                    for out in chance.uniform(0.12, 0.85, 7):
                        low, high = (leaf.at(risen(place + 0.015 * side, out), out + nudge, side)
                                     for place, nudge in ((STATIONS[index - 1] + 0.01, 0.0), (station - 0.01, chance.normal(0, 0.03))))
                        rungs.append(np.stack([low, (low + high) / 2 + chance.normal(0, 0.9, 2), high]))
                    sheet.line(joined(rungs), 0.55, leaf.cake, begins + 2.4, 0.2, 0.2)
        spine = leaf.at(np.linspace(-leaf.stalk * 0.6, 0.99, 40))
        across = np.array([-sin(leaf.angle), cos(leaf.angle)]) * -leaf.lit
        sheet.line(joined([spine + across * 1.1]), (1.8, 1.3, 0.3), leaf.cake, begins + 2.3, 0.6)
        sheet.line(joined([spine - across * 1.2]), (0.8, 0.6, 0.2), leaf.cake, begins + 2.3, 0.45)


def note(sheet, place, away, number, begins):
    """A colour written down: the cake, and how strong it is in hundredths."""
    away = np.asarray(away) / hypot(*away)
    sheet.rule(place - away * 4, place + away * 4, begins, 0.6)
    x, y = place + away * 13
    sheet.write(number, x, y + 4, 6.6, begins + 0.1, "lead", "center")


def coded(cake, strength):
    return f"{cake + 1}{min(99, round(100 * strength / FULL)):02d}"


def number_leaf(sheet, leaf, begins, clear):
    """The light half, the half in shade and what is let in at the tip, each by its number, set where the sheet is ``clear``."""
    normal = np.array([-sin(leaf.angle), cos(leaf.angle)])
    light, shade = (0.30, 0.72) if leaf.dry else (0.61, 0.98)
    for turn, (along, side, cake, strength) in enumerate(((0.42, leaf.lit, leaf.cake, light), (0.5, -leaf.lit, leaf.cake, shade),
                                                          (0.84, leaf.lit, leaf.let_in, 0.4))):
        for nudge in 0, 0.08, -0.08, 0.16, -0.16, 0.24, -0.24, 0.32, -0.32:
            place = leaf.at(along + nudge, 1.0, side)
            if 0.1 < along + nudge < 0.97 and clear(*(place + normal * side * 13)):
                note(sheet, place, normal * side, coded(cake, strength * leaf.strength), begins + 0.35 * turn)
                break


def set_out(sheet, leaf, begins):
    """The leaf as the dividers take it: a straight line from foot to tip, and at every pair of veins how far each margin stands."""
    foot, tip = leaf.at(0), leaf.at(1)
    way = (tip - foot) / hypot(*(tip - foot))
    side_way = np.array([-way[1], way[0]])
    sheet.rule(foot - way * 14, tip + way * 14, begins)
    sheet.pencil(joined([leaf.at(np.linspace(-leaf.stalk, 1, 40))]), begins + 0.3, 0.4, 0.7)
    for index, station in enumerate(STATIONS):
        begun = begins + 0.7 + 0.16 * index
        middle = leaf.at(station)
        for side in 1, -1:
            reached = leaf.at(station, 1, side)
            sheet.rule(middle, middle + (reached - middle) * (1 + 7 / hypot(*(reached - middle))), begun, 0.4, 1.0)
            sheet.pencil(shapes.circle(radius=1.1, x=reached[0], y=reached[1]), begun + 0.1, 0.1, 0.9, 1.2)
        top = leaf.at(station, 1, -1) - side_way * 11
        broad = hypot(*(leaf.at(station, 1, 1) - leaf.at(station, 1, -1))) / MILLIMETRE
        sheet.write(f"{broad:.0f}", top[0], top[1] + 3, 6, begun + 0.1, "lead", "center")
    for side in 1, -1:
        sheet.pencil(joined([leaf.margin(side)]), begins + 2.2, 0.7, 0.7, 1.3, seed=side + 1)
        sheet.pencil(joined([leaf.vein(station, side) for station in STATIONS]), begins + 2.8, 0.2, 0.5, 1.1)
    below = side_way * (leaf.width + 17)
    sheet.rule(foot + below, tip + below, begins + 3.0)
    for end in foot, tip:
        sheet.rule(end + below * 0.93, end + below * 1.07, begins + 3.1)
    middle = (foot + tip) / 2 + below + side_way * 12
    sheet.write(f"{hypot(*(tip - foot)) / MILLIMETRE:.0f} mm", *middle, 6.6, begins + 3.2, "lead", "center")


@sketch(size=(WIDTH, HEIGHT), capture_at=MAKING + 2, pixel_ratio=2, duration=MAKING + STANDS + FADES)
def python_botanical_study():
    time = use_time()
    sheet = Sheet()
    wetted = 10.5
    sprig = [Leaf(*leaf, index=index, begins=wetted + 1.5 * index, dry=index % 3 == 1) for index, leaf in enumerate(LEAVES)]
    steps = [Leaf((654 + 104 * index, 694), 132, 35, -pi / 2 + 0.03, 0.03 * (-1) ** index, 0, 3, 1.0, 20 + index, wetted - 0.5)
             for index in range(4)]
    pattern = replace(sprig[4], base=(66, 200), angle=-0.04)

    chance, whole = np.random.default_rng(3), Path.rect(0, 0, WIDTH, HEIGHT)

    # The wood: the branch, a stalk to each leaf and one to each berry, as short straight limbs with a breadth at either end.
    limbs, girths, bands = [], [], []

    def grow(points, wide, begins, takes, young):
        points = np.asarray(points, float)
        bands.append(brush.ribbon(Path.polygon(points, closed=False), (2 * wide[0], 2 * wide[1])))
        for index, (start, end) in enumerate(zip(points, points[1:])):
            share, after = index / (len(points) - 1), (index + 1) / (len(points) - 1)
            limbs.append((*start, *end))
            girths.append((*(wide[0] + (wide[1] - wide[0]) * at for at in (share, after)), begins + takes * share,
                           young[0] + (young[1] - young[0]) * share))

    branch = np.array(shapes.curve(BRANCH).points(0.6))
    grow(branch, (5.0, 1.8), 22, 3, (0, 0.45))
    for leaf in sprig:
        foot = leaf.at(np.linspace(-leaf.stalk / (1 - leaf.stalk), 0.02, 5))
        grow(foot, (2.6, 1.2), leaf.begins + 0.4, 0.3, (0.3, 0.8))
        # In the crook over every stalk sits the bud of next year.
        up = (foot[1] - foot[0]) / hypot(*(foot[1] - foot[0])) + (0.75, -0.66)
        up /= hypot(*up)
        grow([foot[0] + up * at for at in (2, 5, 7.5, 10)], (2.7, 0.5), 23, 0.2, (0.2, 0.5))
    radii = [12 + index % 3 * 2.5 for index in range(len(BERRIES))]
    for (x, y), radius in zip(BERRIES, radii):
        start = np.array([896, 121])
        end = np.array([x, y - radius * 0.7]) if y > 125 else np.array([x - radius * 0.7, y])
        grow(shapes.curve([start, (start + end) / 2 + (7, -5), end]).points(0.4), (1.2, 0.9), 25, 0.5, (0.4, 0.7))
    wood = paths.union(*bands)
    fruit = [shapes.circle(radius=radius, x=x, y=y) for (x, y), radius in zip(BERRIES, radii)]

    # What stands in front hides what is behind it, from the pencil and from the dry brush.
    front = paths.union(wood, *fruit)
    seen = []
    for leaf in sprig:
        seen.append(paths.subtract(whole, front))
        front = paths.union(front, leaf.outline)

    set_out(sheet, pattern, 0.2)
    with sheet.drawn.layer(clip=paths.subtract(whole, *fruit)):
        sheet.pencil(wood, 2.6, 1.0, 0.7)
    middle = shapes.curve(BRANCH)
    for at in chance.uniform(0.02, 0.85, 70):                                # the bark breathes through small slits
        x, y, heading = middle.point_at_length(at * middle.length())
        off, long = chance.uniform(-3, 3) * (1 - 0.7 * at), chance.uniform(0.8, 2.2)
        x, y = x - sin(heading) * off, y + cos(heading) * off
        slit = Path.line(x - cos(heading) * long, y - sin(heading) * long, x + cos(heading) * long, y + sin(heading) * long)
        sheet.line(slit, (0.3, 0.9, 0.3), BISTRE, 28.5, 0.7)
    for index, ((x, y), radius) in enumerate(zip(BERRIES, radii)):           # what the flower left, turned a little from us
        with sheet.dried.layer(clip=paths.subtract(whole, *fruit[index + 1:])):
            star = shapes.star(5, inner_radius=0.35, radius=radius * 0.2, x=x + radius * 0.16 * (index % 3), y=y + radius * 0.58)
            sheet.dried.fill(((31 + 0.4 * index) / MAKING, BISTRE / 16, 0.6, 0.9))
            sheet.dried.path(star)
    for index, berry in enumerate(fruit):
        with sheet.drawn.layer(clip=paths.subtract(whole, *fruit[index + 1:])):
            sheet.pencil(berry, 3.4 + 0.1 * index, 0.2, 0.8, seed=index)
    taken = []

    def clear(x, y):
        """Whether a number can stand here, off the sprig and off every number before it."""
        free = (all(not front.contains(x + across, y + down) for across in (-10, 0, 10) for down in (-6, 0, 6))
                and all(abs(x - other) > 24 or abs(y - below) > 13 for other, below in taken))
        if free:
            taken.append((x, y))
        return free

    for index, (leaf, visible) in enumerate(zip(sprig, seen)):
        draw_leaf(sheet, leaf, visible, 3.8 + 0.4 * index)
        number_leaf(sheet, leaf, 7.6 + 0.2 * index, clear)
        finish_leaf(sheet, leaf, visible, leaf.begins + (0.8 if leaf.dry else 7.6))
    for index, (leaf, caption) in enumerate(zip(steps, ("lead", "wet", "wet again", "dry"))):
        draw_leaf(sheet, leaf, whole, 5.5 + 0.3 * index)
        sheet.write(caption, leaf.base[0], 712, 6.4, 34 + 0.3 * index, align="center")
    finish_leaf(sheet, steps[3], whole, wetted + 7.5)

    cut = (468, 140, 43, 26)
    for radius in cut[2], cut[2] * 0.9:
        sheet.pencil(shapes.circle(radius=radius, x=cut[0], y=cut[1]), 3.6, 0.4, 0.75)
    for turn in np.arange(5) / 5 * tau:
        with sheet.drawn.state():
            sheet.drawn.translate(*cut[:2])
            sheet.drawn.rotate(turn)
            sheet.pencil(shapes.ellipse(radius_x=cut[2] * 0.25, radius_y=cut[2] * 0.13, x=cut[2] * 0.42), 4.0 + 0.1 * turn, 0.1, 0.6)
    sheet.write("cut across, ×3", cut[0], cut[1] + 62, 6.4, 35, align="center")

    card = [(892, 262 + 29 * index, 104, 16) for index in range(len(CAKES))]
    for index, ((x, y, _, tall), (name, *_)) in enumerate(zip(card, CAKES)):
        sheet.write(str(index + 1), x - 14, y + tall - 3, 7.4, 9.4 + 0.1 * index, "lead")
        sheet.write(name, x + 112, y + tall - 5, 5.6, 35 + 0.2 * index, pace=0.03)

    sheet.write("164 is cake 1, 64 parts strong", card[0][0] - 14, card[-1][1] + 34, 5.6, 34.6, pace=0.03)
    sheet.write("leaf 5, by the dividers", 66, 316, 6.4, 34.4, pace=0.04)
    sheet.write("Field study / wet + dry", 58, 62, 13, 33, pace=0.07)
    sheet.write("Natural media / 10 leaves, 5 pigments", 1042, 746, 8.4, 36, align="right", pace=0.05)

    shown = sprig + steps[1:]
    kinds = [float(leaf.dry) for leaf in sprig] + [2.0, 3.0, 0.0]
    rows = dict(
        leaves=[(*leaf.base, leaf.length, leaf.width) for leaf in shown],
        forms=[(leaf.angle, leaf.bend, leaf.lean, leaf.stalk) for leaf in shown],
        paints=[(leaf.cake, leaf.let_in, leaf.begins, kind) for leaf, kind in zip(shown, kinds)],
        hands=[(leaf.strength, leaf.index, leaf.lit, float(leaf in sprig and not leaf.dry)) for leaf in shown],
        berries=[(x, y, radius, 26 + 0.4 * index) for index, ((x, y), radius) in enumerate(zip(BERRIES, radii))],
        limbs=limbs, girths=girths, swatches=card, spills=SPILLS, holes=HOLES,
        cakes=[(*(-log(part) for part in color), coarse) for _, color, coarse in CAKES],
    )

    def page(now):
        return shader(WASH, sheet.drawn, sheet.dried, now=now, making=MAKING, size=(WIDTH, HEIGHT), margin=9,
                      drying=2.6, mixing=9.0, full=FULL, stones=5, cut=cut, butt=(145.6, 717.4, 0.95, -0.31), sky=(0.13, 0.08, 0.05),
                      paper="#f3ecdb", board="#8b8274", lead=(1.25, 1.22, 1.12), ink=(1.5, 1.9, 2.5), **rows)

    def show(pen):
        now = time() % (MAKING + STANDS + FADES)
        pen.image(page(min(now, MAKING + 1)), 0, 0, WIDTH, HEIGHT)
        fading = (now - MAKING - STANDS) / FADES
        if fading > 0:
            with pen.layer(opacity=fading):
                pen.image(page(0).keyed("bare"), 0, 0, WIDTH, HEIGHT)

    return canvas(show, width=WIDTH, height=HEIGHT)
