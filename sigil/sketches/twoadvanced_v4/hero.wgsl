// The harbour of the mainframe: three pods afloat before a gate, with a city behind it.
//
// Lengths are metres, y is up, the water lies at 0 and the eye looks along z.
// `stage` is how far the picture is from finished: 0 the shot, 1 the boards,
// 2 the rig test, 3 the plate with nothing afloat on it.

const GATE = vec3(0.0, 9.0, 60.0);
const GATE_RADIUS = 12.0;
const HAZE = vec3(0.010, 0.225, 0.245);
const LIGHT = vec3(0.10, 0.86, 0.88);
const FAR = 400.0;

struct Struck { distance: f32, part: f32 }

fn chance_at(cell: vec2<f32>) -> f32 {
    var q = fract(vec3(cell.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

fn rough(p: vec2<f32>) -> f32 {
    let cell = floor(p);
    let part = fract(p);
    let eased = part * part * (3.0 - 2.0 * part);
    return mix(mix(chance_at(cell), chance_at(cell + vec2(1.0, 0.0)), eased.x),
               mix(chance_at(cell + vec2(0.0, 1.0)), chance_at(cell + vec2(1.0, 1.0)), eased.x), eased.y);
}

fn billows(p: vec2<f32>) -> f32 {
    return 0.5 * rough(p) + 0.27 * rough(p * 2.1 + 7.3) + 0.15 * rough(p * 4.3 + 1.9) + 0.08 * rough(p * 8.7);
}

// Where a pod floats: x, how high it rides, z, and the way it is turned.
fn pod_at(index: i32) -> vec4<f32> {
    let swell = sin(params.time * 1.25 + f32(index) * 2.1) * 0.13 + sin(params.time * 0.7 + f32(index)) * 0.07;
    if (index == 0) { return vec4(-6.6, 0.95 + swell, 1.0, -0.42); }
    if (index == 1) { return vec4(7.4, 0.9 + swell, 5.5, 0.5); }
    return vec4(-0.9, 0.85 + swell, 17.0, 0.12);
}

fn into_pod(p: vec3<f32>, index: i32) -> vec3<f32> {
    let at = pod_at(index);
    let q = p - at.xyz;
    let roll = 0.05 * sin(params.time * 0.9 + f32(index) * 1.7);
    let c = cos(at.w); let s = sin(at.w);
    let turned = vec3(c * q.x + s * q.z, q.y, -s * q.x + c * q.z);
    return vec3(turned.x + roll * turned.y, turned.y - roll * turned.x, turned.z);
}

fn superellipsoid(p: vec3<f32>, size: vec3<f32>, power: f32) -> f32 {
    let q = pow(abs(p / size), vec3(power));
    return (pow(q.x + q.y + q.z, 1.0 / power) - 1.0) * min(size.x, min(size.y, size.z));
}

fn block(p: vec3<f32>, half_size: vec3<f32>, radius: f32) -> f32 {
    let q = abs(p) - half_size + radius;
    return length(max(q, vec3(0.0))) + min(max(q.x, max(q.y, q.z)), 0.0) - radius;
}

fn nearer(a: Struck, distance: f32, part: f32) -> Struck {
    if (distance < a.distance) { return Struck(distance, part); }
    return a;
}

// A pod in its own room, its face to -z. Parts: 1 the shell, 2 bare metal, 3 the visor, 4 a lamp.
fn pod(p: vec3<f32>) -> Struck {
    let shell = superellipsoid(p, vec3(2.35, 1.62, 2.1), 2.7);
    let side = vec3(abs(p.x), p.y, p.z);
    // The two halves of the shell part at a seam, and the face is cut back for the visor and the grille.
    var hull = max(shell, -max(abs(p.y + 0.42) - 0.045, -(shell + 0.12)));
    let face = max(block(vec3(p.x, p.y - 0.34 - 0.05 * p.x * p.x, p.z + 1.6), vec3(1.62, 0.40, 1.3), 0.3), -(shell + 0.26));
    hull = max(hull, -face);
    let grille = max(block(vec3(p.x, p.y + 0.86, p.z + 1.6), vec3(0.8, 0.2, 1.4), 0.1), -(shell + 0.16));
    hull = max(hull, -grille);
    var struck = Struck(hull, 1.0);
    let visor = max(shell + 0.17, block(vec3(p.x, p.y - 0.34 - 0.05 * p.x * p.x, p.z + 1.6), vec3(1.5, 0.27, 1.3), 0.2));
    struck = nearer(struck, visor, 3.0);
    let fins = max(shell + 0.05, max(block(vec3(p.x, p.y + 0.86, p.z + 1.6), vec3(0.8, 0.2, 1.4), 0.02),
                                     abs(fract(p.x * 4.5) - 0.5) / 4.5 - 0.035));
    struck = nearer(struck, fins, 2.0);
    // On each side an engine on a strut, with its mouth lit.
    let engine = side - vec3(2.75, -0.32, 0.1);
    let round = length(engine.xy);
    let barrel = max(round - 0.52 + 0.05 * engine.z * engine.z, abs(engine.z) - 1.15) - 0.05;
    let bored = max(barrel, -max(round - 0.34, engine.z + 0.5));
    struck = nearer(struck, bored, 2.0);
    struck = nearer(struck, max(abs(length(engine.xy) - 0.50) - 0.09, abs(abs(engine.z) - 0.62) - 0.07), 1.0);
    struck = nearer(struck, max(round - 0.3, abs(engine.z + 0.58) - 0.05), 4.0);
    struck = nearer(struck, block(side - vec3(2.25, -0.2, 0.15), vec3(0.5, 0.11, 0.55), 0.06), 2.0);
    // A spine over the back, with a mast that leans the way it goes.
    let spine = block(p - vec3(0.0, 1.45, 0.55), vec3(0.2, 0.32, 1.05), 0.12);
    struck = nearer(struck, spine, 1.0);
    let mast = p - vec3(0.0, 2.1, 1.0);
    struck = nearer(struck, block(vec3(mast.x, mast.y, mast.z - 0.35 * mast.y), vec3(0.03, 0.75, 0.07), 0.02), 2.0);
    return nearer(struck, length(mast - vec3(0.0, 0.8, 0.28)) - 0.09, 4.0);
}

// Where a pod's lamps are in its own room: the mouths of its two engines, and the lamp of its mast.
const MOUTH = vec3(2.75, -0.32, -0.55);
const MASTHEAD = vec3(0.0, 2.9, 1.28);
const EMBER = vec3(1.0, 0.30, 0.13);

fn out_of_pod(q: vec3<f32>, index: i32) -> vec3<f32> {
    let at = pod_at(index);
    let roll = 0.05 * sin(params.time * 0.9 + f32(index) * 1.7);
    let level = vec2(q.x - roll * q.y, q.y + roll * q.x) / (1.0 + roll * roll);
    let c = cos(at.w); let s = sin(at.w);
    return at.xyz + vec3(c * level.x - s * q.z, level.y, s * level.x + c * q.z);
}

// How bright the lamp on a mast is: it goes out for a moment, each pod's at another time.
fn beat(index: i32) -> f32 {
    return 0.25 + 0.75 * smoothstep(0.0, 0.25, sin(params.time * 2.2 + f32(index) * 2.1) + 0.7);
}

// The light that a lamp throws into the damp air before it, as far as the ray goes before it meets something.
fn halo(origin: vec3<f32>, way: vec3<f32>, reach: f32, lamp: vec3<f32>, wide: f32) -> f32 {
    let to = lamp - origin;
    let along = dot(to, way);
    if (along < 0.0 || along > reach + 0.35) { return 0.0; }
    let off = length(to - way * along) / wide;
    return exp(-off * off * 6.0) * 0.8 + 0.16 * exp(-off * 1.7);
}

fn lamps(origin: vec3<f32>, way: vec3<f32>, reach: f32) -> vec3<f32> {
    if (params.stage > 2.5) { return vec3(0.0); }
    var light = 0.0;
    for (var index = 0; index < 3; index++) {
        let mast = out_of_pod(MASTHEAD, index);
        light += halo(origin, way, reach, mast, 0.34) * beat(index);
        for (var side = -1.0; side < 2.0; side += 2.0) {
            let mouth = out_of_pod(MOUTH * vec3(side, 1.0, 1.0), index);
            // A mouth lights what is before it and nothing behind.
            let before = normalize(out_of_pod(MOUTH * vec3(side, 1.0, 1.0) - vec3(0.0, 0.0, 1.0), index) - mouth);
            light += halo(origin, way, reach, mouth, 0.62) * smoothstep(0.0, 0.8, -dot(before, way));
        }
    }
    return EMBER * light;
}

fn march(origin: vec3<f32>, way: vec3<f32>, steps: i32) -> vec3<f32> {
    // The distance, the part and the pod, or a distance past everything.
    var best = vec3(FAR, 0.0, 0.0);
    if (params.stage > 2.5) { return best; }
    for (var index = 0; index < 3; index++) {
        let at = pod_at(index);
        let to = origin - at.xyz;
        let b = dot(to, way);
        let inside = b * b - dot(to, to) + 3.75 * 3.75;
        if (inside < 0.0) { continue; }
        var along = max(-b - sqrt(inside), 0.0);
        let end = min(-b + sqrt(inside), best.x);
        for (var step = 0; step < steps; step++) {
            let struck = pod(into_pod(origin + way * along, index));
            if (struck.distance < 0.0012 * along + 0.001) {
                best = vec3(along, struck.part, f32(index));
                break;
            }
            along += struck.distance * 0.8;
            if (along > end) { break; }
        }
    }
    return best;
}

fn facing(p: vec3<f32>, index: i32) -> vec3<f32> {
    let e = vec2(0.006, -0.006);
    return normalize(e.xyy * pod(into_pod(p + e.xyy, index)).distance + e.yyx * pod(into_pod(p + e.yyx, index)).distance
                   + e.yxy * pod(into_pod(p + e.yxy, index)).distance + e.xxx * pod(into_pod(p + e.xxx, index)).distance);
}

// The gate: a ring of two bands broken at its quarters, notched like a dial, about a disc of light.
fn gate(p: vec2<f32>) -> vec4<f32> {
    let radius = length(p) / GATE_RADIUS;
    let round = atan2(p.y, p.x) / 6.2831853;
    let soft = 0.006;
    let turn = params.time * 0.012;
    let quarter = abs(fract((round + 0.125) * 4.0) - 0.5);
    let outer = smoothstep(soft, -soft, abs(radius - 0.96) - 0.034) * smoothstep(0.455, 0.45, quarter);
    let notch = step(0.32, abs(fract((round + turn) * 72.0) - 0.5));
    let dial = smoothstep(soft, -soft, abs(radius - 0.86) - 0.018) * notch;
    let slow = abs(fract((round - turn * 2.0) * 3.0) - 0.5);
    let inner = smoothstep(soft, -soft, abs(radius - 0.68) - 0.010) * smoothstep(0.42, 0.41, slow);
    let hair = smoothstep(soft, -soft, abs(radius - 0.55) - 0.003);
    let disc = smoothstep(0.50, 0.46, radius);
    let mottled = 0.72 + 0.4 * billows(p * 0.42 + vec2(3.0, 0.0)) - 0.35 * billows(p * 1.1);
    let lit = vec3(0.62, 0.98, 0.97) * outer * 0.9 + LIGHT * (dial * 0.55 + inner * 0.8 + hair * 0.5)
            + mix(LIGHT, vec3(0.72, 1.0, 0.98), 0.45 * params.glow) * disc * mottled * (0.35 + 0.5 * params.glow);
    return vec4(lit, clamp(outer + 0.6 * dial + inner + 0.92 * disc, 0.0, 1.0));
}

// One rank of the city on an upright plane: its towers stand in lots, with a setback, a mast and lit floors.
fn rank(p: vec2<f32>, lot: f32, tall: f32, seed: f32, depth: f32) -> vec4<f32> {
    let number = floor(p.x / lot);
    let across = p.x / lot - number;
    let grown = chance_at(vec2(number, seed));
    let kept = clamp(abs(number * lot + 0.5 * lot) / (GATE_RADIUS * 1.4), 0.32, 1.0);
    let height = tall * (0.28 + 0.72 * grown * grown) * kept;
    let shoulder = 0.10 + 0.14 * chance_at(vec2(number, seed + 1.0));
    let cut = height * (0.62 + 0.25 * chance_at(vec2(number, seed + 2.0)));
    let edge = select(0.04, 0.04 + shoulder, p.y > cut);
    let slant = height - (across - 0.5) * lot * (chance_at(vec2(number, seed + 3.0)) - 0.5) * 1.3;
    var solid = step(edge, across) * step(across, 1.0 - edge) * step(p.y, slant);
    let mast = step(abs(across - 0.5), 0.02) * step(p.y, height * 1.22) * step(0.6, chance_at(vec2(number, seed + 4.0)));
    solid = max(solid, mast);
    // The wall that looks to the gate takes its light; the other is turned away.
    let inward = select(across, 1.0 - across, number * lot + 0.5 * lot > 0.0);
    let wall = 0.20 + 0.65 * smoothstep(0.66, 0.70, inward) * exp(-abs(p.x) * 0.018);
    let floors = vec2(across * floor(lot * 2.6), p.y * 1.7);
    let window = step(0.30, fract(floors.x)) * step(0.42, fract(floors.y));
    let on = step(0.74, chance_at(floor(floors) + vec2(number * 17.0, seed * 31.0)));
    let wide = step(0.93, chance_at(vec2(floor(p.y * 0.4), number + seed)));
    let lamp = window * on * 1.15 + wide * step(0.6, fract(p.y * 0.4)) * 0.7;
    let base = exp(-p.y * 0.13);
    let color = mix(vec3(0.004, 0.030, 0.036) + LIGHT * wall * 0.10, HAZE, depth) + LIGHT * lamp * (0.62 - 0.35 * depth)
              + HAZE * base * (0.35 + depth);
    return vec4(color, solid);
}

// Whatever a ray meets beyond the water: the sky, the city in four ranks, the gate among them, and the shafts.
fn beyond(origin: vec3<f32>, way: vec3<f32>) -> vec3<f32> {
    let ahead = max(way.z, 0.02);
    let at_gate = origin + way * ((GATE.z - origin.z) / ahead);
    let from_gate = length(at_gate.xy - GATE.xy) / GATE_RADIUS;
    let cloud = billows(vec2(way.x * 5.0 + params.time * 0.012, way.y * 22.0));
    var color = mix(vec3(0.002, 0.016, 0.022), HAZE * 0.75, exp(-max(way.y, 0.0) * 9.0));
    color += LIGHT * 0.33 * exp(-from_gate * 1.15) * (0.55 + 0.6 * params.glow) + HAZE * 0.7 * smoothstep(0.45, 0.8, cloud) * exp(-abs(way.y) * 5.0);
    for (var index = 3; index >= 0; index--) {
        let depth = f32(index) / 3.0;
        let z = 82.0 + 46.0 * f32(index);
        let p = origin + way * ((z - origin.z) / ahead);
        let tower = rank(p.xy, 6.0 - 0.6 * f32(index), 15.0 + 10.0 * f32(index), 11.0 + 7.0 * f32(index), 0.18 + 0.68 * depth);
        if (p.y > -0.5) { color = mix(color, tower.rgb, tower.a); }
        color = mix(color, HAZE * (0.8 + 0.5 * params.glow), 0.16 * exp(-max(p.y, 0.0) * 0.16));
    }
    // Shafts of light stand over the roofs, each wider the higher it goes.
    for (var index = 0; index < 5; index++) {
        let place = -46.0 + 23.0 * f32(index) + 6.0 * chance_at(vec2(f32(index), 5.0));
        let lean = (at_gate.x - place - 0.05 * at_gate.y * (f32(index) - 2.0)) / (0.55 + 0.05 * max(at_gate.y, 0.0));
        color += LIGHT * 0.17 * exp(-lean * lean) * exp(-max(at_gate.y, 0.0) * 0.035);
    }
    let ring = gate(at_gate.xy - GATE.xy);
    color = mix(color, ring.rgb, ring.a * 0.9) + LIGHT * 0.20 * exp(-abs(from_gate - 0.96) * 12.0);
    // The nearest rank stands before the gate, a low black quay with its lamps.
    let quay = origin + way * ((48.0 - origin.z) / ahead);
    let shed = rank(quay.xy + vec2(3.0, 0.0), 4.2, 5.2 * smoothstep(5.0, 22.0, abs(quay.x)) + 0.5, 3.0, 0.10);
    if (quay.y > -0.5) { color = mix(color, shed.rgb * 0.8, shed.a * step(0.25, chance_at(vec2(floor((quay.x + 3.0) / 4.2), 77.0)))); }
    return color;
}

fn pod_color(p: vec3<f32>, way: vec3<f32>, normal: vec3<f32>, part: f32, index: i32) -> vec3<f32> {
    let q = into_pod(p, index);
    let to_gate = normalize(GATE - p);
    let rim = pow(1.0 - max(dot(normal, -way), 0.0), 3.0);
    let bounced = reflect(way, normal);
    var mirror = HAZE * (0.25 + 0.75 * smoothstep(-0.2, 0.6, bounced.y));
    if (bounced.z > 0.05) { mirror = beyond(p, bounced); }
    let back = max(dot(normal, to_gate), 0.0);
    let above = 0.5 + 0.5 * normal.y;
    let key = pow(max(dot(normal, normalize(vec3(-0.35, 0.75, -0.55))), 0.0), 1.5);
    let sheen = pow(max(dot(bounced, normalize(vec3(-0.25, 0.8, -0.5))), 0.0), 40.0);
    if (part > 3.5) {
        if (q.y > 1.0) { return mix(EMBER * 0.8, vec3(1.0, 0.85, 0.7), pow(max(dot(normal, -way), 0.0), 2.0)) * 1.5 * beat(index); }
        // An engine's mouth: a white core in a ring of vanes that turn, and dark between them out to the rim.
        let across = vec2(abs(q.x) - MOUTH.x, q.y - MOUTH.y);
        let radius = length(across) / 0.3;
        let vane = 0.35 + 0.65 * smoothstep(0.12, 0.26, abs(fract(atan2(across.y, across.x) * 1.4323945 + params.time * 1.6) - 0.5));
        let core = exp(-radius * radius * 9.0);
        let ring = exp(-pow((radius - 0.86) * 9.0, 2.0));
        return EMBER * (0.30 + 0.95 * vane * smoothstep(0.25, 0.5, radius) * (1.0 - 0.6 * radius) + ring * 0.9)
             + vec3(1.0, 0.86, 0.72) * core * 1.7;
    }
    if (part > 2.5) {
        let line = smoothstep(0.35, 0.5, abs(fract(q.y * 9.0) - 0.5));
        let sweep = exp(-pow((q.x - 1.6 * sin(params.time * 1.1 + f32(index))) * 1.7, 2.0));
        return vec3(0.80, 0.045, 0.02) * (0.62 + 0.3 * line) + vec3(1.0, 0.42, 0.2) * sweep * 0.85 + vec3(1.0, 0.7, 0.6) * sheen * 0.6;
    }
    // Plates on the shell: a joint at each eighth of the way round, and one over the brow.
    let joints = min(abs(fract(atan2(q.x, q.z) * 1.2732395 + 0.5) - 0.5) * 1.6, abs(q.y - 1.12) * 1.3);
    var paint = vec3(0.075, 0.165, 0.18);
    if (part < 1.5) {
        paint *= 0.55 + 0.45 * smoothstep(0.012, 0.035, joints);
        paint *= 0.86 + 0.25 * billows(q.xy * 2.3 + q.z);
        paint = mix(paint, vec3(0.30, 0.02, 0.015), smoothstep(0.02, 0.0, abs(q.y - 0.98) - 0.075) * step(0.7, abs(q.x)));
    } else { paint = vec3(0.03, 0.06, 0.065) * (1.0 + 1.6 * step(0.9, fract(q.z * 5.0))); }
    let wet = smoothstep(0.35, -0.05, p.y);
    paint *= 1.0 - 0.6 * wet;
    var color = paint * (LIGHT * (0.35 * above + 0.95 * key + 0.9 * back) + 0.12);
    color += LIGHT * rim * back * 0.8;
    color += mirror * (0.10 + 1.25 * rim) + vec3(0.6, 0.95, 0.95) * sheen * 0.55;
    // The visor's red falls on the lip round it.
    color += vec3(0.55, 0.03, 0.01) * exp(-3.0 * length(vec2(max(abs(q.x) - 1.4, 0.0), max(abs(q.y - 0.4) - 0.25, 0.0)))) * step(q.z, 0.0) * 0.55;
    return color;
}

fn waves(p: vec2<f32>, distance: f32) -> vec3<f32> {
    let run = params.time * vec2(0.35, 0.55);
    let e = 0.05 + distance * 0.0025;
    let calm = 1.0 / (1.0 + distance * 0.03);
    let at = vec2(p.x * 0.75, p.y * 1.5);
    let here = billows(at + run) + 0.35 * rough(at * 5.0 - run * 2.3);
    let right = billows(at + run + vec2(e, 0.0)) + 0.35 * rough((at + vec2(e, 0.0)) * 5.0 - run * 2.3);
    let on = billows(at + run + vec2(0.0, e)) + 0.35 * rough((at + vec2(0.0, e)) * 5.0 - run * 2.3);
    return normalize(vec3((here - right) / e * 0.10 * calm, 1.0, (here - on) / e * 0.15 * calm));
}

fn shot(origin: vec3<f32>, way: vec3<f32>) -> vec3<f32> {
    let struck = march(origin, way, 80);
    var water = FAR;
    if (way.y < -0.0005) { water = -origin.y / way.y; }
    var color: vec3<f32>;
    if (struck.x < min(water, FAR - 1.0)) {
        let p = origin + way * struck.x;
        color = pod_color(p, way, facing(p, i32(struck.z)), struck.y, i32(struck.z));
        color = mix(color, HAZE * 1.2, 1.0 - exp(-struck.x * 0.011));
    } else if (water < FAR) {
        let p = origin + way * water;
        let normal = waves(p.xz, water);
        var bounced = reflect(way, normal);
        bounced.y = abs(bounced.y) + 0.004;
        let mirror = march(p + vec3(0.0, 0.02, 0.0), bounced, 34);
        var seen = beyond(p, bounced);
        if (mirror.x < FAR - 1.0) {
            let q = p + bounced * mirror.x;
            seen = pod_color(q, bounced, facing(q, i32(mirror.z)), mirror.y, i32(mirror.z));
        }
        seen += lamps(p, bounced, mirror.x);
        let glance = 0.10 + 0.90 * pow(1.0 - max(dot(-way, normal), 0.0), 3.5);
        color = vec3(0.002, 0.030, 0.036) + seen * glance * 0.92;
        color += LIGHT * 0.10 * pow(max(normal.z * 6.0, 0.0), 2.0) * exp(-abs(p.x) * 0.05);
        if (params.stage < 2.5) {
            for (var index = 0; index < 3; index++) {
                let at = pod_at(index);
                let q = into_pod(vec3(p.x, at.y - 0.5, p.z), index);
                let off = length(q.xz / vec2(3.2, 2.2)) - 1.0;
                let churn = billows(p.xz * 3.2 + params.time * 0.5) - 0.3 * rough(p.xz * 9.0);
                let ripple = 0.5 + 0.5 * sin(off * 26.0 - params.time * 3.0);
                color += vec3(0.42, 0.86, 0.86) * smoothstep(0.28, 0.62, churn) * exp(-pow(max(off, -0.2) * 4.5, 2.0)) * 0.75;
                color += LIGHT * 0.10 * ripple * exp(-max(off, 0.0) * 3.2) * step(0.0, off);
            }
        }
        color = mix(color, HAZE * 1.35, 1.0 - exp(-water * 0.0045));
    } else {
        color = beyond(origin, way);
    }
    color += lamps(origin, way, min(struck.x, water)) * 0.85;
    // The air between takes the light of the gate, whatever stands behind it.
    let toward = max(dot(way, normalize(GATE - origin)), 0.0);
    color += LIGHT * (0.055 + 0.07 * params.glow) * pow(toward, 60.0);
    return color;
}

// The boards: the outline where one ray and its neighbours meet different things, and three tones of marker.
fn boards(origin: vec3<f32>, way: vec3<f32>, right: vec3<f32>, up: vec3<f32>) -> vec3<f32> {
    let middle = march(origin, way, 70);
    let over = march(origin, normalize(way + up), 70);
    let beside = march(origin, normalize(way + right), 70);
    var line = 0.0;
    var tone = 0.93;
    if (middle.x < FAR - 1.0) {
        let p = origin + way * middle.x;
        let normal = facing(p, i32(middle.z));
        tone = select(select(0.86, 0.62, normal.y < 0.15), 0.42, middle.y > 1.5 || normal.y < -0.25);
        line = step(0.5, abs(over.y - middle.y) + abs(beside.y - middle.y));
        let a = facing(origin + normalize(way + up) * over.x, i32(middle.z));
        let b = facing(origin + normalize(way + right) * beside.x, i32(middle.z));
        line = max(line, step(0.35, distance(normal, a)) + step(0.35, distance(normal, b)));
    }
    line = max(line, step(1.5, abs(over.x - middle.x)) + step(1.5, abs(beside.x - middle.x)));
    if (middle.x > FAR - 1.0) {
        let wall = dot(beyond(origin, way), vec3(0.33));
        let next = dot(beyond(origin, normalize(way + up)), vec3(0.33)) - wall;
        let after = dot(beyond(origin, normalize(way + right)), vec3(0.33)) - wall;
        tone = select(0.93, 0.80, way.y < 0.0);
        line = max(line, 0.45 * step(0.05, max(abs(next), abs(after))));
        line = max(line, step(abs(way.y), length(up) * 0.7));
    }
    return mix(vec3(0.86, 0.95, 0.94) * tone, vec3(0.03, 0.12, 0.13), clamp(line, 0.0, 1.0));
}

// The rig test: bare grey under one lamp, on a grid of a metre, with the axes each pod turns about.
fn rig(origin: vec3<f32>, way: vec3<f32>) -> vec3<f32> {
    let struck = march(origin, way, 80);
    var color = mix(vec3(0.11, 0.17, 0.18), vec3(0.05, 0.08, 0.09), clamp(way.y * 3.0, 0.0, 1.0));
    let ground = -origin.y / min(way.y, -0.0005);
    if (way.y < -0.0005) {
        let p = origin + way * ground;
        let width = 0.0016 * ground;
        let near_line = min(abs(fract(p.x + 0.5) - 0.5), abs(fract(p.z + 0.5) - 0.5));
        color = mix(color, vec3(0.30, 0.46, 0.47), smoothstep(width * 2.0, width, near_line) * exp(-ground * 0.03));
    }
    if (struck.x < min(ground, FAR - 1.0) || (struck.x < FAR - 1.0 && way.y >= 0.0)) {
        let normal = facing(origin + way * struck.x, i32(struck.z));
        let lit = 0.18 + 0.78 * max(dot(normal, normalize(vec3(-0.5, 0.8, -0.6))), 0.0);
        color = vec3(0.86, 0.95, 0.93) * lit * select(0.62, 1.0, struck.y < 1.5);
    }
    return color;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution;
    let ahead = normalize(params.look - params.eye);
    let right = normalize(cross(vec3(0.0, 1.0, 0.0), ahead));
    let up = cross(ahead, right);
    let pixel = 2.0 * params.spread / size.x;
    var color = vec3(0.0);
    for (var sample_index = 0; sample_index < 4; sample_index++) {
        let jitter = vec2(f32(sample_index % 2), f32(sample_index / 2)) * 0.5 - 0.25;
        let at = (uv * size + jitter - 0.5 * size) * pixel * vec2(1.0, -1.0);
        let way = normalize(ahead + right * at.x + up * at.y);
        if (params.stage > 0.5 && params.stage < 1.5) {
            color += boards(params.eye, way, right * pixel * 1.2, up * pixel * 1.2);
        } else if (params.stage > 1.5 && params.stage < 2.5) {
            color += rig(params.eye, way);
        } else {
            color += shot(params.eye, way);
        }
    }
    color *= 0.25;
    if (params.stage < 0.5 || params.stage > 2.5) {
        color = 1.0 - exp(-color * 2.3);
        color = mix(color, color * color * (3.0 - 2.0 * color), 0.75);
        color = pow(color, vec3(0.86));
        let edge = (uv - 0.5) * vec2(1.0, 0.75);
        color *= 1.0 - 0.9 * dot(edge, edge);
        color += (chance_at(uv * size + floor(params.time * 12.0)) - 0.5) * 0.022;
    }
    return vec4(max(color, vec3(0.0)), 1.0);
}
