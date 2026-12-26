"""The Great Pavement at Westminster, laid in cut stone, glass and brass while you watch, with a ledger slab beside it.

Courses of grey Purbeck, two rails with a strip of small stones let in between
them, are the only line there is. One band of it loops five roundels and passes
over and under itself between them, a quincunx, inside a square turned on its
point. The square is a band as well: half way along each side it leaves the
straight, goes round a great roundel and comes back over its own end. A frame of
brass letters holds that, and a border runs twenty roundels more round the
whole, five to a corner, held by bands of their own, with a panel between: three
are cut small from edge to edge in a margin of pale giallo, and one is white
marble with discs and squares let in and a band looped about them. A strip is
cut to another pattern each time its band comes out from under. Every piece is
an outline of its own, cut to fit its field, with a joint of lime round it, and
three of the fields have been broken and laid again with what stones there were.

It goes down in an order that such a floor could be laid in. The lines are
struck on the bare mortar with cord and compass. The Purbeck is set round them,
then the roundels from the middle outward, the small stones likewise, the strips
along their bands, and the brass letters one at a time: the date and the makers
round the frame, the age of the world round the four roundels, a quarter of it
to each, and round the onyx what the floor claims to be. Last it is rubbed down
and polished, and then it is walked on, and loses a stone here and there, more
of them near the middle, whose beds are mostly filled with grey mortar. From
then on the light of a window goes over it every eight seconds, and each stone,
set a hair out of true, breaks it its own way.

The ledger shows the same lines with what each comes to, a piece of every quarry
with how many the floor took of it and how many are gone, and the sum its
letters hold. The plan, the stones and the words are those of the floor of 1268;
its measures are read from photographs of it, but for the length of its side.
The order of the work, which tiling fills which field, how each of the border's
roundels is cut, where the verses divide between the four roundels and the
letters themselves, which are constructed here, are the sketch's own. Beside
this file, `pavement.json` holds the names and sources of the quarries, the
tones of the glass and of what is written, and the words.

EDIT THESE FIRST
  cosmati/pavement.json: the brass letters in `inscription`, the names of the stones in `quarries`.
  BANDS, BORDER_BANDS: how the strips are cut, one after another along a band.
  QUADRANTS, CORNERS, PANELS, SPANDRELS: the tiling of every field, its size and its stones.
  MENDED: which fields were laid again, and how much of each.
  ORBITING, GREAT, ROUNDELS: how the roundels round the middle, in the corners and in the border are cut.
  RAIL, STRIP: how wide the Purbeck of a band is, and the small stones between.
  LAYING: when each part of the floor goes down, in seconds.
  WORN: how many of a hundred small stones are gone, far from the middle and close to it.
  JOINT, BY_EYE, TILT, EVENNESS: how wide the lime is, how far a small stone is off its shape, how far one lies out of
    true and how alike two of one quarry are.
  LIGHT_EVERY, THROW: how long the light takes to cross, and how far aside a leaning stone sends it.
"""

import json
from functools import cache
from math import acos, ceil, cos, degrees, hypot, pi, sin, sqrt, tau
from pathlib import Path as File

import numpy as np

from sigil import Graphics, Path, brush, motion, paths, shapes, sketch
from sigil.compositor import shader
from sigil.text import layout

WORDS = json.loads((File(__file__).with_suffix("") / "pavement.json").read_text(encoding="utf-8"))
QUARRIES, INK = WORDS["quarries"], WORDS["ink"]
BOOK = "'Plantagenet Cherokee', Palatino, serif"

WIDTH, HEIGHT, MARGIN = 1240, 800, 40
# The setting-out, in units from the pavement's corner.
SIDE, MIDDLE = 720, 360
KERB, BORDER, FRAME = 5, 108, 17  # the edge, how far in the border ends, and the frame of letters inside it
HALF = MIDDLE - BORDER - FRAME  # half the square that the frame holds
RAIL, STRIP, BORDER_RAIL, BORDER_STRIP = 11.5, 10.5, 8, 8.5  # the Purbeck beside a band, and its small stones
LANE, PITCH, BORDER_LOOP = (KERB + BORDER) / 2, 78, 37  # the line the border's roundels stand on, how far apart, a loop
PANEL = 190
ONYX, LOOP = 29, 70  # the roundel in the middle, and the band's loop round it
ORBIT, SATELLITE_LOOP = 115.5, 39
VERSE = 4.6  # how much of a turn about each of the four its words take
# A great roundel touches the frame on two sides, and its loop runs into the band of the turned square.
GREAT_LOOP = ((HALF - RAIL - STRIP / 2) * 2 ** 0.5 - HALF / 2 ** 0.5 + RAIL + STRIP / 2) / (2 ** 0.5 + 1)
NEAR = BORDER + FRAME + GREAT_LOOP + RAIL + STRIP / 2

JOINT, BY_EYE, TILT, EVENNESS = 0.5, 0.1, 0.13, 0.8
WORN = 0.6, 3.0
THROW = 260  # how far aside, in units, a stone that leans as far as one can throws the light
LAYING = dict(struck=(0, 1.0), slabs=(0.75, 1.9), roundels=(1.3, 2.6), fields=(1.9, 3.3), band=(2.5, 4.2),
              letters=(3.7, 5.3), rubbed=(4.7, 5.8), worn=(5.6, 5.95))
LIGHT_EVERY, LIGHT_FROM = 8, 2.4
CLOCK = 6.4  # what a setting-time of 1 stands for, in seconds
# Two of these are giallo too: from where its bed was broken and healed, and from where it is nearly white.
STONES = [*QUARRIES, "touch", "brass", "breccia", "cream"]
TONES = {**{name: (told["hi"], told["lo"]) for name, told in QUARRIES.items() if "hi" in told},
         "touch": ("#33312c", "#1c1b18"), "brass": ("#dcc07a", "#8f7338")}
ODD = ["porphyry", "purbeck", "marble", "breccia", "serpentine", "giallo"]  # what a mender had by him
OCHRE, LIME, SUN, JOINTS = "#8e3b22", "#ddd3bb", "#ffeccb", "#7f7566"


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
// A bed that broke and healed: a number for the fragment a point is in, and how far it is from the next one.
fn flake(p: vec2<f32>) -> vec2<f32> {
    let cell = floor(p);
    var nearest = vec2<f32>(9.0);
    var kept = 0.0;
    for (var beside = 0; beside < 9; beside++) {
        let there = cell + vec2<f32>(f32(beside % 3) - 1.0, f32(beside / 3) - 1.0);
        let away = distance(p, there + vec2<f32>(chance(there + 11.0), chance(there + 23.0)));
        if away < nearest.x {
            nearest = vec2<f32>(away, nearest.x);
            kept = chance(there + 5.0);
        } else if away < nearest.y { nearest.y = away; }
    }
    return vec2<f32>(kept, nearest.y - nearest.x);
}
// Long crystals grown across one another, three to a star.
fn star(p: vec2<f32>, size: f32, share: f32) -> f32 {
    let cell = floor(p / size);
    if chance(cell) > share { return 0.0; }
    let aside = vec2<f32>(chance(cell + 17.0), chance(cell + 31.0)) - 0.5;
    let from_middle = p - (cell + 0.5 + aside * 0.7) * size;
    var covered = 0.0;
    for (var lath = 0.0; lath < 3.0; lath += 1.0) {
        let lying = turned(from_middle, 6.28 * chance(cell + 3.0) + lath * (0.8 + 0.5 * chance(cell + 5.0)));
        let long = size * (0.12 + 0.30 * chance(cell + 7.0 + lath));
        let away = max(abs(lying.x + long * 0.3) - long, abs(lying.y) - 0.26);
        covered = max(covered, (1.0 - smoothstep(-0.15, 0.25, away)) * (0.55 + 0.45 * chance(cell + 41.0 + lath)));
    }
    return covered;
}
// Pond snails cut through, packed edge to edge: a pale rim, 1, round a darker heart, below 0.
fn snail(p: vec2<f32>, size: f32, share: f32) -> f32 {
    let cell = floor(p / size);
    if chance(cell) > share { return 0.0; }
    let aside = vec2<f32>(chance(cell + 17.0), chance(cell + 31.0)) - 0.5;
    let wide = size * (0.26 + 0.20 * chance(cell + 7.0));
    let from_middle = turned(p - (cell + 0.5 + aside * 0.35) * size, chance(cell + 3.0) * 6.28);
    let far = length(from_middle * vec2<f32>(1.0, 1.0 + 0.5 * chance(cell + 5.0))) / wide;
    return smoothstep(0.5, 0.72, far) * (1.0 - smoothstep(0.86, 1.08, far)) - 0.8 * (1.0 - smoothstep(0.25, 0.6, far));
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
    // How pale the block is that it was sawn from, and how much paler or darker it runs.
    let block = 0.7 * piece.g + 0.3 * cloud(q * 0.2);
    if kind == 0 {  // porphyry: a paste of dried purple, its crystals too small to tell apart from where one stands
        color = mix(vec3<f32>(0.265, 0.125, 0.160), vec3<f32>(0.365, 0.180, 0.200), block);
        color = mix(color, vec3<f32>(0.62, 0.48, 0.48), 0.42 * crystal(q, 0.85, 0.40, 1.5).x);
        color *= 1.0 - 0.35 * crystal(q + 90.0, 1.1, 0.25, 1.2).x;
        polish = 1.0;
    } else if kind == 1 {  // green porphyry: long pale crystals that lie across one another
        color = mix(vec3<f32>(0.098, 0.152, 0.128), vec3<f32>(0.178, 0.245, 0.202), block);
        let laths = max(star(q, 3.3, 0.30), star(q + 31.7, 4.6, 0.22));
        color = mix(color, vec3<f32>(0.42, 0.50, 0.40), laths * 0.45);
        polish = 1.0;
    } else if kind == 2 {  // giallo antico: straw to cream, a vein of redder earth now and then
        color = mix(vec3<f32>(0.720, 0.590, 0.420), vec3<f32>(0.875, 0.775, 0.610), 0.95 * block);
        color = mix(color, vec3<f32>(0.62, 0.38, 0.24), 0.30 * vein(q * 0.05, 12.0));
        polish = 0.75;
    } else if kind == 3 {  // white marble, gone the colour of old ivory: sugar-grained, a grey vein now and then
        color = mix(vec3<f32>(0.720, 0.690, 0.630), vec3<f32>(0.890, 0.855, 0.775), block);
        color = mix(color, vec3<f32>(0.50, 0.51, 0.52), 0.42 * vein(q * vec2<f32>(0.03, 0.075), 8.0));
        color *= mix(vec3<f32>(1.0), vec3<f32>(0.86, 0.79, 0.67), 0.8 * smoothstep(0.40, 0.75, cloud(p * 0.045 + 13.0)));
        polish = 0.6;
    } else if kind == 4 {  // onyx: beds of cream, flesh and smoke, each let down on the ragged edge of the last
        let lying = turned(p - params.hollow, 0.35);
        let ragged = 6.0 * abs(2.0 * noise(p * 0.085) - 1.0) + 2.6 * abs(2.0 * noise(p * 0.30 + 9.0) - 1.0)
                     + 1.2 * noise(p * 0.9);
        let bed = (lying.y + ragged + 26.0 * (cloud(p * 0.031 + 5.0) - 0.5)) * 0.105 + 8.35;
        let which = floor(bed);
        let within = bed - which;
        let kind_of = chance(vec2<f32>(which, 8.0));
        let cream = vec3<f32>(0.870, 0.760, 0.610);
        color = mix(cream, vec3<f32>(0.795, 0.590, 0.490), smoothstep(0.30, 0.60, kind_of));
        color = mix(color, vec3<f32>(0.640, 0.590, 0.570), smoothstep(0.75, 0.85, kind_of));
        color = mix(color, cream, 0.30 * smoothstep(0.35, 0.65, within + 0.4 * noise(p * 0.3)));
        color *= 0.985 + 0.03 * sin(bed * 31.0 + 5.0 * noise(p * 0.14));
        let rusty = 1.0 - smoothstep(0.0, 0.10 + 0.35 * noise(p * 0.12 + 3.0), within);
        color = mix(color, vec3<f32>(0.500, 0.235, 0.190), (0.25 + 0.6 * noise(p * 0.10 + 60.0)) * rusty);
        // Where the water stood in a hollow it left knots of red.
        let knot = smoothstep(0.60, 0.68, cloud(p * 0.062 + 21.0)) * step(which, 7.5);
        color = mix(color, mix(vec3<f32>(0.700, 0.390, 0.330), vec3<f32>(0.800, 0.540, 0.450), noise(p * 0.55)), knot);
        color *= 0.93 + 0.16 * cloud(p * 0.2);
        polish = 0.95;
    } else if kind == 5 {  // Purbeck marble: no marble but a limestone packed with pond snails, of brown beds and blue
        let bed = chance(vec2<f32>(piece.g * 97.0, 4.0));
        // The snails lie as they were swept together: one slab is full of them, the next has a drift, many have none.
        let drift = smoothstep(0.42, 0.72, cloud(q * 0.055 + 3.0) + 0.55 * (chance(vec2<f32>(piece.g * 43.0, 6.0)) - 0.5));
        let trodden = smoothstep(0.55, 0.95, chance(vec2<f32>(piece.g * 71.0, 2.0)));
        color = mix(vec3<f32>(0.375, 0.342, 0.302), vec3<f32>(0.385, 0.375, 0.362), smoothstep(0.05, 0.6, bed));
        color = mix(color, vec3<f32>(0.440, 0.340, 0.260), 0.55 * smoothstep(0.93, 0.97, bed));
        color = mix(color, vec3<f32>(0.470, 0.455, 0.425), 0.45 * trodden);
        color *= 0.90 + 0.20 * chance(vec2<f32>(piece.g * 61.0, 9.0)) + 0.34 * (cloud(q * 0.09) - 0.5);
        var shells = snail(q, 2.9, 0.55 * drift);
        let beside = snail(q + 91.3, 1.8, 0.7 * drift);
        if abs(beside) > abs(shells) { shells = beside; }
        color *= 1.0 + (0.17 - 0.09 * trodden) * shells;
        // Where a shell fell out, or a chair was dragged, it is scarred.
        let pit = smoothstep(0.80, 0.90, noise(q * 0.42 + 17.0)) * (0.5 + 0.5 * noise(q * 1.9));
        color *= 1.0 - 0.28 * pit - 0.16 * crystal(q * 0.5 + 53.0, 9.0, 0.10, 14.0).x;
        color *= 1.0 + 0.10 * (noise(q * 1.7) - 0.5);
        polish = 0.34;
    } else if kind == 11 {  // giallo that broke in its bed: flakes of cream and flesh in a red paste
        let large = flake(q * 0.21 + 0.8 * noise(q * 0.35));
        let little = flake(q * 0.85 + 40.0 + 0.6 * noise(q * 0.9));
        let piece_of = select(large, little, large.x > 0.45);
        let paste = vec3<f32>(0.690, 0.475, 0.385);
        let fleshy = chance(vec2<f32>(piece_of.x * 91.0, 2.0));
        color = mix(vec3<f32>(0.850, 0.715, 0.545), vec3<f32>(0.745, 0.565, 0.450), fleshy);
        color = mix(paste, color, 0.35 + 0.55 * smoothstep(0.0, 0.3, piece_of.y));
        color = mix(color, paste, 0.5 * smoothstep(0.5, 0.75, cloud(q * 0.11)));
        color = mix(color, vec3<f32>(0.90, 0.82, 0.69), 0.45 * vein(q * 0.07, 14.0));
        polish = 0.85;
    } else if kind == 12 {  // giallo nearly white: clouded with ochre, stained and cracked where it was trodden
        color = mix(vec3<f32>(0.800, 0.690, 0.500), vec3<f32>(0.900, 0.830, 0.680), smoothstep(0.25, 0.75, cloud(q * 0.05)));
        color = mix(color, vec3<f32>(0.770, 0.560, 0.330), 0.55 * smoothstep(0.52, 0.80, cloud(q * 0.085 + 30.0)));
        color *= 0.90 + 0.16 * piece.g + 0.10 * (noise(q * 0.9) - 0.5);
        color = mix(color, vec3<f32>(0.50, 0.40, 0.29), 0.5 * vein(q * 0.030 + 11.0, 40.0));
        polish = 0.7;
    } else if kind < 9 {  // glass: opaque, poured on a slab, with a stream in it and the pits of its bubbles
        let hue = light / max(light.r, max(light.g, light.b));
        color = mix(dark, light, 0.35 + 0.8 * noise(q * vec2<f32>(0.07, 0.6))) * mix(vec3<f32>(1.0), hue, 0.3) * 1.02;
        color *= 1.0 + 0.35 * crystal(q, 1.9, 0.12, 1.0).x;
        polish = 0.92;
    } else if kind == 9 {  // black Tournai limestone: a few white fossils, a hair of calcite
        color = mix(dark, light, 0.2 + 0.9 * cloud(q * 0.02));
        // The joints of sea lilies lie where the current left them, a handful here and there; none was let under words.
        let bank = floor(q / 74.0);
        let middle = (bank + 0.3 + 0.4 * vec2<f32>(chance(bank + 2.0), chance(bank + 8.0))) * 74.0;
        let near = step(chance(bank), 0.4) * (1.0 - smoothstep(5.0, 17.0, distance(q, middle)));
        let joint = snail(q, 3.4, near * 0.8);
        let unwritten = any(p < params.written.xy) || any(p > params.written.zw);
        if unwritten { color = mix(color, vec3<f32>(0.40, 0.39, 0.36), 0.75 * max(joint, 0.0)); }
        polish = 0.5;
    } else {  // brass: cast, filed one way and rubbed
        color = mix(dark, light, 0.45 + 0.5 * noise(q * vec2<f32>(0.12, 1.7)));
        polish = 1.0;
    }
    color *= params.evenness + (1.0 - params.evenness) * 2.0 * min(piece.b, 0.6);
    // One that the floor is to lose is known by a polish of nothing.
    if piece.b > 0.99 { polish = 0.0; }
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
    color = mix(color, params.lime.rgb * (0.80 + 0.35 * cloud(p * 0.4)), floated);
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
        let deep = pow(max(mix(vec3<f32>(grey), stone.rgb, 1.06), vec3<f32>(0.0)), vec3<f32>(1.10)) * 1.10;
        var laid = mix(dusty, deep, rubbed) * (1.0 + 0.22 * dot(lean, vec2<f32>(-0.6, -0.8)));

        // The window over the floor, thrown long by a low light. The floor has settled a little, and no two stones lie
        // alike.
        let crossed = fract((time - params.light_from) / params.light_every);
        let settled = vec2<f32>(cloud(p * 0.007), cloud(p * 0.007 + 40.0)) - 0.5;
        var thrown = p - vec2<f32>(-190.0 + 1620.0 * crossed, 400.0) + lean * params.aside + settled * 70.0;
        thrown = turned(thrown, 0.24) / vec2<f32>(86.0, 128.0);
        let up = smoothstep(params.light_from - 0.6, params.light_from + 0.6, time);
        let shone = window(thrown, mix(0.30, 0.018, stone.a)) * up;
        let glow = exp(-dot(thrown, thrown * vec2<f32>(0.32, 0.055)));
        let gloss = stone.a * mix(0.25, 1.0, rubbed);
        let tint = mix(vec3<f32>(1.0), params.sun.rgb, glow);
        let gain = (1.0 + glow * 0.24) * (1.0 + 0.75 * shone * (0.45 + 0.55 * gloss)) * tint;
        laid = laid * gain / (1.0 + laid * max(gain - 1.0, vec3<f32>(0.0)) * 0.8);
        laid += (1.0 - laid) * params.sun.rgb * shone * 0.10 * gloss * gloss;
        color = mix(color, laid, smoothstep(0.1, 1.0, lies.a));
        // Where a stone is gone its bed was mostly filled with grey mortar, level with the floor and trodden smooth. A few
        // stand open, a stone's depth down, dark under the edge that is toward the light.
        if stone.a < 0.02 && time > mix(params.worn.x, params.worn.y, chance(lies.rg / lies.a)) {
            let edge = vec2<f32>(1.5, 1.9) * frame.pixel_ratio / frame.resolution;
            let under = max(step(0.02, sample(input0, uv - edge).a), step(0.02, sample(input0, uv - edge * 0.5).a));
            let sand = (0.8 + 0.4 * cloud(p * 0.5)) * (0.9 + 0.3 * chance(floor(p * 1.6)));
            let filled = step(chance(lies.gr / lies.a + 3.0), 0.8);
            let bed = mix(vec3<f32>(0.62, 0.585, 0.51), vec3<f32>(0.445, 0.430, 0.395), filled) * sand;
            color = bed * (1.0 - 0.6 * under * (1.0 - filled)) * (0.85 + 0.3 * glow);
        }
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


def covered(region, places):
    """Which of several places a region holds: about which of them its outline winds."""
    edges = []
    for part in region.subpaths():
        outline = np.array(part.points())
        edges.append(np.stack([outline, np.roll(outline, -1, 0)], 1))
    edges, places = np.concatenate(edges), np.asarray(places)
    # Only an edge some place lies level with can wind about any.
    level = (edges[:, :, 1].max(1) > places[:, 1].min()) & (edges[:, :, 1].min(1) <= places[:, 1].max())
    (x, y), (end_x, end_y) = edges[level].transpose(1, 2, 0)
    across, down = places[:, :, None].transpose(1, 0, 2)
    rises, falls = (y <= down) & (end_y > down), (end_y <= down) & (y > down)
    side = (end_x - x) * (down - y) - (across - x) * (end_y - y)
    return ((rises & (side > 0)).sum(1) - (falls & (side < 0)).sum(1)) != 0


def trimmed(pieces, region, inside=True, least=0.6):
    """The pieces, all of as many corners, cut to what a region covers, or to what it leaves, with the splinters thrown
    away."""
    if not len(pieces):
        return []
    pieces = np.asarray(pieces, float)
    around = np.concatenate([pieces, (pieces + np.roll(pieces, 1, 1)) / 2], 1)  # the corners, and the sides' middles
    held = covered(region, around.reshape(-1, 2)).reshape(around.shape[:2])
    whole, crossed = list(pieces[(held == inside).all(1)]), pieces[held.any(1) & ~held.all(1)]
    if len(crossed):
        cut = (paths.intersect if inside else paths.subtract)(Path.polygons(list(crossed)), region)
        whole += [np.array(piece.points()) for piece in cut.subpaths() if abs(piece.area()) > least]
    return whole


def turned(corners, angle):
    return np.asarray(corners) @ [[cos(angle), sin(angle)], [-sin(angle), cos(angle)]]


def frame(corners, width, length=38):
    """A course of slabs along the inside of a straight-sided field, mitred at its corners and cut to lengths."""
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
    """A line that pieces are laid along: a place on it is how far along, and how far across to its left."""

    def __init__(self, points, closed=True):
        self.points, self.closed = np.asarray(points, float), closed
        run = np.vstack([self.points, self.points[:1]]) if closed else self.points
        steps = np.diff(run, axis=0)
        self.reached = np.concatenate([[0], np.cumsum(np.hypot(*steps.T))])
        self.length, self.run = self.reached[-1], run
        steps = steps / np.hypot(*steps.T)[:, None]
        before = np.vstack([steps[-1:] if closed else steps[:1], steps])
        self.ways = before + np.vstack([steps, steps[:1] if closed else steps[-1:]])
        self.path = Path.polygon(self.points, closed=closed)

    @classmethod
    def ring(cls, x, y, radius):
        angles = np.arange(240) * tau / 240 - pi / 2
        return cls(np.column_stack([x + radius * np.cos(angles), y + radius * np.sin(angles)]))

    def at(self, along, across):
        along, across = np.broadcast_arrays(np.asarray(along, float), across)
        if self.closed:
            along = along % self.length
        place = [np.interp(along, self.reached, self.run[:, axis]) for axis in (0, 1)]
        way = [np.interp(along, self.reached, self.ways[:, axis]) for axis in (0, 1)]
        size = np.hypot(*way)
        return np.stack([place[0] + across * way[1] / size, place[1] - across * way[0] / size], -1)

    def lengths(self, low, high, length, samples=6, first=0.0):
        """A strip of the band, between two distances across it, in equal lengths that bend with the line; and how far
        along each begins."""
        parts = max(1, round(self.length / length))
        starts = np.arange(parts)[:, None] * self.length / parts + (first if self.closed else 0)
        along = starts + np.linspace(JOINT / 2, self.length / parts - JOINT / 2, samples)
        return np.concatenate([self.at(along, low), self.at(along[:, ::-1], high)], 1), starts[:, 0]

    def inlaid(self, pattern, wide, middle=0.0, start=0.0, stop=None):
        """A strip of small stones from one place on the line to another: for each piece of the pattern its stone, that
        piece all along, and how far along each stands."""
        length, pieces = pattern
        stop = self.length if stop is None else stop
        parts = max(1, round((stop - start) / (length * wide)))
        step = (stop - start) / parts
        starts = start + np.arange(parts)[:, None] * step
        for corners, stone in pieces:
            corners = shrunk(np.multiply(corners, (step / length, wide)))
            yield stone, self.at(starts + corners[:, 0], middle + corners[:, 1]), starts[:, 0] + corners[:, 0].mean()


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


# Ways to cut a triangle, a leaf and what leaves leave, which the tilings and the bands below are made of.


def quartered_triangle(corners, ground, middle):
    """A triangle with one a quarter its size set in its middle, the other way up."""
    corners = np.asarray(corners, float)
    halves = (corners + np.roll(corners, -1, 0)) / 2
    return [(halves, middle), *(([corners[at], halves[at], halves[at - 1]], ground) for at in range(3))]


def bowed(start, end, depth, count=5):
    """The places from one corner to another along an arc that stands off the straight way by a depth."""
    start, end = np.asarray(start, float), np.asarray(end, float)
    share = np.linspace(0, 1, count)[:, None]
    aside = np.array([(end - start)[1], -(end - start)[0]]) / hypot(*(end - start))
    return start + (end - start) * share + aside * depth * 4 * share * (1 - share)


def leaf(start, end, depth):
    return np.concatenate([bowed(start, end, depth)[:-1], bowed(end, start, depth)[:-1]])


def between_leaves(corners, depth, ground, middle, inner=0.5):
    """What the leaves along the sides of a field leave of it: a stone in the middle, the rest cut from tip to tip."""
    corners = np.asarray(corners, float)
    count, center = len(corners), corners.mean(0)
    halves = [bowed(corners[at], corners[(at + 1) % count], -depth, 3)[1] for at in range(count)]
    stone = [center + (half - center) * inner * 1.3 for half in halves]
    sides = [bowed(corners[at], corners[(at + 1) % count], -depth, 5) for at in range(count)]
    return [(stone, middle), *(([*sides[at - 1][2:], *sides[at][1:3], stone[at], stone[at - 1]], ground)
                               for at in range(count))]


# Bands: how the strip between two rails is cut. A pattern is how long it is before it repeats, and what stands in that,
# in shares of the width of the strip, which lies from -0.5 to 0.5.


def on_points(first, second, ground, small=None):
    """Squares on their points, two stones by turns, a triangle in every gap, quartered where the strip has room."""
    pieces = []
    for turn, stone in enumerate((first, second)):
        pieces.append(([(turn, 0), (turn + 0.5, -0.5), (turn + 1, 0), (turn + 0.5, 0.5)], stone))
        for edge in (-0.5, 0.5):
            gap = [(turn + 0.5, edge), (turn + 1.5, edge), (turn + 1, 0)]
            pieces += quartered_triangle(gap, ground, small) if small else [(gap, ground)]
    return 2, pieces


def netted(first, second, ground):
    """Two rows of squares on their points, half the width each, small triangles along both edges."""
    pieces = []
    for turn in range(4):
        x = turn / 2
        pieces.append(([(x, -0.25), (x + 0.25, -0.5), (x + 0.5, -0.25), (x + 0.25, 0)], (first, second)[turn % 2]))
        pieces.append(([(x, 0.25), (x + 0.25, 0), (x + 0.5, 0.25), (x + 0.25, 0.5)], (second, first)[turn % 2]))
        pieces.append(([(x + 0.5, -0.25), (x + 0.75, 0), (x + 0.5, 0.25), (x + 0.25, 0)], ground))
        pieces += [([(x + 0.25, edge), (x + 0.75, edge), (x + 0.5, edge / 2)], ground) for edge in (-0.5, 0.5)]
    return 2, pieces


def toothed(first, second, ground, small=None):
    """Triangles as high as the strip, two stones by turns, and others upside down between them, whole or quartered."""
    side = 2 / sqrt(3)
    pieces = []
    for turn, stone in enumerate((first, second)):
        x = turn * side
        pieces.append(([(x, 0.5), (x + side / 2, -0.5), (x + side, 0.5)], stone))
        gap = [(x + side / 2, -0.5), (x + 1.5 * side, -0.5), (x + side, 0.5)]
        pieces += quartered_triangle(gap, ground, small) if small else [(gap, ground)]
    return 2 * side, pieces


def leaved(first, second, ground, small):
    """Leaves four to a flower, corner to corner across the strip, two stones by turns."""
    pieces = []
    for turn, stone in enumerate((first, second)):
        middle = (turn + 0.5, 0)
        pieces += [(leaf(middle, (turn + x, y), 0.13), stone) for x in (0, 1) for y in (-0.5, 0.5)]
        pieces += between_leaves([middle, (turn + 1, -0.5), (turn + 1.5, 0), (turn + 1, 0.5)], 0.13, ground, small)
        for edge in (-0.5, 0.5):
            inward = -0.26 * edge
            sides = *bowed((turn, edge), middle, inward), *bowed(middle, (turn + 1, edge), inward)[1:]
            pieces.append((sides, ground))
    return 2, pieces


def in_rows(first, second, plain, ground):
    """Three rows of small squares, whole ones by turns with squares cut corner to corner."""
    third, pieces = 1 / 3, []
    for column in range(4):
        for row in range(3):
            x, y = column * third, row * third - 0.5
            corners = [(x, y), (x + third, y), (x + third, y + third), (x, y + third)]
            if (column + row) % 2:
                pieces.append((corners, plain if row == 1 else (first, second)[column // 2 % 2]))
            else:
                middle = (x + third / 2, y + third / 2)
                small = (second, first)[row % 2]
                pieces += [([corners[at], corners[(at + 1) % 4], middle], ground if at % 2 else small)
                           for at in range(4)]
    return 4 * third, pieces


def ruled(first, second, ground, wide=0.62):
    """Small upright lozenges on a ground of triangles."""
    pieces = []
    for turn, stone in enumerate((first, second)):
        x = turn * wide
        pieces.append(([(x + wide / 2, -0.5), (x + wide, 0), (x + wide / 2, 0.5), (x, 0)], stone))
        pieces += [([(x + wide / 2, edge), (x + 1.5 * wide, edge), (x + wide, 0)], ground) for edge in (-0.5, 0.5)]
    return 2 * wide, pieces


def coursed(first, second):
    """Squares side by side, two stones by turns."""
    return 2, [([(turn, -0.5), (turn + 1, -0.5), (turn + 1, 0.5), (turn, 0.5)], stone)
               for turn, stone in enumerate((first, second))]


# Those of the great band and of the turned square, and those of the border's, which are too narrow to be cut so small.
BANDS = [on_points("serpentine", "porphyry", "giallo", "serpentine"), leaved("serpentine", "porphyry", "giallo", "red"),
         in_rows("porphyry", "serpentine", "giallo", "marble"), toothed("porphyry", "serpentine", "giallo", "porphyry"),
         netted("serpentine", "porphyry", "marble"), on_points("porphyry", "giallo", "marble", "serpentine"),
         toothed("serpentine", "serpentine", "marble", "porphyry"),
         in_rows("serpentine", "serpentine", "porphyry", "giallo")]
BORDER_BANDS = [on_points("serpentine", "porphyry", "giallo"), netted("porphyry", "serpentine", "marble"),
                leaved("serpentine", "porphyry", "giallo", "giallo"), toothed("porphyry", "serpentine", "giallo"),
                ruled("porphyry", "serpentine", "marble", 0.7), netted("serpentine", "serpentine", "giallo"),
                on_points("porphyry", "porphyry", "giallo"), toothed("serpentine", "serpentine", "marble")]


# Tilings: the two steps one is repeated by, and what stands at every step, each piece with its stone.


def tile(steps, *pieces):
    return np.array(steps, float), [(shrunk(corners), stone) for corners, stone in pieces]


def triangle(x, y, side, up=True):
    rise = side * 0.75 ** 0.5
    if up:
        return [(x, y + rise), (x + side / 2, y), (x + side, y + rise)]
    return [(x, y), (x + side, y), (x + side / 2, y + rise)]


def hexagon(x, y, side, start=0.0):
    angles = start + np.arange(6) * tau / 6
    return np.column_stack([x + side * np.cos(angles), y + side * np.sin(angles)])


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
    rim = hexagon(0, 0, side)
    cut = [([(0, 0), rim[turn], rim[(turn + 1) % 6]], second if turn % 2 else first) for turn in range(6)]
    between = [(np.add(triangle(0, 0, side, up=up), shift), ground)
               for up, shift in ((True, (side / 2, 0)), (False, (side / 2, -rise)))]
    return tile([(2 * side, 0), (side, 2 * rise)], *cut, *between)


def lozenged(side, *stones):
    """Hexagons cut into three lozenges, a stone for each way they lie."""
    corner = hexagon(0, 0, side, pi / 6)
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


def circles(side, leaves, ground, small):
    """Circles that run through one another, which leaves a leaf along every side of a square and a stone in it."""
    pieces = []
    for column, line in (0, 0), (1, 0), (0, 1), (1, 1):
        x, y = column * side, line * side
        pieces += [(leaf((x, y), (x + side, y), side * 0.16), leaves),
                   (leaf((x, y), (x, y + side), side * 0.16), leaves)]
        pieces += between_leaves([(x, y), (x + side, y), (x + side, y + side), (x, y + side)], side * 0.16, ground,
                                 small[(column + line) % 2])
    return tile([(2 * side, 0), (0, 2 * side)], *pieces)


def flowers(side, along, across, ground, small):
    """Leaves six to a flower, on every side of equal triangles, with a small stone in each of these."""
    rise = side * 0.75 ** 0.5
    pieces = [(leaf((0, rise), (side, rise), side * 0.13), along),
              (leaf((0, rise), (side / 2, 0), side * 0.13), across),
              (leaf((side / 2, 0), (side, rise), side * 0.13), across)]
    for up, stone in zip((True, False), small):
        corners = triangle(0 if up else side / 2, 0, side, up)
        pieces += between_leaves(corners, side * 0.13, ground, stone)
    return tile([(side, 0), (side / 2, rise)], *pieces)


def barred(side, bars, ground, small):
    """Bars along every side of equal triangles, three stones for their three ways, and a quartered triangle in each."""
    rise, half = side * 0.75 ** 0.5, side * 0.075
    ends = [(0, rise), (side / 2, 0), (side, rise)]
    pieces = [(hexagon(0, rise, half * 2, 0), "marble")]
    for (start, end), stone in zip(((ends[0], ends[2]), (ends[0], ends[1]), (ends[1], ends[2])), bars):
        start, end = np.array(start), np.array(end)
        way = (end - start) / side
        out = np.array((-way[1], way[0])) * half
        start, end = start + way * half * 1.75, end - way * half * 1.75
        pieces.append(([start + out, end + out, end - out, start - out], stone))
    for up in (True, False):
        corners = np.array(triangle(0 if up else side / 2, 0, side, up))
        middle = corners.mean(0)
        pieces += quartered_triangle(middle + (corners - middle) * (1 - half * 2 * sqrt(3) / side), ground, small)
    return tile([(side, 0), (side / 2, rise)], *pieces)


def stars(side, first, second, ground, small):
    """Stars of six lozenges, two stones by turns, point to point, and a star of the ground in the hexagons between,
    with small stones by turns in its dents."""
    pieces = []
    tips = hexagon(0, 0, side, pi / 6)
    for turn in range(6):
        near, far = tips[turn], tips[(turn + 1) % 6]
        pieces.append(([(0, 0), near, near + far, far], (first, second)[turn % 2]))
    step = 2 * sqrt(3) * side
    for angle in (pi / 6, pi / 2):
        middle = np.array((cos(angle), sin(angle))) * 2 * side
        rim = hexagon(*middle, side, pi / 6)
        dents = [middle + (rim[turn] + rim[(turn + 1) % 6] - 2 * middle) / 2 * 0.62 for turn in range(6)]
        pieces.append(([corner for pair in zip(rim, dents) for corner in pair], ground))
        pieces += [([rim[turn], rim[(turn + 1) % 6], dents[turn]], small[turn % len(small)]) for turn in range(6)]
    return tile([(step, 0), (step / 2, step * 0.75 ** 0.5)], *pieces)


def latticed(side, cells, first, second, ground, small, knot):
    """Large squares, two stones by turns, in a lattice of small squares by turns whole and cut corner to corner."""
    gap = side / cells
    pitch, pieces = side + gap, []

    def little(x, y, whole):
        corners = [(x, y), (x + gap, y), (x + gap, y + gap), (x, y + gap)]
        if whole:
            pieces.append((corners, ground))
        else:
            middle = (x + gap / 2, y + gap / 2)
            pieces.extend(([corners[at], corners[(at + 1) % 4], middle], ground if at % 2 else small)
                          for at in range(4))

    for column, line in (0, 0), (1, 0), (0, 1), (1, 1):
        x, y = column * pitch, line * pitch
        pieces.append(([(x + gap, y + gap), (x + pitch, y + gap), (x + pitch, y + pitch), (x + gap, y + pitch)],
                       (first, second)[(column + line) % 2]))
        pieces.append(([(x, y), (x + gap, y), (x + gap, y + gap), (x, y + gap)], knot))
        for cell in range(cells):
            little(x + gap * (cell + 1), y, cell % 2)
            little(x, y + gap * (cell + 1), cell % 2)
    return tile([(2 * pitch, 0), (0, 2 * pitch)], *pieces)


# The turned square's quarters from the upper right round, and its four points. The corners from the upper left, each cut
# in three by its great roundel: what lies in the corner itself, and what lies on either side. The panels from the top,
# and what lies between the roundels of the border, two to a corner from the upper left.
QUADRANTS = [flowers(8.6, "porphyry", "serpentine", "marble", ("red", "serpentine")),
             barred(10.5, ("porphyry", "serpentine", "serpentine"), "marble", "porphyry"),
             sieve(22, "porphyry", "serpentine", "marble"), lozenged(5.2, "porphyry", "marble", "serpentine")]
POINTS = triangles(5, ("porphyry", "serpentine", "giallo"), "marble")
CORNERS = [(chequer(2.7, "serpentine", "giallo"), circles(7.4, "serpentine", "marble", ("porphyry", "red")),
            latticed(7.4, 3, "porphyry", "porphyry", "giallo", "serpentine", "red")),
           (hourglasses(5, "serpentine", "marble"), quartered(5, "porphyry", "giallo", "marble"),
            octagons(4.6, "serpentine", "giallo", "red", "marble")),
           (quartered(4.6, "serpentine", "porphyry", "giallo"), chequer(2.9, "porphyry", "marble"),
            wheels(5.6, "serpentine", "giallo", "marble")),
           (triangles(4.8, ("porphyry", "serpentine", "porphyry"), "giallo"), hourglasses(5.6, "porphyry", "giallo"),
            circles(7, "porphyry", "giallo", ("serpentine", "marble")))]
# The panel on the right is no tiling; `medallions` below lays it.
PANELS = [latticed(9.6, 3, "porphyry", "serpentine", "giallo", "serpentine", "marble"), None,
          sieve(25, "serpentine", "porphyry", "giallo"),
          stars(9.4, "serpentine", "porphyry", "marble", ("turquoise", "red"))]
SPANDRELS = [triangles(5, ("porphyry", "serpentine", "serpentine"), "giallo"), chequer(2.7, "porphyry", "giallo"),
             quartered(4.2, "serpentine", "giallo", "porphyry"), chequer(2.7, "serpentine", "giallo"),
             hourglasses(5, "porphyry", "giallo"), triangles(5, ("serpentine",) * 3, "marble"),
             chequer(2.8, "serpentine", "marble"), quartered(4.2, "porphyry", "serpentine", "giallo")]
# Fields that broke up and were laid again with what there was: how much of each, by its tiling.
MENDED = {id(QUADRANTS[3]): 0.55, id(QUADRANTS[2]): 0.40, id(CORNERS[2][1]): 0.30}


# Outlines of what is set into a roundel, as shares of its radius.


def lozenges(count, inner, outer, start=0.0, width=0.84):
    """A ring of lozenges that point outward, each ``width`` of its share of the ring wide at its waist."""
    waist, middle = pi / count * width, (inner + outer) / 2
    return around(count, [(inner, 0), (middle, -waist), (outer, 0), (middle, waist)], start)


def rays(count, eye, notch, outer, start=0.0):
    """A star cut into its rays, each from the eye out to its tip."""
    half = pi / count
    return around(count, [(eye, -half), (notch, -half), (outer, 0), (notch, half), (eye, half)], start)


def petals(count, inner, outer, start=0.0, width=0.9):
    """A ring of leaves, pointed at both ends."""
    share = np.linspace(0, 1, 9)
    bow = pi / count * width * np.sin(share * pi)
    side = np.column_stack([inner + (outer - inner) * share, bow])
    return around(count, [*side, *(side[-2:0:-1] * (1, -1))], start)


def blades(count, inner, outer, swept=0.9):
    """The sails of a windmill: each keeps half its share of the ring and leans over as it goes out."""
    share = np.linspace(0, 1, 7)
    radius, lean = inner + (outer - inner) * share, swept * share ** 1.3
    wide = pi / count * (0.4 + 0.75 * share)
    return around(count, [*zip(radius, lean), *zip(radius[::-1], (lean + wide)[::-1])], 0)


def around(count, corners, start):
    """A piece given by radius and angle, set round a middle ``count`` times."""
    radius, angle = np.array(corners).T
    angle = angle + start + tau / count * np.arange(count)[:, None]
    return list(np.stack([radius * np.cos(angle), radius * np.sin(angle)], 2))


def disc(radius=1.0, sides=0):
    turns = np.arange(sides or 96) * tau / (sides or 96) - pi / 2
    return [np.column_stack([radius * np.cos(turns), radius * np.sin(turns)])]


# How a roundel is cut. Each answers what is laid in it in turn, about its middle: pieces, their stone, and whether they
# are let into what was laid before them.


def rimmed(radius, pattern, wide):
    """A ring of small stones at the edge."""
    ring = Course.ring(0, 0, radius - wide / 2)
    return [(list(pieces), stone, False) for stone, pieces, _ in ring.inlaid(pattern, wide)]


def slabbed(stone, pattern, wide=5.0):
    """One round slab in a ring of small stones."""
    return lambda radius: [*rimmed(radius, pattern, wide), (disc(radius - wide - JOINT), stone, False)]


def sided(sides, center, segments, pattern, wide=4.2, eye=None, turn=0.0):
    """A field with straight sides, one slab or a tiling, with a segment of another stone on each side to make it round,
    in a ring of small stones."""
    def cut(radius):
        inside = radius - wide - JOINT / 2
        outline = turned(disc(inside * 0.96, sides)[0], turn)
        rim = paths.subtract(Path.polygon(disc(inside)[0]), Path.polygon(outline))
        # A segment runs from one corner's line to the next.
        spokes = [Path.polygon([(0, 0), 2 * start, 2 * end]) for start, end in zip(outline, np.roll(outline, -1, 0))]
        parts = [np.array(paths.intersect(rim, spoke).points()) for spoke in spokes]
        laid = rimmed(radius, pattern, wide)
        if isinstance(center, str):
            laid.append(([shrunk(outline)], center, False))
        else:
            field = paths.offset(Path.polygon(outline), -JOINT / 2)
            laid += [(pieces, stone, False) for pieces, stone in covering(field, center, turn=turn)]
        for at, part in enumerate(parts):
            laid.append(([shrunk(part)], segments[at % len(segments)], False))
        return [*laid, *([(disc(radius * 0.16), eye, True)] if eye else [])]
    return cut


def crossed(stone, bars, ends, segments, pattern, wide=4.2):
    """A square slab between four bars, a small square at each corner, and a segment beyond each bar."""
    def cut(radius):
        inside = radius - wide - JOINT / 2
        half, bar = inside * 0.50, inside * 0.24
        far = half + bar
        round_edge = Path.polygon(disc(inside)[0])
        square = np.array([(-half, -half), (half, -half), (half, half), (-half, half)])
        laid = [*rimmed(radius, pattern, wide), ([shrunk(square)], stone, False)]
        for turn in range(4):
            pieces = (([(-half, -far), (half, -far), (half, -half), (-half, -half)], bars),
                      ([(half, -far), (far, -far), (far, -half), (half, -half)], ends),
                      ([(-far, -inside), (far, -inside), (far, -far), (-far, -far)], segments))
            for corners, each in pieces:
                laid.append((trimmed([shrunk(turned(corners, turn * pi / 2))], round_edge), each, False))
        return [([turned(piece, pi / 4) for piece in pieces], each, sunk) for pieces, each, sunk in laid]
    return cut


def filled(tiling, pattern, wide=4.2, turn=0.0):
    """The whole roundel cut small, one tiling from edge to edge, in a ring of small stones."""
    def cut(radius):
        edge = Path.polygon(disc(radius - wide - JOINT / 2)[0])
        return [*rimmed(radius, pattern, wide),
                *((pieces, stone, False) for pieces, stone in covering(edge, tiling, turn=turn))]
    return cut


def pierced(outlines, tiling, pattern, stone="purbeck", wide=4.2):
    """A slab with openings cut in it, each filled with small stones."""
    def cut(radius):
        inside = radius - wide - JOINT
        laid = [*rimmed(radius, pattern, wide), (disc(inside), stone, False)]
        openings = [piece * inside for piece in outlines]
        laid.append((openings, None, True))
        for opening in openings:
            bed = paths.offset(Path.polygon(opening), -JOINT / 2)
            laid += [(pieces, each, False) for pieces, each in covering(bed, tiling)]
        return laid
    return cut


def inset(stone, *sets, pattern, wide=4.2):
    """A round slab with stones let into it, in a ring of small ones."""
    def cut(radius):
        inside = radius - wide - JOINT
        return [*rimmed(radius, pattern, wide), (disc(inside), stone, False),
                *(([piece * inside for piece in pieces], each, True) for pieces, each in sets)]
    return cut


def covering(region, tiling, origin=(0.0, 0.0), turn=0.0):
    """A region covered with a tiling from an origin, each piece cut to fit: for each piece of the tiling all of it and
    its stone."""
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
            yield cut, stone


RIM = ruled("serpentine", "porphyry", "giallo", 0.75)
PALE = ruled("porphyry", "porphyry", "marble", 0.9)
DARK = coursed("serpentine", "giallo")
FINE = triangles(3.5, ("porphyry", "serpentine", "porphyry"), "marble")
# Round the middle, from the top: a circle, a hexagon, a heptagon and an octagon.
ORBITING = [slabbed("porphyry", on_points("serpentine", "porphyry", "marble", "serpentine"), 7),
            sided(6, "breccia", ("porphyry", "serpentine"), RIM), sided(7, "breccia", ("porphyry",), PALE),
            sided(8, "serpentine", ("giallo",), PALE, eye="giallo")]
# In the corners: a hexagon of small stones in a round of giallo.
GREAT = [sided(6, stars(7.6, "porphyry", "serpentine", "giallo", ("serpentine",)), ("giallo",), BANDS[1], 7.4),
         sided(6, barred(13.7, ("serpentine", "porphyry", "porphyry"), "giallo", "porphyry"), ("giallo",), BANDS[4], 7.4),
         sided(6, stars(4.6, "serpentine", "porphyry", "giallo", ("porphyry",)), ("giallo",), BANDS[0], 7.4, turn=pi / 6),
         sided(6, wheels(8, "porphyry", "giallo", "serpentine"), ("giallo",), BANDS[6], 7.4)]
# In the border, five to a corner from the upper left.
ROUNDELS = [
    slabbed("breccia", RIM), inset("porphyry", (rays(8, 0.24, 0.40, 0.92), "giallo"), (disc(0.2), "red"), pattern=PALE),
    crossed("breccia", "serpentine", "marble", "porphyry", RIM),
    sided(7, "porphyry", ("giallo", "serpentine"), DARK), sided(6, "breccia", ("marble",), RIM),

    filled(wheels(5.4, "porphyry", "giallo", "marble"), RIM), pierced(petals(4, 0.02, 1.0, pi / 4, 0.68), FINE, DARK),
    filled(stars(3.5, "serpentine", "porphyry", "marble", ("porphyry",)), PALE),
    inset("serpentine", (lozenges(10, 0.34, 0.92), "marble"), (disc(0.27), "porphyry"), pattern=RIM),
    slabbed("serpentine", PALE),

    slabbed("breccia", DARK, 4.2), crossed("serpentine", "giallo", "porphyry", "marble", PALE),
    pierced(petals(8, 0.14, 0.94, 0, 0.8), FINE, RIM), filled(lozenged(4.6, "porphyry", "giallo", "serpentine"), DARK),
    pierced(rays(6, 0.0, 0.46, 0.96, -pi / 2), FINE, RIM, "serpentine"),

    filled(triangles(5.6, ("porphyry", "serpentine", "red"), "giallo"), PALE), pierced(blades(6, 0.10, 0.97), FINE, RIM),
    sided(8, "giallo", ("porphyry", "marble"), RIM),
    inset("porphyry", (petals(12, 0.30, 0.92), "giallo"), (disc(0.24), "turquoise"), pattern=RIM),
    slabbed("porphyry", RIM),
]


# The floor: every piece drawn twice, once as what it is cut from and once as how it lies and when it is set.


class Floor:
    """Pieces of stone as two drawings of numbers, which the programs below read, and how many each quarry gave."""

    def __init__(self, seed):
        self.cut_from, self.lies = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
        self.chance = np.random.default_rng(seed)
        self.counted, self.lost = dict.fromkeys(STONES, 0), dict.fromkeys(STONES, 0)
        self.first = dict.fromkeys(STONES, CLOCK)
        for pen in (self.cut_from, self.lies):
            pen.no_stroke()
            pen.stroke_linejoin("round")
            pen.translate(MARGIN, MARGIN)

    def lay(self, pieces, stone, when, tilt=TILT, gone=None):
        """Sets pieces of a stone, each from its own place in the quarry, at one moment or at one for each.

        ``gone`` is how likely it is of each that the floor loses it again. Only small stones are lost, and only they
        are chipped to shape by eye.
        """
        pieces = list(pieces)
        moments = np.broadcast_to(when, len(pieces))
        slabs = self.chance.uniform(0, 1, len(pieces))
        tones = np.minimum(self.chance.beta(2, 2, len(pieces)), 0.95)
        quarry = "giallo" if stone in ("breccia", "cream") else stone
        if gone is not None:
            lost = self.chance.uniform(0, 1, len(pieces)) < gone
            tones[lost] = 1
            self.lost[quarry] += int(lost.sum())
            pieces = [piece + self.chance.normal(0, BY_EYE, piece.shape) for piece in pieces]
        leans = np.clip(0.5 + self.chance.normal(0, tilt, (len(pieces), 2)) / 2, 0, 1)
        for piece, moment, slab, tone, lean in zip(pieces, moments, slabs, tones, leans):
            outline = piece if isinstance(piece, Path) else Path.polygon(piece)
            for pen, numbers in ((self.cut_from, ((STONES.index(stone) + 0.5) / 16, slab, tone)),
                                 (self.lies, (*lean, min(moment / CLOCK, 1)))):
                pen.fill(numbers)
                pen.path(outline)
        if pieces:
            self.counted[quarry] += len(pieces)
            self.first[quarry] = min(self.first[quarry], float(moments.min()))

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
        """Covers a region with a tiling, from the middle of the floor outward. Where it was mended a patch or two has
        another tiling, coarser and askew, and about them odd stones stand among its own."""
        mended = MENDED.get(id(tiling), 0)
        left, top, width, height = region.bounds()
        patches = []
        while mended and len(patches) < 2:
            middle = self.chance.uniform((left, top), (left + width, top + height))
            if region.contains(*middle):
                corners = np.sort(self.chance.uniform(0, tau, 7))
                out = np.column_stack([np.cos(corners), np.sin(corners)]) * self.chance.uniform(8, 15, (7, 1))
                patches.append(middle + out)
        parts = [(region, tiling, turn)]
        for patch, other in zip(patches, (triangles(8.4, ("marble", "purbeck", "breccia"), "porphyry"),
                                          hourglasses(8, "breccia", "serpentine"))):
            parts.append((paths.intersect(parts[0][0], Path.polygon(patch)), other, self.chance.uniform(0, tau)))
            parts[0] = paths.subtract(parts[0][0], Path.polygon(patch)), tiling, turn
        for part, cut_as, lying in parts:
            for cut, stone in covering(part, cut_as, origin, lying):
                middles = np.array([piece.mean(0) for piece in cut])
                odd = np.zeros(len(cut), int)
                for patch in patches:
                    near = np.exp(-np.hypot(*(middles - patch.mean(0)).T) / 22) * 2 * mended
                    chosen = self.chance.integers(1, len(ODD) + 1, len(cut))
                    odd = np.where(self.chance.uniform(0, 1, len(cut)) < near, chosen, odd)
                for which in np.unique(odd):
                    chosen = np.flatnonzero(odd == which)
                    self.lay([cut[at] for at in chosen], ODD[which - 1] if which else stone,
                             outward(middles[chosen], *LAYING["fields"]), gone=worn(middles[chosen]))


def worn(places):
    """How likely it is that the floor loses a small stone at each of several places."""
    far, close = WORN
    return (far + (close - far) * np.exp(-np.hypot(*(np.asarray(places) - MIDDLE).T) / 90)) / 100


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


def parted(region, taken):
    """The several parts that something laid on a region leaves of it, but for slivers."""
    return [part for part in paths.subtract(region, taken).subpaths() if abs(part.area()) > 8]


def box(left, top, right, bottom):
    return np.array([(left, top), (right, top), (right, bottom), (left, bottom)], float)


# The bands. Each is a strip of small stones let into a course of Purbeck, a rail on either side of it.


def lay_band(floor, line, rail, strip, runs, cuts=(), keep=None):
    """A band along a line, all strip where its rails are 0 wide. ``runs`` gives how the strip is cut from each place on,
    ``(start, stop, pattern)``; ``cuts`` where another band goes over it, ``(start, stop, that band)``; ``keep`` the only
    part of the floor it may cover."""
    def cut(pieces, along):
        """The pieces of a course where nothing goes over them, and how far along the line each of them is."""
        for piece, place in zip(pieces, along):
            left = [piece]
            for start, stop, over in cuts:
                if (place - start) % line.length <= (stop - start):
                    left = [part for each in left for part in trimmed([each], over, inside=False)]
            if keep is not None:
                left = [part for each in left for part in trimmed([each], keep)]
            yield from ((part, place) for part in left)

    half = strip / 2
    for low, high, first in ((half, half + rail, 0), (-half - rail, -half, 14)) if rail else ():
        pieces, along = line.lengths(low + JOINT / 2, high, 27, 8, first)
        stones = [part for part, _ in cut(pieces, along + 13)]
        floor.lay(stones, "purbeck", outward([stone.mean(0) for stone in stones], *LAYING["slabs"]), tilt=TILT / 2)
    begins, ends = LAYING["band"]
    for start, stop, pattern in runs:
        for stone, pieces, along in line.inlaid(pattern, strip - JOINT, 0, start, stop):
            stones = list(cut(pieces, along))
            if stones:
                parts, places = zip(*stones)
                floor.lay(parts, stone, begins + (ends - begins) * np.mod(places, line.length) / line.length,
                          gone=worn([part.mean(0) for part in parts]))


def lay_woven(floor, line, loops, rail, strip, patterns, first, reach):
    """A closed band that passes over and under itself by turns, cut anew each time it comes out from under. ``loops``
    are the circles it goes round, ``(x, y, radius)``."""
    wide = 2 * rail + strip
    under_it = brush.ribbon(line.path, wide + JOINT)
    # Where it turns away from a crossing it leaves a corner to be filled.
    corners = paths.subtract(paths.union(*(circle(*loop) for loop in loops)), under_it,
                             *(circle(x, y, radius - wide / 2 + JOINT) for x, y, radius in loops))
    floor.lay([np.array(part.points()) for part in corners.subpaths() if abs(part.area()) > 4], "purbeck",
              LAYING["slabs"][1])
    floor.sink(under_it)
    crossed = sorted(paths.crossings(line.path, width=wide), key=lambda crossing: crossing.under.distance)
    begins = [crossing.under.distance for crossing in crossed]
    cuts = [(place - reach, place + reach, brush.ribbon(crossing.over.patch, wide + JOINT))
            for place, crossing in zip(begins, crossed)]
    runs = [(start, stop, patterns[(first + 3 * at) % len(patterns)])
            for at, (start, stop) in enumerate(zip(begins, [*begins[1:], begins[0] + line.length]))]
    lay_band(floor, line, rail, strip, runs, cuts)


# The great band's loops: round the middle, and round each of the four about it.
MIDDLE_LOOPS = [(MIDDLE, MIDDLE, LOOP), *((MIDDLE + ORBIT * x, MIDDLE + ORBIT * y, SATELLITE_LOOP)
                                          for x, y in ((0, -1), (1, 0), (0, 1), (-1, 0)))]


def quincunx():
    """The one line of the great band: round the middle and out to each of the four, over and back."""
    return belt([loop for each in MIDDLE_LOOPS[:0:-1] for loop in ((*MIDDLE_LOOPS[0], -1), (*each, 1))])


def border_places(corner):
    """The five roundels held together at a corner of the border, along one side to the corner and down the next."""
    first, second = LANE + PITCH, LANE + 2 * PITCH
    return turned_about(corner, [(LANE, second), (LANE, first), (LANE, LANE), (first, LANE), (second, LANE)])


def chain(corner):
    """The line of a corner's band: along its five roundels by turns on either side, and back."""
    places = border_places(corner)
    return belt([(*places[index], BORDER_LOOP, 2 * (index % 2) - 1) for index in (0, 1, 2, 3, 4, 3, 2, 1)])


def turned_square(floor):
    """The band of the turned square. Half way along each side it leaves the straight, goes once round a great roundel
    and comes back to where it was, over the end it came from."""
    wide, meets = 2 * RAIL + STRIP, NEAR + GREAT_LOOP / sqrt(2)
    angles = pi / 4 - np.linspace(0, tau, 200)
    ring = NEAR + GREAT_LOOP * np.column_stack([np.cos(angles), np.sin(angles)])
    for side in range(4):
        def course(points):
            return Course(turned_about(side, points), closed=False)
        comes = course([(meets - HALF / 2, meets + HALF / 2), (meets, meets)])
        goes = course([(meets, meets), (meets + HALF / 2, meets - HALF / 2)])
        whole = course([*ring[:-1], (meets, meets), (meets + HALF / 2, meets - HALF / 2)])
        round_it, onward = (brush.ribbon(each.path, wide + JOINT) for each in (course(ring), goes))
        # At the points of the square two of its sides meet in a mitre.
        quarter = Path.polygon(turned_about(side, box(-SIDE, -SIDE, MIDDLE - JOINT / 2, MIDDLE - JOINT / 2)))
        floor.sink(paths.intersect(paths.union(round_it, onward, brush.ribbon(comes.path, wide + JOINT)), quarter))
        lay_band(floor, comes, RAIL, STRIP, [(0, comes.length, BANDS[(2 * side + 3) % 8])],
                 [(0, comes.length, round_it)], quarter)
        lay_band(floor, whole, RAIL, STRIP, [(0, whole.length, BANDS[(2 * side + 2) % 8])],
                 [(0, 1.8 * GREAT_LOOP, onward)], quarter)


# The parts of the pavement, each from the middle outward.


def slabs(floor):
    """The long courses of Purbeck: the kerb, and the square frame that holds the letters."""
    for corners, wide, length in ((box(0, 0, SIDE, SIDE), KERB, 90),
                                  (box(BORDER, BORDER, SIDE - BORDER, SIDE - BORDER), FRAME, 74)):
        stones = list(frame(corners, wide, length))
        floor.lay(stones, "purbeck", outward([stone.mean(0) for stone in stones], *LAYING["slabs"]), tilt=TILT / 2)


def fields(floor):
    """The small stones: in and round the turned square, between the roundels of the border, and a panel to each side."""
    wide = 2 * RAIL + STRIP
    figure = paths.union(brush.ribbon(quincunx().path, wide + JOINT), *(circle(*loop) for loop in MIDDLE_LOOPS))
    point = HALF - wide * sqrt(2)
    inner = [turned_about(side, (MIDDLE, MIDDLE - point)) for side in range(4)]
    for part in parted(paths.offset(Path.polygon(inner), -JOINT / 2), figure):
        x, y = np.array(part.points()).mean(0) - MIDDLE
        if min(abs(x), abs(y)) < 12:
            floor.field(part, POINTS, (MIDDLE, MIDDLE), round(np.arctan2(x, -y) / (pi / 2)) * pi / 2)
        else:
            # From the upper right side round.
            floor.field(part, QUADRANTS[int(y > 0) if x > 0 else 3 - int(y > 0)], (MIDDLE, MIDDLE))
    for index, tilings in enumerate(CORNERS):
        edge = MIDDLE - HALF + JOINT / 2
        corner = Path.polygon(turned_about(index, [(edge, edge), (MIDDLE, edge), (edge, MIDDLE)]))
        great = circle(*turned_about(index, (NEAR, NEAR)), GREAT_LOOP + wide / 2 + JOINT / 2)
        for part in parted(corner, great):
            x, y = turned_about(-index, np.array(part.points())).mean(0)
            tiling = tilings[0 if x + y < 2 * NEAR - GREAT_LOOP else 1 if x > y else 2]
            floor.field(part, tiling, tuple(turned_about(index, (edge, edge))), index * pi / 2)
    left, right = MIDDLE - PANEL / 2, MIDDLE + PANEL / 2
    for index in range(4):
        line = chain(index)
        held = paths.union(brush.ribbon(line.path, 2 * BORDER_RAIL + BORDER_STRIP + JOINT),
                           *(circle(*place, BORDER_LOOP) for place in border_places(index)))
        near, far, end = KERB + JOINT / 2, BORDER - JOINT / 2, left - JOINT / 2
        # The two arms part at the corner, and each has a tiling of its own.
        for arm, corners in enumerate(([(near, near), (end, near), (end, far), (far, far)],
                                       [(near, near), (far, far), (far, end), (near, end)])):
            region = paths.subtract(Path.polygon(turned_about(index, corners)), held)
            floor.field(region, SPANDRELS[2 * index + arm], tuple(turned_about(index, (near, near))), index * pi / 2)
    for index, tiling in enumerate(PANELS):
        def ring(inset):
            return turned_about(index, box(left + inset, KERB + inset, right - inset, BORDER - inset))
        strip = paths.subtract(paths.offset(Path.polygon(ring(0)), -JOINT / 2), Path.polygon(ring(5.4)))
        floor.field(strip, chequer(2.7, ("serpentine", "porphyry")[index % 2], "giallo"),
                    tuple(turned_about(index, (left + 2.7, KERB + 2.7))), index * pi / 2)
        stones = list(frame(ring(5.4), 9.6, 48))
        floor.lay(stones, "purbeck", outward([stone.mean(0) for stone in stones], *LAYING["slabs"]), tilt=TILT / 2)
        if tiling is None:
            medallions(floor, index)
            continue
        margin = (8.6, None, 4.6, 5.6)[index]
        floor.lay(butted(floor, ring(15), margin), "cream", LAYING["fields"][0], tilt=TILT / 2)
        floor.field(paths.offset(Path.polygon(ring(15 + margin)), -JOINT / 2, miterlimit=20), tiling,
                    tuple(turned_about(index, (MIDDLE, (KERB + BORDER) / 2))),
                    index * pi / 2 + (pi / 4 if index == 0 else 0))


def butted(floor, corners, width):
    """Slabs along the inside of a rectangle, no two of a length, the long sides from end to end and the short ones
    between them; now and then one that has cracked across."""
    corners, chance = np.asarray(corners, float), floor.chance
    for side in range(4):
        start, end = corners[side], corners[(side + 1) % 4]
        inward = corners[side - 1] - start
        inward = inward / hypot(*inward)
        way = (end - start) / hypot(*(end - start))
        if side % 2:
            start, end = start + way * width, end - way * width
        length = hypot(*(end - start))
        cuts = np.cumsum(chance.uniform(0.6, 1.5, max(2, round(length / 34))))
        cuts = np.concatenate([[0], cuts / cuts[-1] * length])
        for near, far in zip(cuts, cuts[1:]):
            joints = [(near, near), (far, far)]
            if chance.uniform() < 0.35:
                middle, slant = near + (far - near) * chance.uniform(0.25, 0.75), chance.uniform(-4, 4)
                joints.insert(1, (middle - slant, middle + slant))
            for (outer, inner), (next_outer, next_inner) in zip(joints, joints[1:]):
                yield shrunk([start + way * outer, start + way * next_outer, start + way * next_inner + inward * width,
                              start + way * inner + inward * width])


def medallions(floor, side):
    """A panel that is no tiling: slabs of white marble with one band of small stones let in, which loops a disc between
    two squares, and little discs in the room it leaves."""
    when, across, length = LAYING["fields"][0], (BORDER - KERB) / 2 - 15, PANEL / 2 - 15

    def placed(corners):
        return turned_about(side, np.asarray(corners) + (MIDDLE, (KERB + BORDER) / 2))

    cuts = [-length, -0.52 * length, -0.08 * length, 0.44 * length, length]
    floor.lay([shrunk(placed(box(start, -across, end, across))) for start, end in zip(cuts, cuts[1:])], "marble", when,
              tilt=TILT / 2)
    edge = paths.subtract(Path.polygon(placed(box(-length, -across, length, across))),
                          Path.polygon(placed(box(4.4 - length, 4.4 - across, length - 4.4, across - 4.4))))
    floor.sink(edge)
    floor.field(edge, chequer(2.2, "giallo", "porphyry"), tuple(placed((-length, -across))), side * pi / 2)
    apart, loop, wide = 45, 16.5, 4.4
    line = belt([(at, 0, loop, sense) for at, sense in ((-apart, 1), (0, -1), (apart, 1), (0, -1))])
    line = Course(placed(line.points))
    bed = brush.ribbon(line.path, wide + JOINT)
    floor.sink(bed)
    crossed = sorted(paths.crossings(line.path, width=wide), key=lambda crossing: crossing.under.distance)
    cuts = [(crossing.under.distance - 12, crossing.under.distance + 12, brush.ribbon(crossing.over.patch, wide + JOINT))
            for crossing in crossed]
    lay_band(floor, line, 0, wide, [(0, line.length, toothed("serpentine", "porphyry", "giallo"))], cuts)

    def let_in(x, y, radius, cut):
        x, y = placed((x, y))
        floor.sink(circle(x, y, radius))
        roundel(floor, x, y, cut(radius - JOINT), when + 0.2)

    ring = coursed("serpentine", "giallo")
    let_in(0, 0, 12.4, slabbed("breccia", coursed("porphyry", "marble"), 2.4))
    for at, stone, border in (-apart, "serpentine", "porphyry"), (apart, "porphyry", "serpentine"):
        outer, inner = placed(turned(disc(13, 4)[0], pi / 4) + (at, 0)), placed(turned(disc(9.4, 4)[0], pi / 4) + (at, 0))
        floor.sink(Path.polygon(outer))
        floor.field(paths.subtract(Path.polygon(outer), Path.polygon(inner)), chequer(1.27, border, "giallo"),
                    tuple(outer[0]), side * pi / 2)
        floor.lay([shrunk(inner)], stone, when + 0.2, tilt=TILT / 2)
    for index, (x, y) in enumerate((x, y) for x in (-apart * 1.5, -apart / 2, apart / 2, apart * 1.5) for y in (-1, 1)):
        stone = ("red", "serpentine", "porphyry", "turquoise", "serpentine", "red", "cobalt", "porphyry")[index]
        let_in(x, y * 21.4, 7.4, slabbed(stone, ring, 2.0))
    for index, (x, y) in enumerate((x, y) for x in (-apart, 0, apart) for y in (-1, 1)):
        let_in(x, y * 25, 3.6, slabbed(("porphyry", "serpentine", "giallo")[index % 3], coursed("giallo", "red"), 1.1))


def roundel(floor, x, y, laid, when):
    """What is laid in a roundel, set down about its middle."""
    for pieces, stone, sunk in laid:
        placed = [piece + (x, y) for piece in pieces]
        if sunk:
            floor.sink(Path.polygons(placed), grown=JOINT * 0.7 if stone else 0)
        if stone and placed:
            small = max(abs(Path.polygon(piece).area()) for piece in placed) < 40
            floor.lay(placed, stone, when, tilt=TILT if small else TILT / 2,
                      gone=worn([piece.mean(0) for piece in placed]) if small else None)


def roundels(floor):
    """From the middle outward: the onyx, the four about it, the four great ones and the border's twenty."""
    start, stop = LAYING["roundels"]
    wide = 2 * RAIL + STRIP
    core = LOOP - wide / 2 - JOINT / 2
    roundel(floor, MIDDLE, MIDDLE, rimmed(core, ruled("serpentine", "porphyry", "marble", 0.62), 8), start)
    ring = Course.ring(MIDDLE, MIDDLE, core - 8 - JOINT)
    floor.lay(ring.lengths(0, -5, 34)[0], "giallo", start, tilt=TILT / 2)
    floor.lay(ring.lengths(-5 - JOINT, ONYX + JOINT - ring.length / tau, 50)[0], "marble", start, tilt=TILT / 2)
    # Small stars of glass are let into the marble next to the onyx, in two rows.
    room = ring.length / tau - 5 - ONYX
    for row, count in enumerate((22, 26)):
        for turn in range(count):
            angle, away = (turn + row / 2) * tau / count, ONYX + room * (0.29 + 0.46 * row)
            star = rays(6, 0, 0.42, 1, angle)
            outline = np.concatenate([ray[[1, 2]] for ray in star]) * 2.1
            place = outline + MIDDLE + (away * cos(angle), away * sin(angle))
            floor.sink(Path.polygon(place), grown=0.25)
            floor.lay([place], ("cobalt", "turquoise", "cobalt", "red")[(turn + 2 * row) % 4], start + 0.1)
    floor.lay(disc(ONYX) + np.array((MIDDLE, MIDDLE)), "onyx", start, tilt=0)
    for index, cut in enumerate(ORBITING):
        roundel(floor, *MIDDLE_LOOPS[1 + index][:2], cut(SATELLITE_LOOP - wide / 2 - JOINT / 2),
                start + 0.2 + 0.1 * index)
    for index, cut in enumerate(GREAT):
        roundel(floor, *turned_about(index, (NEAR, NEAR)), cut(GREAT_LOOP - wide / 2 - JOINT / 2),
                start + 0.6 + 0.1 * index)
    for index, cut in enumerate(ROUNDELS):
        x, y = border_places(index // 5)[index % 5]
        core = BORDER_LOOP - BORDER_RAIL - BORDER_STRIP / 2 - JOINT / 2
        roundel(floor, x, y, cut(core), start + 1 + 0.015 * index)


# The brass letters. They are Lombardic capitals, made of what a cutter of plate saws them from: a stem drawn in at its
# waist, a bow between two ellipses, a tapered bar and a wedge at the end of it. Each stands on its baseline, a hundred
# units high.


def stem(x, top=-100, foot=0, wide=23):
    share = np.linspace(-1, 1, 13)
    half = wide / 2 * (0.86 + 0.16 * share ** 2 + 0.42 * share ** 12)
    down = (top + foot) / 2 + (foot - top) / 2 * share
    return Path.polygon([*zip(x - half, down), *zip((x + half)[::-1], down[::-1])])


def ring_between(x, y, across, down, wide, side, hair):
    """The ring between two ellipses: thick to the left of it at -1, to the right at 1, on both at 0."""
    inner = across - (wide if side == 0 else (wide + hair) / 2)
    return paths.subtract(Path.ellipse(x, y, across, down),
                          Path.ellipse(x - side * (wide - hair) / 2, y, inner, down - hair))


def leg(x, top, wide=22):
    """What an arch comes down in: the thickness of its bow, drawn in below and turned out at the foot."""
    share = np.linspace(0, 1, 9)
    left = x - wide / 2 + wide * (0.30 * share ** 1.5 - 0.34 * share ** 12)
    right = x + wide / 2 - wide * (0.16 * share ** 1.5 - 0.40 * share ** 12)
    down = top * (1 - share)
    return Path.polygon([*zip(left, down), *zip(right[::-1], down[::-1])])


def tapered(x, y, end_x, end_y, wide, end_wide=None):
    way = np.array((end_x - x, end_y - y)) / hypot(end_x - x, end_y - y)
    out = np.array((-way[1], way[0])) / 2
    start, end = out * wide, out * (end_wide or wide)
    return Path.polygon([(x, y) + start, (end_x, end_y) + end, (end_x, end_y) - end, (x, y) - start])


def wedge(*corners):
    return Path.polygon(corners)


def kept(path, left=-50, top=-150, right=200, foot=50):
    return paths.intersect(path, Path.rect(left, top, right - left, foot - top))


@cache
def alphabet(hair=1.0):
    """Every letter the floor has, by its name. Small ones are sawn with a heavier ``hair``."""
    def bar(x, y, end_x, end_y, wide, end_wide=None):
        return tapered(x, y, end_x, end_y, hair * wide if wide < 12 else wide, end_wide and max(end_wide, 6 * hair))

    def bow(x, y, across, down, wide=25, side=0):
        return ring_between(x, y, across, down, wide, side, 6 * hair)

    c = [kept(bow(44, -50, 42, 50, 26, -1), right=62), wedge((56, -100), (78, -92), (74, -62), (64, -84)),
         wedge((56, 0), (80, -10), (76, -34), (62, -12))]
    p = [stem(14), kept(bow(24, -71, 46, 29, 23, 1), left=14)]
    v = [bar(14, -98, 46, 0, 27, 13), bar(78, -98, 48, 0, 8, 10), bar(-2, -97, 31, -97, 6), bar(64, -97, 92, -97, 6)]
    spine = Path()
    spine.move_to(66, -82)
    spine.bezier_curve_to(60, -104, 13, -104, 13, -75)
    spine.bezier_curve_to(13, -46, 71, -58, 71, -26)
    spine.bezier_curve_to(71, 5, 18, 3, 11, -17)
    parts = {
        "A": [stem(66), bar(56, -98, 14, 0, 8, 9), wedge((2, 0), (28, 0), (17, -14)), bar(27, -36, 60, -36, 6),
              bar(26, -97, 66, -97, 6), wedge((18, -100), (34, -100), (24, -84))],
        "B": [stem(14), kept(bow(22, -76, 40, 24, 21, 1), left=14), kept(bow(24, -28, 48, 28, 24, 1), left=14)],
        "C": c,
        "D": [stem(14), kept(bow(22, -50, 58, 50, 26, 1), left=14)],
        "E": [*c, bar(26, -50, 66, -50, 6), wedge((48, -50), (60, -64), (70, -50), (60, -36))],
        "F": [stem(14), bar(14, -97, 66, -97, 6), wedge((52, -100), (72, -100), (68, -74)), bar(14, -53, 50, -53, 6),
              wedge((44, -53), (56, -68), (54, -38))],
        "G": [*c[:2], stem(68, -46, -2, 19), bar(48, -44, 72, -44, 6), bar(44, -3, 68, -3, 6)],
        "H": [stem(14), kept(bow(36, -26, 36, 34, 22, 1), left=14, foot=-26), leg(61, -26)],
        "I": [stem(14)],
        "L": [stem(14), bar(14, -3, 62, -3, 6), wedge((44, 0), (68, 0), (66, -28))],
        "M": [kept(bow(44, -50, 42, 50, 24, -1), right=52), stem(52, wide=19),
              kept(bow(70, -56, 38, 44, 22, 1), left=52, foot=-56), leg(97, -56)],
        "N": [stem(14), kept(bow(38, -56, 42, 44, 24, 1), left=14, foot=-56), leg(68, -56, 24)],
        "O": [bow(44, -50, 44, 50)],
        "P": p,
        "Q": [bow(44, -50, 44, 50), bar(46, -20, 86, 10, 14, 5), wedge((76, 0), (94, 4), (80, 16))],
        "R": [*p, bar(38, -46, 72, -2, 22, 25), wedge((54, 0), (92, 0), (70, -18))],
        "S": [brush.ribbon(spine, (6, 6, 13, 20, 26, 26, 20, 13, 6, 6)), wedge((52, -99), (72, -96), (71, -66), (62, -84)),
              wedge((5, -34), (16, -16), (26, -1), (7, -4))],
        "T": [stem(42), bar(4, -97, 80, -97, 6), wedge((0, -100), (22, -100), (3, -72)),
              wedge((84, -100), (62, -100), (81, -72))],
        "U": [wedge((4, -100), (30, -100), (27, -84), (27, -38), (4, -38), (7, -84)),
              kept(bow(46, -42, 42, 42, 24, -1), top=-42, right=76), stem(76, wide=21)],
        "V": v,
        "X": [bar(14, -98, 74, -2, 25), bar(74, -98, 12, -2, 7), bar(-2, -97, 32, -97, 6), bar(58, -3, 92, -3, 6),
              wedge((62, -100), (88, -100), (74, -84)), wedge((0, 0), (26, 0), (12, -16))],
        "Y": [bar(14, -98, 44, -44, 26, 18), bar(78, -98, 48, -44, 8, 10), stem(46, -52), bar(-2, -97, 31, -97, 6),
              bar(64, -97, 92, -97, 6)],
        "-": [wedge((0, -46), (18, -58), (36, -46), (18, -34))],
        "·": [wedge((0, -62), (22, -48), (0, -34))],
        "✠": [Path.polygon(turned([(6, 0), (14, 30), (22, 44), (0, 40), (-22, 44), (-14, 30), (-6, 0)], turn * pi / 2)
                           + (44, -48)) for turn in range(4)] + [Path.circle(44, -48, 10)],
    }
    parts["W"] = [part.transformed((0.86, 0, 0, 1, shift, 0)) for shift in (0, 54) for part in v]
    # All but the tail of the Q are filed level with the two lines they stand between.
    return {letter: paths.union(*pieces) if letter == "Q" else kept(paths.union(*pieces), top=-100, foot=0)
            for letter, pieces in parts.items()}


def spelled(words, size, line, start=None, spacing=16.0, narrow=1.0, fill=None, hair=1.0):
    """The outlines of words along a line, their letters ``size`` high, from a start or about the middle of the line.

    With ``fill`` the room between the letters is what makes the words that share of the line long.
    """
    scale, space = size / 100, 44
    boxes = [None if letter == " " else alphabet(hair)[letter].bounds() for letter in words]
    wide = [(space if box is None else box[2]) * scale * narrow for box in boxes]
    between = (fill * line.length() - sum(wide)) / (len(words) - 1) if fill else spacing * scale
    along = (line.length() - sum(wide) - between * (len(words) - 1)) / 2 if start is None else start
    outlines = []
    for letter, box, width in zip(words, boxes, wide):
        if box is not None:
            x, y, turn = line.point_at_length(along + width / 2)
            across, down = cos(turn), sin(turn)
            middle = box[0] + box[2] / 2
            outlines.append(alphabet(hair)[letter].transformed(
                (scale * narrow * across, scale * narrow * down, -scale * down, scale * across,
                 x - middle * scale * narrow * across, y - middle * scale * narrow * down)))
        along += width + between
    return outlines


def letters(floor, outlines, start, stop, bed=0.55):
    """Brass letters let into the stone one after another, each in a bed cut to its outline."""
    floor.sink(*outlines, grown=bed)
    floor.lay(outlines, "brass", np.linspace(start, stop, len(outlines)), tilt=TILT * 1.6)


# The verses give the age of the world: each of nine lives three times as long as the last. They run on from one to the
# next of the four roundels about the middle, a quarter of them to each.
VERSES = ["SI LECTOR POSITA PRVDENTER CVNCTA REVOLVAT HIC FINEM",
          "PRIMI MOBILIS INVENIET SEPES TRINA CANES ET EQVOS",
          "HOMINESQVE SVBADDAS CERVOS ET CORVOS AQVILAS IMMANIA",
          "CETE MVNDVM QVODQVE SEQVENS PREEVNTIS TRIPLICAT ANNOS"]
LIVES = ["sepes hedge", "canis dog", "equus horse", "homo man", "cervus stag", "corvus raven", "aquila eagle",
         "cete whale", "mundus world"]


def inscriptions(floor):
    """The three texts in brass: round the frame, round each of the four roundels, and round the middle."""
    start, stop = LAYING["letters"]
    third = (stop - start) / 3
    for side in range(4):
        begins = side * third / 4
        low = BORDER + FRAME / 2 + 5.3
        edge = Path.polygon(turned_about(side, [(BORDER, low), (SIDE - BORDER, low)]), closed=False)
        letters(floor, spelled(WORDS["inscription"]["sides"][side], 10.6, edge, fill=0.93), start + begins,
                start + begins + third / 2, bed=0.4)
        # What a roundel has of them has the rail outside a roundel from where the band comes to it to where it leaves.
        x, y = turned_about(side, (MIDDLE, MIDDLE - ORBIT))
        way = (side - 1) * pi / 2
        run = shapes.sector(start=way - VERSE / 2, end=way + VERSE / 2, inner_radius=1, x=x, y=y,
                            radius=SATELLITE_LOOP + (STRIP + RAIL) / 2 - 3.45)
        letters(floor, spelled(VERSES[side], 6.9, run, narrow=0.62, fill=0.99, hair=2.5), start + third + begins,
                start + third + begins + third / 2, bed=0.3)
    # The ring stops a little short of where its reading begins, at twelve o'clock.
    ring = shapes.sector(start=-pi / 2, end=1.5 * pi, inner_radius=1, radius=LOOP - (STRIP + RAIL) / 2 - 3.8, x=MIDDLE,
                         y=MIDDLE)
    letters(floor, spelled(WORDS["inscription"]["ring"].strip(), 7.6, ring, start=1, narrow=0.86, fill=0.985, hair=1.4),
            start + 2 * third, stop, bed=0.4)


# What is struck before a stone is laid.


def struck():
    """The lines the floor is laid to, in the order they are struck."""
    square = [(0, 0), (SIDE, 0), (SIDE, SIDE), (0, SIDE)]
    yield Path.polygon(square)
    yield Path.lines([(0, 0, SIDE, SIDE), (SIDE, 0, 0, SIDE), (MIDDLE, 0, MIDDLE, SIDE), (0, MIDDLE, SIDE, MIDDLE)])
    for inset in (KERB, BORDER, BORDER + FRAME):
        yield Path.rect(inset, inset, SIDE - 2 * inset, SIDE - 2 * inset)
    yield shapes.regular_polygon(4, radius=HALF - (RAIL + STRIP / 2) * sqrt(2), x=MIDDLE, y=MIDDLE)
    for radius in (ONYX, LOOP, ORBIT):
        yield Path.circle(MIDDLE, MIDDLE, radius)
    for side in range(4):
        for loop, place in (SATELLITE_LOOP, (MIDDLE, MIDDLE - ORBIT)), (GREAT_LOOP, (NEAR, NEAR)):
            for radius in (loop, loop - RAIL - STRIP / 2):
                yield Path.circle(*turned_about(side, place), radius)
    for side in range(4):
        yield Path.polygon(turned_about(side, box(MIDDLE - PANEL / 2, KERB, MIDDLE + PANEL / 2, BORDER)))
        for place in border_places(side):
            for radius in (BORDER_LOOP - BORDER_RAIL - BORDER_STRIP / 2, BORDER_LOOP):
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
DRAWN = 152  # how wide the setting-out is drawn
FLOOR_SIDE = 298  # the side of the floor at Westminster, 24 feet 10 inches
UNIT, OVER, UNDER = 18, 29, 11  # what the slab keeps between its frame and its words, over a heading and under it


def write(pen, words, x, y, size, width=None, color=LIME, family=BOOK, **style):
    """Letters cut in the slab and filled, from a top left corner; answers how far down they come."""
    lines = layout(words, width=width, font_family=family, font_size=size, **style)
    pen.fill(color)
    pen.text(lines, x, y + lines.baseline)
    return y + lines.height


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
    counted, lost, first = dict(floor.counted), dict(floor.lost), dict(floor.first)
    edge = [(LEFT - UNIT, 0), (RIGHT + UNIT, 0), (RIGHT + UNIT, SIDE), (LEFT - UNIT, SIDE)]
    floor.sink(paths.subtract(Path.polygon(edge), paths.offset(Path.polygon(edge), -2.4)), grown=0.3)
    floor.lay(frame(edge, 2.4, 120), "brass", 0)

    def heading(words, over):
        """A name in brass under what stands over it, with a hair of brass to the end of the line; answers where
        what it heads begins."""
        baseline = over + OVER + 8.6
        line = Path.line(LEFT, baseline, RIGHT, baseline)
        name = spelled(words.upper(), 8.6, line, start=0, spacing=26)
        letters(floor, name, 0, 0, bed=0.3)
        left, _, width, _ = name[-1].bounds()
        end, middle = left + width + 9, baseline - 4.3
        floor.lay([[(end, middle - 0.4), (RIGHT, middle - 0.4), (RIGHT, middle + 0.4), (end, middle + 0.4)]], "brass", 0)
        return baseline + UNDER

    foot = write(pen, words["eyebrow"], LEFT, UNIT, 12.4, letter_spacing="0.04em")
    letters(floor, spelled(words["title"], 37, Path.line(LEFT, foot + 47, RIGHT, foot + 47), fill=1), 0, 0)
    foot = write(pen, words["lead"], LEFT, foot + 57, 12.4)
    foot = write(pen, words["reading"], LEFT, foot + 5, 12, wide, line_height="14.8px", text_wrap="pretty")

    drawn, beside = heading(words["settingOut"], foot), LEFT + DRAWN + UNIT
    write(pen, words["settingOutNote"], beside, drawn - 3, 10.8, RIGHT - beside, line_height="13px", text_wrap="balance")
    figures = [("the side, in parts", f"{SIDE}"), ("one part, on the floor itself", f"{FLOOR_SIDE / SIDE:.2f} in"),
               ("the border, across", f"{BORDER}"), ("the turned square, a side", f"{HALF * sqrt(2):.0f}"),
               ("the loops of the great four, radius", f"{GREAT_LOOP:.0f}"),
               ("the circle of the middle four, radius", f"{ORBIT}"),
               ("the loops about the middle, radius", f"{LOOP}, {SATELLITE_LOOP}"),
               ("where it leaves a loop", f"{degrees(acos((LOOP + SATELLITE_LOOP) / ORBIT)):.1f}°")]
    for index, (name, figure) in enumerate(figures):
        line = drawn + DRAWN + 2.6 - 14 * (len(figures) - index)
        write(pen, name, beside, line, 11)
        write(pen, figure, RIGHT - layout(figure, font_family=BOOK, font_size=11).width, line, 11, color=INK["rule"])

    top = heading(words["key"], drawn + DRAWN)
    for index, (quarry, told) in enumerate(QUARRIES.items()):
        x, y = LEFT + index % 3 * (wide + 8) / 3, top + index // 3 * 40
        outline = sample(index, x + 16, y + 16)
        floor.sink(Path.polygon(outline), grown=JOINT)
        floor.lay([outline], quarry, first[quarry], tilt=0)
        write(pen, told["name"], x + 38, y - 3, 10.7)
        write(pen, told["source"], x + 39, y + 9, 10.2, color=INK["ash"])
        gone = f", {lost[quarry]} gone" if lost[quarry] else ""
        write(pen, f"{counted[quarry]:,} cut{gone}", x + 39, y + 21, 10.2, color=INK["rule"])

    top = heading("The age of the world in years", top + 2 * 40 + 34)
    for index, life in enumerate(LIVES):
        x = LEFT + index * (wide - 39) / (len(LIVES) - 1)
        latin, english = life.split()
        for line, (said, color) in enumerate(((latin, INK["rule"]), (english, LIME), (f"{3 ** (index + 1):,}", LIME))):
            write(pen, said, x, top - 3 + 12.4 * line, 11, color=color)
    foot = write(pen, words["quote"], LEFT, top + 42, 11.2, wide, line_height="13.4px", text_wrap="pretty",
                 font_style="italic")
    write(pen, words["attribution"], LEFT, foot + 1, 10.2, color=INK["ash"])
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
        slabs(self.floor)
        fields(self.floor)
        turned_square(self.floor)
        lay_woven(self.floor, quincunx(), MIDDLE_LOOPS, RAIL, STRIP, BANDS, 0, 48)
        for corner in range(4):
            loops = [(*place, BORDER_LOOP) for place in border_places(corner)]
            lay_woven(self.floor, chain(corner), loops, BORDER_RAIL, BORDER_STRIP, BORDER_BANDS, 2 * corner, 36)
        roundels(self.floor)
        inscriptions(self.floor)
        self.words.translate(MARGIN, MARGIN)
        self.drawn = ledger(self.floor, self.words)
        lit, shade = zip(*(TONES.get(stone, ("black", "black")) for stone in STONES))
        self.stone = shader(STONE, self.floor.cut_from, lit=lit, shade=shade, evenness=EVENNESS,
                            hollow=(MARGIN + MIDDLE - 9, MARGIN + MIDDLE + 6),
                            written=(MARGIN + LEFT - UNIT, MARGIN, MARGIN + RIGHT + UNIT, MARGIN + SIDE))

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
        return shader(LIGHT, self.stone, self.floor.lies, self.bed, self.words, mortar=INK["mortar"], lime=JOINTS, sun=SUN,
                      middle=(MARGIN + MIDDLE, MARGIN + MIDDLE), margin=MARGIN, clock=CLOCK, drop=0.16,
                      finished=LAYING["letters"][1] + 0.3, rubbed=LAYING["rubbed"], worn=LAYING["worn"],
                      light_from=LIGHT_FROM, light_every=LIGHT_EVERY, aside=THROW)
