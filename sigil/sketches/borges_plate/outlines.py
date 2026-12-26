"""What is drawn as a line from one end to the other: the edges of every surface, the rails, and the lamps with the glow about them.

A room, its hall and one turn of its stair are given once, as edges and as bars with two ends in the building. The program puts
both ends of each on the plate, as the eye sees them, so that a line is as straight and as even as a ruler leaves it, and asks a
ray whether the place that a point of the plate is nearest to can be seen. Ink is full or it is not there: what is far off has a
thinner line and not a paler one. A bar that a line would be lost in is left bare between two of them, and one too thin for that
is a single line with bare plate on either hand; the nearer of two breaks the farther.
"""

from math import cos, pi, sin

import numpy as np
from borges_library.numbering import SHELVES

from .building import TREADS

OUTER, PLAIN, FINE = 1.0, 0.8, 0.62                          # how wide the line of an edge is at the plane of the cut, in units of the plate


def turned(turn, far):
    return np.array([far * cos(turn), 0.0, far * sin(turn)])


def room(of):
    """The edges of a room, from the middle of its floor. Each has two ends, its width, and a small step from it to where it is seen from."""
    made = []
    wall, case, high = of.reach, of.reach - of.deep, of.high
    beside, end = (case - 0.5 * wall) / 0.8660254, case / 0.8660254
    corners = [np.array(place) for place in ((wall, 0, beside), (0, 0, end), (-wall, 0, beside), (-wall, 0, -beside), (0, 0, -end), (wall, 0, -beside))]
    up = np.array([0.0, high, 0.0])
    inward = lambda place: -0.012 * place * (1, 0, 1) / max(np.hypot(place[0], place[2]), 1e-6)
    lift = np.array([0, 0.012, 0])
    for one, two in zip(corners, corners[1:] + corners[:1], strict=True):
        made.append((one, one + up, PLAIN, inward(one)))
        if abs(one[0] - two[0]) < 1e-6:                      # the side with the door is in two halves
            sides = [(one, np.array([one[0], 0, np.sign(one[2]) * of.door])), (two, np.array([two[0], 0, np.sign(two[2]) * of.door]))]
        else:
            sides = [(one, two)]
        for a, b in sides:
            made += [(a, b, PLAIN, inward((a + b) / 2) + lift), (a + up, b + up, PLAIN, inward((a + b) / 2) - lift)]
    for x in (wall, -wall):
        for z in (of.door, -of.door):
            made.append((np.array([x, 0, z]), np.array([x, high, z]), PLAIN, np.array([-0.012 * np.sign(x), 0, 0])))
    for k in (1, 2, 4, 5):                                   # the frame that the shelves stand in
        out = turned(k * pi / 3, case)
        along = turned(k * pi / 3 + pi / 2, of.run / 2)
        low, top = np.array([0, of.plinth, 0]), np.array([0, high - of.cornice, 0])
        for a, b in ((out - along + low, out - along + top), (out + along + low, out + along + top), (out - along + top, out + along + top)):
            made.append((a, b, FINE, inward(out)))
        for shelf in range(SHELVES):                         # under each board the row below has its shadow
            for level, wide in ((of.plinth + shelf * of.rise, OUTER), (of.plinth + shelf * of.rise + of.board, FINE)):
                made.append((out - along + (0, level, 0), out + along + (0, level, 0), wide, inward(out)))
    for k in range(6):                                       # the well through the floor
        a, b = turned((k + 0.5) * pi / 3, of.rim), turned((k + 1.5) * pi / 3, of.rim)
        under = np.array([0, of.floor, 0])
        made += [(a, b, OUTER, inward(a + b) + lift), (a - under, b - under, OUTER, inward(a + b) - lift), (a, a - under, PLAIN, inward(a))]
    return made


def hall(of):
    """The edges of a hall and of its stair, from the middle of the room before it."""
    made = []
    begins, back, high = of.reach, of.door, of.high
    toward = np.array([0, 0, -0.012])

    def edge(a, b, wide=PLAIN, step=toward):
        made.append((np.array(a, float), np.array(b, float), wide, np.asarray(step, float)))

    edge((begins, 0, back), (begins + of.hall, 0, back), step=(0, 0.012, -0.012))
    edge((begins, high, back), (begins + of.hall, high, back), step=(0, -0.012, -0.012))
    first, last, top, deep = begins + 0.09, begins + of.closet + 0.01, 1.84, back + 0.62
    stair = begins + of.closet + 0.10 + of.stair
    for x in (first, last):
        edge((x, 0, back), (x, top, back))
        edge((x, 0, deep), (x, top, deep), step=(0.012 if x == first else -0.012, 0, -0.012))
        for y in (0, top):
            edge((x, y, back), (x, y, deep), FINE, (0.012 if x == first else -0.012, 0.012 if y == 0 else -0.012, 0))
    edge((first, top, back), (last, top, back))
    for y in (0, top):
        edge((first, y, deep), (last, y, deep), FINE, (0, 0.012 if y == 0 else -0.012, -0.012))
    for x in (stair - of.stair, stair + of.stair):
        edge((x, 0, back), (x, high, back))
    left, right = stair + of.stair + 0.10, begins + of.hall - 0.08
    for a, b in (((left, 0.16), (left, 1.86)), ((right, 0.16), (right, 1.86)), ((left, 0.16), (right, 0.16)), ((left, 1.86), (right, 1.86))):
        edge((*a, back), (*b, back))
    centre, rise = np.array([stair, 0, back + of.stair]), of.storey / TREADS
    for step in range(TREADS):
        turn, wide = step * 2 * pi / TREADS, 2 * pi / TREADS
        y, thin = np.array([0, (step + 1) * rise, 0]), np.array([0, 0.045, 0])
        rim = [turned(turn + share * wide, 0.6) for share in (0, 0.5, 1)]
        aside = [turned(turn - pi / 2, 0.008), None, turned(turn + wide + pi / 2, 0.008)]
        out = turned(turn + wide / 2, 0.008)
        for level, lift in ((y, 0.008), (y - thin, -0.008)):
            for corner in (0, 2):
                edge(centre + level + rim[corner] * 0.06, centre + level + rim[corner], FINE, aside[corner] + (0, lift, 0))
            for a, b in ((0, 1), (1, 2)):
                edge(centre + level + rim[a], centre + level + rim[b], FINE, out + (0, lift, 0))
        for corner in (0, 2):
            edge(centre + y + rim[corner], centre + y - thin + rim[corner], FINE, out + aside[corner])
    return made


def rails(of):
    """The bars of a room, from the middle of its floor: about its well, and what its lamps hang by. Each has two ends and half its thickness."""
    made, out, top = [], of.rim + 0.05, np.array([0, of.rail, 0])
    for k in range(6):
        a, b = turned((k + 0.5) * pi / 3, out), turned((k + 1.5) * pi / 3, out)
        made += [(a + top, b + top, 0.021), (a + top * 0.42, b + top * 0.42, 0.009), (a, a + top * 1.10, 0.022)]
        count = int(np.linalg.norm(b - a) / 0.117)
        for index in range(1, count):
            foot = a + (b - a) * index / count
            made.append((foot, foot + top * 0.95, 0.006))
    for across, up, along in of.lamps:
        made.append((np.array([along, up + of.globe, across]), np.array([along, of.high, across]), 0.005))
    return made


def stairs(of):
    """The bars of a stair, from the middle of the room before it: its post, the rail that winds with it and what holds that."""
    centre, rise, wide = np.array([of.reach + of.closet + 0.10 + of.stair, 0, of.door + of.stair]), of.storey / TREADS, 2 * pi / TREADS
    made = [(centre, centre + (0, of.storey, 0), 0.035)]
    for step in range(TREADS):
        foot = centre + turned((step + 0.5) * wide, 0.565) + (0, (step + 1) * rise, 0)
        after = centre + turned((step + 1.5) * wide, 0.565) + (0, (step + 2) * rise + 0.82, 0)
        made += [(foot, foot + (0, 0.82, 0), 0.007), (foot + (0, 0.82, 0), after, 0.019)]
    return made


def given(of):
    """Both lists as rows of four numbers, and where in them what belongs to the hall begins."""
    edges, bars = [room(of), hall(of)], [rails(of), stairs(of)]
    rows = [(*a, wide, *b, 0.0, *step, 0.0) for group in edges for a, b, wide, step in group]
    thin = [(*a, thick, *b, 0.0) for group in bars for a, b, thick in group]
    return dict(edges=np.array(rows).reshape(-1, 4).tolist(), bars=np.array(thin).reshape(-1, 4).tolist(), halls=(float(len(edges[0])), float(len(bars[0])), float(len(rows) - 10 * TREADS)))


OUTLINES = """
// Where on the plate an eye has a place, and how far before that eye it is.
fn placed(p: vec3<f32>, kind: i32) -> vec3<f32> {
    if (kind == 2) {
        let off = p - params.eye.xyz; let deep = max(-off.y, 1.0e-3);
        return vec3(params.middle.xy + vec2(off.x, -off.z) * params.eye.w / deep, deep);
    }
    let deep = params.away + p.z + CUT; let nearer = params.away / deep;
    return vec3(params.middle.x + params.middle.z * p.x * nearer, params.middle.y - params.middle.z * (p.y - params.middle.w) * nearer, deep);
}
fn unit_at(deep: f32, kind: i32) -> f32 { return select(params.middle.z * params.away / deep, params.eye.w / deep, kind == 2); }

struct Beside { off: f32, side: f32, deep: f32, place: vec3<f32> };
// How far from a line between two places a point of the plate is, on which side of it, and what place of the line it is nearest to.
fn beside(at: vec2<f32>, a_: vec3<f32>, b_: vec3<f32>, kind: i32) -> Beside {
    var none = Beside(1.0e3, 1.0, 1.0, a_);
    var a = a_; var b = b_;
    let one = select(a.z + CUT, params.eye.y - a.y - 0.25, kind == 2); let two = select(b.z + CUT, params.eye.y - b.y - 0.25, kind == 2);
    if (one < 0.0 && two < 0.0) { return none; }             // what is before the plane of the cut was taken away
    if (one < 0.0) { a = mix(a, b, one / (one - two)); } else if (two < 0.0) { b = mix(b, a, two / (two - one)); }
    let p = placed(a, kind); let q = placed(b, kind);
    let way = q.xy - p.xy; let long = max(dot(way, way), 1.0e-9);
    let share = clamp(dot(at - p.xy, way) / long, 0.0, 1.0);
    let r = at - p.xy - way * share;
    let deep = 1.0 / mix(1.0 / p.z, 1.0 / q.z, share);
    return Beside(length(r), sign(dot(r, vec2(0.45, 0.89)) + 1.0e-6), deep, mix(a, b, share * deep / q.z));
}
// Whether an eye can see a place, or something that is so much nearer stands before it.
fn seen_place(p: vec3<f32>, kind: i32, short: f32) -> bool {
    let sees = look(placed(p, kind).xy);
    if (sees.kind != kind || sees.within < 0) { return false; }
    let far = distance(p, sees.from_);
    return trace(sees.from_, sees.way, sees.within, far + 1.0).far > far - short;
}

struct Drawn { ink: f32, bare: f32, halo: f32, glow: f32, deep: f32 };
// What is drawn at a point: the ink of edges and bars; how much of the ruling a bar takes away; how much of it a tread does, that it
// may stand out of its shaft; how much of it is left near a lamp; and how far off the bar is.
fn drawn(at: vec2<f32>, sees: Look, hit: Hit) -> Drawn {
    let ratio = frame.pixel_ratio; let kind = sees.kind;
    var made = Drawn(0.0, 0.0, 0.0, 1.0, 0.0);
    let near = sees.from_; let far = sees.from_ + sees.way * min(hit.far + 0.05, 60.0);
    let low = i32(floor(min(near.y, far.y) / STOREY)); let high = select(i32(floor(max(near.y, far.y) / STOREY)) + 1, 0, kind == 2);
    var best = 1.0e9; var bar_ink = 0.0; var bar_cover = 0.0;
    for (var group = 0; group < 2; group++) {
        let origin = select((-PITCH / 2.0), REACH - 0.06, group == 1);
        let left = i32(floor((min(near.x, far.x) - origin) / PITCH)); let right = i32(floor((max(near.x, far.x) - origin) / PITCH));
        for (var i = left; i <= right; i++) { for (var j = max(low, -14); j <= high; j++) {
            let base = vec3(f32(i) * PITCH, f32(j) * STOREY, 0.0);
            let from_edge = select(0u, u32(params.halls.x), group == 1); let to_edge = select(u32(params.halls.x), params.edges_count / 3u, group == 1);
            for (var k = from_edge; k < to_edge; k++) {
                let a = params.edges[k * 3u]; let b = params.edges[k * 3u + 1u]; let step_ = params.edges[k * 3u + 2u].xyz;
                let one = beside(at, base + a.xyz, base + b.xyz, kind);
                if (one.off > 2.4) { continue; }
                let unit = unit_at(one.deep, kind);
                // A line is as fine as its place is far, down to what a needle leaves; what would be finer is not drawn.
                let wide = a.w * clamp(select(unit / params.middle.z, unit / 150.0, kind == 2), 0.0, 1.35);
                if (wide < 0.16) { continue; }
                if (!seen_place(one.place + step_, kind, 0.012)) { continue; }
                made.ink = max(made.ink, clamp((max(wide, 0.62) / 2.0 - one.off) * ratio + 0.5, 0.0, 1.0));
                if (group == 1 && k >= u32(params.halls.z) && hit.what != TREAD) { made.halo = max(made.halo, clamp(2.0 - one.off, 0.0, 1.0)); }
            }
            let from_bar = select(0u, u32(params.halls.y), group == 1); let to_bar = select(u32(params.halls.y), params.bars_count / 2u, group == 1);
            for (var k = from_bar; k < to_bar; k++) {
                let a = params.bars[k * 2u]; let b = params.bars[k * 2u + 1u];
                let one = beside(at, base + a.xyz, base + b.xyz, kind);
                let unit = unit_at(one.deep, kind); let half_ = a.w * unit;
                if (one.off > half_ + 2.0 || one.deep > best || unit < 28.0) { continue; }
                if (!seen_place(one.place, kind, a.w + 0.02)) { continue; }
                let line = clamp(0.80 * select(unit / params.middle.z, unit / 150.0, kind == 2), 0.62, 1.0);
                var ink = 0.0; var reach = 0.0;
                if (half_ > 0.85) {
                    // Turned from the lamps, which hang over it, a bar has its heavier line, and more of it the less light comes there.
                    let shade = select(0.0, 1.0 - exp(-params.dust * max(one.deep - 2.4, 0.0)), kind == 2);
                    let own = select(line, line * 1.5 + half_ * shade, one.side > 0.0);
                    reach = half_ + line * 0.5;
                    ink = clamp((own - (reach - one.off)) * ratio + 0.5, 0.0, 1.0);
                } else {
                    reach = line / 2.0 + 0.62;
                    ink = clamp((line / 2.0 - one.off) * ratio + 0.5, 0.0, 1.0);
                }
                let cover = clamp((reach - one.off) * ratio + 0.5, 0.0, 1.0);
                if (cover <= 0.0) { continue; }
                best = one.deep; bar_ink = ink; bar_cover = cover; made.deep = distance(one.place, sees.from_);
            }
            if (group == 1) { continue; }
            for (var k = 0; k < 2; k++) {
                let side = f32(2 * k - 1); let lamp = base + vec3(LAMP_X, LAMP_Y, LAMP_Z) * vec3(side, 1.0, side);
                if (select(lamp.z + CUT, params.eye.y - lamp.y - 0.3, kind == 2) < 0.0) { continue; }
                let p = placed(lamp, kind); let unit = unit_at(p.z, kind); let off = length(at - p.xy); let globe = GLOBE * unit;
                if (off > globe + 0.62 * unit || !seen_place(lamp, kind, GLOBE)) { continue; }
                made.glow = min(made.glow, smoothstep(globe + 0.05 * unit, globe + 0.60 * unit, off));
                if (off < globe + 0.6 && p.z < best) { best = p.z; made.deep = distance(lamp, sees.from_); bar_cover = 1.0; bar_ink = clamp((0.42 - abs(off - globe)) * ratio + 0.5, 0.0, 1.0); }
            }
        } }
    }
    made.bare = bar_cover; made.ink = mix(made.ink, bar_ink, bar_cover);
    return made;
}
"""
