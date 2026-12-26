"""What is cut in the plate, and when.

There is no grey on a plate. A place is as dark as the lines through it are wide, and how wide each is follows from the light of
the lamps along it. Where one set of lines cannot be dark enough a second crosses it. Lines keep to the surface they are on: they
run along a floor, up a wall between one book and the next, round a well. Two sets that stand closer than a needle can go become
one, line by line, as every other of them runs out. A needle is not lifted at once: where a line leaves a shadow it narrows over
a few units to a point, so each asks for the light of a stretch of itself and not of one place.

Three programs make it, each asked once: ``LIGHT`` says of every point which surface it is of and how dark that is to be;
``CUTS`` has the lines drawn from end to end in its first measure, the first ruling in its second and the crossing in its third;
and ``TIMES`` has the hour of each, which belongs to the line and to how far along it a point is.
"""

from .building import RAYS, measures
from .outlines import OUTLINES

#: How long the work on the plate can take at the most, in seconds: what comes later than this is never cut.
WORK = 16.0

SEEING = """
struct Look { from_: vec3<f32>, way: vec3<f32>, within: i32, kind: i32 };
// Where on the plate a point is, and what an eye sees there: 0 nothing, 1 the section, 2 the well looked down. The section is seen
// from far before the plane of the cut, level with the middle of the roundel, and the well straight down, so that both run to one point.
fn look(at: vec2<f32>) -> Look {
    let r = at - params.middle.xy; let far = length(r);
    var seen = Look(vec3(0.0), vec3(0.0, 0.0, 1.0), 0, 0);
    if (far < params.round.x) {
        seen.kind = 2; seen.from_ = params.eye.xyz; seen.way = normalize(vec3(r.x, -params.eye.w, -r.y)); return seen;
    }
    if (far < params.round.y || any(at < params.picture.xy) || any(at > params.picture.zw)) { return seen; }
    let x = r.x / params.middle.z; let y = params.middle.w - r.y / params.middle.z;
    seen.kind = 1; seen.from_ = vec3(x, y, -CUT); seen.way = normalize(vec3(x, y - params.middle.w, params.away));
    let beside = x - floor((x + PITCH / 2.0) / PITCH) * PITCH; let up = y - floor(y / STOREY) * STOREY;
    if (up > HIGH) { seen.within = select(-1, 3, abs(beside) < NARROW); }
    else if (abs(abs(beside) - REACH) < 0.045) { seen.within = -1; }
    else { seen.within = select(1, 0, abs(beside) < REACH); }
    return seen;
}
fn seen_at(sees: Look) -> Hit {
    if (sees.within < 0) {
        var hit = Hit(0.0, SOLID, vec2(0.0), 0.0, vec3(0.0, 0.0, -1.0), vec3(1.0, 0.0, 0.0), vec3(0.0, 1.0, 0.0), sees.from_.xy);
        return hit;
    }
    return trace(sees.from_, sees.way, sees.within, 200.0);
}
// A glass shows the hall's other side, which the section took away.
fn mirrored(hit: Hit, sees: Look) -> Hit { return trace(sees.from_ + sees.way * hit.far - vec3(0.0, 0.0, 0.001), sees.way * vec3(1.0, 1.0, -1.0), 1, 60.0); }
fn chance(p: vec2<f32>) -> f32 { var q = fract(p * vec2(0.1031, 0.1030) + 0.137); q += dot(q, q.yx + 33.33); return fract((q.x + q.y) * q.y * 7.31 + q.x); }
"""

LIGHT = """
// How dark an engraver makes what so much light falls on: an eye counts light by doublings.
fn dark(light: f32) -> f32 { return clamp(params.tone.x - params.tone.y * log2(1.0 + light / params.tone.z), 0.0, 0.94); }

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let sees = look(uv * params.sheet);
    if (sees.kind == 0) { return vec4(0.0, 0.0, 0.0, 1.0); }
    var hit = seen_at(sees);
    if (hit.what == SOLID || hit.what == NOTHING) { return vec4(f32(hit.what + 1) / 32.0, 1.0, 0.0, 1.0); }
    var place = sees.from_ + sees.way * hit.far; let glass = hit.what == GLASS;
    if (glass) { hit = mirrored(hit, sees); place = place + sees.way * vec3(1.0, 1.0, -1.0) * hit.far; }
    let hall = hit.what >= PASSAGE;
    // What the walls give back: in a room some of all that its lamps give, in a hall what comes in at
    // its two ends, and an eye is wider open there.
    let light = lux(place, hit.faces, hit.room, hall);
    let along = place.x - hit.room.x * PITCH - REACH; let within = max(place.z - DOOR, 0.0);
    let given_ = select(params.bounce.x, params.bounce.y * (exp(-abs(along) / 0.7) + exp(-abs(HALL - along) / 0.7)) * exp(-within / 0.9), hall);
    var tone = dark(light * select(1.0, params.bounce.z, hall) + given_);
    if (sees.kind == 2) { tone = 1.0 - (1.0 - tone) * exp(-params.dust * max(hit.far - 2.6, 0.0)); }
    let part = hit.part + select(0.0, 40.0, glass);
    return vec4(chance(vec2(hit.room.x * 7.0 + part * 1.7 + 3.0, hit.room.y * 5.0 + part * 0.9 + f32(hit.what) * 3.1 + 60.0)), tone, 0.0, 1.0);
}
"""

RULING = """
struct Cut { bounds: f32, first: f32, second: f32, hours: vec3<f32> };
const LATER = 99.0;

struct Ruled { cover: f32, line: f32 };
// Lines at every whole measure of ``base`` or its halves and doubles, so that on the plate they stand about ``pitch`` apart; ``value``
// counts across them, and changes by ``slope`` in a unit of the plate. They are as wide as makes the place so dark.
fn rule(value: f32, slope: f32, base: f32, pitch: f32, tone: f32, uneven: f32) -> Ruled {
    let level = log2(max(pitch * slope / base, 1.0e-6)); let whole = floor(level); let part = level - whole;
    let apart = base * exp2(whole);
    let wide = tone * 2.0 * apart / slope / (2.0 - part);    // of a line that stays; those between go as the lines draw together
    var made = Ruled(0.0, 0.0);
    let near = round(value / apart);
    for (var k = near - 1.0; k <= near + 1.0; k += 1.0) {
        let odd = abs(fract(k * 0.5)) > 0.25;
        var own = wide * select(1.0, 1.0 - part, odd) * (1.0 + uneven * (chance(vec2(k, whole * 3.0 + 7.0)) - 0.5));
        own = select(own, own * smoothstep(0.20, 0.42, own), own < 0.42);
        let off = abs(value - k * apart) / slope;
        let cover = clamp((own / 2.0 - off) * frame.pixel_ratio + 0.5, 0.0, 1.0) * clamp(own * frame.pixel_ratio, 0.0, 1.0);
        if (cover > made.cover) { made.cover = cover; made.line = k * apart; }
    }
    return made;
}

// How fast a measure on a flat place changes from one unit of the plate to the next.
fn slope_of(hit: Hit, sees: Look, at: vec2<f32>, way: vec3<f32>) -> f32 {
    let p = sees.from_ + sees.way * hit.far;
    let a = look(at + vec2(0.5, 0.0)); let b = look(at + vec2(0.0, 0.5));
    let level = dot(hit.faces, p);
    var da = a.way; var db = b.way; var oa = a.from_; var ob = b.from_;
    if (a.kind != sees.kind) { da = sees.way; oa = sees.from_; }
    if (b.kind != sees.kind) { db = sees.way; ob = sees.from_; }
    let pa = oa + da * (level - dot(hit.faces, oa)) / dot(hit.faces, da);
    let pb = ob + db * (level - dot(hit.faces, ob)) / dot(hit.faces, db);
    return max(length(vec2(dot(way, pa - p), dot(way, pb - p))) * 2.0, 1.0e-5);
}

// How dark a line is to be: what it passes on either hand of a point, more of what is near. ``along`` is metres of the surface to a unit.
fn along_line(texel: vec2<i32>, place: vec3<f32>, along: vec3<f32>, line: f32, kind: i32) -> f32 {
    let mine = textureLoad(input0, texel, 0); let ratio = frame.pixel_ratio;
    var total = mine.g * 0.02; var weight = 0.02;
    let lifted = 7.0 * (chance(vec2(line, 3.0)) - 0.5);      // no two are lifted at one height
    for (var k = -6; k <= 6; k++) {
        let off = f32(k) * 2.2;
        let there = textureLoad(input0, vec2<i32>(floor(placed(place + along * (off + lifted), kind).xy * ratio)), 0);
        if (abs(there.r - mine.r) > 0.002) { continue; }
        let share = 1.0 - abs(off) / 15.4;
        total += there.g * share; weight += share;
    }
    return total / weight;
}

fn engraved(uv: vec2<f32>) -> Cut {
    let at = uv * params.sheet; let ratio = frame.pixel_ratio;
    var cut = Cut(0.0, 0.0, 0.0, vec3(LATER));
    let sees = look(at);
    let texel = vec2<i32>(uv * frame.resolution);
    if (sees.kind == 0) { return cut; }
    var hit = seen_at(sees);

    // The roundel is laid on the section and keeps the light from it, below and to the right.
    var over = 0.0;
    if (sees.kind == 1) {
        over = smoothstep(5.0, -3.0, length(at - params.middle.xy - vec2(8.0, 11.0)) - params.round.y);
        // What is cut through has the heaviest line about it.
        let b = abs(sees.from_.x - floor((sees.from_.x + PITCH / 2.0) / PITCH) * PITCH); let up = sees.from_.y - ceil(sees.from_.y / STOREY) * STOREY;
        let boards = max(NARROW - b, abs(up + FLOOR / 2.0) - FLOOR / 2.0); let lower = max(NARROW - b, abs(up + STOREY + FLOOR / 2.0) - FLOOR / 2.0);
        let off = abs(min(min(boards, lower), abs(b - REACH) - 0.045)) * params.middle.z;
        cut.bounds = clamp((0.80 - off) * ratio + 0.5, 0.0, 1.0);
    }
    if (hit.what == SOLID) {
        // What is cut is left bare, with its boards laid on and under its joists, and each joist crossed, as wood is that is seen end on.
        let up = hit.at.y - ceil(hit.at.y / STOREY) * STOREY;
        if (up > -FLOOR) {
            let scale = params.middle.z; let apart = 0.36;
            let s = (fract((hit.at.x - NARROW) / apart) - 0.5) * apart; let v = up + FLOOR * 0.5; let half_ = 0.055;
            var off = min(abs(up + 0.030), abs(up + FLOOR - 0.024));
            if (abs(s) < half_ + 0.012 && up < -0.026 && up > -FLOOR + 0.020) {
                let tall = FLOOR * 0.5 - 0.027; let e = v + 0.003;
                off = min(off, min(abs(abs(s) - half_), min(abs(s - e * half_ / tall), abs(s + e * half_ / tall)) * 0.79));
            }
            cut.bounds = max(cut.bounds, clamp((0.31 - off * scale) * ratio + 0.5, 0.0, 1.0));
        }
        let cell = length(hit.at - vec2(0.0, params.middle.w)) / params.reached;
        cut.hours.x = 1.0 + 5.2 * cell + 0.25 * chance(floor(hit.at));
        if (over > 0.0) { cut.hours.z = 10.6 + 0.6 * uv.y; let shadow = rule(at.x * 0.8 + at.y * 0.6, 1.0, 1.0, 2.6, 0.55 * over, 0.1); cut.second = shadow.cover; }
        return cut;
    }
    if (hit.what == NOTHING) { cut.second = 1.0; cut.hours.z = 11.6; return cut; }

    let lines = drawn(at, sees, hit);
    var place = sees.from_ + sees.way * hit.far;
    let far = hit.far; let glass = hit.what == GLASS;
    if (glass) { hit = mirrored(hit, sees); place = place + sees.way * vec3(1.0, 1.0, -1.0) * hit.far; }
    let hall = hit.what >= PASSAGE;
    let tone = textureLoad(input0, texel, 0).g;

    var pitch = select(params.pitch.x, params.pitch.y, sees.kind == 2);
    var across = hit.up; var along = hit.along; var value = hit.at.y; var other = hit.at.x; var base = 0.05; var base_other = 0.05; var uneven = 0.16;
    // A surface darkens or lightens what the light would have it be: ``stuff`` is by how much, and ``own`` what is added.
    var crossed = true; var most = 0.46; var stuff = 1.0; var own = 0.0; var fixed = -1.0;
    switch hit.what {
        case BOARDS, CEILING: {
            if (sees.kind == 2) {                            // round the well, as far from it as from the walls
                let k = i32(round(atan2(hit.at.y, hit.at.x) / 1.0471976)); let n = side_of(k);
                across = n; along = vec3(-n.z, 0.0, n.x); value = dot(vec3(hit.at.x, 0.0, hit.at.y), n); other = dot(vec3(hit.at.x, 0.0, hit.at.y), along);
            }
            stuff = select(1.0, 0.93, hit.what == BOARDS);
        }
        case BOOKS: {
            // A book's back is one line of the ruling, as wide as its leather and its light are dark.
            let shelf = (hit.at.y - PLINTH) / RISE; let row = floor(shelf); let up = (shelf - row) * RISE;
            let volume = floor((hit.at.x + RUN / 2.0) / BOOK);
            let of_ = vec2(hit.room.x * 131.0 + volume + hit.part * 37.0, hit.room.y * 57.0 + row * 11.0);
            let hide = chance(of_);
            across = hit.along; along = hit.up; value = hit.at.x + RUN / 2.0; other = hit.at.y; base = BOOK; base_other = 0.05; uneven = 0.0; most = 0.62;
            if (up < BOARD) { fixed = 0.0; crossed = false; }  // a board is a line left out
            else if (up > BOARD + PAGE * (1.0 - 0.05 * chance(of_ + 3.0))) { stuff = 1.2; own = 0.24; }
            else if (hide < params.gone) { stuff = 1.4; own = 0.34; most = 0.94; crossed = false; }
            else { stuff = 1.16 + (hide - 0.5) * 0.36; own = params.leather + 0.10 * (1.0 - up / RISE); }
        }
        case CASE: { stuff = 0.85; across = hit.along; along = hit.up; value = hit.at.x; other = hit.at.y; }
        case WALL, BACK, CLOSET, SHAFT, FACING: { across = hit.along; along = hit.up; value = hit.at.x; other = hit.at.y; }
        case TREAD: { stuff = 0.62; crossed = false; }
        default: {}
    }
    var steep = 1.0; var steep_other = 1.0;
    if (glass) {                                             // glass is ruled aslant, whatever is in it
        value = (at.x * 0.7071 + at.y * 0.7071); base = 1.0; other = at.x * 0.7071 - at.y * 0.7071; base_other = 1.0; stuff = 0.86; own = 0.05;
    } else {
        steep = slope_of(hit, sees, at, across); steep_other = slope_of(hit, sees, at, along);
    }
    // Each set asks for the light of its own lines: at the middle of the one that is nearest, and along it.
    var shades = array<f32, 2>(tone, tone); var line = value; var line_other = other;
    if (!glass) {
        let one = base * exp2(floor(log2(max(pitch * steep / base, 1.0e-6)))); let two = base_other * exp2(floor(log2(max(pitch * steep_other / base_other, 1.0e-6))));
        line = round(value / one) * one; line_other = round(other / two) * two;
        shades[0] = along_line(texel, place + across * (line - value), along * steep_other, line, sees.kind);
        shades[1] = along_line(texel, place + along * (line_other - other), across * steep, line_other, sees.kind);
    }
    for (var k = 0; k < 2; k++) {
        var made = shades[k] * stuff + own * smoothstep(0.02, 0.30, shades[k]);
        if (fixed >= 0.0) { made = fixed; }
        made = max(clamp(made, 0.0, 0.94) * lines.glow, over * 0.82);  // near a lamp the plate is left as it is
        shades[k] = made;
    }
    // When. The work goes from the middle outward, room by room; in a room from one surface to the next; on that from line to line,
    // and along each line. What would come after the time that there is was never done, and a line that it ended in ends in a point.
    let turn = f32(hit.what) * 0.055 + 0.03 * hit.part * f32(hit.what == BOOKS);
    if (sees.kind == 2) {
        let deep = clamp(log2(1.0 + hit.far) / 5.5, 0.0, 1.0);
        cut.hours = vec3(2.6 + 3.6 * deep, 4.2 + 5.0 * deep + turn + 0.35 * (line + 2.0) + 0.10 * (other + 2.0), 6.6 + 5.2 * deep + turn + 0.3 * (line_other + 2.0) + 0.10 * (value + 2.0));
    } else {
        let centre = vec2(hit.room.x * PITCH + select(0.0, PITCH / 2.0, hall || glass), hit.room.y * STOREY + 1.0);
        let cell = length(centre - vec2(0.0, params.middle.w)) / params.reached;
        let sweep = select(line, line / 60.0, glass); let run = select(other, other / 60.0, glass);
        cut.hours = vec3(1.0 + 5.2 * cell + 0.3 * chance(centre), 2.6 + 12.4 * cell + turn + 0.42 * (fract(sweep * 0.25 + 0.5) * 4.0) + 0.12 * (run + 1.0),
                         4.4 + 12.6 * cell + turn + 0.42 * (fract(line_other * 0.25 + 0.5) * 4.0) + 0.12 * (fract(value * 0.25 + 0.5) * 4.0));
        if (over > 0.1) { cut.hours.z = 10.6 + 0.6 * uv.y; cut.hours.y = min(cut.hours.y, 9.0 + 0.6 * uv.y); }
    }
    let last = clamp((params.work * 0.995 - cut.hours.yz - 0.03 * vec2(chance(vec2(line, 5.0)), chance(vec2(line_other, 6.0)))) / 0.045, vec2(0.0), vec2(1.0));

    let one = select(shades[0], most + (shades[0] - most) * 0.42, shades[0] > most && crossed);
    let first = rule(value, steep, base, pitch, one * last.x, uneven);
    cut.first = first.cover;
    if (crossed && shades[1] > most) {
        cut.second = rule(other, steep_other, base_other, pitch, (1.0 - (1.0 - shades[1]) / (1.0 - (most + (shades[1] - most) * 0.42))) * last.y, 0.16).cover;
    }
    let left = (1.0 - lines.bare) * (1.0 - lines.halo);
    cut.first *= left; cut.second *= left;
    cut.bounds = max(cut.bounds, lines.ink);

    // Somebody stands there, unless what is nearer hides him; and the ruling stops before it comes to him.
    var beside_him = 9.0; var his = 0.0;
    for (var y = -3; y <= 3; y++) { for (var x = -3; x <= 3; x++) {
        let off = length(vec2(f32(x), f32(y)));
        let body = textureLoad(input2, texel + vec2(x, y), 0);
        if (off < 3.3 && body.r > 0.5 && off - 0.5 < beside_him) { beside_him = off - 0.5; his = body.g; }
    } }
    let covers = textureLoad(input2, texel, 0);
    let who = his * 12.8 < far + 0.04 && beside_him < 2.6;
    if (who) {
        let cuts = textureLoad(input1, texel, 0);
        // A bar that he does not hold but stands behind goes on before him.
        let before = lines.bare * f32(lines.deep < his * 12.8 - 0.06);
        let bare = (1.0 - covers.r) * clamp(beside_him - 1.6, 0.0, 1.0);
        cut.bounds = mix(max(cut.bounds * (1.0 - covers.r), cuts.r), lines.ink, before);
        cut.first = cut.first * bare + cuts.g * (1.0 - before); cut.second = cut.second * bare + cuts.b * (1.0 - before);
    }

    if (who) { cut.hours = vec3(cut.hours.x, cut.hours.x + 2.2, cut.hours.x + 3.0) + 0.8 * vec3(0.0, uv.y, uv.y); }
    return cut;
}
"""

CUTS = """
fn shade(uv: vec2<f32>) -> vec4<f32> { let cut = engraved(uv); return vec4(cut.bounds, cut.first, cut.second, 1.0); }
"""

TIMES = """
fn shade(uv: vec2<f32>) -> vec4<f32> { let cut = engraved(uv); return vec4(clamp(cut.hours / params.work, vec3(0.0), vec3(1.0)), 1.0); }
"""


def programs(of):
    """The three programs, for one building."""
    seeing = measures(of) + RAYS + SEEING
    return seeing + LIGHT, seeing + OUTLINES + RULING + CUTS, seeing + OUTLINES + RULING + TIMES
