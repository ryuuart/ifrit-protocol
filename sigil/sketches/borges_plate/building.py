"""The library as a ray goes through it: the measures of the building, and the program that follows a look, or the light of a
lamp, from room to room until something stops it.

Rooms are alike, so a ray needs one room, one hall and one stair, and to know which of them it is in. In a place of its own the
row goes along x, y is up from the floor and z goes away from the eye, with the middle of the well at nought. The section, the
view down the well and every shadow are asked of this one program, so that one lamp lights all three.
"""

# What a ray can be stopped by. ``SOLID`` is what the section cuts through, and ``LAMP`` the glass of one.
NAMES = ("NOTHING", "SOLID", "BOARDS", "CEILING", "EDGE", "BOOKS", "CASE", "WALL", "PASSAGE", "PASSAGE_TOP", "BACK", "GLASS", "CLOSET", "SHAFT", "TREAD", "NEWEL",
         "RAIL", "LAMP", "FACING")


def measures(of):
    """The building's numbers for the program, from the one place where they are worked out."""
    first, last = of.closet + 0.10, of.closet + 0.10 + 2 * of.stair
    numbers = dict(REACH=of.reach, CASES=of.reach - of.deep, WELL=of.well, RIM=of.rim, HIGH=of.high, FLOOR=of.floor, STOREY=of.storey, PITCH=of.pitch, HALL=of.hall, DOOR=of.door,
                   CUT=of.cut, RAILS=of.rail, STAIR=of.stair, SHAFT_AT=(first + last) / 2, CLOSET_A=0.09, CLOSET_B=of.closet + 0.01, GLASS_A=last + 0.10, GLASS_B=of.hall - 0.08,
                   GLOBE=of.globe, RISE=of.rise, BOARD=of.board, PLINTH=of.plinth, PAGE=of.page[1], RUN=of.run, BOOK=of.run / 32, LAMP_X=of.lamps[0][2], LAMP_Y=of.lamps[0][1],
                   LAMP_Z=of.lamps[0][0], LUMENS=of.lumens, NARROW=of.at_cut)
    return "".join(f"const {name}: f32 = {float(value):.6f};\n" for name, value in numbers.items()) + "".join(f"const {name}: i32 = {index};\n" for index, name in enumerate(NAMES))


RAYS = """
const NEVER = 1.0e9;
const TREADS = 13.0;
const SLANT = 0.8660254;

// Where a ray was stopped: how far on, by what, in which room of the row and on which floor, which part of that; the way it
// faces; two ways to go on it at right angles, and how far along them it is, in metres of the room.
struct Hit { far: f32, what: i32, room: vec2<f32>, part: f32, faces: vec3<f32>, along: vec3<f32>, up: vec3<f32>, at: vec2<f32> };

fn bar(o: vec3<f32>, d: vec3<f32>, a: vec3<f32>, b: vec3<f32>, wide: f32) -> f32 {
    let ba = b - a; let oa = o - a;
    let baba = dot(ba, ba); let bard = dot(ba, d); let baoa = dot(ba, oa); let rdoa = dot(d, oa); let oaoa = dot(oa, oa);
    let k = baba - bard * bard;
    let h = baba * rdoa - baoa * bard;
    let c = baba * oaoa - baoa * baoa - wide * wide * baba;
    let under = h * h - k * c;
    if (under < 0.0 || k < 1.0e-9) { return NEVER; }
    let t = (-h - sqrt(under)) / k;
    let y = baoa + t * bard;
    if (t > 0.0005 && y > 0.0 && y < baba) { return t; }
    return NEVER;
}
fn ball(o: vec3<f32>, d: vec3<f32>, c: vec3<f32>, wide: f32) -> f32 {
    let oc = o - c; let b = dot(oc, d); let under = b * b - dot(oc, oc) + wide * wide;
    if (under < 0.0) { return NEVER; }
    let t = -b - sqrt(under);
    return select(NEVER, t, t > 0.0005);
}
// How far out of the middle a place is, as six sides count it.
fn six(p: vec2<f32>) -> f32 { let q = abs(p); return max(q.x, 0.5 * q.x + SLANT * q.y); }
fn side_of(k: i32) -> vec3<f32> { let turn = f32(k) * 1.0471976; return vec3(cos(turn), 0.0, sin(turn)); }

fn trace(from_: vec3<f32>, d: vec3<f32>, within: i32, limit: f32, bare: bool) -> Hit {
    var hit = Hit(NEVER, NOTHING, vec2(0.0), 0.0, -d, vec3(1.0, 0.0, 0.0), vec3(0.0, 1.0, 0.0), vec2(0.0));
    var i = floor((from_.x + PITCH / 2.0) / PITCH);
    if (within == 1 && from_.x < i * PITCH) { i -= 1.0; }
    var j = floor(from_.y / STOREY);
    var place = within;                                      // 0 a room, 1 a hall, 2 the shaft of the stair, 3 the hole in a floor, 4 a closet
    if (within == 3) { j = ceil(from_.y / STOREY); }
    var gone = 0.0;
    for (var turns = 0; turns < 60; turns++) {
        let base = vec3(i * PITCH, j * STOREY, 0.0);
        let q = from_ + d * gone - base;
        var next = NEVER; var way = -1; var on = -1;
        if (place == 0) {
            for (var k = 0; k < 6; k++) {
                let n = side_of(k); let toward = dot(n, d);
                if (toward > 1.0e-6) {
                    let t = (select(CASES, REACH, k % 3 == 0) - dot(n, q)) / toward;
                    if (t < next) { next = t; way = k; }
                }
            }
            if (abs(d.y) > 1.0e-6) {
                let t = select((HIGH - q.y) / d.y, -q.y / d.y, d.y < 0.0);
                if (t < next) { next = t; way = select(7, 6, d.y < 0.0); }
            }
            next = max(next, 0.0);
            // The rail: a bar at the top, one half way, a post at each corner, and between those thin ones.
            if (min(q.y, q.y + d.y * next) < RAILS + 0.05) {
                let out = RIM + 0.05;
                for (var k = 0; k < 6; k++) {
                    let turn = (f32(k) + 0.5) * 1.0471976;
                    let a = out * vec3(cos(turn), 0.0, sin(turn)); let b = out * vec3(cos(turn + 1.0471976), 0.0, sin(turn + 1.0471976));
                    let top = vec3(0.0, RAILS, 0.0);
                    let one = bar(q, d, a + top, b + top, 0.021);
                    if (one < next) { next = one; way = 10; on = k; }
                    let two = bar(q, d, a + top * 0.42, b + top * 0.42, 0.010);
                    if (two < next) { next = two; way = 10; on = k; }
                    let post = bar(q, d, a, a + top * 1.10, 0.022);
                    if (post < next) { next = post; way = 11; on = k; }
                    let n = side_of(k + 1); let toward = dot(n, d);
                    if (abs(toward) > 1.0e-4) {
                        let t = (out * SLANT - dot(n, q)) / toward; let p = q + d * t;
                        let s = dot(p.xz, vec2(-n.z, n.x)) / 0.117;
                        if (t > 0.0005 && t < next && p.y > 0.0 && p.y < RAILS && abs(s) < 4.4 && abs(fract(s + 0.5) - 0.5) < 0.055) { next = t; way = 12; on = k; }
                    }
                }
            }
            if (!bare) {
                for (var k = 0; k < 2; k++) {
                    let c = vec3(LAMP_X, LAMP_Y, LAMP_Z) * vec3(f32(2 * k - 1), 1.0, f32(2 * k - 1));
                    let t = ball(q, d, c, GLOBE);
                    if (t < next) { next = t; way = 13; on = k; }
                    let stem = bar(q, d, c, vec3(c.x, HIGH, c.z), 0.007);
                    if (stem < next) { next = stem; way = 14; on = k; }
                }
            }
            if (gone + next > limit) { return hit; }
            let p = q + d * next;
            gone += next;
            hit.far = gone; hit.room = vec2(i, j); hit.part = f32(way);
            if (way >= 10) {
                hit.part = f32(on);
                if (way == 13) { hit.what = LAMP; hit.faces = normalize(p - vec3(LAMP_X, LAMP_Y, LAMP_Z) * vec3(f32(2 * on - 1), 1.0, f32(2 * on - 1))); return hit; }
                hit.what = RAIL; hit.part += f32(way) * 8.0;
                let n = side_of(on + 1);
                hit.along = vec3(-n.z, 0.0, n.x); hit.at = vec2(dot(p, hit.along), p.y);
                hit.faces = normalize(vec3(-d.x, 0.35, -d.z));
                if (way != 10) { hit.along = vec3(0.0, 1.0, 0.0); hit.up = vec3(1.0, 0.0, 0.0); hit.at = p.yx; }
                return hit;
            }
            if (way == 6 || way == 7) {
                if (six(p.xz) < WELL) { place = 3; j += select(1.0, 0.0, way == 6); continue; }
                hit.what = select(CEILING, BOARDS, way == 6); hit.faces = vec3(0.0, select(-1.0, 1.0, way == 6), 0.0);
                hit.along = vec3(1.0, 0.0, 0.0); hit.up = vec3(0.0, 0.0, 1.0); hit.at = p.xz;
                return hit;
            }
            let n = side_of(way);
            hit.faces = -n; hit.along = vec3(-n.z, 0.0, n.x); hit.at = vec2(dot(p, hit.along), p.y);
            if (way % 3 == 0) {
                if (abs(p.z) < DOOR) { place = 1; if (way == 3) { i -= 1.0; } continue; }
                hit.what = WALL; return hit;
            }
            hit.what = select(CASE, BOOKS, abs(hit.at.x) < RUN / 2.0 && p.y > PLINTH && p.y < HIGH - 0.035);
            return hit;
        }
        if (place == 3) {                                    // the thickness of the floor j
            for (var k = 0; k < 6; k++) {
                let n = side_of(k); let toward = dot(n, d);
                if (toward > 1.0e-6) { let t = (WELL - dot(n, q)) / toward; if (t < next) { next = t; way = k; } }
            }
            if (abs(d.y) > 1.0e-6) {
                let t = select(-q.y / d.y, (-FLOOR - q.y) / d.y, d.y < 0.0);
                if (t < next) { next = t; way = select(7, 6, d.y < 0.0); }
            }
            next = max(next, 0.0);
            if (gone + next > limit) { return hit; }
            gone += next;
            if (way == 6) { place = 0; j -= 1.0; continue; }
            if (way == 7) { place = 0; continue; }
            let n = side_of(way); let p = q + d * next;
            hit = Hit(gone, EDGE, vec2(i, j), f32(way), -n, vec3(-n.z, 0.0, n.x), vec3(0.0, 1.0, 0.0), vec2(dot(p, vec3(-n.z, 0.0, n.x)), p.y));
            return hit;
        }
        let x = q.x - REACH;                                 // along the hall
        if (place == 1) {
            if (abs(d.x) > 1.0e-6) { let t = (select(0.0, HALL, d.x > 0.0) - x) / d.x; if (t < next) { next = t; way = select(0, 1, d.x > 0.0); } }
            if (abs(d.y) > 1.0e-6) { let t = (select(0.0, HIGH, d.y > 0.0) - q.y) / d.y; if (t < next) { next = t; way = select(2, 3, d.y > 0.0); } }
            if (abs(d.z) > 1.0e-6) { let t = (select(-DOOR, DOOR, d.z > 0.0) - q.z) / d.z; if (t < next) { next = t; way = select(4, 5, d.z > 0.0); } }
            next = max(next, 0.0);
            if (gone + next > limit) { return hit; }
            gone += next;
            let p = q + d * next; let s = p.x - REACH;
            if (way == 0) { place = 0; continue; }
            if (way == 1) { place = 0; i += 1.0; continue; }
            hit.far = gone; hit.room = vec2(i, j); hit.part = 0.0;
            if (way < 4) {
                hit.what = select(PASSAGE_TOP, PASSAGE, way == 2); hit.faces = vec3(0.0, select(-1.0, 1.0, way == 2), 0.0);
                hit.up = vec3(0.0, 0.0, 1.0); hit.at = vec2(s, p.z); return hit;
            }
            hit.faces = vec3(0.0, 0.0, select(1.0, -1.0, way == 5)); hit.at = vec2(s, p.y);
            if (way == 4) {                                  // the side that the section takes away, and the other closet in it
                hit.what = FACING; hit.part = select(0.0, 1.0, s > HALL - 0.80 && s < HALL - 0.20 && p.y < 1.84); return hit;
            }
            if (s > CLOSET_A && s < CLOSET_B && p.y < 1.84) { place = 4; continue; }
            if (abs(s - SHAFT_AT) < STAIR) { place = 2; continue; }
            hit.what = select(BACK, GLASS, s > GLASS_A && s < GLASS_B && p.y > 0.16 && p.y < 1.86);
            return hit;
        }
        if (place == 4) {
            if (abs(d.x) > 1.0e-6) { let t = (select(CLOSET_A, CLOSET_B, d.x > 0.0) - x) / d.x; if (t < next) { next = t; way = select(0, 1, d.x > 0.0); } }
            if (abs(d.y) > 1.0e-6) { let t = (select(0.0, 1.84, d.y > 0.0) - q.y) / d.y; if (t < next) { next = t; way = select(2, 3, d.y > 0.0); } }
            if (abs(d.z) > 1.0e-6) { let t = (select(DOOR, DOOR + 0.62, d.z > 0.0) - q.z) / d.z; if (t < next) { next = t; way = select(4, 5, d.z > 0.0); } }
            next = max(next, 0.0);
            if (gone + next > limit) { return hit; }
            gone += next;
            let p = q + d * next;
            if (way == 4) { place = 1; continue; }
            hit = Hit(gone, CLOSET, vec2(i, j), f32(way), vec3(0.0, 0.0, -1.0), vec3(1.0, 0.0, 0.0), vec3(0.0, 1.0, 0.0), vec2(p.x - REACH, p.y));
            if (way < 2) { hit.faces = vec3(select(1.0, -1.0, way == 1), 0.0, 0.0); hit.along = vec3(0.0, 0.0, 1.0); hit.at.x = p.z; }
            else if (way < 4) { hit.faces = vec3(0.0, select(1.0, -1.0, way == 3), 0.0); hit.up = vec3(0.0, 0.0, 1.0); hit.at.y = p.z; }
            return hit;
        }
        // The shaft: straight sides from the hall to its middle, and round behind. It goes through every floor.
        let r = vec3(x - SHAFT_AT, q.y, q.z - DOOR - STAIR);
        if (abs(d.x) > 1.0e-6) { let t = (sign(d.x) * STAIR - r.x) / d.x; if (r.z + d.z * t < 0.0 && t < next) { next = t; way = 0; } }
        let level = max(dot(d.xz, d.xz), 1.0e-9); let b = dot(r.xz, d.xz); let under = b * b - level * (dot(r.xz, r.xz) - STAIR * STAIR);
        if (under > 0.0) { let t = (-b + sqrt(under)) / level; if (r.z + d.z * t >= 0.0 && t < next) { next = t; way = 1; } }
        if (d.z < -1.0e-6) { let t = (-STAIR - r.z) / d.z; if (t < next) { next = t; way = 2; } }
        next = clamp(next, 0.0, 40.0);
        let newel = bar(r, d, vec3(0.0, -60.0, 0.0), vec3(0.0, 60.0, 0.0), 0.035);
        if (newel < next) { next = newel; way = 3; }
        let rise = STOREY / TREADS; let first = floor((min(r.y, r.y + d.y * next) - 0.95) / rise) - 1.0; let last = ceil(max(r.y, r.y + d.y * next) / rise) + 1.0;
        for (var m = first; m <= min(last, first + 26.0); m += 1.0) {
            let turn = m * 6.2831853 / TREADS; let y = (m + 1.0) * rise;
            let e0 = vec2(cos(turn), sin(turn)); let e1 = vec2(cos(turn + 6.2831853 / TREADS), sin(turn + 6.2831853 / TREADS));
            for (var under_ = 0; under_ < 2; under_++) {
                let t = (y - 0.045 * f32(under_) - r.y) / select(d.y, 1.0e-7, abs(d.y) < 1.0e-7);
                let p = r + d * t;
                if (t > 0.0005 && t < next && dot(p.xz, p.xz) < 0.36 && e0.x * p.z - e0.y * p.x > 0.0 && e1.x * p.z - e1.y * p.x < 0.0) { next = t; way = 4 + under_; on = i32(m); }
            }
            for (var edge = 0; edge < 2; edge++) {
                let e = select(e0, e1, edge == 1); let n = vec2(-e.y, e.x); let toward = dot(n, d.xz);
                if (abs(toward) > 1.0e-6) {
                    let t = -dot(n, r.xz) / toward; let p = r + d * t; let s = dot(p.xz, e);
                    if (t > 0.0005 && t < next && s > 0.0 && s < 0.6 && p.y < y && p.y > y - 0.045) { next = t; way = 6; on = i32(m); }
                }
            }
            let round_ = b * b - level * (dot(r.xz, r.xz) - 0.36);
            if (round_ > 0.0) {
                let t = (-b - sqrt(round_)) / level; let p = r + d * t;
                if (t > 0.0005 && t < next && p.y < y && p.y > y - 0.045 && e0.x * p.z - e0.y * p.x > 0.0 && e1.x * p.z - e1.y * p.x < 0.0) { next = t; way = 6; on = i32(m); }
            }
            let half_ = turn + 3.1415927 / TREADS; let foot = vec3(0.565 * cos(half_), y, 0.565 * sin(half_));
            let one = bar(r, d, foot, foot + vec3(0.0, 0.82, 0.0), 0.007);
            if (one < next) { next = one; way = 7; on = i32(m); }
            let two = bar(r, d, foot + vec3(0.0, 0.82, 0.0), vec3(0.565 * cos(half_ + 6.2831853 / TREADS), y + 0.82 + rise, 0.565 * sin(half_ + 6.2831853 / TREADS)), 0.019);
            if (two < next) { next = two; way = 8; on = i32(m); }
        }
        if (gone + next > limit) { return hit; }
        gone += next;
        let p = r + d * next;
        if (way == 2) {
            let up = p.y - floor(p.y / STOREY) * STOREY;
            if (up < HIGH) { j += floor(p.y / STOREY); place = 1; continue; }
        }
        hit = Hit(gone, SHAFT, vec2(i, j), 0.0, vec3(0.0, 0.0, -1.0), vec3(1.0, 0.0, 0.0), vec3(0.0, 1.0, 0.0), p.xy);
        if (way == 0) { hit.faces = vec3(-sign(d.x), 0.0, 0.0); hit.along = vec3(0.0, 0.0, 1.0); hit.at.x = p.z; }
        if (way == 1) { let n = normalize(vec2(p.x, p.z)); hit.faces = vec3(-n.x, 0.0, -n.y); hit.along = vec3(-n.y, 0.0, n.x); hit.at.x = atan2(p.z, p.x) * STAIR; }
        if (way == 3) { hit.what = NEWEL; hit.faces = normalize(vec3(p.x, 0.0, p.z)); hit.at.x = p.x; }
        if (way >= 4) {
            hit.what = select(TREAD, RAIL, way > 6); hit.part = f32(on) + 100.0 * f32(way);
            if (way < 6) { hit.faces = vec3(0.0, select(1.0, -1.0, way == 5), 0.0); hit.up = vec3(0.0, 0.0, 1.0); hit.at = p.xz; }
            else { hit.faces = normalize(vec3(p.x, 0.0, p.z - 1.2)); }
        }
        return hit;
    }
    return hit;
}

// What comes to a place from the lamps of its own room and from those of the rooms it is open to: over and under it through the
// wells, and at both ends of a hall through the doors. ``folk`` are those who stand in the way.
fn lux(p: vec3<f32>, n: vec3<f32>, room: vec2<f32>, hall: bool) -> f32 {
    var total = 0.0;
    let start = p + n * 0.004;
    for (var k = 0; k < 6; k++) {
        let which = f32(2 * (k % 2) - 1);
        var from_ = room;
        if (hall) { if (k > 3) { break; } from_.x += f32(k / 2); }
        else { from_.y += f32(k / 2) - select(0.0, 3.0, k / 2 == 2); }
        let lamp = vec3(from_.x * PITCH + LAMP_X * which, from_.y * STOREY + LAMP_Y, LAMP_Z * which);
        let to = lamp - start; let far = length(to); let d = to / far;
        let slant = dot(n, d);
        if (slant <= 0.0) { continue; }
        var clear = 1.0;
        for (var each = 0u; each < params.folk_count; each++) {
            let who = params.folk[each];
            let foot = vec3(who.x, who.y, who.z);
            let t = bar(start, d, foot + vec3(0.0, 0.05, 0.0), foot + vec3(0.0, who.w, 0.0), 0.17);
            if (t < far) { clear = 0.0; }
        }
        if (clear == 0.0) { continue; }
        // In a room a look begins in a room; one that begins in the thickness of a floor or in the hall is told so.
        let beside = start.x - floor((start.x + REACH) / PITCH) * PITCH;
        let up = start.y - floor(start.y / STOREY) * STOREY;
        var within = select(0, 1, beside > REACH);
        if (beside > REACH && start.z > DOOR) { within = select(4, 2, beside - REACH > CLOSET_B + 0.02); }
        if (beside <= REACH && up > HIGH) { within = 3; }
        let stopped = trace(start, d, within, far - GLOBE, true);
        if (stopped.far < far - GLOBE - 0.01) { continue; }
        total += LUMENS / 12.566371 * slant / (far * far);
    }
    return total;
}
"""
