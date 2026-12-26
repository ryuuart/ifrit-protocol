// A man in a T-shirt and jeans who keeps time on the spot, filmed in a studio against nothing: what is not him is clear,
// and the edge of a hand that moves is as clear as the part of the exposure it was not there. His weight goes from one
// foot to the other once in `beat` seconds, and all that he does follows from that: the knee under it straightens, the
// hips go over it, the shoulders lean back against them and the arms swing behind. He is found by walking rays.

const SKIN = 0.0;
const SHIRT = 1.0;
const JEANS = 2.0;
const HAIR = 3.0;
const SHOE = 4.0;
const HEAD = 1.09;  // how much larger his head is than it is drawn

struct Pose {
    pelvis: vec3<f32>, chest: vec3<f32>, head: vec3<f32>, nod: f32, look: f32,
    hips: array<vec3<f32>, 2>, knees: array<vec3<f32>, 2>, ankles: array<vec3<f32>, 2>,
    shoulders: array<vec3<f32>, 2>, elbows: array<vec3<f32>, 2>, wrists: array<vec3<f32>, 2>,
}

struct Near { away: f32, what: f32 }  // how far a surface is, and which

// Where a knee or an elbow is, of two bones between two places, bent the way it bends.
fn bent(start: vec3<f32>, end: vec3<f32>, first: f32, second: f32, toward: vec3<f32>) -> vec3<f32> {
    let way = normalize(end - start);
    let far = min(distance(start, end), first + second - 0.002);
    let along = (first * first - second * second + far * far) / (2.0 * far);
    return start + way * along + normalize(toward - way * dot(toward, way)) * sqrt(max(0.0, first * first - along * along));
}

fn pose(time: f32) -> Pose {
    let turn = 6.2831853 * time / params.beat;
    let over = sin(turn);           // -1 with his weight on the one foot, 1 on the other
    let late = sin(turn - 0.7);     // what hangs from him comes after
    let dip = cos(2.0 * turn);
    var now: Pose;
    now.pelvis = vec3<f32>(0.070 * over, 0.925 + 0.014 * dip, 0.0);
    now.chest = now.pelvis + vec3<f32>(-0.075 * over - 0.015, 0.470, 0.015 - 0.015 * dip);
    now.head = now.chest + vec3<f32>(0.035 * late, 0.226, 0.040);
    now.nod = 0.10 * cos(2.0 * turn - 0.6);
    now.look = 0.30 * sin(turn * 0.5 + 0.9);
    for (var side = 0; side < 2; side++) {
        let out = f32(side) * 2.0 - 1.0;
        let bears = 0.5 + 0.5 * out * over;     // how much of his weight is on this foot
        let lifted = (1.0 - bears) * (1.0 - bears);
        now.hips[side] = now.pelvis + vec3<f32>(0.092 * out, -0.035 + 0.018 * out * over, 0.0);
        now.ankles[side] = vec3<f32>(0.150 * out + 0.01, 0.095 + 0.035 * lifted, 0.03 - 0.02 * lifted);
        now.knees[side] = bent(now.hips[side], now.ankles[side], 0.425, 0.420, vec3<f32>(0.62 * out, 0.0, 1.0));
        now.shoulders[side] = now.chest + vec3<f32>(0.178 * out, -0.016 - 0.022 * out * over, -0.02 * out * late);
        // One hand is held out and the other nearer the hip, and they trade as he goes over.
        let swing = 0.5 + 0.5 * out * late;
        let hand = mix(vec3<f32>(0.03 * out, -0.42, 0.24), vec3<f32>(0.25 * out, -0.25, 0.29), swing);
        now.wrists[side] = now.shoulders[side] + hand + vec3<f32>(0.0, 0.025 * dip, 0.0);
        now.elbows[side] = bent(now.shoulders[side], now.wrists[side], 0.285, 0.255, vec3<f32>(0.45 * out, -0.5, -0.75));
    }
    return now;
}

fn ball(at: vec3<f32>, radii: vec3<f32>) -> f32 {
    let far = length(at / radii);
    return far * (far - 1.0) / max(length(at / (radii * radii)), 1.0e-4);
}

fn limb(at: vec3<f32>, start: vec3<f32>, end: vec3<f32>, first: f32, second: f32) -> f32 {
    let along = clamp(dot(at - start, end - start) / dot(end - start, end - start), 0.0, 1.0);
    return length(at - mix(start, end, along)) - mix(first, second, along);
}

fn joined(first: f32, second: f32, round: f32) -> f32 {
    let share = clamp(0.5 + 0.5 * (second - first) / round, 0.0, 1.0);
    return mix(second, first, share) - round * share * (1.0 - share);
}

// Seen from the head: its own right, up and forward.
fn facing(at: vec3<f32>, now: Pose) -> vec3<f32> {
    let p = (at - now.head) / HEAD;
    let a = vec2<f32>(cos(now.look), sin(now.look));
    let q = vec3<f32>(a.x * p.x - a.y * p.z, p.y, a.y * p.x + a.x * p.z);
    let b = vec2<f32>(cos(now.nod), sin(now.nod));
    return vec3<f32>(q.x, b.x * q.y + b.y * q.z, b.x * q.z - b.y * q.y);
}

fn body(at: vec3<f32>, now: Pose) -> Near {
    // The shirt hangs from the shoulders, touches the chest and stands off the waist, and ends below the belt.
    let rise = (at.y - now.pelvis.y) / (now.chest.y - now.pelvis.y);
    let middle = mix(now.pelvis, now.chest, clamp(rise, -0.2, 1.1));
    let wide = mix(0.186, 0.208, smoothstep(0.15, 0.85, rise)) + 0.014 * smoothstep(0.2, -0.2, rise);
    let deep = mix(0.140, 0.132, smoothstep(0.2, 0.8, rise));
    let p = at - middle;
    // Cloth that is pulled one way lies in folds across that: slack over the belt, and drawn from the arms to the waist.
    let slack = noise(vec2<f32>(at.x * 7.0 - p.y * 2.0 + 9.0, at.y * 23.0 + at.x * 5.0));
    let drawn = mix(noise(vec2<f32>(p.x * 24.0 - p.y * 11.0, p.y * 6.0 + 3.0)), noise(vec2<f32>(p.x * 24.0 + p.y * 11.0, p.y * 6.0 + 8.0)),
                    smoothstep(-0.10, 0.10, p.x));
    let folds = 0.030 * (slack - 0.5) * smoothstep(0.8, 0.05, rise) + 0.024 * (drawn - 0.5);
    let drum = vec2<f32>(p.x / wide, p.z / deep);
    var shirt = length(drum) * (length(drum) - 1.0) / max(length(drum / vec2<f32>(wide, deep)), 1.0e-4);
    let slope = at.y - (now.chest.y + 0.090 - 0.31 * sqrt(p.x * p.x + 0.0009) + 0.5 * (now.shoulders[1].y - now.shoulders[0].y) * p.x / 0.36);
    shirt = -joined(-shirt, -slope * 0.92, 0.06) + folds;
    // Its neck is cut round.
    shirt = max(shirt, -ball(at - now.chest - vec3<f32>(0.0, 0.105, 0.03), vec3<f32>(0.078, 0.062, 0.090)));
    var arms = 1.0e3;
    var jeans = 1.0e3;
    var shoes = 1.0e3;
    for (var side = 0; side < 2; side++) {
        let shoulder = now.shoulders[side];
        let elbow = now.elbows[side];
        let wrist = now.wrists[side];
        let sleeve = mix(shoulder, elbow, 0.62);
        let down = normalize(elbow - shoulder);
        let hem = dot(at - sleeve, down);
        let tube = limb(at, shoulder, sleeve + down * 0.06, 0.058, 0.077) + 0.010 * (drawn - 0.5) + 0.008 * (slack - 0.5);
        shirt = joined(shirt, max(tube, hem), 0.085);

        arms = min(arms, joined(limb(at, shoulder, elbow, 0.046, 0.038), limb(at, elbow, wrist, 0.040, 0.025), 0.02));
        // A loose fist, with the thumb over it.
        let on = normalize(wrist - elbow);
        let palm = wrist + on * 0.055;
        var hand = joined(limb(at, wrist, palm, 0.024, 0.036), limb(at, palm, palm + on * 0.028 + vec3<f32>(0.0, -0.018, 0.018), 0.034, 0.026), 0.02);
        hand = joined(hand, limb(at, palm - on * 0.02, palm + on * 0.03 + vec3<f32>(0.0, 0.030, 0.022), 0.014, 0.011), 0.010);
        arms = joined(arms, hand, 0.012);

        let hip = now.hips[side];
        let knee = now.knees[side];
        let ankle = now.ankles[side];
        // Denim is stiff. It breaks in short folds at the knee and the groin, and piles up on the shoe.
        let low = smoothstep(0.30, 0.06, at.y - 0.03);
        let bend = exp(-pow((at.y - knee.y + 0.02) / 0.09, 2.0));
        let groin = exp(-pow((at.y - hip.y + 0.06) / 0.07, 2.0));
        let breaks = noise(vec2<f32>(at.x * 9.0 + f32(side) * 7.0, at.y * 34.0 + 12.0 * at.x)) - 0.5;
        let leg = joined(limb(at, hip, knee, 0.094, 0.071), limb(at, knee, ankle + vec3<f32>(0.0, -0.045, -0.012), 0.069, 0.076), 0.03);
        jeans = joined(jeans, max(leg - breaks * (0.006 + 0.026 * low + 0.018 * bend + 0.014 * groin), 0.045 - at.y), 0.035);

        // A canvas shoe, seen from the front and a little above.
        let foot = at - ankle - vec3<f32>(0.022 * (f32(side) * 2.0 - 1.0), -0.062, 0.045);
        shoes = min(shoes, max(ball(foot - vec3<f32>(0.0, 0.003, 0.0), vec3<f32>(0.050, 0.052, 0.135)), -0.033 - foot.y));
    }
    jeans = joined(jeans, ball(at - now.pelvis - vec3<f32>(0.0, 0.01, -0.012), vec3<f32>(0.158, 0.120, 0.112)), 0.05);
    // It lies over what is under it, and is cut off below the belt.
    shirt = joined(shirt, jeans - 0.012, 0.03);
    shirt = max(shirt, now.pelvis.y - 0.085 + 0.010 * sin(at.x * 17.0 + 2.0) - at.y);

    let face = facing(at, now);
    var skin = limb(at, now.chest + vec3<f32>(0.0, 0.06, -0.01), now.head + vec3<f32>(0.0, -0.06, -0.015), 0.062, 0.056);
    var head = ball(face - vec3<f32>(0.0, 0.030, -0.012), vec3<f32>(0.077, 0.100, 0.096));
    head = joined(head, ball(face - vec3<f32>(0.0, -0.058, 0.020), vec3<f32>(0.056, 0.058, 0.066)), 0.035);
    head = joined(head, limb(face, vec3<f32>(0.0, 0.022, 0.082), vec3<f32>(0.0, -0.018, 0.103), 0.009, 0.014), 0.014);
    head = min(head, ball(vec3<f32>(abs(face.x) - 0.080, face.y, face.z + 0.008), vec3<f32>(0.012, 0.030, 0.018)));
    skin = min(joined(skin, head * HEAD, 0.02), arms);
    let curls = noise(face.xy * 58.0 + face.z * 41.0) * 0.6 + noise(face.zy * 74.0 + face.x * 37.0) * 0.4;
    var hair = ball(face - vec3<f32>(0.0, 0.050, -0.022), vec3<f32>(0.088, 0.100, 0.104)) - 0.022 * (curls - 0.35);
    hair = max(hair, dot(face - vec3<f32>(0.0, 0.078, 0.070), normalize(vec3<f32>(0.0, -0.50, 1.0))));

    hair *= HEAD;

    var found = Near(skin, SKIN);
    if shirt < found.away { found = Near(shirt, SHIRT); }
    if jeans < found.away { found = Near(jeans, JEANS); }
    if hair < found.away { found = Near(hair, HAIR); }
    if shoes < found.away { found = Near(shoes, SHOE); }
    return found;
}

fn over(under: vec3<f32>, ink: vec3<f32>, cover: f32) -> vec3<f32> { return mix(under, ink, clamp(cover, 0.0, 1.0)); }
fn spot(at: vec2<f32>, radii: vec2<f32>) -> f32 { return smoothstep(1.25, 0.75, length(at / radii)); }

// The colour of what he is and wears, at a place of it, as it would be in even light.
fn dyed(what: f32, at: vec3<f32>, now: Pose) -> vec3<f32> {
    if what == SHIRT { return params.shirt.rgb * (0.93 + 0.14 * noise(at.xy * 150.0)); }
    if what == HAIR { return params.hair.rgb; }
    if what == SHOE {
        let side = select(0, 1, at.x > 0.01);
        return select(vec3<f32>(0.055), vec3<f32>(0.78, 0.76, 0.70), at.y < now.ankles[side].y - 0.076 || at.z > now.ankles[side].z + 0.166);
    }
    if what == JEANS {
        // Indigo goes first where the cloth is rubbed: the front of the thigh, the knee, and every fold's ridge.
        let side = select(0, 1, at.x > now.pelvis.x);
        let axis = mix(now.hips[side], now.knees[side], clamp((now.hips[side].y - at.y) / 0.42, 0.0, 1.0));
        let worn = exp(-pow((at.x - axis.x) / 0.045, 2.0)) * smoothstep(0.36, 0.62, at.y) * smoothstep(0.93, 0.78, at.y);
        let twill = 0.88 + 0.24 * noise(vec2<f32>(at.x * 90.0, at.y * 190.0));
        let seam = spot(vec2<f32>(at.x - now.pelvis.x, at.y - now.pelvis.y + 0.045), vec2<f32>(0.004, 0.070));
        return over(mix(params.denim.rgb, params.denim.rgb * 0.5 + 0.20, 0.75 * worn) * twill * mix(0.72, 1.0, smoothstep(0.1, 0.5, at.y)),
                    params.denim.rgb * 0.3, 0.7 * seam);
    }
    var ink = params.skin.rgb;
    let face = facing(at, now);
    if face.z > 0.02 && abs(face.y) < 0.13 && length(face) < 0.17 {
        let x = abs(face.x);
        // He has shaved this morning and not since.
        ink = over(ink, params.hair.rgb * 1.3 + ink * 0.35, 0.36 * smoothstep(-0.025, -0.055, face.y) * smoothstep(0.0, 0.05, face.z));
        ink = over(ink, ink * 0.55, 0.7 * spot(vec2<f32>(x - 0.031, face.y - 0.020), vec2<f32>(0.022, 0.014)));
        ink = over(ink, params.hair.rgb, spot(vec2<f32>(x - 0.031, face.y - 0.016), vec2<f32>(0.013, 0.006)));
        ink = over(ink, params.hair.rgb, 0.9 * spot(vec2<f32>(x - 0.032, face.y - 0.040 + 5.0 * pow(x - 0.028, 2.0)), vec2<f32>(0.022, 0.0055)));
        let smile = face.y + 0.052 - 9.0 * face.x * face.x;
        ink = over(ink, ink * vec3<f32>(0.62, 0.36, 0.34), spot(vec2<f32>(face.x, smile), vec2<f32>(0.036, 0.015)));
        ink = over(ink, vec3<f32>(0.80, 0.77, 0.70), spot(vec2<f32>(face.x, smile - 0.001), vec2<f32>(0.028, 0.0075)));
    }
    return ink;
}

fn seen(uv: vec2<f32>, now: Pose) -> vec4<f32> {
    let room = params.high * vec2<f32>((uv.x - 0.5) * frame.resolution.x / frame.resolution.y, 0.5 - uv.y) + vec2<f32>(0.0, 0.885);
    if abs(room.x) > 0.78 || room.y > 1.90 || room.y < -0.05 { return vec4<f32>(0.0); }
    let eye = vec3<f32>(0.0, 1.10, 5.2);
    let ray = normalize(vec3<f32>(room, 0.0) - eye);
    var along = 4.55;
    var found = Near(1.0, 0.0);
    for (var step = 0; step < 90; step++) {
        found = body(eye + ray * along, now);
        if found.away < 0.0008 || along > 5.75 { break; }
        along += found.away * 0.72;
    }
    if along > 5.75 || found.away > 0.004 { return vec4<f32>(0.0); }
    let at = eye + ray * along;
    let e = vec2<f32>(0.0022, -0.0022);
    let out = normalize(e.xyy * body(at + e.xyy, now).away + e.yyx * body(at + e.yyx, now).away
                      + e.yxy * body(at + e.yxy, now).away + e.xxx * body(at + e.xxx, now).away);

    // A large soft lamp up on the left, a weaker one on the right, and the pale room.
    let key = normalize(vec3<f32>(-0.55, 0.62, 0.66));
    var shadow = 1.0;
    var far = 0.02;
    for (var step = 0; step < 12; step++) {
        let clear = body(at + out * 0.008 + key * far, now).away;
        shadow = min(shadow, 0.5 + 0.5 * clear / (0.16 * far));
        far += clamp(clear, 0.015, 0.09);
    }
    shadow = smoothstep(0.0, 1.0, shadow);
    let hollow = 0.35 + 0.65 * clamp(body(at + out * 0.06, now).away / 0.06, 0.0, 1.0);
    let lit = max(0.0, (dot(out, key) + 0.18) / 1.18) * shadow;
    let second = max(0.0, dot(out, normalize(vec3<f32>(0.75, 0.25, 0.60))));
    let light = (1.18 * lit * vec3<f32>(1.0, 0.97, 0.92) + 0.20 * second * vec3<f32>(0.90, 0.96, 1.0)
                 + (0.08 + 0.15 * (0.5 + 0.5 * out.y)) * vec3<f32>(0.95, 0.98, 1.0)) * hollow;
    let gloss = select(0.0, 0.10, found.what == SKIN || found.what == HAIR) * pow(max(0.0, dot(reflect(ray, out), key)), 9.0) * shadow;
    // The dyes are stated as a screen shows them, and light adds up before the screen's curve.
    let color = pow(dyed(found.what, at, now), vec3<f32>(2.2)) * light * 1.25 + gloss;
    return vec4<f32>(pow(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), vec3<f32>(1.0 / 2.2)), 1.0);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    // The shutter is open for half of each frame: nine looks at him in that time, each at another ninth of the pixel.
    var light = vec4<f32>(0.0);
    for (var look = 0; look < 9; look++) {
        let jog = (vec2<f32>(f32(look % 3), f32(look / 3)) - 1.0) / 3.0;
        light += seen(uv + jog / frame.resolution, pose(frame.time + f32((look * 4) % 9) * params.shutter / 9.0));
    }
    return light / 9.0;
}
