"""What becomes of the plate: smoked, drawn on, bitten, inked, wiped, and printed on damp paper.

The plate is copper under a skin of wax that candle smoke has made black. A needle takes the wax off and the copper shines
through, so on the plate the picture stands the wrong way round and in light on dark: the darkest corner of the library is where
the most copper shows. Acid deepens what is bare. The wax is cleaned off, ink is dabbed over everything and wiped from the face
of the plate by hand, and what stays in the lines comes off on the paper, which is then turned over.

Nothing here is uneven without a cause. A dabber is a ball of wool in leather, and it lays ink in round prints of its own size, row
after row and then once more between them, a thin coat and a full one. The hand goes over the plate in so many strokes, each of
which leaves a film as streaked as the palm is and pushes what it takes before it, to a ridge at its own end. The roller is held at
its two ends and gives in the middle, so there it presses less, and lines come off narrower, not paler, for ink is there or it is
not. What was scored for the setting-out holds a little ink and shows where nothing was cut through it. The paper is made on wires,
and where a hollow of it lies over a line that is hardly pressed, no ink reaches it. And with every print the plate is worn by a
little.
"""

from math import pi, sin

import numpy as np

PRESS = """
fn hash(p: vec2<f32>) -> f32 { var q = fract(p * vec2(0.1031, 0.1030) + 0.137); q += dot(q, q.yx + 33.33); return fract((q.x + q.y) * q.y * 7.31 + q.x); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p); let f = fract(p); let u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
fn in_plate(p: vec2<f32>) -> f32 { let q = min(p - params.copper.xy, params.copper.zw - p); return min(q.x, q.y); }

// What of the plate is cut at a place by now, and how long ago. Places are those of the print.
struct Cut { deep: f32, scored: f32, fresh: f32, open: f32 };
fn cut_at(p: vec2<f32>, now: f32) -> Cut {
    let uv = p / params.sheet;
    let lines = sample(input0, uv).rgb; let hours = sample(input1, uv).rgb * params.work; let words = sample(input2, uv);
    let r = p - params.middle.xy; let ring = length(r) < params.middle.z + 4.0;
    let turn = fract(atan2(r.y, r.x) / 6.2831853 + 0.25);
    let lettered = select(params.lettered.x + (params.lettered.y - params.lettered.x) * uv.x, params.lettered.x - 2.0 + 2.6 * turn, ring);
    let age = vec4(now) - vec4(hours, lettered);
    let done = smoothstep(vec4(0.0), vec4(0.06), age) * step(vec4(hours, 0.0), vec4(params.work * 0.995));
    let all_ = vec4(lines, words.g) * done;
    let deep = max(max(all_.x, all_.y), max(all_.z, all_.w));
    let new_ = all_ * exp(-max(age, vec4(0.0)) * 5.0);
    let far = length(r) / 1150.0;
    let scored = words.r * smoothstep(far, far + 0.04, now / params.scored);
    return Cut(deep, scored, max(max(new_.x, new_.y), max(new_.z, new_.w)), words.b);
}

// The ink that a dabber has laid, thin the first time and full the second, and whether it has been at a place at all. ``done`` is how far
// the work is, from the far side to the near one.
const ROUND = 88.0;
fn dabbed(p: vec2<f32>, done: f32) -> vec2<f32> {
    var bare = 1.0; var been = 0.0;
    let columns = ceil(params.sheet.x / ROUND) + 1.0; let rows = ceil(params.sheet.y / ROUND) + 1.0;
    let ragged = 7.0 * (noise(p * 0.055) - 0.5) + 9.0 * (noise(p * 0.24 + 4.0) - 0.5);
    let grain = vec2(p.x * 0.80 - p.y * 0.60, p.x * 0.60 + p.y * 0.80);
    let leather = noise(grain * 0.40) * 0.40 + noise(p * 0.93 + 9.0) * 0.35 + noise(grain * 1.9 + 3.0) * 0.25;
    for (var coat = 0; coat < 2; coat++) {
        let shifted = p / ROUND + 0.5 * f32(coat); let cell = floor(shifted);
        for (var y = -1.0; y <= 1.0; y += 1.0) { for (var x = -1.0; x <= 1.0; x += 1.0) {
            let one = cell + vec2(x, y);
            let along = select(one.x, columns - 1.0 - one.x, fract(one.y * 0.5) > 0.25);
            let turn = (one.y * columns + along) / (rows * columns);
            let since = done * 2.0 - f32(coat) - turn;
            if (since < 0.0) { continue; }
            let centre = (one + 0.5 + 0.20 * (vec2(hash(one + 3.0 * f32(coat)), hash(one.yx + 17.0 + f32(coat))) - 0.5) - 0.5 * f32(coat)) * ROUND;
            let off = length(p - centre) - ROUND * 0.76 + ragged;
            let within = smoothstep(1.6, -1.6, off);
            // More is left at the rim of a print, where the leather lifts last, and at first the grain of it shows.
            let laid = within * (select(0.36, 0.86, coat == 1) + 0.20 * smoothstep(-6.0, -1.0, off)) * select(0.35 + 0.65 * smoothstep(0.26, 0.52, leather), 1.0, coat == 1);
            bare *= 1.0 - clamp(laid, 0.0, 1.0); been = max(been, within);
        } }
    }
    return vec2(1.0 - bare, been);
}

// What a palm leaves on the plate once so many strokes have gone over it, from all the ink there was to a film; and in the second place
// how high what it pushed stands there.
fn wiped(p: vec2<f32>, now: f32) -> vec2<f32> {
    var film = 1.0; var ridge = 0.0; let firm = f32(params.strokes_count) - 5.0;
    for (var k = 0u; k < params.strokes_count; k++) {
        let stroke = params.strokes[k]; let begun = f32(k) * params.wipes.x; let own = f32(k) * 7.0;
        if (now < begun) { break; }
        let way = vec2(cos(stroke.z), sin(stroke.z)); let r = p - stroke.xy;
        let s = dot(r, way); let v = (dot(r, vec2(-way.y, way.x)) + 60.0 * (s / stroke.w) * (s / stroke.w)) / params.wipes.z;  // the forearm turns about the elbow
        if (abs(s) > stroke.w + 60.0 || abs(v) > 1.06) { continue; }
        // The skin is in furrows, which run the way that the hand does: ink goes through them and stays in streaks, at the front as well.
        let furrow = noise(vec2(v * 17.0 + own, s * 0.002)) * 0.35 + noise(vec2(v * 95.0 + own, s * 0.006)) * 0.65;
        let ends = 15.0 * (noise(vec2(v * 38.0 + own, 2.0)) - 0.5) + 9.0 * (noise(vec2(v * 6.0 + own, 3.0)) - 0.5);
        let front = min(-stroke.w + (now - begun) / params.wipes.y * stroke.w * 2.6, stroke.w) - 26.0 * v * v + ends;  // the heel of the hand is behind its middle
        let ahead = s - front;
        let side = smoothstep(1.0, 0.965, abs(v) + 0.09 * (noise(vec2(s * 0.012, v * 40.0 + own)) - 0.5));
        let through = smoothstep(2.5, -2.5, ahead) * smoothstep(-stroke.w - 8.0, -stroke.w + 8.0, s + ends) * side;
        let left = select(0.03 + 0.42 * smoothstep(0.52, 0.86, furrow), 0.012 + 0.11 * smoothstep(0.45, 0.85, furrow), f32(k) >= firm);
        let taken = film;
        film = mix(film, max(left * smoothstep(0.0, 0.3, film + 0.1), film * 0.06), through); ridge = ridge * (1.0 - through);
        let pushed = smoothstep(10.0, 4.0, ahead) * smoothstep(-2.0, 1.0, ahead) * side * smoothstep(0.02, 0.25, taken + 0.6 * smoothstep(0.35, 0.75, furrow));
        film = max(film, pushed * select(0.85, 0.30, f32(k) >= firm)); ridge = max(ridge, pushed);
    }
    return vec2(film, ridge);
}

const LIGHT = vec3<f32>(-0.55, -0.62, 0.56);

// The plate as it lies on the press, the wrong way round.
fn copper(at: vec2<f32>, state: vec4<f32>, now: f32) -> vec3<f32> {
    let p = vec2(params.sheet.x - at.x, at.y);
    let inside = in_plate(p);
    // The bed is iron with a cloth on it.
    let weave = 0.5 + 0.25 * sin(at.x * 2.1) * sin(at.y * 2.1) + 0.25 * noise(at * 0.7);
    var bed = vec3(0.105, 0.108, 0.105) * (0.75 + 0.5 * weave);
    bed *= 1.0 - 0.55 * smoothstep(26.0, 0.0, -in_plate(p + vec2(9.0, -11.0)));
    if (inside < -1.0) { return bed; }
    let one = cut_at(p, now);
    let step_ = 0.6;
    let a = cut_at(p + vec2(step_, 0.0), now).deep; let b = cut_at(p - vec2(step_, 0.0), now).deep; let c = cut_at(p + vec2(0.0, step_), now).deep; let d = cut_at(p - vec2(0.0, step_), now).deep;
    let slope = vec2(b - a, c - d);                          // the plate is seen reversed, so across it the slope is too
    let glow = 0.62 + 0.46 * exp(-dot((at - vec2(560.0, 330.0)) / vec2(1150.0, 900.0), (at - vec2(560.0, 330.0)) / vec2(1150.0, 900.0)) * 1.2);
    // Copper as it was polished, along its length.
    let brushed = noise(vec2(at.x * 0.012, at.y * 2.3)) * 0.6 + noise(vec2(at.x * 0.05, at.y * 6.0)) * 0.4;
    let bare = vec3(0.80, 0.46, 0.30) * (0.80 + 0.26 * brushed);
    // The smoke lies thicker where the candle was held longer.
    let soot = noise(at * 0.006 + 3.0) * 0.6 + noise(at * 0.021) * 0.4;
    let black = vec3(0.030, 0.026, 0.024) * (0.7 + 1.1 * soot) + vec3(0.020, 0.017, 0.014) * brushed;
    let facing = clamp(0.62 + dot(slope, LIGHT.xy) * 0.75, 0.10, 1.5);
    let shine = vec3(1.0, 0.63, 0.41) * (0.55 + 0.75 * facing) + vec3(0.42, 0.34, 0.26) * pow(max(facing - 0.55, 0.0), 2.0);
    // state: how much of the wax is there, how far the acid is, how far the inking, how far the wiping.
    let waxed = clamp(state.x, 0.0, 1.0);
    let ground = mix(mix(black, shine * 0.85, min(one.scored * 1.7, 1.0) * 0.62), shine, one.deep) + vec3(1.0, 0.86, 0.62) * one.fresh * 0.9;
    var acid = ground;
    if (state.y > 0.0) {                                     // where acid takes copper there are bubbles on the lines
        let cell = floor(at / 3.4); let spot = length(fract(at / 3.4) - 0.5 - 0.3 * (vec2(hash(cell), hash(cell + 9.0)) - 0.5));
        let here = cut_at(vec2(params.sheet.x - (cell.x + 0.5) * 3.4, (cell.y + 0.5) * 3.4), now).deep;
        let ripe = step(hash(cell + 3.0 + floor(now * 7.0 + hash(cell) * 7.0)), 0.13) * step(0.35, here);
        acid = mix(ground, ground * vec3(0.58, 0.80, 0.84) + vec3(0.0, 0.016, 0.018), 0.75);
        acid += ripe * vec3(0.34, 0.46, 0.44) * smoothstep(0.42, 0.30, spot) * (0.35 + 0.65 * smoothstep(0.12, 0.34, spot));
        acid = mix(ground, acid, clamp(state.y, 0.0, 1.0));
    }
    // Clean, every line is a furrow with a lit side and a dark one.
    let clean = bare * (1.0 - 0.72 * one.deep) + bare * dot(slope, LIGHT.xy) * 0.8 - bare * 0.10 * one.scored;
    var color = mix(clean, acid, waxed);
    if (state.z > 0.0) {
        let coat = dabbed(p, state.z); let palm = select(vec2(1.0, 0.0), wiped(p, state.w), state.w > 0.0);
        let film = coat.x * palm.x;
        // Wet ink shines where it is turned to the window, over each line that it lies in, in the grain of the leather and on what is pushed up.
        let around = vec2(1.5, 0.0); let peel = vec2(noise(at * 0.33) - noise(at * 0.33 + around), noise(at * 0.33 + 5.0) - noise(at * 0.33 + 5.0 + around.yx));
        let bump = slope * 0.45 + peel * 0.30 * film + 0.55 * (noise(at * 0.16) - 0.5) * palm.y;
        let pane = (at.x * 0.55 + at.y - 980.0) / 330.0;
        let gleam = pow(clamp(0.52 + dot(bump, LIGHT.xy) + 0.16 * exp(-pane * pane), 0.0, 1.0), 6.0);
        let ink = vec3(0.026, 0.023, 0.022) + vec3(0.40, 0.41, 0.42) * gleam * (0.35 + 0.65 * film);
        // The lines are full before the face is covered, and stay so when that is wiped.
        let held = max(pow(film, 0.7), one.deep * params.held * coat.y);
        color = mix(color, ink, held);
    }
    color = color * glow;
    let edge = smoothstep(7.0, 0.0, inside);
    let lip = dot(normalize(vec2(select(1.0, -1.0, at.x < params.sheet.x / 2.0) * step(min(at.x, params.sheet.x - at.x) - params.copper.x, 7.0), select(1.0, -1.0, at.y < params.sheet.y / 2.0) * step(min(at.y, params.sheet.y - at.y) - params.copper.y, 7.0)) + vec2(0.0001)), LIGHT.xy);
    color = mix(color, vec3(0.62, 0.35, 0.22) * (0.7 + 0.8 * lip), edge * 0.85);
    return mix(bed, max(color, vec3(0.0)), clamp(inside + 1.0, 0.0, 1.0));
}

// The height of the paper, as the wires of the mould and the felt left it.
fn tooth(p: vec2<f32>) -> f32 {
    let wires = 0.5 + 0.5 * sin(p.y * 2.9 + 0.7 * noise(p * 0.02)); let chains = exp(-pow((fract(p.x / 61.0 + 0.2) - 0.5) * 61.0 / 1.3, 2.0));
    return noise(p * 0.85) * 0.45 + noise(p * 1.9 + 7.0) * 0.30 + wires * 0.20 + chains * 0.18;
}

// The print, or with ``back`` the other side of the sheet.
fn paper(p: vec2<f32>, back: bool, pressed: f32) -> vec3<f32> {
    let inside = in_plate(p);
    let within = smoothstep(-1.5, 1.5, inside) * pressed;
    let rough = tooth(p); let rough_x = tooth(p + vec2(0.7, 0.0)); let rough_y = tooth(p + vec2(0.0, 0.7));
    let grain = vec2(rough - rough_x, rough - rough_y) * mix(0.20, 0.09, within);  // under the plate the paper is pressed flat
    var tone = 1.0 + dot(grain, vec2(1.0, 1.0)) * 0.55 + 0.012 * (noise(p * 0.004) - 0.5) * 2.0;
    // The edge of the plate stands in the paper.
    let across = vec2(min(p.x - params.copper.x, 0.0) + max(p.x - params.copper.z, 0.0), min(p.y - params.copper.y, 0.0) + max(p.y - params.copper.w, 0.0));
    let gap = min(min(abs(p.x - params.copper.x) + 1.0e3 * step(20.0, abs(across.y)), abs(p.x - params.copper.z) + 1.0e3 * step(20.0, abs(across.y))), 1.0e3);
    let side = exp(-pow((p.x - params.copper.x) / 3.2, 2.0)) - exp(-pow((p.x - params.copper.z) / 3.2, 2.0));
    let ends = exp(-pow((p.y - params.copper.y) / 3.2, 2.0)) - exp(-pow((p.y - params.copper.w) / 3.2, 2.0));
    let along_y = step(params.copper.y - 3.0, p.y) * step(p.y, params.copper.w + 3.0); let along_x = step(params.copper.x - 3.0, p.x) * step(p.x, params.copper.z + 3.0);
    tone += (side * along_y + ends * along_x) * pressed * select(-0.13, 0.13, back);
    var color = vec3(0.925, 0.893, 0.815) * tone;
    if (back) {
        let through = sample(input0, p / params.sheet); let dark = max(max(through.r, through.g), through.b);
        return color * (1.0 - 0.055 * dark * within);
    }
    // How hard the roller pressed here: it bends between its ends, and the cloth is firm at the edge of the plate.
    let share = p.y / params.sheet.y * 2.0 - 1.0;
    let hard = 1.0 - params.gives * (1.0 - share * share) + 0.10 * exp(-max(inside, 0.0) / 22.0) + 0.06 * (noise(p * 0.010 + 5.0) - 0.5);
    let one = cut_at(p, 1.0e4); let beside = cut_at(p - vec2(0.55, 0.0), 1.0e4); let beyond = cut_at(p + vec2(0.55, 0.0), 1.0e4);
    // A line gives a narrower print where it is pressed less, and after many prints; what is there of it is black.
    let full = (one.deep * 2.0 + beside.deep + beyond.deep) / 4.0;
    let holds = smoothstep(0.0, 0.62, one.deep - 0.30 * (1.0 - hard) - params.worn);
    let film = wiped(p, 1.0e4).x;
    let missed = smoothstep(0.02, 0.10, rough - 0.66 - 0.36 * hard * full) * (1.0 - smoothstep(0.75, 1.0, full) * 0.7);
    // Where the palm goes across a line it draws a little ink out over its edge.
    let drawn = max(beside.deep, beyond.deep) * (1.0 - one.deep) * 0.16 * smoothstep(0.03, 0.12, film);
    let ink = clamp(holds * (1.0 - missed) + 0.46 * one.open, 0.0, 1.0);
    let toned = clamp(film * 0.62 * hard + drawn + one.scored * 0.13, 0.0, 1.0) * within * (1.0 - 0.35 * rough);
    color = mix(color, color * vec3(0.52, 0.49, 0.44), toned);
    color = mix(color, vec3(0.066, 0.057, 0.050) + 0.030 * rough, ink * within * 0.97);
    // The number of the print, in pencil.
    let pencil = sample(input3, p / params.sheet).r * smoothstep(0.30, 0.62, rough + 0.12);
    return mix(color, vec3(0.36, 0.35, 0.35), pencil * 0.75);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.sheet;
    let turn = params.turning.x; let lift = params.turning.y;
    var color = vec3(0.0);
    var bare = true; var spot = vec2(0.0); var back = true; var light = 1.0;
    if (turn >= 0.0) {
        // The sheet is lifted by one side and turned over, and bends as it comes.
        let centre = params.sheet / 2.0; let r = at - centre;
        let bent = turn + 0.42 * sin(turn) * r.x / centre.x;
        let c = cos(bent); let s = sin(bent); let far = 4200.0;
        let x = r.x * far / (c * far + r.x * s + select(-0.001, 0.001, c >= 0.0)); let y = r.y * (far - x * s) / far;
        let scale = 1.0 - 0.02 * lift;
        spot = vec2(x, y - params.turning.z) * scale;
        let half_ = centre + 14.0;
        bare = abs(spot.x) > half_.x || abs(spot.y) > half_.y || x * c * r.x < 0.0;
        back = c >= 0.0;
        spot = vec2(centre.x - spot.x, centre.y + spot.y);
        light = 1.0 - 0.34 * abs(s) * mix(0.35, 1.0, smoothstep(-0.8, 0.8, r.x / centre.x * sign(c))) - select(0.0, 0.05, back);
    }
    if (bare) {
        color = copper(at, params.state, params.now);
        if (turn >= 0.0) {                                   // under the sheet
            let r = abs(at - params.sheet / 2.0 - vec2(20.0, 26.0) * lift);
            let wide = params.sheet.x / 2.0 * abs(cos(turn));
            color *= 1.0 - 0.5 * smoothstep(90.0, 0.0, r.x - wide) * (1.0 - 0.3 * lift);
        }
    } else {
        let gone = params.turning.w * params.sheet.x;        // where the roller is
        let pressed = smoothstep(-6.0, 6.0, gone - at.x);
        color = paper(spot, back, select(1.0, pressed, turn == 0.0)) * light;
        if (turn == 0.0 && gone > -200.0 && gone < params.sheet.x + 200.0) {
            // The roller, iron, with the light along its top.
            let v = (at.x - gone) / 96.0;
            if (abs(v) < 1.0) {
                let round_ = sqrt(1.0 - v * v);
                color = vec3(0.17, 0.175, 0.18) * (0.25 + 0.9 * round_ * clamp(0.75 - 0.6 * v, 0.0, 1.3)) + vec3(0.55, 0.56, 0.57) * exp(-pow((v + 0.42) / 0.10, 2.0)) * 0.55 + 0.03 * (noise(vec2(v * 30.0, at.y * 0.7)) - 0.5);
            } else { color *= 1.0 - 0.6 * exp(-(abs(v) - 1.0) * 5.0); }
        }
    }
    let fine = hash(floor(uv * frame.resolution)) - 0.5;
    return vec4(color + fine / 255.0, 1.0);
}
"""


def strokes(sheet, count, seed):
    """The way a hand goes over the plate: strokes that lean as a forearm does, in rows from the far side, and the last few along
    the length. Each is its middle, the way it goes and half its length."""
    chance = np.random.default_rng(seed)
    width, height = sheet
    made = []
    rows = max(int(round((count * height / width) ** 0.5)), 1)
    columns = -(-count // rows)
    for row in range(rows):
        for column in range(columns):
            x, y = (column + 0.5) / columns * width, (row + 0.5) / rows * height
            turn = -0.45 + 0.35 * sin(row * 2.1) + chance.uniform(-0.22, 0.22) + (pi if (row + column) % 2 else 0)
            made.append((x + chance.uniform(-40, 40), y + chance.uniform(-40, 40), turn, 0.80 * width / columns + chance.uniform(0, 60)))
    for row in range(5):                                     # the last go the length of the plate, and overlap
        y = (row + 0.5) / 5 * height
        made.append((width / 2 + chance.uniform(-60, 60), y, chance.uniform(-0.07, 0.07) + (pi if row % 2 else 0), width * 0.56))
    return made
