// A dancer who turns on one foot, filmed against nothing: what is not her is clear, and the edge of a moving hand or a
// hem is as clear as the part of the exposure it was not there. She is a body of rounded forms found by walking rays.

const PI = 3.14159265;
const HEAD = vec3<f32>(0.0, 1.588, 0.016);  // where the middle of her head is, and how much larger than it is drawn
const LARGER = 1.13;

struct Pose {
    turn: f32,   // how far round her body is
    speed: f32,  // how fast it goes, in radians a second
    head: f32,   // how far round her face is
    beat: f32,   // the film's own time, 0 to 1
}

struct Near { away: f32, what: f32 }  // how far a surface is, and which: 0 skin, 1 dress, 2 hair, 3 shoe

fn turned(at: vec3<f32>, angle: f32) -> vec3<f32> {
    let c = cos(angle);
    let s = sin(angle);
    return vec3<f32>(c * at.x - s * at.z, at.y, s * at.x + c * at.z);
}

fn pose(time: f32) -> Pose {
    let beat = fract(time / params.length);
    // Two turns in the film: she gathers, goes round, and is nearly still between them.
    let phase = fract(beat * 2.0);
    let turns = phase - 0.80 * sin(2.0 * PI * phase) / (2.0 * PI);
    let speed = 2.0 * PI * (1.0 - 0.80 * cos(2.0 * PI * phase)) * 2.0 / params.length;
    // Her face stays with the audience as long as the neck allows, and then is round before the shoulders are.
    let face = smoothstep(0.42, 0.66, turns);
    return Pose(2.0 * PI * turns, speed, 2.0 * PI * face, beat);
}

fn ball(at: vec3<f32>, middle: vec3<f32>, radii: vec3<f32>) -> f32 {
    let p = (at - middle) / radii;
    let far = length(p);
    return far * (far - 1.0) / max(length(p / radii), 1.0e-4);
}

fn limb(at: vec3<f32>, start: vec3<f32>, end: vec3<f32>, first: f32, second: f32) -> f32 {
    let along = clamp(dot(at - start, end - start) / dot(end - start, end - start), 0.0, 1.0);
    return length(at - mix(start, end, along)) - mix(first, second, along);
}

fn joined(first: f32, second: f32, round: f32) -> f32 {
    let share = clamp(0.5 + 0.5 * (second - first) / round, 0.0, 1.0);
    return mix(second, first, share) - round * share * (1.0 - share);
}

fn body(world: vec3<f32>, now: Pose) -> Near {
    let sway = 0.035 * sin(2.0 * PI * now.beat * 2.0);
    let rise = 0.035 * smoothstep(2.0, 5.0, now.speed);
    var at = turned(world - vec3<f32>(0.0, rise, 0.0), now.turn);
    at.x -= sway * (at.y - 0.1) * 0.6;

    // Her arms are rounded over her head as she goes and open as she slows.
    let open = 1.0 - smoothstep(2.2, 5.2, now.speed);
    var skin = 1.0e3;
    var dress = 1.0e3;

    // The standing leg, and the other drawn up beside its knee as she turns.
    let ankle = vec3<f32>(-0.03, 0.13, 0.0);
    let drawn_up = 1.0 - open;
    let knee = mix(vec3<f32>(0.13, 0.52, 0.10), vec3<f32>(0.33, 0.66, 0.16), drawn_up);
    let heel = mix(vec3<f32>(0.17, 0.14, -0.10), vec3<f32>(0.03, 0.52, 0.09), drawn_up);
    skin = joined(limb(at, vec3<f32>(-0.075, 0.86, 0.0), vec3<f32>(-0.055, 0.52, 0.02), 0.068, 0.048),
               limb(at, vec3<f32>(-0.055, 0.50, 0.015), ankle, 0.045, 0.029), 0.05);
    skin = joined(skin, ball(at, vec3<f32>(-0.052, 0.39, -0.016), vec3<f32>(0.045, 0.12, 0.047)), 0.04);
    skin = min(skin, limb(at, vec3<f32>(0.075, 0.86, 0.01), knee, 0.068, 0.048));
    skin = joined(skin, limb(at, knee, heel, 0.046, 0.028), 0.04);
    let shoe = min(limb(at, ankle - vec3<f32>(0.0, 0.02, 0.01), vec3<f32>(-0.03, 0.015, 0.075), 0.034, 0.018),
                   limb(at, heel, heel + mix(vec3<f32>(0.02, -0.11, -0.02), vec3<f32>(-0.05, -0.11, 0.0), drawn_up), 0.032, 0.017));

    // The trunk, in her dress.
    dress = ball(at, vec3<f32>(0.0, 0.94, 0.0), vec3<f32>(0.158, 0.125, 0.118));
    dress = joined(dress, ball(at, vec3<f32>(0.0, 1.10, 0.0), vec3<f32>(0.106, 0.13, 0.082)), 0.07);
    dress = joined(dress, ball(at, vec3<f32>(0.0, 1.255, 0.004), vec3<f32>(0.130, 0.125, 0.092)), 0.06);
    dress = joined(dress, joined(ball(at, vec3<f32>(0.060, 1.250, 0.068), vec3<f32>(0.058, 0.060, 0.044)),
                              ball(at, vec3<f32>(-0.060, 1.250, 0.068), vec3<f32>(0.058, 0.060, 0.044)), 0.05), 0.055);
    // Its neck is cut round, front and back.
    let chest = joined(ball(at, vec3<f32>(0.0, 1.33, -0.004), vec3<f32>(0.150, 0.068, 0.066)),
                       limb(at, vec3<f32>(0.0, 1.36, 0.0), vec3<f32>(0.0, 1.50, 0.012), 0.047, 0.043), 0.06);

    // The skirt is thrown out as a weight on a string is: how far it leans is the angle whose tangent is its speed
    // squared times how far out it is, over the pull of the ground. Its hem comes round after its waist, and the cloth
    // that is over stands in folds, which open as it is thrown out.
    let lean = 0.17 + atan(now.speed * now.speed * 0.34 / 9.81);
    let around = atan2(at.z, at.x);
    let down = clamp((1.0 - at.y) / 0.55, 0.0, 1.0);
    let pleat = 11.0 * around + 3.2 * down * lean + 1.1 * sin(2.0 * around + 6.28 * now.beat);
    let fold = 1.0 + (0.15 - 0.085 * lean) * pow(down, 1.3) * (cos(pleat) + 0.35 * cos(2.0 * pleat + 1.0));
    let across = vec2<f32>(length(at.xz) / fold, at.y + 0.018 * down * sin(2.0 * around + 12.57 * now.beat));
    let waist = vec2<f32>(0.080, 1.035);
    let hem = waist + 0.70 * vec2<f32>(sin(lean) + 0.13, -cos(lean));
    let bow = waist + vec2<f32>(0.115 + 0.25 * sin(lean), -0.14 - 0.10 * cos(lean));
    var cloth = 1.0e3;
    var begun = waist;
    for (var piece = 1; piece <= 7; piece++) {
        let share = f32(piece) / 7.0;
        let until = mix(mix(waist, bow, share), mix(bow, hem, share), share);
        let along = clamp(dot(across - begun, until - begun) / dot(until - begun, until - begun), 0.0, 1.0);
        cloth = min(cloth, length(across - mix(begun, until, along)));
        begun = until;
    }
    dress = joined(dress, (cloth - 0.008) * 0.45, 0.025);

    // Arms, from the shoulder through elbow and wrist to the hand.
    for (var side = -1.0; side < 2.0; side += 2.0) {
        let shoulder = vec3<f32>(0.165 * side, 1.355, 0.0);
        let lifted = select(open, open * 0.55, side < 0.0);
        let elbow = mix(vec3<f32>(0.285 * side, 1.60, 0.07), vec3<f32>(0.40 * side, 1.29, 0.09), lifted);
        let wrist = mix(vec3<f32>(0.115 * side, 1.815, 0.11), vec3<f32>(0.60 * side, 1.37, 0.20), lifted);
        let tip = wrist + mix(vec3<f32>(-0.085 * side, 0.045, 0.02), vec3<f32>(0.115 * side, 0.035, 0.03), lifted);
        var arm = limb(at, shoulder, elbow, 0.044, 0.034);
        arm = joined(arm, limb(at, elbow, wrist, 0.032, 0.021), 0.03);
        arm = joined(arm, limb(at, wrist, (wrist + tip) * 0.5, 0.021, 0.026), 0.02);
        arm = joined(arm, limb(at, (wrist + tip) * 0.5, tip, 0.021, 0.009), 0.015);
        arm = joined(arm, ball(at, shoulder, vec3<f32>(0.043)), 0.02);
        skin = joined(skin, arm, 0.012);
    }
    skin = joined(skin, chest, 0.03);

    // Her head, which turns by itself.
    var face = turned(at - HEAD, now.head - now.turn) / LARGER;
    var head = ball(face, vec3<f32>(0.0, 0.018, -0.006), vec3<f32>(0.074, 0.094, 0.088));
    head = joined(head, ball(face, vec3<f32>(0.0, -0.052, 0.026), vec3<f32>(0.046, 0.056, 0.052)), 0.04);
    head = joined(head, limb(face, vec3<f32>(0.0, 0.012, 0.080), vec3<f32>(0.0, -0.016, 0.098), 0.007, 0.011), 0.014);
    skin = joined(skin, head * LARGER, 0.012);
    var hair = ball(face, vec3<f32>(0.0, 0.034, -0.020), vec3<f32>(0.083, 0.094, 0.090));
    hair = max(hair, dot(face - vec3<f32>(0.0, 0.052, 0.046), normalize(vec3<f32>(0.0, -0.52, 1.0))));
    hair = joined(hair, ball(face, vec3<f32>(0.0, 0.055, -0.128), vec3<f32>(0.047, 0.045, 0.043)), 0.012);

    var found = Near(skin, 0.0);
    if dress < found.away { found = Near(dress, 1.0); }
    if hair * LARGER < found.away { found = Near(hair * LARGER, 2.0); }
    if shoe < found.away { found = Near(shoe, 3.0); }
    return found;
}

fn seen(uv: vec2<f32>, time: f32) -> vec4<f32> {
    let now = pose(time);
    let start = vec3<f32>((uv.x - 0.5) * 1.94, 0.93 + 0.2 + (0.5 - uv.y) * 1.94, 4.0);
    let ray = normalize(vec3<f32>(0.0, -0.05, -1.0) + vec3<f32>(start.x, start.y - 1.13, 0.0) * 0.06);
    var along = 3.0;
    var found = Near(1.0, 0.0);
    for (var step = 0; step < 96; step++) {
        found = body(start + ray * along, now);
        if found.away < 0.0012 || along > 5.2 { break; }
        along += found.away * 0.80;
    }
    if found.away > 0.006 { return vec4<f32>(0.0); }
    let at = start + ray * along;
    let e = vec2<f32>(0.0016, -0.0016);
    var out = normalize(e.xyy * body(at + e.xyy, now).away + e.yyx * body(at + e.yyx, now).away
                      + e.yxy * body(at + e.yxy, now).away + e.xxx * body(at + e.xxx, now).away);
    if dot(out, ray) > 0.0 { out = -out; }

    var ink = params.skin.rgb;
    var shine = 0.18;
    if found.what == 1.0 { ink = params.dress.rgb; shine = 0.30; }
    if found.what == 2.0 { ink = params.hair.rgb; shine = 0.55; }
    if found.what == 3.0 { ink = params.dress.rgb * 0.45; shine = 0.7; }
    if found.what == 0.0 {
        // What a face needs to be one from the stalls: brows, eyes and a mouth.
        let own = turned(at - vec3<f32>(0.0, 0.035 * smoothstep(2.0, 5.0, now.speed), 0.0), now.turn);
        let face = turned(own - vec3<f32>(0.035 * sin(4.0 * PI * now.beat) * 0.9, 0.0, 0.0) - HEAD, now.head - now.turn) / LARGER;
        if face.z > 0.03 && abs(face.y) < 0.09 {
            let eye = length((vec2<f32>(abs(face.x) - 0.029, face.y - 0.012)) / vec2<f32>(0.0155, 0.0075));
            let brow = length((vec2<f32>(abs(face.x) - 0.031, face.y - 0.031 + 6.0 * pow(abs(face.x) - 0.026, 2.0))) / vec2<f32>(0.021, 0.0042));
            let mouth = length((vec2<f32>(face.x, face.y + 0.047)) / vec2<f32>(0.021, 0.0075));
            let cheek = exp(-dot(vec2<f32>(abs(face.x) - 0.042, face.y + 0.018), vec2<f32>(abs(face.x) - 0.042, face.y + 0.018)) * 2600.0);
            ink = mix(ink, params.dress.rgb * 1.5, 0.16 * cheek);
            ink = mix(ink, params.hair.rgb * 0.8, max(smoothstep(1.25, 0.75, eye), 0.8 * smoothstep(1.3, 0.7, brow)));
            ink = mix(ink, params.dress.rgb * 1.25, smoothstep(1.25, 0.8, mouth));
        }
    }
    let key = normalize(vec3<f32>(-0.74, 0.52, 0.42));
    let lit = max(0.0, dot(out, key));
    // What stands between a place and the lamp dims it, the more the nearer it stands.
    var shadow = 1.0;
    var far = 0.03;
    for (var step = 0; step < 14; step++) {
        let clear = body(at + out * 0.006 + key * far, now).away;
        shadow = min(shadow, 7.0 * clear / far);
        far += clamp(clear, 0.02, 0.10);
    }
    shadow = clamp(shadow, 0.0, 1.0);
    let hollow = clamp(body(at + out * 0.05, now).away / 0.05, 0.0, 1.0);
    let sky = 0.5 + 0.5 * out.y;
    let edge = pow(1.0 - max(0.0, -dot(out, ray)), 3.0);
    let gloss = pow(max(0.0, dot(reflect(ray, out), key)), 22.0) * shadow;
    let behind = max(0.0, dot(out, normalize(vec3<f32>(0.75, 0.35, -0.55))));
    var color = ink * (1.45 * lit * shadow * vec3<f32>(1.0, 0.95, 0.88) + (0.07 + 0.17 * sky) * hollow * vec3<f32>(0.86, 0.94, 1.12));
    color += ink * behind * 1.25 + (ink * 0.7 + 0.15) * edge * (0.15 + 1.6 * behind) + shine * gloss * 0.6;
    color = pow(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), vec3<f32>(1.05));
    return vec4<f32>(color, 1.0);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    // The shutter is open for half of each frame: four looks at her in that time, each a part of a pixel from the last.
    let pixel = 1.0 / frame.resolution;
    var light = vec4<f32>(0.0);
    for (var look = 0; look < 4; look++) {
        let jog = vec2<f32>(f32(look % 2) - 0.5, f32((look * 3 / 2) % 2) - 0.5) * 0.5 + vec2<f32>(0.12, -0.12) * (f32(look / 2) - 0.5) * 2.0;
        light += seen(uv + jog * pixel, frame.time + f32(look) * params.shutter / 4.0);
    }
    return light / 4.0;
}
