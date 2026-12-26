"""Black Watch, the Government tartan, woven on a hand loom while it is watched, beside the pages it is written down in.

The loom is seen from above, with the weaver at the foot of the picture. From the top: the warp, in the bands of the
pattern; two lease rods that keep its threads in order, and pinned between them a slip with the count of every band
over its own threads; four shafts, each lifting one thread in four by the eye of a heddle; the batten with the reed; the
open shed, where the shuttle goes through under the raised threads and lays a pick; the edge of the cloth, and the cloth.
Each pick is beaten home, the shafts change and the cloth comes on by a thread. Nothing of the pattern is drawn: a thread
has the colour that the count gives its number, down as across, and at every crossing the thread that the shafts leave on
top is the one that is seen. That makes six colours of three.

It begins with a bare warp knotted to a rod. Most of one repeat goes in at a pace no weaver has, then the loom slows to
two picks a second, red linen is run along the threads that the pattern turns about, and what is claimed of the cloth
is worked out from its threads and ticked off in the book. Then a warp of the next shade card, tied on to the end of the
last one thread by thread, comes down through the loom, and the same count is woven in the colours of that card. On the
page and the leaf: the draft on squared paper, whose squares are painted as those picks go in; the nine crossings; the
five shade cards; four cuttings of one cloth that had four names; and the count of the Campbell of Argyll beside it,
which is the same pattern with two of its black lines made yellow and white.

Tartan is the work of the weavers of Scotland and is woven there now. This is the common Government pattern, with its
count as Harriet Douglas printed it in 1949 and its colours as the Scottish Register of Tartans gives its shades. It is
nobody's particular cloth: the loom is a plain one of four shafts with no maker's name, and the cuttings are woven
here by the same rule and are not pictures of the pieces in the collections named beside them.

An artistic piece. The wool, the wood, the steel and the paper are programs that work out how each is made and lit,
from a window up and to the left.

EDIT THESE FIRST
  SETTS: the two counts, a letter for the colour and a number of threads. Everything else follows from them.
  CARDS: the five shade cards, a name and the dyes for black, blue and green.
  START, HELD, RUN: how many picks each stroke of the loom puts in, at first, while it is slow, and between two holds.
  STROKES: strokes of the loom in a second.
  WINDOW: which threads the draft shows, the first of them and how many.
"""

from itertools import groupby

import numpy as np

from sigil import Path, motion, sketch, use_time
from sigil.color import with_alpha as alpha
from sigil.compositor import shader
from sigil.elements import Shadow, box, canvas
from sigil.io import image
from sigil.signals import computed

WIDTH, HEIGHT = 1600, 1536

SETTS = {
    "Black Watch": (("A", "K18 B6 K2 B6 K2 B18 K2 B6 K2 B6 K18"), ("B", "G18 K6 G18"),
                    ("C", "K18 B18 K2 B6 K2 B18 K18"), ("B", "G18 K6 G18")),
    "Campbell Argyll": (("A", "K30 B6 K6 B6 K6 B30 K6 B6 K6 B6 K30"), ("B", "G32 Y6 G32"),
                        ("C", "K30 B30 K6 B6 K6 B30 K30"), ("D", "G32 W6 G32")),
}
CODES = "KBGYW"
YELLOW, WHITE = "#E8C000", "#E5DDD1"
CARDS = [
    ("Modern ordinary", "#101010", "#2C2C80", "#006818"),
    ("Ancient old colours", "#1C1C1C", "#2C4084", "#5C6428"),
    ("Muted", "#1C1714", "#202060", "#3F5642"),
    ("Weathered faded", "#4C3428", "#5F749C", "#767E52"),
    ("Reproduction (Dalgliesh)", "#555A64", "#5C8CA8", "#789484"),
]
PER_INCH = 42            # ends to an inch, and as many picks

STROKES = 2
START = (1, 2, 8, 28, 60, 76, 44, 15, 4)
HELD = 12                # strokes of one pick
RUN = (2, 6, 20, 50, 80, 88, 88, 80, 50, 20, 6, 2)
PER_CARD = HELD + sum(RUN)
EARLY = 60               # picks before a hold is reached by which the next card's warp has come down through the loom
PROVED = len(START) / STROKES

WINDOW = (60, 32)
SQUARE = 9

THREAD = 3               # a thread is three units wide, which is a whole number of pixels, so no false pattern comes up
ENDS = 336

# Where the parts of the loom stand: the web's left edge, the edge of the cloth, the breast beam, the two rods, the four
# shafts, the reed at rest, and the line that the shuttle runs along.
LOOM = (1096, 1172)
WEB, FELL, BEAM = 44, 340, 1105
RODS, SHAFTS, BACK, RACE = (11, 128), (170, 188, 206, 224), 262, 301

YARN = """
const LIGHT = vec3<f32>(-0.44, -0.60, 0.67);

fn linear(color: vec3<f32>) -> vec3<f32> { return pow(max(color, vec3<f32>(0.0)), vec3<f32>(2.2)); }
fn shown(color: vec3<f32>) -> vec3<f32> {
    let held = 1.12 * color / (1.0 + 0.45 * color * color);       // the lightest wool still has its shading
    return pow(clamp(held, vec3<f32>(0.0), vec3<f32>(1.0)), vec3<f32>(1.0 / 2.2));
}
fn turn(value: i32, count: i32) -> i32 { return ((value % count) + count) % count; }

// A length of two-ply worsted: `across` it from -1 to 1, `along` it in threads, how far it leans as it goes `over` and
// under, whether it runs down the cloth or across, and a number of its own.
fn worsted(across: f32, along: f32, over: f32, down: bool, dye: vec3<f32>, own: f32) -> vec3<f32> {
    // The two plies are twisted round one another, and the groove between them winds up the yarn.
    let winds = sin(3.1416 * (along * 0.55 + across * 0.5 + own * 7.0));
    let ply = smoothstep(0.0, 0.55, abs(winds));
    let round = across * 0.88 + 0.16 * winds;
    let bends = over * 0.5;
    let up = sqrt(max(1.0 - round * round - bends * bends, 0.04));
    var facing = vec3<f32>(bends, round, up);
    if down { facing = vec3<f32>(round, bends, up); }
    facing = normalize(facing);
    // Combed fibre lies along the ply, so the yarn is streaked and has a little shine, and no two hanks take the dye alike.
    let fibre = noise(vec2<f32>(across * 2.6 + along * 1.3 + own * 31.0, along * 0.9 - across));
    let hank = exp((chance(vec2<f32>(own * 91.0, 3.0)) - 0.5) * 0.30 + (noise(vec2<f32>(along * 0.05, own * 57.0)) - 0.5) * 0.24);
    let lit = max(dot(facing, LIGHT), 0.0);
    let shine = pow(max(dot(facing, normalize(LIGHT + vec3<f32>(0.0, 0.0, 1.0))), 0.0), 9.0);
    let fuzz = 0.010 + 0.022 * fibre;
    return dye * hank * (0.28 + 1.40 * lit) * (0.45 + 0.55 * ply) * (0.72 + 0.56 * fibre)
         + (vec3<f32>(1.0, 0.96, 0.88) * (0.026 * shine + 0.35 * fuzz * lit)) * (0.4 + 0.6 * ply);
}
"""

# Which thread is over at a crossing, and that thread there. `u` counts ends from the left, `v` picks from the first one up.
TWILL = YARN + """
fn wrapped(value: f32) -> f32 { return value - 4.0 * floor(value / 4.0 + 0.5); }

fn crossing(u: f32, v: f32, warp: vec3<f32>, weft: vec3<f32>) -> vec3<f32> {
    let end = i32(floor(u));
    let pick = i32(floor(v));
    let shaft = turn(end, 4);
    let treadle = turn(pick, 4);
    let side = 2.0 * fract(u) - 1.0;
    let rise = 1.0 - 2.0 * fract(v);
    if shaft == treadle || shaft == (treadle + 1) % 4 {
        let floats = wrapped(v - f32(shaft));
        let dark = (1.0 - 0.62 * pow(abs(floats), 5.0)) * (1.0 - 0.55 * pow(abs(side), 6.0));
        return worsted(side, v, -sin(floats * 1.5708), true, warp, f32(end) * 0.137 + 0.5) * dark;
    }
    let floats = wrapped(u - f32(treadle + 3));
    let dark = (1.0 - 0.62 * pow(abs(floats), 5.0)) * (1.0 - 0.55 * pow(abs(rise), 6.0));
    return worsted(rise, u, sin(floats * 1.5708), false, weft, f32(pick) * 0.173 + 0.2) * dark;
}
"""

WOOD = """
// A plank sawn along a trunk: the rings of its years, cut at a slant, wander where the tree was not straight, each pale in
// spring and hard and dark in summer.
fn plank(along: f32, across: f32, pale: vec3<f32>, dark: vec3<f32>, seed: f32) -> vec3<f32> {
    let bow = (noise(vec2<f32>(along / 210.0, seed)) - 0.5) * 60.0 + (noise(vec2<f32>(along / 60.0, seed + 9.0)) - 0.5) * 8.0;
    let deep = 46.0 + 30.0 * chance(vec2<f32>(seed, 1.0));
    let radius = length(vec2<f32>(across * 1.3 + bow + 20.0 * chance(vec2<f32>(seed, 2.0)), deep + along * 0.018));
    let year = fract(radius / 4.6 + 0.35 * noise(vec2<f32>(radius / 9.0, seed)));
    let summer = smoothstep(0.25, 0.92, year) * (1.0 - smoothstep(0.94, 1.0, year));
    let pore = noise(vec2<f32>(along / 16.0, across * 1.9 + seed * 7.0));
    return mix(pale, dark, 0.75 * summer) * (0.86 + 0.24 * pore) * (0.9 + 0.2 * noise(vec2<f32>(along / 140.0, across / 40.0 + seed)));
}
"""

LOOM_AT_WORK = TWILL + WOOD + """
const PALE = vec3<f32>(0.200, 0.085, 0.038);
const DARK = vec3<f32>(0.075, 0.026, 0.013);

fn shade_of(count: i32) -> i32 { return i32(textureLoad(input0, vec2<i32>(turn(count, i32(params.sett)), 0), 0).r * 255.0 + 0.5); }
fn dyed(card: i32, shade: i32) -> vec3<f32> { return linear(params.dyes[turn(card, 5) * 5 + shade].rgb); }
fn card_at(v: f32) -> i32 { return i32(floor((v + params.early) / params.per_card)); }

// How dark a bar makes what lies under it, as far as its shadow falls.
fn under(y: f32, edge: f32, reach: f32) -> f32 { return 1.0 - 0.72 * step(edge, y) * exp(-(y - edge) / reach); }

// A round rod, or the round edge of a beam, from -1 to 1 across.
fn turned(color: vec3<f32>, across: f32) -> vec3<f32> {
    let facing = vec3<f32>(0.0, across, sqrt(max(1.0 - across * across, 0.0)));
    return color * (0.16 + 1.05 * max(dot(facing, LIGHT), 0.0)) + 0.045 * pow(max(dot(facing, normalize(LIGHT + vec3<f32>(0.0, 0.0, 1.0))), 0.0), 24.0);
}

// One end of the warp that is stretched and not yet woven: its colour, and how much of the place it covers.
fn stretched(x: f32, y: f32, v: f32, raised: f32) -> vec4<f32> {
    let u = (x - params.web.x) / params.thread;
    if u < 0.0 || u >= params.web.y { return vec4<f32>(0.0); }
    let end = i32(floor(u));
    let shaft = turn(end, 4);
    let up = shaft == i32(params.treadle) || shaft == (i32(params.treadle) + 1) % 4;
    if (raised > 0.0) != up { return vec4<f32>(0.0); }
    let side = (2.0 * fract(u) - 1.0) / 0.80;
    if abs(side) > 1.0 { return vec4<f32>(0.0); }
    let uneven = 1.6 * chance(vec2<f32>(f32(end), 8.0));
    let color = worsted(side, v, 0.0, true, dyed(card_at(v + uneven), shade_of(end)), f32(end) * 0.137 + 0.5);
    // A new warp is tied to the end of the old one, a knot to every end.
    let from_knot = v + params.early - params.per_card * round((v + params.early) / params.per_card) + uneven;
    let tied = step(params.early, v);
    let knot = tied * smoothstep(1.5, 0.3, abs(from_knot));
    let hollow = tied * smoothstep(1.2, 1.8, from_knot) * smoothstep(2.8, 1.9, from_knot);
    return vec4<f32>(color * (1.0 + 0.7 * knot) * (1.0 - 0.6 * hollow) + 0.008 * knot, smoothstep(1.0, 0.78, abs(side)));
}

fn shuttle(p: vec2<f32>) -> vec4<f32> {
    let q = p - params.shuttle.xy;
    let half = params.shuttle.zw;
    let along = q.x / half.x;
    if abs(along) >= 1.0 { return vec4<f32>(0.0); }
    let wide = half.y * (1.0 - pow(abs(along), 3.4));
    let across = q.y / max(wide, 0.01);
    if abs(across) >= 1.0 { return vec4<f32>(0.0); }
    var color = turned(plank(q.x * 0.8, q.y, vec3<f32>(0.62, 0.36, 0.13), vec3<f32>(0.33, 0.15, 0.045), 5.0), across);
    // Steel at both tips, to part the threads.
    let tip = smoothstep(0.86, 0.875, abs(along));
    color = mix(color, turned(vec3<f32>(0.36, 0.37, 0.39), across), tip);
    // In the middle a hollow, and in it the pirn, wound with the colour of this pick.
    let eye = max(abs(q.x) - 41.0, 0.0);
    let hollow = length(vec2<f32>(eye / 7.0, q.y / (half.y * 0.66)));
    if hollow < 1.0 {
        color *= 0.16 + 0.3 * smoothstep(0.1, 0.95, q.y / (half.y * 0.66));
        let cone = half.y * (0.52 - 0.0035 * (q.x + 41.0) * params.way);
        let yarn = q.y / cone;
        if abs(yarn) < 1.0 && abs(q.x) < 38.0 {
            let wound = worsted(2.0 * fract((q.x + q.y * 0.35) / 2.6) - 1.0, q.y / 2.6, 0.0, true, dyed(card_at(params.picks), i32(params.weft)), 0.3);
            color = wound * (0.45 + 0.9 * sqrt(1.0 - yarn * yarn) - 0.35 * yarn);
        }
    }
    return vec4<f32>(color, 1.0);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    let fell = params.fell;
    let web = params.web.x;
    let wide = params.web.y * params.thread;

    // Over the breast beam the cloth goes round, so that more of it is seen in less room.
    var lies = p.y;
    var leans = 0.0;
    if p.y > params.beam {
        leans = asin(clamp((p.y - params.beam) / 82.0, 0.0, 1.0));
        lies = params.beam + 82.0 * leans;
    }
    let v = params.picks - (lies - fell) / params.thread;
    let u = (p.x - web) / params.thread;

    // The floor of the shed, far below, and the two sides of the loom.
    let board = floor(p.x / 118.0);
    var color = plank(p.y, p.x - board * 118.0, PALE, DARK, board) * 0.10 * smoothstep(0.0, 3.0, abs(p.x - (board + 0.5) * 118.0 - 57.0));
    let side = select(p.x - 0.0, params.size.x - p.x, p.x > params.size.x / 2.0);
    if side < 31.0 {
        color = plank(p.y, side * 1.1, PALE, DARK, 40.0 + step(500.0, p.x)) * (0.75 + 0.55 * smoothstep(3.0, 0.0, abs(side - 28.0)));
        color *= smoothstep(31.0, 30.0, side) ;
    } else {
        color *= 0.55 + 0.45 * smoothstep(31.0, 44.0, side);
    }
    if p.y > params.beam - 26.0 {
        let out = (p.y - params.beam + 26.0) / 108.0;
        color = turned(plank(p.x, p.y, PALE, DARK, 71.0), 1.6 * out - 0.8);
        // Worn smooth where the cloth has run.
        color *= 1.0 + 0.3 * smoothstep(web - 30.0, web + 20.0, p.x) * smoothstep(web + wide + 30.0, web + wide - 20.0, p.x);
    }

    if p.y < fell {
        // The shed: half of the ends stand up out of the other half between the lease rods and the fell.
        let ramp = select((p.y - params.rods.y) / (params.shafts.x - params.rods.y), (fell - p.y) / (fell - params.shafts.w), p.y > 200.0);
        let opened = clamp(ramp, 0.0, 1.0) * params.open;
        let middle = web + wide / 2.0;
        let nearer = 1.0 + 0.003 * opened;
        let above = stretched(middle + (p.x - middle) / nearer, p.y, v, 1.0);
        let below = stretched(middle + (p.x - middle) * nearer, p.y, v, -1.0);
        // The upper sheet shades the lower one, more the wider the shed is.
        let shaded = stretched(middle + (p.x + 5.0 * opened - middle) / nearer, p.y + 6.0 * opened, v, 1.0).a;
        color *= mix(1.0, 0.5, step(web - 4.0, p.x) * step(p.x, web + wide + 4.0));
        color = mix(color, below.rgb * (1.0 - 0.34 * opened - 0.38 * shaded * opened), below.a);
        let apart = p - params.shuttle.xy;
        let cast_by = shuttle(p - vec2<f32>(5.0, 8.0)).a;
        color *= 1.0 - 0.6 * cast_by;
        // The pick runs from the edge of the cloth to the shuttle, and lies slack until the reed takes it home.
        let ends = params.trail;
        let share = (p.x - ends.x) / select(ends.z - ends.x, 1.0, abs(ends.z - ends.x) < 1.0);
        if share > 0.0 && share < 1.0 {
            let lay = mix(ends.y, ends.w, share) + 5.0 * sin(share * 3.1416) * params.slack;
            let across = (p.y - lay) / 1.7;
            if abs(across) < 1.0 {
                color = worsted(across, p.x / 3.0, 0.0, false, dyed(card_at(params.picks), i32(params.weft)), 0.77) * 1.25;
            }
        }
        let boat = shuttle(p);
        color = mix(color, boat.rgb, boat.a);
        color = mix(color, above.rgb * (1.0 + 0.22 * opened), above.a);

        // Two rods keep the cross: what goes over the first goes under the second.
        for (var rod = 0; rod < 2; rod++) {
            let across = (p.y - params.rods[rod]) / 4.5;
            color *= under(p.y, params.rods[rod] + 4.5, 5.0);
            if abs(across) < 1.0 && p.x > 14.0 && p.x < params.size.x - 14.0 {
                let end = i32(floor(u));
                let thread = 2.0 * fract(u) - 1.0;
                let over = turn(end + rod, 2) == 0 && u > 0.0 && u < params.web.y && abs(thread) < 0.8;
                let wood = turned(plank(p.x, p.y, vec3<f32>(0.36, 0.23, 0.11), vec3<f32>(0.19, 0.10, 0.04), 12.0 + f32(rod)), across);
                let end_shade = vec3<f32>(1.0) * (0.65 + 0.6 * sqrt(1.0 - across * across));
                color = select(wood, worsted(thread / 0.8, v, across * 0.8, true, dyed(card_at(v), shade_of(end)), f32(end) * 0.137 + 0.5) * end_shade, over);
            }
        }
        // Four shafts. Each end goes through the eye of one heddle, on the shaft that its number has.
        for (var shaft = 0; shaft < 4; shaft++) {
            let lifted = f32(shaft == i32(params.treadle) || shaft == (i32(params.treadle) + 1) % 4) * params.open;
            // The first shaft is the nearest to the weaver.
            let y = params.shafts[3 - shaft] - 3.5 * lifted;
            let down = p.y - y;
            color *= 1.0 - (0.45 + 0.2 * lifted) * step(4.0, down) * exp(-(down - 4.0) / (4.0 + 5.0 * lifted));
            if p.x > web - 26.0 && p.x < web + wide + 26.0 {
                let end = i32(floor(u));
                if u > 0.0 && u < params.web.y && turn(end, 4) == shaft && down > 3.0 && down < 12.5 {
                    // A heddle of cotton twine, tied off in a loop that the end is drawn through.
                    let twine = abs(2.0 * fract(u) - 1.0);
                    let eye = length(vec2<f32>((fract(u) - 0.5) * 3.0, (down - 9.6) * 0.8));
                    let cord = max(step(twine, 0.42) * step(down, 8.4), step(0.75, eye) * step(eye, 1.75));
                    color = mix(color, vec3<f32>(0.62, 0.56, 0.43) * (0.75 + 0.35 * lifted), cord);
                }
                if abs(down) < 4.2 {
                    let lath = plank(p.x, down + 20.0 * f32(shaft), vec3<f32>(0.30, 0.17, 0.075), vec3<f32>(0.15, 0.070, 0.026), 21.0 + f32(shaft));
                    color = lath * (0.62 + 0.30 * lifted + 0.5 * smoothstep(-2.6, -4.0, down)) * smoothstep(4.2, 3.4, abs(down));
                }
            }
        }
        // The batten swings the reed, a comb with two ends to a dent, and carries the rail the hand is laid to.
        let off = p.y - params.reed;
        color *= under(p.y, params.reed, 9.0);
        if off > -6.0 && off < 0.0 && u > -3.0 && u < params.web.y + 3.0 {
            let dent = abs(fract(u / 2.0) - 0.5) * 2.0;
            color = mix(color * 0.7, vec3<f32>(0.40, 0.42, 0.45) * (0.7 + 0.4 * smoothstep(-6.0, 0.0, off)), smoothstep(0.70, 0.82, dent));
        }
        let rail = (off + 17.0) / 11.0;
        if abs(rail) < 1.0 {
            color = turned(plank(p.x * 0.35, off * 1.4, PALE * 1.3, DARK * 1.2, 33.0), rail * 0.86);
        }
    } else if v >= 0.0 {
        let past = max(-u, u - params.web.y);
        if past < 0.0 {
            let end = i32(floor(u));
            let pick = i32(floor(v));
            color = crossing(u, v, dyed(card_at(v), shade_of(end)), dyed(card_at(v), shade_of(pick)));
            // Red linen, run along each thread that the pattern turns about: four threads over and three under.
            for (var line = 0; line < 2; line++) {
                let along = select(u, v, line == 0);
                let beside = select(v, u, line == 0);
                let off = beside - params.pivots.x - params.pivots.y * round((beside - params.pivots.x) / params.pivots.y);
                let stitch = (fract(along / 7.0) - 0.5) * 7.0;
                let sewn = f32(v < params.sewn.y && along < params.sewn.x * select(params.web.y, params.sewn.y, line == 0));
                let over = max(1.0 - stitch * stitch / 4.4, 0.0) * sewn;
                color *= 1.0 - 0.5 * f32(over > 0.0) * smoothstep(1.3, 0.4, abs(off - 0.4));
                if over > 0.0 && abs(off) < 0.5 * sqrt(over) {
                    color = worsted(off * 2.0 / sqrt(over), along, stitch * 0.3, line == 0, vec3<f32>(0.36, 0.030, 0.020), 0.9);
                }
            }
        } else if past < 0.75 {
            // The selvedge, where the pick turns back.
            let pair = floor(v / 2.0) * 2.0 + 1.0;
            let turned_back = length(vec2<f32>(past / 0.72, v - pair));
            if turned_back < 1.0 { color = worsted(turned_back, v, 0.0, true, dyed(card_at(v), shade_of(i32(pair))), pair * 0.173); }
        }
        // It hangs between the reed and the beam in a slack of its own, tightest down the middle.
        let slack = noise(vec2<f32>(p.x / 170.0, v / 46.0)) - noise(vec2<f32>((p.x + 14.0) / 170.0, (v - 6.0) / 46.0));
        color *= 1.0 + 1.1 * slack;
        color *= under(p.y, params.reed, 9.0);
        color *= max(cos(leans) - 0.62 * sin(leans), 0.05);
    } else if max(-u, u - params.web.y) < 5.0 {
        // Where the web begins: the ends are knotted in bunches round a rod, and cords draw that to the beam.
        let bunch = (fract(u / 14.0) - 0.5) * 14.0;
        let gathered = mix(1.0, 0.16, smoothstep(0.0, -7.0, v));
        let number = floor(u / 14.0) * 14.0 + bunch / gathered + 7.0;
        let tied = u > 0.0 && u < params.web.y;
        if tied && v > -9.0 && abs(bunch / gathered) < 7.0 {
            let end = i32(floor(number));
            color = worsted(2.0 * fract(number) - 1.0, v, 0.0, true, dyed(0, shade_of(end)), f32(end) * 0.137 + 0.5) * (0.7 + 0.3 * gathered);
        }
        let cord = bunch * 3.0 / 1.5;
        if tied && v < -9.0 && abs(cord) < 1.0 {
            color = worsted(cord, v * 1.4, 0.0, true, vec3<f32>(0.45, 0.37, 0.25), 0.4) * max(cos(leans) - 0.5 * sin(leans), 0.05);
        }
        let rod = (v + 10.5) / 1.7;
        color *= under(-v, 12.2, 2.0);
        if abs(rod) < 1.0 { color = turned(vec3<f32>(0.17, 0.16, 0.155), -rod); }
        let knot = length(vec2<f32>(bunch / 1.9, (v + 7.6) / 1.5));
        if tied && knot < 1.0 {
            let end = i32(floor(u / 14.0) * 14.0 + 7.0 + bunch * 2.0);
            color = worsted(fract(bunch * 1.6 + v * 0.7) * 2.0 - 1.0, bunch - v, knot * 0.6, true, dyed(0, shade_of(end)), 0.6) * (1.25 - 0.6 * knot * knot);
        }
    }
    // The window is up and to the left.
    let window = 1.16 - 0.52 * length((p - vec2<f32>(180.0, 260.0)) / vec2<f32>(1500.0, 1500.0));
    return vec4<f32>(shown(color * window), 1.0);
}
"""


def threads(sett):
    """Every thread of one repeat in turn, as a place in ``CODES``."""
    runs = [run for _, unit in sett for run in unit.split()]
    return np.repeat([CODES.index(run[0]) for run in runs], [int(run[1:]) for run in runs])


def runs(row):
    """Threads counted off as they are written down: a letter and a number for each band."""
    return [(CODES[code], len(list(band))) for code, band in groupby(row)]


def mirrors(sett):
    """The places that the sett reads the same both ways from."""
    away = np.arange(len(sett))
    return [int(axis) for axis in away if (sett[(axis + away) % len(sett)] == sett[(axis - 1 - away) % len(sett)]).all()]


def table(sett):
    """A sett as a row of texels, for the programs to look a thread up in."""
    return image(np.stack([sett, sett * 0, sett * 0], -1).astype(np.uint8)[None])


THREADS = {name: threads(sett) for name, sett in SETTS.items()}
TABLES = {name: table(sett) for name, sett in THREADS.items()}
WATCH, ARGYLL = THREADS.values()
PIVOTS = (mirrors(WATCH)[0], mirrors(WATCH)[1] - mirrors(WATCH)[0])      # the first, and how far to the next
DYES = [color for _, black, blue, green in CARDS for color in (black, blue, green, YELLOW, WHITE)]


def beaten(stroke):
    """How many picks are in the cloth before a stroke of the loom, and how many that stroke puts in."""
    if stroke < len(START):
        return sum(START[:stroke]), START[stroke]
    rounds, stroke = divmod(stroke - len(START), HELD + len(RUN))
    before = sum(START) + rounds * PER_CARD
    return (before + stroke, 1) if stroke < HELD else (before + HELD + sum(RUN[:stroke - HELD]), RUN[stroke - HELD])


def loom(time):
    """The loom at a time: how far one stroke of it has got, and every part of it where that puts it."""
    stroke, part = divmod(time * STROKES, 1)
    before, picks = beaten(int(stroke))
    last = before + picks - 1
    # One pick goes in as the reed comes home; where a stroke stands for many, the cloth runs on through all of it.
    running = motion.clamp((picks - 1) / 8)
    beaten_in = motion.smoothstep(0.72, 0.84, part) * (1 - running) + part * running
    shed = motion.smoothstep(0, 0.12, part) * (1 - motion.smoothstep(0.7, 0.86, part))
    beat = motion.smoothstep(0.62, 0.78, part) * (1 - motion.smoothstep(0.80, 0.97, part))
    reed = BACK + (FELL - BACK) * beat

    # The shuttle is thrown from the left on an even stroke and back on an odd one, and its yarn runs out behind it.
    rightward = int(stroke) % 2 == 0
    flown = motion.smoothstep(0.12, 0.62, part)
    shuttle = -90 + (LOOM[0] + 180) * (flown if rightward else 1 - flown)
    left, right = WEB, WEB + ENDS * THREAD
    if part <= 0.13:
        trail = (0, 0, 0, 0)
    elif flown == 1:
        trail = (left, max(reed + 1, RACE), right, max(reed + 1, RACE))
    elif rightward:
        trail = (left, FELL, min(shuttle, right), RACE)
    else:
        trail = (max(shuttle, left), RACE, right, FELL)

    return shader(
        LOOM_AT_WORK, TABLES["Black Watch"], size=LOOM, sett=len(WATCH), dyes=DYES, per_card=PER_CARD, early=EARLY,
        thread=THREAD, web=(WEB, ENDS), fell=FELL, beam=BEAM, rods=RODS, shafts=SHAFTS, picks=before + picks * beaten_in,
        treadle=last % 4, weft=int(WATCH[last % len(WATCH)]), open=shed, reed=reed, shuttle=(shuttle, RACE, 74, 10.5),
        way=1 if rightward else -1, trail=trail, slack=1 - motion.smoothstep(0.62, 0.7, part),
        pivots=PIVOTS, sewn=(motion.clamp((time - PROVED) / 1.6), sum(START)),
    )


# What lies beside the loom: a page, and a leaf below it. The loom stands over them and throws its shadow on them.

PAGE = (1096, 0, 504, HEIGHT)
LEAF = (0, 1172, 1096, HEIGHT - 1172)
FLAT = (0.01, 0.01)     # nothing stands over it
PAPER_COLOR, INK, PRINT, RED = "#e9dfc6", "#2b1d14", "#26211d", "#9a2f22"
PRINTED, OLDSTYLE, ROUND = "Bodoni 72", "Bodoni 72 Oldstyle", "Snell Roundhand"

# A cutting of the cloth, its edges cut to teeth so that it cannot ravel; or, with a warp and a weft of one colour, a patch.
CUTTING = TWILL + """
fn thread_of(count: i32) -> i32 { return i32(textureLoad(input0, vec2<i32>(turn(count, i32(params.sett)), 0), 0).r * 255.0 + 0.5); }
fn teeth(along: f32) -> f32 { return 2.6 * abs(fract(along / 5.2) - 0.5) * 2.0; }

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    let inside = min(min(p.x - teeth(p.y), params.size.x - p.x - teeth(p.y + 1.0)), min(p.y - teeth(p.x), params.size.y - p.y - teeth(p.x + 2.0)));
    let kept = smoothstep(0.0, 0.5, inside);
    let u = params.first.x + p.x / params.thread;
    let v = params.first.y + (params.size.y - p.y) / params.thread;
    var warp = params.warp.rgb;
    var weft = params.weft.rgb;
    if params.sett > 0.0 {
        warp = params.dyes[thread_of(i32(floor(u)))].rgb;
        weft = params.dyes[thread_of(i32(floor(v)))].rgb;
    }
    // Fluff stands out along the cut, and the cloth is thinnest there.
    let color = crossing(u, v, linear(warp), linear(weft)) * (0.72 + 0.28 * smoothstep(0.0, 3.0, inside));
    return vec4<f32>(shown(color) * kept, kept);
}
"""

# Yarn wound on a stiff card, a turn for every thread of the sett.
WOUND = YARN + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let u = uv.x * params.sett;
    let end = i32(floor(u));
    let shade = i32(textureLoad(input0, vec2<i32>(end, 0), 0).r * 255.0 + 0.5);
    let side = 2.0 * fract(u) - 1.0;
    let round = abs(uv.y * 2.0 - 1.0);
    let turns = 1.0 - 0.72 * pow(round, 9.0);
    let color = worsted(side, uv.y * params.size.y / params.size.x * params.sett, 0.25 * (uv.y - 0.5), true, linear(params.dyes[shade].rgb), f32(end) * 0.137);
    return vec4<f32>(shown(color * turns * (1.0 - 0.45 * pow(abs(side), 5.0))), 1.0);
}
"""

# Rag paper off a mould: it is thinner over every wire, so the light comes through it in close lines with a wider one across.
SHEET = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size + params.at;
    let wander = 1.6 * (noise(p * 0.02) - 0.5);
    let wires = 0.5 + 0.5 * cos((p.y + wander) * 6.2832 / 2.5);
    let chain = exp(-pow((fract((p.x + wander) / 58.0) - 0.5) * 58.0 / 0.9, 2.0));
    let tooth = 0.6 * noise(p * 1.1) + 0.4 * noise(p * 0.45 + 40.0) - 0.5;
    var color = params.paper.rgb * (1.0 + 0.022 * (wires - 0.5) + 0.020 * chain + 0.030 * tooth);
    // Here and there a thread of the rag was not beaten out.
    let cell = floor(p / 37.0);
    let from_hair = p - (cell + 0.3 + 0.4 * vec2<f32>(chance(cell), chance(cell + 5.0))) * 37.0;
    let lies = 6.2832 * chance(cell + 11.0);
    let along = from_hair.x * cos(lies) + from_hair.y * sin(lies);
    let beside = from_hair.y * cos(lies) - from_hair.x * sin(lies) - 0.05 * along * along * (chance(cell + 17.0) - 0.5) * 2.4;
    let hair = step(0.72, chance(cell + 23.0)) * smoothstep(0.35, 0.1, abs(beside)) * smoothstep(2.0, 0.0, abs(along) - 1.0 - 5.0 * chance(cell + 31.0));
    color -= vec3<f32>(0.055, 0.065, 0.07) * hair;
    // Thumbs have turned it by its outer corner.
    let q = (params.size - uv * params.size) / 90.0;
    color *= 1.0 - params.thumbed * vec3<f32>(0.05, 0.065, 0.085) * exp(-length(q));
    // What stands higher, up and to the left of it, throws its shadow on it.
    let from_left = uv.x * params.size.x / params.high.x;
    let from_top = uv.y * params.size.y / params.high.y;
    let shadow = max(1.0 - smoothstep(0.0, 1.2, from_left), 1.0 - smoothstep(0.0, 1.2, from_top));
    color *= 1.0 - vec3<f32>(0.62, 0.66, 0.69) * shadow;
    return vec4<f32>(color, 1.0);
}
"""


def sheet(x, y, width, height, high=FLAT, thumbed=0, paper=PAPER_COLOR):
    return shader(SHEET, size=(width, height), at=(x, y), high=high, thumbed=thumbed, paper=paper)


def cutting(pen, sett, x, y, width, height, first, card=0, thread=2, turned=0, pair=None):
    """A cutting of a sett pasted down, its first end and pick at the lower left; or a patch of one warp and one weft."""
    _, *dyes = CARDS[card]
    dyes = [*dyes, YELLOW, WHITE]
    warp, weft = pair or (0, 0)
    with pen.state():
        pen.translate(x + width / 2, y + height / 2)
        pen.rotate(turned)
        with pen.layer(shadow=(1.4, 2.0, 1.6, "#2a1a0ca0")):
            pen.image(shader(CUTTING, TABLES[sett], size=(width, height), sett=0 if pair else len(THREADS[sett]), dyes=dyes, thread=thread,
                             first=first, warp=dyes[warp], weft=dyes[weft]), -width / 2, -height / 2, width, height)


def printed(pen, words, x, y, size, align="left", family=PRINTED, spacing=0.0, style="normal", weight=400, color=PRINT, width=None, **more):
    pen.no_stroke()
    pen.fill(color)
    pen.text_align(align)
    return pen.text(words, x, y, width, font_family=family, font_size=size, letter_spacing=spacing, font_style=style, font_weight=weight, **more)


def hand(pen, words, x, y, size, align="left", color=INK):
    """A line written with a steel pen: it is dipped every few words, so the ink begins dark and pales until the next dip."""
    pen.text_align("left")
    words = words.split(" ")
    laid = [pen.text_layout(word, font_family=ROUND, font_size=size, font_weight=700, letter_spacing=0.15) for word in words]
    gap = size * 0.27
    x -= (sum(word.width for word in laid) + gap * (len(laid) - 1)) * {"left": 0, "center": 0.5, "right": 1}[align]
    pen.no_stroke()
    for index, (word, line) in enumerate(zip(words, laid)):
        dip = (index * 0.29 + len(word) * 0.17 + y * 0.013) % 1
        pen.fill(alpha(color, 0.98 - 0.20 * dip))
        pen.text(word, x, y + 0.03 * size * 3 * (dip - 0.5), font_family=ROUND, font_size=size, font_weight=700, letter_spacing=0.15)
        x += line.width + gap
    return x - gap


def ruled(pen, *ends, color=PRINT, width=0.6):
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    for x0, y0, x1, y1 in ends:
        pen.line(x0, y0, x1, y1)


def heading(pen, words, x, y, width):
    """A printed heading between two rules."""
    ruled(pen, (x, y - 15, x + width, y - 15), width=1.3)
    ruled(pen, (x, y - 12.4, x + width, y - 12.4), (x, y + 6, x + width, y + 6), width=0.4)
    printed(pen, words, x, y, 11, spacing=1.0, weight=700)


def tick(pen, x, y, size, part=1.0):
    """A check in red ink, as much of it as is made."""
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_linecap("round")
    down, up = min(part * 3, 1), max(part * 1.5 - 0.5, 0)
    pen.stroke_width(size * 0.16)
    pen.line(x, y, x + size * 0.32 * down, y + size * 0.42 * down)
    if up:
        pen.stroke_width(size * 0.10)
        pen.line(x + size * 0.32, y + size * 0.42, x + size * (0.32 + 0.75 * up), y + size * (0.42 - 1.25 * up))


# What is claimed of the cloth is worked out from its threads.


def over(ends, picks):
    """Where the warp is on top: end j hangs on shaft j mod 4, and pick i lifts the shafts i mod 4 and the next."""
    shaft, treadle = np.arange(ends)[None] % 4, np.arange(picks)[:, None] % 4
    return (shaft == treadle) | (shaft == (treadle + 1) % 4)


def longest(row):
    """The longest run of true in a row that repeats."""
    twice, run, most = np.tile(row, 2), 0, 0
    for up in twice:
        run = run + 1 if up else 0
        most = max(most, run)
    return most


def seen(sett):
    """How many colours stand in the cloth: every pair of threads that meets, whichever of the two is on top."""
    return len({frozenset((warp, weft)) for warp in set(sett.tolist()) for weft in set(sett.tolist())})


def shares(name):
    counts = [sum(int(run[1:]) for run in unit.split()) for _, unit in SETTS[name]]
    return np.array(counts), np.array(counts) / sum(counts)


def proofs():
    (units, share), (_, other) = shares("Black Watch"), shares("Campbell Argyll")
    first, second = mirrors(WATCH)
    up = over(8, 8)
    warp, weft = max(longest(column) for column in up.T), max(longest(~row) for row in up)
    count = np.bincount(WATCH, minlength=5)
    edges = np.concatenate([[0], np.flatnonzero(np.diff(WATCH)) + 1, [len(WATCH)]])
    at = (np.arange(256) + 0.5) * len(WATCH) / 256
    covering = ((at[:, None] >= edges[:-1]) & (at[:, None] < edges[1:])).sum(1)
    faults = int((np.multiply.outer(covering, covering) != 1).sum())
    drift = 100 * abs(share - other).max()
    angle = np.degrees(np.arctan2(PER_INCH, PER_INCH))
    return [
        ("Sett closes", " + ".join(map(str, units)) + " ends", f"{units.sum()}", units.sum() == len(WATCH)),
        ("Reflective", f"mirrors at thread {first}, {second}", f"gap {second - first}", 2 * (second - first) == len(WATCH)),
        ("2/2 balance", "longest float, warp & weft", f"{warp} & {weft}", warp == weft == 2),
        ("Thread ratio", f"K {count[0]} : B {count[1]} : G {count[2]}, blue is", "a third", 3 * count[1] == len(WATCH)),
        ("Colour law", "3 threads, n(n+1)/2 colours", f"{seen(WATCH)}", seen(WATCH) == 6),
        ("Exact cover", f"{at.size ** 2:,} samples, gaps + overlaps", f"{faults}", faults == 0),
        ("Campbell Argyll", f"{len(ARGYLL)} ends, 5 threads, colours", f"{seen(ARGYLL)}", seen(ARGYLL) == 15),
        ("Unit drift", "Black Watch to Argyll, A B C D", f"{drift:.2f} %", drift < 1),
        ("Twill angle", f"{PER_INCH} epi = {PER_INCH} ppi", f"{angle:.0f}°", angle == 45),
        ("Sett width", f"{len(WATCH)} ends / {PER_INCH} epi", f"{len(WATCH) / PER_INCH * 25.4:.1f} mm", len(WATCH) == 6 * PER_INCH),
    ]


PROOFS = proofs()

# The slip with the count, pinned across the warp between the rods.

SLIP = (24, 25, 1048, 90)


def count_slip(pen):
    """The whole count over its own threads, and half of it, which is all that a weaver needs."""
    left = WEB - SLIP[0]
    rng = np.random.default_rng(207)
    said = hand(pen, "\u201cThe DNA of a tartan.\u201d", left, 16, 16)
    printed(pen, "— SCOTTISH REGISTER OF TARTANS, ON THE THREADCOUNT", said + 8, 15, 8, spacing=0.7)
    at = 0
    units = SETTS["Black Watch"] * 2
    for index, (letter, unit) in enumerate(units):
        began = at
        for run in unit.split():
            wide = int(run[1:])
            across = min(wide, ENDS - at)
            if across <= 0:
                break
            wash(pen, left + at * THREAD, 22, across * THREAD, 13, CARDS[0][1 + CODES.index(run[0])], rng)
            middle = left + (at + across / 2) * THREAD
            printed(pen, run if wide > 2 else run[1:], middle, 46, 10 if wide > 6 else 8.4, align="center", family=OLDSTYLE, color=INK if index < 4 else alpha(INK, 0.55))
            at += wide
        if began < ENDS:
            stop = min(at, ENDS)
            x0, x1 = left + began * THREAD + 2, left + stop * THREAD - 2
            ruled(pen, (x0, 53, x1, 53), (x0, 50, x0, 53), color=alpha(PRINT, 0.8), width=0.5)
            if stop == at:
                ruled(pen, (x1, 50, x1, 53), color=alpha(PRINT, 0.8), width=0.5)
                printed(pen, f"{letter} {at - began}", x0 + 0.27 * (x1 - x0), 65, 10, align="center", spacing=0.5, weight=700)
    first, half = PIVOTS
    a, b = left + first * THREAD, left + (first + half) * THREAD
    ruled(pen, (a + 3, 71, b - 3, 71), color=INK, width=0.6)
    printed(pen, "HALF-SETT", a + 8, 85, 7.6, spacing=0.6)
    printed(pen, half_count(), a + 58, 85, 12, family=OLDSTYLE, spacing=0.1, color=INK)
    for x, lean in ((9, 0.5), (SLIP[2] - 15, -0.35)):
        # A steel pin at each end, down through the slip and up again.
        for y in (22, 66):
            ruled(pen, (x + 1.5, y + 2, x + 1.5 + 13 * lean, y + 17), color="#0000004d", width=1.2)
            ruled(pen, (x, y, x + 13 * lean, y + 15), color="#8d9095", width=1.0)
            ruled(pen, (x - 0.3, y, x - 0.3 + 6 * lean, y + 7), color="#e9ecee", width=0.4)
            pen.no_stroke()
            pen.fill("#b9bcc0")
            pen.circle(x, y, 1.7)
    whole = left + len(WATCH) * THREAD
    printed(pen, f"{len(WATCH)} ENDS, THE WHOLE COUNT", whole - 6, 84, 7.5, align="right", spacing=0.6)
    ruled(pen, (whole, 18, whole, 88), color=INK, width=0.8)


def half_count():
    """The count from one pivot to the other, each pivot halved and marked with a stroke, as registers write it."""
    first, half = PIVOTS
    run = WATCH[first:first + half]
    (head, most), *middle, (tail, least) = runs(run)
    between = " ".join(f"{code}{count}" for code, count in middle)
    return f"{head}/{most} {between} {tail}/{least}" + f" = {half} = {len(WATCH)} / 2"


def wash(pen, x, y, width, height, color, rng, inset=0.5):
    """A square filled with a brush of body colour, which dries darkest where it stopped."""
    left, top, right, bottom = x + inset, y + inset, x + width - inset, y + height - inset
    corners = np.array([(left, top), (right, top), (right, bottom), (left, bottom)]) + rng.uniform(-0.45, 0.45, (4, 2))
    pen.fill(alpha(color, rng.uniform(0.76, 0.92)))
    pen.stroke(alpha(color, 0.8))
    pen.stroke_width(0.7)
    pen.polygon(corners)


def pivots(pen, part):
    """The two threads that the count turns about, marked in red."""
    left = WEB - SLIP[0]
    for index, name in enumerate(("B/9", "B/3", "B/9")):
        across = motion.clamp(part * 3 - index)
        if across > 0:
            x = left + (PIVOTS[0] + PIVOTS[1] * index) * THREAD
            ruled(pen, (x, 19, x, 19 + 19 * min(across * 3, 1)), (x, 50, x, 50 + 38 * across), color=alpha(RED, 0.9), width=1.3)
            if across > 0.9 and index < 2:
                hand(pen, f"Pivot {name}", x + (-5 if index == 0 else 5), 82, 12, align="right" if index == 0 else "left", color=RED)


# The page of the pattern book.

LEFT, COLUMN = 28, 452
DRAFT = (LEFT + 48, 244)


def page(pen):
    ruled(pen, (LEFT, 24, LEFT + COLUMN, 24), width=2)
    ruled(pen, (LEFT, 28, LEFT + COLUMN, 28), (LEFT, 78, LEFT + COLUMN, 78), width=0.5)
    printed(pen, "BLACK WATCH (GOVERNMENT)", LEFT + COLUMN / 2, 64, 30, align="center", spacing=0.3, weight=700)
    entries = [("STA", "207", 0, 0, 90), ("STWR", "207", 98, 0, 96), ("SRT", "277", 202, 0, 82), ("TARTAN DATE", "01/01/1739", 292, 0, 160),
               ("CATEGORY", "Military", 0, 22, 194), ("DESIGNER", "Unknown", 202, 22, 250)]
    for label, entry, x, y, width in entries:
        said = printed(pen, label, LEFT + x, 98 + y, 8, spacing=0.8)
        pen.stroke_dasharray((0.8, 1.8))
        ruled(pen, (LEFT + x + said.width + 4, 100 + y, LEFT + x + width, 100 + y), width=0.7)
        pen.stroke_dasharray(None)
        hand(pen, entry, LEFT + x + said.width + 9, 97 + y, 17)
    ticket = ["WORSTED WOOL · 2/2 BALANCED TWILL · STRAIGHT DRAW",
              f"{len(WATCH)} ENDS AT {PER_INCH} EPI = {len(WATCH) / PER_INCH:.2f} IN SETT = {len(WATCH) / PER_INCH * 25.4:.1f} MM",
              "KILTING CLOTH 10 / 13 / 16 OZ · REGIMENTAL WORSTED ~21 OZ",
              "SAMPLE: SCOTTISH TARTANS AUTHORITY, SCARLETT COLLECTION",
              "OLDEST DATED: COCKBURN COLLECTION, MITCHELL LIBRARY, GLASGOW"]
    for line, words in enumerate(ticket):
        printed(pen, words, LEFT + COLUMN / 2, 142 + 14 * line, 9, align="center", spacing=0.75)
    heading(pen, "THE DRAFT · 4 SHAFTS, 2/2 TWILL, TROMP AS WRIT", LEFT, 226, COLUMN)
    first, count = WINDOW
    side = SQUARE * (count + 5)
    x, y = DRAFT
    for word, at, down, align in (("Threading", x - 5, y + 32, "right"), ("Drawdown", x - 5, y + 200, "right"),
                                  ("Tie-up", x + side + 27, y + 32, "left"), ("Treadling", x + side + 27, y + 200, "left")):
        hand(pen, word, at, down, 10.8, align=align)
    within = " ".join(f"{code}{number}" for code, number in runs(WATCH[first:first + count]))
    printed(pen, f"ENDS {first + 1}–{first + count} OF THE SETT ({within}), SQUARED AGAINST THEMSELVES, A SQUARE TO A THREAD",
            LEFT + COLUMN / 2, 616, 7.4, align="center", spacing=0.45)

    heading(pen, "THE THIRD COLOURS · WARP ACROSS, WEFT DOWN", LEFT, 646, COLUMN)
    for row in range(3):
        printed(pen, CODES[row], LEFT + 6, 691 + 52 * row, 13, align="center", weight=700)
        printed(pen, CODES[row], LEFT + 42 + 52 * row, 666, 13, align="center", weight=700)
        for column in range(3):
            cutting(pen, "Black Watch", LEFT + 18 + 52 * column, 671 + 52 * row, 48, 48, (0, 0), thread=8, pair=(column, row))
    x = LEFT + 188
    printed(pen, "EACH PATCH IS 6 × 6 THREADS.", x, 676, 8.6, spacing=0.7)
    printed(pen, "THE BLENDS ARE WOVEN, NOT MIXED.", x, 690, 8.6, spacing=0.7, weight=700)
    hand(pen, "n = 3, so 3 solid + 3 blend = 6 = n(n+1)/2", x, 712, 14)
    printed(pen, "A tartan has six colours from three threads because the blend is spatial: at 42 ends per inch the eye does the mixing, "
                 "not the dyer.", x, 740, 15.5, family=OLDSTYLE, style="italic", width=COLUMN - 188, line_height=1.28)

    heading(pen, "ONE THREAD COUNT, FIVE SHADE CARDS", LEFT, 856, COLUMN)
    printed(pen, "SCOTTISH REGISTER OF TARTANS", LEFT + COLUMN, 856, 7.6, align="right", spacing=0.6)
    for index, (name, *_) in enumerate(CARDS):
        cutting(pen, "Black Watch", LEFT + 92 * index, 870, 84, 84, (44, 44), card=index, thread=1.5, turned=0.012 * ((index * 7) % 5 - 2))
        first_word, _, rest = name.partition(" ")
        hand(pen, first_word, LEFT + 92 * index + 42, 971, 13, align="center")
        hand(pen, rest, LEFT + 92 * index + 42, 985, 11.5, align="center")

    heading(pen, "WORKED OUT FROM THE THREADS, NOT ASSERTED", LEFT, 1020, COLUMN)
    lines = [(LEFT, 1050 + 26 * row, LEFT + COLUMN, 1050 + 26 * row) for row in range(len(PROOFS))]
    ruled(pen, *lines, color="#6f8fa6b0", width=0.6)
    ruled(pen, *((x, 1026, x, 1050 + 26 * (len(PROOFS) - 1)) for x in (LEFT + 112, LEFT + 346, LEFT + 420, LEFT + 422.4)), color="#b0503fb0", width=0.6)
    for row, (name, how, value, _) in enumerate(PROOFS):
        y = 1045 + 26 * row
        printed(pen, name.upper(), LEFT + 2, y, 8.6, spacing=0.6)
        hand(pen, how, LEFT + 119, y - 1, 14)
        hand(pen, value, LEFT + 414, y - 1, 14.5, align="right")

    printed(pen, "\u201cThe perfect balance of the weaving — exactly as many weft shots per inch as there are warp ends, to give a "
                 "45-degree twill angle — is of utmost importance in producing a true Tartan, as each of the color blocks must be squared "
                 "in its proper succession.\u201d", LEFT, 1312, 16.5, family=OLDSTYLE, style="italic", width=COLUMN, line_height=1.26)
    printed(pen, "— Harriet C. Douglas, Scotch Tartan Setts, Shuttle-Craft Guild, 1949", LEFT + COLUMN, 1406, 11.5, align="right", family=OLDSTYLE)
    ruled(pen, (LEFT, 1432, LEFT + COLUMN, 1432), width=0.5)
    colophon = ["SETT AFTER H. C. DOUGLAS, SCOTCH TARTAN SETTS, SHUTTLE-CRAFT GUILD, 1949", f"{len(WATCH)} ENDS · 2/2 TWILL, STRAIGHT DRAW",
                "PALETTE: SCOTTISH REGISTER OF TARTANS COLOUR SHADES", f"{len(WATCH) ** 2:,} CELLS, NONE AUTHORED"]
    for line, words in enumerate(colophon):
        printed(pen, words, LEFT + COLUMN / 2, 1452 + 14 * line, 8.4, align="center", spacing=0.7)
    ruled(pen, (LEFT, 1508, LEFT + COLUMN, 1508), width=2)


def point_paper(pen):
    """Squared paper, printed in brown with every fourth line heavier, cut out and pasted in."""
    _, count = WINDOW
    side = SQUARE * (count + 5) + 22
    x, y = DRAFT
    with pen.layer(shadow=(1.2, 1.8, 1.4, "#2a1a0c90")):
        pen.image(sheet(x, y, side, side, paper="#e6d5a4"), x, y, side, side)
    x, y = x + 11, y + 11
    for heavy in (False, True):
        steps = [step for step in range(count + 6) if ((step % 4 == 0 if step < 5 else (step - 5) % 4 == 0) == heavy)]
        end = SQUARE * (count + 5)
        ruled(pen, *((x + (count + 5 - step) * SQUARE, y, x + (count + 5 - step) * SQUARE, y + end) for step in steps),
              *((x, y + step * SQUARE, x + end, y + step * SQUARE) for step in steps), color="#a0683cb0" if heavy else "#a0683c70", width=0.8 if heavy else 0.4)
    first, _ = WINDOW
    rng = np.random.default_rng(1949)
    ink = CARDS[0][1]
    for end in range(count):
        # The first shaft hangs nearest the weaver, so it is the lowest row; the first pick is the lowest row of all.
        color = CARDS[0][1 + WATCH[first + end]]
        wash(pen, x + end * SQUARE, y + (3 - (first + end) % 4) * SQUARE, SQUARE, SQUARE, color, rng)
        wash(pen, x + (count + 1 + (first + end) % 4) * SQUARE, y + (4 + count - end) * SQUARE, SQUARE, SQUARE, color, rng)
    for treadle in range(4):
        for shaft in (treadle, (treadle + 1) % 4):
            wash(pen, x + (count + 1 + treadle) * SQUARE, y + (3 - shaft) * SQUARE, SQUARE, SQUARE, ink, rng)


def drawdown(pen, rows):
    """The cloth on squared paper, a row painted for every pick that is in: the colour of whichever thread is on top."""
    first, count = WINDOW
    x, y = DRAFT[0] + 11, DRAFT[1] + 11
    up = over(first + count, first + count)
    rng = np.random.default_rng(277)
    for row in range(rows):
        for end in range(count):
            top = WATCH[first + end] if up[first + row, first + end] else WATCH[first + row]
            wash(pen, x + end * SQUARE, y + (4 + count - row) * SQUARE, SQUARE, SQUARE, CARDS[0][1 + top], rng)


# The leaf below the loom, with the cuttings.


def leaf(pen):
    x, width = WEB, ENDS * THREAD
    heading(pen, "THE COCKBURN COLLECTION, 1810–15 · ONE CLOTH, FOUR LABELS", x, 34, width)
    for index, (label, turned) in enumerate((("Campbell Argyll", -0.010), ("Grant", 0.008), ("Munro", -0.004), ("Sutherland", 0.012))):
        cutting(pen, "Black Watch", x + 205 * index, 50, 188, 110, (34 + 5 * index, 40 + 3 * index), turned=turned)
        hand(pen, label, x + 205 * index + 94, 178, 18, align="center")
    cutting(pen, "Campbell Argyll", x + 820, 50, 188, 110, (150, 358), turned=-0.007)
    hand(pen, "Campbell of Argyll", x + 820 + 94, 178, 18, align="center", color=RED)
    printed(pen, "\u201cThe Cockburn Collection (1810-15) includes four specimens of the Government tartan labelled; ‘Campbell Argyll’, "
                 "‘Grant’, ‘Munro’ and ‘Sutherland’.\u201d — Scottish Register of Tartans, registration note, SRT 277",
            x, 200, 14, family=OLDSTYLE, style="italic", width=780, line_height=1.25)
    printed(pen, f"{len(ARGYLL)} ends: the Government sett with its two black centre-lines recoloured YELLOW and WHITE.",
            x + 820, 194, 11.5, family=OLDSTYLE, width=190, line_height=1.2)
    heading(pen, "THE SAME SETT, TWICE · EACH NORMALISED TO ITS OWN TOTAL, UNIT FOR UNIT", x, 256, width)
    bars = (("Black Watch", 268), ("Campbell Argyll", 318))
    for name, y in bars:
        sett = THREADS[name]
        with pen.layer(shadow=(1.2, 1.8, 1.4, "#2a1a0c90")):
            pen.image(shader(WOUND, TABLES[name], size=(width, 22), sett=len(sett), dyes=DYES[:5]), x, y, width, 22)
    (_, share), (_, other) = shares("Black Watch"), shares("Campbell Argyll")
    ends, others = np.cumsum([0, *share]), np.cumsum([0, *other])
    ruled(pen, *((x + a * width, 292, x + b * width, 316) for a, b in zip(ends, others)), color=INK, width=0.7)
    for index, letter in enumerate(("A", "B", "C", "B & D")):
        printed(pen, letter, x + width * (ends[index] + ends[index + 1]) / 2, 309, 12, align="center", weight=700)
    printed(pen, f"BLACK WATCH {len(WATCH)}", x + 8, 301, 7.6, spacing=0.7)
    printed(pen, f"CAMPBELL ARGYLL {len(ARGYLL)}", x + 8, 314, 7.6, spacing=0.7)
    # The overchecks are ringed.
    pen.no_fill()
    pen.stroke(alpha(RED, 0.9))
    pen.stroke_width(1.5)
    for name, y in bars:
        counts, _ = shares(name)
        for middle in (counts[0] + counts[1] / 2, sum(counts[:3]) + counts[3] / 2):
            pen.ellipse(x + width * middle / sum(counts), y + 11, 16, 16)
    drift = 100 * abs(share - other).max()
    printed(pen, f"UNIT FRACTIONS AGREE TO {drift:.2f} % · IDENTICAL STRUCTURE, RUN FOR RUN · DIFFERENT NUMBERS · THE OVERCHECKS ARE RINGED",
            x + width / 2, 355, 8, align="center", spacing=0.7)


def ring(x, y, across, down):
    """A ring drawn once round by hand, which does not close on itself."""
    turn = np.linspace(-0.6, 6.0, 60)
    swell = 1 + 0.05 * np.sin(turn * 1.5) + 0.012 * turn
    return Path.polygon(np.stack([x + across * swell * np.cos(turn), y + down * swell * np.sin(turn)], -1), False)


def placed(corner, *drawings, **declared):
    """A thing at its left, top, width and height, with drawings on it, each kept until something it reads has changed."""
    left, top, width, height = corner
    return box(*(canvas(drawing, position="absolute", inset=0) for drawing in drawings),
               position="absolute", left=left, top=top, width=width, height=height, **declared)


@sketch(size=(WIDTH, HEIGHT), capture_at=7.2, pixel_ratio=2, tags=("Patterns/Tiling",))
def black_watch():
    """The loom at work, and the slip, the page and the leaf that follow what it has woven."""
    time = use_time()
    picks = computed(lambda: beaten(int(time() * STROKES))[0])
    painted = computed(lambda: max(0, min(picks() - WINDOW[0], WINDOW[1])))
    turned = computed(lambda: motion.clamp((time() - PROVED) / 0.7))
    proved = computed(lambda: motion.clamp((time() - PROVED - 0.4) / (0.2 * len(PROOFS))) * len(PROOFS))
    card = computed(lambda: int((picks() + EARLY) // PER_CARD) % len(CARDS))

    def ticks(pen):
        for row, (*_, holds) in enumerate(PROOFS):
            part = motion.clamp(proved() - row)
            if part > 0 and holds:
                tick(pen, LEFT + 430, 1038 + 26 * row, 13, part)

    def marked(pen):
        """A ring of red pencil round the name of the shade that is on the loom."""
        pen.no_fill()
        pen.stroke(alpha(RED, 0.85))
        pen.stroke_width(1.5)
        pen.path(ring(LEFT + 42 + 92 * card(), 973, 46, 17))

    return box(
        placed((0, 0, *LOOM), background=computed(lambda: loom(time()))),
        placed(SLIP, count_slip, lambda pen: pivots(pen, turned()), background=sheet(*SLIP),
               box_shadow=Shadow(2, 4, 5, color="#000000a0")),
        placed(PAGE, page, point_paper, lambda pen: drawdown(pen, painted()), marked, ticks,
               background=sheet(*PAGE, high=(13, FLAT[1]), thumbed=1)),
        placed(LEAF, leaf, background=sheet(*LEAF, high=(FLAT[0], 13))),
    )
